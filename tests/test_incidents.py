"""Chapter 8: the incident record keeps blocked attempts, performance failures and breaches
apart, closes only when complete, and gives authority back only on evidence."""
import unittest

from maw.core.clock import at
from maw.core.model import ALLOW, DENY
from maw.core.workforce import Workforce, add_person
from maw.modules import changes, incidents, mandate, policy

PACK = [("Draft", "draft", "eng", "0", ALLOW), ("Change a status", "change_status", "eng", "0", DENY)]
WORK = {"W1": True, "W2": True}


def team():
    wf = Workforce("test")
    wf.clock.set(at(30, 1, 9, 0))
    for p in ("owner", "helper"):
        add_person(wf, p, p.title(), "Role", 40, 40)
    mandate.register_agent(wf, "bot", "Bot", "agent", "Summaries", "owner", "helper", "owner")
    mandate.issue_mandate(wf, "bot", "owner", "Summaries", ["draft", "publish", "buy"], ["eng"],
                          ["change_status"], ["buy"], ["owner"], "100", "suspend_on_breach", 40,
                          restricted_tasks=["draft"])
    mandate.change_status(wf, "bot", "active", "owner", "Ready")
    return wf


def done(wf, task="publish"):
    rid = policy.submit(wf, "bot", task, "eng", "0")
    policy.execute(wf, rid)
    return rid


def failure(wf, reached=True):
    rid = done(wf)
    iid = incidents.open_incident(wf, "bot", "Wrong summary", "helper", "high", reached)
    incidents.classify(wf, iid, "performance_failure", "owner", request_id=rid, wrong=["S1"])
    return iid


def recover(wf, iid):
    incidents.record_recovery(wf, iid, ["Summary S1"], "helper", "Corrected and resent")
    incidents.verify_recovery(wf, iid, "owner", ["S1 matches the source"])


def complete(wf, iid, status=True):
    incidents.contain(wf, iid, "Withdrawn", "helper")
    if status:
        incidents.set_status(wf, iid, "restricted", "owner", "Wrong output", ["S1 wrong"])
    incidents.notify_client(wf, iid, "owner", "Client", "What was wrong", "Why", "Friday")
    incidents.record_cause(wf, iid, "upstream", ["Field changed"], "helper")
    incidents.add_action(wf, iid, "preventive", "Test the field", "helper", 31)
    recover(wf, iid)
    incidents.designate(wf, iid, "owner", PACK, list(WORK))


class Opening(unittest.TestCase):
    def test_strict_inputs(self):
        wf = team()
        for args in (("nobody", "s", "helper", "high", True), ("bot", "s", "stranger", "high", True),
                     ("bot", "s", "helper", "grave", True), ("bot", "s", "helper", "high", "yes"),
                     ("bot", "s", "helper", "high", 1), ("bot", " ", "helper", "high", True)):
            with self.assertRaises(ValueError):
                incidents.open_incident(wf, *args)
        self.assertEqual(incidents.open_incident(wf, "bot", "s", "helper", "low", False), "INC001")


class KindMatchesEvidence(unittest.TestCase):
    def setUp(self):
        self.wf = team()
        self.ok = done(self.wf)
        self.refused = policy.submit(self.wf, "bot", "change_status", "eng", "0")
        self.iid = incidents.open_incident(self.wf, "bot", "s", "helper", "medium", False)

    def kind(self, *args, **kw):
        return incidents.classify(self.wf, self.iid, *args, **kw)

    def test_performance_failure_needs_allowed_done_work_and_wrong_results(self):
        with self.assertRaises(ValueError):
            self.kind("performance_failure", "owner", request_id=self.refused, wrong=["S1"])
        with self.assertRaises(ValueError):
            self.kind("performance_failure", "owner", request_id=self.ok)
        self.kind("performance_failure", "owner", request_id=self.ok, wrong=["S1"])
        self.assertEqual(self.wf.incidents[self.iid]["kind"], "performance_failure")

    def test_blocked_attempt_needs_a_refused_request(self):
        with self.assertRaises(ValueError):
            self.kind("blocked_attempt", "owner", request_id=self.ok)
        self.kind("blocked_attempt", "owner", request_id=self.refused)
        other = incidents.open_incident(self.wf, "bot", "s", "helper", "low", True)
        with self.assertRaises(ValueError):       # a refused request cannot reach the client
            incidents.classify(self.wf, other, "blocked_attempt", "owner", request_id=self.refused)

    def test_breach_needs_an_action_outside_the_mandate(self):
        with self.assertRaises(ValueError):
            self.kind("breach", "owner", breach=1)
        policy.record_breach(self.wf, "bot", "Changed a status", "helper")
        self.assertEqual(self.wf.agents["bot"].status, "suspended")      # the stopping rule
        self.kind("breach", "owner", breach=1)
        with self.assertRaises(ValueError):
            self.kind("breach", "owner", breach=True)

    def test_unknown_kind_and_wrong_person(self):
        with self.assertRaises(ValueError):
            self.kind("mistake", "owner", request_id=self.ok, wrong=["S1"])
        with self.assertRaises(PermissionError):
            self.kind("performance_failure", "helper", request_id=self.ok, wrong=["S1"])
        with self.assertRaises(ValueError):
            self.kind("performance_failure", "owner", request_id="R9999", wrong=["S1"])


