"""Chapter 3: the work map. Steps, who does each, the handoffs between them, and whether
the people asked to review or receive agent output actually have the hours.

Nominal capacity is the hours on the plan. Available capacity is what is left after
firm meetings, training and other commitments. A person's planned load is the steps they
carry plus the minutes written on the handoffs they receive. The map flags handoffs with
nobody on the receiving end and anyone carrying planned work, reviewer or not, whose
planned load exceeds their available hours.
"""
from ..core.decisions import record_decision
from ..core.model import STEP_KINDS


def add_step(wf, step_id, description, done_by, added_by, allocation=None, kind="work", workstream=""):
    """A step done by a person (with minutes a week), an agent, or another party."""
    if kind not in STEP_KINDS:
        raise ValueError(f"Unknown step kind: {kind}")
    if step_id in wf.steps:
        raise ValueError(f"Step already on the map: {step_id}")
    allocation = dict(allocation or {})
    _check_allocation(wf, allocation)
    wf.record("step_added", added_by, step_id, step_id=step_id, description=description,
              done_by=done_by, kind=kind, workstream=workstream, allocation=allocation)
    return wf.steps[step_id]


def add_handoff(wf, handoff_id, from_step, to_step, what, added_by, receiver="", minutes=0):
    for step in (from_step, to_step):
        if step not in wf.steps:
            raise ValueError(f"Unknown step: {step}")
    if receiver and receiver not in wf.people:
        raise ValueError(f"Unknown person: {receiver}")
    _check_minutes(minutes)
    if minutes and not receiver:
        raise ValueError("Receiving time needs a named receiver")
    if handoff_id in wf.handoffs:
        raise ValueError(f"Handoff already on the map: {handoff_id}")
    wf.record("handoff_added", added_by, handoff_id, handoff_id=handoff_id, from_step=from_step,
              to_step=to_step, what=what, receiver=receiver, minutes=minutes)
    return wf.handoffs[handoff_id]


def assign_receiver(wf, handoff_id, person, decided_by, rationale, minutes=None):
    """Name the person on the receiving end of a handoff, and the minutes a week it takes them.
    Those minutes count in the receiver's planned load."""
    if person not in wf.people:
        raise ValueError(f"Unknown person: {person}")
    handoff = wf.handoffs[handoff_id]
    minutes = handoff.minutes if minutes is None else minutes
    _check_minutes(minutes)
    decision = record_decision(wf, "handoff_owner", handoff_id, f"{person}, {minutes} min a week",
                               rationale, decided_by)
    wf.record("handoff_assigned", decided_by, handoff_id, receiver=person, minutes=minutes,
              decision_id=decision.decision_id)
    return decision


def allocate(wf, step_id, allocation, decided_by, rationale):
    """Decide who carries a step, in minutes a week, for example splitting a review."""
    allocation = dict(allocation)
    _check_allocation(wf, allocation)
    choice = ", ".join(f"{p} {m} min" for p, m in sorted(allocation.items()))
    decision = record_decision(wf, "allocation", step_id, choice, rationale, decided_by)
    wf.record("step_allocated", decided_by, step_id, allocation=allocation,
              decision_id=decision.decision_id)
    return decision


def _check_allocation(wf, allocation):
    for person, minutes in allocation.items():
        if person not in wf.people:
            raise ValueError(f"Unknown person: {person}")
        _check_minutes(minutes)


def _check_minutes(minutes):
    if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes < 0:
        raise ValueError("Minutes a week must be a whole number, zero or more")


def load(wf, person_id, kind=None):
    """Minutes a week the steps on the map ask of one person."""
    return sum(s.allocation.get(person_id, 0) for s in wf.steps.values()
               if kind is None or s.kind == kind)


def receiving_load(wf, person_id):
    """Minutes a week one person spends receiving and acting on handoffs."""
    return sum(h.minutes for h in wf.handoffs.values() if h.receiver == person_id)


# LISTING 3.1 START
def capacity(wf, person_id):
    """Compare the planned load with nominal and with available hours.
    The planned load is the steps a person carries plus the handoffs they receive."""
    person = wf.people[person_id]
    receiving = receiving_load(wf, person_id)
    planned = load(wf, person_id) + receiving
    nominal = person.nominal_hours * 60
    available = person.available_hours * 60
    return {
        "planned": planned,
        "review": load(wf, person_id, kind="review"),
        "receiving": receiving,
        "nominal": nominal,
        "available": available,
        "fits_on_paper": planned <= nominal,
        "fits_in_practice": planned <= available,
        "headroom": available - planned,
    }
# LISTING 3.1 END


# LISTING 3.2 START
def flags(wf):
    """What the manager must settle before the map is used. Capacity is checked
    for everyone carrying planned work: reviewers, receivers and anyone else."""
    unowned = [h.handoff_id for h in wf.handoffs.values() if not h.receiver]
    carrying = [p for p in sorted(wf.people) if capacity(wf, p)["planned"] > 0]
    over = [p for p in carrying if not capacity(wf, p)["fits_in_practice"]]
    return {"unowned_handoffs": unowned, "over_capacity": over}
# LISTING 3.2 END


def handoff_missed(wf, handoff_id, description, noticed_by):
    """A handoff that nobody received. Every task on either side may still have been done."""
    wf.record("handoff_missed", noticed_by, handoff_id, description=description, noticed_by=noticed_by)


def handoff_received(wf, handoff_id, person_id, note=""):
    handoff = wf.handoffs[handoff_id]
    if handoff.receiver != person_id:
        raise PermissionError("Only the named receiver records receipt")
    wf.record("handoff_received", person_id, handoff_id, person_id=person_id, note=note)


def hm(minutes):
    sign = "-" if minutes < 0 else ""
    h, m = divmod(abs(int(round(minutes))), 60)
    return f"{sign}{h}h {m:02d}m"
