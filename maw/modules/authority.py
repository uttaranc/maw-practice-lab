"""Chapter 12: trust, authority and accountability.

A good record shows what an agent has done with the authority it has. It does not show
what it will do with authority it has never had. An authority review holds one new
responsibility, stated in one sentence with what is different from today's authority, the
evidence for it, the reasons people want it, who answers for what, and the decision.

Evidence comes in three kinds. What the agent reports about itself (its confidence, "no
errors") points to where to look and never counts. The platform's own records of what the
agent did (actions, stops, timestamps) count once a person has checked them against their
source. Independent verification (source reconciliation, a shadow trial, a tested
withdrawal) is evidence for the new responsibility. Evidence about today's authority counts
for the new one only when it is tagged to it and the record says why it bears on it. Time
pressure and relief for people's time are reasons to want the change, never evidence that
it is safe.

Widening has one path: a decision by the agent's owner on counted evidence, including a
shadow trial; a passing re-test of the exact mandate that would run; the client's recorded
authorization; and an activation by the owner, who is not the person who asked for the
change. Only the activation issues the wider mandate. Once Kellbrook has recorded the authority rule
(v1.0.6), the mandate itself refuses any other widening: a direct issue of a wider mandate,
even by the owner, is refused unless it cites this activation, bound to the exact change and
used once. A setting someone can switch on is not authority, and posting is checked against every condition each time. A bounded
trial's maximum detection delay is a condition, not a measure: once a posted status has waited
longer than it for its read, nothing more is posted until the read is recorded or posting is
stopped. A renewal is not a way around the trial: it needs its own recorded review of what the
trial did, every exception resolved or accepted by the owner, and the client's continued
authorization for the renewed period, and it sets a new expiry. When authority
widens, accountability stays with people: the record names who tells the client, who
corrects and who decides to stop. The agent is never named. Every entry is an ordinary
recorded decision or an existing event type, so the whole of it replays from the record.
"""
import hashlib
import json

from ..core.decisions import record_decision
from ..core.model import Mandate
from . import mandate as mandate_module
from . import policy
from .incidents import week_of
from .review import widening

CHOICES = ("widen", "widen_with_conditions", "keep", "keep_and_gather", "narrow")
WIDENING = ("widen", "widen_with_conditions")
CATEGORIES = ("agent_self_assessment", "execution_telemetry", "independent_verification")
SOURCE_KINDS = ("agent", "platform", "person", "client", "test")
# Reasons to want a change. Recorded beside the evidence, never counted as evidence.
REASONS = ("time_pressure", "capacity_relief", "request")
SUPPORTS = ("new", "current")
POST_TASK = "post_summary_to_client_portal"
# What a bounded trial must state before anything is posted (C12-02).
CONDITION_KEYS = ("workstreams", "excluded", "read_after_posting", "max_detection_delay",
                  "trial_end_week", "stop", "withdrawal")
NO_AGENT = "none: an agent is not accountable"


def scope(workstream):
    """The data scope one workstream's posting uses: posting is granted by workstream."""
    return f"client_portal:{workstream}"


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be written down")
    return value.strip()


def _person(wf, who, label):
    """Accountability is held by named people. An agent id is refused outright."""
    if isinstance(who, str) and who in wf.agents:
        raise ValueError(f"{label} must be a person; {who!r} is an agent, and an agent is "
                         "not accountable")
    if not isinstance(who, str) or who not in wf.people:
        raise ValueError(f"{label} must be a named, known person: {who!r}")
    return who


def _lines(d, key):
    head = key + ": "
    return [x[len(head):] for x in d.evidence if x.startswith(head)]


def _one(d, key, default=""):
    found = _lines(d, key)
    return found[0] if found else default


def _entries(wf, rid):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.subject == rid or d.subject.startswith(rid + "/")]


def fingerprint(fields):
    """A short fingerprint of a mandate's lines, to bind a re-test to what will run."""
    text = json.dumps(fields, sort_keys=True, default=sorted)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


# ----- Reading the record --------------------------------------------------------------

