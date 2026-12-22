"""Every number in the stories of Chapters 1 to 3 is produced by the simulation and checked here."""
import unittest

from maw.core.clock import at
from maw.core.events import read_jsonl
from maw.core.workforce import Workforce
from maw.modules import delegation, workmap
from maw.sim import kellbrook, kellbrook_part1 as part1


class Chapter1Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = part1.run_part1()
        cls.f = part1.chapter1_figures(cls.wf)

    def test_canonical_storyline(self):
        self.assertEqual(self.wf.storyline, "canonical")
        self.assertTrue(all(e.storyline == "canonical" for e in self.wf.log))

    def test_the_monday_chart(self):
        first = self.wf.issues[0]
        self.assertIn("14 regional managers at 06:00", first["description"])
        self.assertEqual(first["time"], at(1, 1, 9, 40))

    def test_the_list(self):
        f = self.f
        self.assertEqual(f["listed"], 23)
        self.assertEqual(f["listed_by_kind"], {"assistant": 9, "workflow": 9, "agent": 5})
        self.assertEqual((f["kellbrook"], f["client_owned"]), (19, 4))
        self.assertEqual(len(f["unowned_listed"]), 7)
        self.assertEqual(f["reclassified"], 1)
        self.assertEqual(f["by_kind_after_sorting"], {"assistant": 8, "workflow": 9, "agent": 6})
        self.assertEqual(f["unowned_listed_by_kind"]["workflow"], 5)
        self.assertEqual(f["unowned_listed_by_kind"]["agent"], 2)

    def test_the_new_definition_yields_the_sorted_counts(self):
        """Classified by how each entry chooses its actions, not by what starts it."""
        self.assertEqual(self.f["by_test"], {"assistant": 8, "workflow": 9, "agent": 6})
        self.assertEqual(self.f["reclassified_ids"], ["x19"])
        for agent_id in part1.HOW_IT_WORKS:
            self.assertEqual(self.wf.agents[agent_id].kind, part1.test_kind(agent_id), agent_id)

    def test_start_and_oversight_are_separate_fields(self):
        a = self.wf.agents
        self.assertEqual((a["g05"].kind, a["g05"].initiation), ("agent", "person"))      # a person starts an agent
        self.assertEqual((a["g02"].kind, a["g02"].oversight), ("agent", "approval"))     # an agent under approval
        self.assertEqual((a["w03"].kind, a["w03"].initiation), ("workflow", "schedule"))
        self.assertEqual((a["x19"].initiation, a["x19"].oversight), ("event", "none"))
        self.assertEqual(self.f["listed_by_initiation"], {"person": 9, "schedule": 10, "event": 4})
        for agent_id in ("w01", "w05", "w08"):
            self.assertEqual(a[agent_id].oversight, "review")

    def test_gleaner_and_plumbline_remain_agents(self):
        for agent_id, started in (("gleaner", "person"), ("plumbline", "schedule")):
            a = self.wf.agents[agent_id]
            self.assertEqual((a.kind, a.initiation, a.oversight), ("agent", started, "approval"))

    def test_two_could_reach_the_client_and_both_were_unowned(self):
        self.assertEqual(self.f["external_listed"], ["w03", "x19"])
        self.assertTrue(set(self.f["external_listed"]) <= set(self.f["unowned_listed"]))

    def test_imre_built_four_of_the_seven(self):
        self.assertEqual(len(self.f["built_by_imre"]), 4)
        self.assertTrue(set(self.f["built_by_imre"]) <= set(self.f["unowned_listed"]))

    def test_seven_decisions(self):
        self.assertEqual(self.f["owners_named"], ["w01", "w05", "w08"])
        self.assertEqual(self.f["retired"], ["g05", "w02", "w03", "x19"])
        for agent_id in self.f["owners_named"]:
            self.assertEqual((self.wf.agents[agent_id].owner, self.wf.agents[agent_id].reviewer), ("frances", "teodor"))

    def test_register_at_end_of_week_two(self):
        self.assertEqual((self.f["register_total"], self.f["in_use"]), (25, 19))
        self.assertEqual(len(self.f["retired"]), 4)
        self.assertEqual(self.f["proposed"], ["gleaner", "plumbline"])
        self.assertEqual(self.f["unowned_now"], 0)

    def test_mailbox_by_hand(self):
        week = part1.mailbox_minutes(self.wf, at(3, 1), at(4, 1))
        self.assertEqual(week, 125)                       # about two hours a week
        self.assertEqual(sum(part1.MAILBOX_PATTERN) / len(part1.MAILBOX_PATTERN), 25)

    def test_reader_outcome_table(self):
        expected = {
            ("chart", "retire"): (0, 0, 0, 0, 875),
            ("chart", "keep_send"): (7, 0, 1, 0, 875),
            ("chart", "keep_internal"): (0, 7, 0, 105, 875),
            ("inbox", "retire"): (0, 0, 0, 0, 875),
            ("inbox", "keep"): (63, 0, 1, 0, 0),
        }
        for (key, value), row in expected.items():
            c = part1.chapter1_consequences(part1.run_part1({key: value}))
            got = (c["unreviewed_to_client"], c["reviewed_to_client"], len(c["client_issues"]),
                   c["hana_chart_minutes"], c["teodor_mailbox_minutes"])
            self.assertEqual(got, row, (key, value))
        self.assertEqual(workmap.hm(875), "14h 35m")
        self.assertEqual(workmap.hm(105), "1h 45m")
        keep = part1.chapter1_consequences(part1.run_part1({"chart": "keep_send"}))
        self.assertIn("different on-time figures", keep["client_issues"][0])


