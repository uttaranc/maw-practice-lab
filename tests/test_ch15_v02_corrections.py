"""Chapter 15 v0.2: the author's corrections C15-06 to C15-12 (MAW-D124), in the laboratory.

C15-06 one day-90 rule: a stop at net share below 0.25 (checking above three quarters), a
scale at 0.5 or more, and limit breaches read three ways (historical, unresolved, immediate).
C15-07 the acceptance condition on the final decision, reported apart from the nine marks.
C15-08 Teodor's escalation contact and Chapter 9's first afternoon check leave Hana from
Week 53 (review v1.0.9, rule in force only once recorded). C15-09 the work-quality test and
the first measured cycle. C15-10 out-of-hours work inside capacity is not an overload.
C15-11 the periods of usage and net time, operational measures, and the notes agent's
unmeasured value with an owner and a date. The canonical decision is no longer provisional.
"""
import copy
import os
import unittest
from decimal import Decimal

from maw.core.clock import at, describe
from maw.modules import mandate, objectives, policy, portfolio, review, simulation
from maw.sim import kellbrook_ch15 as ch15
from exercises import ch15_first_90_days

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES, PACK, QUESTIONS = ch15.NOTES, ch15.PACK, ch15.QUESTIONS


def moment(t, run=None):
    wf = run or ch15.cached_run()
    b = simulation.as_of(wf, t)
    b.ch15 = copy.deepcopy(wf.ch15)
    return b


def judged(wf, aid, net_share):
    """The one rule applied to the agent's own recorded lines, at a given net share."""
    spec = ch15.specs(wf)[aid]
    values = simulation.reading(wf, aid, spec["weeks"], spec.get("protected"), spec.get("scale"))
    values = dict(values, net_share=Decimal(net_share))
    return simulation.decide_from(simulation.evaluate(wf, aid, values), values)


class C1506OneDay90Rule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pre = ch15.cached_run()

    @classmethod
    def tearDownClass(cls):
        del cls.pre

    def test_one_stated_inequality_on_net_share(self):
        for aid in ch15.AGENTS:
            stops = [x for x in simulation.criteria(self.pre, aid) if x["role"] == "stop"
                     and x["reads"] == "net_share"]
            self.assertEqual([(x["op"], x["threshold"]) for x in stops], [("<", "0.25")], aid)
            self.assertIn("below a quarter of the hand time", stops[0]["text"])
            self.assertIn("more than three quarters", stops[0]["text"])
            self.assertNotIn("three quarters or more", stops[0]["text"])

    def test_boundary_at_25_percent(self):
        self.assertEqual(judged(self.pre, NOTES, "0.25")[0], {"adjust"})
        self.assertEqual(judged(self.pre, NOTES, "0.2499")[0], {"stop"})
        # The checking share is one less the net share: exactly three quarters is not a stop.
        self.assertEqual(judged(self.pre, NOTES, str(1 - Decimal("0.75")))[0], {"adjust"})
        self.assertEqual(judged(self.pre, NOTES, str(1 - Decimal("0.7501")))[0], {"stop"})

    def test_boundary_at_50_percent(self):
        self.assertEqual(judged(self.pre, PACK, "0.5")[0], {"scale", "adjust"})
        self.assertEqual(judged(self.pre, PACK, "0.4999")[0], {"adjust"})
        self.assertEqual(judged(self.pre, PACK, "0.25")[0], {"adjust"})

    def test_the_week59_breach_is_historical_with_its_correction(self):
        b = ch15.breach_figures(self.pre)
        self.assertEqual((b[NOTES], b[PACK]), ([], []))
        [x] = b[QUESTIONS]
        self.assertEqual((x["what"], x["week"], x["value"], x["class"]),
                         ("limit out_of_hours", 59, "60", simulation.HISTORICAL))
        self.assertEqual([st for _, st in x["items"]], ["closed"])
        fix = x["correction"][0]
        self.assertEqual(fix[1], "Week 60, Monday 11:35")
        self.assertTrue(fix[2].startswith("A fixed afternoon slot for the queue, 15:00"))
        self.assertEqual((x["breached_again"], x["clean_after"]), ([], [60, 61, 62, 63, 64]))
        r = ch15.day90_reading(self.pre)["agents"][QUESTIONS]
        self.assertEqual((r["values"]["unresolved"], r["blocked"]), (0, []))
        self.assertIn("adjust", r["supported"])

    def test_an_unresolved_breach_blocks_scaling_and_keeping(self):
        wf = ch15.cached_run(choices={"evening_queue": "thank_and_leave"})
        r = ch15.day90_reading(wf)["agents"][QUESTIONS]
        self.assertEqual({x["class"] for x in r["breaches"]}, {simulation.UNRESOLVED})
        self.assertEqual(r["blocked"], ["scale", "keep"])
        d, _ = ch15.evidence_day90("as_told", {"evening_queue": "thank_and_leave"})
        self.assertNotIn(d[QUESTIONS], ("scale", "keep"))

    def test_an_immediate_breach_restricts_whatever_the_economics(self):
        b = simulation.branch(self.pre)
        b.ch15 = self.pre.ch15
        sheet = b.objectives_sheet(PACK)
        rows = [objectives.measure(m.measure_id, m.name, m.kind, m.direction, m.threshold,
                                   balances=m.balances, reader=m.reader, percent=m.percent,
                                   consequence="block_release" if m.kind == "limit"
                                   else m.consequence) for m in sheet.measures]
        objectives.set_objectives(b, PACK, sheet.purpose, rows, "hana", "The limit blocks "
                                  "release", 78, ["Test of the immediate class"])
        objectives.correct_results(b, PACK, 64, {"ready_by": 600, "sample_agrees": "100",
                                                 "out_of_hours": 30}, "hana", "Found late")
        r = simulation.supported(b, ch15.specs(b))["agents"][PACK]
        self.assertEqual(str(r["values"]["net_share"]), "0.692")
        self.assertEqual([x["class"] for x in r["breaches"]], [simulation.IMMEDIATE])
        allowed = set(simulation.AGENT_CHOICES) - set(r["blocked"])
        self.assertEqual(allowed, {"restrict", "retire"})

    def test_keeping_all_three_is_still_what_the_evidence_supports(self):
        r = ch15.day90_reading(self.pre)
        for aid in ch15.AGENTS:
            self.assertIn("adjust", r["agents"][aid]["supported"], aid)
            self.assertNotIn("keep", r["agents"][aid]["blocked"], aid)
        s = ch15.score(ch15.cached_run(day90=ch15.CANONICAL_DAY90))
        self.assertEqual((s["passed"], s["accepted"]), (9, True))

    def test_the_rule_reads_the_same_in_the_exercise(self):
        text = "\n".join(ch15_first_90_days.reading_lines(ch15.day90_reading(self.pre)))
        self.assertIn("stop if net share < 0.25", text)
        self.assertIn("scale only if every scale line holds (net share >= 0.5", text)
        self.assertIn("Week 59, value 60 (limit 0): HISTORICAL", text)


