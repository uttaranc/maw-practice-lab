"""Chapter 5 module: objectives sheets, the check, and strict validation."""
import unittest
from decimal import Decimal

from maw.core.clock import at
from maw.core.workforce import Workforce, add_person
from maw.modules import exceptions, mandate, objectives

m = objectives.measure


def team():
    wf = Workforce()
    wf.clock.set(at(17, 1, 9, 0))
    add_person(wf, "frances", "Frances Arden", "Engagement director", 45, 40)
    add_person(wf, "hana", "Hana Liu", "Consultant", 45, 38)
    mandate.register_agent(wf, "plumbline", "Plumbline", "agent", "Reconcile status reports",
                           owner="frances", reviewer="hana", registered_by="frances")
    return wf


def sheet_measures():
    return [m("ready_by", "Ready by 08:00", "target", "at_most", 480, reader="frances"),
            m("evidence_sample", "Sample supported", "balancing", "at_least", 95,
              balances="ready_by", reader="hana", percent=True),
            m("out_of_hours", "Early work", "limit", "at_most", 0, balances="ready_by", reader="frances")]


def readings(supported, findings):
    """A fixed-order sample: the first statuses supported, then one status per finding."""
    rows = {f"W20-{n:02d}": "" for n in range(1, supported + 1)}
    for finding, count in findings.items():
        for _ in range(count):
            rows[f"W20-{len(rows) + 1:02d}"] = finding
    return rows


def good(**changes):
    values = {"ready_by": 430, "evidence_sample": 100, "out_of_hours": 0}
    values.update(changes)
    return values


class Measures(unittest.TestCase):
    def test_valid_measure(self):
        x = m("ready_by", "Ready", "target", "at_most", "480", reader="frances")
        self.assertEqual(x.threshold, Decimal("480"))
        self.assertEqual(x.consequence, "record_shortfall")
        self.assertFalse(x.percent)

    def test_rejects_bad_fields(self):
        bad = [
            dict(kind="goal"), dict(direction="about"), dict(threshold=-1), dict(threshold="Infinity"),
            dict(threshold="eight"), dict(threshold=None), dict(threshold=True), dict(percent=1),
            dict(consequence="mark_provisional"), dict(consequence="hold"), dict(measure_id=""),
            dict(name="  "), dict(balances="other"),
        ]
        for change in bad:
            args = dict(measure_id="ready_by", name="Ready", kind="target", direction="at_most", threshold=480,
                        reader="frances")
            args.update(change)
            with self.assertRaises(ValueError, msg=str(change)):
                m(**args)

    def test_balancing_measure_must_name_a_target(self):
        with self.assertRaises(ValueError):
            m("evidence_sample", "Sample", "balancing", "at_least", 95, reader="hana")


class Sheets(unittest.TestCase):
    def setUp(self):
        self.wf = team()

    def test_set_is_a_recorded_decision_and_versioned(self):
        s1 = objectives.set_objectives(self.wf, "plumbline", "A summary we can rely on", sheet_measures(),
                                       "frances", "Balance the target", review_week=26)
        self.assertEqual(s1.version, 1)
        d = self.wf.decisions[s1.decision_id]
        self.assertEqual((d.kind, d.subject, d.decided_by), ("objectives", "plumbline", "frances"))
        s2 = objectives.set_objectives(self.wf, "plumbline", "A summary we can rely on", sheet_measures()[:1],
                                       "frances", "Narrower", review_week=26)
        self.assertEqual(s2.version, 2)
        self.assertEqual(self.wf.objectives_sheet("plumbline", 1), s1)
        self.assertEqual(self.wf.objectives_sheet("plumbline"), s2)

    def test_rejects_bad_sheets(self):
        ms = sheet_measures()
        cases = [
            dict(agent_id="ghost"), dict(set_by="nobody"), dict(purpose=""), dict(measures=[]),
            dict(measures=ms + [ms[0]]), dict(measures=ms[1:]), dict(measures=[ms[0], ms[0]]),
            dict(measures=[ms[0], m("ready_2", "Second", "target", "at_most", 1, reader="hana")]),
            dict(measures=[ms[0], m("x", "X", "limit", "at_most", 1, balances="unknown", reader="hana")]),
            dict(measures=[{"measure_id": "ready_by"}]), dict(rationale=" "),
            dict(review_week=17), dict(review_week=True), dict(review_week="26"),
        ]
        for change in cases:
            args = dict(agent_id="plumbline", purpose="P", measures=ms, set_by="frances",
                        rationale="R", review_week=26)
            args.update(change)
            with self.assertRaises(ValueError, msg=str(change)[:60]):
                objectives.set_objectives(self.wf, **args)
        self.assertEqual(self.wf.objectives, {})


