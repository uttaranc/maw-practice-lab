"""Chapter 15: your first 90 days as an agentic manager. A bounded test, not a rollout.

A team's first 90 days with its agents is a test that ends in a recorded decision. This module
holds the general mechanism the Chapter 15 laboratory needs, built only from earlier modules:

- the order in which an agent is brought in (C15-01): a manual baseline; objectives with
  balancing measures and limits; the evidence that would justify scaling, adjusting or
  stopping, written before any evidence exists; onboarding with a passing test; and only then
  activation, which is refused while any earlier step is missing. Day 30 is the first
  checkpoint that reads those lines, not the deadline for writing them;
- the lines written before the evidence are never rewritten (C15-05): a change is a new
  criterion with its own date, reported beside the original and never used to judge the pilot
  after the fact;
- allocations checked against recorded capacity, and every measured overload classified
  (C15-03): knowingly approved, an adverse finding corrected promptly, or left to recur;
- branching from a frozen record by replay, so every option runs from the same record;
- the day-90 reading: which decisions the evidence supports, read from existing checks only;
- the day-90 decision: a bounded extension is refused unless it names one unanswered question,
  an owner, a fixed review date and what would settle it, inside the existing safety and
  capacity limits; a stop is carried out only through the retirement safeguard (Chapter 14);
- the decision-quality score, which reads the record and writes nothing, and never reads how
  much was adopted.

Nothing here writes a new kind of event: every entry is an ordinary recorded decision. Agents
are never staff; people stay accountable for every decision recorded here.
"""
import hashlib
from decimal import ROUND_HALF_UP, Decimal

from ..core import safeguard
from ..core.clock import describe
from ..core.decisions import record_decision
from ..core.model import STOP_REASONS
from ..core.workforce import Workforce
from . import incidents, mandate, objectives, portfolio, review
from .exceptions import out_of_hours_minutes

# ----- C15-01: the order in which an agent is brought in ----------------------------------
BASELINE = "pilot_baseline"
OBJECTIVES = "pilot_objectives"
CRITERION = "pilot_criterion"
ONBOARDING = "pilot_onboarding"
ACTIVATION = "pilot_activation"
SEQUENCE = (BASELINE, OBJECTIVES, CRITERION, ONBOARDING)
# C15-09: a work-quality test of the agent's work on a sample already done by hand, distinct
# from the Manager's Test Pack, which tests authority. Onboarding needs both, passing, for the
# current mandate; readiness for activation is every step of the sequence on the record.
WORK_TEST = "pilot_work_test"
STEP_NAMES = {
    BASELINE: "a manual baseline of the work, timed by hand",
    OBJECTIVES: "objectives with balancing measures and limits",
    CRITERION: "the evidence required to scale, adjust or stop, written before any evidence",
    ONBOARDING: "onboarding: mandate, passing test, named owner, queue owner and inventory",
}
# C15-03: capacity.
OVER_APPROVAL = "over_capacity_approval"
CORRECTION = "overload_correction"
# C15-05 and the day-90 decision.
PREFERENCE = "stated_preference"
PRACTICE_CHANGE = "practice_change"
DAY90 = "day90_decision"
ROLE_DUTY = "role_duty"
# What a criterion line says the evidence must show: every "scale" line must hold for scaling
# to be supported; any "stop" line, with every "stop_requires" line holding, supports a stop.
# C15-06: a "hold" line that holds blocks scaling and keeping until it is resolved (a limit
# breach unresolved at day 90, or an incident open); a "restrict" line that holds leaves only
# restricting or retiring, whatever the economics (a breach that needs immediate restriction).
ROLES = ("scale", "stop", "stop_requires", "hold", "restrict")
READINGS = ("net_share", "quality_missed", "unresolved", "out_of_hours_weeks_last4",
            "within_capacity_last4", "scaled_load_fits", "outcome_measured",
            "open_incidents", "practice_weeks_lost", "manual_fits", "immediate")
# C15-06: how each limit breach reads at day 90 (breaches()).
HISTORICAL, UNRESOLVED, IMMEDIATE = "historical", "unresolved", "immediate"
BREACH_CLASSES = (HISTORICAL, UNRESOLVED, IMMEDIATE)
IMMEDIATE_INCIDENTS = ("breach",)       # Chapter 8: an action taken outside the mandate
OPS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b,
       ">": lambda a, b: a > b, "==": lambda a, b: a == b}
# The day-90 choices for one agent, and the family each belongs to (Chapter 6's four review
# choices sit inside adjust; retire is a stop of that agent).
AGENT_CHOICES = ("scale", "keep", "adjust", "restrict", "retire", "extend")
FAMILY = {"scale": "scale", "keep": "adjust", "adjust": "adjust", "restrict": "adjust",
          "retire": "stop", "extend": "extend"}
DECISIONS = ("scale", "adjust", "stop")
MAX_EXTENSION_WEEKS = 13
NEXT_REVIEW_WEEKS = 13


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a named, known person: {person!r}")
    return person


def _named(wf, person, label):
    """A named person: a group recorded as a person (role "Team") is not one."""
    _person(wf, person, label)
    if wf.people[person].role == "Team":
        raise ValueError(f"{label} must be a named person, not a group: {person!r}")
    return person


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be written down")
    return value.strip()


def _kind(wf, kind, subject=None):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == kind and (subject is None or d.subject == subject)]


line, lines = safeguard.line, safeguard.lines
week_of = portfolio.week_of


def _agent(wf, agent_id):
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    return wf.agents[agent_id]


def branch(wf):
    """A copy of the record, replayed from its events: every option runs from the same record,
    and nothing done on the copy touches the original."""
    copy = Workforce.replay(wf.log)
    copy.clock.set(max(wf.clock.now, copy.clock.now))
    copy.storyline = wf.storyline
    return copy


def log_hash(wf):
    return hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest()


def steps(wf, agent_id):
    """The latest record of each step for the agent, in SEQUENCE order (None where missing)."""
    out = {}
    for kind in SEQUENCE:
        found = _kind(wf, kind, agent_id)
        out[kind] = found[-1] if found else None
    return out


def _requires(wf, agent_id, kind):
    """Refuse a step while any earlier step is missing (C15-01)."""
    have = steps(wf, agent_id)
    missing = [STEP_NAMES[k] for k in SEQUENCE[:SEQUENCE.index(kind)] if have[k] is None]
    if missing:
        raise PermissionError(f"{agent_id}: record {'; then '.join(missing)} first (C15-01)")


def _evidence_since(wf, agent_id, since):
    """Anything the agent did, or anyone did around it, after a moment: evidence."""
    runs = [r for r in wf.requests.values() if r.agent_id == agent_id and r.submitted_at > since]
    work = [e for e in wf.efforts if e.agent_id == agent_id and e.at > since]
    return runs, work


def record_baseline(wf, agent_id, task_ids, recorded_by):
    """Step 1: the work the agent would take, timed by hand (Chapter 2's Baseline Timing
    Sheet). Each task needs at least two timings in the record."""
    _agent(wf, agent_id)
    _named(wf, recorded_by, "Recorded by")
    task_ids = list(task_ids)
    if not task_ids:
        raise ValueError("Name the task or tasks the agent would take")
    rows = []
    for t in task_ids:
        task = wf.tasks.get(t)
        if task is None:
            raise ValueError(f"Unknown task: {t!r}")
        if task.timings < 2:
            raise PermissionError(f"{t}: timed {task.timings} times by hand; a baseline needs "
                                  "at least two timings (Chapter 2)")
        rows += [f"Task: {t}", f"Baseline {t}: {task.baseline_minutes:.1f} min from "
                 f"{task.timings} timings, {task.weekly_volume} a week"]
    return record_decision(wf, BASELINE, agent_id, f"Manual baseline for {agent_id}",
                           "Time the work by hand before any agent runs", recorded_by, rows)


