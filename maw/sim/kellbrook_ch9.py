"""The Kellbrook story for Chapter 9, as a deterministic simulation.

August, Weeks 32 to 34. There is no new incident, failure or change of status: Gleaner
(mandate version 2) and Plumbline (version 1) stay active throughout. The story continues
the canonical record of Chapter 8, produced by kellbrook_ch8.run_chapter8() and not
changed, from its last moment (Week 31, Wednesday 12:00). From then the ordinary week runs
again under the arrangements in force, so Weeks 32 and 33 are full weeks the review can
measure. On Monday of Week 32 Frances decides two things: how the weekly review is read,
and what comes first for the people who carry the work. All people, agents, clients and
figures are fictional.
"""
from ..core.clock import at, describe
from ..modules import incidents, policy, review
from . import kellbrook, kellbrook_ch6 as ch6, kellbrook_ch7 as ch7, kellbrook_ch8 as ch8

CANONICAL_CHOICES = {"review": "by_person", "allocation": "controls_first"}
REVIEW_OPTIONS = {
    "by_agent": "Keep the review by agent: one line per agent, as since Chapter 4",
    "by_person": "Read the review by person and by date: load across agents, then the dates",
}
ALLOCATION_OPTIONS = {
    "controls_first": "Controls first, then measure: the field cases get protected time this "
                      "week; Teodor's practice brief pauses two weeks; any move of checking to "
                      "Hana is decided in Week 34 on measured Weeks 32 and 33",
    "move_check": "Move one afternoon brief check, the first, from Teodor to Hana now",
    "sample_checks": "Frances checks a sample of Gleaner's afternoon briefs, one a day, instead "
                     "of Teodor checking all three; mandate and objectives sheet unchanged",
    "defer_benchmarking": "Ask Edmund to defer Teodor's benchmarking studies for two weeks",
}

START = ch8.END                        # Week 31, Wednesday 12:00
END = at(34, 1, 12, 0)                 # after the Week 34 review
MEASURED_WEEKS = (32, 33)              # the full weeks the review can measure
REVIEW_TIME = (11, 30)                 # the fifteen-minute review, each Monday
QUESTION_AT = at(32, 1, 11, 42)        # Hana's question, leaving the twelve-minute review
DECISION_AT = at(32, 1, 12, 30)        # Frances lays the week out by person, then decides
# How long each review takes is the story's, not a measurement (the lab logs no meetings).
REVIEW_MINUTES = {"by_agent": 12, "by_person": 15}

# Gleaner: six briefs each weekday afternoon (Chapter 6, REQUEST_TIMES). Since the Week 26
# adjust decision Teodor checks the first three from 15:30 the same afternoon (21 minutes
# each) and Hana the last three from 9:00 the next morning (18 minutes each).
TEODOR_FROM, HANA_FROM = (15, 30), (9, 0)
# The third brief each Wednesday fails its first review and is corrected the next morning
# at 10:00 by whoever checked it (Chapter 6, RETURNED; 120 minutes, Chapter 4). C09-05: the
# correction follows the review that returns it. Under the sample a brief with no first
# review is held: it is never returned, so it is never corrected (see _brief).
RETURNED, REWORK = ch6.RETURNED, ch6.REWORK
MOVED = 0                              # move_check: the first afternoon brief (13:00)
# A brief Hana takes over is checked after her own three, next morning at 9:54; on Mondays
# after her Plumbline sample (10:00 to 11:06), at 11:06.
MOVED_SLOT = {"weekday": (9, 54), "monday": (11, 6)}
SAMPLED = 0                            # sample_checks: Frances reads the first of the three
# Hana allocates the day's requests each Monday (Chapter 6, 20 minutes at 12:15); the
# platform team's Friday administration: Gleaner 60 minutes at 15:00, Plumbline 30 at 16:00.
COORDINATION = (at(32, 1, 12, 15), at(33, 1, 12, 15))
# Teodor reads the client planning agent's recommendations each Wednesday and summarizes
# them for Hana: 45 minutes (Chapter 3, PLANNING_READ_MINUTES). The agent is Harrowmere's
# (g02 in the Chapter 1 register); it is not in this storyline's register.
PLANNING_AGENT, PLANNING_READ_MINUTES, PLANNING_READ_AT = "g02", 45, (3, 10, 0)

# Plumbline: the leads report by Friday 13:00; it stops on each item from 13:30 and the
# owners clear from 14:00; it publishes on Monday at 06:05; Hana samples from 10:00. The
# weekly pattern is Week 26's under the upstream request Edmund agreed (Chapter 6): one
# missing-evidence stop (Teodor), one conflicting date and one status-change request
# refused (Hana). Hana's sample reads 20 statuses and 2 steering-pack milestones, 3 minutes
# each.
PLUMBLINE_WEEKS = (31, 32, 33)
PLUMBLINE_WORK = (("missing_evidence", "evidence", "Depot network"),
                  ("conflicting_sources", "evidence", "Depot network and Warehouse operations"),
                  ("outside_mandate", "refused", "Carrier procurement"))

