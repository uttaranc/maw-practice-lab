"""Chapter 10: the disagreement record (maw/modules/conflicts.py), unit tests.

Includes the proofs the author's rulings ask for: C10-01 sensitivity results alone never
mark an assumption supported; C10-02 a risk outside the decision owner's authority, or
borne by others, cannot be accepted without a recorded approval or renegotiation; C10-03
swapping which recommendation came from a person and which from an agent, with identical
evidence, gives identical outcomes, and no code path weights by source kind. Version 0.2 adds
the author's three corrections: an approval binds to one risk and to the approver its record
names (C10-06); repeated evidence counts once (C10-07); and only a conclusive check settles a
fact (C10-08).
"""
import re
import unittest
from pathlib import Path

from maw.core.clock import at
from maw.core.decisions import record_decision
from maw.core.workforce import Workforce, add_person
from maw.modules import conflicts, registry, review
from maw.modules import mandate as mandate_module

ROOT = Path(__file__).resolve().parents[1]
CID = "C900"


def base():
    wf = Workforce()
    wf.clock.set(at(35, 3, 9, 0))
    for pid, name in (("frances", "Frances Arden"), ("teodor", "Teodor Corwin"),
                      ("hana", "Hana Liu"), ("maud", "Maud Hartigan"),
                      ("edmund", "Edmund Pryor")):
        add_person(wf, pid, name, "role", 45, 40)
    registry.list_entry(wf, "g02", "Harrowmere planning agent", "agent", "Recommend changes",
                        "frances", initiation="schedule", oversight="approval", owner="maud",
                        origin="harrowmere")
    return wf


def opened(sources=(("g02", "agent"), ("teodor", "person"))):
    wf = base()
    conflicts.open_disagreement(wf, CID, "Close Depot 7?", "maud", "frances", "frances")
    for rec, (src, kind) in zip("AB", sources):
        conflicts.record_recommendation(wf, CID, rec, src, kind, f"Recommendation {rec}",
                                        [(f"Claim {rec}", "")], "frances")
    return wf


def with_points(wf):
    pos = {"A": "a", "B": "b"}
    conflicts.add_point(wf, CID, "P1", "fact", "rates", pos, "frances")
    conflicts.add_point(wf, CID, "P2", "assumption", "volume", pos, "frances",
                        values={"A": 62000, "B": 84000})
    conflicts.add_point(wf, CID, "P3", "objective", "purpose", pos, "frances")
    conflicts.add_point(wf, CID, "P4", "risk", "delivery", pos, "frances")
    return wf


def full(sources=(("g02", "agent"), ("teodor", "person"))):
    """The same evidence and checks, whichever source each recommendation came from."""
    wf = with_points(opened(sources))
    conflicts.check_fact(wf, CID, "P1", "hana", "Re-priced on current rates", "$1,389,000", "B",
                         "confirmed")
    conflicts.run_sensitivity(wf, CID, "P2", {"A": "$1,389,000", "B": "$558,000"}, "hana")
    for kind, value in (("recent_shipments", 65000), ("customer_commitments", 57000),
                        ("historical_demand", 78000)):
        conflicts.add_assumption_evidence(wf, CID, "P2", kind, f"{kind} extract",
                                          f"{value} pallets", "hana", value=value)
    conflicts.route(wf, CID, "P3", "maud", "Cost or service?", "frances")
    conflicts.route(wf, CID, "P4", "maud", "Who carries it?", "frances")
    for item, cls, who in (("R1", "commercial", None), ("R2", "commitment", "edmund"),
                           ("R3", "others", "hana")):
        conflicts.record_risk(wf, CID, "P4", item, f"exposure {item}", "someone", cls, "hana",
                              authorized=who,
                              commitment="Depot 7 contracts" if item == "R2" else None)
    return wf