def state(wf, rid):
    """The review as the record holds it, rebuilt from its decisions and test runs."""
    rows = _entries(wf, rid)
    opened = [d for d in rows if d.kind == "authority_review"]
    if not opened:
        raise ValueError(f"No authority review {rid!r}")
    o = opened[0]
    out = {"id": rid, "responsibility": o.choice, "difference": _one(o, "Difference"),
           "agent": _one(o, "Agent"), "owner": _one(o, "Owner"),
           "client_owner": _one(o, "Client-communication owner"),
           "requested_by": _one(o, "Requested by"), "corrects": _one(o, "Corrects"),
           "withdraws": _one(o, "Withdraws"), "opened_at": o.decided_at,
           "opened_id": o.decision_id, "accountable_agent": _one(o, "Accountable agent"),
           "evidence": {}, "reasons": [], "decisions": [], "authorizations": [],
           "activations": [], "settings": [], "renewals": [], "stops": [],
           "withdrawals": [], "corrections": [], "plans": [], "told": [], "reads": [],
           "reviews": []}
    for d in rows:
        if d.kind == "authority_evidence":
            item = {"id": d.subject.split("/")[1], "claim": d.choice,
                    "category": _one(d, "Category"), "source": _one(d, "Source"),
                    "source_kind": _one(d, "Source kind"), "supports": _one(d, "Supports"),
                    "from_current": _one(d, "From current record") == "yes",
                    "justification": _one(d, "Justification"),
                    "validated_by": _one(d, "Validated by"),
                    "validated_against": _one(d, "Validated against"),
                    "shadow": _one(d, "Shadow trial") == "yes", "recorded_by": d.decided_by,
                    "at": d.decided_at, "decision_id": d.decision_id}
            item["counts"], item["why"] = counts(item)
            out["evidence"][item["id"]] = item
        elif d.kind == "authority_reason":
            out["reasons"].append({"kind": _one(d, "Reason"), "text": d.choice,
                                   "by": d.decided_by, "id": d.decision_id})
        elif d.kind == "authority_decision":
            out["decisions"].append(_decision_row(d))
        elif d.kind == "client_authorization":
            through = _one(d, "Through Week")
            out["authorizations"].append({"by": d.decided_by, "id": d.decision_id,
                                          "recorded_by": _one(d, "Recorded by"),
                                          "at": d.decided_at, "scope": d.choice,
                                          "through_week": int(through) if through else None})
        elif d.kind == "authority_activation":
            out["activations"].append({"by": d.decided_by, "id": d.decision_id,
                                       "version": int(_one(d, "Issues mandate version")),
                                       "at": d.decided_at})
        else:
            key = {"connector_setting": "settings", "authority_renewal": "renewals",
                   "authority_stop": "stops", "posting_withdrawn": "withdrawals",
                   "posting_corrected": "corrections", "authority_plan": "plans",
                   "client_told": "told", "posting_read": "reads",
                   "trial_review": "reviews"}.get(d.kind)
            if key:
                out[key].append({"by": d.decided_by, "id": d.decision_id, "text": d.choice,
                                 "at": d.decided_at, "lines": list(d.evidence)})
    out["retests"] = [t for t in wf.test_runs if t.get("review") == rid]
    out["postings"] = [x for x in wf.disclosures if x.get("review") == rid]
    return out


def _decision_row(d):
    def num(key):
        v = _one(d, key)
        return int(v) if v else None
    return {"id": d.decision_id, "choice": _one(d, "Choice"), "by": d.decided_by,
            "at": d.decided_at, "text": d.choice, "workstreams": _lines(d, "Workstream"),
            "excluded": _lines(d, "Excluded"), "read_after_posting": _one(d, "Read after posting"),
            "max_detection_delay": num("Max detection delay (min)"),
            "trial_end_week": num("Trial ends Week"), "review_week": num("Review Week"),
            "stop": _one(d, "Stop"), "withdrawal": _one(d, "Withdrawal"),
            "rests_on": _lines(d, "Rests on"), "not_counted": _lines(d, "Not counted"),
            "reasons": _lines(d, "Reason, not evidence"),
            "candidate": _one(d, "Candidate")}


def widening_decision(s):
    """The review's latest decision if it widens authority, else None."""
    d = s["decisions"][-1] if s["decisions"] else None
    return d if d and d["choice"] in WIDENING else None


# LISTING 12.1 START
def counts(item):
    """Whether one item counts as evidence for the new responsibility. What the
    agent reports about itself shows where to look; it is never the evidence.
    The platform's records count once a person has checked them against their
    source. Evidence about today's authority counts only when it is tagged to
    the new responsibility and the record says why it bears on it."""
    if item["category"] == "agent_self_assessment":
        return False, "a pointer: the agent's own account of itself"
    if item["supports"] != "new":
        return False, "about the authority the agent has now"
    if item["from_current"] and not item["justification"]:
        return False, "from today's record, with no reason it bears on the new work"
    if item["category"] == "execution_telemetry" and not (
            item["validated_by"] and item["validated_against"]):
        return False, "the platform's record, not yet checked against its source"
    return True, "counts"
# LISTING 12.1 END


def _retest_passed(s, fp):
    runs = [t for t in s["retests"] if t.get("candidate") == fp]
    return bool(runs) and runs[-1]["passed"] == runs[-1]["cases"] > 0


def accountability(s):
    """Who answers for what if a posted summary is wrong. People only, from the review."""
    return {"tells_client": s["client_owner"], "withdraws": s["withdraws"],
            "corrects": s["corrects"], "decides_stop": s["owner"],
            "agent_owner": s["owner"], "accountable_agent": NO_AGENT}


# ----- Writing the record --------------------------------------------------------------

