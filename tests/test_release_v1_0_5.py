"""Release v1.0.5: Kellbrook cannot change the status of a client's agent.

Found while building Chapter 10: Chapter 4's status change checked the mandate and the
status history but not whose agent it was. Chapter 1's register already refused to name an
owner for, or retire, the client's systems; the status change now refuses in the same way.
No storyline ever changed a client agent's status, so every printed figure is unchanged."""
import unittest

from maw.core.workforce import Workforce, add_person
from maw.modules import mandate, registry


def team():
    wf = Workforce("test")
    for p in ("frances", "maud"):
        add_person(wf, p, p.title(), "Role", 40, 40)
    registry.list_entry(wf, "client", "Client planner", "agent", "Plans depots", "frances",
                        initiation="schedule", oversight="approval", owner="maud",
                        origin="harrowmere")
    return wf


class ClientAgentsAreTheClients(unittest.TestCase):
    def test_no_status_change_on_a_client_agent(self):
        wf = team()
        before = (wf.agents["client"].status, len(wf.log))
        for status in ("active", "restricted", "suspended", "retired"):
            for who in ("frances", "maud"):
                with self.subTest(status=status, by=who):
                    with self.assertRaises(PermissionError):
                        mandate.change_status(wf, "client", status, who, "Try", ("Evidence",))
        self.assertEqual((wf.agents["client"].status, len(wf.log)), before)
