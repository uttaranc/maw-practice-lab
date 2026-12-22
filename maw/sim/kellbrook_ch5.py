"""The Kellbrook story for Chapter 5, as a deterministic simulation.

Weeks 17 to 22, late April to the end of May. The story starts from the canonical end
of Chapter 4, produced by kellbrook.run_chapter4(), which is not changed. All people,
agents, clients and figures are fictional.

Since Plumbline began producing the internal summary in Week 15 it has reconciled the
leads' weekly reports once a week, after they arrive on Friday. Week w's summary is due
by 08:00 on the Monday of week w + 1, so that Edmund can read it before the 10:00 call.
"""
from ..core.clock import at, minute_of_day
from ..core.decisions import record_decision
from ..core.workforce import add_person
from ..modules import exceptions, objectives, policy
from . import kellbrook

CANONICAL_CHOICES = {"success": "balanced", "recognition": "team"}
SUCCESS_OPTIONS = {
    "balanced": "Keep the 8:00 target, balance it with an evidence sample and evidence for every "
                "cleared item, keep queue work inside working hours, ask the leads to report by "
                "Friday 13:00 and stop counting a folder link as evidence",
    "tighter": "Keep a single target and bring it forward to 7:30, as Edmund suggests",
    "evidence_only": "Drop the time target and measure only whether the statuses are supported",
    "sheet_only": "Adopt the balanced sheet but change nothing else: the leads still report by "
                  "Friday 17:00 and a folder link still counts as evidence",
}
RECOGNITION_OPTIONS = {
    "team": "Take the per-person clearing counts off the dashboard; an item honestly reported "
            "as unresolved counts as done properly",
    "per_person": "Keep each person's count of items cleared before 8:00 on the dashboard",
}

FIRST_WEEK, DECISION_WEEK, LAST_WEEK = 17, 21, 22
COMPLETE_CLAIMS = 32        # statuses the five leads report as complete each week
SAMPLE_SIZE = 20            # complete statuses Hana reads against their evidence
# Positions, in the fixed reading order, of the milestones in each week's steering pack.
# They are material, so they are always read, even when the fixed-order sample stops short.
STEERING_PACK = (6, 21, 27)
MINUTES_PER_READING = 3     # Hana's time to read one status against its evidence
EFFORT = kellbrook.EFFORT_PER_ITEM   # minutes per item, unchanged from Chapter 4
WORD_ONLY_MINUTES = 2       # accepting a lead's word in a chat message
FINAL_RUN_MINUTES = 5       # Plumbline's last pass once the queue is empty
# Week: (complete claims with no supporting evidence, conflicting dates, out-of-mandate requests)
WEEKS = {17: (6, 1, 0), 18: (6, 1, 1), 19: (7, 1, 0), 20: (7, 0, 1), 21: (6, 1, 0), 22: (6, 0, 1)}
# Unsupported claims carrying only a link to the project folder. Plumbline's check looked
# for an attachment, not for evidence, so these were never stopped.
LINKED = {17: 0, 18: 1, 19: 4, 20: 5, 21: 5, 22: 5}
# Items Teodor cleared on a lead's word while clearing counts were on the dashboard.
WORD_ONLY = {17: 0, 18: 0, 19: 1, 20: 1}
WORD_ONLY_LATER = {"per_person": 2, "team": 0}
UNRESOLVED_WHEN_HONEST = 1  # from Week 21, one lead each week cannot produce the evidence in time
CLEARING = {"friday": ("Friday 13:00", "Friday from 14:00"),
            "monday_early": ("Friday 17:00", "Monday from 07:00"),
            "monday_hours": ("Friday 17:00", "Monday from 09:00")}


def _clearing(success):
    return {"balanced": "friday", "evidence_only": "monday_hours"}.get(success, "monday_early")


def assumptions(choices):
    """What each alternative assumes about how the work runs from Week 21, as data."""
    choices = dict(CANONICAL_CHOICES, **(choices or {}))
    deadline, cleared = CLEARING[_clearing(choices["success"])]
    sheet = _measures(choices["success"])
    return {
        "report_deadline": deadline,
        "queue_cleared": cleared,
        "folder_link_counts_as_evidence": choices["success"] in ("tighter", "sheet_only"),
        "dashboard_counts": "per person" if choices["recognition"] == "per_person" else "team",
        "balancing_measures": [m.measure_id for m in sheet if m.kind == "balancing"],
        "limits": [m.measure_id for m in sheet if m.kind == "limit"],
    }


