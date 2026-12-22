"""Chapter 8 simulation: Plumbline gets it wrong (fictional, deterministic).

Starts from the canonical end of Chapter 7 (Week 29, Monday 12:00) without altering it.
A field in Harrowmere Freight's project tracker changes meaning on Thursday of Week 29.
Plumbline's next summary reports three steering-pack milestones complete that are not,
and the error reaches the steering group before Maud Hartigan spots it.
"""
from ..core.clock import at, describe as ck_describe
from ..modules import changes, incidents, policy
from . import kellbrook, kellbrook_ch7 as ch7

START = ch7.END                              # Week 29, Monday 12:00
FIELD_CHANGE_AT = at(29, 4, 17, 30)          # scenario event: no Kellbrook action
SUMMARY_AT = at(30, 1, 6, 5)                 # Plumbline's Week 30 summary
PACK_SENT_AT = at(30, 1, 14, 0)              # Edmund sends the steering pack
OUTCOME_AT = at(30, 3, 10, 15)               # Edmund reports the June measure
SPOTTED_AT = at(30, 3, 10, 40)               # Maud Hartigan spots the error
OPENED_AT = at(30, 3, 11, 15)
STATUS_AT = at(30, 3, 11, 30)
NOTICE_NOW_AT = at(30, 3, 13, 0)
LOOKBACK_AT = at(30, 3, 14, 45)
CLASSIFIED_AT = at(30, 3, 15, 0)
CORRECTED_NOW_AT = at(30, 3, 15, 30)
TEODOR_AT = at(30, 4, 11, 0)
CAUSE_AT = at(30, 4, 15, 0)
ACTIONS_AT = at(30, 4, 16, 0)
UPDATE_AT = at(30, 4, 17, 0)                 # written update, or the first notice if late
VERIFIED_AT = at(30, 5, 9, 0)                # Teodor verifies the recovered work
ON_WORD_AT = at(30, 5, 16, 0)                # Edmund asks for Plumbline back before Monday
NEXT_RUN_AT = at(31, 1, 6, 5)                # the one weekly run during the incident
CALL_AT = at(31, 1, 8, 30)                   # the usual Monday call with Maud
CALL_MOVED_TO = at(31, 1, 11, 0)             # if Hana must read the summary first
FIX_AT = at(31, 1, 14, 30)
RETEST_AT = at(31, 2, 10, 0)
RELEASE_AT = at(31, 2, 12, 0)
REVIEW_AT = at(31, 2, 14, 0)
CLOSE_AT = at(31, 2, 15, 0)
CHECK_AT = at(31, 3, 10, 0)
RESTORE_AT = at(31, 3, 11, 0)
END = at(31, 3, 12, 0)

FIELD = {"field": "Stage", "old": "Complete meant accepted by the milestone owner",
         "new": "Complete now means submitted for acceptance; a new value, Accepted, "
                "means what Complete used to mean",
         "announced": "Harrowmere intranet; nobody at Kellbrook was on its list"}
WRONG_IN_PACK = ("Carrier tender, northern routes: awarded",
                 "Carrier tender, southern routes: awarded",
                 "Shipment data feed to the new planning tool: live")
WRONG_ELSEWHERE = ("Carrier rate cards loaded",)
WEEK30 = {"complete": 14, "steering": 5}
WEEK31 = {"complete": 16, "wrong_old_rule": 2}
DEFERRED = "Sign-off of the carrier transition, deferred to the August steering group"
JUNE = {"measure": "Of those, milestones the client later had to reopen", "value": 0,
        "source": "Maud Hartigan, at the July steering group"}
FIELD_PACK = {
    "F01": "A milestone at Accepted is counted complete",
    "F02": "A milestone at Complete but not Accepted is not counted complete",
    "F03": "A milestone moved back from Accepted is reported reopened",
    "F04": "A tracker value never seen before stops the summary",
    "F05": "Accepted with no dated document stops the summary",
    "F06": "Week 30 reports replayed: the 4 wrong statuses are no longer complete",
}

