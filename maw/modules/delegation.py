"""Chapter 2: deciding, task by task, whether a person, an agent with review, or an agent
does the work, and keeping the baseline so later chapters can judge the result.

The module recommends. The manager decides, and her choice and reason are recorded
next to the recommendation, whether or not they agree.
"""
from ..core.decisions import record_decision
from ..core.model import ASSIGNMENTS, CONSEQUENCES

LEARNING = ("low", "some", "high")
# Kellbrook's fictional threshold, chosen for this team in the story. It is a test of time
# saved only: a short task can still carry considerable business value, judged separately.
WORTH_IT_MINUTES_PER_WEEK = 60


def define_task(wf, task_id, description, consequence, reversible, weekly_volume,
                learning_value, defined_by):
    if consequence not in CONSEQUENCES:
        raise ValueError(f"Unknown consequence: {consequence}")
    if not isinstance(reversible, bool):
        raise TypeError("Reversible must be True or False, not a string or number")
    if learning_value not in LEARNING:
        raise ValueError(f"Unknown learning value: {learning_value}")
    if not isinstance(weekly_volume, int) or isinstance(weekly_volume, bool) or weekly_volume < 0:
        raise ValueError("Weekly volume must be a whole number, zero or more")
    if task_id in wf.tasks:
        raise ValueError(f"Task already defined: {task_id}")
    wf.record("task_defined", defined_by, task_id, task_id=task_id, description=description,
              consequence=consequence, reversible=reversible, weekly_volume=weekly_volume,
              learning_value=learning_value, timed_minutes=0, timings=0, assignment="")
    return wf.tasks[task_id]


def time_task(wf, task_id, minutes, timed_by, done_by):
    """One timing of the work done by hand. The baseline is the average of the timings."""
    if task_id not in wf.tasks:
        raise ValueError(f"Unknown task: {task_id}")
    if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes <= 0:
        raise ValueError("A timing must be a positive whole number of minutes")
    wf.record("baseline_timed", timed_by, task_id, minutes=minutes, timed_by=timed_by, done_by=done_by)


def weekly_minutes(task):
    """The work's size today: volume times the measured baseline. None until measured."""
    if task.baseline_minutes is None:
        return None
    return task.weekly_volume * task.baseline_minutes


# LISTING 2.1 START
def recommend(task):
    """A starting point for the manager, never her decision."""
    if task.baseline_minutes is None:
        return "measure first", "No baseline: time saved could never be judged"
    if weekly_minutes(task) < WORTH_IT_MINUTES_PER_WEEK:
        return "person", "Saves too little time to repay setting up and checking"
    if task.consequence == "high" and not task.reversible:
        return "person", "A serious mistake could not be undone"
    if task.consequence == "high" or not task.reversible:
        return "agent with review", "A person checks before it has any effect"
    if task.consequence == "medium":
        return "agent with review", "Moderate consequences: review each output"
    return "agent", "Low consequence, reversible and measured"
# LISTING 2.1 END


def decide(wf, task_id, choice, decided_by, rationale):
    """Record the manager's choice beside the recommendation, with her reason."""
    if choice not in ASSIGNMENTS:
        raise ValueError(f"Unknown assignment: {choice}")
    task = wf.tasks[task_id]
    recommended, why = recommend(task)
    measured = (f"Baseline {task.baseline_minutes:.0f} minutes from {task.timings} timings"
                if task.timings else "No baseline measured")
    evidence = (measured,)
    decision = record_decision(wf, "delegation", task_id, choice, rationale, decided_by,
                               evidence=evidence + (f"Recommended: {recommended} ({why})",))
    wf.record("task_assigned", decided_by, task_id, assignment=choice, recommendation=recommended,
              agrees=choice == recommended, decision_id=decision.decision_id)
    return decision


def can_judge(task):
    """Can a later review say how much time the change saved? Only with a baseline.
    New capabilities and quality gains can be judged in other ways (Chapter 2)."""
    return task.baseline_minutes is not None


def assessment(wf):
    """One row per task: what the manager reads before deciding, and what she chose."""
    rows = []
    for task in wf.tasks.values():
        recommended, why = recommend(task)
        rows.append({
            "task_id": task.task_id,
            "description": task.description,
            "consequence": task.consequence,
            "reversible": task.reversible,
            "learning_value": task.learning_value,
            "baseline_minutes": task.baseline_minutes,
            "timings": task.timings,
            "weekly_minutes": weekly_minutes(task),
            "recommendation": recommended,
            "reason": why,
            "choice": task.assignment,
        })
    return rows


def baseline_record(wf):
    """The baselines kept for later reviews (Chapters 6 and 13 measure against them)."""
    return {t.task_id: t.baseline_minutes for t in wf.tasks.values()}
