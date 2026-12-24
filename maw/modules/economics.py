"""Chapter 13: the economics of your agentic team.

Saving time is not the same as creating value. Time an agent saves is the first of four
claims, and each needs its own evidence (MAW-D101):

- gross time saved: human work the agents displaced, counted only against comparable manual
  work with a credible baseline, adjusted for volume, quality and complexity (C13-01);
- net released capacity: what is left after the checking, correction, coordination and
  oversight the agents create;
- realized financial savings: only an expenditure the record shows was avoided or reduced;
- business value: only an outcome the record shows was measured; otherwise "not measured".

The four are computed and stored separately and never added (a Figure refuses addition).
Nothing here predetermines a finding (C13-02): whether the human time around the agents costs
more than their usage, and whether any saving became financial, are read from the record.
Cost per accepted outcome (C13-03) counts every incurred cost over a stated period and divides
only by outcomes accepted and still correct; shared costs are allocated once, by a stated
rule. Every reported figure carries its evidence category (C13-05). Usage is logged from Week
46 only (MAW-D83); earlier usage is unknown and is refused, never reconstructed.

Time that moved is classified by the recorded decisions that moved it: transferred (someone
else now does it), removed (nobody does it, by decision), reinvested (released time given to
other work by decision) or undone (work nobody does, and nobody decided it need not be done).
Transferred work is never counted as eliminated.

Nothing here changes an agent's status, widens a mandate or grants an approval. Usage records
are ordinary automation_ran events; decisions are ordinary recorded decisions. Every price,
rate and volume is a fictional, named assumption. Educational code, not production software.
"""
import re
from decimal import ROUND_HALF_UP, Decimal

from ..core.clock import at
from ..core.decisions import record_decision
from .incidents import week_of

# ----- Assumptions: every price and rate is fictional and named ----------------------------
# One blended loaded cost of an hour of anyone's time on the team (pay, on-costs, overhead).
# Fictional. A per-role rate would weigh the partners' minutes more heavily.
LOADED_RATE_PER_HOUR = Decimal("100.00")
# Fictional unit prices for agent usage. Not any vendor's list price.
PRICE_PER_MILLION_TOKENS_IN = Decimal("3.00")
PRICE_PER_MILLION_TOKENS_OUT = Decimal("15.00")
PRICE_PER_TOOL_CALL = Decimal("0.002")
# Fictional licence for the agent platform, covering both of Kellbrook's agents, invoiced
# monthly and recorded here by the week: an expenditure, shared by both agents.
PLATFORM_FEE_PER_WEEK = Decimal("450.00")
# Frances's weekly review of the agents (Chapter 9's fifteen-minute review). Not logged as
# effort in the record: an estimate, shared by both agents.
REVIEW_MINUTES_ESTIMATE = 15
WEEKS_A_YEAR = 52
AGENTS = ("gleaner", "plumbline")       # Kellbrook's own agents; the client's is not costed here
CLIENT_AGENT = "g02"
# MAW-D83: usage logging is switched on where the Chapter 12 record ends (Week 46, Monday
# 11:20). No request before this moment has a usage record; its usage is unknown, not zero.
USAGE_FROM = at(46, 1, 11, 20)
FIRST_USAGE_WEEK = 46
POST_TASK = "post_summary_to_client_portal"
MONDAY_TASKS = ("publish_internal_summary", POST_TASK)   # issued Monday for last week's report

# ----- Evidence categories (C13-05) ---------------------------------------------------------
MEASURED_EFFORT = "measured human effort (fictional laboratory record)"
BASELINE_MEASURED = "manual baseline, measured by hand (Chapter 2, February)"
BASELINE_ESTIMATED = "manual baseline, estimated from evidence"
DERIVED = "derived: measured manual baseline less measured human effort"
# C13-10 (MAW-D105): time saved and net capacity are baseline-based estimates. The February
# timings were measured by hand; their use for the agents' outputs assumes comparable
# complexity, which nobody measured. "Measured" is kept for recorded human effort only.
BASELINE_ESTIMATE = ("baseline-based estimate: Chapter 2's February hand timings applied to "
                     "the agents' outputs; complexity assumed comparable to February's manual "
                     "briefs, not measured")
NET_ESTIMATE = ("baseline-based estimate: gross time saved (an estimate) less measured human "
                "effort")
# C13-06 (MAW-D105): an adjusted estimate that adds Frances's estimated weekly review, the
# same cost boundary as cost per accepted outcome. The measured fields are not changed.
ADJUSTED_ESTIMATE = ("adjusted estimate: as the figure beside it, less Frances's estimated "
                     "weekly review (not logged)")
TECH_SPEND = ("usage measured from Week 46 plus the platform licence, a recorded expenditure "
              "(fictional)")
# C13-09 (MAW-D105): each agent's cost per accepted outcome measures its own operation.
NOT_COMPARABLE = ("Gleaner's and Plumbline's figures measure each agent's own operation; they "
                  "are not comparable measures of relative efficiency, because the outputs "
                  "differ (accepted briefs and watch reports; reviewed, supported statuses)")
ADJUSTED_PROJECTION = ("projection, adjusted: includes Frances's estimated weekly review (not "
                       "logged); not actual expenditure")
USAGE_MEASURED = "usage, measured from Week 46 (fictional)"
USAGE_UNKNOWN = "usage before Week 46: unknown (never logged)"
RECORDED_EXPENDITURE = "recorded expenditure (fictional invoice)"
ESTIMATE = "estimate, not logged in the record"
PROJECTION = "projection, not actual expenditure"
MEASURED_OUTCOME = "measured outcome, recorded (fictional)"
PLANNED = "planned in a recorded decision; not measured"
NOT_MEASURED = "not measured"
NOT_ESTABLISHED = "not established"
ASSUMPTION = "stated assumption"
EVIDENCE = (MEASURED_EFFORT, BASELINE_MEASURED, BASELINE_ESTIMATED, DERIVED, USAGE_MEASURED,
            USAGE_UNKNOWN, RECORDED_EXPENDITURE, ESTIMATE, PROJECTION, MEASURED_OUTCOME,
            PLANNED, NOT_MEASURED, NOT_ESTABLISHED, ASSUMPTION, BASELINE_ESTIMATE,
            NET_ESTIMATE, ADJUSTED_ESTIMATE, ADJUSTED_PROJECTION, TECH_SPEND)

