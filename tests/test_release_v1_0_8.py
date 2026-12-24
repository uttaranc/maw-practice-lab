"""v1.0.8: a recorded role change supersedes a person's Chapter 3 plan line (code only).

Found in Chapter 15 Part A (C15-04): with Hana in her new role, portfolio.capacity_of,
reviewer_load, transfer_review, review.workforce_view, over_plan, last_measured and projected
all still read her Chapter 3 line (480, or her Week 26 projection), and record_capacity refused
to record any other figure for her. A second review transfer to the same receiver also replaced
the first allocation instead of adding to it. The fix is in force only once a role change is on
the record (the v1.0.6 and v1.0.7 pattern), so every earlier record reads exactly as before.
"""
import hashlib
import unittest

from maw.core.clock import at
from maw.core.decisions import record_decision
from maw.core.workforce import Workforce, add_person
from maw.modules import mandate, portfolio, review
from maw.sim import kellbrook_ch14 as ch14

CH14_CANONICAL = "774f3d57bc521783eb35b75920efe3bfb80fc9775c9af5ee87441318758ed8b9"
PEOPLE = (("frances", "Frances Arden", "Engagement director", 45, 40),
          ("hana", "Hana Liu", "Consultant", 45, 38),
          ("teodor", "Teodor Corwin", "Analyst", 45, 40),
          ("edmund", "Edmund Pryor", "Engagement partner", 50, 30),
          ("julia", "Julia Brandt", "Digital practice partner", 45, 4),
          ("platform", "Kellbrook platform team", "Technical team", 40, 8),
          ("newbie", "A consultant", "Consultant", 45, 40),
          ("lead2", "A partner", "Partner", 45, 30))


def world():
    wf = Workforce()
    for x in PEOPLE:
        add_person(wf, *x)
    portfolio.add_team(wf, "home", "Harrowmere engagement team", "frances", "julia")
    portfolio.add_team(wf, "retail", "Retail operations team", "hana", "julia")
    for a in ("alpha", "beta"):
        mandate.register_agent(wf, a, a.title(), "agent", "Drafting", "frances", "hana",
                               "frances")
        portfolio.record_entry(wf, a, "home", "PM-1", ["engagement"], "", ["hana"], True,
                               "julia")
    portfolio.allocate_reviewer(wf, "home", "hana", 480, 1, "frances", "Chapter 3's line")
    wf.clock.set(at(3, 1, 9, 0))
    return wf


def moved(wf, week=3):
    portfolio.record_role_change(wf, "hana", "home", "retail", "Leads retail", week, "frances",
                                 "lead2", "A new role")
    return wf


class BeforeAnyRoleChange(unittest.TestCase):
    def test_hana_reads_her_chapter3_line(self):
        wf = world()
        self.assertEqual(portfolio.capacity_of(wf, "hana")[0], 480)
        self.assertEqual(portfolio.capacity_of(wf, "hana", 9)[0], 480)
        self.assertEqual(review.plan_line(wf, "hana", 9), (480, "Chapter 3 plan"))
        self.assertEqual(review.team_members(wf, 9), review.TEAM)

    def test_record_capacity_still_refuses_a_plan_person(self):
        with self.assertRaises(ValueError):
            portfolio.record_capacity(world(), "hana", "retail", 2280, 2160, "hana", "x")

    def test_chapter14_canonical_record_is_unchanged(self):
        wf = ch14.run_chapter14()
        self.assertEqual(hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest(),
                         CH14_CANONICAL)
        self.assertFalse(any(d.kind == review.ROLE_CHANGE for d in wf.decisions.values()))
        self.assertEqual(portfolio.reviewer_load(wf, "hana", 52)["capacity"], 480)

    def test_a_capacity_without_a_first_week_applies_as_before(self):
        wf = world()
        portfolio.record_capacity(wf, "newbie", "home", 2400, 2280, "frances", "x")
        self.assertEqual(portfolio.capacity_of(wf, "newbie", 1)[0], 120)
        self.assertEqual(portfolio.capacity_of(wf, "newbie")[0], 120)


