"""Chapter 1: an inventory of everything automated that touches the work, and who owns it.

The manager cannot manage what she cannot see, and cannot hold anyone accountable
for something nobody owns. The registry records each entry with its kind (how it selects
and carries out its actions), what starts it and the oversight it works under (two separate
fields, never part of the kind), its owner, day-to-day reviewer and status. It flags anything
in use that nobody owns, and keeps every owner decision as a decision record.
"""
from ..core import safeguard
from ..core.decisions import record_decision
from ..core.model import INITIATIONS, KINDS, OVERSIGHT
from .mandate import change_status

IN_USE = ("active", "restricted")


# LISTING 1.1 START
def kind_of(chooses_own_actions, follows_fixed_steps, person_directs_each_use):
    """Frances's test: how does it select and carry out its actions?
    What starts it, and the oversight it works under, are recorded separately."""
    for answer in (chooses_own_actions, follows_fixed_steps, person_directs_each_use):
        if not isinstance(answer, bool):
            raise TypeError("Answer each question with True or False")
    if chooses_own_actions:
        return "agent"      # selects actions to pursue an assigned objective
    if follows_fixed_steps:
        return "workflow"   # executes steps set in advance
    if person_directs_each_use:
        return "assistant"  # supports work that a person directs
    return "agent"          # unclear: give it the most management attention
# LISTING 1.1 END


def list_entry(wf, agent_id, name, kind, purpose, listed_by, *, initiation, oversight, owner="",
               reviewer="", origin="kellbrook", built_by="", acts_externally=False, status="active"):
    """Record something that already exists, as it was found. An empty owner is allowed:
    finding the gap is the point of the inventory. What starts it and the oversight it
    works under are recorded in their own fields; neither decides its kind."""
    if kind not in KINDS:
        raise ValueError(f"Unknown kind: {kind}")
    if initiation not in INITIATIONS:
        raise ValueError(f"Unknown starting point: {initiation}")
    if oversight not in OVERSIGHT:
        raise ValueError(f"Unknown oversight: {oversight}")
    if not isinstance(acts_externally, bool):
        raise TypeError("acts_externally must be True or False")
    if status not in ("active", "proposed"):
        raise ValueError("An inventory records what is running or what is coming")
    for person in (owner, reviewer, listed_by):
        if person and person not in wf.people:
            raise ValueError(f"Unknown person: {person}")
    if agent_id in wf.agents:
        raise ValueError(f"Already on the list: {agent_id}")
    wf.record("agent_registered", listed_by, agent_id, agent_id=agent_id, name=name, kind=kind,
              purpose=purpose, owner=owner, reviewer=reviewer, status=status, mandate_version=0,
              origin=origin, built_by=built_by, acts_externally=acts_externally,
              initiation=initiation, oversight=oversight)
    return wf.agents[agent_id]


def classify(wf, agent_id, kind, decided_by, rationale):
    """Change what kind of thing an entry is. The kind decides what management it needs.
    What starts it and its oversight are left as they are: they are separate facts."""
    if kind not in KINDS:
        raise ValueError(f"Unknown kind: {kind}")
    agent = wf.agents[agent_id]
    if kind == agent.kind:
        raise ValueError("The entry is already of that kind")
    decision = record_decision(wf, "classification", agent_id, kind, rationale, decided_by,
                               evidence=(f"Listed as {agent.kind}",))
    wf.record("kind_changed", decided_by, agent_id, kind=kind, previous=agent.kind,
              decision_id=decision.decision_id)
    return decision


# LISTING 1.2 START
def assign_owner(wf, agent_id, owner, reviewer, decided_by, rationale, oversight=None):
    """Name who answers for an entry and who looks at its work day to day.
    The oversight it works under can be decided at the same time."""
    agent = wf.agents[agent_id]
    if agent.status == "retired":
        raise ValueError("A retired entry needs no owner")
    if agent.origin != "kellbrook":
        raise PermissionError("The client's systems are owned by the client")
    for person in (owner, reviewer):
        if person not in wf.people:
            raise ValueError(f"Unknown person: {person}")
    oversight = agent.oversight if oversight is None else oversight
    if oversight not in OVERSIGHT:
        raise ValueError(f"Unknown oversight: {oversight}")
    choice = f"owner {owner}, reviewer {reviewer}, oversight {oversight}"
    decision = record_decision(wf, "ownership", agent_id, choice,
                               rationale, decided_by)
    wf.record("owner_assigned", decided_by, agent_id, owner=owner, reviewer=reviewer,
              oversight=oversight, decision_id=decision.decision_id)
    return decision
