"""Chapter 5: what success means for an agent, checked against what happened.

A single target invites the agent and the people around it to meet the number
rather than the purpose. An objectives sheet pairs the target with balancing
measures (is the target being met the right way?) and limits (what must not be
traded for it), and every period's results are checked against all of them at once.

Every line has a consequence if it is missed: a missed target is recorded as a shortfall,
a missed balancing measure marks the output provisional, and a breached limit opens an
intervention item that stays open until a recorded management decision closes it.

Simplification for the practice laboratory: a sheet here has exactly one primary target.
That keeps the check easy to read. It is not a rule; real sheets may carry more than one.
"""
from ..core.clock import MINUTES_PER_DAY
from ..core.decisions import record_decision
from ..core.model import (DEFAULT_CONSEQUENCE, DIRECTIONS, MEASURE_CONSEQUENCES, MEASURE_KINDS,
                          RESOLUTIONS, Measure, ObjectivesSheet)
from ..core.validation import to_amount

AT_MOST, AT_LEAST = DIRECTIONS
TARGET, BALANCING, LIMIT = MEASURE_KINDS
SHORTFALL, PROVISIONAL, INTERVENE, BLOCK = MEASURE_CONSEQUENCES
ALLOWED = {TARGET: (SHORTFALL,), BALANCING: (PROVISIONAL, BLOCK), LIMIT: (INTERVENE, BLOCK)}


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be non-empty text")
    return value


def _whole(value, label, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{label} must be a whole number of at least {minimum}")
    return value


def _amount(value, label, percent=False):
    """An exact, finite, non-negative number; a percentage must also be at most 100."""
    amount = to_amount(value)
    if amount is None or (percent and amount > 100):
        raise ValueError(f"Invalid {label}: {value!r}" + (" (a percentage runs from 0 to 100)" if percent else ""))
    return amount


def measure(measure_id, name, kind, direction, threshold, balances="", consequence="", reader="",
            percent=False):
    """Build one measure. Every field is checked; nothing is guessed."""
    _text(measure_id, "Measure id")
    _text(name, "Measure name")
    _text(reader, f"Reader of {measure_id}")
    if kind not in MEASURE_KINDS:
        raise ValueError(f"Unknown kind of measure: {kind}")
    if direction not in DIRECTIONS:
        raise ValueError(f"Unknown direction: {direction}")
    if type(percent) is not bool:
        raise ValueError("percent must be True or False")
    consequence = consequence or DEFAULT_CONSEQUENCE[kind]
    if consequence not in ALLOWED[kind]:
        raise ValueError(f"A {kind} cannot have the consequence {consequence!r}")
    amount = _amount(threshold, f"threshold for {measure_id}", percent)
    if kind == TARGET and balances:
        raise ValueError("A target does not balance another measure")
    if kind != TARGET and not balances:
        raise ValueError(f"{measure_id} must name the target it balances")
    if not isinstance(balances, str):
        raise ValueError("balances must be text")
    return Measure(measure_id, name, kind, direction, amount, consequence, reader, balances, percent)


def set_objectives(wf, agent_id, purpose, measures, set_by, rationale, review_week, evidence=()):
    """The manager decides what success means. The choice is a recorded decision.

    Every line needs a reader who is a known person. Exactly one primary target is a
    simplification for this laboratory (see the module note), not a universal rule.
    """
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id}")
    if set_by not in wf.people:
        raise ValueError("Objectives are set by a named person")
    _text(purpose, "Purpose")
    measures = tuple(measures)
    if not measures or not all(isinstance(m, Measure) for m in measures):
        raise ValueError("A sheet needs at least one measure built with measure()")
    ids = [m.measure_id for m in measures]
    if len(set(ids)) != len(ids):
        raise ValueError("Measure ids must be unique")
    targets = [m.measure_id for m in measures if m.kind == TARGET]
    if len(targets) != 1:
        raise ValueError("In this laboratory a sheet has exactly one primary target")
    for m in measures:
        if m.kind != TARGET and m.balances not in targets:
            raise ValueError(f"{m.measure_id} balances an unknown target: {m.balances}")
        if not isinstance(m.reader, str) or m.reader not in wf.people:
            raise ValueError(f"{m.measure_id} needs a reader who is a known person: {m.reader!r}")
    current_week = wf.clock.now // (7 * MINUTES_PER_DAY) + 1
    if _whole(review_week, "Review week", 1) <= current_week:
        raise ValueError("The review week must be in the future")
    choice = "; ".join(f"{m.kind} {m.measure_id}" for m in measures)
    decision = record_decision(wf, "objectives", agent_id, choice, rationale, set_by, evidence=evidence)
    previous = wf.objectives_sheet(agent_id)
    sheet = ObjectivesSheet(agent_id, 1 if previous is None else previous.version + 1, purpose,
                            measures, set_by, review_week, decision.decision_id)
    wf.record("objectives_set", set_by, agent_id, **sheet.to_data())
    return wf.objectives_sheet(agent_id)


