"""Chapter 4: the items an agent stops on, who carries them, and what they cost.

Two measures are kept apart. Elapsed time (how long an item waited) affects the
business. Effort (the minutes people actually spent) affects the workforce.
"""
from ..core.clock import day_of_week, minute_of_day
from ..core.decisions import record_decision
from ..core.model import STOP_REASONS, WORKING_HOURS


def set_routing(wf, agent_id, routes, decided_by, rationale):
    """The manager decides who owns each kind of stopped item."""
    for reason, person in routes.items():
        if reason not in STOP_REASONS or person not in wf.people:
            raise ValueError(f"Invalid route: {reason} to {person}")
    choice = ", ".join(f"{r} to {p}" for r, p in sorted(routes.items()))
    decision = record_decision(wf, "queue_ownership", agent_id, choice, rationale, decided_by)
    wf.record("routing_set", decided_by, agent_id, routes=dict(routes), decision_id=decision.decision_id)
    return decision


def stop(wf, agent_id, reason, description):
    """The agent stops and hands the item to a person instead of guessing."""
    if reason not in STOP_REASONS:
        raise ValueError(f"Unknown reason: {reason}")
    item_id = f"S{len(wf.items) + 1:03d}"
    wf.record("item_stopped", agent_id, item_id, item_id=item_id, agent_id=agent_id,
              reason=reason, description=description, opened_at=wf.clock.now,
              assigned_to="", effort_minutes=0, cleared_at=-1)
    routes = wf.routing.get(agent_id)
    if routes is not None:
        person, how = routes.get(reason, ""), "routing decision"
    else:
        person, how = wf.agents[agent_id].reviewer, "default: day-to-day reviewer"
    if person:
        wf.record("item_assigned", how, item_id, person_id=person)
    return item_id


def assign(wf, item_id, person_id, assigned_by):
    if person_id not in wf.people:
        raise ValueError(f"Unknown person: {person_id}")
    wf.record("item_assigned", assigned_by, item_id, person_id=person_id)


def work_on(wf, item_id, person_id, minutes):
    """Log the minutes a person actually spent on an item."""
    item = wf.items[item_id]
    if minutes <= 0:
        raise ValueError("Effort must be a positive number of minutes")
    wf.record("effort_logged", person_id, item_id, person_id=person_id, agent_id=item.agent_id,
              category="exception", minutes=minutes, at=wf.clock.now, note=item.reason)


def clear(wf, item_id, person_id):
    item = wf.items[item_id]
    if item.cleared_at >= 0:
        raise ValueError("Item already cleared")
    wf.record("item_cleared", person_id, item_id, person_id=person_id)


def out_of_hours_minutes(start, minutes):
    """Minutes of a block of work that fall outside 09:00 to 18:00, Monday to Friday."""
    count = 0
    for t in range(start, start + minutes):
        weekday = day_of_week(t) <= 5
        inside = WORKING_HOURS[0] <= minute_of_day(t) < WORKING_HOURS[1]
        if not (weekday and inside):
            count += 1
    return count


def queue_summary(wf, agent_id, start, end):
    """Everything opened in [start, end): counts, effort and elapsed time."""
    items = [i for i in wf.items.values() if i.agent_id == agent_id and start <= i.opened_at < end]
    cleared = [i for i in items if i.cleared_at >= 0]
    by_reason = {r: sum(1 for i in items if i.reason == r) for r in STOP_REASONS}
    effort = sum(i.effort_minutes for i in items)
    return {
        "items": len(items),
        "by_reason": {r: n for r, n in by_reason.items() if n},
        "open": len(items) - len(cleared),
        "unassigned": sum(1 for i in items if not i.assigned_to),
        "effort_minutes": effort,
        "average_effort": effort / len(items) if items else 0,
        "average_elapsed": sum(i.elapsed_minutes for i in cleared) / len(cleared) if cleared else 0,
    }


def workload(wf, agent_id, start, end, category="exception"):
    """Who carried the work, and how much of it fell outside working hours."""
    result = {}
    for e in wf.efforts:
        if e.agent_id == agent_id and e.category == category and start <= e.at < end:
            row = result.setdefault(e.person_id, {"minutes": 0, "out_of_hours": 0})
            row["minutes"] += e.minutes
            row["out_of_hours"] += out_of_hours_minutes(e.at, e.minutes)
    return result


def hours(minutes):
    h, m = divmod(int(round(minutes)), 60)
    return f"{h}h {m:02d}m"
