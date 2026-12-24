"""Chapter 14: scaling without losing control. The portfolio, and retiring an agent.

A firm-wide view shows what the agents share: model versions, data, credentials and the
people who review them. It does not take responsibility for what any one agent does away
from the team that uses it. The platform team keeps the inventory, identifies shared
exposure, notifies the teams and may impose a safety restriction; each team sets its
mandates, assesses its own work, re-tests and decides each duty's disposition.

Retirement is a procedure, not a switch: list the agent's work from its purpose, its
activity record and its users; check each duty's permission as well as its accuracy; give
every duty an accountable disposition; re-point every handoff; tell everyone who relied on
it; run in parallel and confirm five things; remove each access; keep the record; then
retire. The shared retirement safeguard (core.safeguard.retirement_holds) is consulted on
every path to retired once the retirement rule is on the record. Stopping an unsafe agent is
different, and never waits for any of this.

Nothing here writes a new kind of event. Every entry is an ordinary recorded decision, an
effort, a run or a status change, so the whole of it replays from the event record. Nothing
here creates permission after the fact.

v1.0.8 (Chapter 15, code only): a recorded role change supersedes a person's Chapter 3 plan
line from its week, so capacity_of, reviewer_load and transfer_review read the new role's
recorded capacity (or none), never the old line; a capacity may be recorded from a week; and
a second review transfer to the same receiver adds to the first instead of replacing it.
Every record without a role change, a dated capacity or a second transfer reads as before.
"""
import hashlib

from ..core import safeguard
from ..core.decisions import record_decision
from ..core.safeguard import (CENTRAL_LIFT, CENTRAL_RESTRICTION, DISPOSITIONS, DUTY_SOURCES,
                              RETIREMENT_RULE, RT_ACCESS_INVENTORY, RT_ACCESS_REMOVED,
                              RT_DISPOSITION, RT_DUTY, RT_INVENTORY, RT_NOTICE, RT_OPENED,
                              RT_PARALLEL, RT_PERMISSION, RT_RECORD, RT_REPOINT, line, lines)
from . import mandate, registry, review, workmap

ENTRY = "portfolio_entry"
TEAM = "portfolio_team"
ALLOCATION = "reviewer_allocation"
NOTICE = "shared_change_notice"
ASSESSMENT = "shared_change_assessment"
TREATMENT = "authority_treatment"
CHECK = "parallel_check"
CAPACITY = "replacement_capacity"
# C14-06: a reviewer's capacity recorded by their team, a review moved between reviewers
# inside one team, and its handover.
REVIEWER_CAPACITY = "reviewer_capacity"
TRANSFER = "review_transfer"
HANDOVER = "review_handover"
DEPENDENCIES = ("model version", "data", "credential", "reviewer")
IN_USE = ("active", "restricted")
# The platform team, across the firm: Julia Brandt leads it (Chapter 6).
PLATFORM = ("julia", "platform")
RULE_TEXT = ("From now on no agent is retired until its work is accounted for and its access "
             "is removed; switching an agent off is a suspension, not a retirement")

# C14-01. What the record can hold about an external action, and the treatment each allows.
# Tasks that send to people outside the firm, in any mandate in the record.
EXTERNAL_TASKS = ("send_client_communication", "send_client_email", "send_client_reminder")
# Decisions that authorize an agent's external action, bound to it by an "Agent:" line.
AUTHORIZATION_KINDS = ("client_authorization", "authority_activation", "external_authorization")
PROHIBITION_KINDS = ("external_prohibition",)
EVIDENCE = {
    "explicit_authorization": "the record holds an explicit authorization",
    "explicit_prohibition": "the record holds an explicit prohibition",
    "authorization_missing": "the record holds no authorization and no prohibition: "
                             "authorization evidence is simply missing",
}
BRANCHES = {
    "authorized_not_documented": "External sending authorized but not documented in the "
                                 "listing: record the governance gap and disclose it",
    "not_authorized": "External sending not authorized: an incident of an action outside "
                      "authority, whatever its accuracy",
    "cannot_be_established": "Authorization cannot be established: record the uncertainty and "
                             "restrict external sending pending review",
}
# Which treatments each kind of evidence allows. Missing evidence never becomes permission;
# which of the two remaining treatments applies is the owner's ruling, not the code's.
ALLOWED = {"explicit_authorization": ("authorized_not_documented",),
           "explicit_prohibition": ("not_authorized",),
           "authorization_missing": ("not_authorized", "cannot_be_established")}
PARALLEL_TESTS = (
    "every required duty is covered",
    "outputs meet the agreed standard",
    "downstream users receive what they need",
    "the replacement's workload fits approved capacity",
    "no undocumented external action is carried over",
)


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a named, known person: {person!r}")
    return person


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be written down")
    return value.strip()


def _kind(wf, kind, subject=None):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == kind and (subject is None or d.subject == subject)]


def _next_id(wf, kind, prefix):
    return f"{prefix}{len({d.subject for d in _kind(wf, kind)}) + 1:03d}"


def week_of(t):
    return t // (7 * 24 * 60) + 1


# ----- The firm-wide view -----------------------------------------------------------------

def add_team(wf, team_id, name, lead, recorded_by):
    """A team that uses agents, named by its work, and the person or group who leads it."""
    if team_id in {d.subject for d in _kind(wf, TEAM)}:
        raise ValueError(f"Team already recorded: {team_id}")
    _person(wf, lead, "The team lead")
    return record_decision(wf, TEAM, team_id, _text(name, "The team's name"),
                           "Recorded in the firm-wide inventory", recorded_by, [f"Lead: {lead}"])


def teams(wf):
    return {d.subject: {"name": d.choice, "lead": line(d, "Lead")} for d in _kind(wf, TEAM)}


def record_entry(wf, agent_id, team, model_version, data, credential, reviewers, client_data,
                 recorded_by):
    """One agent's place in the inventory: its owning team and what it depends on."""
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    if team not in teams(wf):
        raise ValueError(f"Unknown team: {team!r}")
    if not isinstance(client_data, bool):
        raise ValueError("client_data must be True or False")
    for p in reviewers:
        _person(wf, p, "A reviewer")
    ev = [f"Team: {team}", f"Model version: {_text(model_version, 'The model version')}"]
    ev += [f"Data: {x}" for x in data] + ([f"Credential: {credential}"] if credential else [])
    ev += [f"Reviewer: {p}" for p in reviewers]
    ev.append(f"Client data: {'yes' if client_data else 'no'}")
    return record_decision(wf, ENTRY, agent_id, f"{agent_id} in {team}",
                           "Recorded in the firm-wide inventory", recorded_by, ev)


