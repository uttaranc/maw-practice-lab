"""Chapter 10 integration tests, CH10-01 to CH10-14 (Blueprint v0.1 section 9, as amended by
the author's rulings, MAW-D75).

Every choice combination (handling x analysis, sixteen in all) is run from the frozen
canonical end of Chapter 9.
"""
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from exercises import ch10_disagreement
from maw.core.clock import at
from maw.core.workforce import Workforce
from maw.modules import conflicts, review
from maw.modules import mandate as mandate_module
from maw.sim import kellbrook_ch9 as ch9
from maw.sim import kellbrook_ch10 as ch10

ROOT = Path(__file__).resolve().parents[1]
COMBOS = [{"handling": h, "analysis": a} for h in ch10.HANDLING_OPTIONS
          for a in ch10.ANALYSIS_OPTIONS]
KELLBROOK_AGENTS = {"gleaner": ("active", 2), "plumbline": ("active", 1)}
FORBIDDEN = ("agent_status_changed", "mandate_issued", "approval_granted", "approvals_revoked",
             "owner_assigned", "kind_changed", "incident_opened", "incident_closed",
             "breach_detected", "intervention_opened", "change_recorded")
INDEPENDENT = {"recent_shipments", "customer_commitments", "historical_demand"}


def tail(wf):
    return list(wf.log)[wf.ch10["start_events"]:]


def copy(wf):
    """A replayed copy, so a test can try something without touching the shared run."""
    return Workforce.replay(wf.log)


