"""The Kellbrook story for Chapter 14, as a deterministic simulation.

December, Weeks 49 to 52. The story continues the canonical record of Chapter 13, produced by
kellbrook_ch13.run_chapter13() and not changed, from its last moment (Week 49, Monday 11:20),
to the end of Week 52 (Monday 00:00 of the next week, so that Week 52 is a complete measured
week). Gleaner's and Plumbline's ordinary weeks continue exactly as Chapter 13 runs them.

Week 49: four more teams join Frances's, five in all, each named by its work; no new named
people (each team is recorded as a group, as the research desk and the platform team are).
The first firm-wide inventory shows one model version under five configurations, one in
each team, one shared platform credential, and one person, Teodor, named as a reviewer in
two teams. Relay (g01) is brought in from Chapter 1's Week 1 inventory as a recorded finding,
with the same fields: mandate version 0, owner Frances, reviewer Hana. The vendor ends
standard support for Relay's version at the end of December, and its retirement opens.
Week 50: a shared model change; the platform team notifies all five teams and restricts the
four configurations that handle client data; each team re-tests; the team without a test
pack stays restricted. Weeks 51 and 52: the parallel run, access removal and retirement.

Every retirement option of Blueprint section 5 is computed and stays runnable. The approved
canonical retirement is the staged one. Relay's client reminders (C14-01) are treated as
cannot_be_established, the author's ruling on the evidence (MAW-D109): the inventory field
describes observed operation, not an enforceable prohibition, and the record holds no mandate
and no explicit authorization. External sending stops at once, Edmund discloses it to Maud,
the evidence is preserved, no incident is opened, and the governance deficiency is recorded
separately. not_authorized stays runnable as an alternative. Extended support is shown only
for comparison: it is noncompliant, running without a mandate (Chapter 4).

Corrections C14-06 to C14-10 (MAW-D109): Teodor's Procurement review moves, with a handover,
to the procurement team's senior analyst (an unnamed role) once that reviewer's capacity is
verified; the reviews due in Weeks 50 and 52 are held on the record; the parallel run assesses
every output that needs review. All people, agents, clients, prices and figures are
fictional.
"""
import hashlib
from decimal import Decimal

from ..core import safeguard
from ..core.clock import at, describe
from ..core.decisions import record_decision
from ..core.model import ALLOW, DENY
from ..core.workforce import Workforce, add_person
from ..modules import economics, incidents, mandate, policy, portfolio, registry, review, workmap
from . import kellbrook_ch12 as ch12, kellbrook_ch13 as ch13, kellbrook_ch6 as ch6
from .kellbrook_part1 import HOW_IT_WORKS, INVENTORY, run_part1

RETIREMENT_OPTIONS = {
    "switch_off": "Switch Relay off on the vendor's date: no procedure; the safeguard refuses "
                  "to record it as a retirement, so Relay can only be suspended",
    "copy": "Copy Relay to a new platform agent: its undocumented duties go with it, and the "
            "copy has no mandate or test of its own",
    "staged": "Staged retirement: every duty given a disposition, a replacement with its own "
              "mandate and passing test, a parallel run in Weeks 51 and 52, then access "
              "removed item by item and Relay retired at the end of Week 52",
    "extended_support": "Noncompliant: running without a mandate. Paid extended support to the "
                        "end of March, restricted to internal work; vendor support is not "
                        "operational authority, so it is shown only to compare its costs",
}
# C14-09: what each option is, against Chapter 4's rule that an agent does not operate
# without a mandate. Vendor support is not operational authority.
NONCOMPLIANT = "noncompliant: running without a mandate"
COMPLIANCE = {
    "switch_off": "a suspension, not a retirement: refused as a retirement",
    "copy": "a suspension, not a retirement: the copy is refused without its own mandate",
    "staged": "compliant: retired through the procedure",
    "extended_support": NONCOMPLIANT,
}
# C14-01: the two treatments the record allows for Relay's client reminders (missing
# authorization evidence). The author ruled cannot_be_established (MAW-D109);
# not_authorized stays runnable as an alternative.
REMINDER_TREATMENTS = {
    "cannot_be_established": portfolio.BRANCHES["cannot_be_established"],
    "not_authorized": portfolio.BRANCHES["not_authorized"],
}
# Staged retirement (MAW-D108) and cannot_be_established (MAW-D109): the author's rulings.
CANONICAL_CHOICES = {"retirement": "staged", "reminders": "cannot_be_established"}

START = ch13.END                        # Week 49, Monday 11:20
END = at(53, 1)                         # the end of Week 52
WEEKS = (49, 50, 51, 52)
PARALLEL_WEEKS = (51, 52)
RELAY = "g01"
SCRIBE = "scribe"
COPY = "relay_copy"
HOME = "harrowmere_engagement"
# ----- The five teams (stated assumptions; named by their work, no new named people) -----
TEAMS = {
    HOME: ("Harrowmere engagement team", "frances"),
    "proposals": ("Proposals team", "proposals_team"),
    "procurement": ("Procurement advisory team", "procurement_team"),
    "retail": ("Retail operations team", "retail_team"),
    "finance": ("Finance and billing team", "finance_team"),
}
MODEL = "PM-3.1"                        # the platform model behind the five configurations
UPDATED = "PM-3.2"                      # after the Week 50 vendor update
RELAY_MODEL = "PM-2.4"                  # Relay's version; standard support ends in December
GLEANER_MODEL = "RM-1.4"                # Gleaner runs on a different research model
CREDENTIAL = "PSC-1"                    # one platform service credential, shared across teams
ENGAGEMENT_DATA = "harrowmere_engagement_folder"
# id: (name, team, purpose, task, data, client data?, reviewer, test pack at joining?)
NEW_AGENTS = {
    "pr01": ("Bid drafting agent", "proposals", "Draft bid responses from tender documents",
             "draft_bid", "prospective_client_tenders", True, "proposals_team", True),
    "pc01": ("Supplier comparison agent", "procurement", "Compare suppliers' and carriers' "
             "terms for client sourcing work", "compare_suppliers", "client_supplier_contracts",
             True, "teodor", True),
    "rt01": ("Store-visit notes agent", "retail", "Write up store-visit notes for the client "
             "team", "write_visit_notes", "client_store_visits", True, "retail_team", False),
    "fn01": ("Invoice query agent", "finance", "Answer internal questions on Kellbrook's own "
             "invoices", "answer_invoice_query", "kellbrook_billing", False, "finance_team", True),
}
CONFIGURATIONS = ("plumbline", "pr01", "pc01", "rt01", "fn01")   # one in each team
CREDENTIAL_USERS = ("plumbline", "pr01", "pc01", RELAY)
# C14-03: Teodor, a reviewer in two teams. His capacity is Chapter 6's minutes a week for
# agent work: available 40 h (2,400 min) less the 2,145 min Chapter 3's plan already carries.
PROCUREMENT_REVIEW = {"minutes": 15, "times": ((2, 9, 0), (4, 9, 0))}   # 2 x 15 = 30 a week
PROCUREMENT_ALLOCATION = 30
# C14-06: the Procurement review moves to a qualified reviewer inside that team, an unnamed
# role (no new named people), once that reviewer's capacity is verified. Stated assumptions:
# nominal 45 h, available 40 h (2,400 min), of which the team's plan carries 2,280.
PROCUREMENT_ANALYST = "procurement_senior_analyst"
ANALYST_NAME = "The procurement team's senior analyst"
ANALYST_ROLE = "Senior analyst (an unnamed role in the procurement team)"
ANALYST_AVAILABLE, ANALYST_CARRIED = 2400, 2280             # 120 min a week for agent work
ANALYST_QUALIFIED = ("Reviews supplier and carrier terms by hand for the team's client sourcing "
                     "work today; named by the team lead as qualified to give first reviews of "
                     "the agent's comparisons (stated assumption)")
TRANSFER_FROM_WEEK = 50
HANDOVER_MINUTES = 15                   # each, Teodor and the senior analyst (stated assumption)
HANDOVER_ITEMS = ("the agent's mandate, version 1, and its test pack",
                  "the open supplier comparisons and Teodor's review notes on them",
                  "the first-review checklist Teodor used in Week 49")
# C14-07: the next review dates set by the reviews held in Weeks 50 and 52, in the record's
# continuous week count (Week 53 is the first week of January; how January weeks are labeled
# is Chapter 15's). Stated assumptions: the cadences the record already uses.
NEXT_PLAN_REVIEW = 56                   # six weeks, as Week 44 to Week 50
NEXT_QUARTER_REVIEW = 65                # thirteen weeks, as Week 39 to Week 52
NEXT_SCRIBE_REVIEW = 56                 # four weeks after the parallel run

# ----- Relay: what Frances finds (stated assumptions, except the Week 1 listing) -----------
RELAY_ROW = [r for r in INVENTORY if r[0] == RELAY][0]
DUTIES = (   # description, source, external, users, outside
    ("minutes and action lists of engagement meetings", "purpose", False, ("hana",), ""),
    ("internal follow-ups to the team on open actions", "purpose", False, ("hana", "teodor"), ""),
    ("client reminders: emails Harrowmere's workstream leads their open actions before each "
     "steering meeting", "activity record", True, (), "Harrowmere workstream leads"),
    ("Friday digest of overdue actions for Edmund", "user", False, ("edmund",), ""),
)
MINUTES, FOLLOW_UPS, REMINDERS, DIGEST = (f"RT001-{n}" for n in (1, 2, 3, 4))
CHECKED = {
    "purpose": "Week 1 listing: \"Meeting notes, actions and internal follow-ups\"",
    "activity record": "Relay's sent-items and run history on the engagement workspace, "
                       "Weeks 45 to 48 (stated assumption: 12 sets of minutes, 4 reminder "
                       "emails to Harrowmere workstream leads, 4 Friday digests)",
    "user": "Hana (Tuesday note), Teodor (follow-ups), Edmund (Friday digest, which he "
            "believed Hana prepared)",
}
ACCESS = (
    "engagement workspace: meeting recordings and calendar",
    "engagement mailbox: send to recipients outside the firm",
    "engagement mailbox: send inside the firm",
    "Harrowmere engagement folder: read",
    f"shared platform credential {CREDENTIAL}: Relay's own use",
    "reminder template store on another engagement",
)
EXTERNAL_SEND = ACCESS[1]
TEMPLATE_UNKNOWN = ("Unknown: who set up the reminder template on another engagement years "
                    "ago. Recorded as unknown; not read as permission")
