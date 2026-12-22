"""Chapter 3 module: the work map, handoffs and the capacity of everyone carrying planned work."""
import unittest

from maw.core.workforce import Workforce, add_person
from maw.modules import workmap


def team():
    wf = Workforce()
    add_person(wf, "frances", "Frances", "Director", 45, 40)
    add_person(wf, "hana", "Hana", "Consultant", 45, 38)
    add_person(wf, "teodor", "Teodor", "Analyst", 45, 40)
    return wf


class Capacity(unittest.TestCase):
    def test_exactly_at_available_fits_one_minute_over_does_not(self):
        wf = team()
        workmap.add_step(wf, "W", "Work", "hana", "frances", {"hana": 38 * 60 - 60})
        workmap.add_step(wf, "R", "Review", "hana", "frances", {"hana": 60}, kind="review")
        c = workmap.capacity(wf, "hana")
        self.assertTrue(c["fits_in_practice"])
        self.assertEqual(c["headroom"], 0)
        workmap.allocate(wf, "R", {"hana": 61}, "frances", "one more minute")
        c = workmap.capacity(wf, "hana")
        self.assertFalse(c["fits_in_practice"])
        self.assertTrue(c["fits_on_paper"])
        self.assertEqual(workmap.flags(wf)["over_capacity"], ["hana"])

    def test_everyone_carrying_work_is_checked_not_only_reviewers(self):
        # v0.1 checked reviewers only; Teodor here reviews nothing and is still overloaded.
        wf = team()
        workmap.add_step(wf, "W", "Work", "teodor", "frances", {"teodor": 50 * 60})
        self.assertEqual(workmap.flags(wf)["over_capacity"], ["teodor"])
        self.assertFalse(workmap.capacity(wf, "teodor")["fits_on_paper"])

    def test_receiver_who_is_not_a_reviewer_is_flagged(self):
        wf = team()
        workmap.add_step(wf, "W", "Analysis", "teodor", "frances", {"teodor": 39 * 60})
        workmap.add_step(wf, "A", "Agent recommendations", "planner_agent", "frances")
        workmap.add_step(wf, "M", "Model", "hana", "frances", {"hana": 60})
        workmap.add_handoff(wf, "H", "A", "M", "Recommendations", "frances")
        self.assertEqual(workmap.flags(wf)["over_capacity"], [])
        workmap.assign_receiver(wf, "H", "teodor", "frances", "Teodor reads them", minutes=90)
        c = workmap.capacity(wf, "teodor")
        self.assertEqual((c["receiving"], c["review"], c["planned"]), (90, 0, 39 * 60 + 90))
        self.assertEqual(workmap.flags(wf)["over_capacity"], ["teodor"])

    def test_receiving_alone_can_overload_someone(self):
        wf = team()
        workmap.add_step(wf, "A", "Agent output", "agent", "frances")
        workmap.add_step(wf, "B", "Use it", "client", "frances")
        workmap.add_handoff(wf, "H", "A", "B", "Output", "frances", receiver="frances", minutes=40 * 60 + 1)
        self.assertEqual(workmap.capacity(wf, "frances")["receiving"], 40 * 60 + 1)
        self.assertEqual(workmap.flags(wf)["over_capacity"], ["frances"])

    def test_receiving_minutes_are_kept_when_receiver_changes(self):
        wf = team()
        workmap.add_step(wf, "A", "Agent output", "agent", "frances")
        workmap.add_step(wf, "B", "Use it", "client", "frances")
        workmap.add_handoff(wf, "H", "A", "B", "Output", "frances", receiver="hana", minutes=30)
        workmap.assign_receiver(wf, "H", "teodor", "frances", "Teodor takes it over")
        self.assertEqual((workmap.receiving_load(wf, "hana"), workmap.receiving_load(wf, "teodor")), (0, 30))

    def test_invalid_receiving_minutes_refused(self):
        wf = team()
        workmap.add_step(wf, "A", "x", "agent", "frances")
        workmap.add_step(wf, "B", "y", "client", "frances")
        for n, bad in enumerate((-1, 1.5, True, "30")):
            with self.assertRaises(ValueError, msg=repr(bad)):
                workmap.add_handoff(wf, f"H{n}", "A", "B", "x", "frances", receiver="hana", minutes=bad)
        with self.assertRaises(ValueError):
            workmap.add_handoff(wf, "N", "A", "B", "x", "frances", minutes=30)      # minutes but no receiver
        workmap.add_handoff(wf, "K", "A", "B", "x", "frances")
        with self.assertRaises(ValueError):
            workmap.assign_receiver(wf, "K", "hana", "frances", "reason", minutes=-5)

    def test_invalid_allocations_refused(self):
        wf = team()
        for bad in ({"hana": -1}, {"hana": 1.5}, {"stranger": 10}, {"hana": True}):
            with self.assertRaises(ValueError, msg=repr(bad)):
                workmap.add_step(wf, f"S{len(wf.steps)}", "x", "hana", "frances", bad)
        with self.assertRaises(ValueError):
            workmap.add_step(wf, "K", "x", "hana", "frances", kind="meeting")


class Handoffs(unittest.TestCase):
    def setUp(self):
        self.wf = team()
        workmap.add_step(self.wf, "A", "Steering meeting", "frances", "frances", {"frances": 120})
        workmap.add_step(self.wf, "B", "Workstream actions", "client", "frances")

    def test_unowned_handoff_flagged_until_named(self):
        workmap.add_handoff(self.wf, "H", "A", "B", "Decisions", "frances")
        self.assertEqual(workmap.flags(self.wf)["unowned_handoffs"], ["H"])
        d = workmap.assign_receiver(self.wf, "H", "hana", "frances", "Hana sends the decision note")
        self.assertEqual(d.kind, "handoff_owner")
        self.assertEqual(workmap.flags(self.wf)["unowned_handoffs"], [])

    def test_invalid_handoffs_refused(self):
        with self.assertRaises(ValueError):
            workmap.add_handoff(self.wf, "H", "A", "Z", "x", "frances")
        with self.assertRaises(ValueError):
            workmap.add_handoff(self.wf, "H", "A", "B", "x", "frances", receiver="stranger")
        workmap.add_handoff(self.wf, "H", "A", "B", "x", "frances")
        with self.assertRaises(ValueError):
            workmap.add_handoff(self.wf, "H", "A", "B", "x", "frances")
        with self.assertRaises(ValueError):
            workmap.assign_receiver(self.wf, "H", "stranger", "frances", "reason")

    def test_only_the_receiver_records_receipt(self):
        workmap.add_handoff(self.wf, "H", "A", "B", "Decisions", "frances", receiver="hana")
        with self.assertRaises(PermissionError):
            workmap.handoff_received(self.wf, "H", "teodor")
        workmap.handoff_received(self.wf, "H", "hana", "sent")

    def test_hours_and_minutes(self):
        self.assertEqual(workmap.hm(2322), "38h 42m")
        self.assertEqual(workmap.hm(-42), "-0h 42m")


if __name__ == "__main__":
    unittest.main()
