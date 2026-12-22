"""Chapter 1 module: the registry of agents, assistants and workflows."""
import unittest

from maw.core.workforce import Workforce, add_person
from maw.modules import registry


def team():
    wf = Workforce()
    for pid in ("frances", "hana", "teodor", "maud"):
        add_person(wf, pid, pid.title(), "role", 45, 38)
    return wf


WF = dict(initiation="schedule", oversight="none")       # a workflow on a timetable, nobody checking
AG = dict(initiation="event", oversight="none")


class KindTest(unittest.TestCase):
    def test_three_kinds(self):
        # chooses its own actions?, follows steps set in advance?, does a person direct each use?
        self.assertEqual(registry.kind_of(False, False, True), "assistant")
        self.assertEqual(registry.kind_of(False, True, False), "workflow")
        self.assertEqual(registry.kind_of(True, False, False), "agent")

    def test_doubt_errs_toward_agent(self):
        # Nothing clearly fits: treat it as the kind that needs the most attention.
        self.assertEqual(registry.kind_of(False, False, False), "agent")
        # Choosing its own actions makes it an agent even if a person also directs it.
        self.assertEqual(registry.kind_of(True, False, True), "agent")

    def test_answers_must_be_real_booleans(self):
        for bad in ("False", "True", 0, 1, None):
            with self.assertRaises(TypeError, msg=repr(bad)):
                registry.kind_of(bad, False, True)


class StartAndOversightAreSeparate(unittest.TestCase):
    def test_a_person_can_start_an_agent_under_mandatory_approval(self):
        wf = team()
        registry.list_entry(wf, "g", "Research agent", registry.kind_of(True, False, False), "Research",
                            "hana", initiation="person", oversight="approval")
        a = wf.agents["g"]
        self.assertEqual((a.kind, a.initiation, a.oversight), ("agent", "person", "approval"))

    def test_a_timetable_does_not_make_a_workflow(self):
        # Started by a timetable, but chooses its own steps: still an agent.
        self.assertEqual(registry.kind_of(True, False, False), "agent")
        wf = team()
        registry.list_entry(wf, "p", "Planner", "agent", "Plan", "hana", initiation="schedule", oversight="approval")
        self.assertEqual(wf.agents["p"].kind, "agent")

    def test_reclassifying_leaves_start_and_oversight_alone(self):
        wf = team()
        registry.list_entry(wf, "x", "Inbox", "assistant", "Reply", "hana", initiation="event", oversight="none")
        registry.classify(wf, "x", "agent", "frances", "It chooses what to reply")
        self.assertEqual((wf.agents["x"].initiation, wf.agents["x"].oversight), ("event", "none"))

    def test_owner_decision_can_set_oversight(self):
        wf = team()
        registry.list_entry(wf, "w1", "Copy", "workflow", "Copy data", "hana", **WF)
        d = registry.assign_owner(wf, "w1", "frances", "teodor", "frances", "Teodor checks it", oversight="review")
        self.assertEqual(wf.agents["w1"].oversight, "review")
        self.assertIn("oversight review", d.choice)
        with self.assertRaises(ValueError):
            registry.assign_owner(wf, "w1", "frances", "teodor", "frances", "reason", oversight="sometimes")


class Listing(unittest.TestCase):
    def test_unowned_entry_is_allowed_and_flagged(self):
        wf = team()
        registry.list_entry(wf, "w1", "Chart", "workflow", "Email a chart", "hana", acts_externally=True, **WF)
        self.assertEqual([a.agent_id for a in registry.unowned(wf)], ["w1"])
        self.assertEqual([a.agent_id for a in registry.unreviewed_external(wf)], ["w1"])

    def test_invalid_entries_refused(self):
        wf = team()
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "robot", "?", "hana", **AG)
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "scheduled workflow", "?", "hana", **WF)   # the old kind
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "agent", "?", "hana", owner="nobody", **AG)
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "agent", "?", "hana", status="retired", **AG)
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "agent", "?", "hana", initiation="magic", oversight="none")
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "agent", "?", "hana", initiation="event", oversight="maybe")
        for bad in ("False", "True", 0, 1, None):
            with self.assertRaises(TypeError, msg=repr(bad)):
                registry.list_entry(wf, "x", "X", "agent", "?", "hana", acts_externally=bad, **AG)
        registry.list_entry(wf, "x", "X", "agent", "?", "hana", **AG)
        with self.assertRaises(ValueError):
            registry.list_entry(wf, "x", "X", "agent", "?", "hana", **AG)