class Chapter2Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = part1.run_part1()
        cls.f = part1.chapter2_figures(cls.wf)

    def test_edmunds_list(self):
        self.assertEqual((self.f["edmund_list"], self.f["tasks"]), (7, 9))
        self.assertEqual(workmap.hm(self.f["edmund_measured_minutes"]), "30h 20m")

    def test_february_baseline(self):
        self.assertEqual(self.f["timings"], 45)
        self.assertEqual(self.f["brief_timings"], 15)
        self.assertEqual(self.f["brief_baseline"], 80)
        self.assertEqual(self.f["brief_range"], (55, 115))
        self.assertEqual(self.wf.tasks["T2"].baseline_minutes, 240)        # half a day
        self.assertEqual(sorted(part1.TASKS[1][6]), [235, 245])
        self.assertEqual(self.wf.tasks["T7"].baseline_minutes, 25)
        self.assertEqual(workmap.hm(self.f["measured_weekly_minutes"]), "37h 20m")

    def test_assessment_table(self):
        rows = {r["task_id"]: r for r in self.f["rows"]}
        expected = {
            "T1": ("16h 00m", "agent", "agent with review"), "T2": ("4h 00m", "agent with review", "agent with review"),
            "T3": ("6h 00m", "agent with review", "person"), "T4": ("1h 30m", "agent", "agent"),
            "T5": ("6h 00m", "person", "person"), "T6": ("1h 00m", "person", "person"),
            "T7": ("2h 05m", "agent", "person"), "T8": (None, "measure first", "measure first"),
            "T9": ("0h 45m", "person", "person"),
        }
        for task_id, (weekly, recommended, chosen) in expected.items():
            r = rows[task_id]
            self.assertEqual(None if r["weekly_minutes"] is None else workmap.hm(r["weekly_minutes"]), weekly, task_id)
            self.assertEqual((r["recommendation"], r["choice"]), (recommended, chosen), task_id)
        self.assertEqual(rows["T9"]["reason"], "Saves too little time to repay setting up and checking")

    def test_frances_choices(self):
        self.assertEqual(self.f["agreed"], 6)
        self.assertEqual(self.f["overrides"], ["T1", "T3", "T7"])
        self.assertEqual(len(self.f["delegated_tasks"]), 3)
        self.assertEqual(workmap.hm(self.f["delegated_weekly_minutes"]), "21h 30m")

    def test_benchmark_measured_first(self):
        self.assertEqual(part1.BENCHMARK_TIMINGS, ((8, 150), (9, 170)))
        self.assertEqual(self.f["benchmark_baseline"], 160)
        self.assertTrue(self.f["benchmark_judgeable"])
        alt = part1.run_part1({"benchmark": "agent"})
        self.assertFalse(delegation.can_judge(alt.tasks["T8"]))

    def test_reader_outcome_table(self):
        review = part1.brief_projection("agent with review")
        self.assertEqual((review["briefs"], review["checking_minutes"], review["unchecked_failures"]), (120, 48 * 60, 0))
        alone = part1.brief_projection("agent")
        self.assertEqual((alone["checking_minutes"], alone["unchecked_failures"]), (0, 6))
        person = part1.brief_projection("person")
        self.assertEqual(person["briefs"], 53)
        self.assertEqual(workmap.hm(person["analyst_minutes"]), "70h 40m")
        self.assertEqual(150 + 170, 5 * 60 + 20)      # Teodor's time measuring the benchmarking


