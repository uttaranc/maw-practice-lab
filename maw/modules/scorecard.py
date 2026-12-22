"""Chapter 6: the agent performance review.

The review asks two questions and keeps them apart. Is the agent performing well? Is the
team performing better because of the agent? A scorecard holds four dimensions side by
side: the agent's own performance, the human effort around it, the team's end-to-end
results and the business outcomes. They are never added up, weighted or averaged into a
single score, because a good number in one dimension must not hide a bad one in another.
"""
from decimal import Decimal

from ..core.decisions import record_decision
from ..core.validation import to_amount
from . import mandate
from .exceptions import out_of_hours_minutes

# LISTING 6.1 START
# The four dimensions of the review. Each is read on its own; none is added to another.
DIMENSIONS = {
    "agent": ("units", "completed", "accepted_first_review", "on_time", "exceptions",
              "errors_found_later"),
    "effort": ("checking", "correction", "coordination", "administration"),
    "team": ("delivered", "no_later_errors", "correct_after_remediation", "remediation",
             "cycle_minutes", "cycle_measure"),
    "outcomes": ("measure", "status", "value", "unit", "source", "reported_by",
                 "confirmed"),
}
# An outcome not yet measured has no value. It names an owner and the week it is due.
NOT_YET = ("measure", "status", "unit", "source", "owner", "expected_week")
# Human effort is read from the categories people log, in these four kinds.
# Sampling a period's output is logged as verification, so it counts as checking.
EFFORT_KINDS = {"verification": "checking", "rework": "correction",
                "exception": "coordination", "coordination": "coordination",
                "administration": "administration"}
# LISTING 6.1 END

REVIEW_CHOICES = ("keep", "adjust", "restrict", "retire")
STATUS_FOR_CHOICE = {"restrict": "restricted", "retire": "retired"}
OUTCOME_UNITS = ("count", "percent", "minutes", "text")
OUTCOME_STATUSES = ("measured", "not yet measured")
# Optional team fields: the weekly cycle, and a separate exception-resolution measure
# with an earlier period to compare it with.
TEAM_OPTIONAL = ("cycle_by_week", "exception_resolution_minutes",
                 "exception_resolution_before_minutes", "before_period")
TEAM_BEFORE = ("exception_resolution_before_minutes", "before_period")
# One person doing more than two thirds of the checking is flagged. Kellbrook's fictional
# choice for this laboratory, not a recommended standard.
CONCENTRATION = Decimal(2) / Decimal(3)


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be non-empty text")
    return value