MEASURES = ("gross_time_saved", "net_released_capacity", "realized_financial_savings",
            "business_value")
TIME_CLASSES = ("transferred", "removed", "reinvested", "undone")

# ----- C13-01: credible baselines -----------------------------------------------------------
BASELINES = {
    "brief": {"agent": "gleaner", "minutes": 80, "timings": 15, "manual_volume": 12,
              "evidence": BASELINE_MEASURED,
              "source": "Chapter 2: 15 research briefs timed by hand in February, 55 to 115 "
                        "minutes, average 80; about twelve a week were written by hand"},
    "summary": {"agent": "plumbline", "minutes": 240, "timings": 2, "manual_volume": 1,
                "evidence": BASELINE_MEASURED,
                "source": "Chapter 2: the weekly status summary, timed twice by hand (235 and "
                          "245 minutes); one a week"},
}
VOLUME_ASSUMPTION = (
    "Volume: counted only up to the twelve briefs a week people wrote by hand in February. "
    "Gleaner writes about thirty; the lab does not assume people would have written every one. "
    "Briefs beyond twelve may be worth something, but that is business value (not measured), "
    "not time saved")
QUALITY_ASSUMPTION = (
    "Quality: only outputs accepted at first review and not later found wrong are counted; a "
    "returned or later-corrected brief displaced no finished work")
COMPLEXITY_ASSUMPTION = (
    "Complexity: Gleaner's briefs answer the same kinds of request the February timings "
    "covered; nothing measured shows them simpler or harder, so the average is used "
    "unadjusted. If they are simpler, the figure is too high")
UNMEASURED_WORK = {
    "watch_gathering": "Gleaner's Wednesday gathering for the reopening watch: new work from "
                       "Week 39, never done by hand; no credible baseline",
    "posting": "Posting to Harrowmere's portal: Hana still reads every posted status, so it "
               "displaces no reading; its value is speed to the client, which nobody has "
               "measured",
    "analysis": "Gleaner's analysis for the Depot 7 disagreement (Week 35): no manual "
                "baseline",
}
ALLOCATION_RULE = (
    "Shared costs (the platform licence and Frances's weekly review) are split between Gleaner "
    "and Plumbline in proportion to each agent's directly attributed human minutes in the "
    "period. Each shared cost is allocated once; any cent left by rounding goes to the agent "
    "with the larger share. The platform team's minutes are logged against each agent in the "
    "record and are attributed as logged")
REFUSE_EARLY = ("Usage before Week 46 is unknown: it was never logged. The lab refuses to "
                "compute it and does not estimate it")


class Figure(dict):
    """One reported figure: value, unit, evidence category and basis. Figures from different
    measures are never added together, so a Figure refuses addition."""

    def __add__(self, other):
        raise TypeError("The four measures are reported separately and never added")

    __radd__ = __add__


def figure(value, unit, evidence, basis=""):
    if evidence not in EVIDENCE:
        raise ValueError(f"Every figure carries an evidence category: {evidence!r}")
    return Figure(value=value, unit=unit, evidence=evidence, basis=basis)


def money(x):
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def labour_cost(minutes):
    """Minutes of people's time at the stated fictional loaded rate."""
    return money(Decimal(minutes) * LOADED_RATE_PER_HOUR / 60)


# ----- Usage (MAW-D83): from Week 46 only ---------------------------------------------------

