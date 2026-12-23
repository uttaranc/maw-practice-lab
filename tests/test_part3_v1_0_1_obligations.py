"""Part III v1.0.1 (MAW-D98): dated reviews kept in view, with their history.

B2: objectives-sheet reviews and development-plan reviews are dated obligations, beside
mandate reviews, actions, outcomes and deferred decisions. Every obligation keeps its
original due date, each review held, each deferral and its age; a rescheduled item shows
its first date and how often it has been carried in all, so rescheduling never hides how
old it is. A mandate review replaced by a new version stays in the record, superseded.
B1: the flagging request stays open and escalated; Harrowmere has flagged nothing, and the
record says that this does not establish that nothing needed Kellbrook's view; Edmund is
named to pursue it by the Week 46 review. The reviews and records added are integration
corrections, recorded at their scheduled dates, each marked; none changes a measurement.
m13: the trial's condition is a read of every posted status, not a sample. m10: what the
trial added to Hana's weeks is read against keeping. S3: the Depot 7 saving, worked.
"""
import itertools
import unittest

from maw.core.clock import describe
from maw.core.decisions import record_decision
from maw.modules import authority, review
from maw.sim import kellbrook_ch10 as ch10
from maw.sim import kellbrook_ch12 as ch12

NEW_KINDS = ("development_plan", "objectives_review", "development_plan_review")


def rows(wf, week, closed=False):
    return {r["id"]: r for r in review.obligations(wf, week, include_closed=closed)}


def marked(wf):
    return sorted(d.decision_id for d in wf.decisions.values()
                  if review.INTEGRATION_CORRECTION in d.evidence)


class Obligations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch12.run_chapter12()
        cls.at46 = rows(cls.wf, 46)
        cls.all46 = rows(cls.wf, 46, closed=True)

    def test_due_objectives_review_is_on_its_weeks_agenda(self):
        lines = ch12._review_of(self.wf, 39).evidence
        self.assertIn("OS-gleaner-W39: Objectives sheet review: gleaner version 1 (frances, "
                      "due Week 39, 0 weeks overdue, carried 0)", lines)
        self.assertIn("OS-gleaner-W39", rows(ch10.run_chapter10(), 37))  # dated, not yet due
        self.assertFalse(any(x.startswith("OS-") for x in ch12._review_of(self.wf, 38).evidence))

    def test_due_development_plan_review_is_on_its_weeks_agenda(self):
        lines = ch12._review_of(self.wf, 44).evidence
        self.assertIn("DP-teodor-W44: Development plan review: teodor (frances, due Week 44, "
                      "0 weeks overdue, carried 0)", lines)

    def test_completed_reviews_keep_date_completion_and_next(self):
        o = self.all46["OS-gleaner-W39"]
        self.assertEqual((o["open"], o["original_due_week"], describe(o["closed_at"]),
                          o["closed_with"], o["next_review_week"]),
                         (False, 39, "Week 39, Tuesday 14:00", "Keep version 1 unchanged", 52))
        p = self.all46["DP-teodor-W44"]
        self.assertEqual((p["open"], describe(p["closed_at"]), p["next_review_week"]),
                         (False, "Week 44, Monday 11:30", 50))
        self.assertTrue(p["closed_with"].startswith("Plan confirmed unchanged"))
        for rid, due in (("OS-gleaner-W52", 52), ("OS-plumbline-W52", 52),
                         ("DP-teodor-W50", 50), ("MR-gleaner-W52", 52), ("MR-plumbline-W48", 48)):
            self.assertEqual((self.at46[rid]["open"], self.at46[rid]["due_week"]), (True, due))

    def test_plumbline_sheet_review_history_is_kept(self):
        w26 = self.all46["OS-plumbline-W26"]
        self.assertEqual((w26["open"], w26["closed_with"]), (False, "keep"))  # Chapter 6, D016
        w39 = self.all46["OS-plumbline-W39"]
        self.assertTrue(w39["unscheduled"])                   # held with no date on the record
        self.assertEqual(w39["next_review_week"], 52)

    def test_overdue_item_shows_weeks_overdue_and_age(self):
        r = self.at46["D064"]
        self.assertEqual((r["due_week"], r["original_due_week"], r["weeks_overdue"],
                          r["age_weeks"], r["times_carried"], r["escalated"]),
                         (38, 38, 8, 8, 7, True))
        late = rows(self.wf, 60)["OS-gleaner-W52"]
        self.assertEqual((late["weeks_overdue"], late["age_weeks"]), (8, 8))

    def test_rescheduling_keeps_first_date_every_deferral_and_age(self):
        f = self.at46["D035-F"]
        self.assertEqual((f["original_due_week"], f["due_week"], f["age_weeks"]), (37, 46, 9))
        self.assertEqual([(d["week"], d["to_week"]) for d in f["deferrals"]],
                         [(37, 39), (39, 42), (42, 46)])
        self.assertEqual(f["times_carried"], 0)          # Chapter 9's escalation rule (9.2)
        self.assertEqual(f["times_carried_total"], 8)    # the count is never reset
        c = self.at46[self.wf.ch12["condition_check"]]
        self.assertEqual((c["original_due_week"], len(c["deferrals"]), c["age_weeks"]),
                         (43, 3, 3))

    def test_agenda_line_shows_a_rescheduled_items_history(self):
        lines = ch12._review_of(self.wf, 45).evidence
        got = [x for x in lines if x.startswith("D035-F")][0]
        self.assertIn("first due Week 37, rescheduled 3 times, 8 weeks since its first date, "
                      "carried 7 in all", got)
        ag = review.assemble_agenda(self.wf, 46, by="agent")
        text = review.agenda_lines(ag)
        self.assertTrue(any("first due Week 37, rescheduled 3 times" in x for x in text))

    def test_superseded_mandate_review_stays_in_the_record(self):
        s = self.all46["MR-plumbline-W52"]
        self.assertEqual((s["open"], s["superseded"], s["closed_with"]),
                         (False, True, "Superseded: mandate version 2 issued Week 44, its "
                                       "review Week 48"))
        g = self.all46["MR-gleaner-W14"]
        self.assertTrue(g["superseded"])
        self.assertEqual(g["age_weeks"], 14)                 # Week 14 to Week 28: not hidden
        trial = authority.state(self.wf, ch12.RID)
        self.assertEqual(self.wf.mandate("plumbline").review_week, 48)
        self.assertEqual(ch12.TRIAL_END, 48)
        self.assertTrue(trial)

    def test_week39_mandate_reviews_are_recorded_once(self):
        w39 = [d for d in self.wf.decisions.values() if d.kind == "mandate_review"
               and describe(d.decided_at).startswith("Week 39")]
        self.assertEqual(sorted((d.subject, d.conditions) for d in w39),
                         [("gleaner", "Next review Week 52"), ("plumbline", "Next review Week 52")])
        self.assertTrue(all(review.INTEGRATION_CORRECTION not in d.evidence for d in w39))