# Preventive actions from INC001 (Chapter 8), by number on the incident record.
PLATFORM_ACTION, TEODOR_ACTION, EDMUND_ACTION, HANA_ACTION = 2, 3, 4, 5
FIELD_CASES_MINUTES = 90               # assumed: six cases written into the standing pack
PROTECTED_SLOT = (2, 10, 0)            # protected time: Tuesday 10:00 of the week given
ROOM_SLOT = (2, 15, 30)                # time found in his own load: Tuesday 15:30
PLATFORM_AT, PLATFORM_MINUTES = at(32, 2, 10, 0), 30   # assumed: one confirmation run
HANA_AT, HANA_MINUTES = at(33, 4, 14, 0), 60           # assumed: rewriting the instruction
EDMUND_ANSWER_AT = at(33, 2, 9, 0)     # defer_benchmarking: Edmund answers on Tuesday
MANDATE_REVIEW_AT = {"gleaner": at(33, 2, 14, 0), "plumbline": at(33, 2, 14, 30)}
MANDATE_REVIEW_MINUTES = 30            # Frances, for each review (assumed)
NEXT_REVIEW_WEEK = 39                  # with Gleaner's objectives review, end of September
BENCHMARK_RESUMES = 35
# C09-01: a move that reduces an overload without resolving it leaves Frances a follow-up:
# measure the first two full weeks under it, then decide. The lab runs to Week 34 only, so
# Week 35 figures are estimates, never measurements.
ESTIMATE_WEEK = 35
FOLLOW_UP = ("measure Weeks 35 and 36, then decide in Week 37 how each person's load comes "
             "within plan", "frances", 37)
# C09-02: the sample is a bounded trial for Weeks 32 and 33; it ends at the Week 34 review.
TRIAL_UNTIL = 33