class Ownership(unittest.TestCase):
    def test_owner_decision_is_recorded(self):
        wf = team()
        registry.list_entry(wf, "w1", "Copy", "workflow", "Copy data", "hana", **WF)
        d = registry.assign_owner(wf, "w1", "frances", "teodor", "frances", "The model depends on it")
        self.assertEqual((wf.agents["w1"].owner, wf.agents["w1"].reviewer), ("frances", "teodor"))
        self.assertEqual((d.kind, d.decided_by), ("ownership", "frances"))
        self.assertEqual(registry.unowned(wf), [])

    def test_decision_needs_a_reason_and_a_person(self):
        wf = team()
        registry.list_entry(wf, "w1", "Copy", "workflow", "Copy data", "hana", **WF)
        with self.assertRaises(ValueError):
            registry.assign_owner(wf, "w1", "frances", "teodor", "frances", "  ")
        with self.assertRaises(ValueError):
            registry.assign_owner(wf, "w1", "frances", "teodor", "the system", "reason")
        with self.assertRaises(ValueError):
            registry.assign_owner(wf, "w1", "stranger", "teodor", "frances", "reason")

    def test_client_systems_are_not_ours_to_own_or_retire(self):
        wf = team()
        registry.list_entry(wf, "g1", "Planning agent", "agent", "Plan", "hana", owner="maud", origin="harrowmere",
                            initiation="schedule", oversight="approval")
        with self.assertRaises(PermissionError):
            registry.assign_owner(wf, "g1", "frances", "hana", "frances", "reason")
        with self.assertRaises(PermissionError):
            registry.retire(wf, "g1", "frances", "reason")

    def test_retired_entry_stays_retired(self):
        wf = team()
        registry.list_entry(wf, "w1", "Copy", "workflow", "Copy data", "hana", **WF)
        registry.retire(wf, "w1", "frances", "Duplicate")
        self.assertEqual(registry.in_use(wf), [])
        with self.assertRaises(ValueError):
            registry.assign_owner(wf, "w1", "frances", "teodor", "frances", "reason")
        with self.assertRaises(ValueError):
            registry.ran(wf, "w1", "ran anyway", reached_client=False)
        with self.assertRaises(TypeError):
            registry.ran(wf, "w1", "ran anyway", reached_client="False")

    def test_reclassification_is_a_decision(self):
        wf = team()
        registry.list_entry(wf, "x", "Inbox", "assistant", "Reply", "hana", initiation="event", oversight="none")
        registry.classify(wf, "x", "agent", "frances", "It chooses what to reply and sends it")
        self.assertEqual(wf.agents["x"].kind, "agent")
        self.assertEqual(registry.as_listed(wf)["x"]["kind"], "assistant")
        with self.assertRaises(ValueError):
            registry.classify(wf, "x", "agent", "frances", "again")


class Resuming(unittest.TestCase):
    def setUp(self):
        from maw.modules import mandate
        self.mandate = mandate
        self.wf = team()
        registry.list_entry(self.wf, "w1", "Chart", "workflow", "Chart", "hana", **WF)
        registry.list_entry(self.wf, "a1", "Inbox", "agent", "Reply", "hana", **AG)
        for x in ("w1", "a1"):
            mandate.change_status(self.wf, x, "suspended", "frances", "Paused")

    def test_workflow_needs_owner_and_evidence(self):
        with self.assertRaises(ValueError):
            registry.resume(self.wf, "w1", "frances", "back", evidence=("note",))
        registry.assign_owner(self.wf, "w1", "frances", "hana", "frances", "owned")
        with self.assertRaises(ValueError):
            registry.resume(self.wf, "w1", "frances", "back", evidence=())
        registry.resume(self.wf, "w1", "frances", "back", evidence=("handover note",))
        self.assertEqual(self.wf.agents["w1"].status, "active")

    def test_agent_needs_a_mandate(self):
        registry.assign_owner(self.wf, "a1", "frances", "hana", "frances", "owned")
        with self.assertRaises(ValueError):
            registry.resume(self.wf, "a1", "frances", "back", evidence=("note",))


if __name__ == "__main__":
    unittest.main()
