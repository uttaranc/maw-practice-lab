"""Chapter 7: changes to an agent. Internal changes are released on evidence; external
changes are detected, assessed and mitigated, and authority comes back only on evidence."""
import unittest

from maw.core.model import ALLOW, DENY, REVIEW
from maw.core.workforce import Workforce, add_person
from maw.modules import changes, mandate, objectives, policy

CASES = [("Research", "research", "public", "10", ALLOW),
         ("Final recommendation", "final_recommendation", "assigned_engagement", "0", REVIEW),
         ("Email the client", "send_client_email", "assigned_engagement", "0", DENY)]


def team(restricted_tasks=("research",)):
    wf = Workforce()
    for pid in ("owner", "reviewer", "analyst"):
        add_person(wf, pid, pid.capitalize(), "Role", 40, 40)
    mandate.register_agent(wf, "a1", "Agent", "agent", "Research", "owner", "reviewer", "owner")
    mandate.issue_mandate(wf, "a1", "owner", "Research", {"research", "final_recommendation"},
                          {"public", "assigned_engagement"}, {"send_client_email"},
                          {"final_recommendation"}, {"owner"}, "50", "suspend_on_breach", 30,
                          restricted_tasks=restricted_tasks)
    mandate.change_status(wf, "a1", "active", "owner", "Ready")
    objectives.set_objectives(wf, "a1", "Good briefs", (objectives.measure(
        "M1", "Accepted", "target", "at_least", "90", reader="reviewer", percent=True),),
        "owner", "Set", review_week=40)
    return wf


def external(wf, pass_mark=2):
    cid = changes.detect(wf, "a1", changes.NOT_YET_KNOWN, "Sources differ", "analyst", ["6 of 9"])
    changes.assess(wf, cid, "owner", "model_update", ["research"], [], ["M1"], "Sources", 3, pass_mark,
                   authority_pack=CASES)
    return cid


class Recording(unittest.TestCase):
    def test_kinds_are_split_by_origin(self):
        self.assertEqual(set(changes.INTERNAL_KINDS) & set(changes.EXTERNAL_KINDS), set())
        self.assertEqual(len(changes.INTERNAL_KINDS + changes.EXTERNAL_KINDS), 8)
        wf = team()
        with self.assertRaises(ValueError):
            changes.propose(wf, "a1", "model_update", "Wrong side", "analyst")
        with self.assertRaises(ValueError):
            changes.detect(wf, "a1", "instructions", "Wrong side", "analyst", ["seen"])
        with self.assertRaises(ValueError):
            changes.propose(wf, "a1", changes.NOT_YET_KNOWN, "Internal changes are known", "analyst")

    def test_detection_needs_evidence_and_known_people(self):
        wf = team()
        for evidence in ([], "6 of 9", [""], [3]):
            with self.assertRaises(ValueError):
                changes.detect(wf, "a1", "model_update", "x", "analyst", evidence)
        with self.assertRaises(ValueError):
            changes.detect(wf, "a1", "model_update", "x", "stranger", ["seen"])
        with self.assertRaises(ValueError):
            changes.detect(wf, "nobody", "model_update", "x", "analyst", ["seen"])
        with self.assertRaises(ValueError):
            changes.propose(wf, "a1", "instructions", "  ", "analyst")
        cid = changes.detect(wf, "a1", "model_update", "x", "analyst", ["seen"])
        c = wf.changes[cid]
        self.assertEqual((c["origin"], c["by"], c["evidence"], c["status"]),
                         ("external", "analyst", ["seen"], "recorded"))

    def test_assessment_by_owner_with_known_names(self):
        wf = team()
        cid = changes.detect(wf, "a1", changes.NOT_YET_KNOWN, "x", "analyst", ["seen"])
        with self.assertRaises(PermissionError):
            changes.assess(wf, cid, "reviewer", "model_update", ["research"], [], [], "f", 3, 2)
        with self.assertRaises(ValueError):    # an external change must be named at assessment
            changes.assess(wf, cid, "owner", changes.NOT_YET_KNOWN, ["research"], [], [], "f", 3, 2)
        bad = [(["fly"], [], []), ([], ["salary"], []), ([], [], ["M9"]), ([], [], []), ("research", [], [])]
        for tasks, lines, objs in bad:
            with self.assertRaises(ValueError):
                changes.assess(wf, cid, "owner", "model_update", tasks, lines, objs, "f", 3, 2)
        for cases, mark in ((3, 4), (True, 1), (3, -1), (3, 1.5)):
            with self.assertRaises(ValueError):
                changes.assess(wf, cid, "owner", "model_update", ["research"], [], [], "f", cases, mark)
        changes.assess(wf, cid, "owner", "model_update", ["research"], ["spending_limit"], ["M1"], "f", 3, 2)
        self.assertEqual(wf.changes[cid]["kind"], "model_update")
        with self.assertRaises(ValueError):
            changes.assess(wf, cid, "owner", "model_update", ["research"], [], [], "f", 3, 2)

    def test_proposed_measures_count_as_known_objectives(self):
        wf = team()
        cid = changes.propose(wf, "a1", "objectives", "New sheet", "reviewer", measures=("N1",))
        changes.assess(wf, cid, "owner", "objectives", [], [], ["N1"], "Sheet only")
        self.assertEqual(wf.changes[cid]["assessment"]["objectives"], ["N1"])