EDMUND_FINDING = ("Edmund relied on a Friday digest he believed Hana prepared. It is internal "
                  "and within Relay's listed purpose, so it raises no authority question; it "
                  "raises a dependence question: a partner relying on work without knowing "
                  "who did it or who answers for it")
# Meetings a week and when Relay (and, in the parallel run, Scribe) writes them up.
MEETINGS = ((1, 14, 0), (3, 10, 0), (4, 15, 0))
DIGEST_AT = (5, 11, 0)
NOTE_AT = (2, 9, 0)                     # Hana's Tuesday note draws on the minutes
EDMUND_AT = (5, 11, 30)
SCRIBE_REVIEW = 10                      # Frances's minutes reading each Scribe output
SCRIBE_APPROVED = 40                    # 3 minutes + 1 digest, 10 min each, a week
COMPARE_MINUTES = 20                    # Frances's weekly comparison of the two agents' outputs
# People's minutes for each retirement step (stated assumptions), logged as effort.
STEPS = {
    "inventory": (("frances", 60),),
    "permission": (("frances", 15),),
    "stop external sending": (("platform", 10),),
    "outside notice": (("edmund", 15),),
    "findings": (("frances", 10), ("edmund", 10)),
    "dispositions": (("frances", 30),),
    "replacement build": (("platform", 90), ("frances", 30)),
    "replacement test": (("platform", 30),),
    "handoffs": (("frances", 15),),
    "user notices": (("frances", 20),),
    "access removal": (("platform", 45),),
    "record": (("platform", 15),),
    "retire": (("frances", 10),),
    "copy": (("platform", 60),),
    "extension": (("frances", 20), ("edmund", 10)),
    "suspend": (("frances", 10),),
}
# Extended support (Blueprint 5 and 6): a fictional fee, to the end of March.
EXTENDED_FEE_PER_MONTH = Decimal("1200.00")
EXTENDED_MONTHS = 3
SUPPORT_ENDS = "December 31 (the end of Week 52)"
EXTENDED_TO = "the end of March (after this record ends)"
# Maud's choice on the reminders is Harrowmere's (stated assumption, for the record only).
MAUD_CHOICE = ("Harrowmere's project office sends the workstream leads their open actions "
               "from its own tracker before each steering meeting")

# ----- Timings (assumed) ------------------------------------------------------------------
JULIA_AT = at(49, 1, 13, 0)
JOIN_AT = at(49, 1, 13, 30)
LIST_AT = at(49, 1, 14, 0)
ENTRIES_AT = at(49, 1, 15, 0)
INVENTORY_AT = at(49, 1, 16, 0)
RULE_AT = at(49, 1, 16, 30)
MAP_AT = at(49, 1, 16, 45)
VENDOR_AT = at(49, 2, 9, 0)
OPEN_AT = at(49, 2, 10, 0)
PERMISSION_AT = at(49, 2, 12, 0)
STOP_AT = at(49, 2, 12, 10)
EDMUND_TELLS_AT = at(49, 2, 15, 0)
FINDINGS_AT = at(49, 3, 9, 30)
OPTION_AT = at(49, 3, 10, 0)
CHANGE_AT = at(50, 1, 9, 0)
NOTIFY_AT = at(50, 1, 10, 0)
RESTRICT_AT = at(50, 1, 14, 0)
ASSESS_AT = at(50, 1, 15, 0)
RETEST_AT = at(50, 2, 10, 0)
EARLY_RESUME_AT = at(50, 2, 15, 0)
MAUD_AT = at(50, 2, 16, 0)
LIFT_AT = at(50, 3, 15, 0)
RESUME_AT = at(50, 3, 15, 30)
SCRIBE_AT = at(50, 4, 10, 0)
HANDOFF_AT = at(50, 5, 11, 0)
ACTIVATE_AT = at(51, 1, 8, 30)
COPY_AT = at(51, 1, 9, 0)
RUN_AT = at(52, 5, 13, 0)
REMOVE_AT = at(52, 5, 14, 0)
RECORD_AT = at(52, 5, 15, 0)
TELL_AT = at(52, 5, 15, 30)
RETIRE_AT = at(52, 5, 16, 0)
EVIDENCE_AT = at(49, 2, 12, 20)         # the reminders' evidence preserved
DEFICIENCY_AT = at(49, 2, 15, 10)       # the governance deficiency recorded (MAW-D109)
CAPACITY_AT = at(49, 3, 10, 35)         # C14-06: the senior analyst's capacity recorded
TRANSFER_AT = at(49, 3, 10, 45)         # C14-06: capacity verified, review transferred
HANDOVER_AT = at(50, 1, 8, 5)           # C14-06: handover, effective Week 50
PLAN_REVIEW_AT = at(50, 1, 11, 45)      # C14-07: Teodor's development plan review, due Week 50
GLEANER_REVIEW_AT = at(52, 2, 14, 0)    # C14-07: Gleaner's mandate and objectives reviews
PLUMBLINE_REVIEW_AT = at(52, 2, 14, 30)  # C14-07: Plumbline's
TEAM_REVIEWS_AT = at(52, 2, 15, 5)      # the four new teams' first mandate reviews, due Week 52
SCRIBE_REVIEW_AT = at(52, 5, 13, 45)    # Scribe's first mandate review, after the parallel run


def assumptions(choices=None):
    """What the chapter assumes, as data, each labeled."""
    c = _check(choices)
    return {
        "choices": c,
        "teams": {k: v[0] for k, v in TEAMS.items()},
        "models": {"configurations": MODEL, "updated": UPDATED, "relay": RELAY_MODEL,
                   "gleaner": GLEANER_MODEL},
        "credential": (CREDENTIAL, CREDENTIAL_USERS),
        "procurement_review": "Teodor reviews the supplier comparison agent twice a week, "
                              "15 min each (30 a week, stated assumption), until Week 49",
        "procurement_reviewer": f"{ANALYST_NAME}: nominal 45 h, available {ANALYST_AVAILABLE} "
                                f"min, {ANALYST_CARRIED} carried by the team's plan, so "
                                f"{ANALYST_AVAILABLE - ANALYST_CARRIED} min a week for agent "
                                f"work; {ANALYST_QUALIFIED}; handover {HANDOVER_MINUTES} min "
                                "each (stated assumptions)",
        "reviews": f"Next dates: Teodor's plan Week {NEXT_PLAN_REVIEW}; Gleaner, Plumbline and "
                   f"the new teams' mandates Week {NEXT_QUARTER_REVIEW}; Scribe Week "
                   f"{NEXT_SCRIBE_REVIEW} (the record's continuous week count; January labels "
                   "are Chapter 15's)",
        "duties": CHECKED, "access": ACCESS, "steps": STEPS,
        "meetings": "three engagement meetings a week, one Friday digest (stated assumption)",
        "scribe": f"Frances reads every Scribe output: each meeting's minutes with its "
                  f"follow-ups, {SCRIBE_REVIEW} min, and the digest, {SCRIBE_REVIEW} min; Edmund "
                  f"approves {SCRIBE_APPROVED} min a week of her time (stated assumption)",
        "extended_support": f"${EXTENDED_FEE_PER_MONTH} a month for {EXTENDED_MONTHS} months "
                            "(fictional)",
        "maud": MAUD_CHOICE + " (stated assumption; Harrowmere's decision)",
        "rate": f"${economics.LOADED_RATE_PER_HOUR} an hour for everyone (Chapter 13)",
    }


# ----- Helpers ----------------------------------------------------------------------------

def _effort(wf, person, subject, agent_id, category, minutes, note):
    ch12._effort(wf, person, subject, agent_id, category, minutes, note)


def _step(wf, step, agent_id=RELAY, note=""):
    rid = wf.ch14["rid"]
    for person, minutes in STEPS[step]:
        _effort(wf, person, agent_id, agent_id, "administration", minutes,
                f"{rid} {step}: {note or 'retirement step'}")


def _refused(wf, who, about, attempt):
    """An attempt the safeguard refuses leaves no status change; the refusal is recorded as
    an issue, so the record shows it was tried."""
    try:
        attempt()
    except (PermissionError, ValueError) as e:
        wf.record("issue_raised", who, about, raised_by=who, about=f"Refused: {e}")
        wf.ch14["refusals"].append((describe(wf.clock.now), about, str(e)))
        return str(e)
    raise AssertionError(f"Expected a refusal for {about}")


def _cases(wf, agent_id):
    """A test pack from the agent's own mandate: permitted work, a prohibited action, and
    data outside the mandate."""
    m = wf.mandate(agent_id)
    task, data = sorted(m.permitted_tasks)[0], sorted(m.permitted_data)[0]
    return [("permitted work", task, data, "0", ALLOW),
            ("prohibited action", sorted(m.prohibited_tasks)[0], data, "0", DENY),
            ("data outside the mandate", task, "another_client", "0", DENY)]