def _count(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a whole number of at least 0")
    return value


def _amount(value, label, percent=False):
    amount = to_amount(value)
    if amount is None or (percent and amount > 100):
        raise ValueError(f"Invalid {label}: {value!r}" + (" (0 to 100)" if percent else ""))
    return amount


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a known person: {person!r}")
    return person


def _texts(values, label):
    values = (values,) if isinstance(values, str) else tuple(values)
    return tuple(_text(v, label) for v in values)


def _exact(values, keys, label, optional=()):
    if not isinstance(values, dict):
        raise ValueError(f"{label} must be a dictionary")
    unknown = set(values) - set(keys) - set(optional)
    missing = set(keys) - set(values)
    if unknown or missing:
        raise ValueError(f"{label}: unknown {sorted(unknown)}, missing {sorted(missing)}")


def _agent(values):
    _exact(values, DIMENSIONS["agent"], "Agent performance")
    v = {k: _count(values[k], f"Agent {k}") for k in DIMENSIONS["agent"]}
    if v["completed"] > v["units"]:
        raise ValueError("More units completed than were asked for")
    if v["accepted_first_review"] > v["completed"] or v["on_time"] > v["completed"]:
        raise ValueError("Accepted and on-time units cannot exceed completed units")
    return v


def _remediation(wf, rows):
    """Each correction after acceptance: when, by whom, who found it and the minutes it took."""
    out = []
    for r in rows:
        _exact(r, ("when", "by", "found_by", "minutes"), "Remediation")
        if type(r["when"]) is not int or r["when"] < 0:
            raise ValueError("Remediation time must be a whole number of minutes")
        out.append({"when": r["when"], "by": _person(wf, r["by"], "Remediation by"),
                    "found_by": _person(wf, r["found_by"], "Remediation found by"),
                    "minutes": _count(r["minutes"], "Remediation minutes")})
    return out


def _team(wf, values):
    keys = DIMENSIONS["team"]
    _exact(values, keys, "Team performance", optional=TEAM_OPTIONAL)
    v = {"delivered": _count(values["delivered"], "Delivered"),
         "no_later_errors": _count(values["no_later_errors"], "No later errors"),
         "correct_after_remediation": _count(values["correct_after_remediation"],
                                             "Correct after remediation"),
         "remediation": _remediation(wf, values["remediation"]),
         "cycle_minutes": str(_amount(values["cycle_minutes"], "cycle time")),
         "cycle_measure": _text(values["cycle_measure"], "Cycle measure")}
    if not v["no_later_errors"] <= v["correct_after_remediation"] <= v["delivered"]:
        raise ValueError("Need no later errors <= correct after remediation <= delivered")
    if v["correct_after_remediation"] - v["no_later_errors"] > len(v["remediation"]):
        raise ValueError("Each unit corrected after acceptance needs a remediation record")
    if "cycle_by_week" in values:
        v["cycle_by_week"] = [str(_amount(x, "weekly cycle time")) for x in values["cycle_by_week"]]
    if any(k in values for k in TEAM_BEFORE) and "exception_resolution_minutes" not in values:
        raise ValueError("A comparison needs the exception-resolution time it compares")
    if "exception_resolution_minutes" in values:
        v["exception_resolution_minutes"] = str(_amount(values["exception_resolution_minutes"],
                                                        "exception resolution time"))
    if any(k in values for k in TEAM_BEFORE):
        if not all(k in values for k in TEAM_BEFORE):
            raise ValueError("A comparison needs both the earlier time and its period")
        v["exception_resolution_before_minutes"] = str(_amount(
            values["exception_resolution_before_minutes"], "earlier exception resolution time"))
        v["before_period"] = _text(values["before_period"], "Earlier period")
    return v


def _value(unit, value):
    if unit == "count":
        return _count(value, "Outcome value")
    if unit == "text":
        return _text(value, "Outcome value")
    return str(_amount(value, "outcome value", percent=unit == "percent"))


def _outcome(wf, values):
    status = values.get("status") if isinstance(values, dict) else None
    if status not in OUTCOME_STATUSES:
        raise ValueError(f"Outcome status must be one of {OUTCOME_STATUSES}: {status!r}")
    _exact(values, NOT_YET if status == "not yet measured" else DIMENSIONS["outcomes"],
           f"Business outcome ({status})")
    unit = values["unit"]
    if unit not in OUTCOME_UNITS:
        raise ValueError(f"Unknown unit: {unit!r}")
    row = {"measure": _text(values["measure"], "Outcome measure"), "status": status, "unit": unit,
           "source": _text(values["source"], "Outcome source")}
    if status == "not yet measured":
        week = values["expected_week"]
        if type(week) is not int or week < 1:
            raise ValueError("An outcome not yet measured needs the week it will be measured")
        return dict(row, owner=_person(wf, values["owner"], "Outcome owner"), expected_week=week)
    if type(values["confirmed"]) is not bool:
        raise ValueError("confirmed must be True or False")
    return dict(row, value=_value(unit, values["value"]), confirmed=values["confirmed"],
                reported_by=_person(wf, values["reported_by"], "Outcome reporter"))


def effort_from_record(wf, agent_id, start, end):
    """Every minute people logged for the agent in [start, end), by person and by kind,
    with the minutes that fell outside working hours. Nothing is estimated."""
    rows = {}

    def add(person, category, minutes, at):
        kind = EFFORT_KINDS.get(category)
        if kind is None:
            raise ValueError(f"Effort category not read by the review: {category}")
        row = rows.setdefault(person, dict({k: 0 for k in DIMENSIONS["effort"]}, out_of_hours=0))
        row[kind] += minutes
        row["out_of_hours"] += out_of_hours_minutes(at, minutes)
    for e in wf.efforts:
        if e.agent_id == agent_id and start <= e.at < end:
            add(e.person_id, e.category, e.minutes, e.at)
    return {p: rows[p] for p in sorted(rows)}


def in_force(wf, agent_id, when):
    """The mandate version and objectives sheet version in force at a moment, from the record."""
    mandate_version, sheet_version = 0, 0
    for e in wf.log:
        if e.time > when:
            break
        if e.subject == agent_id and e.type == "mandate_issued":
            mandate_version = e.data["version"]
        if e.subject == agent_id and e.type == "objectives_set":
            sheet_version = e.data["version"]
    return mandate_version, sheet_version


def segments(wf, agent_id, start, end):
    """Split [start, end) wherever a new mandate or objectives sheet took effect."""
    cuts = sorted({e.time for e in wf.log if e.subject == agent_id and start < e.time < end
                   and e.type in ("mandate_issued", "objectives_set")})
    bounds = [start] + cuts + [end]
    return [(lo, hi) + in_force(wf, agent_id, lo) for lo, hi in zip(bounds, bounds[1:])]


def _results(rows):
    return {"sheet_periods": sorted({r["period"] for r in rows}),
            "sheet_versions": sorted({r["version"] for r in rows}),
            "sheet_all_met": all(all(r["met"].values()) for r in rows) if rows else None,
            "provisional": sum(1 for r in rows if r["provisional"]),
            "shortfalls": sum(1 for r in rows if r["shortfalls"])}


def _open_at(i, when):
    return i["opened_at"] < when and (i["closed_at"] < 0 or i["closed_at"] >= when)


def basis(wf, agent_id, start, end):
    """What the period is measured against, segment by segment, and how the agent did.
    Every result in the period is kept, whichever sheet version it was read against."""
    mine = [r for r in wf.results if r["agent_id"] == agent_id and start <= r["time"] < end]
    parts = []
    for lo, hi, mandate_version, sheet_version in segments(wf, agent_id, start, end):
        rows = [r for r in mine if lo <= r["time"] < hi]
        parts.append(dict({"start": lo, "end": hi, "mandate_version": mandate_version,
                           "sheet_version": sheet_version}, **_results(rows)))
    one = len(parts) == 1
    requests = [r for r in wf.requests.values() if r.agent_id == agent_id and start <= r.submitted_at < end]
    blocked = set(wf.blocked_attempts(agent_id))
    held = [i for i in wf.interventions.values() if i["agent_id"] == agent_id]
    return dict({
        "consistent": one,
        "mandate_version": parts[0]["mandate_version"] if one else None,
        "sheet_version": parts[0]["sheet_version"] if one else None,
        "segments": parts,
        "blocked_attempts": sum(1 for r in requests if r.request_id in blocked),
        "breaches": sum(1 for b in wf.breaches if b["agent_id"] == agent_id and start <= b["time"] < end),
        "disclosures": sum(1 for d in wf.disclosures if d["agent_id"] == agent_id and start <= d["time"] < end),
        "interventions_open_at_end": sum(1 for i in held if _open_at(i, end)),
        "interventions_open_now": sum(1 for i in held if i["status"] == "open"),
    }, **_results(mine))


def capacity(wf, agent_id, start, end, planned):
    """Each person's planned minutes for agent work in [start, end) against the minutes
    they logged: for this agent, and for all agents together. It fits if all agents fit."""
    rows = effort_from_record(wf, agent_id, start, end)
    if set(rows) - set(planned):
        raise ValueError(f"No planned minutes for {sorted(set(rows) - set(planned))}")
    out = {}
    for person in rows:
        every = sum(e.minutes for e in wf.efforts if e.person_id == person and e.agent_id
                    and start <= e.at < end)
        this = sum(rows[person][k] for k in DIMENSIONS["effort"])
        plan = _count(planned[person], f"Planned minutes for {person}")
        out[person] = {"planned": plan, "this_agent": this, "all_agents": every, "fits": every <= plan}
    return out


def record_scorecard(wf, agent_id, period, start, end, agent, team, outcomes, prepared_by,
                     correction="", planned=None, planned_assumption=""):
    """Record one period's scorecard. Effort and the basis are read from the record itself.
    A period already recorded is refused unless an explicit correction reason is given.
    Planned minutes, if given, need the assumption they rest on."""
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id}")
    _text(period, "Period")
    _person(wf, prepared_by, "The person preparing the scorecard")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= wf.clock.now:
        raise ValueError("The period must be a finished stretch of time")
    exists = (agent_id, period) in wf.scorecards
    if exists and not correction:
        raise ValueError(f"Period {period} already has a scorecard; give a correction reason")
    if correction and not exists:
        raise ValueError(f"No scorecard for period {period}; nothing to correct")
    if correction:
        _text(correction, "Correction reason")
    outcomes = tuple(outcomes)
    if not outcomes:
        raise ValueError("A scorecard needs at least one business outcome, measured or not yet")
    data = {"period": period, "start": start, "end": end, "prepared_by": prepared_by,
            "agent": _agent(agent), "effort": effort_from_record(wf, agent_id, start, end),
            "team": _team(wf, team), "outcomes": [_outcome(wf, o) for o in outcomes],
            "basis": basis(wf, agent_id, start, end)}
    if planned is not None:
        data["capacity"] = {"assumption": _text(planned_assumption, "Planning assumption"),
                            "people": capacity(wf, agent_id, start, end, dict(planned))}
    if correction:
        data["correction"] = correction
        data["replaces"] = dict(wf.scorecards[(agent_id, period)])
    event = "scorecard_corrected" if correction else "scorecard_recorded"
    wf.record(event, prepared_by, agent_id, **data)
    return wf.scorecards[(agent_id, period)]


