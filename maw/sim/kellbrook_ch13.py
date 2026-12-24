"""The Kellbrook story for Chapter 13, as a deterministic simulation.

November, Weeks 46 to 48. The story continues the canonical record of Chapter 12, produced by
kellbrook_ch12.run_chapter12() and not changed, from its last moment (Week 46, Monday 11:20).
It runs to Week 49, Monday 11:20, so that Week 48 is a complete measured week and the first
consequence of the Week 48 posting-trial decision (the Monday posting and read) is on the
record. Usage logging is switched on at Week 46, Monday 11:20 (MAW-D83); nothing earlier has
a usage record.

At the Week 46 review (Monday 11:30) Edmund raises the flagging request with Maud, Maud
agrees, and the request closes only after the agreement is recorded; a recurring check opens.
Frances decides the capacity follow-up D035-F at its date, with no fourth deferral. Anjali
Nandakumar, Kellbrook's chief executive, asks what the year has been worth. In Week 48 the
posting trial's review is due and Frances renews it, lets it expire or narrows it.

Every capacity option and every trial option is computed and stays runnable (MAW-D101).
The chapter's storyline is CANONICAL_CHOICES (MAW-D104): Frances asks Edmund to extend the
analyst's minutes, and in Week 48 she lets the posting trial expire. The other options are
contrasts, and none is marked correct. All people, agents, clients, prices and figures are
fictional. No new people: Anjali is in the book from Chapter 2 and enters the laboratory
record here.
"""
from ..core.clock import at, describe
from ..core.decisions import record_decision
from ..core.workforce import add_person
from ..modules import authority, economics, policy, review
from . import kellbrook_ch6 as ch6, kellbrook_ch9 as ch9
from . import kellbrook_ch12 as ch12

CAPACITY_OPTIONS = {
    "extend_analyst": "Ask Edmund to extend the analyst minutes: the third afternoon brief's "
                      "first review on Mondays and Tuesdays moves to the research desk",
    "remove_work": "Remove work: Gleaner's six daily briefs become five (the 14:40 request "
                   "stops), by recorded agreement with the people who use them",
    "change_plan": "Change Teodor's approved plan: two days of the engagement mailbox move to "
                   "the research desk, so his line for agent work rises from 255 to 305",
    "accept_bounded": "Accept the overload for a fixed period: to Week 50, measured at each "
                      "weekly review",
    "pause_development": "Pause part of the development work: the practice brief pauses; the "
                         "reopening watch is operational, so Frances takes it",
}
TRIAL_OPTIONS = {
    "renew": "Renew the trial to Week 52 through its renewal rules: a reviewed trial, every "
             "exception resolved, Maud's continued authorization recorded by Edmund",
    "expire": "Let the trial expire at the end of Week 48; posting stops and the mandate's "
              "posting authority is removed at its review",
    "narrow": "Narrow: Plumbline is restricted to drafts; Hana reviews and publishes every "
              "summary",
}
# The author's canonical choices (MAW-D104), chosen from the costed options. The others stay
# runnable as contrasts; the storyline is "canonical" only for exactly these choices.
CANONICAL_CHOICES = {"capacity": "extend_analyst", "trial": "expire"}

START = ch12.END                        # Week 46, Monday 11:20
END = at(49, 1, 11, 20)                 # after the Week 49 Monday read; before its review
WEEKS = (46, 47, 48)
RID = ch12.RID
ANALYST = ch12.ANALYST
REVIEW_TIME = ch12.REVIEW_TIME          # Mondays 11:30
PLAN = dict(review.PLANNED)             # the March plan: teodor 255, hana 480

# ----- Week 46: the flagging agreement and the capacity decision (assumed times) ---------
AGREEMENT_AT = at(46, 1, *REVIEW_TIME)
APPROVAL_AT = at(46, 1, 12, 0)          # Edmund's answer, or the users' agreement
IMPLEMENT_AT = at(46, 1, 12, 15)        # the allocation or removal that follows
ANJALI_AT = at(46, 2, 9, 0)
RESPONSIBILITIES = (
    "Responsibility: maud owns the arrangement at Harrowmere: her project office flags the "
    "planning-agent recommendations that need Kellbrook's view",
    "Responsibility: edmund confirms the agreement and the client's responsibilities",
    f"Responsibility: teodor reviews each flagged recommendation "
    f"({economics.FLAG_REVIEW_MINUTES} min each, Chapter 10's sensitivity)",
    "Responsibility: frances monitors the workload and whether the arrangement works")
# A stated, modest fictional assumption: one recommendation is flagged in Week 47, none in
# Weeks 46 and 48. A week with none flagged is recorded as an absence, never as nothing needed.
FLAGGED = {47: 1}
FLAG_AT, FLAG_REVIEW_AT = (2, 9, 30), (3, 11, 0)
FLAG_TEXT = ("Flagged for Kellbrook's view: a planning-agent recommendation on carrier "
             "allocation at Depot 3 (Harrowmere's project office, under the arrangement "
             "agreed in Week 46)")
# Option figures (assumptions): minutes at the record's own paces
EXTEND = {"minutes": 2 * ch6.TEODOR_MINUTES, "days": (1, 2), "k": 2}     # 42 a week
REMOVED_K = 2                           # the 14:40 request, the brief Teodor checks
REMOVED_RETURN_K = 1                    # one brief a week still returned (rate unchanged)
MAILBOX = {"minutes": 50, "per_day": 25, "days": 2}   # Chapter 1's log: 25 a day on average
BOUND_END = 50                          # with Teodor's development plan review
PAUSE_UNTIL = 50

# ----- Week 48: the posting trial ---------------------------------------------------------
# What the expiry record says would justify a new trial, and how one would be decided.
NEW_TRIAL_WOULD_NEED = (
    "A new trial would need: a measure of when Harrowmere uses a posted status, and evidence "
    "that an earlier status changes what Harrowmere does")
NEW_TRIAL_ROUTE = ("A new trial is a new widening: it goes through the full authority review "
                   "(evidence for the new responsibility, re-test, Maud's authorization, the "
                   "owner's activation)")
TRIAL_REVIEW_AT, TRIAL_REVIEW_MINUTES = at(48, 2, 10, 0), 30
TRIAL_DECISION_AT = at(48, 2, 10, 30)
MANDATE_REVIEW_AT = at(48, 2, 14, 0)
CLIENT_AT, CLIENT_MINUTES = at(48, 3, 10, 0), ch12.CLIENT_MINUTES   # 15
RENEW_AT = at(48, 4, 10, 0)
RENEW_TO = 52
NEXT_MANDATE_REVIEW = 52
REPORT_AT = at(49, 1, 11, 15)

