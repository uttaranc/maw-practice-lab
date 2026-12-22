"""Chapter 6: the scorecard keeps four parts apart and records the review decision."""
import unittest

from maw.core.clock import at
from maw.core.workforce import Workforce, add_person
from maw.modules import exceptions, mandate, objectives, policy, scorecard
from maw.sim import kellbrook


def team():
    wf = kellbrook.build_team()
    mandate.change_status(wf, "gleaner", "active", "frances", "Ready", evidence=("Test pack",))
    for person, category, minutes, hour in (("hana", "verification", 60, 8), ("hana", "rework", 30, 14),
                                            ("teodor", "verification", 20, 10),
                                            ("platform", "administration", 15, 11)):
        wf.clock.set(max(wf.clock.now, at(10, 2, hour, 0)))
        wf.record("effort_logged", person, "gleaner", person_id=person, agent_id="gleaner",
                  category=category, minutes=minutes, at=at(10, 2, hour, 0), note="")
    wf.clock.set(at(10, 3, 9, 0))
    return wf


AGENT = {"units": 10, "completed": 10, "accepted_first_review": 9, "on_time": 10, "exceptions": 0,
         "errors_found_later": 1}
FIX = {"when": 100, "by": "hana", "found_by": "frances", "minutes": 45}
TEAM = {"delivered": 10, "no_later_errors": 9, "correct_after_remediation": 10, "remediation": [FIX],
        "cycle_minutes": "120", "cycle_measure": "Request to accepted brief"}
OUTCOME = {"measure": "Options accepted", "status": "measured", "value": 2, "unit": "count",
           "source": "Steering minutes", "reported_by": "frances", "confirmed": True}
LATER = {"measure": "Milestones reopened", "status": "not yet measured", "unit": "count",
         "source": "Client, July", "owner": "frances", "expected_week": 28}


def card(wf, period="Q1", agent=None, team_=None, outcomes=None, **kw):
    return scorecard.record_scorecard(wf, "gleaner", period, at(10, 2), at(10, 3), agent or dict(AGENT),
                                      team_ or dict(TEAM),
                                      [dict(OUTCOME)] if outcomes is None else outcomes, "frances", **kw)


