"""Chapter 4: registering an agent, writing its mandate and deciding its status.

v1.0.6: once Kellbrook has recorded the authority rule (require_authority_review), no
agent's mandate widens except through an approved authority review bound to the exact
change. Before the rule is on the record, issuance is unchanged, as Chapters 4 to 11 tell it.

v1.0.7: once the retirement rule is on the record, a change of status to retired consults the
shared retirement safeguard (safeguard.retirement_holds). Suspension is untouched.
"""
import hashlib
import json
from dataclasses import replace

from ..core import safeguard
from ..core.decisions import record_decision
from ..core.model import AGENT_STATUSES, Mandate
from ..core.validation import to_amount
from ..core.workforce import Workforce

# Approvals given before any of these changes do not survive them. Fresh authorization is required.
REVOKING_STATUSES = ("restricted", "suspended", "retired")


def register_agent(wf, agent_id, name, kind, purpose, owner, reviewer, registered_by):
    for person in (owner, reviewer, registered_by):
        if person not in wf.people:
            raise ValueError(f"Unknown person: {person}")
    if agent_id in wf.agents:
        raise ValueError(f"Agent already registered: {agent_id}")
    wf.record("agent_registered", registered_by, agent_id, agent_id=agent_id, name=name,
              kind=kind, purpose=purpose, owner=owner, reviewer=reviewer,
              status="proposed", mandate_version=0)
    return wf.agents[agent_id]


def issue_mandate(wf, agent_id, issued_by, purpose, permitted_tasks, permitted_data,
                  prohibited_tasks, approval_tasks, approvers, spending_limit,
                  stopping_rule, review_week, restricted_tasks=(), approval=None):
    """The accountable owner issues a new version. Earlier versions are kept unchanged.
    Once the authority rule is in force, a version that widens the current one is refused
    unless it cites an approval bound to exactly this mandate (v1.0.6)."""
    agent = wf.agents[agent_id]
    if issued_by != agent.owner:
        raise PermissionError("Only the accountable owner issues the mandate")
    limit = to_amount(spending_limit)
    if limit is None:
        raise ValueError("The spending limit must be a valid amount")
    for person in approvers:
        if person not in wf.people:
            raise ValueError(f"Unknown approver: {person}")
    mandate = Mandate(agent_id, agent.mandate_version + 1, purpose,
                      frozenset(permitted_tasks), frozenset(permitted_data),
                      frozenset(prohibited_tasks), frozenset(approval_tasks),
                      frozenset(restricted_tasks), frozenset(approvers),
                      limit, stopping_rule, review_week, issued_by)
    current = wf.mandate(agent_id)
    if current is not None and rule_in_force(wf) and not any(t is wf for t in _REHEARSALS):
        wider = widening(current, mandate)
        if wider:
            _check_approval(wf, agent_id, issued_by, mandate, approval, wider)
    wf.record("mandate_issued", issued_by, agent_id, **mandate.to_data())
    return mandate


# ----- v1.0.6: the authority rule ----------------------------------------------------------

AUTHORITY_RULE = "authority_rule"
RULE_TEXT = ("From now on no agent's mandate widens except through an approved authority "
             "review bound to the exact change")
WIDENING_CHOICES = ("widen", "widen_with_conditions")
_REHEARSALS = []        # replayed copies a re-test is running on; nothing real changes


def require_authority_review(wf, decided_by, rationale):
    """Kellbrook adopts the rule, as a recorded decision. Until it is on the record,
    issue_mandate behaves as Chapters 4 to 11 tell it."""
    if rule_in_force(wf):
        raise ValueError("The authority rule is already in force")
    return record_decision(wf, AUTHORITY_RULE, "mandates", RULE_TEXT, rationale, decided_by,
                           ["Applies to: every agent's mandate",
                            "Allowed without a review: a first mandate, and a version that "
                            "narrows or keeps authority",
                            "A widening cites an activation bound to the exact mandate, once"])


def rule_in_force(wf):
    return any(d.kind == AUTHORITY_RULE for d in wf.decisions.values())


def fields_of(m):
    """A mandate's lines, in the form a fingerprint is taken of."""
    return {"purpose": m.purpose, "permitted_tasks": sorted(m.permitted_tasks),
            "permitted_data": sorted(m.permitted_data),
            "prohibited_tasks": sorted(m.prohibited_tasks),
            "approval_tasks": sorted(m.approval_tasks), "approvers": sorted(m.approvers),
            "restricted_tasks": sorted(m.restricted_tasks),
            "spending_limit": str(m.spending_limit), "stopping_rule": m.stopping_rule,
            "review_week": m.review_week}


def fingerprint(fields):
    """A short fingerprint of a mandate's lines, binding an approval to the exact change."""
    text = json.dumps(fields, sort_keys=True, default=sorted)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def mandate_fingerprint(agent_id, version, purpose, permitted_tasks, permitted_data,
                        prohibited_tasks, approval_tasks, approvers, spending_limit,
                        stopping_rule, review_week, restricted_tasks=(), issued_by=""):
    """The fingerprint of the mandate these arguments would issue."""
    return fingerprint(fields_of(Mandate(
        agent_id, version, purpose, frozenset(permitted_tasks), frozenset(permitted_data),
        frozenset(prohibited_tasks), frozenset(approval_tasks), frozenset(restricted_tasks),
        frozenset(approvers), to_amount(spending_limit), stopping_rule, review_week,
        issued_by)))


