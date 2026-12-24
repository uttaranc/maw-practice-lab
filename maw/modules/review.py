"""Chapter 9: the hybrid team meeting.

A workforce can hold individually well-governed agents and still be poorly managed as a
system. The weekly review is read by person and by date, not only by agent: each person's
minutes across every agent, kept as planned, projected and measured, and the dated
obligations that belong to no single agent (mandate reviews, preventive actions, outcomes
not yet measured, deferred decisions). Nothing here changes an agent's status, widens a
mandate or grants an approval. Every allocation, mandate review and review decision is an
ordinary recorded decision, so the whole of it can be replayed from the event record.

v1.0.8 (Chapter 15, code only): once a role change is recorded for a person, it supersedes
their Chapter 3 plan line from its week. From then on the plan line read for them is the
capacity their new team recorded for the new role, or none (not established); never the old
line. Before a role change is on the record, every figure here is as Chapters 9 to 14 print it.
"""
import re

from ..core.clock import at, describe
from ..core.decisions import record_decision
from ..core.validation import to_amount
from . import mandate as mandate_module
from .incidents import week_of
from .scorecard import EFFORT_KINDS

# Minutes a week each person has for agent work: available hours less the work already
# carried in Chapter 3's March plan (Chapter 6, AGENT_MINUTES_A_WEEK; Carry-Forward 4).
PLANNED = {"hana": 480, "teodor": 255, "platform": 480}
# The projection the Week 26 adjust decision rests on: first reviews of Gleaner's briefs
# plus each person's Plumbline summary work (pinned in tests/test_release_v1_0_2.py). For
# the platform team, its Friday administration of both agents (Chapter 6, ADMIN: 60 + 30).
PROJECTION_BASE = {"hana": 361, "teodor": 325, "platform": 90}
# What that projection counted, per person: (agent, effort category) pairs.
PROJECTION_BASIS = {
    "hana": {("gleaner", "verification"), ("plumbline", "exception"), ("plumbline", "verification")},
    "teodor": {("gleaner", "verification"), ("plumbline", "exception"), ("plumbline", "verification")},
    "platform": {("gleaner", "administration"), ("plumbline", "administration")},
}
# The two people who share the checking: the team whose total is read against its plan.
TEAM = ("hana", "teodor")
# Weeks 26 to 31 hold chapter windows, not complete weeks (Blueprint 7, measurement rule).
# A measured weekly load is read only from a full week from Week 32 on.
FIRST_FULL_WEEK = 32
# Effort notes that mark one-off work rather than the recurring week.
ONE_OFF = ("preventive action", "mandate review")
CARRIED_TWICE = 2
MAX_DECISIONS = 3
# A working discipline, not a bar on urgent action: beyond the three, a review may record a
# decision only when it is marked urgent for one of these reasons, with the reason given.
URGENT = ("safety", "compliance")
REVIEW_BY = ("person", "agent")
# Who an escalated item is raised with. From the record: Hana supervises Teodor (Chapter 3
# plan, H-SUPERVISE) and Julia leads the platform team. Hana's is assumed to be Frances, the
# engagement director. Nobody above Edmund, the engagement partner, is in the record.
MANAGER = {"teodor": "hana", "hana": "frances", "platform": "julia"}
# Work that can move between people, with each person's minutes per unit. Hana 18 and
# Teodor 21 minutes per first review (Chapter 4); Frances has no timing in the record and is
# assumed to take Teodor's 21. "units" is the week's full task; "checked" is what a sample
# keeps. "holder" carries the task under the Week 26 decision.
MOVABLE = {
    "first_afternoon_check": {
        "agent": "gleaner", "holder": "teodor", "units": 5, "checked": 5,
        "description": "First review of Gleaner's first afternoon brief (requested 13:00)",
        "minutes": {"teodor": 21, "hana": 18, "frances": 21}},
    "afternoon_checks_sampled": {
        "agent": "gleaner", "holder": "teodor", "units": 15, "checked": 5,
        "description": "First reviews of Gleaner's three afternoon briefs, by a sample of one a day",
        "minutes": {"teodor": 21, "hana": 18, "frances": 21}, "trial": True},
}
# C09-02: a sample is a bounded trial, never a new standing practice. It does not change the
# review requirement: a brief without a first review is held, not released or accepted.
HELD = "Review requirement unchanged: a brief without a first review is held, not released"
OWNED_KINDS = ("review_decision", "protected_time", "deferred_decision", "request",
               "request_answer")
REVIEW_OUTCOMES = ("confirm", "amend")
AMENDABLE = ("permitted_tasks", "permitted_data", "prohibited_tasks", "approval_tasks",
             "restricted_tasks", "approvers", "spending_limit")
_DELTA = re.compile(r"^(\w+) ([+-]\d+) min a week$")
_ONCE = re.compile(r"^(\w+) ([+-]\d+) min in Week (\d+)$")
_FROM = re.compile(r"^From Week (\d+)$")
_OWNER = re.compile(r"Owner (\w+); due Week (\d+)")
_NEXT = re.compile(r"Next review Week (\d+)")
_DEFERS = re.compile(r"^Defers (\S+) to Week (\d+)$")
_TRIAL = re.compile(r"^Trial to Week (\d+)$")
# C09-01: a follow-up a decision leaves open, e.g. when a move reduces an overload without
# resolving it. It stays on every agenda while anyone in the team is over plan.
_FOLLOW = re.compile(r"^Follow-up: (.+) \(owner (\w+), due Week (\d+)\)$")
FOLLOW_UP = "capacity follow-up"
# Part III v1.0.1 (MAW-D98): an objectives sheet's review and a development plan's review are
# dated obligations too. Every obligation keeps its original due date, each review and each
# deferral, and its age: rescheduling changes the week it is next due, never its history.
OBJECTIVES_REVIEW = "objectives sheet review"
PLAN_REVIEW = "development plan review"
MANDATE_REVIEW = "mandate review"
# The line every historical record added by the Part III v1.0.1 correction carries.
INTEGRATION_CORRECTION = ("Integration correction, Part III v1.0.1 (MAW-D98): recorded at its "
                          "originally scheduled date")
_PURSUED = re.compile(r"^Pursued by (\w+): (\S+), by Week (\d+)$")
# An absence of flags, reports or findings is not evidence that nothing needed attention.
_ABSENCE = re.compile(r"\b(?:nothing|none|no (?:recommendation|item|issue)s?) (?:needed|needs|"
                      r"required|requires|called for)\b", re.I)
