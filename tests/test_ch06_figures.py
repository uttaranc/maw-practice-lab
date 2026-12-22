"""Every figure printed in Chapter 6 comes from the simulation (canonical storyline)."""
import unittest
from pathlib import Path

from maw.core.clock import at
from maw.core.workforce import Workforce
from maw.modules import scorecard
from maw.sim import kellbrook, kellbrook_ch5, kellbrook_ch6 as ch6

ROOT = Path(__file__).resolve().parents[1]


def chapter():
    return (ROOT / "manuscript" / "ch06.md").read_text(encoding="utf-8")


class Chapter6Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch6.run_chapter6()
        cls.f = ch6.review_figures(cls.wf)
        cls.g, cls.p = cls.f["gleaner"]["card"], cls.f["plumbline"]["card"]
        cls.text = chapter()

    def test_gleaner_scorecard(self):
        g = self.g
        self.assertEqual(g["agent"], {"units": 90, "completed": 90, "accepted_first_review": 87, "on_time": 90,
                                      "exceptions": 0, "errors_found_later": 2})
        e = g["effort"]
        self.assertEqual((e["hana"]["checking"], e["teodor"]["checking"]), (1350, 315))
        self.assertEqual(sum(r["checking"] for r in e.values()), 1665)
        self.assertEqual((e["hana"]["correction"], e["hana"]["coordination"], e["platform"]["administration"]),
                         (450, 60, 180))
        self.assertEqual(e["hana"]["out_of_hours"], 540)
        self.assertEqual(round(self.f["gleaner"]["share"]["hana"] * 100), 81)
        t = g["team"]
        self.assertEqual((t["delivered"], t["no_later_errors"], t["correct_after_remediation"]), (90, 88, 90))
        self.assertEqual([(r["when"], r["by"], r["found_by"], r["minutes"]) for r in t["remediation"]],
                         [(at(23, 4, 18, 0), "hana", "edmund", 45), (at(25, 2, 18, 0), "hana", "edmund", 45)])
        self.assertEqual(int(t["cycle_minutes"]), 1680)          # 28 hours
        cap = g["capacity"]["people"]
        self.assertEqual({p: (r["planned"], r["this_agent"], r["all_agents"], r["fits"]) for p, r in cap.items()},
                         {"hana": (1440, 1860, 2108, False), "teodor": (765, 315, 505, True),
                          "platform": (1440, 180, 270, True)})
        self.assertEqual((g["basis"]["interventions_open_at_end"], g["basis"]["interventions_open_now"]), (0, 0))
        self.assertEqual([o["value"] for o in g["outcomes"]], [3, 2])
        self.assertEqual((g["basis"]["mandate_version"], g["basis"]["sheet_version"]), (1, 0))
        late = [x for x in self.wf.efforts if x.note.startswith("late correction") and x.at >= ch6.START]
        self.assertEqual([x.minutes for x in late], [45, 45])

    def test_plumbline_scorecard(self):
        p = self.p
        self.assertEqual(p["agent"], {"units": 3, "completed": 3, "accepted_first_review": 3, "on_time": 3,
                                      "exceptions": 23, "errors_found_later": 0})
        e = p["effort"]
        self.assertEqual(sum(r["checking"] for r in e.values()), 198)
        self.assertEqual(sum(r["coordination"] for r in e.values()), 240)
        self.assertEqual(e["platform"]["administration"], 90)
        self.assertEqual(sum(r["out_of_hours"] for r in e.values()), 0)
        self.assertEqual(self.f["plumbline"]["share"]["hana"], 1)
        weekly = (sum(r["checking"] + r["coordination"] for k, r in e.items() if k != "platform")) / 3
        self.assertEqual(round(weekly / 30) / 2, 2.5)                          # about 2.5 hours a week
        t = p["team"]
        self.assertEqual(int(t["exception_resolution_minutes"]), 60)
        self.assertEqual(round(int(t["exception_resolution_before_minutes"]) / 60), 62)
        self.assertEqual((t["cycle_by_week"], t["cycle_minutes"]), (["3905"] * 3, "3905"))   # Fri 13:00 to Mon 6:05
        self.assertEqual((t["no_later_errors"], t["correct_after_remediation"], t["remediation"]), (3, 3, []))
        self.assertEqual([o["status"] for o in p["outcomes"]], ["measured", "not yet measured"])
        self.assertEqual((p["outcomes"][0]["value"], p["outcomes"][1]["owner"], p["outcomes"][1]["expected_week"]),
                         (9, "edmund", 28))
        cap = p["capacity"]["people"]
        self.assertEqual({k: (r["this_agent"], r["fits"]) for k, r in cap.items()},
                         {"hana": (248, False), "teodor": (190, True), "platform": (90, True)})
        b = p["basis"]
        self.assertEqual((len(b["segments"]), b["interventions_open_at_end"], b["interventions_open_now"]), (1, 0, 0))
        self.assertEqual((b["mandate_version"], b["sheet_version"], b["sheet_periods"], b["sheet_all_met"],
                          b["provisional"], b["blocked_attempts"]), (1, 1, [23, 24, 25], True, 0, 2))
        self.assertEqual([w["ready"] for w in self.f["plumbline_weeks"]], ["Mon 06:05"] * 3)
        self.assertEqual([w["stops"] for w in self.f["plumbline_weeks"]], [7, 9, 7])

    def test_causes(self):
        causes = self.f["plumbline"]["causes"]
        self.assertEqual(causes, {"Carrier procurement": 11, "Data and systems": 7, "Depot network": 2,
                                  "Depot network and Warehouse operations": 2, "Warehouse operations": 1})
        missing = [i for i in self.wf.items.values() if i.agent_id == "plumbline" and i.reason == "missing_evidence"
                   and ch6.START <= i.opened_at < ch6.REVIEW_AT]
        two = [i for i in missing if self.wf.attributions[i.item_id]["source"] in ("Carrier procurement", "Data and systems")]
        self.assertEqual((len(two), len(missing)), (16, 19))
        for row in ("| Carrier procurement | 11 |", "| Data and systems | 7 |", "| Warehouse operations | 1 |"):
            self.assertIn(row, self.text)

    def test_june_weeks_and_week26(self):
        for w in self.f["gleaner_weeks"]:
            self.assertEqual((w["briefs"], w["checking_by_person"], round(w["cycle_minutes"] / 60, 1),
                              w["checking_out_of_hours_by_person"]), (30, {"hana": 450, "teodor": 105}, 28.0, {"hana": 150}))
        o = ch6.outcome()
        self.assertEqual((o["briefs"], o["cycle_hours"], o["checking_by_person"], o["hana_out_of_hours"]),
                         (30, 15.3, {"hana": 270, "teodor": 315}, 0))
        self.assertEqual((o["stops"], o["ready"], o["sample_supported"], o["provisional"], o["summary_effort"]),
                         (3, "Mon 06:05", 20, False, {"hana": 91, "teodor": 10}))
        self.assertEqual(o["approval"], "used")
        for row in ("| Briefs delivered | 30 | 30 |", "| Average time, request to accepted brief | 28.0 hours | 15.3 hours |",
                    "| Checking: Hana / Teodor | 450 / 105 min | 270 / 315 min |",
                    "| Hana's checking outside working hours | 150 min | 0 min |"):
            self.assertIn(row, self.text)

    def test_first_table_rows(self):
        for row in ("| Agent: completed | 90 | 3 |", "| Agent: accepted on first review | 87 | 3 |",
                    "| Agent: stopped for a person | 0 | 23 |", "| Agent: errors found after acceptance | 2 | 0 |",
                    "| Effort: checking | 1,665 min | 198 min |", "| Effort: correction | 450 min | 0 min |",
                    "| Effort: coordination | 60 min | 240 min |", "| Effort: administration | 180 min | 90 min |",
                    "| Effort: largest share of the checking | Hana, 81 percent | Hana, 100 percent |",
                    "| Effort: outside working hours | 540 min | 0 min |", "| Team: delivered | 90 briefs | 3 summaries |",
                    "| Team: no errors discovered later | 88 | 3 |"):
            self.assertIn(row, self.text)

    def test_prose_numbers(self):
        r4 = kellbrook.first_month_review(kellbrook.run_chapter4())
        self.assertEqual((r4["verification_by_person"]["hana"] // 60, r4["verification_minutes"] // 60), (29, 36))
        for phrase in ("87 accepted on first review", "1,665 minutes of checking", "Hana had done 1,350",
                       "29 of the 36 hours", "540 had fallen outside working hours", "The other 90 were two evenings",
                       "Sixteen of the 19", "stopped 23 times", "against 62 hours", "ready at 6:05",
                       "in a little over 15 hours instead of 28", "stopped 3 times instead of 7 to 9",
                       "10 minutes instead of an hour", "22.5 or 40 hours", "brings the stops down to 4",
                       "Hana's 150 minutes a week before nine", "four hours of reconciliation",
                       "Hana's 90-minute review", "about an hour and three quarters a week to over five hours"):
            self.assertIn(phrase, self.text)

    def test_decisions_recorded_with_evidence(self):
        g, p = self.f["gleaner"]["decisions"], self.f["plumbline"]["decisions"]
        self.assertEqual([(d.kind, d.choice) for d in g], [("agent_review", "adjust")])
        self.assertIn("Week 28", g[0].conditions)
        self.assertEqual([d.kind for d in p], ["agent_review", "upstream_request"])
        self.assertEqual(p[1].decided_by, "edmund")
        self.assertEqual(g[0].evidence[0], "Scorecard: gleaner, Q2")
        self.assertEqual({a: x.status for a, x in self.wf.agents.items()}, {"gleaner": "active", "plumbline": "active"})

    def test_carry_forward_from_chapters_4_and_5(self):
        ch5 = kellbrook_ch5.run_chapter5()
        self.assertEqual([e.to_json() for e in self.wf.log][:len(ch5.log)], [e.to_json() for e in ch5.log])
        sheet = self.wf.objectives_sheet("plumbline")
        self.assertEqual((sheet.version, sheet.review_week), (1, ch6.REVIEW_WEEK))
        self.assertEqual(self.wf.mandate("gleaner").version, 1)
        self.assertNotIn("send_brief_to_client", self.wf.mandate("gleaner").permitted_tasks)
        self.assertEqual(self.wf.routing["plumbline"]["missing_evidence"], "teodor")

    def test_determinism_and_replay(self):
        again = ch6.run_chapter6()
        self.assertEqual(again.log.to_jsonl(), self.wf.log.to_jsonl())
        self.assertEqual(Workforce.replay(list(self.wf.log)).snapshot(), self.wf.snapshot())
        self.assertEqual(self.wf.storyline, "canonical")

    def test_laboratory_tables_and_assumptions(self):
        outcomes = {"gleaner": {c: ch6.outcome({"gleaner": c}) for c in ch6.GLEANER_OPTIONS},
                    "plumbline": {c: ch6.outcome({"plumbline": c}) for c in ch6.PLUMBLINE_OPTIONS}}
        rows = (ch6.assumption_rows() + ch6.gleaner_rows(outcomes["gleaner"])
                + ch6.plumbline_rows(outcomes["plumbline"]))
        for row in rows:
            self.assertIn(ch6.markdown_row(row), self.text)
        self.assertEqual(outcomes["gleaner"]["restrict"]["approval"], "revoked")
        self.assertEqual(outcomes["gleaner"]["retire"]["status"]["gleaner"], "retired")
        self.assertEqual(outcomes["plumbline"]["adjust"]["unsupported_found"], 4)
        self.assertTrue(ch6.assumptions({"plumbline": "keep"})["upstream_request"])
        self.assertFalse(ch6.assumptions({"plumbline": "adjust"})["upstream_request"])
        self.assertEqual(ch6.HAND_MINUTES, 240)
        self.assertEqual(ch6.assumptions({"gleaner": "retire"})["writing_minutes_per_brief"],
                         kellbrook.BASELINE_MINUTES_PER_BRIEF)
        with self.assertRaises(ValueError):
            ch6.run_chapter6({"gleaner": "promote"})
        with self.assertRaises(ValueError):
            ch6.run_chapter6({"other": "keep"})

    def test_figure_placeholder_and_no_dashes(self):
        self.assertIn("[Figure 6.1: Apparent versus team performance. To be drawn after the prose is locked.]", self.text)
        self.assertNotIn("\u2014", self.text)
        self.assertNotIn("\u2013", self.text)
        self.assertFalse([n for n in dir(scorecard) if "composite" in n.lower()])


if __name__ == "__main__":
    unittest.main()


class EffortColumnsDoNotOverlap(unittest.TestCase):
    """Acceptance fix: writing, checking and correction are separate, so the alternatives add up."""

    def week26(self, gleaner):
        wf = ch6.run_chapter6({"gleaner": gleaner})
        lo, hi = ch6.at(26, 1), ch6.at(27, 1)
        out = {}
        for e in wf.efforts:
            if lo <= e.at < hi and e.category in ("manual", "verification", "rework") and (
                    e.agent_id == "gleaner" or e.person_id == "analysts" or e.agent_id == ""):
                out[(e.person_id, e.category)] = out.get((e.person_id, e.category), 0) + e.minutes
        return out

    def test_rework_logged_apart_from_checking(self):
        self.assertEqual(self.week26("keep").get(("hana", "rework")), 120)
        self.assertEqual(self.week26("adjust").get(("teodor", "rework")), 120)

    def test_restrict_and_retire_assume_no_returns(self):
        for g, writing in (("restrict", 1350), ("retire", 2400)):
            minutes = self.week26(g)
            self.assertEqual(minutes.get(("analysts", "manual")), writing, g)
            self.assertFalse([k for k in minutes if k[1] == "rework"], g)
            self.assertFalse([k for k in minutes if k[0] == "analysts" and k[1] != "manual"], g)
