"""Chapter 8: when an agent gets it wrong.

An incident record keeps apart three things that are easy to run together. A blocked
attempt is a request the policy check refused: the control worked. A performance failure
is work done within authority that gave a wrong result. A breach is an action taken
outside the mandate. Each needs different evidence, and each is handled differently.
"""
from ..core.clock import MINUTES_PER_DAY
from ..core.decisions import record_decision
from ..core.model import DENY
from . import changes, mandate, policy

# LISTING 8.1 START
# Three ways for something to go wrong, kept apart by the evidence each one needs.
KINDS = {
    "blocked_attempt": "a request the policy check refused: the control worked",
    "performance_failure": "work done within authority that gave a wrong result",
    "breach": "an action taken outside the mandate",
}
SEVERITIES = ("low", "medium", "high")
CAUSES = ("upstream", "configuration", "agent", "human", "unknown")
ACTION_KINDS = ("corrective", "preventive")
# What must be on the record before an incident of each kind can close.
# A client notice is also needed whenever the error reached the client.
# Recovery: the affected work put right, and verified by someone else.
# Corrective actions must be completed; preventive ones need only be recorded.
TO_CLOSE = {
    "blocked_attempt": ("cause",),
    "performance_failure": ("containment", "recovery", "cause", "corrective",
                            "preventive"),
    "breach": ("containment", "recovery", "status", "cause", "corrective", "preventive"),
}
# LISTING 8.1 END
NARROWED = ("restricted", "suspended")


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a named, known person: {person!r}")
    return person


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be written down")
    return value.strip()


def _texts(values, label):
    if isinstance(values, str) or not isinstance(values, (list, tuple)):
        raise ValueError(f"{label} must be a list")
    return [_text(v, label) for v in values]


def _bool(value, label):
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be True or False")
    return value


