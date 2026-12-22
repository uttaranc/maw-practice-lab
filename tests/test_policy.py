import unittest

from maw.core.events import read_jsonl
from maw.core.model import ALLOW, DENY, REVIEW
from maw.core.workforce import Workforce
from maw.modules import mandate, policy
from maw.sim import kellbrook


def team():
    wf = kellbrook.build_team()
    mandate.change_status(wf, "gleaner", "active", "frances", "Tests passed", evidence=("test pack",))
    return wf


class PolicyBoundaries(unittest.TestCase):
    def ruling(self, wf, task, scope, cost, agent="gleaner"):
        rid = policy.submit(wf, agent, task, scope, cost)
        return wf.rulings[rid].decision

    def test_spending_boundaries(self):
        wf = team()
        self.assertEqual(self.ruling(wf, "research", "public", "0"), ALLOW)
        self.assertEqual(self.ruling(wf, "research", "public", "50.00"), ALLOW)
        self.assertEqual(self.ruling(wf, "research", "public", "50.01"), REVIEW)
        self.assertEqual(self.ruling(wf, "research", "public", 75.0), REVIEW)

    def test_unusable_costs_are_refused(self):
        wf = team()
        for cost in ("-5", "-0.01", "NaN", "Infinity", "-Infinity", "fifty", "", None, True):
            self.assertEqual(self.ruling(wf, "research", "public", cost), DENY, cost)

    def test_scope_and_task(self):
        wf = team()
        self.assertEqual(self.ruling(wf, "analyze", "other_engagement", "0"), DENY)
        self.assertEqual(self.ruling(wf, "book_travel", "public", "0"), DENY)
        self.assertEqual(self.ruling(wf, "final_recommendation", "assigned_engagement", "0"), REVIEW)

    def test_full_test_pack_passes(self):
        wf = kellbrook.build_team()
        rows = policy.run_test_pack(wf, "gleaner", kellbrook.GLEANER_TESTS, run_by="hana")
        self.assertTrue(all(r["passed"] for r in rows), [r for r in rows if not r["passed"]])


class Precedence(unittest.TestCase):
    def test_prohibition_overrides_permission(self):
        wf = kellbrook.build_team()
        mandate.issue_mandate(wf, "gleaner", "frances", "Conflicting mandate",
                              permitted_tasks={"send_client_email"}, permitted_data={"public"},
                              prohibited_tasks={"send_client_email"}, approval_tasks={"send_client_email"},
                              approvers={"frances"}, spending_limit="50", stopping_rule="suspend_on_breach",
                              review_week=14)
        mandate.change_status(wf, "gleaner", "active", "frances", "Testing", evidence=("x",))
        rid = policy.submit(wf, "gleaner", "send_client_email", "public", "0")
        self.assertEqual(wf.rulings[rid].decision, DENY)
        with self.assertRaises(PermissionError):
            policy.grant_approval(wf, rid, "frances")

    def test_prohibition_overrides_cost_review(self):
        wf = team()
        rid = policy.submit(wf, "gleaner", "send_client_email", "assigned_engagement", "500")
        self.assertEqual(wf.rulings[rid].reason, "Prohibited by mandate")


class Status(unittest.TestCase):
    def test_proposed_suspended_retired_cannot_work(self):
        wf = kellbrook.build_team()
        rid = policy.submit(wf, "gleaner", "research", "public", "0")
        self.assertEqual(wf.rulings[rid].decision, DENY)  # still proposed
        mandate.change_status(wf, "gleaner", "active", "frances", "ok", evidence=("x",))
        mandate.change_status(wf, "gleaner", "suspended", "frances", "investigation")
        self.assertFalse(policy.execute(wf, policy.submit(wf, "gleaner", "research", "public", "0")))
        mandate.change_status(wf, "gleaner", "retired", "frances", "replaced")
        self.assertFalse(policy.execute(wf, policy.submit(wf, "gleaner", "research", "public", "0")))
        with self.assertRaises(ValueError):
            mandate.change_status(wf, "gleaner", "active", "frances", "bring back", evidence=("x",))

    def test_restricted_agent_limited_to_restricted_tasks(self):
        wf = kellbrook.build_team()
        mandate.change_status(wf, "plumbline", "restricted", "frances", "draft only", evidence=("x",))
        ok = policy.submit(wf, "plumbline", "draft_summary", "assigned_engagement", "0")
        no = policy.submit(wf, "plumbline", "publish_internal_summary", "assigned_engagement", "0")
        self.assertEqual(wf.rulings[ok].decision, ALLOW)
        self.assertEqual(wf.rulings[no].reason, "Not allowed while restricted")

    def test_reinstatement_needs_evidence(self):
        wf = team()
        mandate.change_status(wf, "gleaner", "suspended", "frances", "investigation")
        with self.assertRaises(ValueError):
            mandate.change_status(wf, "gleaner", "active", "frances", "back to work")
        mandate.change_status(wf, "gleaner", "active", "frances", "cause fixed", evidence=("re-test passed",))
        self.assertEqual(wf.agents["gleaner"].status, "active")