# ----- Usage (MAW-D83): fictional counts per task, from Week 46 -----------------------------
# tokens in, tokens out, tool calls, for one attempt; a retry repeats half the tokens.
USAGE_PROFILE = {"draft_brief": (21000, 2800, 9), "analyze": (64000, 3600, 24),
                 "publish_internal_summary": (52000, 7800, 14),
                 "draft_summary": (52000, 7800, 14),
                 authority.POST_TASK: (6400, 900, 3), "read_records": (30000, 1200, 6)}
REFUSED_PROFILE = (2400, 300, 1)        # a refused request: the proposal only
OTHER_PROFILE = (5000, 500, 2)
RETRY_EVERY = 9                         # every ninth request needs one retry (fictional)

PEOPLE = ("teodor", "hana", ANALYST, "frances", "platform", "edmund")


def assumptions(choices=None):
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    return {
        "continues_from": describe(START) + " (canonical end of Chapter 12, hash 7f625c24f1cf)",
        "runs_to": describe(END),
        "storyline": ("canonical" if c == CANONICAL_CHOICES else "alternative")
                     + f": canonical choices {CANONICAL_CHOICES}",
        "usage_from": describe(economics.USAGE_FROM) + "; earlier usage unknown",
        "usage_profile": {k: list(v) for k, v in sorted(USAGE_PROFILE.items())},
        "usage_retries": f"every {RETRY_EVERY}th request one retry, half its tokens again",
        "unit_prices": {"per_million_in": str(economics.PRICE_PER_MILLION_TOKENS_IN),
                        "per_million_out": str(economics.PRICE_PER_MILLION_TOKENS_OUT),
                        "per_tool_call": str(economics.PRICE_PER_TOOL_CALL)},
        "platform_fee_per_week": str(economics.PLATFORM_FEE_PER_WEEK),
        "loaded_rate_per_hour": str(economics.LOADED_RATE_PER_HOUR),
        "flagged": "One recommendation flagged in Week 47 (Tuesday 09:30), reviewed by Teodor "
                   "on Wednesday at 11:00 in 15 min; none in Weeks 46 and 48",
        "watch_reports": "Weeks 46 to 48 assumed quiet: no condition met",
        "extend_analyst": f"{EXTEND['minutes']} min a week: the 14:40 brief's first review on "
                          "Mondays and Tuesdays, at Teodor's pace (21 min); Edmund approves",
        "remove_work": "The 14:40 request stops; Hana (who allocates requests) and Edmund agree; "
                       "one brief a week is still returned at first review (the Wednesday "
                       "13:50 brief, first reviewed by the analyst) and Teodor keeps the "
                       "Thursday correction",
        "change_plan": f"Mailbox sorting on two days ({MAILBOX['minutes']} min at the logged "
                       "average of 25 a day) moves to the research desk; Edmund approves; not "
                       "logged in the record (carried work never was)",
        "accept_bounded": f"To Week {BOUND_END}, measured at each weekly review",
        "pause_development": f"The practice brief pauses to Week {PAUSE_UNTIL}; Frances takes "
                             "the watch at Teodor's 45 min",
        "intervention": "If the dated check finds Chapter 11's condition met, Frances takes the "
                        "watch for that week (as the condition says), and her minutes count",
        "trial_review": f"Frances, {TRIAL_REVIEW_MINUTES} min, {describe(TRIAL_REVIEW_AT)}; "
                        f"mandate review {describe(MANDATE_REVIEW_AT)}, 30 min",
        "client": f"Edmund {CLIENT_MINUTES} min with Maud, {describe(CLIENT_AT)}",
        "capacity": c["capacity"], "trial": c["trial"],
    }


# ----- Usage: logged for every request from Week 46 ----------------------------------------

def _usage(wf):
    done = wf.ch13["usage_logged"]
    for rid_ in sorted(wf.requests):
        r = wf.requests[rid_]
        if rid_ in done or r.submitted_at < economics.USAGE_FROM:
            continue
        refused = rid_ not in wf.executed
        t_in, t_out, tools = (REFUSED_PROFILE if refused else
                              USAGE_PROFILE.get(r.task, OTHER_PROFILE))
        retries = 1 if int(rid_[1:]) % RETRY_EVERY == 0 and not refused else 0
        economics.log_usage(wf, rid_, t_in + retries * t_in // 2, t_out + retries * t_out // 2,
                            retries, tools + retries * tools // 2)
        done.add(rid_)


def _w(fn):
    """Each action, then the usage of any request it made; later actions likewise."""
    def run(wf):
        out = fn(wf)
        _usage(wf)
        if isinstance(out, list):
            return [(t, _w(f)) for t, f in out]
        return out
    return run


# ----- The ordinary week, with each option's changes ---------------------------------------

def _decisions(wf, kind, subject=None):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == kind and (subject is None or d.subject == subject)]


def _extended(wf, week):
    return any(review.in_effect(d, week) for d in
               _decisions(wf, "capacity_allocation", "third_afternoon_check_early_week"))


def _removed(wf):
    return bool(_decisions(wf, "work_removed", "gleaner_briefs"))


def _checker(wf, week, day, k):
    if k == EXTEND["k"] and day in EXTEND["days"] and _extended(wf, week):
        return ANALYST, at(week, day, *ch9.TEODOR_FROM) + ch6.TEODOR_MINUTES * k
    return ch12._checker(wf, week, day, k)


def _brief(wf, week, day, k):
    if k == REMOVED_K and _removed(wf):
        return []
    key = ch6.brief_key(week, day, k)
    ch6._draft(wf, None)
    who, start = _checker(wf, week, day, k)
    minutes = {"hana": ch6.HANA_MINUTES, ANALYST: ch12.ANALYST_PACE}.get(who, ch6.TEODOR_MINUTES)
    returned = day == 3 and k == (REMOVED_RETURN_K if _removed(wf) else ch9.RETURNED)
    fixer = "teodor" if _removed(wf) else who
    later = [(start, lambda wf: ch9._check(wf, who, key, minutes, returned))]
    if returned:
        nwd = ch6._next_day(week, day)
        later.append((max(at(*nwd, 10, 0), start + minutes), lambda wf: ch12._effort(
            wf, fixer, key, "gleaner", "rework", ch9.REWORK, "corrected and re-reviewed")))
    return later


def watch_holder(wf, week):
    """Who carries the reopening watch in a week. It never stops (C13-04): if Teodor does not
    carry it, someone named does, and their minutes are counted."""
    if wf.ch13["choices"]["capacity"] == "pause_development" or week in wf.ch13["intervention"]:
        return "frances"
    return "teodor"


