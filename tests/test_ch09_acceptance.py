"""Chapter 9 v0.1 acceptance requirements (author, December 21): C09-01 to C09-03.

C09-01 Residual capacity overload: the Week 35 move reduces Teodor's overload and does not
resolve it; the Week 35 figures are estimates, not measurements; Frances owns a dated
follow-up that stays open while anyone in the team is over plan.
C09-02 Sampling never bypasses authority: a sample is a bounded trial that leaves the
review requirement unchanged; a brief with no first review is held, not approved or
released; the sample's acceptance rate is never a reading for every brief drafted.
C09-03 The review format never disables a mandatory control: by agent, the manager sees
less (an obligation can be overlooked), but the policy check, the restoration safeguard,
the escalation of an item carried twice and the open preventive actions all still operate.
"""
import unittest

from maw.core.model import ALLOW, DENY, REVIEW
from maw.modules import changes, incidents, mandate, policy, review
from maw.sim import kellbrook_ch9 as ch9

FORMATS = tuple(ch9.REVIEW_OPTIONS)


def run(review_by="by_person", allocation="controls_first"):
    return ch9.run_chapter9({"review": review_by, "allocation": allocation})


def text(d):
    return " ".join([d.choice, d.rationale, d.conditions] + list(d.evidence)).lower()


class C0901ResidualOverload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = run()
        cls.o = ch9.outcome()
        cls.move = [d for d in cls.wf.decisions.values() if d.kind == "capacity_allocation"][0]

    def test_week35_figures_are_an_estimate_from_the_lab(self):
        e = self.o["estimate35"]
        self.assertEqual(e, {"hana": 471, "teodor": 385})
        self.assertEqual((sum(e.values()), sum(review.PLANNED[p] for p in e)), (856, 735))
        self.assertEqual((480 - e["hana"], e["teodor"] - 255, 856 - 735), (9, 130, 121))
        self.assertIsNone(review.measured(self.wf, "teodor", 35))     # never a measurement
        self.assertIn("Estimate for Week 35, not measured: hana 471 of 480, teodor 385 of 255; "
                      "together 856 of 735", self.move.evidence)

    def test_week34_record_states_the_residual_overload_and_a_follow_up(self):
        self.assertIn("Residual overload: teodor 130 over; the team 121 over; this decision "
                      "reduces it and does not resolve it", self.move.evidence)
        self.assertEqual([(i, who, due) for i, _, who, due in self.o["follow_ups"]],
                         [(f"{self.move.decision_id}-F", "frances", 37)])
        self.assertIn("measure Weeks 35 and 36", self.o["follow_ups"][0][1])

    def test_redistribution_is_never_recorded_as_resolving_the_capacity_problem(self):
        for allocation in ch9.ALLOCATION_OPTIONS:
            wf = run(allocation=allocation)
            o = ch9.outcome({"allocation": allocation})
            for d in wf.decisions.values():
                t = text(d)
                for word in ("resolves", "resolved", "solved", "fixed the capacity"):
                    self.assertNotIn(word, t, (allocation, d.decision_id))
                if "resolve" in t:
                    self.assertIn("does not resolve", t, (allocation, d.decision_id))
            still = [p for p in review.TEAM if o["estimate35"][p] > review.PLANNED[p]]
            if still:
                self.assertEqual(len(o["follow_ups"]), 1, allocation)

    def test_the_capacity_item_stays_open_while_anyone_is_over_plan(self):
        wf = run()
        item = f"{self.move.decision_id}-F"
        self.assertEqual(review.over_plan(wf, 35), ["teodor"])
        with self.assertRaises(ValueError):
            review.record_owned(wf, {"owner": "frances", "due_week": 34, "choice": "Done",
                                     "rationale": "The move fits Hana", "evidence": ["D035"],
                                     "closes": [item]}, "frances")
        agenda = review.assemble_agenda(wf, 35, "person")
        self.assertIn(item, [r["id"] for r in agenda["dates"] if r["open"]])
        self.assertIn("Load: teodor over plan", agenda["to_decide"])
        self.assertIn(item, [r["id"] for r in review.obligations(wf, 37) if r["open"]])


