"""Chapter 14: the portfolio module, unit by unit, on a small record of its own."""
import unittest

from maw.core import safeguard
from maw.core.decisions import record_decision
from maw.core.model import ALLOW, DENY
from maw.core.workforce import Workforce, add_person
from maw.modules import mandate, policy, portfolio, registry, workmap

PEOPLE = (("frances", "Frances Arden", "Engagement director", 45, 40),
          ("hana", "Hana Okafor", "Senior consultant", 45, 38),
          ("teodor", "Teodor Corwin", "Analyst", 45, 40),
          ("edmund", "Edmund Pryor", "Engagement partner", 50, 30),
          ("julia", "Julia Brandt", "Digital practice partner", 45, 4),
          ("platform", "Kellbrook platform team", "Technical team", 40, 8),
          ("ops_team", "Kellbrook operations team", "Team", 45, 40))


def cases(wf, agent_id):
    m = wf.mandate(agent_id)
    task, data = sorted(m.permitted_tasks)[0], sorted(m.permitted_data)[0]
    return [("permitted", task, data, "0", ALLOW),
            ("prohibited", sorted(m.prohibited_tasks)[0], data, "0", DENY)]


def agent(wf, agent_id, owner="frances", permitted=("draft",), prohibited=("send_client_email",),
          pack=True):
    mandate.register_agent(wf, agent_id, agent_id.title(), "agent", "Internal drafting", owner,
                           "hana", owner)
    mandate.issue_mandate(wf, agent_id, owner, "Internal drafting", set(permitted),
                          {"engagement"}, set(prohibited), set(), {owner}, "0",
                          "suspend_on_breach", 52, restricted_tasks={"read"} | set(permitted))
    mandate.change_status(wf, agent_id, "active", owner, "Ready", ["Mandate issued"])
    if pack:
        policy.run_test_pack(wf, agent_id, cases(wf, agent_id), owner)
    return agent_id


def world():
    """Two teams, three agents, one shared model and reviewer; the rule not yet in force."""
    wf = Workforce()
    for p in PEOPLE:
        add_person(wf, *p)
    portfolio.add_team(wf, "home", "Harrowmere engagement team", "frances", "julia")
    portfolio.add_team(wf, "ops", "Operations team", "ops_team", "julia")
    agent(wf, "alpha")
    agent(wf, "beta")
    agent(wf, "gamma", owner="ops_team", pack=False)
    portfolio.record_entry(wf, "alpha", "home", "PM-1", ["engagement"], "PSC", ["teodor"], True,
                           "julia")
    portfolio.record_entry(wf, "beta", "home", "PM-2", ["engagement"], "", ["hana"], False, "julia")
    portfolio.record_entry(wf, "gamma", "ops", "PM-1", ["ops_data"], "PSC", ["teodor"], True,
                           "julia")
    wf.clock.advance(60)
    return wf


def relay_like(wf, agent_id="old", **listing):
    """An agent found in an inventory, as Chapter 1 lists it: no mandate."""
    fields = dict(initiation="event", oversight="review", owner="frances", reviewer="hana",
                  acts_externally=False)
    fields.update(listing)
    registry.list_entry(wf, agent_id, "Old agent", "agent", "Notes and internal follow-ups",
                        "frances", **fields)
    portfolio.record_entry(wf, agent_id, "home", "PM-0", ["engagement"], "PSC", ["hana"], True,
                           "julia")
    return agent_id


def ready_retirement(wf, agent_id="old"):
    """A retirement with every step done except the last, for tests that remove one step."""
    rid = portfolio.open_retirement(wf, agent_id, "frances", "Support ends", "end of Week 52")
    duty = portfolio.add_duty(wf, rid, "minutes", "purpose", False, ["hana"], "frances")
    portfolio.complete_duty_inventory(wf, rid, "frances", {s: "read" for s in
                                                            portfolio.DUTY_SOURCES})
    portfolio.decide_duty(wf, rid, duty, "person", "teodor", "frances", "He takes the minutes")
    portfolio.notify(wf, rid, "hana", "Teodor takes the minutes", "frances")
    portfolio.record_access(wf, rid, ["mailbox"], "platform")
    portfolio.remove_access(wf, rid, "mailbox", "platform", "Removed")
    portfolio.preserve_record(wf, rid, "platform")
    wf.clock.advance(7 * 24 * 60)
    wf.record("effort_logged", "teodor", "minutes", person_id="teodor", agent_id="",
              category="manual", minutes=20, at=wf.clock.now, note=f"{duty} minutes by hand")
    record_decision(wf, portfolio.CHECK, rid, "ok", "x", "frances",
                    [f"Week: {portfolio.week_of(wf.clock.now)}", "Outputs compared: 1",
                     "Met the agreed standard: 1"])
    return rid, duty