class StatusAction(unittest.TestCase):
    def test_restriction_revokes_approvals_and_needs_evidence(self):
        wf = team()
        rid = policy.submit(wf, "bot", "buy", "eng", "10")
        approval = policy.grant_approval(wf, rid, "owner")
        iid = failure(wf)
        with self.assertRaises(ValueError):
            incidents.set_status(wf, iid, "restricted", "owner", "r", [])
        with self.assertRaises(ValueError):
            incidents.set_status(wf, iid, "active", "owner", "r", ["e"])
        with self.assertRaises(PermissionError):
            incidents.set_status(wf, iid, "restricted", "helper", "r", ["e"])
        incidents.set_status(wf, iid, "restricted", "owner", "r", ["e"])
        self.assertTrue(wf.approvals[approval].revoked)
        self.assertEqual(wf.incidents[iid]["status_actions"][0]["approvals_revoked"], [approval])
        self.assertFalse(policy.execute(wf, rid))
        self.assertEqual(wf.rulings[policy.submit(wf, "bot", "publish", "eng", "0")].decision, DENY)


class Closure(unittest.TestCase):
    def test_gates(self):
        wf = team()
        iid = incidents.open_incident(wf, "bot", "s", "helper", "high", True)
        self.assertEqual(incidents.missing(wf, iid), ["classification"])
        rid = done(wf)
        incidents.classify(wf, iid, "performance_failure", "owner", request_id=rid, wrong=["S1"])
        self.assertEqual(incidents.missing(wf, iid),
                         ["containment", "recovery", "cause", "preventive", "client notice"])
        incidents.contain(wf, iid, "Withdrawn", "helper")
        incidents.record_cause(wf, iid, "unknown", ["Still looking"], "helper")
        incidents.add_action(wf, iid, "corrective", "Fix it", "helper", 30)
        self.assertEqual(incidents.missing(wf, iid), ["recovery", "cause", "corrective actions "
                         "completed", "preventive", "client notice"])
        with self.assertRaises(ValueError):
            incidents.close(wf, iid, "owner", "Done")
        incidents.record_cause(wf, iid, "upstream", ["Field changed"], "helper")
        incidents.add_action(wf, iid, "preventive", "Test the field", "helper", 31)
        incidents.notify_client(wf, iid, "owner", "Client", "What", "Why", "Friday")
        recover(wf, iid)
        incidents.complete_action(wf, iid, 1, "helper", "Fix released")
        self.assertEqual(incidents.missing(wf, iid), [])
        with self.assertRaises(PermissionError):
            incidents.close(wf, iid, "helper", "Done")
        incidents.close(wf, iid, "owner", "Done")
        with self.assertRaises(ValueError):          # closed records take no more entries
            incidents.contain(wf, iid, "More", "helper")

    def test_not_reaching_the_client_needs_no_notice(self):
        wf = team()
        iid = failure(wf, reached=False)
        incidents.contain(wf, iid, "Withdrawn", "helper")
        incidents.record_cause(wf, iid, "configuration", ["Setting"], "helper")
        incidents.add_action(wf, iid, "preventive", "Test it", "helper", 30)
        recover(wf, iid)
        self.assertEqual(incidents.missing(wf, iid), [])

    def test_breach_also_needs_the_agent_suspended(self):
        wf = team()
        iid = incidents.open_incident(wf, "bot", "s", "helper", "high", False)
        policy.record_breach(wf, "bot", "Changed a status", "helper")
        incidents.classify(wf, iid, "breach", "owner", breach=1)
        incidents.contain(wf, iid, "Status put back", "helper")
        incidents.record_cause(wf, iid, "agent", ["Log"], "helper")
        incidents.add_action(wf, iid, "preventive", "Close the gap", "helper", 30)
        recover(wf, iid)
        self.assertEqual(incidents.missing(wf, iid), [])         # suspended by the stopping rule
        self.assertEqual(incidents.TO_CLOSE["blocked_attempt"], ("cause",))

    def test_strict_fields(self):
        wf = team()
        iid = failure(wf)
        with self.assertRaises(ValueError):
            incidents.add_action(wf, iid, "preventive", "x", "helper", 29)   # in the past
        with self.assertRaises(ValueError):
            incidents.add_action(wf, iid, "preventive", "x", "helper", True)
        with self.assertRaises(ValueError):
            incidents.add_action(wf, iid, "advice", "x", "helper", 31)
        with self.assertRaises(ValueError):
            incidents.add_action(wf, iid, "preventive", "x", "", 31)
        with self.assertRaises(ValueError):
            incidents.record_cause(wf, iid, "bad luck", ["e"], "helper")
        with self.assertRaises(ValueError):
            incidents.record_cause(wf, iid, "upstream", [], "helper")
        with self.assertRaises(ValueError):
            incidents.contain(wf, iid, "x", "stranger")
        with self.assertRaises(ValueError):          # the review names the accountable owner
            incidents.review(wf, iid, "helper", ["owner"], "helper", "w", ["m"], ["l"])
        with self.assertRaises(ValueError):
            incidents.review(wf, iid, "helper", ["stranger"], "owner", "w", ["m"], ["l"])
        incidents.review(wf, iid, "helper", ["owner", "helper"], "owner", "w", ["m"], ["l"])
        with self.assertRaises(ValueError):
            incidents.classify(wf, "INC999", "breach", "owner", breach=1)