class RoleChange(unittest.TestCase):
    def test_only_the_team_left_records_it(self):
        with self.assertRaises(PermissionError):
            portfolio.record_role_change(world(), "hana", "home", "retail", "Leads retail", 3,
                                         "hana", "lead2", "x")

    def test_not_in_the_past_and_not_twice(self):
        with self.assertRaises(ValueError):
            portfolio.record_role_change(world(), "hana", "home", "retail", "Leads retail", 2,
                                         "frances", "lead2", "x")
        with self.assertRaises(ValueError):
            moved(moved(world()))

    def test_the_old_line_ends_and_nothing_replaces_it_until_recorded(self):
        wf = moved(world())
        self.assertEqual(portfolio.capacity_of(wf, "hana", 2)[0], 480)
        cap, basis = portfolio.capacity_of(wf, "hana", 3)
        self.assertIsNone(cap)
        self.assertIn("not established in the new role", basis)
        self.assertIsNone(review.plan_line(wf, "hana", 3)[0])

    def test_the_new_team_records_the_new_role_capacity(self):
        wf = moved(world())
        with self.assertRaises(ValueError):
            portfolio.record_capacity(wf, "hana", "home", 2280, 2160, "frances", "x", 3)
        with self.assertRaises(ValueError):
            portfolio.record_capacity(wf, "hana", "retail", 2280, 2160, "hana", "x")
        portfolio.record_capacity(wf, "hana", "retail", 2280, 2160, "hana", "x", from_week=3)
        self.assertEqual(portfolio.capacity_of(wf, "hana", 3)[0], 120)
        self.assertEqual(portfolio.capacity_of(wf, "hana", 2)[0], 480)
        self.assertEqual(portfolio.reviewer_load(wf, "hana", 4)["capacity"], 120)
        self.assertNotEqual(portfolio.reviewer_load(wf, "hana", 4)["capacity"], 480)

    def test_review_paths_read_the_new_line(self):
        wf = moved(world())
        portfolio.record_capacity(wf, "hana", "retail", 2280, 2160, "hana", "x", from_week=3)
        view = review.workforce_view(wf, 40)
        self.assertEqual(view["rows"]["hana"]["planned"], 120)
        self.assertEqual(view["team_members"], ["teodor"])
        self.assertIsNone(review.projected(wf, "hana", 40))
        self.assertNotIn("hana", review.over_plan(wf, 40))

    def test_projection_before_the_role_change_is_unchanged(self):
        self.assertEqual(review.projected(moved(world()), "hana", 2), 361)

    def test_a_dated_capacity_applies_from_its_week(self):
        wf = moved(world())
        portfolio.record_capacity(wf, "hana", "retail", 2280, 2160, "hana", "x", from_week=3)
        portfolio.record_capacity(wf, "hana", "retail", 2280, 2220, "hana", "y", from_week=6)
        self.assertEqual([portfolio.capacity_of(wf, "hana", w)[0] for w in (4, 6, 9)],
                         [120, 60, 60])


class TwoTransfers(unittest.TestCase):
    def test_a_second_transfer_adds_to_the_first(self):
        wf = moved(world())
        portfolio.record_capacity(wf, "newbie", "home", 2400, 1860, "frances", "x", 3)
        portfolio.transfer_review(wf, "home", "alpha", "hana", "newbie", 380, 3, "frances",
                                  "q", "r")
        portfolio.transfer_review(wf, "home", "beta", "hana", "newbie", 91, 3, "frances",
                                  "q", "r")
        self.assertEqual(portfolio._planned(wf, "home", "newbie", 3), 471)
        self.assertEqual(portfolio._planned(wf, "home", "hana", 3), 9)

    def test_an_overload_is_still_refused(self):
        wf = moved(world())
        portfolio.record_capacity(wf, "newbie", "home", 2400, 2000, "frances", "x", 3)
        portfolio.transfer_review(wf, "home", "alpha", "hana", "newbie", 380, 3, "frances",
                                  "q", "r")
        with self.assertRaises(PermissionError):
            portfolio.transfer_review(wf, "home", "beta", "hana", "newbie", 91, 3, "frances",
                                      "q", "r")

    def test_the_giver_keeps_the_rest_of_their_allocation(self):
        wf = world()
        portfolio.record_capacity(wf, "newbie", "home", 2400, 1860, "frances", "x")
        portfolio.transfer_review(wf, "home", "alpha", "hana", "newbie", 30, 3, "frances",
                                  "q", "r")
        rows = [d.choice for d in portfolio._kind(wf, portfolio.ALLOCATION)]
        self.assertEqual(rows[-2:], ["hana 450 min a week", "newbie 30 min a week"])


class RuleInForce(unittest.TestCase):
    def test_a_role_change_is_an_ordinary_decision(self):
        wf = moved(world())
        d = [d for d in wf.decisions.values() if d.kind == review.ROLE_CHANGE][0]
        self.assertIn("Supersedes: the Chapter 3 plan line (480 min a week) from Week 3",
                      d.evidence)
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())

    def test_another_kind_of_decision_does_not_change_the_line(self):
        wf = world()
        record_decision(wf, "note", "hana", "Hana leads retail", "x", "frances",
                        ["From Week 3"])
        self.assertEqual(portfolio.capacity_of(wf, "hana", 9)[0], 480)


if __name__ == "__main__":
    unittest.main()
