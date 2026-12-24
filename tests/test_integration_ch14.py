"""Chapter 14 integration: the record from Week 49 to the end of Week 52, end to end."""
import hashlib
import os
import unittest

from maw.core import safeguard
from maw.modules import portfolio
from maw.sim import kellbrook_ch13 as ch13, kellbrook_ch14 as ch14
from maw.sim.kellbrook_part1 import INVENTORY, run_part1
from exercises import ch14_portfolio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH13_CANONICAL = "701943f07d7be4b048606e8500d1c1779b68718e74b0eab26d915e679ffb5b74"
CH14_CANONICAL = "774f3d57bc52"          # first 12 characters; the full hash is in the handoff


class Chapter14(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch14.run_chapter14()
        cls.ch13 = ch13.run_chapter13()

    def test_ch14_01_inherits_the_chapter13_record_byte_for_byte(self):
        a, b = self.ch13.log.to_jsonl(), self.wf.log.to_jsonl()
        self.assertEqual(hashlib.sha256(a.encode("utf-8")).hexdigest(), CH13_CANONICAL)
        self.assertTrue(b.startswith(a))
        self.assertEqual(self.wf.ch14["start_events"], 5811)

    def test_ch14_02_relay_enters_with_its_week1_fields(self):
        row = [r for r in INVENTORY if r[0] == "g01"][0]
        week1 = [e for e in run_part1().log if e.subject == "g01"][0].data
        listed = [e for e in self.wf.log if e.type == "agent_registered"
                  and e.subject == "g01"][0].data
        for k in ("name", "kind", "purpose", "owner", "reviewer", "mandate_version",
                  "acts_externally", "initiation", "oversight", "origin", "built_by"):
            self.assertEqual(listed[k], week1[k], k)
        self.assertEqual((listed["purpose"], listed["mandate_version"], listed["owner"],
                          listed["reviewer"], listed["acts_externally"]),
                         (row[3], 0, "frances", "hana", False))
        self.assertFalse(any(e.subject == "g01" for e in self.ch13.log))

    def test_ch14_03_five_teams_five_configurations_one_model(self):
        then = ch14.as_of(self.wf, ch14.INVENTORY_AT)
        self.assertEqual(len(portfolio.teams(then)), 5)
        shared = portfolio.shared_dependencies(then)
        x = shared["model version"][ch14.MODEL]
        self.assertEqual((len(x["agents"]), len(x["teams"])), (5, 5))
        self.assertEqual(len(shared["credential"][ch14.CREDENTIAL]["teams"]), 3)
        self.assertEqual(shared["reviewer"]["teodor"]["teams"],
                         ["harrowmere_engagement", "procurement"])

    def test_ch14_04_no_new_named_people(self):
        added = [e.data for e in self.wf.log if e.type == "person_added"
                 and e.seq > self.wf.ch14["start_events"]]
        groups = [p for p in added if p["person_id"] != ch14.PROCUREMENT_ANALYST]
        self.assertEqual(sorted(p["person_id"] for p in groups),
                         ["finance_team", "procurement_team", "proposals_team", "retail_team"])
        self.assertTrue(all(p["role"] == "Team" and p["name"].startswith("Kellbrook ")
                            and p["name"].endswith(" team") for p in groups))
        role = [p for p in added if p["person_id"] == ch14.PROCUREMENT_ANALYST]
        self.assertEqual([(p["name"], "unnamed role" in p["role"]) for p in role],
                         [("The procurement team's senior analyst", True)])   # C14-06

    def test_ch14_05_retirement_rule_in_force_from_week49(self):
        rule = [d for d in self.wf.decisions.values() if d.kind == safeguard.RETIREMENT_RULE]
        self.assertEqual(len(rule), 1)
        self.assertEqual(portfolio.week_of(rule[0].decided_at), 49)

    def test_ch14_06_external_sending_stopped_at_once(self):
        stop = [e for e in self.wf.log if e.type == "decision_recorded" and e.data["kind"] ==
                safeguard.RT_ACCESS_REMOVED and ch14.EXTERNAL_SEND in e.data["evidence"][0]]
        check = [e for e in self.wf.log if e.type == "decision_recorded" and e.data["kind"] ==
                 safeguard.RT_PERMISSION]
        self.assertEqual(stop[0].time - check[0].time, 10)
        self.assertFalse(any(r["reached_client"] for r in self.wf.runs
                             if r["agent_id"] == "g01"))

    def test_ch14_07_the_unknown_template_is_recorded_not_read_as_permission(self):
        found = [d for d in self.wf.decisions.values() if d.kind == "retirement_finding"]
        self.assertIn(ch14.TEMPLATE_UNKNOWN, [d.choice for d in found])
        self.assertEqual(ch14.authority_finding(self.wf)["evidence"], "authorization_missing")

    def test_ch14_08_every_duty_has_an_accountable_disposition(self):
        rid = self.wf.ch14["rid"]
        got = {x["duty"]: safeguard.line(safeguard.disposition(self.wf, rid, x["duty"]),
                                         "Disposition") for x in safeguard.duties(self.wf, rid)}
        self.assertEqual(got, {"RT001-1": "replacement", "RT001-2": "replacement",
                               "RT001-3": "stop", "RT001-4": "replacement"})

    def test_ch14_09_the_replacement_earns_its_own_record(self):
        self.assertEqual(safeguard.replacement_fit(self.wf, ch14.SCRIBE), [])
        m = self.wf.mandate(ch14.SCRIBE)
        self.assertFalse(set(m.permitted_tasks) & set(portfolio.EXTERNAL_TASKS))
        self.assertEqual(self.wf.agents[ch14.SCRIBE].reviewer, "frances")

    def test_ch14_10_one_team_without_a_test_pack_stays_restricted(self):
        self.assertEqual(self.wf.agents["rt01"].status, "restricted")
        self.assertIn("the team's re-test has not been run",
                      " ".join(safeguard.outstanding(self.wf, "rt01")))

    def test_ch14_11_lift_alone_never_resumed_an_agent(self):
        lift = [d for d in self.wf.decisions.values() if d.kind == safeguard.CENTRAL_LIFT][0]
        later = [e for e in self.wf.log if e.type == "agent_status_changed"
                 and e.time == lift.decided_at]
        self.assertEqual(later, [])

    def test_ch14_12_relay_retired_at_the_end_of_week52_with_nothing_left(self):
        e = [x for x in self.wf.log if x.type == "agent_status_changed" and x.subject == "g01"]
        self.assertEqual((e[-1].data["status"], e[-1].time), ("retired", ch14.RETIRE_AT))
        self.assertEqual(safeguard.retirement_holds(self.wf, "g01"), [])

    def test_ch14_13_every_combination_deterministic_with_distinct_hashes(self):
        hashes = {}
        for o, t in ch14.combinations():
            hashes[(o, t)] = ch14.log_hash(ch14.run_chapter14({"retirement": o, "reminders": t}))
        self.assertEqual(len(set(hashes.values())), 8)
        self.assertEqual(hashes[("staged", "cannot_be_established")], ch14.log_hash(self.wf))
        self.assertTrue(ch14.log_hash(self.wf).startswith(CH14_CANONICAL))

    def test_ch14_14_the_switch_off_and_copy_are_refused_as_retirements(self):
        for o in ("switch_off", "copy"):
            wf = ch14.run_chapter14({"retirement": o})
            self.assertEqual(wf.agents["g01"].status, "suspended")
            refused = [r for r in wf.ch14["refusals"] if r[1] == "g01"]
            self.assertTrue(all("Not a retirement" in r[2] for r in refused))

    def test_ch14_15_exercise_output_is_the_results_file(self):
        with open(os.path.join(ROOT, "results", "exercise_ch14_portfolio_canonical.txt"),
                  encoding="utf-8") as f:
            self.assertEqual(f.read(), "\n".join(ch14_portfolio.report(
                "staged", "cannot_be_established")) + "\n")

    def test_ch14_16_style_of_every_output(self):
        text = "\n".join(ch14_portfolio.report("staged", "cannot_be_established"))
        text += "\n".join(d.choice + " " + d.rationale + " " + " ".join(d.evidence)
                          for d in self.wf.decisions.values() if d.decided_at > ch14.START)
        for bad in ("\u2014", "\u2013", "employee", "licence"):
            self.assertNotIn(bad, text.lower() if bad.isalpha() else text)

    def test_ch14_17_the_treatment_is_ruled_and_the_alternative_stays_runnable(self):
        a = ch14.authority_finding(self.wf)
        self.assertEqual((a["treatment"], a["incident"], a["ruled"]),
                         ("cannot_be_established", None, True))     # MAW-D109: INC002 not opened
        b = ch14.authority_finding(ch14.run_chapter14({"reminders": "not_authorized"}))
        self.assertEqual((b["treatment"], b["incident"]["id"], b["ruled"], b["deficiency"]),
                         ("not_authorized", "INC002", False, None))
        self.assertNotIn("PROVISIONAL", "\n".join(ch14_portfolio.report("staged",
                                                                         "not_authorized")))

    def test_ch14_18_ordinary_weeks_continue_as_chapter13_runs_them(self):
        tests = [d.choice for d in self.wf.decisions.values()
                 if d.choice.startswith("Intervention condition tested on Week")]
        self.assertTrue({f"Intervention condition tested on Week {w}: not met"
                         for w in (49, 50, 51)} <= set(tests))


if __name__ == "__main__":
    unittest.main()
