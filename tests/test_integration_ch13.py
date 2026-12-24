"""Chapter 13 integration tests, CH13-01 onward (Blueprint v0.1 section 7, as amended by the
author's binding rulings in MAW-D101: C13-01 to C13-05).

Every combination (five capacity options x three trial options) is run from the frozen
canonical end of Chapter 12. The author's canonical choices (MAW-D104) are extend_analyst and
expire; the other combinations stay runnable as contrasts, and none is marked correct.
"""
import io
import re
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

from exercises import ch13_economics
from maw.core.clock import at
from maw.core.model import Mandate
from maw.core.workforce import Workforce
from maw.modules import authority, economics, review
from maw.sim import kellbrook_ch12 as ch12
from maw.sim import kellbrook_ch13 as ch13

ROOT = Path(__file__).resolve().parents[1]
COMBOS = [{"capacity": c, "trial": t} for c in ch13.CAPACITY_OPTIONS for t in ch13.TRIAL_OPTIONS]
DEFAULT = tuple(ch13.CANONICAL_CHOICES.values())
CH12_HASH = "7f625c24f1cff2c479d271c287ca0ae4f5829cf6899d678155ff2f2d13f37516"


def tail(wf):
    return list(wf.log)[wf.ch13["start_events"]:]


def tail_decisions(wf):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.decided_at >= ch13.START]