def _count(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a whole number, zero or more")
    return value


def log_usage(wf, request_id, tokens_in, tokens_out, retries, tool_calls, logged_by="platform"):
    """One task's usage, as the platform counts it: tokens in and out (retries included),
    retries, tool calls. Refused for any request before logging began: that usage is
    unknown, and the record does not invent it."""
    r = wf.requests.get(request_id)
    if r is None:
        raise ValueError(f"No request {request_id!r}")
    if r.submitted_at < USAGE_FROM:
        raise ValueError(REFUSE_EARLY)
    if logged_by not in wf.people:
        raise ValueError("Usage is logged by a named person or team")
    if any(x.get("what") == "usage" and x.get("request_id") == request_id for x in wf.runs):
        raise ValueError(f"Usage for {request_id} is already logged")
    done = request_id in wf.executed
    wf.record("automation_ran", r.agent_id, r.agent_id, what="usage", request_id=request_id,
              task=r.task, executed=done, reached_client=done and r.task == POST_TASK,
              reviewed_by="", tokens_in=_count(tokens_in, "Tokens in"),
              tokens_out=_count(tokens_out, "Tokens out"), retries=_count(retries, "Retries"),
              tool_calls=_count(tool_calls, "Tool calls"), logged_by=logged_by)


def usage_price(row):
    return money(Decimal(row["tokens_in"]) * PRICE_PER_MILLION_TOKENS_IN / 1_000_000
                 + Decimal(row["tokens_out"]) * PRICE_PER_MILLION_TOKENS_OUT / 1_000_000
                 + Decimal(row["tool_calls"]) * PRICE_PER_TOOL_CALL)


def usage_rows(wf, lo, hi):
    """Usage records for requests submitted from lo to hi. Refused for any period that
    starts before logging began."""
    if lo < USAGE_FROM:
        raise ValueError(REFUSE_EARLY)
    out = []
    for x in wf.runs:
        if x.get("what") != "usage":
            continue
        r = wf.requests[x["request_id"]]
        if lo <= r.submitted_at < hi:
            out.append(dict(x, submitted_at=r.submitted_at, work_week=request_week(r),
                            price=usage_price(x)))
    return out


def unlogged_requests(wf):
    """Requests from Week 46 on with no usage record (should be none), and how many requests
    before logging began have no usage record (all of them: unknown)."""
    logged = {x["request_id"] for x in wf.runs if x.get("what") == "usage"}
    late = sorted(k for k, r in wf.requests.items() if r.submitted_at >= USAGE_FROM
                  and k not in logged)
    early = sum(1 for r in wf.requests.values() if r.submitted_at < USAGE_FROM)
    return {"missing_from_week46": late, "before_logging_unknown": early}


# ----- Reading the record by work week ------------------------------------------------------

_KEY = re.compile(r"^W(\d+)-\d+-\d+$")
_PERIOD = re.compile(r"period (\d+)")
_STATUS = re.compile(r"\bW(\d+)-\d\d\b")
_WATCH = "reopening watch"


def request_week(r):
    """The week of work a request belongs to: a Monday publication or posting belongs to the
    report week before it; everything else to the week it was made."""
    week = week_of(r.submitted_at)
    if r.task in MONDAY_TASKS and r.submitted_at < at(week, 1, 12, 0):
        return week - 1
    return week


def efforts(wf):
    """Every logged block of human time, with its subject and the week of work it belongs
    to: a brief's own week, a report's period, or else the week it was logged."""
    out = []
    for e in wf.log:
        if e.type != "effort_logged":
            continue
        d = e.data
        m = _KEY.match(e.subject)
        if m:
            week = int(m.group(1))
        elif e.subject in wf.requests and wf.requests[e.subject].agent_id == "gleaner":
            week = week_of(wf.requests[e.subject].submitted_at)
        else:
            p = _PERIOD.search(d["note"]) or _STATUS.search(d["note"])
            week = int(p.group(1)) if p else week_of(d["at"])
        out.append(dict(d, subject=e.subject, work_week=week))
    return out


def _brief_review(x):
    return (x["agent_id"] == "gleaner" and x["category"] == "verification"
            and (x["note"] == "accepted" or x["note"].startswith("returned")))


def _later_wrong(x):
    """Correction of an output after it was accepted: not the correction of a returned one."""
    return (x["agent_id"] == "gleaner" and x["category"] == "rework"
            and not x["note"].startswith("corrected and re-reviewed"))


def brief_outcomes(wf, weeks, rows=None):
    """Gleaner's briefs by week: accepted at first review, returned, later found wrong, and
    correct accepted (the only ones a denominator or a time-saved figure may count)."""
    rows = efforts(wf) if rows is None else rows
    out = {}
    for w in weeks:
        acc = [x for x in rows if _brief_review(x) and x["work_week"] == w
               and x["note"] == "accepted"]
        ret = [x for x in rows if _brief_review(x) and x["work_week"] == w
               and x["note"].startswith("returned")]
        wrong = [x for x in rows if _later_wrong(x) and x["work_week"] == w]
        out[w] = {"accepted": len(acc), "returned": len(ret), "later_wrong": len(wrong),
                  "correct_accepted": max(0, len(acc) - len(wrong))}
    return out


def summary_weeks(wf):
    """Report weeks for which a weekly summary was issued: published by Plumbline, or its
    draft reviewed and published by Hana while it was restricted."""
    weeks = set()
    for r in wf.requests.values():
        if r.agent_id != "plumbline" or r.request_id not in wf.executed:
            continue
        if r.task == "publish_internal_summary":
            weeks.add(request_week(r))
    for x in efforts(wf):
        if x["agent_id"] == "plumbline" and x["note"].startswith("draft reviewed and published"):
            weeks.add(x["work_week"])
    return weeks


def recorded_weeks(wf, upto):
    """The weeks the record holds any agent work for, to the week given. Weeks it does not
    hold are not estimated."""
    weeks = {x["work_week"] for x in efforts(wf) if x["agent_id"] in AGENTS}
    weeks |= {week_of(r.submitted_at) for r in wf.requests.values() if r.agent_id in AGENTS}
    return sorted(w for w in weeks if w <= upto)


# ----- The four measures --------------------------------------------------------------------

def gross_time_saved(wf, weeks):
    """C13-01: human work displaced, only against comparable manual work with a credible
    baseline, adjusted for volume (no more than people did by hand), quality (correct
    accepted outputs only) and complexity (stated). Work with no baseline is unmeasured."""
    b, s = BASELINES["brief"], BASELINES["summary"]
    briefs = brief_outcomes(wf, weeks)
    counted = {w: min(v["correct_accepted"], b["manual_volume"]) for w, v in briefs.items()}
    issued = summary_weeks(wf)
    summaries = {w: int(w in issued) for w in weeks}
    brief_minutes = sum(counted.values()) * b["minutes"]
    summary_minutes = sum(summaries.values()) * s["minutes"]
    produced = sum(v["accepted"] for v in briefs.values())
    return {
        "brief": figure(brief_minutes, "minutes", BASELINE_ESTIMATE,
                        f"{sum(counted.values())} briefs counted x {b['minutes']} min "
                        f"({b['source']}); {produced} accepted at first review in these "
                        f"weeks, of which {sum(v['correct_accepted'] for v in briefs.values())}"
                        f" still correct"),
        "summary": figure(summary_minutes, "minutes", BASELINE_ESTIMATE,
                          f"{sum(summaries.values())} summaries x {s['minutes']} min "
                          f"({s['source']})"),
        "total": figure(brief_minutes + summary_minutes, "minutes", BASELINE_ESTIMATE,
                        "Briefs and summaries only; every other output unmeasured"),
        "unmeasured": {k: figure(None, "minutes", NOT_MEASURED, v)
                       for k, v in sorted(UNMEASURED_WORK.items())},
        "assumptions": [VOLUME_ASSUMPTION, QUALITY_ASSUMPTION, COMPLEXITY_ASSUMPTION],
        "by_week": {w: {"briefs_counted": counted[w], "summaries": summaries[w]}
                    for w in weeks},
    }


def human_minutes(wf, weeks, agents=AGENTS, rows=None):
    """Every logged minute of people's time on the agents in those weeks, by person and by
    kind. Transferred work stays in: the research desk's minutes are a cost, not a saving."""
    rows = efforts(wf) if rows is None else rows
    by_person, by_category, total = {}, {}, 0
    for x in rows:
        if x["agent_id"] in agents and x["work_week"] in weeks:
            by_person[x["person_id"]] = by_person.get(x["person_id"], 0) + x["minutes"]
            by_category[x["category"]] = by_category.get(x["category"], 0) + x["minutes"]
            total += x["minutes"]
    return {"total": total, "by_person": dict(sorted(by_person.items())),
            "by_category": dict(sorted(by_category.items()))}


def net_released_capacity(wf, weeks):
    """Gross time saved less every logged minute around the agents: a baseline-based estimate
    (C13-10). Beside it, a separate adjusted estimate that also takes off Frances's estimated
    weekly review (C13-06), the cost boundary of cost per accepted outcome. The measured-effort
    figure in "value" is never changed by the adjustment."""
    gross = gross_time_saved(wf, weeks)
    created = human_minutes(wf, weeks)
    net = gross["total"]["value"] - created["total"]
    review = REVIEW_MINUTES_ESTIMATE * len(list(weeks))
    return {
        "value": figure(net, "minutes", NET_ESTIMATE,
                        "Gross time saved less every logged minute of checking, correction, "
                        "coordination, exceptions and administration around the agents, "
                        "including the research desk's transferred minutes"),
        "adjusted": figure(net - review, "minutes", ADJUSTED_ESTIMATE,
                           f"The figure beside it less Frances's weekly review, "
                           f"{REVIEW_MINUTES_ESTIMATE} min assumed for each of the "
                           f"{len(list(weeks))} weeks ({review} min), not logged: the same "
                           "boundary as cost per accepted outcome"),
        "review_estimate": figure(review, "minutes", ESTIMATE,
                                  f"Frances's weekly review, {REVIEW_MINUTES_ESTIMATE} min a "
                                  "week, not logged"),
        "created": figure(created["total"], "minutes", MEASURED_EFFORT,
                          "Minutes people logged on Gleaner and Plumbline"),
        "created_by_person": created["by_person"],
        "created_by_category": created["by_category"],
        "not_included": [
            "Frances's weekly review of the agents: not logged in the record; taken off in "
            "the adjusted estimate only",
            "Development time (practice brief, reading reports): not agent work",
            "Work beside the client's planning agent: no time saved to net it against; "
            "reported with the flagging economics",
        ],
    }


def realized_savings(wf):
    """Only an expenditure the record shows was avoided or reduced counts. Time released is
    not a financial saving: no payroll line, fee or invoice changed unless one is recorded."""
    rows = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == "cost_avoided"]
    if not rows:
        return {"value": figure("none demonstrated", "money", RECORDED_EXPENDITURE,
                                "No avoided or reduced expenditure is on the record"),
                "items": []}
    items = [figure(Decimal(_one(d, "Amount")), "money", RECORDED_EXPENDITURE,
                    f"{d.decision_id}: {d.choice} ({_one(d, 'Where recorded')})")
             for d in rows]
    return {"value": figure(sum((i["value"] for i in items), Decimal("0")), "money",
                            RECORDED_EXPENDITURE, "Sum of recorded avoided expenditure only"),
            "items": items}