# LISTING 1.2 END


def retire(wf, agent_id, decided_by, rationale, evidence=()):
    """Stop it for good. Retiring is a management decision like any other. v1.0.7: once the
    retirement rule is on the record, only a retirement with nothing left to hold it."""
    if wf.agents[agent_id].origin != "kellbrook":
        raise PermissionError("Only the client can retire the client's own systems")
    safeguard.check_retirement(wf, agent_id)
    return change_status(wf, agent_id, "retired", decided_by, rationale, evidence)


def resume(wf, agent_id, decided_by, rationale, evidence):
    """Restart something that was paused. An agent still needs a mandate first (Chapter 4);
    a workflow or an assistant needs an owner and evidence that it is fit to run."""
    agent = wf.agents[agent_id]
    if agent.kind == "agent":
        return change_status(wf, agent_id, "active", decided_by, rationale, evidence)
    if agent.status != "suspended":
        raise ValueError("Only a paused entry can be resumed")
    if not agent.owner:
        raise ValueError("Name an owner before it runs again")
    if not evidence:
        raise ValueError("Resuming needs evidence")
    decision = record_decision(wf, "agent_status", agent_id, "active", rationale, decided_by, evidence)
    wf.record("agent_status_changed", decided_by, agent_id, status="active", decision_id=decision.decision_id)
    return decision


def in_use(wf):
    return [a for a in wf.agents.values() if a.status in IN_USE]


def unowned(wf):
    """Entries in use that nobody answers for."""
    return [a for a in in_use(wf) if not a.owner]


def unreviewed_external(wf):
    """Entries in use whose output can reach the client without a named reviewer."""
    return [a for a in in_use(wf) if a.acts_externally and not a.reviewer]


def as_listed(wf):
    """The inventory exactly as it arrived, before any decision changed it."""
    first = {}
    for e in wf.log:
        if e.type == "agent_registered" and e.data["status"] == "active":
            first[e.subject] = dict(e.data)
    return first


def summary(wf, entries=None):
    """Counts the manager reads: by kind, by what starts it, by oversight, by origin,
    unowned, and able to act externally."""
    entries = list(wf.agents.values()) if entries is None else entries
    by_kind = {k: sum(1 for a in entries if a.kind == k) for k in KINDS}
    return {
        "entries": len(entries),
        "by_kind": by_kind,
        "by_initiation": {k: sum(1 for a in entries if a.initiation == k) for k in INITIATIONS},
        "by_oversight": {k: sum(1 for a in entries if a.oversight == k) for k in OVERSIGHT},
        "client_owned": sum(1 for a in entries if a.origin != "kellbrook"),
        "unowned": sum(1 for a in entries if not a.owner and a.status != "retired"),
        "acts_externally": sum(1 for a in entries if a.acts_externally and a.status != "retired"),
        "retired": sum(1 for a in entries if a.status == "retired"),
        "proposed": sum(1 for a in entries if a.status == "proposed"),
    }


def ran(wf, agent_id, what, reached_client, reviewed_by=""):
    """Record one run of an automation and whether a person saw its output first."""
    if not isinstance(reached_client, bool):
        raise TypeError("reached_client must be True or False")
    agent = wf.agents[agent_id]
    if agent.status not in IN_USE:
        raise ValueError(f"{agent.name} is not in use")
    wf.record("automation_ran", agent_id, agent_id, what=what, reached_client=reached_client,
              reviewed_by=reviewed_by)


def owner_report(wf):
    """One line per entry in use: the view the manager signs off."""
    lines = []
    for a in sorted(wf.agents.values(), key=lambda x: (x.origin, x.kind, x.agent_id)):
        if a.status == "retired":
            continue
        owner = wf.people[a.owner].name if a.owner else "NO OWNER"
        reviewer = wf.people[a.reviewer].name if a.reviewer else "none named"
        started = a.initiation or "?"
        watched = a.oversight or "?"
        lines.append(f"{a.name:<36} {a.kind:<10} {started:<9} {watched:<9} {a.status:<9} {owner:<33} {reviewer}")
    return lines
