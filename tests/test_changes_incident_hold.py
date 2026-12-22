"""Chapter 7's restore also refuses while an incident is still open (code-only fix, Dec 21, 2026)."""
import unittest

from maw.core.model import ALLOW, DENY, REVIEW
from maw.core.workforce import Workforce, add_person
from maw.modules import changes, incidents, mandate, objectives

CASES = [("Research", "research", "public", "10", ALLOW),
         ("Final recommendation", "final_recommendation", "assigned_engagement", "0", REVIEW),
         ("Email the client", "send_client_email", "assigned_engagement", "0", DENY)]


def team():
    wf = Workforce()
    for pid in ("owner", "reviewer", "analyst"):
        add_person(wf, pid, pid.capitalize(), "Role", 40, 40)
    mandate.register_agent(wf, "a1", "Agent", "agent", "Research", "owner", "reviewer", "owner")
    mandate.issue_mandate(wf, "a1", "owner", "Research", {"research", "final_recommendation"},
                          {"public", "assigned_engagement"}, {"send_client_email"},
                          {"final_recommendation"}, {"owner"}, "50", "suspend_on_breach", 30,
                          restricted_tasks=("research",))
    mandate.change_status(wf, "a1", "active", "owner", "Ready")
    objectives.set_objectives(wf, "a1", "Good briefs", (objectives.measure(
        "M1", "Accepted", "target", "at_least", "90", reader="reviewer", percent=True),),
        "owner", "Set", review_week=40)
    return wf


def restricted_for_a_change(wf):
    cid = changes.detect(wf, "a1", changes.NOT_YET_KNOWN, "Sources differ", "analyst", ["6 of 9"])
    changes.assess(wf, cid, "owner", "model_update", ["research"], [], ["M1"], "Sources", 3, 2,
                   authority_pack=CASES)
    changes.mitigate(wf, cid, "restrict", "owner", "Sources")
    changes.retest(wf, cid, "analyst", CASES, [True] * 3)
    return cid


class OpenIncidentBlocksChapter7Restore(unittest.TestCase):
    def test_open_incident_blocks_restore(self):
        wf = team()
        cid = restricted_for_a_change(wf)
        iid = incidents.open_incident(wf, "a1", "Wrong statuses reached the client", "reviewer",
                                      "high", True)
        self.assertIn(f"incident {iid}", changes.holds(wf, "a1"))
        with self.assertRaisesRegex(ValueError, f"incident {iid}"):
            changes.restore(wf, cid, "owner", "Passed")
        self.assertEqual(wf.agents["a1"].status, "restricted")
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())

    def test_without_an_incident_restore_still_works(self):
        wf = team()
        cid = restricted_for_a_change(wf)
        changes.restore(wf, cid, "owner", "Passed")
        self.assertEqual(wf.agents["a1"].status, "active")

    def test_incident_listed_once(self):
        wf = team()
        iid = incidents.open_incident(wf, "a1", "Something went wrong", "analyst", "low", False)
        self.assertEqual(incidents.holds(wf, "a1").count(f"incident {iid}"), 1)
        self.assertNotIn(f"incident {iid}", incidents.holds(wf, "a1", besides=iid))


class OneSharedSafeguard(unittest.TestCase):                 # C08-05
    """mandate.change_status to active consults the same list as both restores."""

    def test_refused_while_an_incident_is_open(self):
        wf = team()
        iid = incidents.open_incident(wf, "a1", "Wrong statuses", "reviewer", "high", True)
        mandate.change_status(wf, "a1", "restricted", "owner", "Hold", ("Wrong statuses",))
        with self.assertRaisesRegex(ValueError, f"incident {iid}"):
            mandate.change_status(wf, "a1", "active", "owner", "Back", ("Word",))
        self.assertEqual(wf.agents["a1"].status, "restricted")

    def test_refused_while_a_mitigated_change_is_open(self):
        wf = team()
        cid = restricted_for_a_change(wf)
        with self.assertRaisesRegex(ValueError, f"change {cid}"):
            mandate.change_status(wf, "a1", "active", "owner", "Back", ("Re-test",))
        self.assertEqual(wf.agents["a1"].status, "restricted")
        changes.restore(wf, cid, "owner", "Passed")              # the proper path still works
        self.assertEqual(wf.agents["a1"].status, "active")

    def test_refused_while_an_intervention_item_is_open(self):
        wf = team()
        mandate.change_status(wf, "a1", "suspended", "owner", "Hold")
        wf.record("intervention_opened", "objectives check", "I001", intervention_id="I001",
                  agent_id="a1", period="W1", measure_id="M1", owner="reviewer", value="80",
                  threshold="90", opened_at=wf.clock.now)
        with self.assertRaisesRegex(ValueError, "intervention item I001"):
            mandate.change_status(wf, "a1", "active", "owner", "Back", ("Re-test",))
        objectives.close_intervention(wf, "I001", "owner", "Fixed", "Retrained reviewers")
        mandate.change_status(wf, "a1", "active", "owner", "Back", ("Re-test",))
        self.assertEqual(wf.agents["a1"].status, "active")

    def test_the_restore_exception_does_not_leak(self):
        wf = team()
        cid = restricted_for_a_change(wf)
        self.assertEqual(changes.can_restore(wf, "a1", besides=cid), [])
        add_person(wf, "late", "Late", "Role", 40, 40)          # anything recorded since
        with self.assertRaisesRegex(ValueError, f"change {cid}"):
            mandate.change_status(wf, "a1", "active", "owner", "Back", ("Re-test",))

    def test_every_restore_uses_the_same_safeguard(self):
        self.assertIs(changes.holds, changes.can_restore)
        wf = team()
        cid = restricted_for_a_change(wf)
        iid = incidents.open_incident(wf, "a1", "Something", "reviewer", "low", False)
        self.assertEqual(incidents.holds(wf, "a1"), changes.can_restore(wf, "a1"))
        self.assertEqual(changes.can_restore(wf, "a1"), [f"change {cid}", f"incident {iid}"])

    def test_activation_from_proposed_is_not_a_restoration(self):
        wf = Workforce()
        add_person(wf, "owner", "Owner", "Role", 40, 40)
        mandate.register_agent(wf, "a2", "Agent", "agent", "R", "owner", "owner", "owner")
        mandate.issue_mandate(wf, "a2", "owner", "R", {"research"}, {"public"}, set(), set(),
                              {"owner"}, "0", "suspend_on_breach", 30)
        incidents.open_incident(wf, "a2", "Before start", "owner", "low", False)
        mandate.change_status(wf, "a2", "active", "owner", "Ready")
        self.assertEqual(wf.agents["a2"].status, "active")


if __name__ == "__main__":
    unittest.main()