def record_avoided_cost(wf, description, amount, where_recorded, how, recorded_by):
    """Record an expenditure actually avoided or reduced, with where it shows. Without such a
    record, realized financial savings are none."""
    if how not in ("avoided", "reduced"):
        raise ValueError("A financial saving is an expenditure avoided or reduced")
    value = Decimal(str(amount))
    if not value.is_finite() or value <= 0:
        raise ValueError("State the amount avoided or reduced")
    for text, label in ((description, "What was avoided"), (where_recorded, "Where it shows")):
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"{label} must be written down")
    return record_decision(wf, "cost_avoided", "economics", description.strip(),
                           f"Expenditure {how}, shown in {where_recorded.strip()}",
                           recorded_by, [f"Amount: {money(value)}",
                                         f"Where recorded: {where_recorded.strip()}",
                                         f"How: {how}"])


def business_value(wf):
    """Only outcomes the record shows were measured. Everything else is 'not measured'; no
    outcome is valued in money unless a measured value in money is on the record."""
    measured = []
    for (agent_id, period), card in sorted(wf.scorecards.items()):
        for o in card.get("outcomes", ()):
            if o.get("status") == "measured":
                measured.append(figure(o["value"], o.get("unit", "count"), MEASURED_OUTCOME,
                                       f"{agent_id} {period}: {o['measure']} ({o['source']})"))
    for r in wf.outcome_reports:
        measured.append(figure(r["value"], r.get("unit", "count"), MEASURED_OUTCOME,
                               f"{r['agent_id']} {r['period']}: {r['measure']} "
                               f"({r['source']})"))
    return {"measured_outcomes": measured,
            "in_money": figure("not measured", "money", NOT_MEASURED,
                               "No outcome is valued in money on the record"),
            "not_measured": [
                figure("not measured", "money", NOT_MEASURED, "The Depot 7 advice: Kellbrook's "
                       "estimate of Harrowmere's saving is advice, not an outcome; Maud's "
                       "decision is not recorded"),
                figure("not measured", "count", NOT_MEASURED, "Client confidence"),
                figure("not measured", "minutes", NOT_MEASURED, "Speed to the client from "
                       "posting: no measure of when Harrowmere used a posted status"),
                figure("not measured", "count", NOT_MEASURED, "The briefs beyond the twelve "
                       "people wrote by hand: what they were used for")]}


# LISTING 13.1 START
def four_measures(wf, weeks):
    """The four measures, each in its own field with its own unit and evidence.
    There is no total: they are different claims. Each figure refuses addition,
    so no one can add time saved to money saved by accident."""
    return {"weeks": list(weeks),
            "gross_time_saved": gross_time_saved(wf, weeks),
            "net_released_capacity": net_released_capacity(wf, weeks),
            "realized_financial_savings": realized_savings(wf),
            "business_value": business_value(wf)}
