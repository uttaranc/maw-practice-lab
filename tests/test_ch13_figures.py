"""Chapter 13 figures, per option (MAW-D101) and for the canonical storyline (MAW-D104:
capacity extend_analyst, trial expire). Each option row is the option's own run, with the other
choice at its canonical value. No option is marked correct.
"""
import unittest
from decimal import Decimal
from pathlib import Path

from maw.modules import economics
from maw.sim import kellbrook_ch13 as ch13


class Chapter13OptionFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cap = {r["option"]: r for r in ch13.capacity_options()}
        cls.trial = {r["option"]: r for r in ch13.trial_options()}

    def test_every_capacity_option_is_computed(self):
        self.assertEqual(list(self.cap), list(ch13.CAPACITY_OPTIONS))
        self.assertEqual(len(ch13.CAPACITY_OPTIONS), 5)

    def test_minutes_by_person_weeks_46_to_48(self):
        expect = {"extend_analyst": ([238, 253, 238], [147] * 3, [0, 0, 60]),
                  "remove_work": ([175, 190, 175], [105] * 3, [0, 0, 60]),
                  "change_plan": ([280, 295, 235], [105] * 3, [0, 0, 105]),
                  "accept_bounded": ([280, 295, 235], [105] * 3, [0, 0, 105]),
                  "pause_development": ([235, 250, 235], [105] * 3, [45, 45, 105])}
        for option, (teodor, analysts, frances) in expect.items():
            m = self.cap[option]["minutes"]
            self.assertEqual(list(m["teodor"].values()), teodor, option)
            self.assertEqual(list(m["analysts"].values()), analysts, option)
            self.assertEqual(list(m["frances"].values()), frances, option)
            self.assertEqual(list(m["hana"].values()), [474] * 3, option)
            self.assertEqual(list(m["platform"].values()), [90] * 3, option)
            self.assertEqual(list(m["edmund"].values()), [0, 0, 15], option)
            self.assertEqual(list(self.cap[option]["client_agent"].values()), [0, 15, 0])

    def test_research_desk_counts_logged_and_planned_transfers(self):
        self.assertEqual(list(self.cap["change_plan"]["research_desk"].values()), [155] * 3)
        self.assertEqual(list(self.cap["extend_analyst"]["research_desk"].values()), [147] * 3)
        self.assertEqual(self.cap["change_plan"]["teodor_plan"], {46: 305, 47: 305, 48: 305})
        self.assertEqual(self.cap["accept_bounded"]["teodor_plan"], {46: 255, 47: 255, 48: 255})

    def test_costs_transfers_do_not_reduce_only_removal_does(self):
        costs = {k: r["people_cost_total"] for k, r in self.cap.items()}
        self.assertEqual(costs["remove_work"], Decimal("4370.00"))
        for k in ("extend_analyst", "change_plan", "accept_bounded", "pause_development"):
            self.assertEqual(costs[k], Decimal("4895.00"), k)
        self.assertEqual(self.cap["remove_work"]["usage"], Decimal("11.58"))
        self.assertEqual(self.cap["extend_analyst"]["usage"], Decimal("13.41"))
        gross = {r["gross_w46_48"] for r in self.cap.values()}
        self.assertEqual(gross, {3600})               # 3 x (12 x 80 + 240)
        self.assertEqual(self.cap["remove_work"]["net_w46_48"], 996)
        self.assertEqual(self.cap["extend_analyst"]["net_w46_48"], 681)

    def test_what_each_option_moves(self):
        classes = {k: sorted({x[0] for x in r["time_moved"]} - {"undone"})
                   for k, r in self.cap.items()}
        self.assertEqual(classes["extend_analyst"], ["transferred"])
        self.assertEqual(classes["remove_work"], ["removed"])
        self.assertEqual(classes["change_plan"], ["transferred"])
        self.assertEqual(classes["pause_development"], ["removed", "transferred"])
        moved = {x[1]: x for x in self.cap["pause_development"]["time_moved"]
                 if x[0] == "transferred"}
        self.assertTrue(any(x[3] == "frances" and x[5] == 45 for x in moved.values()))

    def test_follow_up_and_intervention_by_option(self):
        for k in ("extend_analyst", "remove_work", "pause_development"):
            self.assertFalse(self.cap[k]["follow_up"]["open"], k)
            self.assertEqual(self.cap[k]["intervention"], [], k)
        # C13-08 (MAW-D105): change_plan is judged against its effective approved plan (305), so
        # the follow-up closes in Week 47; the 280 threshold still triggers on its own in Week 48
        f = self.cap["change_plan"]["follow_up"]
        self.assertFalse(f["open"])
        self.assertIn("within the effective approved plan", f["closed_by"])
        f = self.cap["accept_bounded"]["follow_up"]
        self.assertTrue(f["open"] and f["escalated"])
        self.assertEqual(f["raise_with"], "nobody above the owner in the record")
        for k in ("change_plan", "accept_bounded"):
            self.assertEqual(self.cap[k]["intervention"], [48], k)
            self.assertEqual(self.cap[k]["watch_by"][48], "frances", k)
        for r in self.cap.values():
            self.assertEqual(r["follow_up"]["deferrals"], 3)

    def test_trial_options(self):
        self.assertEqual(list(self.trial), list(ch13.TRIAL_OPTIONS))
        r, e, n = self.trial["renew"], self.trial["expire"], self.trial["narrow"]
        self.assertEqual(r["hana_read"], {46: 69, 47: 69, 48: 69, 49: 69})
        self.assertEqual(e["hana_read"], {46: 69, 47: 69, 48: 69, 49: 66})
        self.assertEqual(n["hana_read"], {46: 69, 47: 69, 48: 159, 49: 0})
        self.assertEqual((len(r["postings_from_week46"]), r["refused"], r["expires"]),
                         (3, 0, 52))
        self.assertEqual((len(e["postings_from_week46"]), e["refused"], e["expires"]),
                         (2, 1, 48))
        self.assertEqual((len(n["postings_from_week46"]), n["refused"], n["expires"]),
                         (2, 0, None))
        self.assertEqual(r["plumbline"], ("active", 2))
        self.assertEqual(e["plumbline"], ("active", 3))
        self.assertEqual(n["plumbline"], ("restricted", 3))
        self.assertEqual((n["hana_week48"], r["hana_week48"]), (564, 474))
        for t in self.trial.values():
            self.assertEqual(t["reading_saved"], 0)
            self.assertEqual(t["one_off_minutes"], {"frances": 30, "edmund": 15})
            self.assertIn("Not measured", t["speed_to_client"])
        self.assertEqual({k: (t["plumbline_numerator"], t["plumbline_denominator"])
                          for k, t in self.trial.items()},
                         {"renew": (Decimal("1028.67"), 69), "expire": (Decimal("1022.42"), 68),
                          "narrow": (Decimal("1072.14"), 78)})

    def test_no_row_names_a_correct_option(self):
        for rows in (self.cap.values(), self.trial.values()):
            for r in rows:
                for key in ("correct", "recommended", "canonical", "best", "chosen"):
                    self.assertNotIn(key, r)
                text = (r["description"] + " " + r.get("leaves_open", "")).lower()
                for word in ("recommended", "correct", "best option", "canonical"):
                    self.assertNotIn(word, text)

    def test_canonical_choices_and_no_placeholder(self):
        self.assertEqual(ch13.CANONICAL_CHOICES,
                         {"capacity": "extend_analyst", "trial": "expire"})
        src = (Path(__file__).resolve().parents[1] / "maw" / "sim" / "kellbrook_ch13.py")
        self.assertNotIn("PROVISIONAL", src.read_text(encoding="utf-8"))
        self.assertFalse(hasattr(ch13, "STORYLINE"))
        self.assertIn(ch13.CANONICAL_CHOICES["capacity"], ch13.CAPACITY_OPTIONS)
        self.assertIn(ch13.CANONICAL_CHOICES["trial"], ch13.TRIAL_OPTIONS)