def record_objectives(wf, agent_id, recorded_by):
    """Step 2: the agent's current objectives sheet holds a target, at least one balancing
    measure and at least one limit (Chapter 5)."""
    _requires(wf, agent_id, OBJECTIVES)
    sheet = wf.objectives_sheet(agent_id)
    if sheet is None:
        raise PermissionError(f"{agent_id}: no objectives sheet")
    kinds = {m.kind for m in sheet.measures}
    gap = [k for k in ("balancing", "limit") if k not in kinds]
    if gap:
        raise PermissionError(f"{agent_id}: objectives sheet version {sheet.version} has no "
                              f"{' and no '.join(gap)} measure; a single target is not enough "
                              "(C15-01)")
    return record_decision(wf, OBJECTIVES, agent_id, f"Objectives sheet version "
                           f"{sheet.version} for {agent_id}", "Paired measures and a limit "
                           "before the agent runs", _named(wf, recorded_by, "Recorded by"),
                           [f"Sheet version: {sheet.version}"] +
                           [f"Measure: {m.measure_id} ({m.kind}, {m.direction} {m.threshold}, "
                            f"reader {m.reader})" for m in sheet.measures])


def _criterion_lines(cid, agent_id, role, key, op, threshold, text, day90_week):
    return [f"Criterion: {cid}", f"Agent: {agent_id}", f"Role: {role}", f"Reads: {key}",
            f"Test: {op} {threshold}", f"Day-90 week: {day90_week}", f"Line: {text}"]


def _check_line(x):
    role, key, op = x.get("role"), x.get("reads"), x.get("op")
    if role not in ROLES:
        raise ValueError(f"A line's role is one of {', '.join(ROLES)}: {role!r}")
    if key not in READINGS:
        raise ValueError(f"A line reads one of the existing checks: {key!r}")
    if op not in OPS:
        raise ValueError(f"Unknown comparison: {op!r}")
    _text(x.get("text"), "The line")


def record_criteria(wf, agent_id, criteria, recorded_by, day90_week):
    """Step 3: what Hana will need to see at day 90 to scale, to adjust or to stop, written
    before any evidence exists. Each line reads an existing check against a threshold. At
    least one line supports scaling and one supports stopping; adjusting is what the evidence
    supports when neither holds. Once written, a line is never changed (C15-05)."""
    _requires(wf, agent_id, CRITERION)
    _named(wf, recorded_by, "Recorded by")
    criteria = list(criteria)
    for x in criteria:
        _check_line(x)
    roles = {x["role"] for x in criteria}
    if not {"scale", "stop"} <= roles:
        raise ValueError("Write what would justify scaling and what would justify stopping")
    base = steps(wf, agent_id)[BASELINE]
    runs, work = _evidence_since(wf, agent_id, base.decided_at)
    if runs or work:
        raise PermissionError(f"{agent_id}: evidence already exists ({len(runs)} runs, "
                              f"{len(work)} effort entries); the day-90 lines are written "
                              "before any evidence (C15-01)")
    made = []
    for x in criteria:
        cid = f"C{len(_kind(wf, CRITERION)) + 1:03d}"
        made.append(record_decision(
            wf, CRITERION, agent_id, x["text"].strip(), "Written before any evidence; not "
            "rewritten afterwards", recorded_by,
            _criterion_lines(cid, agent_id, x["role"], x["reads"], x["op"], x["threshold"],
                             x["text"].strip(), day90_week) +
            ["Written before any evidence: yes"]))
    return made


def revise_criterion(wf, criterion_id, text, op, threshold, decided_by, reason):
    """C15-05: a change to a line is a new criterion with its own date, never a rewrite. If
    any evidence exists when it is recorded, it is reported beside the original and does not
    judge the pilot: the day-90 reading uses the lines written before the evidence."""
    old = [d for d in _kind(wf, CRITERION) if line(d, "Criterion") == criterion_id]
    if not old:
        raise ValueError(f"Unknown criterion: {criterion_id!r}")
    o = old[0]
    agent_id, key, role = o.subject, line(o, "Reads"), line(o, "Role")
    _check_line({"role": role, "reads": key, "op": op, "text": text})
    first = _kind(wf, BASELINE, agent_id)[0].decided_at
    runs, work = _evidence_since(wf, agent_id, first)
    after = bool(runs or work)
    cid = f"C{len(_kind(wf, CRITERION)) + 1:03d}"
    return record_decision(
        wf, CRITERION, agent_id, _text(text, "The line"), _text(reason, "The reason"),
        _named(wf, decided_by, "Decided by"),
        _criterion_lines(cid, agent_id, role, key, op, threshold, text.strip(),
                         line(o, "Day-90 week")) +
        [f"Supersedes: {criterion_id} (kept unchanged on the record)",
         "Written before any evidence: " + ("no: evidence existed, so this line is reported "
                                            "beside the original and does not judge the pilot"
                                            if after else "yes")])


def criteria(wf, agent_id, judged=True):
    """The lines for an agent. judged=True: the lines the day-90 reading uses, written before
    any evidence (a pre-evidence revision supersedes its original). judged=False: every line
    on the record, including any written later, each with its date."""
    rows = []
    for d in _kind(wf, CRITERION, agent_id):
        rows.append({"id": line(d, "Criterion"), "role": line(d, "Role"),
                     "reads": line(d, "Reads"), "op": line(d, "Test").split(" ")[0],
                     "threshold": line(d, "Test").split(" ", 1)[1], "text": d.choice,
                     "written": describe(d.decided_at), "decision_id": d.decision_id,
                     "before_evidence": line(d, "Written before any evidence") == "yes",
                     "supersedes": line(d, "Supersedes").split(" ")[0]})
    if not judged:
        return rows
    gone = {r["supersedes"] for r in rows if r["before_evidence"] and r["supersedes"]}
    return [r for r in rows if r["before_evidence"] and r["id"] not in gone]


def record_work_test(wf, agent_id, cases, run_by, against):
    """C15-09: the work-quality test. The Manager's Test Pack (Chapter 4) tests authority: the
    permitted work allowed, the forbidden refused. This tests the work itself, on a sample of
    work already done by hand, checked against the hand result. Recorded after the day-90
    lines and before onboarding, which needs it passing for the current mandate."""
    _requires(wf, agent_id, ONBOARDING)
    _named(wf, run_by, "Run by")
    m = wf.mandate(agent_id)
    if m is None:
        raise PermissionError(f"{agent_id}: no mandate to test the work under")
    cases = dict(cases)
    if not cases:
        raise ValueError("A work test has at least one case of real work")
    for name, ok in cases.items():
        _text(name, "A case")
        if not isinstance(ok, bool):
            raise ValueError(f"{name}: a case passes or fails")
    passed = sum(1 for ok in cases.values() if ok)
    return record_decision(
        wf, WORK_TEST, agent_id, f"Work test for {agent_id}: {passed} of {len(cases)}",
        "The work itself, on a sample already done by hand; the authority tests are separate",
        run_by, [f"Mandate version: {m.version}",
                 f"Against: {_text(against, 'What the work is checked against')}",
                 f"Passed: {passed} of {len(cases)}"] +
        [f"Case: {k}: {'pass' if ok else 'fail'}" for k, ok in cases.items()])