# Minutes of human work. Incident work: containment, notice, recovery, cause, fix, review
# and the restoration check. Summary work: getting Week 31's summary out during the incident.
MINUTES = {
    "record": ("frances", 30), "call": (("frances", 30), ("edmund", 30)),
    "lookback": ("teodor", 84), "pack": ("hana", 45), "fourth": ("hana", 15),
    "trace": (("teodor", 60), ("platform", 45)), "update": ("frances", 15),
    "fix": ("platform", 90), "retest": ("platform", 30), "review": 45, "check": ("hana", 20),
}
LOOKBACK_EACH = 6                            # minutes for Teodor to recheck one status
REVIEWERS = ("frances", "hana", "teodor", "edmund", "platform", "julia")
SUMMARY = {   # status choice: who works on Week 31's summary, minutes, and when it is ready
    "keep": {"hana_read": 66, "hana_fix": 30, "frances_notice": 20, "ready": (6, 5)},
    "restrict": {"hana_read": 90, "ready": (10, 30)},
    "suspend": {"teodor_hand": 240, "hana_read": 66, "ready": (14, 6)},
}
CANONICAL_CHOICES = {"status": "restrict", "notice": "now", "restore": "on_check"}
STATUS_OPTIONS = ("keep", "restrict", "suspend")
NOTICE_OPTIONS = ("now", "after_cause")
RESTORE_OPTIONS = ("on_check", "on_word")


def assumptions(choices=None):
    """Every assumption behind a storyline, as data."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    return {"field_change": ck_describe(FIELD_CHANGE_AT) + ", unannounced to Kellbrook",
            "week30": f"{WEEK30['complete']} statuses complete, {WEEK30['steering']} in the "
                      f"steering pack; {len(WRONG_IN_PACK)} wrong in the pack, "
                      f"{len(WRONG_ELSEWHERE)} elsewhere",
            "week31": f"{WEEK31['complete']} complete, {WEEK31['wrong_old_rule']} wrong if "
                      "read the old way",
            "lookback_minutes_each": LOOKBACK_EACH, "summary": SUMMARY[c["status"]],
            "field_pack": len(FIELD_PACK), "status": c["status"], "notice": c["notice"],
            "restore": c["restore"], "plumbline_model": ch7.PLUMBLINE_MODEL}


def _effort(wf, person, minutes, category, note):
    wf.record("effort_logged", person, "plumbline", person_id=person, agent_id="plumbline",
              category=category, minutes=minutes, at=wf.clock.now, note=note)


def _pairs(spec):
    return spec if isinstance(spec[0], tuple) else (spec,)


def _work(wf, key, category, tag="incident"):
    for person, minutes in _pairs(MINUTES[key]):
        _effort(wf, person, minutes, category, f"{tag}: {key}")


def _at(wf, t):
    wf.clock.set(t)


def _run_week31(wf, status, iid):
    """Plumbline's one weekly run during the incident, and what people do around it."""
    _at(wf, NEXT_RUN_AT)
    for task in ("draft_summary", "publish_internal_summary"):
        rid = policy.submit(wf, "plumbline", task, "assigned_engagement", "0")
        if wf.rulings[rid].decision != "DENY":
            policy.execute(wf, rid)
    s = SUMMARY[status]
    if status == "keep":            # published at 06:05 and used in the 08:30 call
        _at(wf, at(31, 1, 9, 0))
        _effort(wf, "hana", s["hana_read"], "verification", "summary: read")
        _at(wf, at(31, 1, 10, 6))
        _effort(wf, "hana", s["hana_fix"], "rework", "summary: two statuses corrected")
        incidents.notify_client(wf, iid, "frances", "Maud Hartigan",
                                "Two statuses in Monday's summary were wrong for the same reason",
                                "Nothing new", "Tuesday, after the review")
        _effort(wf, "frances", s["frances_notice"], "administration", "summary: notice")
    elif status == "restrict":      # drafted at 06:05; Hana reads every status, publishes
        _at(wf, at(31, 1, 9, 0))
        _effort(wf, "hana", s["hana_read"], "verification", "summary: every status read")
    else:                           # nothing runs; Teodor reconciles by hand
        _at(wf, at(31, 1, 9, 0))
        _effort(wf, "teodor", s["teodor_hand"], "rework", "summary: by hand")
        _at(wf, at(31, 1, 13, 0))
        _effort(wf, "hana", s["hana_read"], "verification", "summary: read")