def validated(sheet, values):
    """Results must cover every measure on the sheet and nothing else; percentages run 0 to 100."""
    if not isinstance(values, dict):
        raise ValueError("Results must be given as a dictionary of measure id to amount")
    percent = {m.measure_id: m.percent for m in sheet.measures}
    unknown, missing = set(values) - set(percent), set(percent) - set(values)
    if unknown:
        raise ValueError(f"Unknown measures: {sorted(unknown)}")
    if missing:
        raise ValueError(f"Missing results for: {sorted(missing)}")
    return {key: _amount(value, f"result for {key}", percent[key]) for key, value in values.items()}


def compare(sheet, values, previous=None):
    """For each measure: the value, whether it is on the right side of its line, and whether
    it moved the wrong way since the previous period."""
    values = validated(sheet, values)
    previous = None if previous is None else validated(sheet, previous)
    rows = {}
    for m in sheet.measures:
        v = values[m.measure_id]
        met = v <= m.threshold if m.direction == AT_MOST else v >= m.threshold
        worse = previous is not None and (v > previous[m.measure_id]
                                          if m.direction == AT_MOST else v < previous[m.measure_id])
        rows[m.measure_id] = {"value": v, "met": met, "worse": worse}
    return rows


# LISTING 5.2 START
def check(sheet, values, previous=None):
    """Check one period's results against every measure on the sheet together."""
    rows = compare(sheet, values, previous)      # value, met and worse for each measure
    warnings, missed = [], {c: [] for c in MEASURE_CONSEQUENCES}
    for m in sheet.measures:
        row = rows[m.measure_id]
        if not row["met"]:
            missed[m.consequence].append(m.measure_id)
        if m.kind != TARGET and rows[m.balances]["met"] and (not row["met"] or row["worse"]):
            state = "is outside its limit" if not row["met"] else "got worse"
            warnings.append(f"{m.balances} met while {m.measure_id} {state}")
    return {"rows": rows, "warnings": warnings,
            "shortfalls": missed["record_shortfall"],
            "provisional": bool(missed["mark_provisional"]),
            "interventions": missed["require_intervention"],
            "blocked": bool(missed["block_release"])}
# LISTING 5.2 END


def latest_results(wf, agent_id):
    """Period to the latest recorded results for it. A correction replaces the original."""
    latest = {}
    for r in wf.results:
        if r["agent_id"] == agent_id:
            latest[r["period"]] = r
    return latest


def known_unsupported(wf, agent_id, period):
    """Every status a person has found unsupported for the period, listed one by one."""
    found = {}
    for s in wf.samples:
        if s["agent_id"] == agent_id and s["period"] == period:
            found.update({k: v for k, v in s["unsupported"].items()})
    return [{"status": k, "finding": found[k]} for k in sorted(found)]


