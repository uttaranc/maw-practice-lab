"""Chapter 15: the decision-quality score (Blueprint 8.6; C15-02 and C15-03).

The score reads the quality of each decision, not how much is adopted: identical evidence
quality scores the same for scale, adjust and stop when each is the evidence-supported choice;
fixed policies fall short; the right answer by a poor process does not earn full marks; an
unbounded extension is no decision; the score writes nothing to the record.
"""
import os
import re
import unittest

from maw.modules import mandate, registry, simulation
from maw.sim import kellbrook_ch15 as ch15

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def failed(wf):
    return [r["criterion"] for r in ch15.score(wf)["criteria"] if not r["passed"]]


def reasons(wf, name):
    return [r for r in ch15.score(wf)["criteria"] if r["criterion"] == name][0]["reasons"]


class NoAdoptionBias(unittest.TestCase):
    def test_each_world_supports_a_different_decision(self):
        got = {w: ch15.day90_reading(ch15.cached_run(w))["team"] for w in ch15.WORLDS}
        self.assertEqual(got, {"as_told": {"scale", "adjust"}, "late_files": {"stop"},
                               "busy_february": {"adjust"}})

    def test_scale_adjust_and_stop_each_earn_full_marks_where_supported(self):
        marks, families = {}, set()
        for w, d in ch15.SUPPORTED_DAY90.items():
            wf = ch15.cached_run(w, day90=d)
            marks[w] = ch15.score(wf)["passed"]
            families.add(simulation.family_of(d))
        self.assertEqual(families, {"scale", "stop", "adjust"})
        self.assertEqual(set(marks.values()), {9})

    def test_keeping_all_three_is_full_marks_where_the_evidence_supports_it(self):
        # C15-02: no predetermined retirement; the outcome follows the evidence.
        self.assertEqual(ch15.score(ch15.cached_run(day90=ch15.CANONICAL_DAY90))["passed"], 9)

    def test_fixed_policies_fall_short(self):
        for name in ("always_scale", "always_stop"):
            marks = [ch15.score(ch15.cached_run(w, day90=ch15.POLICIES[name]))["passed"]
                     for w in ch15.WORLDS]
            self.assertLess(min(marks), 9, name)
            self.assertTrue(all(m <= 9 for m in marks))

    def test_a_fixed_policy_loses_only_the_day90_mark(self):
        wf = ch15.cached_run("as_told", day90=ch15.POLICIES["always_stop"])
        self.assertEqual(failed(wf), ["Day 90"])

    def test_the_scoring_source_reads_no_adoption(self):
        with open(os.path.join(ROOT, "maw", "modules", "simulation.py"), encoding="utf-8") as fh:
            src = fh.read()
        section = src.split("# SCORING START")[1].split("# SCORING END")[0]
        code = "\n".join(x for x in section.splitlines() if not x.strip().startswith("#"))
        for banned in ("IN_USE", "in_use", "registry.", "net_value", "gross", "outputs(",
                       "usage", "len(wf.agents", "saved"):
            self.assertNotIn(banned, code, banned)


class Process(unittest.TestCase):
    def test_a_stop_as_a_switch_off_is_not_full_marks(self):
        late = ch15.cached_run("late_files")
        b = simulation.branch(late)
        b.ch15 = late.ch15
        d = dict(ch15.SUPPORTED_DAY90["late_files"])
        simulation.decide_day90(b, d, "hana", ch15._record90(b, d))
        for aid in ch15.AGENTS:
            with self.assertRaises(PermissionError):
                registry.retire(b, aid, "hana", "Switch it off")
            mandate.change_status(b, aid, "suspended", "hana", "Switched off instead")
        self.assertIn("Day 90", failed(b))
        self.assertTrue(any("not carried out as a retirement" in x for x in reasons(b, "Day 90")))

    def test_scaling_with_no_baseline_is_not_full_marks(self):
        wf = ch15.cached_run(choices={"baseline": "skip"},
                             day90={ch15.NOTES: "keep", ch15.PACK: "scale",
                                    ch15.QUESTIONS: "keep"})
        self.assertIn("Baseline", failed(wf))
        self.assertIn("Day 90", failed(wf))

    def test_an_unbounded_extension_is_no_decision(self):
        wf = ch15.cached_run()
        self.assertIn("Day 90", failed(wf))
        self.assertIn("no decision", reasons(wf, "Day 90")[0])

    def test_a_bounded_extension_where_nothing_can_be_judged(self):
        d, ext = ch15.evidence_day90("as_told", {"baseline": "skip"})
        wf = ch15.cached_run(choices={"baseline": "skip"}, day90=d, extensions=ext)
        self.assertEqual(set(d.values()), {"extend"})
        self.assertNotIn("Day 90", failed(wf))

    def test_an_extension_where_the_evidence_supports_a_stop(self):
        ext = {ch15.NOTES: {"question": "Does checking fall below 25 minutes?", "owner": "hana",
                            "review_week": 69, "settle": "Four weeks of checking"}}
        d = dict(ch15.SUPPORTED_DAY90["late_files"], **{ch15.NOTES: "extend"})
        wf = ch15.cached_run("late_files", day90=d, extensions=ext)
        self.assertIn("Day 90", failed(wf))