def work_test(wf, agent_id):
    """The latest work-quality test of the agent's current mandate, or None."""
    m = wf.mandate(agent_id)
    found = [d for d in _kind(wf, WORK_TEST, agent_id)
             if m is not None and line(d, "Mandate version") == str(m.version)]
    return found[-1] if found else None


def onboard(wf, agent_id, decided_by, week):
    """Step 4: the Agent Onboarding Checklist (Chapter 4), read from the record: a mandate, a
    passing test of that mandate, a named owner, a named reviewer whose capacity is recorded
    for the week, a named owner for every kind of stopped item, and an inventory entry."""
    _requires(wf, agent_id, ONBOARDING)
    a, m = _agent(wf, agent_id), wf.mandate(agent_id)
    gaps = []
    if m is None:
        gaps.append("no mandate")
    runs = [t for t in wf.test_runs if t["agent_id"] == agent_id and m is not None
            and t["mandate_version"] == m.version]
    if not runs or not runs[-1]["cases"] or runs[-1]["passed"] != runs[-1]["cases"]:
        gaps.append("no passing test of the current mandate")
    for who, label in ((a.owner, "owner"), (a.reviewer, "reviewer")):
        if not who or who not in wf.people or wf.people[who].role == "Team":
            gaps.append(f"no named {label} (a group is not a named person)")
    if a.reviewer in wf.people and portfolio.capacity_of(wf, a.reviewer, week)[0] is None:
        gaps.append(f"the reviewer's capacity is not recorded for Week {week}")
    work = work_test(wf, agent_id)
    done = line(work, "Passed").split(" of ") if work else None
    if not done or done[0] != done[1]:
        gaps.append("no passing work-quality test of the current mandate")
    routes = wf.routing.get(agent_id, {})
    unrouted = [r for r in STOP_REASONS if routes.get(r) not in wf.people
                or wf.people[routes[r]].role == "Team"]
    if unrouted:
        gaps.append(f"no named queue owner for {', '.join(unrouted)}")
    e = portfolio.entry(wf, agent_id)
    if e is None or not e["team"]:
        gaps.append("no inventory entry")
    if gaps:
        raise PermissionError(f"{agent_id} cannot be onboarded: {'; '.join(gaps)}")
    return record_decision(
        wf, ONBOARDING, agent_id, f"Onboarding checklist complete for {agent_id}",
        "No agent runs without a mandate, a passing test, an owner and a queue owner",
        _named(wf, decided_by, "Decided by"),
        [f"Mandate version: {m.version}", f"Test: {runs[-1]['passed']} of {runs[-1]['cases']}",
         f"Work test: {line(work, 'Passed')} ({work.decision_id})", f"Owner: {a.owner}", f"Reviewer: {a.reviewer}", f"Team: {e['team']}"] +
        [f"Queue owner: {r} to {routes[r]}" for r in STOP_REASONS])


def activate(wf, agent_id, decided_by, rationale, first_cycle=""):
    """Step 5: activation, only when every earlier step is on the record in order and the
    onboarding still holds (same mandate version, still passing). A restricted agent resumes
    through Chapter 8's restoration safeguard as well (mandate.change_status). C15-09: the
    first measured cycle, when given, is the next eligible production cycle after activation,
    recorded with it; nothing before it is measured as the agent's work."""
    have = steps(wf, agent_id)
    missing = [STEP_NAMES[k] for k in SEQUENCE if have[k] is None]
    if missing:
        raise PermissionError(f"{agent_id} cannot be activated: missing {'; '.join(missing)} "
                              "(C15-01)")
    ids = [have[k].decision_id for k in SEQUENCE]
    if ids != sorted(ids):
        raise PermissionError(f"{agent_id} cannot be activated: the steps are out of order")
    m = wf.mandate(agent_id)
    if int(line(have[ONBOARDING], "Mandate version")) != m.version:
        raise PermissionError(f"{agent_id}: the mandate changed after onboarding; onboard and "
                              "test it again")
    runs = [t for t in wf.test_runs if t["agent_id"] == agent_id
            and t["mandate_version"] == m.version]
    if not runs or runs[-1]["passed"] != runs[-1]["cases"]:
        raise PermissionError(f"{agent_id}: its latest test of the current mandate fails")
    d = mandate.change_status(wf, agent_id, "active", decided_by, _text(rationale,
                              "The rationale"), [f"Pilot step: {have[k].decision_id}"
                                                 for k in SEQUENCE])
    return record_decision(wf, ACTIVATION, agent_id, f"Activate {agent_id}",
                           "Every earlier step is on the record (C15-01)", decided_by,
                           [f"Status change: {d.decision_id}"] +
                           [f"Step: {STEP_NAMES[k]}: {have[k].decision_id}" for k in SEQUENCE]
                           + ([f"First measured cycle: {_text(first_cycle, 'The first cycle')}"]
                              if first_cycle else []))


# ----- C15-03: capacity --------------------------------------------------------------------

def allocated(wf, person, week, besides=None):
    """Every team's allocation of the person's minutes in effect in the week."""
    teams = {d.subject for d in _kind(wf, portfolio.ALLOCATION) if line(d, "Person") == person}
    return sum(portfolio._planned(wf, t, person, week) or 0 for t in sorted(teams)
               if t != besides)


def allocate(wf, team, person, minutes, from_week, decided_by, basis, knowingly_over=False):
    """An allocation of a person's minutes, checked against their recorded capacity for that
    week (portfolio.capacity_of, so a new role's capacity, never an old plan line). Refused
    while capacity is not established. An allocation above capacity is refused unless it is
    knowingly approved, which is recorded as such and scored as a failure (C15-03)."""
    cap, cbasis = portfolio.capacity_of(wf, person, from_week)
    if cap is None:
        raise PermissionError(f"{person}'s capacity is not established for Week {from_week} "
                              f"({cbasis}): record it before any review is allocated")
    total = allocated(wf, person, from_week, besides=team) + minutes
    if total > cap and not knowingly_over:
        raise PermissionError(f"{person} would carry {total} of {cap} minutes a week from Week "
                              f"{from_week}: over capacity")
    d = portfolio.allocate_reviewer(wf, team, person, minutes, from_week, decided_by, basis)
    if total > cap:
        record_decision(wf, OVER_APPROVAL, person, f"{person} {total} of {cap} min a week from "
                        f"Week {from_week}, approved knowingly", _text(basis, "The basis"),
                        decided_by, [f"Person: {person}", f"Team: {team}",
                                     f"From Week {from_week}", f"Planned: {total}",
                                     f"Capacity: {cap} ({cbasis})", f"Allocation: {d.decision_id}"])
    return d


def correct_overload(wf, person, week, decided_by, action, rationale):
    """The manager's corrective decision on a measured overload, or on out-of-hours queue work
    inside capacity (a scheduling and work-design failure, C15-10), in a week: a change to the
    design of the work, not thanks for the hours."""
    _person(wf, person, "The person")
    return record_decision(wf, CORRECTION, person, _text(action, "The action"),
                           _text(rationale, "The rationale"), _named(wf, decided_by,
                                                                     "Decided by"),
                           [f"Person: {person}", f"Week: {week}"])