def _record(wf, agent_id, period, values, person, event_type, **extra):
    sheet = wf.objectives_sheet(agent_id)
    if sheet is None:
        raise ValueError(f"{agent_id} has no objectives sheet")
    if person not in wf.people:
        raise ValueError(f"Unknown person: {person}")
    _whole(period, "Period", 1)
    latest = latest_results(wf, agent_id)
    if event_type == "results_recorded" and latest and period <= max(latest):
        state = "already recorded" if period in latest else "earlier than the last period recorded"
        raise ValueError(f"Period {period} is {state}; use correct_results to change it")
    earlier = [p for p, r in latest.items() if p < period and r["version"] == sheet.version]
    result = check(sheet, values, latest[max(earlier)]["values"] if earlier else None)
    result["unsupported"] = known_unsupported(wf, agent_id, period)
    wf.record(event_type, person, agent_id, period=period, version=sheet.version,
              values={k: str(r["value"]) for k, r in result["rows"].items()},
              met={k: r["met"] for k, r in result["rows"].items()},
              warnings=result["warnings"], provisional=result["provisional"],
              shortfalls=result["shortfalls"], interventions=result["interventions"],
              blocked=result["blocked"], unsupported=result["unsupported"], **extra)
    readers = {m.measure_id: m for m in sheet.measures}
    result["intervention_items"] = [_open_intervention(wf, agent_id, period, readers[mid], result["rows"][mid])
                                    for mid in result["interventions"]]
    return result


def record_results(wf, agent_id, period, values, recorded_by):
    """Record a new period's results under the current sheet, compared with the period before.
    A period already recorded, or earlier than the last one, is refused: use correct_results."""
    return _record(wf, agent_id, period, values, recorded_by, "results_recorded")


def correct_results(wf, agent_id, period, values, corrected_by, reason):
    """Replace a recorded period's results. The reason, the person and the old values are kept;
    later comparisons use the corrected values."""
    _text(reason, "Reason for the correction")
    latest = latest_results(wf, agent_id)
    if period not in latest:
        raise ValueError(f"No results recorded for period {period}; nothing to correct")
    return _record(wf, agent_id, period, values, corrected_by, "results_corrected",
                   corrected_by=corrected_by, reason=reason, replaces=dict(latest[period]["values"]))


def _open_intervention(wf, agent_id, period, m, row):
    """A breached limit becomes an item with a named owner: the measure's reader."""
    for i in wf.interventions.values():
        if (i["agent_id"], i["period"], i["measure_id"]) == (agent_id, period, m.measure_id):
            return i["intervention_id"]
    item_id = f"I{len(wf.interventions) + 1:03d}"
    wf.record("intervention_opened", "objectives check", item_id, intervention_id=item_id,
              agent_id=agent_id, period=period, measure_id=m.measure_id, owner=m.reader,
              value=str(row["value"]), threshold=str(m.threshold), opened_at=wf.clock.now)
    return item_id


def close_intervention(wf, item_id, decided_by, rationale, corrective_action):
    """Only a recorded management decision closes an intervention item."""
    item = wf.interventions.get(item_id)
    if item is None:
        raise ValueError(f"Unknown intervention item: {item_id}")
    if item["status"] != "open":
        raise ValueError(f"{item_id} is already closed")
    sheet = wf.objectives_sheet(item["agent_id"])
    if decided_by not in (item["owner"], sheet.set_by):
        raise ValueError("An intervention is closed by its owner or by the person who set the sheet")
    _text(corrective_action, "Corrective action")
    evidence = (f"{item['measure_id']} was {item['value']} against a limit of {item['threshold']} "
                f"in period {item['period']}",)
    decision = record_decision(wf, "intervention", item_id, corrective_action, rationale, decided_by,
                               evidence=evidence)
    wf.record("intervention_closed", decided_by, item_id, decision_id=decision.decision_id,
              closed_by=decided_by)
    return decision


def open_interventions(wf, agent_id):
    return [i for i in wf.interventions.values() if i["agent_id"] == agent_id and i["status"] == "open"]