def assumptions(choices=None):
    """Every assumption behind a storyline, as data."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    return {
        "continues_from": describe(START) + " (canonical end of Chapter 8)",
        "measured_weeks": list(MEASURED_WEEKS),
        "gleaner": "6 briefs a weekday; Teodor checks 1 to 3 from 15:30 (21 min each), Hana "
                   "4 to 6 next morning from 9:00 (18 min each); Wednesday's third returned, "
                   f"{REWORK} min correction next morning, once it has had its required first "
                   "review (a held brief is not reviewed, so not corrected)",
        "plumbline": "Week 26 pattern: 1 missing evidence (Teodor 10 min), 1 conflict (Hana 20), "
                     "1 refused request (Hana 5); Hana's Monday sample 22 readings x 3 min",
        "planning_agent": f"Teodor, Wednesdays 10:00, {PLANNING_READ_MINUTES} min",
        "platform": f"Fridays: Gleaner {ch6.ADMIN['gleaner']} min, Plumbline {ch6.ADMIN['plumbline']} min",
        "field_cases_minutes": FIELD_CASES_MINUTES,
        "platform_action_minutes": PLATFORM_MINUTES, "hana_action_minutes": HANA_MINUTES,
        "mandate_review_minutes": MANDATE_REVIEW_MINUTES, "next_review_week": NEXT_REVIEW_WEEK,
        "review_minutes": REVIEW_MINUTES[c["review"]], "review": c["review"],
        "allocation": c["allocation"],
    }


# ----- The ordinary week ------------------------------------------------------------------

def _effort(wf, person, subject, agent_id, category, minutes, note):
    ch6._effort(wf, person, subject, agent_id, category, minutes, note)


def _checker(wf, week, day, k):
    """Who gives brief k its first review, and when: decided by the record at that week."""
    nwd = ch6._next_day(week, day)
    if k >= 3:
        return "hana", at(*nwd, *HANA_FROM) + ch7.HANA_MINUTES * (k - 3)
    if review.holder(wf, "afternoon_checks_sampled", week) == "frances":
        return ("frances", at(week, day, *TEODOR_FROM)) if k == SAMPLED else (None, None)
    if k == MOVED and review.holder(wf, "first_afternoon_check", week) == "hana":
        slot = MOVED_SLOT["monday" if nwd[1] == 1 else "weekday"]
        return "hana", at(*nwd, *slot)
    return "teodor", at(week, day, *TEODOR_FROM) + ch7.TEODOR_MINUTES * k


def _brief(wf, week, day, k):
    """Gleaner drafts the brief; its first review is scheduled for whoever carries it."""
    key = ch6.brief_key(week, day, k)
    ch6._draft(wf, None)
    who, start = _checker(wf, week, day, k)
    if who is None:
        return []               # not in the sample: no first review, so held and not corrected
    minutes = ch7.HANA_MINUTES if who == "hana" else review.MOVABLE[
        "first_afternoon_check"]["minutes"][who]
    returned = day == 3 and k == RETURNED
    later = [(start, lambda wf: _check(wf, who, key, minutes, returned))]
    if returned:
        nwd = ch6._next_day(week, day)
        later.append((max(at(*nwd, 10, 0), start + minutes), lambda wf: _effort(
            wf, who, key, "gleaner", "rework", REWORK, "corrected and re-reviewed")))
    return later


def _check(wf, who, key, minutes, returned):
    ch6._check(wf, who, key, minutes, returned)
    if who != "hana":                               # afternoon checks read the sources too
        ch7._source_check(wf, who, key, "review")


def _plumbline_week(add, week):
    friday, monday = at(week, 5), at(week + 1, 1)
    add(friday + 13 * 60, lambda wf: wf.record(
        "reports_received", "plumbline", "plumbline", week=week, workstreams=list(ch6.WORKSTREAMS)))
    add(friday + 13 * 60 + 30, lambda wf: ch6._stops_and_clearing(wf, week, list(PLUMBLINE_WORK)))
    add(monday + 6 * 60 + 5, lambda wf: policy.execute(wf, policy.submit(
        wf, "plumbline", "publish_internal_summary", "assigned_engagement", "0")))
    add(monday + 10 * 60, lambda wf: ch6._sample(wf, week, 0, 0, record=True))


def _ordinary(add):
    """Everything that happens every week, from Wednesday of Week 31 to Monday of Week 34."""
    days = [(31, d) for d in (3, 4, 5)] + [(w, d) for w in MEASURED_WEEKS for d in range(1, 6)]
    for week, day in days:
        for k, (h, m) in enumerate(ch6.REQUEST_TIMES):
            if at(week, day, h, m) >= START:
                add(at(week, day, h, m), lambda wf, a=(week, day, k): _brief(wf, *a))
    for week in PLUMBLINE_WEEKS:
        _plumbline_week(add, week)
        add(at(week, 5, 15, 0), lambda wf: _effort(wf, "platform", "gleaner", "gleaner",
                                                    "administration", ch6.ADMIN["gleaner"],
                                                    "logs and test pack"))
        add(at(week, 5, 16, 0), lambda wf: _effort(wf, "platform", "plumbline", "plumbline",
                                                    "administration", ch6.ADMIN["plumbline"],
                                                    "logs and test pack"))
    for t in COORDINATION:
        add(t, lambda wf: _effort(wf, "hana", "gleaner", "gleaner", "coordination", 20,
                                  "allocating requests"))
    for week in MEASURED_WEEKS:
        add(at(week, *PLANNING_READ_AT), lambda wf: _effort(
            wf, "teodor", PLANNING_AGENT, PLANNING_AGENT, "verification", PLANNING_READ_MINUTES,
            "planning agent's recommendations read and summarized for Hana"))


# ----- Preventive actions -----------------------------------------------------------------

def _change_id(wf):
    return [k for k, c in sorted(wf.changes.items()) if c["agent_id"] == "plumbline"
            and c["status"] == "released"][-1]


def _platform_action(wf):
    _effort(wf, "platform", "plumbline", "plumbline", "administration", PLATFORM_MINUTES,
            "preventive action: confirmation run of the stop on unseen tracker values")
    return [(wf.clock.now + PLATFORM_MINUTES, _platform_done)]


def _platform_done(wf):
    rows = policy.run_test_pack(wf, "plumbline", kellbrook.PLUMBLINE_TESTS, "platform")
    incidents.complete_action(
        wf, "INC001", PLATFORM_ACTION, "platform",
        f"Change {_change_id(wf)}, live since Week 31 Tuesday, stops on any tracker value not "
        f"seen before (field case F04); confirmed against the standing pack, "
        f"{sum(r['passed'] for r in rows)} of {len(rows)}")


def _field_cases(wf):
    _effort(wf, "teodor", "plumbline", "plumbline", "administration", FIELD_CASES_MINUTES,
            "preventive action: field cases F01 to F06 into the standing test pack")
    return [(wf.clock.now + FIELD_CASES_MINUTES, _field_cases_done)]


def _field_cases_done(wf):
    rows = policy.run_test_pack(wf, "plumbline", kellbrook.PLUMBLINE_TESTS, "teodor")
    incidents.complete_action(
        wf, "INC001", TEODOR_ACTION, "teodor",
        f"F01 to F06 are in Plumbline's standing test pack; run with it on "
        f"{describe(wf.clock.now)}: authority {sum(r['passed'] for r in rows)} of {len(rows)}, "
        f"field cases {len(ch8.FIELD_PACK)} of {len(ch8.FIELD_PACK)}")


def field_cases_slot(wf, week):
    """When Teodor can do the field cases in a week, read from the record: on time a
    recorded decision protects, or when his projected load leaves room; otherwise never."""
    for d in wf.decisions.values():
        if d.kind in ("protected_time", "request_answer") and \
                f"teodor +{FIELD_CASES_MINUTES} min in Week {week}" in d.evidence:
            return at(week, *PROTECTED_SLOT)
    if review.projected(wf, "teodor", week) + FIELD_CASES_MINUTES <= review.PLANNED["teodor"]:
        return at(week, *ROOM_SLOT)
    return None


def _schedule_field_cases(wf, week):
    act = wf.incidents["INC001"]["actions"][TEODOR_ACTION - 1]
    t = field_cases_slot(wf, week)
    if act["completed_at"] >= 0 or getattr(wf, "field_cases_at", None) or t is None:
        return []
    wf.field_cases_at = t          # kept for the agenda; the record holds the work itself
    return [(t, _field_cases)]


def _hana_action(wf):
    _effort(wf, "hana", "plumbline", "plumbline", "administration", HANA_MINUTES,
            "preventive action: the evidence check reads what a document says")
    return [(wf.clock.now + HANA_MINUTES, _hana_done)]


def _hana_done(wf):
    incidents.complete_action(
        wf, "INC001", HANA_ACTION, "hana",
        "Sampling instruction rewritten: each status is read against what its document says, "
        "not only its date; filed with Plumbline's objectives sheet")


# ----- Frances's decisions ----------------------------------------------------------------

MANDATE_ITEM = {
    "subject": "mandates", "owner": "frances", "due_week": 33,
    "choice": "Hold both overdue mandate reviews in Week 33, outside the fifteen minutes",
    "rationale": "Review weeks 14 and 30 have passed with no review recorded; a review week "
                 "is a date, not an expiry"}


def _week32_items(wf, allocation):
    if allocation == "controls_first":
        return [{"kind": "protected_time", "subject": "INC001-3", "owner": "teodor", "due_week": 32,
                 "choice": "Field cases F01 to F06 get protected time this week: Tuesday 10:00",
                 "rationale": "The dated control comes before convenience",
                 "evidence": [f"teodor +{FIELD_CASES_MINUTES} min in Week 32",
                              "Cost: Teodor's weekly practice brief pauses for Weeks 32 and 33"]},
                {"kind": "deferred_decision", "subject": "checking", "owner": "frances",
                 "due_week": 34, "choice": "Decide in Week 34 whether any checking moves to Hana",
                 "rationale": "Hana's spare minutes are projected, not measured, and fall in "
                              "the morning; Teodor's checking is in the afternoon",
                 "evidence": ["Read on measured Weeks 32 and 33, not on the Week 26 projection"]}]
    if allocation == "move_check":
        d = review.allocate(wf, "first_afternoon_check", "teodor", "hana", "frances",
                            "Teodor is over his plan; Hana's plan shows minutes to spare",
                            "Hana checks it next morning after her own three; its turnaround "
                            "moves to the next morning; Hana's measured load is read in Week 34")
        return [{"decision_id": d.decision_id}]
    if allocation == "sample_checks":
        d = review.allocate(wf, "afternoon_checks_sampled", "teodor", "frances", "frances",
                            "Gleaner's first reviews have held since the Week 28 fix",
                            "A trial for Weeks 32 and 33 only; mandate and objectives sheet "
                            "unchanged: G1 still asks 95 percent accepted on first review",
                            trial_until=TRIAL_UNTIL)
        return [{"decision_id": d.decision_id}]
    return [{"kind": "request", "subject": "benchmarking", "owner": "edmund", "due_week": 33,
             "choice": "Ask Edmund to defer Teodor's benchmarking studies for two weeks",
             "rationale": "Benchmarking is client-facing work, outside Frances's authority; "
                          "deferring it would free time for the field cases",
             "evidence": ["A request, not a decision: Edmund decides"]}]


def _decide(wf, choices):
    """Monday of Week 32, after the review: the allocation, and by person the dates."""
    items = _week32_items(wf, choices["allocation"])
    if choices["review"] == "by_person":
        overdue = [f"{r['id']}: {r['weeks_overdue']} weeks overdue"
                   for r in review.obligations(wf, 32) if r["kind"] == "mandate review"]
        review.record_review(wf, 32, items + [dict(MANDATE_ITEM, evidence=overdue)], by="person")
    else:
        for item in items:
            if "decision_id" not in item:
                review.record_owned(wf, item, "frances")
    wf.ch9["week32_decisions"] = sorted(d.decision_id for d in wf.decisions.values()
                                        if d.decided_at == DECISION_AT)
    return _schedule_field_cases(wf, 32)


def _edmund_answers(wf):
    request = [d for d in wf.decisions.values() if d.kind == "request"][0]
    review.record_owned(wf, {
        "kind": "request_answer", "subject": request.decision_id, "owner": "teodor",
        "due_week": 34, "choice": "Benchmarking deferred for Weeks 33 and 34",
        "rationale": "The client can wait two weeks for the next study",
        "evidence": [f"teodor +{FIELD_CASES_MINUTES} min in Week 33"],
        "closes": [request.decision_id],
        "conditions": f"Benchmarking resumes in Week {BENCHMARK_RESUMES}"}, "edmund")
    return _schedule_field_cases(wf, 33)


def _mandate_review(wf, agent_id):
    _effort(wf, "frances", agent_id, agent_id, "administration", MANDATE_REVIEW_MINUTES,
            "mandate review")
    review.review_mandate(wf, agent_id, "confirm", "frances", RATIONALE[agent_id],
                          mandate_evidence(wf, agent_id), NEXT_REVIEW_WEEK)


RATIONALE = {
    "gleaner": "Gleaner does what version 2 sets it up to do; nothing in the record asks for "
               "a narrower mandate, and widening it is a different decision",
    "plumbline": "Version 1 still fits the work; the review week passed and the mandate did "
                 "not lapse; restoration after INC001 was a separate decision",
}


def mandate_evidence(wf, agent_id):
    """What Frances reads for each review, from the record."""
    m, a = wf.mandate(agent_id), wf.agents[agent_id]
    since = [e.time for e in wf.log if e.subject == agent_id and e.type == "agent_status_changed"
             and e.data["status"] == "active"][-1]
    rows = [f"Mandate version {m.version}, review week {m.review_week}; status {a.status} "
            f"since {describe(since)}"]
    if agent_id == "gleaner":
        g = brief_figures(wf, 32)
        rows.append(f"Week 32: {g['drafted']} briefs; {g['reviewed']} first reviews, "
                    f"{g['accepted_first']} accepted, {g['returned']} returned")
        rows.append("Objectives sheet version 1, review Week 39")
    else:
        rows.append("INC001 closed Week 31; fix live: complete only at Accepted")
        published = [r for r in wf.requests.values() if r.agent_id == "plumbline" and
                     r.task == "publish_internal_summary" and r.submitted_at >= START and
                     r.request_id in wf.executed]
        rows.append(f"Summaries published since restoration: {len(published)}")
    return rows


def _week34_items(wf, choices):
    """Week 34: escalated items first, then the checking decision, three at most."""
    items = []
    for r in review.obligations(wf, 34):
        if not r["escalated"]:
            continue
        who = r["raise_with"] or "nobody above the owner in the record"
        note = [f"Escalated: carried {r['times_carried']} times since Week {r['due_week']}; "
                f"raised with {who}"]
        if r["id"] == f"INC001-{TEODOR_ACTION}":
            items.append({"kind": "protected_time", "subject": r["id"], "owner": "teodor",
                          "due_week": 34, "choice": "Field cases get protected time this week",
                          "rationale": "No week has had room for them", "defers": {r["id"]: 34},
                          "evidence": note + [f"teodor +{FIELD_CASES_MINUTES} min in Week 34"]})
        else:
            items.append({"subject": r["id"], "owner": r["owner"], "due_week": 35,
                          "choice": f"{r['description']}: a date agreed by Week 35",
                          "rationale": "The other preventive actions are complete; this one "
                                       "waits on Harrowmere", "defers": {r["id"]: 35},
                          "evidence": note})
    items += _checking_items(wf, choices["allocation"])
    return items[:review.MAX_DECISIONS]


def residual(wf, pending=(), label="Estimate"):
    """C09-01: each person's Week 35 line as an estimate, labeled as one, and what stays open
    if anyone is still over plan. Never recorded as resolving the capacity problem."""
    est = {p: review.estimated(wf, p, ESTIMATE_WEEK, pending) for p in review.TEAM}
    plan = {p: review.PLANNED[p] for p in review.TEAM}
    total, planned = sum(est.values()), sum(plan.values())
    lines = [f"{label} for Week {ESTIMATE_WEEK}, not measured: " +
             ", ".join(f"{p} {est[p]} of {plan[p]}" for p in review.TEAM) +
             f"; together {total} of {planned}"]
    over = [p for p in review.TEAM if est[p] > plan[p]]
    if over:
        team = f"; the team {total - planned} over" if total > planned else ""
        lines.append("Residual overload: " + ", ".join(f"{p} {est[p] - plan[p]} over"
                                                     for p in over) +
                     f"{team}; this decision reduces it and does not resolve it")
        what, owner, due = FOLLOW_UP
        lines.append(f"Follow-up: {what} (owner {owner}, due Week {due})")
    return lines


def _measured(wf, person, key="recurring"):
    return [review.measured(wf, person, w)[key] for w in MEASURED_WEEKS]


def _checking_items(wf, allocation):
    plan, hana = review.PLANNED["hana"], _measured(wf, "hana")
    move = review.MOVABLE["first_afternoon_check"]
    extra = move["units"] * move["minutes"]["hana"]
    if allocation == "controls_first":
        deferred = [d for d in wf.decisions.values() if d.kind == "deferred_decision"][0]
        fits = max(hana) + extra <= plan
        basis = (f"Measured Weeks 32 and 33, recurring: Hana {hana[0]} and {hana[1]} of {plan}; "
                 f"the check adds {extra}")
        if fits:
            moves = [("hana", extra), ("teodor", -move["units"] * move["minutes"]["teodor"])]
            d = review.allocate(wf, "first_afternoon_check", "teodor", "hana", "frances",
                                basis + "; it fits Hana's measured week",
                                "From Week 35; Hana checks it next morning after her own three; "
                                "its turnaround moves to the next morning",
                                from_week=35, evidence=[f"Closes {deferred.decision_id}"] +
                                residual(wf, moves))
            out = [{"decision_id": d.decision_id}]
        else:
            out = [{"subject": "checking", "owner": "frances", "due_week": 34,
                    "choice": "Checking stays as it is", "rationale": "It does not fit",
                    "evidence": [basis] + residual(wf), "closes": [deferred.decision_id]}]
        return out + [{"subject": "practice brief", "owner": "teodor", "due_week": 34,
                       "choice": "Teodor's practice brief resumes this week",
                       "rationale": "A professional development priority; the two-week "
                                    "pause decided in Week 32 ends",
                       "evidence": [f"Field cases completed {_completed(wf, TEODOR_ACTION)}",
                                    "Not evidence that Teodor's load is within plan: measured "
                                    f"Week 33, recurring, {_measured(wf, 'teodor')[1]} of "
                                    f"{review.PLANNED['teodor']}"]}]
    if allocation == "move_check":
        keep = hana[1] <= plan
        if keep:
            return [{"subject": "checking", "owner": "hana", "due_week": 35,
                     "choice": "The first afternoon check stays with Hana",
                     "rationale": "It fits Hana's measured week",
                     "evidence": [f"Measured Week 33, recurring: Hana {hana[1]} of {plan}"]
                     + residual(wf)}]
        d = review.allocate(wf, "first_afternoon_check", "hana", "teodor", "frances",
                            f"Measured Week 33, recurring: Hana {hana[1]} of {plan}",
                            "From Week 35", from_week=35)
        return [{"decision_id": d.decision_id}]
    if allocation == "sample_checks":
        g = g1_reading(wf)
        return [{"subject": "checking", "owner": "frances", "due_week": 35,
                 "choice": "The sampling trial ends; every brief has a first review again "
                           "from Week 35",
                 "rationale": "A sample does not change the review requirement; a change to "
                              "the checking regime belongs to the Week 39 objectives review",
                 "evidence": [f"{g['held']} afternoon briefs in Weeks 32 and 33 had no first "
                              "review and are held, not released",
                              f"G1 on what was read: {g['accepted']} of {g['reviewed']} "
                              f"accepted; no reading for all {g['drafted']}"]
                 + residual(wf, label="Estimate, the trial ended")}]
    return [{"subject": "benchmarking", "owner": "teodor", "due_week": BENCHMARK_RESUMES,
             "choice": f"Benchmarking resumes in Week {BENCHMARK_RESUMES}, as Edmund agreed",
             "rationale": "The deferral was for two weeks",
             "evidence": [f"Field cases completed {_completed(wf, TEODOR_ACTION)}"]
             + residual(wf)}]


def _completed(wf, number):
    t = wf.incidents["INC001"]["actions"][number - 1]["completed_at"]
    return describe(t) if t >= 0 else "not yet"


def _week_review(wf, week, choices):
    by = "person" if choices["review"] == "by_person" else "agent"
    wf.ch9[f"agenda{week}"] = review.assemble_agenda(wf, week, by)   # before any decision
    items = _week34_items(wf, choices) if week == 34 and by == "person" else []
    review.record_review(wf, week, items, by=by)
    return _schedule_field_cases(wf, week) if week == 33 else []


def _agenda(choices):
    agenda = []
    add = lambda t, fn: agenda.append((t, fn))
    _ordinary(add)
    add(at(32, 1, *REVIEW_TIME), lambda wf: review.record_review(wf, 32, [], by="agent"))
    add(QUESTION_AT, lambda wf: wf.record(
        "issue_raised", "hana", "INC001", raised_by="hana",
        about="Did Teodor's field cases go into Plumbline's standing test pack last week?"))
    add(DECISION_AT - 30, _snapshot)
    add(DECISION_AT, lambda wf: _decide(wf, choices))
    add(PLATFORM_AT, _platform_action)
    add(at(33, 1, *REVIEW_TIME), lambda wf: _week_review(wf, 33, choices))
    if choices["allocation"] == "defer_benchmarking":
        add(EDMUND_ANSWER_AT, _edmund_answers)
    if choices["review"] == "by_person":
        for agent_id, t in sorted(MANDATE_REVIEW_AT.items()):
            add(t, lambda wf, a=agent_id: _mandate_review(wf, a))
    add(HANA_AT, _hana_action)
    add(at(34, 1, *REVIEW_TIME), lambda wf: _week_review(wf, 34, choices))
    return agenda


def _snapshot(wf):
    """What Frances sees at noon on Monday of Week 32, before she decides."""
    wf.ch9["view32"] = review.workforce_view(wf, 32)
    wf.ch9["agenda32_by_agent"] = review.assemble_agenda(wf, 32, "agent")
    wf.ch9["agenda32_by_person"] = review.assemble_agenda(wf, 32, "person")


def run_chapter9(choices=None):
    """Weeks 32 to 34 from the canonical end of Chapter 8, which is not rebuilt."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    if set(c) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(c) - set(CANONICAL_CHOICES))}")
    for key, options in (("review", REVIEW_OPTIONS), ("allocation", ALLOCATION_OPTIONS)):
        if c[key] not in options:
            raise ValueError(f"Unknown {key} choice: {c[key]!r}")
    wf = ch8.run_chapter8()
    wf.storyline = "canonical" if c == CANONICAL_CHOICES else "alternative"
    wf.ch9 = {"choices": c, "start_events": len(wf.log)}   # for reports; not in the record
    wf.field_cases_at = None
    ch6._run(wf, _agenda(c))
    wf.clock.set(END)
    return wf