def _watch(wf, week):
    rid_ = policy.submit(wf, "gleaner", "analyze", "assigned_engagement", "0")
    policy.execute(wf, rid_)
    return [(at(week, *ch12.WATCH_AT), lambda wf: _report(wf, week, rid_))]


def _report(wf, week, gathered):
    who = watch_holder(wf, week)
    wf.ch13["watch"][week] = who
    if who == "teodor":
        return ch12._report(wf, week, gathered)
    ch12._effort(wf, who, gathered, "gleaner", "verification", ch12.WATCH_MINUTES,
                 "reopening watch: first review of Gleaner's gathering and weekly report "
                 "(Frances, in Teodor's place)")
    text, _ = ch12.QUIET
    record_decision(wf, "reopening_watch_report", "Depot 7 reopening conditions", text,
                    ch12.BOUNDARY, who, [f"Week {week}", f"Gathered by Gleaner: {gathered}",
                                         "Written by Frances in Teodor's place: the watch is an "
                                         "operational responsibility and does not stop "
                                         "(C13-04)", "Frances decides whether to reopen "
                                         "Kellbrook's advice; Maud keeps the network decision"])
    return []


def _brief_review(wf, week):
    if wf.ch13["choices"]["capacity"] == "pause_development":
        return
    ch12._brief_review(wf, week)


def _flag(wf, week):
    for _ in range(FLAGGED.get(week, 0)):
        wf.record("issue_raised", "maud", economics.CLIENT_AGENT, raised_by="maud",
                  about=FLAG_TEXT)


def _flag_review(wf, week):
    for _ in range(FLAGGED.get(week, 0)):
        ch12._effort(wf, "teodor", economics.CLIENT_AGENT, economics.CLIENT_AGENT,
                     "verification", economics.FLAG_REVIEW_MINUTES,
                     "flagged recommendation reviewed under the flagging arrangement")
        record_decision(wf, "flagged_review", economics.CLIENT_AGENT,
                        "Kellbrook's view on the flagged Depot 3 carrier recommendation, "
                        "to Frances", "Teodor reviews flagged recommendations (the Week 46 "
                        "arrangement)", "teodor",
                        [f"Week {week}", "A recommendation to Frances, not a decision",
                         "Maud keeps the decision on Harrowmere's network"])


# ----- Week 46: the review -----------------------------------------------------------------

def _agreement(wf):
    req = ch12.flagging_request(wf)
    a = record_decision(
        wf, "client_agreement", "flagging",
        "Harrowmere will flag the planning-agent recommendations that need Kellbrook's view",
        "Edmund raised the request directly with Maud at the Week 46 review; she agreed",
        "maud", [f"Answers request {req.decision_id}", "Recorded by: edmund"]
        + list(RESPONSIBILITIES))
    c = record_decision(
        wf, "client_agreement_confirmed", "flagging",
        f"Agreement {a.decision_id} confirmed, with the client's responsibilities",
        "Edmund confirms the agreement and the client's responsibilities", "edmund",
        [f"Confirms {a.decision_id}", "Harrowmere's project office flags; Maud owns the "
         "arrangement; Kellbrook cannot flag on Harrowmere's behalf"])
    return a.decision_id, c.decision_id


def _flagging_item(wf, agreement, confirmed):
    req = ch12.flagging_request(wf)
    row = [r for r in review.obligations(wf, 46) if r["id"] == req.decision_id][0]
    return {"kind": "deferred_decision", "subject": "flagging arrangement", "owner": "frances",
            "due_week": 47,
            "choice": "Confirm at each weekly review that the flagging arrangement is "
                      "operating: what Harrowmere flagged, Teodor's minutes, and whether it "
                      "works",
            "rationale": "The request closes only after the agreement is recorded; an "
                         "agreement is not yet an arrangement that works",
            "evidence": [f"Agreement recorded: {agreement} (Maud, recorded by Edmund); "
                         f"confirmed: {confirmed} (Edmund)"] + list(RESPONSIBILITIES) + [
                f"Request {req.decision_id}: due Week {row['original_due_week']}, "
                f"{row['age_weeks']} weeks overdue, carried {row['times_carried_total']} "
                "times, escalated; closed now that the agreement is on the record",
                "Not established: whether the arrangement works; no recommendation has been "
                "flagged under it yet",
                "Measured from Week 46: flagged items and Teodor's minutes on them; the 811 "
                "and 280 baselines assumed no flagged items and are not changed"],
            "closes": [req.decision_id]}


def _history_line(wf):
    row = [r for r in review.obligations(wf, 46) if r["id"] == "D035-F"][0]
    moves = ", ".join(f"to Week {x['to_week']} ({x['by']})" for x in row["deferrals"])
    return (f"Decides D035-F at its due week, Week 46: first due Week "
            f"{row['original_due_week']}, rescheduled {len(row['deferrals'])} times ({moves}), "
            f"{row['age_weeks']} weeks since its first date, carried "
            f"{row['times_carried_total']} in all; not deferred again")


def _measured_lines(wf, week):
    m = {p: ch12.week_line(wf, p, week) for p in ("hana", "teodor", ANALYST)}
    return [f"Measured Week {week} ({review.window_text(*review.window(week))}): hana "
            f"{m['hana']} of 480, teodor {m['teodor']} of 255 ({m['teodor'] - 255} over), "
            f"analysts {m[ANALYST]} (transferred, not eliminated); Hana and Teodor "
            f"{m['hana'] + m['teodor']} of 735; with the analyst "
            f"{m['hana'] + m['teodor'] + m[ANALYST]} of 840"]