def widening(current, new):
    """Every way the new version grants authority the current one does not. Empty if it
    narrows or keeps authority. Restricted tasks that stay inside the permitted tasks
    grant nothing new. A changed stopping rule cannot be read as stronger by the record,
    so it is treated as possibly weaker."""
    found = []
    for name in ("permitted_tasks", "permitted_data", "approvers"):
        added = set(getattr(new, name)) - set(getattr(current, name))
        if added:
            found.append(f"adds {name.replace('_', ' ')}: {', '.join(sorted(added))}")
    for name in ("prohibited_tasks", "approval_tasks"):
        removed = set(getattr(current, name)) - set(getattr(new, name))
        if removed:
            found.append(f"removes {name.replace('_', ' ')}: {', '.join(sorted(removed))}")
    outside = set(new.restricted_tasks) - set(new.permitted_tasks)
    if outside:
        found.append(f"restricted tasks outside the permitted tasks: {', '.join(sorted(outside))}")
    if new.spending_limit > current.spending_limit:
        found.append(f"raises the spending limit to {new.spending_limit}")
    if new.stopping_rule != current.stopping_rule:
        found.append("changes the stopping rule")
    return found


def _line(d, key):
    head = key + ": "
    found = [x[len(head):] for x in d.evidence if x.startswith(head)]
    return found[0] if found else ""


def _check_approval(wf, agent_id, issued_by, mandate, approval, wider):
    """The approval is an authority activation, bound to the agent, the review and the
    exact mandate, used once, resting on the review's widening decision, the client's
    authorization and a passing re-test, and given by the owner, not the requester."""
    why = "; ".join(wider)
    act = wf.decisions.get(approval) if isinstance(approval, str) else None
    if act is None or act.kind != "authority_activation":
        raise PermissionError("The authority rule is in force: this mandate widens authority "
                              f"({why}) and cites no approved authority review")
    rid = act.subject
    if _line(act, "Agent") != agent_id:
        raise PermissionError(f"Approval {approval} is for another agent")
    events = list(wf.log)
    at = [n for n, e in enumerate(events) if e.type == "decision_recorded"
          and e.data["decision_id"] == approval][0]
    if any(e.type == "mandate_issued" and e.subject == agent_id for e in events[at + 1:]):
        raise PermissionError(f"Approval {approval} has already been used")
    if _line(act, "Mandate fingerprint") != fingerprint(fields_of(mandate)):
        raise PermissionError(f"Approval {approval} is for a different change")
    if _line(act, "Issues mandate version") != str(mandate.version):
        raise PermissionError(f"Approval {approval} is out of date")
    rows = sorted((d for d in wf.decisions.values() if d.subject == rid),
                  key=lambda d: d.decision_id)
    opened = [d for d in rows if d.kind == "authority_review"]
    decided = [d for d in rows if d.kind == "authority_decision"]
    if not opened or _line(opened[0], "Agent") != agent_id:
        raise PermissionError(f"No authority review {rid} for {agent_id}")
    d = decided[-1] if decided else None
    if d is None or _line(d, "Choice") not in WIDENING_CHOICES or \
            _line(act, "Decision") != d.decision_id:
        raise PermissionError(f"Review {rid}'s decision does not widen this authority")
    if issued_by != act.decided_by or act.decided_by != _line(opened[0], "Owner") or \
            act.decided_by == _line(opened[0], "Requested by"):
        raise PermissionError("Activation is the owner's, and never the requester's")
    if not any(x.kind == "client_authorization" and x.decided_at >= d.decided_at
               for x in rows):
        raise PermissionError("The client has not authorized it")
    runs = [t for t in wf.test_runs if t.get("review") == rid
            and t.get("candidate") == _line(d, "Candidate")]
    if not runs or not runs[-1]["passed"] == runs[-1]["cases"] > 0:
        raise PermissionError("No passing re-test of the mandate that would run")


def rehearse(wf, agent_id, issued_by, **fields):
    """A replayed copy of the record with the proposed mandate issued on it, for a re-test.
    The rule governs the real record; nothing here touches it."""
    trial = Workforce.replay(wf.log)
    _REHEARSALS.append(trial)
    try:
        issue_mandate(trial, agent_id, issued_by, **fields)
    finally:
        _REHEARSALS.remove(trial)
    return trial


def change_status(wf, agent_id, status, decided_by, rationale, evidence=()):
    """Every change of status is a recorded management decision."""
    if status not in AGENT_STATUSES:
        raise ValueError(f"Unknown status: {status}")
    agent = wf.agents[agent_id]
    if agent.origin != "kellbrook":     # v1.0.5: as Chapter 1's register already says
        raise PermissionError("The client's systems are the client's to start, narrow or stop")
    if agent.status == "retired":
        raise ValueError("A retired agent cannot be brought back")
    if status in ("active", "restricted") and agent.mandate_version == 0:
        raise ValueError("An agent cannot operate without a mandate")
    if agent.status == "suspended" and status in ("active", "restricted") and not evidence:
        raise ValueError("Reinstatement needs evidence")
    if status == "active" and agent.status in ("restricted", "suspended"):
        # Chapter 8 v0.2: the shared restoration safeguard, on every path back to active.
        safeguard.check_reactivation(wf, agent_id)
    if status == "retired":
        # v1.0.7: the shared retirement safeguard, once the retirement rule is on the record.
        safeguard.check_retirement(wf, agent_id)
    decision = record_decision(wf, "agent_status", agent_id, status, rationale, decided_by, evidence)
    wf.record("agent_status_changed", decided_by, agent_id, status=status,
              decision_id=decision.decision_id)
    if status in REVOKING_STATUSES:
        outstanding = sorted(a.approval_id for a in wf.approvals.values()
                             if a.agent_id == agent_id and not a.used and not a.revoked)
        if outstanding:
            wf.record("approvals_revoked", decided_by, agent_id, approval_ids=outstanding,
                      reason=f"Agent {status}", decision_id=decision.decision_id)
    return decision


def as_status(agent, status):
    """A copy of the agent with a different status, for dry runs such as a test pack."""
    return replace(agent, status=status)
