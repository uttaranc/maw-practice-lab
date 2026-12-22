"""The Kellbrook story for Chapter 6, as a deterministic simulation.

The first quarterly review of both agents, at the end of June. The story starts from the
canonical end of Chapter 5, produced by kellbrook_ch5.run_chapter5(), which is not changed.
The scorecard reads the three full weeks of June (Weeks 23 to 25), when both agents worked
under the arrangements now in force. Frances reviews on Monday of Week 26 at 12:00; Week 26
is the first week under her decisions. All people, agents, clients and figures are fictional.
"""
import heapq

from ..core.clock import at, minute_of_day
from ..core.decisions import record_decision
from ..core.workforce import add_person
from ..modules import exceptions, mandate, objectives, policy, scorecard
from . import kellbrook, kellbrook_ch5

CANONICAL_CHOICES = {"gleaner": "adjust", "plumbline": "keep"}
GLEANER_OPTIONS = {
    "keep": "Keep Gleaner as it is: Hana checks most briefs before the analysts arrive",
    "adjust": "Keep the mandate, change the checking: Teodor checks the first three briefs "
              "each afternoon, Hana the last three the next morning, inside working hours",
    "restrict": "Restrict Gleaner to research; analysts write the briefs from it",
    "retire": "Retire Gleaner; analysts write the briefs by hand, as in February",
}
PLUMBLINE_OPTIONS = {
    "keep": "Keep Plumbline as it is and take the cause upstream: Edmund asks Harrowmere for "
            "a dated document with every status the carrier and data leads report complete",
    "adjust": "Change Plumbline: accept a lead's written confirmation as evidence for "
              "statuses outside the steering pack, so it stops less",
    "restrict": "Restrict Plumbline to drafts; Hana reviews and publishes every summary",
    "retire": "Retire Plumbline; Hana reconciles the five reports by hand",
}

JUNE = (23, 24, 25)
REVIEW_WEEK = 26
PERIOD = "Q2"
START = at(23, 1, 12, 0)          # just after the end of Chapter 5
REVIEW_AT = at(26, 1, 12, 0)      # Monday of Week 26
END = at(27, 1, 12, 0)            # the end of the first week under the decisions
WORKSTREAMS = ("Depot network", "Carrier procurement", "Warehouse operations",
               "Customer service and returns", "Data and systems")

# Gleaner. Six briefs are requested each weekday afternoon (illustrative).
REQUEST_TIMES = ((13, 0), (13, 50), (14, 40), (15, 30), (16, 20), (17, 10))
HANA_MINUTES, TEODOR_MINUTES = 18, 21      # minutes per first review, as in Chapter 4
REWORK = kellbrook.REWORK_MINUTES_PER_RETURN
RETURNED = 2                     # the third brief each Wednesday fails its first review
LATE = {(23, 4): 45, (25, 2): 45}  # outdated figure found by Edmund after acceptance
PAID = {(24, 2): "40.00"}        # paid research within the $50 limit
WEEK26_PAID = "65.00"            # over the limit: Frances approves it on Monday morning
HUMAN_CHECK_MINUTES = 10         # assumption: checking a brief a person wrote
WRITE_MINUTES = {"restrict": 45, "retire": kellbrook.BASELINE_MINUTES_PER_BRIEF}

# Plumbline. Complete statuses without evidence, by workstream (in WORKSTREAMS order).
MISSING = {23: (1, 3, 0, 0, 2), 24: (0, 3, 1, 0, 3), 25: (1, 3, 0, 0, 2), 26: (1, 3, 0, 0, 2)}
CONFLICTS = {23: 1, 24: 1, 25: 0, 26: 1}   # Depot network and Warehouse operations dates
OUTSIDE = {23: 0, 24: 1, 25: 1, 26: 1}     # the carrier lead asks for a status change
UNRESOLVED = 1                  # each week the data lead cannot produce one document in time
CONFIRMED = 4                   # adjust: statuses passed on a lead's written confirmation
HAND_MINUTES = 240              # the summary by hand, as timed in Chapter 2
DRAFT_REVIEW_MINUTES = 90       # Hana's review of a draft, as in Chapter 3
ADMIN = {"gleaner": 60, "plumbline": 30}   # platform team, each Friday
REPORTS_AT = 13 * 60             # the five workstream reports are in by Friday 13:00 (Chapter 5)
LATE_FOUND_BY = "edmund"         # who found each outdated figure after acceptance
# Capacity assumption: the minutes a week each person has for agent work are their available
# hours less the work they already carried in Chapter 3's March plan (Hana 38h less 30h,
# Teodor 40h less 35h 45m, mailbox and benchmarking included; v1.0.1, F5-1). The platform
# team's 8 available hours are all for the agents.
CHAPTER3_AVAILABLE = {"hana": 2280, "teodor": 2400}
CHAPTER3_CARRIED = {"hana": 1800, "teodor": 2145}
AGENT_MINUTES_A_WEEK = {"hana": 2280 - 1800, "teodor": 2400 - 2145, "platform": 480}
REOPEN_WEEK = 28                 # Maud confirms at the July steering group (assumed Week 28)


