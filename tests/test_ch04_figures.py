"""Every number in Chapter 4's story is produced by the simulation and checked here."""
import unittest

from maw.core.clock import at
from maw.modules import exceptions
from maw.sim import kellbrook


class Chapter4Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = kellbrook.run_chapter4()

    def test_canonical_storyline(self):
        self.assertEqual(self.wf.storyline, "canonical")
        self.assertTrue(all(e.storyline == "canonical" for e in self.wf.log))

    def test_plumbline_first_week(self):
        q = exceptions.queue_summary(self.wf, "plumbline", at(11, 1), at(12, 1))
        self.assertEqual(q["items"], 31)
        self.assertEqual(q["by_reason"], {"missing_evidence": 19, "conflicting_sources": 8, "outside_mandate": 4})
        self.assertEqual(q["effort_minutes"], 370)          # about twelve minutes an item
        self.assertEqual(round(q["average_effort"]), 12)
        self.assertEqual(round(q["average_elapsed"] / 60), 9)  # waited about nine hours
        load = exceptions.workload(self.wf, "plumbline", at(11, 1), at(12, 1))
        self.assertEqual(load, {"hana": {"minutes": 370, "out_of_hours": 370}})

    def test_outside_mandate_items_were_blocked_not_breaches(self):
        refused = [rid for rid in self.wf.blocked_attempts("plumbline")]
        self.assertEqual(len(refused), 10)  # 4 + 3 + 2 + 1 over four weeks
        self.assertEqual(self.wf.breaches, [])

    def test_plumbline_month(self):
        load = exceptions.workload(self.wf, "plumbline", at(11, 1), at(15, 1))
        total = sum(row["minutes"] for row in load.values())
        self.assertEqual(total, 1310)                        # about 22 hours
        self.assertEqual(load["hana"]["minutes"], 880)
        self.assertEqual(load["teodor"]["minutes"], 430)

    def test_gleaner_first_month(self):
        r = kellbrook.first_month_review(self.wf)
        self.assertEqual((r["briefs"], r["accepted"]), (120, 114))
        self.assertEqual(r["gross_minutes"], 160 * 60)
        self.assertEqual(r["verification_minutes"], 36 * 60)
        self.assertEqual(r["rework_minutes"], 12 * 60)
        self.assertEqual(r["administration_minutes"], 8 * 60)
        self.assertEqual(r["net_minutes"], 104 * 60)
        self.assertEqual(r["verification_by_person"], {"hana": 29 * 60, "teodor": 7 * 60})
        consumed = (r["gross_minutes"] - r["net_minutes"]) / r["gross_minutes"]
        self.assertEqual(round(consumed * 100), 35)

    def test_each_minute_in_one_category(self):
        cats = {e.category for e in self.wf.efforts}
        self.assertTrue(cats <= {"verification", "rework", "administration", "exception"})

    def test_paid_research_approvals(self):
        self.assertEqual(len(self.wf.approvals), 3)
        self.assertTrue(all(a.used and a.approver == "frances" for a in self.wf.approvals.values()))

    def test_decisions_recorded(self):
        kinds = [(d.kind, d.choice) for d in self.wf.decisions.values()]
        self.assertIn(("widen_authority", "declined"), kinds)
        self.assertEqual(self.wf.agents["plumbline"].status, "active")
        self.assertEqual(self.wf.disclosures, [])


class Alternatives(unittest.TestCase):
    def test_alternative_choices_are_marked_and_change_outcomes(self):
        alt = kellbrook.run_chapter4({"queue": "unchanged", "widen": "yes"})
        self.assertEqual(alt.storyline, "alternative")
        self.assertTrue(all(e.storyline == "alternative" for e in alt.log))
        load = exceptions.workload(alt, "plumbline", at(11, 1), at(15, 1))
        self.assertEqual(load, {"hana": {"minutes": 1310, "out_of_hours": 1310}})
        self.assertEqual(len(alt.disclosures), 1)

    def test_effort_is_the_same_whoever_carries_it(self):
        for queue in kellbrook.QUEUE_OPTIONS:
            wf = kellbrook.run_chapter4({"queue": queue})
            load = exceptions.workload(wf, "plumbline", at(11, 1), at(15, 1))
            self.assertEqual(sum(r["minutes"] for r in load.values()), 1310, queue)

    def test_reader_outcome_table(self):
        """The paper table in the chapter for readers who do not run the exercise."""
        expected = {
            "split": ({"hana": (880, 370), "teodor": (430, 0)}, 5.5),
            "hana_planned": ({"hana": (1310, 370)}, 5.2),
            "unchanged": ({"hana": (1310, 1310)}, 9.7),
        }
        for queue, (people, wait) in expected.items():
            wf = kellbrook.run_chapter4({"queue": queue})
            load = exceptions.workload(wf, "plumbline", at(11, 1), at(15, 1))
            self.assertEqual({p: (r["minutes"], r["out_of_hours"]) for p, r in load.items()}, people, queue)
            items = [i for i in wf.items.values() if at(12, 1) <= i.opened_at < at(15, 1)]
            self.assertEqual(round(sum(i.elapsed_minutes for i in items) / len(items) / 60, 1), wait, queue)
        self.assertEqual(kellbrook.run_chapter4({"widen": "no"}).disclosures, [])
        self.assertEqual(len(kellbrook.run_chapter4({"widen": "yes"}).disclosures), 1)

    def test_deterministic(self):
        for choices in ({}, {"queue": "hana_planned", "widen": "yes"}):
            self.assertEqual(kellbrook.run_chapter4(choices).log.to_jsonl(),
                             kellbrook.run_chapter4(choices).log.to_jsonl())


if __name__ == "__main__":
    unittest.main()