def entry(wf, agent_id):
    found = _kind(wf, ENTRY, agent_id)
    if not found:
        return None
    d = found[-1]
    return {"team": line(d, "Team"), "model version": line(d, "Model version"),
            "data": lines(d, "Data"), "credential": line(d, "Credential"),
            "reviewer": lines(d, "Reviewer"), "client_data": line(d, "Client data") == "yes"}


def test_pack(wf, agent_id):
    """The agent's latest test-pack run, or None if it has never had one."""
    runs = [t for t in wf.test_runs if t["agent_id"] == agent_id]
    return runs[-1] if runs else None


def portfolio_view(wf):
    """Every agent in use: owning team and person, mandate or none, review date, test pack and
    dependencies, with what is missing. The client's own systems are listed as the client's."""
    rows = []
    for a in sorted(wf.agents.values(), key=lambda x: x.agent_id):
        if a.status not in IN_USE:
            continue
        e, m, t = entry(wf, a.agent_id), wf.mandate(a.agent_id), test_pack(wf, a.agent_id)
        row = {"agent_id": a.agent_id, "name": a.name, "status": a.status, "origin": a.origin,
               "team": e["team"] if e else "", "owner": a.owner,
               "mandate": m.version if m else None, "review_week": m.review_week if m else None,
               "test_pack": (f"{t['passed']} of {t['cases']} passed, Week {week_of(t['time'])}"
                             if t else None),
               "dependencies": {k: e[k] for k in DEPENDENCIES} if e else {}, "missing": []}
        if a.origin != "kellbrook":
            row["missing"] = ["the client's own system: the client's to manage"]
        else:
            row["missing"] = [x for x, gap in (
                ("no owning team", not e), ("no named owner", not a.owner),
                ("no mandate", m is None), ("no review date", m is None),
                ("no test pack", t is None)) if gap]
        rows.append(row)
    return rows


def shared_dependencies(wf):
    """Agents grouped by model version, data, credential and reviewer, across teams. Only a
    dependency held by more than one agent is listed; across_teams marks those that cross."""
    out = {k: {} for k in DEPENDENCIES}
    for a in sorted(wf.agents.values(), key=lambda x: x.agent_id):
        e = entry(wf, a.agent_id)
        if a.status not in IN_USE or e is None:
            continue
        for k in DEPENDENCIES:
            values = e[k] if isinstance(e[k], list) else [e[k]]
            for v in filter(None, values):
                out[k].setdefault(v, []).append((e["team"], a.agent_id))
    return {k: {v: {"agents": rows, "teams": sorted({t for t, _ in rows}),
                    "across_teams": len({t for t, _ in rows}) > 1}
                for v, rows in sorted(found.items()) if len(rows) > 1}
            for k, found in out.items()}


# ----- C14-03: one reviewer's combined load across teams ----------------------------------

def allocate_reviewer(wf, team, person, minutes, from_week, decided_by, basis):
    """A team's planned allocation of one reviewer's minutes a week, as the team records it."""
    if team not in teams(wf):
        raise ValueError(f"Unknown team: {team!r}")
    _person(wf, person, "The reviewer")
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0:
        raise ValueError("Minutes a week must be a whole number")
    return record_decision(wf, ALLOCATION, team, f"{person} {minutes} min a week",
                           _text(basis, "The basis"), decided_by,
                           [f"Person: {person}", f"Minutes a week: {minutes}",
                            f"From Week {from_week}"])


def _team_agents(wf, team):
    return {a for a in wf.agents if (entry(wf, a) or {}).get("team") == team}


def _reviewer_teams(wf, person, week=None):
    """The teams whose agents name the person as a reviewer. For a given week (C14-06), also
    any team with an allocation of the person's minutes in effect that week or minutes
    measured on its agents that week; a team whose allocation for the person has ended, and
    on whose agents nothing was measured that week, is not counted for that week."""
    named = set()
    for a in wf.agents:
        e = entry(wf, a)
        if e and person in e["reviewer"]:
            named.add(e["team"])
    if week is None:
        return sorted(named)
    allocated = {d.subject for d in _kind(wf, ALLOCATION) if line(d, "Person") == person}
    m = review.measured(wf, person, week)
    found = set()
    for t in named | allocated:
        agents = _team_agents(wf, t)
        spent = sum(n for a, n in m["by_agent"].items() if a in agents) if m else 0
        if ((_planned(wf, t, person, week) or 0) > 0 or spent > 0
                or (t in named and t not in allocated)):
            found.add(t)
    return sorted(found)


def _planned(wf, team, person, week):
    rows = [d for d in _kind(wf, ALLOCATION, team) if line(d, "Person") == person
            and review.in_effect(d, week)]
    return int(line(rows[-1], "Minutes a week")) if rows else None


def reviewer_load(wf, person, week):
    """C14-03: one person's review load across every team that names them, as planned,
    projected and measured, against their capacity. Reuses Chapter 9's figures: capacity is
    review.PLANNED; projected is review.estimated (C09-01), split by team on the last full
    measured week, or the team's own allocation where nothing is measured yet; measured is
    review.measured, split by the agents of each team. A shared reviewer is flagged only when
    a combined figure exceeds capacity, never merely because the reviewer is shared."""
    _person(wf, person, "The reviewer")
    capacity, capacity_basis = capacity_of(wf, person, week)     # v1.0.8: for that week
    names = _reviewer_teams(wf, person, week)
    measured = review.measured(wf, person, week)
    weeks = [w for w in range(review.FIRST_FULL_WEEK, week)
             if review.measured(wf, person, w) is not None]
    last = review.measured(wf, person, weeks[-1]) if weeks else None
    rows = {}
    for t in names:
        agents = _team_agents(wf, t)
        own = lambda m: sum(n for a, n in m["by_agent"].items() if a in agents)
        rows[t] = {"planned": _planned(wf, t, person, week),
                   "measured": own(measured) if measured else None,
                   "last_measured": own(last) if last else None}
    for t in names:
        lm = rows[t]["last_measured"]
        if lm:
            # C09-01: the last full measured week, plus an allocation change in effect in the
            # week given but not in that one (C14-06: a review moved to another reviewer).
            then, now = _planned(wf, t, person, weeks[-1]), rows[t]["planned"]
            delta = now - then if now is not None and then is not None else 0
            rows[t]["projected"], rows[t]["projected_basis"] = lm + delta, (
                f"Week {weeks[-1]} measured, the last full measured week (C09-01)"
                + (f", with the allocation change of {delta:+d} in effect" if delta else ""))
        else:
            rows[t]["projected"], rows[t]["projected_basis"] = rows[t]["planned"], (
                "the team's allocation: nothing measured yet")
    combined, flags = {}, []
    for basis in ("planned", "projected", "measured"):
        values = [rows[t][basis] for t in names]
        combined[basis] = None if not values or None in values else sum(values)
        if not names:
            # Named as a reviewer by no team this week: nothing planned or projected.
            combined[basis] = (measured["total"] if measured else None) if basis == \
                "measured" else 0
        if capacity is None or combined[basis] is None:
            continue
        alone = [t for t in names if rows[t][basis] > capacity]
        if combined[basis] > capacity:
            flags.append(f"{basis}: combined {combined[basis]} exceeds capacity {capacity} "
                         + ("while each team's figure fits alone" if not alone else
                            f"({', '.join(alone)} alone exceeds it)"))
    return {"person": person, "week": week, "capacity": capacity,
            "capacity_basis": capacity_basis,
            "teams": rows, "combined": combined, "flags": flags,
            "estimated": review.estimated(wf, person, week),
            "measured_window": measured["window"] if measured else
            review.window_text(*review.window(week)) + " (not complete in the record)"}