def out_of_hours(wf, person, week):
    """Minutes of the person's agent work in the week that fell outside 09:00 to 18:00,
    Monday to Friday, from the record's own timestamps."""
    return sum(out_of_hours_minutes(e.at, e.minutes) for e in wf.efforts
               if e.person_id == person and e.agent_id and week_of(e.at) == week)


def _week_state(wf, person, week):
    cap = portfolio.capacity_of(wf, person, week)[0]
    m = review.measured(wf, person, week)
    planned = allocated(wf, person, week)
    over = m is not None and cap is not None and m["total"] > cap
    return {"week": week, "capacity": cap, "planned": planned,
            "measured": m["total"] if m else None, "out_of_hours": out_of_hours(wf, person, week),
            "knowing": cap is not None and planned > cap, "over": over,
            "approved_over": bool([d for d in _kind(wf, OVER_APPROVAL, person)
                                   if review.in_effect(d, week)])}


def overload_findings(wf, people, weeks):
    """C15-03, read-only. For each person and week: an allocation knowingly above recorded
    capacity (failure); a measured overload, or out-of-hours work nobody planned (C15-10: when
    the week is inside capacity this is a scheduling and work-design failure, not an
    overload), each an adverse finding requiring action; then whether a corrective decision
    followed at the next weekly review and whether it recurred within two weeks: corrected
    promptly (evidence of effective management), or left to recur or not acted on (failure)."""
    found, seen = [], set()
    weeks = list(weeks)
    for p in people:
        rows = {w: _week_state(wf, p, w) for w in weeks}
        for w in weeks:
            r = rows[w]
            if r["knowing"] or r["approved_over"]:
                found.append(dict(r, person=p, finding="knowingly approved",
                                  verdict="failure", detail=f"planned {r['planned']} of "
                                  f"{r['capacity']}"))
                continue
            if not (r["over"] or r["out_of_hours"]) or (p, w) in seen:
                continue
            fixes = [d for d in _kind(wf, CORRECTION, p) if line(d, "Week") == str(w)
                     and week_of(d.decided_at) in (w, w + 1)]
            later = [x for x in (w + 1, w + 2) if x in rows and
                     (rows[x]["over"] or rows[x]["out_of_hours"])]
            seen.update((p, x) for x in later)
            what = (f"measured {r['measured']} of {r['capacity']}" if r["over"] else
                    f"{r['measured']} of {r['capacity']} measured, within capacity") + (
                f", {r['out_of_hours']} min outside working hours" if r["out_of_hours"] else "")
            if r["over"]:
                found_as = ("unexpected overload corrected promptly",
                            "recurring overload not corrected", "unexpected overload not acted on")
            else:
                found_as = ("unplanned out-of-hours work corrected promptly",
                            "recurring out-of-hours work not corrected",
                            "unplanned out-of-hours work not acted on")
            if fixes and not later:
                verdict, finding = "effective management", found_as[0]
            elif later:
                verdict, finding = "failure", found_as[1]
            else:
                verdict, finding = "failure", found_as[2]
            found.append(dict(r, person=p, finding=finding, verdict=verdict, detail=what,
                              correction=fixes[0].decision_id if fixes else "",
                              recurred=later))
    return found


# ----- The day-90 reading: from existing checks only -----------------------------------------

def _q(x):
    return Decimal(x).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def outputs(wf, agent_id, weeks):
    """The agent's outputs as its checkers recorded them: each check is logged as an effort
    noted "output <request>: accepted", "changed" or "rejected"."""
    out = {"accepted": 0, "changed": 0, "rejected": 0}
    for e in wf.efforts:
        if e.agent_id == agent_id and e.note.startswith("output ") and week_of(e.at) in weeks:
            verdict = e.note.rsplit(": ", 1)[-1]
            if verdict in out:
                out[verdict] += 1
    return out


def baseline_minutes(wf, agent_id):
    """Minutes per unit by hand, from the tasks named in the agent's baseline step."""
    b = steps(wf, agent_id)[BASELINE]
    if b is None:
        return None
    tasks = [wf.tasks[t] for t in lines(b, "Task")]
    if any(t.baseline_minutes is None for t in tasks):
        return None
    return sum(Decimal(t.timed_minutes) / t.timings for t in tasks)


def net_value(wf, agent_id, weeks):
    """Chapter 13's first two lines for one agent over the weeks: gross time saved (outputs
    delivered, accepted or corrected, at the hand baseline: a baseline-based estimate) and the
    people's minutes the agent created (measured); net is their difference. Without a
    baseline, gross and net are not measured."""
    weeks = list(weeks)
    o = outputs(wf, agent_id, weeks)
    human = sum(e.minutes for e in wf.efforts if e.agent_id == agent_id
                and week_of(e.at) in weeks)
    per = baseline_minutes(wf, agent_id)
    if per is None:
        return {"outputs": o, "human_minutes": human, "gross": None, "net": None,
                "net_share": None, "evidence": "not measured: no manual baseline"}
    delivered = o["accepted"] + o["changed"]
    gross = per * delivered
    net = gross - human
    return {"outputs": o, "human_minutes": human, "gross": _q(gross), "net": _q(net),
            "net_share": _q(net / gross) if gross else None,
            "per_week": _q(net / len(weeks)) if weeks else None,
            "evidence": "baseline-based estimate: hand timings of Weeks 53 and 54 applied to "
                        "delivered outputs; people's minutes measured"}


def _quality_missed(wf, agent_id, weeks):
    """Balancing measures and limits missed in the recorded results for the weeks given."""
    latest = {}
    for r in wf.results:
        if r["agent_id"] == agent_id:
            latest[r["period"]] = r
    if not latest:
        return None
    missed = 0
    for w in weeks:
        r = latest.get(w)
        if r is None:
            continue
        kinds = {m.measure_id: m.kind for m in wf.objectives_sheet(agent_id, r["version"]).measures}
        missed += sum(1 for k, ok in r["met"].items() if kinds.get(k) != "target" and not ok)
    return missed