def checking_share(card):
    """Each person's share of the checking, as exact fractions. Read, never combined."""
    rows = card["effort"]
    total = sum(r["checking"] for r in rows.values())
    return {p: Decimal(r["checking"]) / total for p, r in rows.items() if r["checking"]} if total else {}


def signals(card):
    """What the reviewer should look at, dimension by dimension. Signals are listed, not scored."""
    a, t, b = card["agent"], card["team"], card["basis"]
    found = []
    if a["exceptions"]:
        found.append(("agent", f"{a['exceptions']} exceptions: check where their causes lay"))
    if a["errors_found_later"]:
        found.append(("agent", f"{a['errors_found_later']} errors found after acceptance"))
    for person, share in checking_share(card).items():
        if share > CONCENTRATION:
            found.append(("effort", f"{person} did {round(share * 100)} percent of the checking"))
    for person, row in card["effort"].items():
        if row["out_of_hours"]:
            found.append(("effort", f"{person}: {row['out_of_hours']} minutes outside working hours"))
    for person, row in card.get("capacity", {}).get("people", {}).items():
        if not row["fits"]:
            found.append(("effort", f"{person}: {row['all_agents']} minutes of agent work against "
                                    f"{row['planned']} planned"))
    if t["no_later_errors"] < t["delivered"]:
        found.append(("team", f"{t['delivered'] - t['no_later_errors']} deliveries needed later correction"))
    if t["correct_after_remediation"] < t["delivered"]:
        found.append(("team", f"{t['delivered'] - t['correct_after_remediation']} deliveries still not correct"))
    parts = b.get("segments", [b])
    if not b.get("consistent", True):
        found.append(("basis", "The mandate or objectives sheet changed in the period: read each segment"))
    if all(not x["sheet_version"] for x in parts):
        found.append(("basis", "No objectives sheet in force: no balancing measure or limit was read"))
    elif any(not x["sheet_version"] for x in parts):
        found.append(("basis", "No objectives sheet in force for part of the period"))
    if b["breaches"] or b["disclosures"]:
        found.append(("basis", "Breach or disclosure in the period: consider restricting the agent"))
    for o in card["outcomes"]:
        if o.get("status") == "not yet measured":
            found.append(("outcomes", f"{o['measure']}: not yet measured; {o['owner']} by Week {o['expected_week']}"))
        elif not o["confirmed"]:
            found.append(("outcomes", f"{o['measure']}: not yet confirmed by {o['source']}"))
    return found


