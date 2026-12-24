"""Chapter 14 figures: the numbers the handoff reports, pinned from the laboratory."""
import unittest
from decimal import Decimal

from maw.core import safeguard
from maw.modules import portfolio, review
from maw.sim import kellbrook_ch14 as ch14


class Chapter14Figures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch14.run_chapter14()
        cls.options = ch14.retirement_options()
        cls.reviewers = ch14.reviewer_figures(cls.wf)

    def test_shared_reviewer_against_available_capacity(self):
        t = self.reviewers["teodor"]
        self.assertEqual((t["nominal_minutes"], t["available_minutes"], t["carried"],
                          t["capacity"]), (2700, 2400, 2145, 255))
        load = t["weeks"][49]                       # as found, before C14-06's transfer
        self.assertEqual(load["combined"], {"planned": 285, "projected": 268, "measured": 268})
        self.assertEqual({k: (x["planned"], x["measured"]) for k, x in load["teams"].items()},
                         {"harrowmere_engagement": (255, 238), "procurement": (30, 30)})
        self.assertEqual(len(load["flags"]), 3)
        self.assertTrue(all("each team's figure fits alone" in f for f in load["flags"]))
        for w, figures in ((50, (255, 238, 253)), (51, (255, 238, 238)), (52, (255, 238, 238))):
            c = t["weeks"][w]["combined"]
            self.assertEqual((c["planned"], c["projected"], c["measured"]), figures, w)
            self.assertEqual(t["weeks"][w]["flags"], [], w)

    def test_hana_stays_within_480_and_nothing_lands_on_her(self):
        for o, f in self.options.items():
            self.assertEqual(f["hana_measured"], {49: 471, 50: 471, 51: 471, 52: 471}, o)
        self.assertEqual(self.reviewers["hana"]["weeks"][52]["flags"], [])
        staged = self.options["staged"]
        self.assertNotIn("hana", staged["minutes_by_person"])
        self.assertEqual(staged["hana_named_reviewer_of"], ["gleaner", "plumbline"])

    def test_step_minutes_of_the_staged_retirement(self):
        s = self.options["staged"]
        self.assertEqual(s["minutes_by_person"], {"edmund": 25, "frances": 230, "platform": 190})
        self.assertEqual((s["minutes"], s["people_cost"]), (445, Decimal("741.67")))
        self.assertEqual(s["replacement_minutes_a_week"], {"scribe: frances": [40, 40]})

    def test_the_four_options_on_the_same_measures(self):
        o = self.options
        self.assertEqual({k: f["relay_status"] for k, f in o.items()},
                         {"switch_off": "suspended", "copy": "suspended", "staged": "retired",
                          "extended_support": "active"})
        self.assertEqual({k: f["minutes"] for k, f in o.items()},
                         {"switch_off": 130, "copy": 190, "staged": 445, "extended_support": 150})
        self.assertEqual(o["extended_support"]["fee"], Decimal("3600.00"))
        self.assertEqual({k: f["total_cost"] for k, f in o.items()},
                         {"switch_off": Decimal("216.67"), "copy": Decimal("316.67"),
                          "staged": Decimal("741.67"), "extended_support": Decimal("3850.00")})
        self.assertEqual(o["extended_support"]["compliance"], ch14.NONCOMPLIANT)
        self.assertEqual({k: sum(f["parallel_tests"].values()) for k, f in o.items()},
                         {"switch_off": 1, "copy": 0, "staged": 5, "extended_support": 1})
        self.assertEqual({k: len(f["without_disposition"]) for k, f in o.items()},
                         {"switch_off": 4, "copy": 0, "staged": 0, "extended_support": 4})
        self.assertTrue(o["copy"]["external_carried_over"])
        self.assertTrue(o["extended_support"]["mandate_missing"])
        for k in ("switch_off", "copy"):
            self.assertEqual(len([r for r in o[k]["refusals"] if r[1] == ch14.RELAY]), 2, k)

    def test_parallel_run_all_five_pass(self):
        self.assertEqual([(r["number"], r["passed"]) for r in self.wf.ch14["parallel"]],
                         [(1, True), (2, True), (3, True), (4, True), (5, True)])
        self.assertEqual(self.wf.ch14["parallel"][1]["detail"],
                         ["14 of 14 outputs met the agreed standard, weeks checked [51, 52]",
                          "Outputs requiring review: 14 (RT001-1 6, RT001-2 6, RT001-4 2); "
                          "assessed: 14", "Internal steps, not deliverables: 0"])

    def test_relay_retired_with_nothing_unaccounted(self):
        s = self.options["staged"]
        self.assertEqual((s["holds"], s["without_disposition"], s["access_remaining"],
                          s["notices_missing"], s["handoffs_unmoved"]), ([], [], [], [], []))
        self.assertEqual(len(safeguard.access_items(self.wf, self.wf.ch14["rid"])), 6)

    def test_authority_finding_is_missing_evidence_not_a_prohibition(self):
        a = ch14.authority_finding(self.wf)
        self.assertEqual((a["evidence"], a["authorizations"], a["prohibitions"],
                          a["mandates_for_relay"]), ("authorization_missing", [], [], []))
        self.assertEqual(a["listing_event"]["fields"]["acts_externally"], False)
        self.assertEqual(a["allowed"], ["not_authorized", "cannot_be_established"])
        self.assertEqual((a["treatment"], a["ruled"], a["incident"]),
                         ("cannot_be_established", True, None))
        self.assertEqual(a["stopped_at"], ["Week 49, Tuesday 12:10"])
        b = ch14.authority_finding(ch14.run_chapter14({"reminders": "not_authorized"}))
        self.assertEqual(b["incident"]["missing"], ["classification"])   # the alternative

    def test_the_central_restriction_by_team(self):
        r = ch14.restriction_figures(self.wf)
        self.assertEqual(r["notices"], 5)
        self.assertEqual({a: (x["restricted"], x["status_now"]) for a, x in r["agents"].items()},
                         {"plumbline": (True, "active"), "pr01": (True, "active"),
                          "pc01": (True, "active"), "rt01": (True, "restricted"),
                          "fn01": (False, "active")})
        self.assertEqual(len(r["refusals"]), 2)


if __name__ == "__main__":
    unittest.main()