def _regime(week, success):
    """When the stops happen and when people clear them."""
    return "monday_early" if week < DECISION_WEEK else _clearing(success)


def _plan(week, choices):
    """What the leads send and how each stopped item will be cleared."""
    missing, conflicts, outside = WEEKS[week]
    strict = week >= DECISION_WEEK and not assumptions(choices)["folder_link_counts_as_evidence"]
    linked = 0 if strict else LINKED[week]
    stopped_missing = missing - linked
    if week < DECISION_WEEK:
        word_only, unresolved = WORD_ONLY[week], 0
    else:
        word_only = min(WORD_ONLY_LATER[choices["recognition"]], stopped_missing)
        unresolved = UNRESOLVED_WHEN_HONEST if strict and choices["recognition"] == "team" else 0
    ways = (["evidence"] * (stopped_missing - word_only - unresolved)
            + ["unresolved"] * unresolved + ["word_only"] * word_only)
    return {"linked": linked, "missing": ways, "conflicts": conflicts, "outside": outside}


def _sample_result(week, linked, word_only, unresolved):
    """Hana reads the first 20 complete statuses in a fixed order, then any steering-pack
    milestone the 20 did not reach. Returns (readings, material): status id to finding."""
    shown = COMPLETE_CLAIMS - unresolved
    kinds = ["folder link only"] * linked + ["lead's word only"] * word_only
    positions = [(k * 11 + week * 3) % shown for k in range(len(kinds))]
    if len(set(positions)) != len(positions):
        raise ValueError(f"Week {week}: two unsupported statuses at one position")
    at_position = dict(zip(positions, kinds))

    def status(p):
        return f"W{week}-{p + 1:02d}"
    readings = {status(p): at_position.get(p, "") for p in range(SAMPLE_SIZE)}
    material = {status(p): at_position.get(p, "") for p in STEERING_PACK if SAMPLE_SIZE <= p < shown}
    return readings, material


def steering_pack(week, unresolved):
    return [f"W{week}-{p + 1:02d}" for p in STEERING_PACK if p < COMPLETE_CLAIMS - unresolved]


def _week(wf, week, choices):
    """One week: the leads report, Plumbline stops, people clear, the summary is published."""
    plan = _plan(week, choices)
    regime = _regime(week, choices["success"])
    stop_at = at(week, 5, 13, 30) if regime == "friday" else at(week, 5, 17, 30)
    work = []
    for k, (reason, how) in enumerate([("missing_evidence", w) for w in plan["missing"]]
                                      + [("conflicting_sources", "evidence")] * plan["conflicts"]
                                      + [("outside_mandate", "refused")] * plan["outside"]):
        wf.clock.set(stop_at + k)
        if reason == "outside_mandate":
            rid = policy.submit(wf, "plumbline", "change_project_status", "assigned_engagement", "0")
            note = f"Workstream lead asked Plumbline to update a project status ({rid}, refused)"
        elif reason == "conflicting_sources":
            note = "Two workstreams report different dates for the same milestone"
        else:
            note = "Status reported complete without supporting evidence"
        work.append((exceptions.stop(wf, "plumbline", reason, note), how))
    start = {"friday": at(week, 5, 14, 0), "monday_early": at(week + 1, 1, 7, 0),
             "monday_hours": at(week + 1, 1, 9, 0)}[regime]
    actions, finish = [], {}
    for item_id, how in work:
        person = wf.items[item_id].assigned_to
        begin = finish.get(person, start)
        minutes = WORD_ONLY_MINUTES if how == "word_only" else EFFORT[wf.items[item_id].reason]
        finish[person] = begin + minutes
        actions.append((begin, 0, item_id, person, minutes, how))
        actions.append((begin + minutes, 1, item_id, person, minutes, how))
    for when, phase, item_id, person, minutes, how in sorted(actions):
        wf.clock.set(when)
        if phase == 0:
            exceptions.work_on(wf, item_id, person, minutes)
        else:
            objectives.record_resolution(wf, item_id, person, how)
            exceptions.clear(wf, item_id, person)
    if regime == "friday":
        ready = at(week + 1, 1, 6, 0) + FINAL_RUN_MINUTES
    else:
        ready = max(finish.values(), default=start) + FINAL_RUN_MINUTES
    wf.clock.set(ready)
    policy.execute(wf, policy.submit(wf, "plumbline", "publish_internal_summary", "assigned_engagement", "0"))
    unresolved = plan["missing"].count("unresolved")
    word_only = plan["missing"].count("word_only")
    return _sample_result(week, plan["linked"], word_only, unresolved), steering_pack(week, unresolved)


