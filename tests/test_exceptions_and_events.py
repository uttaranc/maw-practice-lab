import unittest

from maw.core.clock import at
from maw.core.events import read_jsonl
from maw.core.workforce import Workforce
from maw.modules import exceptions, mandate
from maw.sim import kellbrook


class ElapsedVersusEffort(unittest.TestCase):
    def test_elapsed_and_effort_are_separate(self):
        wf = kellbrook.build_team()
        mandate.change_status(wf, "plumbline", "restricted", "frances", "draft only", evidence=("x",))
        wf.clock.set(at(11, 1, 9, 0))
        item = exceptions.stop(wf, "plumbline", "conflicting_sources", "Dates disagree")
        wf.clock.set(at(11, 1, 11, 30))
        exceptions.work_on(wf, item, "hana", 20)
        wf.clock.set(at(11, 1, 12, 0))
        exceptions.work_on(wf, item, "hana", 10)
        exceptions.clear(wf, item, "hana")
        self.assertEqual(wf.items[item].elapsed_minutes, 180)
        self.assertEqual(wf.items[item].effort_minutes, 30)

    def test_default_owner_is_reviewer_until_manager_decides(self):
        wf = kellbrook.build_team()
        item = exceptions.stop(wf, "plumbline", "missing_evidence", "No evidence")
        self.assertEqual(wf.items[item].assigned_to, "hana")
        exceptions.set_routing(wf, "plumbline", {"missing_evidence": "teodor"}, "frances", "Split the queue")
        item2 = exceptions.stop(wf, "plumbline", "missing_evidence", "No evidence")
        self.assertEqual(wf.items[item2].assigned_to, "teodor")
        item3 = exceptions.stop(wf, "plumbline", "conflicting_sources", "Dates disagree")
        self.assertEqual(wf.items[item3].assigned_to, "")

    def test_out_of_hours(self):
        self.assertEqual(exceptions.out_of_hours_minutes(at(11, 1, 17, 30), 60), 30)
        self.assertEqual(exceptions.out_of_hours_minutes(at(11, 6, 10, 0), 45), 45)
        self.assertEqual(exceptions.out_of_hours_minutes(at(11, 2, 10, 0), 45), 0)


class EventRecord(unittest.TestCase):
    def test_json_lines_sequence_and_schema(self):
        wf = kellbrook.run_chapter4()
        events = read_jsonl(wf.log.to_jsonl())
        self.assertEqual([e.seq for e in events], list(range(1, len(events) + 1)))
        self.assertTrue(all(e.schema_version == 1 for e in events))
        self.assertTrue(all(a.time <= b.time for a, b in zip(events, events[1:])))

    def test_replay_rebuilds_identical_state(self):
        wf = kellbrook.run_chapter4({"queue": "unchanged", "widen": "yes"})
        rebuilt = Workforce.replay(read_jsonl(wf.log.to_jsonl()))
        self.assertEqual(rebuilt.snapshot(), wf.snapshot())
        self.assertEqual(rebuilt.log.to_jsonl(), wf.log.to_jsonl())

    def test_broken_sequence_is_rejected(self):
        wf = kellbrook.build_team()
        lines = wf.log.to_jsonl().splitlines()
        with self.assertRaises(ValueError):
            read_jsonl("\n".join(lines[:1] + lines[2:]))

    def test_clock_cannot_go_backwards(self):
        wf = kellbrook.build_team()
        with self.assertRaises(ValueError):
            wf.clock.set(0)


if __name__ == "__main__":
    unittest.main()
