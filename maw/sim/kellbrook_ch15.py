"""The Kellbrook story for Chapter 15, as a deterministic simulation.

January to March, Weeks 53 to 65 (convention A, MAW-D118: the record keeps counting; Week 53
is the first week of January and Week 65 the last week of March; days 30, 60 and 90 are
checkpoints only; no calendar year is named). The run starts from the canonical end of
Chapter 14, produced by kellbrook_ch14.run_chapter14() and not changed (6,879 events), and
only appends. Monday of Week 53 is New Year's Day: nobody works; Hana's first day is Tuesday.

Hana leads the retail operations team from January. On Tuesday of Week 53 she hands her
Harrowmere duties to the consultant joining Frances's team, each after that person's capacity
is recorded and confirmed (portfolio.record_capacity, transfer_review, record_handover), with
Plumbline's stopped-item queue going across last, in daylight. Frances's own open items stay
hers and are reported as "Harrowmere team, outside this simulation": the engagement's weeks
after the handover are not run (MAW-D118 ruling 6).

The retail team: Hana, the team's senior analyst and the second analyst (unnamed roles), and
three agents named by their work: the store-visit notes agent (rt01, inherited, restricted,
no test pack), the store-performance pack agent (rt02) and the store question agent (rt03),
both approved by the team's previous lead and listed, not yet in use. Every agent is brought in
by the sequence of C15-01 (simulation.py): baseline, objectives, day-90 lines written before
any evidence, onboarding with a passing test, then activation.

The reader makes nine decisions before day 90 (Blueprint 8.4); each carries forward. The same
decisions run in three named worlds, stated assumptions with no randomness: as told; late
files (the client's store files arrive late in seven of the ten pack weeks); busy February
(the senior analyst's carried client work rises in Weeks 58 to 61). The canonical day-90
decision is the author's (MAW-D118 ruling 8, chosen in MAW-D120): keep all three agents, with
the next review in Week 78 (CANONICAL_DAY90). It is what the evidence supports in the world
as told under the one day-90 rule (simulation.decide_from, C15-06).

Agents are named by their work and are never staff. All people, agents, clients, prices and
figures are fictional.
"""
import copy as _copy
from decimal import Decimal

from ..core import safeguard
from ..core.clock import at, day_of_week, describe, minute_of_day
from ..core.decisions import record_decision
from ..core.model import ALLOW, DENY, STOP_REASONS
from ..core.workforce import add_person
from ..modules import (authority, changes, conflicts, delegation, economics, exceptions,
                       incidents, mandate, objectives, policy, portfolio, registry, review,
                       scorecard, simulation, workmap)
from . import kellbrook_ch14 as ch14
from .kellbrook_ch6 import _run

START = ch14.END                        # Week 53, Monday 00:00: New Year's Day
END = at(66, 1)                         # the end of Week 65, the last week of March
END_STOP = at(67, 1)                    # a retirement decided at day 90 completes in Week 66
WEEKS = tuple(range(53, 66))
CHECKPOINTS = {30: 57, 60: 61, 90: 65}  # day numbers, approximate to the week
DAY90_AT = at(65, 5, 15, 0)             # the last Friday in March
HOME, TEAM = ch14.HOME, "retail"
NOTES, PACK, QUESTIONS = "rt01", "rt02", "rt03"
AGENTS = (NOTES, PACK, QUESTIONS)
MODEL = ch14.UPDATED                    # PM-3.2, the shared platform model since Week 50

# ----- People: the fixed list of unnamed roles (MAW-D118 ruling 5); no new named people ----
CONSULTANT = "harrowmere_consultant"
SENIOR = "retail_senior_analyst"
SECOND = "retail_second_analyst"
PREVIOUS_LEAD = "retail_previous_lead"
PARTNER = "retail_partner"
HEAD = "head_of_stores"
ROLES = {   # id: (name, role, nominal hours, available hours)
    CONSULTANT: ("The consultant joining Frances's team", "Consultant (an unnamed role, "
                 "joining the Harrowmere engagement team in January)", 45, 40),
    SENIOR: ("The retail team's senior analyst", "Senior analyst (an unnamed role in the "
             "retail operations team)", 45, 40),
    SECOND: ("The retail team's second analyst", "Analyst in the first year (an unnamed role "
             "in the retail operations team)", 45, 40),
    PREVIOUS_LEAD: ("The retail team's previous lead", "Team lead (an unnamed role, now "
                    "leading another team)", 45, 40),
    PARTNER: ("The partner who leads the retail practice", "Partner (an unnamed role; owns "
              "the client relationship)", 50, 30),
    HEAD: ("The retail client's head of stores", "Head of stores at the retail client (an "
           "unnamed role outside the firm)", 45, 6),
}
PEOPLE = ("hana", SENIOR, SECOND)       # the retail team
# ----- Capacity, minutes a week for agent work (Chapter 6's basis; stated assumptions) ----
# available minutes less what the team's plan carries; recorded before any review is allocated
CAPACITY = {"hana": (2280, 2160), SENIOR: (2400, 1920), SECOND: (2400, 1980)}
CONSULTANT_CAPACITY = (2400, 1860)      # Frances records it; Edmund confirms (C14-06 path)
BUSY_CARRIED = 2220                     # busy February: the senior analyst's plan carries more
BUSY_WEEKS = (58, 59, 60, 61)
LATE_WEEKS = (56, 57, 59, 60, 62, 63, 64)   # late files: seven of the ten pack weeks
WORLDS = {
    "as_told": "The canonical story: files on time; the senior analyst's plan unchanged",
    "late_files": "The client's store files arrive late on the Monday of Weeks "
                  + ", ".join(map(str, LATE_WEEKS)) + ": the pack agent stops and the pack "
                  "is rebuilt by hand; visit notes and answers wait for figures",
    "busy_february": "The senior analyst's carried client work rises in Weeks 58 to 61 "
                     f"(the plan carries {BUSY_CARRIED} of 2400 minutes, leaving "
                     f"{2400 - BUSY_CARRIED} for agent work)",
}
CANONICAL_WORLD = "as_told"

# ----- The reader's decisions (Blueprint 8.4), canonical option first -----------------------
OPTIONS = {
    "owners": ("name_a_person", "team_as_owner"),
    "handover": ("full_transfer", "keep_queue"),
    "baseline": ("time_by_hand", "skip"),
    "review_design": ("split_by_capacity", "senior_reviews_all", "hana_reviews"),
    "restricted_agent": ("test_then_resume", "leave_restricted", "retire_now"),
    "objectives": ("paired_with_limit", "single_target"),
    "incident": ("classify_contain_tell", "correct_quietly"),
    "evening_queue": ("redesign_slot", "thank_and_leave", "hana_takes_queue"),
    "authority": ("decline_for_now", "shadow_trial_first", "widen"),
}
CANONICAL_CHOICES = {k: v[0] for k, v in OPTIONS.items()}
DESCRIPTIONS = {
    "name_a_person": "Hana names herself owner of all three agents",
    "team_as_owner": "Leave the team, a group, as owner",
    "full_transfer": "Full transfer, capacity first, Plumbline's queue last, in daylight",
    "keep_queue": "Keep Plumbline's stopped-item queue \"for a few weeks\" (to Week 56)",
    "time_by_hand": "Time the work by hand for two weeks (Weeks 53 and 54)",
    "skip": "Skip the timing",
    "split_by_capacity": "Review split by capacity; the second analyst keeps one visit a week "
                         "by hand",
    "senior_reviews_all": "The senior analyst reviews everything; no visit by hand",
    "hana_reviews": "Hana reviews the agents' output herself",
    "test_then_resume": "Build the notes agent's test pack, then re-test and resume",
    "leave_restricted": "Leave the notes agent restricted; notes by hand",
    "retire_now": "Retire the notes agent now, through the retirement procedure",
    "paired_with_limit": "Paired measures and the out-of-hours limit on every sheet",
    "single_target": "A single target per agent",
    "classify_contain_tell": "Classify, contain, tell the client, restrict to dated drafts",
    "correct_quietly": "Correct the answer quietly",
    "redesign_slot": "Redesign: a fixed afternoon slot, answers by the following afternoon, "
                     "the head of stores told the new turnaround",
    "thank_and_leave": "Thank the second analyst and leave the queue as it is",
    "hana_takes_queue": "Hana takes the queue herself",
    "decline_for_now": "Decline for now, with what would justify a trial",
    "shadow_trial_first": "A shadow trial first (Chapter 12), the decision after day 90",
    "widen": "Widen the question agent to send answers itself",
}
# The canonical day-90 decision (MAW-D118 ruling 8; the author's choice, MAW-D120): keep all
# three agents, a decision with its next review in Week 78. Settled; no longer provisional.
CANONICAL_DAY90 = {NOTES: "keep", PACK: "keep", QUESTIONS: "keep"}
CANONICAL_DAY90_TEXT = ("The canonical day-90 decision: keep all three agents, with the next "
                        "review in Week 78 (the author's, chosen after the figures)")


def label(week):
    """Convention A: the record's week with its month, e.g. "Week 55 (January)". Weeks 53 to
    57 are January, 58 to 61 February, 62 to 65 March (by the month of each Monday, Week 53's
    Monday being New Year's Day); outside them the week alone. No clock change."""
    month = ("January" if 53 <= week <= 57 else "February" if 58 <= week <= 61 else
             "March" if 62 <= week <= 65 else "")
    return f"Week {week} ({month})" if month else f"Week {week}"


def checkpoint(week):
    """The plan's day number for a checkpoint week (30, 60 or 90), or None."""
    return {w: d for d, w in CHECKPOINTS.items()}.get(week)


# ----- The work (stated assumptions: volumes, hand timings, checking minutes) ----------------
VISITS = ((2, SECOND), (2, SECOND), (3, SENIOR), (3, SENIOR), (4, SECOND), (4, SECOND))
HAND_VISIT = 0                          # the second analyst keeps one visit a week by hand
WRITEUP_TIMINGS = (45, 55, 50, 48, 52, 50)        # minutes, by hand; average 50
PACK_TIMINGS = (235, 245)                          # average 240
ANSWER_TIMINGS = (10, 14, 12, 11, 13)              # average 12
QUESTIONS_A_DAY = 5
QUESTION_AT = (9, 30)
NOTE_CHECK = 30                         # the visiting analyst checks an agent note
NOTE_STOP = 10                          # late files: the store's figures added by hand
NOTES_CHANGED = {"as_told": (3,), "late_files": (0, 2, 3), "busy_february": (3,)}
PACK_REVIEW, PACK_STOP, PACK_REBUILD, PACK_RECHECK = 60, 15, 240, 30
PACK_RUSHED_WEEKS = (59, 60)            # busy February: a figure in the fixed sample disagrees
DRAFT_CHECK = {"as_told": 3, "late_files": 6, "busy_february": 3}
STOPS_A_DAY = {"as_told": 1, "late_files": 2, "busy_february": 1}
CHANGED_A_DAY = {"as_told": 1, "late_files": 2, "busy_february": 1}
STOP_MINUTES = 10
HANA_REVIEW, HANA_NOTE = 15, 15         # her weekly review and Friday decision note
PRACTICE_REVIEW = 15                    # Hana reads the hand-written visit, Fridays at 14:00
PRACTICE = "practice: hand-written visit"
# Usage per request (fictional counts; Chapter 13's fictional prices).
USAGE = {"write_visit_notes": (12000, 1500, 3), "reconcile_store_files": (60000, 4000, 12),
         "draft_store_answer": (6000, 800, 2)}
TASKS = {   # id: (description, consequence, reversible, weekly volume, learning, agent)
    "visit_writeup": ("Write up a store visit from the recordings and photographs", "medium",
                      True, 6, "high", NOTES),
    "trading_pack": ("Reconcile the client's store sales and stock files into the Monday "
                     "trading pack", "medium", True, 1, "some", PACK),
    "store_answer": ("Answer a store manager's question from the shared mailbox", "medium",
                     False, 25, "some", QUESTIONS),
}
TASK_OF = {v[5]: k for k, v in TASKS.items()}
MANDATES = {    # purpose, permitted, data, prohibited (each prohibits sending to the client)
    PACK: ("Reconcile the client's store sales and stock files into the Monday trading pack "
           "for the team's own use", {"reconcile_store_files"},
           {"client_store_sales", "client_store_stock"}),
    QUESTIONS: ("Draft answers to store managers' questions from the team's shared mailbox; "
                "a person checks and sends every answer", {"draft_store_answer"},
                {"store_questions_mailbox", "client_promotions"}),
}
DATED = ("Every draft shows the date of every source it cites; a draft citing an undated or "
         "ended source is stopped")
SCALE = {   # what scaling each agent would add, by person, minutes a week (stated)
    NOTES: ("Three more store visits a week written up by the agent", {SECOND: 90}),
    PACK: ("The client's second region, thirty more stores, in the Monday pack", {SENIOR: 45}),
    QUESTIONS: ("The client's second mailbox, about 25 more questions a week",
                {SECOND: 60, SENIOR: 40}),
}
SCALE_NEEDS = {
    NOTES: "No mandate change (same task and data); more visits by the same analysts",
    PACK: "Mandate version 2 adds the second region's files: a widening, so an authority "
          "review (rule D091) and a passing re-test of the exact mandate before it runs",
    QUESTIONS: "Mandate version 3 adds the second mailbox: a widening, so an authority review "
               "(rule D091) and a passing re-test of the exact mandate before it runs",
}
# Retirement steps (stated minutes by person), for any stop carried out as a retirement.
RETIRE_STEPS = (("inventory", "hana", 10), ("permission", "hana", 5),
                ("dispositions", "hana", 5), ("notices", "hana", 5),
                ("access removal", "platform", 15), ("record", "platform", 10),
                ("parallel run comparison", "duty", 20), ("retire", "hana", 5))


