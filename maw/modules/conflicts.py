"""Chapter 10: when humans and agents disagree.

A disagreement between a person and an agent is usually several disagreements at once. The
record holds the two recommendations, each with its evidence, and then each point they
disagree on, by kind: a fact, an assumption, an objective or a risk. Each kind is settled
differently. A fact settles only on a recorded check whose outcome is conclusive; an
inconclusive check, or checks that conflict, leave it unresolved. An assumption is shown
both ways (what the recommendation gives under each), and separately, independent evidence
may show which assumption is better supported; the sensitivity results alone never can.
An objective goes to the person who owns it. A risk records its exposure, who bears it and
who the existing records name as authorized to approve it, and its class decides who may
accept it: a commercial trade-off within the decision owner's authority, a customer
commitment that needs renegotiation or approval by whoever may vary it, or a risk other
people bear. The two recommendations face the same fields and the same check
requirement; nothing here reads which kind of source a recommendation came from.

Every entry is an ordinary recorded decision, so the whole of it replays from the event
record. Nothing here changes an agent's status, mandate or output: a client agent's
recommendation is evidence Kellbrook reads, recorded as received.
"""
from ..core.decisions import record_decision

POINT_KINDS = ("fact", "assumption", "objective", "risk")
SOURCE_KINDS = ("person", "agent")
# C10-02: each risk item is one of three classes. Only the first is within the decision
# owner's authority to accept on their own; the others need a recorded step first.
RISK_CLASSES = ("commercial", "commitment", "others")
NEEDS = {"commercial": "the decision owner's acceptance",
         "commitment": "renegotiation or additional approval",
         "others": "approval by someone with authority for those who bear it"}
HOW = {"commitment": ("renegotiation", "approval"), "others": ("approval",)}
# What a commitment's evidence must be: a recorded variation or renegotiation of that
# very commitment, decided by the person the risk record names (v1.0).
VARIATION_KINDS = ("contract_variation", "renegotiation")
NOT_NAMED = "not named on the record"   # nobody is invented to fill an authority gap
# A check records its outcome. Only a conclusive one can settle a fact: "confirmed" bears
# out the position of the recommendation it supports; "contradicted" shows every recorded
# position wrong (it supports neither); "inconclusive" settles nothing.
CHECK_OUTCOMES = ("confirmed", "contradicted", "inconclusive")
CONCLUSIVE = ("confirmed", "contradicted")
# C10-01: what can never count as evidence about which assumption holds. A recommendation's
# own result under an assumption shows what changes, not which assumption is right.
NOT_INDEPENDENT = ("sensitivity", "model_run", "recommendation")
STANDINGS = ("better supported", "not settled")      # never "proven"
ROLES = ("advice", "decision")
NOBODY = "nobody yet"


def _text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be written down")
    return value.strip()


def _person(wf, person, label):
    if not isinstance(person, str) or person not in wf.people:
        raise ValueError(f"{label} must be a named, known person: {person!r}")
    return person


def _lines(d, key):
    """Every value recorded under a key, in order ("Key: value" evidence lines)."""
    head = key + ": "
    return [x[len(head):] for x in d.evidence if x.startswith(head)]


def _one(d, key, default=""):
    found = _lines(d, key)
    return found[0] if found else default


def _entries(wf, cid):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.subject == cid or d.subject.startswith(cid + "/")]


# ----- Reading the record --------------------------------------------------------------