NOT_ESTABLISHED = ("Not established", "Not recorded", "Not shown")


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a named, known person: {person!r}")
    return person


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be written down")
    return value.strip()


def _week(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a week number")
    return value


def window(week):
    """A full week: Monday 00:00 to the next Monday 00:00."""
    return at(week, 1), at(week + 1, 1)


def window_text(lo, hi):
    return f"{describe(lo)} to {describe(hi)}"


def in_effect(decision, week):
    """Whether an allocation applies in a week: from its first week, and for a trial only
    up to its last week (C09-02)."""
    start = [int(m.group(1)) for m in map(_FROM.match, decision.evidence) if m]
    until = [int(m.group(1)) for m in map(_TRIAL.match, decision.evidence) if m]
    return (not start or start[0] <= week) and (not until or week <= until[0])


def owner_and_due(decision):
    """The single owner and due week a review decision names, or (None, None)."""
    found = _OWNER.search(decision.conditions)
    return (found.group(1), int(found.group(2))) if found else (None, None)


# ----- Load by person: planned, projected, measured -------------------------------------

def projected(wf, person, week):
    """The base projection, changed only by recorded allocate and protected-time decisions.
    One person's spare minutes are never credited to another here. v1.0.8: once a recorded
    role change is in effect for the person, the Week 26 base and every allocation recorded
    before the role change belong to the old role and no longer apply."""
    changed = role_change(wf, person, week)
    total, moved = (None if changed else PROJECTION_BASE.get(person)), False
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        if changed is not None and d.decided_at < changed.decided_at:
            continue
        if d.kind == "capacity_allocation":
            if not in_effect(d, week):
                continue
            for m in filter(None, map(_DELTA.match, d.evidence)):
                if m.group(1) == person:
                    total, moved = (total or 0) + int(m.group(2)), True
        elif d.kind in ("protected_time", "request_answer"):
            for m in filter(None, map(_ONCE.match, d.evidence)):
                if m.group(1) == person and int(m.group(3)) == week:
                    total, moved = (total or 0) + int(m.group(2)), True
    return total if total is not None or moved else None


def measured(wf, person, week):
    """Every minute the person logged against any agent in one full week (Chapter 6's
    capacity basis), or None if the week is not a full measured week in the record."""
    lo, hi = window(week)
    if week < FIRST_FULL_WEEK or wf.clock.now < hi:
        return None
    rows = [e for e in wf.efforts if e.person_id == person and e.agent_id and lo <= e.at < hi]
    by_kind, by_agent = {}, {}
    for e in rows:
        kind = EFFORT_KINDS.get(e.category, e.category)
        by_kind[kind] = by_kind.get(kind, 0) + e.minutes
        by_agent[e.agent_id] = by_agent.get(e.agent_id, 0) + e.minutes
    one_off = sum(e.minutes for e in rows if e.note.startswith(ONE_OFF))
    basis = sum(e.minutes for e in rows if (e.agent_id, e.category) in
                PROJECTION_BASIS.get(person, ()) and not e.note.startswith(ONE_OFF))
    total = sum(e.minutes for e in rows)
    return {"total": total, "recurring": total - one_off, "one_off": one_off,
            "projection_basis": basis, "by_kind": dict(sorted(by_kind.items())),
            "by_agent": dict(sorted(by_agent.items())), "window": window_text(lo, hi)}


def estimated(wf, person, week, pending=()):
    """C09-01: an estimate, never a measurement. The last full measured week's recurring
    minutes, plus the moves in effect in the week given but not in that one; pending adds
    (person, minutes) for a move about to be recorded. None if no week is measured."""
    weeks = [w for w in range(FIRST_FULL_WEEK, week) if measured(wf, person, w) is not None]
    if not weeks:
        return None
    last = weeks[-1]
    total = measured(wf, person, last)["recurring"]
    for d in wf.decisions.values():
        if d.kind != "capacity_allocation" or in_effect(d, week) == in_effect(d, last):
            continue
        for m in filter(None, map(_DELTA.match, d.evidence)):
            if m.group(1) == person:
                total += int(m.group(2)) * (1 if in_effect(d, week) else -1)
    return total + sum(n for p, n in pending if p == person)


def over_plan(wf, week):
    """Who in the team is over plan on the latest full measured week before the week given
    (recurring minutes); on the projection if no week is measured yet."""
    weeks = [w for w in range(FIRST_FULL_WEEK, week) if measured(wf, "hana", w) is not None]
    members = team_members(wf, week)        # v1.0.8: TEAM, less anyone who has changed role
    if weeks:
        load = {p: measured(wf, p, weeks[-1])["recurring"] for p in members}
        plan = {p: plan_line(wf, p, weeks[-1])[0] for p in members}
    else:
        load = {p: projected(wf, p, week) or 0 for p in members}
        plan = {p: plan_line(wf, p, week)[0] for p in members}
    return [p for p in members if plan[p] is not None and load[p] > plan[p]]


# LISTING 9.1 START
def load_by_person(rows, team=TEAM):
    """Read each person's line before the team total. The team can fit while one
    person does not; spare minutes on one line are not moved to another here."""
    out = {}
    for basis in ("projected", "measured"):
        minutes = {p: rows[p][basis] for p in team if rows[p][basis] is not None}
        if len(minutes) < len(team):
            out[basis] = None              # not known for everyone: no team total
            continue
        planned = sum(rows[p]["planned"] for p in team)
        total = sum(minutes.values())      # each person counted once
        over = [p for p in team if minutes[p] > rows[p]["planned"]]
        out[basis] = {"total": total, "planned": planned, "over": over,
                      "team_fits": total <= planned,
                      "team_fits_person_does_not": total <= planned and bool(over)}
    return out
# LISTING 9.1 END


def workforce_view(wf, week):
    """Load by person for one week, each measure in its own field, with its window."""
    lo, hi = window(week)
    people = set(PLANNED) | {e.person_id for e in wf.efforts
                             if e.agent_id and lo <= e.at < hi and week >= FIRST_FULL_WEEK}
    people |= {p for p in wf.people if projected(wf, p, week) is not None}
    rows = {}
    for p in sorted(people):
        m = measured(wf, p, week)
        planned, planned_basis = plan_line(wf, p, week)     # v1.0.8
        rows[p] = {"planned": planned, "projected": projected(wf, p, week),
                   "measured": m["total"] if m else None, "measured_detail": m,
                   "planned_basis": planned_basis,
                   "measured_window": window_text(lo, hi) if m else _why_not(wf, week)}
    members = team_members(wf, week)
    team = load_by_person(rows, members)
    flags = []
    for basis, t in team.items():
        if t and t["team_fits_person_does_not"]:
            flags.append(f"{basis}: team fits, person does not ({', '.join(t['over'])})")
        elif t and not t["team_fits"]:
            flags.append(f"{basis}: team does not fit ({', '.join(t['over'])} over)")
    return {"week": week, "window": window_text(lo, hi), "rows": rows, "team": team,
            "team_members": list(members), "flags": flags,
            "last_measured": last_measured(wf, week)}


def _why_not(wf, week):
    if week < FIRST_FULL_WEEK:
        return f"Week {week} is a partial chapter window, not a measured weekly load"
    return f"Week {week} is not complete in the record"


def last_measured(wf, week):
    """The latest full measured window before this week: a Chapter 9 week if one exists,
    otherwise the last scorecard's capacity window (June, Weeks 23 to 25)."""
    for w in range(week - 1, FIRST_FULL_WEEK - 1, -1):
        if measured(wf, "hana", w) is not None:
            lo, hi = window(w)
            rows = {p: {"measured": measured(wf, p, w)["total"],
                        "planned": plan_line(wf, p, w)[0]} for p in sorted(PLANNED)}
            return {"window": window_text(lo, hi), "weeks": 1, "source": f"Week {w}", "rows": rows}
    cards = [c for c in wf.scorecards.values() if "capacity" in c]
    if not cards:
        return None
    card = max(cards, key=lambda c: (c["end"], c["agent_id"]))
    people = card["capacity"]["people"]
    weeks = (card["end"] - card["start"]) // (7 * 24 * 60)
    rows = {p: {"measured": r["all_agents"], "planned": r["planned"]} for p, r in sorted(people.items())}
    return {"window": window_text(card["start"], card["end"]), "weeks": weeks,
            "source": f"Scorecard {card['period']}, before the Week 26 decision",
            "rows": rows}


# ----- Dates: obligations that belong to no single agent --------------------------------

def _deferrals(wf):
    """Item id to (new due week, time of the deferring decision), latest first wins."""
    found = {}
    for d in sorted(wf.decisions.values(), key=lambda d: d.decided_at):
        for m in filter(None, map(_DEFERS.match, d.evidence)):
            found[m.group(1)] = (int(m.group(2)), d.decided_at)
    return found


def _closes(wf):
    return {x[len("Closes "):]: d for d in wf.decisions.values() for x in d.evidence
            if x.startswith("Closes ")}


def _mandate_reviews(wf):
    rows = []
    for agent_id in sorted(wf.agents):
        if wf.agents[agent_id].status == "retired" or wf.mandate(agent_id) is None:
            continue
        due = None
        for e in wf.log:
            if e.subject != agent_id:
                continue
            if e.type == "mandate_issued":
                if due and due != e.data["review_week"]:
                    # v1.0.1: a new version sets its own review; the review it replaces stays
                    # in the record, superseded, with its date (never silently dropped).
                    rows.append(_row(f"MR-{agent_id}-W{due}", MANDATE_REVIEW,
                                     f"Mandate review: {agent_id}", e.data["issued_by"], due,
                                     closed=(e.time, e.data["issued_by"],
                                             f"Superseded: mandate version {e.data['version']} "
                                             f"issued Week {week_of(e.time)}, its review Week "
                                             f"{e.data['review_week']}")))
                    rows[-1]["superseded"] = True
                due = e.data["review_week"]
            elif e.type == "decision_recorded" and e.data["kind"] == "mandate_review" and due:
                rows.append(_row(f"MR-{agent_id}-W{due}", MANDATE_REVIEW,
                                 f"Mandate review: {agent_id}", e.data["decided_by"], due,
                                 closed=(e.time, e.data["decided_by"], e.data["choice"])))
                due = int(_NEXT.search(e.data["conditions"]).group(1))
        if due:
            rows.append(_row(f"MR-{agent_id}-W{due}", MANDATE_REVIEW,
                             f"Mandate review: {agent_id} version "
                             f"{wf.agents[agent_id].mandate_version}",
                             wf.mandate(agent_id).issued_by, due))
    return rows


def _objectives_reviews(wf):
    """v1.0.1: each objectives sheet's review, from the record. A sheet's review week is due
    until a recorded objectives review holds it (or Chapter 6's performance review of the
    same sheet version, in or after that week); the review sets the next date, if any."""
    rows = []
    for agent_id in sorted(wf.agents):
        if wf.agents[agent_id].status == "retired" or wf.objectives_sheet(agent_id) is None:
            continue
        due, version, owner = None, None, ""
        for e in wf.log:
            if e.subject != agent_id:
                continue
            if (e.type == "decision_recorded" and e.data["kind"] == "objectives_review"
                    and due is None and version is not None):
                # Held with no date on the record: kept as held in its own week, never hidden.
                rows.append(_row(f"OS-{agent_id}-W{week_of(e.time)}", OBJECTIVES_REVIEW,
                                 f"Objectives sheet review: {agent_id} version {version}",
                                 owner, week_of(e.time),
                                 closed=(e.time, e.data["decided_by"], e.data["choice"])))
                rows[-1]["unscheduled"] = True
                nxt = _NEXT.search(e.data["conditions"])
                rows[-1]["next_review_week"] = int(nxt.group(1)) if nxt else None
                due = int(nxt.group(1)) if nxt else None
                continue
            if e.type == "objectives_set":
                if due:
                    rows.append(_row(f"OS-{agent_id}-W{due}", OBJECTIVES_REVIEW,
                                     f"Objectives sheet review: {agent_id} version {version}",
                                     owner, due, closed=(e.time, e.data["set_by"],
                                     f"Superseded: sheet version {e.data['version']} set")))
                    rows[-1]["superseded"] = True
                due, version, owner = e.data["review_week"], e.data["version"], e.data["set_by"]
            elif e.type == "decision_recorded" and due and (
                    e.data["kind"] == "objectives_review" or (
                        e.data["kind"] == "agent_review" and week_of(e.time) >= due and
                        any(f"objectives sheet version {version}" in x
                            for x in e.data["evidence"]))):
                rows.append(_row(f"OS-{agent_id}-W{due}", OBJECTIVES_REVIEW,
                                 f"Objectives sheet review: {agent_id} version {version}",
                                 owner, due,
                                 closed=(e.time, e.data["decided_by"], e.data["choice"])))
                nxt = _NEXT.search(e.data["conditions"])
                rows[-1]["next_review_week"] = int(nxt.group(1)) if nxt else None
                due = int(nxt.group(1)) if nxt else None
        if due:
            rows.append(_row(f"OS-{agent_id}-W{due}", OBJECTIVES_REVIEW,
                             f"Objectives sheet review: {agent_id} version {version}", owner, due))
    return rows


def _development_plans(wf):
    """v1.0.1: each person's development plan review, from the plan's record and each review
    held, in time order. A plan's review is due until a recorded review holds it."""
    rows, open_ = [], {}
    for d in sorted(wf.decisions.values(), key=lambda d: (d.decided_at, d.decision_id)):
        if d.kind not in ("development_plan", "development_plan_review"):
            continue
        nxt = _NEXT.search(d.conditions)
        if d.kind == "development_plan_review" and d.subject in open_:
            due, owner = open_.pop(d.subject)
            rows.append(_row(f"DP-{d.subject}-W{due}", PLAN_REVIEW,
                             f"Development plan review: {d.subject}", owner, due,
                             closed=(d.decided_at, d.decided_by, d.choice)))
            rows[-1]["next_review_week"] = int(nxt.group(1)) if nxt else None
        if nxt:
            found = _OWNER.search(d.conditions)
            open_[d.subject] = (int(nxt.group(1)), found.group(1) if found else d.decided_by)
    for person, (due, owner) in sorted(open_.items()):
        rows.append(_row(f"DP-{person}-W{due}", PLAN_REVIEW,
                         f"Development plan review: {person}", owner, due))
    return rows


def _incident_actions(wf):
    rows = []
    for iid, inc in sorted(wf.incidents.items()):
        for n, a in enumerate(inc["actions"], 1):
            done = (a["completed_at"], a["completed_by"], a["completion_evidence"]) \
                if a["completed_at"] >= 0 else None
            rows.append(_row(f"{iid}-{n}", f"{a['kind']} action", a["description"],
                             a["owner"], a["due_week"], closed=done))
    return rows


def _outcomes(wf):
    rows = []
    for (agent_id, period), card in sorted(wf.scorecards.items()):
        for k, o in enumerate(card["outcomes"], 1):
            if o["status"] != "not yet measured":
                continue
            got = [r for r in wf.outcome_reports if r["measure"] == o["measure"]
                   and r["period"] == period and r["agent_id"] == agent_id]
            done = (got[0]["time"], got[0]["reported_by"], f"Value {got[0]['value']}") if got else None
            rows.append(_row(f"OUT-{agent_id}-{period}-{k}", "outcome not yet measured",
                             o["measure"], o["owner"], o["expected_week"], closed=done))
    return rows


def _deferred(wf):
    rows, closes = [], _closes(wf)
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        if d.kind not in ("deferred_decision", "request"):
            continue
        owner, due = owner_and_due(d)
        c = closes.get(d.decision_id)
        rows.append(_row(d.decision_id, "deferred decision" if d.kind == "deferred_decision"
                         else "request", d.choice, owner, due,
                         closed=(c.decided_at, c.decided_by, c.choice) if c else None))
    return rows


def _follow_ups(wf):
    rows, closes = [], _closes(wf)
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        for m in filter(None, map(_FOLLOW.match, d.evidence)):
            item_id = f"{d.decision_id}-F"
            c = closes.get(item_id)
            rows.append(_row(item_id, FOLLOW_UP, m.group(1), m.group(2), int(m.group(3)),
                             closed=(c.decided_at, c.decided_by, c.choice) if c else None))
    return rows


def _row(item_id, kind, description, owner, due, closed=None):
    row = {"id": item_id, "kind": kind, "description": description, "owner": owner,
           "due_week": due, "open": closed is None, "since": 0}
    if closed:
        row.update(closed_at=closed[0], closed_by=closed[1], closed_with=closed[2])
    return row


# LISTING 9.2 START
def carry(wf, row, week):
    """The carry rule. An open item past its week is carried by every review held
    until it is closed with evidence or deferred by a recorded decision, whatever
    the review's format shows. Carried twice, it escalates."""
    held = {week_of(d.decided_at) for d in wf.decisions.values()
            if d.kind == "weekly_review" and d.decided_at >= row["since"]
            and row["due_week"] < week_of(d.decided_at) < week
            and d.decided_at < row.get("closed_at", d.decided_at + 1)}
    times = len(held)                     # distinct weeks it was carried
    escalated = row["open"] and times >= CARRIED_TWICE
    return {"times_carried": times, "escalated": escalated,
            "raise_with": MANAGER.get(row["owner"], "") if escalated else ""}
# LISTING 9.2 END


def _deferral_history(wf):
    """v1.0.1: item id to every deferral of it, in time order: the week it was moved to, by
    which decision, in which week. The latest sets the week it is next due; none is lost."""
    found = {}
    for d in sorted(wf.decisions.values(), key=lambda d: (d.decided_at, d.decision_id)):
        for m in filter(None, map(_DEFERS.match, d.evidence)):
            found.setdefault(m.group(1), []).append(
                {"to_week": int(m.group(2)), "by": d.decision_id, "week": week_of(d.decided_at)})
    return found


def _pursuits(wf):
    """v1.0.1: who is named to pursue an open item, and by which week (a recorded decision's
    line 'Pursued by <person>: <item>, by Week <n>'). Naming a person defers nothing."""
    found = {}
    for d in sorted(wf.decisions.values(), key=lambda d: (d.decided_at, d.decision_id)):
        for m in filter(None, map(_PURSUED.match, d.evidence)):
            found[m.group(2)] = {"pursued_by": m.group(1), "pursue_by_week": int(m.group(3)),
                                 "named_in": d.decision_id}
    return found


def obligations(wf, week, include_closed=False):
    """Every dated obligation, with owner, due week, weeks overdue and times carried. From
    v1.0.1 each row also keeps its original due week, every deferral, its age in weeks since
    that original date and the times it has been carried since then in all."""
    rows = (_mandate_reviews(wf) + _objectives_reviews(wf) + _development_plans(wf)
            + _incident_actions(wf) + _outcomes(wf) + _deferred(wf) + _follow_ups(wf))
    deferred, history, pursued = _deferrals(wf), _deferral_history(wf), _pursuits(wf)
    for row in rows:
        row["original_due_week"] = row["due_week"]
        row["deferrals"] = [x for x in history.get(row["id"], ())
                            if row["open"] or x["week"] <= week_of(row["closed_at"])]
        if row["id"] in deferred and row["open"]:
            row["due_week"], row["since"] = deferred[row["id"]]
            row["deferred"] = True
        row["weeks_overdue"] = max(0, week - row["due_week"]) if row["open"] else 0
        row.update(carry(wf, row, week))
        if row["raise_with"]:               # v1.0.9: a recorded move of the contact applies
            row["raise_with"] = escalation_contact(wf, row["owner"], week)
        whole = dict(row, due_week=row["original_due_week"], since=0)
        row["times_carried_total"] = carry(wf, whole, week)["times_carried"]
        end = week if row["open"] else week_of(row["closed_at"])
        row["age_weeks"] = max(0, end - row["original_due_week"])
        if row["id"] in pursued and row["open"]:
            row.update(pursued[row["id"]])
    rows = [r for r in rows if include_closed or r["open"]]
    return sorted(rows, key=lambda r: (not r["open"], r["due_week"], r["id"]))


def _history(r):
    """v1.0.1: the history an agenda line keeps for a rescheduled or pursued item."""
    out = ""
    if r.get("deferrals"):
        n = len(r["deferrals"])
        out += (f"; first due Week {r['original_due_week']}, rescheduled {n} "
                f"{'time' if n == 1 else 'times'}, {_weeks(r['age_weeks'])} since its first "
                f"date, carried {r['times_carried_total']} in all")
    if r.get("pursued_by"):
        out += f"; pursued by {r['pursued_by']} by Week {r['pursue_by_week']}"
    return out


# ----- The review ------------------------------------------------------------------------

def _stuck(wf, week):
    lo = at(week, 1) - 7 * 24 * 60
    items = sorted(i.item_id for i in wf.items.values() if i.cleared_at < 0)
    missed = [m["handoff_id"] for m in wf.missed if m["time"] >= lo]
    return {"open_items": items, "missed_handoffs": missed}


def _by_agent(wf, week):
    lo, rows = at(week, 1) - 7 * 24 * 60, []
    for agent_id in sorted(wf.agents):
        a = wf.agents[agent_id]
        checking = sorted({e.person_id for e in wf.efforts if e.agent_id == agent_id
                           and e.category == "verification" and lo <= e.at})
        rows.append({"agent": agent_id, "status": a.status, "mandate_version": a.mandate_version,
                     "stuck": sum(1 for i in wf.items.values()
                                  if i.agent_id == agent_id and i.cleared_at < 0),
                     "checking_by": checking})
    return rows


def assemble_agenda(wf, week, by="person"):
    """The four parts of the weekly review, from existing records only. By agent, it is the
    readout of Chapters 4 and 6: one line per agent. By person, it adds load by person and
    the dates, and lists what needs deciding."""
    if by not in REVIEW_BY:
        raise ValueError(f"Unknown review format: {by!r}")
    stuck = _stuck(wf, week)
    if by == "agent":
        # C09-03: the format changes what the manager sees, not which controls run. An item
        # carried twice is escalated in either format. C09-04: an open capacity follow-up is
        # also shown in either format until it is closed. This agenda shows only those two;
        # every other date stays out of view.
        rows = obligations(wf, week)
        required = [r for r in rows if r["escalated"]]
        follow = [r for r in rows if r["kind"] == FOLLOW_UP and not r["escalated"]]
        return {"by": by, "week": week, "stuck": stuck, "agents": _by_agent(wf, week),
                "escalated": required, "follow_ups": follow}
    view, last = workforce_view(wf, week), last_measured(wf, week)
    load = []
    for p, r in view["rows"].items():
        lm = (last or {}).get("rows", {}).get(p)
        over_projected = r["planned"] is not None and (r["projected"] or 0) > r["planned"]
        over_measured = bool(lm and lm["planned"] and lm["measured"] > lm["planned"])
        if over_projected or over_measured:  # lines on plan are not read out
            load.append({"person": p, "planned": r["planned"], "projected": r["projected"],
                         "last_measured": lm["measured"] if lm else None,
                         "last_measured_planned": lm["planned"] if lm else None,
                         "last_window": last["window"] if last else ""})
    dates = [r for r in obligations(wf, week) if r["due_week"] <= week or r["kind"] == FOLLOW_UP]
    decide = [f"Escalated: {r['id']} ({r['owner']})" for r in dates if r["escalated"]]
    decide += [f"Load: {x['person']} over plan" for x in load]
    return {"by": by, "week": week, "stuck": stuck, "load": load, "team": view["team"],
            "flags": view["flags"], "dates": dates, "to_decide": decide}


def _weeks(n):
    return f"{n} week" if n == 1 else f"{n} weeks"


def agenda_lines(agenda):
    """The agenda as lines of text, kept on the review's record as its evidence."""
    s = agenda["stuck"]
    lines = [f"Stuck: {len(s['open_items'])} open items, {len(s['missed_handoffs'])} missed handoffs"]
    if agenda["by"] == "agent":
        return lines + [f"Agent {a['agent']}: {a['status']}, mandate v{a['mandate_version']}, "
                        f"{a['stuck']} stuck, checking by {', '.join(a['checking_by']) or 'nobody'}"
                        for a in agenda["agents"]] + [
            f"Escalated, required in any format: {r['id']} ({r['owner']}, due Week "
            f"{r['due_week']}, carried {r['times_carried']}, raised with "
            f"{r['raise_with'] or 'nobody above the owner in the record'}{_history(r)})"
            for r in agenda.get("escalated", ())] + [
            f"Open until closed, in any format: {r['id']}: {r['description']} ({r['owner']}, "
            f"due Week {r['due_week']}{_history(r)})"
            for r in agenda.get("follow_ups", ())]
    lines += [f"Load: {x['person']} planned {x['planned']}, projected {x['projected']}, "
              f"last measured {x['last_measured']} of {x['last_measured_planned']} "
              f"({x['last_window']})" for x in agenda["load"]]
    lines += [f"{r['id']}: {r['description']} ({r['owner']}, due Week {r['due_week']}, "
              f"{_weeks(r['weeks_overdue'])} overdue, carried {r['times_carried']}"
              f"{', escalated' if r['escalated'] else ''}{_history(r)})" for r in agenda["dates"]]
    return lines


def _check_owned(wf, item, week):
    if "decision_id" in item:
        if item["decision_id"] not in wf.decisions:
            raise ValueError(f"No decision {item['decision_id']!r}")
        return
    if item.get("kind", "review_decision") not in OWNED_KINDS:
        raise ValueError(f"Not a review decision: {item.get('kind')!r}")
    if not isinstance(item.get("owner"), str):
        raise ValueError("Each decision has one owner")
    _person(wf, item["owner"], "The owner")
    if _week(item.get("due_week"), "The due week") < week:
        raise ValueError("A decision cannot be due in a week that has passed")
    _text(item.get("choice"), "The decision")
    _text(item.get("rationale"), "The rationale")
    evidence = item.get("evidence")
    if isinstance(evidence, str) or not evidence:
        raise ValueError("Each decision names the evidence it rests on")
    for x in evidence:
        _text(x, "Evidence")


def record_owned(wf, item, decided_by):
    """One decision with one owner and a due week, through the shared decision record.
    It may close an obligation (with evidence) or defer one to a named week."""
    week = week_of(wf.clock.now)
    _check_owned(wf, item, week)
    _no_absence_inference([item["choice"], item["rationale"]] + list(item.get("evidence", ())))
    follow = {r["id"] for r in _follow_ups(wf) if r["open"]}
    still = over_plan(wf, week)
    if still and follow & set(item.get("closes", ())):
        raise ValueError(f"Still over plan: {', '.join(still)}; the capacity follow-up stays open")
    evidence = list(item.get("evidence", ()))
    evidence += [f"Closes {x}" for x in item.get("closes", ())]
    evidence += [f"Defers {x} to Week {n}" for x, n in sorted(item.get("defers", {}).items())]
    if item.get("urgent"):
        evidence += [f"Urgent {item['urgent']} decision: {item['urgent_rationale']}"]
    conditions = f"Owner {item['owner']}; due Week {item['due_week']}"
    if item.get("conditions"):
        conditions += f". {item['conditions']}"
    return record_decision(wf, item.get("kind", "review_decision"),
                           item.get("subject", item["owner"]), item["choice"],
                           item["rationale"], decided_by, evidence, conditions)


def record_review(wf, week, decisions, decided_by="frances", by="person"):
    """Record the week's review and its decisions: three ordinary decisions at most, one
    owner each. More are allowed only when marked urgent for safety or compliance, with the
    reason recorded. An item may name a decision already recorded (for example an
    allocation) instead."""
    if _week(week, "The week") != week_of(wf.clock.now):
        raise ValueError("A review is recorded in its own week")
    _person(wf, decided_by, "The reviewer")
    decisions = list(decisions)
    urgent = [x for x in decisions if x.get("urgent")]
    for item in urgent:
        if item["urgent"] not in URGENT:
            raise ValueError(f"Urgent means one of {', '.join(URGENT)}: {item['urgent']!r}")
        _text(item.get("urgent_rationale"), "The reason the decision is urgent")
    if len(decisions) - len(urgent) > MAX_DECISIONS:
        raise ValueError(f"A review ends in {MAX_DECISIONS} ordinary decisions at most; more "
                         "only for an urgent safety or compliance decision, with its reason")
    for item in decisions:
        _check_owned(wf, item, week)
    agenda = assemble_agenda(wf, week, by)
    lines = agenda_lines(agenda) + [f"Decided: {x['decision_id']}" for x in decisions
                                    if "decision_id" in x]
    lines += [f"Urgent {x['urgent']} decision beyond the three: {x['urgent_rationale']}"
              for x in urgent]
    review = record_decision(
        wf, "weekly_review", f"Week {week}", f"Review by {by}",
        "Stuck and handed off; load by person; dates; decisions" if by == "person" else
        "Agent by agent: what is stuck, which handoffs failed, who is carrying the checking",
        decided_by, lines)
    made = [wf.decisions[x["decision_id"]] if "decision_id" in x else record_owned(wf, x, decided_by)
            for x in decisions]
    return review, made


# ----- Allocation and mandate review ------------------------------------------------------

def holder(wf, task, week=None):
    """Who carries a movable task in a week (by default, as last decided): the Week 26
    holder, or the person the latest allocation in effect by then moved it to."""
    if task not in MOVABLE:
        raise ValueError(f"Not a task that can be moved: {task!r}")
    found = MOVABLE[task]["holder"]
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        if d.kind != "capacity_allocation" or d.subject != task:
            continue
        if week is None or in_effect(d, week):
            found = [m.group(1) for m in map(_DELTA.match, d.evidence) if m and "+" in m.group(2)][0]
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        # v1.0.9: a recorded handover of the task on its holder's role change applies.
        if (d.kind == TASK_HANDOVER and d.subject == task and _line(d, "From") == found
                and (week is None or in_effect(d, week))):
            found = _line(d, "To")
    return found


def allocate(wf, task, from_person, to_person, decided_by, rationale, condition,
             from_week=None, evidence=(), trial_until=None):
    """Move a named task between people, only by a recorded decision of the agent's owner.
    The decision states the minutes each person gives and takes, and from which week."""
    if task not in MOVABLE:
        raise ValueError(f"Not a task that can be moved: {task!r}")
    spec = MOVABLE[task]
    if decided_by != wf.agents[spec["agent"]].owner:
        raise PermissionError("Only the agent's accountable owner moves its work between people")
    for p in (from_person, to_person):
        _person(wf, p, "Each person")
        if p not in spec["minutes"]:
            raise ValueError(f"No timing for {p} on this task")
    if from_person == to_person:
        raise ValueError("A task moves between two different people")
    if from_person != holder(wf, task):
        raise ValueError(f"{from_person} does not carry this task")
    _text(rationale, "The rationale")
    _text(condition, "The condition")
    now = week_of(wf.clock.now)
    from_week = now if from_week is None else _week(from_week, "The first week")
    if from_week < now:
        raise ValueError("An allocation cannot start in a week that has passed")
    trial = []
    if spec.get("trial"):
        if trial_until is None or _week(trial_until, "The trial's last week") < from_week:
            raise ValueError("A sample is a bounded trial: it needs a last week, not before "
                             "its first")
        trial = [f"Trial to Week {trial_until}", HELD]
    elif trial_until is not None:
        raise ValueError("Only a sample is run as a trial")
    full, kept, m = spec["units"], spec["checked"], spec["minutes"]
    give_units = full if from_person == spec["holder"] else kept
    take_units = full if to_person == spec["holder"] else kept
    give, take = give_units * m[from_person], take_units * m[to_person]
    lines = [f"{from_person} -{give} min a week", f"{to_person} +{take} min a week",
             f"From Week {from_week}"] + trial + list(evidence)
    return record_decision(wf, "capacity_allocation", task,
                           f"{spec['description']}: {from_person} to {to_person}",
                           rationale, decided_by, lines, condition)


def widening(current, amendments):
    """Every way an amendment would widen what the agent may do. Empty if none."""
    found = []
    for name in ("permitted_tasks", "permitted_data", "restricted_tasks", "approvers"):
        if name in amendments:
            added = set(amendments[name]) - set(getattr(current, name))
            if added:
                found.append(f"adds {name.replace('_', ' ')}: {', '.join(sorted(added))}")
    for name in ("prohibited_tasks", "approval_tasks"):
        if name in amendments:
            removed = set(getattr(current, name)) - set(amendments[name])
            if removed:
                found.append(f"removes {name.replace('_', ' ')}: {', '.join(sorted(removed))}")
    if "spending_limit" in amendments:
        limit = to_amount(amendments["spending_limit"])
        if limit is None:
            raise ValueError("The spending limit must be a valid amount")
        if limit > current.spending_limit:
            found.append(f"raises the spending limit to {limit}")
    return found


def review_mandate(wf, agent_id, outcome, decided_by, rationale, evidence,
                   next_review_week, amendments=None):
    """A mandate review confirms or amends what the agent is set up to do, and records the
    next review week. A review week passed is a date, not an expiry. An amendment may only
    narrow or keep authority: widening it is a different decision (Chapter 12)."""
    if not isinstance(agent_id, str) or agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    current = wf.mandate(agent_id)
    if current is None:
        raise ValueError("No mandate to review")
    _person(wf, decided_by, "The reviewer")
    if decided_by != wf.agents[agent_id].owner:
        raise PermissionError("Only the accountable owner reviews the mandate")
    if outcome not in REVIEW_OUTCOMES:
        raise ValueError(f"A review confirms or amends, not {outcome!r}")
    if isinstance(evidence, str) or not evidence:
        raise ValueError("A mandate review needs the evidence it read")
    evidence = [_text(x, "Evidence") for x in evidence]
    if _week(next_review_week, "The next review week") <= week_of(wf.clock.now):
        raise ValueError("The next review must be in a later week")
    amendments = dict(amendments or {})
    if outcome == "confirm" and amendments:
        raise ValueError("A confirmed mandate is not amended")
    unknown = set(amendments) - set(AMENDABLE)
    if unknown:
        raise ValueError(f"Not amended in a review: {', '.join(sorted(unknown))}")
    wider = widening(current, amendments)
    if wider:
        raise PermissionError("A review does not widen authority (Chapter 12): " + "; ".join(wider))
    d = record_decision(wf, "mandate_review", agent_id, f"{outcome} version {current.version}",
                        _text(rationale, "The rationale"), decided_by, evidence,
                        f"Next review Week {next_review_week}")
    if outcome == "amend":
        values = {name: amendments.get(name, getattr(current, name)) for name in AMENDABLE}
        values["spending_limit"] = str(values["spending_limit"])
        mandate_module.issue_mandate(wf, agent_id, decided_by, current.purpose,
                                     stopping_rule=current.stopping_rule,
                                     review_week=next_review_week, **values)
    return d


# ----- v1.0.1 (MAW-D98): objectives-sheet and development-plan reviews ----------------------

def _no_absence_inference(lines):
    """An absence of flags, reports or findings is recorded as an absence: a record may not
    say that nothing needed attention unless it says that was not established."""
    for x in lines:
        if isinstance(x, str) and _ABSENCE.search(x) and not x.startswith(NOT_ESTABLISHED):
            raise ValueError("No flags is not evidence that nothing needed attention: record "
                             f"the absence and what it does not establish: {x!r}")


def review_objectives(wf, agent_id, decided_by, rationale, evidence, next_review_week):
    """Hold the review an objectives sheet is due for, and keep the sheet unchanged until the
    next review week. Changing the sheet is a new version through set_objectives (Chapter 5);
    keeping it is recorded here. A target kept is not a target met."""
    if not isinstance(agent_id, str) or agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    sheet = wf.objectives_sheet(agent_id)
    if sheet is None:
        raise ValueError("No objectives sheet to review")
    _person(wf, decided_by, "The reviewer")
    if decided_by != wf.agents[agent_id].owner:
        raise PermissionError("Only the accountable owner reviews the objectives sheet")
    _text(rationale, "The rationale")
    if isinstance(evidence, str) or not evidence:
        raise ValueError("A review names the evidence it rests on")
    if _week(next_review_week, "The next review week") <= week_of(wf.clock.now):
        raise ValueError("The next review is in a later week")
    _no_absence_inference(list(evidence))
    return record_decision(wf, "objectives_review", agent_id,
                           f"Keep version {sheet.version} unchanged", rationale, decided_by,
                           [f"Objectives sheet version {sheet.version}, review Week "
                            f"{sheet.review_week}"] + list(evidence),
                           f"Next review Week {next_review_week}")


def record_development_plan(wf, person, owner, description, evidence, review_week):
    """A person's development plan as a dated obligation: its owner and its review week."""
    _person(wf, person, "The person")
    _person(wf, owner, "The plan's owner")
    _text(description, "The plan")
    if isinstance(evidence, str) or not evidence:
        raise ValueError("A plan names the records it rests on")
    if _week(review_week, "The review week") <= week_of(wf.clock.now):
        raise ValueError("The review is in a later week")
    return record_decision(wf, "development_plan", person, description,
                           "A development plan is reviewed on its date", owner,
                           list(evidence), f"Owner {owner}; Next review Week {review_week}")


def review_development_plan(wf, person, decided_by, outcome, rationale, evidence,
                            next_review_week):
    """Hold a development plan's review. Early evidence is recorded as early evidence."""
    _person(wf, person, "The person")
    _person(wf, decided_by, "The reviewer")
    due = [r for r in obligations(wf, week_of(wf.clock.now))
           if r["kind"] == PLAN_REVIEW and r["id"].startswith(f"DP-{person}-")]
    if not due:
        raise ValueError(f"No development plan review is open for {person}")
    if decided_by != due[0]["owner"]:
        raise PermissionError("The plan's owner holds its review")
    _text(outcome, "The outcome")
    _text(rationale, "The rationale")
    if isinstance(evidence, str) or not evidence:
        raise ValueError("A review names the evidence it rests on")
    if _week(next_review_week, "The next review week") <= week_of(wf.clock.now):
        raise ValueError("The next review is in a later week")
    _no_absence_inference(list(evidence))
    return record_decision(wf, "development_plan_review", person, outcome, rationale,
                           decided_by, list(evidence),
                           f"Owner {decided_by}; Next review Week {next_review_week}")


# ----- v1.0.8 (Chapter 15): a recorded role change supersedes the Chapter 3 plan line --------

ROLE_CHANGE = "role_change"
# The capacity a team records for one of its people (portfolio.record_capacity, Chapter 14).
RECORDED_CAPACITY = "reviewer_capacity"
_MINUTES_FOR_AGENT_WORK = "Minutes a week for agent work: "


def _from_week(decision):
    found = [int(m.group(1)) for m in map(_FROM.match, decision.evidence) if m]
    return found[0] if found else None


def role_change(wf, person, week):
    """The latest recorded role change in effect for the person in the week given, or None.
    A role change is in force only once it is on the record, and only from its own week."""
    found = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
             if d.kind == ROLE_CHANGE and d.subject == person and in_effect(d, week)]
    return found[-1] if found else None


