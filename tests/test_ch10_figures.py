"""Chapter 10: the canonical figures the chapter prints, pinned to the laboratory.

Canonical choices: take the disagreement apart; Gleaner gathers the evidence and Teodor
gives it its first review (author decision 1, MAW-D75). Measured figures come only from the
full Weeks 35 and 36 (Monday 00:00 to Monday 00:00). Estimated figures are labeled as such
and never read as measurements. All figures are fictional.
"""
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from exercises import ch10_disagreement
from maw.sim import kellbrook_ch10 as ch10

ROOT = Path(__file__).resolve().parents[1]
# handling, analysis: Kellbrook minutes by person, Gleaner requests, client minutes (assumed),
# when Kellbrook's note reached Maud, and whether the rate fact was checked.
OPTIONS = {
    ("pass_agent", "teodor"): ({"frances": 45, "teodor": 60}, 0, 0, "Week 35, Wednesday 16:15", False),
    ("pass_agent", "gleaner_then_teodor"): ({"frances": 45, "teodor": 51}, 1, 0,
                                            "Week 35, Wednesday 16:15", False),
    ("pass_agent", "harrowmere_rerun"): ({"frances": 45, "teodor": 60}, 0, 60,
                                         "Week 35, Friday 16:15", True),
    ("pass_agent", "hana"): ({"frances": 45, "hana": 30, "teodor": 30}, 0, 0,
                             "Week 35, Thursday 16:15", False),
    ("back_person", "teodor"): ({"frances": 60, "teodor": 90}, 0, 0, "Week 35, Wednesday 16:30", True),
    ("back_person", "gleaner_then_teodor"): ({"frances": 60, "teodor": 102}, 2, 0,
                                             "Week 35, Thursday 16:30", True),
    ("back_person", "harrowmere_rerun"): ({"frances": 60, "teodor": 90}, 0, 60,
                                          "Week 35, Friday 16:30", True),
    ("back_person", "hana"): ({"frances": 60, "hana": 60, "teodor": 30}, 0, 0,
                              "Week 35, Thursday 16:30", False),
    ("send_both", "teodor"): ({"frances": 50, "teodor": 50}, 0, 0, "Week 35, Wednesday 16:20", False),
    ("send_both", "gleaner_then_teodor"): ({"frances": 50, "teodor": 51}, 1, 0,
                                           "Week 35, Wednesday 16:20", False),
    ("send_both", "harrowmere_rerun"): ({"frances": 50, "teodor": 60}, 0, 60,
                                        "Week 35, Friday 16:20", True),
    ("send_both", "hana"): ({"frances": 50, "hana": 20, "teodor": 30}, 0, 0,
                            "Week 35, Thursday 16:20", False),
    ("take_apart", "teodor"): ({"frances": 90, "teodor": 270}, 0, 0, "Week 35, Thursday 17:00", True),
    ("take_apart", "gleaner_then_teodor"): ({"frances": 90, "teodor": 150}, 4, 0,
                                            "Week 35, Thursday 17:00", True),
    ("take_apart", "harrowmere_rerun"): ({"frances": 90, "teodor": 120}, 0, 180,
                                         "Week 36, Monday 17:00", True),
    ("take_apart", "hana"): ({"frances": 90, "hana": 300, "teodor": 30}, 0, 0,
                             "Week 35, Friday 17:00", True),
}