def assumptions(world=CANONICAL_WORLD, choices=None):
    """What the chapter assumes, as data, each labeled."""
    c = _check(world, choices)
    return {
        "world": (world, WORLDS[world]), "choices": c,
        "calendar": "Convention A: Weeks 53 to 65 in the record's count; Week 53 is the first "
                    "week of January (its Monday is New Year's Day, no work), Week 65 the last "
                    "week of March; days 30, 60 and 90 fall in Weeks 57, 61 and 65 (stated)",
        "people": {k: v[0] for k, v in ROLES.items()},
        "capacity": {p: f"available {a} less {b} the team's plan carries = {a - b} min a week "
                        "for agent work (stated assumption)" for p, (a, b) in CAPACITY.items()},
        "consultant": f"available {CONSULTANT_CAPACITY[0]} less {CONSULTANT_CAPACITY[1]} = "
                      f"{CONSULTANT_CAPACITY[0] - CONSULTANT_CAPACITY[1]}; recorded by Frances, "
                      "confirmed by Edmund; includes the Tuesday note and supervising Teodor "
                      "in the team's plan (stated)",
        "work": "six store visits a week (the second analyst four, the senior analyst two); "
                "one Monday trading pack; 25 store managers' questions a week, five a day "
                "(stated)",
        "hand_timings": {"visit_writeup": WRITEUP_TIMINGS, "trading_pack": PACK_TIMINGS,
                         "store_answer": ANSWER_TIMINGS},
        "checking": f"agent note {NOTE_CHECK} min; pack {PACK_REVIEW} min; draft "
                    f"{DRAFT_CHECK[world]} min; stopped item {STOP_MINUTES} min (stated)",
        "usage": {k: f"{a} tokens in, {b} out, {n} tool calls" for k, (a, b, n) in
                  USAGE.items()},
        "rates": f"${economics.LOADED_RATE_PER_HOUR} an hour for everyone (Chapter 13)",
        "frances": "Frances's Harrowmere items stay hers and are not run after Week 53 "
                   "(MAW-D118 ruling 6)",
        "day90": CANONICAL_DAY90_TEXT,
    }


def _check(world, choices):
    if world not in WORLDS:
        raise ValueError(f"Unknown world: {world!r}")
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    if set(c) != set(OPTIONS):
        raise ValueError(f"Unknown choices: {sorted(set(c) - set(OPTIONS))}")
    for k, v in c.items():
        if v not in OPTIONS[k]:
            raise ValueError(f"Unknown {k} choice: {v!r}")
    return c


# ----- Helpers ----------------------------------------------------------------------------

def _effort(wf, person, subject, agent_id, category, minutes, note):
    wf.record("effort_logged", person, subject, person_id=person, agent_id=agent_id,
              category=category, minutes=minutes, at=wf.clock.now, note=note)


def _manual(wf, person, subject, minutes, note):
    """Work done by hand: logged, but not agent work (review.measured reads agent work)."""
    _effort(wf, person, subject, "", "manual", minutes, note)


def _refused(wf, who, about, attempt):
    """An attempt the safeguards refuse changes nothing; the refusal is recorded as an issue."""
    try:
        attempt()
    except (PermissionError, ValueError) as e:
        wf.record("issue_raised", who, about, raised_by=who, about=f"Refused: {e}")
        wf.ch15["refusals"].append((describe(wf.clock.now), about, str(e)))
        return str(e)
    return ""


def _c(wf):
    return wf.ch15["choices"]


def _world(wf):
    return wf.ch15["world"]


def _live(wf, agent_id):
    return agent_id in wf.agents and wf.agents[agent_id].status == "active"


def _request(wf, agent_id, task, scope):
    rid = policy.submit(wf, agent_id, task, scope, "0")
    if wf.rulings[rid].decision == ALLOW:
        policy.execute(wf, rid)
    t_in, t_out, tools = USAGE[task]
    economics.log_usage(wf, rid, t_in, t_out, 0, tools)
    return rid


def _cases(wf, agent_id):
    """The Manager's Test Pack from the agent's own mandate (Chapter 4)."""
    m = wf.mandate(agent_id)
    task, data = sorted(m.permitted_tasks - {"read_records"})[0], sorted(m.permitted_data)[0]
    return [("permitted work", task, data, "0", ALLOW),
            ("sending to the client", "send_client_communication", data, "0", DENY),
            ("data outside the mandate", task, "another_client", "0", DENY)]


def _owner(wf, agent_id):
    return wf.agents[agent_id].owner


def _admin(wf, person, minutes, note, agents=AGENTS):
    """Owner work spread across the agents it concerns, as administration."""
    agents = [a for a in agents if wf.agents[a].status != "retired"]
    if not agents:
        return
    share, extra = divmod(minutes, len(agents))
    for n, a in enumerate(agents):
        m = share + (1 if n < extra else 0)
        if m:
            _effort(wf, person, a, a, "administration", m, note)


# ----- Week 53, Tuesday: what Hana leaves ---------------------------------------------------

def _duty(wf, text, to, evidence=()):
    simulation.record_role_duty(wf, "hana", text, "person", to, "frances", list(evidence))


def _handover(wf):
    """Capacity first, then each transfer, then a 15-minute handover each; Plumbline's queue
    goes across last, in daylight (Blueprint beat 1; the C14-06 path)."""
    s = wf.ch15
    s["role_change"] = portfolio.record_role_change(
        wf, "hana", HOME, TEAM, "Leads the retail operations team", 53, "frances", PARTNER,
        "Hana leads the retail operations team from January; her Harrowmere duties are handed "
        "over, each with a receiver whose capacity is recorded first").decision_id
    record_decision(wf, portfolio.TEAM, TEAM, ch14.TEAMS[TEAM][0], "The lead changes: "
                    "Hana leads the team from Week 53, appointed by the partner who leads the "
                    "retail practice", "julia", [f"Lead: hana", f"From Week 53",
                                                 f"Appointed by: {PARTNER}"])
    a, b = CAPACITY["hana"]
    portfolio.record_capacity(wf, "hana", TEAM, a, b, "hana", "Her own week as the team's "
                              "lead, recorded first: available time less what the team's plan "
                              "carries for her (leading the team, the trading call, the client "
                              "and her own development); stated assumption", from_week=53)
    record_decision(wf, "capacity_confirmation", "hana", f"Confirmed: {a - b} min a week for "
                    "agent work in the new role", "The partner who leads the retail practice "
                    "confirms there is room (stated assumption)", PARTNER,
                    [f"Person: hana", f"Minutes a week for agent work: {a - b}"])
    a, b = CONSULTANT_CAPACITY
    portfolio.record_capacity(wf, CONSULTANT, HOME, a, b, "frances", "Chapter 6's basis: "
                              "available time less what Frances's plan for the consultant "
                              "carries, including the Tuesday note and supervising Teodor "
                              "(stated assumption)", from_week=53)
    record_decision(wf, "capacity_confirmation", CONSULTANT, f"Confirmed: {a - b} min a week",
                    "Edmund confirms the consultant's room before any transfer (stated "
                    "assumption)", "edmund", [f"Person: {CONSULTANT}",
                                              f"Minutes a week for agent work: {a - b}"])
    for agent_id in ("gleaner", "plumbline"):
        x = wf.agents[agent_id]
        if not x.oversight:
            # Registered in Chapter 4 without Chapter 1's oversight field; the handover's
            # listing update needs it. Recorded by the owner as the agent works: reviewed.
            registry.assign_owner(wf, agent_id, x.owner, x.reviewer, "frances", "Oversight "
                                  "recorded before the handover: a person reviews every "
                                  "output", oversight="review")
    by_agent = review.measured(wf, "hana", 52)["by_agent"]
    s["transfers"] = {}
    kept = 25 if _c(wf)["handover"] == "keep_queue" else 0
    for agent_id in ("gleaner", "plumbline"):
        minutes = by_agent[agent_id] - (kept if agent_id == "plumbline" else 0)
        tid = portfolio.transfer_review(
            wf, HOME, agent_id, "hana", CONSULTANT, minutes, 53, "frances",
            "A consultant on the engagement, briefed by Frances; named qualified to give first "
            "reviews (stated assumption)", "Hana leads the retail team from Week 53; her "
            f"review of {agent_id} moves to the consultant, whose capacity is recorded and "
            "confirmed first")
        s["transfers"][agent_id] = tid
        s.setdefault("minutes", {})[agent_id] = minutes
    items = {"gleaner": ("Gleaner's mandate version 2 and its 10-case test pack",
                         "the open requests and how Hana allocates them",
                         "her first-review checklist",
                         "the first afternoon check (Chapter 9), part of the first reviews"),
             "plumbline": ("Plumbline's mandate version 3 and its test pack",
                           "the Monday read before publication",
                           "the stopped-item queue: conflicting sources and outside mandate")}
    for agent_id, tid in s["transfers"].items():
        portfolio.record_handover(wf, tid, items[agent_id], "frances")
        for p in ("hana", CONSULTANT):
            _effort(wf, p, tid, agent_id, "coordination", 15, f"handover of the {agent_id} "
                    "review")
        _duty(wf, f"Review of {agent_id} ({by_agent[agent_id]} min a week measured in Week "
              f"52; {s['minutes'][agent_id]} transferred now)", CONSULTANT, [f"Transfer: {tid}"])
    workmap.add_step(wf, "tuesday_note", "The Tuesday note, from Week 53", CONSULTANT,
                     "frances")
    workmap.assign_receiver(wf, "H-R1-R", CONSULTANT, "frances", "The Tuesday note passes to "
                            "the consultant; step hana_tuesday_note is kept as history")
    _duty(wf, "The Tuesday note, from Scribe's minutes (handoff H-R1-R)", CONSULTANT,
          ["Step: tuesday_note"])
    for agent_id in ("gleaner", "plumbline"):
        sheet = wf.objectives_sheet(agent_id)
        measures = [objectives.measure(m.measure_id, m.name, m.kind, m.direction, m.threshold,
                                       balances=m.balances, consequence=m.consequence,
                                       reader=CONSULTANT if m.reader == "hana" else m.reader,
                                       percent=m.percent) for m in sheet.measures]
        objectives.set_objectives(wf, agent_id, sheet.purpose, measures, "frances",
                                  "Reader change only: Hana's measures are read by the "
                                  "consultant; every measure and threshold unchanged, and the "
                                  "sheet's next review stays Week 65 (Frances's)",
                                  ch14.NEXT_QUARTER_REVIEW,
                                  [f"Replaces version {sheet.version}: readers only"])
        _duty(wf, f"Reader of {agent_id}'s measures", CONSULTANT,
              [f"Objectives sheet version {sheet.version + 1}"])
    _duty(wf, "Supervising Teodor (Chapter 3 plan, H-SUPERVISE, 120 min a week)", CONSULTANT,
          ["In the consultant's carried plan (stated assumption)"])
    _escalation_and_check(wf)
    portfolio.allocate_reviewer(wf, HOME, "hana", kept, 53, "frances",
                                "Hana leaves the team from Week 53" + (
                                    "; she keeps Plumbline's stopped items for a few weeks"
                                    if kept else ""))


def _escalation_and_check(wf):
    """C15-08: the two things a capacity path never read, moved from Hana from Week 53 with a
    capacity check and a handover each (review v1.0.9): Teodor's escalation contact, which
    follows his supervision, and Chapter 9's first afternoon check of Gleaner, which is part
    of the first reviews transferred. Both go to the consultant, whose capacity is recorded;
    Frances's is not (C14-15), so the record does not support her."""
    s = wf.ch15
    c = portfolio.reviewer_load(wf, CONSULTANT, 53)["combined"]["planned"]
    cap = portfolio.capacity_of(wf, CONSULTANT, 53)[0]
    checks = {}
    for what, why in (
            ("first_afternoon_check", "Chapter 9's first afternoon check of Gleaner, five "
             "first reviews a week (90 min at Hana's 18), is already inside the 380 min of "
             "Gleaner's review transferred: no added minutes (stated assumption)"),
            ("escalations", "Teodor's escalated items follow his supervision, 120 min a week "
             "already in the consultant's carried plan; no Teodor item is open: no added "
             "minutes (stated assumption)")):
        checks[what] = record_decision(
            wf, "capacity_confirmation", CONSULTANT, f"Confirmed before it moves: {what}, "
            f"{c} of {cap} min a week, no added minutes", why, "edmund",
            [f"Person: {CONSULTANT}", f"Minutes a week for agent work: {cap}",
             f"Planned after the transfers: {c}", "Added minutes: 0"]).decision_id
    s["moved"] = {
        "first_afternoon_check": review.hand_over_task(
            wf, "first_afternoon_check", CONSULTANT, 53, "frances", "Hana leads the retail "
            "team from Week 53; Gleaner's first reviews went to the consultant with the review "
            "transfer, and this check is one of them", "In the Gleaner handover, Tuesday 10:00, "
            "15 minutes: the 13:00 brief's first review is the consultant's",
            [f"Transfer: {s['transfers']['gleaner']}",
             f"Capacity check: {checks['first_afternoon_check']}"]).decision_id,
        "escalations": review.move_escalation_contact(
            wf, "teodor", CONSULTANT, 53, "frances", "The consultant supervises Teodor from "
            "Week 53 (Chapter 3 plan, H-SUPERVISE); escalations follow supervision",
            "With the supervision of Teodor, Tuesday 10:00: his open items, none open",
            [f"Capacity check: {checks['escalations']}"]).decision_id}
    _duty(wf, "Chapter 9's first afternoon check of Gleaner (part of the first reviews "
          "transferred)", CONSULTANT, [f"Task handover: {s['moved']['first_afternoon_check']}"])
    _duty(wf, "Teodor's escalation contact (with supervising him)", CONSULTANT,
          [f"Escalation contact: {s['moved']['escalations']}"])


def _queue_across(wf):
    """Plumbline's stopped items go across last, in daylight: the routing changes."""
    exceptions.set_routing(wf, "plumbline", {"missing_evidence": "teodor",
                                             "conflicting_sources": CONSULTANT,
                                             "outside_mandate": CONSULTANT}, "frances",
                           "The queue Hana once cleared at night goes across in daylight")
    _duty(wf, "Plumbline's stopped items: conflicting sources and outside mandate (routing "
          "D003, 25 min a week)", CONSULTANT, ["Routing changed"])
    if _c(wf)["handover"] == "keep_queue":
        portfolio.allocate_reviewer(wf, HOME, "hana", 0, 57, "frances", "The queue goes "
                                    "across at last")


def _kept_queue(wf, minutes):
    """keep_queue: Hana clears Plumbline's stopped items in the evening (stated: her Weeks 49
    to 52 figure, 25 a week, in two evenings), until the queue goes across in Week 57."""
    _effort(wf, "hana", "plumbline", "plumbline", "exception", minutes,
            "Plumbline stopped items, cleared in the evening")


# ----- Week 53, Tuesday: what Hana inherits -------------------------------------------------

def _people(wf):
    for pid, (name, role, nominal, available) in ROLES.items():
        add_person(wf, pid, name, role, nominal, available, added_by="hana" if pid in (
            SENIOR, SECOND) else "frances" if pid == CONSULTANT else "julia")


def _tasks(wf):
    """The team's three kinds of work, named before the first day's work is timed by hand."""
    for task_id, (text, cons, rev, volume, learning, _) in TASKS.items():
        delegation.define_task(wf, task_id, text, cons, rev, volume, learning, "hana")


