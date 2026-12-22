"""The Kellbrook story for Chapter 7, as a deterministic simulation.

Two changes to Gleaner in July. Hana proposes Gleaner's first objectives sheet, a change the
team controls. On Thursday of Week 27 the provider updates the model behind Gleaner, a change
nobody at Kellbrook makes: it is a scenario event that alters how Gleaner chooses its sources.
The story starts from the canonical end of Chapter 6, produced by kellbrook_ch6.run_chapter6(),
which is not changed. All people, agents, clients and figures are fictional.
"""
from ..core.clock import at, describe as ck_describe
from ..modules import changes, exceptions, mandate, objectives, policy
from . import kellbrook, kellbrook_ch6 as ch6

CANONICAL_CHOICES = {"mitigation": "restrict", "restore": "on_retest"}
MITIGATION_OPTIONS = {
    "accept": "Accept the change for now: Gleaner carries on as it is while the cause is fixed",
    "restrict": "Restrict Gleaner: research and drafts only, no final recommendations, and "
                "Teodor checks the sources of all six briefs each day",
    "pause": "Pause Gleaner: the analysts write the briefs by hand until it passes a re-test",
}
RESTORE_OPTIONS = {
    "on_retest": "Restore on Friday, after a passing re-test and a day of checked briefs",
    "on_word": "Restore on Wednesday, when the platform team says the fix is ready",
    "wait": "Keep Gleaner restricted or paused until the Week 30 review",
}

WEEKS = (27, 28)
UPDATE_AT = at(27, 4, 2, 0)        # the provider's update, early on Thursday of Week 27
DETECTED_AT = at(28, 1, 16, 45)    # Teodor raises it, after his third check on Monday
MITIGATED_AT = at(28, 2, 11, 0)    # Tuesday of Week 28
END = at(29, 1, 12, 0)
KEY_FIGURES = 4                    # key figures in each brief whose source is checked
TEODOR_MINUTES, HANA_MINUTES = ch6.TEODOR_MINUTES, ch6.HANA_MINUTES   # 21 and 18
RESOURCE_MINUTES = 10              # re-sourcing a brief: find and cite the primary documents
LOOKBACK_MINUTES = 15              # rechecking the sources of a brief already accepted
LATE_FIX_MINUTES = 45              # correcting the brief with an outdated figure
OUTDATED = "W27-5-4"               # Friday's fifth brief quoted a summary's old figure
PACK_MINUTES = 60                  # Teodor builds the source pack from 20 briefs he checked
RETEST_MINUTES = 30                # the platform team, for each re-test
NOTICE_MINUTES = 30                # the platform team finds the provider's release notice
PAID = "65.00"                     # paid research over the limit, approved Monday of Week 28
WORK_CASES, PASS_MARK = 20, 19     # the source pack, and Gleaner's own result before the update
SOURCE_PACK = tuple(f"S{i + 1:02d}" for i in range(WORK_CASES))   # Teodor's 20 checked briefs
PLUMBLINE_MODEL = "fixed model version, approved; not changed by the provider's update"
# The 20 work cases: did Gleaner cite the primary document for every key figure?
WORK = {"before": tuple(i != 7 for i in range(WORK_CASES)),
        "after": tuple(i in (0, 3, 5, 8, 10, 12, 15, 17, 19) for i in range(WORK_CASES)),
        "fixed": tuple(i != 7 for i in range(WORK_CASES))}
SHEET_PURPOSE = "Research briefs the analysts can rely on, checked inside working hours"
INSTRUCTION = ("Cite the primary document for every key figure; name a summary only when no "
               "primary document exists, and say so")