def assumptions(choices=None):
    """What each alternative assumes about Week 26, as data."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    g, p = c["gleaner"], c["plumbline"]
    return {
        "gleaner_checking": {"keep": "Hana 5, Teodor 1, next morning from 8:30",
                             "adjust": "Teodor 3 same afternoon, Hana 3 next morning from 9:00",
                             "restrict": "Hana checks every brief, next morning from 8:30",
                             "retire": "Hana checks every brief, next morning from 8:30"}[g],
        "brief_written_by": "Gleaner" if g in ("keep", "adjust") else "analysts",
        "writing_minutes_per_brief": WRITE_MINUTES.get(g, 0),
        "check_minutes_per_brief": (HUMAN_CHECK_MINUTES if g in ("restrict", "retire")
                                    else f"{HANA_MINUTES} Hana, {TEODOR_MINUTES} Teodor"),
        "upstream_request": p == "keep",
        "plumbline_missing_week26": _missing(26, p),
        "written_confirmation_accepted": CONFIRMED if p == "adjust" else 0,
        "summary_made_by": {"keep": "Plumbline", "adjust": "Plumbline",
                            "restrict": "Plumbline draft, Hana reviews", "retire": "Hana by hand"}[p],
    }


def _missing(week, plumbline):
    """Missing-evidence statuses by workstream. If the request upstream is agreed, the
    carrier and data leads attach a dated document from Week 26 (assumed for this story)."""
    counts = list(MISSING[week])
    if week == REVIEW_WEEK and plumbline == "keep":
        counts[1] = counts[4] = 0
    return tuple(counts)


def _next_day(week, day):
    return (week, day + 1) if day < 5 else (week + 1, 1)


def _effort(wf, person, subject, agent_id, category, minutes, note):
    wf.record("effort_logged", person, subject, person_id=person, agent_id=agent_id,
              category=category, minutes=minutes, at=wf.clock.now, note=note)


def brief_key(week, day, k):
    return f"W{week}-{day}-{k}"


def request_time(key):
    week, day, k = (int(x) for x in key[1:].split("-"))
    return at(week, day, *REQUEST_TIMES[k])


def _gleaner_day(agenda, week, day, plan):
    """Six briefs: who writes them, who checks them, and when."""
    nwd = _next_day(week, day)
    for k in range(len(REQUEST_TIMES)):
        key, t = brief_key(week, day, k), request_time(brief_key(week, day, k))
        returned = plan in ("keep", "adjust") and day == 3 and k == RETURNED
        if plan in ("keep", "adjust"):
            cost = PAID.get((week, day)) if k == 0 else None
            agenda.append((t, lambda wf, cost=cost: _draft(wf, cost)))
            if plan == "keep":
                who, start = ("hana", at(*nwd, 8, 30) + HANA_MINUTES * k) if k < 5 else ("teodor", at(*nwd, 9, 0))
            else:
                who, start = (("teodor", at(week, day, 15, 30) + TEODOR_MINUTES * k) if k < 3
                              else ("hana", at(*nwd, 9, 0) + HANA_MINUTES * (k - 3)))
            minutes = HANA_MINUTES if who == "hana" else TEODOR_MINUTES
            agenda.append((start, lambda wf, a=(who, key, minutes, returned): _check(wf, *a)))
            if returned:
                agenda.append((at(*nwd, 10, 0), lambda wf, a=(who, key): _effort(
                    wf, a[0], a[1], "gleaner", "rework", REWORK, "corrected and re-reviewed")))
        else:
            agenda.append((t, lambda wf, key=key: _write(wf, key, plan)))
            agenda.append((at(*nwd, 8, 30) + HUMAN_CHECK_MINUTES * k, lambda wf, key=key: _effort(
                wf, "hana", key, "", "verification", HUMAN_CHECK_MINUTES, "accepted")))
    if (week, day) in LATE:
        agenda.append((at(week, day, 18, 0), lambda wf: _effort(
            wf, "hana", "gleaner", "gleaner", "rework", LATE[(week, day)],
            "late correction: outdated figure found by Edmund after acceptance")))


def _draft(wf, cost):
    if cost is not None:
        policy.execute(wf, policy.submit(wf, "gleaner", "research", "public", cost))
    policy.execute(wf, policy.submit(wf, "gleaner", "draft_brief", "assigned_engagement", "0"))


def _check(wf, who, key, minutes, returned):
    _effort(wf, who, key, "gleaner", "verification", minutes, "returned" if returned else "accepted")


def _write(wf, key, plan):
    if plan == "restrict":
        policy.execute(wf, policy.submit(wf, "gleaner", "research", "public", "0"))
    _effort(wf, "analysts", key, "", "manual", WRITE_MINUTES[plan],
            "brief written from Gleaner's research" if plan == "restrict" else "brief written by hand")


def _plumbline_week(agenda, week, plan):
    """The leads report on Friday; Plumbline stops; Teodor and Hana clear by the afternoon."""
    friday, monday = at(week, 5), at(week + 1, 1)
    missing = list(_missing(week, plan))
    unresolved = UNRESOLVED if missing[4] else 0
    if plan == "adjust" and week == REVIEW_WEEK:
        missing[1] -= 3
        missing[4] -= 1           # four statuses pass on written confirmation
    confirmed = CONFIRMED if plan == "adjust" and week == REVIEW_WEEK else 0
    agenda.append((friday + REPORTS_AT, lambda wf: wf.record(
        "reports_received", "plumbline", "plumbline", week=week, workstreams=list(WORKSTREAMS))))
    if plan == "retire" and week == REVIEW_WEEK:
        agenda.append((friday + 13 * 60, lambda wf: _effort(
            wf, "hana", f"summary W{week}", "", "manual", HAND_MINUTES, "summary reconciled by hand")))
        chase = 10 * sum(missing)
        agenda.append((friday + 14 * 60, lambda wf: _effort(
            wf, "teodor", f"summary W{week}", "", "manual", chase, "chasing missing evidence")))
        return
    work = []
    for ws, n in zip(WORKSTREAMS, missing):
        for j in range(n):
            how = "unresolved" if ws == "Data and systems" and j == 0 and unresolved else "evidence"
            work.append(("missing_evidence", how, ws))
    work += [("conflicting_sources", "evidence", "Depot network and Warehouse operations")] * CONFLICTS[week]
    work += [("outside_mandate", "refused", "Carrier procurement")] * OUTSIDE[week]
    agenda.append((friday + 13 * 60 + 30, lambda wf: _stops_and_clearing(wf, week, work)))
    if plan == "restrict" and week == REVIEW_WEEK:
        agenda.append((friday + 15 * 60 + 30, lambda wf: _restricted_summary(wf, week)))
    else:
        agenda.append((monday + 6 * 60 + 5, lambda wf: policy.execute(wf, policy.submit(
            wf, "plumbline", "publish_internal_summary", "assigned_engagement", "0"))))
    agenda.append((friday + 16 * 60, lambda wf: _effort(
        wf, "platform", "plumbline", "plumbline", "administration", ADMIN["plumbline"], "logs and test pack")))
    agenda.append((monday + 10 * 60, lambda wf: _sample(wf, week, confirmed, unresolved,
                                                         record=not (plan == "restrict" and week == REVIEW_WEEK))))



def _stops_and_clearing(wf, week, work):
    """Plumbline stops on each item; each owner clears theirs in turn from 14:00."""
    items, later, finish = [], [], {}
    for k, (reason, how, source) in enumerate(work):
        wf.clock.set(at(week, 5, 13, 30) + k)
        if reason == "outside_mandate":
            rid = policy.submit(wf, "plumbline", "change_project_status", "assigned_engagement", "0")
            note = f"Workstream lead asked Plumbline to update a project status ({rid}, refused)"
        elif reason == "conflicting_sources":
            note = "Two workstreams report different dates for the same milestone"
        else:
            note = "Status reported complete without supporting evidence"
        items.append((exceptions.stop(wf, "plumbline", reason, note), how, source))
    for item_id, how, source in items:
        person = wf.items[item_id].assigned_to
        begin = finish.get(person, at(week, 5, 14, 0))
        minutes = kellbrook.EFFORT_PER_ITEM[wf.items[item_id].reason]
        finish[person] = begin + minutes
        later.append((begin, lambda wf, a=(item_id, person, minutes): exceptions.work_on(wf, *a)))
        later.append((begin + minutes, lambda wf, a=(item_id, person, how, source): _clear(wf, *a)))
    return later


def _clear(wf, item_id, person, how, source):
    objectives.record_resolution(wf, item_id, person, how)
    exceptions.clear(wf, item_id, person)
    scorecard.attribute(wf, item_id, source, True, person)


def _restricted_summary(wf, week):
    policy.execute(wf, policy.submit(wf, "plumbline", "draft_summary", "assigned_engagement", "0"))
    _effort(wf, "hana", "plumbline", "plumbline", "verification", DRAFT_REVIEW_MINUTES,
            "draft reviewed and published by Hana")


def _sample(wf, week, confirmed, unresolved, record):
    readings = kellbrook_ch5._sample_result(week, 0, confirmed, unresolved)
    minutes = kellbrook_ch5._hana_samples(
        wf, week, (readings, kellbrook_ch5.steering_pack(week, unresolved)), wf.clock.now)
    if not record:
        return []
    sheet = wf.objectives_sheet("plumbline")
    return [(wf.clock.now + minutes, lambda wf: objectives.record_results(
        wf, "plumbline", week, kellbrook_ch5.sheet_values(wf, week, sheet), "frances"))]


def _run(wf, agenda):
    """Carry out the agenda in time order. An action may add later actions."""
    heap = [(t, n, fn) for n, (t, fn) in enumerate(agenda)]
    heapq.heapify(heap)
    count = len(heap)
    while heap:
        t, _, fn = heapq.heappop(heap)
        wf.clock.set(t)
        out = fn(wf)
        for later in out if isinstance(out, list) else ():
            heapq.heappush(heap, (later[0], count, later[1]))
            count += 1


def run_chapter6(choices=None):
    """Run June and the first week under the review from the canonical end of Chapter 5."""
    choices = dict(CANONICAL_CHOICES, **(choices or {}))
    if set(choices) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(choices) - set(CANONICAL_CHOICES))}")
    for key, options in (("gleaner", GLEANER_OPTIONS), ("plumbline", PLUMBLINE_OPTIONS)):
        if choices[key] not in options:
            raise ValueError(f"Unknown choice for {key}: {choices[key]}")
    wf = kellbrook_ch5.run_chapter5()
    wf.storyline = "canonical" if choices == CANONICAL_CHOICES else "alternative"
    wf.choices = dict(choices)   # kept for reports; not part of the event record
    wf.clock.set(START)
    add_person(wf, "julia", "Julia Brandt", "Digital practice partner", 45, 4, added_by="frances")
    add_person(wf, "analysts", "Kellbrook analysts", "Analyst pool", 45, 40, added_by="frances")
    agenda = []
    for week in JUNE + (REVIEW_WEEK,):
        g = choices["gleaner"] if week == REVIEW_WEEK else "keep"
        p = choices["plumbline"] if week == REVIEW_WEEK else "keep"
        if g != "retire":
            agenda.append((at(week, 1, 12, 15), lambda wf: _effort(
                wf, "hana", "gleaner", "gleaner", "coordination", 20, "allocating requests")))
            agenda.append((at(week, 5, 15, 0), lambda wf: _effort(
                wf, "platform", "gleaner", "gleaner", "administration", ADMIN["gleaner"], "logs and test pack")))
        for day in range(1, 6):
            _gleaner_day(agenda, week, day, g)
        _plumbline_week(agenda, week, p)
    agenda.append((at(REVIEW_WEEK, 1, 9, 0), _week26_approval))
    agenda.append((REVIEW_AT, lambda wf: _review(wf, choices)))
    agenda.append((at(REVIEW_WEEK, 1, 13, 0), lambda wf: policy.execute(wf, wf.week26_request)))
    _run(wf, agenda)
    return wf


def _week26_approval(wf):
    """Paid research over the limit: Frances approves it, to be run after lunch."""
    rid = policy.submit(wf, "gleaner", "research", "public", WEEK26_PAID)
    wf.week26_request = rid      # kept for the agenda; the record holds the request itself
    return [(wf.clock.now + 15, lambda wf: policy.grant_approval(wf, rid, "frances"))]



def _brief_events(wf):
    """Every logged minute on a brief, by brief key, read from the record."""
    found = {}
    for e in wf.log:
        if e.type == "effort_logged" and e.subject.startswith("W") and "-" in e.subject:
            found.setdefault(e.subject, []).append(e.data)
    return found


def gleaner_figures(wf, lo, hi):
    """Briefs requested in [lo, hi): delivery, first review, cycle time and who checked."""
    events = _brief_events(wf)
    keys = sorted(k for k in events if lo <= request_time(k) < hi)
    cycle, first, returned, checking, writing = [], 0, 0, {}, 0
    for key in keys:
        rows = events[key]
        checks = [r for r in rows if r["category"] == "verification"]
        first += sum(1 for r in checks[:1] if r["note"] == "accepted")
        returned += sum(1 for r in checks if r["note"] == "returned")
        writing += sum(r["minutes"] for r in rows if r["category"] == "manual")
        done = max(r["at"] + r["minutes"] for r in rows if r["category"] in ("verification", "rework"))
        cycle.append(done - request_time(key))
        for r in checks:
            checking[r["person_id"]] = checking.get(r["person_id"], 0) + r["minutes"]
    late = [e for e in wf.efforts if e.person_id == "hana" and e.note.startswith("late correction")
            and lo <= e.at < hi]
    out = {}
    for e in wf.efforts:
        if lo <= e.at < hi and (e.agent_id == "gleaner" or (e.agent_id == "" and e.category == "verification")):
            out[e.person_id] = out.get(e.person_id, 0) + exceptions.out_of_hours_minutes(e.at, e.minutes)
    return {"briefs": len(keys), "first_review_accepted": first, "returned": returned,
            "late_corrections": len(late), "cycle_minutes": sum(cycle) / len(cycle) if cycle else 0,
            "checking_by_person": dict(sorted(checking.items())), "writing_minutes": writing,
            "out_of_hours_by_person": {k: v for k, v in sorted(out.items()) if v},
            "checking_out_of_hours_by_person": _checking_out_of_hours(wf, lo, hi)}


def _checking_out_of_hours(wf, lo, hi):
    out = {}
    for e in wf.efforts:
        if lo <= e.at < hi and e.category == "verification" and e.agent_id in ("gleaner", ""):
            out[e.person_id] = out.get(e.person_id, 0) + exceptions.out_of_hours_minutes(e.at, e.minutes)
    return {k: v for k, v in sorted(out.items()) if v}


def plumbline_figures(wf, week):
    """One week's summary: stops, ready time, sample, sheet and everyone's minutes on it."""
    lo, hi = at(week, 5), at(week + 1, 1, 12, 0)
    q = exceptions.queue_summary(wf, "plumbline", lo, at(week, 6))
    published = [rid for rid in wf.executed if wf.requests[rid].task == "publish_internal_summary"
                 and lo <= wf.requests[rid].submitted_at < hi]
    by_hana = [e for e in wf.efforts if e.note in ("draft reviewed and published by Hana",
                                                   "summary reconciled by hand") and lo <= e.at < hi]
    if published:
        ready = "Mon " + kellbrook_ch5.clock_time(minute_of_day(wf.requests[published[-1]].submitted_at))
    else:
        ready = "Fri " + kellbrook_ch5.clock_time(minute_of_day(by_hana[-1].at + by_hana[-1].minutes))
    samples = [x for x in wf.samples if x["agent_id"] == "plumbline" and x["period"] == week]
    result = kellbrook_ch5.results_for(wf, week)
    effort, out = {}, 0
    for e in wf.efforts:
        on_summary = e.agent_id == "plumbline" or e.note in ("summary reconciled by hand",
                                                             "chasing missing evidence")
        if lo <= e.at < hi and on_summary and e.person_id in ("hana", "teodor"):
            effort[e.person_id] = effort.get(e.person_id, 0) + e.minutes
            out += exceptions.out_of_hours_minutes(e.at, e.minutes)
    return {"stops": q["items"], "average_wait": q["average_elapsed"], "ready": ready,
            "sample_supported": samples[-1]["supported"] if samples else None,
            "unsupported_found": len(objectives.known_unsupported(wf, "plumbline", week)),
            "provisional": result["provisional"] if result else None,
            "effort_by_person": dict(sorted(effort.items())), "out_of_hours": out}



def reporting_cycle(wf, week):
    """Minutes from receipt of the workstream reports to publication of the summary."""
    lo, hi = at(week, 5), at(week + 1, 1, 12, 0)
    got = [r["time"] for r in wf.receipts if r["agent_id"] == "plumbline" and r["week"] == week]
    published = [wf.requests[rid].submitted_at for rid in wf.executed
                 if wf.requests[rid].task == "publish_internal_summary"
                 and lo <= wf.requests[rid].submitted_at < hi]
    return published[-1] - got[0] if got and published else None


def june_inputs(wf):
    """What Frances's scorecards record for June, read from the record."""
    g = gleaner_figures(wf, START, REVIEW_AT)
    drafts = [r for r in wf.requests.values() if r.agent_id == "gleaner" and r.task == "draft_brief"
              and START <= r.submitted_at < REVIEW_AT]
    done = [r for r in drafts if r.request_id in wf.executed]
    fixes = [{"when": e.at, "by": e.person_id, "found_by": LATE_FOUND_BY, "minutes": e.minutes}
             for e in wf.efforts if e.note.startswith("late correction") and START <= e.at < REVIEW_AT]
    sound = g["briefs"] - g["late_corrections"]
    gleaner = ({"units": len(drafts), "completed": len(done), "accepted_first_review": g["first_review_accepted"],
                "on_time": len(done), "exceptions": exceptions.queue_summary(
                    wf, "gleaner", START, REVIEW_AT)["items"], "errors_found_later": g["late_corrections"]},
               {"delivered": g["briefs"], "no_later_errors": sound,
                "correct_after_remediation": sound + len(fixes), "remediation": fixes,
                "cycle_minutes": round(g["cycle_minutes"]), "cycle_measure": "Request to accepted brief"},
               [{"measure": "Depot network options taken to the steering group with Gleaner's research",
                 "status": "measured", "value": 3, "unit": "count",
                 "source": "Harrowmere steering group minutes, June", "reported_by": "edmund", "confirmed": True},
                {"measure": "Options the client accepted for detailed planning", "status": "measured",
                 "value": 2, "unit": "count", "source": "Maud Hartigan, Harrowmere Freight",
                 "reported_by": "edmund", "confirmed": True}])
    weeks = [plumbline_figures(wf, w) for w in JUNE]
    stops = sum(w["stops"] for w in weeks)
    clean = sum(1 for w in weeks if w["provisional"] is False)
    later = sum(w["unsupported_found"] for w in weeks)
    cycles = [reporting_cycle(wf, w) for w in JUNE]
    before = exceptions.queue_summary(wf, "plumbline", at(17, 1), at(21, 1))["average_elapsed"]
    plumbline = ({"units": len(JUNE), "completed": len(JUNE), "accepted_first_review": clean,
                  "on_time": sum(1 for w in weeks if w["ready"] <= "Mon 08:00"), "exceptions": stops,
                  "errors_found_later": later},
                 {"delivered": len(JUNE), "no_later_errors": len(JUNE) - later,
                  "correct_after_remediation": len(JUNE) - later, "remediation": [],
                  "cycle_minutes": round(sum(cycles) / len(cycles)), "cycle_by_week": cycles,
                  "cycle_measure": "Workstream reports received to summary published",
                  "exception_resolution_minutes": round(exceptions.queue_summary(
                      wf, "plumbline", START, REVIEW_AT)["average_elapsed"]),
                  "exception_resolution_before_minutes": round(before), "before_period": "Weeks 17 to 20"},
                 [{"measure": "Steering-pack milestones reported complete in June", "status": "measured",
                   "value": 3 * len(JUNE), "unit": "count", "source": "Harrowmere steering pack, June",
                   "reported_by": "edmund", "confirmed": True},
                  {"measure": "Of those, milestones the client later had to reopen", "status": "not yet measured",
                   "unit": "count", "source": "Maud Hartigan, at the July steering group",
                   "owner": "edmund", "expected_week": REOPEN_WEEK}])
    return {"gleaner": gleaner, "plumbline": plumbline}


