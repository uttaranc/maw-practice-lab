"""Chapter 14 Part A corrections C14-06 to C14-10 (MAW-D109), and the rulings they apply.

C14-06: Teodor's combined overload is resolved inside Chapter 14. The Procurement review moves
to a qualified reviewer inside that team (an unnamed role) only after that reviewer's capacity
is verified with the existing figures, with a handover; it is refused, and the work restricted,
when no qualified capacity exists. C14-07: no obligation due on or before Week 52 is left open
without a completion or a recorded deferral. C14-08: every parallel-run output that needs
review is assessed. C14-09: extended support is labeled noncompliant: running without a
mandate. C14-10: the two engineering limits are recorded, not fixed.
"""
import os
import unittest

from maw.core import safeguard
from maw.core.decisions import record_decision
from maw.core.model import ALLOW, DENY
from maw.core.workforce import Workforce, add_person
from maw.modules import incidents, mandate, policy, portfolio, registry, review
from maw.sim import kellbrook_ch14 as ch14
from exercises import ch14_portfolio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEOPLE = (("frances", "Frances Arden", "Engagement director", 45, 40),
          ("hana", "Hana Okafor", "Senior consultant", 45, 38),
          ("teodor", "Teodor Corwin", "Analyst", 45, 40),
          ("julia", "Julia Brandt", "Digital practice partner", 45, 4),
          ("ops_team", "Kellbrook operations team", "Team", 45, 40),
          ("ops_reviewer", "The operations team's reviewer", "Reviewer (unnamed role)", 45, 40))


def world():
    """One team's agent reviewed by Teodor, who also carries his home team's plan."""
    wf = Workforce()
    for p in PEOPLE:
        add_person(wf, *p)
    portfolio.add_team(wf, "home", "Harrowmere engagement team", "frances", "julia")
    portfolio.add_team(wf, "ops", "Operations team", "ops_team", "julia")
    registry.list_entry(wf, "gamma", "Gamma", "agent", "Internal drafting", "julia",
                        initiation="person", oversight="review", owner="ops_team",
                        reviewer="teodor")
    mandate.issue_mandate(wf, "gamma", "ops_team", "Internal drafting", {"draft"}, {"ops_data"},
                          {"send_client_email"}, set(), {"ops_team"}, "0", "suspend_on_breach",
                          52, restricted_tasks={"draft"})
    policy.run_test_pack(wf, "gamma", [("permitted", "draft", "ops_data", "0", ALLOW),
                                       ("prohibited", "send_client_email", "ops_data", "0", DENY)],
                         "ops_team")
    portfolio.record_entry(wf, "gamma", "ops", "PM-1", ["ops_data"], "", ["teodor"], False,
                           "julia")
    portfolio.allocate_reviewer(wf, "home", "teodor", 255, 1, "frances", "plan")
    portfolio.allocate_reviewer(wf, "ops", "teodor", 30, 1, "ops_team", "plan")
    wf.clock.advance(60)
    return wf


def transfer(wf, **kw):
    args = dict(team="ops", agent_id="gamma", from_person="teodor", to_person="ops_reviewer",
                minutes=30, from_week=2, decided_by="ops_team", qualification="Qualified",
                rationale="Combined load over capacity")
    args.update(kw)
    return portfolio.transfer_review(wf, **args)