class View(unittest.TestCase):
    def test_every_agent_in_use_with_team_owner_mandate_review_and_pack(self):
        wf = world()
        relay_like(wf)
        rows = {r["agent_id"]: r for r in portfolio.portfolio_view(wf)}
        self.assertEqual(rows["alpha"]["team"], "home")
        self.assertEqual((rows["alpha"]["mandate"], rows["alpha"]["review_week"]), (1, 52))
        self.assertEqual(rows["gamma"]["missing"], ["no test pack"])
        self.assertEqual(rows["old"]["missing"], ["no mandate", "no review date", "no test pack"])

    def test_shared_dependencies_group_across_teams(self):
        wf = world()
        s = portfolio.shared_dependencies(wf)
        self.assertEqual(s["model version"]["PM-1"]["teams"], ["home", "ops"])
        self.assertTrue(s["reviewer"]["teodor"]["across_teams"])
        self.assertNotIn("PM-2", s["model version"])          # held by one agent only
        self.assertNotIn("hana", s["reviewer"])


class ReviewerLoad(unittest.TestCase):
    def test_flagged_only_when_the_combined_figure_exceeds_capacity(self):
        wf = world()
        portfolio.allocate_reviewer(wf, "home", "teodor", 200, 1, "frances", "plan")
        portfolio.allocate_reviewer(wf, "ops", "teodor", 50, 1, "ops_team", "plan")
        load = portfolio.reviewer_load(wf, "teodor", 1)
        self.assertEqual((load["capacity"], load["combined"]["planned"]), (255, 250))
        self.assertEqual(load["flags"], [])                   # shared, but within capacity
        portfolio.allocate_reviewer(wf, "ops", "teodor", 60, 1, "ops_team", "more")
        load = portfolio.reviewer_load(wf, "teodor", 1)
        self.assertEqual(load["combined"]["planned"], 260)
        self.assertIn("planned: combined 260 exceeds capacity 255 while each team's figure "
                      "fits alone", load["flags"])
        self.assertIsNone(load["combined"]["measured"])       # Week 1 is not a measured week

    def test_capacity_is_the_plan_line_not_nominal_hours(self):
        load = portfolio.reviewer_load(world(), "edmund", 1)
        self.assertIsNone(load["capacity"])
        self.assertEqual(load["flags"], [])


class SharedChange(unittest.TestCase):
    def test_notice_to_every_affected_team_by_the_platform_team_only(self):
        wf = world()
        with self.assertRaises(PermissionError):
            portfolio.notify_change(wf, "SC1", "model version", "PM-1", "update", "Friday",
                                    "frances")
        made = portfolio.notify_change(wf, "SC1", "model version", "PM-1", "update", "Friday",
                                       "julia")
        self.assertEqual(sorted(safeguard.line(d, "Team") for d in made), ["home", "ops"])

    def test_restriction_uses_the_status_path_and_the_lift_resumes_nothing(self):
        wf = world()
        sid = portfolio.central_restriction(wf, "SC1", ["alpha", "gamma"], "julia", "unsafe")
        self.assertEqual([wf.agents[a].status for a in ("alpha", "gamma")],
                         ["restricted", "restricted"])
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", ["verified"])
        self.assertEqual([wf.agents[a].status for a in ("alpha", "gamma")],
                         ["restricted", "restricted"])
        with self.assertRaises(PermissionError):
            portfolio.lift_central_restriction(wf, sid, "frances", "again", [])


class Permission(unittest.TestCase):
    def _external(self, wf, agent_id):
        rid = portfolio.open_retirement(wf, agent_id, "frances", "x", "Week 52")
        return rid, portfolio.add_duty(wf, rid, "client reminders", "activity record", True, [],
                                       "frances", "the client's leads")

    def test_missing_authorization_is_neither_permission_nor_prohibition(self):
        wf = world()
        relay_like(wf)
        rid, duty = self._external(wf, "old")
        p = portfolio.check_permission(wf, rid, duty, "frances")
        self.assertEqual(p["evidence"], "authorization_missing")
        self.assertEqual(p["allowed"], ["not_authorized", "cannot_be_established"])
        self.assertEqual(p["branch"], "")                     # the owner rules, not the code
        with self.assertRaises(PermissionError):
            portfolio.treat(wf, rid, duty, "authorized_not_documented", "frances", "x")

    def test_an_explicit_prohibition_allows_one_treatment(self):
        wf = world()
        rid, duty = self._external(wf, "alpha")              # mandate prohibits client email
        p = portfolio.check_permission(wf, rid, duty, "frances")
        self.assertEqual((p["evidence"], p["branch"]), ("explicit_prohibition", "not_authorized"))
        with self.assertRaises(PermissionError):
            portfolio.treat(wf, rid, duty, "cannot_be_established", "frances", "x")

    def test_an_explicit_authorization_is_a_governance_gap_to_disclose(self):
        wf = world()
        agent(wf, "delta", permitted=("send_client_email",), prohibited=("publish",))
        rid, duty = self._external(wf, "delta")
        p = portfolio.check_permission(wf, rid, duty, "frances")
        self.assertEqual((p["evidence"], p["branch"]),
                         ("explicit_authorization", "authorized_not_documented"))

    def test_permission_is_never_created_after_the_fact(self):
        wf = world()
        relay_like(wf)
        rid, duty = self._external(wf, "old")
        wf.clock.advance(10)
        record_decision(wf, "external_authorization", "old", "Approve reminders now", "x",
                        "frances", ["Agent: old"])
        self.assertEqual(portfolio.check_permission(wf, rid, duty, "frances")["evidence"],
                         "authorization_missing")

    def test_an_internal_duty_raises_no_authority_question(self):
        wf = world()
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        duty = portfolio.add_duty(wf, rid, "digest", "user", False, ["edmund"], "frances")
        self.assertEqual(portfolio.check_permission(wf, rid, duty, "frances")["evidence"],
                         "internal")


