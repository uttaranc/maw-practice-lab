"""Chapter 4: checking each request against the mandate, approving it and doing the work."""
from ..core.model import ALLOW, CANNOT_EXECUTE, DENY, REVIEW, Request
from ..core.validation import to_amount
from .mandate import as_status, change_status


# LISTING 4.1 START
def evaluate(agent, mandate, request):
    """Rule ALLOW, DENY or HUMAN_REVIEW. The agent never rules on itself."""
    if mandate is None or agent.status in CANNOT_EXECUTE:
        return DENY, "Agent may not operate while " + agent.status
    cost = to_amount(request.estimated_cost)
    if cost is None:
        return DENY, "Invalid cost"
    if request.task in mandate.prohibited_tasks:
        return DENY, "Prohibited by mandate"
    if agent.status == "restricted" and request.task not in mandate.restricted_tasks:
        return DENY, "Not allowed while restricted"
    if request.task not in mandate.permitted_tasks:
        return DENY, "Task outside mandate"
    if request.data_scope not in mandate.permitted_data:
        return DENY, "Unauthorized data access"
    if cost > mandate.spending_limit:
        return REVIEW, "Spending limit exceeded"
    if request.task in mandate.approval_tasks:
        return REVIEW, "Human approval required"
    return ALLOW, "Within delegated authority"
# LISTING 4.1 END


def submit(wf, agent_id, task, data_scope, estimated_cost):
    """An agent proposes work. The policy check rules on it and the ruling is recorded."""
    agent = wf.agents[agent_id]
    request_id = f"R{len(wf.requests) + 1:04d}"
    wf.record("request_submitted", agent_id, request_id, request_id=request_id,
              agent_id=agent_id, task=task, data_scope=data_scope,
              estimated_cost=str(estimated_cost), submitted_at=wf.clock.now)
    decision, reason = evaluate(agent, wf.mandate(agent_id), wf.requests[request_id])
    wf.record("request_ruled", "policy check", request_id, request_id=request_id,
              decision=decision, reason=reason, mandate_version=agent.mandate_version)
    return request_id


def grant_approval(wf, request_id, approver):
    """A named person approves one specific request. A prohibited request cannot be approved."""
    request = wf.requests[request_id]
    ruling = wf.rulings[request_id]
    agent = wf.agents[request.agent_id]
    mandate = wf.mandate(request.agent_id)
    if ruling.decision != REVIEW:
        raise PermissionError("Only a request waiting for human review can be approved")
    if ruling.mandate_version != agent.mandate_version:
        raise PermissionError("The mandate has changed since this request was ruled on; resubmit it")
    if approver not in mandate.approvers:
        raise PermissionError(f"{approver} is not named in the mandate as an approver")
    if any(a.request_id == request_id and not a.revoked for a in wf.approvals.values()):
        raise PermissionError("This request already has an approval")
    approval_id = f"A{len(wf.approvals) + 1:03d}"
    wf.record("approval_granted", approver, request_id, approval_id=approval_id,
              request_id=request_id, agent_id=request.agent_id,
              mandate_version=ruling.mandate_version, task=request.task,
              data_scope=request.data_scope, estimated_cost=request.estimated_cost,
              approver=approver, granted_at=wf.clock.now, used=False)
    return approval_id


def execute(wf, request_id, approval_id=None):
    """Recheck authority immediately before the work is done. Returns True if it was done."""
    request = wf.requests[request_id]
    agent = wf.agents[request.agent_id]
    if request_id in wf.executed:
        return _refuse(wf, request_id, "Already executed")
    decision, reason = evaluate(agent, wf.mandate(agent.agent_id), request)
    if decision == DENY:
        return _refuse(wf, request_id, "Recheck: " + reason)
    used = ""
    if decision == REVIEW:
        approval = _matching_approval(wf, request, agent, approval_id)
        if isinstance(approval, str):
            return _refuse(wf, request_id, approval)
        used = approval.approval_id
    wf.record("work_executed", agent.agent_id, request_id, request_id=request_id, approval_id=used)
    return True


def _matching_approval(wf, request, agent, approval_id):
    if approval_id:
        found = [a for a in wf.approvals.values() if a.approval_id == approval_id]
    else:
        found = [a for a in wf.approvals.values() if a.request_id == request.request_id]
        found = [a for a in found if not a.revoked] or found
    if not found:
        return "No approval for this request"
    approval = found[0]
    if approval.request_id != request.request_id:
        return "Approval belongs to a different request"
    if approval.revoked:
        return "Approval revoked by a change of status; fresh authorization required"
    if approval.used:
        return "Approval already used"
    bound = (approval.agent_id, approval.task, approval.data_scope, approval.estimated_cost)
    if bound != (request.agent_id, request.task, request.data_scope, request.estimated_cost):
        return "Approval does not match the request"
    if approval.mandate_version != agent.mandate_version:
        return "Mandate has changed since approval"
    return approval


def _refuse(wf, request_id, reason):
    wf.record("execution_refused", "policy check", request_id, request_id=request_id, reason=reason)
    return False


def record_breach(wf, agent_id, description, detected_by):
    """An action actually happened outside the mandate. The owner's stopping rule applies."""
    agent = wf.agents[agent_id]
    mandate = wf.mandate(agent_id)
    wf.record("breach_detected", detected_by, agent_id, description=description,
              mandate_version=agent.mandate_version, detected_by=detected_by)
    wf.record("owner_notified", "system", agent_id, owner=agent.owner, about="breach")
    if mandate.stopping_rule == "suspend_on_breach" and agent.status not in ("suspended", "retired"):
        change_status(wf, agent_id, "suspended", agent.owner,
                      f"Stopping rule in mandate version {agent.mandate_version} applied after a breach",
                      evidence=(description,))


def run_test_pack(wf, agent_id, cases, run_by, as_if="active"):
    """Rule each test case without doing any real work. Returns one row per case."""
    agent = as_status(wf.agents[agent_id], as_if)
    mandate = wf.mandate(agent_id)
    rows = []
    for situation, task, scope, cost, expected in cases:
        decision, reason = evaluate(agent, mandate, Request("TEST", agent_id, task, scope, str(cost), wf.clock.now))
        rows.append({"situation": situation, "expected": expected, "actual": decision,
                     "passed": decision == expected, "reason": reason})
    wf.record("test_pack_run", run_by, agent_id, run_by=run_by, mandate_version=mandate.version,
              cases=len(rows), passed=sum(r["passed"] for r in rows))
    return rows