def assumptions(choices=None):
    """What each alternative assumes, as data."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    return {
        "provider_update": "Thursday of Week 27, 2:00, unannounced to Kellbrook",
        "secondary_figures_after_update": "(brief number + weekday) mod 3, of 4 key figures",
        "source_pack": f"{WORK_CASES} briefs; pass mark {PASS_MARK}; before {sum(WORK['before'])}, "
                       f"after {sum(WORK['after'])}, with the instruction {sum(WORK['fixed'])}",
        "mitigation": c["mitigation"], "restore": c["restore"],
        "checking_while_limited": {"accept": "Teodor 3 a day, Hana 3 the next morning",
                                   "restrict": "Teodor all 6 for sources, Hana 3 the next morning",
                                   "pause": "Analysts write all 6 by hand; Hana checks each in 10 "
                                            "minutes, the next morning from 8:30"}[c["mitigation"]],
        "plumbline_model": PLUMBLINE_MODEL,
        "writing_minutes_per_brief": ch6.WRITE_MINUTES["retire"] if c["mitigation"] == "pause" else 0,
    }


def profile(wf, t):
    """How Gleaner chooses sources at time t: before the update, after it, or after the fix."""
    updated = any(x["kind"] == "model_update" and x["subject"] == "gleaner" and x["time"] <= t
                  for x in wf.outside)
    fixed = any(c["agent_id"] == "gleaner" and c["kind"] == "instructions"
                and c["status"] == "released" and c["released_at"] <= t for c in wf.changes.values())
    return ("fixed" if fixed else "after") if updated else "before"


def secondary(kind, key):
    """Key figures in a brief that cite a secondary summary instead of the primary document."""
    week, day, k = (int(x) for x in key[1:].split("-"))
    if kind == "after":
        return (k + day) % 3
    return 1 if (kind, key) == ("before", "W27-2-1") else 0


def _effort(wf, person, subject, category, minutes, note):
    ch6._effort(wf, person, subject, "gleaner", category, minutes, note)


def _source_check(wf, person, key, purpose):
    n = secondary(profile(wf, ch6.request_time(key)), key)
    wf.record("sources_checked", person, "gleaner", brief=key, checked_by=person,
              key_figures=KEY_FIGURES, secondary=n, purpose=purpose)
    if n:
        _effort(wf, person, key, "rework", RESOURCE_MINUTES, f"re-sourced {n} key figures")
    return n


def _teodor(wf, key, returned):
    ch6._check(wf, "teodor", key, TEODOR_MINUTES, returned)
    _source_check(wf, "teodor", key, "review")


def _brief(wf, week, day, k):
    """One brief: who writes it, who checks it and when, decided by Gleaner's status now."""
    key, nwd, status = ch6.brief_key(week, day, k), ch6._next_day(week, day), wf.agents["gleaner"].status
    if status == "suspended":
        ch6._write(wf, key, "retire")
        return [(at(*nwd, 8, 30) + ch6.HUMAN_CHECK_MINUTES * k, lambda wf: ch6._effort(
            wf, "hana", key, "", "verification", ch6.HUMAN_CHECK_MINUTES, "accepted"))]
    ch6._draft(wf, None)
    returned = day == 3 and k == ch6.RETURNED
    if k < 3:
        later = [(at(week, day, 15, 30) + TEODOR_MINUTES * k, lambda wf: _teodor(wf, key, returned))]
    else:
        later = [(at(*nwd, 9, 0) + HANA_MINUTES * (k - 3),
                  lambda wf: ch6._check(wf, "hana", key, HANA_MINUTES, False))]
        if status == "restricted":
            later.append((at(*nwd, 9, 0) + TEODOR_MINUTES * (k - 3),
                          lambda wf: _teodor(wf, key, False)))
    if returned:
        later.append((at(*nwd, 10, 0), lambda wf: _effort(
            wf, "teodor", key, "rework", ch6.REWORK, "corrected and re-reviewed")))
    return later



def _sheet(wf):
    """The objectives sheet Hana drafted, set by Frances when the change is released."""
    m = objectives.measure
    objectives.set_objectives(wf, "gleaner", SHEET_PURPOSE, (
        m("G1", "Briefs accepted on first review", "target", "at_least", "95", reader="hana",
          percent=True),
        m("G2", "Briefs with an error found after acceptance", "balancing", "at_most", "0",
          balances="G1", reader="teodor"),
        m("G3", "Checking outside working hours, minutes a week", "limit", "at_most", "0",
          balances="G1", reader="frances")),
        "frances", "The condition of the Week 26 review: a sheet by Week 28", review_week=39)


def _restriction_mandate(wf):
    """Mandate version 2: version 1 unchanged, plus what Gleaner may do while restricted."""
    mandate.issue_mandate(
        wf, "gleaner", "frances", "Support client research and operational analysis",
        permitted_tasks={"research", "analyze", "draft_brief", "final_recommendation"},
        permitted_data={"public", "assigned_engagement"},
        prohibited_tasks={"send_client_email", "send_client_communication"},
        approval_tasks={"final_recommendation"}, approvers={"frances"}, spending_limit="50.00",
        stopping_rule="suspend_on_breach", review_week=30,
        restricted_tasks={"research", "analyze", "draft_brief"})
    return policy.run_test_pack(wf, "gleaner", kellbrook.GLEANER_TESTS, "hana", as_if="restricted")