def state(wf, cid):
    """The disagreement as the record holds it, rebuilt from its decisions."""
    rows = _entries(wf, cid)
    opened = [d for d in rows if d.kind == "disagreement"]
    if not opened:
        raise ValueError(f"No disagreement {cid!r}")
    o = opened[0]
    out = {"id": cid, "question": o.choice, "owner": _one(o, "Decision owner"),
           "adviser": _one(o, "Advice signed by"), "opened_at": o.decided_at,
           "recommendations": {}, "points": {}, "outcomes": [], "handling": None,
           "analysis": None}
    for d in rows:
        part = d.subject.split("/")
        if d.kind == "recommendation":
            out["recommendations"][part[1]] = {
                "id": part[1], "recommends": d.choice, "source": _one(d, "Source"),
                "source_kind": _one(d, "Source kind"), "recorded_by": d.decided_by,
                "evidence": [_evidence_row(x) for x in _lines(d, "Evidence")],
                "decision_id": d.decision_id}
        elif d.kind == "disagreement_point":
            out["points"][part[1]] = {
                "id": part[1], "kind": d.choice, "about": d.rationale,
                "positions": dict(_pair(x) for x in _lines(d, "Position")),
                "values": {k: float(v) for k, v in map(_pair, _lines(d, "Value"))},
                "checks": [], "sensitivity": {}, "evidence": [], "routed_to": "",
                "question": "", "risks": {}, "decided": None}
        elif d.kind in _READERS:
            _READERS[d.kind](out["points"][part[1]], d)
        elif d.kind == "disagreement_outcome":
            out["outcomes"].append(_outcome_row(d))
        elif d.kind in ("disagreement_handling", "disagreement_analysis"):
            out[d.kind.split("_")[1]] = {"choice": _one(d, "Option"), "text": d.choice,
                                         "decided_by": d.decided_by, "at": d.decided_at}
    return out


def _pair(line):
    key, _, value = line.partition(": ")
    return key, value


def _evidence_row(line):
    claim, _, checked = line.rpartition(" | checked by ")
    return {"claim": claim, "checked_by": "" if checked == NOBODY else checked}


def _read_check(p, d):
    p["checks"].append({"checked_by": d.decided_by, "method": _one(d, "Method"),
                        "result": _one(d, "Result"), "supports": _one(d, "Supports"),
                        "party": bool(_lines(d, "Checked by a party")), "at": d.decided_at,
                        "outcome": _one(d, "Outcome")})


def _read_sensitivity(p, d):
    p["sensitivity"].update(dict(_pair(x) for x in _lines(d, "Under")))
    p["sensitivity_by"] = d.decided_by


def _read_evidence(p, d):
    p["evidence"].append({"kind": _one(d, "Kind"), "source": _one(d, "Source"),
                          "finding": d.choice, "favors": _one(d, "Favors"),
                          "checked_by": d.decided_by})


def _read_route(p, d):
    p["routed_to"], p["question"] = _one(d, "Owner"), d.choice


def _read_risk(p, d):
    item = _one(d, "Item")
    p["risks"][item] = {"id": item, "exposure": d.choice, "borne_by": _one(d, "Borne by"),
                        "class": _one(d, "Class"), "needs": NEEDS[_one(d, "Class")],
                        "authorized": "" if _one(d, "Authorized") in ("", NOT_NAMED)
                        else _one(d, "Authorized"), "commitment": _one(d, "Commitment"),
                        "approvals": [], "accepted": None}


def _read_approval(p, d):
    p["risks"][_one(d, "Item")]["approvals"].append(
        {"how": _one(d, "How"), "by": d.decided_by, "basis": d.choice, "id": d.decision_id,
         "item": _one(d, "Item"), "evidence": _lines(d, "Evidence record")})


def _read_acceptance(p, d):
    p["risks"][_one(d, "Item")]["accepted"] = {"by": d.decided_by, "id": d.decision_id}


def _read_decided(p, d):
    p["decided"] = {"by": d.decided_by, "choice": d.choice, "id": d.decision_id}


_READERS = {"point_check": _read_check, "point_sensitivity": _read_sensitivity,
            "point_evidence": _read_evidence, "point_routed": _read_route,
            "risk_item": _read_risk, "risk_approval": _read_approval,
            "risk_acceptance": _read_acceptance, "point_decided": _read_decided}


def _outcome_row(d):
    return {"id": d.decision_id, "role": _one(d, "Role"), "by": d.decided_by,
            "choice": d.choice, "rationale": d.rationale, "at": d.decided_at,
            "not_prevailing": _lines(d, "Did not prevail"),
            "against": _lines(d, "Where the evidence went against it"),
            "reopen": _lines(d, "Reopen if"), "lines": list(d.evidence)}


def _point(wf, cid, pid, kind=None):
    s = state(wf, cid)
    if pid not in s["points"]:
        raise ValueError(f"No point {pid!r} in {cid}")
    p = s["points"][pid]
    if kind and p["kind"] != kind:
        raise ValueError(f"{pid} is a {p['kind']} point, not a {kind} point")
    return s, p


# ----- Writing the record --------------------------------------------------------------