# LISTING 13.1 END


# ----- Costs from Week 46: usage, platform, people (C13-02) ---------------------------------

def _period(weeks):
    weeks = sorted(weeks)
    if weeks[0] < FIRST_USAGE_WEEK:
        raise ValueError(REFUSE_EARLY)
    return at(weeks[0], 1), at(weeks[-1] + 2, 1)


def operating_costs(wf, weeks):
    """Weeks 46 on: usage, the platform licence and the people's time around the agents,
    each priced and kept apart. Whether the human time costs more than usage is read off."""
    lo, hi = _period(weeks)
    rows = [x for x in usage_rows(wf, max(lo, USAGE_FROM), hi) if x["work_week"] in weeks
            and x["agent_id"] in AGENTS]
    usage = sum((x["price"] for x in rows), Decimal("0"))
    minutes = human_minutes(wf, weeks)
    human = labour_cost(minutes["total"])
    review = labour_cost(REVIEW_MINUTES_ESTIMATE * len(weeks))
    fee = money(PLATFORM_FEE_PER_WEEK * len(weeks))
    n = len(weeks)
    weekly = (usage + fee + human) / n
    return {
        "weeks": list(weeks),
        "usage": figure(money(usage), "money", USAGE_MEASURED,
                        f"{len(rows)} tasks priced at the stated fictional unit prices"),
        "platform_fee": figure(fee, "money", RECORDED_EXPENDITURE,
                               f"{n} weeks x {PLATFORM_FEE_PER_WEEK}"),
        "human_time": figure(human, "money", MEASURED_EFFORT,
                             f"{minutes['total']} min at {LOADED_RATE_PER_HOUR} an hour "
                             "(fictional loaded rate)"),
        "human_minutes": figure(minutes["total"], "minutes", MEASURED_EFFORT,
                                "Logged on Gleaner and Plumbline"),
        "review_estimate": figure(review, "money", ESTIMATE,
                                  f"Frances's weekly review, {REVIEW_MINUTES_ESTIMATE} min a "
                                  "week, not logged"),
        "technology_spend": figure(money(usage + fee), "money", TECH_SPEND,
                                   "Usage (measured from Week 46) and the platform licence "
                                   "(invoiced): the total technology spend"),
        "human_exceeds_usage": human > usage,
        "human_to_usage_ratio": (money(human / usage) if usage else None),
        "human_exceeds_usage_and_fee": human > usage + fee,
        # C13-07: the broader comparison, people's time against all technology spend
        "human_to_technology_ratio": (money(human / (usage + fee)) if usage + fee else None),
        "annualized_operating_cost": figure(money(weekly * WEEKS_A_YEAR), "money", PROJECTION,
                                            f"Average of Weeks {weeks[0]} to {weeks[-1]} x "
                                            f"{WEEKS_A_YEAR}: usage, licence and human time; "
                                            "a projection, not actual expenditure"),
        "annualized_adjusted": figure(money((weekly + review / n) * WEEKS_A_YEAR), "money",
                                      ADJUSTED_PROJECTION,
                                      "As the annualized operating cost, with Frances's "
                                      f"estimated review ({REVIEW_MINUTES_ESTIMATE} min a week) "
                                      "added: the boundary of cost per accepted outcome"),
    }


# ----- C13-03: cost per accepted outcome ----------------------------------------------------

def _label(x):
    n, c, p = x["note"], x["category"], x["person_id"]
    if x["agent_id"] == "gleaner":
        if n == "accepted":
            return "first review of accepted briefs"
        if n.startswith("returned"):
            return "first review of rejected (returned) briefs"
        if n.startswith("corrected and re-reviewed"):
            return "correction of rejected briefs"
        if c == "rework":
            return "correction of accepted briefs later found wrong"
        if n.startswith(_WATCH):
            return "first review of the watch gathering and its report"
        if n.startswith("look-back"):
            return "look-back checks of accepted briefs"
    else:
        if n.startswith("evidence sample"):
            return "Hana's read before publication"
        if n.startswith("read after posting"):
            return "read after posting"
        if n.startswith("returned to its lead"):
            return "statuses returned before publication (rejected)"
        if n.startswith("draft reviewed and published"):
            return "draft reviewed and published by a person (restricted)"
        if c == "exception":
            return "clearing stopped items"
    if c == "administration":
        return "platform team administration" if p == "platform" else \
            f"oversight and administration ({p})"
    if c == "coordination":
        return "coordination"
    return f"{c} ({p})"


def _plumbline_outcomes(wf, weeks, statuses_per_summary):
    issued = summary_weeks(wf)
    out = {}
    for w in weeks:
        if w not in issued:
            out[w] = {"issued": False, "statuses": 0, "read": 0, "supported": 0,
                      "returned": 0, "unread": 0, "later_wrong": 0, "correct_accepted": 0}
            continue
        restricted = any(x["agent_id"] == "plumbline" and x["work_week"] == w and
                         x["note"].startswith("draft reviewed and published")
                         for x in efforts(wf))
        samples = [x for x in wf.samples if x["agent_id"] == "plumbline" and x["period"] == w]
        read, found = set(), set()
        for s in samples[-1:]:
            for k, f in {**s["readings"], **s["material"]}.items():
                read.add(k)
                if f:
                    found.add(k)
        for d in wf.decisions.values():
            if d.kind == "posting_read":
                read |= {x[len("Read: "):] for x in d.evidence if x.startswith("Read: ")
                         and _STATUS.search(x) and int(_STATUS.search(x).group(1)) == w}
        wrong = {x for d in wf.decisions.values() if d.kind == "authority_stop"
                 for x in re.findall(r"W\d+-\d\d", " ".join(d.evidence))
                 if int(x[1:].split("-")[0]) == w}
        n = statuses_per_summary
        if restricted:
            read = {f"W{w}-{p + 1:02d}" for p in range(n)}
        supported = len(read - found - wrong)
        out[w] = {"issued": True, "statuses": n, "read": len(read), "supported": supported,
                  "returned": len(found), "unread": n - len(read), "later_wrong": len(wrong),
                  "correct_accepted": supported}
    return out


