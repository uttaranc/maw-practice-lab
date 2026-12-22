"""Every number in Chapter 5's story is produced by the simulation and checked here."""
import unittest
from decimal import Decimal

from maw.core.workforce import Workforce
from maw.modules import objectives
from maw.sim import kellbrook, kellbrook_ch5 as ch5


def figures(wf, week):
    f = ch5.week_figures(wf, week)
    return (ch5.clock_time(f["ready_minute"]), f["stops"], f["word_only"], f["unresolved"],
            f["sample_supported"], f["out_of_hours"])


class Chapter5Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch5.run_chapter5()

    def test_canonical_storyline(self):
        self.assertEqual(self.wf.storyline, "canonical")
        self.assertTrue(all(e.storyline == "canonical" for e in self.wf.log))

    def test_carries_forward_the_end_of_chapter4(self):
        ch4 = kellbrook.run_chapter4()
        self.assertEqual(self.wf.log.to_jsonl()[:len(ch4.log.to_jsonl())], ch4.log.to_jsonl())
        self.assertEqual(self.wf.agents["gleaner"].mandate_version, 1)      # external sending declined
        self.assertEqual(self.wf.agents["plumbline"].status, "active")
        self.assertEqual(self.wf.routing["plumbline"], {"missing_evidence": "teodor",
                                                        "conflicting_sources": "hana", "outside_mandate": "hana"})
        self.assertEqual(self.wf.disclosures, [])

    def test_weeks_17_to_20_one_target(self):
        """The first table: the summary got earlier as the stops fell."""
        expected = {17: ("08:05", 7, 0, 0, 20, 80), 18: ("07:55", 7, 0, 0, 20, 75),
                    19: ("07:27", 4, 1, 0, 17, 42), 20: ("07:17", 3, 1, 0, 16, 17)}
        for week, row in expected.items():
            self.assertEqual(figures(self.wf, week), row, week)
        missing = [ch5.week_figures(self.wf, w)["stops_missing_evidence"] for w in range(17, 21)]
        self.assertEqual(missing, [6, 5, 3, 2])
        self.assertEqual(ch5.week_figures(self.wf, 20)["sample_findings"],
                         {"folder link only": 3, "lead's word only": 1})
        self.assertEqual(ch5.week_figures(self.wf, 19)["sample_findings"],
                         {"folder link only": 2, "lead's word only": 1})

    def test_who_cleared_and_when(self):
        by = {w: ch5.week_figures(self.wf, w)["effort_by_person"] for w in range(17, 23)}
        self.assertEqual(by[17], {"hana": 20, "teodor": 60})
        self.assertEqual(by[20], {"hana": 5, "teodor": 12})
        self.assertEqual(by[21], {"hana": 20, "teodor": 60})
        total = {w: ch5.week_figures(self.wf, w)["total_by_person"] for w in (21, 22)}
        self.assertEqual(total, {21: {"hana": 86, "teodor": 60}, 22: {"hana": 71, "teodor": 60}})
        self.assertEqual(ch5.week_figures(self.wf, 19)["cleared_with_evidence"], Decimal(75))
        self.assertEqual(round(ch5.week_figures(self.wf, 20)["cleared_with_evidence"]), 67)

    def test_dashboard_decision_by_edmund(self):
        d = [d for d in self.wf.decisions.values() if d.kind == "dashboard"]
        self.assertEqual(len(d), 1)
        self.assertEqual(d[0].decided_by, "edmund")

    def test_the_sheet(self):
        sheet = self.wf.objectives_sheet("plumbline")
        self.assertEqual(sheet.version, 1)
        rows = [(x.measure_id, x.kind, x.direction, x.threshold, x.balances, x.consequence, x.reader, x.percent)
                for x in sheet.measures]
        self.assertEqual(rows, [
            ("ready_by", "target", "at_most", Decimal(480), "", "record_shortfall", "frances", False),
            ("evidence_sample", "balancing", "at_least", Decimal(95), "ready_by", "mark_provisional", "hana", True),
            ("material_supported", "balancing", "at_least", Decimal(100), "ready_by", "mark_provisional",
             "hana", True),
            ("cleared_with_evidence", "balancing", "at_least", Decimal(100), "ready_by", "mark_provisional",
             "frances", True),
            ("out_of_hours", "limit", "at_most", Decimal(0), "ready_by", "require_intervention", "frances", False)])
        kinds = [d.kind for d in self.wf.decisions.values()][-8:]
        self.assertEqual(kinds, ["objectives", "evidence_rule", "report_deadline", "recognition"] + ["intervention"] * 4)

    def test_early_breaches_closed_by_frances(self):
        """C05-01: each early breach of the out-of-hours limit is an intervention item Frances closes."""
        items = list(self.wf.interventions.values())
        self.assertEqual([(i["intervention_id"], i["period"], i["value"], i["owner"]) for i in items],
                         [("I001", 17, "80", "frances"), ("I002", 18, "75", "frances"),
                          ("I003", 19, "42", "frances"), ("I004", 20, "17", "frances")])
        deadline = [d for d in self.wf.decisions.values() if d.kind == "report_deadline"][0]
        for i in items:
            d = self.wf.decisions[i["decision_id"]]
            self.assertEqual((i["status"], d.kind, d.decided_by), ("closed", "intervention", "frances"))
            self.assertIn("planned work", d.choice)
            self.assertIn(f"Friday 13:00", d.choice)
            self.assertIn(deadline.decision_id, d.choice)

    def test_known_unsupported_and_steering_pack(self):
        """C05-02: unsupported statuses listed one by one; steering-pack milestones always read."""
        listed = {w: [u["status"] for u in ch5.results_for(self.wf, w)["unsupported"]] for w in range(17, 23)}
        self.assertEqual(listed, {17: [], 18: [], 19: ["W19-05", "W19-06", "W19-16"],
                                  20: ["W20-08", "W20-09", "W20-19", "W20-20"], 21: [], 22: []})
        for w in range(17, 23):
            s = [x for x in self.wf.samples if x["period"] == w][-1]
            self.assertEqual(sorted(s["material"]), [f"W{w}-22", f"W{w}-28"], w)
            self.assertEqual(s["minutes"], 66, w)

    def test_earlier_weeks_checked_against_the_sheet(self):
        """The second table: what the sheet would have said."""
        w = {week: ch5.results_for(self.wf, week) for week in range(17, 21)}
        self.assertEqual((w[17]["met"]["ready_by"], w[17]["warnings"], w[17]["provisional"]), (False, [], False))
        self.assertEqual(w[18]["warnings"], ["ready_by met while out_of_hours is outside its limit"])
        for week in (19, 20):
            self.assertEqual(len(w[week]["warnings"]), 3, week)
            self.assertTrue(w[week]["provisional"], week)

    def test_weeks_21_and_22_after_the_decision(self):
        for week in (21, 22):
            self.assertEqual(figures(self.wf, week), ("06:05", 7, 0, 1, 20, 0), week)
            r = ch5.results_for(self.wf, week)
            self.assertEqual((r["warnings"], r["provisional"]), ([], False), week)
        self.assertEqual(ch5.week_figures(self.wf, 21)["effort_minutes"], 80)
        self.assertEqual(ch5.week_figures(self.wf, 22)["effort_minutes"], 65)
        weeks_19_20 = sum(ch5.week_figures(self.wf, w)["effort_minutes"] for w in (19, 20))
        self.assertEqual(weeks_19_20, 59)

    def test_replay_is_exact(self):
        rebuilt = Workforce.replay(self.wf.log)
        self.assertEqual(rebuilt.snapshot(), self.wf.snapshot())