def capacity_item(wf, option):
    common = [_history_line(wf)] + _measured_lines(wf, 45) + [
        "All five options costed before deciding (Chapter 13 laboratory): " +
        ", ".join(CAPACITY_OPTIONS),
        "The follow-up D035-F closes only when a measured week is within plan (C09-01)"]
    spec = {
        "extend_analyst": {
            "choice": CAPACITY_OPTIONS["extend_analyst"] + f": {EXTEND['minutes']} min a week "
                      "from Week 46, if Edmund approves",
            "rationale": "Teodor's 25 over is checking; checking can move, and the desk is the "
                         "only capacity not already full. It is transferred, not removed",
            "evidence": ["Implemented by an allocation after Edmund's answer",
                         f"Cost: the research desk does {EXTEND['minutes']} min a week less of "
                         "its own work; what that work was worth is not measured"]},
        "remove_work": {
            "choice": CAPACITY_OPTIONS["remove_work"] + ", from Week 46",
            "rationale": "The work itself is examined first: a brief nobody needs should not "
                         "be checked at all",
            "evidence": ["Implemented after Hana (who allocates requests) and Edmund agree",
                         "Business consequence: five fewer briefs a week; what the requesters "
                         "go without is not measured"]},
        "change_plan": {
            "choice": CAPACITY_OPTIONS["change_plan"] + ", if Edmund approves",
            "rationale": "Teodor's plan was set in March, before the watch and the analyst's "
                         "check; the plan, not only the load, can be wrong",
            "evidence": ["Implemented by Edmund's plan change",
                         "The follow-up is judged against the effective approved plan read "
                         "from this plan change (305); the 280 intervention threshold stays "
                         "its own control"]},
        "accept_bounded": {
            "kind": "deferred_decision", "subject": "accepted overload", "due_week": 47,
            "choice": f"Accept Teodor's overload to Week {BOUND_END}, measured at each weekly "
                      "review; it ends with his development plan review",
            "rationale": "A bounded acceptance with a date and a measure; not a solution",
            "evidence": [f"Bound: to Week {BOUND_END}",
                         "Not a solution: the overload stays and D035-F stays open while it "
                         "does"]},
        "pause_development": {
            "choice": CAPACITY_OPTIONS["pause_development"] + f", to Week {PAUSE_UNTIL}",
            "rationale": "The cheapest in Teodor's minutes; it costs his development, and the "
                         "watch cannot simply stop",
            "evidence": [economics.time_line("transferred", "the Depot 7 reopening watch "
                                             "(first review of Gleaner's gathering and the "
                                             "report)", "teodor", ch12.WATCH_MINUTES, 46,
                                             to="frances"),
                         economics.time_line("removed", "the practice brief and its Friday "
                                             "review, paused (development, not agent work)",
                                             "teodor", ch12.BRIEF_REVIEW_MINUTES, 46),
                         economics.time_line("removed", "reviewing the practice brief, paused",
                                             "frances", ch12.BRIEF_REVIEW_MINUTES, 46),
                         "Development cost, named: Teodor stops the real work his plan rests "
                         "on and his reviewed brief until Week 50",
                         "The watch is operational (C13-04): Frances carries it; her minutes "
                         "are counted"]},
    }[option]
    return {"kind": spec.get("kind", "review_decision"), "subject": spec.get("subject",
                                                                             "capacity"),
            "owner": "frances", "due_week": spec.get("due_week", 46), "choice": spec["choice"],
            "rationale": spec["rationale"], "evidence": common + spec["evidence"]}


def _extend_answer(wf):
    review.record_owned(wf, {
        "kind": "request_answer", "subject": wf.ch13["capacity_decision"], "owner": "frances",
        "due_week": 46,
        "choice": f"Approved: {EXTEND['minutes']} more minutes a week of analyst time from Week "
                  "46, from the research desk's existing hours",
        "rationale": "Capacity from outside the team, not a move between two people who are "
                     "already full",
        "evidence": [f"Approved: +{EXTEND['minutes']} min a week from Week 46",
                     f"Not free: the research desk does {EXTEND['minutes']} min a week less of "
                     "its own work, a cost outside Frances's team that Edmund accepts"]},
        "edmund")


def _extend_allocation(wf):
    record_decision(
        wf, "capacity_allocation", "third_afternoon_check_early_week",
        "First review of Gleaner's third afternoon brief (requested 14:40) on Mondays and "
        "Tuesdays: teodor to analysts", "Edmund's approval; the check that moves first is the "
        "one Teodor gives", "frances",
        [f"teodor -{EXTEND['minutes']} min a week", f"analysts +{EXTEND['minutes']} min a week",
         "From Week 46", f"Assumption: the analyst works at Teodor's pace, "
         f"{ch12.ANALYST_PACE} min a first review; not measured"],
        "Measured weekly; Teodor's line is read at each review")


def _remove_agreements(wf):
    a = record_decision(wf, "work_agreement", "gleaner_briefs",
                        "Agreed: the 14:40 brief request stops from Week 46",
                        "Hana allocates the requests and knows who uses each brief", "hana",
                        ["Five fewer briefs a week; requests that would have gone to the 14:40 "
                         "slot are refused or wait"])
    b = record_decision(wf, "work_agreement", "gleaner_briefs",
                        "Agreed: five fewer briefs a week, and the consequence for the client "
                        "work", "Edmund answers for the client work", "edmund",
                        ["What the requesters go without is not measured"])
    return a.decision_id, b.decision_id


def _remove(wf, agreements):
    record_decision(
        wf, "work_removed", "gleaner_briefs", "Gleaner's 14:40 brief request stops from Week 46",
        "By recorded agreement with the people who use the briefs", "frances",
        [economics.time_line("removed", "the 14:40 brief and its first review", "teodor",
                             5 * ch6.TEODOR_MINUTES, 46),
         "Removed: 5 briefs a week (requested 14:40); 25 a week remain",
         "Business consequence: five fewer briefs a week; what the requesters go without is "
         "not measured",
         "Kept: one brief a week is still assumed returned at first review (the rate is "
         "unchanged); Teodor keeps the Thursday correction",
         "Agreed: " + ", ".join(agreements), "From Week 46"])


def _plan_change(wf):
    record_decision(
        wf, "plan_change", "teodor",
        f"Teodor's approved plan for agent work rises from 255 to {255 + MAILBOX['minutes']} "
        "minutes a week from Week 46: the engagement mailbox on Mondays and Tuesdays moves to "
        "the research desk", "His March plan was set before the watch and the analyst's "
        "check; Edmund approves the carried work's move", "edmund",
        [economics.time_line("transferred", "engagement mailbox sorting, Mondays and Tuesdays "
                             "(carried work, not agent work)", "teodor", MAILBOX["minutes"],
                             46, to="analysts"),
         f"Plan: teodor {255 + MAILBOX['minutes']} min a week of agent work from Week 46 (was "
         "255)",
         f"Not measured: carried work is not logged in the record; "
         f"{MAILBOX['minutes']} min is two days at the logged average of "
         f"{MAILBOX['per_day']} a day",
         f"Not free: the research desk does {MAILBOX['minutes']} min a week less of its own "
         "work"])


def plan_line(wf, person, week):
    """A person's approved line for agent work in a week: the March plan, changed only by a
    recorded plan change."""
    line = PLAN.get(person)
    for d in _decisions(wf, "plan_change", person):
        if economics.week_of(d.decided_at) <= week:
            for x in d.evidence:
                if x.startswith(f"Plan: {person} "):
                    line = int(x.split()[2])
    return line


def over_effective_plan(wf, week):
    """C13-08 (MAW-D105): who in the team is over the effective approved plan on the latest full
    measured week before the week given. The measured minutes are the weekly review's own
    (review.measured, recurring); the plan line is read from any recorded plan change
    (plan_line), not from the March plan that review.over_plan keeps. The 280 intervention
    threshold is a separate control (ch12.condition_test) and is not read here."""
    weeks = [w for w in range(review.FIRST_FULL_WEEK, week)
             if review.measured(wf, "hana", w) is not None]
    if not weeks:
        return review.over_plan(wf, week)
    last = weeks[-1]
    return [p for p in review.TEAM
            if review.measured(wf, p, last)["recurring"] > plan_line(wf, p, last)]