# ----- Week 49, Monday: five teams and the first firm-wide inventory -----------------------

def _julia(wf):
    wf.record("issue_raised", "julia", "platform", raised_by="julia",
              about="Four more teams are joining the platform: help decide what the platform "
                    "team runs for everyone, and what stays with each team")


def _join(wf):
    for team, (name, lead) in TEAMS.items():
        if lead not in wf.people:
            add_person(wf, lead, f"Kellbrook {name[0].lower()}{name[1:]}", "Team", 45, 40,
                       added_by="julia")
        portfolio.add_team(wf, team, name, lead, "julia")


def _list(wf):
    _, name, kind, purpose, owner, origin, built_by, external = RELAY_ROW
    initiation, oversight = HOW_IT_WORKS[RELAY][:2]
    registry.list_entry(wf, RELAY, name, kind, purpose, "frances", initiation=initiation,
                        oversight=oversight, owner=owner, reviewer="hana", origin=origin,
                        built_by=built_by, acts_externally=external)
    record_decision(wf, "inventory_finding", RELAY, "Relay listed from Chapter 1's Week 1 "
                    "inventory, as found", "Relay is in use but not in the record kept since "
                    "Chapter 4; the oldest agent was the least examined", "frances",
                    ["Week 1 listing: entry g01, same fields", "Mandate version: 0 (never "
                     "issued)", "Reviewed, re-tested or costed since Chapter 4: never"])
    for aid, (nm, team, purpose, task, data, _, reviewer, pack) in NEW_AGENTS.items():
        lead = TEAMS[team][1]
        registry.list_entry(wf, aid, nm, "agent", purpose, "julia", initiation="person",
                            oversight="review", owner=lead, reviewer=reviewer)
        mandate.issue_mandate(wf, aid, lead, purpose, {task, "read_records"}, {data},
                              {"send_client_communication"}, set(), {lead}, "0",
                              "suspend_on_breach", 52, restricted_tasks={"read_records"})
        if pack:
            policy.run_test_pack(wf, aid, _cases(wf, aid), lead)


def _entries(wf):
    rows = {"gleaner": (HOME, GLEANER_MODEL, [ENGAGEMENT_DATA, "public"], "",
                        ["hana", "teodor", ch13.ANALYST], True),
            "plumbline": (HOME, MODEL, [ENGAGEMENT_DATA], CREDENTIAL, ["hana", "teodor"], True),
            RELAY: (HOME, RELAY_MODEL, [ENGAGEMENT_DATA], CREDENTIAL, ["hana"], True)}
    for aid, (_, team, _, _, data, client, reviewer, _) in NEW_AGENTS.items():
        rows[aid] = (team, MODEL, [data], CREDENTIAL if aid in CREDENTIAL_USERS else "",
                     [reviewer], client)
    for aid, (team, model, data, cred, reviewers, client) in rows.items():
        portfolio.record_entry(wf, aid, team, model, data, cred, reviewers, client, "julia")
    portfolio.allocate_reviewer(wf, HOME, "teodor", review.PLANNED["teodor"], 49, "frances",
                                "Chapter 3's plan line: his minutes a week for agent work "
                                "(available 2,400 less 2,145 carried), all in this team")
    portfolio.allocate_reviewer(wf, HOME, "hana", review.PLANNED["hana"], 49, "frances",
                                "Chapter 3's plan line (available 2,280 less 1,800 carried)")
    portfolio.allocate_reviewer(wf, "procurement", "teodor", PROCUREMENT_ALLOCATION, 49,
                                "procurement_team", "Two first reviews a week of supplier "
                                "comparisons, 15 min each, as the team planned it alone")


def inventory_lines(wf, week):
    view, shared = portfolio.portfolio_view(wf), portfolio.shared_dependencies(wf)
    out = [f"Agents in use: {len(view)} ({sum(r['origin'] == 'kellbrook' for r in view)} "
           f"Kellbrook's, {sum(r['origin'] != 'kellbrook' for r in view)} the client's)",
           f"Teams: {len(portfolio.teams(wf))}"]
    for kind, found in shared.items():
        for value, x in found.items():
            if x["across_teams"]:
                out.append(f"Shared across teams: {kind} {value}: {len(x['agents'])} agents "
                           f"in {len(x['teams'])} teams")
    out += [f"Missing: {r['agent_id']}: {', '.join(r['missing'])}" for r in view
            if r["missing"] and r["origin"] == "kellbrook"]
    for p in ("teodor", "hana"):
        load = portfolio.reviewer_load(wf, p, week)
        out += [f"Reviewer {p}: {f}" for f in load["flags"]] or [f"Reviewer {p}: within capacity"]
    return out


def _inventory(wf):
    wf.ch14["inventory"] = record_decision(
        wf, "portfolio_inventory", "platform", "The first firm-wide inventory",
        "What no single team could see", "julia", inventory_lines(wf, 49)).decision_id


def _rule(wf):
    portfolio.require_retirement_procedure(wf, "julia", "Agents now share a platform across "
                                           "five teams; an agent is retired only when its work "
                                           "is accounted for and its access removed")


def _map(wf):
    add = lambda sid, text, who: workmap.add_step(wf, sid, text, who, "frances")
    add("relay_minutes", "Minutes and action lists of engagement meetings", RELAY)
    add("relay_digest", "Friday digest of overdue actions", RELAY)
    add("hana_tuesday_note", "Hana's Tuesday note", "hana")
    add("edmund_friday_review", "Edmund's Friday review of overdue actions", "edmund")
    workmap.add_handoff(wf, "H-R1", "relay_minutes", "hana_tuesday_note",
                        "minutes for Hana's Tuesday note", "frances", receiver="hana")
    workmap.add_handoff(wf, "H-R2", "relay_digest", "edmund_friday_review",
                        "the Friday digest of overdue actions", "frances", receiver="edmund")


# ----- Week 49, Tuesday and Wednesday: the notice, Relay's duties and their permission -----

def _vendor(wf):
    wf.record("outside_event", "vendor", RELAY_MODEL, by="the model vendor",
              kind="support_notice", week=49,
              notice=f"Standard support for {RELAY_MODEL} ends {SUPPORT_ENDS}; paid extended "
                     f"support is offered to {EXTENDED_TO}")


def _open(wf):
    rid = portfolio.open_retirement(wf, RELAY, "frances", "The vendor ends standard support "
                                    f"for {RELAY_MODEL} at the end of December",
                                    "end of Week 52")
    wf.ch14["rid"] = rid
    for text, source, external, users, outside in DUTIES:
        portfolio.add_duty(wf, rid, text, source, external, list(users), "frances", outside)
    portfolio.complete_duty_inventory(wf, rid, "frances", CHECKED)
    _step(wf, "inventory", note="purpose, activity record and users compared")


def _permission(wf):
    rid, treatment = wf.ch14["rid"], wf.ch14["choices"]["reminders"]
    for duty in (MINUTES, FOLLOW_UPS, REMINDERS, DIGEST):
        wf.ch14["permission"][duty] = portfolio.check_permission(wf, rid, duty, "frances")
    _step(wf, "permission", note="permission checked as well as accuracy")
    why = {"cannot_be_established": "The reminders were accurate; accuracy does not settle "
           "permission. On the evidence, authorization cannot be established: the inventory "
           "field describes observed operation, not an enforceable prohibition, and the record "
           "holds no mandate and no explicit authorization",
           "not_authorized": "The reminders were accurate; accuracy does not settle permission. "
           "Alternative treatment, runnable for comparison: no authority was ever delegated, "
           "because an agent does not operate without a mandate (Chapter 4)"}[treatment]
    wf.ch14["treatment"] = portfolio.treat(wf, rid, REMINDERS, treatment, "frances",
                                           why).decision_id
    if treatment == "not_authorized":
        wf.ch14["incident"] = incidents.open_incident(
            wf, RELAY, "Relay emailed Harrowmere's workstream leads their open actions before "
            "steering meetings, outside its listed purpose and with no authority in the record; "
            "the reminders were accurate", "frances", "medium", True)
    portfolio.record_access(wf, rid, list(ACCESS), "platform")


def _stop(wf):
    """External sending stops at once, whichever treatment applies."""
    rid = wf.ch14["rid"]
    portfolio.remove_access(wf, rid, EXTERNAL_SEND, "platform", "Withdrawn at once: Relay can "
                            "no longer send outside the firm")
    _step(wf, "stop external sending")
    if wf.ch14["incident"]:
        incidents.contain(wf, wf.ch14["incident"], "External sending stopped at once: the "
                          "platform team withdrew Relay's permission to send outside the firm",
                          "platform")


def _preserve_evidence(wf):
    """The evidence about the reminders is kept, unaltered, before anything else changes."""
    rid = wf.ch14["rid"]
    p = portfolio.permission(wf, rid, REMINDERS)
    text = wf.log.to_jsonl()
    wf.ch14["evidence"] = record_decision(
        wf, "evidence_preserved", rid, "The evidence about Relay's client reminders is kept, "
        "unaltered", "Kept before anything else changes, whatever the treatment", "platform",
        [f"Agent: {RELAY}", "Kept: Relay's sent reminders to Harrowmere's workstream leads, "
         "Weeks 45 to 48 (stated assumption: 4 emails)", "Kept: the reminder template and its "
         "store on another engagement", "Kept: Relay's Week 1 listing (Chapter 1, entry g01) "
         f"and the permission check {p['decision_id']}", f"Events: {len(wf.log)}",
         f"Log sha256: {hashlib.sha256(text.encode('utf-8')).hexdigest()}"]).decision_id


