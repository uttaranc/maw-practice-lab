"""Chapter 15 figures, pinned from the laboratory (Part A, no prose). Fictional throughout.

Nothing printed in prose is pinned here: the day-90 decision is the author's, and the default
used by the exercise is PROVISIONAL. These pins hold the laboratory steady for that choice.
"""
import unittest
from decimal import Decimal

from maw.core.clock import at, describe
from maw.modules import portfolio, review, simulation
from maw.sim import kellbrook_ch15 as ch15

HASHES = {   # the record through the end of Week 65, before any day-90 decision
    "as_told": (9008, "5a7b93aa3276da15b6e089e2dc778c8269aafc1acb7e849af81c42c4d05eba47"),
    "late_files": (9315, "31c298397f13f67ae57a8ef3e25b1f6e46e6a2c5e0d024f0b6c0dd56799a256c"),
    "busy_february": (9018, "6448d5d622232934d0f5fc6ef0391ffbd1f0f941847515ddb646a9457af3cf65"),
}
PROVISIONAL_HASH = (9009, "3acf21cb5b04f55810fa33ba0ac2024c6e40877f969bb236d0b841415cf541c0")


class Calendar(unittest.TestCase):
    def test_january_label(self):
        got = {w: ch15.label(w) for w in (52, 53, 57, 58, 61, 62, 65, 66)}
        self.assertEqual(got, {52: "Week 52", 53: "Week 53 (January)", 57: "Week 57 (January)",
                               58: "Week 58 (February)", 61: "Week 61 (February)",
                               62: "Week 62 (March)", 65: "Week 65 (March)", 66: "Week 66"})

    def test_checkpoints_and_no_clock_change(self):
        self.assertEqual([ch15.checkpoint(w) for w in (57, 61, 65, 58)], [30, 60, 90, None])
        self.assertEqual(describe(at(53, 1)), "Week 53, Monday 00:00")
        self.assertEqual(describe(ch15.DAY90_AT), "Week 65, Friday 15:00")
        self.assertEqual(ch15.START, at(53, 1))

    def test_new_years_day_no_work(self):
        wf = ch15.cached_run()
        self.assertFalse([e for e in wf.efforts if at(53, 1) <= e.at < at(53, 2)])


class Records(unittest.TestCase):
    def test_three_named_worlds_each_pinned(self):
        for w, (n, h) in HASHES.items():
            wf = ch15.cached_run(w)
            self.assertEqual((len(wf.log), ch15.log_hash(wf)), (n, h), w)

    def test_the_provisional_default_is_labeled_and_pinned(self):
        wf = ch15.cached_run(day90=ch15.PROVISIONAL_DAY90)
        self.assertEqual((len(wf.log), ch15.log_hash(wf)), PROVISIONAL_HASH)
        d = [x for x in wf.decisions.values() if x.kind == simulation.DAY90][0]
        self.assertIn("PROVISIONAL", d.rationale)
        self.assertIn("PROVISIONAL", ch15.PROVISIONAL)

    def test_canonical_storyline(self):
        self.assertEqual(ch15.cached_run().storyline, "canonical")
        self.assertEqual(ch15.cached_run("late_files").storyline, "alternative")


class Baseline(unittest.TestCase):
    def test_hand_timings(self):
        wf = ch15.cached_run()
        got = {t: (x.timings, x.baseline_minutes, x.weekly_volume) for t, x in wf.tasks.items()}
        self.assertEqual(got, {"visit_writeup": (12, 50.0, 6), "trading_pack": (2, 240.0, 1),
                               "store_answer": (45, 12.0, 25)})


class Capacity(unittest.TestCase):
    def test_recorded_capacities(self):
        wf = ch15.cached_run("busy_february")
        got = {p: [portfolio.capacity_of(wf, p, w)[0] for w in (53, 54, 58, 61, 62)]
               for p in ch15.PEOPLE}
        self.assertEqual(got, {"hana": [120] * 5,
                               ch15.SENIOR: [None, 480, 180, 180, 480],
                               ch15.SECOND: [None, 420, 420, 420, 420]})

    def test_measured_by_person_as_told(self):
        wf = ch15.cached_run()
        got = {p: [review.measured(wf, p, w)["total"] for w in (56, 59, 60, 64)]
               for p in ch15.PEOPLE}
        self.assertEqual(got, {"hana": [45, 80, 50, 60], ch15.SENIOR: [144, 194, 164, 164],
                               ch15.SECOND: [166, 281, 156, 156]})


class EveningQueue(unittest.TestCase):
    def test_week59(self):
        e = ch15.evening_figures(ch15.cached_run())
        self.assertEqual((e["who"], e["items"], e["minutes"], e["out_of_hours"], e["from"],
                          e["to"], e["measured"], e["capacity"]),
                         (ch15.SECOND, 6, 60, 60, "Week 59, Thursday 21:10",
                          "Week 59, Thursday 22:10", 281, 420))
        self.assertEqual(set(e["after"].values()), {0})
        self.assertEqual(e["findings"][0][1:3], ("unexpected overload corrected promptly",
                                                 "effective management"))
        self.assertTrue(e["corrections"][0][1].startswith("A fixed afternoon slot"))

    def test_turnaround(self):
        self.assertEqual(ch15.evening_figures(ch15.cached_run())["turnaround"],
                         {"Weeks 57 to 59": 764, "Weeks 60 to 64": 685})