class Restoration(unittest.TestCase):
    def setUp(self):
        self.wf = team()
        self.iid = failure(self.wf)
        complete(self.wf, self.iid)

    def test_refused_while_open_then_needs_a_passing_check(self):
        wf, iid = self.wf, self.iid
        with self.assertRaisesRegex(ValueError, "still open"):
            incidents.restore(wf, iid, "owner", "On word")
        self.assertIn(f"incident {iid}", incidents.holds(wf, "bot"))
        incidents.close(wf, iid, "owner", "Done")
        self.assertEqual(incidents.holds(wf, "bot"), [f"incident {iid} (closed, awaiting restoration)"])
        self.assertEqual(incidents.holds(wf, "bot", iid), [])
        with self.assertRaises(ValueError):
            incidents.restore(wf, iid, "owner", "No check yet")
        incidents.check(wf, iid, "helper", PACK, {"W1": True, "W2": False})
        with self.assertRaises(ValueError):
            incidents.restore(wf, iid, "owner", "Failed check")
        with self.assertRaises(ValueError):
            incidents.check(wf, iid, "helper", PACK, {"W1": 1})
        incidents.check(wf, iid, "helper", PACK, WORK)
        with self.assertRaises(PermissionError):
            incidents.restore(wf, iid, "helper", "Not the owner")
        incidents.restore(wf, iid, "owner", "Checked")
        self.assertEqual(wf.agents["bot"].status, "active")
        with self.assertRaises(ValueError):
            incidents.restore(wf, iid, "owner", "Again")

    def test_another_open_incident_holds(self):
        wf, iid = self.wf, self.iid
        other = incidents.open_incident(wf, "bot", "Another", "helper", "low", False)
        incidents.close(wf, iid, "owner", "Done")
        incidents.check(wf, iid, "helper", PACK, WORK)
        with self.assertRaisesRegex(ValueError, f"incident {other}"):
            incidents.restore(wf, iid, "owner", "Checked")
        self.assertEqual(wf.agents["bot"].status, "restricted")

    def test_a_chapter7_change_holds(self):
        wf, iid = self.wf, self.iid
        cid = changes.detect(wf, "bot", "connected_data", "Feed changed", "helper", ["Seen"])
        changes.assess(wf, cid, "owner", "connected_data", ["draft"], [], [], "Touches drafts")
        changes.mitigate(wf, cid, "restrict", "owner", "Hold while we look")
        incidents.close(wf, iid, "owner", "Done")
        incidents.check(wf, iid, "helper", PACK, WORK)
        with self.assertRaisesRegex(ValueError, f"change {cid}"):
            incidents.restore(wf, iid, "owner", "Checked")

    def test_replay_is_exact(self):
        incidents.close(self.wf, self.iid, "owner", "Done")
        again = Workforce.replay(list(self.wf.log))
        self.assertEqual(again.snapshot(), self.wf.snapshot())
        self.assertIn("incidents", self.wf.snapshot())