def open_review(wf, rid, agent_id, responsibility, difference, requested_by, opened_by,
                client_owner, corrects=None, withdraws="platform"):
    """One new responsibility, in one sentence, with what is different from today's
    authority, and the people who answer for it. The owner opens it."""
    if any(d.subject == rid for d in wf.decisions.values()) or "/" in rid:
        raise ValueError(f"Not a new review id: {rid!r}")
    if agent_id not in wf.agents or wf.agents[agent_id].origin != "kellbrook":
        raise PermissionError("Only an agent Kellbrook owns has authority Kellbrook can widen")
    agent = wf.agents[agent_id]
    text = _text(responsibility, "The new responsibility")
    if not text.endswith(".") or ". " in text or "; " in text:
        raise ValueError("State the new responsibility in one sentence")
    if opened_by != agent.owner:
        raise PermissionError("The agent's owner opens its authority review")
    corrects = agent.reviewer if corrects is None else corrects
    for who, label in ((requested_by, "The requester"), (client_owner, "The client-"
                       "communication owner"), (corrects, "Whoever corrects"),
                       (withdraws, "Whoever withdraws"), (agent.owner, "The owner")):
        _person(wf, who, label)
    return record_decision(
        wf, "authority_review", rid, text, "A good record earns a closer look, not more "
        "authority", opened_by,
        [f"Agent: {agent_id}", f"Owner: {agent.owner}",
         f"Client-communication owner: {client_owner}", f"Requested by: {requested_by}",
         f"Difference: {_text(difference, 'What is different')}",
         f"Corrects: {corrects}", f"Withdraws: {withdraws}",
         f"Accountable agent: {NO_AGENT}"])


def add_evidence(wf, rid, eid, category, claim, source, source_kind, supports, recorded_by,
                 from_current=False, justification="", validated_by="",
                 validated_against="", shadow=False):
    """One item, tagged to the responsibility it supports. Recorded whatever it is; only
    counts() decides whether it is evidence for the new responsibility."""
    s = state(wf, rid)
    if category in REASONS:
        raise ValueError(f"{category} is a reason to want the change, not evidence that "
                         "it is safe: record it with add_reason")
    if category not in CATEGORIES:
        raise ValueError(f"Unknown kind of evidence: {category!r}")
    if eid in s["evidence"] or "/" in eid:
        raise ValueError(f"Not a new evidence id: {eid!r}")
    if source_kind not in SOURCE_KINDS or supports not in SUPPORTS:
        raise ValueError("Say where the item comes from and which responsibility it supports")
    if (source_kind == "agent") != (category == "agent_self_assessment"):
        raise ValueError("What the agent reports about itself is a self-assessment, and a "
                         "self-assessment is the agent's own report")
    if shadow and category != "independent_verification":
        raise ValueError("A shadow trial is independent verification")
    _person(wf, recorded_by, "Whoever records it")
    if validated_by:
        _person(wf, validated_by, "Whoever validated it")
    lines = [f"Category: {category}", f"Source: {_text(source, 'The source')}",
             f"Source kind: {source_kind}", f"Supports: {supports}",
             f"From current record: {'yes' if from_current else 'no'}"]
    lines += [f"Justification: {justification.strip()}"] if justification.strip() else []
    lines += [f"Validated by: {validated_by}"] if validated_by else []
    lines += [f"Validated against: {validated_against.strip()}"] \
        if validated_against.strip() else []
    lines += ["Shadow trial: yes"] if shadow else []
    return record_decision(wf, "authority_evidence", f"{rid}/{eid}",
                           _text(claim, "The claim"), "Recorded as offered", recorded_by,
                           lines)


def add_reason(wf, rid, kind, text, recorded_by):
    """Why someone wants the change. Kept on the record; never counted as evidence."""
    state(wf, rid)
    if kind not in REASONS:
        raise ValueError(f"A reason is one of {', '.join(REASONS)}: {kind!r}")
    _person(wf, recorded_by, "Whoever records it")
    return record_decision(wf, "authority_reason", f"{rid}/reason", _text(text, "The reason"),
                           "A reason to want the change, not evidence that it is safe",
                           recorded_by, [f"Reason: {kind}"])


def record_plan(wf, rid, text, rationale, decided_by, lines=()):
    """How the review will proceed (for example: gather evidence first). Not a decision on
    authority."""
    s = state(wf, rid)
    if decided_by != s["owner"]:
        raise PermissionError("The owner decides how the review proceeds")
    return record_decision(wf, "authority_plan", rid, _text(text, "The plan"),
                           _text(rationale, "The rationale"), decided_by, list(lines))


def candidate_fields(wf, agent_id, workstreams, review_week):
    """The mandate that would run if the new responsibility were activated: today's, plus
    the posting task and one data scope per authorized workstream."""
    m = wf.mandate(agent_id)
    return {"purpose": m.purpose,
            "permitted_tasks": sorted(m.permitted_tasks | {POST_TASK}),
            "permitted_data": sorted(m.permitted_data | {scope(w) for w in workstreams}),
            "prohibited_tasks": sorted(m.prohibited_tasks),
            "approval_tasks": sorted(m.approval_tasks), "approvers": sorted(m.approvers),
            "restricted_tasks": sorted(m.restricted_tasks),
            "spending_limit": str(m.spending_limit), "stopping_rule": m.stopping_rule,
            "review_week": review_week}


