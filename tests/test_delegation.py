"""Chapter 2 module: the delegation assessment and the baseline."""
import unittest

from maw.core.workforce import Workforce, add_person
from maw.modules import delegation


def team():
    wf = Workforce()
    add_person(wf, "frances", "Frances", "Director", 45, 40)
    add_person(wf, "hana", "Hana", "Consultant", 45, 38)
    return wf


def task(wf, task_id, consequence="low", reversible=True, volume=1, timings=(), learning="some"):
    delegation.define_task(wf, task_id, task_id, consequence, reversible, volume, learning, "frances")
    for m in timings:
        delegation.time_task(wf, task_id, m, "hana", "hana")
    return wf.tasks[task_id]


class Baseline(unittest.TestCase):
    def test_baseline_is_the_average_of_timings(self):
        wf = team()
        t = task(wf, "T", timings=(70, 90))
        self.assertEqual(t.baseline_minutes, 80)
        self.assertTrue(delegation.can_judge(t))

    def test_no_timings_no_baseline(self):
        wf = team()
        t = task(wf, "T")
        self.assertIsNone(t.baseline_minutes)
        self.assertFalse(delegation.can_judge(t))
        self.assertIsNone(delegation.weekly_minutes(t))

    def test_invalid_timings_refused(self):
        wf = team()
        task(wf, "T")
        for bad in (0, -5, 12.5, True, "80", None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                delegation.time_task(wf, "T", bad, "hana", "hana")
        with self.assertRaises(ValueError):
            delegation.time_task(wf, "missing", 10, "hana", "hana")


class Recommendation(unittest.TestCase):
    def rec(self, **kw):
        wf = team()
        return delegation.recommend(task(wf, "T", **kw))[0]

    def test_order_of_questions(self):
        self.assertEqual(self.rec(), "measure first")
        self.assertEqual(self.rec(timings=(59,)), "person")                    # one minute under the threshold
        self.assertEqual(self.rec(timings=(60,)), "agent")                     # exactly at the threshold
        self.assertEqual(self.rec(consequence="high", reversible=False, timings=(60,)), "person")
        self.assertEqual(self.rec(consequence="high", reversible=True, timings=(60,)), "agent with review")
        self.assertEqual(self.rec(consequence="low", reversible=False, timings=(60,)), "agent with review")
        self.assertEqual(self.rec(consequence="medium", timings=(60,)), "agent with review")

    def test_volume_counts(self):
        self.assertEqual(self.rec(volume=2, timings=(30,)), "agent")
        self.assertEqual(self.rec(volume=0, timings=(300,)), "person")

    def test_invalid_definitions_refused(self):
        wf = team()
        with self.assertRaises(ValueError):
            task(wf, "A", consequence="severe")
        with self.assertRaises(ValueError):
            task(wf, "B", learning="lots")
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                task(wf, f"C{bad}", volume=bad)
        task(wf, "D")
        with self.assertRaises(ValueError):
            task(wf, "D")


class BooleanInputs(unittest.TestCase):
    """Regression: v0.1 used bool(reversible), so the string "False" became True."""

    def test_reversible_must_be_a_real_boolean(self):
        wf = team()
        for n, bad in enumerate(("False", "True", 0, 1, None)):
            with self.assertRaises(TypeError, msg=repr(bad)):
                delegation.define_task(wf, f"B{n}", "x", "high", bad, 1, "some", "frances")
        self.assertEqual(wf.tasks, {})

    def test_real_booleans_are_kept_exactly(self):
        wf = team()
        t = task(wf, "F", consequence="high", reversible=False, timings=(60,))
        self.assertIs(t.reversible, False)
        self.assertEqual(delegation.recommend(t)[0], "person")    # serious and cannot be undone
        u = task(wf, "T", consequence="high", reversible=True, timings=(60,))
        self.assertIs(u.reversible, True)
        self.assertEqual(delegation.recommend(u)[0], "agent with review")

    def test_reasons_say_time_not_value(self):
        wf = team()
        self.assertIn("time saved", delegation.recommend(task(wf, "N"))[1])
        self.assertIn("too little time", delegation.recommend(task(wf, "S", timings=(30,)))[1])


class Decision(unittest.TestCase):
    def test_choice_recorded_beside_recommendation(self):
        wf = team()
        task(wf, "T", timings=(80,), volume=12)
        d = delegation.decide(wf, "T", "agent with review", "frances", "Review until quality is known")
        self.assertEqual(wf.tasks["T"].assignment, "agent with review")
        self.assertIn("Recommended: agent", d.evidence[1])
        event = [e for e in wf.log if e.type == "task_assigned"][-1]
        self.assertEqual((event.data["recommendation"], event.data["agrees"]), ("agent", False))

    def test_invalid_choice_and_missing_reason(self):
        wf = team()
        task(wf, "T", timings=(80,))
        with self.assertRaises(ValueError):
            delegation.decide(wf, "T", "robot", "frances", "reason")
        with self.assertRaises(ValueError):
            delegation.decide(wf, "T", "agent", "frances", "")
        self.assertEqual(wf.tasks["T"].assignment, "")


if __name__ == "__main__":
    unittest.main()