def _close_on_effective_plan(wf, week):
    """C13-08: the follow-up closes against the effective approved plan. The weekly review's
    closing check (review.record_owned) reads the March plan and is locked, so the closure is
    recorded here, by Frances, as an ordinary review decision that names its evidence, and the
    week's review then lists it as decided."""
    last = week - 1
    change = _decisions(wf, "plan_change", "teodor")[-1]
    measured = {p: review.measured(wf, p, last)["recurring"] for p in review.TEAM}
    d = record_decision(
        wf, "review_decision", "capacity",
        f"Capacity follow-up D035-F closed: Week {last} measured within the effective approved "
        "plan", "The decision of the Week 46 review, read on its first measured week against "
        "the plan Edmund approved", "frances",
        _measured_lines(wf, last) + [
            f"Effective approved plan, Week {last}: teodor {plan_line(wf, 'teodor', last)} "
            f"(plan change {change.decision_id}), hana {plan_line(wf, 'hana', last)}; measured "
            f"teodor {measured['teodor']}, hana {measured['hana']}: within plan",
            "Read in Chapter 13 (C13-08): the weekly review's own check keeps the March plan "
            "(255), so this closure is recorded here with its evidence",
            "The 280 intervention threshold is its own control: it is tested at every review "
            "whatever the plan",
            f"Decided: {wf.ch13['capacity_decision']} ({wf.ch13['choices']['capacity']})",
            "Closes D035-F"],
        f"Owner frances; due Week {week}")
    return d.decision_id


def _review46(wf):
    a, c = _agreement(wf)
    option = wf.ch13["choices"]["capacity"]
    items = [ch12.condition_test(wf, 46), _flagging_item(wf, a, c), capacity_item(wf, option)]
    _, made = review.record_review(wf, 46, items, by="person")
    wf.ch12["condition_tests"].append(made[0].decision_id)
    wf.ch13.update(agreement=a, confirmed=c, arrangement_check=made[1].decision_id,
                   capacity_decision=made[2].decision_id)
    if option == "accept_bounded":
        wf.ch13["bound_check"] = made[2].decision_id
    if option == "extend_analyst":
        return [(APPROVAL_AT, _extend_answer), (IMPLEMENT_AT, _extend_allocation)]
    if option == "remove_work":
        return [(APPROVAL_AT, lambda wf: _remove(wf, _remove_agreements(wf)))]
    if option == "change_plan":
        return [(APPROVAL_AT, _plan_change)]
    return []


def _anjali(wf):
    add_person(wf, "anjali", "Anjali Nandakumar", "Chief executive", 45, 40)
    wf.record("issue_raised", "anjali", "economics", raised_by="anjali",
              about="Before the platform is offered to other teams: what has the year really "
                    "been worth? One number for the board")


# ----- Weeks 47 and 48: the reviews --------------------------------------------------------

def _arrangement_test(wf, week):
    cid, last = wf.ch13["arrangement_check"], week - 1
    f = economics.flagged(wf, last)
    lines = [f"Flagged recommendations received in Week {last}: {f['received']}",
             f"Teodor's minutes reviewing them: {f['minutes']}"]
    if f["received"]:
        choice = (f"Flagging arrangement, Week {last}: {f['received']} flagged and reviewed; "
                  "it is operating; whether it catches everything is not established")
    else:
        choice = (f"Flagging arrangement, Week {last}: none flagged; whether it works is not "
                  "yet established")
        lines.append("Not established: that no recommendation needed Kellbrook's view; an "
                     "absence of flags is an absence, not evidence")
    return {"subject": "flagging arrangement", "owner": "frances", "due_week": week,
            "choice": choice, "rationale": f"The recurring check {cid}, at the weekly review",
            "evidence": lines + [f"Tests {cid}"], "defers": {cid: week + 1}}


def _condition_item(wf, week):
    item = ch12.condition_test(wf, week)
    if item["choice"].endswith(": met"):
        wf.ch13["intervention"].append(week)
        item["evidence"] = item["evidence"] + [
            f"Intervention applied, as Chapter 11's condition says: Frances takes the "
            f"reopening watch for Week {week}; it is operational and does not stop (C13-04); "
            "her minutes are counted",
            economics.time_line("transferred", f"the Depot 7 reopening watch, for Week {week}",
                                "teodor", ch12.WATCH_MINUTES, week, to="frances")]
    return item


def _bound_test(wf, week):
    bid, last = wf.ch13["bound_check"], week - 1
    n = ch12.week_line(wf, "teodor", last)
    return {"subject": "accepted overload", "owner": "frances", "due_week": week,
            "choice": f"Accepted overload measured on Week {last}: teodor {n} of 255 "
                      f"({n - 255} over); bound Week {BOUND_END}",
            "rationale": "The bound set at the Week 46 review, measured weekly",
            "evidence": _measured_lines(wf, last) + [f"Tests {bid}"],
            "defers": {bid: week + 1}}


def _close_follow_up(wf, week):
    last = week - 1
    return {"subject": "capacity", "owner": "frances", "due_week": week,
            "choice": f"Capacity follow-up D035-F closed: Week {last} measured within plan",
            "rationale": "The decision of the Week 46 review, read on its first measured week",
            "evidence": _measured_lines(wf, last) + [
                f"Decided: {wf.ch13['capacity_decision']} "
                f"({wf.ch13['choices']['capacity']})"],
            "closes": ["D035-F"]}


def _follow_up_open(wf, week):
    return any(r["id"] == "D035-F" for r in review.obligations(wf, week))


def _review(wf, week):
    items = [_condition_item(wf, week), _arrangement_test(wf, week)]
    open_ = _follow_up_open(wf, week)
    if open_ and not review.over_plan(wf, week):
        items.append(_close_follow_up(wf, week))
    elif open_ and not over_effective_plan(wf, week):
        items.append({"decision_id": _close_on_effective_plan(wf, week)})
    elif wf.ch13.get("bound_check"):
        items.append(_bound_test(wf, week))
    _, made = review.record_review(wf, week, items, by="person")
    wf.ch12["condition_tests"].append(made[0].decision_id)
    for d in made[2:]:
        if d.choice.startswith("Capacity follow-up D035-F closed"):
            wf.ch13["follow_up_closed"] = d.decision_id


# ----- Week 48: the posting trial ----------------------------------------------------------