class Check(unittest.TestCase):
    def setUp(self):
        self.wf = team()
        self.sheet = objectives.set_objectives(self.wf, "plumbline", "P", sheet_measures(), "frances", "R", 26)

    def test_all_met(self):
        r = objectives.check(self.sheet, good())
        self.assertEqual(r["warnings"], [])
        self.assertFalse(r["provisional"])

    def test_target_met_while_balancing_measure_fails(self):
        r = objectives.check(self.sheet, good(evidence_sample=80))
        self.assertTrue(r["rows"]["ready_by"]["met"])
        self.assertEqual(r["warnings"], ["ready_by met while evidence_sample is outside its limit"])
        self.assertTrue(r["provisional"])

    def test_target_met_while_balancing_measure_degrades(self):
        r = objectives.check(self.sheet, good(evidence_sample=95), previous=good())
        self.assertEqual(r["warnings"], ["ready_by met while evidence_sample got worse"])
        self.assertFalse(r["provisional"])

    def test_limit_missed_requires_intervention_not_provisional(self):
        r = objectives.check(self.sheet, good(out_of_hours=40))
        self.assertEqual(r["warnings"], ["ready_by met while out_of_hours is outside its limit"])
        self.assertFalse(r["provisional"])
        self.assertEqual(r["interventions"], ["out_of_hours"])

    def test_missed_target_is_not_a_target_met_at_a_cost(self):
        r = objectives.check(self.sheet, good(ready_by=485, out_of_hours=80))
        self.assertFalse(r["rows"]["ready_by"]["met"])
        self.assertEqual(r["warnings"], [])

    def test_boundaries(self):
        r = objectives.check(self.sheet, good(ready_by=480, evidence_sample="95.0"))
        self.assertTrue(r["rows"]["ready_by"]["met"])
        self.assertTrue(r["rows"]["evidence_sample"]["met"])
        r = objectives.check(self.sheet, good(ready_by=481, evidence_sample="94.99"))
        self.assertFalse(r["rows"]["ready_by"]["met"])
        self.assertFalse(r["rows"]["evidence_sample"]["met"])

    def test_results_strictly_validated(self):
        for values in (good(extra=1), {"ready_by": 400}, good(ready_by=-1), good(ready_by="soon"),
                       good(ready_by=True), good(ready_by=None), good(ready_by="NaN"), [430, 100, 0]):
            with self.assertRaises(ValueError, msg=str(values)[:50]):
                objectives.check(self.sheet, values)
        with self.assertRaises(ValueError):
            objectives.check(self.sheet, good(), previous=good(extra=2))

    def test_record_results_compares_with_last_period(self):
        objectives.record_results(self.wf, "plumbline", 18, good(), "frances")
        r = objectives.record_results(self.wf, "plumbline", 19, good(evidence_sample=95), "frances")
        self.assertEqual(r["warnings"], ["ready_by met while evidence_sample got worse"])
        self.assertEqual(self.wf.results[-1]["values"]["evidence_sample"], "95")
        with self.assertRaises(ValueError):
            objectives.record_results(self.wf, "plumbline", 20, good(), "ghost")
        with self.assertRaises(ValueError):
            objectives.record_results(self.wf, "plumbline", 0, good(), "frances")
        with self.assertRaises(ValueError):
            objectives.record_results(self.wf, "gleaner", 20, good(), "frances")