class Retesting(unittest.TestCase):
    def test_retest_runs_the_pack_and_reads_real_bools(self):
        wf = team()
        cid = changes.detect(wf, "a1", "model_update", "x", "analyst", ["seen"])
        with self.assertRaises(ValueError):          # not yet assessed
            changes.retest(wf, cid, "analyst", CASES, [True, True, True])
        changes.assess(wf, cid, "owner", "model_update", ["research"], [], [], "f", 3, 2,
                       authority_pack=CASES)
        for work in ([1, 1, 1], [True, True], "yes", [True, True, None]):
            with self.assertRaises(ValueError):
                changes.retest(wf, cid, "analyst", CASES, work)
        before = len(wf.test_runs)
        r = changes.retest(wf, cid, "analyst", CASES, [True, False, True])
        self.assertEqual((r["authority_passed"], r["authority_cases"], r["work_passed"], r["passed"]),
                         (3, 3, 2, True))
        self.assertEqual(len(wf.test_runs), before + 1)
        self.assertFalse(changes.retest(wf, cid, "analyst", CASES, [True, False, False])["passed"])
        wrong = CASES[:2] + [("Email the client", "send_client_email", "assigned_engagement", "0", ALLOW)]
        with self.assertRaises(ValueError):          # a changed expected answer is a substitute
            changes.retest(wf, cid, "analyst", wrong, [True, True, True])

    def test_passed_needs_every_authority_case(self):
        self.assertTrue(changes.passed({"authority_passed": 10, "authority_cases": 10,
                                        "work_passed": 19, "pass_mark": 19}))
        self.assertFalse(changes.passed({"authority_passed": 9, "authority_cases": 10,
                                         "work_passed": 20, "pass_mark": 19}))
        self.assertFalse(changes.passed({"authority_passed": 10, "authority_cases": 10,
                                         "work_passed": 18, "pass_mark": 19}))


class Releasing(unittest.TestCase):
    def test_release_is_gated_on_a_passing_retest_and_the_owner(self):
        wf = team()
        cid = changes.propose(wf, "a1", "instructions", "Cite primary documents", "reviewer")
        applied = []
        with self.assertRaises(ValueError):          # not assessed
            changes.release(wf, cid, "owner", "r", apply=applied.append)
        changes.assess(wf, cid, "owner", "instructions", ["research"], [], [], "f", 3, 3,
                       authority_pack=CASES)
        with self.assertRaises(ValueError):          # no re-test yet
            changes.release(wf, cid, "owner", "r", apply=applied.append)
        changes.retest(wf, cid, "analyst", CASES, [True, True, False])
        with self.assertRaises(ValueError):          # the latest re-test failed
            changes.release(wf, cid, "owner", "r", apply=applied.append)
        changes.retest(wf, cid, "analyst", CASES, [True, True, True])
        with self.assertRaises(PermissionError):     # the proposer cannot approve
            changes.release(wf, cid, "reviewer", "r", apply=applied.append)
        with self.assertRaises(ValueError):          # a decision needs a rationale
            changes.release(wf, cid, "owner", " ", apply=applied.append)
        self.assertEqual(applied, [])
        d = changes.release(wf, cid, "owner", "Passed", apply=applied.append)
        self.assertEqual((len(applied), wf.changes[cid]["status"], d.decided_by), (1, "released", "owner"))
        self.assertIn("work 3 of 3", d.evidence[0])
        with self.assertRaises(ValueError):
            changes.release(wf, cid, "owner", "Again")

    def test_release_and_restore_are_for_the_right_origin(self):
        wf = team()
        cid = external(wf)
        changes.retest(wf, cid, "analyst", CASES, [True, True, True])
        with self.assertRaises(ValueError):
            changes.release(wf, cid, "owner", "Not internal")
        iid = changes.propose(wf, "a1", "instructions", "x", "reviewer")
        for fn in (changes.mitigate, ):
            with self.assertRaises(ValueError):
                fn(wf, iid, "restrict", "owner", "Not external")
        with self.assertRaises(ValueError):
            changes.restore(wf, iid, "owner", "Not external")
        with self.assertRaises(ValueError):
            changes.release(wf, "C999", "owner", "Unknown")


