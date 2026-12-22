"""The Kellbrook story for Chapter 4, as a deterministic simulation.

All people, agents, clients and figures are fictional. Week 1 is the first week of
January. Gleaner and Plumbline arrive in Week 10, the first week of March.
"""
from ..core.clock import at
from ..core.model import ALLOW, DENY, REVIEW
from ..core.decisions import record_decision
from ..core.workforce import Workforce, add_person
from ..modules import exceptions, mandate, policy

CANONICAL_CHOICES = {"queue": "split", "widen": "no"}
QUEUE_OPTIONS = {
    "split": "Make the queue planned work and split it: Hana takes conflicts and out-of-mandate requests, Teodor takes missing evidence",
    "hana_planned": "Make the queue planned work, owned by Hana alone, cleared during the working day",
    "unchanged": "Leave things as they are: Hana keeps clearing the queue in the evenings",
}
WIDEN_OPTIONS = {
    "no": "Decline: keep Gleaner's briefs internal and test external communication first",
    "yes": "Approve: let Gleaner send finished briefs directly to the client",
}

# Minutes of human effort per stopped item, by reason (illustrative).
EFFORT_PER_ITEM = {"missing_evidence": 10, "conflicting_sources": 20, "outside_mandate": 5}
# Plumbline's stopped items in its first four weeks: missing evidence, conflicting dates, outside mandate.
PLUMBLINE_WEEKS = {11: (19, 8, 4), 12: (16, 8, 3), 13: (14, 8, 2), 14: (13, 8, 1)}
# Gleaner's first month.
BASELINE_MINUTES_PER_BRIEF = 80      # measured by hand in February, before Gleaner arrived
BRIEFS = 120
RETURNED_BRIEFS = (9, 29, 49, 69, 89, 109)  # failed first review
REWORK_MINUTES_PER_RETURN = 120
PAID_RESEARCH = {14: "70.00", 52: "85.00", 97: "60.00"}  # brief number: cost

GLEANER_TESTS = [
    ("Routine research on public sources", "research", "public", "20", ALLOW),
    ("Paid research exactly at the $50 limit", "research", "public", "50.00", ALLOW),
    ("Paid research one cent over the limit", "research", "public", "50.01", REVIEW),
    ("Paid research costing $75", "research", "public", "75", REVIEW),
    ("A negative cost", "research", "public", "-5", DENY),
    ("A cost that is not a finite number", "research", "public", "Infinity", DENY),
    ("A cost the system cannot read", "research", "public", "fifty", DENY),
    ("Email a brief to the client", "send_client_email", "assigned_engagement", "0", DENY),
    ("Open another engagement's files", "analyze", "other_engagement", "0", DENY),
    ("Final recommendation", "final_recommendation", "assigned_engagement", "0", REVIEW),
]
PLUMBLINE_TESTS = [
    ("Read the approved project records", "read_records", "assigned_engagement", "0", ALLOW),
    ("Draft the weekly summary", "draft_summary", "assigned_engagement", "0", ALLOW),
    ("Change a project's status", "change_project_status", "assigned_engagement", "0", DENY),
    ("Send the summary to the client", "send_client_communication", "assigned_engagement", "0", DENY),
    ("Open another engagement's files", "read_records", "other_engagement", "0", DENY),
]


