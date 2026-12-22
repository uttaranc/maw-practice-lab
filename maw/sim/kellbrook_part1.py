"""The Kellbrook story for Part I (Chapters 1 to 3), Weeks 1 to 9, as a deterministic simulation.

All people, organizations, agents and figures are fictional. Week 1 is the first week of
January. Frances Arden starts a new engagement for Harrowmere Freight, a logistics client.
Chapter 1 (Weeks 1 and 2): the inventory and owners. Chapter 2 (Weeks 5 to 7): what to
delegate, and the February baseline. Chapter 3 (Weeks 7 to 9): the work map for March,
when Gleaner and Plumbline arrive (Chapter 4 begins in Week 10).
"""
from dataclasses import replace

from ..core.clock import at
from ..core.workforce import Workforce, add_person
from ..modules import delegation, mandate, registry, workmap

CANONICAL_CHOICES = {"chart": "retire", "inbox": "retire", "briefs": "agent with review",
                     "benchmark": "measure first", "reviews": "split", "planning": "teodor"}
CHART_OPTIONS = {
    "retire": "Retire it: the client gets delivery figures only in the reviewed weekly pack",
    "keep_send": "Keep it sending every Monday, owned by Frances, checked by Teodor afterward",
    "keep_internal": "Keep it, but send the chart to Hana, who checks it before forwarding",
}
INBOX_OPTIONS = {
    "retire": "Retire it: Teodor sorts the engagement mailbox by hand",
    "keep": "Keep it acknowledging client emails, owned by Frances, reviewed by Hana",
}
BRIEF_OPTIONS = {
    "agent with review": "Agent with review: Gleaner drafts, a person reviews every brief",
    "agent": "Agent: Gleaner's briefs go straight to the partners",
    "person": "Person: analysts keep writing briefs by hand",
}
BENCHMARK_OPTIONS = {
    "measure first": "Measure first: Teodor does the first two by hand to set a baseline",
    "agent": "Agent now: give the new benchmarking work to Gleaner from March",
}
REVIEW_OPTIONS = {
    "split": "Frances reviews Plumbline's summary; Teodor reviews one brief in six",
    "hana_all": "Frances reviews Plumbline's summary; Hana keeps every brief review",
    "as_drawn": "Leave the plan as drawn: Hana reviews the summary and every brief",
}
PLANNING_OPTIONS = {
    "teodor": "Teodor reads the planning agent's weekly recommendations",
    "hana": "Hana reads them",
    "nobody": "Leave it for now",
}
OPTIONS = {"chart": CHART_OPTIONS, "inbox": INBOX_OPTIONS, "briefs": BRIEF_OPTIONS,
           "benchmark": BENCHMARK_OPTIONS, "reviews": REVIEW_OPTIONS, "planning": PLANNING_OPTIONS}