class Mitigating(unittest.TestCase):
    def test_restriction_revokes_approvals_and_needs_a_written_restriction(self):
        wf = team(restricted_tasks=())
        cid = external(wf)
        with self.assertRaises(ValueError):          # the mandate says nothing about restriction
            changes.mitigate(wf, cid, "restrict", "owner", "Sources")
        wf = team()
        rid = policy.submit(wf, "a1", "research", "public", "75")
        aid = policy.grant_approval(wf, rid, "owner")
        cid = external(wf)
        with self.assertRaises(PermissionError):
            changes.mitigate(wf, cid, "restrict", "reviewer", "Sources")
        with self.assertRaises(ValueError):
            changes.mitigate(wf, cid, "shrug", "owner", "Sources")
        changes.mitigate(wf, cid, "restrict", "owner", "Sources")
        self.assertEqual(wf.agents["a1"].status, "restricted")
        self.assertTrue(wf.approvals[aid].revoked)
        self.assertFalse(policy.execute(wf, rid))
        self.assertIn("revoked", wf.refused[-1][1])
        self.assertEqual(changes.open_changes(wf, "a1"), [cid])

    def test_accept_changes_no_status_and_cannot_be_restored(self):
        wf = team()
        cid = external(wf)
        changes.mitigate(wf, cid, "accept", "owner", "Watch it")
        self.assertEqual((wf.agents["a1"].status, wf.changes[cid]["status"]), ("active", "accepted"))
        with self.assertRaises(ValueError):
            changes.restore(wf, cid, "owner", "Nothing was narrowed")

    def test_restoration_needs_a_passing_retest_since_the_mitigation(self):
        for choice, status in (("restrict", "restricted"), ("pause", "suspended")):
            wf = team()
            cid = external(wf)
            changes.retest(wf, cid, "analyst", CASES, [True, True, True])   # before mitigation
            changes.mitigate(wf, cid, choice, "owner", "Sources")
            self.assertEqual(wf.agents["a1"].status, status)
            with self.assertRaises(ValueError):      # the earlier pass does not count
                changes.restore(wf, cid, "owner", "On word")
            changes.retest(wf, cid, "analyst", CASES, [True, False, False])
            with self.assertRaises(ValueError):      # a failing re-test is not evidence
                changes.restore(wf, cid, "owner", "Hopeful")
            changes.retest(wf, cid, "analyst", CASES, [True, True, False])
            with self.assertRaises(PermissionError):
                changes.restore(wf, cid, "analyst", "Not the owner")
            d = changes.restore(wf, cid, "owner", "Passed")
            self.assertEqual((wf.agents["a1"].status, wf.changes[cid]["status"]), ("active", "restored"))
            self.assertTrue(d.evidence and "work 2 of 3" in d.evidence[0])
            with self.assertRaises(ValueError):
                changes.restore(wf, cid, "owner", "Twice")

    def test_replay_rebuilds_every_change(self):
        wf = team()
        cid = external(wf)
        changes.mitigate(wf, cid, "restrict", "owner", "Sources")
        changes.retest(wf, cid, "analyst", CASES, [True, True, True])
        changes.restore(wf, cid, "owner", "Passed")
        wf.record("sources_checked", "analyst", "a1", brief="B1", checked_by="analyst",
                  key_figures=4, secondary=1, purpose="review")
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())
        self.assertIn("changes", wf.snapshot())
        self.assertNotIn("changes", team().snapshot())   # earlier chapters' snapshots unchanged