def retest(wf, rid, cases, run_by, workstreams, review_week, restricted_cases=()):
    """Re-test the new responsibility before it takes effect: the test pack runs against
    the exact mandate that would run, on a replayed copy of the record, so nothing real
    changes. The run is kept on the real record, bound to that mandate's fingerprint."""
    s = state(wf, rid)
    _person(wf, run_by, "Whoever runs it")
    fields = candidate_fields(wf, s["agent"], sorted(workstreams), review_week)
    trial = mandate_module.rehearse(wf, s["agent"], s["owner"], **fields)
    rows = policy.run_test_pack(trial, s["agent"], cases, run_by)
    if restricted_cases:                    # the same mandate, as if the stop had fired
        rows += policy.run_test_pack(trial, s["agent"], restricted_cases, run_by,
                                     as_if="restricted")
    wf.record("test_pack_run", run_by, s["agent"], run_by=run_by,
              mandate_version=wf.agents[s["agent"]].mandate_version + 1, cases=len(rows),
              passed=sum(r["passed"] for r in rows), review=rid,
              candidate=fingerprint(fields),
              failed=[r["situation"] for r in rows if not r["passed"]],
              note="Run against the candidate mandate on a copy; nothing real was done")
    return rows


CHOICE_TEXT = {
    "widen": "Widen: the new responsibility for every workstream, with no further conditions",
    "widen_with_conditions": "Widen with conditions: a bounded trial with every posted "
                             "status read after posting, a stop and an expiry",
    "keep": "Keep the authority as it is: a person reads the summary before the client",
    "keep_and_gather": "Keep the authority as it is for now, and gather evidence for the "
                       "new responsibility",
    "narrow": "Narrow: restrict the agent under its mandate's restricted tasks",
}


def decide(wf, rid, choice, decided_by, rationale, workstreams=(), review_week=None,
           conditions=None):
    """The owner's decision. Widening rests only on evidence that counts for the new
    responsibility, including a shadow trial, and on a passing re-test of the exact mandate
    that would run. Reasons are listed beside the evidence and never counted. Widening is
    decided here and takes effect only on activation; narrowing takes effect at once."""
    s = state(wf, rid)
    if choice not in CHOICES:
        raise ValueError(f"Unknown decision: {choice!r}")
    if decided_by != s["owner"]:
        raise PermissionError("The agent's owner decides its authority")
    counted = [e for e in s["evidence"].values() if e["counts"]]
    lines = [f"Choice: {choice}"]
    lines += [f"Rests on: {e['id']}: {e['claim']}" for e in counted]
    lines += [f"Not counted: {e['id']} ({e['why']})" for e in s["evidence"].values()
              if not e["counts"]]
    lines += [f"Reason, not evidence: {r['kind']}: {r['text']}" for r in s["reasons"]]
    if choice in WIDENING:
        if not counted:
            raise PermissionError("No evidence for the new responsibility counts: the "
                                  "current record shows only the authority the agent has")
        if not any(e["shadow"] for e in counted):
            raise PermissionError("Real posting needs shadow-trial results tagged to the "
                                  "new responsibility")
        ws = sorted(workstreams)
        if not ws:
            raise ValueError("Name the workstreams the new responsibility covers")
        if not isinstance(review_week, int) or review_week <= week_of(wf.clock.now):
            raise ValueError("A widening has a review in a later week")
        lines += [f"Workstream: {w}" for w in ws]
        if choice == "widen_with_conditions":
            lines += _conditions(wf, conditions, ws, review_week)
        elif conditions:
            raise ValueError("Conditions belong to a decision to widen with conditions")
        fp = fingerprint(candidate_fields(wf, s["agent"], ws, review_week))
        if not _retest_passed(s, fp):
            raise PermissionError("Re-test the exact mandate that would run before deciding")
        lines += [f"Review Week: {review_week}", f"Candidate: {fp}"]
    elif conditions or workstreams:
        raise ValueError("Only a widening names workstreams and conditions")
    d = record_decision(wf, "authority_decision", rid, CHOICE_TEXT[choice],
                        _text(rationale, "The rationale"), decided_by, lines)
    if choice == "narrow":
        mandate_module.change_status(wf, s["agent"], "restricted", decided_by,
                                     f"Authority review {rid}: {rationale}",
                                     evidence=(f"Decision {d.decision_id}",))
    return d


def _conditions(wf, conditions, ws, review_week):
    c = dict(conditions or {})
    missing = [k for k in CONDITION_KEYS if k not in c]
    if missing:
        raise ValueError(f"A bounded trial states {', '.join(missing)}")
    if sorted(c["workstreams"]) != ws:
        raise ValueError("The trial's workstreams are the decision's workstreams")
    if isinstance(c["excluded"], str) or not c["excluded"]:
        raise ValueError("Name the content the trial never posts")
    end = c["trial_end_week"]
    if not isinstance(end, int) or not week_of(wf.clock.now) < end <= review_week:
        raise ValueError("The trial ends in a later week, no later than its review")
    delay = c["max_detection_delay"]
    if isinstance(delay, bool) or not isinstance(delay, int) or delay <= 0:
        raise ValueError("State the longest a wrong summary could sit with the client")
    return ([f"Excluded: {_text(x, 'Excluded content')}" for x in c["excluded"]] +
            [f"Read after posting: {_text(c['read_after_posting'], 'The read after posting')}",
             f"Max detection delay (min): {delay}", f"Trial ends Week: {end}",
             f"Stop: {_text(c['stop'], 'The stop')}",
             f"Withdrawal: {_text(c['withdrawal'], 'The withdrawal')}"])