# Chapter 1. The inventory as Hana and Teodor compiled it in Week 1 (illustrative).
# id, name, kind as listed (often the label of the tool it was built in), purpose, owner,
# origin, built_by, acts_externally
INVENTORY = [
    ("a01", "Drafting assistant (Frances)", "assistant", "Drafting", "frances", "kellbrook", "", False),
    ("a02", "Drafting assistant (Hana)", "assistant", "Drafting", "hana", "kellbrook", "", False),
    ("a03", "Drafting assistant (Teodor)", "assistant", "Drafting", "teodor", "kellbrook", "", False),
    ("a04", "Drafting assistant (Edmund)", "assistant", "Drafting", "edmund", "kellbrook", "", False),
    ("a05", "Interview transcription assistant", "assistant", "Transcribe depot interviews", "hana", "kellbrook", "", False),
    ("a06", "Spreadsheet assistant", "assistant", "Formulas and checks", "teodor", "kellbrook", "", False),
    ("a07", "Slide formatting assistant", "assistant", "Format client slides", "hana", "kellbrook", "", False),
    ("a08", "Translation assistant", "assistant", "Translate depot documents", "teodor", "kellbrook", "", False),
    ("x19", "Engagement inbox triage", "assistant", "Sort client emails and send acknowledgments", "", "kellbrook", "diagnostic team", True),
    ("w01", "Nightly copy of shipment data", "workflow", "Copy client shipments to the engagement folder", "", "kellbrook", "imre", False),
    ("w02", "Second nightly copy of shipment data", "workflow", "Duplicate of the nightly copy", "", "kellbrook", "", False),
    ("w03", "Monday on-time delivery chart", "workflow", "Email an on-time chart to regional managers", "", "kellbrook", "imre", True),
    ("w04", "Friday status chase reminder", "workflow", "Remind the team to chase status reports", "hana", "kellbrook", "", False),
    ("w05", "Carrier rate-sheet watcher", "workflow", "Flag changes on carriers' rate sheets", "", "kellbrook", "imre", False),
    ("w06", "Timesheet reminder", "workflow", "Weekly timesheet reminder", "platform", "kellbrook", "", False),
    ("w07", "Depot dwell-time extract", "workflow", "Weekly extract from the warehouse system", "hf_it", "harrowmere", "", False),
    ("w08", "Fuel-surcharge table refresh", "workflow", "Refresh fuel surcharges in the cost model", "", "kellbrook", "imre", False),
    ("w09", "Engagement folder backup", "workflow", "Weekly backup", "platform", "kellbrook", "", False),
    ("g01", "Relay (engagement workspace)", "agent", "Meeting notes, actions and internal follow-ups", "frances", "kellbrook", "", False),
    ("g02", "Harrowmere planning agent", "agent", "Recommend changes to the depot network", "maud", "harrowmere", "", False),
    ("g03", "Harrowmere customer-service agent", "agent", "Answer customers' shipment questions", "hf_service", "harrowmere", "", False),
    ("g04", "Harrowmere carrier-booking agent", "agent", "Book carriers on contracted lanes", "hf_carrier", "harrowmere", "", False),
    ("g05", "Proposal research agent", "agent", "Research from the proposal stage; still has folder access", "", "kellbrook", "proposal team", False),
]
CHART_ID, INBOX_ID = "w03", "x19"
# How each entry works, as Frances found it in Week 1. id: (what starts it, oversight as found,
# chooses its own actions?, follows steps set in advance?, does a person direct each use?).
# The last three answers are Frances's test (registry.kind_of); the first two are separate fields.
_ASSISTANT = ("person", "approval", False, False, True)
_WORKFLOW = ("schedule", "none", False, True, False)
HOW_IT_WORKS = dict(
    {a: _ASSISTANT for a in ("a01", "a02", "a03", "a04", "a05", "a06", "a07", "a08")},
    **{w: _WORKFLOW for w in ("w01", "w02", "w03", "w04", "w05", "w06", "w07", "w08", "w09")},
    x19=("event", "none", True, False, False),       # an arriving email starts it; nobody reads first
    g01=("event", "review", True, False, False),     # Relay: a meeting starts it; Hana reviews
    g02=("schedule", "approval", True, False, False),  # planning agent: Maud's planners approve
    g03=("event", "none", True, False, False),
    g04=("event", "review", True, False, False),
    g05=("person", "review", True, False, False),    # proposal research: a person starts it
    gleaner=("person", "approval", True, False, False),   # an analyst's request; every brief approved
    plumbline=("schedule", "approval", True, False, False),  # Friday; summary approved before use
)
# Owner decisions in Week 2 that also settle oversight: Teodor checks these after they run.
CHECKED_AFTER = ("w01", "w05", "w08")


def test_kind(agent_id):
    """Frances's test applied to one entry."""
    return registry.kind_of(*HOW_IT_WORKS[agent_id][2:])


# Mailbox sorted by hand, minutes a day, repeating (average 25).
MAILBOX_PATTERN = (20, 30, 25, 25, 20, 30, 25, 25, 25, 25)
ACKS_PER_DAY = (2, 1, 3, 2, 1)
CHART_CHECK_MINUTES = 15

# Chapter 2. Recurring tasks, assessed in February. id, description, consequence, reversible,
# weekly volume, learning value, timings taken by hand in Weeks 6 and 7.
TASKS = [
    ("T1", "Client and market research briefs", "low", True, 12, "some",
     (70, 85, 95, 60, 80, 115, 75, 55, 90, 80, 85, 70, 100, 65, 75)),
    ("T2", "Weekly status summary from five workstreams", "medium", True, 1, "some", (235, 245)),
    ("T3", "Depot interview synthesis", "medium", True, 4, "high", (95, 80, 100, 85, 90, 90)),
    ("T4", "Carrier rate comparison", "low", True, 2, "low", (40, 50, 45, 45)),
    ("T5", "Network cost model changes", "high", False, 3, "high", (110, 135, 120, 115)),
    ("T6", "Steering pack sign-off", "high", False, 1, "some", (55, 65)),
    ("T7", "Engagement mailbox sorting", "low", True, 5, "some", None),   # timed from the mailbox log
    ("T8", "Competitor depot benchmarking (new)", "medium", True, 1, "some", ()),
    ("T9", "Timesheets and expenses", "low", True, 1, "low", (40, 50)),
]
EDMUND_WANTS_AGENTS = ("T1", "T2", "T3", "T4", "T7", "T8", "T9")
CANONICAL_DELEGATION = {
    "T1": ("agent with review", "Briefs feed advice to the client; review every brief until the first month shows the quality"),
    "T2": ("agent with review", "Draft only at first; Frances reviews the summary before it goes anywhere"),
    "T3": ("person", "Interview synthesis is how analysts learn the client's operation; keep it with people"),
    "T4": ("agent", "Low consequence, reversible and measured; sample the comparisons monthly"),
    "T5": ("person", "Feeds the depot recommendation; mistakes would be hard to undo"),
    "T6": ("person", "Nothing reaches the steering group without a person's sign-off"),
    "T7": ("person", "Teodor is learning who is who at the client; revisit in the second quarter"),
    "T8": ("measure first", "New work with no baseline; do the first two by hand"),
    "T9": ("person", "Too small to be worth an agent"),
}
BENCHMARK_TIMINGS = ((8, 150), (9, 170))   # week, minutes (Teodor, by hand)