def team_members(wf, week):
    """Chapter 9's team, less anyone whose recorded role change is in effect that week."""
    return tuple(p for p in TEAM if role_change(wf, p, week) is None)


def plan_line(wf, person, week):
    """The minutes a week the person has for agent work in the week given, and the basis.
    Before any role change: the Chapter 3 plan line (PLANNED), exactly as before. After one:
    the capacity the new team recorded for the new role from the role change's week on, or
    None while it is not established. The old plan line is never carried into a new role."""
    changed = role_change(wf, person, week)
    if changed is None:
        return PLANNED.get(person), ("Chapter 3 plan" if person in PLANNED else
                                     "not in the plan")
    start = _from_week(changed)
    rows = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == RECORDED_CAPACITY and d.subject == person and in_effect(d, week)
            and (_from_week(d) or 0) >= start]
    if not rows:
        return None, (f"not established in the new role (role change {changed.decision_id}, "
                      f"from Week {start}, supersedes the Chapter 3 plan line)")
    d = rows[-1]
    value = [x[len(_MINUTES_FOR_AGENT_WORK):] for x in d.evidence
             if x.startswith(_MINUTES_FOR_AGENT_WORK)][0]
    return int(value), (f"the new role: recorded by {d.decided_by} ({d.decision_id}) from "
                        f"Week {_from_week(d)}, on the new team's plan (role change "
                        f"{changed.decision_id})")