def _trial_review(wf):
    ch12._effort(wf, "frances", "plumbline", "plumbline", "administration",
                 TRIAL_REVIEW_MINUTES, f"trial review {RID}")
    d = authority.review_trial(wf, RID, "frances", "The trial's review, due in Week 48, held "
                               "before any decision on its expiry")
    wf.ch13["trial_review"] = d.decision_id


def _trial_decision(wf):
    t = wf.ch13["choices"]["trial"]
    if t == "expire":
        d = record_decision(wf, "trial_outcome", RID, "The trial expires at the end of Week 48; "
                            "it is not renewed", "Posting saved no reading time; what it buys "
                            "is speed to the client, which nobody has measured", "frances",
                            [f"Rests on trial review: {wf.ch13['trial_review']}",
                             "Expiry: end of Week 48", "Posting authority removed from the "
                             "mandate at its Week 48 review", NEW_TRIAL_WOULD_NEED,
                             NEW_TRIAL_ROUTE])
        wf.ch13["trial_decision"] = d.decision_id
    elif t == "narrow":
        d = authority.decide(wf, RID, "narrow", "frances", "Narrowed at the trial review: Hana "
                             "reviews and publishes every summary")
        wf.ch13["trial_decision"] = d.decision_id


def _mandate_review(wf):
    ch12._effort(wf, "frances", "plumbline", "plumbline", "administration",
                 ch9.MANDATE_REVIEW_MINUTES, "mandate review")
    t = wf.ch13["choices"]["trial"]
    ev = [f"Mandate version {wf.agents['plumbline'].mandate_version}, review Week 48",
          f"Trial review {wf.ch13['trial_review']}", f"Trial choice: {t}"]
    if t == "renew":
        review.review_mandate(wf, "plumbline", "confirm", "frances", "The trial is reviewed "
                              "and renewal is sought on its rules", ev, NEXT_MANDATE_REVIEW)
        return
    m = wf.mandate("plumbline")
    portal = authority.scope(ch12.ELIGIBLE[0])
    review.review_mandate(wf, "plumbline", "amend", "frances", "The posting authority ends with "
                          "the trial; the mandate narrows to what Plumbline still does", ev,
                          NEXT_MANDATE_REVIEW, amendments={
                              "permitted_tasks": sorted(m.permitted_tasks - {authority.POST_TASK}),
                              "permitted_data": sorted(m.permitted_data - {portal})})


def _client(wf):
    t = wf.ch13["choices"]["trial"]
    ch12._effort(wf, "edmund", "plumbline", "plumbline", "administration", CLIENT_MINUTES,
                 "asks Maud to continue automated publication" if t == "renew" else
                 "tells Maud that posting stops after Week 48")
    if t == "renew":
        authority.authorize_client(
            wf, RID, "maud", "edmund", f"Automated publication of Plumbline's weekly summary to "
            f"Harrowmere's portal for {', '.join(ch12.ELIGIBLE)}, Weeks 49 to {RENEW_TO}, "
            "excluding steering-pack milestones and contracted commitments; Harrowmere is told "
            "what is automated", through_week=RENEW_TO)
    else:
        authority.tell_client(wf, RID, "edmund", "Maud told: posting to the portal stops after "
                              "Week 48; Customer service and returns statuses reach Harrowmere "
                              "after Hana's read, as the other workstreams do")


def _renew(wf):
    if wf.ch13["choices"]["trial"] != "renew":
        return
    d = authority.renew(wf, RID, "frances", RENEW_TO, "Renewed on its own review, with every "
                        "exception resolved and Maud's continued authorization; Hana still reads "
                        "every posted status")
    wf.ch13["trial_decision"] = d.decision_id


def _report_to_anjali(wf):
    lines = economics.report_lines(wf, year_weeks(wf), list(WEEKS))
    d = record_decision(wf, "economics_report", "anjali", "Four lines, not one number",
                        "Anjali asked what the year was worth in one number; each of the four "
                        "claims needs its own evidence, and none is the sum of the others",
                        "frances", lines + [f"Capacity decision: {wf.ch13['capacity_decision']}",
                                            f"Trial: {wf.ch13['choices']['trial']}"])
    wf.ch13["report"] = d.decision_id


def year_weeks(wf):
    return economics.recorded_weeks(wf, 48)


# ----- The agenda --------------------------------------------------------------------------

def _agenda(c):
    agenda = []
    add = lambda t, fn: agenda.append((t, _w(fn)))
    for week in WEEKS:
        for day in range(1, 6):
            for k, (h, m) in enumerate(ch6.REQUEST_TIMES):
                add(at(week, day, h, m), lambda wf, a=(week, day, k): _brief(wf, *a))
        ch12._plumbline_week(add, week)
        add(at(week, 5, 15, 0), lambda wf: ch12._effort(wf, "platform", "gleaner", "gleaner",
                                                         "administration", ch6.ADMIN["gleaner"],
                                                         "logs and test pack"))
        add(at(week, 5, 16, 0), lambda wf: ch12._effort(wf, "platform", "plumbline",
                                                         "plumbline", "administration",
                                                         ch6.ADMIN["plumbline"],
                                                         "logs and test pack"))
        add(at(week, 1, 12, 15), lambda wf: ch12._effort(wf, "hana", "gleaner", "gleaner",
                                                          "coordination", 20,
                                                          "allocating requests"))
        if week > 46:
            add(at(week, *ch12.NOTICE_AT), lambda wf, w=week: ch12._notice(wf, w))
            add(at(week, 1, *REVIEW_TIME), lambda wf, w=week: _review(wf, w))
        add(at(week, *ch12.WATCH_GATHER), lambda wf, w=week: _watch(wf, w))
        add(at(week, *ch12.BRIEF_REVIEW), lambda wf, w=week: _brief_review(wf, w))
        add(at(week, *FLAG_AT), lambda wf, w=week: _flag(wf, w))
        add(at(week, *FLAG_REVIEW_AT), lambda wf, w=week: _flag_review(wf, w))
    add(at(49, *ch12.NOTICE_AT), lambda wf: ch12._notice(wf, 49))
    add(AGREEMENT_AT, _review46)
    add(ANJALI_AT, _anjali)
    add(TRIAL_REVIEW_AT, _trial_review)
    add(TRIAL_DECISION_AT, _trial_decision)
    add(MANDATE_REVIEW_AT, _mandate_review)
    add(CLIENT_AT, _client)
    add(RENEW_AT, _renew)
    add(REPORT_AT, _report_to_anjali)
    return agenda


def _check(c):
    c = dict(CANONICAL_CHOICES, **(c or {}))
    if set(c) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(c) - set(CANONICAL_CHOICES))}")
    for key, opts in (("capacity", CAPACITY_OPTIONS), ("trial", TRIAL_OPTIONS)):
        if c[key] not in opts:
            raise ValueError(f"Unknown {key} choice: {c[key]!r}")
    return c