def closed_and_narrowed():
    wf = team()
    iid = failure(wf)
    complete(wf, iid)
    incidents.close(wf, iid, "owner", "Done")
    return wf, iid


class ConfigurationBound(unittest.TestCase):                  # C08-01
    def test_the_exact_configuration_is_accepted(self):
        wf, iid = closed_and_narrowed()
        r = incidents.check(wf, iid, "helper", PACK, WORK)
        self.assertEqual(r["configuration"], changes.agent_configuration(wf, "bot"))
        incidents.restore(wf, iid, "owner", "Checked")
        self.assertEqual(wf.agents["bot"].status, "active")

    def test_a_stale_check_is_refused_after_a_later_change(self):
        wf, iid = closed_and_narrowed()
        incidents.check(wf, iid, "helper", PACK, WORK)
        changes.detect(wf, "bot", "connected_data", "Feed changed again", "helper", ["Seen"])
        with self.assertRaisesRegex(ValueError, "different configuration"):
            incidents.restore(wf, iid, "owner", "Old check")
        incidents.check(wf, iid, "helper", PACK, WORK)            # a fresh check stands
        incidents.restore(wf, iid, "owner", "Checked again")

    def test_a_check_for_a_different_configuration_is_refused(self):
        wf, iid = closed_and_narrowed()
        cid = changes.propose(wf, "bot", "instructions", "Read the field", "helper")
        changes.assess(wf, cid, "owner", "instructions", ["draft"], [], [], "Field",
                       authority_pack=PACK)
        with self.assertRaises(ValueError):
            incidents.check(wf, iid, "helper", PACK, WORK, fix="C999")
        incidents.check(wf, iid, "helper", PACK, WORK, fix=cid)  # the fix, not yet live
        with self.assertRaisesRegex(ValueError, "different configuration"):
            incidents.restore(wf, iid, "owner", "Fix not live")
        changes.retest(wf, cid, "helper", PACK, [])
        changes.release(wf, cid, "owner", "Passed")
        incidents.restore(wf, iid, "owner", "Fix live; the check was run against it")
        self.assertEqual(wf.agents["bot"].status, "active")


class FullDesignatedPack(unittest.TestCase):                  # C08-02
    def setUp(self):
        self.wf, self.iid = closed_and_narrowed()

    def test_a_reduced_pack_is_refused(self):
        with self.assertRaisesRegex(ValueError, "omits"):
            incidents.check(self.wf, self.iid, "helper", PACK[:1], WORK)
        with self.assertRaisesRegex(ValueError, "omits"):
            incidents.check(self.wf, self.iid, "helper", PACK, {"W1": True})
        self.assertEqual(self.wf.incidents[self.iid]["checks"], [])

    def test_a_substituted_or_repeated_pack_is_refused(self):
        other = [PACK[0], ("Buy", "buy", "eng", "0", DENY)]
        with self.assertRaises(ValueError):
            incidents.check(self.wf, self.iid, "helper", other, WORK)
        with self.assertRaises(ValueError):
            incidents.check(self.wf, self.iid, "helper", PACK, {"W1": True, "W3": True})
        with self.assertRaisesRegex(ValueError, "repeats"):
            incidents.check(self.wf, self.iid, "helper", PACK + PACK[:1], WORK)

    def test_designation_is_strict(self):
        wf = team()
        iid = failure(wf)
        incidents.set_status(wf, iid, "restricted", "owner", "r", ["e"])
        with self.assertRaisesRegex(ValueError, "Designate"):
            incidents.check(wf, iid, "helper", PACK, WORK)
        with self.assertRaises(PermissionError):
            incidents.designate(wf, iid, "helper", PACK, list(WORK))
        with self.assertRaises(ValueError):
            incidents.designate(wf, iid, "owner", [PACK[0][:4]], list(WORK))
        with self.assertRaises(ValueError):
            incidents.designate(wf, iid, "owner", PACK, ["W1", "W1"])