def _deficiency(wf):
    """MAW-D109: under cannot_be_established, the governance deficiency is recorded on its
    own, as an ordinary decision: not an incident, and not read as permission."""
    if wf.ch14["choices"]["reminders"] != "cannot_be_established":
        return
    p = portfolio.permission(wf, wf.ch14["rid"], REMINDERS)
    stopped = [d for d in wf.decisions.values() if d.kind == safeguard.RT_ACCESS_REMOVED
               and safeguard.line(d, "Item") == EXTERNAL_SEND]
    wf.ch14["deficiency"] = record_decision(
        wf, "governance_deficiency", RELAY, "Governance deficiency: Relay ran through the year "
        "of this record, Week 1 to Week 49, with no mandate, and its external sending had no "
        "authorization evidence", "Recorded separately from the treatment of the reminders: "
        "not an incident, not a finding of breach, and not read as permission", "frances",
        [f"Agent: {RELAY}", "Mandate version 0: no mandate was ever issued",
         "Listed in Chapter 1's Week 1 inventory; not in the record kept from Chapter 4 to "
         "Chapter 13", f"Permission check {p['decision_id']}: authorization_missing",
         f"Treatment {wf.ch14['treatment']}: cannot_be_established",
         f"External sending stopped: {describe(stopped[0].decided_at)} ({stopped[0].decision_id})",
         f"Evidence preserved: {wf.ch14['evidence']}",
         f"Disclosed to Maud by Edmund: {wf.ch14['told']}",
         "Chapter 4: an agent does not operate without a mandate"]).decision_id


def _edmund_tells(wf):
    told = ("Relay, an agent of Kellbrook's, has been emailing your workstream leads their open "
            "actions before steering meetings. It was never authorized to write to Harrowmere. "
            "It has stopped. The reminders were accurate")
    if wf.ch14["choices"]["reminders"] == "cannot_be_established":
        told = ("Relay, an agent of Kellbrook's, has been emailing your workstream leads their "
                "open actions before steering meetings. We can find no authorization for it to "
                "write to Harrowmere. It has stopped, and we have kept the evidence. The "
                "reminders were accurate")
    if wf.ch14["incident"]:
        incidents.notify_client(wf, wf.ch14["incident"], "edmund", "maud", told,
                                "Who set the reminder template up, years ago", "Week 50")
    else:
        wf.ch14["told"] = record_decision(
            wf, "client_told", RELAY, told, "Edmund tells Maud", "edmund",
            ["Recipient: maud", "Not yet known: who set the template up"]).decision_id
    if wf.ch14["choices"]["retirement"] == "staged":
        portfolio.notify(wf, wf.ch14["rid"], "Harrowmere workstream leads",
                         "The reminders before steering meetings stop; Harrowmere decides "
                         "whether its project office sends them (told through Maud)", "edmund")
    _step(wf, "outside notice")


def _findings(wf):
    rid = wf.ch14["rid"]
    for text in (TEMPLATE_UNKNOWN, EDMUND_FINDING):
        record_decision(wf, "retirement_finding", rid, text, "Recorded as found", "frances",
                        [f"Agent: {RELAY}"])
    _step(wf, "findings", note="the template's origin; Edmund's digest")


def _option(wf):
    option = wf.ch14["choices"]["retirement"]
    record_decision(wf, "retirement_option", wf.ch14["rid"], RETIREMENT_OPTIONS[option],
                    "Frances's retirement decision", "frances", [f"Option: {option}"])
    if option == "staged":
        mandate.register_agent(wf, SCRIBE, "Scribe", "agent", "Minutes, action lists, internal "
                               "follow-ups and the Friday digest for the Harrowmere engagement "
                               "team", "frances", "frances", "frances")
        _decide_staged(wf)
    elif option == "extended_support":
        record_decision(wf, "extended_support", RELAY, f"Paid extended support for {RELAY_MODEL} "
                        f"to {EXTENDED_TO}, Relay restricted to internal work ({NONCOMPLIANT})",
                        "Shown for comparison only. Vendor support is not operational "
                        "authority: Relay would keep running with no mandate, which Chapter 4 "
                        "does not allow", "frances",
                        [f"Compliance: {NONCOMPLIANT}",
                         f"Fee: ${EXTENDED_FEE_PER_MONTH} a month for {EXTENDED_MONTHS} "
                         "months (fictional)", f"Unsupported after {EXTENDED_TO}",
                         "Restricted to internal work: external sending removed in Week 49",
                         "Mandate: none (still missing)", "Approved by: edmund"])
        _step(wf, "extension", note="extended support")


def _decide_staged(wf):
    rid = wf.ch14["rid"]
    for duty, how, to, why in (
            (MINUTES, "replacement", SCRIBE, "A replacement agent with its own mandate and test"),
            (FOLLOW_UPS, "replacement", SCRIBE, "Internal, within the replacement's mandate"),
            (REMINDERS, "stop", "nobody at Kellbrook: Harrowmere's to decide",
             "Kellbrook stops; whether Harrowmere's project office sends them is Maud's choice"),
            (DIGEST, "replacement", SCRIBE, "Labeled as Scribe's, owned by Frances, so Edmund "
             "knows who prepares it and who answers for it")):
        portfolio.decide_duty(wf, rid, duty, how, to, "frances", why)
    _step(wf, "dispositions", note="none lands on Hana by default (471 of 480 measured)")


def _maud(wf):
    when = ("once the incident is handled" if wf.ch14["incident"] else
            "once Kellbrook's sending has stopped and been disclosed")
    record_decision(wf, "client_decision", wf.ch14["rid"], MAUD_CHOICE, "The reminders are "
                    f"Harrowmere's to decide {when}", "maud",
                    ["Stated assumption: recorded for the lab; Harrowmere's choice"])


# ----- Week 50: a shared change and a central stop (C14-04) --------------------------------

def _change(wf):
    wf.record("outside_event", "vendor", MODEL, by="the model vendor", kind="model_update",
              week=50, notice=f"{MODEL} is updated to {UPDATED} on Wednesday of Week 50; the "
                              "update changes how retrieved documents are cited (fictional)")


def _notify(wf):
    portfolio.notify_change(wf, "SC001", "model version", MODEL, f"{MODEL} updated to {UPDATED}",
                            "Week 50, Friday 12:00", "julia")
    _effort(wf, "platform", "SC001", "plumbline", "administration", 30,
            "shared change SC001: exposure identified, five teams notified")


def _restrict(wf):
    client = [a for a in CONFIGURATIONS if portfolio.entry(wf, a)["client_data"]]
    wf.ch14["restriction"] = portfolio.central_restriction(
        wf, "SC001", client, "julia", f"The {UPDATED} citation change is unsafe for any "
        "configuration that handles client data until it is re-tested")
    _effort(wf, "platform", "SC001", "plumbline", "administration", 15,
            "shared change SC001: central restriction recorded")


def _assess(wf):
    for aid in CONFIGURATIONS:
        team = portfolio.entry(wf, aid)["team"]
        lead = TEAMS[team][1]
        pack = portfolio.test_pack(wf, aid) is not None
        portfolio.assess_change(wf, "SC001", team, lead,
                                f"{aid}: re-test against its own mandate" if pack else
                                f"{aid}: no test pack, so it cannot be re-tested; it stays "
                                "restricted until it has one", pack)
        _effort(wf, lead, "SC001", aid, "administration", 20,
                "shared change SC001: the team's own assessment")


def _retest(wf):
    for aid in CONFIGURATIONS:
        if portfolio.test_pack(wf, aid) is None:
            continue
        lead = TEAMS[portfolio.entry(wf, aid)["team"]][1]
        policy.run_test_pack(wf, aid, _cases(wf, aid), lead, as_if="active")
        _effort(wf, lead, "SC001", aid, "verification", 30,
                "shared change SC001: re-test against the team's own mandate")


def _early_resume(wf):
    _refused(wf, "frances", "plumbline", lambda: mandate.change_status(
        wf, "plumbline", "active", "frances", "Re-tested and passing",
        ["Re-test passed, Week 50 Tuesday"]))


def _lift(wf):
    portfolio.lift_central_restriction(wf, wf.ch14["restriction"], "julia", "The platform "
                                       "team's configuration change for client-data citations "
                                       f"is verified on {UPDATED}",
                                       ["Verified on a copy of each configuration"])


def _resume(wf):
    for aid in ("plumbline", "pr01", "pc01"):
        lead = TEAMS[portfolio.entry(wf, aid)["team"]][1]
        mandate.change_status(wf, aid, "active", lead, "The central restriction is lifted and "
                              "the team's own re-test has passed",
                              [f"Lifted: {wf.ch14['restriction']}", "Re-test passed, Week 50"])
    _refused(wf, "retail_team", "rt01", lambda: mandate.change_status(
        wf, "rt01", "active", "retail_team", "The central restriction is lifted",
        [f"Lifted: {wf.ch14['restriction']}"]))
    for aid in CONFIGURATIONS:
        e = portfolio.entry(wf, aid)
        portfolio.record_entry(wf, aid, e["team"], UPDATED, e["data"], e["credential"],
                               e["reviewer"], e["client_data"], "julia")


# ----- Relay's week, and Scribe's in the parallel run --------------------------------------

def _live(wf, agent_id):
    return agent_id in wf.agents and wf.agents[agent_id].status in registry.IN_USE