def _watch_outcomes(wf, weeks):
    out = {}
    for w in weeks:
        reports = [d for d in wf.decisions.values() if d.kind == "reopening_watch_report"
                   and f"Week {w}" in d.evidence]
        sent = [d for d in wf.decisions.values() if d.kind == "reopening_watch_read"
                and d.choice == f"Week {w} report sent back"]
        out[w] = {"reports": len(reports), "sent_back": len(sent),
                  "correct_accepted": 1 if reports and not sent else 0}
    return out


def allocate_shared(total, weights):
    """Split one shared cost once, in proportion to the weights; the parts sum exactly to the
    total. The rounding remainder goes to the largest weight (ties: first in order)."""
    total = money(total)
    keys = sorted(weights)
    whole = sum(weights[k] for k in keys)
    if whole <= 0:
        raise ValueError("A shared cost needs a basis to allocate it")
    parts = {k: money(total * Decimal(weights[k]) / Decimal(whole)) for k in keys}
    big = max(keys, key=lambda k: (weights[k], -keys.index(k)))
    parts[big] += total - sum(parts.values())
    return parts


def shared_costs(wf, weeks):
    """The shared pool for the period: the platform licence and Frances's weekly review, each
    allocated once between the two agents by the stated rule."""
    rows = efforts(wf)
    direct = {a: human_minutes(wf, weeks, (a,), rows)["total"] for a in AGENTS}
    pool = {"platform licence": figure(money(PLATFORM_FEE_PER_WEEK * len(weeks)), "money",
                                       RECORDED_EXPENDITURE, f"{len(weeks)} weeks"),
            "Frances's weekly review": figure(labour_cost(REVIEW_MINUTES_ESTIMATE * len(weeks)),
                                              "money", ESTIMATE,
                                              f"{REVIEW_MINUTES_ESTIMATE} min a week, not "
                                              "logged")}
    allocation = {name: allocate_shared(f["value"], direct) for name, f in pool.items()}
    return {"rule": ALLOCATION_RULE, "basis_minutes": direct, "pool": pool,
            "allocation": allocation,
            "total": money(sum((f["value"] for f in pool.values()), Decimal("0")))}


def cost_per_accepted_outcome(wf, agent_id, weeks, statuses_per_summary=32):
    """C13-03. Numerator: every cost incurred in the stated period (usage, the allocated share
    of shared costs, people's checking, correction and oversight, failed attempts, rejected
    outputs and the correction of accepted outputs later found wrong). Denominator: only
    outcomes accepted and still correct. Before Week 46 only human effort is known: usage is
    unknown, so the figure is human effort only and says so."""
    if agent_id not in AGENTS:
        raise ValueError(f"Cost per accepted outcome is computed for Kellbrook's agents: "
                         f"{agent_id!r}")
    weeks = sorted(weeks)
    full = weeks[0] >= FIRST_USAGE_WEEK
    rows = efforts(wf)
    items = {}
    for x in rows:
        if x["agent_id"] == agent_id and x["work_week"] in weeks:
            k = _label(x)
            items[k] = items.get(k, 0) + x["minutes"]
    minutes = sum(items.values())
    lines = [{"item": k, "minutes": v, "cost": labour_cost(v), "evidence": MEASURED_EFFORT}
             for k, v in sorted(items.items())]
    failed = [r for r in wf.requests.values() if r.agent_id == agent_id and
              request_week(r) in weeks and r.request_id not in wf.executed]
    if full:
        use = [x for x in usage_rows(wf, USAGE_FROM, at(weeks[-1] + 2, 1))
               if x["agent_id"] == agent_id and x["work_week"] in weeks]
        failed_ids = {r.request_id for r in failed}
        u_ok = sum((x["price"] for x in use if x["request_id"] not in failed_ids), Decimal("0"))
        u_failed = sum((x["price"] for x in use if x["request_id"] in failed_ids), Decimal("0"))
        retries = sum(x["retries"] for x in use)
        shared = shared_costs(wf, weeks)
        share = {k: v[agent_id] for k, v in shared["allocation"].items()}
        lines.append({"item": "usage, completed tasks", "minutes": None, "cost": money(u_ok),
                      "evidence": USAGE_MEASURED})
        lines.append({"item": f"usage, failed or refused attempts ({len(failed)})",
                      "minutes": None, "cost": money(u_failed), "evidence": USAGE_MEASURED})
        for k, v in sorted(share.items()):
            lines.append({"item": f"allocated share: {k}", "minutes": None, "cost": v,
                          "evidence": shared["pool"][k]["evidence"]})
    else:
        retries = None
        lines.append({"item": "usage", "minutes": None, "cost": None,
                      "evidence": USAGE_UNKNOWN})
    # LISTING 13.2 START
    numerator = money(sum((x["cost"] for x in lines if x["cost"] is not None),
                          Decimal("0")))
    if agent_id == "gleaner":
        briefs = brief_outcomes(wf, weeks, rows)
        watch = _watch_outcomes(wf, weeks)
        den = {"briefs accepted and still correct":
                   sum(v["correct_accepted"] for v in briefs.values()),
               "watch gatherings reviewed, report accepted":
                   sum(v["correct_accepted"] for v in watch.values())}
        excluded = {"briefs rejected at first review":
                        sum(v["returned"] for v in briefs.values()),
                    "briefs accepted, later found wrong":
                        sum(v["later_wrong"] for v in briefs.values()),
                    "failed or refused requests": len(failed)}
        produced = {"briefs accepted at first review":
                        sum(v["accepted"] for v in briefs.values())}
    else:
        out = _plumbline_outcomes(wf, weeks, statuses_per_summary)
        den = {"statuses read and supported":
                   sum(v["correct_accepted"] for v in out.values())}
        excluded = {"statuses returned before publication":
                        sum(v["returned"] for v in out.values()),
                    "statuses posted and later found wrong":
                        sum(v["later_wrong"] for v in out.values()),
                    "statuses issued unread: correctness not established":
                        sum(v["unread"] for v in out.values()),
                    "failed or refused requests": len(failed)}
        produced = {"summaries issued": sum(v["issued"] for v in out.values())}
    denominator = sum(den.values())
    # LISTING 13.2 END
    return {"agent": agent_id, "weeks": weeks,
            "period": f"Weeks {weeks[0]} to {weeks[-1]}, by week of work",
            "fully_measured": full,
            "numerator": figure(numerator, "money", USAGE_MEASURED if full else MEASURED_EFFORT,
                                "every incurred cost" if full else
                                "human effort only: usage before Week 46 is unknown"),
            "numerator_items": lines, "human_minutes": minutes, "retries": retries,
            "denominator": figure(denominator, "outcomes", MEASURED_EFFORT,
                                  "accepted and still correct only"),
            "denominator_items": den, "excluded_from_denominator": excluded,
            "produced": produced,
            "per_outcome": figure(money(numerator / denominator) if denominator else None,
                                  "money", USAGE_MEASURED if full else MEASURED_EFFORT,
                                  "numerator / denominator"),
            "minutes_per_outcome": (round(minutes / denominator, 1) if denominator else None),
            "allocation_rule": ALLOCATION_RULE if full else None}