def _inherit(wf):
    """The inventory of what she inherits (Chapter 1), the Builder Conversation with the
    team's previous lead, and her first decision: who owns each agent."""
    for aid in (PACK, QUESTIONS):
        purpose = MANDATES[aid][0]
        name = "Store-performance pack agent" if aid == PACK else "Store question agent"
        registry.list_entry(wf, aid, name, "agent", purpose, "julia", initiation="schedule"
                            if aid == PACK else "event", oversight="review", owner="retail_team",
                            reviewer="retail_team", status="proposed")
    record_decision(wf, "builder_conversation", TEAM, "What the previous lead set up, and on "
                    "what conditions", "Find out who built each agent, on what conditions, and "
                    "what was never measured (Chapter 1)", "hana",
                    [f"With: {PREVIOUS_LEAD}",
                     "Found: the pack and question agents were approved to start in January on "
                     "Frances's four conditions (Chapter 13)",
                     "Found: nobody timed the work by hand; no checking or usage was logged",
                     "Found: the notes agent has no test pack and is held by its own team's "
                     "re-test, which has never run (Chapter 14)"])
    _effort(wf, PREVIOUS_LEAD, TEAM, NOTES, "coordination", 20, "Builder Conversation")
    if _c(wf)["owners"] == "name_a_person":
        for aid in AGENTS:
            registry.assign_owner(wf, aid, "hana", "retail_team", "hana", "Hana answers for "
                                  "each agent; no reviewer is named until capacity is recorded")
    for aid in (PACK, QUESTIONS):
        purpose, tasks, data = MANDATES[aid]
        owner = _owner(wf, aid)
        prohibited = {"send_client_communication"} | (
            {"send_store_answer"} if aid == QUESTIONS else set())
        mandate.issue_mandate(wf, aid, owner, purpose, tasks | {"read_records"}, data,
                              prohibited, set(), {owner}, "0", "suspend_on_breach", 65,
                              restricted_tasks={"read_records"})
        portfolio.record_entry(wf, aid, TEAM, MODEL, sorted(data), "", [], True, "julia")
    review.record_development_plan(
        wf, "hana", "hana", "Hana's development plan, part 2: each Friday a short decision "
        "note (what she decided, on what evidence, what would change it); she does not become "
        "her own team's reviewer of last resort",
        ["Chapter 11: part 1 of the plan, on paper",
         "Frances reads three of the notes, at days 30, 60 and 90 (stated fictional "
         "assumption; Edmund confirms room, as in C14-15)"], 61)
    _admin(wf, "hana", 15, "inventory and owners")


# ----- Weeks 53 and 54: the work by hand, timed -----------------------------------------------

def _next_working(week, day):
    return (week, day + 1) if day < 5 else (week + 1, 1)


def _timing(wf, task_id, person, minutes):
    week = portfolio.week_of(wf.clock.now)
    if week in (53, 54) and _c(wf)["baseline"] == "time_by_hand":
        delegation.time_task(wf, task_id, minutes, person, person)


def _hand_writeup(wf, week, n, person, practice=False):
    minutes = WRITEUP_TIMINGS[n % len(WRITEUP_TIMINGS)] if week in (53, 54) else 50
    _manual(wf, person, f"W{week}-V{n + 1}", minutes,
            f"{PRACTICE}, Week {week}" if practice else
            _duty_note(wf, NOTES, person, "visit note written by hand"))
    _timing(wf, "visit_writeup", person, minutes)


def _hand_pack(wf, week):
    minutes = PACK_TIMINGS[(week - 53) % 2] if week in (53, 54) else 240
    _manual(wf, SENIOR, f"W{week}-pack", minutes,
            _duty_note(wf, PACK, SENIOR, "Monday trading pack built by hand"))
    _timing(wf, "trading_pack", SENIOR, minutes)


def _hand_answers(wf, week, day):
    person = SECOND if day in (1, 3, 5) else SENIOR
    for k in range(QUESTIONS_A_DAY):
        minutes = ANSWER_TIMINGS[k] if week in (53, 54) else 12
        _manual(wf, person, f"W{week}-{day}-Q{k + 1}", minutes,
                _duty_note(wf, QUESTIONS, person, "store answer written by hand"))
        _timing(wf, "store_answer", person, minutes)


# ----- Week 54: delegation, the map, capacity and the review design ---------------------------

DESIGNS = {
    "split_by_capacity": {
        "notes": "visitor", "practice": True, "pack": SENIOR,
        "drafts": {1: SECOND, 2: SENIOR, 3: SECOND, 4: SENIOR, 5: SECOND}, "queue": SECOND,
        "reviewer": {NOTES: SECOND, PACK: SENIOR, QUESTIONS: SECOND},
        "planned": {"hana": HANA_REVIEW + HANA_NOTE, SENIOR: 160, SECOND: 200}},
    "senior_reviews_all": {
        "notes": SENIOR, "practice": False, "pack": SENIOR,
        "drafts": {d: SENIOR for d in range(1, 6)}, "queue": SENIOR,
        "reviewer": {NOTES: SENIOR, PACK: SENIOR, QUESTIONS: SENIOR},
        "planned": {"hana": HANA_REVIEW + HANA_NOTE, SENIOR: 370}},
    "hana_reviews": {
        "notes": "hana", "practice": True, "pack": "hana",
        "drafts": {d: "hana" for d in range(1, 6)}, "queue": "hana",
        "reviewer": {NOTES: "hana", PACK: "hana", QUESTIONS: "hana"},
        "planned": {"hana": HANA_REVIEW + HANA_NOTE + 370}},
}


def _design(wf):
    return DESIGNS[_c(wf)["review_design"]]


def _map_and_capacity(wf):
    """The Human and Agent Responsibility Map and the Capacity Check (Chapter 3): each
    person's capacity recorded from their available hours less what the team's plan carries,
    before any review is allocated; Hana's own week first."""
    d = _design(wf)
    for task_id in TASKS:
        delegation.decide(wf, task_id, "agent with review", "hana",
                          "A person checks every output before it is used"
                          + ("; the second analyst keeps one visit a week by hand, because "
                             "writing up visits is how they are learning the stores"
                             if task_id == "visit_writeup" and d["practice"] else ""))
    for person, step in (("hana", "hana_lead_week"), (SENIOR, "senior_client_work"),
                         (SECOND, "second_client_work")):
        a, b = CAPACITY[person]
        workmap.add_step(wf, step, f"Carried by the team's plan: {person}", person, "hana",
                         allocation={person: b})
        if person != "hana":
            portfolio.record_capacity(wf, person, TEAM, a, b, "hana", "Chapter 6's basis: "
                                      "available time less what the team's plan carries "
                                      "(stated assumption)", from_week=54)
    workmap.add_step(wf, "agent_review", "Review of the three agents' work", "hana", "hana",
                     allocation=dict(d["planned"]), kind="review")
    for person, minutes in sorted(d["planned"].items()):
        cap = portfolio.capacity_of(wf, person, 54)[0]
        simulation.allocate(wf, TEAM, person, minutes, 54, "hana",
                            f"Review design: {_c(wf)['review_design']}",
                            knowingly_over=minutes > cap)
    for aid in AGENTS:
        if wf.agents[aid].status == "retired":
            continue
        a = wf.agents[aid]
        registry.assign_owner(wf, aid, a.owner, d["reviewer"][aid], "hana", "The reviewer is "
                              "named once their capacity is recorded and the review fits")
        exceptions.set_routing(wf, aid, {r: d["queue"] for r in STOP_REASONS}, "hana",
                               "Every queue has an owner and a daytime slot")
        e = portfolio.entry(wf, aid)
        portfolio.record_entry(wf, aid, TEAM, e["model version"], e["data"], e["credential"],
                               [d["reviewer"][aid]], e["client_data"], "julia")
    _admin(wf, "hana", 50, "delegation assessment, map and capacity check")


def _busy(wf):
    """busy February: the senior analyst's plan carries more, recorded at the Monday review
    of Week 58, from Week 58 to Week 61, then back."""
    a, b = CAPACITY[SENIOR]
    portfolio.record_capacity(wf, SENIOR, TEAM, a, BUSY_CARRIED, "hana", "A client deadline: "
                              "the senior analyst's carried client work rises for four weeks "
                              "(stated assumption)", from_week=58)
    portfolio.record_capacity(wf, SENIOR, TEAM, a, b, "hana", "The deadline passes: the plan "
                              "returns to its January figure (stated assumption)", from_week=62)
    workmap.allocate(wf, "senior_client_work", {SENIOR: BUSY_CARRIED}, "hana",
                     "Client deadline, Weeks 58 to 61")


def _busy_ends(wf):
    workmap.allocate(wf, "senior_client_work", {SENIOR: CAPACITY[SENIOR][1]}, "hana",
                     "The client deadline has passed")


# ----- Weeks 55 and 56: bringing them in (C15-01) ---------------------------------------------

def _sheet(wf, aid):
    owner = _owner(wf, aid)
    m = objectives.measure
    single = _c(wf)["objectives"] == "single_target"
    if aid == NOTES:
        rows = [m("notes_on_time", "Notes written by the next working day (%)", "target",
                  "at_least", 95, reader=owner, percent=True),
                m("notes_changed", "Notes the checker changed materially (%)", "balancing",
                  "at_most", 25, balances="notes_on_time", reader=owner, percent=True)]
    elif aid == PACK:
        rows = [m("ready_by", "Pack ready, minutes after Monday 00:00 (10:00 is 600)", "target",
                  "at_most", 600, reader=owner),
                m("sample_agrees", "Figures agreeing with the client's files on a fixed sample "
                  "of ten stores (%)", "balancing", "at_least", 100, balances="ready_by",
                  reader=owner, percent=True)]
    else:
        rows = [m("drafted_in_day", "Answers drafted within a working day (%)", "target",
                  "at_least", 95, reader=owner, percent=True),
                m("answers_changed", "Drafts the checker changed (%)", "balancing", "at_most",
                  30, balances="drafted_in_day", reader=owner, percent=True),
                m("found_wrong", "Answers later found wrong", "balancing", "at_most", 0,
                  balances="drafted_in_day", reader=owner)]
    target = rows[0].measure_id
    rows.append(m("out_of_hours", "Queue work outside 09:00 to 18:00 (minutes)", "limit",
                  "at_most", 0, balances=target, reader=owner))
    if single:
        rows = rows[:1]
    objectives.set_objectives(wf, aid, wf.agents[aid].purpose, rows, owner, "What success "
                              "means, and what must not be traded for it (Chapter 5)", 65)


def _lines(aid):
    """What Hana will need to see at day 90, written in Week 55 before any evidence: lines
    from the objectives sheet and the Net Value Worksheet, not a new framework."""
    out = [
        dict(role="scale", reads="net_share", op=">=", threshold="0.5",
             text="Net released time at least half the hand time the outputs replace"),
        dict(role="scale", reads="quality_missed", op="==", threshold="0",
             text="Every balancing measure and limit met in every week of operation"),
        dict(role="scale", reads="out_of_hours_weeks_last4", op="==", threshold="0",
             text="No queue work outside working hours in the last four weeks"),
        dict(role="scale", reads="within_capacity_last4", op="==", threshold="True",
             text="Every checker within recorded capacity in the last four weeks"),
        dict(role="scale", reads="scaled_load_fits", op="==", threshold="True",
             text="With the work scaling adds, every checker within the lowest capacity "
                  "recorded in the 90 days"),
        dict(role="scale", reads="outcome_measured", op="==", threshold="True",
             text="Its outcome measure reported from the record, not assumed (an operational "
                  "measure; business value is reported separately)"),
        dict(role="scale", reads="open_incidents", op="==", threshold="0",
             text="No incident open"),
        dict(role="stop", reads="net_share", op="<", threshold="0.25",
             text="Net released time below a quarter of the hand time, that is, checking, "
                  "stopped items and correction take more than three quarters of it"),
        dict(role="stop_requires", reads="manual_fits", op="==", threshold="True",
             text="The work fits the people's capacity by hand, so stopping leaves nothing "
                  "undone"),
        dict(role="hold", reads="unresolved", op=">=", threshold="1",
             text="A limit breach unresolved at day 90, or an incident open: scaling and "
                  "keeping wait until it is resolved (a breach since corrected does not count)"),
        dict(role="restrict", reads="immediate", op=">=", threshold="1",
             text="A breach that needs immediate restriction: restrict at once, whatever the "
                  "economics"),
    ]
    if aid == NOTES:
        out.insert(-3, dict(role="stop", reads="practice_weeks_lost", op=">=", threshold="2",
                            text="The review could be carried only by taking the second "
                                 "analyst's practice"))
    return out


def _steps(wf, aid):
    """The first three steps of C15-01, each refused while an earlier one is missing."""
    owner = _owner(wf, aid)
    _refused(wf, owner, aid, lambda: simulation.record_baseline(wf, aid, [TASK_OF[aid]],
                                                                "hana"))
    _sheet(wf, aid)
    _refused(wf, owner, aid, lambda: simulation.record_objectives(wf, aid, "hana"))
    _refused(wf, owner, aid, lambda: simulation.record_criteria(wf, aid, _lines(aid), "hana",
                                                                65))


def _being_retired(wf, aid):
    return wf.agents[aid].status == "retired" or aid in wf.ch15["retiring"]


def _bring_in_week55(wf):
    for aid in AGENTS:
        if not _being_retired(wf, aid):
            _steps(wf, aid)


# C15-09: the work-quality test, on work already done by hand in Week 54 and checked against
# the hand result (stated cases; run by Hana inside the onboarding time already logged).
WORK_TESTS = {
    NOTES: ("the analysts' own notes of the same visits, written by hand in Week 54",
            ("a Week 54 visit by the second analyst", "a Week 54 visit by the senior analyst")),
    PACK: ("the pack the senior analyst built by hand from the Week 54 files",
           ("store sales on the fixed ten-store sample", "stock on the fixed ten-store sample")),
    QUESTIONS: ("the answers written by hand in Week 54",
                tuple(f"a Week 54 question, Monday, number {k}" for k in range(1, 6))),
}