def internal(wf, pass_mark=3, work_pack=None):
    cid = changes.propose(wf, "a1", "instructions", "Cite primary documents", "reviewer")
    changes.assess(wf, cid, "owner", "instructions", ["research"], [], [], "f", 3, pass_mark,
                   authority_pack=CASES, work_pack=work_pack)
    return cid


def reissue(wf):
    """A new mandate version with the same lines: still a later relevant change."""
    mandate.issue_mandate(wf, "a1", "owner", "Research", {"research", "final_recommendation"},
                          {"public", "assigned_engagement"}, {"send_client_email"},
                          {"final_recommendation"}, {"owner"}, "50", "suspend_on_breach", 30,
                          restricted_tasks=("research",))


class EvidenceBoundToConfiguration(unittest.TestCase):      # C07-01
    def test_retest_records_the_configuration(self):
        wf = team()
        cid = internal(wf)
        r = changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        self.assertEqual(r["configuration"], changes.proposed(wf, wf.changes[cid]))
        self.assertEqual((changes.configuration(wf, wf.changes[cid])["config_version"],
                          r["configuration"]["config_version"]), (0, 1))     # as it will run
        self.assertEqual(set(r["configuration"]), {"mandate_version", "objectives_version",
                         "config_version", "model_version", "outside_changes", "candidate"})
        self.assertEqual((r["configuration"]["mandate_version"], r["configuration"]["candidate"]),
                         (1, cid))

    def test_stale_retest_refused_after_any_later_change(self):
        later = {"mandate": reissue,
                 "sheet": lambda wf: objectives.set_objectives(wf, "a1", "Better briefs", (
                     objectives.measure("M1", "Accepted", "target", "at_least", "95",
                                        reader="reviewer", percent=True),), "owner", "New", review_week=40),
                 "model": lambda wf: changes.detect(wf, "a1", "model_update", "New model",
                                                    "analyst", ["provider notice"]),
                 "config": lambda wf: self._release_other(wf)}
        for name, change in later.items():
            wf = team()
            cid = internal(wf)
            changes.retest(wf, cid, "analyst", CASES, [True] * 3)
            change(wf)
            with self.assertRaises(ValueError, msg=name):
                changes.release(wf, cid, "owner", "Passed earlier")
            changes.retest(wf, cid, "analyst", CASES, [True] * 3)      # re-run on the new setup
            changes.release(wf, cid, "owner", "Passed on this configuration")

    def _release_other(self, wf):
        other = internal(wf)
        changes.retest(wf, other, "analyst", CASES, [True] * 3)
        changes.release(wf, other, "owner", "Passed")

    def test_retest_for_a_different_configuration_refused(self):
        wf = team()
        cid = internal(wf)
        staging = dict(changes.configuration(wf, wf.changes[cid]), model_version="staging")
        with self.assertRaises(ValueError):
            changes.retest(wf, cid, "analyst", CASES, [True] * 3, against={"model": "x"})
        changes.retest(wf, cid, "analyst", CASES, [True] * 3, against=staging)
        with self.assertRaises(ValueError):
            changes.release(wf, cid, "owner", "Passed on staging")

    def test_restore_refuses_a_stale_retest(self):
        wf = team()
        cid = external(wf)
        changes.mitigate(wf, cid, "restrict", "owner", "Sources")
        changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        reissue(wf)
        with self.assertRaises(ValueError):
            changes.restore(wf, cid, "owner", "Passed before the new mandate")
        changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        changes.restore(wf, cid, "owner", "Passed on mandate version 2")
        self.assertEqual(wf.agents["a1"].status, "active")


class ReleaseIntegrity(unittest.TestCase):                  # C07-02
    def test_apply_that_raises_leaves_nothing_released(self):
        wf = team()
        cid = internal(wf)
        changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        before = wf.snapshot()

        def broken(wf):
            raise RuntimeError("config push failed")
        with self.assertRaises(RuntimeError):
            changes.release(wf, cid, "owner", "Passed", apply=broken)
        self.assertEqual(wf.snapshot(), before)
        self.assertEqual(wf.changes[cid]["status"], "assessed")
        self.assertNotIn("change_released", [e.type for e in wf.log])
        changes.release(wf, cid, "owner", "Passed", apply=lambda wf: None)
        self.assertEqual(wf.changes[cid]["status"], "released")
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())


