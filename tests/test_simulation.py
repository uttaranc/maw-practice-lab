"""Chapter 15: the general mechanism in maw/modules/simulation.py, tested on the record.

C15-01 the activation sequence; C15-05 criteria written before evidence and never rewritten,
and bounded continuation; C15-03 capacity; branching; the day-90 reading and decision. Most
tests branch the canonical Chapter 15 record at a moment and act on the copy.
"""
import copy
import unittest

from maw.core.clock import at
from maw.modules import delegation, exceptions, mandate, policy, registry, simulation
from maw.sim import kellbrook_ch15 as ch15

PACK, NOTES, QUESTIONS = ch15.PACK, ch15.NOTES, ch15.QUESTIONS
BEFORE_STEPS = at(55, 1, 8, 29)          # Monday of Week 55, before the first step


def canonical():
    return ch15.cached_run()


def moment(t, run=None):
    """The record as it stood at t, with the run's own state, to act on."""
    wf = run or canonical()
    b = simulation.as_of(wf, t)
    b.ch15 = copy.deepcopy(wf.ch15)
    return b


def lines():
    return ch15._lines(PACK)


def work_test(b, aid=PACK, passing=True):
    """C15-09: the work-quality test, on Week 54's hand-done work."""
    against, cases = ch15.WORK_TESTS[aid]
    simulation.record_work_test(b, aid, {c: passing for c in cases}, "hana", against)


def through_criteria(b, aid=PACK):
    simulation.record_baseline(b, aid, [ch15.TASK_OF[aid]], "hana")
    ch15._sheet(b, aid)
    simulation.record_objectives(b, aid, "hana")
    simulation.record_criteria(b, aid, ch15._lines(aid), "hana", 65)


class Sequence(unittest.TestCase):
    """C15-01: baseline; objectives with balancing measures and limits; the day-90 lines;
    onboarding with a passing test; then activation. Each refused while an earlier one is
    missing."""

    def test_objectives_refused_before_the_baseline(self):
        b = moment(BEFORE_STEPS)
        ch15._sheet(b, PACK)
        with self.assertRaises(PermissionError) as e:
            simulation.record_objectives(b, PACK, "hana")
        self.assertIn("manual baseline", str(e.exception))

    def test_criteria_refused_before_the_objectives(self):
        b = moment(BEFORE_STEPS)
        simulation.record_baseline(b, PACK, ["trading_pack"], "hana")
        with self.assertRaises(PermissionError) as e:
            simulation.record_criteria(b, PACK, lines(), "hana", 65)
        self.assertIn("objectives with balancing measures and limits", str(e.exception))

    def test_onboarding_refused_before_the_criteria(self):
        b = moment(BEFORE_STEPS)
        simulation.record_baseline(b, PACK, ["trading_pack"], "hana")
        ch15._sheet(b, PACK)
        simulation.record_objectives(b, PACK, "hana")
        with self.assertRaises(PermissionError) as e:
            simulation.onboard(b, PACK, "hana", 55)
        self.assertIn("written before any evidence", str(e.exception))

    def test_activation_refused_naming_every_missing_step(self):
        b = moment(BEFORE_STEPS)
        with self.assertRaises(PermissionError) as e:
            simulation.activate(b, PACK, "hana", "Go")
        for name in simulation.STEP_NAMES.values():
            self.assertIn(name, str(e.exception))
        self.assertEqual(b.agents[PACK].status, "proposed")

    def test_the_full_sequence_activates(self):
        b = moment(BEFORE_STEPS)
        through_criteria(b)
        policy.run_test_pack(b, PACK, ch15._cases(b, PACK), "hana")
        work_test(b)
        simulation.onboard(b, PACK, "hana", 55)
        simulation.activate(b, PACK, "hana", "Every step done")
        self.assertEqual(b.agents[PACK].status, "active")

    def test_a_mandate_changed_after_onboarding_is_refused(self):
        b = moment(BEFORE_STEPS)
        through_criteria(b)
        policy.run_test_pack(b, PACK, ch15._cases(b, PACK), "hana")
        work_test(b)
        simulation.onboard(b, PACK, "hana", 55)
        m = b.mandate(PACK)
        mandate.issue_mandate(b, PACK, "hana", m.purpose, m.permitted_tasks, m.permitted_data,
                              m.prohibited_tasks | {"x"}, set(), set(m.approvers), "0",
                              m.stopping_rule, 65, restricted_tasks=m.restricted_tasks)
        with self.assertRaises(PermissionError) as e:
            simulation.activate(b, PACK, "hana", "Go")
        self.assertIn("changed after onboarding", str(e.exception))

    def test_a_baseline_needs_two_hand_timings(self):
        b = moment(BEFORE_STEPS)
        delegation.define_task(b, "one_off", "Once", "low", True, 1, "low", "hana")
        delegation.time_task(b, "one_off", 30, "hana", "hana")
        with self.assertRaises(PermissionError):
            simulation.record_baseline(b, PACK, ["one_off"], "hana")

    def test_a_single_target_is_refused(self):
        b = moment(BEFORE_STEPS)
        b.ch15["choices"] = dict(b.ch15["choices"], objectives="single_target")
        simulation.record_baseline(b, PACK, ["trading_pack"], "hana")
        ch15._sheet(b, PACK)
        with self.assertRaises(PermissionError) as e:
            simulation.record_objectives(b, PACK, "hana")
        self.assertIn("single target is not enough", str(e.exception))

    def test_day30_reads_lines_written_before_activation(self):
        wf = canonical()
        for aid in ch15.AGENTS:
            act = simulation._kind(wf, simulation.ACTIVATION, aid)[0]
            for c in simulation.criteria(wf, aid):
                d = wf.decisions[c["decision_id"]]
                self.assertLess(d.decided_at, act.decided_at)
                self.assertLess(d.decided_at, at(57, 1))