class Record(unittest.TestCase):
    def test_open_needs_named_people(self):
        wf = base()
        with self.assertRaises(ValueError):
            conflicts.open_disagreement(wf, CID, "Q?", "nobody", "frances", "frances")
        with self.assertRaises(ValueError):
            conflicts.open_disagreement(wf, CID, "Q?", "maud", "g02", "frances")
        conflicts.open_disagreement(wf, CID, "Q?", "maud", "frances", "frances")
        self.assertEqual(conflicts.state(wf, CID)["owner"], "maud")
        with self.assertRaises(ValueError):
            conflicts.open_disagreement(wf, CID, "Q?", "maud", "frances", "frances")

    def test_recommendations_have_the_same_fields_whatever_the_source(self):
        s = conflicts.state(opened(), CID)
        a, b = s["recommendations"]["A"], s["recommendations"]["B"]
        self.assertEqual(set(a), set(b))
        self.assertEqual(a["recommends"], "Recommendation A")
        self.assertEqual((a["source_kind"], b["source_kind"]), ("agent", "person"))

    def test_recommendation_validation(self):
        wf = opened()
        with self.assertRaises(ValueError):
            conflicts.record_recommendation(wf, CID, "C", "teodor", "agent", "x", [("e", "")],
                                            "frances")
        with self.assertRaises(ValueError):
            conflicts.record_recommendation(wf, CID, "C", "teodor", "oracle", "x", [("e", "")],
                                            "frances")
        with self.assertRaises(ValueError):
            conflicts.record_recommendation(wf, CID, "C", "teodor", "person", "x", [],
                                            "frances")
        with self.assertRaises(ValueError):      # recorded as received: never overwritten
            conflicts.record_recommendation(wf, CID, "A", "g02", "agent", "y", [("e", "")],
                                            "frances")

    def test_every_recommendation_states_a_position_on_each_point(self):
        wf = opened()
        with self.assertRaises(ValueError):
            conflicts.add_point(wf, CID, "P1", "fact", "rates", {"A": "a"}, "frances")
        with self.assertRaises(ValueError):
            conflicts.add_point(wf, CID, "P1", "opinion", "rates", {"A": "a", "B": "b"},
                                "frances")

    def test_replay_is_exact(self):
        wf = full()
        self.assertEqual(Workforce.replay(wf.log).snapshot(), wf.snapshot())
        self.assertEqual(conflicts.assess(Workforce.replay(wf.log), CID),
                         conflicts.assess(wf, CID))