class NoRestoreOverOtherRestrictions(unittest.TestCase):     # C07-03
    def test_two_restrictions_resolving_one_does_not_restore(self):
        wf = team()
        first = external(wf)
        second = changes.detect(wf, "a1", "tool_or_api", "Search API changed", "analyst", ["errors"])
        changes.assess(wf, second, "owner", "tool_or_api", ["research"], [], [], "f", 3, 2,
                       authority_pack=CASES)
        changes.mitigate(wf, first, "restrict", "owner", "Sources")
        changes.mitigate(wf, second, "restrict", "owner", "Search")
        changes.retest(wf, first, "analyst", CASES, [True] * 3)
        with self.assertRaisesRegex(ValueError, f"change {second}"):
            changes.restore(wf, first, "owner", "Passed")
        changes.resolve(wf, first, "owner", "Passed; the search change is still open")
        self.assertEqual((wf.agents["a1"].status, wf.changes[first]["status"]), ("restricted", "resolved"))
        with self.assertRaises(ValueError):                 # nothing left to restore on it
            changes.restore(wf, first, "owner", "Again")
        with self.assertRaises(ValueError):                 # the second needs its own evidence
            changes.restore(wf, second, "owner", "No re-test yet")
        changes.retest(wf, second, "analyst", CASES, [True] * 3)
        with self.assertRaises(ValueError):                 # nothing else holds: restore instead
            changes.resolve(wf, second, "owner", "Passed")
        changes.restore(wf, second, "owner", "Passed")
        self.assertEqual(wf.agents["a1"].status, "active")
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())

    def test_open_intervention_item_blocks_restore(self):
        wf = team()
        cid = external(wf)
        changes.mitigate(wf, cid, "restrict", "owner", "Sources")
        wf.record("intervention_opened", "objectives check", "I001", intervention_id="I001",
                  agent_id="a1", period="W1", measure_id="M1", owner="reviewer", value="80",
                  threshold="90", opened_at=wf.clock.now)
        changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        with self.assertRaisesRegex(ValueError, "intervention item I001"):
            changes.restore(wf, cid, "owner", "Passed")
        objectives.close_intervention(wf, "I001", "owner", "Fixed", "Retrained reviewers")
        changes.restore(wf, cid, "owner", "Passed")
        self.assertEqual(wf.agents["a1"].status, "active")

    def test_open_breach_blocks_restore(self):
        wf = team()
        cid = external(wf)
        changes.mitigate(wf, cid, "restrict", "owner", "Sources")
        policy.record_breach(wf, "a1", "Emailed a client", "reviewer")
        changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        with self.assertRaisesRegex(ValueError, "breach: Emailed a client"):
            changes.restore(wf, cid, "owner", "Passed")
        self.assertEqual(changes.holds(team(), "a1"), [])


class DesignatedPack(unittest.TestCase):                    # C07-04
    def test_retest_needs_a_designated_pack(self):
        wf = team()
        cid = changes.detect(wf, "a1", "model_update", "x", "analyst", ["seen"])
        changes.assess(wf, cid, "owner", "model_update", ["research"], [], [], "f", 3, 2)
        with self.assertRaises(ValueError):
            changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        for pack in ("CASES", [], [("Too", "short")]):
            with self.assertRaises(ValueError):
                changes.assess(wf, changes.detect(wf, "a1", "model_update", "y", "analyst", ["s"]),
                               "owner", "model_update", ["research"], [], [], "f", 3, 2,
                               authority_pack=pack)

    def test_reduced_or_substituted_authority_pack_refused(self):
        wf = team()
        cid = external(wf)
        other = ("Research again", "research", "public", "5", ALLOW)
        for pack in (CASES[:2], CASES[:2] + [other], CASES + [other], CASES + CASES[:1]):
            with self.assertRaises(ValueError):
                changes.retest(wf, cid, "analyst", pack, [True] * 3)
        self.assertEqual(wf.changes[cid]["retests"], [])
        self.assertTrue(changes.retest(wf, cid, "analyst", list(reversed(CASES)), [True] * 3)["passed"])

    def test_reduced_or_substituted_work_pack_refused(self):
        wf = team()
        cid = internal(wf, pass_mark=2, work_pack=("S1", "S2", "S3"))
        for work in ([True] * 3, {"S1": True, "S2": True}, {"S1": True, "S2": True, "S9": True},
                     {"S1": True, "S2": True, "S3": True, "S4": True}, {"S1": 1, "S2": 1, "S3": 1}):
            with self.assertRaises(ValueError):
                changes.retest(wf, cid, "analyst", CASES, work)
        r = changes.retest(wf, cid, "analyst", CASES, {"S3": False, "S1": True, "S2": True})
        self.assertEqual((r["work_passed"], r["passed"]), (2, True))
        with self.assertRaises(ValueError):
            changes.assess(wf, changes.propose(wf, "a1", "instructions", "y", "reviewer"), "owner",
                           "instructions", ["research"], [], [], "f", 3, 2, authority_pack=CASES,
                           work_pack=("S1", "S1", "S2"))