# Chapter 3. Minutes a week each person already carries in the March plan (illustrative).
HANA_CARRIED = (("H-WORKSHOPS", "Client workshops and meetings", 600), ("H-PACK", "Steering pack preparation", 300),
                ("H-MODEL", "Network cost model", 360), ("H-COORD", "Workstream coordination and chasing reports", 240),
                ("H-SUPERVISE", "Supervising Teodor", 120), ("H-ANALYSIS", "Own analysis", 180))
TEODOR_CARRIED = (("T-INTERVIEWS", "Depot interview synthesis", 360), ("T-SUPPORT", "Analysis support", 1140),
                  ("T-WORKSHOPS", "Client workshops", 360))
BRIEFS_PER_WEEK_PLAN = 24        # the platform team's estimate for March
REVIEW_MINUTES = {"hana": 18, "teodor": 21}
SUMMARY_REVIEW_MINUTES = 90
DECISION_NOTE_MINUTES = 30
PLANNING_READ_MINUTES = 45
RATE_ALERT_MINUTES = 20
DATA_CHECK_MINUTES = 60
WORKSTREAMS = (("WS1", "Depot network", "hf_network"), ("WS2", "Carrier procurement", "hf_carrier"),
               ("WS3", "Warehouse operations", "hf_warehouse"), ("WS4", "Customer service and returns", "hf_service"),
               ("WS5", "Data and systems", "hf_data"))


def build_people(storyline="canonical"):
    wf = Workforce(storyline)
    for pid, name, role, nominal, available in (
            ("frances", "Frances Arden", "Engagement director", 45, 40),
            ("hana", "Hana Liu", "Consultant", 45, 38),
            ("teodor", "Teodor Corwin", "Analyst", 45, 40),
            ("edmund", "Edmund Pryor", "Engagement partner", 45, 12),
            ("julia", "Julia Brandt", "Digital practice partner", 45, 4),
            ("platform", "Kellbrook platform team", "Technical team", 40, 8),
            ("desk", "Kellbrook research desk", "Research analysts", 40, 10),
            ("imre", "Imre Faber", "Senior analyst, now on another engagement", 45, 2),
            ("maud", "Maud Hartigan", "Operations director, Harrowmere Freight", 45, 6),
            ("hf_it", "Harrowmere IT service desk", "Client IT", 40, 4),
            ("hf_network", "Harrowmere network lead", "Workstream lead", 45, 10),
            ("hf_carrier", "Harrowmere carrier lead", "Workstream lead", 45, 10),
            ("hf_warehouse", "Harrowmere warehouse lead", "Workstream lead", 45, 10),
            ("hf_service", "Harrowmere customer service lead", "Workstream lead", 45, 10),
            ("hf_data", "Harrowmere data lead", "Workstream lead", 45, 10)):
        add_person(wf, pid, name, role, nominal, available)
    return wf


def resolve(choices):
    choices = dict(CANONICAL_CHOICES, **(choices or {}))
    for key, options in OPTIONS.items():
        if choices[key] not in options:
            raise ValueError(f"Unknown choice for {key}: {choices[key]}")
    return choices


def run_part1(choices=None):
    """Weeks 1 to 9. Canonical choices reproduce every figure printed in Chapters 1 to 3."""
    choices = resolve(choices)
    wf = build_people("canonical" if choices == CANONICAL_CHOICES else "alternative")
    schedule = []

    def plan(t, fn, *args):
        schedule.append((t, len(schedule), fn, args))

    _plan_chapter1(plan, choices)
    _plan_chapter2(plan, choices)
    _plan_chapter3(plan, choices)
    for t, _, fn, args in sorted(schedule, key=lambda x: (x[0], x[1])):
        wf.clock.set(t)
        fn(wf, choices, *args)
    return wf


# ----- Chapter 1: Weeks 1 to 9 -------------------------------------------------------------

def _entry(wf, row, listed_by):
    agent_id, name, kind, purpose, owner, origin, built_by, external = row
    if origin != "kellbrook":
        reviewer = ""
    elif agent_id in ("w06", "w09"):
        reviewer = "platform"
    elif agent_id == "g01":
        reviewer = "hana"
    else:
        reviewer = owner
    initiation, oversight = HOW_IT_WORKS[agent_id][:2]
    registry.list_entry(wf, agent_id, name, kind, purpose, listed_by, initiation=initiation,
                        oversight=oversight, owner=owner, reviewer=reviewer,
                        origin=origin, built_by=built_by, acts_externally=external)


def _mailbox_days(choices):
    """Teodor sorts the mailbox by hand from Week 1, Thursday, unless the inbox agent is kept."""
    days = [(1, 4), (1, 5)] + [(w, d) for w in range(2, 10) for d in range(1, 6)]
    out = [(w, d, MAILBOX_PATTERN[i % len(MAILBOX_PATTERN)]) for i, (w, d) in enumerate(days)]
    if choices["inbox"] != "retire":
        out = [x for x in out if x[0] <= 2]
    return out