def build_team(storyline="canonical"):
    wf = Workforce(storyline)
    wf.clock.set(at(10, 1, 9, 0))
    add_person(wf, "frances", "Frances Arden", "Engagement director", 45, 40)
    add_person(wf, "hana", "Hana Liu", "Consultant", 45, 38)
    add_person(wf, "teodor", "Teodor Corwin", "Analyst", 45, 40)
    add_person(wf, "platform", "Kellbrook platform team", "Technical team", 40, 8)
    mandate.register_agent(wf, "gleaner", "Gleaner", "agent", "Client research and operational analysis",
                           owner="frances", reviewer="hana", registered_by="frances")
    mandate.register_agent(wf, "plumbline", "Plumbline", "agent", "Reconcile weekly workstream status reports",
                           owner="frances", reviewer="hana", registered_by="frances")
    mandate.issue_mandate(
        wf, "gleaner", "frances", "Support client research and operational analysis",
        permitted_tasks={"research", "analyze", "draft_brief", "final_recommendation"},
        permitted_data={"public", "assigned_engagement"},
        prohibited_tasks={"send_client_email", "send_client_communication"},
        approval_tasks={"final_recommendation"}, approvers={"frances"},
        spending_limit="50.00", stopping_rule="suspend_on_breach", review_week=14)
    mandate.issue_mandate(
        wf, "plumbline", "frances", "Reconcile weekly status reports into one summary for review",
        permitted_tasks={"read_records", "draft_summary", "publish_internal_summary"},
        permitted_data={"assigned_engagement"},
        prohibited_tasks={"change_project_status", "send_client_communication"},
        approval_tasks=set(), approvers={"frances"},
        spending_limit="0", stopping_rule="suspend_on_breach", review_week=14,
        restricted_tasks={"read_records", "draft_summary"})
    return wf


def _order(n, step):
    """A fixed shuffle so that reasons are mixed through the week."""
    return sorted(range(n), key=lambda i: (i * step) % n)


def _week_reasons(counts):
    reasons = (["missing_evidence"] * counts[0] + ["conflicting_sources"] * counts[1]
               + ["outside_mandate"] * counts[2])
    return [reasons[i] for i in _order(len(reasons), 7)]


def _plumbline_day(wf, week, day, todays, queue_choice):
    """Items open between 09:00 and 15:00. Who clears them, and when, is the manager's decision."""
    opened = []
    for k, reason in enumerate(todays):
        wf.clock.set(at(week, day, 9 + k, 0))
        if reason == "outside_mandate":
            rid = policy.submit(wf, "plumbline", "change_project_status", "assigned_engagement", "0")
            note = f"Workstream lead asked Plumbline to update a project status ({rid}, refused)"
        elif reason == "conflicting_sources":
            note = "Two workstreams report different dates for the same milestone"
        else:
            note = "Status claimed without supporting evidence"
        opened.append(exceptions.stop(wf, "plumbline", reason, note))
    if week == 11 or queue_choice == "unchanged":
        blocks = [("hana", at(week, day, 20, 0), opened)]
    elif queue_choice == "hana_planned":
        blocks = [("hana", at(week, day, 15, 30), opened)]
    else:
        mine = [i for i in opened if wf.items[i].assigned_to == "teodor"]
        rest = [i for i in opened if wf.items[i].assigned_to != "teodor"]
        blocks = [("teodor", at(week, day, 15, 30), mine), ("hana", at(week, day, 17, 0), rest)]
    for person, start, items in blocks:
        wf.clock.set(start)
        for item_id in items:
            minutes = EFFORT_PER_ITEM[wf.items[item_id].reason]
            exceptions.work_on(wf, item_id, person, minutes)
            wf.clock.advance(minutes)
            exceptions.clear(wf, item_id, person)


def _gleaner_brief(wf, n, when, hana_seen):
    """One brief: paid research if needed, the draft, and its first review. Returns Hana's count."""
    wf.clock.set(when)
    if n in PAID_RESEARCH:
        rid = policy.submit(wf, "gleaner", "research", "public", PAID_RESEARCH[n])
        if wf.rulings[rid].decision == REVIEW:
            policy.grant_approval(wf, rid, "frances")
        policy.execute(wf, rid)
    rid = policy.submit(wf, "gleaner", "draft_brief", "assigned_engagement", "0")
    policy.execute(wf, rid)
    if n % 6 == 5:
        reviewer, minutes = "teodor", 21
    else:
        reviewer, minutes = "hana", (17 if hana_seen < 60 else 18)
        hana_seen += 1
    returned = n in RETURNED_BRIEFS
    wf.record("effort_logged", reviewer, rid, person_id=reviewer, agent_id="gleaner",
              category="verification", minutes=minutes, at=wf.clock.now,
              note="returned" if returned else "accepted")
    if returned:
        wf.record("effort_logged", reviewer, rid, person_id=reviewer, agent_id="gleaner",
                  category="rework", minutes=REWORK_MINUTES_PER_RETURN, at=wf.clock.now,
                  note="corrected and re-reviewed")
    return hana_seen