def open_disagreement(wf, cid, question, decision_owner, adviser, opened_by):
    """A disagreement that matters gets its own record. The decision owner must be a named
    person and may be outside the firm; the adviser signs the firm's advice."""
    if any(d.subject == cid for d in wf.decisions.values()):
        raise ValueError(f"Already recorded: {cid}")
    for who, label in ((decision_owner, "The decision owner"), (adviser, "The adviser"),
                       (opened_by, "Whoever opens the record")):
        _person(wf, who, label)
    return record_decision(wf, "disagreement", cid, _text(question, "The question"),
                           "Two recommendations disagree; the record takes them apart",
                           opened_by, [f"Decision owner: {decision_owner}",
                                       f"Advice signed by: {adviser}"])


def record_recommendation(wf, cid, rec_id, source, source_kind, recommends, evidence,
                          recorded_by):
    """One recommendation, recorded as received, in its own words, with its evidence. The
    same fields for every source: each evidence item says who has checked it, if anyone."""
    s = state(wf, cid)
    if rec_id in s["recommendations"] or "/" in rec_id:
        raise ValueError(f"Not a new recommendation id: {rec_id!r}")
    if source_kind not in SOURCE_KINDS:
        raise ValueError(f"A source is a person or an agent, not {source_kind!r}")
    known = wf.people if source_kind == "person" else wf.agents
    if source not in known:
        raise ValueError(f"Unknown {source_kind}: {source!r}")
    _person(wf, recorded_by, "Whoever records it")
    if isinstance(evidence, (str, dict)) or not evidence:
        raise ValueError("A recommendation names the evidence it rests on")
    rows = []
    for claim, checked_by in evidence:
        if checked_by:
            _person(wf, checked_by, "A checker")
        rows.append(f"Evidence: {_text(claim, 'Evidence')} | checked by {checked_by or NOBODY}")
    return record_decision(wf, "recommendation", f"{cid}/{rec_id}",
                           _text(recommends, "The recommendation"), "As received",
                           recorded_by, [f"Source: {source}", f"Source kind: {source_kind}"]
                           + rows)


def add_point(wf, cid, pid, kind, about, positions, recorded_by, values=None):
    """One point of disagreement, by kind, with each recommendation's position on it.
    Every recommendation states a position: the same requirement for each."""
    s = state(wf, cid)
    if kind not in POINT_KINDS:
        raise ValueError(f"A point is a fact, an assumption, an objective or a risk: {kind!r}")
    if pid in s["points"] or "/" in pid:
        raise ValueError(f"Not a new point id: {pid!r}")
    if set(positions) != set(s["recommendations"]) or len(positions) < 2:
        raise ValueError("Each recommendation states its position on the point")
    _person(wf, recorded_by, "Whoever records it")
    lines = [f"Position: {r}: {_text(positions[r], 'A position')}" for r in sorted(positions)]
    if values:
        if kind != "assumption" or set(values) != set(positions):
            raise ValueError("Values belong to an assumption, one for each recommendation")
        lines += [f"Value: {r}: {float(values[r])}" for r in sorted(values)]
    return record_decision(wf, "disagreement_point", f"{cid}/{pid}", kind,
                           _text(about, "What the point is about"), recorded_by, lines)


def check_fact(wf, cid, pid, checked_by, method, result, supports, outcome):
    """The only way a fact settles: a check, recorded by a named person, with its method,
    result and outcome. A recorded check is not yet a settled fact: only a conclusive
    outcome counts, and an inconclusive check settles nothing. A check by a party to the
    disagreement is allowed and is said so."""
    s, p = _point(wf, cid, pid, "fact")
    _person(wf, checked_by, "The checker")
    if supports not in set(s["recommendations"]) | {"neither"}:
        raise ValueError(f"A check supports a recommendation or neither, not {supports!r}")
    if outcome not in CHECK_OUTCOMES:
        raise ValueError(f"A check is confirmed, contradicted or inconclusive: {outcome!r}")
    if (outcome == "confirmed") != (supports != "neither"):
        raise ValueError("A confirmed check supports one recommendation; a contradicted or "
                         "inconclusive check supports neither")
    lines = [f"Method: {_text(method, 'The method')}", f"Result: {_text(result, 'The result')}",
             f"Supports: {supports}", f"Outcome: {outcome}"]
    parties = {r["source"] for r in s["recommendations"].values()}
    if checked_by in parties:
        lines.append(f"Checked by a party: {checked_by}")
    return record_decision(wf, "point_check", f"{cid}/{pid}", f"Checked: {result}",
                           "A fact is settled by checking, not by trust in either source",
                           checked_by, lines)