class Chapter13CanonicalFigures(unittest.TestCase):
    """The canonical storyline's figures, as Chapter 13 prints them."""

    @classmethod
    def setUpClass(cls):
        cls.o = ch13.outcome(ch13.CANONICAL_CHOICES)
        cls.e = cls.o["economics"]

    def test_capacity_weeks_46_to_48(self):
        c = self.o["capacity"]
        self.assertEqual(list(c["rows"]["teodor"].values()), [238, 253, 238])
        self.assertEqual(list(c["rows"]["hana"].values()), [474, 474, 474])
        self.assertEqual(list(c["rows"][ch13.ANALYST].values()), [147, 147, 147])
        self.assertEqual(list(c["team"].values()), [712, 727, 712])
        self.assertEqual(list(c["with_analyst"].values()), [859, 874, 859])
        self.assertEqual(c["intervention_weeks"], [])
        f = self.o["follow_up"]
        self.assertEqual((f["open"], f["due_week"], f["deferrals"]), (False, 37, 3))
        self.assertEqual(self.o["people_cost_total"], Decimal("4895.00"))

    def test_four_measures_recorded_weeks_10_to_48(self):
        m = self.e["four_measures"]
        self.assertEqual(len(self.e["year_weeks"]), 38)
        g = m["gross_time_saved"]
        self.assertEqual((g["total"]["value"], g["brief"]["value"], g["summary"]["value"]),
                         (36400, 29680, 6720))
        n = m["net_released_capacity"]
        self.assertEqual((n["value"]["value"], n["created"]["value"]), (6092, 30308))
        self.assertEqual(n["created_by_person"],
                         {"analysts": 1155, "edmund": 105, "frances": 510, "hana": 15927,
                          "julia": 45, "platform": 2660, "teodor": 9906})
        self.assertEqual(m["realized_financial_savings"]["value"]["value"], "none demonstrated")
        self.assertEqual([x["value"] for x in m["business_value"]["measured_outcomes"]],
                         [3, 2, 9, 0])

    def test_operating_costs_weeks_46_to_48(self):
        c = self.e["operating_costs"]
        self.assertEqual((c["usage"]["value"], c["platform_fee"]["value"],
                          c["human_time"]["value"], c["human_minutes"]["value"],
                          c["review_estimate"]["value"]),
                         (Decimal("13.41"), Decimal("1350.00"), Decimal("4865.00"), 2919,
                          Decimal("75.00")))
        self.assertEqual(c["human_to_usage_ratio"], Decimal("362.79"))
        self.assertEqual(c["annualized_operating_cost"]["value"], Decimal("107959.11"))

    def test_c13_06_adjusted_estimates_beside_the_figures_from_logged_minutes(self):
        n = self.e["four_measures"]["net_released_capacity"]
        c = self.e["operating_costs"]
        self.assertEqual((n["value"]["value"], n["adjusted"]["value"]), (6092, 5522))
        self.assertEqual(n["value"]["evidence"], economics.NET_ESTIMATE)
        self.assertEqual(n["adjusted"]["evidence"], economics.ADJUSTED_ESTIMATE)
        self.assertEqual(n["review_estimate"]["evidence"], economics.ESTIMATE)
        self.assertEqual(c["annualized_operating_cost"]["evidence"], economics.PROJECTION)
        self.assertEqual(c["annualized_adjusted"]["value"], Decimal("109259.11"))
        self.assertEqual(c["annualized_adjusted"]["evidence"], economics.ADJUSTED_PROJECTION)
        # the same cost boundary as cost per accepted outcome, which already includes the review
        shared = self.e["shared"]["pool"]["Frances's weekly review"]["value"]
        self.assertEqual(shared, c["review_estimate"]["value"])
        self.assertEqual(economics.money((c["usage"]["value"] + c["platform_fee"]["value"]
                                          + c["human_time"]["value"] + shared) / 3 * 52),
                         c["annualized_adjusted"]["value"])
        numerators = sum(self.e["cost_per_outcome"][a]["numerator"]["value"]
                         for a in economics.AGENTS)
        self.assertEqual(numerators, c["usage"]["value"] + c["platform_fee"]["value"]
                         + c["human_time"]["value"] + shared)

    def test_c13_07_both_comparisons(self):
        c = self.e["operating_costs"]
        self.assertEqual(c["technology_spend"]["value"], Decimal("1363.41"))
        self.assertEqual(c["technology_spend"]["evidence"], economics.TECH_SPEND)
        self.assertEqual(c["human_to_technology_ratio"], Decimal("3.57"))
        self.assertEqual(c["human_to_usage_ratio"], Decimal("362.79"))
        self.assertEqual(round(c["human_to_usage_ratio"]), 363)
        self.assertTrue(c["human_exceeds_usage_and_fee"])

    def test_c13_10_time_figures_are_baseline_based_estimates(self):
        g = self.e["four_measures"]["gross_time_saved"]
        for k in ("brief", "summary", "total"):
            self.assertEqual(g[k]["evidence"], economics.BASELINE_ESTIMATE, k)
            self.assertNotIn("measured by hand", g[k]["evidence"])
        self.assertEqual(economics.BASELINES["brief"]["evidence"], economics.BASELINE_MEASURED)
        self.assertTrue(economics.NET_ESTIMATE.startswith("baseline-based estimate"))
        self.assertEqual(self.e["four_measures"]["net_released_capacity"]["created"]["evidence"],
                         economics.MEASURED_EFFORT)
        self.assertIn("not comparable measures of relative efficiency", economics.NOT_COMPARABLE)

    def test_cost_per_accepted_outcome(self):
        g, p = self.e["cost_per_outcome"]["gleaner"], self.e["cost_per_outcome"]["plumbline"]
        self.assertEqual((g["numerator"]["value"], g["denominator"]["value"],
                          g["per_outcome"]["value"], g["minutes_per_outcome"]),
                         (Decimal("5280.99"), 90, Decimal("58.68"), 27.2))
        self.assertEqual((p["numerator"]["value"], p["denominator"]["value"],
                          p["per_outcome"]["value"], p["minutes_per_outcome"]),
                         (Decimal("1022.42"), 68, Decimal("15.04"), 7.0))
        self.assertEqual(p["excluded_from_denominator"][
            "statuses issued unread: correctness not established"], 28)
        self.assertEqual(self.e["shared"]["allocation"]["platform licence"],
                         {"gleaner": Decimal("1130.78"), "plumbline": Decimal("219.22")})
        self.assertEqual(self.e["shared"]["basis_minutes"], {"gleaner": 2445, "plumbline": 474})

    def test_trial_expires(self):
        t = self.o["trial"]
        self.assertEqual((t["choice"], t["expires"], t["reading_saved"]), ("expire", 48, 0))
        self.assertEqual(t["hana_plumbline_read_minutes"], {46: 69, 47: 69, 48: 69, 49: 66})
        self.assertEqual(len(t["postings_from_week46"]), 2)
        self.assertEqual(len(t["refused_postings_from_week46"]), 1)
        self.assertEqual(t["plumbline"], ("active", 3))
        wf = ch13.run_chapter13(ch13.CANONICAL_CHOICES)
        d = wf.decisions[wf.ch13["trial_decision"]]
        self.assertIn(ch13.NEW_TRIAL_WOULD_NEED, d.evidence)
        self.assertIn(ch13.NEW_TRIAL_ROUTE, d.evidence)
        self.assertIn("full authority review", ch13.NEW_TRIAL_ROUTE)


if __name__ == "__main__":
    unittest.main()