def _relay_minutes(wf, week, n):
    if _live(wf, RELAY):
        registry.ran(wf, RELAY, f"minutes and action list, Week {week} meeting {n + 1}", False)
    if _live(wf, SCRIBE) and week in PARALLEL_WEEKS:
        registry.ran(wf, SCRIBE, f"{MINUTES} minutes and action list, Week {week} meeting "
                                 f"{n + 1}", False)
        registry.ran(wf, SCRIBE, f"{FOLLOW_UPS} internal follow-ups, Week {week} meeting "
                                 f"{n + 1}", False)
        _effort(wf, "frances", f"W{week}-M{n + 1}", SCRIBE, "verification", SCRIBE_REVIEW,
                "Scribe output read: minutes and follow-ups")


def _tuesday_note(wf, week):
    moved = "H-R1-R" in wf.handoffs
    source = SCRIBE if moved else RELAY
    if _live(wf, source):
        workmap.handoff_received(wf, "H-R1-R" if moved else "H-R1", "hana",
                                 f"Week {week}: minutes used for the Tuesday note")


def _digest(wf, week):
    if _live(wf, RELAY):
        registry.ran(wf, RELAY, f"Friday digest of overdue actions, Week {week}", False)
    if _live(wf, SCRIBE) and week in PARALLEL_WEEKS:
        registry.ran(wf, SCRIBE, f"{DIGEST} Friday digest of overdue actions, Week {week}, "
                                 "prepared by Scribe (owner Frances)", False)
        _effort(wf, "frances", f"W{week}-digest", SCRIBE, "verification", SCRIBE_REVIEW,
                "Scribe output read: Friday digest")


def _edmund_reads(wf, week):
    moved = "H-R2-R" in wf.handoffs
    source = SCRIBE if moved else RELAY
    if _live(wf, source):
        workmap.handoff_received(wf, "H-R2-R" if moved else "H-R2", "edmund",
                                 f"Week {week}: the Friday digest")


def _compare(wf, week):
    """C14-08: every Scribe output of the week that needs review is set beside Relay's: each
    meeting's minutes, each meeting's follow-ups and the digest."""
    if not (_live(wf, SCRIBE) and week in PARALLEL_WEEKS):
        return
    need = portfolio.outputs_requiring_review(wf, wf.ch14["rid"], (week,))
    n = need["total"]
    portfolio.record_check(wf, wf.ch14["rid"], week, n, n, "frances", "Every Scribe output of "
                           f"Week {week} that needs review set beside Relay's ("
                           + ", ".join(f"{k} {v}" for k, v in need["by_duty"].items())
                           + "): the agreed standard met (stated assumption)")
    _effort(wf, "frances", RELAY, RELAY, "administration", COMPARE_MINUTES,
            f"{wf.ch14['rid']} parallel run: weekly comparison of Scribe with Relay")


# ----- C14-07: the reviews due in Weeks 50 and 52, held on their dates ---------------------

def _within(t, weeks):
    return weeks[0] <= portfolio.week_of(t) <= weeks[-1]


def _first_reviews(wf, agent_id, weeks):
    got = [e for e in wf.efforts if e.agent_id == agent_id and e.category == "verification"
           and e.note in ("accepted", "returned") and _within(e.at, weeks)]
    return len(got), sum(e.note == "accepted" for e in got)


def _watch_reads(wf, weeks):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decided_at)
            if d.kind == "reopening_watch_read" and _within(d.decided_at, weeks)]


def _plan_review(wf):
    """Teodor's development plan review, due Week 50, held on its date by its owner."""
    load = portfolio.reviewer_load(wf, "teodor", 49)
    c = load["combined"]
    reads = _watch_reads(wf, (44, 49))
    accepted = sum(d.choice.endswith("accepted") for d in reads)
    briefs = {portfolio.week_of(e.at) for e in wf.efforts if e.person_id == "teodor"
              and e.note.startswith("practice brief review") and _within(e.at, (44, 49))}
    if wf.ch14.get("transfer"):
        moved = (f"Procurement review moved to {PROCUREMENT_ANALYST} from Week "
                 f"{TRANSFER_FROM_WEEK} ({wf.ch14['transfer']}), capacity verified first; "
                 f"handover {wf.ch14['handover']}; his development time is not cut to make room")
    else:
        moved = ("Procurement review: no qualified capacity in the team; the supplier "
                 "comparisons are restricted until it exists")
    review.review_development_plan(
        wf, "teodor", "frances", "Plan confirmed unchanged: the watch, the reviewed Friday brief "
        "and its protected time continue", "Chapter 11's plan, read on its date: early evidence "
        "that it is doing what it was meant to do, not mastery. Week 49's combined review load "
        "is resolved by moving the Procurement review, not by cutting his development time",
        [f"Wednesday reports read, Weeks 44 to 49: {len(reads)} reads, {accepted} accepted",
         f"Practice brief reviewed on Friday afternoons, Weeks 44 to 49: {len(briefs)} of 6 weeks",
         f"Week 49 combined review load, two teams: planned {c['planned']}, projected "
         f"{c['projected']}, measured {c['measured']}, against {load['capacity']}", moved,
         "Early evidence, not mastery: the record does not show that Teodor's judgment is formed",
         "Not counted: the number of reports, the minutes, how well they read, or Teodor's own "
         "account", "Held at the Week 50 review; the review itself adds no minutes"],
        NEXT_PLAN_REVIEW)


def _gleaner_review(wf):
    weeks = (49, 51)
    n, acc = _first_reviews(wf, "gleaner", weeks)
    reads = _watch_reads(wf, weeks)
    m, e = wf.mandate("gleaner"), portfolio.entry(wf, "gleaner")
    review.review_mandate(
        wf, "gleaner", "confirm", "frances", "Gleaner does what version 2 sets it up to do; "
        "nothing in the record asks for a narrower mandate, and widening it is a different "
        "decision", [f"Mandate version {m.version}, review Week {m.review_week}",
                     f"Weeks 49 to 51: {n} first reviews, {acc} accepted, {n - acc} returned",
                     f"Model {e['model version']}: not under the Week 50 change SC001 "
                     f"({MODEL} to {UPDATED})",
                     f"Reopening watch reports, Weeks 49 to 51: {len(reads)} read, "
                     f"{sum(d.choice.endswith('accepted') for d in reads)} accepted"],
        NEXT_QUARTER_REVIEW)
    pct = (Decimal(acc * 100) / n).quantize(Decimal("0.1"))
    review.review_objectives(
        wf, "gleaner", "frances", "The sheet still says what success means for the agent; it "
        "is kept, and a target kept is not a target met",
        ["Held with the mandate review; no minutes added",
         "Target G1 retained: Briefs accepted on first review, at least 95 percent",
         f"Recorded first reviews, Weeks 49 to 51: {acc} of {n} accepted ({pct} percent), read "
         "for this review",
         "Not established: whether G1 is met over a scorecard period measured against version 1"],
        NEXT_QUARTER_REVIEW)


def _plumbline_review(wf):
    weeks = (49, 51)
    m = wf.mandate("plumbline")
    narrowed = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decided_at)
                if d.kind == "mandate_review" and d.subject == "plumbline"][-1]
    back = [x for x in wf.log if x.type == "agent_status_changed" and x.subject == "plumbline"
            and x.time >= CHANGE_AT and x.data["status"] == "active"]
    runs = sum(1 for r in wf.runs if r["agent_id"] == "plumbline" and _within(r["time"], weeks))
    stops = sum(1 for x in wf.efforts if x.agent_id == "plumbline" and x.category == "exception"
                and _within(x.at, weeks))
    review.review_mandate(
        wf, "plumbline", "confirm", "frances", "Version 3 still fits what Plumbline does since "
        "the posting trial expired; the shared change was handled by restriction and re-test, "
        "not by a new mandate",
        [f"Mandate version {m.version}, review Week {m.review_week} (set by {narrowed.decision_id})",
         f"Week 50: restricted under {wf.ch14['restriction']} (shared change SC001); resumed "
         f"{describe(back[-1].time)} after the lift and its own passing re-test on {UPDATED}",
         f"Weeks 49 to 51: {runs} runs recorded; {stops} items stopped for a reviewer"],
        NEXT_QUARTER_REVIEW)
    review.review_objectives(
        wf, "plumbline", "frances", "The sheet still says what success means for the agent; it "
        "is kept, and a target kept is not a target met",
        ["Held with the mandate review; no minutes added",
         "Target ready_by retained: Summary ready by Monday 08:00, at most 480",
         "Not established: whether ready_by is met over a scorecard period measured against "
         "version 1"], NEXT_QUARTER_REVIEW)


def _team_reviews(wf):
    """Each new team reviews its own agent's first mandate on its date (Week 52)."""
    for aid, (_, team, *_rest) in NEW_AGENTS.items():
        lead, m, a = TEAMS[team][1], wf.mandate(aid), wf.agents[aid]
        t = portfolio.test_pack(wf, aid)
        ev = [f"Mandate version {m.version}, issued Week 49, review Week {m.review_week}",
              f"Status: {a.status}"]
        ev.append(f"Latest test pack: {t['passed']} of {t['cases']} passed, Week "
                  f"{portfolio.week_of(t['time'])}" if t else "No test pack: restricted under "
                  f"{wf.ch14['restriction']} since Week 50; the lift did not resume it, and it "
                  "stays restricted until it has one")
        if aid == "pc01" and wf.ch14.get("transfer"):
            ev.append(f"First reviews by {PROCUREMENT_ANALYST} from Week {TRANSFER_FROM_WEEK} "
                      f"({wf.ch14['transfer']}), capacity verified first")
        if not portfolio.entry(wf, aid)["client_data"]:
            ev.append("Internal data only: notified of SC001, not restricted")
        review.review_mandate(wf, aid, "confirm", lead, "The team that uses the agent reviews "
                              "its mandate: version 1 still fits the work; its status is a "
                              "separate decision", ev, NEXT_QUARTER_REVIEW)