def run_sensitivity(wf, cid, pid, results, run_by):
    """What the recommendation gives under each assumption. It shows what changes if the
    assumption changes; it is never evidence of which assumption holds (C10-01)."""
    s, p = _point(wf, cid, pid, "assumption")
    if set(results) != set(p["positions"]):
        raise ValueError("Run the decision under every assumption on the point")
    _person(wf, run_by, "Whoever runs it")
    return record_decision(wf, "point_sensitivity", f"{cid}/{pid}",
                           "Result under each assumption",
                           "Shows what changes, not which assumption holds", run_by,
                           [f"Under: {r}: {_text(results[r], 'A result')}" for r in sorted(results)])


def add_assumption_evidence(wf, cid, pid, kind, source, finding, checked_by, value=None,
                            favors=None):
    """Independent evidence about which assumption is better supported, checked by a named
    person. Where the point holds a value for each assumption, the evidence favors the
    nearer one; a tie favors neither."""
    s, p = _point(wf, cid, pid, "assumption")
    kind = _text(kind, "The kind of evidence")
    sens = {d.decision_id for d in _entries(wf, cid) if d.kind == "point_sensitivity"}
    if kind in NOT_INDEPENDENT or source in sens:
        raise ValueError("A recommendation's own results are not evidence of which "
                         "assumption holds")
    _person(wf, checked_by, "The checker")
    if value is not None and p["values"]:
        gap = {r: abs(float(value) - v) for r, v in p["values"].items()}
        near = sorted(gap, key=lambda r: (gap[r], r))
        favors = near[0] if gap[near[0]] < gap[near[1]] else ""
    elif favors not in set(p["positions"]) | {"", None}:
        raise ValueError(f"Evidence favors an assumption on the point, not {favors!r}")
    lines = [f"Kind: {kind}", f"Source: {_text(source, 'The source')}",
             f"Favors: {favors or ''}"]
    if value is not None:
        lines.append(f"Value: {value}")
    return record_decision(wf, "point_evidence", f"{cid}/{pid}", _text(finding, "The finding"),
                           "Independent of either recommendation's own results", checked_by,
                           lines)


# LISTING 10.1 START
def assumption_standing(point):
    """Sensitivity shows what the recommendation gives under each assumption; it
    never shows which assumption holds. Only checked, independent evidence can mark
    one better supported, and nothing here marks one settled beyond that. Counting
    items is a simplification for this laboratory: the same source or the same data
    counts once, but one highly reliable observation can outweigh several weak ones.
    The manager weighs reliability, not the tally."""
    out = {"results": dict(point["sensitivity"]), "for": {}, "supported": None,
           "standing": "not settled", "repeats": []}
    seen = set()
    for item in point["evidence"]:          # sensitivity results are never in this list
        if not (item["checked_by"] and item["favors"]):
            continue
        keys = {("source", item["source"]), ("data", item["kind"])}
        if keys & seen:                     # recorded twice: it counts once
            out["repeats"].append(item["source"])
            continue
        seen |= keys
        out["for"][item["favors"]] = out["for"].get(item["favors"], 0) + 1
    ranked = sorted(out["for"].items(), key=lambda kv: (-kv[1], kv[0]))
    if ranked and (len(ranked) == 1 or ranked[0][1] > ranked[1][1]):
        out["supported"], out["standing"] = ranked[0][0], "better supported"
    return out
# LISTING 10.1 END


def route(wf, cid, pid, owner, question, routed_by):
    """An objective or a risk goes to the person who owns it, with the trade-off stated.
    Evidence cannot settle it; that person decides."""
    s, p = _point(wf, cid, pid)
    if p["kind"] not in ("objective", "risk"):
        raise ValueError("Only objectives and risks are routed; facts and assumptions "
                         "are settled by evidence")
    _person(wf, owner, "The owner")
    _person(wf, routed_by, "Whoever routes it")
    return record_decision(wf, "point_routed", f"{cid}/{pid}", _text(question, "The question"),
                           f"The {p['kind']} is {owner}'s to decide", routed_by,
                           [f"Owner: {owner}"])


