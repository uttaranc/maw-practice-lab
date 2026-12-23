"""Chapter 9: every number the chapter prints is produced by the laboratory (CH09-08).

Each test reads the figure from the canonical run (review by person, controls first) or
from the alternative named, and checks that the chapter prints the same figure. Figures
from the cited studies (Notes) are not laboratory figures and are not tested here.
"""
import unittest
from pathlib import Path

from maw.core.clock import describe
from maw.modules import review
from maw.sim import kellbrook_ch6 as ch6
from maw.sim import kellbrook_ch7 as ch7
from maw.sim import kellbrook_ch9 as ch9

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch09.md").read_text(encoding="utf-8")


def pct(part, whole):
    return round(100 * part / whole, 1)


class ProseFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch9.run_chapter9()
        cls.o = ch9.outcome()
        cls.L = cls.o["load"]["people"]
        cls.alt = {a: ch9.outcome({"allocation": a}) for a in ch9.ALLOCATION_OPTIONS}
        cls.by_agent = ch9.outcome({"review": "by_agent"})

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_three_figures_for_teodor(self):
        plan, proj = review.PLANNED["teodor"], review.PROJECTION_BASE["teodor"]
        m = self.L["teodor"]["measured"]
        self.assertEqual((plan, proj, m[32], m[33]), (255, 325, 580, 490))
        self.assertEqual([pct(x, plan) for x in (proj, m[32], m[33])], [127.5, 227.5, 192.2])
        self.assertEqual(self.L["teodor"]["one_off"][32], 90)
        self.assertEqual(round(100 * (self.L["teodor"]["recurring"][33] - plan) / plan), 92)
        self.printed("255 minutes a week", "325 minutes a week, 127.5 percent",
                     # v1.0.1 (S4): the measured weeks are printed where Frances has them (L111)
                     "Add them to 325 and you have 490, his recurring week",
                     "and you have Week 32's 580",
                     "so Frances would not have one under the new split for two weeks",
                     "92 percent more than his plan")

    def test_week32_view_table(self):
        v = self.wf.ch9["view32"]["rows"]
        got = {p: (v[p]["planned"], v[p]["projected"]) for p in ("hana", "teodor", "platform")}
        self.assertEqual(got, {"hana": (480, 361), "teodor": (255, 325), "platform": (480, 90)})
        self.assertEqual((480 - 361, 325 - 255, 735 - 686, 480 - 90), (119, 70, 49, 390))
        self.printed("| Hana | 480 | 361 | 119 to spare |", "| Teodor | 255 | 325 | 70 over |",
                     "| Hana and Teodor together | 735 | 686 | 49 to spare |",
                     "| Platform team | 480 | 90 | 390 to spare |")

    def test_week32_dates_table(self):
        rows = {r["id"]: r for r in ch9.week32_figures(self.wf)["dates"]}
        self.assertEqual((rows["MR-plumbline-W14"]["due_week"], rows["MR-plumbline-W14"]["weeks_overdue"]),
                         (14, 18))
        self.assertEqual((rows["MR-gleaner-W30"]["due_week"], rows["MR-gleaner-W30"]["weeks_overdue"]),
                         (30, 2))
        for n in (2, 3, 4, 5):
            self.assertEqual((rows[f"INC001-{n}"]["due_week"], rows[f"INC001-{n}"]["weeks_overdue"]), (31, 1))
        self.printed("| Frances | Week 14 | 18 weeks |", "| Frances | Week 30 | 2 weeks |")
        self.assertEqual(CHAPTER.count("| Week 31 | 1 week |"), 4)

    def test_the_ordinary_week(self):
        self.assertEqual(len(ch6.REQUEST_TIMES), 6)
        self.assertEqual(ch6.REQUEST_TIMES[0], (13, 0))
        self.assertEqual((ch7.TEODOR_MINUTES, ch7.HANA_MINUTES), (21, 18))
        self.assertEqual((ch9.TEODOR_FROM, ch9.HANA_FROM), ((15, 30), (9, 0)))
        self.assertEqual((ch9.REWORK, ch9.PLANNING_READ_MINUTES), (120, 45))
        self.assertEqual(ch9.MOVED_SLOT, {"weekday": (9, 54), "monday": (11, 6)})
        self.printed("at 21 minutes each", "at 18 minutes each", "which took 45 minutes",
                     "from nine to six minutes to ten", "until six minutes past eleven")

    def test_options_and_week32_decisions(self):
        move = review.MOVABLE["first_afternoon_check"]
        self.assertEqual((move["units"] * move["minutes"]["teodor"], move["units"] * move["minutes"]["hana"]),
                         (105, 90))
        self.assertEqual([(d["owner"], d["due_week"]) for d in self.o["week32_decisions"]],
                         [("teodor", 32), ("frances", 34), ("frances", 33)])
        self.printed("about 105 minutes a week off Teodor and adding 90")

    def test_preventive_actions_and_field_cases(self):
        a = {x["number"]: x for x in self.o["actions"]}
        self.assertEqual(a[2]["completed"], "Week 32, Tuesday 10:30")
        self.assertEqual(a[3]["completed"], "Week 32, Tuesday 11:30")
        self.assertIn("authority 5 of 5, field cases 6 of 6", a[3]["evidence"])
        self.assertEqual(a[5]["completed"], "Week 33, Thursday 15:00")
        self.assertEqual((ch9.FIELD_CASES_MINUTES, ch9.PROTECTED_SLOT), (90, (2, 10, 0)))
        self.assertEqual(ch9.HANA_MINUTES, 60)
        self.printed("five of five on authority, six of six on the field cases",
                     "closed its action at half past ten", "closed her action at three")

    def test_mandate_reviews(self):
        d = {x.subject: x for x in self.wf.decisions.values() if x.kind == "mandate_review"}
        self.assertEqual(describe(d["gleaner"].decided_at), "Week 33, Tuesday 14:00")
        self.assertEqual(describe(d["plumbline"].decided_at), "Week 33, Tuesday 14:30")
        self.assertEqual(ch9.MANDATE_REVIEW_MINUTES, 30)
        self.assertIn("Week 32: 30 briefs; 30 first reviews, 29 accepted, 1 returned", d["gleaner"].evidence)
        self.assertIn("Summaries published since restoration: 2", d["plumbline"].evidence)
        self.assertEqual({x.conditions for x in d.values()}, {"Next review Week 39"})
        self.printed("30 briefs, all 30 given a first review, 29 accepted and one returned",
                     "the two summaries it had published", "next review for Week 39")

    def test_week33_review(self):
        lines = [x for x in self.wf.decisions["D032"].evidence]
        self.assertTrue(any("last measured 580 of 255" in x for x in lines))
        carried = [x.split(":")[0] for x in lines if "carried 1" in x]
        self.assertEqual(carried, ["MR-plumbline-W14", "MR-gleaner-W30", "INC001-4", "INC001-5"])
        self.printed("580 minutes of agent work against a plan of 255")

    def test_measured_table(self):
        L, team = self.L, self.o["load"]["team"]
        self.assertEqual((L["hana"]["measured"][32], L["hana"]["measured"][33], L["hana"]["recurring"][33]),
                         (381, 441, 381))
        self.assertEqual((L["teodor"]["measured"][32], L["teodor"]["measured"][33],
                          L["teodor"]["recurring"][33]), (580, 490, 490))
        self.assertEqual((team[32]["measured"]["total"], team[33]["measured"]["total"]), (961, 931))
        self.assertEqual(L["hana"]["recurring"][33] + L["teodor"]["recurring"][33], 871)
        self.assertEqual(L["teodor"]["projected"][32], 415)
        self.assertEqual(L["hana"]["one_off"][33], 60)
        self.printed("| Hana | 480 | 361 | 381 | 441 | 381 |", "| Teodor | 255 | 325 | 580 | 490 | 490 |",
                     "| Hana and Teodor together | 735 | 686 | 961 | 931 | 871 |", "was 415")

    def test_what_the_projection_left_out(self):
        L = self.L["teodor"]
        self.assertEqual(L["projection_basis"][33], 325)
        k = review.measured(self.wf, "teodor", 33)["by_kind"]
        self.assertEqual(k["correction"], 120)
        self.assertEqual(L["by_agent"][33]["g02"], 45)
        self.assertEqual(325 + 120 + 45, L["recurring"][33])
        self.assertEqual(L["recurring"][33] + L["one_off"][32], L["measured"][32])
        self.assertEqual(review.PLANNED["hana"] - self.L["hana"]["recurring"][33], 99)
        coordination = [e for e in self.wf.efforts if e.person_id == "hana" and e.category == "coordination"
                        and review.window(33)[0] <= e.at < review.window(33)[1]]
        self.assertEqual(sum(e.minutes for e in coordination), 20)
        self.printed("Add them to 325 and you have 490", "leaving 99 to spare rather than 119")

    def test_week34_decisions_and_estimate(self):
        self.assertEqual([(d["owner"], d["due_week"]) for d in self.o["week34_decisions"]],
                         [("hana", 35), ("edmund", 35), ("teodor", 34)])
        e = self.o["estimate35"]
        self.assertEqual((e["hana"], e["teodor"], sum(e.values())), (471, 385, 856))
        self.assertEqual((480 - 471, 385 - 255, 856 - 735), (9, 130, 121))
        self.assertEqual([r["times_carried"] for r in self.o["agenda34_dates"] if r["id"] == "INC001-4"], [2])
        self.assertEqual(self.o["follow_ups"][0][2:], ("frances", 37))
        self.printed("for 471 of her 480", "only nine minutes left within her own plan", "Teodor 385 of 255, still 130",
                     "856 of 735, 121 over", "measure Weeks 35 and 36, then decide in Week 37")

    def test_laboratory_tables(self):
        want = {"controls_first": ((580, 490), (381, 441), "Week 32, Tuesday 11:30", 0, (385, 471)),
                "move_check": ((385, 385), (453, 531), "", 0, (385, 471)),
                "sample_checks": ((145, 55), (381, 441), "Week 32, Tuesday 17:00", 20, (370, 381)),
                "defer_benchmarking": ((490, 580), (381, 441), "Week 33, Tuesday 11:30", 0, (490, 381))}
        for a, (t, h, field, held, est) in want.items():
            o = self.alt[a]
            L = o["load"]["people"]
            self.assertEqual((L["teodor"]["measured"][32], L["teodor"]["measured"][33]), t, a)
            self.assertEqual((L["hana"]["measured"][32], L["hana"]["measured"][33]), h, a)
            self.assertEqual([x["completed"] for x in o["actions"] if x["number"] == 3], [field], a)
            self.assertEqual(o["held"], held, a)
            self.assertEqual((o["estimate35"]["teodor"], o["estimate35"]["hana"]), est, a)
        self.assertEqual([r["id"] for r in self.alt["move_check"]["agenda34_dates"] if r["escalated"]],
                         ["INC001-3", "INC001-4"])
        s = self.alt["sample_checks"]
        self.assertEqual(s["load"]["people"]["frances"]["measured"], {32: 105, 33: 165})
        self.assertEqual((s["g1"]["accepted"], s["g1"]["reviewed"], s["g1"]["held"]), (40, 40, 20))
        self.assertEqual(sum(s["briefs"][w]["unchecked_matching_returned_pattern"] for w in (32, 33)), 2)
        self.assertEqual(self.alt["move_check"]["load"]["people"]["hana"]["recurring"][33], 471)
        self.assertEqual((self.o["first_brief_turnaround"], self.alt["move_check"]["first_brief_turnaround"]),
                         (171, 1862))
        self.printed("| Controls first | 580 / 490 | 381 / 441 | Week 32, Tuesday 11:30 | 0 | 385 / 471 |",
                     "| Move one check now | 385 / 385 | 453 / 531 | Not done | 0 | 385 / 471 |",
                     "| Check a sample | 145 / 55 | 381 / 441 | Week 32, Tuesday 17:00 | 20, held | 370 / 381 |",
                     "| Ask Edmund | 490 / 580 | 381 / 441 | Week 33, Tuesday 11:30 | 0 | 490 / 381 |",
                     "1,862 minutes on average instead of 171", "40 of 40", "105 and 165 minutes")

    def test_author_rulings_on_wording(self):
        self.assertEqual(CHAPTER.count("A projection shows the work we have accounted for. "
                                       "Measurement can reveal the work we have overlooked."), 1)
        self.assertNotIn("No choice is free", CHAPTER)

    def test_read_by_agent(self):
        o = self.by_agent
        self.assertEqual(o["mandate_reviews"], [])
        self.assertEqual(o["week34_decisions"], [])
        self.assertEqual([r[0] for r in o["open_at_week34"] if r[5]],
                         ["MR-plumbline-W14", "MR-gleaner-W30", "INC001-4"])


if __name__ == "__main__":
    unittest.main()
