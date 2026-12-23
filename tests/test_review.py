"""Chapter 9 unit tests: the review module (load by person, dates, decisions, mandate review,
allocation). Each test starts from the canonical end of Chapter 8, which is not changed."""
import unittest

from maw.core.clock import at
from maw.modules import review
from maw.sim import kellbrook_ch8 as ch8

PLUMBLINE_V1 = dict(permitted_tasks={"draft_summary", "publish_internal_summary", "read_records"},
                    restricted_tasks={"draft_summary", "read_records"})


def item(**kw):
    base = {"owner": "frances", "due_week": 32, "choice": "Something decided",
            "rationale": "Because", "evidence": ["What the record shows"]}
    return dict(base, **kw)


class Base(unittest.TestCase):
    def setUp(self):
        self.wf = ch8.run_chapter8()
        self.wf.clock.set(at(32, 1, 11, 30))


class LoadByPerson(Base):
    def test_planned_and_projected_kept_apart_from_measured(self):
        v = review.workforce_view(self.wf, 32)
        h, t = v["rows"]["hana"], v["rows"]["teodor"]
        self.assertEqual((h["planned"], h["projected"], h["measured"]), (480, 361, None))
        self.assertEqual((t["planned"], t["projected"], t["measured"]), (255, 325, None))
        self.assertIn("not complete", t["measured_window"])

    def test_partial_chapter_windows_are_never_measured_weeks(self):
        for week in range(26, 32):
            self.assertIsNone(review.measured(self.wf, "hana", week), week)
            self.assertIn("partial chapter window",
                          review.workforce_view(self.wf, week)["rows"]["hana"]["measured_window"])

    def test_team_fits_person_does_not(self):
        rows = {"hana": {"planned": 480, "projected": 361, "measured": None},
                "teodor": {"planned": 255, "projected": 325, "measured": None}}
        t = review.load_by_person(rows)
        self.assertEqual((t["projected"]["total"], t["projected"]["planned"]), (686, 735))
        self.assertTrue(t["projected"]["team_fits_person_does_not"])
        self.assertEqual(t["projected"]["over"], ["teodor"])
        self.assertIsNone(t["measured"])            # no team total until everyone is measured

    def test_team_total_is_the_sum_of_individuals(self):
        rows = {"hana": {"planned": 480, "projected": 700, "measured": 10},
                "teodor": {"planned": 255, "projected": 100, "measured": 20}}
        t = review.load_by_person(rows)
        self.assertEqual(t["measured"]["total"], 30)
        self.assertFalse(t["projected"]["team_fits"])
        self.assertFalse(t["projected"]["team_fits_person_does_not"])

    def test_last_measured_is_the_june_scorecard_window(self):
        last = review.last_measured(self.wf, 32)
        self.assertEqual(last["weeks"], 3)
        self.assertEqual(last["rows"]["hana"], {"measured": 2108, "planned": 1440})
        self.assertEqual(last["rows"]["teodor"], {"measured": 505, "planned": 765})