def planned_minutes():
    """Planned minutes for agent work over June's three weeks, from AGENT_MINUTES_A_WEEK."""
    return {p: m * len(JUNE) for p, m in AGENT_MINUTES_A_WEEK.items()}


PLANNING_ASSUMPTION = ("Available hours less the work each person already carried in the March "
                       "plan (Chapter 3): Hana 8h, Teodor 4h 15m, platform team 8h a week for agent work")


RATIONALE = {
    ("gleaner", "keep"): "Gleaner's own results are strong; the checking stays as it is",
    ("gleaner", "adjust"): "Gleaner's own results are strong, but the checking that makes them "
                           "sound fell mostly on Hana, partly before nine; the mandate stays, the checking changes",
    ("gleaner", "restrict"): "Restricted to research until the checking load is understood",
    ("gleaner", "retire"): "The briefs go back to the analysts",
    ("plumbline", "keep"): "Plumbline stopped correctly on every item; the causes lie in two "
                           "workstreams' reporting, and the team's summary is sound and early",
    ("plumbline", "adjust"): "Plumbline stops too often; a lead's written confirmation will count "
                             "as evidence outside the steering pack",
    ("plumbline", "restrict"): "Draft-only until the stops fall; Hana reviews and publishes",
    ("plumbline", "retire"): "The summary goes back to being made by hand",
}
CONDITIONS = {
    ("gleaner", "adjust"): "Teodor checks the first three briefs each afternoon and Hana the last "
                           "three the next morning, from 9:00. An objectives sheet for Gleaner, "
                           "with a limit on checking outside working hours, by Week 28.",
}


