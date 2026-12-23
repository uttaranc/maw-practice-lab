"""Chapter 12 unit tests: the authority review (maw/modules/authority.py).

Each test works on a replayed copy of the canonical end of Chapter 10, so nothing is shared.
"""
import unittest

from maw.core.workforce import Workforce
from maw.modules import authority, policy
from maw.modules import mandate as mandate_module
from maw.sim import kellbrook_ch10 as ch10
from maw.sim import kellbrook_ch12 as ch12

RID = "AR900"
ELIG = ["Customer service and returns"]


class Authority(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = ch10.run_chapter10()

    def fresh(self):
        wf = Workforce.replay(self.base.log)
        mandate_module.require_authority_review(wf, "frances", ch12.RULE_RATIONALE)
        authority.open_review(wf, RID, "plumbline", ch12.RESPONSIBILITY, ch12.DIFFERENCE,
                              "edmund", "frances", "edmund")
        return wf

    def shadow(self, wf, eid="S1"):
        authority.add_evidence(wf, RID, eid, "independent_verification",
                               "Shadow trial: nothing unsupported in the posted workstream",
                               "Hana's sample against the would-be posted draft", "person",
                               "new", "frances", shadow=True)

    def retest(self, wf, ws=ELIG):
        cases, restricted = ch12.retest_cases(ws)
        return authority.retest(wf, RID, cases, "platform", ws, 48, restricted)

    def decided(self, choice="widen_with_conditions", ws=ELIG):
        wf = self.fresh()
        self.shadow(wf)
        self.retest(wf, ws)
        authority.decide(wf, RID, choice, "frances", "On the shadow trial", workstreams=ws,
                         review_week=48,
                         conditions=ch12.conditions() if choice != "widen" else None)
        return wf

    def live(self, choice="widen_with_conditions", ws=ELIG):
        wf = self.decided(choice, ws)
        authority.authorize_client(wf, RID, "maud", "edmund", "Automated publication")
        authority.activate(wf, RID, "frances", "On the record")
        authority.switch_setting(wf, "plumbline", "platform", RID)
        return wf

    def rows(self, kind="status"):
        return [{"id": "W45-04", "kind": kind}]

    # --- the evidence rule ---------------------------------------------------------------

    def test_self_assessment_never_counts(self):
        wf = self.fresh()
        authority.add_evidence(wf, RID, "SA", "agent_self_assessment", ch12.SELF_ASSESSMENT,
                               "Plumbline's vendor dashboard", "agent", "new", "frances",
                               from_current=False, justification="It says so itself",
                               validated_by="hana", validated_against="the dashboard")
        item = authority.state(wf, RID)["evidence"]["SA"]
        self.assertEqual(authority.counts(item), (False, "a pointer: the agent's own "
                                                         "account of itself"))
        self.assertIn("Vendor dashboard", item["claim"])          # kept as a pointer
        with self.assertRaises(PermissionError):
            authority.decide(wf, RID, "widen", "frances", "x", workstreams=ELIG,
                             review_week=48)

    def test_the_agents_own_report_cannot_be_relabelled(self):
        wf = self.fresh()
        for category in ("independent_verification", "execution_telemetry"):
            with self.assertRaises(ValueError):
                authority.add_evidence(wf, RID, "X", category, "No errors", "Plumbline",
                                       "agent", "new", "frances")
        with self.assertRaises(ValueError):
            authority.add_evidence(wf, RID, "X", "agent_self_assessment", "No errors",
                                   "Platform log", "platform", "new", "frances")

    def test_time_pressure_and_capacity_relief_are_reasons_not_evidence(self):
        wf = self.fresh()
        for kind in ("time_pressure", "capacity_relief"):
            with self.assertRaises(ValueError) as e:
                authority.add_evidence(wf, RID, "T", kind, "The steering group is Thursday",
                                       "Edmund", "person", "new", "frances")
            self.assertIn("a reason", str(e.exception))
            authority.add_reason(wf, RID, kind, "Recorded as a reason", "frances")
        s = authority.state(wf, RID)
        self.assertEqual(s["evidence"], {})
        self.assertEqual([r["kind"] for r in s["reasons"]], ["time_pressure",
                                                             "capacity_relief"])
        with self.assertRaises(PermissionError):
            authority.decide(wf, RID, "widen_with_conditions", "frances", "x",
                             workstreams=ELIG, review_week=48, conditions=ch12.conditions())
        d = authority.decide(wf, RID, "keep", "frances", "Reasons alone")
        self.assertEqual(sum(x.startswith("Reason, not evidence") for x in d.evidence), 2)
        self.assertFalse(any(x.startswith("Rests on") for x in d.evidence))

    def test_reasons_never_change_what_counts(self):
        a, b = self.fresh(), self.fresh()
        for wf in (a, b):
            self.shadow(wf)
        authority.add_reason(b, RID, "capacity_relief", "66 minutes a week", "frances")
        count = lambda wf: [e["counts"] for e in authority.state(wf, RID)["evidence"].values()]
        self.assertEqual(count(a), count(b))

    def test_current_authority_counts_only_when_tagged_and_justified(self):
        wf = self.fresh()
        args = ("execution_telemetry", "Eleven good weeks", "Platform log", "platform")
        authority.add_evidence(wf, RID, "C1", *args, "current", "frances", from_current=True,
                               validated_by="hana", validated_against="samples")
        authority.add_evidence(wf, RID, "C2", *args, "new", "frances", from_current=True,
                               validated_by="hana", validated_against="samples")
        authority.add_evidence(wf, RID, "C3", *args, "new", "frances", from_current=True,
                               justification="Same summary, new route", validated_by="hana",
                               validated_against="samples")
        authority.add_evidence(wf, RID, "C4", *args, "new", "frances")      # not validated
        ev = authority.state(wf, RID)["evidence"]
        self.assertEqual({k: v["counts"] for k, v in ev.items()},
                         {"C1": False, "C2": False, "C3": True, "C4": False})
        self.assertIn("not yet checked", ev["C4"]["why"])

    def test_widening_needs_a_shadow_trial(self):
        wf = self.fresh()
        authority.add_evidence(wf, RID, "C3", "execution_telemetry", "Eleven good weeks",
                               "Platform log", "platform", "new", "frances", from_current=True,
                               justification="Same summary", validated_by="hana",
                               validated_against="samples")
        self.retest(wf)
        with self.assertRaises(PermissionError) as e:
            authority.decide(wf, RID, "widen_with_conditions", "frances", "x",
                             workstreams=ELIG, review_week=48, conditions=ch12.conditions())
        self.assertIn("shadow", str(e.exception))

    def test_widening_needs_a_passing_retest_of_that_exact_mandate(self):
        wf = self.fresh()
        self.shadow(wf)
        with self.assertRaises(PermissionError):
            authority.decide(wf, RID, "widen_with_conditions", "frances", "x",
                             workstreams=ELIG, review_week=48, conditions=ch12.conditions())
        self.retest(wf, list(ch12.WORKSTREAMS))       # a different scope
        with self.assertRaises(PermissionError):
            authority.decide(wf, RID, "widen_with_conditions", "frances", "x",
                             workstreams=ELIG, review_week=48, conditions=ch12.conditions())
        rows = self.retest(wf)
        self.assertTrue(all(r["passed"] for r in rows))
        self.assertEqual(wf.agents["plumbline"].mandate_version, 1)   # nothing real changed
        authority.decide(wf, RID, "widen_with_conditions", "frances", "x", workstreams=ELIG,
                         review_week=48, conditions=ch12.conditions())

    def test_a_bounded_trial_states_every_condition(self):
        for key in authority.CONDITION_KEYS:
            wf = self.fresh()
            self.shadow(wf)
            self.retest(wf)
            c = ch12.conditions()
            del c[key]
            with self.assertRaises(ValueError):
                authority.decide(wf, RID, "widen_with_conditions", "frances", "x",
                                 workstreams=ELIG, review_week=48, conditions=c)

    # --- the single widening path ----------------------------------------------------------

    def test_the_setting_alone_is_refused(self):
        wf = self.fresh()
        with self.assertRaises(PermissionError):
            authority.switch_setting(wf, "plumbline", "platform")
        with self.assertRaises(PermissionError):
            authority.switch_setting(wf, "plumbline", "platform", RID)
        wf = self.decided()
        with self.assertRaises(PermissionError):      # decided, not yet activated
            authority.switch_setting(wf, "plumbline", "platform", RID)
        self.assertEqual(wf.agents["plumbline"].mandate_version, 1)
        rid = policy.submit(wf, "plumbline", authority.POST_TASK, authority.scope(ELIG[0]), "0")
        self.assertEqual(wf.rulings[rid].decision, "DENY")
        self.assertFalse(policy.execute(wf, rid))

    def test_activation_is_the_owners_and_not_the_requesters(self):
        wf = self.decided()
        authority.authorize_client(wf, RID, "maud", "edmund", "Automated publication")
        for who in ("edmund", "platform", "hana"):
            with self.assertRaises(PermissionError):
                authority.activate(wf, RID, who, "x")
        authority.activate(wf, RID, "frances", "x")
        self.assertEqual(wf.agents["plumbline"].mandate_version, 2)
        self.assertIn(authority.POST_TASK, wf.mandate("plumbline").permitted_tasks)

    def test_activation_needs_the_clients_recorded_authorization(self):
        wf = self.decided()
        with self.assertRaises(PermissionError):
            authority.activate(wf, RID, "frances", "x")
        with self.assertRaises(PermissionError):      # only the client-communication owner
            authority.authorize_client(wf, RID, "maud", "frances", "x")
        for who in ("frances", "edmund"):             # Kellbrook cannot answer for the client
            with self.assertRaises(PermissionError):
                authority.authorize_client(wf, RID, who, "edmund", "x")
        wf2 = self.fresh()
        with self.assertRaises(PermissionError):      # nothing decided yet
            authority.authorize_client(wf2, RID, "maud", "edmund", "x")

    def test_review_mandate_and_direct_issue_are_not_widening_paths(self):
        wf = self.fresh()                               # the authority rule is in force
        fields = authority.candidate_fields(wf, "plumbline", ELIG, 48)
        with self.assertRaises(PermissionError):
            mandate_module.issue_mandate(wf, "plumbline", "platform", **fields)
        # v1.0.6: the owner calling the Chapter 4 function directly is refused.
        with self.assertRaises(PermissionError) as e:
            mandate_module.issue_mandate(wf, "plumbline", "frances", **fields)
        self.assertIn("authority rule is in force", str(e.exception))
        self.assertEqual(wf.agents["plumbline"].mandate_version, 1)
        self.assertEqual(authority.audit(wf, "plumbline"), [])
        # Before the rule is on the record, the audit is the check that finds it.
        old = Workforce.replay(self.base.log)
        mandate_module.issue_mandate(old, "plumbline", "frances",
                                     **authority.candidate_fields(old, "plumbline", ELIG, 48))
        found = authority.audit(old, "plumbline")
        self.assertEqual(len(found), 1)
        self.assertIn("widens with no activated review", found[0])
        self.assertEqual(authority.audit(self.live(), "plumbline"), [])

    # --- capability is not permission: every posting is checked ---------------------------

    def test_posting_refused_for_each_missing_element(self):
        wf = self.decided()
        self.assertFalse(authority.post(wf, RID, 45, ELIG[0], self.rows()))   # no mandate v2
        self.assertEqual(wf.refused[-1][1], "Recheck: Task outside mandate")
        authority.authorize_client(wf, RID, "maud", "edmund", "Automated publication")
        authority.activate(wf, RID, "frances", "x")
        self.assertFalse(authority.post(wf, RID, 45, ELIG[0], self.rows()))   # setting off
        self.assertIn("not switched on", wf.refused[-1][1])
        authority.switch_setting(wf, "plumbline", "platform", RID)
        self.assertTrue(authority.post(wf, RID, 45, ELIG[0], self.rows()))

    def test_excluded_content_and_other_workstreams_are_refused(self):
        wf = self.live()
        for kind in ch12.EXCLUDED_KINDS:
            self.assertFalse(authority.post(wf, RID, 45, ELIG[0], self.rows(kind)))
            self.assertIn("excluded content", wf.refused[-1][1])
        self.assertFalse(authority.post(wf, RID, 45, "Warehouse operations", self.rows()))
        self.assertEqual(wf.refused[-1][1], "Recheck: Unauthorized data access")

    def test_the_trial_expires_unless_renewed(self):
        wf = self.live()
        self.assertTrue(authority.post(wf, RID, 48, ELIG[0], self.rows()))
        self.assertFalse(authority.post(wf, RID, 49, ELIG[0], self.rows()))
        self.assertIn("trial ended in Week 48", wf.refused[-1][1])
        with self.assertRaises(PermissionError):
            authority.renew(wf, RID, "edmund", 52, "x")
        # v0.2: a renewal rests on a reviewed trial and the client's continued authorization.
        authority.record_read(wf, RID, ["W45-04"], "hana")
        authority.review_trial(wf, RID, "frances", "Reviewed on the trial's record")
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed period",
                                   through_week=52)
        authority.renew(wf, RID, "frances", 52, "Renewed on the trial's evidence")
        self.assertTrue(authority.post(wf, RID, 49, ELIG[0], self.rows()))

    def test_detection_delay_is_computed(self):
        dd = authority.detection_delay(100, {"a": 160, "b": 404, "c": None})
        self.assertEqual(dd, {"max_minutes": 304, "unread": ["c"]})

    def test_the_stop_restricts_and_tells_the_client_owner(self):
        wf = self.live()
        self.assertTrue(authority.post(wf, RID, 45, ELIG[0], self.rows()))
        d = authority.found_unsupported(wf, RID, "W45-04", "hana", ch12.FINDING)
        self.assertEqual(d.kind, "authority_stop")
        self.assertEqual(d.decided_by, "frances")
        self.assertEqual(wf.agents["plumbline"].status, "restricted")
        told = [e.data["owner"] for e in list(wf.log)[-8:] if e.type == "owner_notified"]
        self.assertIn("edmund", told)
        self.assertFalse(authority.post(wf, RID, 46, ELIG[0], self.rows()))
        self.assertIn("Tells the client: edmund", d.evidence)

    # --- accountability stays with people -----------------------------------------------

    def test_the_agent_is_never_accountable(self):
        wf = Workforce.replay(self.base.log)
        for kw in ({"client_owner": "plumbline"}, {"client_owner": "edmund",
                                                   "corrects": "gleaner"},
                   {"client_owner": "edmund", "withdraws": "plumbline"}):
            with self.assertRaises(ValueError) as e:
                authority.open_review(wf, RID, "plumbline", ch12.RESPONSIBILITY, "x",
                                      "edmund", "frances", **kw)
            self.assertIn("not accountable", str(e.exception))
        s = authority.state(self.live(), RID)
        acc = authority.accountability(s)
        self.assertEqual((acc["tells_client"], acc["corrects"], acc["decides_stop"]),
                         ("edmund", "hana", "frances"))
        self.assertEqual(acc["accountable_agent"], authority.NO_AGENT)
        self.assertTrue(all(v in wf.people for k, v in acc.items()
                            if k != "accountable_agent"))
        with self.assertRaises(PermissionError):
            authority.withdraw(self.live(), RID, ["W45-04"], "hana")

    def test_one_sentence_and_the_owner_opens_it(self):
        wf = Workforce.replay(self.base.log)
        with self.assertRaises(ValueError):
            authority.open_review(wf, RID, "plumbline", "It posts. It also emails.", "x",
                                  "edmund", "frances", "edmund")
        with self.assertRaises(PermissionError):
            authority.open_review(wf, RID, "plumbline", ch12.RESPONSIBILITY, "x", "edmund",
                                  "edmund", "edmund")
        with self.assertRaises(PermissionError):     # Harrowmere's agent is not Kellbrook's
            authority.open_review(wf, RID, "g02", ch12.RESPONSIBILITY, "x", "edmund",
                                  "frances", "edmund")

    def test_narrowing_uses_the_restriction_mechanism(self):
        wf = self.fresh()
        authority.decide(wf, RID, "narrow", "frances", "Until it is settled")
        self.assertEqual(wf.agents["plumbline"].status, "restricted")
        self.assertEqual(wf.agents["plumbline"].mandate_version, 1)
        with self.assertRaises(PermissionError):
            authority.decide(wf, RID, "keep", "edmund", "x")

    def test_the_review_replays_from_the_record(self):
        wf = self.live()
        authority.post(wf, RID, 45, ELIG[0], self.rows())
        again = Workforce.replay(wf.log)
        self.assertEqual(again.snapshot(), wf.snapshot())
        self.assertEqual(authority.state(again, RID), authority.state(wf, RID))