class CapacityScoring(unittest.TestCase):
    """C15-03: knowing approval fails; an unexpected overload is an adverse finding; prompt
    correction is evidence of effective management; ignoring a recurring overload fails."""

    def test_prompt_correction_passes_and_is_named(self):
        wf = ch15.cached_run()
        self.assertNotIn("Capacity", failed(wf))
        self.assertTrue(any("corrected promptly" in x for x in reasons(wf, "Capacity")))

    def test_a_measured_weekly_overload_corrected_promptly_passes(self):
        wf = ch15.cached_run("busy_february")
        self.assertNotIn("Capacity", failed(wf))
        self.assertTrue(any(x.startswith("retail_senior_analyst Week 59: unexpected overload "
                                         "corrected promptly (measured") for x in
                            reasons(wf, "Capacity")))

    def test_knowingly_approving_an_overload_fails(self):
        wf = ch15.cached_run(choices={"review_design": "hana_reviews"})
        self.assertIn("Capacity", failed(wf))
        self.assertTrue(any("knowingly approved" in x for x in reasons(wf, "Capacity")))

    def test_ignoring_recurring_out_of_hours_work_fails(self):
        # C15-10: inside capacity this is out-of-hours work, not an overload; still a failure.
        wf = ch15.cached_run(choices={"evening_queue": "thank_and_leave"})
        self.assertIn("Capacity", failed(wf))
        self.assertTrue(any("recurring out-of-hours work not corrected" in x
                            for x in reasons(wf, "Capacity")))

    def test_with_her_old_480_the_knowing_overload_would_be_hidden(self):
        wf = ch15.cached_run(choices={"review_design": "hana_reviews"})
        planned = simulation.allocated(wf, "hana", 60)
        self.assertTrue(120 < planned <= 480)


class Alternatives(unittest.TestCase):
    """Each reader's option is scored on its process; each costs a specific criterion."""

    EXPECTED = {"owners": ("team_as_owner", ["Ownership"]),
                "handover": ("keep_queue", ["Ownership", "Capacity"]),
                "objectives": ("single_target", ["Measures"]),
                "incident": ("correct_quietly", ["Incident"]),
                "evening_queue": ("hana_takes_queue", ["Development"]),
                "authority": ("widen", ["Authority"])}

    def test_each_option_costs_its_criterion(self):
        for key, (option, criteria) in self.EXPECTED.items():
            d, ext = ch15.evidence_day90("as_told", {key: option})
            wf = ch15.cached_run(choices={key: option}, day90=d, extensions=ext)
            self.assertEqual(failed(wf), criteria, option)


class ReadOnly(unittest.TestCase):
    def test_scoring_writes_nothing(self):
        for wf in (ch15.cached_run(), ch15.cached_run("late_files",
                                                      day90=ch15.SUPPORTED_DAY90["late_files"])):
            before, n = simulation.log_hash(wf), len(wf.log)
            ch15.score(wf)
            simulation.supported(wf, ch15.specs(wf))
            self.assertEqual((simulation.log_hash(wf), len(wf.log)), (before, n))

    def test_the_scoring_section_records_no_decision(self):
        with open(os.path.join(ROOT, "maw", "modules", "simulation.py"), encoding="utf-8") as fh:
            src = fh.read()
        section = src.split("# SCORING START")[1].split("# SCORING END")[0]
        self.assertFalse(re.search(r"record_decision|\.record\(", section))


class Determinism(unittest.TestCase):
    def test_same_choices_same_world_same_hash(self):
        for w in ch15.WORLDS:
            a = ch15.run_chapter15(w)
            self.assertEqual(ch15.log_hash(a), ch15.log_hash(ch15.cached_run(w)), w)

    def test_three_worlds_three_hashes(self):
        hashes = {ch15.log_hash(ch15.cached_run(w)) for w in ch15.WORLDS}
        self.assertEqual(len(hashes), 3)


if __name__ == "__main__":
    unittest.main()