class Scorecard(unittest.TestCase):
    def test_effort_read_from_record_by_person_and_kind(self):
        c = card(team())
        self.assertEqual(c["effort"]["hana"], {"checking": 60, "correction": 30, "coordination": 0,
                                               "administration": 0, "out_of_hours": 60})
        self.assertEqual(c["effort"]["teodor"]["checking"], 20)
        self.assertEqual(c["effort"]["platform"]["administration"], 15)

    def test_four_parts_kept_apart_and_no_composite(self):
        c = card(team())
        for part in ("agent", "effort", "team", "outcomes", "basis"):
            self.assertIn(part, c)
        names = [n for n in dir(scorecard) if not n.startswith("_")]
        for bad in ("composite", "overall", "weighted", "rating", "total_score", "combined"):
            self.assertFalse([n for n in names if bad in n.lower()], bad)
        self.assertNotIn("score", c)
        self.assertEqual(set(scorecard.DIMENSIONS), {"agent", "effort", "team", "outcomes"})

    def test_basis_names_the_mandate_and_sheet_in_force(self):
        c = card(team())
        self.assertEqual((c["basis"]["mandate_version"], c["basis"]["sheet_version"]), (1, 0))
        self.assertEqual(len(c["basis"]["segments"]), 1)
        self.assertIn(("basis", "No objectives sheet in force: no balancing measure or limit was read"),
                      scorecard.signals(c))

    def test_validation(self):
        wf = team()
        bad_agent = [dict(AGENT, units=True), dict(AGENT, units=-1), dict(AGENT, units=1.5),
                     dict(AGENT, completed=11), dict(AGENT, accepted_first_review=11), dict(AGENT, on_time=11),
                     dict(AGENT, extra=1), {k: v for k, v in AGENT.items() if k != "exceptions"}]
        for a in bad_agent:
            with self.assertRaises(ValueError, msg=str(a)):
                card(wf, agent=a)
        bad_team = [dict(TEAM, no_later_errors=11), dict(TEAM, cycle_minutes="-1"),
                    dict(TEAM, cycle_minutes="NaN"), dict(TEAM, cycle_minutes="fifty"),
                    dict(TEAM, cycle_minutes=True), dict(TEAM, cycle_measure=" "),
                    dict(TEAM, before_period="Weeks 1 to 4"), dict(TEAM, correct_after_remediation=11),
                    dict(TEAM, correct_after_remediation=8), dict(TEAM, remediation=[]),
                    dict(TEAM, remediation=[dict(FIX, by="maud")]), dict(TEAM, delivered_sound=9),
                    dict(TEAM, exception_resolution_minutes="60", before_period="Weeks 1 to 4")]
        for t in bad_team:
            with self.assertRaises(ValueError, msg=str(t)):
                card(wf, team_=t)
        bad_outcomes = [dict(OUTCOME, confirmed=1), dict(OUTCOME, status="unknown"), dict(OUTCOME, source=""), dict(OUTCOME, reported_by="maud"),
                        dict(OUTCOME, unit="percent", value="100.01"), dict(OUTCOME, unit="percent", value="-0.01"),
                        dict(OUTCOME, unit="litres"), dict(OUTCOME, value=True)]
        for o in bad_outcomes:
            with self.assertRaises(ValueError, msg=str(o)):
                card(wf, outcomes=[o])
        with self.assertRaises(ValueError):
            card(wf, outcomes=[])
        for value in ("0", "100"):
            card(wf, period=f"P{value}", outcomes=[dict(OUTCOME, unit="percent", value=value)])

    def test_named_people_known_agent_finished_period(self):
        wf = team()
        with self.assertRaises(ValueError):
            scorecard.record_scorecard(wf, "nobody", "Q1", at(10, 1), at(10, 3), AGENT, TEAM, [OUTCOME], "frances")
        with self.assertRaises(ValueError):
            scorecard.record_scorecard(wf, "gleaner", "Q1", at(10, 1), at(10, 3), AGENT, TEAM, [OUTCOME], "")
        with self.assertRaises(ValueError):
            scorecard.record_scorecard(wf, "gleaner", "Q1", at(10, 1), at(11, 1), AGENT, TEAM, [OUTCOME], "frances")

    def test_duplicate_period_needs_explicit_correction(self):
        wf = team()
        card(wf)
        with self.assertRaises(ValueError):
            card(wf)
        with self.assertRaises(ValueError):
            card(wf, period="Q9", correction="Typo")
        fixed = card(wf, agent=dict(AGENT, accepted_first_review=8), correction="One acceptance was recorded twice")
        self.assertEqual(fixed["agent"]["accepted_first_review"], 8)
        self.assertEqual(fixed["replaces"]["agent"]["accepted_first_review"], 9)

    def test_concentration_signal_boundary(self):
        wf = Workforce()
        for pid in ("frances", "hana", "teodor"):
            wf.record("person_added", "setup", pid, person_id=pid, name=pid, role="", nominal_hours=40,
                      available_hours=40)
        c = {"agent": dict(AGENT, errors_found_later=0), "team": dict(TEAM, no_later_errors=10),
             "basis": {"sheet_version": 1, "breaches": 0, "disclosures": 0}, "outcomes": [],
             "effort": {"hana": {"checking": 2, "out_of_hours": 0}, "teodor": {"checking": 1, "out_of_hours": 0}}}
        self.assertEqual(scorecard.signals(c), [])            # exactly two thirds: not flagged
        c["effort"]["hana"]["checking"] = 3
        self.assertEqual([p for p, _ in scorecard.signals(c)], ["effort"])


class ReviewDecision(unittest.TestCase):
    def test_keep_records_decision_with_evidence(self):
        wf = team()
        card(wf)
        d = scorecard.review(wf, "gleaner", "Q1", "keep", "frances", "Sound work", ["First review 9 of 10"])
        self.assertEqual((d.kind, d.choice), ("agent_review", "keep"))
        self.assertEqual(d.evidence, ("Scorecard: gleaner, Q1", "First review 9 of 10"))
        self.assertEqual(wf.agents["gleaner"].status, "active")
        self.assertEqual(wf.reviews[-1]["decision_id"], d.decision_id)

    def test_review_rules(self):
        wf = team()
        with self.assertRaises(ValueError):
            scorecard.review(wf, "gleaner", "Q1", "keep", "frances", "No card yet", ["x"])
        card(wf)
        with self.assertRaises(ValueError):
            scorecard.review(wf, "gleaner", "Q1", "promote", "frances", "Unknown", ["x"])
        with self.assertRaises(PermissionError):
            scorecard.review(wf, "gleaner", "Q1", "keep", "hana", "Not the owner", ["x"])
        with self.assertRaises(ValueError):
            scorecard.review(wf, "gleaner", "Q1", "keep", "frances", " ", ["x"])
        with self.assertRaises(ValueError):
            scorecard.review(wf, "gleaner", "Q1", "keep", "frances", "Empty evidence", [""])
        scorecard.review(wf, "gleaner", "Q1", "adjust", "frances", "Share the checking", ["x"])
        with self.assertRaises(ValueError):
            scorecard.review(wf, "gleaner", "Q1", "keep", "frances", "Again", ["x"])

    def test_restrict_and_retire_change_status_and_revoke_approvals(self):
        for choice, status in (("restrict", "restricted"), ("retire", "retired")):
            wf = team()
            rid = policy.submit(wf, "gleaner", "research", "public", "65.00")
            approval_id = policy.grant_approval(wf, rid, "frances")
            card(wf)
            scorecard.review(wf, "gleaner", "Q1", choice, "frances", "Evidence says so", ["x"])
            self.assertEqual(wf.agents["gleaner"].status, status)
            self.assertTrue(wf.approvals[approval_id].revoked)
            self.assertIn("approvals_revoked", [e.type for e in wf.log])
            self.assertFalse(policy.execute(wf, rid))

    def test_attribution_and_replay(self):
        wf = team()
        item = exceptions.stop(wf, "plumbline", "missing_evidence", "No document")
        with self.assertRaises(ValueError):
            scorecard.attribute(wf, item, "Carrier procurement", "yes", "teodor")
        with self.assertRaises(ValueError):
            scorecard.attribute(wf, "S999", "Carrier procurement", True, "teodor")
        scorecard.attribute(wf, item, "Carrier procurement", True, "teodor")
        self.assertEqual(scorecard.causes(wf, "plumbline", 0, wf.clock.now + 1), {"Carrier procurement": 1})
        card(wf)
        scorecard.review(wf, "gleaner", "Q1", "restrict", "frances", "Narrow it", ["x"])
        self.assertEqual(Workforce.replay(list(wf.log)).snapshot(), wf.snapshot())


