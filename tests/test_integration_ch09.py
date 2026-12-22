"""Chapter 9 integration tests, CH09-01 to CH09-08 (Blueprint v0.2, section 7).

Every choice combination (review x allocation, eight in all) is run, twice, from the frozen
canonical end of Chapter 8.
"""
import unittest
from pathlib import Path

from maw.core.clock import at
from maw.core.workforce import Workforce
from maw.modules import review
from maw.sim import kellbrook_ch8 as ch8
from maw.sim import kellbrook_ch9 as ch9

ROOT = Path(__file__).resolve().parents[1]
COMBOS = [{"review": r, "allocation": a} for r in ch9.REVIEW_OPTIONS for a in ch9.ALLOCATION_OPTIONS]
FORBIDDEN = ("agent_status_changed", "mandate_issued", "approval_granted", "approvals_revoked",
             "incident_opened", "incident_closed", "incident_status", "incident_restored",
             "intervention_opened", "breach_detected", "change_mitigated")
PREVENTIVE = ("INC001-2", "INC001-3", "INC001-4", "INC001-5")


def tail(wf):
    return list(wf.log)[wf.ch9["start_events"]:]


def reviews(wf, by="Review by person"):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == "weekly_review" and d.choice == by]


def listed(d, item_id):
    return any(x.startswith(item_id + ":") for x in d.evidence)