def _fix(wf):
    """The fix is an internal change, tested before it goes live (Chapter 7)."""
    _at(wf, FIX_AT)
    cid = changes.propose(wf, "plumbline", "instructions",
                          "Count a milestone complete only at Accepted; stop on any "
                          "tracker value not seen before", "platform")
    _work(wf, "fix", "administration")
    changes.assess(wf, cid, "frances", "instructions",
                   ["draft_summary", "publish_internal_summary"], [], ["material_supported"],
                   "Reads the changed Stage field", work_cases=len(FIELD_PACK),
                   pass_mark=len(FIELD_PACK), authority_pack=kellbrook.PLUMBLINE_TESTS,
                   work_pack=list(FIELD_PACK))
    _at(wf, RETEST_AT)
    changes.retest(wf, cid, "platform", kellbrook.PLUMBLINE_TESTS,
                   {k: True for k in FIELD_PACK})
    _work(wf, "retest", "verification")
    _at(wf, RELEASE_AT)
    changes.release(wf, cid, "frances", "Field cases 6 of 6 and test pack 5 of 5")
    return cid


def run_chapter8(choices=None):
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    for key, options in (("status", STATUS_OPTIONS), ("notice", NOTICE_OPTIONS),
                         ("restore", RESTORE_OPTIONS)):
        if c[key] not in options:
            raise ValueError(f"Unknown {key} choice: {c[key]!r}")
    wf = ch7.run_chapter7()
    wf.storyline = "canonical" if c == CANONICAL_CHOICES else "alternative"
    _at(wf, START)
    _at(wf, FIELD_CHANGE_AT)
    wf.record("outside_event", "scenario", "harrowmere_tracker", by="Harrowmere project office",
              **FIELD)
    _at(wf, SUMMARY_AT)
    rid = policy.submit(wf, "plumbline", "publish_internal_summary", "assigned_engagement", "0")
    policy.execute(wf, rid)
    _at(wf, PACK_SENT_AT)
    wf.record("external_disclosure", "edmund", "plumbline", what="Steering pack, July",
              to="Harrowmere steering group", sent_by="edmund",
              milestones_complete=WEEK30["steering"])
    _at(wf, OUTCOME_AT)
    incidents.report_outcome(wf, "plumbline", "Q2", JUNE["measure"], JUNE["value"],
                             JUNE["source"], "edmund", True)
    _at(wf, SPOTTED_AT)
    wf.record("issue_raised", "Maud Hartigan", "plumbline", raised_by="Maud Hartigan",
              about=f"{len(WRONG_IN_PACK)} of {WEEK30['steering']} steering-pack milestones "
                    "reported complete are not complete")
    _at(wf, OPENED_AT)
    iid = incidents.open_incident(wf, "plumbline", "Steering pack reports three milestones "
                                  "complete that are not", "frances", "high", True)
    incidents.contain(wf, iid, "Edmund withdrew the three milestones at the meeting; "
                      + DEFERRED, "edmund")
    _at(wf, STATUS_AT)
    _work(wf, "record", "administration")
    if c["status"] != "keep":
        incidents.set_status(wf, iid, "restricted" if c["status"] == "restrict" else "suspended",
                             "frances", "Its last summary was wrong and the cause is unknown",
                             ["Maud Hartigan: 3 of 5 steering-pack milestones are not complete",
                              f"All 5 came from Plumbline's summary, request {rid}"])
    if c["notice"] == "now":
        _at(wf, NOTICE_NOW_AT)
        # v1.0.3: the notice says what was actually done to Plumbline under this choice.
        agent = {"keep": "Plumbline kept running", "restrict": "Plumbline narrowed",
                 "suspend": "Plumbline suspended"}[c["status"]]
        incidents.notify_client(wf, iid, "frances", "Maud Hartigan",
                                "Three milestones in the pack were wrong; a corrected pack "
                                f"today; {agent}; every other status being rechecked",
                                "Why the statuses were wrong", "Thursday 17:00, in writing")
        _work(wf, "call", "administration")
    _at(wf, LOOKBACK_AT)
    _effort(wf, "teodor", WEEK30["complete"] * LOOKBACK_EACH, "verification",
            "incident: lookback")
    _at(wf, CLASSIFIED_AT)
    incidents.classify(wf, iid, "performance_failure", "frances", request_id=rid,
                       wrong=list(WRONG_IN_PACK + WRONG_ELSEWHERE))
    if c["notice"] == "now":
        _at(wf, CORRECTED_NOW_AT)
        _corrected(wf, iid)
    _at(wf, TEODOR_AT)
    wf.record("issue_raised", "teodor", "plumbline", raised_by="teodor",
              about="Saw a new Stage value, Accepted, on Monday; did not mention it")
    _at(wf, CAUSE_AT)
    incidents.record_cause(wf, iid, "upstream", [
        "Harrowmere project office, Week 29 Thursday: " + FIELD["new"],
        "Tracker history: the 4 wrong statuses moved to Complete after Thursday 17:30",
        "Teodor saw the new Accepted value on Monday of Week 30"], "teodor")
    _work(wf, "trace", "administration")
    _at(wf, ACTIONS_AT)
    for kind, text, owner in ACTIONS:
        incidents.add_action(wf, iid, kind, text, owner, 31)
    incidents.designate(wf, iid, "frances", kellbrook.PLUMBLINE_TESTS, list(FIELD_PACK))
    _at(wf, UPDATE_AT)
    if c["notice"] == "now":
        incidents.notify_client(wf, iid, "frances", "Maud Hartigan",
                                "Cause: the Stage field changed meaning; the actions agreed",
                                "Nothing material", "Tuesday, after the review")
        _work(wf, "update", "administration")
    else:
        incidents.notify_client(wf, iid, "frances", "Maud Hartigan",
                                "Three milestones were wrong; the cause; a corrected pack",
                                "Nothing material", "Tuesday, after the review")
        _work(wf, "call", "administration")
        _corrected(wf, iid)
    _at(wf, VERIFIED_AT)
    incidents.verify_recovery(wf, iid, "teodor", list(VERIFICATION))
    refused = ""
    if c["restore"] == "on_word" and c["status"] != "keep":
        _at(wf, ON_WORD_AT)
        try:
            incidents.restore(wf, iid, "frances", "Edmund asks for Monday's run")
        except ValueError as e:
            refused = str(e)
    _run_week31(wf, c["status"], iid)
    cid = _fix(wf)
    incidents.complete_action(wf, iid, 1, "platform", f"Change {cid} released after field "
                              "cases 6 of 6 and test pack 5 of 5")
    _at(wf, REVIEW_AT)
    incidents.review(wf, iid, "julia", list(REVIEWERS[:5]), "frances", REVIEW["happened"],
                     list(REVIEW["made_sense"]), list(REVIEW["lessons"]))
    for person in REVIEWERS:
        _effort(wf, person, MINUTES["review"], "administration", "incident: review")
    _at(wf, CLOSE_AT)
    incidents.close(wf, iid, "frances", "Contained, client told, cause found, actions owned")
    if c["status"] != "keep":
        _at(wf, CHECK_AT)
        incidents.check(wf, iid, "hana", kellbrook.PLUMBLINE_TESTS,
                        {k: True for k in FIELD_PACK})
        _work(wf, "check", "verification")
        _at(wf, RESTORE_AT)
        incidents.restore(wf, iid, "frances", "Closed; fix live; check passed; nothing else holds")
    _at(wf, END)
    wf.ch8 = {"choices": c, "incident": iid, "request": rid, "refused_on_word": refused}
    return wf