class C1406Unit(unittest.TestCase):
    def test_refused_without_established_capacity(self):
        wf = world()
        n = len(wf.log)
        with self.assertRaises(PermissionError) as e:
            transfer(wf)
        self.assertIn("capacity is not established; restrict the work", str(e.exception))
        self.assertEqual(len(wf.log), n)                     # nothing moved, nothing recorded

    def test_refused_when_the_receiver_would_exceed_capacity(self):
        wf = world()
        portfolio.record_capacity(wf, "ops_reviewer", "ops", 2400, 2380, "ops_team", "basis")
        with self.assertRaises(PermissionError) as e:
            transfer(wf)
        self.assertIn("would carry planned 30, projected 30, measured 30 of 20", str(e.exception))
        self.assertEqual(portfolio._planned(wf, "ops", "teodor", 2), 30)   # overload not moved

    def test_only_the_team_decides_and_records_capacity(self):
        wf = world()
        with self.assertRaises(PermissionError):
            portfolio.record_capacity(wf, "ops_reviewer", "ops", 2400, 2280, "frances", "basis")
        with self.assertRaises(ValueError):
            portfolio.record_capacity(wf, "teodor", "ops", 2400, 2280, "ops_team", "basis")
        portfolio.record_capacity(wf, "ops_reviewer", "ops", 2400, 2280, "ops_team", "basis")
        with self.assertRaises(PermissionError):
            transfer(wf, decided_by="frances")

    def test_a_verified_transfer_with_a_handover_brings_the_giver_within_capacity(self):
        wf = world()
        self.assertEqual(portfolio.reviewer_load(wf, "teodor", 2)["combined"]["planned"], 285)
        portfolio.record_capacity(wf, "ops_reviewer", "ops", 2400, 2280, "ops_team", "basis")
        tid = transfer(wf)
        t = wf.decisions[tid]
        self.assertIn("Verified, ops_reviewer, Week 2: planned 0 to 30, projected 0 to 30, "
                      "measured (no full week measured yet) 0 to 30; each within 120", t.evidence)
        self.assertEqual(portfolio.reviewer_load(wf, "teodor", 1)["combined"]["planned"], 285)
        self.assertEqual(portfolio.reviewer_load(wf, "teodor", 2)["combined"]["planned"], 255)
        self.assertEqual(portfolio.reviewer_load(wf, "ops_reviewer", 2)["combined"]["planned"],
                         30)
        with self.assertRaises(ValueError):
            portfolio.record_handover(wf, tid, [], "ops_team")
        portfolio.record_handover(wf, tid, ["open items"], "ops_team")
        self.assertEqual((portfolio.entry(wf, "gamma")["reviewer"],
                          wf.agents["gamma"].reviewer), (["ops_reviewer"], "ops_reviewer"))
        with self.assertRaises(ValueError):
            portfolio.record_handover(wf, tid, ["again"], "ops_team")