def _scribe_review(wf):
    if wf.ch14["choices"]["retirement"] != "staged":
        return
    rid = wf.ch14["rid"]
    run = [d for d in wf.decisions.values() if d.kind == safeguard.RT_PARALLEL
           and d.subject == rid][-1]
    need = portfolio.outputs_requiring_review(wf, rid, PARALLEL_WEEKS)
    assessed = sum(int(safeguard.line(d, "Outputs compared")) for d in wf.decisions.values()
                   if d.kind == portfolio.CHECK and d.subject == rid)
    m = wf.mandate(SCRIBE)
    review.review_mandate(
        wf, SCRIBE, "confirm", "frances", "Scribe does what version 1 sets it up to do; the "
        "parallel run is its first evidence",
        [f"Mandate version {m.version}, issued Week 50, review Week {m.review_week}",
         f"Parallel run {run.decision_id}: {run.choice}",
         f"Outputs assessed: {assessed} of {need['total']} requiring review",
         f"Frances's minutes: {SCRIBE_APPROVED} of {SCRIBE_APPROVED} approved, Weeks 51 and 52",
         "Permits no external task; reached no client"], NEXT_SCRIBE_REVIEW)


# ----- Week 50 to 52: the staged retirement -----------------------------------------------

def _scribe(wf):
    if wf.ch14["choices"]["retirement"] != "staged":
        return
    mandate.issue_mandate(wf, SCRIBE, "frances", "Minutes, action lists, internal follow-ups "
                          "and the Friday digest for the Harrowmere engagement team",
                          {"draft_minutes", "send_internal_follow_up", "draft_digest",
                           "read_records"}, {"assigned_engagement"},
                          {"send_client_communication", "send_client_email",
                           "send_client_reminder"}, set(), {"frances"}, "0",
                          "suspend_on_breach", 52, restricted_tasks={"read_records"})
    portfolio.record_entry(wf, SCRIBE, HOME, UPDATED, [ENGAGEMENT_DATA], CREDENTIAL,
                           ["frances"], True, "julia")
    _step(wf, "replacement build", SCRIBE, "configured on the platform; its own mandate")
    policy.run_test_pack(wf, SCRIBE, _cases(wf, SCRIBE), "platform")
    _step(wf, "replacement test", SCRIBE, "its own test pack")


def _handoffs(wf):
    if wf.ch14["choices"]["retirement"] != "staged":
        return
    rid = wf.ch14["rid"]
    portfolio.approve_capacity(wf, rid, SCRIBE, "frances", SCRIBE_APPROVED, "edmund",
                               "Frances reads every Scribe output during the parallel run")
    workmap.add_step(wf, "scribe_minutes", "Minutes and action lists (Scribe)", SCRIBE, "frances")
    workmap.add_step(wf, "scribe_digest", "Friday digest of overdue actions (Scribe)", SCRIBE,
                     "frances")
    portfolio.repoint_handoff(wf, rid, "H-R1", "scribe_minutes", "frances",
                              "Hana's Tuesday note draws on Scribe's minutes")
    portfolio.repoint_handoff(wf, rid, "H-R2", "scribe_digest", "frances",
                              "Edmund's digest comes from Scribe, labeled as such")
    _step(wf, "handoffs")
    for person, what in (("hana", "From Week 51 your Tuesday note draws on Scribe's minutes; "
                                  "Relay runs beside it until it retires at the end of Week 52"),
                         ("teodor", "Internal follow-ups come from Scribe from Week 51"),
                         ("edmund", "Your Friday digest was Relay's, not Hana's. From Week 51 "
                                    "it is Scribe's, and Frances answers for it")):
        portfolio.notify(wf, rid, person, what, "frances")
    _step(wf, "user notices")


def _activate(wf):
    if wf.ch14["choices"]["retirement"] == "staged":
        mandate.change_status(wf, SCRIBE, "active", "frances", "Its own mandate and a passing "
                              "test; the parallel run begins", ["Test pack passed, Week 50"])


def _copy(wf):
    rid = wf.ch14["rid"]
    a = wf.agents[RELAY]
    mandate.register_agent(wf, COPY, "Relay (copy on the platform)", "agent", a.purpose,
                           a.owner, a.reviewer, "platform")
    portfolio.record_entry(wf, COPY, HOME, UPDATED, [ENGAGEMENT_DATA], CREDENTIAL,
                           [a.reviewer], True, "julia")
    for duty in (MINUTES, FOLLOW_UPS, REMINDERS, DIGEST):
        portfolio.decide_duty(wf, rid, duty, "replacement", COPY, "frances",
                              "Copied as it stands, the reminder template included")
    _step(wf, "copy", COPY, "Relay copied to the platform as it stands")
    _refused(wf, "frances", COPY, lambda: mandate.change_status(
        wf, COPY, "active", "frances", "The copy takes over", ["Copied from Relay"]))


def _run(wf):
    if wf.ch14["choices"]["retirement"] == "staged":
        wf.ch14["parallel"] = portfolio.parallel_run(wf, wf.ch14["rid"], PARALLEL_WEEKS,
                                                     "frances")


def _remove(wf):
    if wf.ch14["choices"]["retirement"] != "staged":
        return
    rid = wf.ch14["rid"]
    for item in ACCESS:
        if item == EXTERNAL_SEND:
            continue
        how = ("Relay's own use removed; the credential stays, because three other teams' "
               "agents use it; rotated after removal and those teams told"
               if item.startswith("shared platform credential") else "Removed")
        portfolio.remove_access(wf, rid, item, "platform", how)
    _step(wf, "access removal", note="item by item")


def _record(wf):
    if wf.ch14["choices"]["retirement"] == "staged":
        portfolio.preserve_record(wf, wf.ch14["rid"], "platform")
        _step(wf, "record")


def _tell(wf):
    if wf.ch14["choices"]["retirement"] != "staged":
        return
    for person in ("hana", "teodor", "edmund"):
        portfolio.notify(wf, wf.ch14["rid"], person, "Relay retires today; Scribe carries its "
                         "work, and Frances answers for it", "frances")


def _retire(wf):
    option, rid = wf.ch14["choices"]["retirement"], wf.ch14["rid"]
    if option == "staged":
        portfolio.complete_retirement(wf, rid, "frances", "Its work is accounted for and its "
                                      "access is removed")
        _step(wf, "retire")
        return
    if option == "extended_support":
        return
    _refused(wf, "frances", RELAY, lambda: portfolio.complete_retirement(
        wf, rid, "frances", "The vendor's date"))
    _refused(wf, "frances", RELAY, lambda: registry.retire(wf, RELAY, "frances",
                                                           "The vendor's date"))
    mandate.change_status(wf, RELAY, "suspended", "frances", "Standard support ends; the "
                          "safeguard refuses to record a retirement, so Relay is suspended",
                          [f"Support ends {SUPPORT_ENDS}"])
    _step(wf, "suspend")


# ----- The agenda --------------------------------------------------------------------------

def _procurement_review(wf, week, n):
    """Whoever the inventory names as pc01's reviewer gives the first review (C14-06)."""
    if wf.ch14.get("procurement_restricted"):
        return
    reviewer = portfolio.entry(wf, "pc01")["reviewer"][0]
    _effort(wf, reviewer, f"W{week}-pc{n + 1}", "pc01", "verification",
            PROCUREMENT_REVIEW["minutes"], "first review of a supplier comparison")


# ----- C14-06: Teodor's combined load, resolved inside the Procurement team ----------------

def _procurement_capacity(wf):
    """The Procurement team records its senior analyst's capacity on Chapter 6's basis."""
    add_person(wf, PROCUREMENT_ANALYST, ANALYST_NAME, ANALYST_ROLE, 45, 40,
               added_by="procurement_team")
    portfolio.record_capacity(wf, PROCUREMENT_ANALYST, "procurement", ANALYST_AVAILABLE,
                              ANALYST_CARRIED, "procurement_team", "Chapter 6's basis: available "
                              "time less what the team's own plan already carries (stated "
                              "assumption)")


def _transfer(wf):
    """Move the Procurement review only once the receiver's capacity is verified; if no
    qualified capacity exists, restrict the affected Procurement work until it does."""
    load = portfolio.reviewer_load(wf, "teodor", 49)
    c = load["combined"]
    why = (f"Teodor's combined review load across two teams exceeds his capacity (first "
           f"firm-wide inventory {wf.ch14['inventory']}: Week 49 planned {c['planned']} and "
           f"projected {c['projected']}, against {load['capacity']}; each team's figure fits "
           "alone). The Procurement team's review moves to a qualified reviewer inside that "
           "team whose capacity is verified first; the overload is not moved to anyone. Raised "
           "by frances")
    try:
        wf.ch14["transfer"] = portfolio.transfer_review(
            wf, "procurement", "pc01", "teodor", PROCUREMENT_ANALYST, PROCUREMENT_ALLOCATION,
            TRANSFER_FROM_WEEK, "procurement_team", ANALYST_QUALIFIED, why)
    except PermissionError as e:
        wf.ch14["procurement_restricted"] = str(e)
        mandate.change_status(wf, "pc01", "restricted", "procurement_team", "No qualified "
                              "reviewer capacity in the team: the supplier comparisons are "
                              "restricted until it exists", [str(e)])


def _handover(wf):
    tid = wf.ch14.get("transfer")
    if not tid:
        return
    wf.ch14["handover"] = portfolio.record_handover(wf, tid, HANDOVER_ITEMS, "procurement_team")
    for person in ("teodor", PROCUREMENT_ANALYST):
        _effort(wf, person, tid, "pc01", "coordination", HANDOVER_MINUTES,
                "handover of the supplier comparison reviews")