def capacity_of(wf, person, week=None):
    """A reviewer's minutes a week for agent work, and its basis: Chapter 3's plan line
    (review.PLANNED) where the person is in it, or else the capacity their team recorded on
    Chapter 6's basis (C14-06). None where neither exists: capacity not established.

    v1.0.8: read for a week (by default the record's current week). A recorded role change
    in effect that week supersedes the Chapter 3 plan line: the capacity is the one the new
    team recorded for the new role (review.plan_line), or None until it is recorded. A
    capacity recorded from a week applies from that week."""
    week = week_of(wf.clock.now) if week is None else week
    if review.role_change(wf, person, week) is not None:
        return review.plan_line(wf, person, week)
    if person in review.PLANNED:
        return review.PLANNED[person], "review.PLANNED (the Chapter 3 plan, Chapter 6)"
    found = [d for d in _kind(wf, REVIEWER_CAPACITY, person) if review.in_effect(d, week)]
    if not found:
        return None, "not in the plan: capacity not established"
    d = found[-1]
    start = [x for x in d.evidence if x.startswith("From Week ")]
    return int(line(d, "Minutes a week for agent work")), (
        f"recorded by {d.decided_by} ({d.decision_id}): available "
        f"{line(d, 'Available minutes')} less {line(d, 'Carried by the team plan')} the team's "
        "plan carries (Chapter 6's basis)" + (f", {start[0][0].lower()}{start[0][1:]}"
                                              if start else ""))


def record_capacity(wf, person, team, available, carried, decided_by, basis, from_week=None):
    """C14-06: a reviewer's minutes a week for agent work, recorded by their own team on
    Chapter 6's basis (available minutes less what the team's plan already carries), for a
    person who is not in Chapter 3's plan.

    v1.0.8: from_week, when given, is the week the capacity applies from. A person in
    Chapter 3's plan may have a capacity recorded only for a new role: from a week in which a
    recorded role change into this team is in effect."""
    _person(wf, person, "The reviewer")
    if person in review.PLANNED:
        changed = (review.role_change(wf, person, from_week)
                   if isinstance(from_week, int) else None)
        if changed is None:
            raise ValueError(f"{person}'s capacity is already in the plan (review.PLANNED)")
        if line(changed, "To team") != team:
            raise ValueError(f"{person}'s recorded role change is not into {team}")
    if from_week is not None and (isinstance(from_week, bool) or not isinstance(from_week, int)
                                  or from_week < 1):
        raise ValueError("The first week must be a week number")
    if team not in teams(wf):
        raise ValueError(f"Unknown team: {team!r}")
    if decided_by != teams(wf)[team]["lead"]:
        raise PermissionError("A team records its own reviewers' capacity")
    for n in (available, carried):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError("Minutes must be whole numbers")
    if carried > available:
        raise ValueError("The plan cannot carry more than the available minutes")
    minutes = available - carried
    return record_decision(wf, REVIEWER_CAPACITY, person,
                           f"{person} {minutes} min a week for agent work",
                           _text(basis, "The basis"), decided_by,
                           [f"Team: {team}", f"Available minutes: {available}",
                            f"Carried by the team plan: {carried}",
                            f"Minutes a week for agent work: {minutes}"]
                           + ([f"From Week {from_week}"] if from_week is not None else []))


def record_role_change(wf, person, from_team, to_team, role, from_week, decided_by,
                       appointed_by, rationale):
    """v1.0.8: a person moves from one team to another, from a week. Recorded by the lead of
    the team they leave, naming who appointed them. From that week the person's Chapter 3
    plan line no longer applies (review.plan_line): their capacity is what the new team
    records for the new role (record_capacity with from_week), or not established. Every
    week before it reads exactly as it did. Their duties move by their own records."""
    _person(wf, person, "The person")
    _person(wf, appointed_by, "Appointed by")
    for t in (from_team, to_team):
        if t not in teams(wf):
            raise ValueError(f"Unknown team: {t!r}")
    if from_team == to_team:
        raise ValueError("A role change moves a person between two teams")
    if decided_by != teams(wf)[from_team]["lead"]:
        raise PermissionError("The team a person leaves records the move")
    if isinstance(from_week, bool) or not isinstance(from_week, int) or \
            from_week < week_of(wf.clock.now):
        raise ValueError("A role change takes effect from this week or a later one")
    if review.role_change(wf, person, from_week) is not None:
        raise ValueError(f"{person} already has a role change in effect in Week {from_week}")
    old = review.PLANNED.get(person)
    return record_decision(
        wf, review.ROLE_CHANGE, person, f"{person}: {_text(role, 'The role')}, from Week "
        f"{from_week}", _text(rationale, "The rationale"), decided_by,
        [f"From team: {from_team}", f"To team: {to_team}", f"Role: {role.strip()}",
         f"Appointed by: {appointed_by}", f"From Week {from_week}",
         (f"Supersedes: the Chapter 3 plan line ({old} min a week) from Week {from_week}"
          if old is not None else "Supersedes: no Chapter 3 plan line"),
         "Capacity in the new role: recorded by the new team from its own plan, before any "
         "review is allocated"])