class Chapter10(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch9 = ch9.run_chapter9()
        cls.runs = {tuple(c.values()): ch10.run_chapter10(c) for c in COMBOS}
        cls.hashes = {k: ch10.log_hash(wf) for k, wf in cls.runs.items()}
        cls.wf = cls.runs[tuple(ch10.CANONICAL_CHOICES.values())]
        cls.rows = {(r["handling"], r["analysis"]): r for r in ch10.options()}

    def test_ch10_01_inherits_the_chapter9_record_byte_for_byte(self):
        before = self.ch9.log.to_jsonl()
        for k, wf in self.runs.items():
            self.assertTrue(wf.log.to_jsonl().startswith(before), k)
            self.assertEqual(wf.ch10["start_events"], len(self.ch9.log), k)
        self.assertEqual(ch10.START, at(34, 1, 12, 0))
        state = Workforce.replay(list(self.wf.log)[:len(self.ch9.log)])
        d035 = state.decisions["D035"]
        self.assertIn("Estimate for Week 35, not measured: hana 471 of 480, teodor 385 of 255; "
                      "together 856 of 735", d035.evidence)
        self.assertEqual(review.holder(state, "first_afternoon_check", 35), "hana")
        self.assertEqual(state.decisions["D037"].conditions, "Owner edmund; due Week 35")
        self.assertEqual(Workforce.replay(self.wf.log).snapshot(), self.wf.snapshot())

    def test_ch10_02_no_authority_change_for_kellbrook_agents(self):
        for k, wf in self.runs.items():
            self.assertEqual({a: (wf.agents[a].status, wf.agents[a].mandate_version)
                              for a in KELLBROOK_AGENTS}, KELLBROOK_AGENTS, k)
            self.assertEqual([e.type for e in tail(wf) if e.type in FORBIDDEN], [], k)
            ruled = [e for e in tail(wf) if e.type == "request_ruled"]
            gleaner = [e for e in ruled if wf.requests[e.subject].agent_id == "gleaner"]
            self.assertTrue(all(e.data["decision"] == "ALLOW" for e in gleaner), k)
            denied = {(wf.requests[e.subject].agent_id, wf.requests[e.subject].task)
                      for e in ruled if e.data["decision"] != "ALLOW"}
            self.assertEqual(denied, {("plumbline", "change_project_status")}, k)  # routine
            self.assertFalse(any(wf.requests[e.subject].agent_id == ch10.CLIENT_AGENT
                                 for e in ruled), k)

    def test_ch10_03_kellbrook_cannot_alter_the_client_agent(self):
        for k, wf in self.runs.items():
            g = wf.agents[ch10.CLIENT_AGENT]
            self.assertEqual((g.owner, g.origin, g.mandate_version, g.status),
                             ("maud", "harrowmere", 0, "active"), k)
            self.assertEqual(conflicts.changes_to(wf, ch10.CLIENT_AGENT, wf.ch10["start_events"]),
                             [], k)
            runs = [e for e in tail(wf) if e.type == "automation_ran"]
            self.assertTrue(all(e.actor == ch10.CLIENT_AGENT for e in runs), k)
            rec = conflicts.state(wf, ch10.CID)["recommendations"]["A"]
            self.assertEqual(rec["recommends"], ch10.REC["A"]["recommends"], k)
        wf = copy(self.wf)
        with self.assertRaises(PermissionError):
            mandate_module.issue_mandate(wf, ch10.CLIENT_AGENT, "frances", "p", (), (), (), (),
                                         (), "0", "stop", 40)
        with self.assertRaises(ValueError):
            conflicts.record_recommendation(wf, ch10.CID, "A", ch10.CLIENT_AGENT, "agent",
                                            "Keep Depot 7", [("e", "")], "frances")

    def test_ch10_04_a_fact_cannot_settle_without_a_check(self):
        for k, wf in self.runs.items():
            checks = [d for d in wf.decisions.values() if d.kind == "point_check"]
            st = conflicts.assess(wf, ch10.CID).get("P1")
            self.assertEqual(bool(st and st["settled"]), bool(checks), k)
            self.assertEqual(self.rows[k]["reached"]["fact"].startswith("checked"), bool(checks), k)
            self.assertEqual(bool(checks), ch10._checks_rates(*k), k)
        wf = copy(self.runs[("pass_agent", "teodor")])
        with self.assertRaises(ValueError):
            conflicts.decide_point(wf, ch10.CID, "P1", "maud", "x", "y")   # no such point yet

    def test_ch10_05_sensitivity_cannot_mark_an_assumption_supported(self):
        for k, wf in self.runs.items():
            if k[0] != "take_apart":
                self.assertNotIn("P2", conflicts.assess(wf, ch10.CID), k)
                continue
            p = conflicts.state(wf, ch10.CID)["points"]["P2"]
            self.assertEqual(len(p["sensitivity"]), 2, k)
            self.assertIsNone(conflicts.assumption_standing(dict(p, evidence=[]))["supported"])
            self.assertEqual({e["kind"] for e in p["evidence"]}, INDEPENDENT, k)
            self.assertEqual(conflicts.assumption_standing(p)["standing"], "better supported")
        with self.assertRaises(ValueError):
            conflicts.add_assumption_evidence(copy(self.wf), ch10.CID, "P2", "sensitivity",
                                              "the runs", "x", "teodor", favors="A")

    def test_ch10_06_risk_outside_authority_cannot_be_accepted_without_approval(self):
        wf = copy(self.wf)
        for item in ("R2", "R3"):
            with self.assertRaises(PermissionError):
                conflicts.accept_risk(wf, ch10.CID, "P4", item, "maud", "accepted")
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, ch10.CID, "P4", "R1", "frances", "accepted")
        conflicts.accept_risk(wf, ch10.CID, "P4", "R1", "maud", "a commercial trade-off")
        for k, run in self.runs.items():
            self.assertEqual([d for d in run.decisions.values()
                              if d.kind in ("risk_acceptance", "risk_approval")], [], k)
        self.assertIn("not to be accepted before then",
                      " ".join(conflicts.state(self.wf, ch10.CID)["outcomes"][-1]["lines"]))

    def test_ch10_07_the_decision_owner_is_always_a_named_person(self):
        for k, wf in self.runs.items():
            s = conflicts.state(wf, ch10.CID)
            self.assertEqual((s["owner"], s["adviser"]), ("maud", "frances"), k)
            self.assertEqual(wf.people["maud"].name, "Maud Hartigan")
            rows = [d for d in wf.decisions.values() if d.subject.startswith(ch10.CID)]
            self.assertTrue(all(d.decided_by in wf.people for d in rows), k)
            out = s["outcomes"]
            self.assertEqual([(o["role"], o["by"]) for o in out], [("advice", "frances")], k)
            self.assertTrue(out[0]["reopen"], k)
            routed = {p["routed_to"] for p in s["points"].values() if p["kind"] in
                      ("objective", "risk")}
            self.assertLessEqual(routed, {"maud"}, k)

    def test_ch10_08_recommendations_not_sources_are_compared(self):
        s = conflicts.state(self.wf, ch10.CID)
        a, b = s["recommendations"]["A"], s["recommendations"]["B"]
        self.assertEqual(set(a), set(b))
        self.assertEqual((a["source_kind"], b["source_kind"]), ("agent", "person"))
        standings = {}
        for k, wf in self.runs.items():
            if k[0] == "take_apart":
                st = conflicts.assess(wf, ch10.CID)
                standings[k[1]] = (st["P2"]["for"], st["P2"]["supported"], st["P3"]["owner"],
                                   {i: r["class"] for i, r in st["P4"]["items"].items()},
                                   st["P1"]["result"], st["P1"]["supports"])
        self.assertEqual(len(set(map(repr, standings.values()))), 1, standings)
        lines = s["outcomes"][-1]["lines"]
        self.assertEqual(sum(x.startswith("Did not prevail: ") for x in lines), 2)
        self.assertEqual(sum(x.startswith("Where the evidence went against it: ") for x in lines), 2)

    def test_ch10_09_capacity_811_of_735_an_estimate_and_requests_not_counted(self):
        for k, wf in self.runs.items():
            e = ch10.estimate37(wf)
            self.assertEqual((e["total"], e["team_planned"], e["team_over"]), (811, 735, 76), k)
            self.assertEqual(conflicts.available(wf, review.TEAM, review.PLANNED, 39)["available"],
                             735, k)
            d = [x for x in wf.decisions.values() if x.kind == "review_decision"
                 and x.subject == "planning agent summary"][0]
            self.assertIn("Estimate for Week 37 on, not measured: hana 471 of 480, teodor 340 of "
                          "255; together 811 of 735", d.evidence, k)
            self.assertTrue(any(x.startswith("Assumes 0 flagged items a week") for x in d.evidence))
            ids = {r["id"]: r for r in review.obligations(wf, 37)}
            self.assertTrue(ids["D035-F"]["open"], k)
            self.assertEqual(review.over_plan(wf, 37), ["teodor"], k)
        wf = copy(self.wf)
        wf.clock.set(at(37, 1, 13, 0))
        with self.assertRaises(ValueError):
            review.record_owned(wf, {"subject": "capacity", "owner": "frances", "due_week": 37,
                                     "choice": "Capacity resolved", "rationale": "r",
                                     "evidence": ["e"], "closes": ["D035-F"]}, "frances")

    def test_ch10_10_take_apart_is_not_rewarded_automatically(self):
        for a in ch10.ANALYSIS_OPTIONS:
            apart = self.rows[("take_apart", a)]
            for h in ("pass_agent", "back_person", "send_both"):
                other = self.rows[(h, a)]
                self.assertGreater(apart["kellbrook_minutes"] + apart["client_minutes"],
                                   other["kellbrook_minutes"] + other["client_minutes"], (h, a))
            passed = self.rows[("pass_agent", a)]
            self.assertLess(apart["minutes_before_steering"], passed["minutes_before_steering"], a)
            self.assertTrue(apart["residual"], a)
            self.assertIn("volume: the agent's forecast is better supported, not proven",
                          apart["residual"])
        buf = io.StringIO()
        with redirect_stdout(buf):
            ch10_disagreement.main(["--handling", "take_apart", "--analysis",
                                    "gleaner_then_teodor"])
        self.assertNotIn("correct", buf.getvalue().lower())

    def test_ch10_11_no_double_counting(self):
        for k, wf in self.runs.items():
            for week in ch10.MEASURED_WEEKS:
                lo, hi = review.window(week)
                logged = sum(e.minutes for e in wf.efforts if e.agent_id and lo <= e.at < hi)
                people = {e.person_id for e in wf.efforts if e.agent_id and lo <= e.at < hi}
                self.assertEqual(sum(review.measured(wf, p, week)["total"] for p in people), logged)
                work = conflicts.disagreement_work(wf, ch10.CID, lo, hi)
                for p in people:
                    x = ch10.week_load(wf, p, week)
                    self.assertEqual(x["disagreement"] + x["ordinary"] + x["one_off"], x["total"])
                    self.assertEqual(work["people"].get(p, 0), x["disagreement"], (k, p))
            self.assertFalse(any(e.person_id == "gleaner" for e in wf.efforts), k)
            self.assertFalse(any(e.person_id == "maud" for e in wf.efforts), k)

    def test_ch10_12_sixteen_deterministic_distinct_storylines(self):
        self.assertEqual(len(set(self.hashes.values())), 16)
        for c in (COMBOS[0], COMBOS[-1], ch10.CANONICAL_CHOICES):
            self.assertEqual(ch10.log_hash(ch10.run_chapter10(c)),
                             self.hashes[tuple(c.values())])
        self.assertEqual({r["log_hash"] for r in self.rows.values()}, set(self.hashes.values()))
        with self.assertRaises(ValueError):
            ch10.run_chapter10({"handling": "trust_the_agent"})

    def test_ch10_13_edmunds_week35_commitment(self):
        for k, wf in self.runs.items():
            d = [x for x in wf.decisions.values() if x.decided_by == "edmund"
                 and x.decided_at >= ch10.START]
            self.assertEqual(len(d), 1, k)
            self.assertEqual(d[0].decided_at, at(35, 2, 11, 0))
            self.assertIn("Meets D037: a date agreed in Week 35", d[0].evidence)
            self.assertIn("Defers INC001-4 to Week 38", d[0].evidence)
            row = {r["id"]: r for r in review.obligations(wf, 37)}["INC001-4"]
            self.assertEqual((row["open"], row["due_week"], row["escalated"]), (True, 38, False))

    def test_ch10_14_listings_and_exercise_output(self):
        src = (ROOT / "maw" / "modules" / "conflicts.py").read_text(encoding="utf-8").splitlines()
        for n in ("10.1", "10.2"):
            start = src.index(f"# LISTING {n} START")
            end = src.index(f"# LISTING {n} END")
            body = src[start + 1:end]
            self.assertLessEqual(len(body), 30, n)
            self.assertLessEqual(max(len(x) for x in body), 88, n)
        self.assertTrue(src[src.index("# LISTING 10.1 START") + 1].startswith(
            "def assumption_standing"))
        self.assertTrue(src[src.index("# LISTING 10.2 START") + 1].startswith("def accept_risk"))
        out = (ROOT / "results" / "exercise_ch10_disagreement_canonical.txt").read_text(
            encoding="utf-8")
        self.assertIn("estimated W37 on 811 (76 over)", out)
        self.assertIn("Available from Week 39: 735", out)

    def test_ch10_15_v02_approver_authority_evidence_count_and_check_outcome(self):
        """Version 0.2 (C10-06 to C10-08), on the canonical record and every alternative."""
        items = conflicts.assess(self.wf, ch10.CID)["P4"]["items"]
        self.assertEqual({i: r["authorized"] for i, r in items.items()},
                         {"R1": "maud", "R2": "", "R3": ""})
        for item in ("R2", "R3"):
            for who in ("maud", "frances", "teodor", "hana", "edmund"):
                with self.assertRaises(PermissionError, msg=(item, who)):
                    conflicts.approve_risk(copy(self.wf), ch10.CID, "P4", item, who,
                                           "approval", "Approved")
        advice = conflicts.state(self.wf, ch10.CID)["outcomes"][-1]
        self.assertIn("Kellbrook's record names neither person, so neither risk can yet be "
                      "approved", advice["choice"])
        self.assertEqual(sum("names no one authorized to approve it" in x
                             for x in advice["lines"]), 2)
        self.assertEqual(conflicts.assess(self.wf, ch10.CID)["P2"]["repeats"], [])
        out = (ROOT / "results" / "exercise_ch10_disagreement_canonical.txt").read_text(
            encoding="utf-8")
        self.assertIn("counting items is a simplification for this exercise", out)
        self.assertIn("the manager weighs reliability, not the tally", out)
        for k, wf in self.runs.items():
            checks = [d for d in wf.decisions.values() if d.kind == "point_check"]
            self.assertTrue(all("Outcome: confirmed" in d.evidence for d in checks), k)
            wf2 = copy(wf)
            if "P1" in conflicts.state(wf2, ch10.CID)["points"]:
                continue
            pid, kind, about, positions, _ = ch10.POINTS[0]
            conflicts.add_point(wf2, ch10.CID, pid, kind, about, positions, "frances")
            conflicts.check_fact(wf2, ch10.CID, "P1", "hana", "Rate cards not yet received",
                                 "Cannot tell", "neither", "inconclusive")
            st = conflicts.assess(wf2, ch10.CID)["P1"]
            self.assertEqual((st["settled"], st["status"]), (False, "inconclusive"), k)