class Criteria(unittest.TestCase):
    """C15-05: written before any evidence, never rewritten; a change is a new dated line."""

    def test_lines_need_a_scale_and_a_stop(self):
        b = moment(BEFORE_STEPS)
        simulation.record_baseline(b, PACK, ["trading_pack"], "hana")
        ch15._sheet(b, PACK)
        simulation.record_objectives(b, PACK, "hana")
        only = [x for x in lines() if x["role"] == "scale"]
        with self.assertRaises(ValueError):
            simulation.record_criteria(b, PACK, only, "hana", 65)

    def test_a_line_reads_an_existing_check(self):
        b = moment(BEFORE_STEPS)
        simulation.record_baseline(b, PACK, ["trading_pack"], "hana")
        ch15._sheet(b, PACK)
        simulation.record_objectives(b, PACK, "hana")
        bad = lines() + [dict(role="scale", reads="agents_in_use", op=">=", threshold="3",
                              text="More agents")]
        with self.assertRaises(ValueError):
            simulation.record_criteria(b, PACK, bad, "hana", 65)

    def test_lines_cannot_be_written_once_evidence_exists(self):
        b = moment(at(60, 1, 9, 0))
        with self.assertRaises(PermissionError) as e:
            simulation.record_criteria(b, PACK, lines(), "hana", 65)
        self.assertIn("evidence already exists", str(e.exception))

    def test_a_change_after_evidence_is_a_new_line_that_does_not_judge(self):
        b = moment(at(60, 1, 9, 0))
        before = simulation.criteria(b, NOTES)
        log = b.log.to_jsonl()
        simulation.revise_criterion(b, before[0]["id"], "Net released time at least a third",
                                    ">=", "0.33", "hana", "The second analyst's practice moved")
        self.assertTrue(b.log.to_jsonl().startswith(log))
        self.assertEqual(simulation.criteria(b, NOTES), before)
        every = simulation.criteria(b, NOTES, judged=False)
        self.assertEqual(len(every), len(before) + 1)
        self.assertFalse(every[-1]["before_evidence"])
        self.assertEqual(every[-1]["supersedes"], before[0]["id"])

    def test_a_change_before_any_evidence_supersedes(self):
        b = moment(BEFORE_STEPS)
        through_criteria(b)
        first = simulation.criteria(b, PACK)[0]
        simulation.revise_criterion(b, first["id"], "Net at least 0.6", ">=", "0.6", "hana",
                                    "Written again before any evidence")
        judged = simulation.criteria(b, PACK)
        self.assertNotIn(first["id"], [x["id"] for x in judged])
        self.assertEqual(judged[-1]["threshold"], "0.6")

    def test_a_preference_is_never_read_as_evidence(self):
        b = moment(ch15.DAY90_AT - 1)
        s1 = simulation.supported(b, ch15.specs(b))
        simulation.record_preference(b, NOTES, ch15.SECOND, "Keep it", "hana")
        s2 = simulation.supported(b, ch15.specs(b))
        self.assertEqual({a: v["supported"] for a, v in s1["agents"].items()},
                         {a: v["supported"] for a, v in s2["agents"].items()})

    def test_changing_the_practice_leaves_the_lines(self):
        b = moment(ch15.DAY90_AT - 1)
        before = simulation.criteria(b, NOTES, judged=False)
        simulation.change_practice(b, ch15.SECOND, "Judging the notes", "Writing one by hand",
                                   "hana", "Asked for", "The hand-written visit ends", [66])
        self.assertEqual(simulation.criteria(b, NOTES, judged=False), before)