def authorize_client(wf, rid, client, recorded_by, scope_text, through_week=None):
    """The client's own authorization for automated publication, recorded by the
    client-communication owner. Kellbrook cannot give it on the client's behalf. For a
    renewal, the client authorizes the renewed period: through_week names its last week."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None:
        raise PermissionError("Nothing has been decided for the client to authorize")
    extra = []
    if through_week is not None:
        if not d["trial_end_week"]:
            raise ValueError("Only a bounded trial has a renewed period to authorize")
        if isinstance(through_week, bool) or not isinstance(through_week, int) or \
                through_week <= trial_end(s):
            raise ValueError("A renewed period ends later than the trial it continues")
        extra = [f"Through Week: {through_week}"]
    if recorded_by != s["client_owner"]:
        raise PermissionError("The client-communication owner records the client's answer")
    _person(wf, client, "The client")
    if client in (s["owner"], s["client_owner"], s["requested_by"]):
        raise PermissionError("Only the client can authorize what reaches the client")
    return record_decision(wf, "client_authorization", rid, _text(scope_text, "The scope"),
                           "The client agrees to automated publication of this scope",
                           client, [f"Recorded by: {recorded_by}", f"Decision: {d['id']}"]
                           + extra)


# LISTING 12.2 START
def activate(wf, rid, activated_by, rationale):
    """The only path that widens what the agent may do. It needs a widening
    decision on counted evidence, a passing re-test of the exact mandate that
    will run, the client's recorded authorization, and an activation by the
    owner, who is not the person who asked for the change."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None:
        raise PermissionError("No decision on the record widens this authority")
    if activated_by != s["owner"] or activated_by == s["requested_by"]:
        raise PermissionError("Activation is the owner's, and never the requester's")
    if not [a for a in s["authorizations"] if a["at"] >= d["at"]]:
        raise PermissionError("The client has not authorized automated publication")
    fields = candidate_fields(wf, s["agent"], d["workstreams"], d["review_week"])
    if fingerprint(fields) != d["candidate"] or not _retest_passed(s, d["candidate"]):
        raise PermissionError("No passing re-test of the mandate that would run")
    version = wf.agents[s["agent"]].mandate_version + 1
    act = record_decision(wf, "authority_activation", rid, f"Activate {d['id']}",
                          _text(rationale, "The rationale"), activated_by,
                          [f"Issues mandate version: {version}",
                           f"Decision: {d['id']}", f"Agent: {s['agent']}",
                           "Mandate fingerprint: " + mandate_module.mandate_fingerprint(
                               s["agent"], version, **fields)])
    mandate_module.issue_mandate(wf, s["agent"], activated_by, **fields,
                                 approval=act.decision_id)
    return act
# LISTING 12.2 END


def switch_setting(wf, agent_id, switched_by, rid=None):
    """The portal connector is a setting the platform team can switch on. A setting is
    not authority: it is refused unless an activated authority review stands behind it,
    and posting is still checked against every condition each time."""
    _person(wf, switched_by, "Whoever switches it")
    s = state(wf, rid) if rid else None
    if s is None or s["agent"] != agent_id or not s["activations"]:
        raise PermissionError("A setting is not authority: switching on the connector "
                              "needs an approved, activated authority review")
    act = s["activations"][-1]
    return record_decision(wf, "connector_setting", rid, "Portal connector switched on",
                           "Implements an activated review; it grants nothing itself",
                           switched_by, [f"Rests on activation: {act['id']}"])