def record_risk(wf, cid, pid, item_id, exposure, borne_by, risk_class, recorded_by,
                authorized=None, commitment=None):
    """One risk item: what could go wrong, who would bear it, its class, and who may approve
    or renegotiate it, as the existing records name them (for a commitment, whoever may
    vary it). A commercial trade-off is the decision owner's. A commitment or a risk others
    bear needs another party's authority, so the decision owner is never named for it; if
    the records name nobody, the item says so and stays unapproved."""
    s, p = _point(wf, cid, pid, "risk")
    if risk_class not in RISK_CLASSES:
        raise ValueError(f"A risk is commercial, a commitment or borne by others: {risk_class!r}")
    if item_id in p["risks"]:
        raise ValueError(f"Already recorded: {item_id}")
    _person(wf, recorded_by, "Whoever records it")
    if risk_class == "commercial":
        if authorized not in (None, s["owner"]):
            raise ValueError("A commercial trade-off is the decision owner's to accept")
        authorized = s["owner"]
    elif authorized is not None:
        _person(wf, authorized, "The authorized approver")
        if authorized in (s["owner"], p["routed_to"]):
            raise PermissionError("This risk needs another party's authority: the decision "
                                  "owner cannot be named to approve it")
    return record_decision(wf, "risk_item", f"{cid}/{pid}", _text(exposure, "The exposure"),
                           f"Needs {NEEDS[risk_class]}", recorded_by,
                           [f"Item: {item_id}", f"Borne by: {_text(borne_by, 'Who bears it')}",
                            f"Class: {risk_class}", f"Authorized: {authorized or NOT_NAMED}"]
                           + ([f"Commitment: {_text(commitment, 'The commitment')}"]
                              if commitment and risk_class == "commitment" else []))


def approve_risk(wf, cid, pid, item_id, approved_by, how, basis, evidence=()):
    """The recorded step a commitment or a risk others bear needs before anyone accepts it.
    It is bound to this one risk item and may be given only by the person its risk record
    names as authorized: never by the decision owner or an unrelated person, and by nobody
    if the record names no one. For a commitment, a bare approval is refused: it must cite
    recorded evidence, signed by that person, of the renegotiation or variation."""
    s, p = _point(wf, cid, pid, "risk")
    item = p["risks"].get(item_id)
    if item is None:
        raise ValueError(f"No risk item {item_id!r}")
    if item["class"] == "commercial":
        raise ValueError("A commercial trade-off is the decision owner's to accept")
    if how not in HOW[item["class"]]:
        raise ValueError(f"A {item['class']} risk needs {NEEDS[item['class']]}")
    _person(wf, approved_by, "The approver")
    if approved_by in (s["owner"], p["routed_to"]):
        raise PermissionError("The decision owner cannot approve a risk outside their authority")
    if not item["authorized"]:
        raise PermissionError(f"The record names no one authorized to approve {item_id}; "
                              "it stays unapproved")
    if approved_by != item["authorized"]:
        raise PermissionError(f"Only {item['authorized']}, named on the risk record, may "
                              f"approve {item_id}")
    if isinstance(evidence, str):
        raise ValueError("Evidence is a list of recorded decision ids")
    for ref in evidence:
        d = wf.decisions.get(ref)
        if d is None or d.decided_by != approved_by or d.subject.split("/")[0] == cid \
                or d.kind in ("risk_approval", "risk_acceptance"):
            raise ValueError(f"Not a recorded decision by {approved_by} outside this "
                             f"disagreement: {ref!r}")
    if item["class"] == "commitment" and not evidence:
        raise ValueError(f"{item_id} is a contractual commitment: cite the recorded "
                         "renegotiation or variation, not a bare approval")
    if item["class"] == "commitment":
        if not item["commitment"]:
            raise PermissionError(f"The record does not say which commitment {item_id} "
                                  "covers, so no variation can be matched to it")
        for ref in evidence:
            if not _varies(wf, item, ref):
                raise ValueError(f"{ref!r} is not a recorded variation or renegotiation of "
                                 f"{item['commitment']!r} decided by {approved_by}")
    return record_decision(wf, "risk_approval", f"{cid}/{pid}", _text(basis, "The basis"),
                           f"Recorded {how}", approved_by,
                           [f"Item: {item_id}", f"How: {how}",
                            f"Authorized: {item['authorized']}"]
                           + [f"Evidence record: {ref}" for ref in evidence])