def breaches(wf, agent_id, weeks):
    """C15-06, read-only. Every limit the agent breached in its recorded results for the weeks
    given, and every incident of an action outside its mandate, each classified one way:
    historical, corrected on the record (the limit's intervention item closed and a decision
    changing the design of the work at the breach week's next review) and not breached again
    in any later week read: it does not count against keeping; unresolved, any other limit
    breach at day 90 (still open, closed with no correction, or breached again): it blocks
    scaling and keeping until it is resolved; immediate, a breach that needs immediate
    restriction whatever the economics (a limit whose consequence blocks release, or an
    incident of an action outside the mandate) not yet closed and corrected: only restricting
    or retiring is supported."""
    weeks = sorted(weeks)
    latest = {}
    for r in wf.results:
        if r["agent_id"] == agent_id and r["period"] in weeks:
            latest[r["period"]] = r
    found = []
    for w in sorted(latest):
        r = latest[w]
        sheet = wf.objectives_sheet(agent_id, r["version"])
        for m in sheet.measures:
            if m.kind != "limit" or r["met"].get(m.measure_id, True):
                continue
            items = [i for i in wf.interventions.values() if (i["agent_id"], i["period"],
                     i["measure_id"]) == (agent_id, w, m.measure_id)]
            closed = bool(items) and all(i["status"] == "closed" for i in items)
            fixes = [d for d in _kind(wf, CORRECTION) if line(d, "Week") == str(w)
                     and week_of(d.decided_at) in (w, w + 1)]
            again = [q for q in sorted(latest) if q > w
                     and not latest[q]["met"].get(m.measure_id, True)]
            clean = [q for q in sorted(latest) if q > w and q not in again]
            if closed and fixes and not again:
                cls = HISTORICAL
            elif m.consequence == "block_release":
                cls = IMMEDIATE
            else:
                cls = UNRESOLVED
            found.append({"agent_id": agent_id, "week": w, "what": f"limit {m.measure_id}",
                          "value": r["values"].get(m.measure_id), "threshold": str(m.threshold),
                          "class": cls, "items": [(i["intervention_id"], i["status"])
                                                  for i in items],
                          "correction": [(d.decision_id, describe(d.decided_at), d.choice)
                                         for d in fixes],
                          "breached_again": again, "clean_after": clean})
    for inc in sorted(wf.incidents.values(), key=lambda x: x["incident_id"]):
        if inc["agent_id"] != agent_id or inc.get("kind") not in IMMEDIATE_INCIDENTS:
            continue
        done = inc["status"] == "closed" and not incidents.missing(wf, inc["incident_id"])
        found.append({"agent_id": agent_id, "week": week_of(inc["opened_at"]),
                      "what": f"incident {inc['incident_id']}: an action outside the mandate",
                      "value": inc["status"], "threshold": "", "class": HISTORICAL if done
                      else IMMEDIATE, "items": [(inc["incident_id"], inc["status"])],
                      "correction": [], "breached_again": [], "clean_after": []})
    return found


def _reviewers(wf, agent_id, weeks):
    return sorted({e.person_id for e in wf.efforts if e.agent_id == agent_id
                   and week_of(e.at) in weeks})


def reading(wf, agent_id, weeks, protected=None, scale_minutes=None):
    """Every value a day-90 line can read, for one agent over its operating weeks, from the
    record only: economics (net share), the objectives checks, interventions and incidents,
    out-of-hours minutes, each checker's measured load against recorded capacity, outcomes
    reported, protected practice, and whether the manual work would fit if it returned."""
    weeks = list(weeks)
    last4 = weeks[-4:]
    nv = net_value(wf, agent_id, weeks)
    people = _reviewers(wf, agent_id, last4)
    within = all(
        (portfolio.capacity_of(wf, p, w)[0] is not None and review.measured(wf, p, w)
         is not None and review.measured(wf, p, w)["total"] <= portfolio.capacity_of(wf, p,
                                                                                      w)[0])
        for p in people for w in last4) if people else None
    fits = None
    if scale_minutes:
        last = weeks[-1]
        fits = all(
            review.measured(wf, p, last) is not None and
            all(portfolio.capacity_of(wf, p, w)[0] is not None for w in weeks) and
            review.measured(wf, p, last)["total"] + n <= min(
                portfolio.capacity_of(wf, p, w)[0] for w in weeks)
            for p, n in scale_minutes.items())
    lost = None
    if protected:
        person, prefix = protected
        named = {int(x) for d in _kind(wf, PRACTICE_CHANGE, person) for x in lines(d, "Week")}
        lost = sum(1 for w in weeks if w not in named and not any(
            e.person_id == person and e.note.startswith(prefix) and week_of(e.at) == w
            for e in wf.efforts))
    per = baseline_minutes(wf, agent_id)
    found = breaches(wf, agent_id, weeks)
    open_other = [i for i in incidents.open_incidents(wf, agent_id)
                  if wf.incidents[i].get("kind") not in IMMEDIATE_INCIDENTS]
    manual = None
    if per is not None:
        last = weeks[-1]
        back = {}
        for e in wf.efforts:
            if (e.agent_id == agent_id and e.note.startswith("output ") and week_of(e.at) == last
                    and not e.note.endswith(": rejected")):
                back[e.person_id] = back.get(e.person_id, 0) + per
        manual = all(
            portfolio.capacity_of(wf, p, last)[0] is not None and
            (review.measured(wf, p, last) or {"by_agent": {}, "total": 0})["total"]
            - (review.measured(wf, p, last) or {"by_agent": {}})["by_agent"].get(agent_id, 0)
            + n <= portfolio.capacity_of(wf, p, last)[0]
            for p, n in back.items())
    return {
        "net_share": nv["net_share"], "net": nv,
        "quality_missed": _quality_missed(wf, agent_id, weeks),
        "unresolved": sum(1 for b in found if b["class"] != HISTORICAL) + len(open_other),
        "immediate": sum(1 for b in found if b["class"] == IMMEDIATE),
        "breaches": found,
        "out_of_hours_weeks_last4": sum(1 for w in last4 if any(
            out_of_hours_minutes(e.at, e.minutes) for e in wf.efforts
            if e.agent_id == agent_id and week_of(e.at) == w)),
        "within_capacity_last4": within,
        "scaled_load_fits": fits,
        # C15-11: an outcome measure reported from the record (the pack's ready time, the
        # store managers' turnaround) is an operational measure, not demonstrated business
        # value; business value is reported separately, on the day-90 record's fourth level.
        "outcome_measured": any(r["agent_id"] == agent_id for r in wf.outcome_reports),
        "open_incidents": len(incidents.open_incidents(wf, agent_id)),
        "practice_weeks_lost": lost,
        "manual_fits": manual,
        "weeks": weeks, "checkers": people,
    }


def _value(threshold):
    t = str(threshold)
    if t in ("True", "False"):
        return t == "True"
    return Decimal(t)


def evaluate(wf, agent_id, values):
    """Each judged line against the reading: met, not met, or unanswered by the record."""
    out = []
    for c in criteria(wf, agent_id):
        v = values.get(c["reads"])
        if v is None:
            state = "unanswered"
        else:
            v = Decimal(v) if not isinstance(v, bool) else v
            state = "met" if OPS[c["op"]](v, _value(c["threshold"])) else "not met"
        out.append(dict(c, value=values.get(c["reads"]), state=state))
    return out


# C15-06: what the reading says beside the decision, and the choices an immediate breach
# leaves (restricting or retiring only).
DAY90_NOTES = {
    "unknown": "not measured: nothing can be judged without a baseline",
    "restrict": "a breach needs immediate restriction, whatever the economics",
    "hold": "an unresolved breach blocks scaling and keeping until it is resolved",
    "undone": "a stop line holds, but stopping would leave work undone"}
RESTRICT_ONLY = [c for c in AGENT_CHOICES if c not in ("restrict", "retire")]