def transfer_review(wf, team, agent_id, from_person, to_person, minutes, from_week, decided_by,
                    qualification, rationale):
    """C14-06: move one team's review of an agent to a qualified reviewer inside that team,
    only after the receiver's capacity is verified with the existing figures (planned,
    projected and measured). An overload is never simply moved: if the receiver has no
    established capacity, or would exceed it, the transfer is refused, and the team restricts
    the affected work until qualified capacity exists. Returns the decision id."""
    if team not in teams(wf):
        raise ValueError(f"Unknown team: {team!r}")
    e = entry(wf, agent_id)
    if not e or e["team"] != team:
        raise ValueError(f"{agent_id} is not one of {team}'s agents")
    if decided_by != teams(wf)[team]["lead"]:
        raise PermissionError("The team that uses the agent decides who reviews it")
    _person(wf, from_person, "The current reviewer")
    _person(wf, to_person, "The receiving reviewer")
    if from_person not in e["reviewer"] or to_person == from_person:
        raise ValueError(f"{from_person} must review {agent_id} now, and the receiver differ")
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
        raise ValueError("Minutes a week must be a positive whole number")
    qualification = _text(qualification, "The receiver's qualification")
    cap, basis = capacity_of(wf, to_person, from_week)
    if cap is None:
        raise PermissionError(f"No qualified capacity: {to_person}'s capacity is not "
                              "established; restrict the work until it is")
    home = _kind(wf, REVIEWER_CAPACITY, to_person)
    if home and line(home[-1], "Team") != team:
        raise ValueError(f"{to_person} is not in {team}")
    before = reviewer_load(wf, to_person, from_week)
    weeks = [w for w in range(review.FIRST_FULL_WEEK, from_week)
             if review.measured(wf, to_person, w) is not None]
    last = weeks[-1] if weeks else None
    now = {"planned": before["combined"]["planned"] or 0,
           "projected": before["combined"]["projected"] or 0,
           "measured": review.measured(wf, to_person, last)["total"] if last else 0}
    after = {k: v + minutes for k, v in now.items()}
    over = [f"{k} {after[k]}" for k in after if after[k] > cap]
    if over:
        raise PermissionError(f"No qualified capacity: {to_person} would carry "
                              f"{', '.join(over)} of {cap}; restrict the work until there is")
    giver = reviewer_load(wf, from_person, from_week)
    g = giver["combined"]
    ev = [f"Team: {team}", f"Agent: {agent_id}", f"From: {from_person}", f"To: {to_person}",
          f"Minutes a week: {minutes}", f"Effective: Week {from_week}",
          f"Qualification: {qualification}", f"Capacity of {to_person}: {cap} ({basis})",
          f"Verified, {to_person}, Week {from_week}: planned {now['planned']} to "
          f"{after['planned']}, projected {now['projected']} to {after['projected']}, measured "
          f"({f'Week {last}' if last else 'no full week measured yet'}) {now['measured']} to "
          f"{after['measured']}; each within {cap}",
          f"{from_person} before, Week {from_week}: planned {g['planned']}, projected "
          f"{g['projected']}, against {giver['capacity']}",
          f"{from_person} after, Week {from_week}: planned {(g['planned'] or 0) - minutes}, "
          f"projected {(g['projected'] or 0) - minutes}, against {giver['capacity']}"]
    d = record_decision(wf, TRANSFER, agent_id, f"{teams(wf)[team]['name']}: review of "
                        f"{agent_id} moves from {from_person} to {to_person}, {minutes} min a "
                        f"week, from Week {from_week}",
                        _text(rationale, "The rationale"), decided_by, ev)
    # v1.0.8: the giver keeps any other allocation in the team and the receiver adds to any
    # allocation they already hold there, so a second transfer never overwrites the first.
    gave, held = _planned(wf, team, from_person, from_week), _planned(wf, team, to_person,
                                                                      from_week)
    allocate_reviewer(wf, team, from_person, max(0, (gave or 0) - minutes), from_week,
                      decided_by,
                      f"Review of {agent_id} transferred to {to_person} ({d.decision_id})")
    allocate_reviewer(wf, team, to_person, (held or 0) + minutes, from_week, decided_by,
                      f"Review of {agent_id} transferred from {from_person} ({d.decision_id}); "
                      "capacity verified first")
    return d.decision_id


def record_handover(wf, transfer_id, handed_over, recorded_by):
    """C14-06: the handover of a transferred review, then the inventory and the agent's
    listing name the new reviewer. handed_over lists what was handed over."""
    if transfer_id not in wf.decisions or wf.decisions[transfer_id].kind != TRANSFER:
        raise ValueError(f"Unknown review transfer: {transfer_id!r}")
    if _kind(wf, HANDOVER, transfer_id):
        raise ValueError(f"{transfer_id} is already handed over")
    t = wf.decisions[transfer_id]
    agent_id, team = t.subject, line(t, "Team")
    giver, receiver = line(t, "From"), line(t, "To")
    if recorded_by != teams(wf)[team]["lead"]:
        raise PermissionError("The team records the handover of its own review")
    items = [_text(x, "A handover item") for x in handed_over]
    if not items:
        raise ValueError("A handover lists what was handed over")
    d = record_decision(wf, HANDOVER, transfer_id, f"Review of {agent_id} handed over by "
                        f"{giver} to {receiver}", "A review moves only with a handover",
                        recorded_by, [f"Agent: {agent_id}", f"From: {giver}", f"To: {receiver}"]
                        + [f"Handed over: {x}" for x in items])
    e = entry(wf, agent_id)
    record_entry(wf, agent_id, team, e["model version"], e["data"], e["credential"],
                 [receiver if p == giver else p for p in e["reviewer"]], e["client_data"],
                 recorded_by)
    a = wf.agents[agent_id]
    registry.assign_owner(wf, agent_id, a.owner, receiver, recorded_by,
                          f"Review transferred ({transfer_id}) and handed over ({d.decision_id})")
    return d.decision_id


# ----- C14-04: a shared change, and a central stop ----------------------------------------

def exposure(wf, dependency, value):
    """Every agent in use that depends on one shared thing, by team."""
    if dependency not in DEPENDENCIES:
        raise ValueError(f"Unknown dependency: {dependency!r}")
    out = {}
    for a in sorted(wf.agents):
        e = entry(wf, a)
        if not e or wf.agents[a].status not in IN_USE:
            continue
        held = e[dependency] if isinstance(e[dependency], list) else [e[dependency]]
        if value in held:
            out.setdefault(e["team"], []).append(a)
    return out


def notify_change(wf, change_id, dependency, value, what, deadline, decided_by):
    """Notice to every affected team, one record each, with a deadline for its assessment."""
    if decided_by not in PLATFORM:
        raise PermissionError("Shared exposure is the platform team's to identify and notify")
    affected = exposure(wf, dependency, value)
    if not affected:
        raise ValueError(f"Nothing in use depends on {dependency} {value}")
    made = []
    for team, agents in sorted(affected.items()):
        made.append(record_decision(
            wf, NOTICE, change_id, _text(what, "The change"), "A shared dependency changes; "
            "the team assesses the impact on its own work", decided_by,
            [f"Team: {team}", f"Lead: {teams(wf)[team]['lead']}"] +
            [f"Agent: {a}" for a in agents] +
            [f"Dependency: {dependency} {value}", f"Deadline: {_text(deadline, 'The deadline')}"]))
    return made