# ----- Figures the chapter prints ---------------------------------------------------------

def log_hash(wf):
    import hashlib
    return hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest()


def _keys(weeks):
    return [ch6.brief_key(w, d, k) for w in weeks for d in range(1, 6)
            for k in range(len(ch6.REQUEST_TIMES))]


def _checks(wf):
    """Every logged minute on a brief, by brief key, read from the record (as Chapter 6)."""
    return ch6._brief_events(wf)


def unchecked_briefs(wf, weeks=MEASURED_WEEKS):
    """Briefs drafted in the weeks given that no person gave a first review."""
    checks = _checks(wf)
    return [k for k in _keys(weeks)
            if not any(r["category"] == "verification" for r in checks.get(k, ()))]


def release_status(wf, weeks=MEASURED_WEEKS):
    """C09-02: each brief's standing after the weeks given. Only a first review accepts a
    brief; one with no first review is held, never treated as approved or released."""
    checks, out = _checks(wf), {}
    for key in _keys(weeks):
        first = [r for r in checks.get(key, ()) if r["category"] == "verification"][:1]
        out[key] = (("accepted" if first[0]["note"] == "accepted" else "returned")
                    if first else "held")
    return out


def g1_reading(wf, weeks=MEASURED_WEEKS):
    """G1 read on what was reviewed, with what was not: a sample's rate is never a reading
    for every brief drafted."""
    s = release_status(wf, weeks)
    n = {k: sum(v == k for v in s.values()) for k in ("accepted", "returned", "held")}
    return {"drafted": len(s), "reviewed": n["accepted"] + n["returned"],
            "accepted": n["accepted"], "held": n["held"],
            "reading_for_all_drafted": None if n["held"] else n["accepted"] / len(s)}


