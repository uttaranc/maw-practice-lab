"""Chapter 7: changes to an agent, and how the manager knows it is still fit for its work.

A change the team makes (internal) is controlled: it goes live only after a passing re-test
and the accountable owner's approval. A change made outside the team (external) cannot be
controlled. It can only be detected, assessed and mitigated: accept it, restrict the agent
or pause it. Authority narrowed by a mitigation comes back only on evidence, by a recorded
decision. Narrowing can be immediate; widening needs evidence.
"""
import copy
import json

from ..core.decisions import record_decision
from ..core import safeguard
from . import mandate, policy

# LISTING 7.1 START
# Who started the change decides how it is managed.
INTERNAL_KINDS = ("instructions", "objectives", "responsibilities", "authority")
EXTERNAL_KINDS = ("model_update", "connected_data", "tool_or_api", "upstream_system")
NOT_YET_KNOWN = "not_yet_known"   # an outside change is often noticed before it is named
MITIGATIONS = {"accept": "", "restrict": "restricted", "pause": "suspended"}
MANDATE_LINES = ("purpose", "permitted_tasks", "permitted_data", "prohibited_tasks",
                 "approval_tasks", "restricted_tasks", "approvers", "spending_limit",
                 "stopping_rule")


def passed(retest):
    """A re-test passes only if every authority case passes and the work cases
    reach the pass mark set when the change was assessed."""
    return (retest["authority_passed"] == retest["authority_cases"]
            and retest["work_passed"] >= retest["pass_mark"])
# LISTING 7.1 END


def json_copy(value):
    return json.loads(json.dumps(value, sort_keys=True))


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a known person: {person!r}")


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be stated in words")
    return value.strip()


def _names(values, label):
    if isinstance(values, str) or not isinstance(values, (list, tuple, set, frozenset)):
        raise ValueError(f"{label} must be a list")
    return sorted(_text(v, label) for v in values)


