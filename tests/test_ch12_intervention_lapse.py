"""Chapter 12 (MAW-D94): Chapter 11's intervention condition was met, visible, and not tested.

Teodor's measured agent work was above Chapter 11's estimate of 280 in Week 39 (301) and
Week 41 (310). The Week 39 figure was on the Monday review's agenda in Week 40. The
condition was a sentence in the allocation decision, not a dated item on the agenda, so the
Week 40 and 41 reviews showed the figure and did not test the trigger. At the Week 42 review
Frances records the lapse, puts the condition on the agenda as a dated obligation from Week
43, and then makes her capacity decision as before. No measurement changes.
"""
import unittest

from maw.modules import review
from maw.sim import kellbrook_ch12 as ch12


def line(d, head):
    return [x for x in d.evidence if x.startswith(head)]


class InterventionLapse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch12.run_chapter12()
        cls.lapse = cls.wf.decisions[cls.wf.ch12["lapse"]]

    def test_the_breach_is_recorded_with_its_weeks_visibility_and_delay(self):
        x = ch12.lapse(self.wf)
        self.assertEqual((x["weeks"], x["figures"]), ([39, 41], {39: 301, 41: 310}))
        self.assertEqual((x["first_visible"], x["delay_weeks"]), (40, 2))
        d = self.lapse
        self.assertEqual((d.decided_by, d.subject), ("frances", ch12.LAPSE_SUBJECT))
        self.assertEqual(line(d, "Trigger met"),
                         ["Trigger met: Week 39 (301 against the estimate of 280)",
                          "Trigger met: Week 41 (310 against the estimate of 280)"])
        self.assertIn("Week 40, Monday 11:30", line(d, "First visible")[0])
        self.assertEqual(line(d, "Detection delay"),
                         ["Detection delay: 2 weeks (visible Week 40; recorded Week 42)"])
        self.assertIn("Week 43", line(d, "Corrective action")[0])

    def test_weeks_40_and_41_showed_the_figure_and_no_check(self):
        for week, n in ((40, 301), (41, 280)):
            r = ch12._review_of(self.wf, week)
            self.assertIn(f"Load: teodor planned 255, projected 115, last measured {n} of 255",
                          " | ".join(r.evidence))
            self.assertFalse([x for x in r.evidence if "intervention" in x.lower()])
        early = [d for d in self.wf.decisions.values() if d.subject == ch12.LAPSE_SUBJECT
                 and d.decided_at < ch12.at(42, 1)]
        self.assertEqual(early, [])

    def test_the_condition_is_on_every_agenda_from_week43(self):
        cid = self.wf.ch12["condition_check"]
        self.assertEqual(self.wf.decisions[cid].kind, "deferred_decision")
        r42 = ch12._review_of(self.wf, 42)
        self.assertFalse([x for x in r42.evidence if x.startswith(cid + ":")])
        for week in (43, 44, 45):
            r = ch12._review_of(self.wf, week)
            self.assertTrue([x for x in r.evidence if x.startswith(cid + ":")
                             and f"due Week {week}" in x], week)
        tests = [self.wf.decisions[i] for i in self.wf.ch12["condition_tests"]]
        self.assertEqual([t.choice for t in tests],
                         [f"Intervention condition tested on Week {w}: not met"
                          for w in (42, 43, 44)])
        rows = [r for r in review.obligations(self.wf, 46) if r["id"] == cid]
        self.assertEqual((rows[0]["due_week"], rows[0]["open"]), (46, True))

    def test_no_measurement_changed(self):
        cap = ch12.capacity(self.wf)
        self.assertEqual([cap["rows"]["teodor"][w] for w in ch12.WEEKS],
                         [340, 340, 301, 280, 310, 280, 280, 280, 280])
        self.assertEqual([cap["rows"]["hana"][w] for w in (39, 40, 41, 42, 43, 44, 45)],
                         [471, 471, 471, 471, 486, 476, 479])
        self.assertEqual(cap["estimate_ch11"], ch12.CH11_ESTIMATE)
        self.assertEqual(ch12.CH11_ESTIMATE["teodor"], 280)
        self.assertFalse([e for e in self.wf.efforts if "lapse" in e.note.lower()
                          or "intervention" in e.note.lower()])

    def test_capacity_and_authority_decisions_stay_separate(self):
        cap = self.wf.decisions[self.wf.ch12["capacity_decision"]]
        self.assertEqual((cap.kind, cap.subject), ("review_decision", "capacity"))
        ids = {self.wf.ch12["lapse"], self.wf.ch12["condition_check"], cap.decision_id}
        self.assertEqual(len(ids), 3)
        self.assertEqual(int(cap.decision_id[1:]), int(self.lapse.decision_id[1:]) + 2)
        for d in self.wf.decisions.values():
            if d.subject.startswith(ch12.RID):
                self.assertFalse(set(" ".join(d.evidence).split()) & ids, d.decision_id)
        for d in (cap, self.lapse):
            self.assertNotIn(ch12.RID, " ".join(d.evidence) + d.choice)