def brief_figures(wf, week):
    """One week's briefs: drafted, first reviews, accepted, returned, and by whom."""
    lo, hi = review.window(week)
    drafted = [r for r in wf.requests.values() if r.agent_id == "gleaner" and r.task == "draft_brief"
               and lo <= r.submitted_at < hi and r.request_id in wf.executed]
    checks, by = _checks(wf), {}
    reviewed = accepted = returned = 0
    for key in _keys([week]):
        first = [r for r in checks.get(key, ()) if r["category"] == "verification"][:1]
        for r in first:
            reviewed += 1
            accepted += r["note"] == "accepted"
            returned += r["note"] == "returned"
            by[r["person_id"]] = by.get(r["person_id"], 0) + 1
    unchecked = [k for k in unchecked_briefs(wf, [week])]
    pattern = [k for k in unchecked if k.endswith(f"-3-{RETURNED}")]
    return {"drafted": len(drafted), "reviewed": reviewed, "accepted_first": accepted,
            "returned": returned, "unchecked": len(unchecked),
            "unchecked_matching_returned_pattern": len(pattern), "first_reviews_by": by}


def turnaround(wf, k, weeks=MEASURED_WEEKS):
    """Average minutes from request to the end of the first review, for brief k each day."""
    checks, out = _checks(wf), []
    for key in _keys(weeks):
        if int(key.split("-")[2]) != k:
            continue
        first = [r for r in checks.get(key, ()) if r["category"] == "verification"][:1]
        out += [r["at"] + r["minutes"] - ch6.request_time(key) for r in first]
    return round(sum(out) / len(out)) if out else None