class Facts(unittest.TestCase):
    def test_a_fact_settles_only_on_a_recorded_check(self):
        wf = with_points(opened())
        self.assertFalse(conflicts.assess(wf, CID)["P1"]["settled"])
        with self.assertRaises(ValueError):
            conflicts.decide_point(wf, CID, "P1", "maud", "Settled", "We agree")
        with self.assertRaises(ValueError):          # an agent's output is not a check
            conflicts.check_fact(wf, CID, "P1", "g02", "self-check", "fine", "A", "confirmed")
        with self.assertRaises(ValueError):
            conflicts.check_fact(wf, CID, "P1", "hana", "", "fine", "A", "confirmed")
        self.assertFalse(conflicts.assess(wf, CID)["P1"]["settled"])
        conflicts.check_fact(wf, CID, "P1", "hana", "Re-priced", "$1,389,000", "B", "confirmed")
        st = conflicts.assess(wf, CID)["P1"]
        self.assertTrue(st["settled"])
        self.assertEqual((st["supports"], st["checked_by"], st["party"]), ("B", "hana", False))

    def test_a_check_by_a_party_is_allowed_and_said_so(self):
        wf = with_points(opened())
        conflicts.check_fact(wf, CID, "P1", "teodor", "Re-priced", "$1,389,000", "B",
                             "confirmed")
        self.assertTrue(conflicts.assess(wf, CID)["P1"]["party"])
        self.assertIn("a party to the disagreement", conflicts.point_lines(wf, CID)[0])

    def test_c10_08_an_inconclusive_check_does_not_settle_the_fact(self):
        wf = with_points(opened())
        conflicts.check_fact(wf, CID, "P1", "hana", "Rate cards requested; two lanes missing",
                             "Cannot tell yet", "neither", "inconclusive")
        st = conflicts.assess(wf, CID)["P1"]
        self.assertEqual((st["settled"], st["status"], st["supports"], st["checks"]),
                         (False, "inconclusive", None, 1))
        self.assertIn("inconclusive; not settled", conflicts.point_lines(wf, CID)[0])
        conflicts.check_fact(wf, CID, "P1", "hana", "Re-priced", "$1,389,000", "B", "confirmed")
        st = conflicts.assess(wf, CID)["P1"]
        self.assertEqual((st["settled"], st["supports"], st["outcome"]), (True, "B", "confirmed"))
        conflicts.check_fact(wf, CID, "P1", "hana", "Later look", "Unclear", "neither",
                             "inconclusive")
        self.assertTrue(conflicts.assess(wf, CID)["P1"]["settled"])    # adds nothing

    def test_c10_08_conflicting_checks_leave_the_fact_unresolved(self):
        wf = with_points(opened())
        conflicts.check_fact(wf, CID, "P1", "hana", "Re-priced", "$1,389,000", "B", "confirmed")
        conflicts.check_fact(wf, CID, "P1", "teodor", "Other tables", "$1,668,000", "A",
                             "confirmed")
        st = conflicts.assess(wf, CID)["P1"]
        self.assertEqual((st["settled"], st["status"], st["supports"]),
                         (False, "conflicting checks", None))

    def test_c10_08_the_outcome_is_recorded_and_must_fit_the_result(self):
        wf = with_points(opened())
        for supports, outcome in (("B", "maybe"), ("B", "inconclusive"), ("neither", "confirmed"),
                                  ("A", "contradicted"), ("B", "")):
            with self.assertRaises(ValueError):
                conflicts.check_fact(wf, CID, "P1", "hana", "m", "r", supports, outcome)
        self.assertEqual(conflicts.assess(wf, CID)["P1"]["checks"], 0)
        conflicts.check_fact(wf, CID, "P1", "hana", "m", "Both positions wrong", "neither",
                             "contradicted")
        st = conflicts.assess(wf, CID)["P1"]
        self.assertEqual((st["settled"], st["supports"]), (True, "neither"))
        d = [x for x in wf.decisions.values() if x.kind == "point_check"][0]
        self.assertIn("Outcome: contradicted", d.evidence)


