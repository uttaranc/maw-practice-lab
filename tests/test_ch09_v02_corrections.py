"""Chapter 9 v0.2 corrections (author, December 21): C09-04, C09-05 and the Tool's
three-decision discipline.

C09-04 The unresolved capacity follow-up is shown on the review in either format until it is
closed. The by-agent agenda otherwise stays the teaching example: no load, no other dates.
C09-05 Wednesday's third brief is corrected only after its required first review returns
it. Under the sample, a brief with no first review is held: never returned, never corrected.
Tool: three ordinary decisions at most; a fourth or more only when marked urgent for safety
or compliance, with the reason recorded.
"""
import unittest

from maw.core.clock import at
from maw.core.decisions import record_decision
from maw.modules import review
from maw.modules.incidents import week_of
from maw.sim import kellbrook_ch8 as ch8
from maw.sim import kellbrook_ch9 as ch9


def item(**kw):
    base = {"owner": "frances", "due_week": 32, "choice": "Something decided",
            "rationale": "Because", "evidence": ["What the record shows"]}
    return dict(base, **kw)


class C0904FollowUpVisibleInEitherFormat(unittest.TestCase):
    def setUp(self):
        self.wf = ch9.run_chapter9()                  # by person, controls first
        self.move = [d for d in self.wf.decisions.values() if d.kind == "capacity_allocation"][0]
        self.fid = f"{self.move.decision_id}-F"

    def test_the_capacity_follow_up_is_on_the_by_agent_agenda_until_closed(self):
        for week in (35, 36, 37):
            for by in review.REVIEW_BY:
                a = review.assemble_agenda(self.wf, week, by)
                shown = a["dates"] if by == "person" else a["follow_ups"] + a["escalated"]
                self.assertIn(self.fid, [r["id"] for r in shown], (week, by))
        self.wf.clock.set(at(35, 1, 11, 30))
        r, _ = review.record_review(self.wf, 35, [], by="agent")
        self.assertTrue(any(x.startswith(f"Open until closed, in any format: {self.fid}: measure "
                                         "Weeks 35 and 36") for x in r.evidence))
        self.assertTrue(any("(frances, due Week 37)" in x for x in r.evidence))

    def test_the_by_agent_agenda_still_hides_the_other_dates(self):
        a = review.assemble_agenda(self.wf, 35, "agent")
        self.assertNotIn("dates", a)
        self.assertNotIn("load", a)
        shown = {r["id"] for r in a["follow_ups"] + a["escalated"]}
        hidden = {r["id"] for r in review.obligations(self.wf, 35)} - shown
        self.assertTrue(hidden)                      # open items it does not list
        self.assertEqual({r["kind"] for r in a["follow_ups"]}, {review.FOLLOW_UP})

    def test_a_closed_follow_up_leaves_both_agendas(self):
        # The lab never reaches a week in which nobody is over plan, so the closing record is
        # written directly here (record_owned would refuse it while Teodor is over plan).
        self.wf.clock.set(at(37, 1, 11, 30))
        record_decision(self.wf, "review_decision", "frances", "Capacity decided", "Test only",
                        "frances", [f"Closes {self.fid}"], "Owner frances; due Week 37")
        for by in review.REVIEW_BY:
            a = review.assemble_agenda(self.wf, 37, by)
            shown = a["dates"] if by == "person" else a["follow_ups"] + a["escalated"]
            self.assertNotIn(self.fid, [r["id"] for r in shown], by)

    def test_read_by_agent_the_lab_still_holds_no_mandate_reviews(self):
        wf = ch9.run_chapter9({"review": "by_agent"})
        kinds = {d.kind for d in wf.decisions.values()
                 if week_of(d.decided_at) in (32, 33, 34)}
        self.assertNotIn("mandate_review", kinds)
        self.assertEqual(wf.ch9["agenda34"]["follow_ups"], [])     # no Week 34 decision made


class C0905CorrectionOnlyAfterReview(unittest.TestCase):
    @staticmethod
    def corrected(wf):
        """Brief keys with a logged correction, in the measured weeks."""
        keys = set(ch9._keys(ch9.MEASURED_WEEKS))
        return {k: rows for k, rows in ch9._checks(wf).items()
                if k in keys and any(r["category"] == "rework" for r in rows)}

    def test_under_the_sample_held_briefs_are_never_corrected(self):
        wf = ch9.run_chapter9({"allocation": "sample_checks"})
        held = {k for k, v in ch9.release_status(wf).items() if v == "held"}
        self.assertEqual(sum(k.endswith(f"-3-{ch9.RETURNED}") for k in held), 2)
        self.assertEqual(self.corrected(wf), {})           # nothing held is ever corrected
        self.assertFalse(held & set(self.corrected(wf)))

    def test_elsewhere_the_correction_follows_the_review_that_returned_it(self):
        for allocation in ("controls_first", "move_check", "defer_benchmarking"):
            wf = ch9.run_chapter9({"allocation": allocation})
            status = ch9.release_status(wf)
            fixed = self.corrected(wf)
            self.assertEqual(len(fixed), 2, allocation)
            for key, rows in fixed.items():
                self.assertEqual(status[key], "returned", (allocation, key))
                cats = [r["category"] for r in rows]
                self.assertLess(cats.index("verification"), cats.index("rework"), allocation)

    def test_the_assumption_says_the_correction_needs_the_review(self):
        self.assertIn("once it has had its required first review", ch9.assumptions()["gleaner"])


class ToolUrgentDecisions(unittest.TestCase):
    def setUp(self):
        self.wf = ch8.run_chapter8()
        self.wf.clock.set(at(32, 1, 11, 30))

    def test_ordinary_decisions_stay_capped_at_three(self):
        with self.assertRaises(ValueError):
            review.record_review(self.wf, 32, [item(), item(), item(), item()])
        with self.assertRaises(ValueError):                       # urgent needs a reason...
            review.record_review(self.wf, 32, [item(), item(), item(),
                                               item(urgent="safety")])
        with self.assertRaises(ValueError):                       # ...and a listed one
            review.record_review(self.wf, 32, [item(), item(), item(),
                                               item(urgent="convenience", urgent_rationale="x")])
        self.assertEqual(review.URGENT, ("safety", "compliance"))

    def test_an_urgent_safety_or_compliance_decision_may_be_a_fourth(self):
        r, made = review.record_review(self.wf, 32, [
            item(), item(), item(),
            item(urgent="compliance", choice="Suspend the client mailbox export today",
                 urgent_rationale="A data-handling rule would otherwise be broken this week"),
            item(urgent="safety", urgent_rationale="Cannot wait a week")])
        self.assertEqual(len(made), 5)
        self.assertIn("Urgent compliance decision beyond the three: A data-handling rule would "
                      "otherwise be broken this week", r.evidence)
        self.assertIn("Urgent compliance decision: A data-handling rule would otherwise be "
                      "broken this week", made[3].evidence)
        self.assertFalse(any(x.startswith("Urgent") for x in made[0].evidence))


if __name__ == "__main__":
    unittest.main()