class Onboarding(unittest.TestCase):
    def setUp(self):
        self.b = moment(BEFORE_STEPS)
        through_criteria(self.b)
        policy.run_test_pack(self.b, PACK, ch15._cases(self.b, PACK), "hana")

    def test_a_group_is_not_a_named_owner(self):
        registry.assign_owner(self.b, PACK, "retail_team", ch15.SENIOR, "hana", "x")
        with self.assertRaises(PermissionError) as e:
            simulation.onboard(self.b, PACK, "hana", 55)
        self.assertIn("a group is not a named person", str(e.exception))

    def test_every_kind_of_stopped_item_has_a_named_owner(self):
        exceptions.set_routing(self.b, PACK, {"other": "retail_team"}, "hana", "x")
        with self.assertRaises(PermissionError) as e:
            simulation.onboard(self.b, PACK, "hana", 55)
        self.assertIn("queue owner", str(e.exception))

    def test_no_passing_test_no_onboarding(self):
        b = moment(BEFORE_STEPS)
        through_criteria(b, NOTES)
        with self.assertRaises(PermissionError) as e:
            simulation.onboard(b, NOTES, "hana", 55)
        self.assertIn("no passing test", str(e.exception))


class Capacity(unittest.TestCase):
    def test_allocation_refused_over_capacity(self):
        b = moment(at(60, 1, 9, 0))
        with self.assertRaises(PermissionError):
            simulation.allocate(b, ch15.TEAM, "hana", 121, 60, "hana", "x")

    def test_a_knowing_approval_is_recorded(self):
        b = moment(at(60, 1, 9, 0))
        simulation.allocate(b, ch15.TEAM, "hana", 200, 60, "hana", "x", knowingly_over=True)
        rows = simulation._kind(b, simulation.OVER_APPROVAL, "hana")
        self.assertIn("Planned: 200", rows[-1].evidence)

    def test_capacity_must_be_established_first(self):
        b = moment(at(53, 2, 14, 0))
        with self.assertRaises(PermissionError) as e:
            simulation.allocate(b, ch15.TEAM, ch15.SENIOR, 60, 53, "hana", "x")
        self.assertIn("not established", str(e.exception))

    def test_out_of_hours_minutes_come_from_timestamps(self):
        wf = canonical()
        own = sum(exceptions.out_of_hours_minutes(e.at, e.minutes) for e in wf.efforts
                  if e.person_id == ch15.SECOND and e.agent_id
                  and simulation.week_of(e.at) == 59)
        self.assertEqual(simulation.out_of_hours(wf, ch15.SECOND, 59), own)
        self.assertEqual(own, 60)

    def test_four_kinds_of_finding(self):
        kinds = set()
        for choices in ({}, {"review_design": "hana_reviews"},
                        {"evening_queue": "thank_and_leave"}, {"handover": "keep_queue"}):
            wf = ch15.cached_run(choices=choices)
            kinds |= {f["finding"] for f in simulation.overload_findings(
                wf, ch15.PEOPLE, ch15.WEEKS)}
        # C15-10: out-of-hours work inside capacity is named as such, not as an overload.
        self.assertEqual(kinds, {"knowingly approved",
                                 "unplanned out-of-hours work corrected promptly",
                                 "recurring out-of-hours work not corrected",
                                 "unplanned out-of-hours work not acted on"})