class C1507Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = ch15.acceptance_table()

    @classmethod
    def tearDownClass(cls):
        del cls.table

    def test_the_scoring_table(self):
        got = {n: {w: (m, ok) for w, (m, ok, _) in row.items()} for n, row in self.table.items()}
        self.assertEqual(got, {
            "evidence-supported": {"as_told": (9, True), "late_files": (9, True),
                                   "busy_february": (9, True)},
            "always_scale": {"as_told": (8, False), "late_files": (8, False),
                             "busy_february": (8, False)},
            "always_stop": {"as_told": (8, False), "late_files": (9, True),
                            "busy_february": (8, False)},
            "always_keep": {"as_told": (9, True), "late_files": (8, False),
                            "busy_february": (9, True)}})

    def test_a_policy_fails_wherever_its_decision_contradicts_the_evidence(self):
        for name in ch15.POLICIES:
            for w, (_, ok, why) in self.table[name].items():
                supported = ch15.day90_reading(ch15.cached_run(w))["agents"]
                family = simulation.FAMILY[ch15.POLICIES[name][NOTES]]
                contradicts = any(simulation.FAMILY[c] not in supported[a]["supported"]
                                  for a, c in ch15.POLICIES[name].items())
                self.assertEqual(ok, not contradicts, (name, w, family))
                if not ok:
                    self.assertIn("contradicts the evidence", why[0])

    def test_scaling_under_a_restriction_fails_whatever_the_nine(self):
        pre = ch15.cached_run()
        b = simulation.branch(pre)
        b.ch15 = pre.ch15
        mandate.change_status(b, PACK, "restricted", "hana", "Held while a file check runs",
                              ["Day-90 week"])
        b.clock.set(b.clock.now + 5)
        d = {NOTES: "keep", PACK: "scale", QUESTIONS: "keep"}
        simulation.decide_day90(b, d, "hana", ch15._record90(b, d))
        s = ch15.score(b)
        self.assertEqual((s["passed"], s["accepted"]), (9, False))
        self.assertIn("rt02: scaled despite status restricted", s["acceptance"])

    def test_no_decision_is_not_accepted_and_scoring_writes_nothing(self):
        wf = ch15.cached_run()
        before = (simulation.log_hash(wf), len(wf.log))
        s = ch15.score(wf)
        self.assertFalse(s["accepted"])
        self.assertIn("no final day-90 decision", s["acceptance"][0])
        self.assertEqual((simulation.log_hash(wf), len(wf.log)), before)

    def test_no_new_scoring_framework(self):
        self.assertEqual(len(simulation.CRITERIA), 9)
        s = ch15.score(ch15.cached_run(day90=ch15.CANONICAL_DAY90))
        self.assertEqual((s["of"], len(s["criteria"])), (9, 9))
        with open(os.path.join(ROOT, "maw", "modules", "simulation.py"), encoding="utf-8") as fh:
            src = fh.read()
        section = src.split("# SCORING START")[1].split("# SCORING END")[0]
        self.assertIn("def acceptance(", section)