class Dates(Base):
    def test_obligations_at_week_32(self):
        rows = {r["id"]: r for r in review.obligations(self.wf, 32)}
        self.assertEqual(sorted(rows), ["INC001-2", "INC001-3", "INC001-4", "INC001-5",
                                        "MR-gleaner-W30", "MR-plumbline-W14",
                                        # v1.0.1 (B2): not yet due, so not on the Week 32 agenda
                                        "OS-gleaner-W39"])
        self.assertEqual(rows["MR-plumbline-W14"]["weeks_overdue"], 18)
        self.assertEqual(rows["MR-gleaner-W30"]["weeks_overdue"], 2)
        self.assertEqual({rows[f"INC001-{n}"]["owner"] for n in (2, 3, 4, 5)},
                         {"platform", "teodor", "edmund", "hana"})
        self.assertTrue(all(r["times_carried"] == 0 and not r["escalated"] for r in rows.values()))

    def test_carried_twice_is_escalated_and_a_deferral_resets_it(self):
        review.record_review(self.wf, 32, [], by="person")
        self.wf.clock.set(at(33, 1, 11, 30))
        review.record_review(self.wf, 33, [], by="person")
        self.wf.clock.set(at(34, 1, 11, 30))
        rows = {r["id"]: r for r in review.obligations(self.wf, 34)}
        self.assertEqual(rows["INC001-4"]["times_carried"], 2)
        self.assertTrue(rows["INC001-4"]["escalated"])
        self.assertEqual(rows["INC001-3"]["raise_with"], "hana")
        self.assertEqual(rows["INC001-4"]["raise_with"], "")   # nobody above Edmund
        review.record_review(self.wf, 34, [item(owner="edmund", due_week=35,
                                                defers={"INC001-4": 35})])
        row = [r for r in review.obligations(self.wf, 34) if r["id"] == "INC001-4"][0]
        self.assertEqual((row["due_week"], row["times_carried"], row["escalated"]), (35, 0, False))
        self.assertTrue(row["open"])

    def test_a_review_by_agent_hides_the_dates_but_still_escalates(self):
        # C09-03: the format changes what the manager sees, not whether the carry rule runs.
        review.record_review(self.wf, 32, [], by="agent")
        self.wf.clock.set(at(33, 1, 11, 30))
        review.record_review(self.wf, 33, [], by="agent")
        self.wf.clock.set(at(34, 1, 11, 30))
        rows = {r["id"]: r for r in review.obligations(self.wf, 34)}
        self.assertEqual((rows["INC001-4"]["times_carried"], rows["INC001-4"]["escalated"]), (2, True))
        agenda = review.assemble_agenda(self.wf, 34, "agent")
        self.assertNotIn("dates", agenda)
        self.assertNotIn("load", agenda)
        self.assertEqual([a["agent"] for a in agenda["agents"]], ["gleaner", "plumbline"])
        self.assertIn("INC001-4", [r["id"] for r in agenda["escalated"]])
        self.assertTrue(any(x.startswith("Escalated, required in any format: INC001-4")
                            for x in review.agenda_lines(agenda)))

    def test_completed_action_leaves_the_list_and_incident_stays_closed(self):
        self.wf.record("incident_action_completed", "hana", "INC001", number=5, kind="preventive",
                       completed_by="hana", evidence="Instruction rewritten")
        ids = [r["id"] for r in review.obligations(self.wf, 32)]
        self.assertNotIn("INC001-5", ids)
        self.assertEqual(self.wf.incidents["INC001"]["status"], "closed")


class Decisions(Base):
    def test_three_decisions_at_most(self):
        with self.assertRaises(ValueError):
            review.record_review(self.wf, 32, [item() for _ in range(4)])
        self.assertEqual(len(self.wf.decisions), 26)       # nothing recorded

    def test_one_owner_each_with_a_week_and_evidence(self):
        for bad in (item(owner=["hana", "teodor"]), item(owner="nobody"), item(due_week=31),
                    item(evidence=[]), item(rationale=" "), item(kind="agent_status")):
            with self.assertRaises(ValueError):
                review.record_review(self.wf, 32, [bad])
        with self.assertRaises(ValueError):
            review.record_review(self.wf, 33, [])           # not this week
        with self.assertRaises(ValueError):
            review.record_review(self.wf, 32, [{"decision_id": "D999"}])

    def test_review_and_decisions_are_recorded_decisions(self):
        r, made = review.record_review(self.wf, 32, [item(owner="teodor")])
        self.assertEqual(r.kind, "weekly_review")
        self.assertTrue(any(x.startswith("INC001-3:") for x in r.evidence))
        self.assertEqual(review.owner_and_due(made[0]), ("teodor", 32))