# ----- v1.0.9 (C15-08): what a role change leaves outside capacity paths ------------------
# A person's escalation contact (MANAGER) and a movable task they hold (holder) move only by a
# recorded decision of their own, made while the holder's recorded role change is in effect,
# naming the receiver and the handover. The rule is in force only once such a decision is on
# the record (the v1.0.6 to v1.0.8 pattern): before it, MANAGER, the Week 26 holder and every
# allocation read exactly as before. No minutes move here; capacity is checked by the caller.
ESCALATION_CONTACT = "escalation_contact"
TASK_HANDOVER = "task_handover"


def _line(decision, key):
    found = [x[len(key) + 2:] for x in decision.evidence if x.startswith(f"{key}: ")]
    return found[0] if found else None


def escalation_contact(wf, person, week):
    """Who the person's escalated items are raised with in the week: the latest recorded move
    in effect, or MANAGER as before."""
    found = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
             if d.kind == ESCALATION_CONTACT and d.subject == person and in_effect(d, week)]
    return _line(found[-1], "To") if found else MANAGER.get(person, "")


def _moved_on_role_change(wf, holder_now, to_person, from_week, rationale, handover):
    _person(wf, holder_now, "The holder")
    _person(wf, to_person, "The receiver")
    if role_change(wf, holder_now, _week(from_week, "The first week")) is None:
        raise PermissionError(f"{holder_now} has no recorded role change in effect in Week "
                              f"{from_week}: nothing moves on a role change that is not recorded")
    if to_person == holder_now:
        raise ValueError("A duty left behind is given to someone else")
    _text(rationale, "The rationale")
    return _text(handover, "The handover")