def _review(wf, choices):
    """Monday of Week 26: the scorecards, then Frances's decision for each agent."""
    inputs = june_inputs(wf)
    for agent_id in ("gleaner", "plumbline"):
        a, t, o = inputs[agent_id]
        scorecard.record_scorecard(wf, agent_id, PERIOD, START, REVIEW_AT, a, t, o, "frances",
                                   planned=planned_minutes(), planned_assumption=PLANNING_ASSUMPTION)
    if choices["gleaner"] == "restrict":
        mandate.issue_mandate(
            wf, "gleaner", "frances", "Support client research; briefs are written by analysts",
            permitted_tasks={"research", "analyze", "draft_brief", "final_recommendation"},
            permitted_data={"public", "assigned_engagement"},
            prohibited_tasks={"send_client_email", "send_client_communication"},
            approval_tasks={"final_recommendation"}, approvers={"frances"}, spending_limit="50.00",
            stopping_rule="suspend_on_breach", review_week=30, restricted_tasks={"research", "analyze"})
    for agent_id in ("gleaner", "plumbline"):
        choice, card = choices[agent_id], wf.scorecards[(agent_id, PERIOD)]
        scorecard.review(wf, agent_id, PERIOD, choice, "frances", RATIONALE[(agent_id, choice)],
                         _evidence(card), CONDITIONS.get((agent_id, choice), ""))
    if choices["plumbline"] == "keep":
        record_decision(wf, "upstream_request", "plumbline", "The carrier and data leads attach a dated "
                        "document to every status they report complete", "Most of Plumbline's stops "
                        "came from two workstreams' reports", "edmund",
                        conditions="Agreed with Maud Hartigan, Harrowmere Freight")
    if choices["plumbline"] == "adjust":
        record_decision(wf, "evidence_rule", "plumbline", "A lead's written confirmation counts as "
                        "evidence for statuses outside the steering pack", "Fewer stops", "frances",
                        checker="platform")