# ----- Where the time went: by recorded decision --------------------------------------------

_MOVE = re.compile(r"^(\w+) ([+-]\d+) min a week$")
_STOPS = re.compile(r"^(\w+) -(\d+) min a week from Week (\d+): (.+) stops$")
_TIME = re.compile(r"^Time: (transferred|removed|reinvested|undone): (.+?) \((\w+) (\d+) min a "
                   r"week(?: to (\w+))?, from Week (\d+)\)$")


def time_line(kind, what, person, minutes, from_week, to=""):
    """The line a Chapter 13 decision carries for each block of time it moves."""
    if kind not in TIME_CLASSES:
        raise ValueError(f"Time is {', '.join(TIME_CLASSES)}: {kind!r}")
    to_text = f" to {to}" if to else ""
    return f"Time: {kind}: {what} ({person} {minutes} min a week{to_text}, from Week {from_week})"


def where_time_went(wf):
    """Each block of time the record shows moving, classified by the decision that moved it.
    Transferred is never eliminated: the receiving person's minutes stay a cost."""
    rows = []
    for d in sorted(wf.decisions.values(), key=lambda d: (d.decided_at, d.decision_id)):
        if d.kind == "capacity_allocation":
            moves = [m for m in map(_MOVE.match, d.evidence) if m]
            give = [m for m in moves if m.group(2).startswith("-")]
            take = [m for m in moves if m.group(2).startswith("+")]
            start = [x for x in d.evidence if x.startswith("From Week ")]
            for g, t in zip(give, take):
                rows.append({"class": "transferred", "what": d.choice, "from": g.group(1),
                             "to": t.group(1), "minutes_given": -int(g.group(2)),
                             "minutes_taken": int(t.group(2)),
                             "from_week": int(start[0].split()[-1]) if start else None,
                             "decision": d.decision_id,
                             "evidence": PLANNED, "eliminated": 0})
        for m in filter(None, map(_STOPS.match, d.evidence)):
            rows.append({"class": "removed", "what": m.group(4), "from": m.group(1), "to": "",
                         "minutes_given": int(m.group(2)), "minutes_taken": 0,
                         "from_week": int(m.group(3)), "decision": d.decision_id,
                         "evidence": PLANNED, "eliminated": int(m.group(2)),
                         "note": "Removed by decision; if the flagged reviews bring part of it "
                                 "back, that part was not removed"})
        if d.kind == "protected_time" and d.subject == "practice brief":
            rows.append({"class": "reinvested", "what": "Teodor's practice brief, reviewed "
                         "every Friday at two", "from": "", "to": "teodor and frances",
                         "minutes_given": 0, "minutes_taken": 60, "from_week": 39,
                         "decision": d.decision_id, "evidence": MEASURED_EFFORT,
                         "eliminated": 0, "note": "Development time, not agent work: 30 min "
                                                  "each, logged"})
        if d.kind == "review_decision" and d.subject == "Depot 7 reopening conditions":
            rows.append({"class": "reinvested", "what": "The Depot 7 reopening watch: real "
                         "work within a boundary, part of Teodor's development",
                         "from": "", "to": "teodor", "minutes_given": 0, "minutes_taken": 45,
                         "from_week": 39, "decision": d.decision_id,
                         "evidence": MEASURED_EFFORT, "eliminated": 0,
                         "note": "An operational responsibility: it cannot simply stop "
                                 "(C13-04)"})
        for m in filter(None, map(_TIME.match, d.evidence)):
            kind, what, person, n, to, week = m.groups()
            rows.append({"class": kind, "what": what, "from": person, "to": to or "",
                         "minutes_given": int(n) if kind != "reinvested" else 0,
                         "minutes_taken": int(n) if kind in ("transferred", "reinvested")
                         else 0, "from_week": int(week), "decision": d.decision_id,
                         "evidence": PLANNED,
                         "eliminated": int(n) if kind == "removed" else 0})
    rows.append({"class": "undone", "what": "Planning-agent recommendations that would have "
                 "needed Kellbrook's view but were not flagged: unknown in number", "from": "",
                 "to": "", "minutes_given": None, "minutes_taken": None, "from_week": 37,
                 "decision": _first(wf, "request", "flagging"), "evidence": NOT_ESTABLISHED,
                 "eliminated": 0, "note": "Zero flagged is not evidence that none needed "
                                          "attention"})
    return rows