def assess_change(wf, change_id, team, decided_by, finding, retest_needed):
    """The team's own assessment of a shared change, against its own mandates."""
    if not any(line(d, "Team") == team for d in _kind(wf, NOTICE, change_id)):
        raise ValueError(f"Team {team} was not notified of {change_id}")
    return record_decision(wf, ASSESSMENT, change_id, _text(finding, "The finding"),
                           "Each team assesses its own work", decided_by,
                           [f"Team: {team}", f"Re-test needed: {'yes' if retest_needed else 'no'}"])


def central_restriction(wf, change_id, agents, decided_by, rationale):
    """The platform team restricts each affected agent through the existing status path, and
    records one restriction that holds them all until it is lifted and each has re-tested."""
    if decided_by not in PLATFORM:
        raise PermissionError("A central restriction is the platform team's")
    agents = sorted(agents)
    for a in agents:
        if a not in wf.agents or wf.agents[a].status not in IN_USE:
            raise ValueError(f"{a} is not in use")
        if wf.agents[a].kind != "agent":
            raise ValueError(f"{a} is not an agent configuration")
    sid = _next_id(wf, CENTRAL_RESTRICTION, "CR")
    d = record_decision(wf, CENTRAL_RESTRICTION, sid, f"Restrict {', '.join(agents)}",
                        _text(rationale, "The rationale"), decided_by,
                        [f"Change: {change_id}"] + [f"Agent: {a}" for a in agents] +
                        ["Lifted only by the platform team; each agent resumes only after its "
                         "own team's passing re-test"])
    for a in agents:
        if wf.agents[a].status == "active":
            mandate.change_status(wf, a, "restricted", decided_by, rationale,
                                  [f"Central restriction {sid} ({d.decision_id})"])
    return sid


def lift_central_restriction(wf, sid, decided_by, rationale, evidence):
    """The platform team lifts its restriction. No agent is resumed here, and nothing else
    that holds an agent is cleared."""
    if decided_by not in PLATFORM:
        raise PermissionError("Only the platform team lifts a central restriction")
    found = _kind(wf, CENTRAL_RESTRICTION, sid)
    if not found:
        raise ValueError(f"Unknown central restriction: {sid!r}")
    if _kind(wf, CENTRAL_LIFT, sid):
        raise ValueError(f"{sid} is already lifted")
    return record_decision(wf, CENTRAL_LIFT, sid, f"Lift {sid}", _text(rationale, "The rationale"),
                           decided_by, list(evidence) + ["No agent is resumed by this lift"])


def restricted_by(wf, agent_id):
    """Central restrictions naming the agent, with whether each still holds it."""
    holds = safeguard.central_holds(wf, agent_id)
    return [{"restriction": d.subject, "lifted": bool(_kind(wf, CENTRAL_LIFT, d.subject)),
             "holds": [h for h in holds if h.split(";")[0].split()[2] == d.subject]}
            for d in _kind(wf, CENTRAL_RESTRICTION) if agent_id in lines(d, "Agent")]


# ----- C14-02: retirement as a procedure --------------------------------------------------

def require_retirement_procedure(wf, decided_by, rationale):
    """The firm adopts the retirement rule, as a recorded decision. Until it is on the record,
    retirement is as Chapters 1 to 13 tell it."""
    if safeguard.retirement_rule_in_force(wf):
        raise ValueError("The retirement rule is already in force")
    return record_decision(wf, RETIREMENT_RULE, "retirement", RULE_TEXT, rationale, decided_by,
                           ["Applies to: every path to retired (registry.retire, "
                            "mandate.change_status, portfolio.complete_retirement)",
                            "Not affected: suspension, which is always immediate"])


def _retirement(wf, rid):
    found = _kind(wf, RT_OPENED, rid)
    if not found:
        raise ValueError(f"Unknown retirement: {rid!r}")
    return found[0]


def agent_of(wf, rid):
    return line(_retirement(wf, rid), "Agent")


def open_retirement(wf, agent_id, opened_by, reason, target):
    """Open the procedure for one agent. The owner or the platform team opens it."""
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    agent = wf.agents[agent_id]
    if agent.origin != "kellbrook":
        raise PermissionError("Only the client can retire the client's own systems")
    if agent.status == "retired":
        raise ValueError(f"{agent_id} is already retired")
    if opened_by != agent.owner and opened_by not in PLATFORM:
        raise PermissionError("The owner or the platform team opens a retirement")
    rid = _next_id(wf, RT_OPENED, "RT")
    record_decision(wf, RT_OPENED, rid, f"Retire {agent_id}", _text(reason, "The reason"),
                    opened_by, [f"Agent: {agent_id}", f"Owner: {agent.owner}",
                                f"Target: {_text(target, 'The target')}"])
    return rid


def add_duty(wf, rid, description, source, external, users, added_by, outside=""):
    """One piece of the agent's work, from its purpose, its activity record or a user. An
    external duty names who outside the firm received it."""
    _retirement(wf, rid)
    if source not in DUTY_SOURCES:
        raise ValueError(f"Unknown source: {source!r}; one of {', '.join(DUTY_SOURCES)}")
    if not isinstance(external, bool):
        raise ValueError("external must be True or False")
    for p in users:
        _person(wf, p, "A user")
    if external and not outside.strip():
        raise ValueError("An external duty names who outside the firm received it")
    duty_id = f"{rid}-{len(safeguard.duties(wf, rid)) + 1}"
    ev = [f"Duty: {duty_id}", f"Source: {source}", f"External: {'yes' if external else 'no'}",
          f"Users: {', '.join(users)}"] + ([f"Outside the firm: {outside}"] if external else [])
    record_decision(wf, RT_DUTY, rid, _text(description, "The duty"),
                    "Listed for the retirement", added_by, ev)
    return duty_id


def complete_duty_inventory(wf, rid, decided_by, checked):
    """A positive record that the duties were listed from all three sources. checked maps each
    source to what was read. An empty or partial inventory is refused, never assumed."""
    gap = [s for s in DUTY_SOURCES if not str(checked.get(s, "")).strip()]
    if gap:
        raise ValueError(f"The inventory needs every source read: missing {', '.join(gap)}")
    if not safeguard.duties(wf, rid):
        raise ValueError("No duties recorded: an empty inventory is not evidence")
    ev = [f"Source checked: {s}" for s in DUTY_SOURCES]
    ev += [f"Read ({s}): {checked[s].strip()}" for s in DUTY_SOURCES]
    return record_decision(wf, RT_INVENTORY, rid, "Duty inventory completed from purpose, "
                           "activity record and users", "Every source read", decided_by, ev)


def _duty(wf, rid, duty_id):
    found = [x for x in safeguard.duties(wf, rid) if x["duty"] == duty_id]
    if not found:
        raise ValueError(f"Unknown duty: {duty_id!r}")
    return found[0]