def move_escalation_contact(wf, person, to_person, from_week, decided_by, rationale, handover,
                            evidence=()):
    """Move the person's escalation contact from a holder who has changed role."""
    _person(wf, person, "The person")
    _person(wf, decided_by, "Decided by")
    current = escalation_contact(wf, person, from_week)
    if not current:
        raise ValueError(f"{person} has no escalation contact to move")
    handover = _moved_on_role_change(wf, current, to_person, from_week, rationale, handover)
    if to_person == person:
        raise ValueError("Escalations are raised with someone other than the person")
    return record_decision(wf, ESCALATION_CONTACT, person,
                           f"Escalations for {person}: {current} to {to_person}", rationale,
                           decided_by, [f"From: {current}", f"To: {to_person}",
                                        f"From Week {from_week}", f"Handover: {handover}"]
                           + list(evidence))


def hand_over_task(wf, task, to_person, from_week, decided_by, rationale, handover,
                   evidence=()):
    """Hand a movable task over from a holder who has changed role, by the agent's owner."""
    if task not in MOVABLE:
        raise ValueError(f"Not a task that can be moved: {task!r}")
    spec = MOVABLE[task]
    if decided_by != wf.agents[spec["agent"]].owner:
        raise PermissionError("Only the agent's accountable owner moves its work between people")
    current = holder(wf, task, from_week)
    handover = _moved_on_role_change(wf, current, to_person, from_week, rationale, handover)
    return record_decision(wf, TASK_HANDOVER, task,
                           f"{spec['description']}: {current} to {to_person}", rationale,
                           decided_by, [f"From: {current}", f"To: {to_person}",
                                        f"From Week {from_week}", f"Handover: {handover}"]
                           + list(evidence))