class Chapter3Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = part1.run_part1()
        cls.f = part1.chapter3_figures(cls.wf)
        cls.draft, cls.draft_flags = part1.first_draft_capacity()

    def test_the_whiteboard(self):
        self.assertEqual((self.f["steps_on_board"], self.f["handoffs"]), (28, 16))
        self.assertEqual(self.f["unowned_on_board"], ["H09", "H14", "H15"])
        self.assertEqual(self.f["status_handoffs"], 5)
        self.assertEqual(self.draft_flags["unowned_handoffs"], ["H09", "H14", "H15"])

    def test_hana_as_first_drawn(self):
        h = self.draft["hana"]
        self.assertEqual((h["nominal"], h["available"]), (45 * 60, 38 * 60))
        self.assertEqual(workmap.hm(h["planned"] - h["review"]), "30h 00m")
        self.assertEqual(workmap.hm(h["review"]), "8h 42m")
        self.assertEqual(workmap.hm(h["planned"]), "38h 42m")
        self.assertEqual(h["headroom"], -42)
        self.assertEqual(workmap.hm(h["nominal"] - h["planned"]), "6h 18m")
        self.assertEqual(self.draft_flags["over_capacity"], ["hana"])
        self.assertEqual(part1.BRIEFS_PER_WEEK_PLAN * part1.REVIEW_MINUTES["hana"], 7 * 60 + 12)

    def test_after_decisions(self):
        h, t = self.f["hana"], self.f["teodor"]
        self.assertEqual(workmap.hm(h["review"]), "6h 00m")
        self.assertEqual(workmap.hm(h["planned"]), "36h 30m")
        self.assertEqual(h["headroom"], 90)
        self.assertEqual(workmap.hm(t["planned"]), "39h 14m")
        self.assertEqual(t["headroom"], 46)
        self.assertEqual(workmap.hm(t["review"]), "2h 24m")
        self.assertEqual(workmap.hm(h["receiving"]), "0h 30m")
        self.assertEqual(workmap.hm(t["receiving"]), "1h 05m")
        self.assertEqual(workmap.hm(h["planned"] - h["review"] - h["receiving"]), "30h 00m")
        self.assertEqual(workmap.hm(t["planned"] - t["review"] - t["receiving"]), "35h 45m")
        self.assertEqual(self.f["flags"], {"unowned_handoffs": [], "over_capacity": []})

    def test_receiving_time_sits_on_the_handoffs(self):
        minutes = {h.handoff_id: (h.receiver, h.minutes) for h in self.wf.handoffs.values() if h.minutes}
        self.assertEqual(minutes, {"H09": ("hana", 30), "H14": ("teodor", 45), "H15": ("teodor", 20)})

    def test_everyone_with_planned_work_is_checked(self):
        """The corrected check raises no flag in the canonical story; the research desk is flagged
        only in the alternative where analysts keep writing every brief by hand."""
        self.assertEqual(self.f["flags"]["over_capacity"], [])
        by_hand = part1.chapter3_figures(part1.run_part1({"briefs": "person"}))
        self.assertEqual(by_hand["flags"]["over_capacity"], ["desk"])

    def test_teodor_as_first_drawn(self):
        t = self.draft["teodor"]
        self.assertEqual((t["nominal"], t["available"]), (45 * 60, 40 * 60))
        self.assertEqual(workmap.hm(t["planned"]), "36h 45m")
        self.assertEqual(workmap.hm(t["planned"] - t["review"]), "35h 45m")
        self.assertEqual(workmap.hm(t["headroom"]), "3h 15m")

    def test_one_brief_in_six(self):
        alloc = self.wf.steps["BRIEF-REVIEW"].allocation
        self.assertEqual(alloc, {"hana": 20 * 18, "teodor": 4 * 21})
        self.assertEqual(workmap.hm(alloc["teodor"]), "1h 24m")

    def test_week_nine(self):
        self.assertEqual([m[0] for m in self.f["missed"]], ["H09"])
        received = [e.subject for e in self.wf.log if e.type == "handoff_received"]
        self.assertEqual(received, ["H09", "H14"])
        self.assertTrue(any(i["subject"] == "H14" and i["raised_by"] == "maud" for i in self.wf.issues))

    def test_reader_outcome_table(self):
        expected = {
            ("reviews", "split"): ("36h 30m", 90, "39h 14m", 46, [], []),
            ("reviews", "hana_all"): ("37h 42m", 18, "37h 50m", 130, [], []),
            ("reviews", "as_drawn"): ("39h 12m", -72, "37h 50m", 130, [], ["hana"]),
            ("planning", "teodor"): ("36h 30m", 90, "39h 14m", 46, [], []),
            ("planning", "hana"): ("37h 15m", 45, "38h 29m", 91, [], []),
            ("planning", "nobody"): ("36h 30m", 90, "38h 29m", 91, ["H14"], []),
        }
        for (key, value), (hp, hh, tp, th, unowned, over) in expected.items():
            f = part1.chapter3_figures(part1.run_part1({key: value}))
            got = (workmap.hm(f["hana"]["planned"]), f["hana"]["headroom"], workmap.hm(f["teodor"]["planned"]),
                   f["teodor"]["headroom"], f["flags"]["unowned_handoffs"], f["flags"]["over_capacity"])
            self.assertEqual(got, (hp, hh, tp, th, unowned, over), (key, value))
        nobody = part1.chapter3_figures(part1.run_part1({"planning": "nobody"}))
        self.assertEqual([m[0] for m in nobody["missed"]], ["H09", "H14"])

    def test_leadership_decision_arithmetic(self):
        """The alternative scenario: Teodor takes half the brief reviews."""
        freed = (20 - 12) * part1.REVIEW_MINUTES["hana"]
        self.assertEqual(workmap.hm(freed), "2h 24m")
        self.assertEqual(workmap.hm(freed + self.f["hana"]["headroom"]), "3h 54m")
        teodor = self.f["teodor"]["planned"] + (12 - 4) * part1.REVIEW_MINUTES["teodor"]
        self.assertEqual(workmap.hm(teodor), "42h 02m")