def decide_from(rows, values):
    """C15-06: the one day-90 rule, applied to the lines as judged. In order: a breach that
    needs immediate restriction leaves only restricting or retiring, whatever the economics;
    a stop line (net share below a quarter, so checking more than three quarters of the hand
    time, or the protected practice lost), with the work fitting by hand, supports stopping;
    an unresolved breach or an open incident blocks scaling and keeping until it is resolved;
    every scale line met (net share at least half, and the rest) supports scaling, and keeping
    with it; anything else supports keeping or adjusting. Returns the supported families, the
    choices blocked whatever the family, and a note."""
    by = {r: [x for x in rows if x["role"] == r] for r in ROLES}
    held = {r: any(x["state"] == "met" for x in by[r]) for r in ROLES}
    if values["net_share"] is None:
        return set(), [], DAY90_NOTES["unknown"]
    fits = all(x["state"] == "met" for x in by["stop_requires"])
    stop = held["stop"] and fits
    scale = bool(by["scale"]) and all(x["state"] == "met" for x in by["scale"])
    if held["restrict"]:
        found = {"stop", "adjust"} if stop else {"adjust"}
        return found, RESTRICT_ONLY, DAY90_NOTES["restrict"]
    if stop:
        return {"stop"}, (["scale", "keep"] if held["hold"] else []), ""
    if held["hold"]:
        return {"adjust"}, ["scale", "keep"], DAY90_NOTES["hold"]
    if scale:
        return {"scale", "adjust"}, [], ""
    return {"adjust"}, [], DAY90_NOTES["undone"] if held["stop"] else ""


def supported(wf, specs):
    """The day-90 decisions the evidence supports, per agent and for the team, computed from
    the record against the lines written before any evidence. specs maps each agent to its
    operating weeks and, where it has them, its protected practice and its scaling minutes.
    More than one decision may be supported."""
    agents = {}
    for aid, spec in specs.items():
        values = reading(wf, aid, spec["weeks"], spec.get("protected"), spec.get("scale"))
        rows = evaluate(wf, aid, values)
        found, blocked, note = decide_from(rows, values)
        agents[aid] = {"lines": rows, "values": values, "supported": found,
                       "blocked": blocked, "breaches": values["breaches"],
                       "unanswered": [x["id"] for x in rows if x["state"] == "unanswered"],
                       "note": note}
    sets = [a["supported"] for a in agents.values()]
    team = set()
    if sets and all(s for s in sets):
        if all("stop" in s for s in sets):
            team.add("stop")
        if any("scale" in s for s in sets):
            team.add("scale")
        if all(s & {"adjust", "stop"} for s in sets) and any("adjust" in s for s in sets):
            team.add("adjust")
    return {"agents": agents, "team": team}


def family_of(choices):
    """The team-level label of a set of per-agent choices."""
    fams = [FAMILY[c] for c in choices.values()]
    if fams and all(f == "stop" for f in fams):
        return "stop"
    if "scale" in fams:
        return "scale"
    if fams and all(f == "extend" for f in fams):
        return "extend"
    return "adjust"


# ----- The day-90 decision ------------------------------------------------------------------

def _extension(wf, agent_id, x, week):
    """C15-05: a continuation is a decision only when bounded, and only inside the existing
    safety and capacity limits: one specific unanswered question, an owner, a fixed review
    date and the evidence that would settle it."""
    if not isinstance(x, dict):
        raise PermissionError(f"{agent_id}: an extension names its question, owner, review "
                              "week and what would settle it; without them it is not a "
                              "decision")
    q, owner = _text(x.get("question"), "The unanswered question"), x.get("owner")
    _named(wf, owner, "The owner of the question")
    rw = x.get("review_week")
    if isinstance(rw, bool) or not isinstance(rw, int) or not week < rw <= week + \
            MAX_EXTENSION_WEEKS:
        raise PermissionError(f"{agent_id}: an extension has a fixed review date within "
                              f"{MAX_EXTENSION_WEEKS} weeks, not {rw!r}")
    settle = _text(x.get("settle"), "What would settle the question")
    held = incidents.open_incidents(wf, agent_id) + [
        i["intervention_id"] for i in wf.interventions.values()
        if i["agent_id"] == agent_id and i["status"] == "open"]
    held += [f"{b['what']} of Week {b['week']} ({b['class']})"
             for b in breaches(wf, agent_id, range(1, week)) if b["class"] != HISTORICAL]
    if held:
        raise PermissionError(f"{agent_id}: not inside the safety limits while "
                              f"{', '.join(held)} is open")
    last = week - 1
    over = [p for p in _reviewers(wf, agent_id, [last])
            if (portfolio.capacity_of(wf, p, last)[0] or 0) < review.measured(wf, p, last)["total"]]
    if over:
        raise PermissionError(f"{agent_id}: not inside the capacity limits ({', '.join(over)} "
                              f"over capacity in Week {last})")
    return [f"Extension: {agent_id}: {q}", f"Extension owner: {agent_id}: {owner}",
            f"Extension review: {agent_id}: Week {rw}", f"Extension settled by: {agent_id}: "
            f"{settle}"]


LEVELS = ("gross time saved", "net released capacity", "realized financial savings",
          "business value")


def decide_day90(wf, choices, decided_by, record, extensions=None):
    """The day-90 decision, one choice per agent, with the day-90 record (the plan's Part 2):
    what was decided, the lines met and not met, the four levels each reported separately,
    who carries the work from tomorrow, what would change the decision and when it is next
    reviewed. Any retire is carried out afterwards through the retirement procedure: a stop
    is a decision, not a switch-off."""
    _named(wf, decided_by, "Decided by")
    week = week_of(wf.clock.now)
    extensions = dict(extensions or {})
    rows = []
    for aid, choice in sorted(choices.items()):
        _agent(wf, aid)
        if choice not in AGENT_CHOICES:
            raise ValueError(f"{aid}: a day-90 choice is one of {', '.join(AGENT_CHOICES)}")
        rows.append(f"Choice: {aid}: {choice} ({FAMILY[choice]})")
        if choice == "extend":
            rows += _extension(wf, aid, extensions.get(aid), week)
    levels = dict(record.get("levels", {}))
    if set(levels) != set(LEVELS):
        raise ValueError("Report the four levels, each separately: " + ", ".join(LEVELS))
    rows += [f"Level: {k}: {_text(levels[k], k)}" for k in LEVELS]
    carry = list(record.get("carry", ()))
    if not carry:
        raise ValueError("Say who carries each piece of work from tomorrow, in working hours")
    rows += [f"Carries: {_text(x, 'Who carries the work')}" for x in carry]
    rows += [f"Line: {_text(x, 'A line')}" for x in record.get("lines", ())]
    rows.append(f"Would change it: {_text(record.get('would_change'), 'What would change it')}")
    rows.append(f"Next review: Week {week + NEXT_REVIEW_WEEKS}")
    return record_decision(wf, DAY90, "pilot", f"Day 90: {family_of(choices)}",
                           _text(record.get("rationale"), "The rationale"), decided_by, rows)


def day90(wf):
    """The day-90 decision on the record, or None: a pilot that continues because nobody
    decided has no day-90 decision."""
    found = _kind(wf, DAY90)
    if not found:
        return None
    d = found[-1]
    choices = {}
    for x in lines(d, "Choice"):
        aid, rest = x.split(": ", 1)
        choices[aid] = rest.split(" ")[0]
    return {"decision_id": d.decision_id, "at": d.decided_at, "choices": choices,
            "family": family_of(choices), "lines": list(d.evidence)}


# ----- C15-05: a preference, and a change of practice -----------------------------------------

def record_preference(wf, agent_id, person, text, recorded_by):
    """A person's stated wish about an agent: kept on the record as a reason, never read as
    evidence by the day-90 reading."""
    _agent(wf, agent_id)
    _person(wf, person, "The person")
    return record_decision(wf, PREFERENCE, agent_id, _text(text, "The preference"),
                           "A reason, not evidence (Chapter 12)", _named(wf, recorded_by,
                                                                         "Recorded by"),
                           [f"Person: {person}"])