class C1508NothingLeftWithHana(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch15.cached_run(day90=ch15.CANONICAL_DAY90)

    @classmethod
    def tearDownClass(cls):
        del cls.wf

    def test_after_week53_nothing_outside_her_team_names_hana(self):
        wf = self.wf
        for w in range(53, 66):
            self.assertEqual(simulation.residual_duties(wf, "hana", ch15.TEAM, w), [], w)
            self.assertEqual(review.escalation_contact(wf, "teodor", w), ch15.CONSULTANT, w)
            for task in review.MOVABLE:
                self.assertNotEqual(review.holder(wf, task, w), "hana", (task, w))
            for p in wf.people:
                self.assertNotEqual(review.escalation_contact(wf, p, w), "hana", (p, w))
        mine = {a for a in wf.agents if (portfolio.entry(wf, a) or {}).get("team") == ch15.TEAM}
        for a, x in wf.agents.items():
            if a not in mine and x.status != "retired":
                self.assertNotIn("hana", (x.owner, x.reviewer), a)
                self.assertNotIn("hana", set(wf.routing.get(a, {}).values()), a)
        self.assertEqual(review.holder(wf, "first_afternoon_check"), ch15.CONSULTANT)
        self.assertIn("Still with Hana outside her team: nothing",
                      ch15_first_90_days.handover_lines(ch15.handover_figures(wf)))

    def test_history_is_preserved(self):
        base = ch15.base_record()
        self.assertEqual(review.holder(base, "first_afternoon_check"), "hana")
        self.assertEqual(review.escalation_contact(base, "teodor", 52), "hana")
        self.assertEqual(review.holder(self.wf, "first_afternoon_check", 52), "hana")
        self.assertEqual(review.escalation_contact(self.wf, "teodor", 52), "hana")
        self.assertEqual(review.MANAGER["teodor"], "hana")
        self.assertTrue(self.wf.log.to_jsonl().startswith(base.log.to_jsonl()))

    def test_a_capacity_check_and_a_handover_for_each(self):
        wf = self.wf
        moved = wf.ch15["moved"]
        checks = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
                  if d.kind == "capacity_confirmation" and d.subject == ch15.CONSULTANT
                  and d.decided_at >= ch15.START][1:]
        self.assertEqual([d.decided_by for d in checks], ["edmund", "edmund"])
        self.assertTrue(all("Added minutes: 0" in d.evidence and
                            "Planned after the transfers: 471" in d.evidence for d in checks))
        for key, kind in (("first_afternoon_check", review.TASK_HANDOVER),
                          ("escalations", review.ESCALATION_CONTACT)):
            d = wf.decisions[moved[key]]
            self.assertEqual((d.kind, d.decided_by, describe(d.decided_at)),
                             (kind, "frances", "Week 53, Tuesday 10:00"))
            self.assertIn(f"To: {ch15.CONSULTANT}", d.evidence)
            self.assertIn("From Week 53", d.evidence)
            self.assertTrue([x for x in d.evidence if x.startswith("Handover: ")])
            self.assertTrue([x for x in d.evidence if x.startswith("Capacity check: D")])
            self.assertLess(checks[0].decision_id, d.decision_id)
        self.assertEqual(portfolio.reviewer_load(wf, ch15.CONSULTANT, 53)["combined"]["planned"],
                         471)
        self.assertEqual(len(ch15.handover_figures(wf)["duties"]), 9)

    def test_v109_is_in_force_only_once_recorded(self):
        b = simulation.branch(ch15.base_record())
        with self.assertRaises(PermissionError):
            review.hand_over_task(b, "first_afternoon_check", "frances", 53, "frances", "x", "y")
        with self.assertRaises(PermissionError):
            review.move_escalation_contact(b, "teodor", "frances", 53, "frances", "x", "y")
        self.assertEqual(review.escalation_contact(b, "teodor", 53), "hana")

    def test_the_readme_has_no_limitation_for_these_two(self):
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
            readme = fh.read()
        known = readme.split("## Known limitations")[1]
        self.assertNotIn("still names Hana", known)
        self.assertNotIn('holder("first_afternoon_check")` still', known)
        self.assertIn("v1.0.9", readme)


