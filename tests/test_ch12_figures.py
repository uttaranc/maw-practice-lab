"""Chapter 12 figures: every laboratory figure the prose will print, pinned to the canonical
run (widen with conditions, on evidence for the new responsibility) and its alternatives.
"""
import unittest

from maw.core.clock import describe
from maw.modules import authority
from maw.sim import kellbrook_ch12 as ch12


class Chapter12Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = ch12.outcome()
        cls.widen = ch12.outcome({"decision": "widen", "evidence": "new_responsibility"})
        cls.refused = ch12.outcome({"decision": "widen_with_conditions",
                                    "evidence": "current_record"})
        cls.narrow = ch12.outcome({"decision": "narrow", "evidence": "current_record"})

    def test_canonical_record(self):
        # v0.2: the read after posting is a recorded decision each Monday of the trial (two
        # events); every other event is unchanged (v0.1: debef55f39a5..., 5,142 events).
        # v1.0.1 (MAW-D98): five records added at their scheduled dates (Teodor's plan, two
        # objectives reviews, his plan's review, the flagging request), ten agenda lines that
        # keep an item's first due week and deferrals, and the AR001 wording (m13); every
        # other event unchanged with ids normalized (v1.0: 042a2d1f8ec9..., 5,144 events).
        self.assertEqual(self.o["log_hash"], "7f625c24f1cff2c479d271c287ca0ae4f5829cf6899d67"
                                             "8155ff2f2d13f37516")
        self.assertEqual((self.o["start_events"], self.o["events"]), (3536, 5149))

    def test_measured_weeks_39_to_41_beside_chapter11_estimates(self):
        rows = self.o["capacity"]["rows"]
        self.assertEqual([rows["teodor"][w] for w in (37, 38, 39, 40, 41)],
                         [340, 340, 301, 280, 310])
        self.assertEqual([rows["hana"][w] for w in (39, 40, 41)], [471, 471, 471])
        self.assertEqual([rows["analysts"][w] for w in (39, 40, 41)], [84, 105, 105])
        self.assertEqual([self.o["capacity"]["team"][w] for w in (39, 40, 41)],
                         [772, 751, 781])
        self.assertEqual([self.o["capacity"]["with_analyst"][w] for w in (39, 40, 41)],
                         [856, 856, 886])
        self.assertEqual(self.o["capacity"]["available39"], 840)
        est = self.o["capacity"]["estimate_ch11"]
        self.assertEqual((est["teodor"], est["hana"], est["team"]), (280, 471, 751))
        i = self.o["capacity"]["intervention"]
        self.assertEqual((i["over_estimate"], i["evenings"]), ({39: 301, 41: 310}, 0))
        c = self.o["capacity"]["causes"]
        self.assertIn("21 min", c[39][0])
        self.assertIn("rewritten after feedback (30 min)", c[41][0])
        dev = self.o["capacity"]["development_not_agent_work"]
        self.assertEqual((dev["teodor"][40], dev["frances"][40]), (30, 60))

    def test_measured_weeks_42_to_45(self):
        rows = self.o["capacity"]["rows"]
        self.assertEqual([rows["hana"][w] for w in (42, 43, 44, 45)], [471, 486, 476, 479])
        self.assertEqual([rows["teodor"][w] for w in (42, 43, 44, 45)], [280] * 4)
        self.assertEqual([rows["frances"][w] for w in (42, 43, 44, 45)], [60, 15, 15, 0])
        self.assertEqual([rows["platform"][w] for w in (42, 43, 44, 45)], [90, 110, 120, 90])
        self.assertEqual(rows["edmund"][44], 15)

    def test_week42_capacity_decision(self):
        wf = ch12.run_chapter12()
        d = wf.decisions[self.o["capacity_decision"]]
        self.assertEqual(d.decision_id, "D090")          # v1.0: D087
        self.assertEqual(describe(d.decided_at), "Week 42, Monday 11:30")
        self.assertTrue(d.choice.startswith("The temporary allocation of Week 39 continues"))
        self.assertIn("Defers D035-F to Week 46", d.evidence)
        self.assertEqual(describe(authority.state(wf, ch12.RID)["opened_at"]),
                         "Week 42, Monday 14:00")

    def test_evidence_table(self):
        ev = {e["id"]: e for e in self.o["evidence"]}
        self.assertEqual(list(ev), ["E1", "E2", "E3", "E4", "E5", "S42", "E6", "S43"])
        self.assertEqual({k: e["counts"] for k, e in ev.items()},
                         {"E1": False, "E2": False, "E3": True, "E4": True, "E5": True,
                          "S42": True, "E6": True, "S43": True})
        self.assertEqual({k: e["category"] for k, e in ev.items() if k in ("E1", "E2", "E4")},
                         {"E1": "execution_telemetry", "E2": "agent_self_assessment",
                          "E4": "execution_telemetry"})
        self.assertIn("11 summaries published, 33 stops cleared, 0 unsupported", ev["E1"]["claim"])
        self.assertIn("98 percent", ev["E2"]["claim"])
        self.assertIn("(11 weeks): 22 of 32 statuses read each week, 0 found", ev["E3"]["claim"])
        self.assertIn("fired 0 times in operation", ev["E4"]["claim"])
        self.assertIn("(5 by now); 0 announced a change", ev["E5"]["claim"])
        self.assertIn("in 35 minutes (platform 20, Hana 15)", ev["E6"]["claim"])
        self.assertIn("found 1 unsupported: W43-13 (Warehouse operations)", ev["S43"]["claim"])
        self.assertEqual([r["kind"] for r in self.o["reasons"]],
                         ["request", "time_pressure", "capacity_relief"])
        self.assertIn("66 minutes a week", self.o["reasons"][2]["text"])

    def test_trial(self):
        t = self.o["trial"]
        self.assertEqual({w: (r["would_post"], r["read_first"], r["never_read"], r["caught"])
                          for w, r in t["shadow"].items()},
                         {42: (32, 22, 10, []), 43: (32, 22, 10, ["W43-13"])})
        self.assertTrue(t["bar_met"])
        d = t["decision"]
        self.assertEqual((d["id"], describe(d["at"])), ("D114", "Week 44, Tuesday 14:00"))  # v1.0: D110
        self.assertEqual((d["workstreams"], d["trial_end_week"], d["review_week"],
                          d["max_detection_delay"]),
                         (["Customer service and returns"], 48, 48, 325))
        self.assertEqual(d["excluded"], ["steering-pack milestone", "contracted commitment"])
        self.assertEqual([(x["posted_at"], x["statuses"], x["max_detection_delay"])
                          for x in t["postings"]],
                         [("Week 45, Monday 06:05", 5, 304), ("Week 46, Monday 06:05", 5, 304)])
        self.assertEqual(t["caught_before_client"], [(43, "W43-13"), (44, "W44-13")])
        self.assertEqual((t["reached_client_wrong"], t["stops"], t["exposure"]), ([], [], {}))
        self.assertEqual([(r["cases"], r["passed"]) for r in t["retests"]], [(14, 14)])

    def test_alternatives(self):
        t = self.widen["trial"]
        self.assertEqual(sum(x["statuses"] for x in t["postings"]), 32)
        self.assertEqual(t["reached_client_wrong"], ["W44-13"])
        self.assertEqual(t["exposure"]["W44-13"]["minutes"], 3455)        # 57h 35m
        self.assertEqual(t["exposure"]["W44-13"]["withdrawn"], "Week 45, Wednesday 15:40")
        self.assertEqual([self.widen["capacity"]["rows"]["hana"][w] for w in (43, 44, 45)],
                         [486, 476, 510])
        self.assertIn("shadow-trial results", self.refused["refused"])
        cf = self.refused["counterfactual"]
        self.assertEqual((cf["posted_unread"], cf["steering_pack_unread"],
                          cf["wrong_reaching_client"], cf["exposure_minutes_each"],
                          cf["hana_minutes_saved"]), (96, 9, ["W43-13", "W44-13"], 3455, 198))
        self.assertEqual([self.narrow["capacity"]["rows"]["hana"][w] for w in (42, 43, 44, 45)],
                         [561, 495, 495, 495])