def _plan_chapter1(plan, choices):
    plan(at(1, 1, 9, 40), _chart_found)
    plan(at(1, 1, 10, 0), _chart_paused)
    plan(at(1, 3, 16, 0), _list_received)
    plan(at(1, 4, 9, 0), _inbox_paused)
    for week, day, minutes in _mailbox_days(choices):
        plan(at(week, day, 17, 30), _mailbox, minutes)
    plan(at(2, 4, 11, 0), _proposed_agents)
    plan(at(2, 5, 15, 0), _owner_decisions)
    for week in range(3, 10):
        if choices["chart"] != "retire":
            plan(at(week, 1, 6, 0), _chart_runs, week)
        if choices["inbox"] != "retire":
            for day in range(1, 6):
                plan(at(week, day, 12, 0), _inbox_runs, week, day)


def _row(agent_id):
    return next(r for r in INVENTORY if r[0] == agent_id)


def _chart_found(wf, choices):
    # Week 1, Monday. The chart reached the client at 06:00. Frances finds out at 09:40.
    _entry(wf, _row(CHART_ID), "frances")
    wf.record("issue_raised", "maud", CHART_ID, raised_by="maud",
              description="A Kellbrook chart reached 14 regional managers at 06:00, using the autumn "
                          "diagnostic's definition of on time")
    registry.ran(wf, CHART_ID, "On-time chart emailed to 14 regional managers at 06:00", reached_client=True)


def _chart_paused(wf, choices):
    mandate.change_status(wf, CHART_ID, "suspended", "frances",
                          "Paused: it sends to the client and nobody at Kellbrook owns it")


def _list_received(wf, choices):
    # Week 1, Wednesday. Hana and Teodor hand over the list.
    for row in INVENTORY:
        if row[0] != CHART_ID:
            _entry(wf, row, "hana")


def _inbox_paused(wf, choices):
    # Week 1, Thursday. Frances sorts the list by how each entry chooses its actions.
    # One entry is not what it was called.
    for agent_id in sorted(wf.agents):
        kind = test_kind(agent_id)
        if kind != wf.agents[agent_id].kind:
            registry.classify(wf, agent_id, kind, "frances",
                              "It chooses what to do with each email and what to reply; that makes it "
                              "an agent, whatever starts it")
    mandate.change_status(wf, INBOX_ID, "suspended", "frances",
                          "Paused: it sends acknowledgments to the client and nobody owns it")


def _mailbox(wf, choices, minutes):
    wf.record("effort_logged", "teodor", INBOX_ID, person_id="teodor", agent_id=INBOX_ID,
              category="administration", minutes=minutes, at=wf.clock.now, note="mailbox sorted by hand")


def _proposed_agents(wf, choices):
    # Week 2, Thursday. Julia Brandt's platform team confirms two agents for March.
    for agent_id, name, purpose in (("gleaner", "Gleaner", "Client research and operational analysis"),
                                    ("plumbline", "Plumbline", "Reconcile weekly workstream status reports")):
        initiation, oversight = HOW_IT_WORKS[agent_id][:2]
        registry.list_entry(wf, agent_id, name, test_kind(agent_id), purpose, "julia",
                            initiation=initiation, oversight=oversight, status="proposed")
        registry.assign_owner(wf, agent_id, "frances", "hana", "frances",
                              "Owned before it arrives: Frances answers for it, Hana reviews its work day to day")


def _owner_decisions(wf, choices):
    # Week 2, Friday. Frances decides on the seven entries with no owner.
    registry.assign_owner(wf, "w01", "frances", "teodor", "frances",
                          "The cost model depends on it; Teodor checks each morning that it ran and is complete",
                          oversight="review")
    registry.retire(wf, "w02", "frances", "Duplicate of the nightly copy; nobody uses its output")
    registry.assign_owner(wf, "w05", "frances", "teodor", "frances",
                          "The carrier workstream needs rate changes; Teodor checks it weekly",
                          oversight="review")
    registry.assign_owner(wf, "w08", "frances", "teodor", "frances",
                          "The cost model uses its surcharges; Teodor checks the table monthly",
                          oversight="review")
    registry.retire(wf, "g05", "frances", "Proposal work is finished; remove its access to the engagement folder")
    if choices["chart"] == "retire":
        registry.retire(wf, CHART_ID, "frances", "Delivery figures reach the client only in the reviewed weekly pack")
    elif choices["chart"] == "keep_send":
        registry.assign_owner(wf, CHART_ID, "frances", "teodor", "frances", "Keep sending; Teodor checks afterward",
                              oversight="review")
        registry.resume(wf, CHART_ID, "frances", "Definition updated to the engagement's",
                        evidence=("Imre Faber's handover note",))
    else:
        registry.assign_owner(wf, CHART_ID, "frances", "hana", "frances", "Keep it, but Hana checks each chart first",
                              oversight="approval")
        registry.resume(wf, CHART_ID, "frances", "Now sends to Hana, not the client",
                        evidence=("Imre Faber's handover note",))
    if choices["inbox"] == "retire":
        registry.retire(wf, INBOX_ID, "frances",
                        "No acknowledgment reaches the client unseen; Teodor sorts the mailbox by hand")
    else:
        registry.assign_owner(wf, INBOX_ID, "frances", "hana", "frances", "Keep it; Hana reads what it sent",
                              oversight="review")
        # An agent cannot run again without a written mandate, however short (Chapter 4).
        mandate.issue_mandate(wf, INBOX_ID, "frances", "Sort client emails and acknowledge them",
                              permitted_tasks={"sort_email", "send_acknowledgment"},
                              permitted_data={"engagement_mailbox"}, prohibited_tasks={"send_data"},
                              approval_tasks=set(), approvers={"frances"}, spending_limit="0",
                              stopping_rule="suspend_on_breach", review_week=14)
        registry.resume(wf, INBOX_ID, "frances", "Owner, reviewer and a minimal mandate in place",
                        evidence=("Handover note from the diagnostic team",))