def sheet_team():
    wf = Workforce()
    wf.clock.set(at(17, 1, 9, 0))
    add_person(wf, "frances", "Frances Arden", "Engagement director", 45, 40)
    add_person(wf, "hana", "Hana Liu", "Consultant", 45, 38)
    mandate.register_agent(wf, "plumbline", "Plumbline", "agent", "Reconcile status reports",
                           owner="frances", reviewer="hana", registered_by="frances")
    return wf


def set_sheet(wf):
    m = objectives.measure
    return objectives.set_objectives(wf, "plumbline", "A summary we can rely on", [
        m("ready_by", "Ready by 08:00", "target", "at_most", 480, reader="frances"),
        m("out_of_hours", "Early work", "limit", "at_most", 0, balances="ready_by", reader="frances")],
        "frances", "Balance the target", review_week=26)


class Basis(unittest.TestCase):
    def test_sheet_change_midway_keeps_every_result(self):
        wf = sheet_team()
        set_sheet(wf)
        objectives.record_results(wf, "plumbline", 17, {"ready_by": 430, "out_of_hours": 0}, "frances")
        wf.clock.set(at(18, 1, 9, 0))
        set_sheet(wf)
        objectives.record_results(wf, "plumbline", 18, {"ready_by": 420, "out_of_hours": 0}, "frances")
        b = scorecard.basis(wf, "plumbline", at(17, 1, 9, 0), at(19, 1))
        self.assertEqual(len(scorecard.basis(wf, "plumbline", at(17, 1), at(19, 1))["segments"]), 3)  # none first
        self.assertEqual((b["consistent"], b["sheet_version"], b["sheet_periods"]), (False, None, [17, 18]))
        self.assertEqual([(x["sheet_version"], x["sheet_periods"]) for x in b["segments"]], [(1, [17]), (2, [18])])

    def test_mandate_version_recorded_per_segment(self):
        wf = team()
        mandate.issue_mandate(wf, "gleaner", "frances", "Support client research",
                              permitted_tasks={"research"}, permitted_data={"public"}, prohibited_tasks=set(),
                              approval_tasks=set(), approvers={"frances"}, spending_limit="50.00",
                              stopping_rule="suspend_on_breach", review_week=30)
        wf.clock.set(at(10, 3, 10, 0))
        c = scorecard.record_scorecard(wf, "gleaner", "Q1", at(10, 2), at(10, 3, 10, 0), dict(AGENT),
                                       dict(TEAM), [dict(OUTCOME)], "frances")
        b = c["basis"]
        self.assertEqual([x["mandate_version"] for x in b["segments"]], [1, 2])
        self.assertIsNone(b["mandate_version"])
        self.assertIn(("basis", "The mandate or objectives sheet changed in the period: read each segment"),
                      scorecard.signals(c))

    def test_open_at_period_end_differs_from_open_now(self):
        wf = sheet_team()
        set_sheet(wf)
        objectives.record_results(wf, "plumbline", 17, {"ready_by": 430, "out_of_hours": 30}, "frances")
        end = wf.clock.now + 1
        wf.clock.set(at(18, 1, 9, 0))
        before = scorecard.basis(wf, "plumbline", at(17, 1), end)
        self.assertEqual((before["interventions_open_at_end"], before["interventions_open_now"]), (1, 1))
        item = sorted(wf.interventions)[0]
        objectives.close_intervention(wf, item, "frances", "Handled", "Work moved into hours")
        after = scorecard.basis(wf, "plumbline", at(17, 1), end)
        self.assertEqual((after["interventions_open_at_end"], after["interventions_open_now"]), (1, 0))