class MandateReview(Base):
    def test_confirm_records_the_next_review_and_issues_nothing(self):
        before = len(self.wf.mandates)
        d = review.review_mandate(self.wf, "plumbline", "confirm", "frances", "Still fits",
                                  ["Active since Week 31"], 39)
        self.assertEqual((d.kind, d.choice, d.conditions),
                         ("mandate_review", "confirm version 1", "Next review Week 39"))
        self.assertEqual(len(self.wf.mandates), before)
        self.assertEqual(self.wf.agents["plumbline"].status, "active")
        ids = [r["id"] for r in review.obligations(self.wf, 32)]
        self.assertNotIn("MR-plumbline-W14", ids)
        self.assertIn("MR-plumbline-W39", ids)

    def test_amend_may_change_the_review_week_or_narrow(self):
        review.review_mandate(self.wf, "plumbline", "amend", "frances", "Review week aligned",
                              ["Active"], 39)
        m = self.wf.mandate("plumbline")
        self.assertEqual((m.version, m.review_week), (2, 39))
        old = self.wf.mandate("plumbline", 1)
        for name in review.AMENDABLE:
            self.assertEqual(getattr(m, name), getattr(old, name), name)
        review.review_mandate(self.wf, "gleaner", "amend", "frances", "Narrower", ["Active"], 39,
                              {"spending_limit": "40.00"})
        self.assertEqual(str(self.wf.mandate("gleaner").spending_limit), "40.00")

    def test_amend_that_widens_is_refused(self):
        widen = [{"permitted_tasks": PLUMBLINE_V1["permitted_tasks"] | {"change_project_status"}},
                 {"permitted_data": {"assigned_engagement", "other_engagement"}},
                 {"restricted_tasks": PLUMBLINE_V1["restricted_tasks"] | {"publish_internal_summary"}},
                 {"prohibited_tasks": set()}, {"approval_tasks": set()},
                 {"approvers": {"frances", "hana"}}, {"spending_limit": "100"}]
        for amendments in widen:
            agent = "gleaner" if set(amendments) & {"approval_tasks", "spending_limit", "approvers",
                                                    "prohibited_tasks"} else "plumbline"
            before = (len(self.wf.log), self.wf.agents[agent].mandate_version)
            with self.assertRaises(PermissionError, msg=str(amendments)):
                review.review_mandate(self.wf, agent, "amend", "frances", "Wider", ["x"], 39,
                                      amendments)
            self.assertEqual((len(self.wf.log), self.wf.agents[agent].mandate_version), before)

    def test_guards(self):
        args = ("Fine", ["Evidence"], 39)
        with self.assertRaises(PermissionError):
            review.review_mandate(self.wf, "gleaner", "confirm", "hana", *args)
        with self.assertRaises(ValueError):
            review.review_mandate(self.wf, "gleaner", "extend", "frances", *args)
        with self.assertRaises(ValueError):
            review.review_mandate(self.wf, "gleaner", "confirm", "frances", "Fine", [], 39)
        with self.assertRaises(ValueError):
            review.review_mandate(self.wf, "gleaner", "confirm", "frances", "Fine", ["x"], 32)
        with self.assertRaises(ValueError):
            review.review_mandate(self.wf, "gleaner", "confirm", "frances", *args,
                                  {"spending_limit": "40"})
        with self.assertRaises(ValueError):
            review.review_mandate(self.wf, "gleaner", "amend", "frances", *args,
                                  {"purpose": "Anything"})

    def test_a_passed_review_week_changes_nothing(self):
        self.wf.clock.set(at(40, 1))
        self.assertEqual(self.wf.agents["plumbline"].status, "active")
        self.assertEqual(self.wf.agents["plumbline"].mandate_version, 1)


class Allocation(Base):
    def test_only_by_recorded_decision_of_the_owner(self):
        with self.assertRaises(PermissionError):
            review.allocate(self.wf, "first_afternoon_check", "teodor", "hana", "hana", "r", "c")
        for args in (("nothing", "teodor", "hana"), ("first_afternoon_check", "teodor", "teodor"),
                     ("first_afternoon_check", "teodor", "edmund"),
                     ("first_afternoon_check", "hana", "teodor")):
            with self.assertRaises(ValueError, msg=str(args)):
                review.allocate(self.wf, *args, "frances", "r", "c")
        with self.assertRaises(ValueError):
            review.allocate(self.wf, "first_afternoon_check", "teodor", "hana", "frances", "r", " ")
        with self.assertRaises(ValueError):
            review.allocate(self.wf, "first_afternoon_check", "teodor", "hana", "frances", "r", "c",
                            from_week=31)

    def test_spare_time_is_credited_only_by_allocation(self):
        review.record_review(self.wf, 32, [item(owner="hana")])
        self.assertEqual(review.projected(self.wf, "hana", 32), 361)
        d = review.allocate(self.wf, "first_afternoon_check", "teodor", "hana", "frances",
                            "Teodor is over plan", "Hana's mornings checked", from_week=33)
        self.assertEqual(d.evidence[:3], ("teodor -105 min a week", "hana +90 min a week",
                                          "From Week 33"))
        self.assertEqual((review.projected(self.wf, "hana", 32), review.projected(self.wf, "hana", 33)),
                         (361, 451))
        self.assertEqual(review.projected(self.wf, "teodor", 33), 220)
        self.assertEqual(review.projected(self.wf, "platform", 33), 90)
        self.assertEqual((review.holder(self.wf, "first_afternoon_check", 32),
                          review.holder(self.wf, "first_afternoon_check", 33)), ("teodor", "hana"))

    def test_a_sample_moves_fewer_minutes_than_it_frees(self):
        with self.assertRaises(ValueError):       # C09-02: a sample is a bounded trial
            review.allocate(self.wf, "afternoon_checks_sampled", "teodor", "frances", "frances",
                            "r", "c")
        review.allocate(self.wf, "afternoon_checks_sampled", "teodor", "frances", "frances", "r", "c",
                        trial_until=33)
        self.assertEqual(review.projected(self.wf, "teodor", 34), 325)   # the trial has ended
        self.assertEqual(review.projected(self.wf, "teodor", 32), 10)
        self.assertEqual(review.projected(self.wf, "frances", 32), 105)
        self.assertIsNone(review.projected(self.wf, "edmund", 32))


if __name__ == "__main__":
    unittest.main()
