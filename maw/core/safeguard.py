"""Chapter 8 v0.2: one restoration safeguard for every path back to active.

An agent narrowed to restricted or suspended comes back to active only when nothing still
holds it: no mitigated change, no open intervention item, no open incident and no
unresolved breach. Chapter 7's restore, Chapter 8's restore and a plain status change all
consult the same list. Reading the record only; nothing here writes an event.
"""


def _breaches(wf, agent_id):
    """Breaches since the agent was last made active, less any a closed incident covers."""
    found, n = [], 0
    for e in wf.log:
        if e.subject != agent_id:
            continue
        if e.type == "breach_detected":
            n += 1
            found.append((n, e.data.get("description", "breach")))
        elif e.type == "agent_status_changed" and e.data["status"] == "active":
            found = []
    covered = {x["classification"]["breach"] for x in getattr(wf, "incidents", {}).values()
               if x["agent_id"] == agent_id and x["kind"] == "breach" and x["status"] == "closed"}
    return [d for k, d in found if k not in covered]


def _awaits(wf, inc):
    """v1.0: a closed incident that narrowed the agent and has not given its authority
    back. Only its own restore, on its own evidence, may make the agent active again."""
    if inc["status"] != "closed" or inc["restored_decision"]:
        return False
    if wf.agents[inc["agent_id"]].status not in ("restricted", "suspended"):
        return False
    if not inc["status_actions"] and inc["kind"] != "breach":   # it never narrowed the agent
        return False
    at_close = [e.data["status"] for e in wf.log if e.subject == inc["agent_id"]
                and e.type == "agent_status_changed" and e.time <= inc["closed_at"]]
    return bool(at_close) and at_close[-1] in ("restricted", "suspended")


def outstanding(wf, agent_id, besides=""):
    """Every hold still open for the agent, except the one named in besides."""
    found = [f"change {k}" for k, x in sorted(getattr(wf, "changes", {}).items())
             if k != besides and x["agent_id"] == agent_id and x["status"] == "mitigated"
             and x["mitigation"] in ("restrict", "pause")]
    found += [f"intervention item {i['intervention_id']}" for i in
              sorted(wf.interventions.values(), key=lambda i: i["intervention_id"])
              if i["agent_id"] == agent_id and i["status"] == "open"]
    found += [f"incident {k}" for k, x in sorted(getattr(wf, "incidents", {}).items())
              if x["agent_id"] == agent_id and x["status"] == "open" and k != besides]
    found += [f"incident {k} (closed, awaiting restoration)" for k, x in
              sorted(getattr(wf, "incidents", {}).items())
              if x["agent_id"] == agent_id and k != besides and _awaits(wf, x)]
    return found + [f"breach: {b}" for b in _breaches(wf, agent_id)]


def clear(wf, agent_id, besides):
    """A restore that has just checked its own evidence may exclude its own record,
    for the status change it makes next, before anything else is recorded."""
    wf.restore_clearance = (agent_id, besides, len(wf.log))


def check_reactivation(wf, agent_id):
    """Raise if anything holds the agent back. Used by every change to active from
    restricted or suspended."""
    token = getattr(wf, "restore_clearance", None)
    wf.restore_clearance = None
    besides = token[1] if token and token[0] == agent_id and token[2] == len(wf.log) else ""
    blocking = outstanding(wf, agent_id, besides)
    if blocking:
        raise ValueError(f"Still held back by {', '.join(blocking)}")