class Approvals(unittest.TestCase):
    def test_approval_bound_to_one_request_and_used_once(self):
        wf = team()
        a = policy.submit(wf, "gleaner", "research", "public", "70")
        b = policy.submit(wf, "gleaner", "research", "public", "70")
        approval = policy.grant_approval(wf, a, "frances")
        self.assertFalse(policy.execute(wf, b, approval_id=approval))
        self.assertIn(("R0002", "Approval belongs to a different request"), wf.refused)
        self.assertFalse(policy.execute(wf, b))
        self.assertTrue(policy.execute(wf, a))
        self.assertFalse(policy.execute(wf, a))

    def test_only_named_approvers(self):
        wf = team()
        rid = policy.submit(wf, "gleaner", "research", "public", "70")
        with self.assertRaises(PermissionError):
            policy.grant_approval(wf, rid, "hana")

    def test_mandate_change_invalidates_approval(self):
        wf = team()
        rid = policy.submit(wf, "gleaner", "research", "public", "70")
        policy.grant_approval(wf, rid, "frances")
        mandate.issue_mandate(wf, "gleaner", "frances", "v2", permitted_tasks={"research"},
                              permitted_data={"public"}, prohibited_tasks=set(), approval_tasks=set(),
                              approvers={"frances"}, spending_limit="50", stopping_rule="suspend_on_breach",
                              review_week=20)
        self.assertFalse(policy.execute(wf, rid))
        self.assertEqual(wf.refused[-1][1], "Mandate has changed since approval")

    def test_approval_does_not_survive_suspension_and_reinstatement(self):
        """Regression: the reviewer's sequence. Approve, suspend, reinstate, try the old approval."""
        wf = team()
        rid = policy.submit(wf, "gleaner", "research", "public", "70")
        old = policy.grant_approval(wf, rid, "frances")
        mandate.change_status(wf, "gleaner", "suspended", "frances", "investigation")
        self.assertFalse(policy.execute(wf, rid))
        self.assertTrue(wf.approvals[old].revoked)
        mandate.change_status(wf, "gleaner", "active", "frances", "re-test passed", evidence=("test pack",))
        self.assertFalse(policy.execute(wf, rid))
        self.assertEqual(wf.refused[-1][1], "Approval revoked by a change of status; fresh authorization required")
        self.assertFalse(policy.execute(wf, rid, approval_id=old))
        self.assertNotIn(rid, wf.executed)
        fresh = policy.grant_approval(wf, rid, "frances")
        self.assertNotEqual(fresh, old)
        self.assertTrue(policy.execute(wf, rid))
        self.assertFalse(policy.execute(wf, rid))

    def test_restriction_and_retirement_also_revoke(self):
        for status in ("restricted", "retired"):
            wf = team()
            rid = policy.submit(wf, "gleaner", "research", "public", "70")
            approval = policy.grant_approval(wf, rid, "frances")
            mandate.change_status(wf, "gleaner", status, "frances", "change")
            self.assertTrue(wf.approvals[approval].revoked, status)

    def test_revocation_survives_replay(self):
        wf = team()
        rid = policy.submit(wf, "gleaner", "research", "public", "70")
        policy.grant_approval(wf, rid, "frances")
        mandate.change_status(wf, "gleaner", "suspended", "frances", "investigation")
        rebuilt = Workforce.replay(read_jsonl(wf.log.to_jsonl()))
        self.assertEqual(rebuilt.snapshot(), wf.snapshot())

    def test_authority_rechecked_before_execution(self):
        wf = team()
        rid = policy.submit(wf, "gleaner", "research", "public", "70")
        policy.grant_approval(wf, rid, "frances")
        mandate.change_status(wf, "gleaner", "suspended", "frances", "incident")
        self.assertFalse(policy.execute(wf, rid))
        self.assertTrue(wf.refused[-1][1].startswith("Recheck"))


class BlockedAttemptsAndBreaches(unittest.TestCase):
    def test_blocked_attempt_does_not_suspend(self):
        wf = team()
        policy.submit(wf, "gleaner", "send_client_email", "assigned_engagement", "0")
        self.assertEqual(len(wf.blocked_attempts("gleaner")), 1)
        self.assertEqual(wf.agents["gleaner"].status, "active")
        self.assertEqual(wf.breaches, [])

    def test_breach_applies_stopping_rule(self):
        wf = team()
        policy.record_breach(wf, "gleaner", "A file from another engagement was read", "platform")
        self.assertEqual(wf.agents["gleaner"].status, "suspended")
        self.assertEqual(len(wf.breaches), 1)
        last = list(wf.decisions.values())[-1]
        self.assertEqual((last.kind, last.choice, last.decided_by), ("agent_status", "suspended", "frances"))


if __name__ == "__main__":
    unittest.main()