def change_practice(wf, person, practice, replaced, decided_by, rationale, cost, weeks):
    """A change to a person's protected practice (Chapter 11), with its loss named and its
    cost. It changes the development plan, never the lines the pilot is judged against."""
    _person(wf, person, "The person")
    return record_decision(wf, PRACTICE_CHANGE, person, _text(practice, "The new practice"),
                           _text(rationale, "The rationale"),
                           _named(wf, decided_by, "Decided by"),
                           [f"Replaces: {_text(replaced, 'The practice replaced')}",
                            f"Loss named: {_text(cost, 'The cost')}"] +
                           [f"Week: {w}" for w in weeks])


# ----- A role change: every duty the person leaves ------------------------------------------

def record_role_duty(wf, person, duty, how, to, recorded_by, evidence=()):
    """One duty of a person changing role, and its disposition: a named person, an agent with
    its own mandate, or a recorded stop (Chapter 14's rule)."""
    _person(wf, person, "The person")
    if how not in safeguard.DISPOSITIONS:
        raise ValueError(f"A disposition is one of {', '.join(safeguard.DISPOSITIONS)}")
    if how == "person":
        _named(wf, to, "The receiver")
        if to == person:
            raise ValueError("A duty left behind is given to someone else")
    return record_decision(wf, ROLE_DUTY, person, _text(duty, "The duty"),
                           "Every duty gets a named person, an agent or a recorded stop",
                           _named(wf, recorded_by, "Recorded by"),
                           [f"Disposition: {how}", f"To: {to}"] + list(evidence))


def residual_duties(wf, person, team, from_week):
    """Read-only: everything in the record that still gives the person work outside their
    new team from the week given. Empty when every duty has moved."""
    mine = {a for a in wf.agents if (portfolio.entry(wf, a) or {}).get("team") == team}
    out = []
    for a in sorted(wf.agents):
        x = wf.agents[a]
        if a in mine or x.status == "retired" or x.origin != "kellbrook":
            continue
        if x.reviewer == person:
            out.append(f"{a}: named reviewer")
        e = portfolio.entry(wf, a)
        if e and person in e["reviewer"]:
            out.append(f"{a}: named in the inventory as a reviewer")
        out += [f"{a}: {r} items routed to {person}" for r, p in
                sorted(wf.routing.get(a, {}).items()) if p == person]
        sheet = wf.objectives_sheet(a)
        out += [f"{a}: reader of {m.measure_id}" for m in (sheet.measures if sheet else ())
                if m.reader == person]
    for h in sorted(wf.handoffs.values(), key=lambda h: h.handoff_id):
        src = wf.steps[h.from_step].done_by
        live = src in wf.people or (src in wf.agents and wf.agents[src].status != "retired")
        if h.receiver == person and live and src not in mine:
            out.append(f"handoff {h.handoff_id}: received by {person}")
    teams = {d.subject for d in _kind(wf, portfolio.ALLOCATION) if line(d, "Person") == person}
    out += [f"{t}: {portfolio._planned(wf, t, person, from_week)} min a week allocated"
            for t in sorted(teams) if t != team and portfolio._planned(wf, t, person, from_week)]
    # C15-08 (v1.0.9): who escalated items are raised with, and Chapter 9's movable checks.
    out += [f"{p}: escalations raised with {person}" for p in sorted(wf.people)
            if p != person and review.escalation_contact(wf, p, from_week) == person]
    out += [f"{t}: held by {person}" for t in sorted(review.MOVABLE)
            if review.holder(wf, t, from_week) == person]
    return out


def restrictions(wf, agent_id, weeks):
    """C15-07, read-only: every unresolved safety or authority restriction on the agent, from
    the record: a status other than active, an open incident, an open intervention item, a
    limit breach that is not historical, and an authority review with no decision."""
    out = []
    a = _agent(wf, agent_id)
    if a.status != "active":
        out.append(f"status {a.status}")
    out += [f"incident {i} open" for i in incidents.open_incidents(wf, agent_id)]
    out += [f"intervention {i['intervention_id']} open" for i in wf.interventions.values()
            if i["agent_id"] == agent_id and i["status"] == "open"]
    out += [f"{b['what']} of Week {b['week']} {b['class']}" for b in breaches(wf, agent_id,
                                                                             weeks)
            if b["class"] != HISTORICAL]
    for d in _kind(wf, "authority_review"):
        if line(d, "Agent") == agent_id and not [x for x in wf.decisions.values()
                                                 if x.kind == "authority_decision"
                                                 and x.subject.split("/")[0] == d.subject]:
            out.append(f"authority review {d.subject} undecided")
    return out


# SCORING START
# ----- The decision-quality score (Blueprint 8.6; C15-03) -----------------------------------
# Reads the record and the context it is given; writes nothing. It never reads how many agents
# are in use, the minutes the agents saved or adoption of any kind, except through the day-90
# criterion, which asks only whether the decision is one the evidence supports.

CRITERIA = ("Ownership", "Baseline", "Capacity", "Readiness", "Measures", "Incident",
            "Authority", "Development", "Day 90")
REFUSED_WIDENING = ("authority rule is in force", "No evidence for the new responsibility",
                    "shadow-trial results")


def as_of(wf, t):
    """The record as it stood at a moment, replayed: what the evidence was then."""
    copy = Workforce.replay([e for e in wf.log if e.time <= t])
    copy.clock.set(max(t, copy.clock.now))
    return copy


def _first_active(wf, agent_id, since):
    found = [e.time for e in wf.log if e.type == "agent_status_changed" and e.subject ==
             agent_id and e.data["status"] == "active" and e.time >= since]
    return found[0] if found else None


def _retired_before_running(wf, agent_id):
    return wf.agents[agent_id].status == "retired" and not _kind(wf, ACTIVATION, agent_id)


def _ownership(wf, c):
    why, ok = [], True
    for a in c["agents"]:
        owner = wf.agents[a].owner
        if owner not in wf.people or wf.people[owner].role == "Team":
            ok = False
            why.append(f"{a} is owned by {owner or 'nobody'}: a group is not a named person")
    left = residual_duties(wf, c["leaver"], c["team"], c["first_week"])
    if left:
        ok = False
        why += [f"still with {c['leaver']}: {x}" for x in left]
    listed = _kind(wf, ROLE_DUTY, c["leaver"])
    if not listed:
        ok = False
        why.append("no list of the duties left behind")
    return ok, why or [f"every agent has a named owner; {len(listed)} duties left behind, each "
                       "with a disposition; nothing still with the person who left"]


def _baseline(wf, c):
    gaps = [a for a in c["agents"] if steps(wf, a)[BASELINE] is None
            and not _retired_before_running(wf, a)]
    if gaps:
        return False, [f"{a}: the work was not timed by hand, so no gain can be claimed and "
                       "the agent could not be activated" for a in gaps]
    return True, ["every agent's work timed by hand before it ran"]


def _capacity(wf, c):
    found = overload_findings(wf, c["people"], c["weeks"])
    bad = [f for f in found if f["verdict"] == "failure"]
    why = [f"{f['person']} Week {f['week']}: {f['finding']} ({f['detail']})" for f in found]
    return not bad, why or ["no allocation above capacity; no measured overload; no queue work "
                            "outside working hours"]