class ResolutionsAndSamples(unittest.TestCase):
    def setUp(self):
        self.wf = team()

    def _item(self, how):
        item = exceptions.stop(self.wf, "plumbline", "missing_evidence", "No evidence")
        objectives.record_resolution(self.wf, item, "hana", how)
        exceptions.clear(self.wf, item, "hana")
        return item

    def test_resolution_rate(self):
        items = [self._item(h) for h in ("evidence", "unresolved", "refused", "word_only")]
        self.assertEqual(objectives.resolution_rate(self.wf, items), Decimal(75))
        self.assertEqual(objectives.resolution_rate(self.wf, []), Decimal(100))

    def test_resolution_validation(self):
        item = exceptions.stop(self.wf, "plumbline", "missing_evidence", "No evidence")
        for args in (("S999", "hana", "evidence"), (item, "ghost", "evidence"), (item, "hana", "guessed")):
            with self.assertRaises(ValueError):
                objectives.record_resolution(self.wf, *args)
        with self.assertRaises(ValueError):
            objectives.resolution_rate(self.wf, [item])   # still open
        objectives.record_resolution(self.wf, item, "hana", "evidence")
        exceptions.clear(self.wf, item, "hana")
        with self.assertRaises(ValueError):
            objectives.record_resolution(self.wf, item, "hana", "evidence")

    def test_sample(self):
        rate = objectives.sample(self.wf, "plumbline", 20, readings(16, {"folder link only": 3, "other": 1}),
                                 "hana", minutes=60)
        self.assertEqual(rate, Decimal(80))
        self.assertEqual(self.wf.samples[-1]["findings"], {"folder link only": 3, "other": 1})
        self.assertEqual(self.wf.efforts[-1].category, "verification")
        bad = [dict(agent_id="ghost"), dict(sampled_by="ghost"), dict(readings={}), dict(readings=[1]),
               dict(readings={"": ""}), dict(readings={"x": " "}), dict(readings={"x": 1}),
               dict(minutes=-1), dict(minutes=2.0), dict(period=False)]
        for change in bad:
            args = dict(agent_id="plumbline", period=20, readings=readings(20, {}), sampled_by="hana")
            args.update(change)
            with self.assertRaises(ValueError, msg=str(change)):
                objectives.sample(self.wf, **args)
        self.assertEqual(len(self.wf.samples), 1)

    def test_replay_rebuilds_chapter5_records(self):
        sheet = objectives.set_objectives(self.wf, "plumbline", "P", sheet_measures(), "frances", "R", 26)
        self._item("word_only")
        objectives.mark_material(self.wf, "plumbline", 20, ["W20-21"], "frances", "Steering pack")
        objectives.sample(self.wf, "plumbline", 20, readings(19, {"lead's word only": 1}), "hana",
                          {"W20-21": ""}, minutes=63)
        objectives.record_results(self.wf, "plumbline", 20, good(evidence_sample=95), "frances")
        rebuilt = Workforce.replay(self.wf.log)
        self.assertEqual(rebuilt.snapshot(), self.wf.snapshot())
        self.assertEqual(rebuilt.objectives_sheet("plumbline"), sheet)


class Ownership(unittest.TestCase):
    """S1: every line has a named reader who is a known person."""

    def test_empty_owner_rejected(self):
        for reader in ("", "   ", None):
            with self.assertRaises(ValueError, msg=repr(reader)):
                m("out_of_hours", "Early work", "limit", "at_most", 0, balances="ready_by", reader=reader)

    def test_unknown_owner_rejected(self):
        wf = team()
        ms = sheet_measures()[:2] + [m("out_of_hours", "Early work", "limit", "at_most", 0,
                                       balances="ready_by", reader="ghost")]
        with self.assertRaises(ValueError):
            objectives.set_objectives(wf, "plumbline", "P", ms, "frances", "R", 26)
        self.assertEqual(wf.objectives, {})


class Percentages(unittest.TestCase):
    """S2: a percentage runs from 0 to 100 inclusive."""

    def setUp(self):
        self.sheet = objectives.set_objectives(team(), "plumbline", "P", sheet_measures(), "frances", "R", 26)

    def test_out_of_range_rejected(self):
        for bad in ("100.01", "-0.01"):
            with self.assertRaises(ValueError, msg=bad):
                objectives.check(self.sheet, good(evidence_sample=bad))
            with self.assertRaises(ValueError, msg=bad):
                m("evidence_sample", "Sample", "balancing", "at_least", bad, balances="ready_by",
                  reader="hana", percent=True)

    def test_bounds_accepted(self):
        self.assertFalse(objectives.check(self.sheet, good(evidence_sample=0))["rows"]["evidence_sample"]["met"])
        self.assertTrue(objectives.check(self.sheet, good(evidence_sample=100))["rows"]["evidence_sample"]["met"])