class Assumptions(unittest.TestCase):
    def test_c10_01_sensitivity_alone_never_marks_an_assumption_supported(self):
        wf = with_points(opened())
        conflicts.run_sensitivity(wf, CID, "P2", {"A": "$9,000,000", "B": "-$5,000,000"},
                                  "hana")
        st = conflicts.assess(wf, CID)["P2"]
        self.assertEqual(st["results"], {"A": "$9,000,000", "B": "-$5,000,000"})
        self.assertIsNone(st["supported"])
        self.assertEqual(st["standing"], "not settled")
        sens = [d.decision_id for d in wf.decisions.values() if d.kind == "point_sensitivity"]
        for kind in conflicts.NOT_INDEPENDENT:
            with self.assertRaises(ValueError):
                conflicts.add_assumption_evidence(wf, CID, "P2", kind, "run", "x", "hana",
                                                  favors="A")
        with self.assertRaises(ValueError):
            conflicts.add_assumption_evidence(wf, CID, "P2", "recent_shipments", sens[0],
                                              "x", "hana", favors="A")
        self.assertIsNone(conflicts.assess(wf, CID)["P2"]["supported"])

    def test_c10_01_independent_evidence_marks_better_supported_never_proven(self):
        st = conflicts.assess(full(), CID)["P2"]
        self.assertEqual((st["supported"], st["standing"], st["for"]),
                         ("A", "better supported", {"A": 2, "B": 1}))
        self.assertEqual(conflicts.STANDINGS, ("better supported", "not settled"))
        self.assertNotIn("proven", conflicts.STANDINGS)
        self.assertIn("A better supported, not proven", conflicts.point_lines(full(), CID)[1])

    def test_evidence_favors_the_nearer_value_and_a_tie_favors_neither(self):
        wf = with_points(opened())
        conflicts.add_assumption_evidence(wf, CID, "P2", "recent_shipments", "s1", "x", "hana",
                                          value=73000)        # midway
        conflicts.add_assumption_evidence(wf, CID, "P2", "historical_demand", "s2", "x", "hana",
                                          value=80000)
        st = conflicts.assess(wf, CID)["P2"]
        self.assertEqual(st["for"], {"B": 1})
        conflicts.add_assumption_evidence(wf, CID, "P2", "customer_commitments", "s3", "x",
                                          "hana", value=60000)
        st = conflicts.assess(wf, CID)["P2"]
        self.assertEqual((st["for"], st["supported"]), ({"A": 1, "B": 1}, None))

    def test_c10_07_repeated_evidence_does_not_increase_support(self):
        wf = with_points(opened())
        add = lambda kind, source, value: conflicts.add_assumption_evidence(
            wf, CID, "P2", kind, source, f"{value} pallets", "hana", value=value)
        add("historical_demand", "three-year history", 78000)              # favors B
        add("recent_shipments", "Gleaner brief 1: shipments", 65000)       # favors A
        add("recent_shipments", "Gleaner brief 1: shipments", 65000)       # same source twice
        add("recent_shipments", "Harrowmere extract: shipments", 66000)    # same data again
        st = conflicts.assess(wf, CID)["P2"]
        self.assertEqual((st["for"], st["supported"], st["standing"]),
                         ({"A": 1, "B": 1}, None, "not settled"))
        self.assertEqual(st["repeats"], ["Gleaner brief 1: shipments",
                                         "Harrowmere extract: shipments"])
        self.assertEqual(len(conflicts.state(wf, CID)["points"]["P2"]["evidence"]), 4)
        add("customer_commitments", "contracted volumes", 57000)           # new data: counts
        st = conflicts.assess(wf, CID)["P2"]
        self.assertEqual((st["for"], st["supported"]), ({"A": 2, "B": 1}, "A"))

    def test_c10_07_the_count_is_disclosed_as_a_simplification(self):
        doc = conflicts.assumption_standing.__doc__
        for words in ("simplification", "one highly reliable observation can outweigh several "
                      "weak ones", "reliability, not the tally"):
            self.assertIn(words, " ".join(doc.split()))

    def test_assumption_is_not_decided(self):
        with self.assertRaises(ValueError):
            conflicts.decide_point(full(), CID, "P2", "maud", "A", "I prefer it")


class ObjectivesAndRisk(unittest.TestCase):
    def test_only_the_objective_owner_decides(self):
        wf = with_points(opened())
        with self.assertRaises(PermissionError):           # not routed yet
            conflicts.decide_point(wf, CID, "P3", "maud", "Cost", "r")
        with self.assertRaises(ValueError):
            conflicts.route(wf, CID, "P1", "maud", "q", "frances")
        conflicts.route(wf, CID, "P3", "maud", "Cost or service?", "frances")
        with self.assertRaises(PermissionError):
            conflicts.decide_point(wf, CID, "P3", "frances", "Cost", "r")
        conflicts.decide_point(wf, CID, "P3", "maud", "Service first", "Her brief")
        self.assertFalse(conflicts.assess(wf, CID)["P3"]["open"])

    def test_c10_02_risk_outside_authority_cannot_be_accepted_without_approval(self):
        wf = full()
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, CID, "P4", "R1", "frances", "not hers")
        conflicts.accept_risk(wf, CID, "P4", "R1", "maud", "A commercial trade-off")
        for item in ("R2", "R3"):
            with self.assertRaises(PermissionError):
                conflicts.accept_risk(wf, CID, "P4", item, "maud", "I accept it")
        with self.assertRaises(ValueError):                # others' risk: no renegotiation
            conflicts.approve_risk(wf, CID, "P4", "R3", "hana", "renegotiation", "x")
        with self.assertRaises(ValueError):
            conflicts.approve_risk(wf, CID, "P4", "R1", "edmund", "approval", "x")
        varied = record_decision(wf, "contract_variation", "Depot 7 contracts",
                                 "Two-day delivery agreed with the 4 accounts",
                                 "Signed variations on file", "edmund")
        conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation",
                               "The 4 accounts agreed two-day delivery", [varied.decision_id])
        conflicts.approve_risk(wf, CID, "P4", "R3", "hana", "approval", "Recorded approval")
        conflicts.accept_risk(wf, CID, "P4", "R2", "maud", "Renegotiated")
        conflicts.accept_risk(wf, CID, "P4", "R3", "maud", "Approved")
        items = conflicts.assess(wf, CID)["P4"]["items"]
        self.assertTrue(all(i["accepted"] for i in items.values()))
        accept = [d for d in wf.decisions.values() if d.kind == "risk_acceptance"
                  and "Item: R3" in d.evidence][0]
        self.assertIn("Rests on: ", " ".join(accept.evidence))
        self.assertIn("hana", " ".join(accept.evidence))

    def test_risk_classes(self):
        wf = with_points(opened())
        with self.assertRaises(ValueError):
            conflicts.record_risk(wf, CID, "P4", "R9", "x", "y", "minor", "hana")
        self.assertEqual(conflicts.RISK_CLASSES, ("commercial", "commitment", "others"))
        self.assertEqual(conflicts.NEEDS["commitment"], "renegotiation or additional approval")