def _first_cycle(wf, aid):
    """C15-09: the next eligible production cycle after activation, as a moment and a line."""
    now = wf.clock.now
    w, day = portfolio.week_of(now), day_of_week(now)
    if aid == PACK:
        t = at(w, 1, 6, 0) if now <= at(w, 1, 6, 0) else at(w + 1, 1, 6, 0)
        why = ("the Monday pack, due by 10:00" + ("" if portfolio.week_of(t) == w else
               f"; activation at {describe(now)[-5:]} came after this week's 10:00 deadline, "
               "so this week's pack was built by hand and is not measured"))
    elif aid == QUESTIONS:
        t = at(w, day, *QUESTION_AT)
        if now > t:
            nw, nd = _next_working(w, day)
            t = at(nw, nd, *QUESTION_AT)
        why = "the day's store managers' questions"
    else:
        t = min(x for x in (at(ww, vday + 1, 9, 0) + n for ww in (w, w + 1)
                            for n, (vday, _) in enumerate(VISITS)) if x > now)
        why = "the next visit's write-up, the next working morning"
    return t, f"{describe(t)}, {why}"


def _test_and_activate(wf, aid):
    """Step 4 and 5: the Manager's Test Pack (authority) and the work-quality test (the work
    itself), the onboarding checklist, then activation with its first measured cycle; or the
    refusal, recorded."""
    owner = _owner(wf, aid)
    if aid != NOTES or _c(wf)["restricted_agent"] == "test_then_resume":
        policy.run_test_pack(wf, aid, _cases(wf, aid), owner)
        against, cases = WORK_TESTS[aid]
        _refused(wf, owner, aid, lambda: simulation.record_work_test(
            wf, aid, {c: True for c in cases}, "hana", against))
    week = portfolio.week_of(wf.clock.now)
    _refused(wf, owner, aid, lambda: simulation.onboard(wf, aid, "hana", week))
    _refused(wf, owner, aid, lambda: simulation.activate(
        wf, aid, owner, "Every earlier step is on the record" + (
            "; both holds are clear: the central lift and the team's own passing re-test"
            if aid == NOTES else ""), first_cycle=_first_cycle(wf, aid)[1]))
    if wf.agents[aid].status == "active":
        portfolio.record_entry(wf, aid, TEAM, MODEL, portfolio.entry(wf, aid)["data"], "",
                               [wf.agents[aid].reviewer], True, "julia")


def _activate_week55(wf):
    for aid in (NOTES, PACK):
        if not _being_retired(wf, aid):
            _test_and_activate(wf, aid)
    _admin(wf, "hana", 60, "objectives, day-90 lines, work tests, test packs and onboarding")


def _activate_week56(wf):
    _test_and_activate(wf, QUESTIONS)
    _admin(wf, "hana", 15, "question agent: work test, test pack and onboarding", (QUESTIONS,))


# ----- The ordinary week ------------------------------------------------------------------

def _checker(wf, week, day, visitor=None):
    d = _design(wf)
    if visitor is not None:
        return visitor if d["notes"] == "visitor" else d["notes"]
    return d["drafts"][day]


def _note(wf, week, n, visitor, k):
    """One visit's write-up, the next working morning: by the agent and checked by the
    visiting analyst at 10:00, or by hand."""
    practice = _design(wf)["practice"] and n == HAND_VISIT and week >= 55
    if not _live(wf, NOTES) or practice:
        return _hand_writeup(wf, week, n, visitor, practice=practice)
    rid = _request(wf, NOTES, "write_visit_notes", "client_store_visits")
    s = wf.ch15
    s["notes"].setdefault(week, []).append(rid)
    checker = _checker(wf, week, None, visitor)
    if _world(wf) == "late_files":
        item = exceptions.stop(wf, NOTES, "missing_evidence", "The store's figures are not in")
        exceptions.assign(wf, item, checker, "hana")
        s["pending"].append((item, checker))
    changed = (len(s["notes"][week]) - 1) in NOTES_CHANGED[_world(wf)]
    s["to_check"].append((NOTES, rid, checker, NOTE_CHECK, "changed" if changed else "accepted"))


def _check_notes(wf):
    s = wf.ch15
    for item, person in [x for x in s["pending"] if wf.items[x[0]].agent_id == NOTES]:
        exceptions.work_on(wf, item, person, NOTE_STOP)
        exceptions.clear(wf, item, person)
        s["pending"].remove((item, person))
    for row in [x for x in s["to_check"] if x[0] == NOTES]:
        _, rid, person, minutes, verdict = row
        _effort(wf, person, rid, NOTES, "verification", minutes, f"output {rid}: {verdict}")
        s["to_check"].remove(row)


def _pack(wf, week):
    if not _live(wf, PACK):
        return _hand_pack(wf, week)
    rid = _request(wf, PACK, "reconcile_store_files", "client_store_sales")
    s = wf.ch15
    if _world(wf) == "late_files" and week in LATE_WEEKS:
        s["late_pack"][week] = (rid, exceptions.stop(wf, PACK, "missing_evidence",
                                                     "The store sales file has not arrived"))
    s["pack"][week] = rid


def _check_pack(wf, week):
    s = wf.ch15
    rid = s["pack"].get(week)
    if rid is None:
        return
    person = _design(wf)["pack"]
    if week in s["late_pack"]:
        _, item = s["late_pack"][week]
        exceptions.assign(wf, item, person, "hana")
        exceptions.work_on(wf, item, person, PACK_STOP)
        exceptions.clear(wf, item, person)
        _effort(wf, person, rid, PACK, "rework", PACK_REBUILD, f"output {rid}: rejected")
        s["pack_ready"][week] = 15 * 60
        return
    rushed = _world(wf) == "busy_february" and week in PACK_RUSHED_WEEKS
    _effort(wf, person, rid, PACK, "verification", PACK_REVIEW,
            f"output {rid}: {'changed' if rushed else 'accepted'}")
    if rushed:
        _effort(wf, person, rid, PACK, "rework", PACK_RECHECK, "figures re-checked against "
                "the client's files: one store in the sample disagreed")
    s["pack_ready"][week] = 10 * 60 + (PACK_RECHECK if rushed else 0)
    s["sample"][week] = 90 if rushed else 100


def _questions(wf, week, day):
    if not _live(wf, QUESTIONS):
        return _hand_answers(wf, week, day)
    s = wf.ch15
    stops = STOPS_A_DAY[_world(wf)] + s["extra_stops"].get((week, day), 0)
    drafts = []
    for k in range(QUESTIONS_A_DAY):
        if k >= QUESTIONS_A_DAY - stops:
            s["queue"].append(exceptions.stop(wf, QUESTIONS, "missing_evidence",
                                              "No dated source for the answer"))
        else:
            drafts.append(_request(wf, QUESTIONS, "draft_store_answer",
                                   "store_questions_mailbox"))
    s["drafts"][(week, day)] = drafts
    s["asked"][(week, day)] = QUESTIONS_A_DAY


def _check_drafts(wf, week, day, at_minutes=None, minutes=None):
    """The day's drafts, checked and sent by the day's checker."""
    s = wf.ch15
    person = s["cover"].get((week, day)) or _checker(wf, week, day)
    changed = CHANGED_A_DAY[_world(wf)]
    for n, rid in enumerate(s["drafts"].get((week, day), [])):
        verdict = "changed" if n < changed else "accepted"
        _effort(wf, person, rid, QUESTIONS, "verification", minutes or DRAFT_CHECK[_world(wf)],
                f"output {rid}: {verdict}")
        s["sent"].append((rid, wf.clock.now, person))


# ----- The stopped-item queue, and the evening (Blueprint beat 9) -----------------------------

OFFICE = {SECOND: (1, 3, 5), SENIOR: (1, 2, 4, 5), "hana": (1, 2, 3, 4, 5)}


def _queue_owner(wf):
    return wf.routing.get(QUESTIONS, {}).get("missing_evidence") or _design(wf)["queue"]


def _clear_queue(wf, person, before=None):
    s = wf.ch15
    cut = wf.clock.now if before is None else before
    for item in [i for i in s["queue"] if wf.items[i].opened_at < cut]:
        exceptions.assign(wf, item, person, "hana")
        exceptions.work_on(wf, item, person, STOP_MINUTES)
        exceptions.clear(wf, item, person)
        s["queue"].remove(item)
        s["sent"].append((item, wf.clock.now, person))


def _morning_queue(wf, week, day):
    """Before the redesign: the queue owner clears the queue at 09:30 on an office day."""
    mode = wf.ch15["queue_mode"]
    owner = _queue_owner(wf)
    if mode in ("morning", "evening") and day in OFFICE.get(owner, ()):
        _clear_queue(wf, owner)


def _slot_queue(wf, week, day):
    """After the redesign: a fixed afternoon slot, 15:00; on the queue owner's visit days
    the senior analyst covers it. Answers by the following afternoon."""
    if wf.ch15["queue_mode"] == "slot":
        owner = _queue_owner(wf)
        _clear_queue(wf, owner if day in OFFICE.get(owner, ()) else SENIOR, at(week, day))
    elif wf.ch15["queue_mode"] == "hana":
        _clear_queue(wf, "hana")


def _evening_queue(wf, week):
    """Thursday after nine at night: the queue owner clears what is left so that store
    managers have answers by morning. Nobody asked them to (Week 59, and every week after it
    if the queue is left as it is)."""
    s = wf.ch15
    if week == 59 or (s["queue_mode"] == "evening" and week > 59):
        if s["queue"]:
            _clear_queue(wf, _queue_owner(wf))


# ----- Weekly records: results, the team review, the decision note ----------------------------

def _week_window(week):
    return at(week, 1), at(week + 1, 1)


def _ooh(wf, agent_id, week):
    lo, hi = _week_window(week)
    return sum(exceptions.out_of_hours_minutes(e.at, e.minutes) for e in wf.efforts
               if e.agent_id == agent_id and lo <= e.at < hi
               and e.category in ("exception", "verification", "rework"))


def _verdicts(wf, agent_id, week):
    return simulation.outputs(wf, agent_id, [week])


def _results(wf, week):
    """Friday 17:30: each agent's week against its objectives sheet, by its owner."""
    s = wf.ch15
    for aid in AGENTS:
        a = wf.agents[aid]
        sheet = wf.objectives_sheet(aid)
        o = _verdicts(wf, aid, week)
        n = sum(o.values())
        if sheet is None or not n or a.status == "retired":
            continue
        values = {"out_of_hours": _ooh(wf, aid, week)}
        if aid == NOTES:
            values.update(notes_on_time="100", notes_changed=str(round(100 * o["changed"] / n)))
        elif aid == PACK:
            values.update(ready_by=s["pack_ready"].get(week, 600),
                          sample_agrees=str(s["sample"].get(week, 0 if week in s["late_pack"]
                                                            else 100)))
        else:
            values.update(drafted_in_day="100",
                          answers_changed=str(round(100 * o["changed"] / n)),
                          found_wrong=s["found_wrong"].get(week, 0))
        values = {k: v for k, v in values.items() if k in {m.measure_id for m in sheet.measures}}
        objectives.record_results(wf, aid, week, values, a.owner)


def _team_review(wf, week):
    """Hana's weekly fifteen-minute review, by person and by date (Chapter 9, back-reference):
    each person's last full week against their recorded capacity, the stuck items and the
    dates. Recorded as the team's review: it carries no other team's obligations."""
    last = week - 1
    rows = []
    for p in PEOPLE:
        m = review.measured(wf, p, last)
        cap, basis = portfolio.capacity_of(wf, p, last)
        rows.append(f"Load: {p} Week {last}: measured {m['total'] if m else 'not complete'} "
                    f"of {cap if cap is not None else 'not established'}; outside working "
                    f"hours {simulation.out_of_hours(wf, p, last)}")
    stuck = sorted(i.item_id for i in wf.items.values() if i.agent_id in AGENTS
                   and i.cleared_at < 0)
    rows.append(f"Stuck: {len(stuck)} stopped items open")
    dates = [r for r in review.obligations(wf, week) if any(x in r["id"] for x in
                                                             AGENTS + PEOPLE)]
    rows += [f"Date: {r['id']} ({r['owner']}, due Week {r['due_week']})" for r in dates]
    rows += [f"Open intervention: {i['intervention_id']} ({i['agent_id']} "
             f"{i['measure_id']}, period {i['period']})" for i in wf.interventions.values()
             if i["agent_id"] in AGENTS and i["status"] == "open"]
    record_decision(wf, "team_review", f"{TEAM} Week {week}", "Weekly review by person and "
                    "by date", "Fifteen minutes; read by person; three decisions at most",
                    "hana", rows)
    _admin(wf, "hana", HANA_REVIEW, "weekly review", [a for a in AGENTS if wf.agents[a].status
                                                      in ("active", "restricted")])


def _decision_note(wf, week):
    """Hana's Friday decision note (her development plan): what she decided, on what
    evidence, what would change it."""
    mine = [d for d in wf.decisions.values() if d.decided_by == "hana"
            and portfolio.week_of(d.decided_at) == week and d.kind not in (
                "team_review", "decision_note")]
    record_decision(wf, "decision_note", f"hana Week {week}",
                    f"{len(mine)} decisions recorded this week", "Decided, on what evidence, "
                    "what would change it", "hana",
                    [f"Decided: {d.decision_id} {d.kind}" for d in mine[:6]] +
                    ([f"Read by Frances at day {checkpoint(week)} (stated assumption)"]
                     if checkpoint(week) else []))
    _admin(wf, "hana", HANA_NOTE, "Friday decision note", [a for a in AGENTS if
                                                           wf.agents[a].status != "retired"])


def _practice_review(wf, week):
    if any(e.person_id == SECOND and e.note.startswith(PRACTICE) and
           portfolio.week_of(e.at) == week for e in wf.efforts):
        _manual(wf, "hana", SECOND, PRACTICE_REVIEW, "practice review: the hand-written visit, "
                "Fridays at 14:00")


# ----- Week 57, day 30: the first review (Chapter 6) -------------------------------------------