class Chapter9(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch8 = ch8.run_chapter8()
        cls.runs = {tuple(c.values()): ch9.run_chapter9(c) for c in COMBOS}
        cls.hashes = {k: ch9.log_hash(wf) for k, wf in cls.runs.items()}
        cls.wf = cls.runs[tuple(ch9.CANONICAL_CHOICES.values())]

    def test_ch09_01_inherits_the_frozen_week31_state(self):
        before = self.ch8.log.to_jsonl()
        for k, wf in self.runs.items():
            self.assertTrue(wf.log.to_jsonl().startswith(before), k)
            self.assertEqual(wf.ch9["start_events"], len(self.ch8.log))
        state = Workforce.replay(list(self.wf.log)[:len(self.ch8.log)])
        self.assertEqual({a: (x.status, x.mandate_version) for a, x in state.agents.items()},
                         {"gleaner": ("active", 2), "plumbline": ("active", 1)})
        self.assertEqual(state.incidents["INC001"]["status"], "closed")
        self.assertEqual(ch9.START, at(31, 3, 12, 0))
        self.assertEqual(Workforce.replay(self.wf.log).snapshot(), self.wf.snapshot())

    def test_ch09_02_individual_and_aggregate_capacity_kept_apart(self):
        v = self.wf.ch9["view32"]
        for p, row in v["rows"].items():
            for field in ("planned", "projected", "measured", "measured_window"):
                self.assertIn(field, row, p)
        t = v["team"]["projected"]
        self.assertEqual(t["total"], sum(v["rows"][p]["projected"] for p in review.TEAM))
        self.assertEqual((t["total"], t["planned"]), (686, 735))
        self.assertEqual((v["rows"]["teodor"]["projected"], v["rows"]["teodor"]["planned"]), (325, 255))
        self.assertTrue(t["team_fits_person_does_not"])
        self.assertIn("projected: team fits, person does not (teodor)", v["flags"])

    def test_ch09_03_overdue_mandate_reviews_carried_until_reviewed(self):
        for k, wf in self.runs.items():
            done = {d.subject: d.decided_at for d in wf.decisions.values() if d.kind == "mandate_review"}
            for agent, item in (("plumbline", "MR-plumbline-W14"), ("gleaner", "MR-gleaner-W30")):
                for r in reviews(wf):
                    self.assertEqual(listed(r, item), r.decided_at < done.get(agent, 10 ** 9), (k, item))
            self.assertEqual({a: (x.status, x.mandate_version) for a, x in wf.agents.items()},
                             {"gleaner": ("active", 2), "plumbline": ("active", 1)}, k)
            if k[0] == "by_agent":
                self.assertEqual(done, {}, k)
                ids = [r["id"] for r in review.obligations(wf, 34)]
                self.assertIn("MR-plumbline-W14", ids)
                self.assertIn("MR-gleaner-W30", ids)

    def test_ch09_04_preventive_actions_open_until_completed_with_evidence(self):
        for k, wf in self.runs.items():
            actions = wf.incidents["INC001"]["actions"]
            for item in PREVENTIVE:
                a = actions[int(item.split("-")[1]) - 1]
                for r in reviews(wf):
                    is_open = a["completed_at"] < 0 or r.decided_at < a["completed_at"]
                    self.assertEqual(listed(r, item), is_open, (k, item, r.decision_id))
                if a["completed_at"] >= 0:
                    self.assertTrue(a["completion_evidence"].strip())
                    done = [e for e in tail(wf) if e.type == "incident_action_completed"
                            and e.data["number"] == int(item.split("-")[1])]
                    self.assertEqual(done[0].actor, a["owner"], (k, item))
            self.assertEqual(wf.incidents["INC001"]["status"], "closed", k)
            self.assertEqual(actions[3]["completed_at"], -1, k)      # Edmund's stays open

    def test_ch09_05_no_double_counting_of_shared_human_capacity(self):
        for k, wf in self.runs.items():
            for week in ch9.MEASURED_WEEKS:
                lo, hi = review.window(week)
                logged = sum(e.minutes for e in wf.efforts if e.agent_id and lo <= e.at < hi)
                people = {e.person_id for e in wf.efforts if e.agent_id and lo <= e.at < hi}
                self.assertEqual(sum(review.measured(wf, p, week)["total"] for p in people), logged)
                v = review.workforce_view(wf, week)
                self.assertEqual(v["team"]["measured"]["total"],
                                 sum(v["rows"][p]["measured"] for p in review.TEAM))
            moves = [d for d in wf.decisions.values() if d.kind in
                     ("capacity_allocation", "protected_time", "request_answer")]
            named = {e.split()[0] for d in moves for e in d.evidence if " +" in e or " -" in e}
            for p in ("hana", "teodor", "platform", "frances"):
                for week in (32, 33, 35):
                    base = review.PROJECTION_BASE.get(p)
                    if p not in named:      # nobody else's spare time reaches this line
                        self.assertEqual(review.projected(wf, p, week), base, (k, p, week))
            for d in wf.decisions.values():
                if d.kind == "capacity_allocation":
                    self.assertEqual(d.decided_by, "frances")
            to_hana = [d for d in moves if "hana" in {e.split()[0] for e in d.evidence if " +" in e}]
            self.assertEqual(all(d.kind == "capacity_allocation" for d in to_hana), True, k)
            if not to_hana:
                self.assertEqual({review.projected(wf, "hana", w) for w in (32, 33, 35)}, {361}, k)

    def test_ch09_06_decisions_recorded_and_outcomes_reproducible(self):
        for k, wf in self.runs.items():
            for d in list(wf.decisions.values())[len(self.ch8.decisions):]:
                self.assertIn(d.decided_by, wf.people, (k, d.decision_id))
                self.assertTrue(d.rationale.strip() and d.evidence, (k, d.decision_id))
                if d.kind in review.OWNED_KINDS:
                    self.assertIsNotNone(review.owner_and_due(d)[0], (k, d.decision_id))
            for r in ch9.review_decisions(wf, 34):
                self.assertLessEqual(len(r["decisions"]), review.MAX_DECISIONS)
                self.assertTrue(all(isinstance(x["owner"], str) for x in r["decisions"]))
        for c in COMBOS:
            self.assertEqual(ch9.log_hash(ch9.run_chapter9(c)), self.hashes[tuple(c.values())], c)
        self.assertEqual(len(set(self.hashes.values())), len(COMBOS))

    def test_ch09_07_authority_boundaries(self):
        for k, wf in self.runs.items():
            types = {e.type for e in tail(wf)}
            self.assertFalse(types & set(FORBIDDEN), (k, types & set(FORBIDDEN)))
            self.assertEqual(len(wf.approvals), len(self.ch8.approvals), k)
            self.assertEqual(wf.mandates.keys(), self.ch8.mandates.keys(), k)
            self.assertEqual(len(wf.incidents), 1, k)
            self.assertEqual(len(wf.breaches), len(self.ch8.breaches), k)
        wf = ch8.run_chapter8()
        wf.clock.set(at(33, 2, 14, 0))
        with self.assertRaises(PermissionError):
            review.review_mandate(wf, "gleaner", "amend", "frances", "Wider", ["x"], 39,
                                  {"permitted_tasks": {"research", "analyze", "draft_brief",
                                                       "final_recommendation", "send_client_email"}})
        self.assertEqual(wf.agents["gleaner"].mandate_version, 2)

    def test_ch09_08_figures_and_listings_match_the_lab(self):
        saved = (ROOT / "results" / "exercise_ch09_review_canonical.txt").read_text(encoding="utf-8")
        self.assertIn("Hana and Teodor, projected: 686 of 735", saved)
        self.assertIn("teodor        255    415   325   220    580   490 (490 / 490)", saved)
        src = (ROOT / "maw" / "modules" / "review.py").read_text(encoding="utf-8").splitlines()
        for tag in ("9.1", "9.2"):
            start = src.index(f"# LISTING {tag} START")
            end = src.index(f"# LISTING {tag} END")
            body = src[start + 1:end]
            self.assertTrue(0 < len(body) <= 30, tag)
            self.assertTrue(all(len(line) <= 88 for line in body), tag)
        # Manuscript checks: tests/test_listings_ch09.py, tests/test_docx_listings_ch09.py
        # and tests/test_ch09_prose_figures.py.


if __name__ == "__main__":
    unittest.main()
