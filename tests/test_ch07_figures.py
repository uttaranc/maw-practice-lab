"""Every figure printed in Chapter 7 comes from the simulation (canonical storyline)."""
import unittest
from pathlib import Path

from maw.core.clock import at, describe
from maw.core.workforce import Workforce
from maw.sim import kellbrook, kellbrook_ch6 as ch6, kellbrook_ch7 as ch7

ROOT = Path(__file__).resolve().parents[1]


def chapter():
    return (ROOT / "manuscript" / "ch07.md").read_text(encoding="utf-8")


class Chapter7Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch7.run_chapter7()
        cls.f = ch7.chapter_figures(cls.wf)
        cls.text = chapter()
        cls.outcomes = {label: ch7.outcome(c) for label, c in ch7.OUTCOME_CHOICES.items()}

    def phrases(self, *items):
        for p in items:
            self.assertIn(p, self.text)

    def test_detection(self):
        f = self.f
        self.assertEqual((f["before"]["with_summary"], f["before"]["briefs"]), (1, 9))
        self.assertEqual((f["after"]["with_summary"], f["after"]["briefs"]), (6, 9))
        self.assertEqual(f["resourcing_since_update"], 60)
        self.assertEqual(ch7.RESOURCE_MINUTES, 10)
        self.assertEqual(f["accepted_first_review"], (18, 18))
        self.assertEqual(describe(ch7.DETECTED_AT), "Week 28, Monday 16:45")
        monday = [x["secondary"] > 0 for x in self.wf.source_checks
                  if x["brief"].startswith("W28-1-") and x["purpose"] == "review"]
        self.assertEqual(monday, [True, True, False])
        for day in (4, 5):
            self.assertEqual(sum(1 for x in self.wf.source_checks if x["brief"].startswith(f"W27-{day}-")
                                 and x["purpose"] == "review" and x["secondary"]), 2)
        c = self.wf.changes["C002"]
        self.assertEqual((c["by"], c["origin"]), ("teodor", "external"))
        self.assertEqual(c["evidence"][0], "Since Thursday: 6 of 9 briefs cite a summary for a key figure")
        self.phrases("At a quarter to five on the second Monday in July", "Of Monday's three, he had "
                     "re-sourced two", "one of his nine briefs had cited a summary", "Since Thursday, six of "
                     "nine had", "He had spent an hour", "of the 18 briefs requested from Thursday to Monday, "
                     "all 18 had been accepted on first review", "in ten minutes",
                     "Teodor, Monday 16:45: 6 of 9 briefs since Thursday, against 1 of 9 before")

    def test_internal_change_the_sheet(self):
        c = self.wf.changes["C001"]
        self.assertEqual((c["origin"], c["kind"], c["by"], c["status"]),
                         ("internal", "objectives", "hana", "released"))
        self.assertEqual(self.f["retests"]["C001"], [(10, 10, 0, 0, True)])
        self.assertEqual(len(kellbrook.GLEANER_TESTS), 10)                 # the Chapter 4 test pack
        self.assertEqual(describe(c["released_at"]), "Week 27, Wednesday 12:00")
        self.assertEqual(self.f["sheet_live_to_update_hours"], 14)
        sheet = self.wf.objectives_sheet("gleaner")
        self.assertEqual([(m.measure_id, m.kind, str(m.threshold), m.reader) for m in sheet.measures],
                         [("G1", "target", "95", "hana"), ("G2", "balancing", "0", "teodor"),
                          ("G3", "limit", "0", "frances")])
        self.assertEqual(self.wf.decisions[c["decision_id"]].decided_by, "frances")
        self.phrases("a target of at least 95 percent of briefs accepted on first review", "All ten passed",
                     "Fourteen hours later, at two on Thursday morning")

    def test_assessment_and_retests(self):
        c, f = self.wf.changes["C002"], self.f
        a = c["assessment"]
        self.assertEqual((a["kind"], a["tasks"], a["mandate_lines"], a["objectives"]),
                         ("model_update", ["draft_brief", "final_recommendation", "research"], [], ["G1", "G2"]))
        self.assertEqual((a["work_cases"], a["pass_mark"], sum(ch7.WORK["before"])), (20, 19, 19))
        self.assertEqual(f["retests"]["C002"], [(10, 10, 9, 20, False), (10, 10, 19, 20, True)])
        self.assertEqual(f["retests"]["C003"], [(10, 10, 19, 20, True)])
        self.assertEqual(f["plumbline_pack"], (5, 5))
        self.assertEqual((ch7.PACK_MINUTES, ch7.PAID), (60, "65.00"))
        self.phrases("Three of Gleaner's tasks were affected", "its test pack passed five of five",
                     "it passed ten of ten", "He took 20 briefs", "in 19 of the 20", "The source pack passed nine of 20",
                     "a paid research request of $65", "in an hour", "The source pack passed 19 of 20",
                     "Test pack 10 of 10; source pack 9 of 20, pass mark 19", "10 of 10 and 19 of 20")

    def test_restriction_and_lookback(self):
        f = self.f
        self.assertEqual(f["restricted_pack"], (9, 10, ["Final recommendation"]))
        self.assertEqual(f["approval"]["revoked"], True)
        self.assertEqual(f["approval"]["refused"],
                         ["Approval revoked by a change of status; fresh authorization required"])
        self.assertEqual(f["lookback"], {"briefs": 9, "minutes": 135, "with_summary": 6, "late_fix": [("hana", 45)]})
        self.assertEqual(ch7.OUTDATED, "W27-5-4")                               # Friday's fifth brief
        self.assertEqual(f["since_update"], {"briefs": 18, "with_summary": 12, "figures": 72,
                                             "summary_figures": 18})
        self.assertEqual(f["mandate_version"], 2)
        self.phrases("she issued version 2 of the mandate", "Nine of the ten cases", "at 15 minutes each",
                     "Six cited a summary", "Friday's fifth brief", "Hana spent 45 minutes",
                     "Across all 18 briefs drafted since the update, 12 had cited a summary for at least one "
                     "key figure, 18 of 72 key figures in all", "Teodor rechecked the nine briefs")

    def test_restoration(self):
        c, f = self.wf.changes["C002"], self.f
        self.assertEqual(describe(c["mitigated_at"]), "Week 28, Tuesday 11:00")
        self.assertEqual(describe(c["restored_at"]), "Week 28, Friday 11:00")
        self.assertEqual(f["restricted_hours"], 72)
        self.assertEqual(f["thursday_after_fix"], {"briefs": 6, "with_summary": 0, "figures": 24,
                                                   "summary_figures": 0})
        self.assertEqual(f["status"], {"gleaner": "active", "plumbline": "active"})
        self.assertEqual(self.wf.refused_restorations, [])
        self.phrases("all six of Thursday's briefs", "None of the 24 key figures", "restricted for 72 hours")

    def test_people_and_laboratory(self):
        o = self.outcomes
        r, acc = o["Restrict, restore on re-test"], o["Accept"]
        self.assertEqual((r["teodor_checking"], acc["teodor_checking"]), (576, 387))
        self.assertEqual(round(r["teodor_checking"] / 60, 1), 9.6)               # nearly ten hours
        self.assertEqual(acc["unverified"], 4)
        self.assertGreater((r["teodor_checking"] - acc["teodor_checking"]) / 60, 3)
        self.assertEqual(o["Restrict, wait"]["teodor_checking"] - r["teodor_checking"], 63)
        self.assertEqual(o["Pause, restore on re-test"]["writing_hours"], 24)
        self.assertEqual(ch6.REWORK, 120)
        self.assertEqual(o["Restrict, restore on word"]["refused_restorations"], 1)
        for row in ch7.assumption_rows():
            self.assertIn(ch7.markdown_row(row), self.text)
        for row in ch7.outcome_rows(o):
            self.assertEqual(len(row), 8)                       # no Status column in print
            self.assertIn(ch7.markdown_row(row), self.text)
        total = {k: v["total_effort"] for k, v in o.items()}
        self.assertEqual(total, {"Accept": "14h 28m", "Restrict, restore on re-test": "18h 17m",
                                 "Restrict, restore on word": "18h 17m", "Restrict, wait": "19h 20m",
                                 "Pause, restore on re-test": "32h 57m"})
        for v in o.values():
            self.assertEqual(v["total_minutes"], v["teodor_checking"] + v["hana_checking"]
                             + v["correction"] + v["writing_hours"] * 60)
        self.phrases("14h 28m", "18h 17m", "19h 20m", "32h 57m")
        self.phrases("576 minutes, against 387", "nearly ten hours", "four briefs", "more than three hours",
                     "24 hours of writing", "another hour of checking each day", "takes 120 minutes")

    def test_status_kept_in_software_and_release_evidence_bound(self):
        self.assertEqual({k: v["status"] for k, v in self.outcomes.items()},
                         {"Accept": "active", "Restrict, restore on re-test": "active",
                          "Restrict, restore on word": "active", "Restrict, wait": "restricted",
                          "Pause, restore on re-test": "active"})
        c1, c2, c3 = (self.wf.changes[k] for k in ("C001", "C002", "C003"))
        for c in (c1, c2, c3):
            self.assertEqual(len(c["assessment"]["authority_pack"]), 10)     # kellbrook.GLEANER_TESTS
        self.assertEqual(c2["assessment"]["work_pack"], list(ch7.SOURCE_PACK))
        self.assertEqual(len(ch7.SOURCE_PACK), 20)
        self.assertEqual(c3["retests"][-1]["configuration"]["candidate"], "C003")
        self.assertEqual(c2["retests"][-1]["configuration"],
                         {"mandate_version": 2, "objectives_version": 1, "config_version": 1,
                          "model_version": "as deployed then C002", "outside_changes": ["C002"],
                          "candidate": ""})
        self.assertEqual(c2["retests"][0]["configuration"]["config_version"], 0)
        self.assertIn("fixed model version", ch7.assumptions()["plumbline_model"])
        refused = ch7.run_chapter7({"restore": "on_word"}).refused_restorations
        self.assertEqual([r for _, r in refused],
                         ["No passing re-test since the change was assessed or mitigated"])

    def test_alternatives_expose_assumptions(self):
        for label, c in ch7.OUTCOME_CHOICES.items():
            a = self.outcomes[label]["assumptions"]
            self.assertEqual(a["mitigation"], dict(ch7.CANONICAL_CHOICES, **c)["mitigation"])
            self.assertIn("pass mark 19", a["source_pack"])
        self.assertEqual(ch7.run_chapter7({"mitigation": "pause"}).storyline, "alternative")
        with self.assertRaises(ValueError):
            ch7.run_chapter7({"mitigation": "ignore"})
        with self.assertRaises(ValueError):
            ch7.run_chapter7({"speed": "fast"})


