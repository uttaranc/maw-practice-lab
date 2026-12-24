"""Chapter 8 v0.2: one restoration safeguard for every path back to active.

An agent narrowed to restricted or suspended comes back to active only when nothing still
holds it: no mitigated change, no open intervention item, no open incident and no
unresolved breach. Chapter 7's restore, Chapter 8's restore and a plain status change all
consult the same list. Reading the record only; nothing here writes an event.

v1.0.7 (Chapter 14, code only): an active central restriction, imposed by the platform team
when a shared dependency is unsafe, is one more hold on that list. Lifting it does not stand
in for the team's own re-test, and it clears nothing else on the list. A second read-only
list, retirement_holds, names everything that still blocks a planned retirement; every path
to "retired" consults it once the retirement rule is on the record. Neither list touches an
emergency suspension, which is always immediate.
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
    found += [f"breach: {b}" for b in _breaches(wf, agent_id)]
    return found + central_holds(wf, agent_id)    # v1.0.7; empty before Chapter 14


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



# ----- v1.0.7: the central restriction (C14-04) -------------------------------------------

CENTRAL_RESTRICTION = "central_restriction"
CENTRAL_LIFT = "central_restriction_lifted"


def lines(d, key):
    """Every value of one "Key: value" line in a decision's evidence."""
    head = key + ": "
    return [x[len(head):] for x in d.evidence if x.startswith(head)]


def line(d, key):
    found = lines(d, key)
    return found[0] if found else ""


def _kind(wf, kind, subject=None):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == kind and (subject is None or d.subject == subject)]


def _passing(run):
    return run["cases"] > 0 and run["passed"] == run["cases"]


def central_holds(wf, agent_id):
    """A central restriction holds the agent until the platform team lifts it AND the agent's
    own team has re-tested it, after the restriction, on its current mandate, and passed.
    Neither alone is enough; lifting clears nothing else."""
    found = []
    for d in _kind(wf, CENTRAL_RESTRICTION):
        if agent_id not in lines(d, "Agent"):
            continue
        if not _kind(wf, CENTRAL_LIFT, d.subject):
            found.append(f"central restriction {d.subject}")
            continue
        version = wf.agents[agent_id].mandate_version
        runs = [t for t in wf.test_runs if t["agent_id"] == agent_id and
                t["time"] >= d.decided_at and t["mandate_version"] == version]
        if not runs:
            found.append(f"central restriction {d.subject} lifted; the team's re-test has "
                         "not been run")
        elif not _passing(runs[-1]):
            found.append(f"central restriction {d.subject} lifted; the team's latest "
                         "re-test failed")
    return found


# ----- v1.0.7: the retirement safeguard (C14-02) ------------------------------------------

RETIREMENT_RULE = "retirement_rule"
RT_OPENED = "retirement_opened"
RT_DUTY = "retirement_duty"
RT_INVENTORY = "duty_inventory_completed"
RT_PERMISSION = "permission_check"
RT_DISPOSITION = "duty_disposition"
RT_REPOINT = "handoff_repointed"
RT_NOTICE = "retirement_notice"
RT_ACCESS_INVENTORY = "access_inventory"
RT_ACCESS_REMOVED = "access_removed"
RT_RECORD = "record_preserved"
RT_PARALLEL = "parallel_run"
DUTY_SOURCES = ("purpose", "activity record", "user")
DISPOSITIONS = ("person", "replacement", "stop")


def retirement_rule_in_force(wf):
    return any(d.kind == RETIREMENT_RULE for d in wf.decisions.values())


def open_retirement_id(wf, agent_id):
    """The latest retirement procedure opened for the agent, or ""."""
    opened = [d for d in _kind(wf, RT_OPENED) if line(d, "Agent") == agent_id]
    return opened[-1].subject if opened else ""


def duties(wf, rid):
    """Each duty listed for a retirement: id, description, source, external, users."""
    out = []
    for d in _kind(wf, RT_DUTY, rid):
        out.append({"duty": line(d, "Duty"), "description": d.choice,
                    "source": line(d, "Source"), "external": line(d, "External") == "yes",
                    "users": [u for u in line(d, "Users").split(", ") if u],
                    "outside": line(d, "Outside the firm"), "decision_id": d.decision_id})
    return out


def disposition(wf, rid, duty_id):
    """The latest recorded disposition of one duty, or None."""
    found = [d for d in _kind(wf, RT_DISPOSITION, rid) if line(d, "Duty") == duty_id]
    return found[-1] if found else None