class OutcomesAndCapacity(unittest.TestCase):
    def test_outcome_not_yet_measured(self):
        wf = team()
        c = card(wf, outcomes=[dict(LATER)])
        self.assertEqual((c["outcomes"][0]["owner"], c["outcomes"][0]["expected_week"]), ("frances", 28))
        self.assertNotIn("value", c["outcomes"][0])
        self.assertIn("outcomes", [part for part, _ in scorecard.signals(c)])
        bad = [{k: v for k, v in LATER.items() if k != "owner"}, dict(LATER, owner="maud"), dict(LATER, owner=""),
               {k: v for k, v in LATER.items() if k != "expected_week"}, dict(LATER, expected_week=0),
               dict(LATER, expected_week="July"), dict(LATER, value=0)]
        for o in bad:
            with self.assertRaises(ValueError, msg=str(o)):
                card(wf, period="Q9", outcomes=[o])

    def test_capacity_planned_against_actual(self):
        wf = team()
        c = card(wf, planned={"hana": 60, "teodor": 60, "platform": 60}, planned_assumption="Test plan")
        self.assertEqual(c["capacity"]["people"]["hana"], {"planned": 60, "this_agent": 90, "all_agents": 90,
                                                           "fits": False})
        self.assertTrue(c["capacity"]["people"]["teodor"]["fits"])
        with self.assertRaises(ValueError):
            card(wf, period="Q8", planned={"hana": 60}, planned_assumption="Test plan")
        with self.assertRaises(ValueError):
            card(wf, period="Q7", planned={"hana": 60, "teodor": 60, "platform": 60})


class DecisionIntegrity(unittest.TestCase):
    def assert_nothing_recorded(self, wf, call, agent_id="gleaner"):
        before = (len(wf.decisions), len(wf.reviews), wf.agents[agent_id].status, len(wf.log))
        with self.assertRaises(ValueError):
            call()
        self.assertEqual((len(wf.decisions), len(wf.reviews), wf.agents[agent_id].status, len(wf.log)), before)

    def test_retired_agent_cannot_be_restricted_retired_or_kept(self):
        wf = team()
        card(wf)
        mandate.change_status(wf, "gleaner", "retired", "frances", "Done", evidence=("x",))
        for choice in ("restrict", "retire", "keep"):
            self.assert_nothing_recorded(wf, lambda: scorecard.review(
                wf, "gleaner", "Q1", choice, "frances", "Try again", ["x"]))

    def test_no_mandate_means_no_restrict(self):
        wf = team()
        mandate.register_agent(wf, "scribe", "Scribe", "agent", "Take notes", owner="frances",
                               reviewer="hana", registered_by="frances")
        scorecard.record_scorecard(wf, "scribe", "Q1", at(10, 1), at(10, 3), dict(AGENT), dict(TEAM),
                                   [dict(LATER)], "frances")
        self.assert_nothing_recorded(wf, lambda: scorecard.review(
            wf, "scribe", "Q1", "restrict", "frances", "Narrow it", ["Test pack"]), "scribe")

    def test_reinstating_a_suspended_agent_needs_evidence(self):
        wf = team()
        card(wf)
        mandate.change_status(wf, "gleaner", "suspended", "frances", "Breach", evidence=("x",))
        self.assert_nothing_recorded(wf, lambda: scorecard.review(
            wf, "gleaner", "Q1", "restrict", "frances", "Back, narrower", []))
        scorecard.review(wf, "gleaner", "Q1", "restrict", "frances", "Back, narrower", ["Fix tested"])
        self.assertEqual((wf.agents["gleaner"].status, wf.reviews[-1]["status"]), ("restricted", "restricted"))

    def test_valid_restrict_revokes_approvals_and_records_status(self):
        wf = team()
        approval_id = policy.grant_approval(wf, policy.submit(wf, "gleaner", "research", "public", "65.00"), "frances")
        card(wf)
        scorecard.review(wf, "gleaner", "Q1", "restrict", "frances", "Narrow it", ["x"])
        self.assertTrue(wf.approvals[approval_id].revoked)
        self.assertEqual(wf.reviews[-1]["status"], "restricted")
        self.assertEqual([d.kind for d in wf.decisions.values()][-2:], ["agent_review", "agent_status"])


if __name__ == "__main__":
    unittest.main()