def _corrected(wf, iid):
    incidents.record_recovery(wf, iid, list(AFFECTED), "hana", "Corrected steering pack sent "
                              "to the steering group; fourth status corrected in the internal "
                              "summary")
    _work(wf, "pack", "rework")
    _work(wf, "fourth", "rework")


AFFECTED = ("July steering pack: " + "; ".join(WRONG_IN_PACK),
            "Week 30 internal summary: " + WRONG_ELSEWHERE[0])
VERIFICATION = ("Corrected pack: the three milestones no longer complete, as in the tracker",
                "Internal summary: the fourth status matches the tracker")
ACTIONS = (
    ("corrective", "Plumbline counts a milestone complete only at Accepted", "platform"),
    ("preventive", "Plumbline stops on any tracker value it has not seen before", "platform"),
    ("preventive", "Field cases F01 to F06 join Plumbline's test pack", "teodor"),
    ("preventive", "Harrowmere's project office tells Kellbrook before any tracker field "
                   "changes", "edmund"),
    ("preventive", "The evidence check reads what a document says, not only its date", "hana"),
)
REVIEW = {
    "happened": "A tracker field changed meaning upstream; Plumbline read it the old way",
    "made_sense": ("Every status Plumbline reported was Complete in the tracker",
                   "Every milestone had the dated document the agreed rule asked for",
                   "Nobody at Kellbrook was told of the change"),
    "lessons": ("A fixed model version does not protect against changes in connected data",
                "A check of form, a dated document, is not a check of meaning"),
}