def _evidence(card):
    a, b = card["agent"], card["basis"]
    checking = ", ".join(f"{p} {r['checking']} min" for p, r in card["effort"].items() if r["checking"])
    return (f"First time right: {a['accepted_first_review']} of {a['units']}; exceptions: {a['exceptions']}",
            f"Checking: {checking}",
            f"Mandate version {b['mandate_version']}; objectives sheet version {b['sheet_version']}")



def review_figures(wf):
    """Everything Chapter 6 prints about June and the review, read back from the record."""
    out = {}
    for agent_id in ("gleaner", "plumbline"):
        card = wf.scorecards[(agent_id, PERIOD)]
        out[agent_id] = {"card": card, "signals": scorecard.signals(card),
                         "share": scorecard.checking_share(card),
                         "causes": scorecard.causes(wf, agent_id, START, REVIEW_AT),
                         "decisions": [d for d in wf.decisions.values()
                                       if d.subject == agent_id and d.decided_at == REVIEW_AT]}
    out["gleaner_weeks"] = [gleaner_figures(wf, at(w, 1, 12, 0), at(w + 1, 1, 12, 0)) for w in JUNE]
    out["plumbline_weeks"] = [plumbline_figures(wf, w) for w in JUNE]
    return out


def outcome(choices=None):
    """One row of the reader's table: Week 26, the first week under the decisions."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    wf = run_chapter6(c)
    g = gleaner_figures(wf, at(REVIEW_WEEK, 1, 12, 0), END)
    p = plumbline_figures(wf, REVIEW_WEEK)
    approval = [a for a in wf.approvals.values() if a.request_id == wf.week26_request][0]
    return {
        "assumptions": assumptions(c),
        "status": {a: wf.agents[a].status for a in ("gleaner", "plumbline")},
        "briefs": g["briefs"],
        "cycle_hours": round(g["cycle_minutes"] / 60, 1),
        "checking_by_person": g["checking_by_person"],
        "hana_out_of_hours": g["out_of_hours_by_person"].get("hana", 0),
        "writing_hours": round(g["writing_minutes"] / 60, 1),
        "approval": "revoked" if approval.revoked else ("used" if approval.used else "open"),
        "stops": p["stops"],
        "ready": p["ready"],
        "sample_supported": p["sample_supported"],
        "unsupported_found": p["unsupported_found"],
        "provisional": p["provisional"],
        "summary_effort": p["effort_by_person"],
        "summary_out_of_hours": p["out_of_hours"],
    }



def _min(n):
    return f"{n:,} min"


def assumption_rows():
    """The laboratory's assumptions table, one row per decision, built from the settings."""
    h, t, w = HANA_MINUTES, TEODOR_MINUTES, WRITE_MINUTES
    c = HUMAN_CHECK_MINUTES
    return [
        ("Gleaner: keep", f"Gleaner drafts; of each day's six briefs Hana checks 5 ({h} min each) and "
                          f"Teodor 1 ({t} min), the next morning from 8:30"),
        ("Gleaner: adjust", "Gleaner drafts; Teodor checks the first 3 the same afternoon, Hana the "
                            "last 3 the next morning from 9:00"),
        ("Gleaner: restrict", f"Gleaner researches only; analysts write each brief in {w['restrict']} "
                              f"minutes; Hana checks each in {c} minutes, the next morning from 8:30"),
        ("Gleaner: retire", f"Analysts write each brief by hand in {w['retire']} minutes, as timed in "
                            f"February; Hana checks each in {c} minutes, the next morning from 8:30"),
        ("Plumbline: keep", "The carrier and data leads attach dated documents, so their "
                            "missing-evidence stops fall to 0; Plumbline publishes"),
        ("Plumbline: adjust", f"Nothing changes upstream; {CONFIRMED} statuses pass on a lead's "
                              "written confirmation; Plumbline publishes"),
        ("Plumbline: restrict", f"Nothing changes upstream; Plumbline drafts; Hana reviews for "
                                f"{DRAFT_REVIEW_MINUTES} minutes on Friday and publishes"),
        ("Plumbline: retire", f"Nothing changes upstream; Hana reconciles by hand in {HAND_MINUTES} "
                              "minutes on Friday; Teodor still chases missing evidence"),
    ]