class Alternatives(unittest.TestCase):
    def test_reader_outcome_table(self):
        """The paper table for readers who do not run the exercise (Weeks 21 and 22 together):
        ready times, sample, word only, out-of-hours minutes, provisional, shortfalls,
        total effort by person (queue and sampling), intervention items left open."""
        expected = {
            ("balanced", "team"): (("06:05", "06:05"), 40, 0, 0, 0, 0, {"hana": 157, "teodor": 120}, 0),
            ("balanced", "per_person"): (("06:05", "06:05"), 37, 4, 0, 2, 0, {"hana": 157, "teodor": 88}, 0),
            ("tighter", "team"): (("07:25", "07:15"), 33, 0, 45, 0, 0, {"hana": 157, "teodor": 20}, 0),
            ("tighter", "per_person"): (("07:25", "07:10"), 33, 2, 29, 0, 0, {"hana": 157, "teodor": 4}, 0),
            ("evidence_only", "team"): (("10:05", "10:05"), 40, 0, 0, 0, 0, {"hana": 157, "teodor": 120}, 0),
            ("evidence_only", "per_person"): (("09:49", "09:49"), 37, 4, 0, 0, 1, {"hana": 157, "teodor": 88}, 0),
            ("sheet_only", "team"): (("07:25", "07:15"), 33, 0, 45, 2, 0, {"hana": 157, "teodor": 20}, 6),
            ("sheet_only", "per_person"): (("07:25", "07:10"), 33, 2, 29, 2, 0, {"hana": 157, "teodor": 4}, 6),
        }
        for (success, recognition), row in expected.items():
            o = ch5.outcome({"success": success, "recognition": recognition})
            got = (o["ready"], o["sample_supported"], o["word_only"], o["out_of_hours"], o["provisional"],
                   o["shortfalls"], o["effort_by_person"], o["interventions_open"])
            self.assertEqual(got, row, (success, recognition))

    def test_alternative_assumptions_exposed(self):
        """C05-04: deadline, folder-link rule, dashboard counts and balancing measures, as data."""
        rows = {s: ch5.assumptions({"success": s}) for s in ch5.SUCCESS_OPTIONS}
        self.assertEqual({s: (a["report_deadline"], a["folder_link_counts_as_evidence"]) for s, a in rows.items()},
                         {"balanced": ("Friday 13:00", False), "tighter": ("Friday 17:00", True),
                          "evidence_only": ("Friday 17:00", False), "sheet_only": ("Friday 17:00", True)})
        self.assertEqual(rows["balanced"]["balancing_measures"],
                         ["evidence_sample", "material_supported", "cleared_with_evidence"])
        self.assertEqual(rows["tighter"]["balancing_measures"], [])
        self.assertEqual(ch5.assumptions({"recognition": "per_person"})["dashboard_counts"], "per person")
        self.assertEqual(ch5.assumptions({})["queue_cleared"], "Friday from 14:00")

    def test_sheet_only_isolates_the_balancing_measures(self):
        """Same sheet as Frances's, old deadline and old folder-link rule: the sheet sees the
        problem (provisional, interventions) but the work and the statuses are as with the 7:30 target."""
        for recognition in ("team", "per_person"):
            sheet_only = ch5.outcome({"success": "sheet_only", "recognition": recognition})
            tighter = ch5.outcome({"success": "tighter", "recognition": recognition})
            for key in ("sample_supported", "word_only", "out_of_hours", "effort_by_person", "known_unsupported"):
                self.assertEqual(sheet_only[key], tighter[key], (recognition, key))
            self.assertEqual((sheet_only["provisional"], tighter["provisional"]), (2, 0))
            self.assertEqual((sheet_only["interventions_open"], sheet_only["known_unsupported"]), (6, 8))
        wf = ch5.run_chapter5({"success": "sheet_only"})
        self.assertNotIn("report_deadline", [d.kind for d in wf.decisions.values()])
        self.assertNotIn("evidence_rule", [d.kind for d in wf.decisions.values()])
        self.assertEqual([m.measure_id for m in wf.objectives_sheet("plumbline").measures],
                         [m.measure_id for m in ch5.run_chapter5().objectives_sheet("plumbline").measures])

    def test_storyline_marking(self):
        for success in ch5.SUCCESS_OPTIONS:
            for recognition in ch5.RECOGNITION_OPTIONS:
                wf = ch5.run_chapter5({"success": success, "recognition": recognition})
                self.assertEqual(wf.storyline, "canonical" if (success, recognition) == ("balanced", "team")
                                 else "alternative")

    def test_tighter_target_sees_nothing_wrong(self):
        wf = ch5.run_chapter5({"success": "tighter"})
        for week in (21, 22):
            self.assertEqual(ch5.results_for(wf, week)["warnings"], [])
        self.assertEqual([x.measure_id for x in wf.objectives_sheet("plumbline").measures], ["ready_by"])

    def test_alternative_events_marked_after_chapter4(self):
        wf = ch5.run_chapter5({"recognition": "per_person"})
        n = len(kellbrook.run_chapter4().log)
        events = list(wf.log)
        self.assertTrue(all(e.storyline == "canonical" for e in events[:n]))
        self.assertTrue(all(e.storyline == "alternative" for e in events[n:]))

    def test_invalid_choices(self):
        for bad in ({"success": "faster"}, {"recognition": "none"}, {"widen": "yes"}):
            with self.assertRaises(ValueError):
                ch5.run_chapter5(bad)

    def test_deterministic(self):
        for choices in ({}, {"success": "tighter", "recognition": "per_person"}):
            self.assertEqual(ch5.run_chapter5(choices).log.to_jsonl(), ch5.run_chapter5(choices).log.to_jsonl())


