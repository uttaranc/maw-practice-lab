"""Every figure printed in Chapter 8 comes from the simulation (canonical storyline)."""
import unittest
from pathlib import Path

from maw.core.clock import describe
from maw.core.workforce import Workforce
from maw.sim import kellbrook, kellbrook_ch7 as ch7, kellbrook_ch8 as ch8

ROOT = Path(__file__).resolve().parents[1]


def chapter():
    return (ROOT / "manuscript" / "ch08.md").read_text(encoding="utf-8")


class Chapter8Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch8.run_chapter8()
        cls.f = ch8.chapter_figures(cls.wf)
        cls.text = chapter()
        cls.outcomes = {label: ch8.outcome(c) for label, c in ch8.OUTCOME_CHOICES.items()}

    def phrases(self, *items):
        for p in items:
            self.assertIn(p, self.text)

    def test_carry_forward_from_chapters_6_and_7(self):
        wf7 = ch7.run_chapter7()
        self.assertEqual(ch8.START, ch7.END)
        self.assertEqual(describe(ch8.START), "Week 29, Monday 12:00")
        self.assertEqual(wf7.agents["plumbline"].status, "active")
        self.assertEqual(wf7.agents["plumbline"].mandate_version, 1)
        self.assertEqual(Workforce.replay(list(self.wf.log)[:len(wf7.log)]).snapshot(), wf7.snapshot())
        q2 = wf7.scorecards[("plumbline", "Q2")]["outcomes"]
        self.assertEqual((q2[0]["value"], q2[1]["status"], q2[1]["owner"], q2[1]["expected_week"]),
                         (9, "not yet measured", "edmund", 28))
        self.assertEqual((self.f["june_complete"], self.f["june_reopened"]), (9, 0))
        self.assertEqual((self.f["june_expected_week"], self.f["june_measured_week"]), (28, 30))
        report = self.wf.outcome_reports[-1]
        self.assertEqual((report["reported_by"], report["confirmed"]), ("edmund", True))
        self.assertIn("fixed model version", ch8.assumptions()["plumbline_model"])
        self.phrases("nine of Harrowmere Freight's milestones complete", "reopened none of them",
                     "two weeks late", "from Week 28 to Week 30", "fixed, approved model version")

    def test_the_error(self):
        f = self.f
        self.assertEqual(describe(ch8.FIELD_CHANGE_AT), "Week 29, Thursday 17:30")
        self.assertEqual(describe(ch8.SUMMARY_AT), "Week 30, Monday 06:05")
        self.assertEqual(describe(ch8.PACK_SENT_AT), "Week 30, Monday 14:00")
        self.assertEqual((describe(ch8.OUTCOME_AT), describe(ch8.SPOTTED_AT)),
                         ("Week 30, Wednesday 10:15", "Week 30, Wednesday 10:40"))
        self.assertEqual((f["week30_complete"], f["steering"], f["wrong_in_pack"]), (14, 5, 3))
        self.assertEqual(len(ch8.WRONG_IN_PACK[:2]), 2)        # two carrier milestones
        self.phrases("at a quarter past ten on Wednesday", "Twenty-five minutes later",
                     "It reported five milestones complete", "Three of the five were not complete",
                     "two of them", "ready at 6:05 on Monday morning", "Of the 14 statuses it "
                     "reported complete, five were steering-pack milestones", "had read all five",
                     "at two o'clock on Monday afternoon", "ended at eleven",
                     "at 5:30 in the evening", "all four wrong statuses")

    def test_classification_and_containment(self):
        f, inc = self.f, self.wf.incidents[self.wf.ch8["incident"]]
        self.assertEqual((f["kind"], f["reached_client"], f["severity"], f["breaches"]),
                         ("performance_failure", True, "high", 0))
        self.assertEqual(describe(inc["opened_at"]), "Week 30, Wednesday 11:15")
        self.assertEqual(describe(inc["status_actions"][0]["time"]), "Week 30, Wednesday 11:30")
        self.assertEqual((f["narrowed"], f["approvals_revoked"]), ("restricted", []))
        self.assertEqual(describe(inc["notices"][0]["time"]), "Week 30, Wednesday 13:00")
        self.assertEqual(describe(inc["classification"]["time"]), "Week 30, Wednesday 15:00")
        self.assertEqual(inc["containment"][0]["owner"], "edmund")
        self.assertEqual(ch8.SUMMARY["suspend"]["teodor_hand"], 240)
        self.assertEqual(describe(ch8.CALL_AT), "Week 31, Monday 08:30")
        self.assertEqual(describe(ch8.CALL_MOVED_TO), "Week 31, Monday 11:00")
        self.phrases("incident record at 11:15", "restricted it at 11:30", "four hours on Monday",
                     "8:30 call", "would move to eleven", "called her at one o'clock",
                     "Thursday at five, in writing", "had none outstanding")

    def test_recovery(self):
        f, inc = self.f, self.wf.incidents[self.wf.ch8["incident"]]
        self.assertEqual((ch8.LOOKBACK_EACH, f["lookback_minutes"], f["wrong_total"]), (6, 84, 4))
        self.assertEqual(describe(ch8.LOOKBACK_AT), "Week 30, Wednesday 14:45")
        self.assertEqual(describe(inc["recovery"]["time"]), "Week 30, Wednesday 15:30")
        self.assertEqual(len(inc["containment"]), 1)            # recovery is its own step
        self.assertEqual(f["pack_hours"], "49 h 30 min")
        self.phrases("took the 14 statuses", "six minutes a status, 84 minutes in all",
                     "by a quarter to three he had found a fourth wrong status",
                     "At three o'clock", "four wrong statuses", "At half past three",
                     "for 49 hours and 30 minutes")

    def test_recovery_verified_and_actions_v02(self):          # C08-01 to C08-03 figures
        f, inc = self.f, self.wf.incidents[self.wf.ch8["incident"]]
        self.assertEqual((f["recovered_by"], f["affected"], f["verified_by"], f["verified"]),
                         ("hana", 2, "teodor", "Week 30, Friday 09:00"))
        self.assertEqual(f["completed"], [("corrective", "platform", "Week 31, Tuesday 12:00")])
        self.assertEqual(f["outstanding"], [("preventive", "platform", 31), ("preventive", "teodor", 31),
                                            ("preventive", "edmund", 31), ("preventive", "hana", 31)])
        self.assertEqual(inc["designated"]["work_pack"], list(ch8.FIELD_PACK))
        self.assertEqual(len(inc["designated"]["authority_pack"]), 5)
        cfg = f["check_configuration"]
        self.assertEqual((cfg["mandate_version"], cfg["config_version"], cfg["candidate"]), (1, 1, ""))
        self.assertEqual(self.outcomes["Restrict, tell after the cause"]["pack_hours"], "75 h")
        for label in ch8.OUTCOME_CHOICES:                        # every row verifies on Friday
            wf = ch8.run_chapter8(ch8.OUTCOME_CHOICES[label])
            self.assertEqual(describe(wf.incidents["INC001"]["recovery_verified"]["time"]),
                             "Week 30, Friday 09:00")

    def test_recovery_and_actions_v02_prose(self):              # needs the v0.2 text
        self.phrases("Teodor verified the recovery on Friday at nine",
                     "the corrective action was completed when the fix went live",
                     "four preventive actions still outstanding",
                     "bound to the configuration that would run",
                     "the full test pack and all six field cases")

    def test_cause_review_and_actions(self):
        f, inc = self.f, self.wf.incidents[self.wf.ch8["incident"]]
        self.assertEqual((f["cause"], inc["cause"]["found_by"]), ("upstream", "teodor"))
        self.assertEqual((describe(ch8.TEODOR_AT), describe(ch8.CAUSE_AT)),
                         ("Week 30, Thursday 11:00", "Week 30, Thursday 15:00"))
        self.assertEqual([k for k, _ in f["actions"]].count("corrective"), 1)
        self.assertEqual(f["preventive"], 4)
        self.assertTrue(all(a["due_week"] == 31 for a in inc["actions"]))
        self.assertEqual(len(ch8.FIELD_PACK), 6)
        r = inc["review"]
        self.assertEqual((r["facilitator"], r["accountable"], len(r["attendees"])), ("julia", "frances", 5))
        self.assertEqual(describe(r["time"]), "Week 31, Tuesday 14:00")
        self.assertEqual((ch8.MINUTES["review"], f["review_minutes"]), (45, 270))
        self.assertEqual((f["notices"], describe(inc["notices"][1]["time"])), (2, "Week 30, Thursday 17:00"))
        self.phrases("At eleven o'clock Teodor", "By three o'clock the platform team", "51 work teams",
                     "one corrective action and four preventive ones", "six field cases",
                     "Tuesday at two", "45 minutes", "At five on Thursday", "two notices to the client")

    def test_restoration(self):
        f, inc = self.f, self.wf.incidents[self.wf.ch8["incident"]]
        self.assertEqual(f["week31_tasks"], [("draft_summary", "ALLOW"), ("publish_internal_summary", "DENY")])
        self.assertEqual(f["blocked_week31"], 1)
        self.assertEqual(ch8.SUMMARY["restrict"], {"hana_read": 90, "ready": (10, 30)})
        c = self.wf.changes["C004"]
        self.assertEqual((c["origin"], c["status"], describe(c["released_at"])),
                         ("internal", "released", "Week 31, Tuesday 12:00"))
        self.assertEqual([(r["authority_passed"], r["authority_cases"], r["work_passed"])
                          for r in c["retests"]], [(5, 5, 6)])
        self.assertEqual(len(kellbrook.PLUMBLINE_TESTS), 5)
        self.assertEqual(describe(inc["closed_at"]), "Week 31, Tuesday 15:00")
        self.assertEqual(f["checks"], [(5, 5, 6, 6)])
        self.assertEqual(describe(inc["checks"][0]["time"]), "Week 31, Wednesday 10:00")
        self.assertEqual((f["restored"], f["narrowed_hours"]), ("Week 31, Wednesday 11:00", "167 h 30 min"))
        self.assertEqual(self.wf.agents["plumbline"].status, "active")
        self.phrases("At 6:05 on Monday", "from nine o'clock", "found the two",
                     "published the summary at 10:30", "five of five on Plumbline's test pack",
                     "six of six on the new field cases", "released it at noon", "Tuesday at three",
                     "On Wednesday at ten", "restored it at eleven", "167 hours and 30 minutes")

    def test_laboratory_tables_match_the_simulation(self):
        for row in ch8.assumption_rows():
            self.assertIn(ch8.markdown_row(row), self.text)
        for row in ch8.outcome_rows(self.outcomes):
            self.assertIn(ch8.markdown_row(row), self.text)
            self.assertEqual(len(row), 8)
        o = self.outcomes
        self.assertEqual([o[k]["total"] for k in o],
                         ["14h 20m", "14h 14m", "14h 14m", "17h 50m", "13h 59m"])
        self.assertEqual([(o[k]["incident"], o[k]["summary"]) for k in o],
                         [(744, 116), (764, 90), (764, 90), (764, 306), (749, 90)])
        self.assertEqual(o["Keep active, tell now"]["wrong_week31"], 2)
        self.assertEqual(o["Suspend, tell now"]["blocked"], 2)
        self.assertEqual(o["Restrict, tell after the cause"]["pack_hours"], "75 h")
        self.assertEqual(o["Restrict, restore on word"]["refused"], "INC001 is still open")
        more = o["Suspend, tell now"]["total_minutes"] - o["Restrict, tell now"]["total_minutes"]
        self.assertEqual(ch7.hours_minutes(more), "3h 36m")
        self.phrases("14h 20m against 14h 14m", "puts 2 wrong statuses into Monday's call",
                     "costs 3h 36m more than restricting", "at 14:06", "the cheapest row, 13h 59m",
                     "for 75 h instead of 49 h 30 min", "refused with the words \"INC001 is still open\"",
                     "6 people at 45 minutes", "measured human effort", "excludes other operational costs")

    def test_effort_columns_do_not_overlap(self):
        tags = {e.note.split(":")[0] for e in self.wf.efforts
                if e.agent_id == "plumbline" and e.at >= ch8.OPENED_AT}
        self.assertEqual(tags, {"incident", "summary"})
        self.assertEqual(self.f["incident_minutes"] + self.f["summary_minutes"], 854)

    def test_determinism_and_replay(self):
        again = ch8.run_chapter8()
        self.assertEqual(again.log.to_jsonl(), self.wf.log.to_jsonl())
        self.assertEqual(Workforce.replay(list(self.wf.log)).snapshot(), self.wf.snapshot())
        self.assertEqual(self.wf.storyline, "canonical")
        alt = ch8.run_chapter8({"status": "suspend"})
        self.assertEqual(alt.storyline, "alternative")
        self.assertEqual(Workforce.replay(list(alt.log)).snapshot(), alt.snapshot())

    def test_alternatives_expose_their_assumptions(self):
        a = ch8.assumptions({"status": "keep", "notice": "after_cause"})
        self.assertEqual((a["status"], a["notice"], a["summary"]["hana_read"]), ("keep", "after_cause", 66))
        self.assertEqual(ch8.assumptions()["lookback_minutes_each"], 6)
        with self.assertRaises(ValueError):
            ch8.run_chapter8({"status": "retire"})
        keep = ch8.run_chapter8({"status": "keep"})
        inc = keep.incidents["INC001"]
        self.assertEqual((inc["status_actions"], inc["status"], keep.agents["plumbline"].status),
                         ([], "closed", "active"))
        self.assertEqual(len(inc["notices"]), 3)

    def test_the_three_kinds_stay_distinct(self):
        self.assertEqual(self.f["kind"], "performance_failure")
        blocked = [r for r in self.wf.blocked_attempts("plumbline")]
        self.assertTrue(blocked)
        self.assertEqual(len(self.wf.incidents), 1)              # the blocked attempt opened none
        self.assertEqual(self.wf.mandate("plumbline").stopping_rule, "suspend_on_breach")
        self.phrases("A **blocked attempt**", "A **performance failure**", "A **breach**",
                     "This was a performance failure, and it had reached the client",
                     "That refusal was a blocked attempt")

    def test_exercise_runs_without_prompts(self):
        from exercises import ch08_incidents as ex
        lines = ex.consequences({"status": "restrict", "notice": "now"})
        self.assertIn("Plumbline back: Wednesday 11:00", lines)
        self.assertIn("Wrong statuses in Monday's call with Maud: 0", lines)
        self.assertIn("Wrong statuses in Monday's call with Maud: 2",
                      ex.consequences({"status": "keep", "notice": "now"}))


if __name__ == "__main__":
    unittest.main()
