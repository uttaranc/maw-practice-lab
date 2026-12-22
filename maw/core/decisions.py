"""Every management decision is stored the same way."""


def record_decision(wf, kind, subject, choice, rationale, decided_by,
                    evidence=(), conditions="", checker=""):
    if decided_by not in wf.people:
        raise ValueError("Decisions are made by named people")
    if not str(rationale).strip():
        raise ValueError("Every decision needs a rationale")
    decision_id = f"D{len(wf.decisions) + 1:03d}"
    wf.record("decision_recorded", decided_by, subject,
              decision_id=decision_id, kind=kind, subject=subject, choice=choice,
              rationale=rationale, evidence=list(evidence), decided_by=decided_by,
              decided_at=wf.clock.now, conditions=conditions, checker=checker)
    return wf.decisions[decision_id]
