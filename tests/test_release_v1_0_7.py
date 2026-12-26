"""v1.0.7: one shared retirement safeguard, and the central restriction (code only).

Once the retirement rule is on the record, every path to retired (registry.retire,
mandate.change_status and portfolio.complete_retirement) consults
safeguard.retirement_holds. Before the rule, retirement is as Chapters 1 to 13 tell it.
Emergency suspension is untouched. An active central restriction is one more hold in
safeguard.outstanding: lifting it does not resume any agent, does not stand in for the
team's re-test, and clears nothing else on the list.
"""
import hashlib
import os
import unittest

from maw.core import safeguard
from maw.core.decisions import record_decision
from maw.core.model import ALLOW, DENY
from maw.core.workforce import Workforce, add_person
from maw.modules import changes, incidents, mandate, policy, portfolio, registry, workmap
from maw.sim import kellbrook_ch13 as ch13

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The small record these tests run on (the same fixture as tests/test_portfolio.py).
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


CH13_CANONICAL = "701943f07d7be4b048606e8500d1c1779b68718e74b0eab26d915e679ffb5b74"


def ruled(wf):
    portfolio.require_retirement_procedure(wf, "julia", "Retire only with nothing left")
    return wf


PATHS = {
    "registry.retire": lambda wf, a: registry.retire(wf, a, "frances", "Retire"),
    "mandate.change_status": lambda wf, a: mandate.change_status(wf, a, "retired", "frances",
                                                                 "Retire"),
}


class BeforeTheRule(unittest.TestCase):
    def test_every_path_retires_as_before(self):
        for name, path in PATHS.items():
            wf = world()
            relay_like(wf)
            path(wf, "old")
            self.assertEqual(wf.agents["old"].status, "retired", name)

    def test_chapter13s_canonical_record_is_unchanged(self):
        wf = ch13.run_chapter13()
        self.assertEqual(hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest(),
                         CH13_CANONICAL)
        self.assertFalse(safeguard.retirement_rule_in_force(wf))


class Bypass(unittest.TestCase):
    def test_switching_off_is_refused_on_every_path(self):
        for name, path in PATHS.items():
            wf = ruled(world())
            relay_like(wf)
            n = len(wf.log)
            with self.assertRaises(PermissionError, msg=name) as e:
                path(wf, "old")
            self.assertIn("no retirement procedure opened", str(e.exception))
            self.assertEqual((wf.agents["old"].status, len(wf.log)), ("active", n))

    def test_an_incomplete_procedure_is_refused_on_every_path(self):
        for name, path in dict(PATHS, complete=lambda wf, a: portfolio.complete_retirement(
                wf, safeguard.open_retirement_id(wf, a), "frances", "Retire")).items():
            wf = ruled(world())
            relay_like(wf)
            rid, duty = ready_retirement(wf)
            with self.assertRaises(PermissionError, msg=name) as e:
                path(wf, "old")
            self.assertIn("parallel run not completed", str(e.exception))
            self.assertEqual(wf.agents["old"].status, "active")

    def test_a_complete_procedure_retires_through_every_path(self):
        for name in ("registry.retire", "mandate.change_status", "complete"):
            wf = ruled(world())
            relay_like(wf)
            rid, duty = ready_retirement(wf)
            portfolio.approve_capacity(wf, rid, "teodor", "teodor", 20, "edmund", "ok")
            week = portfolio.week_of(wf.clock.now)
            self.assertTrue(all(r["passed"] for r in portfolio.parallel_run(wf, rid, [week],
                                                                            "frances")))
            self.assertEqual(safeguard.retirement_holds(wf, "old"), [])
            if name == "complete":
                portfolio.complete_retirement(wf, rid, "frances", "Done")
            else:
                PATHS[name](wf, "old")
            self.assertEqual(wf.agents["old"].status, "retired", name)

    def test_a_copy_without_its_own_mandate_is_refused(self):
        wf = ruled(world())
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        duty = portfolio.add_duty(wf, rid, "minutes", "purpose", False, ["hana"], "frances")
        mandate.register_agent(wf, "copy", "Copy", "agent", "Notes", "frances", "hana", "frances")
        portfolio.decide_duty(wf, rid, duty, "replacement", "copy", "frances", "Copied")
        holds = safeguard.retirement_holds(wf, "old")
        self.assertIn(f"replacement copy for duty {duty} has no mandate of its own", holds)