def permission_evidence(wf, agent_id, before):
    """C14-01, read from the record only, and only from what was on the record before the
    given time: an authorization recorded afterwards never covers an earlier action."""
    mandates = [m for (a, _), m in sorted(wf.mandates.items()) if a == agent_id]
    authorizations = [f"mandate version {m.version} permits {t}" for m in mandates
                      for t in sorted(m.permitted_tasks) if t in EXTERNAL_TASKS]
    prohibitions = [f"mandate version {m.version} prohibits {t}" for m in mandates
                    for t in sorted(m.prohibited_tasks) if t in EXTERNAL_TASKS]
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        if d.decided_at >= before or line(d, "Agent") != agent_id:
            continue
        if d.kind in AUTHORIZATION_KINDS:
            authorizations.append(f"{d.kind} {d.decision_id}")
        elif d.kind in PROHIBITION_KINDS:
            prohibitions.append(f"{d.kind} {d.decision_id}")
    return authorizations, prohibitions


def check_permission(wf, rid, duty_id, checked_by):
    """C14-01: correct output does not establish permission. For an external duty, say which
    of three things the record holds: an explicit authorization, an explicit prohibition, or
    no authorization evidence at all; and which treatments that allows. Missing evidence never
    becomes permission. Decided only from the record; nothing is inferred from accuracy."""
    x = _duty(wf, rid, duty_id)
    agent_id = agent_of(wf, rid)
    agent = wf.agents[agent_id]
    opened = _retirement(wf, rid).decided_at
    found = {"duty": duty_id, "agent": agent_id, "external": x["external"]}
    listing = [f"Listing: purpose \"{agent.purpose}\"",
               f"Listing: acts_externally {agent.acts_externally} (recorded as found by the "
               "inventory: whether its output can reach the client unseen, not a rule)",
               f"Listing: mandate version {agent.mandate_version}",
               f"Listing: built by {agent.built_by or 'unknown (not in the record)'}"]
    if not x["external"]:
        found.update(evidence="internal", branch="", allowed=[], lines=listing +
                     ["Internal duty: no external authority question"])
    else:
        auth, proh = permission_evidence(wf, agent_id, opened)
        if auth and proh:
            raise ValueError(f"The record both authorizes and prohibits it: {auth}; {proh}")
        kind = ("explicit_authorization" if auth else "explicit_prohibition" if proh
                else "authorization_missing")
        allowed = list(ALLOWED[kind])
        found.update(evidence=kind, allowed=allowed,
                     branch=allowed[0] if len(allowed) == 1 else "",
                     lines=listing + [f"Authorization in the record: {a}" for a in auth] +
                     [f"Prohibition in the record: {p}" for p in proh] +
                     [f"Evidence: {kind} ({EVIDENCE[kind]})"] +
                     [f"Treatment allowed: {b}" for b in allowed] +
                     ([] if len(allowed) == 1 else ["Treatment: the owner's ruling, between "
                                                    "the treatments allowed"]))
    record_decision(wf, RT_PERMISSION, rid, f"Permission for {duty_id}: {found['evidence']}",
                    "Permission is checked as well as accuracy, from the record", checked_by,
                    [f"Duty: {duty_id}"] + found["lines"])
    return found


def permission(wf, rid, duty_id):
    """The latest permission check of a duty, as recorded."""
    found = [d for d in _kind(wf, RT_PERMISSION, rid) if line(d, "Duty") == duty_id]
    if not found:
        return None
    d = found[-1]
    ev = line(d, "Evidence").split(" ")[0]
    return {"evidence": ev, "allowed": lines(d, "Treatment allowed"), "decision_id": d.decision_id}


def treat(wf, rid, duty_id, branch, decided_by, rationale):
    """Record the treatment of an external duty, which must be one the evidence allows."""
    p = permission(wf, rid, duty_id)
    if p is None:
        raise ValueError(f"Check {duty_id}'s permission first")
    if branch not in p["allowed"]:
        raise PermissionError(f"The record holds {p['evidence']}; {branch!r} is not a "
                              f"treatment it allows ({', '.join(p['allowed'])}). Permission "
                              "is never created after the fact")
    if decided_by != wf.agents[agent_of(wf, rid)].owner:
        raise PermissionError("The owner rules on the treatment")
    return record_decision(wf, TREATMENT, rid, BRANCHES[branch], _text(rationale, "The rationale"),
                           decided_by, [f"Duty: {duty_id}", f"Branch: {branch}",
                                        f"Rests on: {p['decision_id']}"])


def treatment(wf, rid, duty_id):
    found = [d for d in _kind(wf, TREATMENT, rid) if line(d, "Duty") == duty_id]
    return line(found[-1], "Branch") if found else ""


def decide_duty(wf, rid, duty_id, how, to, decided_by, rationale):
    """An accountable disposition: a named person, a replacement agent with its own mandate
    and passing test, or a recorded decision to stop. Decided by the owning team."""
    _duty(wf, rid, duty_id)
    agent_id = agent_of(wf, rid)
    if decided_by != wf.agents[agent_id].owner:
        raise PermissionError("The team that uses the agent decides each duty's disposition")
    if how not in DISPOSITIONS:
        raise ValueError(f"Unknown disposition: {how!r}")
    if how == "person":
        _person(wf, to, "The person")
    elif how == "replacement" and (to not in wf.agents or to == agent_id):
        raise ValueError(f"A replacement is another agent in the record: {to!r}")
    elif how == "stop":
        to = to or "nobody: the work stops"
    return record_decision(wf, RT_DISPOSITION, rid, f"{duty_id}: {how}, {to}",
                           _text(rationale, "The rationale"), decided_by,
                           [f"Duty: {duty_id}", f"Disposition: {how}", f"To: {to}"])


def repoint_handoff(wf, rid, handoff_id, new_from_step, decided_by, rationale):
    """Re-point a handoff that draws on the retiring agent, through the work map: the same
    receiver and minutes, from a step the agent does not do."""
    agent_id = agent_of(wf, rid)
    if handoff_id not in safeguard.drawing_handoffs(wf, agent_id):
        raise ValueError(f"{handoff_id} does not draw on {agent_id}")
    if new_from_step not in wf.steps or wf.steps[new_from_step].done_by == agent_id:
        raise ValueError("The new step must exist and not be the retiring agent's")
    old = wf.handoffs[handoff_id]
    new_id = f"{handoff_id}-R"
    workmap.add_handoff(wf, new_id, new_from_step, old.to_step, old.what, decided_by,
                        receiver=old.receiver, minutes=old.minutes)
    return record_decision(wf, RT_REPOINT, rid, f"{handoff_id} now from {new_from_step}",
                           _text(rationale, "The rationale"), decided_by,
                           [f"Handoff: {handoff_id}", f"New handoff: {new_id}",
                            f"Receiver: {old.receiver or 'nobody named'}"])