if __name__ == "__main__":
    unittest.main()


class MaterialMilestones(unittest.TestCase):
    """Review fix: an unsupported steering-pack milestone always marks the summary provisional."""

    def test_material_failure_alone_marks_provisional(self):
        sheet = ch5.run_chapter5().objectives_sheet("plumbline")
        values = {"ready_by": 400, "evidence_sample": 95, "material_supported": 66,
                  "cleared_with_evidence": 100, "out_of_hours": 0}
        result = objectives.check(sheet, values)
        self.assertTrue(result["rows"]["evidence_sample"]["met"])     # the sample passes
        self.assertFalse(result["rows"]["material_supported"]["met"])  # a milestone does not
        self.assertTrue(result["provisional"])
        values["material_supported"] = 100
        self.assertFalse(objectives.check(sheet, values)["provisional"])

    def test_sheet_only_week21_material_listed_and_provisional(self):
        wf = ch5.run_chapter5({"success": "sheet_only"})
        r = ch5.results_for(wf, 21)
        self.assertTrue(r["provisional"])
        self.assertFalse(r["met"]["material_supported"])
        self.assertIn("W21-22", [u["status"] for u in r["unsupported"]])

    def test_eight_named_is_seven_sampled_plus_one_milestone(self):
        o = ch5.outcome({"success": "sheet_only"})
        self.assertEqual((o["sample_supported"], o["known_unsupported"]), (33, 8))
        wf = ch5.run_chapter5({"success": "sheet_only"})
        material = set(ch5.steering_pack(21, ch5.week_figures(wf, 21)["unresolved"]))
        sampled_out = 40 - o["sample_supported"]
        extra = [u["status"] for w in (21, 22) for u in ch5.week_figures(wf, w)["known_unsupported"]
                 if u["status"] in material and int(u["status"][-2:]) > ch5.SAMPLE_SIZE]
        self.assertEqual((sampled_out, extra), (7, ["W21-22"]))

    def test_sheet_only_keeps_four_historical_items_open(self):
        wf = ch5.run_chapter5({"success": "sheet_only"})
        items = [(i["period"], i["status"]) for i in wf.interventions.values()]
        self.assertEqual(items, [(17, "open"), (18, "open"), (19, "open"), (20, "open"), (21, "open"), (22, "open")])
        balanced = ch5.run_chapter5()
        self.assertEqual([i["status"] for i in balanced.interventions.values()], ["closed"] * 4)