def action_status(wf):
    """INC001's actions: who owns each, and when and how each was completed."""
    rows = []
    for n, a in enumerate(wf.incidents["INC001"]["actions"], 1):
        rows.append({"number": n, "kind": a["kind"], "owner": a["owner"], "due_week": a["due_week"],
                     "description": a["description"],
                     "completed": describe(a["completed_at"]) if a["completed_at"] >= 0 else "",
                     "evidence": a["completion_evidence"]})
    return rows


def review_decisions(wf, week):
    """The decisions each weekly review ended in, with their single owners."""
    out = []
    for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id):
        if d.kind != "weekly_review" or d.subject != f"Week {week}":
            continue
        later = [x for x in wf.decisions.values() if x.decided_at == d.decided_at
                 and x.decision_id > d.decision_id and x.kind != "weekly_review"]
        named = [x[len("Decided: "):] for x in d.evidence if x.startswith("Decided: ")]
        made = sorted({x.decision_id for x in later} | set(named))
        out.append({"review": d.decision_id, "by": d.choice, "time": describe(d.decided_at),
                    "decisions": [_decision_row(wf.decisions[i]) for i in made]})
    return out


def _decision_row(d):
    owner, due = review.owner_and_due(d)
    if d.kind == "capacity_allocation":
        owner = [m.split()[0] for m in d.evidence if " +" in m and m.endswith("min a week")][0]
        due = int([m.split()[-1] for m in d.evidence if m.startswith("From Week")][0])
    return {"id": d.decision_id, "kind": d.kind, "choice": d.choice, "owner": owner,
            "due_week": due, "decided_by": d.decided_by}