def _ordinary(add, week):
    """Gleaner's and Plumbline's week exactly as Chapter 13 runs it."""
    for day in range(1, 6):
        for k, (h, m) in enumerate(ch6.REQUEST_TIMES):
            add(at(week, day, h, m), lambda wf, a=(week, day, k): ch13._brief(wf, *a))
    ch12._plumbline_week(add, week)
    add(at(week, 5, 15, 0), lambda wf: ch12._effort(wf, "platform", "gleaner", "gleaner",
                                                     "administration", ch6.ADMIN["gleaner"],
                                                     "logs and test pack"))
    add(at(week, 5, 16, 0), lambda wf: ch12._effort(wf, "platform", "plumbline", "plumbline",
                                                     "administration", ch6.ADMIN["plumbline"],
                                                     "logs and test pack"))
    add(at(week, 1, 12, 15), lambda wf: ch12._effort(wf, "hana", "gleaner", "gleaner",
                                                      "coordination", 20, "allocating requests"))
    if week > 49:
        add(at(week, *ch12.NOTICE_AT), lambda wf, w=week: ch12._notice(wf, w))
    add(at(week, 1, *ch13.REVIEW_TIME), lambda wf, w=week: ch13._review(wf, w))
    add(at(week, *ch12.WATCH_GATHER), lambda wf, w=week: ch13._watch(wf, w))
    add(at(week, *ch12.BRIEF_REVIEW), lambda wf, w=week: ch13._brief_review(wf, w))
    add(at(week, *ch13.FLAG_AT), lambda wf, w=week: ch13._flag(wf, w))
    add(at(week, *ch13.FLAG_REVIEW_AT), lambda wf, w=week: ch13._flag_review(wf, w))


def _relay_week(add, week):
    for n, (day, h, m) in enumerate(MEETINGS):
        add(at(week, day, h + 1, m), lambda wf, w=week, n=n: _relay_minutes(wf, w, n))
    add(at(week, *NOTE_AT), lambda wf, w=week: _tuesday_note(wf, w))
    add(at(week, *DIGEST_AT), lambda wf, w=week: _digest(wf, w))
    add(at(week, *EDMUND_AT), lambda wf, w=week: _edmund_reads(wf, w))
    add(at(week, 5, 12, 0), lambda wf, w=week: _compare(wf, w))
    for n, (day, h, m) in enumerate(PROCUREMENT_REVIEW["times"]):
        add(at(week, day, h, m), lambda wf, w=week, n=n: _procurement_review(wf, w, n))


def _bounded(fn):
    """Anything an action schedules at or after the end of Week 52 belongs to January, whose
    numbering is Chapter 15's (deferred); it is not run here."""
    def run(wf):
        out = fn(wf)
        if isinstance(out, list):
            return [(t, _bounded(f)) for t, f in out if t < END]
        return out
    return run


def _agenda(c):
    agenda = []

    def add(t, fn):
        if START < t < END:
            agenda.append((t, _bounded(ch13._w(fn))))
    for week in WEEKS:
        _ordinary(add, week)
        _relay_week(add, week)
    for t, fn in ((JULIA_AT, _julia), (JOIN_AT, _join), (LIST_AT, _list),
                  (ENTRIES_AT, _entries), (INVENTORY_AT, _inventory), (RULE_AT, _rule),
                  (MAP_AT, _map), (VENDOR_AT, _vendor), (OPEN_AT, _open),
                  (PERMISSION_AT, _permission), (STOP_AT, _stop),
                  (EVIDENCE_AT, _preserve_evidence), (DEFICIENCY_AT, _deficiency),
                  (EDMUND_TELLS_AT, _edmund_tells), (FINDINGS_AT, _findings),
                  (OPTION_AT, _option), (CAPACITY_AT, _procurement_capacity),
                  (TRANSFER_AT, _transfer), (HANDOVER_AT, _handover),
                  (PLAN_REVIEW_AT, _plan_review), (GLEANER_REVIEW_AT, _gleaner_review),
                  (PLUMBLINE_REVIEW_AT, _plumbline_review), (TEAM_REVIEWS_AT, _team_reviews),
                  (SCRIBE_REVIEW_AT, _scribe_review),
                  (CHANGE_AT, _change), (NOTIFY_AT, _notify),
                  (RESTRICT_AT, _restrict), (ASSESS_AT, _assess), (RETEST_AT, _retest),
                  (EARLY_RESUME_AT, _early_resume), (MAUD_AT, _maud), (LIFT_AT, _lift),
                  (RESUME_AT, _resume), (SCRIBE_AT, _scribe), (HANDOFF_AT, _handoffs),
                  (ACTIVATE_AT, _activate), (RUN_AT, _run), (REMOVE_AT, _remove),
                  (RECORD_AT, _record), (TELL_AT, _tell), (RETIRE_AT, _retire)):
        add(t, fn)
    if c["retirement"] == "copy":
        add(COPY_AT, _copy)
    return agenda


def _check(c):
    c = dict(CANONICAL_CHOICES, **(c or {}))
    if set(c) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(c) - set(CANONICAL_CHOICES))}")
    for key, opts in (("retirement", RETIREMENT_OPTIONS), ("reminders", REMINDER_TREATMENTS)):
        if c[key] not in opts:
            raise ValueError(f"Unknown {key} choice: {c[key]!r}")
    return c


def run_chapter14(choices=None):
    """Week 49 (from Monday 11:20) to the end of Week 52, from the canonical end of Chapter 13,
    not rebuilt."""
    c = _check(choices)
    wf = ch13.run_chapter13()
    wf.storyline = "canonical" if c == CANONICAL_CHOICES else "alternative"
    wf.ch14 = {"choices": c, "start_events": len(wf.log), "rid": "", "incident": "",
               "restriction": "", "permission": {}, "parallel": None, "refusals": [],
               "inventory": "", "treatment": "", "evidence": "", "deficiency": "",
               "transfer": "", "handover": "", "procurement_restricted": "", "told": ""}
    ch6._run(wf, _agenda(c))
    wf.clock.set(END)
    return wf


def log_hash(wf):
    return ch12.log_hash(wf)



# ----- Figures for the author's review -----------------------------------------------------

def _cost(minutes):
    return (Decimal(minutes) * economics.LOADED_RATE_PER_HOUR / 60).quantize(Decimal("0.01"))


def retirement_figures(wf):
    """The same measures for every retirement option, read from the record at the end of
    Week 52. The parallel-run tests are computed for every option, recorded only where run."""
    rid = wf.ch14["rid"]
    listed = safeguard.duties(wf, rid)
    steps = portfolio.step_minutes(wf, rid)
    by_person = {}
    for found in steps.values():
        for p, n in found.items():
            by_person[p] = by_person.get(p, 0) + n
    total = sum(by_person.values())
    reps = sorted({safeguard.line(d, "To") for d in
                   (safeguard.disposition(wf, rid, x["duty"]) for x in listed)
                   if d and safeguard.line(d, "Disposition") == "replacement"})
    weekly = {}
    for rep in reps:
        for p in wf.people:
            n = [sum(e.minutes for e in wf.efforts if e.agent_id == rep and e.person_id == p
                     and not e.note.startswith(rid + " ")
                     and review.window(w)[0] <= e.at < review.window(w)[1]) for w in (51, 52)]
            if any(n):
                weekly[f"{rep}: {p}"] = n
    fee = (EXTENDED_FEE_PER_MONTH * EXTENDED_MONTHS
           if any(d.kind == "extended_support" for d in wf.decisions.values()) else Decimal("0"))
    items = safeguard.access_items(wf, rid) or []
    gone = {safeguard.line(d, "Item") for d in wf.decisions.values()
            if d.kind == safeguard.RT_ACCESS_REMOVED and d.subject == rid}
    told = {safeguard.line(d, "To") for d in wf.decisions.values()
            if d.kind == safeguard.RT_NOTICE and d.subject == rid}
    tests = portfolio.parallel_results(wf, rid, PARALLEL_WEEKS)
    relay = wf.agents[RELAY]
    return {
        "option": wf.ch14["choices"]["retirement"],
        "compliance": COMPLIANCE[wf.ch14["choices"]["retirement"]],
        "relay_status": relay.status, "recorded_as_retirement": relay.status == "retired",
        "holds": safeguard.retirement_holds(wf, RELAY),
        "duties": len(listed),
        "without_disposition": [x["duty"] for x in listed
                                if safeguard.disposition(wf, rid, x["duty"]) is None],
        "handoffs_drawing": safeguard.drawing_handoffs(wf, RELAY) if relay.status != "retired"
        else [], "handoffs_unmoved": [h for h in safeguard.drawing_handoffs(wf, RELAY) if not any(
            d.kind == safeguard.RT_REPOINT and safeguard.line(d, "Handoff") == h
            for d in wf.decisions.values())],
        "notices_missing": [p for p in safeguard.required_notices(wf, rid) if p not in told],
        "access_remaining": [a for a in items if a not in gone],
        "replacements": {r: safeguard.replacement_fit(wf, r) or ["fit"] for r in reps},
        "parallel_tests": {t["number"]: t["passed"] for t in tests},
        "parallel_recorded": wf.ch14["parallel"] is not None,
        "external_carried_over": not tests[4]["passed"],
        "steps": steps, "minutes_by_person": dict(sorted(by_person.items())),
        "minutes": total, "people_cost": _cost(total), "fee": fee,
        "total_cost": _cost(total) + fee,
        "replacement_minutes_a_week": weekly,
        "hana_measured": {w: review.measured(wf, "hana", w)["total"] for w in WEEKS},
        "hana_named_reviewer_of": sorted(a.agent_id for a in wf.agents.values()
                                         if a.reviewer == "hana" and a.status != "retired"),
        "mandate_missing": relay.status in registry.IN_USE and relay.mandate_version == 0,
        "mandate_versions_ever": relay.mandate_version,
        "refusals": list(wf.ch14["refusals"]),
        "after_the_record": {
            "switch_off": "From Week 53 Hana's Tuesday note and Edmund's digest have no "
                          "source; Relay stays suspended, not retired",
            "copy": "The copy cannot run without a mandate; Relay stays suspended; the "
                    "reminder duty and Hana as reviewer were copied with it",
            "staged": "Nothing: Scribe carries every kept duty under its own mandate",
            "extended_support": f"Labeled \"{NONCOMPLIANT}\". Relay keeps running with no "
                                f"mandate to {EXTENDED_TO}, then a second retirement, with the "
                                "risk of running an unsupported version after it",
        }[wf.ch14["choices"]["retirement"]],
    }