class Reading(unittest.TestCase):
    NET = {"as_told": {"rt01": "0.327", "rt02": "0.692", "rt03": "0.357"},
           "late_files": {"rt01": "0.127", "rt02": "-3.229", "rt03": "-0.304"},
           "busy_february": {"rt01": "0.327", "rt02": "0.664", "rt03": "0.341"}}
    SUPPORTED = {"as_told": {"rt01": {"adjust"}, "rt02": {"adjust", "scale"},
                             "rt03": {"adjust"}},
                 "late_files": {"rt01": {"stop"}, "rt02": {"stop"}, "rt03": {"stop"}},
                 "busy_february": {"rt01": {"adjust"}, "rt02": {"adjust"}, "rt03": {"adjust"}}}

    def test_net_shares_and_supported_sets(self):
        for w in ch15.WORLDS:
            r = ch15.day90_reading(ch15.cached_run(w))
            self.assertEqual({a: str(v["values"]["net_share"]) for a, v in r["agents"].items()},
                             self.NET[w], w)
            self.assertEqual({a: v["supported"] for a, v in r["agents"].items()},
                             self.SUPPORTED[w], w)

    def test_why_scale_is_blocked_in_busy_february(self):
        r = ch15.day90_reading(ch15.cached_run("busy_february"))["agents"][ch15.PACK]
        blocked = {x["reads"] for x in r["lines"] if x["role"] == "scale" and x["state"] !=
                   "met"}
        self.assertEqual(blocked, {"quality_missed", "scaled_load_fits"})

    def test_day30_checking_shares(self):
        got = {a: d["share"] for a, d in ch15.cached_run().ch15["day30"].items()}
        self.assertEqual(got, {"rt01": {ch15.SECOND: "60", ch15.SENIOR: "40"},
                               "rt02": {ch15.SENIOR: "100"},
                               "rt03": {ch15.SECOND: "60", ch15.SENIOR: "40"}})


class Options(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = {w: ch15.options(w) for w in ("as_told", "late_files")}

    def test_stop_is_carried_out_as_a_retirement_with_no_holds(self):
        for w, o in self.o.items():
            self.assertEqual(set(o["stop"]["statuses"].values()), {"retired"}, w)
            self.assertEqual({a: h for a, h in o["stop"]["holds"].items()},
                             {a: [] for a in ch15.AGENTS}, w)

    def test_retirement_minutes_and_returning_work(self):
        s = self.o["as_told"]["stop"]
        self.assertEqual(s["retirement_minutes_by_person"],
                         {"hana": 90, "platform": 75, ch15.SECOND: 40, ch15.SENIOR: 60})
        self.assertEqual(s["returning_minutes_a_week"], {ch15.SECOND: 330, ch15.SENIOR: 460})
        self.assertEqual(set(s["returning_fits"].values()), {True})

    def test_scale_costs(self):
        sc = self.o["as_told"]["scale"]
        self.assertEqual({a: x["after"] for a, x in sc.items()},
                         {"rt01": {ch15.SECOND: 246}, "rt02": {ch15.SENIOR: 209},
                          "rt03": {ch15.SECOND: 216, ch15.SENIOR: 204}})
        self.assertEqual({a: x["supported"] for a, x in sc.items()},
                         {"rt01": False, "rt02": True, "rt03": False})

    def test_supported_flags(self):
        self.assertEqual((self.o["as_told"]["stop"]["supported"],
                          self.o["late_files"]["stop"]["supported"],
                          self.o["late_files"]["adjust"]["supported"]), (False, True, False))


class Handover(unittest.TestCase):
    def test_transfers_and_receiver(self):
        f = ch15.handover_figures(ch15.cached_run())
        self.assertEqual([x["choice"].split(", ")[1] for x in f["transfers"].values()],
                         ["380 min a week", "91 min a week"])
        self.assertEqual((f["consultant"]["capacity"][0], f["consultant"]["planned"]), (540, 471))
        self.assertEqual(f["hana_week52"], {"planned": 480, "projected": 471, "measured": 471})
        self.assertEqual(len(f["duties"]), 7)
        self.assertEqual(f["residual"], [])

    def test_week52_briefs_awaiting_review(self):
        self.assertEqual(ch15.pending_at_week52(ch15.cached_run()),
                         ["W52-5-0", "W52-5-3", "W52-5-4", "W52-5-5"])


class Assumptions(unittest.TestCase):
    def test_labeled(self):
        a = ch15.assumptions()
        for key in ("calendar", "capacity", "consultant", "work", "hand_timings", "frances",
                    "day90"):
            self.assertIn(key, a)
        self.assertTrue(all("stated assumption" in v for v in a["capacity"].values()))


if __name__ == "__main__":
    unittest.main()