def outcome_by_person(wf):
    """Week 34: each person's planned, projected and measured minutes, week by week."""
    rows = {}
    for p in sorted(set(review.PLANNED) | {"frances"}):
        m = [review.measured(wf, p, w) for w in MEASURED_WEEKS]
        rows[p] = {"planned": review.PLANNED.get(p),
                   "projected": {w: review.projected(wf, p, w) for w in MEASURED_WEEKS + (35,)},
                   "measured": {w: x["total"] for w, x in zip(MEASURED_WEEKS, m)},
                   "recurring": {w: x["recurring"] for w, x in zip(MEASURED_WEEKS, m)},
                   "one_off": {w: x["one_off"] for w, x in zip(MEASURED_WEEKS, m)},
                   "projection_basis": {w: x["projection_basis"] for w, x in zip(MEASURED_WEEKS, m)},
                   "by_agent": {w: x["by_agent"] for w, x in zip(MEASURED_WEEKS, m)}}
    team = {w: review.load_by_person({p: {"planned": rows[p]["planned"],
                                          "projected": rows[p]["projected"][w],
                                          "measured": rows[p]["measured"].get(w)}
                                      for p in review.TEAM}) for w in MEASURED_WEEKS}
    return {"people": rows, "team": team,
            "windows": {w: review.window_text(*review.window(w)) for w in MEASURED_WEEKS}}