class C0902SamplingNeverBypassesAuthority(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = run(allocation="sample_checks")

    def test_a_sample_is_a_bounded_trial_that_keeps_the_review_requirement(self):
        d = [d for d in self.wf.decisions.values() if d.kind == "capacity_allocation"][0]
        self.assertIn("Trial to Week 33", d.evidence)
        self.assertIn(review.HELD, d.evidence)
        self.assertEqual(review.holder(self.wf, "afternoon_checks_sampled", 33), "frances")
        self.assertEqual(review.holder(self.wf, "afternoon_checks_sampled", 35), "teodor")
        ends = ch9.review_decisions(self.wf, 34)[-1]["decisions"]
        self.assertIn("The sampling trial ends", " ".join(x["choice"] for x in ends))

    def test_unchecked_briefs_are_held_never_approved_or_released(self):
        status = ch9.release_status(self.wf)
        held = sorted(k for k, v in status.items() if v == "held")
        self.assertEqual(held, sorted(ch9.unchecked_briefs(self.wf)))
        self.assertEqual(len(held), 20)
        self.assertEqual(sum(k.endswith(f"-3-{ch9.RETURNED}") for k in held), 2)
        self.assertEqual({status[k] for k in held}, {"held"})

    def test_the_sample_rate_is_not_a_reading_for_all_briefs(self):
        g = ch9.g1_reading(self.wf)
        self.assertEqual((g["accepted"], g["reviewed"], g["drafted"], g["held"]), (40, 40, 60, 20))
        self.assertIsNone(g["reading_for_all_drafted"])
        o = ch9.outcome({"allocation": "sample_checks"})
        self.assertNotIn("100", " ".join(x["choice"] for x in o["week34_decisions"]))

    def test_policy_and_mandate_checks_still_apply_under_sampling(self):
        wf = run(allocation="sample_checks")
        self.assertEqual(policy.evaluate(wf.agents["gleaner"], wf.mandate("gleaner"),
                                         wf.requests[policy.submit(wf, "gleaner", "send_client_email",
                                                                   "assigned_engagement", "0")])[0], DENY)
        rid = policy.submit(wf, "gleaner", "final_recommendation", "assigned_engagement", "0")
        self.assertEqual(wf.rulings[rid].decision, REVIEW)
        self.assertFalse(policy.execute(wf, rid))                 # no approval, no release
        self.assertNotIn(rid, wf.executed)
        ok = policy.submit(wf, "gleaner", "draft_brief", "assigned_engagement", "0")
        self.assertEqual(wf.rulings[ok].decision, ALLOW)

    def test_a_sample_cannot_be_set_up_as_standing_practice(self):
        wf = ch9.ch8.run_chapter8()
        wf.clock.set(ch9.DECISION_AT)
        with self.assertRaises(ValueError):
            review.allocate(wf, "afternoon_checks_sampled", "teodor", "frances", "frances", "r", "c")
        with self.assertRaises(ValueError):
            review.allocate(wf, "first_afternoon_check", "teodor", "hana", "frances", "r", "c",
                            trial_until=33)


class C0903FormatNeverDisablesControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {f: run(review_by=f) for f in FORMATS}

    def test_policy_check_refuses_out_of_mandate_work_in_either_format(self):
        for f, wf in self.runs.items():
            for agent, task in (("gleaner", "send_client_email"),
                                ("plumbline", "change_project_status")):
                rid = policy.submit(wf, agent, task, "assigned_engagement", "0")
                self.assertEqual(wf.rulings[rid].decision, DENY, (f, agent))
                self.assertFalse(policy.execute(wf, rid), (f, agent))

    def test_restoration_safeguard_holds_in_either_format(self):
        for f in FORMATS:
            wf = run(review_by=f)
            with self.assertRaises(ValueError, msg=f):
                incidents.restore(wf, "INC001", "frances", "Restore again")
            iid = incidents.open_incident(wf, "gleaner", "Test only", "hana", "low", False)
            mandate.change_status(wf, "gleaner", "restricted", "frances", "Test only", ("x",))
            self.assertIn(iid, " ".join(review_safe(wf)), f)
            with self.assertRaises(ValueError, msg=f):
                mandate.change_status(wf, "gleaner", "active", "frances", "Back", ("x",))

    def test_an_item_carried_twice_is_escalated_in_either_format(self):
        for f, wf in self.runs.items():
            a = wf.ch9["agenda34"]
            shown = a["dates"] if f == "by_person" else a["escalated"]
            self.assertIn("INC001-4", [r["id"] for r in shown if r["escalated"]], f)
        by_agent = self.runs["by_agent"]
        lines = [x for d in by_agent.decisions.values() if d.kind == "weekly_review"
                 and d.subject == "Week 34" for x in d.evidence]
        self.assertTrue(any(x.startswith("Escalated, required in any format: INC001-4")
                            for x in lines))

    def test_preventive_actions_stay_open_in_either_format(self):
        for f, wf in self.runs.items():
            self.assertEqual(wf.incidents["INC001"]["actions"][3]["completed_at"], -1, f)
            self.assertIn("INC001-4", [r["id"] for r in review.obligations(wf, 34)], f)
            self.assertEqual(wf.incidents["INC001"]["status"], "closed", f)

    def test_by_agent_only_changes_what_the_manager_sees(self):
        a = self.runs["by_agent"].ch9["agenda34"]
        self.assertNotIn("dates", a)                      # overlooked by the manager...
        self.assertNotIn("load", a)
        ids = {r["id"] for r in review.obligations(self.runs["by_agent"], 34)}
        self.assertTrue({"MR-plumbline-W14", "MR-gleaner-W30", "INC001-4"} <= ids)   # ...not lost


def review_safe(wf):
    return changes.can_restore(wf, "gleaner")


if __name__ == "__main__":
    unittest.main()
