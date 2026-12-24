"""Chapter 15 integration: the record from Week 53 to the end of Week 65, end to end.

Blueprint 8.7 acceptance checks and the author's refinements C15-01 to C15-05 (MAW-D118).
"""
import os
import unittest

from maw.core import safeguard
from maw.core.clock import at
from maw.modules import mandate, portfolio, registry, review, simulation
from maw.sim import kellbrook_ch15 as ch15
from exercises import ch15_first_90_days

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW_FILES = ("maw/modules/simulation.py", "maw/sim/kellbrook_ch15.py",
             "exercises/ch15_first_90_days.py")


class Chapter15(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch15.cached_run()
        cls.base = ch15.base_record()

    def kind(self, k, since=None):
        since = ch15.START if since is None else since
        return [d for d in sorted(self.wf.decisions.values(), key=lambda d: d.decision_id)
                if d.kind == k and d.decided_at >= since]

    def test_ch15_01_only_appends_to_chapter14(self):
        self.assertTrue(self.wf.log.to_jsonl().startswith(self.base.log.to_jsonl()))
        self.assertEqual(len(self.base.log), 6879)

    def test_ch15_02_every_duty_left_by_tuesday_capacity_first(self):
        tuesday = at(53, 3)
        duties = simulation._kind(self.wf, simulation.ROLE_DUTY, "hana")
        self.assertTrue(duties and all(d.decided_at < tuesday for d in duties))
        cap = [d for d in self.kind(portfolio.REVIEWER_CAPACITY)
               if d.subject == ch15.CONSULTANT][0]
        ok = [d for d in self.kind("capacity_confirmation") if d.subject == ch15.CONSULTANT][0]
        for t in self.kind(portfolio.TRANSFER):
            self.assertLess(cap.decision_id, t.decision_id)
            self.assertLess(ok.decision_id, t.decision_id)
            self.assertTrue(any(x.startswith("Verified") and x.endswith("each within 540")
                                for x in t.evidence))
        self.assertEqual(simulation.residual_duties(self.wf, "hana", ch15.TEAM, 53), [])
        self.assertEqual(self.wf.handoffs["H-R1-R"].receiver, ch15.CONSULTANT)
        self.assertEqual(portfolio._planned(self.wf, ch15.HOME, "hana", 53), 0)

    def test_ch15_02a_the_queue_goes_across_in_daylight(self):
        d = [d for d in self.kind("queue_ownership") if d.subject == "plumbline"][-1]
        self.assertEqual(d.decided_at, at(53, 2, 11, 30))
        self.assertEqual(simulation.out_of_hours(self.wf, "hana", 53), 0)

    def test_ch15_03_hana_never_shown_with_480_in_her_new_role(self):
        for w in range(53, 66):
            self.assertEqual(portfolio.capacity_of(self.wf, "hana", w)[0], 120, w)
            self.assertEqual(portfolio.reviewer_load(self.wf, "hana", w)["capacity"], 120, w)
            self.assertEqual(review.workforce_view(self.wf, w)["rows"]["hana"]["planned"], 120)
        paths = ch15.capacity_paths(self.wf, weeks=(53, 54, 59, 64))
        for w in (54, 59, 64):
            self.assertNotIn(480, [v for v in paths[w].values() if isinstance(v, int)], w)
        for d in self.kind("team_review"):
            line = [x for x in d.evidence if x.startswith("Load: hana")][0]
            self.assertTrue(line.endswith("of 120; outside working hours 0"), line)

    def test_ch15_03a_every_alternative_reads_her_new_role(self):
        for choices in ({"review_design": "hana_reviews"}, {"handover": "keep_queue"},
                        {"evening_queue": "hana_takes_queue"}):
            wf = ch15.cached_run(choices=choices)
            for w in (54, 58, 62):
                load = portfolio.reviewer_load(wf, "hana", w)
                self.assertEqual(load["capacity"], 120, choices)
        load = portfolio.reviewer_load(ch15.cached_run(choices={"review_design":
                                                                "hana_reviews"}), "hana", 58)
        self.assertEqual(load["combined"]["planned"], 400)
        self.assertTrue(load["flags"])

    def test_ch15_04_the_notes_agents_hold_refuses_an_early_resume(self):
        b = simulation.as_of(self.wf, at(53, 2, 14, 0))
        with self.assertRaises(ValueError) as e:
            mandate.change_status(b, ch15.NOTES, "active", "hana", "Lifted centrally",
                                  ["CR001 lifted"])
        self.assertIn("the team's re-test has not been run", str(e.exception))
        with self.assertRaises(PermissionError):
            simulation.activate(b, ch15.NOTES, "hana", "Go")

    def test_ch15_05_no_agent_runs_before_its_activation(self):
        for aid in ch15.AGENTS:
            act = simulation._kind(self.wf, simulation.ACTIVATION, aid)[0]
            first = min(r.submitted_at for r in self.wf.requests.values() if r.agent_id == aid)
            self.assertGreater(first, act.decided_at, aid)
        rows = {r["agent_id"]: r for r in portfolio.portfolio_view(self.wf)}
        for aid in ch15.AGENTS:
            self.assertEqual((rows[aid]["missing"], rows[aid]["owner"]), ([], "hana"), aid)

    def test_ch15_06_out_of_hours_from_the_records_timestamps(self):
        e = ch15.evening_figures(self.wf)
        self.assertEqual((e["out_of_hours"], e["from"]), (60, "Week 59, Thursday 21:10"))

    def test_ch15_07_a_stop_is_a_retirement_and_safeguards_hold(self):
        late = ch15.cached_run("late_files", day90=ch15.SUPPORTED_DAY90["late_files"])
        for aid in ch15.AGENTS:
            self.assertEqual(late.agents[aid].status, "retired")
            self.assertEqual(safeguard.retirement_holds(late, aid), [])
            self.assertTrue(safeguard.duties(late, safeguard.open_retirement_id(late, aid)))
        b = simulation.branch(self.wf)
        with self.assertRaises(PermissionError):
            registry.retire(b, ch15.PACK, "hana", "Switch it off")
        mandate.change_status(b, ch15.PACK, "suspended", "hana", "Emergency stop")
        self.assertEqual(b.agents[ch15.PACK].status, "suspended")

    def test_ch15_07a_retire_now_goes_through_the_procedure(self):
        wf = ch15.cached_run(choices={"restricted_agent": "retire_now"})
        self.assertEqual(wf.agents[ch15.NOTES].status, "retired")
        self.assertEqual(safeguard.retirement_holds(wf, ch15.NOTES), [])

    def test_ch15_08_frances_items_outside_the_simulation(self):
        items = {x["id"]: x["status"] for x in ch15.frances_items(self.wf)}
        for k in ("D089", "D131", "DP-teodor-W56", "MR-scribe-W56", "MR-gleaner-W65",
                  "MR-plumbline-W65"):
            self.assertEqual(items[k], "Harrowmere team, outside this simulation", k)
        late = [d for d in self.wf.decisions.values() if d.decided_by == "frances"
                and d.decided_at >= at(53, 3)]
        self.assertEqual(late, [])
        self.assertFalse([r for r in self.wf.requests.values() if r.agent_id in
                          ("gleaner", "plumbline", "scribe") and r.submitted_at >= ch15.START])

    def test_ch15_09_no_new_named_people(self):
        added = [e.data for e in self.wf.log if e.type == "person_added"
                 and e.seq > len(self.base.log)]
        self.assertEqual(sorted(p["person_id"] for p in added), sorted(ch15.ROLES))
        self.assertTrue(all("unnamed role" in p["role"] for p in added))

    def test_ch15_10_activation_refused_when_a_step_is_missing(self):
        for choices, step in (({"owners": "team_as_owner"}, "a group is not a named person"),
                              ({"baseline": "skip"}, "a manual baseline"),
                              ({"objectives": "single_target"}, "single target")):
            wf = ch15.cached_run(choices=choices)
            self.assertFalse(simulation._kind(wf, simulation.ACTIVATION), choices)
            self.assertTrue(any(step in why for _, _, why in wf.ch15["refusals"]), choices)
            self.assertFalse([r for r in wf.requests.values() if r.agent_id in ch15.AGENTS])

    def test_ch15_11_no_predetermined_retirement(self):
        self.assertIsNone(simulation.day90(self.wf))
        self.assertFalse([d for d in self.kind(safeguard.RT_OPENED)])
        teams = {w: ch15.day90_reading(ch15.cached_run(w))["team"] for w in ch15.WORLDS}
        self.assertEqual([w for w, t in teams.items() if "stop" in t], ["late_files"])
        self.assertEqual([w for w, t in teams.items() if "scale" in t], ["as_told"])
        self.assertEqual([w for w, t in teams.items() if "adjust" in t],
                         ["as_told", "busy_february"])

    def test_ch15_12_the_leadership_decision_support(self):
        ld = ch15.leadership_decision()
        self.assertEqual(ld["supported"], ["stop"])
        self.assertTrue(ld["criteria_unchanged"] and ld["supported_unchanged"])
        self.assertTrue(ld["unbounded_extension"].startswith("refused"))

    def test_ch15_13_the_evening_queue_is_redesigned_not_praised(self):
        fix = self.kind(simulation.CORRECTION)
        self.assertEqual(len(fix), 1)
        self.assertIn("A fixed afternoon slot", fix[0].choice)
        told = self.kind("turnaround_notice")
        self.assertEqual((told[0].decided_by, told[0].evidence), (ch15.PARTNER,
                                                                  (f"To: {ch15.HEAD}",)))
        self.assertFalse([d for d in self.wf.decisions.values() if "Thanked" in d.choice])

    def test_ch15_14_the_incident_card_is_complete(self):
        inc = self.wf.incidents[self.wf.ch15["incident"]]
        self.assertEqual((inc["kind"], inc["status"], inc["reached_client"]),
                         ("performance_failure", "closed", True))
        self.assertEqual(inc["notices"][0]["owner"], ch15.PARTNER)

    def test_ch15_15_the_change_is_held_until_re_tested(self):
        c = self.wf.changes[self.wf.ch15["change"]]
        self.assertEqual(c["status"], "released")
        self.assertTrue(c["retests"][-1]["passed"])
        seq = {e.type: e.seq for e in self.wf.log if e.subject == self.wf.ch15["change"]}
        self.assertLess(seq["change_retested"], seq["change_released"])

    def test_ch15_16_the_disagreement_goes_to_its_owner(self):
        routed = [d for d in self.kind("point_routed")]
        self.assertEqual(routed[0].evidence, (f"Owner: {ch15.HEAD}",))

    def test_ch15_17_authority_declined_and_widening_refused(self):
        d = [d for d in self.kind("authority_decision")][0]
        self.assertIn("Choice: keep", d.evidence)
        wf = ch15.cached_run(choices={"authority": "widen"})
        self.assertTrue(any("authority rule is in force" in why
                            for _, _, why in wf.ch15["refusals"]))
        self.assertNotIn("send_store_answer", wf.mandate(ch15.QUESTIONS).permitted_tasks)

    def test_ch15_18_the_exercise_prints_the_results_file(self):
        path = os.path.join(ROOT, "results", "exercise_ch15_first_90_days_canonical.txt")
        with open(path, encoding="utf-8") as f:
            printed = f.read().split("\n")
        self.assertTrue(printed[1].startswith("The canonical day-90 decision is settled"))
        self.assertNotIn("PROVISIONAL", "\n".join(printed))
        self.assertEqual(printed[3:-1], ch15_first_90_days.report())

    def test_ch15_19_style_of_the_new_files(self):
        for rel in NEW_FILES:
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                text = f.read()
            for bad in ("\u2014", "\u2013", "employee", "behaviour", "organis", "colour"):
                self.assertNotIn(bad, text, (rel, bad))


if __name__ == "__main__":
    unittest.main()