def run_chapter13(choices=None):
    """Weeks 46 (from Monday 11:20) to 48, and Week 49 to Monday 11:20, from the canonical end
    of Chapter 12, not rebuilt."""
    c = _check(choices)
    wf = ch12.run_chapter12()
    wf.storyline = "canonical" if c == CANONICAL_CHOICES else "alternative"
    wf.ch13 = {"choices": c, "start_events": len(wf.log), "usage_logged": set(),
               "intervention": [], "watch": {}, "capacity_decision": "", "agreement": "",
               "confirmed": "", "arrangement_check": "", "bound_check": "",
               "follow_up_closed": "", "trial_review": "", "trial_decision": "", "report": ""}
    ch6._run(wf, _agenda(c))
    wf.clock.set(END)
    return wf


def log_hash(wf):
    return ch12.log_hash(wf)


# ----- Figures for the author's decision tables --------------------------------------------

def _dev(wf, person, week):
    lo, hi = review.window(week)
    return sum(e.minutes for e in wf.efforts if e.person_id == person and not e.agent_id
               and lo <= e.at < hi)


def _partial(wf, person, week, until):
    lo = review.window(week)[0]
    return sum(e.minutes for e in wf.efforts if e.person_id == person and e.agent_id
               and lo <= e.at < until)


def capacity_figures(wf):
    """Weeks 46 to 48, measured minutes of agent work by person (Monday to Monday), with
    each person's plan line, development time apart, and transfers the record cannot log."""
    rows = {p: {w: ch12.week_line(wf, p, w) for w in WEEKS} for p in PEOPLE}
    rows["client_agent_g02"] = {w: sum(e.minutes for e in wf.efforts if e.agent_id ==
                                       economics.CLIENT_AGENT and review.window(w)[0] <= e.at
                                       < review.window(w)[1]) for w in WEEKS}
    team = {w: rows["hana"][w] + rows["teodor"][w] for w in WEEKS}
    planned_transfers = [r for r in economics.where_time_went(wf) if r["decision"] and
                         r["decision"] in wf.decisions and
                         wf.decisions[r["decision"]].decided_at >= START and
                         r["evidence"] == economics.PLANNED and r["class"] == "transferred"
                         and wf.decisions[r["decision"]].kind == "plan_change"]
    unlogged = {w: sum(r["minutes_taken"] for r in planned_transfers if r["from_week"] <= w)
                for w in WEEKS}
    desk = {w: rows[ANALYST][w] + unlogged[w] for w in WEEKS}
    return {"rows": rows, "team": team,
            "with_analyst": {w: team[w] + rows[ANALYST][w] for w in WEEKS},
            "plan": {"teodor": {w: plan_line(wf, "teodor", w) for w in WEEKS},
                     "hana": PLAN["hana"], "team": 735, "with_analyst": 840},
            "over_plan": {w: {p: rows[p][w] - plan_line(wf, p, w) for p in ("teodor", "hana")
                              if rows[p][w] > plan_line(wf, p, w)} for w in WEEKS},
            "development_not_agent_work": {p: {w: _dev(wf, p, w) for w in WEEKS}
                                           for p in ("teodor", "frances")},
            "research_desk_unlogged_transfer": unlogged, "research_desk_total": desk,
            "week49_to_monday_1120": {p: _partial(wf, p, 49, END) for p in PEOPLE},
            "intervention_weeks": list(wf.ch13["intervention"]),
            "watch_by": dict(wf.ch13["watch"]),
            "label": "Fictional measurements generated by the Chapter 13 laboratory; minutes "
                     "of agent work, Monday 00:00 to the next Monday 00:00"}


def _cost(minutes):
    return economics.labour_cost(minutes)


def follow_up_state(wf):
    rows = [r for r in review.obligations(wf, 49, include_closed=True) if r["id"] == "D035-F"]
    r = rows[0]
    return {"open": r["open"], "closed_by": r.get("closed_with", "") if not r["open"] else "",
            "due_week": r["due_week"], "deferrals": len(r["deferrals"]),
            "times_carried": r["times_carried"], "escalated": r["escalated"],
            "raise_with": r["raise_with"] or ("nobody above the owner in the record"
                                              if r["escalated"] else ""),
            "age_weeks": r["age_weeks"]}


LEAVES_OPEN = {
    "extend_analyst": "Teodor within his 255 while the desk's extra 42 minutes last; the desk's "
                      "own work is reduced by that much, its value unmeasured; Hana stays at "
                      "her limit; the move is temporary unless Edmund keeps it",
    "remove_work": "Five fewer briefs a week for their users, a business consequence nobody "
                   "has measured; Teodor well under his plan; gross time saved as counted does "
                   "not fall (25 briefs still exceed the February volume of twelve)",
    "change_plan": "Teodor's measured load is unchanged (280 against a plan of 305); the "
                   "research desk carries 50 more minutes the record does not log; D035-F "
                   "closes against the effective plan of 305, while the 280 threshold still "
                   "applies on its own: one flagged item takes him over it",
    "accept_bounded": "Not a solution: Teodor stays over his plan to Week 50; one flagged item "
                      "takes him over 280 and meets Chapter 11's condition; D035-F stays open "
                      "and escalates with nobody above Frances in the record",
    "pause_development": "Teodor's development pauses (the watch and the brief) to Week 50; "
                         "Frances carries the watch, 45 minutes a week of agent work she did "
                         "not have; his plan review in Week 50 inherits the gap",
}


def outcome(choices=None):
    wf = run_chapter13(choices)
    c = wf.ch13["choices"]
    cap = capacity_figures(wf)
    s = authority.state(wf, RID)
    tail = [r for r in economics.where_time_went(wf) if r["decision"] in wf.decisions and
            wf.decisions[r["decision"]].decided_at >= START]
    weekly = {w: sum(cap["rows"][p][w] for p in PEOPLE) for w in WEEKS}
    return {"choices": c, "events": len(wf.log), "log_hash": log_hash(wf),
            "start_events": wf.ch13["start_events"], "capacity": cap,
            "people_minutes_by_week": weekly,
            "people_cost_by_week": {w: _cost(n) for w, n in weekly.items()},
            "people_cost_total": _cost(sum(weekly.values())),
            "time_moved": tail, "follow_up": follow_up_state(wf),
            "capacity_decision": wf.ch13["capacity_decision"],
            "leaves_open": LEAVES_OPEN[c["capacity"]],
            "open_at_end": [(r["id"], r["owner"], r["due_week"], r["escalated"])
                            for r in review.obligations(wf, 49)],
            "trial": trial_figures(wf), "plumbline": (wf.agents["plumbline"].status,
                                                      wf.agents["plumbline"].mandate_version),
            "audit": [f"{a}: {x}" for a in economics.AGENTS
                      for x in authority.audit(wf, a, since=wf.ch13["start_events"])],
            "economics": economics_figures(wf), "report": wf.decisions[wf.ch13["report"]].evidence,
            "gross_w46_48": economics.gross_time_saved(wf, list(WEEKS))["total"]["value"],
            "net_w46_48": economics.net_released_capacity(wf, list(WEEKS))["value"]["value"],
            "usage_gaps": economics.unlogged_requests(wf)}