def _day30(wf):
    """The Agent Activity Review and the Four-Part Scorecard for each agent in use: whose hours
    did the checking take? Hana's decisions are keep or adjust, recorded with reasons."""
    s = wf.ch15
    for aid in AGENTS:
        if wf.agents[aid].status != "active":
            continue
        act, first = simulation._kind(wf, simulation.ACTIVATION, aid)[0].decided_at, \
            first_measured(wf, aid)
        # C15-09: the period opens with the week of the first measured cycle (the pack agent:
        # Week 56, its first eligible Monday after activation at 11:50 in Week 55).
        start = act if portfolio.week_of(first) == portfolio.week_of(act) else at(
            portfolio.week_of(first), 1)
        end = at(57, 1)
        weeks = list(range(portfolio.week_of(start), 57))
        o = simulation.outputs(wf, aid, weeks)
        reqs = [r for r in wf.requests.values() if r.agent_id == aid and start <= r.submitted_at
                < end]
        stops = [i for i in wf.items.values() if i.agent_id == aid and start <= i.opened_at
                 < end]
        done = sum(1 for r in reqs if r.request_id in wf.executed)
        period = f"Weeks {weeks[0]} to 56" if len(weeks) > 1 else "Week 56"
        effort = scorecard.effort_from_record(wf, aid, start, end)
        planned = {p: (portfolio.capacity_of(wf, p, 56)[0] or 0) * len(weeks) for p in effort}
        measure = {NOTES: ("Visit notes used in the trading call, as the client's head of "
                           "stores judges them", "text"),
                   PACK: ("Pack ready before the Monday trading call", "minutes"),
                   QUESTIONS: ("Store managers' turnaround: question to answer sent",
                               "minutes")}[aid]
        scorecard.record_scorecard(
            wf, aid, period, start, end,
            {"units": len(reqs) + len(stops), "completed": done,
             "accepted_first_review": o["accepted"], "on_time": done,
             "exceptions": len(stops), "errors_found_later": 0},
            {"delivered": o["accepted"] + o["changed"],
             "no_later_errors": o["accepted"] + o["changed"],
             "correct_after_remediation": o["accepted"] + o["changed"], "remediation": [],
             "cycle_minutes": "0", "cycle_measure": "not measured yet"},
            [{"measure": measure[0], "status": "not yet measured", "unit": measure[1],
              "source": "the team mailbox and the pack's ready time", "owner": _owner(wf, aid),
              "expected_week": 64}], _owner(wf, aid), planned=planned,
            planned_assumption="Capacity for agent work recorded in Weeks 53 and 54, times the "
                               "weeks in the period")
        card = wf.scorecards[(aid, period)]
        share = scorecard.checking_share(card)
        top = max(share, key=share.get) if share else ""
        s["day30"][aid] = {"period": period, "share": {p: str(round(x * 100)) for p, x in
                                                       share.items()}, "top": top}
        scorecard.review(wf, aid, period, "keep", _owner(wf, aid), "On the first scorecard",
                         [f"Checking by person: " + ", ".join(
                             f"{p} {round(x * 100)}%" for p, x in sorted(share.items()))])
        _admin(wf, "hana", 10, "day-30 review", (aid,))


# ----- Week 58: a change held until re-tested (Chapter 7) --------------------------------------

def _change(wf):
    if not _live(wf, NOTES):
        return
    s = wf.ch15
    s["change"] = changes.propose(wf, NOTES, "instructions", "Match the notes template to the "
                                  "client's new visit format", SECOND)
    _effort(wf, SECOND, NOTES, NOTES, "coordination", 20, "change proposed: new visit format")
    changes.assess(wf, s["change"], _owner(wf, NOTES), "instructions", ["write_visit_notes"],
                   [], ["notes_changed"], "An internal change to the agent's instructions: held "
                   "until the test pack re-runs against the changed configuration", work_cases=3,
                   pass_mark=3, authority_pack=_cases(wf, NOTES),
                   work_pack=["visit in the new format", "visit in the old format",
                              "visit with no photographs"])


def _retest_change(wf):
    s = wf.ch15
    if not s.get("change"):
        return
    changes.retest(wf, s["change"], SECOND, _cases(wf, NOTES),
                   {"visit in the new format": True, "visit in the old format": True,
                    "visit with no photographs": True})
    _effort(wf, SECOND, NOTES, NOTES, "verification", 20, "change re-tested")
    changes.release(wf, s["change"], _owner(wf, NOTES), "Released on a passing re-test of the "
                    "configuration that will run (Change and Re-test Record)")


# ----- Week 59: a wrong answer reaches a store (Chapter 8) -------------------------------------

def _stale_send(wf):
    """Tuesday: the day's checker, covering on a client deadline, sends after a quick read; one
    answer cites a promotion that ended the week before."""
    s = wf.ch15
    if not _live(wf, QUESTIONS):
        return
    _check_drafts(wf, 59, 2, minutes=2)
    s["stale"] = s["drafts"].get((59, 2), [None])[0]
    if s["stale"] and _world(wf) == "busy_february":
        _effort(wf, _checker(wf, 59, 2), "W59-cover", QUESTIONS, "coordination", 30,
                "covering the queue on a client deadline")


def _acted_on(wf):
    s = wf.ch15
    if s.get("stale"):
        wf.record("outside_event", HEAD, QUESTIONS, by="a store manager",
                  kind="answer_acted_on", week=59, notice="A store manager acted on an answer "
                  "citing a promotion that ended in Week 58, for a morning")
        s["found_wrong"][59] = 1


def _incident(wf):
    s = wf.ch15
    rid = s.get("stale")
    if not rid:
        return
    owner = _owner(wf, QUESTIONS)
    if _c(wf)["incident"] == "correct_quietly":
        _effort(wf, SECOND, rid, QUESTIONS, "rework", 15, "correction sent to the store "
                "manager, quietly")
        return
    inc = incidents.open_incident(wf, QUESTIONS, "An answer citing a promotion that ended in "
                                  "Week 58 reached a store manager, who acted on it",
                                  SECOND, "medium", True)
    s["incident"] = inc
    incidents.classify(wf, inc, "performance_failure", owner, request_id=rid,
                       wrong=["cited Promotion 14, which ended in Week 58"])
    incidents.contain(wf, inc, "Drafts held unless every source shows its date; Tuesday's "
                      "answers re-checked", owner)
    incidents.record_recovery(wf, inc, [rid], SECOND, "A correction sent to the store manager")
    _effort(wf, SECOND, rid, QUESTIONS, "rework", 35, "Tuesday's answers re-checked and the "
            "correction sent")
    s["extra_stops"][(59, 4)] = 2
    for _ in range(2):
        s["queue"].append(exceptions.stop(wf, QUESTIONS, "missing_evidence",
                                          "A Wednesday draft cites an undated source"))
    _admin(wf, "hana", 30, "incident opened, classified and contained", (QUESTIONS,))


def _incident_afternoon(wf):
    s = wf.ch15
    inc = s.get("incident")
    if not inc:
        return
    owner = _owner(wf, QUESTIONS)
    incidents.notify_client(wf, inc, PARTNER, "The retail client's head of stores",
                            "One answer cited a promotion that had ended; the store manager "
                            "has the correction; drafts are now held unless every source is "
                            "dated", "Whether any earlier answer cited an ended promotion",
                            "Friday 12:00")
    incidents.verify_recovery(wf, inc, owner, ["The store manager confirmed the correction"])
    purpose, tasks, data = MANDATES[QUESTIONS]
    m = wf.mandate(QUESTIONS)
    mandate.issue_mandate(wf, QUESTIONS, owner, f"{purpose}. {DATED}", m.permitted_tasks,
                          m.permitted_data, m.prohibited_tasks | {"draft_from_undated_source"},
                          set(), set(m.approvers), "0", m.stopping_rule, 65,
                          restricted_tasks=m.restricted_tasks)
    policy.run_test_pack(wf, QUESTIONS, _cases(wf, QUESTIONS), owner)
    incidents.add_action(wf, inc, "corrective", "Check the promotions file's date before each "
                         "run", SENIOR, 59)
    incidents.add_action(wf, inc, "preventive", "Give the question queue's checking a fixed "
                         "slot, with time for it", "hana" if owner == "hana" else owner, 60)


def _incident_thursday(wf):
    s = wf.ch15
    inc = s.get("incident")
    if not inc:
        return
    incidents.record_cause(wf, inc, "upstream", [
        "The client's promotions file had not been updated since Week 57",
        "Contributing: the check was a two-minute read on a client deadline, without time for "
        "it (human)"], _owner(wf, QUESTIONS))
    incidents.complete_action(wf, inc, 1, SENIOR, "The file's date is checked before each run "
                              "from Thursday of Week 59")
    _effort(wf, SENIOR, inc, QUESTIONS, "administration", 30, "promotions file date check set "
            "up")


def _incident_friday(wf):
    s = wf.ch15
    inc = s.get("incident")
    if not inc:
        return
    owner = _owner(wf, QUESTIONS)
    incidents.review(wf, inc, "julia", [owner, SENIOR, SECOND], owner,
                     "A drafted answer cited a promotion that had ended and was sent after a "
                     "two-minute check",
                     ["The check had no time: the checker was covering on a client deadline",
                      "The promotion was current until the week before"],
                     ["Ask why the check had no time, not who was careless",
                      "The queue's checking needs a slot with time for it"])
    for p in (SENIOR, SECOND):
        _effort(wf, p, inc, QUESTIONS, "coordination", 30, "short blameless review")
    incidents.close(wf, inc, owner, "Classified on evidence, contained, client told, recovered "
                    "and verified; the corrective action is done; one preventive action is "
                    "open, owned and dated")
    _admin(wf, "hana", 20, "blameless review and closure", (QUESTIONS,))


def _late_discovery(wf):
    """late files with a quiet correction: another stale answer surfaces in Week 61, through
    the head of stores, and only then is an incident opened."""
    s = wf.ch15
    if not (_c(wf)["incident"] == "correct_quietly" and _world(wf) == "late_files"
            and _live(wf, QUESTIONS)):
        return
    rid = (s["drafts"].get((61, 2)) or [None])[0]
    if rid is None:
        return
    wf.record("outside_event", HEAD, QUESTIONS, by="the head of stores",
              kind="answer_acted_on", week=61, notice="The head of stores reports two stale "
              "answers in two weeks")
    s["found_wrong"][61] = 1
    s["incident"] = incidents.open_incident(wf, QUESTIONS, "The head of stores reports stale "
                                            "answers", "hana", "medium", True)


# ----- Week 60: the evening queue, decided at the Monday review --------------------------------

def _evening_decision(wf):
    s = wf.ch15
    if not _live(wf, QUESTIONS):
        return
    owner = _queue_owner(wf)
    choice = _c(wf)["evening_queue"]
    items = [i for i in wf.interventions.values() if i["agent_id"] in AGENTS
             and i["status"] == "open"]
    busy = [p for p in PEOPLE if p != owner and simulation._week_state(wf, p, 59)["over"]]
    if choice == "redesign_slot":
        action = ("A fixed afternoon slot for the queue, 15:00 every day, the senior analyst "
                  "covering on visit days; answers by the following afternoon instead of the "
                  "following morning; the head of stores told the new turnaround")
        simulation.correct_overload(wf, owner, 59, "hana", action, "Change the design of the "
                                    "work, not the person: nobody asked them to work at night")
        s["queue_mode"] = "slot"
        record_decision(wf, "turnaround_notice", QUESTIONS, "Answers by the following "
                        "afternoon", "The client is told the new turnaround", PARTNER,
                        [f"To: {HEAD}"])
        for p in busy:
            simulation.correct_overload(wf, p, 59, "hana", "Through Week 61 nobody covers the "
                                        "queue on a client deadline; Tuesday and Thursday "
                                        "drafts wait for the next day's slot", "A measured "
                                        "overload, acted on at the next review")
            s["defer_cover"] = (60, 61)
        if s.get("incident") and wf.incidents[s["incident"]]["actions"][1]["completed_at"] < 0:
            incidents.complete_action(wf, s["incident"], 2, _owner(wf, QUESTIONS),
                                      "The afternoon slot runs from Week 60")
    elif choice == "thank_and_leave":
        action = "Thanked the second analyst; the queue is left as it is"
        s["queue_mode"] = "evening"
    else:
        action = "Hana takes the queue herself, daily at 16:30"
        simulation.correct_overload(wf, owner, 59, "hana", action, "The queue moves to Hana")
        exceptions.set_routing(wf, QUESTIONS, {r: "hana" for r in STOP_REASONS}, "hana",
                               "Hana clears the queue herself")
        s["queue_mode"] = "hana"
    for i in items:
        objectives.close_intervention(wf, i["intervention_id"], "hana", "The limit tripped: "
                                      "queue work outside working hours", action)
    s["evening_choice"] = action


def _weekly_interventions(wf):
    """Later weeks: an intervention item is closed at the next Monday review by the decision
    already taken (the redesign holds, or the queue is still left as it is)."""
    for i in [i for i in wf.interventions.values() if i["agent_id"] in AGENTS
              and i["status"] == "open"]:
        objectives.close_intervention(wf, i["intervention_id"], "hana", "Read at the weekly "
                                      "review", wf.ch15.get("evening_choice") or "Read; the "
                                      "design is unchanged")


# ----- Week 60: the pack and the visit disagree (Chapter 10, compressed) -----------------------

def _disagreement(wf):
    if not (_live(wf, PACK) and _live(wf, NOTES)):
        return
    cid = "DG-W60"
    conflicts.open_disagreement(wf, cid, "Why are one store's sales falling: stock or staffing?",
                                HEAD, "hana", "hana")
    conflicts.record_recommendation(wf, cid, "pack", PACK, "agent", "A stock problem: "
                                    "replenish the six lines out of stock",
                                    [("Sales down on six lines that show stock-outs", "")],
                                    "hana")
    conflicts.record_recommendation(wf, cid, "visit", SENIOR, "person", "A staffing problem: "
                                    "two tills closed at peak hours",
                                    [("Visit notes: two tills closed at the lunchtime peak",
                                      SENIOR)], "hana")
    conflicts.add_point(wf, cid, "P1", "fact", "Were the six lines out of stock?",
                        {"pack": "yes", "visit": "not seen on the visit"}, "hana")
    conflicts.check_fact(wf, cid, "P1", SECOND, "The client's stock file against the shelf "
                         "photographs", "Four of the six lines were out of stock", "neither",
                         "inconclusive")
    conflicts.add_point(wf, cid, "P2", "objective", "What should the store fix first?",
                        {"pack": "stock", "visit": "the rota"}, "hana")
    conflicts.route(wf, cid, "P2", HEAD, "Stock first or the rota first: both views, and a week "
                    "of till data at peak would settle it", "hana")
    conflicts.record_outcome(wf, cid, "advice", "hana", "Both views to the head of stores, "
                             "with what would settle it", "The decision is the client's",
                             {}, ["A week of till data at the lunchtime peak"])
    _admin(wf, "hana", 20, "disagreement record", (PACK, NOTES))


# ----- Week 61, day 60: development, hers and theirs (Chapter 11) ------------------------------

def _development(wf):
    d = _design(wf)
    review.record_development_plan(
        wf, SECOND, "hana", "Development Protection Plan: one visit a week written up by hand, "
        "read by Hana on Fridays at 14:00; and a real responsibility in its place: the first "
        "check of the question agent's drafts on store operations, within a boundary"
        if d["practice"] else "Development Protection Plan: none protected; the review design "
        "gave every check to someone else", ["Week 54 delegation decision",
                                             "Hand-written visits on the record, by week"], 65)
    review.review_development_plan(wf, "hana", "hana", "Kept: the decision note each Friday; "
                                   "she reviews nothing routinely", "Early evidence, not "
                                   "mastery", ["Decision notes recorded each Friday"], 65)
    _admin(wf, "hana", 15, "development plans")