class Provenance(unittest.TestCase):
    def test_every_newly_added_historical_record_carries_the_marker(self):
        for combo in [None] + [dict(zip(("decision", "evidence"), c)) for c in
                               itertools.product(ch12.DECISION_OPTIONS, ch12.EVIDENCE_OPTIONS)]:
            wf = ch12.run_chapter12(combo)
            new = [d for d in wf.decisions.values() if d.kind in NEW_KINDS or
                   d.subject == "flagging request"]
            self.assertEqual(len(new), 5, combo)
            self.assertEqual(sorted(d.decision_id for d in new), marked(wf), combo)
            for d in new:
                self.assertEqual(d.evidence[-1], review.INTEGRATION_CORRECTION)

    def test_new_records_are_at_their_scheduled_dates(self):
        wf = ch12.run_chapter12()
        got = {d.kind if d.kind in NEW_KINDS else d.subject: describe(d.decided_at)
               for d in wf.decisions.values() if d.decision_id in marked(wf)}
        self.assertEqual(got["development_plan"], "Week 39, Monday 14:00")
        self.assertEqual(got["development_plan_review"], "Week 44, Monday 11:30")
        self.assertEqual(got["flagging request"], "Week 45, Monday 11:30")
        times = sorted(describe(d.decided_at) for d in wf.decisions.values()
                       if d.kind == "objectives_review")
        self.assertEqual(times, ["Week 39, Tuesday 14:00", "Week 39, Tuesday 14:30"])

    def test_no_measurement_changed(self):
        wf = ch12.run_chapter12()
        cap = ch12.capacity(wf)["rows"]
        self.assertEqual([cap["teodor"][w] for w in range(39, 46)], [301, 280, 310, 280, 280, 280, 280])
        self.assertEqual([cap["hana"][w] for w in range(39, 46)], [471, 471, 471, 471, 486, 476, 479])
        self.assertEqual([cap["analysts"][w] for w in (39, 40, 41)], [84, 105, 105])
        self.assertFalse([e for e in wf.efforts if "objectives" in e.note or
                          "development plan" in e.note])


class TargetsAndEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch12.run_chapter12()

    def test_gleaner_target_retained_without_a_claim_it_is_met(self):
        d = [d for d in self.wf.decisions.values() if d.kind == "objectives_review"
             and d.subject == "gleaner"][0]
        self.assertIn("Target G1 retained: Briefs accepted on first review, at least 95 percent",
                      d.evidence)
        self.assertIn("Not established: whether G1 is met; no period has been measured against "
                      "version 1 since it was set", d.evidence)
        self.assertNotIn("met", d.choice.lower())

    def test_plan_review_is_early_evidence_not_mastery(self):
        d = self.wf.decisions[self.wf.ch12["plan_review"]]
        self.assertIn("Early evidence, not mastery: the record does not show that Teodor's "
                      "judgment is formed", d.evidence)
        self.assertEqual(d.conditions, "Owner frances; Next review Week 50")