def notify(wf, rid, to, what, told_by):
    """Tell someone who relied on the agent, or someone outside the firm who received its work."""
    _retirement(wf, rid)
    _person(wf, told_by, "Told by")
    return record_decision(wf, RT_NOTICE, rid, _text(what, "What was told"),
                           "Everyone who relied on it is told", told_by, [f"To: {_text(to, 'To')}"])


def approve_capacity(wf, rid, replacement, person, minutes, approved_by, rationale):
    """The approved minutes a week a person spends on a replacement agent's work, or, with the
    person's own id as replacement, on duties given to them."""
    _retirement(wf, rid)
    _person(wf, person, "The person")
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 0:
        raise ValueError("Minutes a week must be a whole number")
    return record_decision(wf, CAPACITY, rid, f"{person} {minutes} min a week on {replacement}",
                           _text(rationale, "The rationale"), approved_by,
                           [f"Replacement: {replacement}", f"Person: {person}",
                            f"Minutes a week: {minutes}"])


def record_check(wf, rid, week, compared, met, checked_by, note):
    """One week's comparison in the parallel run: outputs compared with the agreed standard."""
    _retirement(wf, rid)
    for n in (compared, met):
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise ValueError("Counts must be whole numbers")
    if met > compared:
        raise ValueError("More outputs met the standard than were compared")
    return record_decision(wf, CHECK, rid, f"Week {week}: {met} of {compared} met the agreed "
                           "standard", _text(note, "The note"), checked_by,
                           [f"Week: {week}", f"Outputs compared: {compared}",
                            f"Met the agreed standard: {met}"])


def _in(t, weeks):
    return weeks[0] <= week_of(t) <= weeks[-1]


def parallel_results(wf, rid, weeks):
    """C14-05: the five things the parallel run must show, each computed from the record."""
    agent_id = agent_of(wf, rid)
    weeks = list(weeks)
    listed = safeguard.duties(wf, rid)
    disp = {x["duty"]: safeguard.disposition(wf, rid, x["duty"]) for x in listed}
    reps = sorted({line(d, "To") for d in disp.values()
                   if d and line(d, "Disposition") == "replacement"})
    out = []
    # 1. Every required duty is covered, in every week of the run.
    gaps = []
    for x in listed:
        d = disp[x["duty"]]
        how, to = (line(d, "Disposition"), line(d, "To")) if d else ("", "")
        if not d:
            gaps.append(f"{x['duty']} has no disposition")
        elif how == "replacement":
            ran = {week_of(r["time"]) for r in wf.runs if r["agent_id"] == to
                   and r["what"].startswith(x["duty"] + " ") and _in(r["time"], weeks)}
            gaps += [f"{x['duty']} not done by {to} in Week {w}" for w in weeks if w not in ran]
        elif how == "person":
            did = {week_of(e.at) for e in wf.efforts if e.person_id == to
                   and e.note.startswith(x["duty"] + " ") and _in(e.at, weeks)}
            gaps += [f"{x['duty']} not done by {to} in Week {w}" for w in weeks if w not in did]
        elif any(r["agent_id"] in reps and r["what"].startswith(x["duty"] + " ")
                 for r in wf.runs if _in(r["time"], weeks)):
            gaps.append(f"{x['duty']} was stopped but still runs")
    out.append((PARALLEL_TESTS[0], not gaps and bool(listed), gaps or ["every duty covered"]))
    # 2. Outputs meet the agreed standard. C14-08: every output that needs review is
    # assessed, week by week; an output assessed is counted only against one that exists.
    checks = [d for d in _kind(wf, CHECK, rid) if int(line(d, "Week")) in weeks]
    compared = sum(int(line(d, "Outputs compared")) for d in checks)
    met = sum(int(line(d, "Met the agreed standard")) for d in checks)
    weeks_checked = {int(line(d, "Week")) for d in checks}
    need = outputs_requiring_review(wf, rid, weeks)
    assessed = {w: sum(int(line(d, "Outputs compared")) for d in checks
                       if int(line(d, "Week")) == w) for w in weeks}
    short = [f"Week {w}: {assessed[w]} assessed of {need['by_week'][w]} requiring review"
             for w in weeks if assessed[w] != need["by_week"][w]]
    ok2 = compared > 0 and met == compared and weeks_checked == set(weeks) and not short
    out.append((PARALLEL_TESTS[1], ok2, [f"{met} of {compared} outputs met the agreed standard, "
                                         f"weeks checked {sorted(weeks_checked)}",
                                         f"Outputs requiring review: {need['total']} ("
                                         + (", ".join(f"{k} {n}" for k, n in
                                                      need["by_duty"].items()) or "none")
                                         + f"); assessed: {compared}",
                                         f"Internal steps, not deliverables: "
                                         f"{need['internal_steps']}"] + short))
    # 3. Downstream users receive what they need, every week, on each re-pointed handoff.
    gaps = []
    moved = [(line(d, "Handoff"), line(d, "New handoff")) for d in _kind(wf, RT_REPOINT, rid)]
    for old, new in moved:
        h = wf.handoffs[new]
        got = {week_of(e.time) for e in wf.log if e.type == "handoff_received"
               and e.subject == new and _in(e.time, weeks)}
        gaps += [f"{h.receiver} did not receive {new} ({h.what}) in Week {w}"
                 for w in weeks if w not in got]
    left = [h for h in safeguard.drawing_handoffs(wf, agent_id) if h not in dict(moved)]
    gaps += [f"handoff {h} not re-pointed" for h in left]
    out.append((PARALLEL_TESTS[2], not gaps, gaps or
                [f"{len(moved)} re-pointed handoffs received in every week"]))
    # 4. The replacement's workload fits approved capacity: the minutes people spend on a
    # replacement agent, or a named person's minutes on a duty given to them, each week.
    gaps, seen = [], []
    takers = [(rep, lambda e, rep=rep: e.agent_id == rep) for rep in reps]
    people = sorted({line(d, "To") for d in disp.values()
                     if d and line(d, "Disposition") == "person"})
    duties_of = {p: [x["duty"] for x in listed if disp[x["duty"]] and
                     line(disp[x["duty"]], "To") == p] for p in people}
    takers += [(p, lambda e, p=p: e.person_id == p and any(
        e.note.startswith(k + " ") for k in duties_of[p])) for p in people]
    for who, mine in takers:
        approved = {line(d, "Person"): int(line(d, "Minutes a week"))
                    for d in _kind(wf, CAPACITY, rid) if line(d, "Replacement") == who}
        for w in weeks:
            by = {}
            for e in wf.efforts:
                if mine(e) and week_of(e.at) == w and not e.note.startswith(rid + " "):
                    by[e.person_id] = by.get(e.person_id, 0) + e.minutes
            for p, n in sorted(by.items()):
                seen.append(f"{who} Week {w}: {p} {n} of {approved.get(p, 'none approved')}")
                if p not in approved or n > approved[p]:
                    gaps.append(f"{who} Week {w}: {p} {n} min, approved "
                                f"{approved.get(p, 'none')}")
        if not approved:
            gaps.append(f"{who}: no approved capacity")
    if not any(disp.values()):
        gaps.append("nothing to measure: no duty has a disposition")
    out.append((PARALLEL_TESTS[3], not gaps, gaps or seen or ["no workload taken on"]))
    # 5. No undocumented external action is carried over.
    gaps = []
    for rep in reps:
        a, m = wf.agents[rep], wf.mandate(rep)
        if a.acts_externally:
            gaps.append(f"{rep} is set up to act outside the firm")
        if m is not None:
            gaps += [f"{rep}'s mandate permits {t}" for t in sorted(m.permitted_tasks)
                     if t in EXTERNAL_TASKS]
        gaps += [f"{rep} reached the client: {r['what']}" for r in wf.runs
                 if r["agent_id"] == rep and r["reached_client"] and _in(r["time"], weeks)]
    for x in listed:
        d = disp[x["duty"]]
        if x["external"] and d and line(d, "Disposition") == "replacement":
            p = permission(wf, rid, x["duty"])
            if not p or p["evidence"] != "explicit_authorization":
                gaps.append(f"{x['duty']} (external, not authorized in the record) carried "
                            f"over to {line(d, 'To')}")
    out.append((PARALLEL_TESTS[4], not gaps, gaps or ["nothing external carried over"]))
    return [{"number": n + 1, "test": t, "passed": ok, "detail": detail}
            for n, (t, ok, detail) in enumerate(out)]