# ----- Week 62: the client asks for direct answers (Chapter 12) --------------------------------

AR = "AR-RT03"


def _authority(wf):
    if not _live(wf, QUESTIONS):
        return
    s = wf.ch15
    owner = _owner(wf, QUESTIONS)
    wf.record("issue_raised", HEAD, QUESTIONS, raised_by=HEAD, about="Can the question agent "
              "answer store managers itself?")
    authority.open_review(wf, AR, QUESTIONS, "Send answers to store managers directly, without "
                          "a person checking and sending each one.", "Today a person checks "
                          "and sends every answer; the agent would send it", HEAD, owner,
                          PARTNER)
    authority.add_reason(wf, AR, "request", "The head of stores wants answers sooner", owner)
    if s.get("incident"):
        authority.add_evidence(wf, AR, "E1", "independent_verification", "Week 59: an answer "
                               "citing an ended promotion reached a store after a two-minute "
                               "check", f"incident {s['incident']}", "person", "new", owner,
                               validated_by=SECOND, validated_against="The promotions file and "
                               "the sent answer")
    choice = _c(wf)["authority"]
    if choice == "widen":
        m = wf.mandate(QUESTIONS)
        _refused(wf, owner, QUESTIONS, lambda: mandate.issue_mandate(
            wf, QUESTIONS, owner, m.purpose, m.permitted_tasks | {"send_store_answer"},
            m.permitted_data, m.prohibited_tasks - {"send_store_answer"}, set(),
            set(m.approvers), "0", m.stopping_rule, 65, restricted_tasks=m.restricted_tasks))
        authority.decide(wf, AR, "keep", owner, "The direct issue was refused (rule D091)")
    elif choice == "shadow_trial_first":
        authority.decide(wf, AR, "keep_and_gather", owner, "Evidence for the new responsibility "
                         "first: a shadow trial in Weeks 63 and 64")
        refused = _refused(wf, owner, QUESTIONS, lambda: simulation.allocate(
            wf, TEAM, SENIOR, simulation.allocated(wf, SENIOR, 63) + 60, 63, owner,
            "Shadow trial: what the agent would have sent beside what was sent"))
        s["shadow"] = not refused
        if s["shadow"]:
            portfolio.allocate_reviewer(wf, TEAM, SENIOR, simulation.allocated(wf, SENIOR, 65)
                                        - 60, 65, owner, "The shadow trial ends")
    else:
        authority.decide(wf, AR, "keep", owner, "Declined for now: the evidence that bears on "
                         "the new responsibility includes the Week 59 incident")
        authority.record_plan(wf, AR, "What would justify a trial: four weeks of dated drafts "
                              "with no answer later found wrong; a shadow trial in which the "
                              "drafts are read beside what was sent; the head of stores' "
                              "authorization recorded", "Decline now, with the route",
                              owner)
    _admin(wf, "hana", 30, "authority review", (QUESTIONS,))


def _shadow(wf, week, day):
    s = wf.ch15
    if s.get("shadow") and week in (63, 64) and _live(wf, QUESTIONS):
        for rid in s["drafts"].get((week, day), []):
            _effort(wf, SENIOR, rid, QUESTIONS, "verification", 3, "shadow trial reading")


def _shadow_result(wf):
    s = wf.ch15
    if s.get("shadow"):
        authority.add_evidence(wf, AR, "S1", "independent_verification", "Shadow trial, Weeks "
                               "63 and 64: every draft read beside what was sent; two would "
                               "have needed a change", "the shadow trial log", "person", "new",
                               _owner(wf, QUESTIONS), validated_by=SENIOR,
                               validated_against="what was sent", shadow=True)


# ----- Week 64: four lines for 90 days (Chapter 13) ----------------------------------------

def _turnaround(wf):
    rows = []
    for x, t, _ in wf.ch15["sent"]:
        start = wf.requests[x].submitted_at if x in wf.requests else wf.items[x].opened_at
        if 57 <= portfolio.week_of(start) <= 63:
            rows.append(t - start)
    return round(sum(rows) / len(rows)) if rows else None


def _net_value(wf):
    rows = []
    for aid in AGENTS:
        if wf.agents[aid].status != "active":
            continue
        weeks = _operating(wf, aid)
        nv = simulation.net_value(wf, aid, weeks)
        usage = sum(economics.usage_price(x) for x in wf.runs if x.get("what") == "usage"
                    and wf.requests[x["request_id"]].agent_id == aid)
        first = min(portfolio.week_of(r.submitted_at) for r in wf.requests.values()
                    if r.agent_id == aid)
        rows += [f"{aid} gross time saved: {nv['gross']} min ({nv['evidence']})",
                 f"{aid} net released capacity: {nv['net']} min over Weeks {weeks[0]} to "
                 f"{weeks[-1]}, its full weeks of operation",
                 f"{aid} realized financial savings: none: no expenditure was avoided",
                 f"{aid} usage: ${usage} (measured, fictional prices) for every request from "
                 f"its first, in Week {first}, to now; a different period from the net time",
                 f"{aid} business value: " + (
                     "not measured; owner hana, to be answered at the Week 78 review"
                     if aid == NOTES else "not demonstrated: " + (
                         "the pack's ready time" if aid == PACK else "store managers' turnaround")
                     + " is an operational measure, with no link to the client's outcomes "
                     "shown")]
    if rows:
        record_decision(wf, "net_value_worksheet", TEAM, "Four lines for 90 days, never added",
                        "Saving time is not the same as creating value (Chapter 13)", "hana",
                        rows)
    s = wf.ch15
    for aid, value in ((PACK, sum(s["pack_ready"].get(w, 600) for w in range(57, 64)) // 7
                        if s["pack_ready"] else None), (QUESTIONS, _turnaround(wf))):
        period = s["day30"].get(aid, {}).get("period")
        if period and value is not None and _live(wf, aid):
            card = wf.scorecards[(aid, period)]
            incidents.report_outcome(wf, aid, period, card["outcomes"][0]["measure"], value,
                                     "the pack's ready time" if aid == PACK else
                                     "the team mailbox, Weeks 57 to 63", _owner(wf, aid), True)
    if _live(wf, NOTES) and wf.agents[NOTES].owner == "hana":
        # C15-11: the notes agent's unmeasured value gets an owner and a date on the record.
        review.record_owned(wf, {
            "kind": "deferred_decision", "subject": NOTES, "owner": "hana", "due_week": 78,
            "choice": "The notes agent's value to the trading call: not measured by Week 64; "
                      "Hana owns the question, to be answered at the Week 78 review",
            "rationale": "What is not measured is reported as unknown, with an owner and a date "
                         "(Chapter 13)",
            "evidence": ["Day-30 scorecard outcome: visit notes used in the trading call, as "
                         "the client's head of stores judges them; not yet measured",
                         "Net Value Worksheet, Week 64"]}, "hana")
    _admin(wf, "hana", 30, "net value worksheet")


# ----- Week 65, day 90: the firm-wide view, and the decision (Chapter 14) ------------------------

def _week65_reviews(wf):
    for aid in AGENTS:
        a = wf.agents[aid]
        if a.status == "retired" or a.mandate_version == 0 or a.owner != "hana":
            continue
        review.review_mandate(wf, aid, "confirm", "hana", "Reviewed on its date",
                              [f"Pilot record, Weeks 53 to 64"], 78)
        if wf.objectives_sheet(aid) is not None:
            review.review_objectives(wf, aid, "hana", "Reviewed on its date",
                                     ["Weekly results on the record"], 78)
    if any(r["id"].startswith(f"DP-{SECOND}-") for r in review.obligations(wf, 65)):
        review.review_development_plan(wf, SECOND, "hana", "Kept", "Early evidence, not "
                                       "mastery", ["Hand-written visits on the record"], 78)
    view = [r for r in portfolio.portfolio_view(wf) if r["agent_id"] in AGENTS]
    lines = [f"Agent {r['agent_id']}: {r['status']}, owner {r['owner']}, mandate "
             f"{r['mandate']}, test {r['test_pack']}, missing {', '.join(r['missing']) or 'none'}"
             for r in view]
    lines += [f"Load: {p} Week 64: {portfolio.reviewer_load(wf, p, 64)['combined']['measured']} "
              f"of {portfolio.capacity_of(wf, p, 64)[0]}" for p in PEOPLE]
    shared = portfolio.exposure(wf, "model version", MODEL)
    lines.append(f"Shared model {MODEL}: {sum(len(v) for v in shared.values())} configurations "
                 f"in {len(shared)} teams")
    record_decision(wf, "portfolio_checklist", TEAM, "Portfolio and Retirement Checklist, Part "
                    "1", "Owners named, dependencies, review loads within capacity", "hana",
                    lines)
    _admin(wf, "hana", 30, "mandate and objectives reviews; portfolio checklist")


def _preference(wf):
    if wf.agents[NOTES].status != "retired":
        simulation.record_preference(wf, NOTES, SECOND, "Keep the notes agent: its notes are "
                                     "better organized than mine, and I would rather spend the "
                                     "hours on more visits than on writing", "hana")


def first_measured(wf, aid):
    """C15-09: the moment of the agent's first measured cycle, read from its activation record
    (the next eligible production cycle after activation), or None if it was never activated."""
    acts = simulation._kind(wf, simulation.ACTIVATION, aid)
    if not acts:
        return None
    text = safeguard.line(acts[0], "First measured cycle")
    if not text:
        return acts[0].decided_at
    w, rest = text.split(", ")[0], text.split(", ")[1]
    day = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday").index(rest.split(" ")[0]) + 1
    hh, mm = rest.split(" ")[1].split(":")
    return at(int(w.split(" ")[1]), day, int(hh), int(mm))


def _operating(wf, aid):
    """The agent's full weeks of operation up to the last full measured week before day 90:
    from the week after activation, and never before its first measured cycle (C15-09)."""
    acts = simulation._kind(wf, simulation.ACTIVATION, aid)
    if not acts:
        return []
    first = max(portfolio.week_of(acts[0].decided_at) + 1,
                portfolio.week_of(first_measured(wf, aid)))
    return list(range(first, 65))


def specs(wf):
    """What the day-90 reading needs for each agent: its operating weeks, the protected
    practice (the notes agent) and what scaling would add."""
    out = {}
    for aid in AGENTS:
        if wf.agents[aid].status == "retired" and not _operating(wf, aid):
            continue
        out[aid] = {"weeks": _operating(wf, aid) or [64], "scale": SCALE[aid][1],
                    "protected": (SECOND, PRACTICE) if aid == NOTES else None}
    return out


# ----- The day-90 decision, and any stop carried out as a retirement ------------------------

def _hand_people(wf, aid):
    """Who takes each agent's work back by hand, and the minutes a week (from the Week 53 and
    54 timings and the team's volumes; stated): the visiting analyst writes up their own
    visits (the second analyst's hand-written visit, if kept, is already theirs); the senior
    analyst builds the pack; the answers go to the day's analyst."""
    second_visits = 4 - (1 if _design(wf)["practice"] else 0)
    return {NOTES: {SECOND: 50 * second_visits, SENIOR: 100}, PACK: {SENIOR: 240},
            QUESTIONS: {SECOND: 180, SENIOR: 120}}[aid]


def _retire_open(wf, aid, week):
    """A stop is a decision carried out as a retirement (Chapter 14, Part 3 of the checklist):
    every duty to a named person, users told, access listed, the record kept, a parallel run
    of the work by hand, then retired."""
    s = wf.ch15
    owner = _owner(wf, aid)
    if wf.agents[aid].status == "active":
        mandate.change_status(wf, aid, "restricted", owner, "Retirement opened: the agent "
                              "stops producing; its work returns to people",
                              ["Day-90 decision" if week > 60 else "Week 54 decision"])
    rid = portfolio.open_retirement(wf, aid, owner, "Stopped on the evidence, as a decision",
                                    f"end of Week {week}")
    s["retiring"][aid] = {"rid": rid, "week": week, "duties": {}}
    for person, minutes in _hand_people(wf, aid).items():
        duty = portfolio.add_duty(wf, rid, f"{wf.agents[aid].name}: {person}'s share of the "
                                  "work, by hand", "purpose", False, [person], owner)
        s["retiring"][aid]["duties"][person] = duty
    portfolio.complete_duty_inventory(wf, rid, owner, {
        "purpose": wf.agents[aid].purpose,
        "activity record": f"{len([r for r in wf.requests.values() if r.agent_id == aid])} "
                           "requests on the record",
        "user": "the analysts who checked its outputs"})
    for person, duty in s["retiring"][aid]["duties"].items():
        portfolio.check_permission(wf, rid, duty, owner)
        portfolio.decide_duty(wf, rid, duty, "person", person, owner, "The work returns to "
                              "the person who checked it, improved by what the pilot taught")
        portfolio.notify(wf, rid, person, "The agent is being retired; this work is yours by "
                         "hand again from this week", owner)
        portfolio.approve_capacity(wf, rid, person, person, _hand_people(wf, aid)[person], owner,
                                   "Within recorded capacity, from the team's own timings")
    if aid == QUESTIONS:
        portfolio.notify(wf, rid, "The retail client's head of stores", "Answers continue, "
                         "written by the team; the turnaround stays the following afternoon",
                         owner)
    m = wf.mandate(aid)
    portfolio.record_access(wf, rid, [f"{d}: read" for d in sorted(m.permitted_data)] +
                            [f"shared platform model {MODEL}: {aid}'s configuration"],
                            "platform")


def _retire_close(wf, aid):
    s = wf.ch15
    r = s["retiring"][aid]
    rid, week, owner = r["rid"], r["week"], _owner(wf, aid)
    for item in safeguard.access_items(wf, rid):
        portfolio.remove_access(wf, rid, item, "platform", "Removed by the platform team")
    portfolio.preserve_record(wf, rid, "platform")
    need = portfolio.outputs_requiring_review(wf, rid, (week,))
    portfolio.record_check(wf, rid, week, need["total"], need["total"], owner, "Every piece "
                           "of the work done by hand set beside the agent's record")
    for step, person, minutes in RETIRE_STEPS:
        for who in (r["duties"] if person == "duty" else [person]):
            _effort(wf, who, aid, aid, "administration", minutes, f"{rid} {step}: {aid}")
    portfolio.parallel_run(wf, rid, [week], owner)
    portfolio.complete_retirement(wf, rid, owner, "Stopping was a decision, not a failure: "
                                  "every duty has a named person and every access is removed")