class FlaggingRequest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch12.run_chapter12()
        cls.req = ch12.flagging_request(cls.wf)
        cls.rec = cls.wf.decisions[cls.wf.ch12["flagging"]]

    def test_request_stays_open_escalated_and_is_pursued_by_edmund(self):
        r = rows(self.wf, 46)[self.req.decision_id]
        self.assertEqual((r["open"], r["escalated"], r.get("deferred", False), r["pursued_by"],
                          r["pursue_by_week"]), (True, True, False, "edmund", 46))
        self.assertEqual(r["times_carried"], 7)          # not reset by naming Edmund
        self.assertEqual(self.rec.conditions, "Owner edmund; due Week 46")

    def test_absence_of_flags_is_not_recorded_as_nothing_needed(self):
        self.assertIn("Flagged recommendations received from Harrowmere: 0", self.rec.evidence)
        self.assertIn("Not established: that no recommendation needed Kellbrook's view; an "
                      "absence of flags is an absence, not evidence", self.rec.evidence)
        self.assertIn("Due Week 38 and overdue since; escalated since Week 41; carried 6 times",
                      self.rec.evidence)

    def test_no_record_in_any_run_infers_nothing_needed_attention(self):
        runs = [ch12.run_chapter12(dict(zip(("decision", "evidence"), c))) for c in
                itertools.product(ch12.DECISION_OPTIONS, ch12.EVIDENCE_OPTIONS)]
        for wf in runs + [ch10.run_chapter10()]:
            for d in wf.decisions.values():
                for x in [d.choice, d.rationale] + list(d.evidence):
                    if review._ABSENCE.search(x):
                        self.assertTrue(x.startswith(review.NOT_ESTABLISHED), x)

    def test_a_record_that_infers_nothing_needed_is_refused(self):
        wf = ch12.run_chapter12()
        item = {"subject": "flagging request", "owner": "edmund", "due_week": 46,
                "choice": "Close the request", "rationale": "Harrowmere flagged nothing",
                "evidence": ["Nothing needed Kellbrook's view"]}
        with self.assertRaises(ValueError):
            review.record_owned(wf, item, "frances")
        with self.assertRaises(ValueError):
            review.review_objectives(wf, "gleaner", "frances", "kept",
                                     ["No issues needed attention"], 53)


class Recording(unittest.TestCase):
    def test_objectives_review_rules(self):
        wf = ch12.run_chapter12()
        with self.assertRaises(PermissionError):
            review.review_objectives(wf, "gleaner", "hana", "kept", ["read"], 53)
        with self.assertRaises(ValueError):
            review.review_objectives(wf, "gleaner", "frances", "kept", ["read"], 46)
        with self.assertRaises(ValueError):
            review.review_development_plan(wf, "hana", "frances", "kept", "why", ["read"], 50)
        with self.assertRaises(PermissionError):
            review.review_development_plan(wf, "teodor", "hana", "kept", "why", ["read"], 52)


class Corrections(unittest.TestCase):
    def test_m13_the_trials_condition_is_every_posted_status(self):
        wf = ch12.run_chapter12()
        d = [d for d in wf.decisions.values() if d.kind == "authority_decision"][0]
        self.assertEqual(d.choice, "Widen with conditions: a bounded trial with every posted "
                                   "status read after posting, a stop and an expiry")
        self.assertNotIn("sample", d.choice.lower())
        self.assertTrue(any(x.startswith("Read after posting: Hana reads every posted status")
                            for x in d.evidence))
        self.assertFalse(any(x.startswith("Sample:") for x in d.evidence))

    def test_m10_what_the_trial_added_against_keeping(self):
        self.assertEqual(ch12.trial_minutes_against_keep(), {43: 15, 44: 0, 45: 3})

    def test_s3_the_depot7_saving_reproduced(self):
        self.assertEqual((ch10.FIXED_SAVED, ch10.EXTRA_PER_PALLET, ch10.DEPOT4_SPARE,
                          ch10.OVERFLOW_PER_PALLET),
                         (2_350_000, {"pre": 11.00, "current": 15.50}, 70_000, 35))
        self.assertEqual(ch10.saving(62_000, "current"), 2_350_000 - 961_000)
        self.assertEqual(ch10.saving(84_000, "current"), 2_350_000 - 1_302_000 - 490_000)
        self.assertEqual(ch10.saving(62_000, "pre"), 2_350_000 - 682_000)
        self.assertEqual((ch10.saving(62_000, "current"), ch10.saving(84_000, "current"),
                          ch10.saving(62_000, "pre")), (1_389_000, 558_000, 1_668_000))


if __name__ == "__main__":
    unittest.main()
