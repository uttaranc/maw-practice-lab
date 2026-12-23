"""Chapter 12 exercise: trust, authority and accountability.

Run from the repository folder:
    python -m exercises.ch12_authority
or choose without prompts:
    python -m exercises.ch12_authority --decision widen_with_conditions --evidence new_responsibility

It is Monday of Week 42. Edmund asks for Plumbline to post its weekly summary straight to
Harrowmere's portal before the quarter-end steering group, and the platform team says the
connector could be switched on in a setting. You make Frances's two decisions: what to do
with Plumbline's authority, and on what evidence. All people, agents, clients and figures
are fictional. Educational code, not production software.
"""
import argparse

from maw.sim import kellbrook_ch12 as ch12

DECISION = dict(ch12.DECISION_OPTIONS)
EVIDENCE = dict(ch12.EVIDENCE_OPTIONS)


def ask(label, options):
    print(f"\n{label}")
    keys = list(options)
    for n, key in enumerate(keys, start=1):
        print(f"  {n}. {key}: {options[key]}")
    while True:
        answer = input("Your choice (number): ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(keys):
            return keys[int(answer) - 1]
        print("Please type one of the numbers shown.")


def _h(minutes):
    if minutes is None:
        return "-"
    h, m = divmod(minutes, 60)
    return f"{h}h {m:02d}m"


def opening_lines():
    return [f"The new responsibility: {ch12.RESPONSIBILITY}",
            f"What is different: {ch12.DIFFERENCE}",
            f"Steering group: {ch12.describe(ch12.STEERING_AT)}",
            "The platform team: the portal connector could be switched on in a setting. A "
            "setting is not authority."]


def capacity_lines(c):
    lines = [c["label"] + ". Minutes a week of work on the agents; each window is Monday "
             "00:00 to the next Monday 00:00."]
    lines.append("   Person     Plan  Ch11 est  " + "  ".join(f"W{w}" for w in ch12.WEEKS))
    for p in ("hana", "teodor", ch12.ANALYST):
        est = c["estimate_ch11"].get(p)
        plan = c["planned"].get(p, "-") if p != ch12.ANALYST else 105
        lines.append(f"   {p:<9} {plan:>5}  {est:>8}  " + "  ".join(
            f"{c['rows'][p][w]:>3}" for w in ch12.WEEKS))
    lines.append("   Hana+Teodor  735       751  " + "  ".join(
        f"{c['team'][w]:>3}" for w in ch12.WEEKS))
    i = c["intervention"]
    lines.append("   Chapter 11's intervention condition, read on Weeks 39 to 41: " + (
        ", ".join(f"Week {w} {n}" for w, n in i["over_estimate"].items()) or "not met") +
        f"; agent work after 18:00: {i['evenings']}")
    for w, causes in c["causes"].items():
        lines += [f"      Week {w}: {x}" for x in causes]
    lines.append("   Development time that is not agent work (practice brief review, "
                 "reading reports): " + "; ".join(
                     f"{p} " + ", ".join(f"W{w} {n}" for w, n in d.items() if n)
                     for p, d in c["development_not_agent_work"].items()))
    return lines


def outcome_lines(o):
    lines = ["Evidence on the record (counts for the new responsibility?):"]
    for e in o["evidence"]:
        lines.append(f"   {e['id']} [{e['category']}, supports {e['supports']}] "
                     f"{'counts' if e['counts'] else 'does not count: ' + e['why']}")
        lines.append(f"      {e['claim']}")
    lines.append("Reasons, recorded and never counted as evidence:")
    lines += [f"   {r['kind']}: {r['text']}" for r in o["reasons"]]
    lines.append("Decisions on the authority:")
    for d in o["decisions"]:
        lines.append(f"   {d['id']} {d['choice']}, by {d['by']}: {d['text']}")
    if o["refused"]:
        lines.append(f"   Refused on the record: {o['refused']}")
    t = o["trial"]
    if t["shadow"]:
        lines.append("Shadow trial (nothing reached the client):")
        for w, r in sorted(t["shadow"].items()):
            lines.append(f"   summary for Week {w}: {r['would_post']} would have been posted "
                         f"unread; Hana's read covered {r['read_first']}, found "
                         f"{len(r['caught'])}" + (f" ({', '.join(r['caught'])})" if r["caught"] else "")
                         + f"; {r['never_read']} read by "
                         "nobody")
    d = t["decision"]
    if d:
        lines.append(f"Authorized: {', '.join(d['workstreams'])}" + (
            f"; excluded {', '.join(d['excluded'])}; max detection delay "
            f"{_h(d['max_detection_delay'])}; trial ends Week {d['trial_end_week']}"
            if d["trial_end_week"] else "; no conditions"))
    for x in t["postings"]:
        lines.append(f"   Posted {x['posted_at']}: {x['workstream']}, {x['statuses']} statuses; "
                     f"longest wait before a person read one {_h(x['max_detection_delay'])}"
                     + (f"; never read {len(x['unread'])}" if x["unread"] else "") +
                     (f"; wrong {x['wrong']}" if x["wrong"] else ""))
    caught = ", ".join(f"{sid} (summary for Week {w})" for w, sid in t["caught_before_client"])
    lines.append(f"Caught by Hana's read before the client: {caught or 'none'}; wrong "
                 f"statuses that reached the client: {t['reached_client_wrong'] or 'none'}")
    for sid, x in t["exposure"].items():
        lines.append(f"   {sid}: posted {x['posted']}, withdrawn {x['withdrawn']}: "
                     f"{_h(x['minutes'])} in front of the client")
    lines += [f"Stop: {x}" for x in t["stops"]]
    a = o["accountability"]
    lines.append(f"If a posted summary is wrong: {a['tells_client']} tells Maud; "
                 f"{a['withdraws']} withdraws it; {a['corrects']} corrects it; "
                 f"{a['decides_stop']} decides to stop posting. Accountable agent: "
                 f"{a['accountable_agent']}")
    if o["counterfactual"]:
        cf = o["counterfactual"]
        lines.append(cf["label"] + ":")
        lines.append(f"   {cf['posted_unread']} statuses posted unread in three weeks, "
                     f"{cf['steering_pack_unread']} of them steering-pack milestones; wrong "
                     f"statuses reaching the client {cf['wrong_reaching_client']}, each for "
                     f"{_h(cf['exposure_minutes_each'])} ({cf['assumes']}); Hana's read saved "
                     f"{cf['hana_minutes_saved']} min")
    lines.append(f"What this choice costs and leaves: {o['consequence']}")
    lines.append(f"Plumbline: {o['statuses']['plumbline']}, mandate version "
                 f"{o['mandate_versions']['plumbline']}; Gleaner: {o['statuses']['gleaner']}, "
                 f"version {o['mandate_versions']['gleaner']}; changes to Harrowmere's "
                 f"planning agent: {len(o['client_agent_changes'])}")
    return lines


def options_lines(rows):
    lines = ["   Decision               Evidence              Recorded               Posted  "
             "Wrong to client  Exposure  Hana W43-45"]
    for r in rows:
        exp = ", ".join(_h(x["minutes"]) for x in r["exposure"].values()) or "-"
        if r["counterfactual"]:
            exp = "refused; counterfactual " + _h(r["counterfactual"]["exposure_minutes_each"])
        lines.append(f"   {r['decision']:<22} {r['evidence']:<21} {r['recorded'][-1]:<22} "
                     f"{r['posted_statuses']:>6}  {len(r['wrong_reaching_client']):>15}  "
                     f"{exp:<9} {r['hana'][43]}/{r['hana'][44]}/{r['hana'][45]}")
    lines.append("   What each decision costs and leaves (any evidence):")
    seen = []
    for r in rows:
        if r["decision"] not in seen:
            seen.append(r["decision"])
            lines.append(f"      {r['decision']}: {r['consequence']}")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--decision", choices=list(DECISION))
    parser.add_argument("--evidence", choices=list(EVIDENCE))
    args = parser.parse_args(argv)
    print("\n1. Week 42, Monday: the request")
    for line in opening_lines():
        print("   " + line)
    decision = args.decision or ask("What do you do with Plumbline's authority?", DECISION)
    evidence = args.evidence or ask("On what evidence?", EVIDENCE)
    o = ch12.outcome({"decision": decision, "evidence": evidence})
    print("\n2. Weeks 37 to 45, measured")
    for line in capacity_lines(o["capacity"]):
        print("   " + line)
    print(f"\n3. Your decisions: {decision}; {evidence}")
    print(f"\n4. What happened, to {ch12.describe(ch12.END)}")
    for line in outcome_lines(o):
        print("   " + line)
    print("\n5. Every option, side by side")
    for line in options_lines(ch12.options()):
        print(line)
    print("\nFrances chose: widen with conditions, on evidence for the new responsibility. "
          "Compare what each option cost and what it left open.")


if __name__ == "__main__":
    main()
