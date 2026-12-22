"""Chapter 4: registering an agent, writing its mandate and deciding its status."""
from dataclasses import replace

from ..core import safeguard
from ..core.decisions import record_decision
from ..core.model import AGENT_STATUSES, Mandate
from ..core.validation import to_amount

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
                  stopping_rule, review_week, restricted_tasks=()):
    """The accountable owner issues a new version. Earlier versions are kept unchanged."""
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
    wf.record("mandate_issued", issued_by, agent_id, **mandate.to_data())
    return mandate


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