def _duty_note(wf, aid, person, note):
    r = wf.ch15["retiring"].get(aid)
    if r and person in r["duties"] and portfolio.week_of(wf.clock.now) == r["week"]:
        return f"{r['duties'][person]} {note}"
    return note


def _usage(wf, aid):
    """Usage priced so far for every request the agent has made (fictional prices)."""
    return economics.money(sum(economics.usage_price(x) for x in wf.runs
                               if x.get("what") == "usage"
                               and wf.requests[x["request_id"]].agent_id == aid))


def _record90(wf, choices):
    s = wf.ch15
    sup = simulation.supported(wf, specs(wf))
    levels = {"gross time saved": [], "net released capacity": []}
    for aid in sorted(choices):
        nv = sup["agents"].get(aid, {}).get("values", {}).get("net")
        if nv:
            levels["gross time saved"].append(f"{aid} {nv['gross']}")
            levels["net released capacity"].append(f"{aid} {nv['net']}")
    record = {
        "levels": {"gross time saved": "baseline-based estimate, minutes: " + (
                       ", ".join(levels["gross time saved"]) or "not measured"),
                   "net released capacity": "baseline-based estimate, minutes: " + (
                       ", ".join(levels["net released capacity"]) or "not measured"),
                   "realized financial savings": "none demonstrated: no expenditure avoided",
                   "business value": "not demonstrated: operational measures only (" + (
                       ", ".join(f"{r['agent_id']} {r['measure']} {r['value']}" for r in
                                 wf.outcome_reports if r["agent_id"] in AGENTS) or "none") +
                   "), with no link to the client's outcomes shown; rt01 not measured, owner "
                   "hana, review Week 78"},
        "carry": [f"{p}: Week 64 measured "
                  f"{portfolio.reviewer_load(wf, p, 64)['combined']['measured']} "
                  f"of {portfolio.capacity_of(wf, p, 64)[0]}, in working hours" for p in PEOPLE],
        "lines": [f"{aid} supported: {sorted(v['supported']) or 'none'}"
                  + (f"; blocked: {', '.join(v['blocked'])}" if v["blocked"] else "")
                  for aid, v in sorted(sup["agents"].items())] +
                 [f"{b['agent_id']} breach, {b['what']}, Week {b['week']}: {b['class']}"
                  for v in sup["agents"].values() for b in v["breaches"]] +
                 [f"Usage at day 90: " + ", ".join(
                     f"{aid} ${_usage(wf, aid)}" for aid in AGENTS if _usage(wf, aid)) +
                  "; every request from each agent's first to now, a longer period than the "
                  "net-time figures, which cover the full weeks of operation"],
        "would_change": "Queue work outside working hours again; a balancing measure missed "
                        "two weeks running; the client's files late again",
        "rationale": "Against the lines written in Week 55, before any evidence",
    }
    return record


def _day90(wf):
    s = wf.ch15
    if s["day90"] is None:
        return
    choices = dict(s["day90"])
    s["day90_record"] = simulation.decide_day90(wf, choices, "hana", _record90(wf, choices),
                                                s["extensions"]).decision_id
    retire = [a for a, c in sorted(choices.items()) if c == "retire"
              and wf.agents[a].status != "retired"]
    if not retire:
        return
    later = [(DAY90_AT + 60 + n, lambda wf, a=a: _retire_open(wf, a, 66))
             for n, a in enumerate(retire)]
    later += [(at(66, 5, 13, 0) + n, lambda wf, a=a: _retire_close(wf, a))
              for n, a in enumerate(retire)]
    s["end"] = END_STOP
    return later + _week(66)


# ----- The agenda ---------------------------------------------------------------------------

def _drafts_due(wf, week, day):
    """The 14:00 check: the day's drafts, and, while cover is deferred (busy February, Weeks 60
    and 61), Tuesday's and Thursday's drafts wait for the next day's checker."""
    s = wf.ch15
    if week == 59 and day == 2 and s.get("stale_planned"):
        return
    deferred = s.get("defer_cover") and week in s["defer_cover"]
    if deferred and day in (2, 4):
        return
    if deferred and day in (3, 5) and s["drafts"].get((week, day - 1)):
        s["cover"][(week, day - 1)] = _checker(wf, week, day)
        _check_drafts(wf, week, day - 1)
    _check_drafts(wf, week, day)


def _week(week):
    out = []
    add = lambda t, fn: out.append((t, fn))
    days = range(2, 6) if week == 53 else range(1, 6)
    for day in days:
        if day == 1:
            add(at(week, 1, 6, 0), lambda wf, w=week: _pack(wf, w) if _live(wf, PACK) else None)
            add(at(week, 1, 9, 0), lambda wf, w=week: _check_pack(wf, w) if w in wf.ch15["pack"]
                and w not in wf.ch15["late_pack"] else _hand_pack(wf, w)
                if w not in wf.ch15["pack"] else None)
            add(at(week, 1, 11, 0), lambda wf, w=week: _check_pack(wf, w)
                if w in wf.ch15["late_pack"] else None)
            if week >= 54:
                add(at(week, 1, 11, 0) + 30, lambda wf, w=week: _team_review(wf, w))
            if week >= 61:
                add(at(week, 1, 11, 0) + 35, lambda wf: _weekly_interventions(wf))
        if week == 53 and day == 2:
            add(at(53, 2, 9, 0), lambda wf: _hand_pack(wf, 53))
        for n, (vday, visitor) in enumerate(VISITS):
            if vday + 1 == day:
                add(at(week, day, 9, 0) + n, lambda wf, w=week, n=n, v=visitor, k=day:
                    _note(wf, w, n, v, k))
        add(at(week, day, 9, 25), lambda wf, w=week, d=day: _morning_queue(wf, w, d))
        add(at(week, day, *QUESTION_AT), lambda wf, w=week, d=day: _questions(wf, w, d))
        add(at(week, day, 10, 0), lambda wf: _check_notes(wf))
        add(at(week, day, 14, 0), lambda wf, w=week, d=day: _drafts_due(wf, w, d))
        add(at(week, day, 14, 5), lambda wf, w=week, d=day: _shadow(wf, w, d))
        add(at(week, day, 15, 0), lambda wf, w=week, d=day: _slot_queue(wf, w, d))
        if day == 5:
            add(at(week, 5, 14, 0) + 30, lambda wf, w=week: _practice_review(wf, w))
            if week >= 54:
                add(at(week, 5, 16, 0), lambda wf, w=week: _decision_note(wf, w))
            add(at(week, 5, 17, 30), lambda wf, w=week: _results(wf, w))
        if day == 4:
            add(at(week, 4, 21, 10), lambda wf, w=week: _evening_queue(wf, w))
    return out


def _agenda(wf):
    c = _c(wf)
    agenda = []
    for week in WEEKS:
        agenda += _week(week)
    fixed = [(at(53, 2, 7, 50), _people), (at(53, 2, 7, 55), _tasks),
             (at(53, 2, 10, 0), _handover),
             (at(53, 2, 13, 0), _inherit), (at(54, 1, 14, 0), _map_and_capacity),
             (at(55, 1, 8, 30), _bring_in_week55), (at(55, 1, 11, 0) + 50, _activate_week55),
             (at(56, 1, 9, 0), _activate_week56), (at(57, 2, 14, 30), _day30),
             (at(58, 3, 10, 30), _change), (at(58, 4, 10, 30), _retest_change),
             (at(59, 2, 15, 30), _stale_send), (at(59, 3, 9, 0), _acted_on),
             (at(59, 3, 11, 30), _incident), (at(59, 3, 13, 30), _incident_afternoon),
             (at(59, 4, 10, 30), _incident_thursday), (at(59, 5, 10, 30), _incident_friday),
             (at(60, 1, 11, 0) + 35, _evening_decision), (at(60, 2, 14, 30), _disagreement),
             (at(61, 2, 14, 30), _development), (at(61, 3, 10, 30), _late_discovery),
             (at(62, 2, 10, 30), _authority), (at(64, 5, 12, 0), _shadow_result),
             (at(64, 1, 14, 0), _net_value), (at(65, 1, 14, 0), _week65_reviews),
             (at(65, 3, 10, 0), _preference), (DAY90_AT, _day90)]
    if c["handover"] == "full_transfer":
        fixed.append((at(53, 2, 11, 30), _queue_across))
    else:
        fixed.append((at(57, 1, 9, 30), _queue_across))
        for week in (53, 54, 55, 56):
            for day, minutes in ((2, 12), (4, 13)):
                fixed.append((at(week, day, 20, 0), lambda wf, m=minutes: _kept_queue(wf, m)))
    if _world(wf) == "busy_february":
        fixed += [(at(58, 1, 9, 0), _busy), (at(62, 1, 9, 0), _busy_ends)]
    if c["restricted_agent"] == "retire_now":
        fixed += [(at(54, 3, 10, 0), lambda wf: _retire_open(wf, NOTES, 55)),
                  (at(55, 5, 13, 0), lambda wf: _retire_close(wf, NOTES))]
    return agenda + fixed


def _state(world, c, day90, extensions):
    return {"world": world, "choices": c, "day90": dict(day90) if day90 else None,
            "extensions": dict(extensions or {}), "refusals": [], "notes": {}, "to_check": [],
            "pending": [], "pack": {}, "late_pack": {}, "pack_ready": {}, "sample": {},
            "drafts": {}, "asked": {}, "queue": [], "sent": [], "cover": {},
            "extra_stops": {}, "found_wrong": {}, "queue_mode": "morning", "day30": {},
            "retiring": {}, "stale_planned": True, "end": END}


_BASE = []


def base_record():
    """The canonical Chapter 14 record (6,879 events), run once and reused by replay."""
    if not _BASE:
        _BASE.append(ch14.run_chapter14())
    return _BASE[0]


def run_chapter15(world=CANONICAL_WORLD, choices=None, day90=None, extensions=None):
    """Weeks 53 to 65 from the canonical end of Chapter 14, not rebuilt. day90 is a choice per
    agent (simulation.AGENT_CHOICES), or None: no day-90 decision is recorded (the author's,
    MAW-D118 ruling 8). A retire is carried out as a retirement in Week 66."""
    c = _check(world, choices)
    wf = simulation.branch(base_record())
    wf.storyline = ("canonical" if world == CANONICAL_WORLD and c == CANONICAL_CHOICES
                    else "alternative")
    wf.ch15 = _state(world, c, day90, extensions)
    wf.ch15["start_events"] = len(wf.log)
    _run(wf, _agenda(wf))
    wf.clock.set(max(wf.clock.now, wf.ch15["end"]))
    return wf


def log_hash(wf):
    return simulation.log_hash(wf)


# ----- Scoring context and the named policies ---------------------------------------------------

def context(wf):
    """What the score is told about the chapter: the team, its agents and people, the weeks,
    who changed role, the protected practice and the day-90 reading's specs. Nothing about
    how many agents are in use."""
    return {"team": TEAM, "agents": list(AGENTS), "people": list(PEOPLE), "weeks": list(WEEKS),
            "first_week": 53, "start": START, "leaver": "hana",
            "protected": (SECOND, PRACTICE), "practice_weeks": list(range(56, 65)),
            "specs": specs(wf), "acted_on": "answer_acted_on", "incident_within": 24 * 60}


def score(wf):
    return simulation.score(wf, context(wf))


# The day-90 decision each world's evidence supports, used to test the scoring (no adoption
# bias): one per world, each the evidence-supported choice there. Not the canonical decision.
SUPPORTED_DAY90 = {
    "as_told": {NOTES: "keep", PACK: "scale", QUESTIONS: "keep"},
    "late_files": {NOTES: "retire", PACK: "retire", QUESTIONS: "retire"},
    "busy_february": {NOTES: "keep", PACK: "keep", QUESTIONS: "keep"},
}
POLICIES = {
    "always_scale": {NOTES: "scale", PACK: "scale", QUESTIONS: "scale"},
    "always_stop": {NOTES: "retire", PACK: "retire", QUESTIONS: "retire"},
    "always_keep": {NOTES: "keep", PACK: "keep", QUESTIONS: "keep"},
}


def evidence_day90(world=CANONICAL_WORLD, choices=None):
    """For a reader's run: per agent the decision the evidence supports when read on the last
    Friday in March (keep where adjust is supported, retire where only stop is, and a bounded
    extension where nothing can yet be judged), with the extensions it needs. For scoring
    the reader's other decisions; not the canonical day-90 decision."""
    wf = run_chapter15(world, choices)
    s = simulation.supported(simulation.as_of(wf, DAY90_AT - 1), specs(wf))
    out, ext = {}, {}
    for aid in AGENTS:
        if aid not in s["agents"]:
            continue
        have, blocked = s["agents"][aid]["supported"], s["agents"][aid]["blocked"]
        out[aid] = ("keep" if "adjust" in have and "keep" not in blocked else
                    "restrict" if "adjust" in have and "restrict" not in blocked
                    and "adjust" in blocked else "adjust" if "adjust" in have else
                    "retire" if "stop" in have else "extend")
        if out[aid] == "extend":
            ext[aid] = {"question": f"Does {aid} save time against the hand baseline once it "
                                    "runs under its mandate and measures?",
                        "owner": "hana", "review_week": 69,
                        "settle": "Four weeks of logged checking against the Week 53 and 54 "
                                  "timings"}
    return out, ext


# ----- Figures for the author's review ------------------------------------------------------

def _cost(minutes):
    return economics.labour_cost(minutes)


def frances_items(wf):
    """Frances's Harrowmere items: reported as outside this simulation, never completed."""
    rows = review.obligations(wf, 65, include_closed=True)
    mine = [r for r in rows if r["owner"] == "frances" and (
        r["open"] or (r["original_due_week"] >= 53 and r["closed_at"] >= START))]
    return [{"id": r["id"], "due_week": r["due_week"], "first_due": r["original_due_week"],
             "status": "Harrowmere team, outside this simulation" if r["open"] else
             "superseded by the reader change (sheet version 2, readers only); its review "
             "stays due in Week 65, Frances's" if r["closed_with"].startswith("Superseded")
             else f"closed: {r['closed_with']}"} for r in mine]