def _hana_samples(wf, week, result, when):
    wf.clock.set(when)
    (readings, material), pack = result
    objectives.mark_material(wf, "plumbline", week, pack, "frances",
                             "Milestones in the steering pack go to Harrowmere's steering group")
    minutes = MINUTES_PER_READING * (len(readings) + len(material))
    objectives.sample(wf, "plumbline", week, readings, "hana", material, minutes)
    return minutes


def week_figures(wf, week):
    """Everything printed about one week's summary, read back from the record alone."""
    lo, hi = at(week, 5), at(week, 6)
    items = [i for i in wf.items.values() if i.agent_id == "plumbline" and lo <= i.opened_at < hi]
    published = [rid for rid in wf.executed if wf.requests[rid].task == "publish_internal_summary"
                 and at(week + 1, 1) <= wf.requests[rid].submitted_at < at(week + 1, 2)]
    load = exceptions.workload(wf, "plumbline", lo, at(week + 1, 2))
    samples = [s for s in wf.samples if s["agent_id"] == "plumbline" and s["period"] == week]
    ways = [wf.resolutions.get(i.item_id, "") for i in items]
    sampling = {}
    for s in samples:
        sampling[s["sampled_by"]] = sampling.get(s["sampled_by"], 0) + s["minutes"]
    queue = {p: r["minutes"] for p, r in sorted(load.items())}
    return {
        "ready_minute": minute_of_day(wf.requests[published[-1]].submitted_at),
        "stops": len(items),
        "stops_missing_evidence": sum(1 for i in items if i.reason == "missing_evidence"),
        "word_only": ways.count("word_only"),
        "unresolved": ways.count("unresolved"),
        "cleared_with_evidence": objectives.resolution_rate(wf, [i.item_id for i in items]),
        "effort_minutes": sum(r["minutes"] for r in load.values()),
        "out_of_hours": sum(r["out_of_hours"] for r in load.values()),
        "effort_by_person": queue,
        "sampling_minutes": sum(sampling.values()),
        "total_by_person": {p: queue.get(p, 0) + sampling.get(p, 0) for p in sorted(set(queue) | set(sampling))},
        "sampling_out_of_hours": sum(exceptions.out_of_hours_minutes(s["time"], s["minutes"]) for s in samples),
        "sample_supported": samples[-1]["supported"] if samples else None,
        "sample_findings": dict(samples[-1]["findings"]) if samples else {},
        "known_unsupported": objectives.known_unsupported(wf, "plumbline", week),
    }