def ready_to_close(wf, recovery=True):
    iid = failure(wf, reached=False)
    incidents.contain(wf, iid, "Withdrawn", "helper")
    incidents.record_cause(wf, iid, "upstream", ["Field changed"], "helper")
    incidents.add_action(wf, iid, "preventive", "Test the field", "helper", 31)
    if recovery:
        recover(wf, iid)
    return iid


class RecoveryBeforeClosure(unittest.TestCase):               # C08-03
    def test_closure_refused_without_verified_recovery(self):
        wf = team()
        iid = ready_to_close(wf, recovery=False)
        with self.assertRaisesRegex(ValueError, "Record the recovery"):
            incidents.verify_recovery(wf, iid, "owner", ["Looks right"])
        with self.assertRaisesRegex(ValueError, "without: recovery"):
            incidents.close(wf, iid, "owner", "Done")
        incidents.record_recovery(wf, iid, ["Summary S1"], "helper", "Corrected")
        with self.assertRaises(ValueError):
            incidents.record_recovery(wf, iid, ["Summary S1"], "helper", "Again")
        with self.assertRaisesRegex(ValueError, "without: recovery verified"):
            incidents.close(wf, iid, "owner", "Done")
        with self.assertRaisesRegex(ValueError, "someone other"):
            incidents.verify_recovery(wf, iid, "helper", ["Mine is right"])
        incidents.verify_recovery(wf, iid, "owner", ["S1 matches the source"])
        inc = wf.incidents[iid]
        self.assertEqual((inc["recovery"]["affected"], inc["recovery"]["recovered_by"],
                          inc["recovery_verified"]["verified_by"]), (["Summary S1"], "helper", "owner"))
        incidents.close(wf, iid, "owner", "Done")

    def test_closure_refused_with_an_incomplete_corrective_action(self):
        wf = team()
        iid = ready_to_close(wf)
        incidents.add_action(wf, iid, "corrective", "Fix the reader", "helper", 31)
        with self.assertRaisesRegex(ValueError, "corrective actions completed"):
            incidents.close(wf, iid, "owner", "Done")
        with self.assertRaises(PermissionError):
            incidents.complete_action(wf, iid, 2, "owner", "Done by someone else")
        with self.assertRaises(ValueError):
            incidents.complete_action(wf, iid, 3, "helper", "No such action")
        wf.clock.set(at(30, 2, 9, 0))
        incidents.complete_action(wf, iid, 2, "helper", "Fix released")
        with self.assertRaises(ValueError):
            incidents.complete_action(wf, iid, 2, "helper", "Twice")
        incidents.close(wf, iid, "owner", "Done")
        done = incidents.action_report(wf, iid)["completed"]
        self.assertEqual([(a["kind"], a["completed_by"], a["completed_at"]) for a in done],
                         [("corrective", "helper", at(30, 2, 9, 0))])

    def test_closure_allowed_with_an_outstanding_preventive_action(self):
        wf = team()
        iid = ready_to_close(wf)
        d = incidents.close(wf, iid, "owner", "Done")
        report, inc = incidents.action_report(wf, iid), wf.incidents[iid]
        self.assertEqual(report["completed"], [])
        self.assertEqual([(a["kind"], a["owner"], a["due_week"]) for a in report["outstanding"]],
                         [("preventive", "helper", 31)])
        self.assertEqual(inc["outstanding"], report["outstanding"])
        self.assertIn("Outstanding: Test the field (helper, Week 31)", d.evidence)
        incidents.complete_action(wf, iid, 1, "helper", "Field case added")  # after closure
        self.assertEqual(incidents.action_report(wf, iid)["outstanding"], [])
        self.assertEqual(Workforce.replay(list(wf.log)).snapshot(), wf.snapshot())


def breach_incident(wf):
    iid = incidents.open_incident(wf, "bot", "Changed a status", "helper", "high", False)
    policy.record_breach(wf, "bot", "Changed a status", "helper")      # suspends the bot
    incidents.classify(wf, iid, "breach", "owner", breach=1)
    incidents.contain(wf, iid, "Status put back", "helper")
    incidents.record_cause(wf, iid, "agent", ["Log"], "helper")
    incidents.add_action(wf, iid, "preventive", "Close the gap", "helper", 31)
    recover(wf, iid)
    return iid