class C1406Record(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch14.run_chapter14()
        cls.r = ch14.reviewer_figures(cls.wf)
        cls.t = ch14.transfer_figures(cls.wf)

    def test_teodor_over_in_week49_and_within_255_after(self):
        t = self.r["teodor"]
        got = {w: tuple(t["weeks"][w]["combined"][k] for k in ("planned", "projected", "measured"))
               for w in ch14.WEEKS}
        self.assertEqual(got, {49: (285, 268, 268), 50: (255, 238, 253), 51: (255, 238, 238),
                               52: (255, 238, 238)})
        self.assertEqual(len(t["weeks"][49]["flags"]), 3)
        self.assertTrue(all(t["weeks"][w]["flags"] == [] for w in (50, 51, 52)))

    def test_the_receiver_is_an_unnamed_procurement_role_within_verified_capacity(self):
        a = self.r[ch14.PROCUREMENT_ANALYST]
        self.assertEqual((a["available_minutes"], a["carried"], a["capacity"]), (2400, 2280, 120))
        got = {w: tuple(a["weeks"][w]["combined"][k] for k in ("planned", "projected", "measured"))
               for w in ch14.WEEKS}
        self.assertEqual(got, {49: (0, 0, 0), 50: (30, 30, 45), 51: (30, 45, 30),
                               52: (30, 30, 30)})
        self.assertTrue(all(a["weeks"][w]["flags"] == [] for w in ch14.WEEKS))
        person = self.wf.people[ch14.PROCUREMENT_ANALYST]
        self.assertEqual(person.name, "The procurement team's senior analyst")

    def test_capacity_verified_before_the_transfer_and_handover_before_the_first_review(self):
        cap = [d for d in self.wf.decisions.values() if d.kind == portfolio.REVIEWER_CAPACITY][0]
        tr = self.wf.decisions[self.t["transfer"]]
        ho = self.wf.decisions[self.t["handover"]]
        self.assertTrue(cap.decided_at < tr.decided_at < ho.decided_at)
        self.assertEqual(tr.decided_by, "procurement_team")
        self.assertIn("Verified, procurement_senior_analyst, Week 50: planned 0 to 30, projected "
                      "0 to 30, measured (Week 48) 0 to 30; each within 120", tr.evidence)
        self.assertIn("teodor after, Week 50: planned 255, projected 238, against 255",
                      tr.evidence)
        first = min(e.at for e in self.wf.efforts if e.person_id == ch14.PROCUREMENT_ANALYST
                    and e.note == "first review of a supplier comparison")
        self.assertLess(ho.decided_at, first)
        self.assertEqual(self.t["pc01_reviewer"], ch14.PROCUREMENT_ANALYST)
        self.assertFalse(any(e.person_id == "teodor" and e.agent_id == "pc01" and
                             e.note.startswith("first review") and e.at >= ch14.HANDOVER_AT
                             for e in self.wf.efforts))

    def test_the_procurement_work_is_not_restricted_and_hana_is_untouched(self):
        self.assertEqual(self.t["restricted"], "")
        self.assertEqual({w: self.r["hana"]["weeks"][w]["combined"]["measured"]
                          for w in ch14.WEEKS}, {49: 471, 50: 471, 51: 471, 52: 471})


class C1407Obligations(unittest.TestCase):
    def assertNoneSilent(self, wf, through=52):
        for r in review.obligations(wf, through + 1, include_closed=True):
            if r["original_due_week"] > through or not r["open"]:
                continue
            self.assertTrue(r.get("deferred") and r["due_week"] > through and r["deferrals"]
                            and r["owner"], f"{r['id']} open with no completion or deferral")

    def test_no_obligation_due_by_week52_is_left_open_silently(self):
        self.assertNoneSilent(ch14.run_chapter14())

    def test_every_combination_keeps_the_rule(self):
        for o, t in ch14.combinations():
            self.assertNoneSilent(ch14.run_chapter14({"retirement": o, "reminders": t}))

    def test_the_named_reviews_are_completed_on_their_dates_by_their_owners(self):
        rows = {r["id"]: r for r in ch14.obligation_status(ch14.run_chapter14())}
        for rid, week, kind in (("DP-teodor-W50", 50, "development_plan_review"),
                                ("MR-gleaner-W52", 52, "mandate_review"),
                                ("OS-gleaner-W52", 52, "objectives_review"),
                                ("MR-plumbline-W52", 52, "mandate_review"),
                                ("OS-plumbline-W52", 52, "objectives_review")):
            r = rows[rid]
            self.assertEqual((r["status"], r["closed_by"], r["closed"][:7]),
                             ("completed", "frances", f"Week {week}"), rid)
            self.assertGreater(r["next_week"], 52, rid)
        wf = ch14.run_chapter14()
        d = wf.decisions[rows["DP-teodor-W50"]["decision"]]
        self.assertIn("Early evidence, not mastery: the record does not show that Teodor's "
                      "judgment is formed", d.evidence)
        g = wf.decisions[rows["OS-gleaner-W52"]["decision"]]
        self.assertIn("Not established: whether G1 is met over a scorecard period measured "
                      "against version 1", g.evidence)


class C1408Parallel(unittest.TestCase):
    def test_outputs_assessed_equal_outputs_requiring_review(self):
        wf = ch14.run_chapter14()
        p = ch14.parallel_figures(wf)
        self.assertEqual((p["scribe_runs"], p["requiring_review"], p["internal_steps"],
                          p["assessed"], p["met"]), (14, 14, 0, 14, 14))
        self.assertEqual(p["by_duty"], {"RT001-1": 6, "RT001-2": 6, "RT001-4": 2})
        self.assertEqual(p["by_week"], {51: 7, 52: 7})
        self.assertEqual(p["assessed"], p["requiring_review"])

    def _run(self, assessed):
        """A replacement makes two deliverables and one internal step in Week 2."""
        wf = world()
        registry.list_entry(wf, "old", "Old agent", "agent", "Notes", "frances",
                            initiation="event", oversight="review", owner="frances",
                            reviewer="hana")
        registry.list_entry(wf, "new", "New agent", "agent", "Notes", "frances",
                            initiation="event", oversight="review", owner="frances",
                            reviewer="frances")
        mandate.issue_mandate(wf, "new", "frances", "Notes", {"draft"}, {"ops_data"},
                              {"send_client_email"}, set(), {"frances"}, "0",
                              "suspend_on_breach", 52, restricted_tasks={"draft"})
        rid = portfolio.open_retirement(wf, "old", "frances", "Support ends", "Week 2")
        duty = portfolio.add_duty(wf, rid, "minutes", "purpose", False, ["hana"], "frances")
        portfolio.decide_duty(wf, rid, duty, "replacement", "new", "frances", "Its own mandate")
        wf.clock.advance(7 * 24 * 60)
        for what in (f"{duty} minutes, meeting 1", f"{duty} minutes, meeting 2", "index rebuilt"):
            registry.ran(wf, "new", what, False)
        portfolio.record_check(wf, rid, 2, assessed, assessed, "frances", "compared")
        return portfolio.outputs_requiring_review(wf, rid, (2,)), \
            portfolio.parallel_results(wf, rid, (2,))[1]

    def test_an_unassessed_output_fails_the_standard_test(self):
        need, test2 = self._run(1)
        self.assertEqual((need["total"], need["internal_steps"]), (2, 1))
        self.assertFalse(test2["passed"])
        self.assertIn("Week 2: 1 assessed of 2 requiring review", test2["detail"])
        need, test2 = self._run(2)
        self.assertTrue(test2["passed"])
        self.assertIn("Internal steps, not deliverables: 1", test2["detail"])


class C1409ExtendedSupport(unittest.TestCase):
    def test_labeled_noncompliant_everywhere_with_costs_kept(self):
        self.assertEqual(ch14.NONCOMPLIANT, "noncompliant: running without a mandate")
        self.assertTrue(ch14.RETIREMENT_OPTIONS["extended_support"].startswith(
            "Noncompliant: running without a mandate"))
        f = ch14.retirement_figures(ch14.run_chapter14({"retirement": "extended_support"}))
        self.assertEqual((f["compliance"], f["mandate_missing"], str(f["fee"]),
                          str(f["total_cost"])), (ch14.NONCOMPLIANT, True, "3600.00", "3850.00"))
        self.assertIn(ch14.NONCOMPLIANT, f["after_the_record"])
        text = "\n".join(ch14_portfolio.report("staged", "cannot_be_established"))
        self.assertIn("extended_support  noncompliant: running without a mandate", text)
        self.assertNotIn("No other option is marked wrong", text)
        alt = "\n".join(ch14_portfolio.report("extended_support", "cannot_be_established"))
        self.assertIn("extended support is noncompliant: running without a mandate", alt)


class C1410KnownLimitations(unittest.TestCase):
    def test_a_no_mandate_agent_breaks_chapter8_incident_closure(self):
        wf = ch14.run_chapter14({"reminders": "not_authorized"})
        with self.assertRaises(AttributeError):
            incidents.required_status(wf, "g01")      # reads mandate.stopping_rule; none exists
        a = ch14.authority_finding(wf)["incident"]
        self.assertEqual((a["status"], a["kind"]), ("open", "unclassified"))

    def test_the_restoration_safeguard_does_not_cover_the_workflow_resume_path(self):
        wf = Workforce()
        for p in PEOPLE:
            add_person(wf, *p)
        registry.list_entry(wf, "w1", "Notes workflow", "workflow", "Copies meeting notes",
                            "frances", initiation="person", oversight="review", owner="frances",
                            reviewer="hana")
        mandate.change_status(wf, "w1", "suspended", "frances", "Paused", ["unsafe"])
        record_decision(wf, safeguard.CENTRAL_RESTRICTION, "CR001", "Restrict w1", "unsafe",
                        "julia", ["Agent: w1"])
        self.assertEqual(safeguard.outstanding(wf, "w1"), ["central restriction CR001"])
        registry.resume(wf, "w1", "frances", "Back", ["handover note"])
        self.assertEqual(wf.agents["w1"].status, "active")   # the limit, recorded not fixed

    def test_both_limits_are_written_down_and_no_universal_claim_is_made(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        part = readme[readme.index("## Known limitations"):]
        self.assertIn("incidents.missing", part)
        self.assertIn("registry.resume", part)
        self.assertNotIn("used on every route back to active", readme)


class Rulings(unittest.TestCase):
    def test_canonical_treatment_is_cannot_be_established_with_no_incident(self):
        wf = ch14.run_chapter14()
        self.assertEqual(ch14.CANONICAL_CHOICES, {"retirement": "staged",
                                                  "reminders": "cannot_be_established"})
        a = ch14.authority_finding(wf)
        self.assertEqual((a["treatment"], a["incident"], a["ruled"]),
                         ("cannot_be_established", None, True))
        self.assertEqual(sorted(wf.incidents), ["INC001"])
        self.assertEqual(a["stopped_at"], ["Week 49, Tuesday 12:10"])
        told = [d for d in wf.decisions.values() if d.kind == "client_told" and d.subject == "g01"]
        self.assertEqual([line for line in told[0].evidence if line.startswith("Recipient")],
                         ["Recipient: maud"])
        self.assertEqual(wf.decisions[a["evidence_preserved"]].kind, "evidence_preserved")
        d = wf.decisions[a["deficiency"]["id"]]
        self.assertEqual((d.kind, d.decided_by), ("governance_deficiency", "frances"))
        self.assertIn("with no mandate, and its external sending had no authorization evidence",
                      d.choice)
        self.assertNotIn("incident_opened", [e.type for e in wf.log
                                             if e.seq > wf.ch14["start_events"]])

    def test_no_provisional_label_remains(self):
        for path in (("maw", "sim", "kellbrook_ch14.py"), ("exercises", "ch14_portfolio.py"),
                     ("results", "exercise_ch14_portfolio_canonical.txt")):
            with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
                self.assertNotIn("PROVISIONAL", f.read(), path)
        self.assertFalse(hasattr(ch14, "PROVISIONAL"))
        self.assertIn("not_authorized", ch14.REMINDER_TREATMENTS)


if __name__ == "__main__":
    unittest.main()