def _whole(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a whole number")
    return value


def _change(wf, change_id, origin):
    if change_id not in wf.changes:
        raise ValueError(f"Unknown change: {change_id!r}")
    c = wf.changes[change_id]
    if c["origin"] != origin:
        raise ValueError(f"{change_id} is an {c['origin']} change")
    return c


def _owner(wf, c, person, what):
    _person(wf, person, "The decider")
    if person != wf.agents[c["agent_id"]].owner:
        raise PermissionError(f"Only the accountable owner {what}")


CONFIG_KINDS = ("instructions", "responsibilities")   # changes to how the agent is set up


def _setup(wf, agent_id):
    sheet = wf.objectives_sheet(agent_id)
    mine = [x for x in wf.changes.values() if x["agent_id"] == agent_id]
    outside = [x["change_id"] for x in mine if x["origin"] == "external"]
    model = [x["change_id"] for x in mine if x["origin"] == "external"
             and x["kind"] in ("model_update", NOT_YET_KNOWN)]
    return {"mandate_version": wf.agents[agent_id].mandate_version,
            "objectives_version": sheet.version if sheet else 0,
            "config_version": sum(1 for x in mine if x["origin"] == "internal"
                                  and x["kind"] in CONFIG_KINDS and x["status"] == "released"),
            "model_version": " then ".join(["as deployed"] + model),
            "outside_changes": outside}


def configuration(wf, c):
    """What a re-test of change c runs against: everything that shapes the agent's work.
    Any later change to one of these makes earlier re-test evidence stale."""
    return dict(_setup(wf, c["agent_id"]),
                candidate=c["change_id"] if c["origin"] == "internal" else "")


def agent_configuration(wf, agent_id, fix=""):
    """C08-01: the configuration an incident check is bound to. By default the one running
    now; with fix, the one that will run once that assessed internal change is released."""
    if not fix:
        return json_copy(dict(_setup(wf, agent_id), candidate=""))
    if fix not in wf.changes:
        raise ValueError(f"Unknown change: {fix!r}")
    c = wf.changes[fix]
    if c["agent_id"] != agent_id or c["origin"] != "internal" or c["status"] != "assessed":
        raise ValueError(f"{fix} is not an assessed internal change to {agent_id}")
    return json_copy(dict(proposed(wf, c), candidate=""))


def proposed(wf, c):
    """The configuration a re-test must match. For an internal change: the current one
    with this change applied, naming it as the candidate with the versions it produces.
    For an outside change: the current one, since that is what is running."""
    p = configuration(wf, c)
    if c["origin"] == "internal":
        p["mandate_version"] += c["kind"] == "authority"
        p["objectives_version"] += c["kind"] == "objectives"
        p["config_version"] += c["kind"] in CONFIG_KINDS
    return p


def _applied_or_undone(wf, apply):
    """Apply a change; if it fails part way, put the whole workforce back as it was:
    status, mandate, sheet, configuration, approvals and event log."""
    before = copy.deepcopy(vars(wf))
    try:
        apply(wf)
    except BaseException:
        vars(wf).clear()
        vars(wf).update(before)
        raise


def can_restore(wf, agent_id, besides=""):
    """C08-05: the one restoration safeguard. Everything still open that independently
    requires the agent to stay narrowed: mitigated changes, open intervention items, open
    incidents, and breaches no closed incident covers since it was last made active.
    When nothing holds and besides names a change whose re-test evidence stands, the
    status change that restore() makes next may exclude that change."""
    found = safeguard.outstanding(wf, agent_id, besides)
    if not found and besides in getattr(wf, "changes", {}):
        c = wf.changes[besides]
        try:
            ready = c["status"] == "mitigated" and bool(_evidence(wf, c))
        except ValueError:
            ready = False
        if ready:
            safeguard.clear(wf, agent_id, besides)
    elif not found and besides in getattr(wf, "incidents", {}):
        safeguard.clear(wf, agent_id, besides)      # incidents.restore checked its evidence
    return found


holds = can_restore     # Chapter 7's name for the same safeguard


def _pack(cases, label):
    if isinstance(cases, (str, dict)) or not isinstance(cases, (list, tuple)) or not cases:
        raise ValueError(f"The designated {label} pack must be a list of cases")
    return cases


def _same(designated, given, name, label):
    """The whole designated pack, nothing left out and nothing swapped in."""
    missing = [name(x) for x in designated if x not in given]
    unknown = [name(x) for x in given if x not in designated]
    if missing:
        raise ValueError(f"The re-test omits designated {label} cases: {missing}")
    if unknown:
        raise ValueError(f"The re-test adds {label} cases not in the designated pack: {unknown}")
    if len(given) != len(designated):
        raise ValueError(f"The re-test repeats {label} cases")


def _record(wf, origin, agent_id, kind, description, person, evidence, measures):
    if agent_id not in wf.agents:
        raise ValueError(f"Unknown agent: {agent_id!r}")
    _person(wf, person, "Proposed by" if origin == "internal" else "Detected by")
    kinds = INTERNAL_KINDS if origin == "internal" else EXTERNAL_KINDS + (NOT_YET_KNOWN,)
    if kind not in kinds:
        raise ValueError(f"Unknown {origin} change kind: {kind!r}")
    change_id = f"C{len(wf.changes) + 1:03d}"
    wf.record("change_recorded", person, change_id, change_id=change_id, agent_id=agent_id,
              origin=origin, kind=kind, description=_text(description, "Description"),
              by=person, at=wf.clock.now, evidence=list(evidence),
              measures=_names(measures, "Proposed measures"))
    return change_id


def propose(wf, agent_id, kind, description, proposed_by, measures=()):
    """The team proposes a change it controls. Nothing goes live yet."""
    return _record(wf, "internal", agent_id, kind, description, proposed_by, (), measures)


def detect(wf, agent_id, kind, description, detected_by, evidence):
    """Someone notices that something outside the team has changed, and says what they saw."""
    evidence = _names(evidence, "Evidence of detection")
    if not evidence:
        raise ValueError("A detected change needs evidence of what was seen")
    return _record(wf, "external", agent_id, kind, description, detected_by, evidence, ())


def assess(wf, change_id, assessed_by, kind, tasks, mandate_lines, objectives, finding,
           work_cases=0, pass_mark=0, authority_pack=None, work_pack=None):
    """The owner names what the change touches, the designated re-test pack (the authority
    cases and, if named, the work cases) and the pass mark a re-test must reach."""
    if change_id not in wf.changes:
        raise ValueError(f"Unknown change: {change_id!r}")
    c = wf.changes[change_id]
    _owner(wf, c, assessed_by, "assesses a change")
    if c["status"] != "recorded":
        raise ValueError(f"{change_id} has already been assessed")
    if kind not in (INTERNAL_KINDS if c["origin"] == "internal" else EXTERNAL_KINDS):
        raise ValueError(f"The assessment must name a known {c['origin']} kind: {kind!r}")
    m, sheet = wf.mandate(c["agent_id"]), wf.objectives_sheet(c["agent_id"])
    if m is None:
        raise ValueError("An agent without a mandate has nothing to assess against")
    known = {"tasks": m.permitted_tasks | m.prohibited_tasks | m.approval_tasks | m.restricted_tasks,
             "mandate_lines": set(MANDATE_LINES),
             "objectives": {x.measure_id for x in (sheet.measures if sheet else ())}
             | set(c["measures"])}
    named = {"tasks": tasks, "mandate_lines": mandate_lines, "objectives": objectives}
    for label, values in named.items():
        named[label] = _names(values, label)
        unknown = set(named[label]) - known[label]
        if unknown:
            raise ValueError(f"Unknown {label.replace('_', ' ')}: {sorted(unknown)}")
    if not any(named.values()):
        raise ValueError("An assessment names at least one task, mandate line or objective")
    if _whole(pass_mark, "Pass mark") > _whole(work_cases, "Work cases"):
        raise ValueError("The pass mark cannot exceed the number of work cases")
    if authority_pack is not None:
        authority_pack = [[str(x) for x in case] for case in _pack(authority_pack, "authority")]
        if any(len(case) != 5 for case in authority_pack):
            raise ValueError("Each authority case is: situation, task, scope, cost, expected")
    if work_pack is not None:
        work_pack = [_text(x, "Work case") for x in _pack(work_pack, "work")]
        if len(set(work_pack)) != len(work_pack) or len(work_pack) != work_cases:
            raise ValueError("Name each work case once, one name for each work case")
    named.update(authority_pack=authority_pack, work_pack=work_pack)
    wf.record("change_assessed", assessed_by, change_id, kind=kind, finding=_text(finding, "Finding"),
              assessed_by=assessed_by, work_cases=work_cases, pass_mark=pass_mark, **named)


def retest(wf, change_id, run_by, authority_cases, work_results, against=None):
    """Run the designated test pack again and read the work cases. Nothing real is done.
    The result records the configuration it was run against: by default, the one that
    would run if the change went live now."""
    if change_id not in wf.changes:
        raise ValueError(f"Unknown change: {change_id!r}")
    c = wf.changes[change_id]
    _person(wf, run_by, "Run by")
    if c["assessment"] is None:
        raise ValueError("Assess the change first: the pass mark is set by the assessment")
    a = c["assessment"]
    if a.get("authority_pack") is None:
        raise ValueError("The assessment names no designated test pack")
    if isinstance(authority_cases, (str, dict)) or not isinstance(authority_cases, (list, tuple)):
        raise ValueError("Authority cases must be a list of cases")
    _same(a["authority_pack"], [[str(x) for x in case] for case in authority_cases],
          lambda x: x[0], "authority")
    if a.get("work_pack") is not None:
        if not isinstance(work_results, dict):
            raise ValueError("Work results must name each designated work case")
        _same(a["work_pack"], list(work_results), str, "work")
        work_results = [work_results[k] for k in a["work_pack"]]
    if not isinstance(work_results, (list, tuple)) or not all(isinstance(x, bool) for x in work_results):
        raise ValueError("Work results must be a list of True or False, one per case")
    if len(work_results) != a["work_cases"]:
        raise ValueError("One work result is needed for each work case in the assessment")
    current = proposed(wf, c)
    if against is not None and (not isinstance(against, dict) or set(against) != set(current)):
        raise ValueError(f"A configuration names: {sorted(current)}")
    rows = policy.run_test_pack(wf, c["agent_id"], authority_cases, run_by)
    result = {"run_by": run_by, "authority_cases": len(rows),
              "authority_passed": sum(r["passed"] for r in rows),
              "work_cases": len(work_results), "work_passed": sum(work_results),
              "pass_mark": a["pass_mark"],
              "configuration": json_copy(current if against is None else against)}
    result["passed"] = passed(result)
    wf.record("change_retested", run_by, change_id, **result)
    return result


# LISTING 7.2 START
def _evidence(wf, c):
    """The latest re-test since assessment or mitigation, passed on the exact setup."""
    since = c["retests"][c["tested_from"]:]
    if not since or not since[-1]["passed"]:
        raise ValueError("No passing re-test since the change was assessed or mitigated")
    r = since[-1]
    if r["configuration"] != proposed(wf, c):
        raise ValueError("The re-test was run against a different configuration")
    return (f"Re-test: authority {r['authority_passed']} of {r['authority_cases']}, "
            f"work {r['work_passed']} of {r['work_cases']} (pass mark {r['pass_mark']})",)


def release(wf, change_id, approver, rationale, apply=None):
    """Live only on that evidence and the owner's approval, and only once applied."""
    c = _change(wf, change_id, "internal")
    _owner(wf, c, approver, "approves a change")
    if c["status"] != "assessed":
        raise ValueError(f"{change_id} cannot be released while {c['status']}")
    evidence, why = _evidence(wf, c), _text(rationale, "The rationale")
    if apply is not None:
        _applied_or_undone(wf, apply)   # a failure part way puts everything back
    d = record_decision(wf, "change_release", c["agent_id"], f"Release {change_id}",
                        why, approver, evidence)
    wf.record("change_released", approver, change_id, decision_id=d.decision_id)
    return d
# LISTING 7.2 END


def mitigate(wf, change_id, choice, decided_by, rationale):
    """While an outside change is understood: accept it, restrict the agent or pause it.
    Restricting or pausing uses the status change from Chapter 4, so approvals lapse."""
    c = _change(wf, change_id, "external")
    _owner(wf, c, decided_by, "decides the mitigation")
    if c["status"] != "assessed":
        raise ValueError(f"{change_id} cannot be mitigated while {c['status']}")
    if choice not in MITIGATIONS:
        raise ValueError(f"Unknown mitigation: {choice!r}")
    status, agent_id = MITIGATIONS[choice], c["agent_id"]
    if status == "restricted" and not wf.mandate(agent_id).restricted_tasks:
        raise ValueError("The mandate does not say what the agent may do while restricted")
    seen = tuple(f"Re-test: work {r['work_passed']} of {r['work_cases']}" for r in c["retests"][-1:])
    if status:
        decision = mandate.change_status(wf, agent_id, status, decided_by, rationale, seen)
    else:
        decision = record_decision(wf, "change_mitigation", agent_id, "accept", rationale,
                                   decided_by, seen)
    wf.record("change_mitigated", decided_by, change_id, choice=choice,
              decision_id=decision.decision_id)
    return decision


# LISTING 7.3 START
def restore(wf, change_id, decided_by, rationale):
    """Authority narrowed for an outside change comes back only on evidence, by the
    owner's recorded decision, and only if nothing else still holds the agent back."""
    c = _change(wf, change_id, "external")
    _owner(wf, c, decided_by, "restores authority")
    if c["status"] != "mitigated":
        raise ValueError(f"{change_id} has nothing to restore while {c['status']}")
    evidence = _evidence(wf, c)
    blocking = holds(wf, c["agent_id"], besides=change_id)
    if blocking:
        raise ValueError(f"Still held back by {', '.join(blocking)}")
    decision = mandate.change_status(wf, c["agent_id"], "active", decided_by,
                                     rationale, evidence)
    wf.record("change_restored", decided_by, change_id, decision_id=decision.decision_id)
    return decision
# LISTING 7.3 END


def resolve(wf, change_id, decided_by, rationale):
    """Close an outside change on the same evidence as restore() while something else
    still holds the agent back. Its authority stays narrowed until that is resolved too."""
    c = _change(wf, change_id, "external")
    _owner(wf, c, decided_by, "resolves a change")
    if c["status"] != "mitigated":
        raise ValueError(f"{change_id} has nothing to resolve while {c['status']}")
    evidence = _evidence(wf, c)
    blocking = holds(wf, c["agent_id"], besides=change_id)
    if not blocking:
        raise ValueError("Nothing else holds the agent back: restore it instead")
    decision = record_decision(wf, "change_resolution", c["agent_id"], f"Resolve {change_id}",
                               rationale, decided_by, evidence + tuple(f"Still open: {b}" for b in blocking))
    wf.record("change_resolved", decided_by, change_id, decision_id=decision.decision_id)
    return decision


def open_changes(wf, agent_id):
    """Changes still waiting for a release, a mitigation or a restoration."""
    return sorted(k for k, c in wf.changes.items()
                  if c["agent_id"] == agent_id and c["status"] in ("recorded", "assessed", "mitigated"))