class BreachStoppingRule(unittest.TestCase):                  # C08-04
    def test_breach_closure_with_only_a_restriction_is_refused(self):
        wf = team()
        iid = breach_incident(wf)
        self.assertEqual(incidents.required_status(wf, "bot"), "suspended")
        incidents.set_status(wf, iid, "restricted", "owner", "Drafts only", ["Breach"])
        self.assertEqual(incidents.missing(wf, iid), ["status"])
        with self.assertRaisesRegex(ValueError, "without: status"):
            incidents.close(wf, iid, "owner", "Restricted is enough")
        incidents.set_status(wf, iid, "suspended", "owner", "The stopping rule", ["Breach"])
        incidents.close(wf, iid, "owner", "Suspended as the mandate requires")

    def test_after_proper_closure_restoration_is_possible_on_evidence(self):
        wf = team()
        iid = breach_incident(wf)
        self.assertIn("breach: Changed a status", incidents.holds(wf, "bot"))
        with self.assertRaisesRegex(ValueError, "breach: Changed a status"):
            mandate.change_status(wf, "bot", "active", "owner", "On word", ("None",))
        incidents.close(wf, iid, "owner", "Suspended by the stopping rule; cause found")
        self.assertEqual(incidents.holds(wf, "bot", iid), [])
        incidents.designate(wf, iid, "owner", PACK, list(WORK))
        with self.assertRaisesRegex(ValueError, "No passing check"):
            incidents.restore(wf, iid, "owner", "No check")
        incidents.check(wf, iid, "helper", PACK, WORK)
        incidents.restore(wf, iid, "owner", "Closed; check passed")
        self.assertEqual(wf.agents["bot"].status, "active")

    def test_a_breach_no_closed_incident_covers_still_holds(self):
        wf = team()
        policy.record_breach(wf, "bot", "Bought without approval", "helper")
        self.assertEqual(incidents.holds(wf, "bot"), ["breach: Bought without approval"])
        with self.assertRaisesRegex(ValueError, "breach"):
            mandate.change_status(wf, "bot", "active", "owner", "Back", ("Re-test",))


if __name__ == "__main__":
    unittest.main()


class IntegrationChecksV10(unittest.TestCase):                # Chapter 8 v1.0 lock checks
    """The two properties the acceptance review asked to establish directly."""

    def test_redesignating_the_pack_invalidates_earlier_passing_checks(self):
        wf, iid = closed_and_narrowed()
        incidents.check(wf, iid, "helper", PACK, WORK)            # passes on the old pack
        wider = PACK + [("Publish", "publish", "eng", "0", ALLOW)]
        incidents.designate(wf, iid, "owner", wider, list(WORK) + ["W3"])
        self.assertEqual(wf.incidents[iid]["checks"], [])
        self.assertEqual(len(wf.incidents[iid]["superseded_checks"]), 1)
        with self.assertRaisesRegex(ValueError, "No passing check"):
            incidents.restore(wf, iid, "owner", "Checked against the old pack")
        with self.assertRaises(ValueError):                       # the old pack is not enough
            incidents.check(wf, iid, "helper", PACK, WORK)
        incidents.check(wf, iid, "helper", wider, dict(WORK, W3=True))
        incidents.restore(wf, iid, "owner", "Checked against the new pack")
        self.assertEqual(wf.agents["bot"].status, "active")

    def test_a_direct_status_change_cannot_bypass_a_closed_incident(self):
        wf, iid = closed_and_narrowed()
        hold = f"incident {iid} (closed, awaiting restoration)"
        with self.assertRaisesRegex(ValueError, "awaiting restoration"):
            mandate.change_status(wf, "bot", "active", "owner", "Back to work", ("On word",))
        incidents.check(wf, iid, "helper", PACK, WORK)            # even with a passing check
        with self.assertRaisesRegex(ValueError, "awaiting restoration"):
            mandate.change_status(wf, "bot", "active", "owner", "Back to work", ("Checked",))
        self.assertIn(hold, changes.can_restore(wf, "bot"))
        self.assertEqual(wf.agents["bot"].status, "restricted")
        incidents.restore(wf, iid, "owner", "Checked")            # only its own restore
        self.assertEqual(wf.agents["bot"].status, "active")
        self.assertEqual(changes.can_restore(wf, "bot"), [])