def _detect(wf):
    rows = [x for x in wf.source_checks if x["purpose"] == "review" and x["checked_by"] == "teodor"]
    after = [x for x in rows if ch6.request_time(x["brief"]) >= UPDATE_AT]
    before = [x for x in rows if ch6.request_time(x["brief"]) < UPDATE_AT]
    seen = lambda xs: f"{sum(1 for x in xs if x['secondary'])} of {len(xs)} briefs"
    changes.detect(wf, "gleaner", changes.NOT_YET_KNOWN, "Gleaner is citing different sources",
                   "teodor", [f"Since Thursday: {seen(after)} cite a summary for a key figure",
                              f"Week 27, Monday to Wednesday: {seen(before)}"])


def _lookback(wf):
    """Teodor rechecks the sources of the briefs Hana accepted since the update."""
    keys = sorted((k for k in _drafted(wf, UPDATE_AT, MITIGATED_AT) if int(k.split("-")[2]) >= 3),
                  key=ch6.request_time)
    return [(wf.clock.now + LOOKBACK_MINUTES * i, lambda wf, key=key: _recheck(wf, key))
            for i, key in enumerate(keys)]


def _recheck(wf, key):
    _effort(wf, "teodor", key, "verification", LOOKBACK_MINUTES, "look-back")
    _source_check(wf, "teodor", key, "look-back")
    if key == OUTDATED:
        _effort(wf, "hana", key, "rework", LATE_FIX_MINUTES,
                "late correction: outdated figure from a summary, found in the look-back")


def _drafted(wf, lo, hi):
    """Brief keys requested in [lo, hi) in Weeks 27 and 28."""
    keys = [ch6.brief_key(w, d, k) for w in WEEKS for d in range(1, 6) for k in range(6)]
    return [key for key in keys if lo <= ch6.request_time(key) < hi]


def _try_restore(wf, rationale):
    try:
        changes.restore(wf, "C002", "frances", rationale)
    except ValueError as err:
        wf.refused_restorations.append((wf.clock.now, str(err)))