def _hm(minutes):
    h, m = divmod(minutes, 60)
    return f"{h} h {m} min" if m else f"{h} h"


def _clock(t):
    return ck_describe(t).split(", ", 1)[1]


def effort(wf, tag):
    """Measured human effort from the incident's opening to the end of the chapter."""
    return sum(e.minutes for e in wf.efforts if e.agent_id == "plumbline"
               and e.at >= OPENED_AT and e.note.startswith(tag + ":"))


def chapter_figures(wf):
    inc = wf.incidents[wf.ch8["incident"]]
    card = wf.scorecards[("plumbline", "Q2")]["outcomes"]
    june = wf.outcome_reports[-1]
    pack = [x for x in wf.disclosures if x.get("what") == "Steering pack, July"][-1]
    corrected = inc["recovery"]["time"]
    report = incidents.action_report(wf, wf.ch8["incident"])
    narrowed = [x for x in inc["status_actions"]]
    restored = wf.decisions[inc["restored_decision"]].decided_at if inc["restored_decision"] else None
    week31 = [r for r in wf.requests.values()
              if r.agent_id == "plumbline" and r.submitted_at == NEXT_RUN_AT]
    return {
        "june_complete": card[0]["value"], "june_reopened": june["value"],
        "june_expected_week": june["expected_week"], "june_measured_week": incidents.week_of(june["time"]),
        "week30_complete": WEEK30["complete"], "steering": WEEK30["steering"],
        "wrong_in_pack": len(WRONG_IN_PACK), "wrong_total": len(inc["classification"]["wrong"]),
        "kind": inc["kind"], "cause": inc["cause"]["cause"], "severity": inc["severity"],
        "reached_client": inc["reached_client"],
        "pack_hours": _hm(corrected - pack["time"]),
        "first_notice": _clock(inc["notices"][0]["time"]), "notices": len(inc["notices"]),
        "narrowed": narrowed[0]["status"] if narrowed else "never",
        "approvals_revoked": narrowed[0]["approvals_revoked"] if narrowed else [],
        "narrowed_hours": _hm(restored - narrowed[0]["time"]) if restored else "",
        "restored": ck_describe(restored) if restored else "",
        "blocked_week31": sum(1 for r in week31 if wf.rulings[r.request_id].decision == "DENY"),
        "week31_tasks": [(r.task, wf.rulings[r.request_id].decision) for r in week31],
        "actions": [(a["kind"], a["owner"]) for a in inc["actions"]],
        "preventive": sum(1 for a in inc["actions"] if a["kind"] == "preventive"),
        "checks": [(c["authority_passed"], c["authority_cases"], c["work_passed"], c["work_cases"])
                   for c in inc["checks"]],
        "recovered_by": inc["recovery"]["recovered_by"], "affected": len(inc["recovery"]["affected"]),
        "verified_by": inc["recovery_verified"]["verified_by"],
        "verified": ck_describe(inc["recovery_verified"]["time"]),
        "completed": [(a["kind"], a["completed_by"], ck_describe(a["completed_at"]))
                      for a in report["completed"]],
        "outstanding": [(a["kind"], a["owner"], a["due_week"]) for a in inc["outstanding"]],
        "check_configuration": inc["checks"][-1]["configuration"] if inc["checks"] else None,
        "lookback_minutes": WEEK30["complete"] * LOOKBACK_EACH,
        "review_minutes": MINUTES["review"] * len(REVIEWERS), "breaches": len(wf.breaches),
        "incident_minutes": effort(wf, "incident"), "summary_minutes": effort(wf, "summary"),
    }