def replacement_fit(wf, agent_id):
    """Why a replacement agent cannot yet take a duty: its own mandate and a passing test of
    that mandate. Empty if it can."""
    if agent_id not in wf.agents:
        return ["is not in the record"]
    agent = wf.agents[agent_id]
    if agent.mandate_version == 0:
        return ["has no mandate of its own"]
    runs = [t for t in wf.test_runs if t["agent_id"] == agent_id and
            t["mandate_version"] == agent.mandate_version]
    if not runs or not _passing(runs[-1]):
        return ["has no passing test of its own mandate"]
    return []


def drawing_handoffs(wf, agent_id):
    """Handoffs on the work map that still draw on the agent's own steps."""
    return sorted(h.handoff_id for h in wf.handoffs.values()
                  if wf.steps[h.from_step].done_by == agent_id)


def required_notices(wf, rid):
    """Everyone who relied on the agent's work, and anyone outside the firm who received it."""
    need = []
    for x in duties(wf, rid):
        need += x["users"] + ([x["outside"]] if x["external"] and x["outside"] else [])
    return sorted(set(need))


def access_items(wf, rid):
    found = _kind(wf, RT_ACCESS_INVENTORY, rid)
    return lines(found[-1], "Access") if found else None


def retirement_holds(wf, agent_id):
    """Everything that still blocks a planned retirement. Read-only. An empty record is never
    evidence: no duties recorded and no access recorded are holds in their own right."""
    rid = open_retirement_id(wf, agent_id)
    if not rid:
        return [f"no retirement procedure opened for {agent_id}: switching an agent off is "
                "not retirement"]
    found = []
    inv = _kind(wf, RT_INVENTORY, rid)
    have = set(lines(inv[-1], "Source checked")) if inv else set()
    gap = [s for s in DUTY_SOURCES if s not in have]
    if gap:
        found.append("duty inventory not completed from all three sources (missing: "
                     f"{', '.join(gap)})")
    listed = duties(wf, rid)
    if not listed:
        found.append("no duties recorded: an empty inventory is not evidence that every "
                     "duty is accounted for")
    for x in listed:
        d = disposition(wf, rid, x["duty"])
        if d is None:
            found.append(f"duty {x['duty']} ({x['description']}) has no accountable disposition")
            continue
        how, to = line(d, "Disposition"), line(d, "To")
        if how == "person" and to not in wf.people:
            found.append(f"duty {x['duty']} is given to {to!r}, not a named person")
        elif how == "replacement":
            found += [f"replacement {to} for duty {x['duty']} {why}"
                      for why in replacement_fit(wf, to)]
        elif how not in DISPOSITIONS:
            found.append(f"duty {x['duty']} has no accountable disposition")
    moved = {line(d, "Handoff") for d in _kind(wf, RT_REPOINT, rid)}
    found += [f"handoff {h} still draws on {agent_id}" for h in drawing_handoffs(wf, agent_id)
              if h not in moved]
    told = {line(d, "To") for d in _kind(wf, RT_NOTICE, rid)}
    found += [f"required notification not made: {p}" for p in required_notices(wf, rid)
              if p not in told]
    items = access_items(wf, rid)
    if not items:
        found.append("no access inventory recorded: an empty record is not evidence that "
                     "access was removed")
    else:
        gone = {line(d, "Item") for d in _kind(wf, RT_ACCESS_REMOVED, rid)}
        found += [f"access not removed: {a}" for a in items if a not in gone]
    if not _kind(wf, RT_RECORD, rid):
        found.append("record not preserved")
    runs = _kind(wf, RT_PARALLEL, rid)
    if not runs:
        found.append("parallel run not completed")
    else:
        failed = [x for x in lines(runs[-1], "Test") if x.endswith(": fail")]
        if failed:
            found.append(f"parallel run incomplete: {'; '.join(failed)}")
    return found


def check_retirement(wf, agent_id):
    """Raise if anything still blocks the retirement. Applies once the retirement rule is on
    the record; before it, retirement is as Chapters 1 to 13 tell it."""
    if not retirement_rule_in_force(wf):
        return
    blocking = retirement_holds(wf, agent_id)
    if blocking:
        raise PermissionError("Not a retirement: " + "; ".join(blocking) +
                              ". An unsafe agent can be suspended at once instead")