def sheet_values(wf, week, sheet):
    """The results for one week, for the measures on the given sheet only."""
    f = week_figures(wf, week)
    material = steering_pack(week, f["unresolved"])
    unsupported = {k["status"] for k in f["known_unsupported"]}
    material_ok = (sum(1 for s in material if s not in unsupported) * 100 // len(material)) if material else 100
    every = {"ready_by": f["ready_minute"], "evidence_sample": f["sample_supported"] * 100 // SAMPLE_SIZE,
             "material_supported": material_ok,
             "cleared_with_evidence": f["cleared_with_evidence"], "out_of_hours": f["out_of_hours"]}
    return {m.measure_id: every[m.measure_id] for m in sheet.measures}


def _measures(success):
    """The sheet for each choice. The 95 percent line (19 of 20) is Kellbrook's fictional choice
    for this story, not a recommended standard."""
    m = objectives.measure
    if success in ("balanced", "sheet_only"):
        return [m("ready_by", "Summary ready by Monday 08:00", "target", "at_most", 480, reader="frances"),
                m("evidence_sample", "Sampled complete statuses with supporting evidence (percent)",
                  "balancing", "at_least", 95, balances="ready_by", reader="hana", percent=True),
                # A steering-pack milestone without evidence always marks the summary provisional,
                # however the rest of the sample turns out.
                m("material_supported", "Steering-pack milestones with supporting evidence (percent)",
                  "balancing", "at_least", 100, balances="ready_by", reader="hana", percent=True),
                m("cleared_with_evidence", "Stopped items cleared with evidence or reported unresolved (percent)",
                  "balancing", "at_least", 100, balances="ready_by", reader="frances", percent=True),
                m("out_of_hours", "Queue work outside working hours (minutes)",
                  "limit", "at_most", 0, balances="ready_by", reader="frances")]
    if success == "tighter":
        return [m("ready_by", "Summary ready by Monday 07:30", "target", "at_most", 450, reader="frances")]
    return [m("evidence_sample", "Sampled complete statuses with supporting evidence (percent)",
              "target", "at_least", 95, reader="hana", percent=True)]


def _decide(wf, choices):
    """Week 21, Thursday: Frances decides what success means and what people are recognized for."""
    wf.clock.set(at(DECISION_WEEK, 4, 15, 0))
    assumed = assumptions(choices)
    evidence = tuple(f"Week {w} sample: {week_figures(wf, w)['sample_supported']} of {SAMPLE_SIZE} supported"
                     for w in range(FIRST_WEEK, DECISION_WEEK))
    rationale = {
        "balanced": "The 8:00 target was being met by stopping less and clearing on a lead's word; "
                    "it is kept, but only counts when the evidence holds and no one works early to meet it",
        "tighter": "The summary has been early for three weeks; a tighter target keeps the pressure on",
        "evidence_only": "What matters is whether the statuses are true; the time target is dropped",
        "sheet_only": "The sheet should show whether the 8:00 target is being met the right way; "
                      "how the work is done is left as it is for now",
    }[choices["success"]]
    sheet = objectives.set_objectives(
        wf, "plumbline", "A weekly summary the partner and the client can rely on, ready before the Monday call",
        _measures(choices["success"]), "frances", rationale, review_week=26, evidence=evidence)
    if not assumed["folder_link_counts_as_evidence"]:
        record_decision(wf, "evidence_rule", "plumbline", "A link to a folder is not evidence; "
                        "a status counts as complete only with a dated document for that milestone",
                        "Plumbline checked that something was attached, not that it supported the claim",
                        "frances", checker="platform")
    deadline = None
    if assumed["report_deadline"] == "Friday 13:00":
        deadline = record_decision(wf, "report_deadline", "plumbline", "Leads report by Friday 13:00; the "
                                   "queue is cleared on Friday afternoon", "The 8:00 target must be met "
                                   "inside working hours", "frances", conditions="Agreed with Harrowmere by Edmund Pryor")
    if choices["recognition"] == "team":
        record_decision(wf, "recognition", "plumbline", "Per-person clearing counts removed from the dashboard; "
                        "the team's results are shown against the whole sheet",
                        "People were being rewarded for clearing fast, not for clearing well", "frances")
    else:
        record_decision(wf, "recognition", "plumbline", "Per-person clearing counts stay on the dashboard",
                        "The counts are visible to the client and show the team's effort", "frances")
    wf.clock.set(at(DECISION_WEEK, 4, 15, 30))
    for week in range(FIRST_WEEK, DECISION_WEEK):
        objectives.record_results(wf, "plumbline", week, sheet_values(wf, week, sheet), "frances")
    if deadline is not None:
        _close_early_interventions(wf, deadline)
    return sheet


def _close_early_interventions(wf, deadline):
    """Frances closes each early-week breach of the out-of-hours limit with a corrective action."""
    wf.clock.set(at(DECISION_WEEK, 4, 15, 45))
    for item in objectives.open_interventions(wf, "plumbline"):
        objectives.close_intervention(
            wf, item["intervention_id"], "frances",
            f"Week {item['period']}: {item['value']} minutes of queue work outside working hours, "
            "done early on Monday to meet the 08:00 target",
            "Queue work becomes planned work inside working hours: the leads report by Friday 13:00 "
            f"and Teodor and Hana clear the queue on Friday afternoon ({deadline.decision_id})")
        wf.clock.advance(1)


def run_chapter5(choices=None):
    """Run Weeks 17 to 22 from the canonical end of Chapter 4. Canonical choices reproduce the book."""
    choices = dict(CANONICAL_CHOICES, **(choices or {}))
    for key, options in (("success", SUCCESS_OPTIONS), ("recognition", RECOGNITION_OPTIONS)):
        if choices.get(key) not in options:
            raise ValueError(f"Unknown choice for {key}: {choices.get(key)}")
    if set(choices) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(choices) - set(CANONICAL_CHOICES))}")
    wf = kellbrook.run_chapter4()
    wf.storyline = "canonical" if choices == CANONICAL_CHOICES else "alternative"
    wf.choices = dict(choices)   # kept for reports; not part of the event record

    wf.clock.set(at(FIRST_WEEK, 1, 8, 0))
    add_person(wf, "edmund", "Edmund Pryor", "Engagement partner", 50, 30, added_by="frances")
    samples = {}
    for week in range(FIRST_WEEK, LAST_WEEK + 1):
        if week == DECISION_WEEK:
            # Tuesday: Hana reads 20 complete statuses from each earlier week, and the steering-pack
            # milestones the 20 did not reach, one week after another. Thursday: Frances decides.
            when = at(DECISION_WEEK, 2, 10, 0)
            for w in range(FIRST_WEEK, DECISION_WEEK):
                when += _hana_samples(wf, w, samples[w], when)
            _decide(wf, choices)
        samples[week] = _week(wf, week, choices)
        if week == FIRST_WEEK:
            # Monday of Week 18: the summary was five minutes late. Edmund puts the numbers on his dashboard.
            wf.clock.set(at(18, 1, 9, 0))
            record_decision(wf, "dashboard", "plumbline", "Show the summary's ready time and each person's "
                            "count of stopped items cleared before 08:00", "Maud asked how quickly the summary "
                            "arrives; the counts show who is keeping it on time", "edmund")
        if week >= DECISION_WEEK:
            # Monday: Hana reads the sample, then Frances records the week's results.
            wf.clock.advance(_hana_samples(wf, week, samples[week], max(at(week + 1, 1, 9, 30), wf.clock.now + 15)))
            sheet = wf.objectives_sheet("plumbline")
            objectives.record_results(wf, "plumbline", week, sheet_values(wf, week, sheet), "frances")
    return wf