class Chapter13(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch12 = ch12.run_chapter12()
        cls.runs = {tuple(c.values()): ch13.run_chapter13(c) for c in COMBOS}
        cls.wf = cls.runs[DEFAULT]

    def test_ch13_01_inherits_the_chapter12_record_byte_for_byte(self):
        before = self.ch12.log.to_jsonl()
        self.assertEqual(ch12.log_hash(self.ch12), CH12_HASH)
        self.assertEqual(len(self.ch12.log), 5149)
        for k, wf in self.runs.items():
            self.assertTrue(wf.log.to_jsonl().startswith(before), k)
            self.assertEqual(wf.ch13["start_events"], 5149, k)
            self.assertGreaterEqual(tail(wf)[0].time, ch13.START, k)
        self.assertEqual(ch13.START, at(46, 1, 11, 20))
        self.assertEqual(Workforce.replay(self.wf.log).snapshot(), self.wf.snapshot())

    def test_ch13_02_no_usage_before_week46(self):
        for k, wf in self.runs.items():
            usage = [x for x in wf.runs if x.get("what") == "usage"]
            self.assertTrue(usage, k)
            for x in usage:
                self.assertGreaterEqual(wf.requests[x["request_id"]].submitted_at,
                                        economics.USAGE_FROM, k)
                self.assertGreaterEqual(x["time"], economics.USAGE_FROM, k)
            gaps = economics.unlogged_requests(wf)
            self.assertEqual(gaps["missing_from_week46"], [], k)
            self.assertEqual(gaps["before_logging_unknown"],
                             sum(1 for r in self.ch12.requests.values()), k)
        self.assertFalse([x for x in self.ch12.runs if x.get("what") == "usage"])
        with self.assertRaises(ValueError):
            economics.usage_rows(self.wf, at(45, 1), at(49, 1))
        first = sorted(self.ch12.requests)[0]
        with self.assertRaises(ValueError):
            economics.log_usage(self.wf, first, 1, 1, 0, 0)

    def test_ch13_03_flagging_agreement_recorded_before_the_request_closes(self):
        for k, wf in self.runs.items():
            a = wf.decisions[wf.ch13["agreement"]]
            c = wf.decisions[wf.ch13["confirmed"]]
            self.assertEqual((a.decided_by, c.decided_by), ("maud", "edmund"), k)
            self.assertIn("Recorded by: edmund", a.evidence)
            text = " ".join(a.evidence)
            for who, what in (("maud", "owns the arrangement"), ("edmund", "confirms"),
                              ("teodor", "reviews each flagged"), ("frances", "monitors")):
                self.assertIn(f"Responsibility: {who} {what}", text, k)
            row = [r for r in review.obligations(wf, 49, include_closed=True)
                   if r["id"] == "D064"][0]
            self.assertFalse(row["open"], k)
            check = wf.decisions[wf.ch13["arrangement_check"]]
            self.assertIn("Closes D064", check.evidence)
            self.assertGreater(int(check.decision_id[1:]), int(a.decision_id[1:]))
            self.assertGreater(int(check.decision_id[1:]), int(c.decision_id[1:]))
            self.assertEqual(row["closed_at"], check.decided_at)
            self.assertEqual(row["age_weeks"], 8)
            recurring = [r for r in review.obligations(wf, 49)
                         if r["id"] == wf.ch13["arrangement_check"]]
            self.assertEqual(len(recurring), 1, k)
            tests = [d for d in tail_decisions(wf) if f"Tests {check.decision_id}" in d.evidence]
            self.assertEqual([economics.week_of(d.decided_at) for d in tests], [47, 48], k)

    def test_ch13_04_zero_flagged_is_never_recorded_as_none_needed(self):
        for k, wf in self.runs.items():
            for d in tail_decisions(wf):
                for x in [d.choice, d.rationale] + list(d.evidence):
                    if review._ABSENCE.search(x):
                        self.assertTrue(x.startswith(review.NOT_ESTABLISHED), (k, x))
                if any(re.search(r"received in Week \d+: 0$", x) for x in d.evidence):
                    self.assertTrue(any(x.startswith("Not established: that no recommendation")
                                        for x in d.evidence), (k, d.decision_id))
            f = economics.flagging_economics(wf, list(ch13.WEEKS))
            for w, x in f["flagged_review_workload"].items():
                if x["value"] == 0:
                    self.assertIn("not established", x["basis"])
            self.assertEqual(f["sustainable_net_capacity_released"]["value"], "not established")
            self.assertEqual(economics.flagged(wf, 47), {"received": 1, "minutes": 15})

    def test_ch13_05_capacity_decided_at_week46_with_history_and_no_fourth_deferral(self):
        for k, wf in self.runs.items():
            d = wf.decisions[wf.ch13["capacity_decision"]]
            self.assertEqual(economics.week_of(d.decided_at), 46, k)
            self.assertEqual(d.decided_at, at(46, 1, 11, 30), k)
            self.assertTrue(d.evidence[0].startswith("Decides D035-F at its due week, Week 46: "
                                                     "first due Week 37, rescheduled 3 times"))
            self.assertIn("9 weeks since its first date, carried 8 in all", d.evidence[0])
            self.assertFalse([x for t in tail_decisions(wf) for x in t.evidence
                              if x.startswith("Defers D035-F")], k)
            row = [r for r in review.obligations(wf, 49, include_closed=True)
                   if r["id"] == "D035-F"][0]
            self.assertEqual([x["to_week"] for x in row["deferrals"]], [39, 42, 46], k)
            self.assertEqual(row["original_due_week"], 37)
            if k[0] in ("extend_analyst", "remove_work", "pause_development", "change_plan"):
                self.assertFalse(row["open"], k)
                self.assertEqual(economics.week_of(row["closed_at"]), 47, k)
            else:
                self.assertTrue(row["open"] and row["escalated"], k)

    def test_ch13_06_transferred_is_never_counted_as_eliminated(self):
        for k, wf in self.runs.items():
            rows = economics.where_time_went(wf)
            for r in rows:
                if r["class"] == "transferred":
                    self.assertEqual(r["eliminated"], 0, k)
                    self.assertTrue(r["to"], k)
            self.assertEqual(economics.eliminated_minutes(rows),
                             sum(r["minutes_given"] for r in rows if r["class"] == "removed"))
            n = economics.net_released_capacity(wf, list(ch13.WEEKS))
            desk = sum(ch12.week_line(wf, ch13.ANALYST, w) for w in ch13.WEEKS)
            self.assertEqual(n["created_by_person"]["analysts"], desk, k)
            self.assertGreater(desk, 0)
            transfers = {r["decision"] for r in rows if r["class"] == "transferred"}
            self.assertIn(wf.ch12["allocation"], transfers)

    def test_ch13_07_the_four_measures_are_never_summed(self):
        for k, wf in self.runs.items():
            e = ch13.economics_figures(wf)
            m = e["four_measures"]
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
            walk(e)
            self.assertNotIn(g + n, values, k)
            for key in ("total", "sum", "combined", "headline"):
                self.assertNotIn(key, m)
            with self.assertRaises(TypeError):
                m["gross_time_saved"]["total"] + m["net_released_capacity"]["value"]
        report = self.wf.decisions[self.wf.ch13["report"]]
        self.assertEqual(report.choice, "Four lines, not one number")
        heads = [x.split(":")[0] for x in report.evidence[:4]]
        self.assertEqual([h.split(",")[0] for h in heads],
                         ["Gross time saved", "Net released capacity",
                          "Realized financial savings", "Business value"])

    def test_ch13_08_denominator_excludes_outputs_later_found_wrong(self):
        weeks = list(range(23, 29))
        c = economics.cost_per_accepted_outcome(self.wf, "gleaner", weeks)
        b = economics.brief_outcomes(self.wf, weeks)
        wrong = sum(v["later_wrong"] for v in b.values())
        self.assertGreater(wrong, 0)
        self.assertEqual(c["excluded_from_denominator"]["briefs accepted, later found wrong"],
                         wrong)
        self.assertEqual(c["denominator_items"]["briefs accepted and still correct"],
                         sum(v["accepted"] for v in b.values()) - wrong)
        items = {x["item"] for x in c["numerator_items"]}
        self.assertIn("correction of accepted briefs later found wrong", items)
        self.assertFalse(c["fully_measured"])
        g = economics.gross_time_saved(self.wf, weeks)
        self.assertTrue(all(g["by_week"][w]["briefs_counted"] <= 12 for w in weeks))

    def test_ch13_09_shared_costs_allocated_once(self):
        for k, wf in self.runs.items():
            s = economics.shared_costs(wf, list(ch13.WEEKS))
            for name, parts in s["allocation"].items():
                self.assertEqual(sum(parts.values()), s["pool"][name]["value"], (k, name))
                self.assertEqual(set(parts), set(economics.AGENTS))
            shares = Decimal("0")
            for a in economics.AGENTS:
                c = economics.cost_per_accepted_outcome(wf, a, list(ch13.WEEKS))
                shares += sum(x["cost"] for x in c["numerator_items"]
                              if x["item"].startswith("allocated share"))
            self.assertEqual(shares, s["total"], k)

    def test_ch13_10_the_reopening_watch_is_never_unowned(self):
        for k, wf in self.runs.items():
            for w in ch13.WEEKS:
                reports = [d for d in tail_decisions(wf) if d.kind == "reopening_watch_report"
                           and f"Week {w}" in d.evidence]
                self.assertEqual(len(reports), 1, (k, w))
                who = reports[0].decided_by
                self.assertIn(who, ("teodor", "frances"))
                lo, hi = review.window(w)
                minutes = [e for e in wf.efforts if e.person_id == who and
                           e.note.startswith("reopening watch") and lo <= e.at < hi]
                self.assertEqual(sum(e.minutes for e in minutes), 45, (k, w))
                self.assertEqual(wf.ch13["watch"][w], who)
            if k[0] == "pause_development":
                self.assertEqual(set(wf.ch13["watch"].values()), {"frances"})

    def test_ch13_11_no_authority_widened_outside_authority_review(self):
        for k, wf in self.runs.items():
            self.assertEqual(authority.audit(wf, "plumbline", wf.ch13["start_events"]), [], k)
            self.assertEqual(authority.audit(wf, "gleaner", wf.ch13["start_events"]), [], k)
            prev = None
            for e in wf.log:
                if e.type == "mandate_issued" and e.subject == "plumbline":
                    m = Mandate.from_data(e.data)
                    if prev is not None and e.seq > wf.ch13["start_events"]:
                        wider = review.widening(prev, {f: getattr(m, f) for f in (
                            "permitted_tasks", "permitted_data", "restricted_tasks",
                            "approvers", "prohibited_tasks", "approval_tasks",
                            "spending_limit")})
                        self.assertEqual(wider, [], k)
                    prev = m
            self.assertEqual(wf.agents["gleaner"].mandate_version, 2)
            self.assertFalse([e for e in tail(wf) if e.type == "agent_registered"])

    def test_ch13_12_no_option_labeled_correct(self):
        for opts in (ch13.CAPACITY_OPTIONS, ch13.TRIAL_OPTIONS, ch13.LEAVES_OPEN):
            for text in opts.values():
                for word in ("recommended", "correct", "canonical", "the right"):
                    self.assertNotIn(word, text.lower())
        for k, wf in self.runs.items():
            expect = "canonical" if k == DEFAULT else "alternative"
            self.assertEqual({e.storyline for e in tail(wf)}, {expect}, k)
        self.assertEqual(ch13.CANONICAL_CHOICES,
                         {"capacity": "extend_analyst", "trial": "expire"})
        self.assertFalse(hasattr(ch13, "PROVISIONAL_DEFAULT"))

    def test_ch13_13_every_combination_deterministic_with_distinct_hashes(self):
        hashes = {k: ch12.log_hash(wf) for k, wf in self.runs.items()}
        self.assertEqual(len(set(hashes.values())), 15)
        for c in (COMBOS[0], COMBOS[-1]):
            again = ch13.run_chapter13(c)
            self.assertEqual(ch12.log_hash(again), hashes[tuple(c.values())])

    def test_ch13_14_week48_trial_through_authority_rules(self):
        for k, wf in self.runs.items():
            s = authority.state(wf, ch13.RID)
            self.assertEqual(len(s["reviews"]), 1, k)
            r49 = [x for x in s["postings"] if x["week"] == 48]
            if k[1] == "renew":
                ren = s["renewals"][-1]
                self.assertIn(f"Rests on trial review: {s['reviews'][0]['id']}", ren["lines"])
                self.assertEqual(s["authorizations"][-1]["through_week"], 52)
                self.assertEqual(authority.trial_end(s), 52)
                self.assertEqual(len(r49), 1, k)
                self.assertEqual(wf.agents["plumbline"].mandate_version, 2)
            else:
                self.assertFalse(s["renewals"], k)
                self.assertFalse(r49, k)
                self.assertTrue(s["told"], k)
                self.assertEqual(wf.agents["plumbline"].mandate_version, 3)
                self.assertNotIn(authority.POST_TASK, wf.mandate("plumbline").permitted_tasks)
            if k[1] == "narrow":
                self.assertEqual(wf.agents["plumbline"].status, "restricted")
            self.assertEqual(ch12.reached_wrong(wf), [])
        with self.assertRaises(PermissionError):
            authority.renew(self.runs[("extend_analyst", "expire")], ch13.RID, "frances", 53,
                            "Renewing without the client's authorization for the period")

    def test_ch13_15_exercise_output_is_the_results_file(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            ch13_economics.main(["--capacity", ch13.CANONICAL_CHOICES["capacity"],
                                 "--trial", ch13.CANONICAL_CHOICES["trial"]])
        saved = (ROOT / "results" / "exercise_ch13_economics_canonical.txt").read_text(
            encoding="utf-8")
        self.assertEqual(buf.getvalue(), saved)
        self.assertNotIn("PROVISIONAL", saved)
        self.assertIn("Frances chose: extend the analyst's minutes, and let the posting "
                      "trial expire.", saved)

    def test_ch13_16_no_new_people_and_anjali_returns(self):
        for k, wf in self.runs.items():
            self.assertEqual(set(wf.people) - set(self.ch12.people), {"anjali"}, k)
            self.assertEqual(wf.people["anjali"].name, "Anjali Nandakumar")
            asks = [x for x in wf.issues if x["raised_by"] == "anjali"]
            self.assertEqual(len(asks), 1)
            self.assertFalse([e for e in tail(wf) if e.type == "agent_registered"])

    def test_ch13_17_no_measurement_already_in_the_record_changes(self):
        for k, wf in self.runs.items():
            for w in range(32, 46):
                for p in ("hana", "teodor", ch13.ANALYST, "platform", "frances"):
                    self.assertEqual(ch12.week_line(wf, p, w), ch12.week_line(self.ch12, p, w),
                                     (k, w, p))

    def test_ch13_18_findings_are_computed_not_predetermined(self):
        for k, wf in self.runs.items():
            c = economics.operating_costs(wf, list(ch13.WEEKS))
            self.assertEqual(c["human_exceeds_usage"],
                             c["human_time"]["value"] > c["usage"]["value"])
            self.assertEqual(c["annualized_operating_cost"]["evidence"], economics.PROJECTION)
            r = economics.realized_savings(wf)
            self.assertEqual(r["value"]["value"], "none demonstrated")
            self.assertFalse([d for d in wf.decisions.values() if d.kind == "cost_avoided"])

    def test_ch13_19_every_figure_carries_its_evidence_category(self):
        e = ch13.economics_figures(self.wf)
        found = []

        def walk(x):
            if isinstance(x, dict):
                if {"value", "unit", "evidence"} <= set(x):
                    found.append(x["evidence"])
                for v in x.values():
                    walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    walk(v)
        walk(e)
        self.assertGreater(len(found), 30)
        self.assertTrue(all(f in economics.EVIDENCE for f in found))
        for a in economics.AGENTS:
            for x in e["cost_per_outcome"][a]["numerator_items"]:
                self.assertIn(x["evidence"], economics.EVIDENCE)

    def test_ch13_20_reviews_keep_the_three_decision_limit(self):
        for k, wf in self.runs.items():
            for w in ch13.WEEKS:
                rv = [d for d in tail_decisions(wf) if d.kind == "weekly_review"
                      and d.subject == f"Week {w}"]
                self.assertEqual(len(rv), 1, (k, w))
                same = [d for d in tail_decisions(wf) if d.decided_at == rv[0].decided_at
                        and d.kind not in ("weekly_review", "client_agreement",
                                           "client_agreement_confirmed")]
                self.assertLessEqual(len(same), 3, (k, w))

    def test_ch13_21_change_plan_judged_against_its_effective_plan_threshold_independent(self):
        """C13-08 (MAW-D105): the change_plan alternative is evaluated against the effective
        approved plan read from the recorded plan change (305), while Chapter 11's 280
        intervention threshold remains its own control. review.py is not changed."""
        for t in ch13.TRIAL_OPTIONS:
            wf = self.runs[("change_plan", t)]
            change = [d for d in tail_decisions(wf) if d.kind == "plan_change"]
            self.assertEqual(len(change), 1)
            self.assertIn("Plan: teodor 305 min a week of agent work from Week 46 (was 255)",
                          change[0].evidence)
            self.assertEqual([ch13.plan_line(wf, "teodor", w) for w in ch13.WEEKS], [305] * 3)
            # Week 46 measured 280: over the March plan, within the effective plan
            self.assertEqual(review.measured(wf, "teodor", 46)["recurring"], 280)
            self.assertEqual(review.over_plan(wf, 47), ["teodor"])
            self.assertEqual(ch13.over_effective_plan(wf, 47), [])
            closed = wf.decisions[wf.ch13["follow_up_closed"]]
            self.assertEqual(closed.decided_at, at(47, 1, 11, 30))
            self.assertIn("Closes D035-F", closed.evidence)
            self.assertIn(f"plan change {change[0].decision_id}", " ".join(closed.evidence))
            review47 = [d for d in tail_decisions(wf) if d.kind == "weekly_review"
                        and d.subject == "Week 47"][0]
            self.assertIn(f"Decided: {closed.decision_id}", review47.evidence)
            row = [r for r in review.obligations(wf, 49, include_closed=True)
                   if r["id"] == "D035-F"][0]
            self.assertFalse(row["open"])
            # the 280 threshold triggers independently: Week 47's 295 is within 305, above 280
            self.assertEqual(review.measured(wf, "teodor", 47)["recurring"], 295)
            self.assertEqual(ch13.over_effective_plan(wf, 48), [])
            met = [d for d in tail_decisions(wf) if d.choice ==
                   "Intervention condition tested on Week 47: met"]
            self.assertEqual(len(met), 1)
            self.assertEqual(wf.ch13["intervention"], [48])
            self.assertEqual(wf.ch13["watch"][48], "frances")
        # accept_bounded stays judged against 255: its follow-up remains open and escalates
        wf = self.runs[("accept_bounded", "expire")]
        self.assertEqual(ch13.over_effective_plan(wf, 47), ["teodor"])
        self.assertIsNone(wf.ch13["follow_up_closed"] or None)
        # the canonical choice is unchanged
        self.assertEqual(ch13.CANONICAL_CHOICES["capacity"], "extend_analyst")


if __name__ == "__main__":
    unittest.main()