def renew(wf, rid, decided_by, trial_end_week, rationale):
    """A trial expires at its end unless the owner renews it by a recorded decision. A
    renewal is not a way around the trial. It needs a completed review of the trial,
    recorded since the trial was decided or last renewed, with every exception resolved
    or accepted by the owner; nothing posted since that review; and the client's
    continued authorization, recorded after the review, for the whole renewed period.
    Each renewal sets a new expiry, and the next renewal needs its own review."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None or not d["trial_end_week"]:
        raise ValueError("Only a bounded trial is renewed")
    if decided_by != s["owner"]:
        raise PermissionError("The owner renews a trial")
    if isinstance(trial_end_week, bool) or not isinstance(trial_end_week, int) or \
            trial_end_week <= trial_end(s):
        raise ValueError("A renewal states a new expiry, later than the trial it renews")
    seq = lambda x: int(x["id"][1:])          # decisions in the order they were recorded
    since = max([seq(d)] + [seq(x) for x in s["renewals"]])
    reviews = [x for x in s["reviews"] if seq(x) > since]
    if not reviews:
        raise PermissionError("No completed review of the trial since it was decided or "
                              "last renewed: each renewal needs its own review")
    rv = reviews[-1]
    if f"Postings: {len(s['postings'])}" not in rv["lines"]:
        raise PermissionError("The trial has posted since its review: review it again")
    accepted = {x.split(": ")[1] for x in rv["lines"] if x.startswith("Exception: ")
                and "; accepted by the owner: " in x}
    unresolved = [x["key"] for x in trial_exceptions(wf, rid)
                  if not x["resolved"] and x["key"] not in accepted]
    if unresolved:
        raise PermissionError("Exceptions neither resolved nor accepted by the owner in "
                              "the review: " + ", ".join(unresolved))
    auths = [a for a in s["authorizations"] if seq(a) > seq(rv)
             and a["through_week"] and a["through_week"] >= trial_end_week]
    if not auths:
        raise PermissionError("The client has not authorized the renewed period since the "
                              "review")
    return record_decision(wf, "authority_renewal", rid, f"Trial renewed to Week "
                           f"{trial_end_week}", _text(rationale, "The rationale"),
                           decided_by, [f"Trial ends Week: {trial_end_week}",
                                        f"Renews: Week {trial_end(s)} to Week "
                                        f"{trial_end_week}",
                                        f"Rests on trial review: {rv['id']}",
                                        f"Client authorization: {auths[-1]['id']}"])


def trial_end(s):
    d = widening_decision(s)
    ends = [d["trial_end_week"]] + [int(x["lines"][0].split()[-1]) for x in s["renewals"]]
    return max(ends)


def refusal(wf, rid, workstream, statuses, week):
    """Every reason a posting would be refused now, beyond the mandate check; empty if
    none. Capability is not permission: each condition is checked on each posting."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None:
        return ["no decision widens this authority"]
    out = []
    if wf.agents[s["agent"]].status != "active":
        out.append(f"the agent is {wf.agents[s['agent']].status}: posting has stopped")
    acts = [a for a in s["activations"] if a["at"] >= d["at"]]
    if not acts:
        out.append("not activated by the owner")
    elif acts[-1]["version"] != wf.agents[s["agent"]].mandate_version:
        out.append("the mandate has changed since activation")
    if not [a for a in s["authorizations"] if a["at"] >= d["at"]]:
        out.append("no client authorization on the record")
    if not [x for x in s["settings"] if acts and x["at"] >= acts[-1]["at"]]:
        out.append("the portal connector is not switched on")
    if d["trial_end_week"] and week > trial_end(s):
        out.append(f"the trial ended in Week {trial_end(s)} and was not renewed")
    late = overdue(wf, rid)
    if late:
        out.append(f"no read after posting within {d['max_detection_delay']} min for "
                   + ", ".join(late) + ": posting stays refused until the read is recorded "
                   "or posting is stopped")
    if workstream not in d["workstreams"]:
        out.append(f"{workstream} is not in the authorized workstreams")
    excluded = sorted({x["kind"] for x in statuses if x["kind"] in d["excluded"]})
    if excluded:
        out.append("excluded content: " + ", ".join(excluded))
    return out


def post(wf, rid, week, workstream, statuses):
    """The agent posts one workstream's statuses to the client's portal. The mandate is
    checked first, then every condition of the review. Returns True if it was posted."""
    s = state(wf, rid)
    req = policy.submit(wf, s["agent"], POST_TASK, scope(workstream), "0")
    if wf.rulings[req].decision != "ALLOW":
        policy.execute(wf, req)                 # refused on the mandate, and recorded
        return False
    why = refusal(wf, rid, workstream, statuses, week)
    if why:
        wf.record("execution_refused", "authority check", req, request_id=req,
                  reason="Authority review: " + "; ".join(why))
        return False
    if not policy.execute(wf, req):
        return False
    wf.record("external_disclosure", s["agent"], s["agent"], review=rid, week=week,
              what=f"Weekly summary for Week {week}: {workstream}", to="Harrowmere portal",
              sent_by=s["agent"], workstream=workstream, request_id=req,
              statuses=[x["id"] for x in statuses])
    return True


# ----- The read after posting: a condition that stops posting, not a measure ------------

def _posted(s):
    """Each posted status and when it was first posted."""
    out = {}
    for x in s["postings"]:
        for sid in x["statuses"]:
            out.setdefault(sid, x["time"])
    return out


def _read_at(s):
    """Each posted status and when its read after posting was recorded."""
    out = {}
    for r in s["reads"]:
        for line in r["lines"]:
            if line.startswith("Read: "):
                out.setdefault(line[len("Read: "):], r["at"])
    return out