class RetirementSteps(unittest.TestCase):
    def test_duties_name_a_source_and_external_duties_a_recipient(self):
        wf = world()
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        with self.assertRaises(ValueError):
            portfolio.add_duty(wf, rid, "x", "rumor", False, [], "frances")
        with self.assertRaises(ValueError):
            portfolio.add_duty(wf, rid, "x", "activity record", True, [], "frances")

    def test_the_inventory_needs_all_three_sources_and_a_duty(self):
        wf = world()
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        with self.assertRaises(ValueError):
            portfolio.complete_duty_inventory(wf, rid, "frances", {s: "read" for s in
                                                                    portfolio.DUTY_SOURCES})
        portfolio.add_duty(wf, rid, "minutes", "purpose", False, ["hana"], "frances")
        with self.assertRaises(ValueError):
            portfolio.complete_duty_inventory(wf, rid, "frances", {"purpose": "read",
                                                                    "user": "asked"})

    def test_access_inventory_cannot_be_empty_and_only_listed_items_are_removed(self):
        wf = world()
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        with self.assertRaises(ValueError):
            portfolio.record_access(wf, rid, [], "platform")
        portfolio.record_access(wf, rid, ["mailbox"], "platform")
        with self.assertRaises(ValueError):
            portfolio.remove_access(wf, rid, "calendar", "platform", "x")
        with self.assertRaises(PermissionError):
            portfolio.remove_access(wf, rid, "mailbox", "frances", "x")

    def test_the_owning_team_decides_each_duty(self):
        wf = world()
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        duty = portfolio.add_duty(wf, rid, "minutes", "purpose", False, ["hana"], "frances")
        with self.assertRaises(PermissionError):
            portfolio.decide_duty(wf, rid, duty, "person", "teodor", "julia", "x")
        with self.assertRaises(ValueError):
            portfolio.decide_duty(wf, rid, duty, "replacement", "old", "frances", "x")

    def test_a_handoff_is_repointed_through_the_work_map(self):
        wf = world()
        relay_like(wf)
        workmap.add_step(wf, "s_old", "minutes", "old", "frances")
        workmap.add_step(wf, "s_new", "minutes", "alpha", "frances")
        workmap.add_step(wf, "note", "note", "hana", "frances")
        workmap.add_handoff(wf, "H1", "s_old", "note", "minutes", "frances", receiver="hana")
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        portfolio.repoint_handoff(wf, rid, "H1", "s_new", "frances", "x")
        self.assertEqual((wf.handoffs["H1-R"].from_step, wf.handoffs["H1-R"].receiver),
                         ("s_new", "hana"))
        self.assertNotIn("handoff H1 still draws on old", safeguard.retirement_holds(wf, "old"))

    def test_the_five_parallel_tests_each_read_their_own_evidence(self):
        wf = world()
        relay_like(wf)
        rid, duty = ready_retirement(wf)
        week = portfolio.week_of(wf.clock.now)
        results = portfolio.parallel_results(wf, rid, [week])
        self.assertEqual([r["passed"] for r in results], [True, True, True, False, True])
        self.assertIn("teodor: no approved capacity", results[3]["detail"])
        portfolio.approve_capacity(wf, rid, "teodor", "teodor", 20, "edmund", "approved")
        self.assertTrue(portfolio.parallel_results(wf, rid, [week])[3]["passed"])
        portfolio.approve_capacity(wf, rid, "teodor", "teodor", 15, "edmund", "less")
        self.assertFalse(portfolio.parallel_results(wf, rid, [week])[3]["passed"])
        empty = portfolio.parallel_results(wf, rid, [week + 1])
        self.assertFalse(empty[0]["passed"])                  # nothing done that week
        self.assertFalse(empty[1]["passed"])                  # nothing compared that week


if __name__ == "__main__":
    unittest.main()
