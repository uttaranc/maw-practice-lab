"""Chapter 13 unit tests: the economics module (MAW-D101, C13-01 to C13-05).

Small synthetic records test each rule on its own; the canonical record is used only where
a rule is about it (usage before Week 46).
"""
import unittest
from decimal import Decimal

from maw.core.clock import at
from maw.core.workforce import Workforce, add_person
from maw.modules import economics
from maw.sim import kellbrook_ch12 as ch12
from maw.sim import kellbrook_part1 as part1


def record(people=("hana", "teodor", "frances", "analysts", "platform")):
    wf = Workforce("test")
    wf.clock.set(at(40, 1, 9, 0))
    for p in people:
        add_person(wf, p, p.title(), "Test", 45, 40)
    return wf


def effort(wf, person, subject, agent, category, minutes, note, when):
    wf.clock.set(max(wf.clock.now, when))
    wf.record("effort_logged", person, subject, person_id=person, agent_id=agent,
              category=category, minutes=minutes, at=wf.clock.now, note=note)


def briefs(wf, week, accepted, returned=0, later_wrong=0):
    n = 0
    for k in range(accepted):
        effort(wf, "hana", f"W{week}-{1 + k // 6}-{k % 6}", "gleaner", "verification", 18,
               "accepted", at(week, 1 + k // 6, 9, 0))
        n += 1
    for k in range(returned):
        effort(wf, "teodor", f"W{week}-5-{k}", "gleaner", "verification", 21, "returned",
               at(week, 5, 15, 0))
        effort(wf, "teodor", f"W{week}-5-{k}", "gleaner", "rework", 120,
               "corrected and re-reviewed", at(week, 5, 16, 0))
    for k in range(later_wrong):
        effort(wf, "hana", f"W{week}-1-{k}", "gleaner", "rework", 45,
               "late correction: outdated figure found after acceptance", at(week, 5, 17, 0))


class FiguresAndMeasures(unittest.TestCase):
    def test_a_figure_refuses_addition(self):
        f = economics.figure(10, "minutes", economics.MEASURED_EFFORT)
        g = economics.figure(5, "minutes", economics.DERIVED)
        with self.assertRaises(TypeError):
            f + g
        with self.assertRaises(TypeError):
            sum([f, g])

    def test_every_figure_carries_an_evidence_category(self):
        with self.assertRaises(ValueError):
            economics.figure(10, "minutes", "a feeling")
        self.assertEqual(len(set(economics.EVIDENCE)), len(economics.EVIDENCE))
        for c in ("measured human effort", "manual baseline, measured", "estimated",
                  "usage, measured from Week 46", "unknown", "projection, not actual"):
            self.assertTrue(any(c in e for e in economics.EVIDENCE), c)

    def test_four_measures_are_separate_fields_with_no_total(self):
        wf = record()
        briefs(wf, 40, 6)
        m = economics.four_measures(wf, [40])
        self.assertEqual(set(m) - {"weeks"}, set(economics.MEASURES))
        for key in ("total", "sum", "combined", "overall", "value_total"):
            self.assertNotIn(key, m)
        g = m["gross_time_saved"]["total"]["value"]
        n = m["net_released_capacity"]["value"]["value"]
        values = []

        def walk(x):
            if isinstance(x, dict):
                for v in x.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
            elif isinstance(x, (int, Decimal)) and not isinstance(x, bool):
                values.append(x)
        walk(m)
        self.assertNotIn(g + n, values)
        self.assertEqual(m["realized_financial_savings"]["value"]["value"], "none demonstrated")
        self.assertEqual(m["business_value"]["in_money"]["value"], "not measured")


class Baselines(unittest.TestCase):
    """C13-01: a credible baseline, against comparable manual work."""

    def test_baselines_are_chapter2s_measured_february_timings(self):
        tasks = {t[0]: t for t in part1.TASKS}
        b, s = economics.BASELINES["brief"], economics.BASELINES["summary"]
        t1, t2 = tasks["T1"][6], tasks["T2"][6]
        self.assertEqual((sum(t1) / len(t1), len(t1), tasks["T1"][4]),
                         (b["minutes"], b["timings"], b["manual_volume"]))
        self.assertEqual((sum(t2) / len(t2), len(t2)), (s["minutes"], s["timings"]))
        self.assertEqual(b["evidence"], economics.BASELINE_MEASURED)

    def test_volume_quality_and_complexity_are_adjusted_and_stated(self):
        wf = record()
        briefs(wf, 40, 30)                         # thirty accepted: twelve counted
        briefs(wf, 41, 5, returned=2, later_wrong=1)   # five accepted, one later wrong
        g = economics.gross_time_saved(wf, [40, 41])
        self.assertEqual(g["by_week"][40]["briefs_counted"], 12)
        self.assertEqual(g["by_week"][41]["briefs_counted"], 4)
        self.assertEqual(g["brief"]["value"], 16 * 80)
        text = " ".join(g["assumptions"])
        for word in ("Volume", "Quality", "Complexity", "twelve"):
            self.assertIn(word, text)

    def test_work_with_no_credible_baseline_is_unmeasured(self):
        g = economics.gross_time_saved(record(), [40])
        for key in ("watch_gathering", "posting", "analysis"):
            self.assertIsNone(g["unmeasured"][key]["value"])
            self.assertEqual(g["unmeasured"][key]["evidence"], economics.NOT_MEASURED)


class Usage(unittest.TestCase):
    """MAW-D83 and C13-05: usage from Week 46 only; earlier usage unknown."""

    @classmethod
    def setUpClass(cls):
        cls.wf = ch12.run_chapter12()

    def test_logging_refuses_any_request_before_week46(self):
        early = sorted(self.wf.requests)[-1]
        self.assertLess(self.wf.requests[early].submitted_at, economics.USAGE_FROM)
        with self.assertRaises(ValueError) as e:
            economics.log_usage(self.wf, early, 1000, 100, 0, 1)
        self.assertIn("unknown", str(e.exception))
        self.assertEqual(economics.USAGE_FROM, ch12.END)

    def test_no_period_before_week46_is_priced(self):
        with self.assertRaises(ValueError):
            economics.usage_rows(self.wf, at(45, 1), at(47, 1))
        with self.assertRaises(ValueError):
            economics.operating_costs(self.wf, [45, 46])
        c = economics.cost_per_accepted_outcome(self.wf, "gleaner", [44, 45])
        self.assertFalse(c["fully_measured"])
        usage = [x for x in c["numerator_items"] if x["item"] == "usage"][0]
        self.assertIsNone(usage["cost"])
        self.assertEqual(usage["evidence"], economics.USAGE_UNKNOWN)
        self.assertIn("human effort only", c["numerator"]["basis"])

    def test_prices_and_rates_are_named_fictional_constants(self):
        for name in ("LOADED_RATE_PER_HOUR", "PRICE_PER_MILLION_TOKENS_IN",
                     "PRICE_PER_MILLION_TOKENS_OUT", "PRICE_PER_TOOL_CALL",
                     "PLATFORM_FEE_PER_WEEK"):
            self.assertIsInstance(getattr(economics, name), Decimal)
        row = {"tokens_in": 1_000_000, "tokens_out": 1_000_000, "tool_calls": 1000}
        self.assertEqual(economics.usage_price(row), Decimal("20.00"))
        self.assertEqual(economics.labour_cost(60), economics.LOADED_RATE_PER_HOUR)


class CostPerOutcome(unittest.TestCase):
    """C13-03: every incurred cost over correct accepted outcomes; shared costs once."""

    def test_shared_costs_are_allocated_once_and_sum_exactly(self):
        for total, weights in ((Decimal("1350.00"), {"gleaner": 2445, "plumbline": 477}),
                               (Decimal("0.05"), {"gleaner": 1, "plumbline": 1}),
                               (Decimal("100.00"), {"gleaner": 1, "plumbline": 2}),
                               (Decimal("75.00"), {"gleaner": 3, "plumbline": 0})):
            parts = economics.allocate_shared(total, weights)
            self.assertEqual(sum(parts.values()), total)
            self.assertEqual(set(parts), set(weights))
        with self.assertRaises(ValueError):
            economics.allocate_shared(Decimal("10"), {"gleaner": 0, "plumbline": 0})

    def test_denominator_excludes_rejected_and_later_wrong_outputs(self):
        wf = record()
        briefs(wf, 40, 10, returned=2, later_wrong=3)
        c = economics.cost_per_accepted_outcome(wf, "gleaner", [40])
        self.assertEqual(c["denominator_items"]["briefs accepted and still correct"], 7)
        self.assertEqual(c["excluded_from_denominator"]["briefs accepted, later found wrong"], 3)
        self.assertEqual(c["excluded_from_denominator"]["briefs rejected at first review"], 2)
        items = {x["item"]: x["minutes"] for x in c["numerator_items"]}
        self.assertEqual(items["correction of accepted briefs later found wrong"], 135)
        self.assertEqual(items["correction of rejected briefs"], 240)
        self.assertEqual(items["first review of rejected (returned) briefs"], 42)

    def test_only_kellbrooks_agents_are_costed(self):
        with self.assertRaises(ValueError):
            economics.cost_per_accepted_outcome(record(), "g02", [46])


class WhereTimeWent(unittest.TestCase):
    def test_time_lines_parse_and_transferred_is_never_eliminated(self):
        wf = record()
        from maw.core.decisions import record_decision
        record_decision(wf, "plan_change", "teodor", "x", "y", "frances", [
            economics.time_line("transferred", "mailbox", "teodor", 50, 46, to="analysts"),
            economics.time_line("removed", "a brief", "teodor", 105, 46),
            economics.time_line("reinvested", "the watch", "teodor", 45, 39)])
        rows = economics.where_time_went(wf)
        by = {r["class"]: r for r in rows if r["decision"]}
        self.assertEqual(by["transferred"]["eliminated"], 0)
        self.assertEqual(by["transferred"]["to"], "analysts")
        self.assertEqual(economics.eliminated_minutes(rows), 105)
        with self.assertRaises(ValueError):
            economics.time_line("saved", "x", "teodor", 1, 46)
        self.assertIn("undone", {r["class"] for r in rows})


class Savings(unittest.TestCase):
    """C13-02: a financial saving only when an expenditure avoided or reduced is recorded."""

    def test_none_without_a_record_and_counted_with_one(self):
        wf = record()
        self.assertEqual(economics.realized_savings(wf)["value"]["value"], "none demonstrated")
        with self.assertRaises(ValueError):
            economics.record_avoided_cost(wf, "x", "0", "ledger", "avoided", "frances")
        with self.assertRaises(ValueError):
            economics.record_avoided_cost(wf, "x", "10", "ledger", "hoped", "frances")
        economics.record_avoided_cost(wf, "Contract researcher not renewed", "1200.50",
                                      "the research desk's budget line, December", "avoided",
                                      "frances")
        r = economics.realized_savings(wf)
        self.assertEqual(r["value"]["value"], Decimal("1200.50"))
        self.assertEqual(r["value"]["evidence"], economics.RECORDED_EXPENDITURE)

    def test_business_value_is_only_measured_outcomes(self):
        b = economics.business_value(record())
        self.assertEqual(b["measured_outcomes"], [])
        self.assertEqual(b["in_money"]["value"], "not measured")


class Flagging(unittest.TestCase):
    def test_zero_flagged_is_an_absence_not_none_needed(self):
        wf = record()
        wf.clock.set(at(47, 1, 0, 0))
        f = economics.flagging_economics(wf, [46])
        w = f["flagged_review_workload"][46]
        self.assertEqual(w["value"], 0)
        self.assertIn("not established", w["basis"])
        self.assertEqual(f["sustainable_net_capacity_released"]["value"], "not established")
        self.assertEqual(f["realized_financial_savings"]["value"], "none demonstrated")
        self.assertEqual(f["original_weekly_review"]["value"], 45)


if __name__ == "__main__":
    unittest.main()