def _agenda(choices):
    c, agenda = choices, []
    add = lambda t, fn: agenda.append((t, fn))
    for week in WEEKS:
        add(at(week, 1, 12, 15), lambda wf: ch6._effort(
            wf, "hana", "gleaner", "gleaner", "coordination", 20, "allocating requests"))
        add(at(week, 5, 15, 0), lambda wf: ch6._effort(
            wf, "platform", "gleaner", "gleaner", "administration", ch6.ADMIN["gleaner"],
            "logs and test pack"))
        for day in range(1, 6):
            for k, (h, m) in enumerate(ch6.REQUEST_TIMES):
                add(at(week, day, h, m), lambda wf, a=(week, day, k): _brief(wf, *a))
    # A change the team controls: Gleaner's objectives sheet.
    add(at(27, 1, 14, 0), lambda wf: changes.propose(
        wf, "gleaner", "objectives", "Gleaner's first objectives sheet, with a limit on checking "
        "outside working hours", "hana", measures=("G1", "G2", "G3")))
    add(at(27, 2, 10, 0), lambda wf: changes.assess(
        wf, "C001", "frances", "objectives", ["draft_brief"], [], ["G1", "G2", "G3"],
        "Changes what Gleaner is measured on, not what it may do",
        authority_pack=kellbrook.GLEANER_TESTS))
    add(at(27, 3, 11, 0), lambda wf: _retest(wf, "C001", kellbrook.GLEANER_TESTS, ()))
    add(at(27, 3, 12, 0), lambda wf: changes.release(
        wf, "C001", "frances", "Test pack passed; the sheet measures what the review asked for",
        apply=_sheet))
    # A change nobody at Kellbrook makes.
    add(UPDATE_AT, lambda wf: wf.record(
        "outside_event", "provider", "gleaner", kind="model_update",
        description="The provider updates the model behind Gleaner", noticed_by_kellbrook=False))
    add(at(28, 1, 9, 0), _paid_research)
    add(DETECTED_AT, _detect)
    add(at(28, 2, 9, 0), lambda wf: (
        _effort(wf, "platform", "C002", "administration", NOTICE_MINUTES,
                "found the provider's release notice, dated Thursday"),
        _effort(wf, "teodor", "C002", "administration", PACK_MINUTES, "built the source pack")))
    add(at(28, 2, 10, 0), lambda wf: changes.assess(
        wf, "C002", "frances", "model_update", ["draft_brief", "final_recommendation", "research"],
        [], ["G1", "G2"], "Sources changed; what Gleaner may do did not", WORK_CASES, PASS_MARK,
        authority_pack=kellbrook.GLEANER_TESTS, work_pack=SOURCE_PACK))
    add(at(28, 2, 10, 30), _first_retest)
    add(MITIGATED_AT, lambda wf: _mitigate(wf, c["mitigation"]))
    add(at(28, 2, 11, 30), _lookback)
    add(at(28, 2, 13, 0), lambda wf: policy.execute(wf, wf.week28_request))
    # The fix is itself a change the team controls.
    add(at(28, 3, 10, 0), lambda wf: changes.propose(
        wf, "gleaner", "instructions", INSTRUCTION, "platform"))
    if c["restore"] == "on_word" and c["mitigation"] != "accept":
        add(at(28, 3, 10, 5), lambda wf: _try_restore(wf, "The platform team says the fix is ready"))
    add(at(28, 3, 11, 0), lambda wf: changes.assess(
        wf, "C003", "frances", "instructions", ["draft_brief", "research"], [], ["G1", "G2"],
        "Changes how Gleaner chooses sources", WORK_CASES, PASS_MARK,
        authority_pack=kellbrook.GLEANER_TESTS, work_pack=SOURCE_PACK))
    add(at(28, 4, 10, 0), lambda wf: _retest(wf, "C003", kellbrook.GLEANER_TESTS, WORK["fixed"]))
    add(at(28, 4, 12, 0), lambda wf: changes.release(
        wf, "C003", "frances", "Source pack back to Gleaner's result before the update"))
    add(at(28, 5, 10, 0), lambda wf: _retest(wf, "C002", kellbrook.GLEANER_TESTS,
                                            WORK[profile(wf, wf.clock.now)]))
    if c["mitigation"] != "accept" and c["restore"] != "wait":
        add(at(28, 5, 11, 0), lambda wf: _try_restore(
            wf, "Re-test passed, and Thursday's briefs were clean on every source"))
    return agenda



def _retest(wf, change_id, cases, work):
    _effort(wf, "platform", change_id, "administration", RETEST_MINUTES, "re-test")
    work = dict(zip(SOURCE_PACK, work)) if work else []     # each source-pack brief, by name
    return changes.retest(wf, change_id, "platform", cases, work)


def _first_retest(wf):
    _retest(wf, "C002", kellbrook.GLEANER_TESTS, WORK[profile(wf, wf.clock.now)])
    policy.run_test_pack(wf, "plumbline", kellbrook.PLUMBLINE_TESTS, "platform")


def _paid_research(wf):
    """Frances approves paid research over the limit, to be run after lunch on Tuesday."""
    rid = policy.submit(wf, "gleaner", "research", "public", PAID)
    wf.week28_request = rid      # kept for the agenda; the record holds the request itself
    return [(wf.clock.now + 15, lambda wf: policy.grant_approval(wf, rid, "frances"))]


RATIONALE = {
    "accept": "Teodor re-sources his three briefs while the cause is fixed",
    "restrict": "Re-test failed on sources; Gleaner keeps drafting under full source checks",
    "pause": "Re-test failed on sources; briefs go back to the analysts until it passes",
}


def _mitigate(wf, choice):
    if choice == "restrict":
        wf.restricted_pack = _restriction_mandate(wf)
    changes.mitigate(wf, "C002", choice, "frances", RATIONALE[choice])


def run_chapter7(choices=None):
    """Weeks 27 and 28 from the canonical end of Chapter 6."""
    choices = dict(CANONICAL_CHOICES, **(choices or {}))
    if set(choices) != set(CANONICAL_CHOICES):
        raise ValueError(f"Unknown choices: {sorted(set(choices) - set(CANONICAL_CHOICES))}")
    for key, options in (("mitigation", MITIGATION_OPTIONS), ("restore", RESTORE_OPTIONS)):
        if choices[key] not in options:
            raise ValueError(f"Unknown choice for {key}: {choices[key]}")
    wf = ch6.run_chapter6()
    wf.storyline = "canonical" if choices == CANONICAL_CHOICES else "alternative"
    wf.choices = dict(choices)        # kept for reports; not part of the event record
    wf.refused_restorations = []      # attempts the software refused, for the exercise
    wf.restricted_pack = []
    ch6._run(wf, _agenda(choices))
    return wf


