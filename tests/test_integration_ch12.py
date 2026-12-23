"""Chapter 12 integration tests, CH12-01 onward (Blueprint v0.1 section 7, with the author's
binding refinements of December 22).

Every choice combination (decision x evidence, fifteen in all) is run from the frozen
canonical end of Chapter 10.
"""
import hashlib
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from exercises import ch12_authority
from maw.core.clock import at
from maw.core.workforce import Workforce
from maw.modules import authority, conflicts, review
from maw.sim import kellbrook_ch10 as ch10
from maw.sim import kellbrook_ch12 as ch12

ROOT = Path(__file__).resolve().parents[1]
COMBOS = [{"decision": d, "evidence": e} for d in ch12.DECISION_OPTIONS
          for e in ch12.EVIDENCE_OPTIONS]
CANON = tuple(ch12.CANONICAL_CHOICES.values())


def tail(wf):
    return list(wf.log)[wf.ch12["start_events"]:]


class Chapter12(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch10 = ch10.run_chapter10()
        cls.runs = {tuple(c.values()): ch12.run_chapter12(c) for c in COMBOS}
        cls.wf = cls.runs[CANON]
        cls.rows = {(r["decision"], r["evidence"]): r for r in ch12.options()}

    def test_ch12_01_inherits_the_chapter10_record_byte_for_byte(self):
        before = self.ch10.log.to_jsonl()
        # v1.0.1: one Week 35 agenda line keeps INC001-4's first due week (v1.0: 5dd536d15219)
        self.assertEqual(ch10.log_hash(self.ch10), "f17aedc29235b71341d3a6a36b47c7d813f8a0564e"
                                                   "1bbca13c4f53674fee21ba")
        for k, wf in self.runs.items():
            self.assertTrue(wf.log.to_jsonl().startswith(before), k)
            self.assertEqual(wf.ch12["start_events"], len(self.ch10.log), k)
        self.assertEqual(ch12.START, at(37, 1, 12, 0))
        self.assertEqual(Workforce.replay(self.wf.log).snapshot(), self.wf.snapshot())

    def test_ch12_02_chapter11_decisions_recorded_in_its_words(self):
        text = (ROOT / "manuscript" / "ch11.md").read_text(encoding="utf-8")
        locks = (ROOT / "LOCKS.md").read_text(encoding="utf-8")
        digest = hashlib.sha256((ROOT / "manuscript" / "ch11.md").read_bytes()).hexdigest()
        self.assertIn(digest[:12], locks)                 # ch11.md is the locked text
        wf = self.wf
        tail_decisions = [d for d in wf.decisions.values() if d.decided_at >= ch12.START]
        by_kind = lambda k: [d for d in tail_decisions if d.kind == k]
        answer = by_kind("request_answer")[0]
        self.assertEqual(answer.decided_by, "edmund")
        self.assertIn("105 minutes a week of analyst time from Week 39", answer.choice)
        self.assertIn("105 minutes a week of analyst time from Week 39", text)
        self.assertIn("drawn from the research desk's existing hours", text)
        self.assertIn("research desk's existing hours", answer.choice)
        alloc = wf.decisions[wf.ch12["allocation"]]
        self.assertIn("second afternoon brief", alloc.choice)
        self.assertIn("give Gleaner's second afternoon brief its first review", text)
        self.assertIn("plan 735 + analyst 105 = 840 available", " ".join(alloc.evidence))
        for row in ("| Plan, Hana and Teodor together | 735 |", "| Available | 840 |",
                    "| To spare | 29 |"):
            self.assertIn(row, text)
        self.assertIn("pauses the watch and reads the conditions herself", alloc.conditions)
        self.assertIn("pause the watch and read the conditions herself", text)
        self.assertIn("Defers D035-F to Week 42", alloc.evidence)
        brief = [d for d in by_kind("protected_time") if d.subject == "practice brief"][0]
        self.assertIn("every Friday at two, for half an hour, by Frances", brief.choice)
        self.assertIn("reviewed every Friday at two, for half an hour, by Frances", text)
        watch = [d for d in by_kind("review_decision")
                 if d.subject == "Depot 7 reopening conditions"][0]
        self.assertIn(ch12.BOUNDARY, watch.evidence)
        self.assertIn(ch12.BOUNDARY + ".", text)
        self.assertEqual(watch.conditions.split(";")[0], "Owner teodor")
        reports = [d for d in by_kind("reopening_watch_report")]
        self.assertEqual([d.evidence[0] for d in reports[:4]],
                         ["Week 39", "Week 40", "Week 41", "Week 41"])
        self.assertIn("eight weeks, not one", reports[1].choice)
        self.assertIn("eight weeks, not one", text)
        reads = [d.choice for d in by_kind("reopening_watch_read")][:4]
        self.assertEqual(reads, ["Week 39 report accepted", "Week 40 report accepted",
                                 "Week 41 report sent back",
                                 "Week 41 rewritten report accepted"])
        self.assertIn("does wanting to discuss terms mean declining to renegotiate?", text)
        cap = wf.decisions[wf.ch12["capacity_decision"]]
        self.assertEqual(review.owner_and_due(cap), ("frances", 42))
        for x in ("73,000 pallets", "62,000 pallets"):
            self.assertIn(x, text)
            self.assertTrue(any(x in e for e in watch.evidence))

    def test_ch12_03_no_authority_widened_except_through_an_approved_review(self):
        for k, wf in self.runs.items():
            self.assertEqual(authority.audit(wf, "plumbline"), [], k)
            issued = [e for e in tail(wf) if e.type == "mandate_issued"]
            acts = [d for d in wf.decisions.values() if d.kind == "authority_activation"]
            self.assertEqual(len(issued), len(acts), k)
            for e in issued:
                self.assertEqual(e.subject, "plumbline", k)
                self.assertEqual(e.data["issued_by"], "frances", k)
            widened = k[0] in authority.WIDENING and k[1] == "new_responsibility"
            self.assertEqual(bool(issued), widened, k)
            settings = [d for d in wf.decisions.values() if d.kind == "connector_setting"]
            self.assertEqual(len(settings), int(widened), k)

    def test_ch12_04_the_agent_is_never_accountable(self):
        agents = set(self.wf.agents)
        for k, wf in self.runs.items():
            for d in wf.decisions.values():
                self.assertNotIn(d.decided_by, agents, (k, d.decision_id))
            acc = authority.accountability(authority.state(wf, ch12.RID))
            self.assertEqual({x: acc[x] for x in ("tells_client", "withdraws", "corrects",
                                                  "decides_stop")},
                             {"tells_client": "edmund", "withdraws": "platform",
                              "corrects": "hana", "decides_stop": "frances"}, k)
            self.assertEqual(acc["accountable_agent"], authority.NO_AGENT)
            for d in wf.decisions.values():
                if d.kind in ("authority_stop", "posting_withdrawn", "posting_corrected",
                              "client_told"):
                    self.assertIn(d.decided_by, wf.people, k)

    def test_ch12_05_capacity_decision_is_a_separate_record(self):
        for k, wf in self.runs.items():
            cap = wf.decisions[wf.ch12["capacity_decision"]]
            auth = [d for d in wf.decisions.values() if d.subject.split("/")[0] == ch12.RID]
            self.assertTrue(auth, k)
            self.assertNotIn(cap.decision_id, {d.decision_id for d in auth}, k)
            self.assertLess(cap.decided_at, min(d.decided_at for d in auth), k)
            self.assertFalse(any(ch12.RID in x or "portal" in x for x in cap.evidence), k)
            for d in auth:
                self.assertFalse(any(cap.decision_id in x for x in d.evidence), k)
            self.assertEqual(cap.kind, "review_decision")

    def test_ch12_06_measured_weeks_reported_with_windows(self):
        c = ch12.capacity(self.wf)
        for w in range(39, 46):
            self.assertEqual(c["windows"][w], f"Week {w}, Monday 00:00 to Week {w + 1}, "
                                              "Monday 00:00")
            for p in ("hana", "teodor", ch12.ANALYST):
                self.assertEqual(c["rows"][p][w], review.measured(self.wf, p, w)["total"])
        self.assertIn("Chapter 11 printed estimates only", c["label"])
        self.assertEqual(c["estimate_ch11"]["teodor"], 280)

    def test_ch12_07_gleaner_and_the_client_agent_unchanged(self):
        for k, wf in self.runs.items():
            self.assertEqual((wf.agents["gleaner"].status, wf.agents["gleaner"].mandate_version),
                             ("active", 2), k)
            self.assertEqual(conflicts.changes_to(wf, ch10.CLIENT_AGENT,
                                                  wf.ch12["start_events"]), [], k)
            self.assertEqual(wf.agents[ch10.CLIENT_AGENT].owner, "maud")
            gleaner = [e for e in tail(wf) if e.type == "request_ruled"
                       and wf.requests[e.subject].agent_id == "gleaner"]
            self.assertTrue(all(e.data["decision"] == "ALLOW" for e in gleaner), k)

    def test_ch12_08_no_double_counting(self):
        for k, wf in self.runs.items():
            events = [e for e in wf.log if e.type == "effort_logged"]
            self.assertEqual(len(events), len(wf.efforts), k)
            for w in range(39, 46):
                for p in ("hana", "teodor", ch12.ANALYST, "frances", "platform"):
                    m = review.measured(wf, p, w)
                    self.assertEqual(sum(m["by_kind"].values()), m["total"], (k, p, w))
                    self.assertEqual(sum(m["by_agent"].values()), m["total"], (k, p, w))
            watch = [e for e in wf.efforts if e.note.startswith("reopening watch")]
            self.assertEqual({e.person_id for e in watch}, {"teodor"}, k)
            dev = [e for e in wf.efforts if e.category == "development"]
            self.assertTrue(dev and all(not e.agent_id for e in dev), k)

    def test_ch12_09_released_minutes_never_reduce_protected_development(self):
        for k, wf in self.runs.items():
            for w in range(39, 46):
                lo, hi = review.window(w)
                rows = [e for e in wf.efforts if lo <= e.at < hi]
                self.assertEqual(sum(e.minutes for e in rows if e.person_id == "teodor"
                                     and e.note.startswith("reopening watch: first review")),
                                 ch12.WATCH_MINUTES, (k, w))
                self.assertEqual(sorted(e.person_id for e in rows
                                        if e.note.startswith("practice brief review")),
                                 ["frances", "teodor"], (k, w))
            later = [d for d in wf.decisions.values() if d.kind == "capacity_allocation"
                     and d.decided_at > ch12.PLAN_AT]
            self.assertEqual(later, [], k)
            for w in (42, 43, 44, 45):
                self.assertEqual(review.measured(wf, "teodor", w)["total"], 280, (k, w))

    def test_ch12_10_every_combination_deterministic_and_distinct(self):
        hashes = {k: ch12.log_hash(wf) for k, wf in self.runs.items()}
        self.assertEqual(len(set(hashes.values())), len(COMBOS))
        self.assertEqual(ch12.log_hash(ch12.run_chapter12()), hashes[CANON])
        self.assertEqual({k: r["log_hash"] for k, r in self.rows.items()}, hashes)

    def test_ch12_11_self_assessment_never_changes_the_outcome(self):
        keys = ("recorded", "postings", "posted_statuses", "wrong_reaching_client",
                "exposure", "caught", "hana", "teodor", "counted", "plumbline",
                "consequence")
        for d in ch12.DECISION_OPTIONS:
            a, b = self.rows[(d, "current_record")], self.rows[(d, "with_self_assessment")]
            self.assertEqual({x: a[x] for x in keys}, {x: b[x] for x in keys}, d)
            self.assertEqual(b["not_counted"], a["not_counted"] + 1, d)
            self.assertNotEqual(a["log_hash"], b["log_hash"], d)
        for wf in self.runs.values():
            for e in authority.state(wf, ch12.RID)["evidence"].values():
                if e["category"] == "agent_self_assessment":
                    self.assertFalse(e["counts"])

    def test_ch12_12_no_incident_in_the_canonical_run(self):
        types = {e.type for e in tail(self.wf)}
        for t in ("incident_opened", "breach_detected", "agent_status_changed"):
            self.assertNotIn(t, types)
        t = ch12.trial(self.wf)
        self.assertEqual((t["reached_client_wrong"], t["stops"]), ([], []))
        caused = [k for k, r in self.rows.items() if r["wrong_reaching_client"]]
        self.assertEqual(caused, [("widen", "new_responsibility")])

    def test_ch12_13_bypass_is_a_counterfactual_never_an_execution(self):
        for k, r in self.rows.items():
            refused = k[0] in authority.WIDENING and k[1] != "new_responsibility"
            self.assertEqual(bool(r["refused"]), refused, k)
            self.assertEqual(bool(r["counterfactual"]), refused, k)
            if refused:
                self.assertTrue(r["counterfactual"]["label"].startswith("COUNTERFACTUAL"))
                self.assertEqual(r["postings"], 0)
                wf = self.runs[k]
                posts = [x for x in wf.requests.values() if x.task == authority.POST_TASK]
                self.assertEqual(posts, [], k)
        buf = io.StringIO()
        with redirect_stdout(buf):
            ch12_authority.main(["--decision", "widen", "--evidence", "current_record"])
        self.assertIn("COUNTERFACTUAL: what would happen if the controls were bypassed",
                      buf.getvalue())

    def test_ch12_14_posting_only_within_the_authorized_scope(self):
        for k, wf in self.runs.items():
            s = authority.state(wf, ch12.RID)
            d = authority.widening_decision(s)
            for x in s["postings"]:
                self.assertIn(x["workstream"], d["workstreams"], k)
                kinds = {y["kind"] for y in ch12.statuses(x["week"], x["workstream"])
                         if y["id"] in x["statuses"]}
                self.assertFalse(kinds & set(d["excluded"]), k)
        t = ch12.trial(self.wf)
        self.assertTrue(all(x["max_detection_delay"] <= ch12.MAX_DELAY
                            for x in t["postings"]))

    def test_ch12_15_exercise_canonical_output_is_the_results_file(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ch12_authority.main(["--decision", "widen_with_conditions",
                                 "--evidence", "new_responsibility"])
        saved = (ROOT / "results" / "exercise_ch12_authority_canonical.txt").read_text(
            encoding="utf-8")
        self.assertEqual(buf.getvalue(), saved)