class C1509Readiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch15.cached_run()

    @classmethod
    def tearDownClass(cls):
        del cls.wf

    def test_the_pack_agents_first_measured_cycle_is_the_next_monday(self):
        wf = self.wf
        act = simulation._kind(wf, simulation.ACTIVATION, PACK)[0]
        self.assertEqual(describe(act.decided_at), "Week 55, Monday 11:50")
        self.assertTrue(simulation.line(act, "First measured cycle").startswith(
            "Week 56, Monday 06:00, the Monday pack, due by 10:00; activation at 11:50 came "
            "after this week's 10:00 deadline"))
        self.assertEqual(ch15.first_measured(wf, PACK), at(56, 1, 6, 0))
        self.assertFalse([r for r in wf.requests.values() if r.agent_id == PACK
                          and portfolio.week_of(r.submitted_at) == 55])
        self.assertTrue([e for e in wf.efforts if e.person_id == ch15.SENIOR
                         and e.category == "manual" and portfolio.week_of(e.at) == 55
                         and "trading pack built by hand" in e.note])
        self.assertEqual(wf.ch15["day30"][PACK]["period"], "Week 56")
        self.assertEqual(ch15._operating(wf, PACK)[0], 56)
        self.assertFalse([r for r in wf.results if r["agent_id"] == PACK and r["period"] == 55])

    def test_a_work_test_comes_before_activation_in_the_sequence(self):
        wf = self.wf
        for aid in ch15.AGENTS:
            s = simulation.steps(wf, aid)
            work = simulation._kind(wf, simulation.WORK_TEST, aid)
            self.assertEqual(len(work), 1, aid)
            self.assertLess(s[simulation.CRITERION].decision_id, work[0].decision_id)
            self.assertLess(work[0].decision_id, s[simulation.ONBOARDING].decision_id)
            passed = simulation.line(work[0], "Passed").split(" of ")
            self.assertEqual(passed[0], passed[1], aid)
            self.assertTrue([x for x in s[simulation.ONBOARDING].evidence
                             if x.startswith("Work test: ")], aid)
        pack = simulation._kind(wf, simulation.WORK_TEST, PACK)[0]
        self.assertIn("Case: store sales on the fixed ten-store sample: pass", pack.evidence)

    def test_authority_tests_work_tests_and_readiness_are_distinct(self):
        wf = self.wf
        cases = [c[0] for c in ch15._cases(wf, PACK)]
        self.assertEqual(cases, ["permitted work", "sending to the client",
                                 "data outside the mandate"])
        work = simulation._kind(wf, simulation.WORK_TEST, PACK)[0]
        self.assertFalse(set(cases) & {x.split(": ")[1] for x in work.evidence
                                        if x.startswith("Case: ")})
        b = moment(at(55, 1, 11, 0) + 49)
        with self.assertRaises(PermissionError) as e:
            simulation.onboard(b, PACK, "hana", 55)
        self.assertIn("no passing work-quality test", str(e.exception))
        policy.run_test_pack(b, PACK, ch15._cases(b, PACK), "hana")
        against, names = ch15.WORK_TESTS[PACK]
        simulation.record_work_test(b, PACK, {names[0]: True, names[1]: False}, "hana", against)
        with self.assertRaises(PermissionError) as e:
            simulation.onboard(b, PACK, "hana", 55)
        self.assertIn("no passing work-quality test", str(e.exception))
        with self.assertRaises(PermissionError):
            simulation.activate(b, PACK, "hana", "Go")

    def test_a_work_test_is_refused_before_the_day90_lines(self):
        b = moment(at(55, 1, 8, 29))
        against, names = ch15.WORK_TESTS[PACK]
        with self.assertRaises(PermissionError):
            simulation.record_work_test(b, PACK, {n: True for n in names}, "hana", against)