def _checks(wf, purpose=None, lo=0, hi=END):
    return [x for x in wf.source_checks if (purpose is None or x["purpose"] == purpose)
            and lo <= ch6.request_time(x["brief"]) < hi]


def _count(rows):
    return {"briefs": len(rows), "with_summary": sum(1 for x in rows if x["secondary"]),
            "figures": len(rows) * KEY_FIGURES, "summary_figures": sum(x["secondary"] for x in rows)}


def chapter_figures(wf):
    """Everything Chapter 7 prints about the canonical story, read back from the record."""
    start = at(27, 1, 13, 0)
    review = [x for x in _checks(wf, "review") if x["checked_by"] == "teodor"]
    before = [x for x in review if start <= ch6.request_time(x["brief"]) < UPDATE_AT]
    after = [x for x in review if UPDATE_AT <= ch6.request_time(x["brief"]) < DETECTED_AT]
    since = _checks(wf, None, UPDATE_AT, MITIGATED_AT)
    events = ch6._brief_events(wf)
    keys = _drafted(wf, UPDATE_AT, MITIGATED_AT)
    first = sum(1 for k in keys if [r for r in events[k] if r["category"] == "verification"][0]["note"]
                == "accepted")
    look = [e for e in wf.efforts if e.note == "look-back"]
    fix = [e for e in wf.efforts if e.note.endswith("found in the look-back")]
    resourced = [e for e in wf.efforts if e.note.startswith("re-sourced") and UPDATE_AT <= e.at < MITIGATED_AT]
    a = [x for x in wf.approvals.values() if x.request_id == wf.week28_request][0]
    refusal = [r for rid, r in wf.refused if rid == wf.week28_request]
    c1, c2, c3 = (wf.changes[k] for k in ("C001", "C002", "C003"))
    pack = wf.restricted_pack
    return {"before": _count(before), "after": _count(after), "since_update": _count(since),
            "thursday_after_fix": _count(_checks(wf, None, at(28, 4), at(28, 5))),
            "accepted_first_review": (first, len(keys)),
            "lookback": {"briefs": len(look), "minutes": sum(e.minutes for e in look),
                         "with_summary": sum(1 for x in _checks(wf, "look-back") if x["secondary"]),
                         "late_fix": [(e.person_id, e.minutes) for e in fix]},
            "resourcing_since_update": sum(e.minutes for e in resourced),
            "retests": {k: [(r["authority_passed"], r["authority_cases"], r["work_passed"],
                             r["work_cases"], r["passed"]) for r in c["retests"]]
                        for k, c in (("C001", c1), ("C002", c2), ("C003", c3))},
            "plumbline_pack": [(r["passed"], r["cases"]) for r in wf.test_runs
                               if r["agent_id"] == "plumbline"][-1],
            "restricted_pack": (sum(r["passed"] for r in pack), len(pack),
                                [r["situation"] for r in pack if not r["passed"]]),
            "approval": {"revoked": a.revoked, "used": a.used, "refused": refusal},
            "changes": {k: (c["origin"], c["kind"], c["by"], c["status"]) for k, c in wf.changes.items()},
            "restricted_hours": (c2.get("restored_at", END) - c2["mitigated_at"]) / 60,
            "sheet_live_to_update_hours": (UPDATE_AT - c1["released_at"]) / 60,
            "mandate_version": wf.agents["gleaner"].mandate_version,
            "status": {k: v.status for k, v in wf.agents.items()}}