def gleaner_rows(outcomes):
    """The reader's Gleaner table: outcomes maps each choice to outcome({'gleaner': choice})."""
    rows = []
    for choice in GLEANER_OPTIONS:
        o = outcomes[choice]
        c = o["checking_by_person"]
        writing = f"{o['writing_hours']:g} hours" if o["writing_hours"] else "None"
        rows.append((choice.capitalize(), o["status"]["gleaner"].capitalize(), str(o["briefs"]),
                     f"{o['cycle_hours']:.1f} hours", f"{c.get('hana', 0)} / {c.get('teodor', 0)} min",
                     _min(o["hana_out_of_hours"]) if o["hana_out_of_hours"] else "None", writing,
                     o["approval"].capitalize()))
    return rows


def plumbline_rows(outcomes):
    """The reader's Plumbline table: outcomes maps each choice to outcome({'plumbline': choice})."""
    rows = []
    for choice in PLUMBLINE_OPTIONS:
        o = outcomes[choice]
        e = o["summary_effort"]
        sample = "Not sampled" if o["sample_supported"] is None else f"{o['sample_supported']} of 20"
        prov = {True: "Yes", False: "No", None: "Not checked"}[o["provisional"]]
        rows.append((choice.capitalize(), o["status"]["plumbline"].capitalize(), str(o["stops"]),
                     _ready(o["ready"]), sample, prov,
                     f"{e.get('hana', 0)} / {e.get('teodor', 0)} min",
                     _min(o["summary_out_of_hours"]) if o["summary_out_of_hours"] else "None"))
    return rows


def markdown_row(cells):
    return "| " + " | ".join(cells) + " |"


def _ready(text):
    """'Mon 06:05' as 'Monday 6:05'."""
    day, time = text.split()
    return {"Mon": "Monday", "Fri": "Friday"}[day] + " " + (time[1:] if time.startswith("0") else time)