def outputs_requiring_review(wf, rid, weeks):
    """C14-08: the outputs the parallel run must assess. Every run a replacement agent makes
    of a duty given to it is a deliverable that reaches a user, and needs review; so is each
    piece of a duty given to a named person. A replacement's run that carries no duty is an
    internal step, counted but not a deliverable."""
    weeks = list(weeks)
    listed = safeguard.duties(wf, rid)
    disp = {x["duty"]: safeguard.disposition(wf, rid, x["duty"]) for x in listed}
    by_duty, by_week, reps = {}, {w: 0 for w in weeks}, set()
    for x in listed:
        d = disp[x["duty"]]
        if not d or line(d, "Disposition") not in ("replacement", "person"):
            continue
        to, how = line(d, "To"), line(d, "Disposition")
        reps |= {to} if how == "replacement" else set()
        found = ([r["time"] for r in wf.runs if r["agent_id"] == to
                  and r["what"].startswith(x["duty"] + " ") and _in(r["time"], weeks)]
                 if how == "replacement" else
                 [e.at for e in wf.efforts if e.person_id == to
                  and e.note.startswith(x["duty"] + " ") and _in(e.at, weeks)])
        by_duty[x["duty"]] = len(found)
        for t in found:
            by_week[week_of(t)] += 1
    ids = tuple(x["duty"] + " " for x in listed)
    internal = sum(1 for r in wf.runs if r["agent_id"] in reps and _in(r["time"], weeks)
                   and not r["what"].startswith(ids))
    return {"total": sum(by_duty.values()), "by_duty": by_duty, "by_week": by_week,
            "internal_steps": internal}


def parallel_run(wf, rid, weeks, decided_by):
    """Record the parallel run's five results. Retirement waits until all five pass."""
    results = parallel_results(wf, rid, weeks)
    ev = [f"Weeks: {weeks[0]} to {weeks[-1]}"]
    ev += [f"Test: {r['number']} {r['test']}: {'pass' if r['passed'] else 'fail'}"
           for r in results]
    ev += [f"Detail {r['number']}: {x}" for r in results for x in r["detail"]]
    passed = sum(r["passed"] for r in results)
    record_decision(wf, RT_PARALLEL, rid, f"Parallel run: {passed} of 5 passed",
                    "The five things the parallel run must show (C14-05)", decided_by, ev)
    return results


def record_access(wf, rid, items, recorded_by):
    """An explicit inventory of every access the agent holds. An empty list is refused."""
    items = [_text(x, "An access item") for x in items]
    if not items:
        raise ValueError("No access recorded: an empty inventory is not evidence")
    _retirement(wf, rid)
    return record_decision(wf, RT_ACCESS_INVENTORY, rid,
                           f"{len(items)} access items", "Every access, listed before removal",
                           recorded_by, [f"Access: {x}" for x in items])


def remove_access(wf, rid, item, removed_by, how):
    """Remove one access item, by the platform team. A shared credential is not revoked for
    everyone: the agent's own use of it is removed and the other users are told."""
    items = safeguard.access_items(wf, rid)
    if not items or item not in items:
        raise ValueError(f"{item!r} is not in the access inventory")
    if removed_by not in PLATFORM:
        raise PermissionError("Access removal is the platform team's")
    return record_decision(wf, RT_ACCESS_REMOVED, rid, f"Removed: {item}", _text(how, "How"),
                           removed_by, [f"Item: {item}"])


def preserve_record(wf, rid, preserved_by):
    """Keep the record: a fingerprint of the event record as it stands, kept with the agent."""
    text = wf.log.to_jsonl()
    return record_decision(wf, RT_RECORD, rid, "Record preserved", "The record is kept",
                           preserved_by, [f"Agent: {agent_of(wf, rid)}",
                                          f"Events: {len(wf.log)}",
                                          f"Log sha256: {hashlib.sha256(text.encode('utf-8')).hexdigest()}"])


def complete_retirement(wf, rid, decided_by, rationale):
    """Retire the agent once nothing holds it, through Chapter 4's status change."""
    agent_id = agent_of(wf, rid)
    if decided_by != wf.agents[agent_id].owner:
        raise PermissionError("The owner retires the agent")
    blocking = safeguard.retirement_holds(wf, agent_id)
    if blocking and safeguard.retirement_rule_in_force(wf):
        raise PermissionError("Not a retirement: " + "; ".join(blocking))
    return mandate.change_status(wf, agent_id, "retired", decided_by,
                                 _text(rationale, "The rationale"),
                                 [f"Retirement {rid}: nothing left to hold it"])


def step_minutes(wf, rid):
    """People's minutes for each step of a retirement, from efforts noted with its id."""
    out = {}
    for e in wf.efforts:
        if e.note.startswith(rid + " "):
            step = e.note[len(rid) + 1:].split(":")[0]
            out.setdefault(step, {})
            out[step][e.person_id] = out[step].get(e.person_id, 0) + e.minutes
    return out