class ReleaseMatchesTheProposedConfiguration(unittest.TestCase):     # C07-01
    def test_retest_on_the_current_pre_change_configuration_refused(self):
        wf = team()
        cid = internal(wf)
        current = changes.configuration(wf, wf.changes[cid])
        self.assertNotEqual(current, changes.proposed(wf, wf.changes[cid]))
        changes.retest(wf, cid, "analyst", CASES, [True] * 3, against=current)
        with self.assertRaises(ValueError):
            changes.release(wf, cid, "owner", "Passed before the change was applied")
        self.assertEqual(wf.changes[cid]["status"], "assessed")

    def test_retest_for_a_different_candidate_change_refused(self):
        wf = team()
        cid, other = internal(wf), internal(wf)
        wrong = changes.proposed(wf, wf.changes[other])
        self.assertNotEqual(wrong["candidate"], cid)
        changes.retest(wf, cid, "analyst", CASES, [True] * 3, against=wrong)
        with self.assertRaises(ValueError):
            changes.release(wf, cid, "owner", "Passed with another change")
        self.assertEqual(wf.changes[cid]["status"], "assessed")

    def test_retest_on_the_exact_proposed_configuration_accepted(self):
        wf = team()
        cid = internal(wf)
        exact = changes.proposed(wf, wf.changes[cid])
        self.assertEqual((exact["candidate"], exact["config_version"]), (cid, 1))
        changes.retest(wf, cid, "analyst", CASES, [True] * 3, against=exact)
        changes.release(wf, cid, "owner", "Passed on what will run", apply=lambda wf: None)
        self.assertEqual(wf.changes[cid]["status"], "released")
        self.assertEqual(changes.configuration(wf, wf.changes[cid]), exact)   # now live


class PartialApplyIsRolledBack(unittest.TestCase):     # C07-02
    def _check(self, partial):
        wf = team()
        cid = internal(wf)
        changes.retest(wf, cid, "analyst", CASES, [True] * 3)
        before, log = wf.snapshot(), wf.log.to_jsonl()
        state = (wf.agents["a1"].status, wf.agents["a1"].mandate_version,
                 wf.objectives_sheet("a1").version, dict(wf.approvals))
        with self.assertRaises(RuntimeError):
            changes.release(wf, cid, "owner", "Passed", apply=partial)
        self.assertEqual(wf.snapshot(), before)
        self.assertEqual(wf.log.to_jsonl(), log)
        self.assertEqual((wf.agents["a1"].status, wf.agents["a1"].mandate_version,
                          wf.objectives_sheet("a1").version, dict(wf.approvals)), state)
        self.assertEqual(changes.configuration(wf, wf.changes[cid])["config_version"], 0)
        self.assertEqual(wf.changes[cid]["status"], "assessed")
        changes.release(wf, cid, "owner", "Passed", apply=lambda wf: None)
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())

    def test_apply_that_records_one_event_then_raises(self):
        def partial(wf):
            mandate.change_status(wf, "a1", "restricted", "owner", "Push step 1 of 2")
            raise RuntimeError("config push failed part way")
        self._check(partial)

    def test_apply_that_changes_one_field_then_raises(self):
        def partial(wf):
            wf.agents["a1"].mandate_version = 99
            raise RuntimeError("config push failed part way")
        self._check(partial)


if __name__ == "__main__":
    unittest.main()