class Canonical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = ch10.outcome()
        cls.rows = ch10.options()

    def test_the_savings(self):
        self.assertEqual(ch10.saving(62000, "pre"), 1668000)
        self.assertEqual(ch10.saving(62000, "current"), 1389000)
        self.assertEqual(ch10.saving(84000, "current"), 558000)
        self.assertEqual(ch10.saving(84000, "pre"), 936000)
        self.assertEqual(1668000 - 1389000, 279000)

    def test_the_four_part_disagreement(self):
        a = self.o["assess"]
        self.assertEqual({p: s["kind"] for p, s in a.items()},
                         {"P1": "fact", "P2": "assumption", "P3": "objective", "P4": "risk"})
        self.assertTrue(a["P1"]["settled"])
        self.assertEqual((a["P1"]["supports"], a["P1"]["checked_by"], a["P1"]["party"]),
                         ("B", "teodor", True))
        self.assertIn("$1,389,000 a year, not $1,668,000", a["P1"]["result"])
        self.assertEqual(a["P2"]["results"]["A"][:10], "$1,389,000")
        self.assertEqual(a["P2"]["results"]["B"][:8], "$558,000")
        self.assertEqual((a["P2"]["for"], a["P2"]["supported"], a["P2"]["standing"]),
                         ({"A": 2, "B": 1}, "A", "better supported"))
        self.assertEqual((a["P3"]["owner"], a["P3"]["open"]), ("maud", True))
        self.assertEqual({i: (r["class"], r["may_accept"], r["accepted"])
                          for i, r in a["P4"]["items"].items()},
                         {"R1": ("commercial", True, False), "R2": ("commitment", False, False),
                          "R3": ("others", False, False)})

    def test_the_advice(self):
        a = self.o["advice"]
        self.assertEqual((a["id"], a["role"], a["by"]), ("D060", "advice", "frances"))
        self.assertTrue(a["choice"].startswith("Kellbrook's advice: the saving is real but "
                                               "smaller than reported: $1,389,000 a year"))
        self.assertIn("Do not act on the closure until the 4 accounts' contracted delivery "
                      "commitments are renegotiated or the change is approved", a["choice"])
        self.assertEqual(len(a["not_prevailing"]), 2)
        self.assertEqual(len(a["reopen"]), 4)
        self.assertEqual(self.o["ready"], "Week 35, Thursday 14:00")
        self.assertEqual(self.o["reached_at"], "Week 35, Thursday 17:00")
        self.assertEqual(self.o["minutes_before_steering"], 161 * 60)
        self.assertEqual(self.o["hours_after_question"], 31.5)

    def test_the_disagreement_work(self):
        w = self.o["work"]
        self.assertEqual(w["by_week"][35], {"people": {"frances": 90, "teodor": 150},
                                            "agents": {"gleaner": 4}})
        self.assertEqual(w["by_week"][36], {"people": {}, "agents": {}})
        self.assertEqual((w["kellbrook_minutes"], w["gleaner_requests"], w["client_minutes"]),
                         (240, 4, 0))

    def test_capacity_weeks_35_to_37(self):
        c = self.o["capacity"]
        r = c["rows"]
        self.assertEqual({p: r[p]["estimated35"] for p in ("hana", "teodor")},
                         {"hana": 471, "teodor": 385})
        self.assertEqual((c["estimated35_team"], c["planned_team"]), (856, 735))
        self.assertEqual({p: (r[p]["measured"][35], r[p]["disagreement"][35]) for p in r},
                         {"hana": (453, 0), "teodor": (535, 150), "frances": (90, 90)})
        self.assertEqual({p: (r[p]["measured"][36], r[p]["disagreement"][36]) for p in r},
                         {"hana": (471, 0), "teodor": (385, 0), "frances": (0, 0)})
        self.assertEqual(c["team"][35], {"measured": 988, "ordinary": 838, "disagreement": 150})
        self.assertEqual(c["team"][36], {"measured": 856, "ordinary": 856, "disagreement": 0})
        e = c["estimate37"]
        self.assertEqual((e["people"], e["total"], e["team_planned"], e["over"], e["team_over"]),
                         ({"hana": 471, "teodor": 340}, 811, 735, {"teodor": 85}, 76))
        self.assertEqual(c["flagged"], {0: 811, 1: 826, 2: 841, 3: 856})
        self.assertEqual(c["available39"], {"planned": 735, "approved_extra": 0, "available": 735})
        self.assertEqual(c["windows"][35], "Week 35, Monday 00:00 to Week 36, Monday 00:00")

    def test_week37_decisions_and_what_stays_open(self):
        self.assertEqual([(i, k, owner, due) for i, k, _, (owner, due) in self.o["week37"]],
                         [("D063", "review_decision", "teodor", 37), ("D064", "request", "maud", 38),
                          ("D065", "request", "edmund", 38)])
        self.assertEqual(self.o["open_at_end"],
                         [("D064", "request", "maud", 38), ("D065", "request", "edmund", 38),
                          ("INC001-4", "preventive action", "edmund", 38),
                          ("D035-F", "capacity follow-up", "frances", 39),
                          ("MR-gleaner-W39", "mandate review", "frances", 39),
                          ("MR-plumbline-W39", "mandate review", "frances", 39),
                          # v1.0.1 (B2): Gleaner's objectives sheet review is a dated obligation
                          ("OS-gleaner-W39", "objectives sheet review", "frances", 39)])

    def test_edmunds_week35_commitment_is_met(self):
        self.assertEqual(self.o["edmund"],
                         [("D040", "Date agreed with Maud: Harrowmere's project office tells "
                                   "Kellbrook before any tracker field changes, from Week 38",
                           "Owner edmund; due Week 38")])
        self.assertTrue(self.o["inc001_4_open"])

    def test_the_record(self):
        self.assertEqual((self.o["start_events"], self.o["events"]), (2990, 3536))
        self.assertEqual(self.o["log_hash"], CANONICAL_HASH)

    def test_options_table(self):
        got = {(r["handling"], r["analysis"]): (r["people"], r["gleaner_requests"],
                                                r["client_minutes"], r["reached_at"],
                                                r["reached"]["fact"].startswith("checked"))
               for r in self.rows}
        self.assertEqual(got, OPTIONS)
        left = {(r["handling"], r["analysis"]): r["left_for_maud"] for r in self.rows}
        self.assertEqual({k: v for k, v in left.items() if v},
                         {("send_both", "teodor"): 240, ("send_both", "gleaner_then_teodor"): 240,
                          ("send_both", "harrowmere_rerun"): 180, ("send_both", "hana"): 240})
        hana = {r["analysis"]: r["hana_w35"] for r in self.rows if r["handling"] == "take_apart"}
        self.assertEqual(hana["hana"], 753)

    def test_canonical_exercise_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ch10_disagreement.main(["--handling", "take_apart", "--analysis",
                                    "gleaner_then_teodor"])
        path = ROOT / "results" / "exercise_ch10_disagreement_canonical.txt"
        self.assertEqual(buf.getvalue(), path.read_text(encoding="utf-8"))
        self.assertNotIn("correct", buf.getvalue().lower())


# v0.2: the event record now carries each check's outcome, each risk item's named approver
# (or that none is named) and the advice that says so. Same 546 events; no figure changed.
# v0.1 hash: 75e90bb7e3ba0c2ab376b5782566a124777eebd698206793caadc53871b5ffbf
# Part III v1.0.1 (MAW-D98): one Week 35 agenda line now keeps INC001-4's first due week and
# its deferral (B2); no other event changed. v1.0 hash: 5dd536d15219119d7ee7437b4753a48433fe1
CANONICAL_HASH = "f17aedc29235b71341d3a6a36b47c7d813f8a0564e1bbca13c4f53674fee21ba"