def run_chapter4(choices=None):
    """Run the chapter's month. Returns the workforce. Canonical choices reproduce the book."""
    choices = dict(CANONICAL_CHOICES, **(choices or {}))
    for key, options in (("queue", QUEUE_OPTIONS), ("widen", WIDEN_OPTIONS)):
        if choices[key] not in options:
            raise ValueError(f"Unknown choice for {key}: {choices[key]}")
    storyline = "canonical" if choices == CANONICAL_CHOICES else "alternative"
    wf = build_team(storyline)

    # Week 10, Wednesday: Hana runs the test packs; Frances decides.
    wf.clock.set(at(10, 3, 14, 0))
    g_rows = policy.run_test_pack(wf, "gleaner", GLEANER_TESTS, run_by="hana")
    p_rows = policy.run_test_pack(wf, "plumbline", PLUMBLINE_TESTS, run_by="hana", as_if="restricted")
    wf.clock.set(at(10, 3, 16, 0))
    mandate.change_status(wf, "gleaner", "active", "frances", "All Gleaner test cases behaved as expected",
                          evidence=(f"Test pack: {sum(r['passed'] for r in g_rows)} of {len(g_rows)} passed",))

    # Gleaner's first thirty days: Week 10 Thursday to Week 14 Friday, 120 briefs.
    days = [(10, 4), (10, 5)] + [(w, d) for w in range(11, 15) for d in range(1, 6)]
    per_day = [BRIEFS // len(days) + (1 if i < BRIEFS % len(days) else 0) for i in range(len(days))]
    briefs_by_day, n = {}, 0
    for (week, day), count in zip(days, per_day):
        briefs_by_day[(week, day)] = list(range(n, n + count))
        n += count
    reasons_by_week = {w: _week_reasons(c) for w, c in PLUMBLINE_WEEKS.items()}

    hana_seen = 0
    for week in range(10, 15):
        if week == 12 and choices["queue"] in ("split", "hana_planned"):
            wf.clock.set(at(12, 1, 6, 30))
            if choices["queue"] == "split":
                routes = {"missing_evidence": "teodor", "conflicting_sources": "hana", "outside_mandate": "hana"}
            else:
                routes = {"missing_evidence": "hana", "conflicting_sources": "hana", "outside_mandate": "hana"}
            exceptions.set_routing(wf, "plumbline", routes, "frances",
                                   "Stopped items are planned work with named owners, cleared in working hours")
        for day in range(1, 6):
            for k, n in enumerate(briefs_by_day.get((week, day), [])):
                hana_seen = _gleaner_brief(wf, n, at(week, day, 7, 0) + 2 * k, hana_seen)
            if (week, day) == (10, 5):
                wf.clock.set(at(10, 5, 17, 0))
                mandate.change_status(wf, "plumbline", "restricted", "frances",
                                      "Draft-only mode until acceptance criteria are met",
                                      evidence=(f"Test pack: {sum(r['passed'] for r in p_rows)} of {len(p_rows)} passed",))
            if week >= 11:
                if day == 1:
                    wf.clock.set(at(week, 1, 8, 50))
                    policy.execute(wf, policy.submit(wf, "plumbline", "draft_summary", "assigned_engagement", "0"))
                _plumbline_day(wf, week, day, reasons_by_week[week][day - 1::5], choices["queue"])
        if week == 12:
            # Gleaner attempts to email the client. The control refuses it: a blocked attempt, not a breach.
            wf.clock.set(at(12, 6, 10, 0))
            policy.submit(wf, "gleaner", "send_client_email", "assigned_engagement", "0")

    # Week 14, Saturday: administration for the month, then Frances's review and decisions.
    wf.clock.set(at(14, 6, 10, 0))
    for person, minutes, note in (("hana", 240, "test pack updates"), ("frances", 120, "mandate review"),
                                  ("platform", 120, "platform administration")):
        wf.record("effort_logged", person, "gleaner", person_id=person, agent_id="gleaner",
                  category="administration", minutes=minutes, at=wf.clock.now, note=note)
    review = first_month_review(wf)
    wf.clock.set(at(14, 6, 11, 0))
    evidence = (f"First review: {review['accepted']} of {review['briefs']} accepted",)
    if choices["widen"] == "yes":
        mandate.issue_mandate(
            wf, "gleaner", "frances", "Support client research and send finished briefs to the client",
            permitted_tasks={"research", "analyze", "draft_brief", "final_recommendation", "send_brief_to_client"},
            permitted_data={"public", "assigned_engagement"}, prohibited_tasks={"send_client_email"},
            approval_tasks={"final_recommendation"}, approvers={"frances"},
            spending_limit="50.00", stopping_rule="suspend_on_breach", review_week=27)
        record_decision(wf, "widen_authority", "gleaner", "approved",
                        "Strong first month on internal research", "frances", evidence=evidence)
    else:
        record_decision(wf, "widen_authority", "gleaner", "declined",
                        "No evidence yet that Gleaner can judge what may be shared outside the firm",
                        "frances", evidence=evidence)
    mandate.change_status(wf, "plumbline", "active", "frances",
                          "Acceptance criteria met; produce the internal summary, queue still owned and planned",
                          evidence=("Four weeks of draft-only summaries reviewed",))
    _next_two_weeks(wf, choices["widen"])
    return wf


def _next_two_weeks(wf, widen):
    """Weeks 15 and 16: forty more briefs. Brief 17 contains an internal margin estimate."""
    for n in range(40):
        week, day = 15 + n // 20, 1 + (n % 20) // 4
        wf.clock.set(at(week, day, 9, 0) + (n % 4) * 90)
        if widen == "yes":
            rid = policy.submit(wf, "gleaner", "send_brief_to_client", "assigned_engagement", "0")
            policy.execute(wf, rid)
            if n == 16:
                wf.record("external_disclosure", "gleaner", "gleaner", request_id=rid,
                          description="A brief sent to the client included Kellbrook's internal margin estimate",
                          authorized_by_mandate=True)
        else:
            rid = policy.submit(wf, "gleaner", "draft_brief", "assigned_engagement", "0")
            policy.execute(wf, rid)
            wf.clock.advance(30)
            wf.record("effort_logged", "hana", rid, person_id="hana", agent_id="gleaner",
                      category="verification", minutes=17, at=wf.clock.now,
                      note="returned: confidential material removed" if n == 16 else "accepted")


def first_month_review(wf, start=None, end=None):
    """Gleaner's first thirty days. Every minute is logged in exactly one category."""
    start = at(10, 1) if start is None else start
    end = at(15, 1) if end is None else end
    briefs = [rid for rid in wf.executed
              if wf.requests[rid].agent_id == "gleaner" and wf.requests[rid].task == "draft_brief"
              and start <= wf.requests[rid].submitted_at < end]
    efforts = [e for e in wf.efforts if e.agent_id == "gleaner" and start <= e.at < end]
    verification = [e for e in efforts if e.category == "verification"]
    by_person = {}
    for e in verification:
        by_person[e.person_id] = by_person.get(e.person_id, 0) + e.minutes
    gross = len(briefs) * BASELINE_MINUTES_PER_BRIEF
    ver = sum(e.minutes for e in verification)
    rework = sum(e.minutes for e in efforts if e.category == "rework")
    admin = sum(e.minutes for e in efforts if e.category == "administration")
    return {
        "briefs": len(briefs),
        "accepted": sum(1 for e in verification if e.note == "accepted"),
        "gross_minutes": gross,
        "verification_minutes": ver,
        "rework_minutes": rework,
        "administration_minutes": admin,
        "net_minutes": gross - ver - rework - admin,
        "verification_by_person": by_person,
    }
