"""Chapter 12 v0.2: the trial's conditions are enforced, not only measured.

The maximum detection delay is a condition that stops posting: once a posted status has
waited longer than it for its read after posting, nothing more is posted until the read is
recorded or posting is stopped. A renewal is not a way around the trial: it needs its own
recorded review of the trial, every exception resolved or accepted by the owner, and the
client's continued authorization for the renewed period, and it sets a new expiry.

Each test works on a replayed copy of the canonical end of Chapter 10.
"""
import unittest

from maw.core.workforce import Workforce
from maw.modules import authority
from maw.modules import mandate as mandate_module
from maw.sim import kellbrook_ch10 as ch10
from maw.sim import kellbrook_ch12 as ch12

RID = "AR901"
ELIG = ["Customer service and returns"]
LIMIT = ch12.MAX_DELAY                     # 325 minutes


class Conditions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = ch10.run_chapter10()
        cls.canon = ch12.run_chapter12()

    def live(self, choice="widen_with_conditions"):
        wf = Workforce.replay(self.base.log)
        mandate_module.require_authority_review(wf, "frances", ch12.RULE_RATIONALE)
        authority.open_review(wf, RID, "plumbline", ch12.RESPONSIBILITY, ch12.DIFFERENCE,
                              "edmund", "frances", "edmund")
        authority.add_evidence(wf, RID, "S1", "independent_verification",
                               "Shadow trial: nothing unsupported in the posted workstream",
                               "Hana's sample against the would-be posted draft", "person",
                               "new", "frances", shadow=True)
        cases, restricted = ch12.retest_cases(ELIG)
        authority.retest(wf, RID, cases, "platform", ELIG, 48, restricted)
        authority.decide(wf, RID, choice, "frances", "On the shadow trial", workstreams=ELIG,
                         review_week=48,
                         conditions=ch12.conditions() if choice != "widen" else None)
        authority.authorize_client(wf, RID, "maud", "edmund", "Automated publication")
        authority.activate(wf, RID, "frances", "On the record")
        authority.switch_setting(wf, "plumbline", "platform", RID)
        return wf

    def post(self, wf, week=45, sid="W45-04"):
        return authority.post(wf, RID, week, ELIG[0], [{"id": sid, "kind": "status"}])

    def later(self, wf, minutes):
        wf.clock.set(wf.clock.now + minutes)

    # --- the maximum detection delay stops posting --------------------------------------

    def test_a_missed_read_deadline_blocks_further_posting(self):
        wf = self.live()
        self.assertTrue(self.post(wf))
        self.later(wf, LIMIT)                         # at the limit: not yet overdue
        self.assertEqual(authority.overdue(wf, RID), [])
        self.later(wf, 1)
        self.assertEqual(authority.overdue(wf, RID), ["W45-04"])
        self.assertFalse(self.post(wf, 46, "W46-04"))
        self.assertIn("no read after posting within 325 min for W45-04", wf.refused[-1][1])
        self.later(wf, 7 * 24 * 60)                   # time alone does not resolve it
        self.assertFalse(self.post(wf, 47, "W47-04"))
        self.assertIn("posting stays refused until the read is recorded", wf.refused[-1][1])
        self.assertEqual(len(authority.state(wf, RID)["postings"]), 1)

    def test_completing_the_overdue_read_unblocks(self):
        wf = self.live()
        self.assertTrue(self.post(wf))
        self.later(wf, 400)
        self.assertFalse(self.post(wf, 46, "W46-04"))
        d = authority.record_read(wf, RID, ["W45-04"], "hana")
        self.assertIn("Late: W45-04, 400 min after posting", d.evidence)
        self.assertEqual(authority.overdue(wf, RID), [])
        self.assertTrue(self.post(wf, 46, "W46-04"))
        ex = {x["key"]: x for x in authority.trial_exceptions(wf, RID)}
        self.assertEqual(ex["late read W45-04"]["resolved"], "the read was recorded")

    def test_stopping_posting_resolves_the_overdue_read(self):
        wf = self.live()
        self.assertTrue(self.post(wf))
        self.later(wf, 400)
        authority.stop_posting(wf, RID, "frances", "The read after posting is overdue")
        self.assertEqual(authority.overdue(wf, RID), [])
        self.assertFalse(self.post(wf, 46, "W46-04"))  # still refused: the agent is restricted
        self.assertNotIn("no read after posting", wf.refused[-1][1])
        ex = {x["key"]: x for x in authority.trial_exceptions(wf, RID)}
        self.assertEqual(ex["unread W45-04"]["resolved"], "posting was stopped")

    def test_reads_within_the_limit_do_not_block(self):
        wf = self.live()
        self.assertTrue(self.post(wf))
        self.later(wf, 304)
        d = authority.record_read(wf, RID, ["W45-04"], "hana")
        self.assertFalse(any(x.startswith("Late:") for x in d.evidence))
        self.assertIn("Longest wait (min): 304", d.evidence)
        self.later(wf, 7 * 24 * 60)
        self.assertTrue(self.post(wf, 46, "W46-04"))
        self.later(wf, 60)                             # the new posting is not yet overdue
        self.assertTrue(self.post(wf, 46, "W46-09"))

    def test_the_read_is_a_persons_record_of_posted_statuses(self):
        wf = self.live()
        self.assertTrue(self.post(wf))
        with self.assertRaises(ValueError):
            authority.record_read(wf, RID, ["W45-04"], "plumbline")    # an agent
        with self.assertRaises(ValueError):
            authority.record_read(wf, RID, ["W45-09"], "hana")         # never posted
        authority.record_read(wf, RID, ["W45-04"], "hana")
        with self.assertRaises(ValueError):
            authority.record_read(wf, RID, ["W45-04"], "hana")         # read once
        again = Workforce.replay(wf.log)
        self.assertEqual(authority.state(again, RID), authority.state(wf, RID))

    def test_a_widening_with_no_stated_delay_has_no_read_condition(self):
        wf = self.live("widen")
        self.assertTrue(self.post(wf))
        self.later(wf, 1000)
        self.assertEqual(authority.overdue(wf, RID), [])
        with self.assertRaises(ValueError):
            authority.record_read(wf, RID, ["W45-04"], "hana")

    def test_canonical_reads_are_recorded_within_the_limit(self):
        s = authority.state(self.canon, ch12.RID)
        self.assertEqual([(len([x for x in r["lines"] if x.startswith("Read: ")]),
                           r["lines"][-2:]) for r in s["reads"]],
                         [(5, ["Longest wait (min): 304", "Limit (min): 325"])] * 2)
        self.assertEqual(authority.overdue(self.canon, ch12.RID), [])
        self.assertFalse(any("no read after posting" in why for _, why in self.canon.refused))
        t = ch12.trial(self.canon)
        self.assertEqual([x["max_detection_delay"] for x in t["postings"]], [304, 304])
        self.assertEqual(authority.trial_exceptions(self.canon, ch12.RID), [])

    # --- renewal needs a reviewed trial and the client's continued authorization -------

    def ready(self):
        """A live trial with one posting, read within the limit."""
        wf = self.live()
        self.assertTrue(self.post(wf))
        self.later(wf, 300)
        authority.record_read(wf, RID, ["W45-04"], "hana")
        return wf

    def test_renewal_without_a_review_is_refused(self):
        wf = self.ready()
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed period",
                                   through_week=52)
        with self.assertRaises(PermissionError) as e:
            authority.renew(wf, RID, "frances", 52, "x")
        self.assertIn("review", str(e.exception))
        self.assertEqual(authority.trial_end(authority.state(wf, RID)), 48)

    def test_the_review_lists_the_trials_evidence(self):
        wf = self.ready()
        with self.assertRaises(PermissionError):
            authority.review_trial(wf, RID, "edmund", "x")             # the owner reviews
        d = authority.review_trial(wf, RID, "frances", "Reviewed on the trial's record")
        self.assertEqual(d.kind, "trial_review")
        for line in ("Postings: 1", "Statuses posted: 1", "Read after posting: 1 of 1",
                     "Longest wait before a read (min): 300", "Exceptions: 0"):
            self.assertIn(line, d.evidence)

    def test_an_unresolved_exception_must_be_resolved_or_accepted(self):
        wf = self.live()
        self.assertTrue(self.post(wf))
        self.later(wf, 400)                            # overdue, unread
        with self.assertRaises(PermissionError) as e:
            authority.review_trial(wf, RID, "frances", "x")
        self.assertIn("unread W45-04", str(e.exception))
        with self.assertRaises(ValueError):
            authority.review_trial(wf, RID, "frances", "x", accepted={"unread W99-01": "y"})
        with self.assertRaises(ValueError):
            authority.review_trial(wf, RID, "frances", "x", accepted={"unread W45-04": " "})
        d = authority.review_trial(wf, RID, "frances", "x", accepted={
            "unread W45-04": "Read on Tuesday; the status was supported"})
        self.assertIn("Exception: unread W45-04: overdue for its read after posting; "
                      "accepted by the owner: Read on Tuesday; the status was supported",
                      d.evidence)
        self.assertFalse(self.post(wf, 46, "W46-04"))   # acceptance does not reopen posting

    def test_renewal_without_the_clients_continued_authorization_is_refused(self):
        wf = self.ready()
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed period",
                                   through_week=52)    # before the review: does not count
        authority.review_trial(wf, RID, "frances", "Reviewed")
        with self.assertRaises(PermissionError) as e:
            authority.renew(wf, RID, "frances", 52, "x")   # the original one does not count
        self.assertIn("client", str(e.exception))
        authority.authorize_client(wf, RID, "maud", "edmund", "Part of the period",
                                   through_week=50)
        with self.assertRaises(PermissionError):
            authority.renew(wf, RID, "frances", 52, "x")   # does not cover the period
        with self.assertRaises(PermissionError):           # Kellbrook cannot answer for Maud
            authority.authorize_client(wf, RID, "frances", "edmund", "x", through_week=52)
        with self.assertRaises(PermissionError):           # recorded through Edmund only
            authority.authorize_client(wf, RID, "maud", "frances", "x", through_week=52)
        with self.assertRaises(ValueError):                # a renewed period ends later
            authority.authorize_client(wf, RID, "maud", "edmund", "x", through_week=48)
        a = authority.authorize_client(wf, RID, "maud", "edmund", "Renewed period",
                                       through_week=52)
        d = authority.renew(wf, RID, "frances", 52, "On the reviewed trial")
        self.assertIn(f"Client authorization: {a.decision_id}", d.evidence)
        self.assertIn("Renews: Week 48 to Week 52", d.evidence)

    def test_each_renewal_is_bounded_and_needs_its_own_review(self):
        wf = self.ready()
        rv = authority.review_trial(wf, RID, "frances", "Reviewed")
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed", through_week=56)
        for end in (48, None, "52", True):
            with self.assertRaises(ValueError):
                authority.renew(wf, RID, "frances", end, "x")
        d = authority.renew(wf, RID, "frances", 52, "First renewal")
        self.assertIn(f"Rests on trial review: {rv.decision_id}", d.evidence)
        self.assertEqual(authority.trial_end(authority.state(wf, RID)), 52)
        with self.assertRaises(PermissionError) as e:      # the first review is used up
            authority.renew(wf, RID, "frances", 56, "x")
        self.assertIn("each renewal needs its own review", str(e.exception))
        authority.review_trial(wf, RID, "frances", "Reviewed again")
        with self.assertRaises(PermissionError):           # and its own authorization
            authority.renew(wf, RID, "frances", 56, "x")
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed", through_week=56)
        authority.renew(wf, RID, "frances", 56, "Second renewal")
        self.assertEqual(authority.trial_end(authority.state(wf, RID)), 56)

    def test_a_review_overtaken_by_the_trial_does_not_support_renewal(self):
        wf = self.ready()
        authority.review_trial(wf, RID, "frances", "Reviewed")
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed", through_week=52)
        self.later(wf, 60)
        self.assertTrue(self.post(wf, 46, "W46-04"))
        with self.assertRaises(PermissionError) as e:
            authority.renew(wf, RID, "frances", 52, "x")
        self.assertIn("posted since its review", str(e.exception))
        wf = self.ready()
        authority.review_trial(wf, RID, "frances", "Reviewed")
        authority.authorize_client(wf, RID, "maud", "edmund", "Renewed", through_week=52)
        stop = authority.stop_posting(wf, RID, "frances", "Stopped after the review")
        with self.assertRaises(PermissionError) as e:
            authority.renew(wf, RID, "frances", 52, "x")
        self.assertIn(f"stop {stop.decision_id}", str(e.exception))

    def test_the_canonical_trial_is_not_renewed_and_expires_at_week_48(self):
        s = authority.state(self.canon, ch12.RID)
        self.assertEqual((s["renewals"], s["reviews"]), ([], []))
        self.assertEqual(authority.trial_end(s), 48)
        self.assertEqual([a["through_week"] for a in s["authorizations"]], [None])


if __name__ == "__main__":
    unittest.main()