class CarryForward(unittest.TestCase):
    """Part I decisions are the ones Chapter 4 relies on."""

    @classmethod
    def setUpClass(cls):
        cls.p1 = part1.run_part1()
        cls.ch4 = kellbrook.build_team()

    def test_owner_and_reviewer(self):
        for agent_id in ("gleaner", "plumbline"):
            a, b = self.p1.agents[agent_id], self.ch4.agents[agent_id]
            self.assertEqual((a.owner, a.reviewer), (b.owner, b.reviewer))
            self.assertEqual((a.owner, a.reviewer), ("frances", "hana"))
            self.assertEqual(a.status, "proposed")

    def test_brief_baseline(self):
        self.assertEqual(self.p1.tasks["T1"].baseline_minutes, kellbrook.BASELINE_MINUTES_PER_BRIEF)
        self.assertEqual(self.p1.tasks["T2"].baseline_minutes, 240)

    def test_people_hours(self):
        for pid in ("frances", "hana", "teodor"):
            a, b = self.p1.people[pid], self.ch4.people[pid]
            self.assertEqual((a.nominal_hours, a.available_hours), (b.nominal_hours, b.available_hours))

    def test_one_in_six_matches_chapter4(self):
        wf = kellbrook.run_chapter4()
        reviewers = [e.person_id for e in wf.efforts if e.agent_id == "gleaner" and e.category == "verification"
                     and e.at < at(15, 1)]
        self.assertEqual(reviewers.count("teodor") * 6, len(reviewers))

    def test_february_and_march(self):
        self.assertLess(max(e.time for e in self.p1.log), at(10, 1))   # Part I ends before Week 10


class DeterminismAndReplay(unittest.TestCase):
    def test_deterministic(self):
        for choices in ({}, {"chart": "keep_send", "inbox": "keep", "reviews": "as_drawn", "planning": "nobody"}):
            self.assertEqual(part1.run_part1(choices).log.to_jsonl(), part1.run_part1(choices).log.to_jsonl())

    def test_replay_is_exact(self):
        for choices in ({}, {"chart": "keep_internal", "briefs": "person", "benchmark": "agent"}, {"inbox": "keep"}):
            wf = part1.run_part1(choices)
            rebuilt = Workforce.replay(read_jsonl(wf.log.to_jsonl()))
            self.assertEqual(rebuilt.snapshot(), wf.snapshot())
            self.assertEqual(rebuilt.log.to_jsonl(), wf.log.to_jsonl())

    def test_alternatives_are_marked(self):
        alt = part1.run_part1({"planning": "nobody"})
        self.assertEqual(alt.storyline, "alternative")
        self.assertTrue(all(e.storyline == "alternative" for e in alt.log))
        with self.assertRaises(ValueError):
            part1.run_part1({"chart": "ignore"})

    def test_every_decision_has_a_named_person_and_reason(self):
        wf = part1.run_part1()
        self.assertTrue(all(d.decided_by in wf.people and d.rationale for d in wf.decisions.values()))


if __name__ == "__main__":
    unittest.main()