class AuthorityToApprove(unittest.TestCase):
    """C10-06: each approval is bound to one risk item and to the approver its record names."""

    def varied(self, wf, by="edmund"):
        return record_decision(wf, "contract_variation", "Depot 7 contracts",
                               "Two-day delivery agreed with the 4 accounts", "On file", by)

    def test_an_unrelated_approver_is_refused(self):
        wf = full()
        ref = self.varied(wf, "hana").decision_id
        for item, who, how, ev in (("R2", "hana", "renegotiation", [ref]),
                                   ("R2", "frances", "approval", [ref]),
                                   ("R3", "edmund", "approval", ()),
                                   ("R3", "teodor", "approval", ())):
            with self.assertRaises(PermissionError, msg=(item, who)):
                conflicts.approve_risk(wf, CID, "P4", item, who, how, "I approve", ev)
        self.assertEqual([d for d in wf.decisions.values() if d.kind == "risk_approval"], [])

    def test_the_decision_owner_is_refused_for_r2_and_r3(self):
        wf = full()
        ref = self.varied(wf, "maud").decision_id
        for item, how in (("R2", "renegotiation"), ("R2", "approval"), ("R3", "approval")):
            with self.assertRaises(PermissionError, msg=item):
                conflicts.approve_risk(wf, CID, "P4", item, "maud", how, "Mine", [ref])
        for cls in ("commitment", "others"):                # nor can the record name her
            with self.assertRaises(PermissionError, msg=cls):
                conflicts.record_risk(wf, CID, "P4", f"R-{cls}", "x", "y", cls, "hana",
                                      authorized="maud")
        with self.assertRaises(ValueError):
            conflicts.record_risk(wf, CID, "P4", "R-c", "x", "y", "commercial", "hana",
                                  authorized="edmund")

    def test_an_approval_for_one_risk_cannot_be_reused_for_another(self):
        wf = full()
        ref = self.varied(wf).decision_id
        r2 = conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation",
                                    "Renegotiated", [ref])
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, CID, "P4", "R3", "maud", "Rests on R2's approval")
        with self.assertRaises(ValueError):                 # cited as evidence for R3
            conflicts.approve_risk(wf, CID, "P4", "R3", "hana", "approval", "As for R2",
                                   [r2.decision_id])
        record_decision(wf, "risk_approval", f"{CID}/P4", "Forged", "Recorded approval",
                        "edmund", ["Item: R3", "How: approval"])   # not R3's named approver
        items = conflicts.assess(wf, CID)["P4"]["items"]
        self.assertEqual((items["R2"]["approved"], items["R3"]["approved"]), (True, False))
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, CID, "P4", "R3", "maud", "Approved?")
        conflicts.accept_risk(wf, CID, "P4", "R2", "maud", "Renegotiated")

    def test_r2_without_renegotiation_evidence_is_refused(self):
        wf = full()
        other = self.varied(wf, "hana").decision_id
        risk_row = [d.decision_id for d in wf.decisions.values() if d.kind == "risk_item"][0]
        for how, ev in (("renegotiation", ()), ("approval", ()), ("renegotiation", ["D999"]),
                        ("renegotiation", [other]), ("renegotiation", [risk_row]),
                        ("approval", "D001")):
            with self.assertRaises(ValueError, msg=(how, ev)):
                conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", how, "Approved", ev)
        self.assertFalse(conflicts.assess(wf, CID)["P4"]["items"]["R2"]["approved"])
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, CID, "P4", "R2", "maud", "Approved in a sentence")

    def test_a_risk_whose_approver_the_record_cannot_name_stays_unapproved(self):
        wf = with_points(opened())
        conflicts.route(wf, CID, "P4", "maud", "Who carries it?", "frances")
        conflicts.record_risk(wf, CID, "P4", "R3", "Roles end or move", "Depot 7's employees",
                              "others", "hana")
        d = [x for x in wf.decisions.values() if x.kind == "risk_item"][0]
        self.assertIn("Authorized: not named on the record", d.evidence)
        for who in ("edmund", "hana", "teodor", "maud", "frances"):
            with self.assertRaises(PermissionError, msg=who):
                conflicts.approve_risk(wf, CID, "P4", "R3", who, "approval", "I approve")
        item = conflicts.assess(wf, CID)["P4"]["items"]["R3"]
        self.assertEqual((item["authorized"], item["approved"], item["may_accept"]),
                         ("", False, False))
        line = [x for x in conflicts.point_lines(wf, CID) if x.startswith("Risk R3")][0]
        self.assertIn("the record names no one authorized to approve it, so it stays "
                      "unapproved", line)