def _varies(wf, item, ref):
    """Whether a cited record is evidence for this commitment: a recorded variation or
    renegotiation, of the commitment the risk record names, decided by its named approver."""
    d = wf.decisions.get(ref)
    return bool(d and item["commitment"] and d.kind in VARIATION_KINDS
                and d.subject == item["commitment"] and d.decided_by == item["authorized"])


def _valid_approvals(wf, item):
    """The approvals that count for one risk item: recorded for that item, by the person its
    record names as authorized, and, for a commitment, citing evidence that still checks
    against the record: a variation of that commitment by that person."""
    return [a for a in item["approvals"] if item["authorized"] and a["item"] == item["id"]
            and a["by"] == item["authorized"]
            and (item["class"] != "commitment"
                 or (a["evidence"] and all(_varies(wf, item, r) for r in a["evidence"])))]


# LISTING 10.2 START
def accept_risk(wf, cid, pid, item_id, decided_by, rationale):
    """The decision owner may accept a commercial trade-off within their authority.
    A customer commitment, or a risk other people bear, first needs an approval of
    that item by the person its risk record names as authorized; for a commitment
    it cites the recorded renegotiation. Deciding is not the same as carrying."""
    s, p = _point(wf, cid, pid, "risk")
    if not p["routed_to"] or decided_by != p["routed_to"]:
        raise PermissionError("Only the person the risk was routed to decides on it")
    item = p["risks"].get(item_id)
    if item is None:
        raise ValueError(f"No risk item {item_id!r}")
    if item["class"] == "commercial" and decided_by != item["authorized"]:
        raise PermissionError("Only the decision owner accepts a commercial trade-off")
    valid = _valid_approvals(wf, item)      # this item's, by its named approver only
    if item["class"] != "commercial" and not valid:
        raise PermissionError(f"{item_id} is a {item['class']} risk: it needs "
                              f"{item['needs']} before anyone accepts it")
    rests = [f"Rests on: {a['id']} ({a['how']}, {a['by']})" for a in valid]
    return record_decision(wf, "risk_acceptance", f"{cid}/{pid}", f"Accept {item_id}",
                           _text(rationale, "The rationale"), decided_by,
                           [f"Item: {item_id}"] + rests)
# LISTING 10.2 END


def decide_point(wf, cid, pid, decided_by, choice, rationale):
    """The owner decides an objective. A fact is never settled by a decision, and an
    assumption is settled, as far as it can be, only by evidence."""
    s, p = _point(wf, cid, pid)
    if p["kind"] == "fact":
        raise ValueError("A fact is settled by a recorded check, not by a decision")
    if p["kind"] == "assumption":
        raise ValueError("An assumption is weighed by independent evidence, not decided")
    if p["kind"] == "risk":
        raise ValueError("A risk is decided item by item: accept_risk")
    if not p["routed_to"] or decided_by != p["routed_to"]:
        raise PermissionError("Only the objective's owner decides it")
    return record_decision(wf, "point_decided", f"{cid}/{pid}", _text(choice, "The decision"),
                           _text(rationale, "The rationale"), decided_by)


# ----- Standing of each point, and the advice -------------------------------------------