def overdue(wf, rid, now=None):
    """Posted statuses still unread past the trial's maximum detection delay, unless
    posting was stopped after they were posted. Empty when no delay is stated."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None or not d["max_detection_delay"]:
        return []
    now = wf.clock.now if now is None else now
    read, stops = _read_at(s), [x["at"] for x in s["stops"]]
    return [sid for sid, t in sorted(_posted(s).items())
            if sid not in read and not any(x >= t for x in stops)
            and now > t + d["max_detection_delay"]]


def record_read(wf, rid, status_ids, read_by):
    """A person's read after posting, recorded when it is done. Until a posted status's
    read is recorded within the maximum detection delay, or posting is stopped, nothing
    more is posted. A late read is recorded as late, with how long the status waited."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None or not d["max_detection_delay"]:
        raise ValueError("Only a bounded trial with a maximum detection delay records reads "
                         "after posting")
    _person(wf, read_by, "Whoever read it")
    ids = list(status_ids)
    posted, read = _posted(s), _read_at(s)
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Name each status read, once")
    for sid in ids:
        if sid not in posted:
            raise ValueError(f"{sid} was not posted under {rid}")
        if sid in read:
            raise ValueError(f"{sid} has already been read after posting")
    limit = d["max_detection_delay"]
    waits = {sid: wf.clock.now - posted[sid] for sid in ids}
    late = [sid for sid in ids if waits[sid] > limit]
    lines = ([f"Read: {sid}" for sid in ids] +
             [f"Longest wait (min): {max(waits.values())}", f"Limit (min): {limit}"] +
             [f"Late: {sid}, {waits[sid]} min after posting" for sid in late])
    return record_decision(wf, "posting_read", rid, f"Read after posting: {len(ids)} "
                           "statuses" + (f", {len(late)} late" if late else ""),
                           "A read after posting detects; it does not prevent", read_by,
                           lines)


# ----- Reviewing a trial before any renewal ---------------------------------------------