class EmptyRecord(unittest.TestCase):
    """Acceptance check 1: retirement cannot pass on an empty record."""

    def test_no_duties_and_no_access_are_holds(self):
        wf = ruled(world())
        relay_like(wf)
        portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        holds = safeguard.retirement_holds(wf, "old")
        self.assertIn("no duties recorded: an empty inventory is not evidence that every duty "
                      "is accounted for", holds)
        self.assertIn("no access inventory recorded: an empty record is not evidence that "
                      "access was removed", holds)
        self.assertIn("duty inventory not completed from all three sources (missing: purpose, "
                      "activity record, user)", holds)

    def test_a_partial_inventory_record_is_a_hold(self):
        wf = ruled(world())
        relay_like(wf)
        rid = portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        portfolio.add_duty(wf, rid, "minutes", "purpose", False, ["hana"], "frances")
        record_decision(wf, safeguard.RT_INVENTORY, rid, "partial", "x", "frances",
                        ["Source checked: purpose"])
        self.assertIn("duty inventory not completed from all three sources (missing: activity "
                      "record, user)", safeguard.retirement_holds(wf, "old"))
        record_decision(wf, safeguard.RT_ACCESS_INVENTORY, rid, "none", "x", "platform", [])
        self.assertIn("no access inventory recorded: an empty record is not evidence that "
                      "access was removed", safeguard.retirement_holds(wf, "old"))

    def test_each_listed_access_must_be_removed(self):
        wf = ruled(world())
        relay_like(wf)
        rid, _ = ready_retirement(wf)
        portfolio.record_access(wf, rid, ["mailbox", "calendar"], "platform")
        self.assertIn("access not removed: calendar", safeguard.retirement_holds(wf, "old"))


class Suspension(unittest.TestCase):
    def test_suspension_is_immediate_under_the_rule_a_retirement_and_a_restriction(self):
        wf = ruled(world())
        relay_like(wf)
        portfolio.open_retirement(wf, "old", "frances", "x", "Week 52")
        mandate.change_status(wf, "old", "suspended", "frances", "Unsafe")
        portfolio.central_restriction(wf, "SC1", ["alpha"], "julia", "unsafe")
        mandate.change_status(wf, "alpha", "suspended", "frances", "Unsafe")
        self.assertEqual((wf.agents["old"].status, wf.agents["alpha"].status),
                         ("suspended", "suspended"))
        n = len(wf.log)
        policy.record_breach(wf, "beta", "acted outside its mandate", "hana")
        self.assertEqual(wf.agents["beta"].status, "suspended")    # the stopping rule, at once
        self.assertGreater(len(wf.log), n)


def restricted(wf, agents=("alpha",)):
    return portfolio.central_restriction(wf, "SC1", list(agents), "julia", "unsafe")


def retest(wf, agent_id="alpha", fail=False):
    c = cases(wf, agent_id)
    if fail:
        c[0] = c[0][:4] + ("DENY",)
    policy.run_test_pack(wf, agent_id, c, "frances", as_if="active")


def resume(wf, agent_id="alpha"):
    return mandate.change_status(wf, agent_id, "active", "frances", "Back", ["Re-tested"])


class CentralRestriction(unittest.TestCase):
    def test_restore_refused_on_every_path_while_it_stands(self):
        wf = world()
        sid = restricted(wf)
        retest(wf)
        for path in (lambda: resume(wf),
                     lambda: registry.resume(wf, "alpha", "frances", "Back", ["Re-tested"]),
                     lambda: safeguard.check_reactivation(wf, "alpha")):
            with self.assertRaises(ValueError) as e:
                path()
            self.assertIn(f"central restriction {sid}", str(e.exception))
        self.assertIn(f"central restriction {sid}", changes.can_restore(wf, "alpha"))
        self.assertIn(f"central restriction {sid}", incidents.holds(wf, "alpha"))

    def test_the_lift_alone_does_not_resume(self):
        wf = world()
        sid = restricted(wf)
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", [])
        self.assertEqual(wf.agents["alpha"].status, "restricted")
        with self.assertRaises(ValueError) as e:
            resume(wf)
        self.assertIn("the team's re-test has not been run", str(e.exception))

    def test_a_re_test_from_before_the_restriction_does_not_count(self):
        wf = world()                                  # alpha's pack ran before the restriction
        sid = restricted(wf)
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", [])
        with self.assertRaises(ValueError):
            resume(wf)

    def test_lift_and_a_passing_re_test_together_resume(self):
        wf = world()
        sid = restricted(wf)
        retest(wf)
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", [])
        resume(wf)
        self.assertEqual(wf.agents["alpha"].status, "active")