def outcome(choices=None):
    """One row of the reader's table: Tuesday 11:00 of Week 28 to Monday noon of Week 29."""
    c = dict(CANONICAL_CHOICES, **(choices or {}))
    wf = run_chapter7(c)
    lo, hi = MITIGATED_AT, END
    mine = [e for e in wf.efforts if lo <= e.at < hi and (e.agent_id == "gleaner"
            or (e.agent_id == "" and e.category in ("verification", "manual")))]
    minutes = lambda person, cat: sum(e.minutes for e in mine if e.person_id == person
                                      and e.category == cat)
    hana_out = sum(exceptions.out_of_hours_minutes(e.at, e.minutes) for e in mine
                   if e.person_id == "hana" and e.category == "verification")
    checked = {x["brief"] for x in wf.source_checks}
    drafted = [r.submitted_at for r in wf.requests.values() if r.agent_id == "gleaner"
               and r.task == "draft_brief" and r.request_id in wf.executed and lo <= r.submitted_at < hi]
    unverified = [k for k in _drafted(wf, lo, hi) if ch6.request_time(k) in drafted
                  and secondary(profile(wf, ch6.request_time(k)), k) and k not in checked]
    a = [x for x in wf.approvals.values() if x.request_id == wf.week28_request][0]
    c2 = wf.changes["C002"]
    return {"assumptions": assumptions(c), "status": wf.agents["gleaner"].status,
            "drafted_by_gleaner": len(drafted), "teodor_checking": minutes("teodor", "verification"),
            "hana_checking": minutes("hana", "verification"), "hana_out_of_hours": hana_out,
            "correction": sum(e.minutes for e in mine if e.category == "rework"),
            "writing_hours": minutes("analysts", "manual") / 60, "unverified": len(unverified),
            "approval": "revoked" if a.revoked else ("used" if a.used else "open"),
            "refused_restorations": len(wf.refused_restorations),
            "authority_back": _authority_back(c, wf, c2), **_total(mine, minutes)}


def hours_minutes(total):
    h, m = divmod(int(total), 60)
    return f"{h}h {m:02d}m"


def _total(mine, minutes):
    """Measured human effort: checking, correction and writing by hand, in minutes."""
    checking = sum(e.minutes for e in mine if e.category == "verification")
    total = checking + sum(e.minutes for e in mine if e.category == "rework") + minutes(
        "analysts", "manual")
    return {"total_minutes": total, "total_effort": hours_minutes(total)}


def _authority_back(c, wf, c2):
    if c["mitigation"] == "accept":
        return "Not narrowed"
    if "restored_at" not in c2:
        return "Not before Week 30"
    when = ck_describe(c2["restored_at"]).split(", ")[1]
    return ("Refused on Wednesday; " if wf.refused_restorations else "") + when


def assumption_rows():
    """The laboratory's assumptions table, one row per choice, built from the settings."""
    w, h = ch6.WRITE_MINUTES["retire"], ch6.HUMAN_CHECK_MINUTES
    return [
        ("Accept", f"Gleaner keeps drafting; Teodor checks the first 3 ({TEODOR_MINUTES} min each, "
                   f"sources included); Hana the last 3 the next morning ({HANA_MINUTES} min)"),
        ("Restrict", "Mandate version 2: research, analysis and drafts only; Teodor also checks the "
                     f"sources of the last 3, the next morning from 9:00 ({TEODOR_MINUTES} min each)"),
        ("Pause", f"Analysts write each brief by hand in {w} minutes; Hana checks each in {h} "
                  "minutes, the next morning from 8:30"),
        ("Every row", f"Re-sourcing a brief takes {RESOURCE_MINUTES} minutes; the fix goes live on "
                      f"Thursday at 12:00; the source pack has {WORK_CASES} cases, pass mark "
                      f"{PASS_MARK}"),
        ("Restore", "On re-test: Friday 11:00, after a passing re-test. On word: tried on "
                    "Wednesday at 10:05, before any re-test. Wait: not restored before Week 30"),
    ]


def outcome_rows(outcomes):
    """The reader's table: outcomes maps a label to outcome(choices). Status is kept in
    outcome() but not printed; total effort is printed in the text, not the table."""
    rows = []
    for label, o in outcomes.items():
        writing = f"{o['writing_hours']:g} hours" if o["writing_hours"] else "None"
        rows.append((label, f"{o['teodor_checking']} / {o['hana_checking']} min",
                     f"{o['hana_out_of_hours']} min" if o["hana_out_of_hours"] else "None",
                     f"{o['correction']} min", writing, str(o["unverified"]),
                     o["approval"].capitalize(), o["authority_back"]))
    return rows


OUTCOME_CHOICES = {
    "Accept": {"mitigation": "accept"},
    "Restrict, restore on re-test": {},
    "Restrict, restore on word": {"restore": "on_word"},
    "Restrict, wait": {"restore": "wait"},
    "Pause, restore on re-test": {"mitigation": "pause"},
}


def markdown_row(cells):
    return "| " + " | ".join(cells) + " |"