def trial_exceptions(wf, rid):
    """Everything in the trial that went outside its conditions, read from the record,
    each with how it was resolved (empty if it was not)."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None:
        return []
    out, limit = [], d["max_detection_delay"]
    read, stops, over = _read_at(s), [x["at"] for x in s["stops"]], set(overdue(wf, rid))
    for sid, t in sorted(_posted(s).items()):
        if not limit:
            continue
        if sid in read and read[sid] - t > limit:
            out.append({"key": f"late read {sid}", "text": f"read {read[sid] - t} min after "
                        f"posting, past {limit} min", "resolved": "the read was recorded"})
        elif sid not in read:
            stopped = any(x >= t for x in stops)
            out.append({"key": f"unread {sid}", "text": "overdue for its read after posting"
                        if sid in over else "not yet read after posting",
                        "resolved": "posting was stopped" if stopped else ""})
    for x in s["stops"]:
        for line in x["lines"]:
            if line.startswith("Found: "):
                sid = line.split()[1]
                done = (any(sid in w["text"] for w in s["withdrawals"]) and
                        any(sid in c["text"] for c in s["corrections"]))
                out.append({"key": f"unsupported {sid}", "text": "posted and found "
                            "unsupported", "resolved": "withdrawn and corrected" if done
                            else ""})
        out.append({"key": f"stop {x['id']}", "text": x["text"], "resolved": ""})
    for req, why in wf.refused:
        r = wf.requests.get(req)
        if r and r.agent_id == s["agent"] and r.task == POST_TASK and r.submitted_at >= d["at"]:
            out.append({"key": f"refused {req}", "text": why,
                        "resolved": "refused: nothing was posted"})
    return out


def review_trial(wf, rid, reviewed_by, rationale, accepted=None):
    """The owner's recorded review of the trial's performance: what was posted, what was
    read and how long it waited, and every exception. The review is complete only when
    each exception is resolved or explicitly accepted by the owner, with the reason."""
    s = state(wf, rid)
    d = widening_decision(s)
    if d is None or not d["trial_end_week"]:
        raise ValueError("Only a bounded trial is reviewed for renewal")
    if reviewed_by != s["owner"]:
        raise PermissionError("The owner reviews the trial")
    if not [a for a in s["activations"] if a["at"] >= d["at"]]:
        raise ValueError("The trial has not started: nothing to review")
    found = trial_exceptions(wf, rid)
    accepted = {k: _text(v, f"The owner's reason for accepting {k}")
                for k, v in dict(accepted or {}).items()}
    unknown = sorted(set(accepted) - {x["key"] for x in found})
    if unknown:
        raise ValueError("Not an exception in this trial: " + ", ".join(unknown))
    left = [x["key"] for x in found if not x["resolved"] and x["key"] not in accepted]
    if left:
        raise PermissionError("Each exception is resolved or accepted by the owner before "
                              "the review is complete: " + ", ".join(left))
    posted, read = _posted(s), _read_at(s)
    waits = [read[k] - t for k, t in posted.items() if k in read]
    lines = [f"Postings: {len(s['postings'])}", f"Statuses posted: {len(posted)}",
             f"Read after posting: {sum(k in read for k in posted)} of {len(posted)}",
             f"Longest wait before a read (min): {max(waits) if waits else 'none'}",
             f"Exceptions: {len(found)}"]
    lines += [f"Exception: {x['key']}: {x['text']}; " +
              (f"resolved: {x['resolved']}" if x["resolved"] else
               f"accepted by the owner: {accepted[x['key']]}") for x in found]
    return record_decision(wf, "trial_review", rid, f"Trial reviewed: {len(posted)} statuses "
                           f"posted, {len(found)} exceptions",
                           _text(rationale, "The rationale"), reviewed_by, lines)


# ----- When a posted summary is wrong: people answer, the agent does not -----------------

def found_unsupported(wf, rid, status_id, found_by, how):
    """A posted status is found not to be supported by its evidence. The owner and the
    client-communication owner are told. Under a bounded trial the stop agreed in advance
    applies at once: the agent is restricted under its existing stopping rule, which only
    narrows. Without one, the owner decides with stop_posting()."""
    s = state(wf, rid)
    _person(wf, found_by, "Whoever found it")
    if not [p for p in s["postings"] if status_id in p["statuses"]]:
        raise ValueError(f"{status_id} was not posted under {rid}")
    acc = accountability(s)
    who = [f"Tells the client: {acc['tells_client']}", f"Withdraws: {acc['withdraws']}",
           f"Corrects: {acc['corrects']}", f"Decides to stop posting: {acc['decides_stop']}",
           f"Accountable agent: {NO_AGENT}"]
    for person in (s["owner"], s["client_owner"]):
        wf.record("owner_notified", "system", s["agent"], owner=person,
                  about=f"Posted status {status_id} found unsupported ({how})")
    d = widening_decision(s)
    if d and d["stop"] and wf.agents[s["agent"]].status == "active":
        return stop_posting(wf, rid, s["owner"], f"Stop agreed in advance: {d['stop']}",
                            [f"Found: {status_id} by {found_by}: {how}"] + who)
    return None


def stop_posting(wf, rid, decided_by, rationale, lines=()):
    """Only the owner stops posting. It narrows at once, through the status change."""
    s = state(wf, rid)
    if decided_by != s["owner"]:
        raise PermissionError("The agent's owner decides to stop posting")
    d = record_decision(wf, "authority_stop", rid, "Posting stopped; agent restricted",
                        _text(rationale, "The rationale"), decided_by, list(lines))
    mandate_module.change_status(wf, s["agent"], "restricted", decided_by,
                                 f"Authority review {rid}: posting stopped",
                                 evidence=(f"Decision {d.decision_id}",))
    return d


def _named(wf, rid, kind, role, by, text, lines=()):
    s = state(wf, rid)
    if by != accountability(s)[role]:
        raise PermissionError(f"The review names {accountability(s)[role]} for this")
    return record_decision(wf, kind, rid, _text(text, "What was done"),
                           "As the review assigns it", by, list(lines))


def withdraw(wf, rid, status_ids, by):
    return _named(wf, rid, "posting_withdrawn", "withdraws", by,
                  "Withdrawn from the portal: " + ", ".join(status_ids))


def correct(wf, rid, status_ids, by):
    return _named(wf, rid, "posting_corrected", "corrects", by,
                  "Corrected and re-issued through the reviewed route: " + ", ".join(status_ids))


def tell_client(wf, rid, by, text):
    return _named(wf, rid, "client_told", "tells_client", by, text)


# ----- Checking the record ----------------------------------------------------------------

_WIDEN_FIELDS = ("permitted_tasks", "permitted_data", "restricted_tasks", "approvers",
                 "prohibited_tasks", "approval_tasks", "spending_limit")


def audit(wf, agent_id, since=0):
    """A secondary check, reading only. Every way authority widened, or the agent posted,
    without this module's one path: a wider mandate not issued by an activation, or a
    posting with no disclosure on the record. Empty when the record is clean. Since v1.0.6
    a direct widening is refused once the authority rule is in force; the audit still reads
    the record from before the rule, and any record replayed from elsewhere."""
    events, found, prev = list(wf.log), [], None
    for n, e in enumerate(events):
        if e.type == "mandate_issued" and e.subject == agent_id:
            m = Mandate.from_data(e.data)
            if prev is not None and n >= since:
                wider = widening(prev, {k: getattr(m, k) for k in _WIDEN_FIELDS})
                before = events[n - 1].data if n else {}
                ok = (events[n - 1].type == "decision_recorded"
                      and before.get("kind") == "authority_activation"
                      and f"Issues mandate version: {m.version}" in before.get("evidence", []))
                if wider and not ok:
                    found.append(f"version {m.version} widens with no activated review: "
                                 + "; ".join(wider))
            prev = m
    disclosed = {x.get("request_id") for x in wf.disclosures}
    for rid_ in wf.executed:
        r = wf.requests[rid_]
        if r.agent_id == agent_id and r.task == POST_TASK and rid_ not in disclosed:
            found.append(f"{rid_} posted outside the authority check")
    return found


def detection_delay(posted_at, read_at):
    """The longest a posted status waited before a person read it, and which were never
    read. A read after posting detects; it does not prevent."""
    read = {k: t - posted_at for k, t in read_at.items() if t is not None}
    return {"max_minutes": max(read.values()) if read else None,
            "unread": sorted(k for k, t in read_at.items() if t is None)}