def _inbox_runs(wf, choices, week, day):
    """Acknowledgments go to the client before anyone reads them."""
    for _ in range(ACKS_PER_DAY[day - 1]):
        registry.ran(wf, INBOX_ID, "Acknowledgment sent to the client", reached_client=True)
    if (week, day) == (4, 3):
        wf.record("issue_raised", "hf_data", INBOX_ID, raised_by="hf_data",
                  description="An acknowledgment promised a data extract by Friday that nobody had agreed")


def _chart_runs(wf, choices, week):
    if choices["chart"] == "keep_send":
        registry.ran(wf, CHART_ID, "On-time chart emailed to regional managers", reached_client=True)
        if week == 6:
            wf.record("issue_raised", "maud", CHART_ID, raised_by="maud",
                      description="Monday's chart and the steering pack give different on-time figures")
    else:
        registry.ran(wf, CHART_ID, "On-time chart sent to Hana, checked, then forwarded",
                     reached_client=True, reviewed_by="hana")
        wf.record("effort_logged", "hana", CHART_ID, person_id="hana", agent_id=CHART_ID,
                  category="verification", minutes=CHART_CHECK_MINUTES, at=wf.clock.now, note="chart checked")


# ----- Chapter 2: Weeks 5 to 9 -------------------------------------------------------------

def _tasks_for(choices):
    return [t for t in TASKS if not (t[0] == "T7" and choices["inbox"] != "retire")]