def standing(point, wf=None):
    """Where a point stands, from the record alone. Keyed by recommendation, never by the
    kind of source it came from (C10-03)."""
    kind = point["kind"]
    if kind == "fact":
        # Settled only when every conclusive check agrees; inconclusive checks add nothing.
        checks = point["checks"]
        conclusive = [c for c in checks if c["outcome"] in CONCLUSIVE]
        # v1.0: the checks must agree on the finding itself, not only on its outcome.
        settled = len({(c["outcome"], c["supports"], " ".join(c["result"].split()).lower())
                       for c in conclusive}) == 1
        c = conclusive[-1] if settled else (checks[-1] if checks else None)
        status = ("settled" if settled else "conflicting checks" if conclusive
                  else "inconclusive" if checks else "not checked")
        return {"kind": kind, "settled": settled, "status": status,
                "result": c["result"] if settled else status,
                "supports": c["supports"] if settled else None,
                "outcome": c["outcome"] if c else "", "checks": len(checks),
                "checked_by": c["checked_by"] if c else "", "party": bool(c and c["party"])}
    if kind == "assumption":
        return dict(assumption_standing(point), kind=kind)
    if kind == "objective":
        return {"kind": kind, "owner": point["routed_to"], "question": point["question"],
                "decided": point["decided"], "open": point["decided"] is None}
    items = {}
    for i, r in sorted(point["risks"].items()):
        valid = _valid_approvals(wf, r) if wf else []
        items[i] = {"class": r["class"], "exposure": r["exposure"], "borne_by": r["borne_by"],
                    "needs": r["needs"], "authorized": r["authorized"],
                    "approved": bool(valid),
                    "may_accept": r["class"] == "commercial" or bool(valid),
                    "accepted": r["accepted"] is not None}
    return {"kind": kind, "owner": point["routed_to"], "question": point["question"],
            "items": items}


def authority_text(r):
    """Who may approve a risk item, in plain words (nothing for a commercial trade-off)."""
    if r["class"] == "commercial":
        return ""
    if r["authorized"]:
        return f"; authorized to approve: {r['authorized']}"
    return "; the record names no one authorized to approve it, so it stays unapproved"


def assess(wf, cid):
    s = state(wf, cid)
    return {pid: standing(p, wf) for pid, p in sorted(s["points"].items())}


def point_lines(wf, cid):
    """Each point in plain words, as the advice sets it out."""
    s, out = state(wf, cid), []
    for pid, p in sorted(s["points"].items()):
        st = standing(p, wf)
        head = f"{p['kind'].capitalize()}, {p['about']}"
        if p["kind"] == "fact":
            who = st["checked_by"] + (" (a party to the disagreement)" if st["party"] else "")
            if st["settled"]:
                out.append(f"{head}: checked by {who}, {st['outcome']}: {st['result']}")
            elif st["checks"]:
                out.append(f"{head}: checked by {who}, {st['status']}; not settled")
            else:
                out.append(f"{head}: not checked; not settled")
        elif p["kind"] == "assumption":
            runs = "; ".join(f"under {r}, {v}" for r, v in sorted(st["results"].items()))
            count = ", ".join(f"{n} for {r}" for r, n in sorted(st["for"].items())) or "none"
            verdict = (f"{st['supported']} {st['standing']}, not proven" if st["supported"]
                       else st["standing"])
            out.append(f"{head}: {runs or 'not run'}. Independent evidence: {count}: {verdict}")
        else:
            out.append(f"{head}: for {st['owner'] or 'nobody yet'} to decide: "
                       f"{st['question'] or 'not routed'}")
            for i, r in st.get("items", {}).items():
                out.append(f"Risk {i} ({r['class']}): {r['exposure']}; borne by {r['borne_by']}; "
                           f"needs {r['needs']}" + authority_text(r) + ("" if r["may_accept"] else
                                                     "; not to be accepted before then"))
    return out


def record_choice(wf, cid, which, option, text, rationale, decided_by, evidence=()):
    """How the disagreement is handled, or who does the analysis: an ordinary decision
    with its cost in the evidence."""
    if which not in ("handling", "analysis"):
        raise ValueError(f"Not a choice on the record: {which!r}")
    state(wf, cid)
    return record_decision(wf, f"disagreement_{which}", cid, _text(text, "The choice"),
                           _text(rationale, "The rationale"), decided_by,
                           [f"Option: {option}"] + [_text(x, "Evidence") for x in evidence])