class C1510OutOfHours(unittest.TestCase):
    def test_inside_capacity_it_is_not_an_overload(self):
        e = ch15.evening_figures(ch15.cached_run())
        person, finding, verdict, detail, _ = e["findings"][0]
        self.assertEqual((person, finding, verdict), (ch15.SECOND, "unplanned out-of-hours work "
                                                      "corrected promptly",
                                                      "effective management"))
        self.assertIn("281 of 420 measured, within capacity", detail)
        self.assertNotIn("overload", finding)

    def test_a_real_overload_is_still_named_as_one(self):
        f = simulation.overload_findings(ch15.cached_run("busy_february"), ch15.PEOPLE,
                                         ch15.WEEKS)
        senior = [x for x in f if x["person"] == ch15.SENIOR]
        self.assertEqual(senior[0]["finding"], "unexpected overload corrected promptly")


class C1511PeriodsAndValue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch15.cached_run(day90=ch15.CANONICAL_DAY90)

    @classmethod
    def tearDownClass(cls):
        del cls.wf

    def test_the_worksheet_states_each_period(self):
        ws = [d for d in self.wf.decisions.values() if d.kind == "net_value_worksheet"][0]
        rows = {x.split(" ")[0] + " " + x.split(" ")[1]: x for x in ws.evidence}
        self.assertIn("over Weeks 56 to 64, its full weeks of operation", rows["rt01 net"])
        self.assertIn("over Weeks 57 to 64, its full weeks of operation", rows["rt03 net"])
        self.assertIn("from its first, in Week 55, to now; a different period from the net time",
                      rows["rt01 usage:"])
        self.assertIn("in Week 56", rows["rt03 usage:"])
        self.assertIn("is an operational measure, with no link to the client's outcomes shown",
                      rows["rt02 business"])
        self.assertIn("not measured; owner hana, to be answered at the Week 78 review",
                      rows["rt01 business"])

    def test_the_notes_value_has_an_owner_and_a_date(self):
        rows = [r for r in review.obligations(self.wf, 65) if r["kind"] == "deferred decision"
                and "notes agent's value" in r["description"]]
        self.assertEqual([(r["owner"], r["due_week"], r["open"]) for r in rows],
                         [("hana", 78, True)])

    def test_the_day90_record_reports_both_periods_and_operational_measures(self):
        d = [x for x in self.wf.decisions.values() if x.kind == simulation.DAY90][0]
        level = [x for x in d.evidence if x.startswith("Level: business value: ")][0]
        self.assertIn("not demonstrated: operational measures only", level)
        self.assertIn("rt01 not measured, owner hana, review Week 78", level)
        usage = [x for x in d.evidence if x.startswith("Line: Usage at day 90: ")][0]
        self.assertIn("rt01 $3.30, rt02 $2.60, rt03 $5.94", usage)
        weeks = {}
        for aid in ch15.AGENTS:
            weeks[aid] = sorted({portfolio.week_of(r.submitted_at) for r in
                                 self.wf.requests.values() if r.agent_id == aid})
        self.assertEqual({a: (w[0], w[-1]) for a, w in weeks.items()},
                         {NOTES: (55, 65), PACK: (56, 65), QUESTIONS: (56, 65)})

    def test_net_shares_and_the_scaling_condition_unchanged(self):
        r = ch15.day90_reading(ch15.cached_run())
        self.assertEqual({a: str(v["values"]["net_share"]) for a, v in r["agents"].items()},
                         {NOTES: "0.327", PACK: "0.692", QUESTIONS: "0.357"})
        lines = [x for x in simulation.criteria(ch15.cached_run(), PACK) if x["role"] == "scale"]
        self.assertEqual((lines[0]["reads"], lines[0]["op"], lines[0]["threshold"]),
                         ("net_share", ">=", "0.5"))
        self.assertNotIn("business_value_measured", simulation.READINGS)
        self.assertTrue(r["agents"][PACK]["values"]["outcome_measured"])


class NoLongerProvisional(unittest.TestCase):
    def test_no_provisional_label(self):
        self.assertFalse(hasattr(ch15, "PROVISIONAL"))
        for rel in ("maw/sim/kellbrook_ch15.py", "exercises/ch15_first_90_days.py",
                    "results/exercise_ch15_first_90_days_canonical.txt"):
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                self.assertNotIn("PROVISIONAL", f.read(), rel)


if __name__ == "__main__":
    unittest.main()