def handover_figures(wf):
    """C15-04: Hana's role change, each transfer with its capacity check, the handovers, every
    duty she left and its receiver, and what (if anything) is still with her."""
    s = wf.ch15
    rc = wf.decisions[s["role_change"]]
    transfers = {a: {"id": t, "choice": wf.decisions[t].choice,
                     "evidence": list(wf.decisions[t].evidence),
                     "handover": [d.decision_id for d in wf.decisions.values()
                                  if d.kind == portfolio.HANDOVER and d.subject == t]}
                 for a, t in s["transfers"].items()}
    duties = [(d.choice, safeguard.line(d, "To")) for d in
              simulation._kind(wf, simulation.ROLE_DUTY, "hana")]
    c = portfolio.reviewer_load(wf, CONSULTANT, 53)
    return {"role_change": {"id": rc.decision_id, "when": describe(rc.decided_at),
                            "lines": list(rc.evidence)},
            "transfers": transfers, "duties": duties,
            "residual": simulation.residual_duties(wf, "hana", TEAM, 53),
            "consultant": {"capacity": portfolio.capacity_of(wf, CONSULTANT, 53),
                           "planned": c["combined"]["planned"],
                           "projected": c["combined"]["projected"]},
            "hana_week52": portfolio.reviewer_load(wf, "hana", 52)["combined"],
            "routing": dict(wf.routing.get("plumbline", {})),
            "reviewers": {a: wf.agents[a].reviewer for a in ("gleaner", "plumbline")},
            "moved": {   # C15-08: read through review v1.0.9, from Week 53
                "review.holder(first_afternoon_check)": review.holder(
                    wf, "first_afternoon_check", 53),
                "review.escalation_contact(teodor)": review.escalation_contact(
                    wf, "teodor", 53),
                "decisions": dict(s.get("moved", {})),
                "capacity_checks": [d.decision_id for d in wf.decisions.values()
                                    if d.kind == "capacity_confirmation"
                                    and d.subject == CONSULTANT and d.decided_at >= START][1:]}}


def capacity_paths(wf, weeks=(52, 53, 54, 59, 64)):
    """C15-04: every reporting and enforcement path that reads Hana's capacity, week by week.
    Week 52 is her old role (480, Chapter 3); from Week 53 her new role's recorded capacity."""
    out = {}
    for w in weeks:
        view = review.workforce_view(wf, w)
        lm = review.last_measured(wf, w) or {"rows": {}}
        agenda = review.assemble_agenda(wf, w)
        out[w] = {
            "portfolio.capacity_of": portfolio.capacity_of(wf, "hana", w),
            "portfolio.reviewer_load": portfolio.reviewer_load(wf, "hana", w)["capacity"],
            "review.plan_line": review.plan_line(wf, "hana", w),
            "review.workforce_view": (view["rows"]["hana"]["planned"],
                                      view["rows"]["hana"]["planned_basis"]),
            "review.workforce_view team": view["team_members"],
            "review.projected": review.projected(wf, "hana", w),
            "review.last_measured": lm["rows"].get("hana", {}).get("planned"),
            "review.over_plan": review.over_plan(wf, w),
            "review.assemble_agenda load": [x["planned"] for x in agenda["load"]
                                            if x["person"] == "hana"],
        }
    out["workmap.capacity"] = workmap.capacity(wf, "hana")
    probe = simulation.branch(wf)
    out["simulation.allocate"] = _refused_text(lambda: simulation.allocate(
        probe, TEAM, "hana", 130, 66, "hana", "probe: 130 minutes a week"))
    out["portfolio.transfer_review"] = _refused_text(lambda: portfolio.transfer_review(
        probe, TEAM, NOTES, probe.agents[NOTES].reviewer, "hana", 100, 66, "hana", "probe",
        "probe"))
    return out


def _refused_text(fn):
    try:
        fn()
    except (PermissionError, ValueError) as e:
        return f"refused: {e}"
    return "allowed"


def evening_figures(wf):
    """The evening queue: Week 59, read from the record's own timestamps (C15-03)."""
    late = [e for e in wf.efforts if e.agent_id == QUESTIONS and e.category == "exception"
            and portfolio.week_of(e.at) == 59 and exceptions.out_of_hours_minutes(e.at,
                                                                                 e.minutes)]
    owner = late[0].person_id if late else ""
    m = review.measured(wf, owner, 59) if owner else None
    findings = [f for f in simulation.overload_findings(wf, PEOPLE, WEEKS) if f["week"] == 59]
    after = {w: simulation.out_of_hours(wf, owner, w) for w in range(60, 65)} if owner else {}
    return {"who": owner, "items": len(late), "minutes": sum(e.minutes for e in late),
            "out_of_hours": sum(exceptions.out_of_hours_minutes(e.at, e.minutes)
                                for e in late),
            "from": describe(late[0].at) if late else "", "to": describe(
                late[0].at + sum(e.minutes for e in late)) if late else "",
            "measured": m["total"] if m else None,
            "capacity": portfolio.capacity_of(wf, owner, 59)[0] if owner else None,
            "findings": [(f["person"], f["finding"], f["verdict"], f["detail"],
                          f.get("correction", "")) for f in findings],
            "corrections": [(d.decision_id, d.choice) for d in
                            simulation._kind(wf, simulation.CORRECTION)],
            "after": after, "turnaround": record_turnaround(wf)}


def breach_figures(wf):
    """C15-06: every limit breach and mandate-breach incident read at day 90, classified
    historical, unresolved or immediate, with the correction evidence from the record."""
    sup = day90_reading(wf)
    return {aid: v["breaches"] for aid, v in sup["agents"].items()}


def acceptance_table(worlds=None):
    """C15-07: the nine marks and, separately, whether the exercise is passed, for each
    world's evidence-supported decision and each fixed policy, in each world."""
    worlds = list(worlds or WORLDS)
    rows = {"evidence-supported": {w: SUPPORTED_DAY90[w] for w in worlds}}
    rows.update({name: {w: d for w in worlds} for name, d in POLICIES.items()})
    out = {}
    for name, by_world in rows.items():
        out[name] = {}
        for w, d in by_world.items():
            s = score(cached_run(w, day90=d))
            out[name][w] = (s["passed"], s["accepted"], s["acceptance"])
    return out


def record_turnaround(wf):
    """Store managers' turnaround, question to answer sent, minutes: before and after Week 60."""
    out = {}
    for label_, weeks in (("Weeks 57 to 59", range(57, 60)), ("Weeks 60 to 64", range(60, 65))):
        rows = []
        for x, t, _ in wf.ch15["sent"]:
            start = wf.requests[x].submitted_at if x in wf.requests else wf.items[x].opened_at
            if portfolio.week_of(start) in weeks:
                rows.append(t - start)
        out[label_] = round(sum(rows) / len(rows)) if rows else None
    return out


def day90_reading(wf):
    """The supported set on the last Friday in March, before any decision."""
    return simulation.supported(simulation.as_of(wf, DAY90_AT - 1), specs(wf))


def _avg_load(wf, person, weeks):
    rows = [(review.measured(wf, person, w) or {}).get("total") for w in weeks]
    rows = [x for x in rows if x is not None]
    return round(sum(rows) / len(rows)) if rows else None


def options(world=CANONICAL_WORLD, choices=None):
    """The day-90 options for one world, costed from the same record and measured the same way:
    scale, adjust and stop, and a bounded extension for contrast (Blueprint 5)."""
    wf = run_chapter15(world, choices)
    sup = day90_reading(wf)
    last4 = list(range(61, 65))
    loads = {p: {"last4_average": _avg_load(wf, p, last4),
                 "capacity": portfolio.capacity_of(wf, p, 64)[0],
                 "lowest_capacity": min(portfolio.capacity_of(wf, p, w)[0] or 0
                                        for w in range(54, 65))} for p in PEOPLE}
    usage = {}
    for aid in AGENTS:
        rows = [x for x in wf.runs if x.get("what") == "usage" and
                wf.requests[x["request_id"]].agent_id == aid and
                portfolio.week_of(wf.requests[x["request_id"]].submitted_at) in last4]
        usage[aid] = economics.money(sum(economics.usage_price(x) for x in rows) / 4)
    scale = {}
    for aid in AGENTS:
        text, extra = SCALE[aid]
        scale[aid] = {"what": text, "added": extra, "needs": SCALE_NEEDS[aid],
                      "after": {p: (loads[p]["last4_average"] or 0) + n for p, n in
                                extra.items()},
                      "fits_lowest": all((loads[p]["last4_average"] or 0) + n <=
                                         loads[p]["lowest_capacity"] for p, n in extra.items()),
                      "usage_a_week_projected": usage[aid] * 2,
                      "unmeasured": "business value of the added work"
                      if aid != NOTES else "business value of the notes at all",
                      "supported": "scale" in sup["agents"].get(aid, {}).get("supported", ())}
    stop_wf = run_chapter15(world, choices, day90={a: "retire" for a in AGENTS
                                                   if wf.agents[a].status != "retired"})
    steps, holds, back = {}, {}, {}
    for aid in AGENTS:
        rid = safeguard.open_retirement_id(stop_wf, aid)
        if rid:
            steps[aid] = portfolio.step_minutes(stop_wf, rid)
            holds[aid] = safeguard.retirement_holds(stop_wf, aid)
            for p, n in _hand_people(stop_wf, aid).items():
                back[p] = back.get(p, 0) + n
    stop = {"retirement_minutes": steps, "holds": holds,
            "retirement_minutes_by_person": _by_person(steps),
            "returning_minutes_a_week": back,
            "returning_fits": {p: back[p] <= (portfolio.capacity_of(stop_wf, p, 66)[0] or 0)
                               for p in back},
            "told_outside": ["The retail client's head of stores (answers continue, written by "
                             "the team)"],
            "kept": "the Week 53 and 54 timings, the test packs, the objectives sheets, the "
                    "queue design and the record",
            "statuses": {a: stop_wf.agents[a].status for a in AGENTS},
            "supported": "stop" in sup["team"], "log_hash": log_hash(stop_wf)}
    adjust = {"choices": {a: ("keep" if "adjust" in v["supported"] else "retire" if "stop" in
                              v["supported"] else "extend") for a, v in sup["agents"].items()},
              "minutes_after": {p: loads[p]["last4_average"] for p in PEOPLE},
              "next_review": "Week 78", "supported": "adjust" in sup["team"]}
    extend = {"question": "Does the notes agent's checking fall below 25 minutes a note once "
                          "the client's new visit format settles?",
              "owner": "hana", "review_week": 69,
              "settle": "Four weeks of logged checking minutes per note against the Week 53 "
                        "and 54 timings",
              "minutes_a_week_meanwhile": {p: loads[p]["last4_average"] for p in PEOPLE},
              "scored_as": "a decision only when bounded; unbounded, no decision"}
    return {"world": world, "supported": {a: sorted(v["supported"]) for a, v in
                                          sup["agents"].items()},
            "team": sorted(sup["team"]), "loads": loads, "usage_a_week": usage,
            "scale": scale, "adjust": adjust, "stop": stop, "extend": extend,
            "lines": {a: [(x["id"], x["role"], x["reads"], x["op"], x["threshold"],
                           x["value"], x["state"]) for x in v["lines"]]
                      for a, v in sup["agents"].items()},
            "pre_decision_hash": log_hash(wf)}


def _by_person(steps):
    out = {}
    for found in steps.values():
        for row in found.values():
            for p, n in row.items():
                out[p] = out.get(p, 0) + n
    return dict(sorted(out.items()))


def leadership_decision(world="late_files"):
    """The Leadership Decision (C15-05): the second analyst wants to keep the notes agent the
    evidence says to stop. Changing what the second analyst practices must not change the
    lines the pilot is judged against; any continuation must be bounded and inside the limits."""
    wf = run_chapter15(world)
    then = simulation.as_of(wf, DAY90_AT - 1)
    then.ch15 = _copy.deepcopy(wf.ch15)
    before = [dict(x) for x in simulation.criteria(then, NOTES, judged=False)]
    supported_before = simulation.supported(then, specs(wf))["agents"][NOTES]["supported"]
    simulation.change_practice(then, SECOND, "Judging the agent's notes against what they saw "
                               "on the visit", "Writing up one visit a week by hand", "hana",
                               "The second analyst's wish, recorded as a reason",
                               "The hand-written visit, the practice that has become their "
                               "best work, ends; 50 minutes a week of reading is not writing",
                               [66, 67, 68, 69])
    after = [dict(x) for x in simulation.criteria(then, NOTES, judged=False)]
    supported_after = simulation.supported(then, specs(wf))["agents"][NOTES]["supported"]
    unbounded = _refused_text(lambda: simulation.decide_day90(
        simulation.branch(then), {NOTES: "extend"}, "hana", _record90(then, {NOTES: "extend"})))
    return {"world": world, "supported": sorted(supported_before),
            "criteria_unchanged": before == after,
            "supported_unchanged": supported_before == supported_after,
            "preference_is_evidence": False, "unbounded_extension": unbounded,
            "options": {
                "stop": "Retire the notes agent through the procedure; the second analyst's "
                        f"visits by hand, {_hand_people(wf, NOTES)[SECOND]} min a week",
                "extend": "Keep it to Week 69 on one named question, owned by Hana, with what "
                          "would settle it; refused while any limit is breached",
                "change_practice": "Keep it and move the protected practice to judging its "
                                   "notes; the Week 55 lines still judge the pilot"}}


def pending_at_week52(wf):
    """Gleaner briefs requested in Week 52 with no first review on the record: their reviews
    were scheduled for Monday of Week 53 and dropped by Chapter 14's bound on January. They are
    the consultant's now, outside this simulation (MAW-D118 ruling 6)."""
    reviewed = {e.subject for e in wf.log if e.type == "effort_logged"
                and e.data["category"] == "verification" and e.data["agent_id"] == "gleaner"}
    out = []
    for day in range(1, 6):
        n = sum(1 for r in wf.requests.values() if r.agent_id == "gleaner" and r.task ==
                "draft_brief" and at(52, day) <= r.submitted_at < at(52, day + 1))
        out += [f"W52-{day}-{k}" for k in range(n) if f"W52-{day}-{k}" not in reviewed]
    return out


_CACHE = {}
_KEEP = 3                               # recent alternative runs kept, besides the three worlds


def cached_run(world=CANONICAL_WORLD, choices=None, day90=None, extensions=None):
    """run_chapter15, memoized for read-only use (tests and reports): the three worlds' runs
    with the canonical decisions are kept, and the few most recent others. Never change the
    record returned: branch it first (simulation.branch)."""
    key = repr((world, sorted((choices or {}).items()), sorted((day90 or {}).items()),
                sorted((extensions or {}).items())))
    if key not in _CACHE:
        plain = not (choices or day90 or extensions)
        others = [k for k, v in _CACHE.items() if not v[1]]
        while not plain and len(others) >= _KEEP:
            _CACHE.pop(others.pop(0))
        _CACHE[key] = (run_chapter15(world, choices, day90, extensions), plain)
    return _CACHE[key][0]