class Symmetry(unittest.TestCase):
    def test_c10_03_swapping_source_kinds_gives_identical_outcomes(self):
        one = full((("g02", "agent"), ("teodor", "person")))
        two = full((("teodor", "person"), ("g02", "agent")))
        self.assertEqual(conflicts.assess(one, CID), conflicts.assess(two, CID))
        self.assertEqual(conflicts.point_lines(one, CID), conflicts.point_lines(two, CID))
        for wf in (one, two):
            conflicts.record_outcome(wf, CID, "advice", "frances", "Advice", "r",
                                     {"B": "evidence went against it"}, ["new data"])
        rows = [conflicts.state(wf, CID)["outcomes"][0] for wf in (one, two)]
        strip = lambda r: [re.sub(r"\((g02|teodor)\)", "(source)", x) for x in r["lines"]]
        self.assertEqual(strip(rows[0]), strip(rows[1]))

    def test_c10_03_no_code_path_weights_by_source_kind(self):
        src = (ROOT / "maw" / "modules" / "conflicts.py").read_text(encoding="utf-8")
        users = {}
        for block in src.split("\ndef ")[1:]:
            name = block.split("(")[0]
            if "source_kind" in block:
                users[name] = block.count("source_kind")
        self.assertEqual(set(users), {"record_recommendation", "state"})
        rec = src.split("\ndef record_recommendation")[1].split("\ndef ")[0]
        uses = [x for x in rec.splitlines() if "source_kind" in x and "if " in x]
        # validation only: the kind must name a known person or a registered agent
        self.assertEqual(len(uses), 2, uses)
        self.assertNotIn("source_kind", src.split("\ndef standing")[1].split("\ndef record_choice")[0])


class Outcome(unittest.TestCase):
    def test_decision_record_names_a_person_and_keeps_the_view_that_did_not_prevail(self):
        wf = full()
        with self.assertRaises(PermissionError):
            conflicts.record_outcome(wf, CID, "advice", "teodor", "x", "r", {}, ["e"])
        with self.assertRaises(PermissionError):
            conflicts.record_outcome(wf, CID, "decision", "frances", "x", "r", {}, ["e"])
        with self.assertRaises(ValueError):
            conflicts.record_outcome(wf, CID, "advice", "frances", "x", "r", {}, [])
        with self.assertRaises(ValueError):
            conflicts.record_outcome(wf, CID, "advice", "frances", "x", "r", {"B": ""}, ["e"])
        conflicts.record_outcome(wf, CID, "advice", "frances", "Advice", "r",
                                 {"B": "Volume: evidence nearer A"}, ["New shipments"])
        conflicts.record_outcome(wf, CID, "decision", "maud", "Decision", "r",
                                 {"A": "Not now"}, ["Commitments renegotiated"])
        rows = conflicts.state(wf, CID)["outcomes"]
        self.assertEqual([(r["role"], r["by"]) for r in rows],
                         [("advice", "frances"), ("decision", "maud")])
        self.assertIn('B (teodor), in its own words: "Recommendation B"', rows[0]["not_prevailing"])
        self.assertEqual(rows[0]["reopen"], ["New shipments"])