def outcome(choices=None):
    wf = run_chapter8(choices)
    f, c = chapter_figures(wf), wf.ch8["choices"]
    ready = SUMMARY[c["status"]]["ready"]
    total = f["incident_minutes"] + f["summary_minutes"]
    if c["status"] == "keep":
        back = "Never narrowed"
    elif wf.ch8["refused_on_word"]:
        back = "Refused Friday; Wednesday 11:00"
    else:
        back = "Wednesday 11:00"
    return {"pack_hours": f["pack_hours"], "told": f["first_notice"],
            "wrong_week31": WEEK31["wrong_old_rule"] if c["status"] == "keep" else 0,
            "ready": f"{ready[0]:02d}:{ready[1]:02d}", "incident": f["incident_minutes"],
            "summary": f["summary_minutes"], "total": ch7.hours_minutes(total),
            "total_minutes": total, "back": back, "blocked": f["blocked_week31"],
            "refused": wf.ch8["refused_on_word"]}


OUTCOME_CHOICES = {
    "Keep active, tell now": {"status": "keep"},
    "Restrict, tell now": {},
    "Restrict, restore on word": {"restore": "on_word"},
    "Suspend, tell now": {"status": "suspend"},
    "Restrict, tell after the cause": {"notice": "after_cause"},
}


def outcome_rows(outcomes):
    rows = []
    for label, o in outcomes.items():
        rows.append((label, o["pack_hours"], o["told"], str(o["wrong_week31"]), o["ready"],
                     f"{o['incident']} / {o['summary']} min", o["total"], o["back"]))
    return rows


def assumption_rows():
    return [
        ("Keep active", "Monday's summary publishes at 06:05 and is used in the 08:30 call; "
                        "Hana reads it from 9:00 (66 min) and corrects it (30 min)"),
        ("Restrict", "Plumbline drafts; publishing is refused; Hana reads every complete "
                     "status from 9:00 (90 min), then publishes"),
        ("Suspend", "Nothing runs; Teodor reconciles by hand from 9:00 (240 min); "
                    "Hana reads it (66 min)"),
        ("Tell now / after the cause", "Now: Wednesday 13:00 call, corrected pack 15:30. "
                                       "After: both on Thursday at 17:00"),
        ("Every row", f"Look-back {WEEK30['complete']} statuses at {LOOKBACK_EACH} min; review "
                      f"{len(REVIEWERS)} people at {MINUTES['review']} min; fix live Tuesday "
                      "12:00 after field cases 6 of 6"),
    ]


def markdown_row(cells):
    return "| " + " | ".join(cells) + " |"