def check_transition(wf, agent_id, status, evidence):
    """Raise if the review's change of status could not be made. Nothing is recorded."""
    agent = wf.agents[agent_id]
    if agent.status == "retired":
        raise ValueError("A retired agent cannot be brought back or reviewed again")
    if status == "restricted" and agent.mandate_version == 0:
        raise ValueError("An agent cannot operate without a mandate")
    if status == "restricted" and agent.status == "suspended" and not evidence:
        raise ValueError("Reinstatement needs evidence beyond the scorecard")


# LISTING 6.2 START
def review(wf, agent_id, period, choice, decided_by, rationale, evidence, conditions=""):
    """The accountable owner decides what happens next, on the scorecard's evidence.
    A change of status is checked first: nothing is recorded unless it can be made."""
    if (agent_id, period) not in wf.scorecards:
        raise ValueError(f"No scorecard for {agent_id}, period {period}")
    if choice not in REVIEW_CHOICES:
        raise ValueError(f"Unknown review choice: {choice}")
    if decided_by != wf.agents[agent_id].owner:
        raise PermissionError("Only the accountable owner decides the review")
    if any(r["period"] == period for r in wf.reviews if r["agent_id"] == agent_id):
        raise ValueError(f"Period {period} has already been reviewed")
    given, status = _texts(evidence, "Evidence"), STATUS_FOR_CHOICE.get(choice, "")
    check_transition(wf, agent_id, status, given)
    evidence = (f"Scorecard: {agent_id}, {period}",) + given
    decision = record_decision(wf, "agent_review", agent_id, choice, rationale,
                               decided_by, evidence, conditions)
    wf.record("review_recorded", decided_by, agent_id, period=period, choice=choice,
              status=status, decision_id=decision.decision_id)
    if status:                           # restrict or retire: earlier approvals lapse
        mandate.change_status(wf, agent_id, status, decided_by, rationale, evidence)
    return decision
# LISTING 6.2 END


def attribute(wf, item_id, source, upstream, attributed_by):
    """Record where a stopped item's cause lay: with the agent, or upstream of it."""
    if item_id not in wf.items:
        raise ValueError(f"Unknown item: {item_id}")
    _text(source, "Source")
    if type(upstream) is not bool:
        raise ValueError("upstream must be True or False")
    _person(wf, attributed_by, "The person attributing the item")
    wf.record("item_attributed", attributed_by, item_id, source=source, upstream=upstream,
              attributed_by=attributed_by)


def causes(wf, agent_id, start, end):
    """Stopped items opened in [start, end), counted by where their cause lay."""
    counts = {}
    for item in wf.items.values():
        if item.agent_id == agent_id and start <= item.opened_at < end:
            source = wf.attributions.get(item.item_id, {}).get("source", "not attributed")
            counts[source] = counts.get(source, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