def _first(wf, kind, subject):
    found = [d.decision_id for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
             if d.kind == kind and d.subject == subject]
    return found[0] if found else ""


def eliminated_minutes(rows):
    """Minutes a week nobody does any more by decision. Transferred minutes are never here."""
    return sum(r["eliminated"] for r in rows if r["class"] == "removed")


# ----- The flagging request: removed, transferred or undone ---------------------------------

FLAG_REVIEW_MINUTES = 15                # Chapter 10's sensitivity: 15 min per flagged item
ORIGINAL_REVIEW_MINUTES = 45            # the Wednesday summary, stopped from Week 37 (D063)


def flagged(wf, week):
    """Flagged recommendations received from Harrowmere in a week, and Teodor's minutes on
    them, from the record."""
    lo, hi = at(week, 1), at(week + 1, 1)
    got = [x for x in wf.issues if x["subject"] == CLIENT_AGENT and lo <= x["time"] < hi
           and x["about"].startswith("Flagged for Kellbrook's view")]
    minutes = sum(x["minutes"] for x in efforts(wf) if x["agent_id"] == CLIENT_AGENT and
                  x["note"].startswith("flagged recommendation") and lo <= x["at"] < hi)
    return {"received": len(got), "minutes": minutes}


def flagging_economics(wf, weeks_measured, stopped_from=37):
    """The flagging case (carry-forward section 4): what was removed, what may come back, and
    what is not established. Zero flagged is recorded as an absence, never as none needed."""
    last = max(weeks_measured)
    avoided_weeks = [w for w in range(stopped_from, last + 1)]
    rows = {w: flagged(wf, w) for w in weeks_measured}
    measured_g02 = sum(x["minutes"] for x in efforts(wf) if x["agent_id"] == CLIENT_AGENT and
                       x["person_id"] == "teodor" and stopped_from <= week_of(x["at"]) <= last
                       and x["note"].startswith("planning agent's recommendations"))
    return {
        "original_weekly_review": figure(ORIGINAL_REVIEW_MINUTES, "minutes a week",
                                         MEASURED_EFFORT, "Teodor's Wednesday summary of every "
                                         "planning-agent recommendation, to Week 36"),
        "avoided_so_far": figure(ORIGINAL_REVIEW_MINUTES * len(avoided_weeks), "minutes",
                                 PLANNED, f"Weeks {stopped_from} to {last}: removed by "
                                 f"decision D063; Teodor's measured minutes on that summary in "
                                 f"those weeks: {measured_g02}"),
        "flagged_review_workload": {w: figure(r["minutes"], "minutes", MEASURED_EFFORT,
                                              f"{r['received']} flagged" + (
                                                  "; not established that none needed "
                                                  "Kellbrook's view" if not r["received"]
                                                  else ""))
                                    for w, r in rows.items()},
        "sustainable_net_capacity_released": figure(
            "not established", "minutes a week", NOT_ESTABLISHED,
            f"{len(weeks_measured)} weeks measured under the arrangement; zero flagged in a "
            "week is not evidence that nothing needed attention"),
        "realized_financial_savings": figure("none demonstrated", "money",
                                             RECORDED_EXPENDITURE,
                                             "No expenditure changed"),
        "classification": [
            "Removed: the weekly summary of every recommendation (45 min, D063)",
            f"Transferred: noticing which recommendations need Kellbrook's view, to "
            "Harrowmere's project office (Maud owns it)",
            f"Back to Teodor: each flagged item, {FLAG_REVIEW_MINUTES} min",
            "Possibly undone: anything that needed Kellbrook's view and was not flagged "
            "(not established)"],
    }


# ----- The report to Anjali: four lines, not one number --------------------------------------

def _one(d, key):
    head = key + ": "
    found = [x[len(head):] for x in d.evidence if x.startswith(head)]
    return found[0] if found else ""


def report_lines(wf, year_weeks, cost_weeks):
    """Four lines, each with its evidence and what is not known. No line is a total of the
    others, and there is no fifth line that adds them."""
    m = four_measures(wf, year_weeks)
    g, n = m["gross_time_saved"], m["net_released_capacity"]
    r, b = m["realized_financial_savings"], m["business_value"]
    c = operating_costs(wf, cost_weeks)
    return [
        f"Gross time saved, recorded weeks {year_weeks[0]} to {year_weeks[-1]}: "
        f"{g['total']['value']} min [{g['total']['evidence']}; briefs counted to the February "
        "volume; other work unmeasured]",
        f"Net released capacity, same weeks: {n['value']['value']} min [{n['value']['evidence']}"
        f"]; {n['created']['value']} min of checking, correction and oversight created, the "
        "research desk's transferred minutes included; adjusted for Frances's weekly review: "
        f"{n['adjusted']['value']} min [{n['adjusted']['evidence']}]",
        f"Realized financial savings: {r['value']['value']} [{r['value']['evidence']}]",
        f"Business value: {len(b['measured_outcomes'])} measured outcomes, counts only "
        f"[{MEASURED_OUTCOME}]; in money: {b['in_money']['value']}",
        f"Operating cost, Weeks {cost_weeks[0]} to {cost_weeks[-1]}: usage "
        f"{c['usage']['value']} [{c['usage']['evidence']}]; platform licence "
        f"{c['platform_fee']['value']} [{c['platform_fee']['evidence']}]; people's time "
        f"{c['human_time']['value']} [{c['human_time']['evidence']}]; people's time "
        f"{c['human_to_technology_ratio']} times all technology spend "
        f"({c['technology_spend']['value']}) and {c['human_to_usage_ratio']} times usage alone; "
        f"annualized {c['annualized_operating_cost']['value']} [{PROJECTION}], adjusted for "
        f"Frances's review {c['annualized_adjusted']['value']} [{ADJUSTED_PROJECTION}]",
        "Not known: usage before Week 46; what the briefs beyond the February volume were "
        "worth; whether anything unflagged needed Kellbrook's view; speed to the client",
    ]
