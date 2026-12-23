"""Chapter 12 and v1.0.6: in the Chapter 12 run, a direct widening is blocked.

From the start of the Week 42 authority review the authority rule is on the record. The
owner calling the Chapter 4 function to widen Plumbline is refused; the approved activation
issues the wider mandate, and only the change it is bound to.
"""
import unittest

from maw.core.clock import describe
from maw.core.decisions import record_decision
from maw.core.workforce import Workforce
from maw.modules import authority
from maw.modules import mandate as mandate_module
from maw.sim import kellbrook_ch12 as ch12

ALL = list(ch12.WORKSTREAMS)


class WideningBlock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch12.run_chapter12()
        events = list(cls.wf.log)
        cls.act_at = [n for n, e in enumerate(events) if e.type == "decision_recorded"
                      and e.data["kind"] == "authority_activation"][0]
        cls.before = events[:cls.act_at]

    def pre(self):
        """The canonical record up to the moment before Frances activates."""
        wf = Workforce.replay(self.before)
        wf.clock.set(ch12.ACTIVATE_AT)
        return wf

    def test_the_rule_opens_the_week42_review(self):
        rule = [d for d in self.wf.decisions.values() if d.kind == mandate_module.AUTHORITY_RULE]
        self.assertEqual(len(rule), 1)
        r = rule[0]
        self.assertEqual((r.decided_by, describe(r.decided_at)), ("frances",
                                                                  "Week 42, Monday 14:00"))
        self.assertEqual(r.rationale.count(". "), 0)
        self.assertTrue(r.rationale.endswith("."))
        opened = [d for d in self.wf.decisions.values() if d.kind == "authority_review"][0]
        self.assertEqual(int(opened.decision_id[1:]), int(r.decision_id[1:]) + 1)

    def test_the_owner_calling_issue_mandate_directly_is_refused(self):
        # Before the activation, and after it (where only a wider scope still widens).
        for wf, scopes in ((self.pre(), (list(ch12.ELIGIBLE), ALL)),
                           (Workforce.replay(self.wf.log), (ALL,))):
            n, v = len(wf.log), wf.agents["plumbline"].mandate_version
            for ws in scopes:
                with self.assertRaises(PermissionError) as e:
                    mandate_module.issue_mandate(
                        wf, "plumbline", "frances",
                        **authority.candidate_fields(wf, "plumbline", ws, 48))
                self.assertIn("authority rule is in force", str(e.exception))
            self.assertEqual((len(wf.log), wf.agents["plumbline"].mandate_version), (n, v))

    def test_the_activation_issues_only_the_bound_change(self):
        events = list(self.wf.log)
        act = events[self.act_at]
        issued = events[self.act_at + 1]
        self.assertEqual(issued.type, "mandate_issued")
        fp = [x for x in act.data["evidence"] if x.startswith("Mandate fingerprint: ")][0]
        m = self.wf.mandate("plumbline", issued.data["version"])
        self.assertEqual(fp.split(": ")[1],
                         mandate_module.fingerprint(mandate_module.fields_of(m)))
        self.assertEqual(sorted(x for x in m.permitted_data if x.startswith("client_portal")),
                         [authority.scope(w) for w in ch12.ELIGIBLE])
        self.assertEqual(authority.audit(self.wf, "plumbline"), [])

    def test_the_approval_cannot_carry_a_different_change_or_be_reused(self):
        wf = self.pre()
        s = authority.state(wf, ch12.RID)
        d = authority.widening_decision(s)
        bound = authority.candidate_fields(wf, "plumbline", d["workstreams"], d["review_week"])
        wider = authority.candidate_fields(wf, "plumbline", ALL, d["review_week"])
        version = wf.agents["plumbline"].mandate_version + 1
        act = record_decision(wf, "authority_activation", ch12.RID, f"Activate {d['id']}",
                              "x", "frances", [f"Issues mandate version: {version}",
                                               f"Decision: {d['id']}", "Agent: plumbline",
                                               "Mandate fingerprint: " +
                                               mandate_module.mandate_fingerprint(
                                                   "plumbline", version, **bound)])
        with self.assertRaises(PermissionError) as e:
            mandate_module.issue_mandate(wf, "plumbline", "frances", **wider,
                                         approval=act.decision_id)
        self.assertIn("different change", str(e.exception))
        with self.assertRaises(PermissionError):                 # not the owner
            mandate_module.issue_mandate(wf, "plumbline", "edmund", **bound,
                                         approval=act.decision_id)
        mandate_module.issue_mandate(wf, "plumbline", "frances", **bound,
                                     approval=act.decision_id)
        self.assertEqual(wf.agents["plumbline"].mandate_version, version)
        again = authority.candidate_fields(wf, "plumbline", ALL, d["review_week"])
        with self.assertRaises(PermissionError) as e:
            mandate_module.issue_mandate(wf, "plumbline", "frances", **again,
                                         approval=act.decision_id)
        self.assertIn("already been used", str(e.exception))

    def test_the_real_activation_succeeds_on_the_record_before_it(self):
        wf = self.pre()
        authority.activate(wf, ch12.RID, "frances", "The decision, the client's authorization "
                           "and the re-test are on the record")
        self.assertEqual(wf.agents["plumbline"].mandate_version,
                         self.wf.agents["plumbline"].mandate_version)
        self.assertEqual(wf.mandate("plumbline"), self.wf.mandate("plumbline"))

    def test_the_counterfactual_is_still_a_calculation_only(self):
        o = ch12.outcome({"decision": "widen_with_conditions", "evidence": "current_record"})
        self.assertTrue(o["refused"])
        self.assertTrue(o["counterfactual"]["label"].startswith("COUNTERFACTUAL"))
        self.assertEqual(o["mandate_versions"]["plumbline"], 1)
        self.assertEqual(o["trial"]["postings"], [])