def record_resolution(wf, item_id, person_id, resolution):
    """How a person cleared a stopped item. Recorded before the item is closed."""
    if item_id not in wf.items:
        raise ValueError(f"Unknown item: {item_id}")
    if person_id not in wf.people:
        raise ValueError(f"Unknown person: {person_id}")
    if resolution not in RESOLUTIONS:
        raise ValueError(f"Unknown resolution: {resolution}")
    if wf.items[item_id].cleared_at >= 0:
        raise ValueError("Item already cleared")
    wf.record("item_resolution", person_id, item_id, resolution=resolution, person_id=person_id)


def resolution_rate(wf, item_ids):
    """Percent of cleared items resolved with evidence, refused, or reported unresolved."""
    item_ids = list(item_ids)
    for item_id in item_ids:
        if item_id not in wf.items or wf.items[item_id].cleared_at < 0:
            raise ValueError(f"Not a cleared item: {item_id}")
    if not item_ids:
        return to_amount(100)
    sound = sum(1 for i in item_ids if wf.resolutions.get(i, "") not in ("", "word_only"))
    return to_amount(sound * 100) / len(item_ids)


def _readings(readings, label):
    """Status id to finding: empty text if the evidence supports the status."""
    if not isinstance(readings, dict):
        raise ValueError(f"The {label} must map each status read to its finding")
    for key, finding in readings.items():
        _text(key, f"Status id in the {label}")
        if not isinstance(finding, str) or (finding and not finding.strip()):
            raise ValueError(f"Finding for {key} must be text, empty if supported")
    return dict(readings)


def mark_material(wf, agent_id, period, status_ids, marked_by, reason):
    """Statuses that carry most consequence (for example, milestones in the steering pack)
    are read every period, in addition to the fixed-order sample."""
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id}")
    if marked_by not in wf.people:
        raise ValueError(f"Unknown person: {marked_by}")
    _whole(period, "Period", 1)
    _text(reason, "Reason")
    ids = list(status_ids)
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Material statuses must be a non-empty list without repeats")
    for status in ids:
        _text(status, "Status id")
    wf.record("material_marked", marked_by, agent_id, agent_id=agent_id, period=period,
              statuses=sorted(ids), reason=reason, marked_by=marked_by)


def material_for(wf, agent_id, period):
    return {s for m in wf.material if (m["agent_id"], m["period"]) == (agent_id, period)
            for s in m["statuses"]}


def sample(wf, agent_id, period, readings, sampled_by, material=None, minutes=0):
    """A person reads a fixed-order sample of the agent's output against its evidence, and
    every status marked material that the sample did not reach. Every unsupported status
    found is kept by name, whether or not the sample passes. The time spent is logged as
    verification effort. Returns the percent of the fixed-order sample that is supported."""
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id}")
    if sampled_by not in wf.people:
        raise ValueError(f"Unknown person: {sampled_by}")
    _whole(period, "Period", 1)
    _whole(minutes, "Minutes")
    readings = _readings(readings, "sample")
    material = _readings(material or {}, "material reading")
    if not readings:
        raise ValueError("A sample reads at least one status")
    if set(readings) & set(material):
        raise ValueError("A status is read once, in the sample or as material")
    required = material_for(wf, agent_id, period)
    if required - set(readings) - set(material):
        raise ValueError(f"Material statuses not read: {sorted(required - set(readings) - set(material))}")
    if set(material) - required:
        raise ValueError(f"Not marked material: {sorted(set(material) - required)}")
    supported = sum(1 for f in readings.values() if not f)
    found = [f for f in readings.values() if f]
    findings = {f: found.count(f) for f in sorted(set(found))}
    unsupported = {k: f for d in (readings, material) for k, f in d.items() if f}
    wf.record("evidence_sampled", sampled_by, agent_id, period=period, sampled=len(readings),
              supported=supported, sampled_by=sampled_by, findings=findings, readings=readings,
              material=material, unsupported=unsupported, minutes=minutes)
    if minutes:
        wf.record("effort_logged", sampled_by, agent_id, person_id=sampled_by, agent_id=agent_id,
                  category="verification", minutes=minutes, at=wf.clock.now,
                  note=f"evidence sample, period {period}")
    return to_amount(supported * 100) / len(readings)