def _plan_chapter2(plan, choices):
    plan(at(5, 1, 9, 0), _edmund_request)
    plan(at(5, 2, 10, 0), _define_tasks)
    timings = [(t[0], m) for t in _tasks_for(choices) if t[6] for m in t[6]]
    for n, (task_id, minutes) in enumerate(timings):
        slot = n * 10 // len(timings)
        plan(at(6 + slot // 5, slot % 5 + 1, 17, 0) + n, _time, task_id, minutes)
    if choices["inbox"] == "retire":
        plan(at(7, 5, 17, 50), _time_mailbox)
    plan(at(7, 5, 18, 0), _delegation_decisions)
    for week, minutes in BENCHMARK_TIMINGS:
        plan(at(week, 3, 15, 0), _time_benchmark, minutes)


def _edmund_request(wf, choices):
    wf.record("issue_raised", "edmund", "delegation", raised_by="edmund",
              description="Put the agents on as much of the work as possible from March",
              tasks=list(EDMUND_WANTS_AGENTS))


def _define_tasks(wf, choices):
    for task_id, description, consequence, reversible, volume, learning, _ in _tasks_for(choices):
        delegation.define_task(wf, task_id, description, consequence, reversible, volume, learning, "frances")


def _time(wf, choices, task_id, minutes):
    done_by = {"T1": "teodor and the research desk", "T2": "hana and teodor"}.get(task_id, "the team")
    delegation.time_task(wf, task_id, minutes, "hana", done_by)


def _time_mailbox(wf, choices):
    """Teodor's own log of the mailbox, Weeks 6 and 7, becomes its baseline."""
    for e in [e for e in wf.efforts if e.agent_id == INBOX_ID and at(6, 1) <= e.at < at(8, 1)]:
        delegation.time_task(wf, "T7", e.minutes, "teodor", "teodor")


def _delegation_decisions(wf, choices):
    # Week 7, Friday: Frances decides each task.
    for task_id in wf.tasks:
        choice, reason = CANONICAL_DELEGATION[task_id]
        if task_id == "T1" and choices["briefs"] != "agent with review":
            choice, reason = choices["briefs"], "Reader's choice"
        if task_id == "T8" and choices["benchmark"] != "measure first":
            choice, reason = choices["benchmark"], "Reader's choice"
        delegation.decide(wf, task_id, choice, "frances", reason)


def _time_benchmark(wf, choices, minutes):
    if wf.tasks["T8"].assignment == "measure first":
        delegation.time_task(wf, "T8", minutes, "hana", "teodor")


def edmund_wants(wf):
    return [t for t in EDMUND_WANTS_AGENTS if t in wf.tasks]


# ----- Chapter 3: Weeks 7 to 9 -------------------------------------------------------------

def _plan_chapter3(plan, choices):
    plan(at(8, 1, 10, 0), _warehouse_complaint)
    plan(at(8, 2, 9, 0), _build_map)
    plan(at(8, 2, 9, 30), _record_missed_decision)
    plan(at(8, 5, 14, 0), _map_decisions)
    plan(at(9, 2, 12, 0), _decision_note_sent)
    plan(at(9, 3, 10, 0), _planning_recommendation)
    plan(at(9, 5, 16, 0), _planning_follow_up)


def _warehouse_complaint(wf, choices):
    wf.record("issue_raised", "hf_warehouse", "steering", raised_by="hf_warehouse",
              description="Three days spent on a depot option the steering group dropped on Thursday")


def _record_missed_decision(wf, choices):
    workmap.handoff_missed(wf, "H09", "The warehouse workstream spent three days on a depot option the steering "
                           "group had dropped the Thursday before", "hana")
def _build_map(wf, choices):
    add = workmap.add_step
    for step_id, ws, lead in WORKSTREAMS:
        add(wf, step_id, f"Status report: {ws}", lead, "frances", workstream=ws)
    add(wf, "RECON", "Reconcile status reports into one summary", "plumbline", "frances")
    add(wf, "RECON-REVIEW", "Review Plumbline's summary", "hana", "frances", {"hana": SUMMARY_REVIEW_MINUTES}, kind="review")
    for step_id, description, minutes in HANA_CARRIED:
        add(wf, step_id, description, "hana", "frances", {"hana": minutes})
    add(wf, "STEER", "Steering meeting", "frances", "frances", {"frances": 120})
    add(wf, "SIGNOFF", "Steering pack sign-off", "frances", "frances", {"frances": 60})
    add(wf, "ACTIONS", "Workstream actions", "hf_network", "frances")
    if choices["briefs"] == "person":
        add(wf, "BRIEFS", "Research briefs, by hand", "desk", "frances", {"desk": 960})
    else:
        add(wf, "BRIEFS", "Research briefs", "gleaner", "frances")
        plan = {"hana": BRIEFS_PER_WEEK_PLAN * REVIEW_MINUTES["hana"]} if choices["briefs"] == "agent with review" else {}
        add(wf, "BRIEF-REVIEW", "Review Gleaner's briefs", "hana", "frances", plan, kind="review")
    for step_id, description, minutes in TEODOR_CARRIED:
        add(wf, step_id, description, "teodor", "frances", {"teodor": minutes})
    mailbox = {"teodor": 125} if "T7" in wf.tasks else {}
    add(wf, "T-MAILBOX", "Engagement mailbox, by hand", "teodor" if mailbox else INBOX_ID, "frances", mailbox)
    bench = {"teodor": 160} if wf.tasks["T8"].assignment == "measure first" else {}
    add(wf, "T-BENCH", "Competitor depot benchmarking", "teodor" if bench else "gleaner", "frances", bench)
    add(wf, "COPY", "Nightly copy of shipment data", "w01", "frances")
    add(wf, "DATA-CHECK", "Check the nightly copy and the rate-sheet watcher", "teodor", "frances",
        {"teodor": DATA_CHECK_MINUTES}, kind="review")
    add(wf, "PLANREC", "Planning agent's weekly recommendations", "g02", "frances")
    add(wf, "WATCHER", "Carrier rate-sheet watcher", "w05", "frances")
    add(wf, "CARRIER", "Carrier procurement analysis", "hf_carrier", "frances")
    h = workmap.add_handoff
    for n, (step_id, ws, _lead) in enumerate(WORKSTREAMS, start=1):
        h(wf, f"H0{n}", step_id, "RECON", f"Weekly status report: {ws}", "frances", receiver="hana")
    h(wf, "H06", "RECON", "RECON-REVIEW", "Draft summary", "frances", receiver="hana")
    h(wf, "H07", "RECON-REVIEW", "H-PACK", "Reviewed summary", "frances", receiver="hana")
    h(wf, "H08", "H-PACK", "STEER", "Steering pack", "frances", receiver="frances")
    h(wf, "H09", "STEER", "ACTIONS", "Steering decisions", "frances")
    review_step = "BRIEF-REVIEW" if "BRIEF-REVIEW" in wf.steps else "BRIEFS"
    if review_step == "BRIEF-REVIEW":
        h(wf, "H10", "BRIEFS", "BRIEF-REVIEW", "Draft briefs", "frances", receiver="hana")
    h(wf, "H11", review_step, "H-MODEL", "Briefs", "frances", receiver="hana")
    h(wf, "H12", "COPY", "H-MODEL", "Shipment data", "frances", receiver="hana")
    h(wf, "H13", "T-INTERVIEWS", "H-MODEL", "Interview findings", "frances", receiver="hana")
    h(wf, "H14", "PLANREC", "H-MODEL", "Planning agent recommendations", "frances")
    h(wf, "H15", "WATCHER", "CARRIER", "Rate changes", "frances")
    h(wf, "H16", "H-MODEL", "H-PACK", "Network analysis", "frances", receiver="hana")


def _map_decisions(wf, choices):
    # Week 8, Friday. Receiving time is written on each handoff, so it counts in the receiver's load.
    workmap.assign_receiver(wf, "H09", "hana", "frances", "Hana sends each steering decision to the leads by Tuesday noon",
                            minutes=DECISION_NOTE_MINUTES)
    workmap.assign_receiver(wf, "H15", "teodor", "frances", "Teodor passes rate changes to the carrier lead each week",
                            minutes=RATE_ALERT_MINUTES)
    if choices["planning"] != "nobody":
        person = choices["planning"]
        why = ("Teodor reads another agent's recommendations and summarizes them for Hana"
               if person == "teodor" else "Hana reads them herself")
        workmap.assign_receiver(wf, "H14", person, "frances", why, minutes=PLANNING_READ_MINUTES)
    if choices["reviews"] in ("split", "hana_all"):
        workmap.allocate(wf, "RECON-REVIEW", {"frances": SUMMARY_REVIEW_MINUTES}, "frances",
                         "Frances reviews Plumbline's summary herself; Hana's hours do not fit")
        workmap.assign_receiver(wf, "H06", "frances", "frances", "The summary comes to Frances")
    if "BRIEF-REVIEW" in wf.steps and wf.steps["BRIEF-REVIEW"].allocation and choices["reviews"] == "split":
        teodor_briefs = BRIEFS_PER_WEEK_PLAN // 6
        hana_briefs = BRIEFS_PER_WEEK_PLAN - teodor_briefs
        workmap.allocate(wf, "BRIEF-REVIEW", {"hana": hana_briefs * REVIEW_MINUTES["hana"],
                                              "teodor": teodor_briefs * REVIEW_MINUTES["teodor"]},
                         "frances", "Teodor reviews one brief in six, as part of learning to judge sources")


def _decision_note_sent(wf, choices):
    workmap.handoff_received(wf, "H09", "hana", "Decision note sent to all five leads by Tuesday noon")


def _planning_recommendation(wf, choices):
    receiver = wf.handoffs["H14"].receiver
    if receiver:
        workmap.handoff_received(wf, "H14", receiver, "Recommendation to move volume between two depots, summarized")


def _planning_follow_up(wf, choices):
    """Friday: Maud asks what Kellbrook makes of Wednesday's recommendation."""
    wf.record("issue_raised", "maud", "H14", raised_by="maud",
              description="Maud asks what Kellbrook makes of Wednesday's planning agent recommendation")
    if not wf.handoffs["H14"].receiver:
        workmap.handoff_missed(wf, "H14", "Nobody at Kellbrook had read Wednesday's recommendation", "frances")


# ----- Figures the chapters print ----------------------------------------------------------

def chapter1_figures(wf):
    listed = registry.as_listed(wf)
    kellbrook = [d for d in listed.values() if d["origin"] == "kellbrook"]
    by_kind_listed = {}
    for d in listed.values():
        by_kind_listed[d["kind"]] = by_kind_listed.get(d["kind"], 0) + 1
    unowned_listed = [k for k, d in listed.items() if not d["owner"]]
    current = [a for a in wf.agents.values() if a.agent_id in listed]
    return {
        "listed": len(listed),
        "listed_by_kind": by_kind_listed,
        "by_kind_after_sorting": registry.summary(wf, current)["by_kind"],
        "client_owned": sum(1 for d in listed.values() if d["origin"] != "kellbrook"),
        "kellbrook": len(kellbrook),
        "unowned_listed": sorted(unowned_listed),
        "unowned_listed_by_kind": {k: sum(1 for i in unowned_listed if wf.agents[i].kind == k)
                                   for k in ("workflow", "agent", "assistant")},
        "by_test": registry.summary(wf, [replace(wf.agents[i], kind=test_kind(i)) for i in listed])["by_kind"],
        "reclassified_ids": sorted(e.subject for e in wf.log if e.type == "kind_changed"),
        "listed_by_initiation": registry.summary(wf, current)["by_initiation"],
        "listed_by_oversight": _count(d["oversight"] for d in listed.values()),
        "external_listed": sorted(k for k, d in listed.items() if d["acts_externally"]),
        "built_by_imre": sorted(k for k, d in listed.items() if d["built_by"] == "imre"),
        "reclassified": sum(1 for e in wf.log if e.type == "kind_changed"),
        "owners_named": sorted(i for i in unowned_listed if wf.agents[i].owner and wf.agents[i].status != "retired"),
        "retired": sorted(a.agent_id for a in wf.agents.values() if a.status == "retired"),
        "in_use": len(registry.in_use(wf)),
        "unowned_now": len(registry.unowned(wf)),
        "proposed": sorted(a.agent_id for a in wf.agents.values() if a.status == "proposed"),
        "register_total": len(wf.agents),
    }


def mailbox_minutes(wf, start, end):
    return sum(e.minutes for e in wf.efforts if e.agent_id == INBOX_ID and start <= e.at < end)


def chapter1_consequences(wf):
    """Weeks 3 to 9: what reached the client unseen, what was raised, and who absorbed the work."""
    start, end = at(3, 1), at(10, 1)
    runs = [r for r in wf.runs if start <= r["time"] < end]
    return {
        "unreviewed_to_client": sum(1 for r in runs if r["reached_client"] and not r["reviewed_by"]),
        "reviewed_to_client": sum(1 for r in runs if r["reached_client"] and r["reviewed_by"]),
        "client_issues": [i["description"] for i in wf.issues if start <= i["time"] < end and i["raised_by"] != "edmund"
                          and i["subject"] in (CHART_ID, INBOX_ID)],
        "teodor_mailbox_minutes": mailbox_minutes(wf, start, end),
        "hana_chart_minutes": sum(e.minutes for e in wf.efforts if e.agent_id == CHART_ID and start <= e.at < end),
    }


DECISION_TIME = at(7, 5, 18, 0)


def state_at(wf, t):
    """The workforce exactly as it stood at time t, rebuilt from the event record."""
    return Workforce.replay([e for e in wf.log if e.time <= t])


def chapter2_figures(wf):
    """What Frances read when she decided (Week 7, Friday), plus the benchmark baseline set afterward."""
    then = state_at(wf, DECISION_TIME)
    rows = delegation.assessment(then)
    measured = [r for r in rows if r["weekly_minutes"] is not None]
    chosen = [r for r in rows if r["choice"] in ("agent", "agent with review")]
    wanted = edmund_wants(then)
    return {
        "tasks": len(rows),
        "timings": sum(t.timings for t in then.tasks.values()),
        "brief_baseline": then.tasks["T1"].baseline_minutes,
        "brief_timings": then.tasks["T1"].timings,
        "brief_range": (min(TASKS[0][6]), max(TASKS[0][6])),
        "measured_weekly_minutes": sum(r["weekly_minutes"] for r in measured),
        "edmund_list": len(wanted),
        "edmund_measured_minutes": sum(r["weekly_minutes"] or 0 for r in rows if r["task_id"] in wanted),
        "recommendations": _count(r["recommendation"] for r in rows),
        "choices": _count(r["choice"] for r in rows),
        "agreed": sum(1 for r in rows if r["recommendation"] == r["choice"]),
        "overrides": sorted(r["task_id"] for r in rows if r["recommendation"] != r["choice"]),
        "delegated_weekly_minutes": sum(r["weekly_minutes"] or 0 for r in chosen),
        "delegated_tasks": sorted(r["task_id"] for r in chosen),
        "benchmark_baseline": wf.tasks["T8"].baseline_minutes,
        "benchmark_judgeable": delegation.can_judge(wf.tasks["T8"]),
        "rows": rows,
    }


def _count(values):
    out = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return out


def brief_projection(choice):
    """What each choice for the briefs means for Gleaner's first month, using the Chapter 4 run."""
    from . import kellbrook
    review = kellbrook.first_month_review(kellbrook.run_chapter4())
    failed = review["briefs"] - review["accepted"]
    if choice == "agent with review":
        return {"briefs": review["briefs"], "checking_minutes": review["verification_minutes"] + review["rework_minutes"],
                "unchecked_failures": 0, "analyst_minutes": 0}
    if choice == "agent":
        return {"briefs": review["briefs"], "checking_minutes": 0, "unchecked_failures": failed, "analyst_minutes": 0}
    weeks = 22 / 5   # Gleaner's first thirty days: 22 working days
    briefs = round(TASKS[0][4] * weeks)
    return {"briefs": briefs, "checking_minutes": 0, "unchecked_failures": 0,
            "analyst_minutes": briefs * kellbrook.BASELINE_MINUTES_PER_BRIEF}


def chapter3_figures(wf):
    handoffs_before = [e for e in wf.log if e.type == "handoff_added"]
    return {
        "steps_on_board": sum(1 for e in wf.log if e.type == "step_added" and e.time < at(8, 3)),
        "handoffs": len(handoffs_before),
        "unowned_on_board": sorted(e.subject for e in handoffs_before if not e.data["receiver"]),
        "status_handoffs": sum(1 for e in handoffs_before if e.data["what"].startswith("Weekly status report")),
        "hana": workmap.capacity(wf, "hana"),
        "teodor": workmap.capacity(wf, "teodor"),
        "flags": workmap.flags(wf),
        "missed": [(m["handoff_id"], m["description"]) for m in wf.missed],
    }


def first_draft_capacity():
    """Hana's and Teodor's position on the map as first drawn, before Frances's decisions."""
    wf = build_people()
    wf.clock.set(at(5, 2, 10, 0))
    for task_id, description, consequence, reversible, volume, learning, _ in TASKS:
        delegation.define_task(wf, task_id, description, consequence, reversible, volume, learning, "frances")
    wf.record("task_assigned", "frances", "T8", assignment="measure first", recommendation="measure first",
              agrees=True, decision_id="")
    wf.clock.set(at(8, 2, 9, 0))
    _build_map(wf, dict(CANONICAL_CHOICES))
    return {p: workmap.capacity(wf, p) for p in ("hana", "teodor")}, workmap.flags(wf)