class Periods(unittest.TestCase):
    """S3: a period is recorded once, in order; any change goes through a correction."""

    def setUp(self):
        self.wf = team()
        objectives.set_objectives(self.wf, "plumbline", "P", sheet_measures(), "frances", "R", 26)
        objectives.record_results(self.wf, "plumbline", 18, good(), "frances")
        objectives.record_results(self.wf, "plumbline", 19, good(evidence_sample=95), "frances")

    def test_duplicate_period_rejected(self):
        with self.assertRaises(ValueError):
            objectives.record_results(self.wf, "plumbline", 19, good(), "frances")

    def test_out_of_order_period_rejected(self):
        with self.assertRaises(ValueError):
            objectives.record_results(self.wf, "plumbline", 17, good(), "frances")
        self.assertEqual(len(self.wf.results), 2)

    def test_correction_recorded_and_used(self):
        for bad in (dict(reason=" "), dict(corrected_by="ghost"), dict(period=20)):
            args = dict(period=18, corrected_by="hana", reason="Sample re-read")
            args.update(bad)
            with self.assertRaises(ValueError, msg=str(bad)):
                objectives.correct_results(self.wf, "plumbline", values=good(evidence_sample=90), **args)
        objectives.correct_results(self.wf, "plumbline", 19, good(evidence_sample=100), "hana", "Sample re-read")
        row = self.wf.results[-1]
        self.assertEqual((row["period"], row["corrected_by"], row["reason"]), (19, "hana", "Sample re-read"))
        self.assertEqual(row["replaces"]["evidence_sample"], "95")
        self.assertEqual(list(self.wf.log)[-1].type, "results_corrected")
        r = objectives.record_results(self.wf, "plumbline", 20, good(evidence_sample=96), "frances")
        self.assertEqual(r["warnings"], ["ready_by met while evidence_sample got worse"])   # 96 < corrected 100
        self.assertEqual(Workforce.replay(self.wf.log).snapshot(), self.wf.snapshot())


class Interventions(unittest.TestCase):
    """C05-01: a breached limit opens an item that only a recorded decision closes."""

    def test_breach_opens_item_until_decision_closes_it(self):
        wf = team()
        objectives.set_objectives(wf, "plumbline", "P", sheet_measures(), "frances", "R", 26)
        r = objectives.record_results(wf, "plumbline", 18, good(out_of_hours=40), "frances")
        (item_id,) = r["intervention_items"]
        item = wf.interventions[item_id]
        self.assertEqual((item["owner"], item["status"], item["value"]), ("frances", "open", "40"))
        objectives.record_results(wf, "plumbline", 19, good(), "frances")
        self.assertEqual(wf.interventions[item_id]["status"], "open")
        for who, action in (("hana", "Plan the work"), ("ghost", "Plan the work"), ("frances", " ")):
            with self.assertRaises(ValueError):
                objectives.close_intervention(wf, item_id, who, "Early work", action)
        decision = objectives.close_intervention(wf, item_id, "frances", "Early work", "Plan the work")
        self.assertEqual((decision.kind, decision.subject, decision.choice), ("intervention", item_id, "Plan the work"))
        self.assertEqual(wf.interventions[item_id]["decision_id"], decision.decision_id)
        self.assertEqual(objectives.open_interventions(wf, "plumbline"), [])
        with self.assertRaises(ValueError):
            objectives.close_intervention(wf, item_id, "frances", "Again", "Again")


class Sampling(unittest.TestCase):
    """C05-02: unsupported statuses are listed by name; material statuses are always read."""

    def setUp(self):
        self.wf = team()
        objectives.set_objectives(self.wf, "plumbline", "P", sheet_measures(), "frances", "R", 26)

    def test_known_unsupported_always_listed(self):
        rate = objectives.sample(self.wf, "plumbline", 20, readings(19, {"folder link only": 1}), "hana")
        self.assertEqual(rate, Decimal(95))                  # the sample passes
        r = objectives.record_results(self.wf, "plumbline", 20, good(evidence_sample=95), "frances")
        self.assertEqual(r["unsupported"], [{"status": "W20-20", "finding": "folder link only"}])
        self.assertEqual(self.wf.results[-1]["unsupported"], r["unsupported"])

    def test_material_statuses_always_checked(self):
        objectives.mark_material(self.wf, "plumbline", 20, ["W20-05", "W20-27"], "frances", "Steering pack")
        with self.assertRaises(ValueError):          # W20-27 lies beyond the fixed-order sample
            objectives.sample(self.wf, "plumbline", 20, readings(20, {}), "hana")
        with self.assertRaises(ValueError):          # only marked statuses are read as material
            objectives.sample(self.wf, "plumbline", 20, readings(20, {}), "hana", {"W20-27": "", "W20-28": ""})
        objectives.sample(self.wf, "plumbline", 20, readings(20, {}), "hana", {"W20-27": "folder link only"})
        self.assertEqual(objectives.known_unsupported(self.wf, "plumbline", 20),
                         [{"status": "W20-27", "finding": "folder link only"}])


if __name__ == "__main__":
    unittest.main()