def trial_figures(wf):
    s = authority.state(wf, RID)
    t = wf.ch13["choices"]["trial"]
    refused = [(r, why) for r, why in wf.refused if r in wf.requests and
               wf.requests[r].task == authority.POST_TASK and wf.requests[r].submitted_at >= START]
    one_off = {p: sum(e.minutes for e in wf.efforts if e.person_id == p and e.at >= at(48, 2)
                      and (e.note.startswith(f"trial review {RID}") or
                           e.note.startswith("asks Maud") or e.note.startswith("tells Maud")))
               for p in ("frances", "edmund")}
    hana_read = {w: sum(e.minutes for e in wf.efforts if e.person_id == "hana" and
                        e.agent_id == "plumbline" and review.window(w)[0] <= e.at <
                        min(review.window(w)[1], END) and
                        (e.note.startswith("evidence sample") or e.note.startswith("read after "
                                                                                    "posting")
                         or e.note.startswith("draft reviewed")))
                 for w in (46, 47, 48, 49)}
    after = [x for x in s["postings"] if x["time"] >= START]
    return {"choice": t, "postings_total": len(s["postings"]),
            "postings_from_week46": [(x["week"], describe(x["time"]), len(x["statuses"]))
                                     for x in after],
            "refused_postings_from_week46": refused, "expires": (authority.trial_end(s) if
                                                                 authority.widening_decision(s)
                                                                 else None),
            "hana_plumbline_read_minutes": hana_read,
            "one_off_minutes": one_off, "one_off_cost": _cost(sum(one_off.values())),
            "reached_client_wrong": ch12.reached_wrong(wf),
            "speed_to_client": "Not measured: posting puts five statuses in front of Harrowmere "
                               "at 06:05 on Monday, up to 325 minutes before Hana's read ends; "
                               "nobody has measured whether Harrowmere uses them sooner",
            "reading_saved": 0,
            "decision": wf.ch13["trial_decision"], "review": wf.ch13["trial_review"],
            "plumbline": (wf.agents["plumbline"].status, wf.agents["plumbline"].mandate_version)}


def economics_figures(wf):
    yw = year_weeks(wf)
    return {"year_weeks": yw,
            "four_measures": economics.four_measures(wf, yw),
            "operating_costs": economics.operating_costs(wf, list(WEEKS)),
            "cost_per_outcome": {a: economics.cost_per_accepted_outcome(wf, a, list(WEEKS),
                                                                         ch12.STATUSES)
                                 for a in economics.AGENTS},
            "cost_per_outcome_human_only_32_45": {
                a: economics.cost_per_accepted_outcome(wf, a, list(range(32, 46)), ch12.STATUSES)
                for a in economics.AGENTS},
            "shared": economics.shared_costs(wf, list(WEEKS)),
            "flagging": economics.flagging_economics(wf, list(WEEKS)),
            "where_time_went": economics.where_time_went(wf)}


def capacity_options(trial=None):
    """Every capacity option, with the trial at its canonical choice: minutes, costs, what
    moved and what each leaves open. No row is marked as the right one."""
    rows = []
    for option in CAPACITY_OPTIONS:
        o = outcome({"capacity": option, "trial": trial or CANONICAL_CHOICES["trial"]})
        cap = o["capacity"]
        rows.append({"option": option, "description": CAPACITY_OPTIONS[option],
                     "minutes": {p: cap["rows"][p] for p in PEOPLE},
                     "team": cap["team"], "with_analyst": cap["with_analyst"],
                     "teodor_plan": cap["plan"]["teodor"], "over_plan": cap["over_plan"],
                     "research_desk": cap["research_desk_total"],
                     "development": cap["development_not_agent_work"],
                     "client_agent": cap["rows"]["client_agent_g02"],
                     "people_minutes_by_week": o["people_minutes_by_week"],
                     "people_cost_by_week": o["people_cost_by_week"],
                     "people_cost_total": o["people_cost_total"],
                     "usage": o["economics"]["operating_costs"]["usage"]["value"],
                     "annualized": o["economics"]["operating_costs"][
                         "annualized_operating_cost"]["value"],
                     "gross_w46_48": o["gross_w46_48"],
                     "net_w46_48": o["net_w46_48"],
                     "time_moved": [(r["class"], r["what"], r["from"], r["to"],
                                     r["minutes_given"], r["minutes_taken"], r["decision"])
                                    for r in o["time_moved"]],
                     "follow_up": o["follow_up"], "intervention": cap["intervention_weeks"],
                     "watch_by": cap["watch_by"], "leaves_open": o["leaves_open"],
                     "log_hash": o["log_hash"]})
    return rows


def trial_options(capacity=None):
    rows = []
    for option in TRIAL_OPTIONS:
        o = outcome({"capacity": capacity or CANONICAL_CHOICES["capacity"], "trial": option})
        t = o["trial"]
        e = o["economics"]["cost_per_outcome"]["plumbline"]
        rows.append({"option": option, "description": TRIAL_OPTIONS[option],
                     "hana_read": t["hana_plumbline_read_minutes"],
                     "hana_week48": o["capacity"]["rows"]["hana"][48],
                     "postings_from_week46": t["postings_from_week46"],
                     "refused": len(t["refused_postings_from_week46"]),
                     "expires": t["expires"], "one_off_minutes": t["one_off_minutes"],
                     "one_off_cost": t["one_off_cost"], "speed_to_client": t["speed_to_client"],
                     "reading_saved": t["reading_saved"], "plumbline": t["plumbline"],
                     "plumbline_cost_per_outcome": e["per_outcome"]["value"],
                     "plumbline_numerator": e["numerator"]["value"],
                     "plumbline_denominator": e["denominator"]["value"],
                     "log_hash": o["log_hash"]})
    return rows


def combinations():
    """Every capacity x trial combination: its event count and hash."""
    out = {}
    for cap in CAPACITY_OPTIONS:
        for t in TRIAL_OPTIONS:
            wf = run_chapter13({"capacity": cap, "trial": t})
            out[(cap, t)] = (len(wf.log), log_hash(wf))
    return out