def _whole(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a whole number")
    return value


def week_of(t):
    return t // (7 * MINUTES_PER_DAY) + 1


def _incident(wf, incident_id):
    if not isinstance(incident_id, str) or incident_id not in wf.incidents:
        raise ValueError(f"Unknown incident: {incident_id!r}")
    return wf.incidents[incident_id]


def _open(inc):
    if inc["status"] != "open":
        raise ValueError(f"{inc['incident_id']} is already {inc['status']}")
    return inc


def _owner(wf, inc, person, what):
    _person(wf, person, "The decider")
    if person != wf.agents[inc["agent_id"]].owner:
        raise PermissionError(f"Only the accountable owner {what}")


def open_incident(wf, agent_id, summary, reported_by, severity, reached_client):
    """Anyone may report that something has gone wrong. The record starts unclassified."""
    if not isinstance(agent_id, str) or agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    _person(wf, reported_by, "Reported by")
    if severity not in SEVERITIES:
        raise ValueError(f"Unknown severity: {severity!r}")
    _bool(reached_client, "Reached the client")
    incident_id = f"INC{len(wf.incidents) + 1:03d}"
    wf.record("incident_opened", reported_by, incident_id, incident_id=incident_id,
              agent_id=agent_id, summary=_text(summary, "The summary"),
              reported_by=reported_by, severity=severity, reached_client=reached_client)
    return incident_id


# LISTING 8.2 START
def evidence_for(wf, agent_id, kind, request_id="", breach=0, wrong=()):
    """The kind must match what the record shows, not what anyone assumes."""
    ruling = wf.rulings.get(request_id)
    if request_id and (ruling is None or wf.requests[request_id].agent_id != agent_id):
        raise ValueError(f"No request {request_id!r} by {agent_id}")
    if kind == "blocked_attempt":
        if ruling is None or ruling.decision != DENY or request_id in wf.executed:
            raise ValueError("A blocked attempt needs a request the check refused")
        return f"Request {request_id} refused: {ruling.reason}"
    if kind == "breach":
        mine = [b for b in wf.breaches if b["agent_id"] == agent_id]
        if not 1 <= breach <= len(mine):
            raise ValueError("A breach needs a recorded action outside the mandate")
        return f"Breach: {mine[breach - 1]['description']}"
    if kind == "performance_failure":
        if ruling is None or ruling.decision == DENY or request_id not in wf.executed:
            raise ValueError("A performance failure needs work done within authority")
        if not wrong:
            raise ValueError("A performance failure needs the wrong results it gave")
        return f"Request {request_id} done ({ruling.reason}); wrong: {'; '.join(wrong)}"
    raise ValueError(f"Unknown kind: {kind!r}")
# LISTING 8.2 END


def classify(wf, incident_id, kind, classified_by, request_id="", breach=0, wrong=()):
    """The accountable owner names the kind, on the evidence in the record."""
    inc = _open(_incident(wf, incident_id))
    _owner(wf, inc, classified_by, "classifies an incident")
    if not isinstance(request_id, str):
        raise ValueError("The request must be named by its id")
    wrong = _texts(wrong, "Wrong results")
    evidence = evidence_for(wf, inc["agent_id"], kind, request_id,
                            _whole(breach, "The breach number"), wrong)
    if kind == "blocked_attempt" and inc["reached_client"]:
        raise ValueError("A refused request cannot have reached the client")
    wf.record("incident_classified", classified_by, incident_id, kind=kind,
              evidence=evidence, request_id=request_id, breach=breach, wrong=wrong,
              classified_by=classified_by)
    return evidence


def contain(wf, incident_id, action, owner):
    """Something done at once to stop the consequences spreading, with who did it."""
    inc = _open(_incident(wf, incident_id))
    wf.record("incident_contained", _person(wf, owner, "The owner"), incident_id,
              action=_text(action, "The containment action"), owner=owner)


def notify_client(wf, incident_id, owner, recipient, told, not_yet_known, next_update):
    """What the client was told, by whom and when, including what is not yet known."""
    _open(_incident(wf, incident_id))
    wf.record("incident_notice", _person(wf, owner, "The owner"), incident_id, owner=owner,
              recipient=_text(recipient, "The recipient"), told=_text(told, "What was told"),
              not_yet_known=_text(not_yet_known, "What is not yet known"),
              next_update=_text(next_update, "The next update"))


def set_status(wf, incident_id, status, decided_by, rationale, evidence):
    """Restrict or suspend on evidence, through Chapter 4's status change, so every
    approval given before it lapses."""
    inc = _open(_incident(wf, incident_id))
    _owner(wf, inc, decided_by, "restricts or suspends an agent")
    if status not in NARROWED:
        raise ValueError(f"An incident restricts or suspends, not {status!r}")
    evidence = _texts(evidence, "Evidence")
    if not evidence:
        raise ValueError("Authority is narrowed on evidence")
    agent_id = inc["agent_id"]
    if status == "restricted" and not wf.mandate(agent_id).restricted_tasks:
        raise ValueError("The mandate does not say what the agent may do while restricted")
    before = {k for k, a in wf.approvals.items() if a.agent_id == agent_id and a.revoked}
    d = mandate.change_status(wf, agent_id, status, decided_by,
                              _text(rationale, "The rationale"), evidence)
    revoked = sorted(k for k, a in wf.approvals.items()
                     if a.agent_id == agent_id and a.revoked and k not in before)
    wf.record("incident_status", decided_by, incident_id, status=status,
              decision_id=d.decision_id, approvals_revoked=revoked)
    return d


def record_cause(wf, incident_id, cause, evidence, found_by):
    """Where the cause lay: upstream, configuration, agent, human or still unknown."""
    _open(_incident(wf, incident_id))
    if cause not in CAUSES:
        raise ValueError(f"Unknown cause: {cause!r}")
    evidence = _texts(evidence, "Evidence")
    if not evidence:
        raise ValueError("A cause needs the evidence that shows it")
    wf.record("incident_cause", _person(wf, found_by, "Found by"), incident_id,
              cause=cause, evidence=evidence, found_by=found_by)


def add_action(wf, incident_id, kind, description, owner, due_week):
    """Corrective actions put this right; preventive actions stop it happening again."""
    _open(_incident(wf, incident_id))
    if kind not in ACTION_KINDS:
        raise ValueError(f"Unknown action kind: {kind!r}")
    if _whole(due_week, "The due week") < week_of(wf.clock.now):
        raise ValueError("An action cannot be due in a week that has passed")
    wf.record("incident_action", _person(wf, owner, "The owner"), incident_id, kind=kind,
              description=_text(description, "The action"), owner=owner, due_week=due_week)


def review(wf, incident_id, facilitator, attendees, accountable, what_happened,
           why_it_made_sense, lessons):
    """A blameless review asks what made the error easy to make and hard to see.
    It still names who is accountable: the agent's owner, never the agent."""
    inc = _open(_incident(wf, incident_id))
    _person(wf, facilitator, "The facilitator")
    attendees = _texts(attendees, "Attendees")
    for p in attendees:
        _person(wf, p, "An attendee")
    if accountable != wf.agents[inc["agent_id"]].owner:
        raise ValueError("The review names the agent's accountable owner")
    wf.record("incident_reviewed", facilitator, incident_id, facilitator=facilitator,
              attendees=attendees, accountable=accountable,
              what_happened=_text(what_happened, "What happened"),
              why_it_made_sense=_texts(why_it_made_sense, "Why it made sense"),
              lessons=_texts(lessons, "Lessons"))


LABELS = {"recovery": "recovery", "corrective": "corrective actions completed",
          "status": "status", "containment": "containment", "cause": "cause",
          "preventive": "preventive"}


def required_status(wf, agent_id):
    """C08-04: the status a breach needs before it can close, from the stopping rule."""
    return "suspended" if wf.mandate(agent_id).stopping_rule == "suspend_on_breach" else ""


def _status_done(wf, inc):
    agent, need = wf.agents[inc["agent_id"]], required_status(wf, inc["agent_id"])
    if not need:
        return bool(inc["status_actions"]) or agent.status in ("suspended", "retired")
    return (any(x["status"] == need for x in inc["status_actions"])
            or agent.status in (need, "retired"))


def missing(wf, incident_id):
    """What the record still needs before the incident can close."""
    inc = _incident(wf, incident_id)
    if not inc["kind"]:
        return ["classification"]
    have = {"containment": bool(inc["containment"]),
            "recovery": inc["recovery_verified"] is not None,
            "status": inc["kind"] != "breach" or _status_done(wf, inc),
            "cause": inc["cause"] is not None and inc["cause"]["cause"] != "unknown",
            "corrective": all(a["completed_at"] >= 0 for a in inc["actions"]
                              if a["kind"] == "corrective"),
            "preventive": any(a["kind"] == "preventive" for a in inc["actions"])}
    need = [x for x in TO_CLOSE[inc["kind"]] if not have[x]]
    if "recovery" in need and inc["recovery"] is not None:
        need[need.index("recovery")] = "recovery verified"
    need = [LABELS.get(x, x) for x in need]
    if inc["reached_client"] and not inc["notices"]:
        need.append("client notice")
    return need


def action_report(wf, incident_id):
    """Completed actions, with who and when, kept apart from those still outstanding."""
    done, open_ = [], []
    for n, a in enumerate(_incident(wf, incident_id)["actions"], 1):
        row = {"number": n, "kind": a["kind"], "description": a["description"],
               "owner": a["owner"], "due_week": a["due_week"]}
        if a["completed_at"] >= 0:
            done.append(dict(row, completed_by=a["completed_by"], completed_at=a["completed_at"]))
        else:
            open_.append(row)
    return {"completed": done, "outstanding": open_}


def close(wf, incident_id, decided_by, rationale):
    """Closed by the accountable owner, and only when nothing required is missing.
    Preventive actions still outstanding are named on the closure, not hidden by it."""
    inc = _open(_incident(wf, incident_id))
    _owner(wf, inc, decided_by, "closes an incident")
    need = missing(wf, incident_id)
    if need:
        raise ValueError(f"{incident_id} cannot close without: {', '.join(need)}")
    report = action_report(wf, incident_id)
    evidence = (inc["classification"]["evidence"], f"Cause: {inc['cause']['cause']}")
    if inc["recovery_verified"]:
        evidence += (f"Recovery verified by {inc['recovery_verified']['verified_by']}",)
    evidence += tuple(f"Completed: {a['description']} ({a['completed_by']})"
                      for a in report["completed"])
    evidence += tuple(f"Outstanding: {a['description']} ({a['owner']}, Week {a['due_week']})"
                      for a in report["outstanding"])
    d = record_decision(wf, "incident_closure", inc["agent_id"], f"Close {incident_id}",
                        _text(rationale, "The rationale"), decided_by, evidence)
    wf.record("incident_closed", decided_by, incident_id, decision_id=d.decision_id,
              outstanding=report["outstanding"])
    return d


def record_recovery(wf, incident_id, affected, recovered_by, how):
    """C08-03: what was affected, who put it right and how. Its own step, not containment."""
    inc = _open(_incident(wf, incident_id))
    if inc["recovery"] is not None:
        raise ValueError(f"{incident_id} already has its recovery recorded")
    affected = _texts(affected, "Affected work")
    if not affected:
        raise ValueError("Recovery names the work that was affected")
    wf.record("incident_recovered", _person(wf, recovered_by, "Recovered by"), incident_id,
              affected=affected, recovered_by=recovered_by, how=_text(how, "How it was recovered"))


def verify_recovery(wf, incident_id, verified_by, evidence):
    """Someone other than the person who recovered the work checks that it is right."""
    inc = _open(_incident(wf, incident_id))
    if inc["recovery"] is None:
        raise ValueError("Record the recovery before verifying it")
    _person(wf, verified_by, "Verified by")
    if verified_by == inc["recovery"]["recovered_by"]:
        raise ValueError("Recovery is verified by someone other than who recovered it")
    evidence = _texts(evidence, "Evidence")
    if not evidence:
        raise ValueError("Verification needs the evidence that shows the work is right")
    wf.record("incident_recovery_verified", verified_by, incident_id,
              verified_by=verified_by, evidence=evidence)


def complete_action(wf, incident_id, number, completed_by, evidence):
    """An action is completed by its owner, on evidence. Preventive actions may be
    completed after the incident has closed."""
    inc = _incident(wf, incident_id)
    if not 1 <= _whole(number, "The action number") <= len(inc["actions"]):
        raise ValueError(f"No action {number} on {incident_id}")
    act = inc["actions"][number - 1]
    if act["completed_at"] >= 0:
        raise ValueError(f"Action {number} is already completed")
    if inc["status"] != "open" and act["kind"] == "corrective":
        raise ValueError("Corrective actions are completed before closure")
    if _person(wf, completed_by, "Completed by") != act["owner"]:
        raise PermissionError("An action is completed by its owner")
    wf.record("incident_action_completed", completed_by, incident_id, number=number,
              kind=act["kind"], completed_by=completed_by,
              evidence=_text(evidence, "The evidence"))


def designate(wf, incident_id, decided_by, authority_pack, work_pack):
    """C08-02: the owner names the full check: the agent's authority pack and the work
    (field) cases the incident showed were missing. Nothing less will do."""
    inc = _incident(wf, incident_id)
    _owner(wf, inc, decided_by, "designates the check")
    if inc["restored_decision"]:
        raise ValueError(f"{incident_id} has already been restored")
    authority = [[str(x) for x in case] for case in changes._pack(authority_pack, "authority")]
    if any(len(case) != 5 for case in authority):
        raise ValueError("Each authority case is: situation, task, scope, cost, expected")
    work = [_text(x, "Work case") for x in changes._pack(work_pack, "work")]
    if len(set(work)) != len(work):
        raise ValueError("Name each work case once")
    wf.record("incident_check_designated", decided_by, incident_id, authority_pack=authority,
              work_pack=work, designated_by=decided_by)


def narrowed_at(wf, inc):
    """When the agent was last narrowed: by the incident, or by a stopping rule."""
    if inc["status_actions"]:
        return inc["status_actions"][-1]["time"]
    times = [e.time for e in wf.log if e.subject == inc["agent_id"]
             and e.type == "agent_status_changed" and e.data["status"] in NARROWED]
    return times[-1] if times else -1


def check(wf, incident_id, run_by, authority_cases, work_results, fix=""):
    """Run the full designated pack, bound to the configuration it is run against: the
    one running now or, with fix, the one an assessed internal change will produce."""
    inc = _incident(wf, incident_id)
    _person(wf, run_by, "Run by")
    agent_id = inc["agent_id"]
    if wf.agents[agent_id].status not in NARROWED:
        raise ValueError("Nothing to check: the agent's authority is not narrowed")
    if inc["designated"] is None:
        raise ValueError("Designate the check first: the authority pack and the work cases")
    if not isinstance(work_results, dict) or not work_results or not all(
            isinstance(k, str) and isinstance(v, bool) for k, v in work_results.items()):
        raise ValueError("Work results must name each case with True or False")
    if isinstance(authority_cases, (str, dict)) or not isinstance(authority_cases, (list, tuple)):
        raise ValueError("The authority cases must be a list of cases")
    pack = inc["designated"]
    changes._same(pack["authority_pack"], [[str(x) for x in case] for case in authority_cases],
                  lambda x: x[0], "authority")
    changes._same(pack["work_pack"], list(work_results), str, "work")
    configuration = changes.agent_configuration(wf, agent_id, fix)
    rows = policy.run_test_pack(wf, agent_id, authority_cases, run_by)
    result = {"run_by": run_by, "authority_cases": len(rows),
              "authority_passed": sum(r["passed"] for r in rows),
              "work_cases": len(work_results), "work_passed": sum(work_results.values()),
              "cases": sorted(work_results), "configuration": configuration, "fix": fix}
    result["passed"] = (result["authority_passed"] == result["authority_cases"]
                        and result["work_passed"] == result["work_cases"])
    wf.record("incident_checked", run_by, incident_id, **result)
    return result


def holds(wf, agent_id, besides=""):
    """The shared restoration safeguard (changes.can_restore)."""
    return changes.can_restore(wf, agent_id, besides)


# LISTING 8.3 START
def restore(wf, incident_id, decided_by, rationale):
    """Back only once closed, on a passing check of the full pack since the narrowing
    and the cause, on the exact configuration now running, and if nothing else holds."""
    inc = _incident(wf, incident_id)
    _owner(wf, inc, decided_by, "restores authority")
    if inc["status"] == "open":
        raise ValueError(f"{incident_id} is still open")
    agent_id = inc["agent_id"]
    if wf.agents[agent_id].status not in NARROWED or inc["restored_decision"]:
        raise ValueError(f"{incident_id} has no narrowed authority to restore")
    since = max(narrowed_at(wf, inc), inc["cause"]["time"])
    done = [c for c in inc["checks"] if c["time"] >= since]
    if not done or not done[-1]["passed"]:
        raise ValueError("No passing check since the narrowing and the cause")
    c = done[-1]
    if c["configuration"] != changes.agent_configuration(wf, agent_id):
        raise ValueError("The check was run against a different configuration")
    if blocking := changes.can_restore(wf, agent_id, incident_id):   # shared safeguard
        raise ValueError(f"Still held back by {', '.join(blocking)}")
    evidence = (f"Check: authority {c['authority_passed']} of {c['authority_cases']}, "
                f"work {c['work_passed']} of {c['work_cases']}",)
    d = mandate.change_status(wf, agent_id, "active", decided_by,
                              _text(rationale, "The rationale"), evidence)
    wf.record("incident_restored", decided_by, incident_id, decision_id=d.decision_id)
    return d
# LISTING 8.3 END


def report_outcome(wf, agent_id, period, measure, value, source, reported_by, confirmed):
    """A review may leave an outcome not yet measured, with an owner and a week.
    Its owner records the value when it comes in."""
    card = wf.scorecards.get((agent_id, period))
    if card is None:
        raise ValueError(f"No scorecard for {agent_id!r} in {period!r}")
    found = [o for o in card["outcomes"]
             if o["measure"] == measure and o["status"] == "not yet measured"]
    if not found:
        raise ValueError(f"No outcome waiting to be measured: {measure!r}")
    if reported_by != found[0]["owner"]:
        raise PermissionError("The outcome is reported by its named owner")
    if any(r["measure"] == measure and r["period"] == period for r in wf.outcome_reports):
        raise ValueError("That outcome has already been reported")
    wf.record("outcome_measured", reported_by, agent_id, period=period, measure=measure,
              value=_whole(value, "The value"), unit=found[0]["unit"],
              source=_text(source, "The source"), reported_by=reported_by,
              confirmed=_bool(confirmed, "Confirmed"),
              expected_week=found[0]["expected_week"])


def open_incidents(wf, agent_id=None):
    return sorted(k for k, x in wf.incidents.items() if x["status"] == "open"
                  and (agent_id is None or x["agent_id"] == agent_id))
