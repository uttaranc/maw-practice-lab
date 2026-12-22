"""The Kellbrook story for Chapter 10, as a deterministic simulation.

Late August to early September, Weeks 35 to 37. The story continues the canonical record
of Chapter 9 (review by person, controls first), produced by kellbrook_ch9.run_chapter9()
and not changed, from its last moment (Week 34, Monday 12:00). The ordinary week runs on
under the arrangements in force: from Week 35 Hana gives the first afternoon brief its
first review. On Wednesday of Week 35 Harrowmere's planning agent recommends closing
Depot 7 and moving its volume to Depot 4; Maud asks for Kellbrook's view before her
steering group; Teodor disagrees. Frances decides how the disagreement is handled and who
does the analysis. In Week 37 her capacity follow-up from Chapter 9 falls due.

The planning agent is Harrowmere's. It is put on this storyline's register as Chapter 1's
inventory listed it: a client agent, owned by Maud, with no Kellbrook owner. Kellbrook
reads its output; it cannot change its mandate, status or outputs. Gleaner (mandate v2)
and Plumbline (v1) keep their authority under every choice. There is no incident. All
people, agents, clients and figures are fictional.
"""
from ..core.clock import at, describe
from ..core.workforce import add_person
from ..modules import conflicts, policy, registry, review
from . import kellbrook_ch6 as ch6, kellbrook_ch9 as ch9

CANONICAL_CHOICES = {"handling": "take_apart", "analysis": "gleaner_then_teodor"}
HANDLING_OPTIONS = {
    "pass_agent": "Pass on the planning agent's recommendation to Maud as it stands",
    "back_person": "Back Teodor: advise against the closure, on his case",
    "send_both": "Send Maud both recommendations, unresolved",
    "take_apart": "Take the disagreement apart: check the fact, run the assumption both "
                  "ways and weigh independent evidence, and put the objective and the risk "
                  "to Maud as hers",
}
ANALYSIS_OPTIONS = {
    "teodor": "Teodor does the work himself",
    "gleaner_then_teodor": "Gleaner gathers the evidence; Teodor gives it its first review",
    "harrowmere_rerun": "Ask Harrowmere to rerun its planning agent on current rates; "
                        "Kellbrook checks the rerun",
    "hana": "Hana does the work",
}

START = ch9.END                         # Week 34, Monday 12:00
END = at(37, 1, 12, 0)                  # after the Week 37 review
MEASURED_WEEKS = (35, 36)
REVIEW_WEEKS = (35, 36, 37)
CID = "C001"
CLIENT_AGENT = ch9.PLANNING_AGENT       # g02, the Chapter 1 register id
# Chapter 1's entry for the planning agent (kellbrook_part1: owner Maud, approval by her
# planners, started on a schedule) and Maud as the Part I record holds her.
MAUD = ("maud", "Maud Hartigan", "Operations director, Harrowmere Freight", 45, 6)
CLIENT_ENTRY = {"name": "Harrowmere planning agent", "kind": "agent",
                "purpose": "Recommend changes to the depot network", "initiation": "schedule",
                "oversight": "approval", "owner": "maud", "origin": "harrowmere"}

# ----- Week 35, Wednesday ------------------------------------------------------------------
AGENT_RUN_AT = at(35, 3, 6, 0)          # the planning agent's weekly run (assumed time)
MAUD_ASKS_AT = at(35, 3, 9, 30)
READ_AT = at(35, 3, 10, 0)              # Teodor's ordinary Wednesday reading, 45 minutes
LINE_AT = at(35, 3, 10, 45)             # his summary for Hana carries one new line
REASONS_AT, REASONS_MINUTES = at(35, 3, 11, 0), 30
OPEN_AT, OPEN_MINUTES = at(35, 3, 14, 0), 30     # Frances: what exactly do they disagree on?
DECIDE_AT = at(35, 3, 14, 30)           # handling and analysis decided
WORK_FROM = at(35, 3, 14, 45)
STEERING_AT = at(36, 4, 10, 0)          # Maud's steering group (assumed date and time)
EDMUND_AT = at(35, 2, 11, 0)            # Edmund meets his Week 35 commitment (author's choice)
NOTICE_FROM = 38                        # the agreed date: notice of tracker changes from Week 38

# ----- The scenario's figures (fictional) -------------------------------------------------
FIXED_SAVED = 2_350_000                 # a year: Depot 7's site costs no longer paid
EXTRA_PER_PALLET = {"pre": 11.00, "current": 15.50}   # longer routes from Depot 4
DEPOT4_SPARE = 70_000                   # pallets a year Depot 4 can take
OVERFLOW_PER_PALLET = 35                # each pallet beyond that, handled at a premium
VOLUME = {"A": 62_000, "B": 84_000}     # Depot 7 next year: the agent's and Teodor's
EVIDENCE = (                            # independent of either recommendation's results
    ("recent_shipments", "Depot 7 shipments, Weeks 23 to 35, at an annual rate", 65_000),
    ("customer_commitments", "Volumes contracted for the next 12 months by Depot 7's "
                             "accounts", 57_000),
    ("historical_demand", "Depot 7's volume over three years, 96,000, 90,000 and 84,000 "
                          "pallets; the trend for next year", 78_000),
)
ACCOUNTS = 23                           # Depot 7's customer accounts
RISKS = (
    ("R1", "5 accounts with no contracted delivery time move from next-day to two-day "
           "delivery", "Harrowmere (service to these accounts; revenue at risk)", "commercial"),
    ("R2", "4 accounts with contracted next-day delivery would fall outside their "
           "contracts", "the 4 customers, and Harrowmere under its contracts", "commitment"),
    ("R3", "Depot 7's staff: roles at Depot 7 end or move", "Depot 7's employees", "others"),
)
SLOWER = 9                              # accounts whose delivery slows (R1 + R2)
# Who the existing records name as authorized to approve each non-commercial risk. Neither
# the Part I record nor this storyline names who may vary the 4 accounts' contracts or who
# holds authority for Depot 7's staff, and Maud, the decision owner, cannot be named for
# either. So both stay unnamed and unapproved; nobody is invented to fill the gap.
RISK_AUTHORITY = {"R2": None, "R3": None}


