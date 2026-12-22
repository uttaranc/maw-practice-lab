"""Chapter 9: the canonical figures the chapter prints, pinned to the laboratory.

Measured figures come only from the full Weeks 32 and 33 (Monday 00:00 to Monday 00:00);
the Week 32 view shows the last measured window before them, June (Weeks 23 to 25), which
ran under the checking arrangement the Week 26 decision replaced. Projected figures are the
Week 26 projection, changed only by recorded decisions.
"""
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from exercises import ch09_review
from maw.modules import review
from maw.sim import kellbrook_ch9 as ch9

ROOT = Path(__file__).resolve().parents[1]


class Canonical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch9.run_chapter9()
        cls.o = ch9.outcome()
        cls.options = {a: ch9.outcome({"allocation": a}) for a in ch9.ALLOCATION_OPTIONS}

    def test_week32_view_as_frances_sees_it(self):
        v = ch9.week32_figures(self.wf)["view"]
        got = {p: (r["planned"], r["projected"], r["measured"]) for p, r in v["rows"].items()}
        self.assertEqual(got, {"hana": (480, 361, None), "teodor": (255, 325, None),
                               "platform": (480, 90, None)})
        t = v["team"]["projected"]
        self.assertEqual((t["total"], t["planned"], t["planned"] - t["total"]), (686, 735, 49))
        self.assertEqual(325 - 255, 70)
        self.assertEqual(v["flags"], ["projected: team fits, person does not (teodor)"])
        last = v["last_measured"]
        self.assertEqual(last["window"], "Week 23, Monday 12:00 to Week 26, Monday 12:00")
        self.assertEqual({p: (r["measured"], r["planned"]) for p, r in last["rows"].items()},
                         {"hana": (2108, 1440), "teodor": (505, 765), "platform": (270, 1440)})

    def test_week32_dates(self):
        dates = ch9.week32_figures(self.wf)["dates"]
        self.assertEqual([(r["id"], r["owner"], r["due_week"], r["weeks_overdue"]) for r in dates],
                         [("MR-plumbline-W14", "frances", 14, 18), ("MR-gleaner-W30", "frances", 30, 2),
                          ("INC001-2", "platform", 31, 1), ("INC001-3", "teodor", 31, 1),
                          ("INC001-4", "edmund", 31, 1), ("INC001-5", "hana", 31, 1)])

    def test_review_by_agent_shows_only_agents(self):
        lines = ch9.week32_figures(self.wf)["by_agent"]
        self.assertEqual(lines, ["Stuck: 0 open items, 0 missed handoffs",
                                 "Agent gleaner: active, mandate v2, 0 stuck, checking by hana, teodor",
                                 "Agent plumbline: active, mandate v1, 0 stuck, checking by hana, platform"])

    def test_week32_decisions(self):
        rows = [(d["kind"], d["owner"], d["due_week"]) for d in self.o["week32_decisions"]]
        self.assertEqual(rows, [("protected_time", "teodor", 32), ("deferred_decision", "frances", 34),
                                ("review_decision", "frances", 33)])
        d = self.wf.decisions[self.o["week32_decisions"][0]["id"]]
        self.assertIn("Cost: Teodor's weekly practice brief pauses for Weeks 32 and 33", d.evidence)

    def test_measured_weeks_by_person(self):
        L = self.o["load"]["people"]
        self.assertEqual({p: (L[p]["measured"][32], L[p]["measured"][33]) for p in L},
                         {"hana": (381, 441), "teodor": (580, 490), "platform": (120, 90),
                          "frances": (0, 60)})
        self.assertEqual({p: (L[p]["recurring"][32], L[p]["recurring"][33]) for p in L},
                         {"hana": (381, 381), "teodor": (490, 490), "platform": (90, 90),
                          "frances": (0, 0)})
        # On the Week 26 projection's own basis the lab reproduces it exactly.
        self.assertEqual((L["hana"]["projection_basis"][33], L["teodor"]["projection_basis"][33]),
                         (361, 325))
        self.assertEqual(L["teodor"]["by_agent"][33], {"g02": 45, "gleaner": 435, "plumbline": 10})
        k = review.measured(self.wf, "teodor", 33)["by_kind"]
        self.assertEqual(k, {"checking": 360, "coordination": 10, "correction": 120})
        self.assertEqual({w: self.o["load"]["team"][w]["measured"]["total"] for w in (32, 33)},
                         {32: 961, 33: 931})
        self.assertEqual(self.o["load"]["windows"][32], "Week 32, Monday 00:00 to Week 33, Monday 00:00")

    def test_projected_by_week(self):
        L = self.o["load"]["people"]
        self.assertEqual(L["hana"]["projected"], {32: 361, 33: 361, 35: 451})
        self.assertEqual(L["teodor"]["projected"], {32: 415, 33: 325, 35: 220})

    def test_actions_reviews_and_week34(self):
        a = {x["number"]: (x["owner"], x["completed"]) for x in self.o["actions"]}
        self.assertEqual(a[2], ("platform", "Week 32, Tuesday 10:30"))
        self.assertEqual(a[3], ("teodor", "Week 32, Tuesday 11:30"))
        self.assertEqual(a[4], ("edmund", ""))
        self.assertEqual(a[5], ("hana", "Week 33, Thursday 15:00"))
        self.assertEqual(sorted(self.o["mandate_reviews"]),
                         [("gleaner", "confirm version 2", "Next review Week 39"),
                          ("plumbline", "confirm version 1", "Next review Week 39")])
        self.assertEqual([(r["id"], r["times_carried"], r["escalated"]) for r in self.o["agenda34_dates"]],
                         [("INC001-4", 2, True), ("D030", 0, False)])
        self.assertEqual([(d["owner"], d["due_week"]) for d in self.o["week34_decisions"]],
                         [("hana", 35), ("edmund", 35), ("teodor", 34)])
        b = self.o["briefs"][32]
        self.assertEqual((b["drafted"], b["reviewed"], b["accepted_first"], b["returned"]), (30, 30, 29, 1))
        self.assertEqual(self.o["first_brief_turnaround"], 171)

    def test_week34_outcome_for_each_allocation(self):
        want = {  # Hana measured 32/33, Teodor measured 32/33, field cases, escalated, decisions
            "controls_first": ((381, 441), (580, 490), "Week 32, Tuesday 11:30", ["INC001-4"], 3),
            "move_check": ((453, 531), (385, 385), "", ["INC001-3", "INC001-4"], 3),
            "sample_checks": ((381, 441), (145, 55), "Week 32, Tuesday 17:00", ["INC001-4"], 2),
            "defer_benchmarking": ((381, 441), (490, 580), "Week 33, Tuesday 11:30", ["INC001-4"], 2),
        }
        for a, (h, t, field, esc, n) in want.items():
            o = self.options[a]
            L = o["load"]["people"]
            self.assertEqual((L["hana"]["measured"][32], L["hana"]["measured"][33]), h, a)
            self.assertEqual((L["teodor"]["measured"][32], L["teodor"]["measured"][33]), t, a)
            self.assertEqual([x["completed"] for x in o["actions"] if x["number"] == 3], [field], a)
            self.assertEqual([r["id"] for r in o["agenda34_dates"] if r["escalated"]], esc, a)
            self.assertEqual(len(o["week34_decisions"]), n, a)
        s = self.options["sample_checks"]
        self.assertEqual(s["briefs"][32]["unchecked"] + s["briefs"][33]["unchecked"], 20)
        self.assertEqual(s["load"]["people"]["frances"]["measured"], {32: 105, 33: 165})
        self.assertEqual(self.options["move_check"]["first_brief_turnaround"], 1862)
        self.assertEqual(self.options["move_check"]["load"]["people"]["hana"]["recurring"][33], 471)

    def test_exercise_output_matches_the_saved_canonical_file(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ch09_review.main(["--review", "by_person", "--allocation", "controls_first"])
        saved = (ROOT / "results" / "exercise_ch09_review_canonical.txt").read_text(encoding="utf-8")
        self.assertEqual(buf.getvalue(), saved)


if __name__ == "__main__":
    unittest.main()