class Capacity(unittest.TestCase):
    def test_disagreement_work_is_counted_once_and_kept_apart(self):
        wf = base()
        lo, hi = review.window(35)
        wf.clock.set(at(35, 3, 10, 0))
        for person, note, minutes in (("teodor", "ordinary reading", 45),
                                      ("teodor", conflicts.note_for(CID) + "analysis", 60),
                                      ("frances", conflicts.note_for(CID) + "note", 30)):
            wf.record("effort_logged", person, CID, person_id=person, agent_id="g02",
                      category="verification", minutes=minutes, at=wf.clock.now, note=note)
        split = conflicts.load(wf, "teodor", lo, hi, CID)
        self.assertEqual(split, {"total": 105, "disagreement": 60, "ordinary": 45})
        self.assertEqual(conflicts.disagreement_work(wf, CID, lo, hi)["people"],
                         {"frances": 30, "teodor": 60})

    def test_requested_time_is_not_capacity_until_approved(self):
        wf = base()
        add_person(wf, "analysts", "Kellbrook analysts", "Analyst pool", 45, 40)
        wf.clock.set(at(37, 1, 11, 30))
        req = review.record_owned(wf, {"kind": "request", "subject": "analyst time",
                                       "owner": "edmund", "due_week": 38,
                                       "choice": "Ask for analyst time", "rationale": "r",
                                       "evidence": ["Requested: analysts +105 min a week "
                                                    "from Week 39"]}, "frances")
        plan = {"hana": 480, "teodor": 255}
        self.assertEqual(conflicts.available(wf, ("hana", "teodor"), plan, 39)["available"], 735)
        review.record_owned(wf, {"kind": "request_answer", "subject": req.decision_id,
                                 "owner": "edmund", "due_week": 38,
                                 "choice": "Approved: analyst time from Week 39",
                                 "rationale": "r", "closes": [req.decision_id],
                                 "evidence": ["analysts +105 min a week from Week 39"]},
                            "edmund")
        self.assertEqual(conflicts.available(wf, ("hana", "teodor"), plan, 38)["available"], 735)
        self.assertEqual(conflicts.available(wf, ("hana", "teodor"), plan, 39)["available"], 840)


class ClientAgent(unittest.TestCase):
    def test_kellbrook_cannot_change_the_client_agent_through_its_own_paths(self):
        wf = base()
        self.assertTrue(conflicts.is_client_agent(wf, "g02"))
        with self.assertRaises(PermissionError):
            registry.assign_owner(wf, "g02", "frances", "hana", "frances", "take it over")
        with self.assertRaises(PermissionError):
            registry.retire(wf, "g02", "frances", "not needed")
        with self.assertRaises(PermissionError):
            mandate_module.issue_mandate(wf, "g02", "frances", "p", (), (), (), (), (), "0",
                                         "stop", 40)
        self.assertEqual(conflicts.changes_to(wf, "g02"), [])

    def test_changes_to_sees_any_change(self):
        wf = base()
        start = len(wf.log)
        registry.ran(wf, "g02", "weekly run", reached_client=True)
        self.assertEqual(conflicts.changes_to(wf, "g02", start), [])
        wf.record("agent_status_changed", "frances", "g02", status="suspended", decision_id="x")
        self.assertEqual([t for _, t, _ in conflicts.changes_to(wf, "g02", start)],
                         ["agent_status_changed"])


# ----- v1.0 corrections (C10-09, C10-10), found at the v0.2 acceptance review -----