def saving(volume, rates):
    """The move's annual saving at a volume and on a rate basis (dollars)."""
    over = max(0, volume - DEPOT4_SPARE)
    return round(FIXED_SAVED - volume * EXTRA_PER_PALLET[rates] - over * OVERFLOW_PER_PALLET)


def money(n):
    return f"${n:,.0f}"


REC = {
    "A": {"source": CLIENT_AGENT, "source_kind": "agent",
          "recommends": f"Close Depot 7 and move its volume to Depot 4: annual saving "
                        f"{money(saving(VOLUME['A'], 'pre'))}",
          "evidence": [("Carrier rates: the rate tables in the planning tool, from before "
                        "the carrier transition", ""),
                       ("Depot 7 volume next year: 62,000 pallets, down from 84,000", ""),
                       ("Depot 4 spare capacity: 70,000 pallets a year", ""),
                       ("Objective: minimize network cost", "")]},
    "B": {"source": "teodor", "source_kind": "person",
          "recommends": "Keep Depot 7 open. I don't think this is right: the saving is "
                        "priced on the old carrier rates, Depot 7's volume is holding, and "
                        "some customers' deliveries would pass what Harrowmere has promised "
                        "them",
          "evidence": [("Carrier rates: the transition changed them; current rates are "
                        "higher on the longer routes from Depot 4", ""),
                       ("Depot 7 volume next year: about 84,000 pallets, this year's level", ""),
                       ("Customer delivery times: Gleaner's brief W34-5-1", "teodor"),
                       ("Objective: Maud's brief covers cost and the service customers "
                        "receive", "")]},
}
POINTS = (
    ("P1", "fact", "the carrier rates the move is priced on",
     {"A": "Priced on the rate tables in the planning tool",
      "B": "Those tables predate the carrier transition; current rates are higher"}, None),
    ("P2", "assumption", "Depot 7's volume next year",
     {"A": "Falls to 62,000 pallets", "B": "Holds at about 84,000 pallets"}, VOLUME),
    ("P3", "objective", "what the network decision is for",
     {"A": "Minimize network cost", "B": "Cost and the service customers receive"}, None),
    ("P4", "risk", "delivery times after the move",
     {"A": "Not assessed in the recommendation",
      "B": "Some customers' deliveries would pass what Harrowmere has promised them"}, None),
)
OBJECTIVE_QUESTION = (f"Is a saving of {money(saving(VOLUME['A'], 'current'))} a year (on the "
                      f"better-supported volume) worth slower delivery for {SLOWER} of Depot "
                      f"7's {ACCOUNTS} accounts? Maud's brief covers both cost and service")
RISK_QUESTION = ("Who carries slower delivery: R1 is a commercial trade-off within Maud's "
                 "authority; R2 needs renegotiation or additional approval before acting; "
                 "R3 needs approval for the employees who bear it")

# ----- The work, by option (assumed minutes; Gleaner's work is requests, not minutes) -----
# The analysis under take_apart, on Teodor's own timing: re-pricing 60, both volume runs
# 45, independent volume evidence 75, delivery times against commitments 60.
TAKE_APART_TASKS = {"reprice": 60, "runs": 45, "evidence": 75, "risk": 60}
FIRST_REVIEW = 21                       # Teodor's minutes per first review (Chapter 4)
ADVICE_MINUTES = {"pass_agent": 15, "back_person": 30, "send_both": 20, "take_apart": 60}
ADVICE_SLOT = (16, 0)                   # Frances writes the note at 16:00 if the work is
ADVICE_CUTOFF = (15, 45)                # ready by 15:45; otherwise the next day at 10:00
NEXT_DAY_SLOT = (10, 0)
# Harrowmere's planners' time is the client's, reported here as an assumption and never
# entered in Kellbrook's effort log.
CLIENT_MINUTES = {"pass_agent": 60, "back_person": 60, "send_both": 60, "take_apart": 180}
RERUN_AT = {"pass_agent": at(35, 5, 10, 0), "back_person": at(35, 5, 10, 0),
            "send_both": at(35, 5, 10, 0), "take_apart": at(36, 1, 10, 0)}

# ----- Week 37: the capacity decision (C10-04) -------------------------------------------
DECISION_WEEK = 37
SUMMARY_MINUTES = ch9.PLANNING_READ_MINUTES          # 45: the weekly summary stops
# What replaces the summary, as an explicit assumption: Teodor reads each recommendation
# Harrowmere flags. The estimate counts none (the author's ruling); the lab shows what
# each flagged item a week would add.
FLAGGED_PER_WEEK, MINUTES_PER_FLAGGED = 0, 15
ANALYST_REQUEST = ("analysts", 105, 39)  # five checks of the second afternoon brief, a week


