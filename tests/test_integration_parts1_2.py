"""Cross-chapter integration tests for Parts I and II (v1.0.1).

Chapter tests check each chapter's own figures. These check that the management system carries
forward from one chapter to the next: capacity baselines, thresholds, authority, incidents,
timeline and decision records, and that the manuscript states what the laboratory produces.
"""
import re
import unittest
from pathlib import Path

from maw.core.clock import at
from maw.sim import kellbrook, kellbrook_ch5 as ch5, kellbrook_ch6 as ch6
from maw.sim import kellbrook_ch7 as ch7, kellbrook_ch8 as ch8
from maw.sim import kellbrook_part1 as part1

ROOT = Path(__file__).resolve().parents[1]
WEEK = 7 * 24 * 60


def text(n):
    return (ROOT / "manuscript" / f"ch0{n}.md").read_text(encoding="utf-8")


def week_of(t):
    return t // WEEK + 1


def _wf(result):
    return result if hasattr(result, "log") else result[0]


class Story(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch3 = part1.chapter3_figures(part1.run_part1())
        cls.runs = {4: _wf(kellbrook.run_chapter4()), 5: _wf(ch5.run_chapter5()),
                    6: _wf(ch6.run_chapter6()), 7: _wf(ch7.run_chapter7()), 8: _wf(ch8.run_chapter8())}
        cls.end = cls.runs[8]


class INT01CapacityContinuity(Story):
    """Chapter 6 (and Chapter 9 after it) reads capacity from the Chapter 3 plan."""

    def carried(self, person):
        r = self.ch3[person]
        return r["planned"] - r["review"] - r["receiving"]

    def test_weekly_agent_time_is_chapter3_available_less_carried(self):
        for person in ("hana", "teodor"):
            r = self.ch3[person]
            self.assertEqual(ch6.AGENT_MINUTES_A_WEEK[person], r["available"] - self.carried(person), person)
        self.assertEqual(ch6.AGENT_MINUTES_A_WEEK["teodor"], 4 * 60 + 15)     # F5-1, Option A

    def test_the_scorecard_uses_the_same_baseline_over_june(self):
        card = self.runs[6].scorecards[("gleaner", ch6.PERIOD)]
        for person, row in card["capacity"]["people"].items():
            self.assertEqual(row["planned"], ch6.AGENT_MINUTES_A_WEEK[person] * len(ch6.JUNE), person)

    def test_baseline_for_chapter9(self):
        """The baseline Part III inherits, in minutes a week."""
        self.assertEqual(ch6.AGENT_MINUTES_A_WEEK, {"hana": 480, "teodor": 255, "platform": 480})


class INT02ThresholdsMatchTheMandate(Story):
    """An objectives sheet may not quietly lower what the mandate already expects."""

    def test_gleaner_sheet_target_equals_mandate_expected_quality(self):
        m = re.search(r"Expected quality \| At least (\d+)% of briefs accepted on first review", text(4))
        self.assertIsNotNone(m)
        sheet = self.end.objectives_sheet("gleaner")
        g1 = [x for x in sheet.measures if x.measure_id == "G1"][0]
        self.assertEqual(str(g1.threshold), m.group(1))
        self.assertIn(f"at least {m.group(1)} percent of briefs accepted on first review", text(7))

    def test_no_threshold_change_without_a_recorded_decision(self):
        sets = [e for e in self.end.log if e.type == "objectives_set"]
        self.assertEqual([e.subject for e in sets], ["plumbline", "gleaner"])   # one sheet each, no silent revision


class INT03AuthorityCarriesForward(Story):
    """Each chapter's story starts exactly where the previous one ended."""

    def test_each_chapter_log_extends_the_previous_one(self):
        for n in (5, 6, 7, 8):
            before = self.runs[n - 1].log.to_jsonl().splitlines()
            after = self.runs[n].log.to_jsonl().splitlines()
            self.assertEqual(after[:len(before)], before, f"Chapter {n} does not continue Chapter {n - 1}")

    def test_end_of_part2_state(self):
        a = self.end.agents
        self.assertEqual((a["gleaner"].status, a["plumbline"].status), ("active", "active"))
        self.assertEqual((a["gleaner"].mandate_version, a["plumbline"].mandate_version), (2, 1))

    def test_status_sequence(self):
        seq = [(e.subject, e.data["status"]) for e in self.end.log if e.type == "agent_status_changed"]
        self.assertEqual(seq, [("gleaner", "active"), ("plumbline", "restricted"), ("plumbline", "active"),
                               ("gleaner", "restricted"), ("gleaner", "active"),
                               ("plumbline", "restricted"), ("plumbline", "active")])


class INT04IncidentClosureAndPreventiveActions(Story):
    def test_closed_with_four_preventive_actions_still_open(self):
        inc = self.end.incidents["INC001"]
        self.assertEqual(inc["status"], "closed")
        corrective = [x for x in inc["actions"] if x["kind"] == "corrective"]
        self.assertTrue(corrective and all(x["completed_by"] for x in corrective))
        open_ = [(x["owner"], x["due_week"]) for x in inc["actions"]
                 if x["kind"] == "preventive" and not x["completed_by"]]
        self.assertEqual(open_, [("platform", 31), ("teodor", 31), ("edmund", 31), ("hana", 31)])
        self.assertEqual(len(inc["outstanding"]), 4)               # named on the closure, not hidden by it

    def test_closure_and_restoration_are_separate_decisions(self):
        inc = self.end.incidents["INC001"]
        self.assertTrue(inc["closed_decision"] and inc["restored_decision"])
        self.assertNotEqual(inc["closed_decision"], inc["restored_decision"])
        self.assertLess(inc["closed_at"], [e.time for e in self.end.log if e.type == "incident_restored"][0])

    def test_field_cases_join_the_standing_pack(self):
        teodor = [x for x in self.end.incidents["INC001"]["actions"] if x["owner"] == "teodor"][0]
        self.assertIn("test pack", teodor["description"])
        self.assertIn("standing test pack", text(8))


class INT05TimelineAndReviewDeadlines(Story):
    def test_events_in_time_order_and_part2_ends_in_week31(self):
        times = [e.time for e in self.end.log]
        self.assertEqual(times, sorted(times))
        self.assertEqual(week_of(times[-1]), 31)

    def test_sheet_reviews_due_by_week31_were_held(self):
        reviews = {(e.subject, week_of(e.time)) for e in self.end.log if e.type == "review_recorded"}
        for e in self.end.log:
            if e.type == "objectives_set" and e.data["review_week"] <= 31:
                self.assertIn((e.subject, e.data["review_week"]), reviews)

    def test_week26_condition_met(self):
        sheet = [e for e in self.end.log if e.type == "objectives_set" and e.subject == "gleaner"][0]
        self.assertLess(sheet.time, at(28, 1, 0, 0))               # "a sheet by Week 28"

    def test_known_overdue_mandate_reviews_are_carried_forward(self):
        """Mandate review weeks already past at the end of Part II. Listed in the Chapter 9 carry-forward
        record; a new one appearing silently fails here."""
        latest = {}
        for e in self.end.log:
            if e.type == "mandate_issued":
                latest[e.subject] = e.data["review_week"]
        self.assertEqual({k: v for k, v in latest.items() if v < 31}, {"gleaner": 30, "plumbline": 14})


class INT06AuthorityChangesNeedADecision(Story):
    def test_every_status_change_has_a_decision_record(self):
        for e in self.end.log:
            if e.type == "agent_status_changed":
                d = self.end.decisions[e.data["decision_id"]]
                self.assertEqual((d.kind, d.subject), ("agent_status", e.subject))
                self.assertTrue(d.rationale)


class INT07WorkloadPlannedAgainstActual(Story):
    def test_fit_is_actual_against_plan(self):
        card = self.runs[6].scorecards[("gleaner", ch6.PERIOD)]
        for person, row in card["capacity"]["people"].items():
            self.assertEqual(row["fits"], row["all_agents"] <= row["planned"], person)
        t = card["capacity"]["people"]["teodor"]
        self.assertEqual((t["planned"], t["all_agents"], t["planned"] - t["all_agents"]), (765, 505, 260))


class INT08ManuscriptMatchesLaboratory(Story):
    def test_chapter3_teodor_carried(self):
        self.assertEqual(self.ch3["teodor"]["available"], 40 * 60)
        self.assertIn("| Work he already carried | 35h 45m | 35h 45m |", text(3))

    def test_chapter6_capacity_table(self):
        card = self.runs[6].scorecards[("gleaner", ch6.PERIOD)]["capacity"]["people"]
        names = {"hana": "Hana", "teodor": "Teodor", "platform": "Platform team"}
        for person, row in card.items():
            line = (f"| {names[person]} | {row['planned']:,} min | {row['all_agents']:,} min | "
                    f"{'Yes' if row['fits'] else 'No'} |")
            self.assertIn(line, text(6))
        self.assertIn("Teodor 4 hours 15 minutes", text(6))

    def test_no_superseded_figures_remain(self):
        self.assertNotIn("1,620 min", text(6))
        self.assertNotIn("at least 90 percent of briefs", text(7))


if __name__ == "__main__":
    unittest.main()