def record_outcome(wf, cid, role, decided_by, choice, rationale, not_prevailing, reopen,
                   lines=None):
    """The decision record: a named person, the rationale, each view that did not prevail
    in its own words with where the evidence went against it, and what would reopen it.
    Advice is signed by the adviser; the decision belongs to the decision owner."""
    s = state(wf, cid)
    if role not in ROLES:
        raise ValueError(f"An outcome is advice or a decision, not {role!r}")
    must = s["adviser"] if role == "advice" else s["owner"]
    _person(wf, decided_by, "Whoever signs it")
    if decided_by != must:
        raise PermissionError(f"The {role} is signed by {must}, not {decided_by}")
    if isinstance(reopen, str) or not reopen:
        raise ValueError("Say what new evidence or event would reopen it")
    rows = [f"Role: {role}"] + list(point_lines(wf, cid) if lines is None else lines)
    for rec, against in sorted(dict(not_prevailing).items()):
        if rec not in s["recommendations"]:
            raise ValueError(f"No recommendation {rec!r}")
        r = s["recommendations"][rec]
        rows.append(f"Did not prevail: {rec} ({r['source']}), in its own words: "
                    f"\"{r['recommends']}\"")
        rows.append(f"Where the evidence went against it: {rec}: "
                    f"{_text(against, 'Where the evidence went against it')}")
    if not not_prevailing:
        rows.append("Did not prevail: none; no recommendation was preferred")
    rows += [f"Reopen if: {_text(x, 'A reopening condition')}" for x in reopen]
    return record_decision(wf, "disagreement_outcome", cid, _text(choice, "The decision"),
                           _text(rationale, "The rationale"), decided_by, rows)


# ----- The client's agent --------------------------------------------------------------

CHANGES_AGENT = ("mandate_issued", "agent_status_changed", "owner_assigned", "kind_changed",
                 "approval_granted", "approvals_revoked")


def changes_to(wf, agent_id, since=0):
    """Every event from position `since` in the record that changed the agent: its
    mandate, status, owner, kind or approvals. Its own runs are not changes."""
    out = []
    for e in list(wf.log)[since:]:
        if e.type in CHANGES_AGENT and (e.subject == agent_id or
                                        e.data.get("agent_id") == agent_id):
            out.append((e.seq, e.type, e.actor))
    return out


def is_client_agent(wf, agent_id):
    """On the register as the client's: Kellbrook reads its output and owns none of it."""
    a = wf.agents.get(agent_id)
    return bool(a) and a.origin != "kellbrook"


# ----- Capacity: disagreement work kept apart from the ordinary week (C10-04) ----------

def note_for(cid):
    """Every minute of disagreement work carries this note, so it is counted once."""
    return f"disagreement {cid}: "


def disagreement_work(wf, cid, lo, hi):
    """Disagreement work in a window, by person (human minutes) and by agent (requests the
    agent carried out for it, not minutes)."""
    people, agents = {}, {}
    for e in wf.log:
        d = e.data
        if e.type != "effort_logged" or not (lo <= d["at"] < hi) or \
                not d["note"].startswith(note_for(cid)):
            continue
        people[d["person_id"]] = people.get(d["person_id"], 0) + d["minutes"]
        r = wf.requests.get(e.subject)
        if r is not None and e.subject in wf.executed:
            agents.setdefault(r.agent_id, set()).add(e.subject)
    return {"people": dict(sorted(people.items())),
            "agents": {a: len(ids) for a, ids in sorted(agents.items())}}


def load(wf, person, lo, hi, cid):
    """One person's measured minutes against any agent in a window, split into the
    disagreement work and everything else. Each minute is in exactly one part."""
    rows = [e for e in wf.efforts if e.person_id == person and e.agent_id and lo <= e.at < hi]
    d = sum(e.minutes for e in rows if e.note.startswith(note_for(cid)))
    total = sum(e.minutes for e in rows)
    return {"total": total, "disagreement": d, "ordinary": total - d}


def available(wf, team, planned, week):
    """Capacity the team can count on in a week: the plan, plus additional time only once
    a request for it has been answered yes by its owner. A request is never capacity."""
    extra = 0
    answers = {x[len("Closes "):]: d for d in wf.decisions.values()
               if d.kind == "request_answer" for x in d.evidence if x.startswith("Closes ")}
    for d in wf.decisions.values():
        if d.kind != "request" or d.decision_id not in answers:
            continue
        a = answers[d.decision_id]
        if not a.choice.startswith("Approved"):
            continue
        for x in a.evidence:
            m = x.split()
            if len(m) == 8 and m[1].startswith("+") and m[2:5] == ["min", "a", "week"] \
                    and m[5:7] == ["from", "Week"] and int(m[7]) <= week:
                extra += int(m[1])
    return {"planned": sum(planned[p] for p in team), "approved_extra": extra,
            "available": sum(planned[p] for p in team) + extra}