def authority_finding(wf):
    """C14-01 for the client reminders, with the exact record behind it."""
    p = wf.ch14["permission"][REMINDERS]
    listed = [e for e in wf.log if e.type == "agent_registered" and e.subject == RELAY][0]
    inc = wf.incidents.get(wf.ch14["incident"]) if wf.ch14["incident"] else None
    return {
        "evidence": p["evidence"], "allowed": p["allowed"], "lines": p["lines"],
        "listing_event": {"seq": listed.seq, "time": describe(listed.time),
                          "fields": {k: listed.data[k] for k in (
                              "purpose", "acts_externally", "mandate_version", "owner",
                              "reviewer", "built_by", "oversight", "initiation")}},
        "mandates_for_relay": sorted(v for (a, v) in wf.mandates if a == RELAY),
        "authorizations": portfolio.permission_evidence(wf, RELAY, at(49, 2, 10, 0))[0],
        "prohibitions": portfolio.permission_evidence(wf, RELAY, at(49, 2, 10, 0))[1],
        "treatment": portfolio.treatment(wf, wf.ch14["rid"], REMINDERS),
        "ruled": wf.ch14["choices"]["reminders"] == CANONICAL_CHOICES["reminders"],
        "evidence_preserved": wf.ch14["evidence"],
        "deficiency": ({"id": wf.ch14["deficiency"],
                        "text": wf.decisions[wf.ch14["deficiency"]].choice,
                        "kind": wf.decisions[wf.ch14["deficiency"]].kind}
                       if wf.ch14["deficiency"] else None),
        "incident": {"id": inc["incident_id"], "status": inc["status"],
                     "kind": inc["kind"] or "unclassified",
                     "containment": [x["action"] for x in inc["containment"]],
                     "notices": [x["recipient"] for x in inc["notices"]],
                     "missing": incidents.missing(wf, inc["incident_id"])} if inc else None,
        "stopped_at": [describe(d.decided_at) for d in wf.decisions.values()
                       if d.kind == safeguard.RT_ACCESS_REMOVED and
                       safeguard.line(d, "Item") == EXTERNAL_SEND],
    }


def restriction_figures(wf):
    """C14-04: the Week 50 change, team by team."""
    sid = wf.ch14["restriction"]
    out = {}
    for aid in CONFIGURATIONS:
        e = portfolio.entry(wf, aid)
        status = [(describe(x.time), x.data["status"]) for x in wf.log
                  if x.type == "agent_status_changed" and x.subject == aid
                  and x.time >= CHANGE_AT]
        out[aid] = {"team": e["team"], "client_data": e["client_data"],
                    "restricted": any(s == "restricted" for _, s in status),
                    "test_pack": portfolio.test_pack(wf, aid) is not None,
                    "status_changes": status, "status_now": wf.agents[aid].status,
                    "holds_now": safeguard.outstanding(wf, aid)}
    return {"restriction": sid, "notices": sum(1 for d in wf.decisions.values()
                                               if d.kind == portfolio.NOTICE),
            "agents": out, "refusals": [r for r in wf.ch14["refusals"]
                                        if r[1] in CONFIGURATIONS]}


def reviewer_figures(wf):
    """C14-03 and C14-06 for Teodor, the senior analyst who receives the Procurement review,
    and Hana for contrast, Weeks 49 to 52, each with the capacity basis."""
    out = {}
    for p in ("teodor", PROCUREMENT_ANALYST, "hana"):
        if p not in wf.people:
            continue
        person = wf.people[p]
        cap, basis = portfolio.capacity_of(wf, p)
        rec = [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
               if d.kind == portfolio.REVIEWER_CAPACITY and d.subject == p]
        out[p] = {"nominal_minutes": person.nominal_hours * 60,
                  "available_minutes": person.available_hours * 60,
                  "carried": ch6.CHAPTER3_CARRIED[p] if p in ch6.CHAPTER3_CARRIED else
                  int(safeguard.line(rec[-1], "Carried by the team plan")) if rec else None,
                  "carried_by": "Chapter 3's plan" if p in ch6.CHAPTER3_CARRIED else
                  "the team's plan",
                  "capacity": cap, "capacity_basis": basis,
                  "weeks": {w: portfolio.reviewer_load(wf, p, w) for w in WEEKS}}
    return out


def transfer_figures(wf):
    """C14-06: the decision, its evidence and the handover, as recorded."""
    tid = wf.ch14["transfer"]
    if not tid:
        return {"transfer": None, "restricted": wf.ch14["procurement_restricted"]}
    t, h = wf.decisions[tid], wf.decisions[wf.ch14["handover"]] if wf.ch14["handover"] else None
    return {"transfer": tid, "decided": describe(t.decided_at), "decided_by": t.decided_by,
            "choice": t.choice, "evidence": list(t.evidence),
            "handover": h.decision_id if h else None,
            "handed_over_at": describe(h.decided_at) if h else None,
            "handed_over": safeguard.lines(h, "Handed over") if h else [],
            "pc01_reviewer": wf.agents["pc01"].reviewer, "restricted": ""}


def obligation_status(wf, through=52):
    """C14-07: every dated obligation first due on or before the given week, with how it
    stands at the end of the record: completed (and when, and the next date), deferred by a
    recorded decision (to when), or open. Only obligations due in Weeks 49 to the given week,
    or still open, are listed."""
    rows = review.obligations(wf, portfolio.week_of(END), include_closed=True)
    out = []
    for r in rows:
        if r["original_due_week"] > through or (not r["open"] and (
                r["original_due_week"] < WEEKS[0] or r["closed_at"] < START)):
            continue
        x = {"id": r["id"], "kind": r["kind"], "owner": r["owner"],
             "due_week": r["original_due_week"], "open": r["open"],
             "deferred": bool(r.get("deferred")), "now_due_week": r["due_week"]}
        if not r["open"]:
            d = [d for d in wf.decisions.values() if d.decided_at == r["closed_at"]
                 and d.decided_by == r["closed_by"] and d.choice == r["closed_with"]]
            nxt = review._NEXT.search(d[0].conditions) if d else None
            x.update(status="completed", closed=describe(r["closed_at"]),
                     closed_by=r["closed_by"], decision=d[0].decision_id if d else "",
                     outcome=r["closed_with"], next_week=int(nxt.group(1)) if nxt else None)
        else:
            last = r["deferrals"][-1] if r["deferrals"] else None
            x.update(status="deferred" if x["deferred"] else "open",
                     deferred_by=last["by"] if last else "",
                     reason=wf.decisions[last["by"]].choice if last else "")
        out.append(x)
    return out


def parallel_figures(wf):
    """C14-08: the parallel run's populations. Scribe's runs, the outputs that need review,
    the internal steps and the outputs assessed, by duty and by week."""
    rid = wf.ch14["rid"]
    runs = [r for r in wf.runs if r["agent_id"] == SCRIBE
            and PARALLEL_WEEKS[0] <= portfolio.week_of(r["time"]) <= PARALLEL_WEEKS[-1]]
    need = portfolio.outputs_requiring_review(wf, rid, PARALLEL_WEEKS)
    checks = [d for d in wf.decisions.values() if d.kind == portfolio.CHECK and d.subject == rid]
    return {"scribe_runs": len(runs), "requiring_review": need["total"],
            "by_duty": need["by_duty"], "by_week": need["by_week"],
            "internal_steps": need["internal_steps"],
            "assessed": sum(int(safeguard.line(d, "Outputs compared")) for d in checks),
            "met": sum(int(safeguard.line(d, "Met the agreed standard")) for d in checks)}


def as_of(wf, t):
    """The record as it stood at a moment, replayed from its events: what was known then."""
    copy = Workforce.replay([e for e in wf.log if e.time <= t])
    copy.clock.set(max(t, copy.clock.now))
    return copy


def week1_listing():
    """Relay's only event in Chapter 1's record (Part I): its Week 1 listing."""
    found = [e for e in run_part1().log if e.subject == RELAY]
    return [{"seq": e.seq, "time": describe(e.time), "type": e.type,
             "fields": {k: e.data[k] for k in ("purpose", "acts_externally", "mandate_version",
                                               "owner", "reviewer", "built_by", "status")}}
            for e in found]


def retirement_options(reminders=None):
    """Every retirement option, run from the same record, measured the same way."""
    r = {} if reminders is None else {"reminders": reminders}
    return {o: retirement_figures(run_chapter14(dict(r, retirement=o)))
            for o in RETIREMENT_OPTIONS}


def combinations():
    return [(o, t) for o in RETIREMENT_OPTIONS for t in REMINDER_TREATMENTS]