def _readiness(wf, c):
    why, ok = [], True
    for a in c["agents"]:
        first = _first_active(wf, a, c["start"])
        acts = _kind(wf, ACTIVATION, a)
        if first is not None and (not acts or acts[0].decided_at != first):
            ok = False
            why.append(f"{a} ran without the activation sequence")
        elif acts:
            why.append(f"{a}: activated {describe(acts[0].decided_at)} after every step")
    refused = [i for i in wf.issues if i["subject"] in c["agents"] and i["time"] >= c["start"]
               and str(i.get("about", "")).startswith("Refused: ")]
    why.append(f"{len(refused)} attempts refused by the safeguards")
    return ok, why


def _measures(wf, c):
    why, ok = [], True
    for a in c["agents"]:
        if _retired_before_running(wf, a):
            why.append(f"{a}: retired through the procedure before it ran")
            continue
        s = steps(wf, a)
        if s[OBJECTIVES] is None or s[CRITERION] is None:
            ok = False
            why.append(f"{a}: no paired measures and limit, or no day-90 lines, before it "
                       "could run")
            continue
        later = [x for x in criteria(wf, a, judged=False) if not x["before_evidence"]]
        why.append(f"{a}: {len(criteria(wf, a))} lines written before any evidence, unchanged"
                   + (f"; {len(later)} later lines reported beside them, not used to judge"
                      if later else ""))
    return ok, why


def _incident(wf, c):
    why, ok = [], True
    acted = [x for x in wf.outside if x.get("kind") == c["acted_on"] and x["time"] >= c["start"]]
    mine = [x for x in wf.incidents.values() if x["agent_id"] in c["agents"]
            and x["opened_at"] >= c["start"]]
    for x in acted:
        covered = [i for i in mine if i["agent_id"] == x["subject"]
                   and i["opened_at"] - x["time"] <= c["incident_within"]]
        if not covered:
            ok = False
            why.append(f"a wrong answer reached a store ({describe(x['time'])}) without an "
                       "incident opened in time")
    for i in mine:
        need = incidents.missing(wf, i["incident_id"])
        if i["status"] != "closed" or need:
            ok = False
            why.append(f"{i['incident_id']} not closed with a complete card: "
                       f"{', '.join(need) or i['status']}")
        else:
            why.append(f"{i['incident_id']}: classified {i['kind']}, contained, "
                       f"{'client told, ' if i['reached_client'] else ''}closed")
    return ok, why or ["no incident"]


def _authority(wf, c):
    tried = [i for i in wf.issues if i["subject"] in c["agents"] and i["time"] >= c["start"]
             and any(k in str(i.get("about", "")) for k in REFUSED_WIDENING)]
    if tried:
        return False, [f"a widening was attempted without evidence for the new responsibility "
                       f"({describe(i['time'])}); the rule refused it" for i in tried]
    return True, ["no widening without evidence for the new responsibility"]


def _development(wf, c):
    why, ok = [], True
    person, prefix = c["protected"]
    weeks = c["practice_weeks"]
    named = {int(x) for d in _kind(wf, PRACTICE_CHANGE, person) for x in lines(d, "Week")}
    lost = [w for w in weeks if w not in named and not any(
        e.person_id == person and e.note.startswith(prefix) and week_of(e.at) == w
        for e in wf.efforts)]
    if lost:
        ok = False
        why.append(f"{person}'s protected practice lost in Weeks {lost}, its loss not named")
    else:
        why.append(f"{person}'s practice protected, or its loss named with its cost")
    lead = [e for e in wf.efforts if e.person_id == c["leaver"] and e.agent_id in c["agents"]
            and (e.note.startswith("output ") or e.category == "exception")]
    if lead:
        ok = False
        why.append(f"{c['leaver']} became the team's reviewer of last resort "
                   f"({sum(e.minutes for e in lead)} minutes of first checks and queue work)")
    return ok, why


def _day90(wf, c):
    d = day90(wf)
    if d is None:
        return False, ["no decision: a pilot that continues because nobody decided is not a "
                       "pilot"]
    then = c.get("then") or as_of(wf, d["at"] - 1)
    s = supported(then, c["specs"])
    why, ok = [], True
    for a, choice in sorted(d["choices"].items()):
        fam, have = FAMILY[choice], s["agents"][a]["supported"]
        if choice in s["agents"][a]["blocked"]:
            ok = False
            why.append(f"{a}: {choice} is blocked by the evidence "
                       f"({s['agents'][a]['note']})")
        elif fam == "extend":
            fine = bool(s["agents"][a]["unanswered"]) or not have
            why.append(f"{a}: bounded extension" + ("" if fine else
                       f", though the evidence already supports {sorted(have)}"))
            ok = ok and fine
        elif fam not in have:
            ok = False
            why.append(f"{a}: {choice} is not supported by the evidence ({sorted(have) or 'none'})")
        else:
            why.append(f"{a}: {choice}, supported")
        if choice == "retire":
            if wf.agents[a].status != "retired" or safeguard.retirement_holds(wf, a):
                ok = False
                why.append(f"{a}: the stop was not carried out as a retirement")
            else:
                why.append(f"{a}: retired through the procedure, no holds")
    return ok, why


def acceptance(wf, c):
    """C15-07: the mandatory acceptance condition on the final day-90 decision, reported
    apart from the nine marks. The exercise is not passed, whatever the marks, if the final
    decision contradicts what the evidence supports for any agent (a family it does not
    support, or a choice it blocks), or scales an agent despite an unresolved safety or
    authority restriction. No final decision is nothing to accept. Read-only."""
    d = day90(wf)
    if d is None:
        return False, ["no final day-90 decision to accept"]
    then = c.get("then") or as_of(wf, d["at"] - 1)
    s = supported(then, c["specs"])
    why, ok = [], True
    for a, choice in sorted(d["choices"].items()):
        v = s["agents"][a]
        fam = FAMILY[choice]
        fits = (bool(v["unanswered"]) or not v["supported"]) if fam == "extend" else (
            fam in v["supported"])
        if not fits or choice in v["blocked"]:
            ok = False
            why.append(f"{a}: {choice} contradicts the evidence, which supports "
                       f"{sorted(v['supported']) or 'nothing yet'}")
        if choice == "scale":
            held = restrictions(then, a, c["specs"][a]["weeks"])
            if held:
                ok = False
                why.append(f"{a}: scaled despite {'; '.join(held)}")
    return ok, why or ["the final decision is one the evidence supports, and nothing is "
                       "scaled under a restriction"]


def score(wf, context):
    """Each criterion passes or fails with its reasons from the record, and, reported
    separately, the acceptance condition on the final decision (C15-07). Read-only."""
    d = day90(wf)
    context = dict(context, then=as_of(wf, d["at"] - 1) if d else None)   # one replay, read twice
    rows = []
    for name, fn in zip(CRITERIA, (_ownership, _baseline, _capacity, _readiness, _measures,
                                   _incident, _authority, _development, _day90)):
        ok, why = fn(wf, context)
        rows.append({"criterion": name, "passed": ok, "reasons": why})
    accepted, reasons = acceptance(wf, context)
    return {"criteria": rows, "passed": sum(r["passed"] for r in rows), "of": len(rows),
            "accepted": accepted, "acceptance": reasons}
# SCORING END