def results_for(wf, week):
    """The checked results recorded for a week (the latest, if recorded more than once)."""
    rows = [r for r in wf.results if r["agent_id"] == "plumbline" and r["period"] == week]
    return rows[-1] if rows else None


def outcome(choices):
    """One row of the reader's table: Weeks 21 and 22 together, with the assumptions behind them."""
    wf = run_chapter5(choices)
    f = [week_figures(wf, w) for w in (DECISION_WEEK, LAST_WEEK)]
    r = [results_for(wf, w) for w in (DECISION_WEEK, LAST_WEEK)]
    effort = {}
    for x in f:
        for person, minutes in x["total_by_person"].items():
            effort[person] = effort.get(person, 0) + minutes
    return {
        "assumptions": assumptions(choices),
        "ready": tuple(clock_time(x["ready_minute"]) for x in f),
        "sample_supported": sum(x["sample_supported"] for x in f),
        "word_only": sum(x["word_only"] for x in f),
        "known_unsupported": sum(len(x["known_unsupported"]) for x in f),
        "out_of_hours": sum(x["out_of_hours"] + x["sampling_out_of_hours"] for x in f),
        "effort_by_person": effort,
        "provisional": sum(1 for x in r if x["provisional"]),
        "shortfalls": sum(1 for x in r if x["shortfalls"]),
        "interventions_opened": len(wf.interventions),
        "interventions_open": len(objectives.open_interventions(wf, "plumbline")),
    }


def clock_time(minute):
    return f"{minute // 60:02d}:{minute % 60:02d}"