def outcome(choices=None):
    """One storyline's Week 34 outcome: load by person, the dates, and the decisions."""
    wf = run_chapter9(choices)
    obs = review.obligations(wf, 34, include_closed=True)
    week34 = review_decisions(wf, 34)[-1]
    return {"choices": wf.ch9["choices"], "load": outcome_by_person(wf),
            "open_at_week34": [(r["id"], r["owner"], r["due_week"], r["weeks_overdue"],
                                r["times_carried"], r["escalated"]) for r in obs if r["open"]],
            "closed_in_chapter": [(r["id"], r["closed_by"], describe(r["closed_at"]))
                                  for r in obs if not r["open"] and r["closed_at"] >= START],
            "actions": action_status(wf),
            "mandate_reviews": [(d.subject, d.choice, d.conditions) for d in wf.decisions.values()
                                if d.kind == "mandate_review"],
            "week32_decisions": [_decision_row(wf.decisions[i]) for i in wf.ch9["week32_decisions"]
                                 if wf.decisions[i].kind != "weekly_review"],
            "agenda34_dates": wf.ch9["agenda34"].get("dates", []),
            "week34_decisions": week34["decisions"], "week34_review_by": week34["by"],
            "briefs": {w: brief_figures(wf, w) for w in MEASURED_WEEKS},
            "first_brief_turnaround": turnaround(wf, MOVED),
            "estimate35": {p: review.estimated(wf, p, ESTIMATE_WEEK) for p in review.TEAM},
            "follow_ups": [(r["id"], r["description"], r["owner"], r["due_week"])
                           for r in obs if r["kind"] == review.FOLLOW_UP and r["open"]],
            "g1": g1_reading(wf), "held": sum(v == "held" for v in release_status(wf).values()),
            "statuses": {a: wf.agents[a].status for a in ("gleaner", "plumbline")},
            "mandate_versions": {a: wf.agents[a].mandate_version for a in ("gleaner", "plumbline")},
            "log_hash": log_hash(wf), "events": len(wf.log)}


def week32_figures(wf):
    """The Week 32 view as Frances saw it at noon on Monday, before she decided."""
    v = wf.ch9["view32"]
    return {"view": v, "by_agent": review.agenda_lines(wf.ch9["agenda32_by_agent"]),
            "by_person": review.agenda_lines(wf.ch9["agenda32_by_person"]),
            "dates": wf.ch9["agenda32_by_person"]["dates"]}