class ContractEvidenceMustBeAboutTheContract(unittest.TestCase):
    def test_unrelated_decision_by_the_right_approver_is_refused(self):
        wf = full()
        lunch = record_decision(wf, "booking", "Team lunch", "Lunch booked for Friday",
                                "Morale", "edmund")
        with self.assertRaises(ValueError):
            conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation",
                                   "Agreed", [lunch.decision_id])
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, CID, "P4", "R2", "maud", "Renegotiated")

    def test_a_variation_of_another_commitment_is_refused(self):
        wf = full()
        other = record_decision(wf, "contract_variation", "Depot 2 contracts",
                                "Terms varied", "Signed", "edmund")
        with self.assertRaises(ValueError):
            conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation",
                                   "Agreed", [other.decision_id])

    def test_the_wrong_kind_of_record_about_the_commitment_is_refused(self):
        wf = full()
        note = record_decision(wf, "meeting_note", "Depot 7 contracts",
                               "Discussed the contracts", "Notes", "edmund")
        with self.assertRaises(ValueError):
            conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation",
                                   "Agreed", [note.decision_id])

    def test_a_variation_signed_by_someone_else_is_refused(self):
        wf = full()
        other = record_decision(wf, "contract_variation", "Depot 7 contracts",
                                "Terms varied", "Signed", "frances")
        with self.assertRaises(ValueError):
            conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation",
                                   "Agreed", [other.decision_id])

    def test_evidence_is_checked_again_when_the_risk_is_accepted(self):
        wf = full()
        varied = record_decision(wf, "contract_variation", "Depot 7 contracts",
                                 "Two-day delivery agreed", "Signed variations", "edmund")
        conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation", "Agreed",
                               [varied.decision_id])
        del wf.decisions[varied.decision_id]       # the cited record is no longer there
        with self.assertRaises(PermissionError):
            conflicts.accept_risk(wf, CID, "P4", "R2", "maud", "Renegotiated")
        self.assertFalse(conflicts.assess(wf, CID)["P4"]["items"]["R2"]["approved"])

    def test_a_commitment_with_no_named_commitment_cannot_be_approved(self):
        wf = with_points(opened())
        conflicts.route(wf, CID, "P4", "maud", "Who carries it?", "frances")
        conflicts.record_risk(wf, CID, "P4", "R2", "exposure", "customers", "commitment",
                              "hana", authorized="edmund")
        varied = record_decision(wf, "contract_variation", "Depot 7 contracts",
                                 "Varied", "Signed", "edmund")
        with self.assertRaises(PermissionError):
            conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation", "Agreed",
                                   [varied.decision_id])

    def test_the_right_variation_still_works(self):
        wf = full()
        varied = record_decision(wf, "contract_variation", "Depot 7 contracts",
                                 "Two-day delivery agreed", "Signed variations", "edmund")
        conflicts.approve_risk(wf, CID, "P4", "R2", "edmund", "renegotiation", "Agreed",
                               [varied.decision_id])
        conflicts.accept_risk(wf, CID, "P4", "R2", "maud", "Renegotiated")
        self.assertTrue(conflicts.assess(wf, CID)["P4"]["items"]["R2"]["accepted"])


class ChecksMustAgreeOnTheFinding(unittest.TestCase):
    def test_two_contradicting_checks_with_different_findings_stay_unresolved(self):
        wf = with_points(opened())
        conflicts.check_fact(wf, CID, "P1", "hana", "Re-priced, table 1", "$1,200,000",
                             "neither", "contradicted")
        conflicts.check_fact(wf, CID, "P1", "teodor", "Re-priced, table 2", "$950,000",
                             "neither", "contradicted")
        st = conflicts.assess(wf, CID)["P1"]
        self.assertFalse(st["settled"])
        self.assertEqual(st["status"], "conflicting checks")
        self.assertIsNone(st["supports"])

    def test_agreeing_findings_settle(self):
        wf = with_points(opened())
        for who in ("hana", "teodor"):
            conflicts.check_fact(wf, CID, "P1", who, "Re-priced", "$1,389,000", "B", "confirmed")
        self.assertTrue(conflicts.assess(wf, CID)["P1"]["settled"])