def assumptions(choices=None):
    """Every assumption behind a storyline, as data."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    return {
        "continues_from": describe(START) + " (canonical end of Chapter 9: review by person, "
                          "allocation controls first)",
        "measured_weeks": list(MEASURED_WEEKS),
        "client_agent": f"{CLIENT_AGENT}, listed as Chapter 1 recorded it: owner Maud, origin "
                        "Harrowmere, approval by her planners; no mandate from Kellbrook",
        "agent_run": describe(AGENT_RUN_AT), "maud_asks": describe(MAUD_ASKS_AT),
        "steering_group": describe(STEERING_AT),
        "edmund": f"Meets D037 on {describe(EDMUND_AT)}: notice from Week {NOTICE_FROM}",
        "scenario": {"fixed_saved": FIXED_SAVED, "extra_per_pallet": dict(EXTRA_PER_PALLET),
                     "depot4_spare": DEPOT4_SPARE, "overflow_per_pallet": OVERFLOW_PER_PALLET,
                     "volume": dict(VOLUME), "evidence": [list(x) for x in EVIDENCE],
                     "accounts": ACCOUNTS, "risks": [list(x) for x in RISKS],
                     "risk_authority": {i: who or conflicts.NOT_NAMED
                                        for i, who in RISK_AUTHORITY.items()}},
        "take_apart_tasks_teodor_minutes": dict(TAKE_APART_TASKS),
        "first_review_minutes": FIRST_REVIEW, "advice_minutes": dict(ADVICE_MINUTES),
        "client_minutes_assumed": dict(CLIENT_MINUTES),
        "replacement_review": f"{FLAGGED_PER_WEEK} flagged items a week x "
                              f"{MINUTES_PER_FLAGGED} min (assumed)",
        "analyst_request": f"{ANALYST_REQUEST[0]} +{ANALYST_REQUEST[1]} min a week from Week "
                           f"{ANALYST_REQUEST[2]}, pending",
        "handling": c["handling"], "analysis": c["analysis"],
    }


# ----- The ordinary week, Week 34 Monday 12:00 to Week 37 Monday 12:00 ---------------------

def _effort(wf, person, subject, agent_id, category, minutes, note):
    ch6._effort(wf, person, subject, agent_id, category, minutes, note)


def _ordinary(add):
    days = [(34, d) for d in range(1, 6)] + [(w, d) for w in MEASURED_WEEKS for d in range(1, 6)]
    for week, day in days:
        for k, (h, m) in enumerate(ch6.REQUEST_TIMES):
            if at(week, day, h, m) >= START:
                add(at(week, day, h, m), lambda wf, a=(week, day, k): ch9._brief(wf, *a))
    for week in (34,) + MEASURED_WEEKS:
        ch9._plumbline_week(add, week)
        add(at(week, 5, 15, 0), lambda wf: _effort(wf, "platform", "gleaner", "gleaner",
                                                    "administration", ch6.ADMIN["gleaner"],
                                                    "logs and test pack"))
        add(at(week, 5, 16, 0), lambda wf: _effort(wf, "platform", "plumbline", "plumbline",
                                                    "administration", ch6.ADMIN["plumbline"],
                                                    "logs and test pack"))
        add(at(week, 1, 12, 15), lambda wf: _effort(wf, "hana", "gleaner", "gleaner",
                                                     "coordination", 20, "allocating requests"))
        add(at(week, *ch9.PLANNING_READ_AT), lambda wf: _effort(
            wf, "teodor", CLIENT_AGENT, CLIENT_AGENT, "verification", ch9.PLANNING_READ_MINUTES,
            "planning agent's recommendations read and summarized for Hana"))


# ----- The disagreement ---------------------------------------------------------------------

def _setup(wf):
    add_person(wf, *MAUD, added_by="frances")
    e = CLIENT_ENTRY
    registry.list_entry(wf, CLIENT_AGENT, e["name"], e["kind"], e["purpose"], "frances",
                        initiation=e["initiation"], oversight=e["oversight"], owner=e["owner"],
                        origin=e["origin"])


def _work(wf, person, agent_id, category, minutes, what, subject=CID):
    _effort(wf, person, subject, agent_id, category, minutes, conflicts.note_for(CID) + what)


def _agent_run(wf):
    registry.ran(wf, CLIENT_AGENT, "Weekly network recommendation: " + REC["A"]["recommends"],
                 reached_client=True)


def _reasons(wf):
    _work(wf, "teodor", CLIENT_AGENT, "administration", REASONS_MINUTES,
          "Teodor writes down his reasons")


def _open(wf, choices):
    _work(wf, "frances", CLIENT_AGENT, "administration", OPEN_MINUTES,
          "Frances reads both recommendations and asks what exactly they disagree about")
    conflicts.open_disagreement(wf, CID, "Close Depot 7 and move its volume to Depot 4?",
                                "maud", "frances", "frances")
    for rec_id, r in sorted(REC.items()):
        conflicts.record_recommendation(wf, CID, rec_id, r["source"], r["source_kind"],
                                        r["recommends"], r["evidence"], "frances")
    return [(DECIDE_AT, lambda wf: _decide(wf, choices))]


def _decide(wf, choices):
    h, a = choices["handling"], choices["analysis"]
    if h == "take_apart":
        for pid, kind, about, positions, values in POINTS:
            conflicts.add_point(wf, CID, pid, kind, about, positions, "frances", values)
    steps, ready, cost = _plan(h, a)
    conflicts.record_choice(wf, CID, "handling", h, HANDLING_OPTIONS[h],
                            "Frances decides how the disagreement reaches Maud", "frances")
    conflicts.record_choice(wf, CID, "analysis", a, ANALYSIS_OPTIONS[a],
                            "Frances decides who does the work, and records its cost",
                            "frances", cost)
    wf.ch10["ready"] = ready
    return steps + [(ready, lambda wf: _findings(wf, choices)),
                    (_advice_at(ready), lambda wf: _advice_work(wf, h)),
                    (_advice_at(ready) + ADVICE_MINUTES[h], lambda wf: _advise(wf, choices))]


def _advice_at(ready):
    week, day = (ready // (24 * 60)) // 7 + 1, (ready // (24 * 60)) % 7 + 1
    if ready <= at(week, day, *ADVICE_CUTOFF):
        return at(week, day, *ADVICE_SLOT)
    nwd = ch6._next_day(week, day)
    return at(*nwd, *NEXT_DAY_SLOT)


def _checks_rates(h, a):
    """Whether the work re-prices the move on current rates."""
    return h == "take_apart" or a == "harrowmere_rerun" or (
        h == "back_person" and a in ("teodor", "gleaner_then_teodor"))


def checker_for(a):
    return "hana" if a == "hana" else "teodor"


def _gleaner(topics):
    def run(wf):
        for topic in topics:
            rid = policy.submit(wf, "gleaner", "analyze", "assigned_engagement", "0")
            policy.execute(wf, rid)
            wf.ch10["requests"][topic] = rid
    return run


def _first_review(topic, start_minutes=FIRST_REVIEW):
    return lambda wf: _work(wf, "teodor", "gleaner", "verification", start_minutes,
                            f"first review of Gleaner's evidence brief: {topic}",
                            subject=wf.ch10["requests"][topic])


def _ask_rerun(h):
    what = {"pass_agent": "on current carrier rates",
            "back_person": "on current carrier rates and Teodor's volume forecast",
            "send_both": "on current carrier rates",
            "take_apart": "on current carrier rates and on both volume forecasts, and send "
                          "recent shipments, contracted volumes, three years' demand and the "
                          "contracted delivery times of Depot 7's accounts"}[h]

    def ask(wf):
        wf.ch10["rerun_request"] = review.record_owned(wf, {
            "kind": "request", "subject": f"{CLIENT_AGENT} rerun", "owner": "maud",
            "due_week": RERUN_AT[h] // (7 * 24 * 60) + 1,
            "choice": f"Ask Harrowmere to rerun its planning agent {what}",
            "rationale": "Only Harrowmere can rerun its own agent; Kellbrook will check the "
                         "rerun", "evidence": ["A request, not a decision: Maud decides"]},
            "frances").decision_id
    return ask


def _rerun(h):
    def run(wf):
        registry.ran(wf, CLIENT_AGENT, "Rerun on current carrier rates at Kellbrook's request",
                     reached_client=True)
        return [(wf.clock.now + CLIENT_MINUTES[h], _answer(h))]
    return run


def _answer(h):
    def answer(wf):
        review.record_owned(wf, {
            "kind": "request_answer", "subject": wf.ch10["rerun_request"], "owner": "maud",
            "due_week": wf.clock.now // (7 * 24 * 60) + 1, "choice": "Rerun sent",
            "rationale": "Harrowmere's planners reran the agent",
            "evidence": [f"Client time, Harrowmere's planners: {CLIENT_MINUTES[h]} min "
                         "(assumed; not in Kellbrook's effort log)"],
            "closes": [wf.ch10["rerun_request"]]}, "maud")
    return answer


def _plan(h, a):
    """The steps each option takes, when, and what it costs; and when the work is ready."""
    w, thu, fri = WORK_FROM, at(35, 4, 12, 0), RERUN_AT[h] + CLIENT_MINUTES[h]
    hana_thu, hana_fri = at(35, 4, 10, 15), at(35, 5, 10, 15)
    who = checker_for(a)
    if a == "harrowmere_rerun":
        check_at = at(36, 1, 14, 0) if h == "take_apart" else fri + 15
        mins = {"take_apart": 90, "back_person": 60}.get(h, 30)
        steps = [(w, _ask_rerun(h)), (RERUN_AT[h], _rerun(h)),
                 (check_at, lambda wf: _work(wf, "teodor", CLIENT_AGENT, "verification", mins,
                                             "Teodor checks Harrowmere's rerun"))]
        cost = [f"Expected: teodor {mins} min; Gleaner none; Harrowmere's planners "
                f"{CLIENT_MINUTES[h]} min (client time, assumed)"]
        return steps, check_at + mins, cost
    if a == "gleaner_then_teodor":
        topics = {"pass_agent": ["summary"], "send_both": ["side by side"],
                  "back_person": ["re-pricing at Teodor's volume", "delivery times"],
                  "take_apart": ["re-pricing", "both volume runs", "volume evidence",
                                 "delivery times against commitments"]}[h]
        start = w + 15 if h in ("pass_agent", "send_both") else thu
        steps = [(w, _gleaner(topics))]
        steps += [(start + FIRST_REVIEW * k, _first_review(t)) for k, t in enumerate(topics)]
        end = start + FIRST_REVIEW * len(topics)
        extra = {"back_person": 30, "take_apart": 36}.get(h, 0)
        if extra:
            what = ("Teodor writes his case" if h == "back_person" else
                    "Teodor checks the re-pricing and both runs against the current rate cards")
            cat = "administration" if h == "back_person" else "verification"
            agent = CLIENT_AGENT if h == "back_person" else "gleaner"
            steps.append((end, lambda wf, x=(what, cat, agent): _work(
                wf, "teodor", x[2], x[1], extra, x[0],
                subject=CID if x[2] == CLIENT_AGENT else wf.ch10["requests"][topics[0]])))
        mins = FIRST_REVIEW * len(topics) + extra
        cost = [f"Expected: teodor {mins} min; Gleaner {len(topics)} requests (agent "
                "activity, not minutes); Harrowmere none"]
        return steps, end + extra, cost
    if a == "teodor":
        blocks = {"pass_agent": [(w, 30)], "send_both": [(w, 20)], "back_person": [(w, 60)],
                  "take_apart": [(w, 60), (thu, 180)]}[h]
    else:
        blocks = {"pass_agent": [(hana_thu, 30)], "send_both": [(hana_thu, 20)],
                  "back_person": [(hana_thu, 60)],
                  "take_apart": [(hana_thu, 180), (hana_fri, 120)]}[h]
    what = {"pass_agent": "covering summary of the agent's recommendation",
            "send_both": "both recommendations put side by side",
            "back_person": "Teodor's case written up" + (", re-priced at his volume"
                                                        if who == "teodor" else ""),
            "take_apart": "analysis: re-pricing, both volume runs, volume evidence, delivery "
                          "times"}[h]
    cat = "verification" if h == "take_apart" else "administration"
    steps = [(t, lambda wf, m=m: _work(wf, who, CLIENT_AGENT, cat, m, what)) for t, m in blocks]
    cost = [f"Expected: {who} {sum(m for _, m in blocks)} min; Gleaner none; Harrowmere none"]
    return steps, blocks[-1][0] + blocks[-1][1], cost


def _source(wf, a, topic, what):
    if a == "gleaner_then_teodor":
        return f"Gleaner evidence brief {wf.ch10['requests'][topic]}, first review by teodor: {what}"
    if a == "harrowmere_rerun":
        return f"Harrowmere's data, sent with the rerun: {what}"
    return f"{checker_for(a).capitalize()}'s own extract: {what}"


def _reprice_request(wf):
    return [rid for t, rid in sorted(wf.ch10["requests"].items()) if t.startswith("re-pricing")][0]


def _method(wf, a, where):
    if a == "gleaner_then_teodor":
        return (f"Gleaner re-priced the move{where} on the current post-transition rate cards "
                f"(request {_reprice_request(wf)}); Teodor "
                "checked the rate tables it used at first review")
    if a == "harrowmere_rerun":
        return (f"Harrowmere reran its planning agent{where} on the current post-transition "
                "rate cards; Teodor checked the rate tables and the result")
    return f"{checker_for(a).capitalize()} re-priced the move{where} on the current post-transition rate cards"


def _findings(wf, choices):
    """What the work found, entered in the disagreement record by the person who checked."""
    h, a = choices["handling"], choices["analysis"]
    who = checker_for(a)
    if not _checks_rates(h, a):
        return
    s = conflicts.state(wf, CID)
    if "P1" not in s["points"]:
        pid, kind, about, positions, values = POINTS[0]
        conflicts.add_point(wf, CID, pid, kind, about, positions, "frances")
    at_b = h == "back_person"
    old, new = saving(VOLUME["A"], "pre"), saving(VOLUME["A"], "current")
    if at_b:
        result = (f"Re-priced on current post-transition carrier rates at Teodor's volume "
                  f"(84,000 pallets), the saving is {money(saving(VOLUME['B'], 'current'))} "
                  "a year")
    else:
        result = (f"Re-priced on current post-transition carrier rates, the saving is "
                  f"{money(new)} a year, not {money(old)}: smaller by {money(old - new)}, "
                  "and still a saving")
    conflicts.check_fact(wf, CID, "P1", who,
                         _method(wf, a, " at Teodor's volume" if at_b else ""), result, "B",
                         "confirmed")
    if h != "take_apart":
        return
    over = VOLUME["B"] - DEPOT4_SPARE
    conflicts.run_sensitivity(wf, CID, "P2", {
        "A": f"{money(saving(VOLUME['A'], 'current'))} a year (62,000 pallets, within Depot "
             "4's spare capacity)",
        "B": f"{money(saving(VOLUME['B'], 'current'))} a year (84,000 pallets, {over:,} over "
             f"Depot 4's spare capacity at ${OVERFLOW_PER_PALLET} a pallet)"}, who)
    for kind, what, value in EVIDENCE:
        conflicts.add_assumption_evidence(
            wf, CID, "P2", kind, _source(wf, a, "volume evidence", what),
            f"{what}: {value:,} pallets", who, value=value)
    for item_id, exposure, borne_by, risk_class in RISKS:
        conflicts.record_risk(wf, CID, "P4", item_id, exposure, borne_by, risk_class, who,
                              authorized=RISK_AUTHORITY.get(item_id))


def _advice_work(wf, h):
    _work(wf, "frances", CLIENT_AGENT, "administration", ADVICE_MINUTES[h],
          "Frances writes and signs Kellbrook's note to Maud")


NOT_PREVAILING_TAKE_APART = {
    "A": (f"Priced on pre-transition rates: on current rates the saving is "
          f"{money(saving(VOLUME['A'], 'current'))}, not {money(saving(VOLUME['A'], 'pre'))}; "
          "it did not assess delivery times, and 4 accounts' contracted next-day delivery "
          "would be broken"),
    "B": ("On volume: recent shipments (65,000 a year) and customer commitments (57,000) are "
          "nearer the agent's forecast (62,000) than his (84,000); historical demand (78,000) "
          "is nearer his. The agent's forecast is better supported, not proven. On the rates "
          "and on the delivery commitments the evidence went with him"),
}
REOPEN_TAKE_APART = [
    "Depot 7's shipments over the next eight weeks run at an annual rate above 73,000 "
    "pallets, midway between the two forecasts",
    "Carrier rates change again before Maud decides",
    "Any of the 4 accounts with contracted next-day delivery declines to renegotiate",
    "Depot 4's spare capacity falls below 62,000 pallets a year",
]


def reached(wf):
    """What reached Maud on each of the four parts, read from the record."""
    h, a = wf.ch10["choices"]["handling"], wf.ch10["choices"]["analysis"]
    st = conflicts.assess(wf, CID)
    fact = st.get("P1")
    party = " (a party to the disagreement)" if fact and fact["party"] else ""
    if fact and fact["settled"]:
        f_line = f"checked by {fact['checked_by']}{party}, {fact['outcome']}: {fact['result']}"
    elif fact and fact["checks"]:
        f_line = f"checked by {fact['checked_by']}{party}, {fact['status']}: not settled"
    elif h == "back_person":
        f_line = "Teodor's claim that the rates are out of date, not checked"
    elif h == "send_both":
        f_line = (f"the agent's {money(saving(VOLUME['A'], 'pre'))} on pre-transition rates "
                  "and Teodor's claim that the rates are out of date; neither checked")
    else:
        f_line = f"{money(saving(VOLUME['A'], 'pre'))} a year on pre-transition rates, not checked"
    if h == "take_apart":
        p = st["P2"]
        a_line = (f"both run: {p['results']['A']}; {p['results']['B']}. Independent evidence "
                  f"{p['for'].get('A', 0)} for the agent's forecast, {p['for'].get('B', 0)} "
                  f"for Teodor's: the agent's is {p['standing']}, not proven")
        o_line = f"routed to {st['P3']['owner']} as hers: cost against service"
        r_line = "; ".join(f"{i} {r['class']}: needs {r['needs']}" + _who_approves(r)
                           for i, r in st["P4"]["items"].items())
    else:
        a_line = {"pass_agent": "the agent's forecast only (62,000 pallets), not tested",
                  "back_person": "Teodor's forecast only (84,000 pallets), not tested",
                  "send_both": "both forecasts stated; neither run nor weighed"}[h]
        o_line = {"pass_agent": "not raised",
                  "back_person": "service given as Kellbrook's reason against; not put to "
                                 "Maud as her decision",
                  "send_both": "implicit in the two recommendations; not put to Maud as a "
                               "question"}[h]
        r_line = {"pass_agent": "not raised",
                  "back_person": "raised: some deliveries would pass promises; not classified",
                  "send_both": "raised in Teodor's recommendation; not classified"}[h]
    return {"fact": f_line, "assumption": a_line, "objective": o_line, "risk": r_line}


def _who_approves(r):
    text = conflicts.authority_text(r)
    return f" ({text[2:]})" if text else ""


def residual(wf):
    """What remains uncertain or open after the advice, and for whom."""
    h = wf.ch10["choices"]["handling"]
    st, out = conflicts.assess(wf, CID), []
    if (st.get("P1") or {}).get("checks") and not st["P1"]["settled"]:
        out.append(f"the carrier-rate fact is checked but not settled ({st['P1']['status']})")
    elif not (st.get("P1") or {}).get("settled"):
        out.append("the carrier-rate fact is not checked")
    if h == "take_apart":
        out.append("volume: the agent's forecast is better supported, not proven")
        out.append("the objective (cost against service) is open for Maud")
        out += [f"risk {i} needs {r['needs']} before acting" + _who_approves(r)
                for i, r in st["P4"]["items"].items() if not r["may_accept"]]
        out.append("risk R1 is Maud's to accept or not")
    else:
        out.append({"pass_agent": "volume untested; Teodor's view not sent",
                    "back_person": "rests on the weaker-supported volume forecast; the "
                                   "agent's case not examined",
                    "send_both": "volume untested; Kellbrook takes no position"}[h])
        out.append("objective and risk not put to Maud as hers; the 4 contracted accounts "
                   "not identified")
    return out


def left_for_maud(wf):
    """Analysis minutes the advice leaves Maud's team to do (an estimate on Teodor's own
    timing, not measured), if the advice tells her any is needed."""
    h = wf.ch10["choices"]["handling"]
    if h != "send_both":
        return 0
    done = TAKE_APART_TASKS["reprice"] if (conflicts.assess(wf, CID).get("P1") or {}).get(
        "settled") else 0
    return sum(TAKE_APART_TASKS.values()) - done


def _advise(wf, choices):
    h, a = choices["handling"], choices["analysis"]
    if h == "take_apart":
        conflicts.route(wf, CID, "P3", "maud", OBJECTIVE_QUESTION, "frances")
        conflicts.route(wf, CID, "P4", "maud", RISK_QUESTION, "frances")
        new, b = money(saving(VOLUME["A"], "current")), money(saving(VOLUME["B"], "current"))
        conflicts.record_outcome(
            wf, CID, "advice", "frances",
            f"Kellbrook's advice: the saving is real but smaller than reported: {new} a year "
            f"on current rates and the better-supported volume ({b} on Teodor's). Do not act "
            "on the closure until the 4 accounts' contracted delivery commitments are "
            "renegotiated or the change is approved by whoever may vary those contracts, and "
            "the change for Depot 7's staff is approved by whoever holds that authority. "
            "Kellbrook's record names neither person, so neither risk can yet be approved. "
            f"Whether the saving is worth slower delivery for {SLOWER} of {ACCOUNTS} accounts "
            "is Maud's decision",
            "The fact checked, the assumption run both ways and weighed on independent "
            "evidence; the objective and the risk are Maud's",
            NOT_PREVAILING_TAKE_APART, REOPEN_TAKE_APART)
    else:
        r = reached(wf)
        lines = [f"{k.capitalize()}: {v}" for k, v in r.items()]
        rerun = (conflicts.assess(wf, CID).get("P1") or {}).get("settled")
        figure = money(saving(VOLUME["A"], "current" if rerun else "pre"))
        choice = {"pass_agent": f"Kellbrook passes on the planning agent's recommendation: "
                                f"close Depot 7; annual saving {figure}",
                  "back_person": "Kellbrook advises against the closure, on Teodor's case",
                  "send_both": "Kellbrook sends both recommendations, unresolved"}[h]
        against = {"pass_agent": {"B": "Not examined: no check was made of his reasons"},
                   "back_person": {"A": "Not examined: the agent's volume forecast was not "
                                        "tested"},
                   "send_both": {}}[h]
        reopen = {"pass_agent": ["Maud asks for Kellbrook's own analysis"],
                  "back_person": ["Maud asks for the case for the closure"],
                  "send_both": ["Maud asks Kellbrook for its own view"]}[h]
        conflicts.record_outcome(wf, CID, "advice", "frances", choice,
                                 HANDLING_OPTIONS[h], against, reopen, lines=lines)
    wf.ch10["reached_at"] = wf.clock.now


# ----- Edmund, the reviews and Week 37 ------------------------------------------------------

def _edmund(wf):
    """D037 asked Edmund to agree a date by Week 35 for advance notice of field changes. He
    meets it: the date is agreed; the notice itself starts later, so INC001-4 stays open."""
    review.record_owned(wf, {
        "subject": "INC001-4", "owner": "edmund", "due_week": NOTICE_FROM,
        "choice": f"Date agreed with Maud: Harrowmere's project office tells Kellbrook before "
                  f"any tracker field changes, from Week {NOTICE_FROM}",
        "rationale": "D037 asked for a date by Week 35; the date is agreed, and the action is "
                     "complete only once the notice is in place",
        "evidence": ["Meets D037: a date agreed in Week 35", "Agreed with Maud Hartigan"],
        "defers": {"INC001-4": NOTICE_FROM}}, "edmund")


def week_load(wf, person, week):
    """One person's full week: measured total, the disagreement work in it, one-off work
    and the ordinary recurring week, each minute counted once."""
    lo, hi = review.window(week)
    m, split = review.measured(wf, person, week), conflicts.load(wf, person, lo, hi, CID)
    if m is None:
        return None
    return {"total": m["total"], "disagreement": split["disagreement"], "one_off": m["one_off"],
            "ordinary": m["recurring"] - split["disagreement"], "window": m["window"]}


def estimate37(wf, flagged=FLAGGED_PER_WEEK):
    """C10-04: an estimate, never a measurement. The last full measured week's ordinary
    recurring minutes, less the weekly summary, plus whatever review of flagged items
    replaces it (an explicit assumption; the ruling's estimate counts none)."""
    week = DECISION_WEEK - 1
    est = {p: week_load(wf, p, week)["ordinary"] for p in review.TEAM}
    est["teodor"] += -SUMMARY_MINUTES + flagged * MINUTES_PER_FLAGGED
    plan = {p: review.PLANNED[p] for p in review.TEAM}
    total, planned = sum(est.values()), sum(plan.values())
    return {"people": est, "planned": plan, "total": total, "team_planned": planned,
            "over": {p: est[p] - plan[p] for p in review.TEAM if est[p] > plan[p]},
            "team_over": total - planned, "basis": f"Week {week} ordinary, measured"}


def _week37_items(wf):
    rows = {w: {p: week_load(wf, p, w) for p in review.TEAM + ("frances",)}
            for w in MEASURED_WEEKS}
    measured = [f"Measured Week {w}, recurring, of which disagreement work: " + ", ".join(
        f"{p} {rows[w][p]['total']} ({rows[w][p]['disagreement']})" for p in rows[w])
        for w in MEASURED_WEEKS]
    e = estimate37(wf)
    est = [f"Estimate for Week {DECISION_WEEK} on, not measured: " +
           ", ".join(f"{p} {e['people'][p]} of {e['planned'][p]}" for p in review.TEAM) +
           f"; together {e['total']} of {e['team_planned']}",
           f"Assumes {FLAGGED_PER_WEEK} flagged items a week to review in its place "
           f"({MINUTES_PER_FLAGGED} min each if any): no replacement review work",
           "Residual overload: " + ", ".join(f"{p} {n} over" for p, n in e["over"].items()) +
           f"; the team {e['team_over']} over; this decision reduces it and does not resolve it"]
    follow = [r["id"] for r in review.obligations(wf, DECISION_WEEK)
              if r["kind"] == review.FOLLOW_UP]
    still = review.over_plan(wf, DECISION_WEEK)
    who, n, week = ANALYST_REQUEST
    return [
        {"subject": "planning agent summary", "owner": "teodor", "due_week": DECISION_WEEK,
         "choice": "The weekly summary of every planning-agent recommendation stops from Week "
                   f"{DECISION_WEEK}; Teodor reads only what Harrowmere flags",
         "rationale": "Within Frances's authority: it removes work rather than moving it",
         "evidence": [f"teodor -{SUMMARY_MINUTES} min a week from Week {DECISION_WEEK}: the "
                      "weekly planning-agent summary stops"] + measured + est +
                     [f"Follow-up {', '.join(follow)} stays open: over plan on measured Week "
                      f"{DECISION_WEEK - 1}: {', '.join(still) or 'nobody'}"],
         "defers": {f: 39 for f in follow}},
        {"kind": "request", "subject": "flagging", "owner": "maud", "due_week": 38,
         "choice": "Ask Harrowmere to flag the planning-agent recommendations that need "
                   "Kellbrook's view",
         "rationale": "The agent and its output are Harrowmere's; only Harrowmere can flag them",
         "evidence": ["A request, not a decision: Maud decides"]},
        {"kind": "request", "subject": "analyst time", "owner": "edmund", "due_week": 38,
         "choice": f"Ask Edmund for additional analyst time from Week {week}: {n} minutes a "
                   "week",
         "rationale": "Outside Frances's authority; the measured weeks are the evidence",
         "evidence": [f"Requested: {who} +{n} min a week from Week {week}"] + measured +
                     ["A request, not capacity: not counted as available until Edmund "
                      "approves"]},
    ]


def _review(wf, week):
    wf.ch10[f"agenda{week}"] = review.assemble_agenda(wf, week, "person")
    items = _week37_items(wf) if week == DECISION_WEEK else []
    if week == DECISION_WEEK:
        wf.ch10["estimate37"] = estimate37(wf)
    review.record_review(wf, week, items, by="person")


def _agenda(choices):
    agenda = []
    add = lambda t, fn: agenda.append((t, fn))
    add(START, _setup)
    _ordinary(add)
    for week in REVIEW_WEEKS:
        add(at(week, 1, *ch9.REVIEW_TIME), lambda wf, w=week: _review(wf, w))
    add(EDMUND_AT, _edmund)
    add(AGENT_RUN_AT, _agent_run)
    add(MAUD_ASKS_AT, lambda wf: wf.record(
        "issue_raised", "maud", CLIENT_AGENT, raised_by="maud",
        about="What does Kellbrook make of the planning agent's Depot 7 recommendation? I "
              f"need your view before the steering group ({describe(STEERING_AT)})"))
    add(LINE_AT, lambda wf: wf.record(
        "issue_raised", "teodor", CLIENT_AGENT, raised_by="teodor",
        about="Summary for Hana, Depot 7 recommendation: I don't think this is right."))
    add(REASONS_AT, _reasons)
    add(OPEN_AT, lambda wf: _open(wf, choices))
    return agenda


def run_chapter10(choices=None):
    """Weeks 34 (from Monday noon) to 37 from the canonical end of Chapter 9, not rebuilt."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    if set(c) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(c) - set(CANONICAL_CHOICES))}")
    for key, options in (("handling", HANDLING_OPTIONS), ("analysis", ANALYSIS_OPTIONS)):
        if c[key] not in options:
            raise ValueError(f"Unknown {key} choice: {c[key]!r}")
    wf = ch9.run_chapter9()
    wf.storyline = "canonical" if c == CANONICAL_CHOICES else "alternative"
    wf.ch10 = {"choices": c, "start_events": len(wf.log), "requests": {}, "ready": None,
               "reached_at": None}                       # for reports; not in the record
    ch6._run(wf, _agenda(c))
    wf.clock.set(END)
    return wf


# ----- Figures the chapter prints -------------------------------------------------------------

def log_hash(wf):
    import hashlib
    return hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest()


def _span(minutes):
    h, m = divmod(minutes, 60)
    return f"{h}h {m:02d}m" if m else f"{h}h"


def work(wf):
    """The disagreement work, counted once, by person and week; Gleaner's as requests; the
    client's as the assumption it is (not in Kellbrook's effort log)."""
    out = {}
    for w in MEASURED_WEEKS:
        lo, hi = review.window(w)
        out[w] = conflicts.disagreement_work(wf, CID, lo, hi)
    h, a = wf.ch10["choices"]["handling"], wf.ch10["choices"]["analysis"]
    people = sorted({p for w in out for p in out[w]["people"]})
    total = {p: sum(out[w]["people"].get(p, 0) for w in out) for p in people}
    return {"by_week": out, "people": total, "kellbrook_minutes": sum(total.values()),
            "gleaner_requests": sum(out[w]["agents"].get("gleaner", 0) for w in out),
            "client_minutes": CLIENT_MINUTES[h] if a == "harrowmere_rerun" else 0}


def capacity(wf):
    """Weeks 35 to 37: planned, estimated and measured, each in its own column and window."""
    rows = {}
    for p in review.TEAM + ("frances",):
        rows[p] = {"planned": review.PLANNED.get(p),
                   "estimated35": None, "measured": {}, "disagreement": {}, "ordinary": {}}
        for w in MEASURED_WEEKS:
            x = week_load(wf, p, w)
            rows[p]["measured"][w], rows[p]["disagreement"][w] = x["total"], x["disagreement"]
            rows[p]["ordinary"][w] = x["ordinary"]
    d035 = [d for d in wf.decisions.values() if d.kind == "capacity_allocation"
            and d.decided_at == at(34, 1, *ch9.REVIEW_TIME)][0]
    est35 = [x for x in d035.evidence if x.startswith("Estimate for Week 35")][0]
    for p in review.TEAM:
        rows[p]["estimated35"] = int(est35.split(f"{p} ")[1].split()[0])
    e37 = estimate37(wf)
    team = {w: {"measured": sum(rows[p]["measured"][w] for p in review.TEAM),
                "ordinary": sum(rows[p]["ordinary"][w] for p in review.TEAM),
                "disagreement": sum(rows[p]["disagreement"][w] for p in review.TEAM)}
            for w in MEASURED_WEEKS}
    avail = conflicts.available(wf, review.TEAM, review.PLANNED, 39)
    return {"rows": rows, "team": team, "estimate37": e37,
            "estimated35_team": sum(rows[p]["estimated35"] for p in review.TEAM),
            "planned_team": sum(review.PLANNED[p] for p in review.TEAM),
            "windows": {w: review.window_text(*review.window(w)) for w in MEASURED_WEEKS},
            "flagged": {n: estimate37(wf, n)["total"] for n in range(4)},
            "available39": avail}


def outcome(choices=None):
    """One storyline's figures: the disagreement, what reached Maud and when, the work, and
    the Week 37 capacity decision."""
    wf = run_chapter10(choices)
    s = conflicts.state(wf, CID)
    advice = s["outcomes"][-1]
    t = wf.ch10["reached_at"]
    obs = review.obligations(wf, DECISION_WEEK + 0, include_closed=True)
    week37 = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
              if d.decided_at == at(DECISION_WEEK, 1, *ch9.REVIEW_TIME)
              and d.kind != "weekly_review"]
    return {"choices": wf.ch10["choices"], "events": len(wf.log), "log_hash": log_hash(wf),
            "start_events": wf.ch10["start_events"],
            "assess": conflicts.assess(wf, CID), "advice": advice,
            "points": {pid: (p["kind"], p["about"]) for pid, p in s["points"].items()},
            "reached": reached(wf), "residual": residual(wf),
            "left_for_maud": left_for_maud(wf),
            "ready": describe(wf.ch10["ready"]), "reached_at": describe(t),
            "minutes_before_steering": STEERING_AT - t,
            "hours_after_question": round((t - MAUD_ASKS_AT) / 60, 2),
            "work": work(wf), "capacity": capacity(wf),
            "week37": [(d.decision_id, d.kind, d.choice, review.owner_and_due(d)) for d in week37],
            "open_at_end": [(r["id"], r["kind"], r["owner"], r["due_week"]) for r in obs
                            if r["open"]],
            "edmund": [(d.decision_id, d.choice, d.conditions) for d in wf.decisions.values()
                       if d.decided_by == "edmund" and d.decided_at >= START],
            "inc001_4_open": wf.incidents["INC001"]["actions"][3]["completed_at"] < 0,
            "statuses": {a: wf.agents[a].status for a in ("gleaner", "plumbline")},
            "mandate_versions": {a: wf.agents[a].mandate_version for a in ("gleaner", "plumbline")},
            "client_agent": {"owner": wf.agents[CLIENT_AGENT].owner,
                             "origin": wf.agents[CLIENT_AGENT].origin,
                             "status": wf.agents[CLIENT_AGENT].status,
                             "mandate_version": wf.agents[CLIENT_AGENT].mandate_version,
                             "changes": conflicts.changes_to(wf, CLIENT_AGENT,
                                                             wf.ch10["start_events"])}}


CONSEQUENCE = {
    "pass_agent": "Soonest to Maud for each analysis; she decides on the agent's figures as "
                  "sent: pre-transition rates unless Harrowmere reruns them, volume untested, "
                  "objective and risk not raised",
    "back_person": "Maud decides on Teodor's volume forecast, the weaker supported; the "
                   "agent's case is not examined",
    "send_both": "Kellbrook takes no position; Maud's team is left the analysis (estimated "
                 "180 to 240 min)",
    "take_apart": "Most Kellbrook minutes for each analysis; reaches Maud 24h45m to 72h45m "
                  "later than passing it on; the volume is better supported, not proven, and "
                  "the objective and the risk stay open for Maud",
}


def options():
    """Every combination, handling x analysis: hours, timing, what reached Maud and what
    stays uncertain. No row is marked as the right one."""
    rows = []
    for h in HANDLING_OPTIONS:
        for a in ANALYSIS_OPTIONS:
            o = outcome({"handling": h, "analysis": a})
            w = o["work"]
            rows.append({"handling": h, "analysis": a, "people": w["people"],
                         "kellbrook_minutes": w["kellbrook_minutes"],
                         "gleaner_requests": w["gleaner_requests"],
                         "client_minutes": w["client_minutes"], "reached_at": o["reached_at"],
                         "hours_after_question": o["hours_after_question"],
                         "minutes_before_steering": o["minutes_before_steering"],
                         "reached": o["reached"], "residual": o["residual"],
                         "left_for_maud": o["left_for_maud"], "consequence": CONSEQUENCE[h],
                         "hana_w35": o["capacity"]["rows"]["hana"]["measured"][35],
                         "teodor_w35": o["capacity"]["rows"]["teodor"]["measured"][35],
                         "log_hash": o["log_hash"]})
    return rows