class Independence(unittest.TestCase):
    """Acceptance check 2: lifting a platform restriction clears nothing else."""

    def lifted(self, setup):
        wf = world()
        sid = restricted(wf)
        setup(wf)
        retest(wf)
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", [])
        with self.assertRaises(ValueError) as e:
            resume(wf)
        self.assertNotIn(f"central restriction {sid}", str(e.exception))
        return str(e.exception)

    def test_an_unrelated_local_restriction_still_holds(self):
        def local(wf):
            wf.record("change_recorded", "frances", "CH9", change_id="CH9", agent_id="alpha",
                      kind="external", description="a source changed", recorded_by="frances")
            wf.record("change_mitigated", "frances", "CH9", choice="restrict",
                      decision_id="D999")
        self.assertIn("change CH9", self.lifted(local))

    def test_an_open_intervention_still_holds(self):
        self.assertIn("intervention item IV1", self.lifted(lambda wf: wf.record(
            "intervention_opened", "frances", "IV1", intervention_id="IV1", agent_id="alpha")))

    def test_an_open_incident_still_holds(self):
        found = self.lifted(lambda wf: incidents.open_incident(
            wf, "alpha", "wrong figure", "hana", "low", False))
        self.assertIn("incident INC001", found)

    def test_an_unresolved_breach_still_holds(self):
        self.assertIn("breach: sent outside", self.lifted(lambda wf: wf.record(
            "breach_detected", "hana", "alpha", description="sent outside", mandate_version=1,
            detected_by="hana")))

    def test_a_second_unlifted_restriction_still_holds(self):
        found = self.lifted(lambda wf: portfolio.central_restriction(
            wf, "SC2", ["alpha"], "julia", "another"))
        self.assertIn("central restriction CR002", found)

    def test_a_failed_re_test_still_holds(self):
        wf = world()
        sid = restricted(wf)
        retest(wf, fail=True)
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", [])
        with self.assertRaises(ValueError) as e:
            resume(wf)
        self.assertIn("the team's latest re-test failed", str(e.exception))

    def test_a_missing_re_test_still_holds(self):
        wf = world()
        sid = restricted(wf, ("gamma",))               # gamma has no test pack at all
        portfolio.lift_central_restriction(wf, sid, "julia", "safe", [])
        with self.assertRaises(ValueError) as e:
            mandate.change_status(wf, "gamma", "active", "ops_team", "Back", ["Lifted"])
        self.assertIn("the team's re-test has not been run", str(e.exception))


class Fingerprints(unittest.TestCase):
    def test_all_26_locked_manuscript_fingerprints_match(self):
        text = open(os.path.join(ROOT, "LOCKS.md"), encoding="utf-8").read()
        rows = {}
        for section, chapters in (("## v1.0.2 (current)", range(1, 9)),
                                  ("## Part III v1.0.1", range(9, 13)),
                                  ("## Part IV", (13,)),
                                  ("## Copyedit release v1.0.1 (Dec 2026, MAW-D150)", range(1, 14))):  # supersedes
            block = text[text.index(section):]
            for ch in chapters:
                row = [x for x in block.splitlines() if x.startswith(f"| {ch} |")][0]
                rows[ch] = [c.strip() for c in row.strip("|").split("|")][1:3]
        self.assertEqual(len(rows) * 2, 26)
        for ch, (md, docx) in rows.items():
            for ext, want in (("md", md), ("docx", docx)):
                path = os.path.join(ROOT, "manuscript", f"ch{ch:02d}.{ext}")
                if not os.path.exists(path):
                    path = os.path.join(ROOT, "manuscript", f"ch{ch}.{ext}")
                with open(path, "rb") as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(), want, f"{ch}.{ext}")


if __name__ == "__main__":
    unittest.main()