class Day90(unittest.TestCase):
    def test_four_levels_and_who_carries_the_work(self):
        b = moment(ch15.DAY90_AT)
        record = ch15._record90(b, ch15.CANONICAL_DAY90)
        for drop in ("levels", "carry", "would_change"):
            r = dict(record)
            r.pop(drop)
            with self.assertRaises(ValueError):
                simulation.decide_day90(b, ch15.CANONICAL_DAY90, "hana", r)

    def test_an_extension_must_be_bounded(self):
        b = moment(ch15.DAY90_AT)
        record = ch15._record90(b, {NOTES: "extend"})
        good = {"question": "Does checking fall?", "owner": "hana", "review_week": 69,
                "settle": "Four weeks of checking"}
        for bad in (None, dict(good, review_week=65), dict(good, review_week=80),
                    dict(good, question=""), dict(good, settle=""),
                    dict(good, owner="retail_team")):
            with self.assertRaises((PermissionError, ValueError)):
                simulation.decide_day90(simulation.branch(b), {NOTES: "extend"}, "hana", record,
                                        {NOTES: bad} if bad else {})
        d = simulation.decide_day90(b, {NOTES: "extend"}, "hana", record, {NOTES: good})
        self.assertIn("Extension review: rt01: Week 69", d.evidence)

    def test_no_extension_while_an_incident_is_open(self):
        b = moment(at(59, 3, 12, 0))
        record = ch15._record90(b, {QUESTIONS: "extend"})
        with self.assertRaises(PermissionError) as e:
            simulation.decide_day90(b, {QUESTIONS: "extend"}, "hana", record,
                                    {QUESTIONS: {"question": "q", "owner": "hana",
                                                 "review_week": 65, "settle": "s"}})
        self.assertIn("safety limits", str(e.exception))

    def test_no_extension_while_a_checker_is_over_capacity(self):
        busy = ch15.cached_run("busy_february")
        b = moment(at(60, 1, 9, 0), busy)
        record = ch15._record90(b, {PACK: "extend"})
        with self.assertRaises(PermissionError) as e:
            simulation.decide_day90(b, {PACK: "extend"}, "hana", record,
                                    {PACK: {"question": "q", "owner": "hana",
                                            "review_week": 64, "settle": "s"}})
        self.assertIn("capacity limits", str(e.exception))

    def test_no_decision_is_no_decision(self):
        self.assertIsNone(simulation.day90(canonical()))
        d = simulation.day90(ch15.cached_run(day90=ch15.CANONICAL_DAY90))
        self.assertEqual((d["choices"], d["family"]), (ch15.CANONICAL_DAY90, "adjust"))

    def test_families(self):
        self.assertEqual(simulation.family_of({"a": "retire", "b": "retire"}), "stop")
        self.assertEqual(simulation.family_of({"a": "scale", "b": "keep"}), "scale")
        self.assertEqual(simulation.family_of({"a": "keep", "b": "retire"}), "adjust")


class Branching(unittest.TestCase):
    def test_a_branch_never_touches_the_original(self):
        wf = canonical()
        before = simulation.log_hash(wf)
        b = simulation.branch(wf)
        simulation.record_preference(b, NOTES, ch15.SECOND, "Keep it", "hana")
        self.assertEqual(simulation.log_hash(wf), before)
        self.assertNotEqual(simulation.log_hash(b), before)

    def test_without_a_baseline_nothing_can_be_judged(self):
        wf = ch15.cached_run(choices={"baseline": "skip"})
        s = simulation.supported(wf, ch15.specs(wf))
        self.assertTrue(all(not v["supported"] for v in s["agents"].values()))
        self.assertEqual(s["team"], set())


class Duties(unittest.TestCase):
    def test_residual_duties_before_and_after(self):
        base = ch15.base_record()
        self.assertTrue(simulation.residual_duties(base, "hana", ch15.TEAM, 52))
        self.assertEqual(simulation.residual_duties(canonical(), "hana", ch15.TEAM, 53), [])

    def test_a_duty_goes_to_someone_else_and_named(self):
        b = moment(at(53, 2, 14, 0))
        with self.assertRaises(ValueError):
            simulation.record_role_duty(b, "hana", "x", "person", "hana", "frances")
        with self.assertRaises(ValueError):
            simulation.record_role_duty(b, "hana", "x", "person", "retail_team", "frances")


if __name__ == "__main__":
    unittest.main()
