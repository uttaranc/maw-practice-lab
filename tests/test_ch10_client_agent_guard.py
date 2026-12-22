"""Chapter 10: Harrowmere's planning agent stays the client's (relies on release v1.0.5)."""
import unittest

from maw.modules import mandate
from maw.sim import kellbrook_ch10 as ch10


class PlanningAgentIsTheClients(unittest.TestCase):
    def test_the_chapter_10_planning_agent_is_untouchable(self):
        wf = ch10.run_chapter10()
        wf = wf if hasattr(wf, "log") else wf[0]
        agent = ch10.CLIENT_AGENT
        status = wf.agents[agent].status
        with self.assertRaises(PermissionError):
            mandate.change_status(wf, agent, "suspended", "frances", "Disagree", ("Rates",))
        self.assertEqual(wf.agents[agent].status, status)