class Chapter7Record(unittest.TestCase):
    def test_carry_forward_from_chapter6(self):
        before, wf = ch6.run_chapter6(), ch7.run_chapter7()
        n = len(before.log)
        self.assertEqual(wf.log.to_jsonl().splitlines()[:n], before.log.to_jsonl().splitlines())
        self.assertEqual(describe(before.clock.now), "Week 27, Monday 11:06")
        self.assertEqual({a: (x.status, x.mandate_version) for a, x in before.agents.items()},
                         {"gleaner": ("active", 1), "plumbline": ("active", 1)})
        self.assertGreaterEqual(list(wf.log)[n].time, before.clock.now)
        self.assertEqual(wf.storyline, "canonical")

    def test_deterministic_and_replayable(self):
        a, b = ch7.run_chapter7(), ch7.run_chapter7()
        self.assertEqual(a.log.to_jsonl(), b.log.to_jsonl())
        self.assertEqual(Workforce.replay(a.log).snapshot(), a.snapshot())

    def test_the_update_is_not_a_kellbrook_action(self):
        wf = ch7.run_chapter7()
        events = [e for e in wf.log if e.type == "outside_event"]
        self.assertEqual([(e.actor, e.time) for e in events], [("provider", at(27, 4, 2, 0))])
        self.assertNotIn(events[0].actor, wf.people)


if __name__ == "__main__":
    unittest.main()
