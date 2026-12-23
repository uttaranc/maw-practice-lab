"""v1.0.6: a controlled correction to Chapter 4's mandate (code only; no manuscript changes).

Once Kellbrook has recorded the authority rule, no agent's mandate widens except through an
approved authority review bound to the exact change. Before the rule is on the record,
issuance is exactly as Chapters 4 to 11 tell it, so Chapter 4's locked alternative (widen
Gleaner in Week 14) still runs. These tests use Parts I and II alone: the approval records
are written with the shared decision record, without any Chapter 12 code.
"""
import hashlib
import unittest

from maw.core.decisions import record_decision
from maw.core.workforce import Workforce
from maw.modules import mandate
from maw.sim import kellbrook

# Chapter 4's alternative "unchanged queue, widen yes": the locked event log (tmp/v02 hashes).
CH4_WIDEN_YES = "08ee656bbcc03fd18d09410d18fa14919a8c20152e13e8d4a2a59c93fc3fc6f5"


class ReleaseV106(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = kellbrook.run_chapter4()

    def fresh(self, rule=True):
        wf = Workforce.replay(self.base.log)
        if rule:
            mandate.require_authority_review(wf, "frances", "Authority widens only through "
                                             "a review of the exact change.")
        return wf

    def fields(self, wf, **change):
        f = mandate.fields_of(wf.mandate("gleaner"))
        f.update(change)
        return f

    def wider(self, wf):
        f = self.fields(wf)
        return self.fields(wf, permitted_tasks=f["permitted_tasks"] + ["send_brief_to_client"],
                           review_week=27)

    def approve(self, wf, fields, rid="AR100", choice="widen"):
        """An authority review's record, written directly: opened, decided, re-tested,
        authorized by the client and activated by the owner, bound to the fields."""
        version = wf.agents["gleaner"].mandate_version + 1
        fp = mandate.mandate_fingerprint("gleaner", version, **fields)
        record_decision(wf, "authority_review", rid, "Gleaner sends briefs to the client.",
                        "x", "frances", ["Agent: gleaner", "Owner: frances",
                                         "Requested by: hana"])
        d = record_decision(wf, "authority_decision", rid, "Widen", "x", "frances",
                            [f"Choice: {choice}", "Candidate: c1"])
        wf.record("test_pack_run", "platform", "gleaner", run_by="platform",
                  mandate_version=version, cases=3, passed=3, review=rid, candidate="c1",
                  failed=[], note="On a copy")
        record_decision(wf, "client_authorization", rid, "Briefs to the client", "x", "teodor")
        return record_decision(wf, "authority_activation", rid, f"Activate {d.decision_id}",
                               "x", "frances", [f"Issues mandate version: {version}",
                                                f"Decision: {d.decision_id}",
                                                "Agent: gleaner", f"Mandate fingerprint: {fp}"])

    # --- before the rule: unchanged --------------------------------------------------------

    def test_before_the_rule_chapter4_widening_still_runs(self):
        wf = kellbrook.run_chapter4({"queue": "unchanged", "widen": "yes"})
        self.assertEqual(hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest(),
                         CH4_WIDEN_YES)
        self.assertIn("send_brief_to_client", wf.mandate("gleaner").permitted_tasks)
        self.assertFalse(mandate.rule_in_force(wf))
        wf = self.fresh(rule=False)
        mandate.issue_mandate(wf, "gleaner", "frances", **self.wider(wf))
        self.assertEqual(wf.agents["gleaner"].mandate_version, 2)

    # --- after the rule ---------------------------------------------------------------------

    def test_the_rule_is_a_recorded_decision_once(self):
        wf = self.fresh()
        d = [x for x in wf.decisions.values() if x.kind == mandate.AUTHORITY_RULE]
        self.assertEqual(len(d), 1)
        self.assertEqual((d[0].decided_by, d[0].choice), ("frances", mandate.RULE_TEXT))
        with self.assertRaises(ValueError):
            mandate.require_authority_review(wf, "frances", "again")

    def test_direct_widening_is_refused_in_every_form(self):
        wf = self.fresh()
        f = self.fields(wf)
        changes = {
            "a task": {"permitted_tasks": f["permitted_tasks"] + ["send_brief_to_client"]},
            "a data scope": {"permitted_data": f["permitted_data"] + ["client_portal"]},
            "a prohibition removed": {"prohibited_tasks": ["send_client_email"]},
            "an approval removed": {"approval_tasks": []},
            "a higher limit": {"spending_limit": "500.00"},
            "a new stopping rule": {"stopping_rule": "none"},
            "an approver added": {"approvers": ["frances", "teodor"]},
            "restricted outside permitted": {"restricted_tasks": ["send_client_email"]},
        }
        n = len(wf.log)
        for label, change in changes.items():
            with self.assertRaises(PermissionError, msg=label) as e:
                mandate.issue_mandate(wf, "gleaner", "frances", **self.fields(wf, **change))
            self.assertIn("authority rule is in force", str(e.exception))
        self.assertEqual((len(wf.log), wf.agents["gleaner"].mandate_version), (n, 1))

    def test_narrowing_and_an_equal_reissue_are_allowed(self):
        wf = self.fresh()
        mandate.issue_mandate(wf, "gleaner", "frances", **self.fields(wf))
        f = self.fields(wf)
        mandate.issue_mandate(wf, "gleaner", "frances", **self.fields(
            wf, permitted_tasks=[t for t in f["permitted_tasks"] if t != "analyze"],
            spending_limit="10.00", prohibited_tasks=f["prohibited_tasks"] + ["publish"],
            review_week=30))
        self.assertEqual(wf.agents["gleaner"].mandate_version, 3)

    def test_restricted_tasks_inside_the_permitted_tasks_are_allowed(self):
        wf = self.fresh()
        mandate.issue_mandate(wf, "gleaner", "frances", **self.fields(
            wf, restricted_tasks=["draft_brief", "research"]))
        self.assertEqual(wf.mandate("gleaner").restricted_tasks, {"draft_brief", "research"})

    def test_a_first_mandate_is_allowed(self):
        wf = self.fresh()
        mandate.register_agent(wf, "tally", "Tally", "assistant", "Count things", "frances",
                               "hana", "frances")
        mandate.issue_mandate(wf, "tally", "frances", "Count things", {"count"}, {"public"},
                              set(), set(), {"frances"}, "0", "suspend_on_breach", 20)
        self.assertEqual(wf.agents["tally"].mandate_version, 1)

    def test_a_bound_approval_widens_exactly_that_change_once(self):
        wf = self.fresh()
        f = self.wider(wf)
        act = self.approve(wf, f)
        mandate.issue_mandate(wf, "gleaner", "frances", **f, approval=act.decision_id)
        self.assertIn("send_brief_to_client", wf.mandate("gleaner").permitted_tasks)
        with self.assertRaises(PermissionError) as e:            # reuse
            mandate.issue_mandate(wf, "gleaner", "frances", **dict(
                f, permitted_data=f["permitted_data"] + ["client_portal"]),
                approval=act.decision_id)
        self.assertIn("used", str(e.exception))

    def test_an_approval_for_a_different_change_is_refused(self):
        wf = self.fresh()
        f = self.wider(wf)
        act = self.approve(wf, f)
        other = dict(f, permitted_data=f["permitted_data"] + ["client_portal"])
        with self.assertRaises(PermissionError) as e:
            mandate.issue_mandate(wf, "gleaner", "frances", **other, approval=act.decision_id)
        self.assertIn("different change", str(e.exception))
        self.assertEqual(wf.agents["gleaner"].mandate_version, 1)

    def test_an_approval_needs_a_widening_decision_and_the_owner(self):
        wf = self.fresh()
        f = self.wider(wf)
        act = self.approve(wf, f, choice="keep")
        with self.assertRaises(PermissionError):
            mandate.issue_mandate(wf, "gleaner", "frances", **f, approval=act.decision_id)
        wf = self.fresh()
        act = self.approve(wf, f)
        for bogus in (None, "D001", "nonsense"):
            with self.assertRaises(PermissionError):
                mandate.issue_mandate(wf, "gleaner", "frances", **f, approval=bogus)

    def test_a_rehearsal_changes_nothing_real(self):
        wf = self.fresh()
        n = len(wf.log)
        trial = mandate.rehearse(wf, "gleaner", "frances", **self.wider(wf))
        self.assertEqual(trial.agents["gleaner"].mandate_version, 2)
        self.assertEqual((len(wf.log), wf.agents["gleaner"].mandate_version), (n, 1))
        with self.assertRaises(PermissionError):                 # the copy is not exempt later
            mandate.issue_mandate(trial, "gleaner", "frances", **dict(
                self.wider(trial), permitted_data=["assigned_engagement", "public", "x"]))
