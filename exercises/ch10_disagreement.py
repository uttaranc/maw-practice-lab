"""Chapter 10 exercise: when humans and agents disagree.

Run from the repository folder:
    python -m exercises.ch10_disagreement
or choose without prompts:
    python -m exercises.ch10_disagreement --handling take_apart --analysis gleaner_then_teodor

It is 14:00 on Wednesday of Week 35. Harrowmere's planning agent recommends closing Depot 7
and moving its volume to Depot 4. Maud wants Kellbrook's view before her steering group.
Teodor, summarizing it, has written: "I don't think this is right." You make Frances's two
decisions: how the disagreement reaches Maud, and who does the work. All people, agents,
clients and figures are fictional. Educational code, not production software.
"""
import argparse

from maw.core.clock import describe
from maw.modules import review
from maw.sim import kellbrook_ch10 as ch10

HANDLING = {
    "pass_agent": "pass on the planning agent's recommendation as it stands",
    "back_person": "back Teodor: advise against the closure, on his case",
    "send_both": "send Maud both recommendations, unresolved",
    "take_apart": "take the disagreement apart: fact, assumption, objective, risk",
}
ANALYSIS = {
    "teodor": "Teodor does the work himself",
    "gleaner_then_teodor": "Gleaner gathers the evidence; Teodor gives it its first review",
    "harrowmere_rerun": "ask Harrowmere to rerun its agent on current rates; Kellbrook checks",
    "hana": "Hana does the work",
}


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


def _n(value):
    return "-" if value is None else str(value)


def _h(minutes):
    h, m = divmod(minutes, 60)
    return f"{h}h {m:02d}m"


def opening_lines():
    """The two recommendations as Frances reads them, Wednesday 14:00."""
    lines = []
    for rec_id, r in sorted(ch10.REC.items()):
        lines.append(f"{rec_id}, from {r['source']} ({r['source_kind']}): {r['recommends']}")
        lines += [f"   evidence: {claim} (checked by {who or 'nobody yet'})"
                  for claim, who in r["evidence"]]
    lines.append(f"Maud's steering group: {describe(ch10.STEERING_AT)}")
    return lines


def outcome_lines(o):
    a, w, c = o["advice"], o["work"], o["capacity"]
    lines = ["Points of disagreement on the record:"]
    lines += [f"   {pid} {kind}: {about}" for pid, (kind, about) in sorted(o["points"].items())] \
        or ["   none: not taken apart"]
    lines.append(f"Kellbrook's note, signed by {a['by']}, reached Maud {o['reached_at']} "
                 f"({o['hours_after_question']} hours after she asked; "
                 f"{_h(o['minutes_before_steering'])} before the steering group):")
    lines.append(f"   {a['choice']}")
    lines.append("What reached Maud, part by part:")
    lines += [f"   {k}: {v}" for k, v in o["reached"].items()]
    if "P2" in o["assess"]:
        lines.append("   On the count: counting items is a simplification for this exercise. "
                     "An item recorded twice, from the same source or the same data, counts "
                     "once; one highly reliable observation can outweigh several weak ones, "
                     "and the manager weighs reliability, not the tally")
    lines.append("Did not prevail, with where the evidence went against it:")
    lines += [f"   {x}" for x in a["not_prevailing"] + a["against"]] or ["   none"]
    lines.append("Reopen if:")
    lines += [f"   {x}" for x in a["reopen"]]
    lines.append("Still uncertain or open after the note:")
    lines += [f"   {x}" for x in o["residual"]]
    if o["left_for_maud"]:
        lines.append(f"Analysis left to Maud's team (estimate, on Teodor's timing): "
                     f"{o['left_for_maud']} min")
    lines.append("Disagreement work, counted once: " + ", ".join(
        f"{p} {m} min" for p, m in w["people"].items()) +
        f"; Gleaner {w['gleaner_requests']} requests (agent activity, not minutes); "
        f"Harrowmere's planners {w['client_minutes']} min (client time, assumed)")
    lines.append("Capacity, minutes a week for agent work. Planned: Chapter 3 plan. "
                 "Estimated: from measured weeks, not measured. Measured: full weeks "
                 f"(Week 35 = {c['windows'][35]}; Week 36 = {c['windows'][36]}).")
    lines.append("   Person    Planned  Estimated W35  Measured W35 (disagreement)  "
                 "Measured W36 (disagreement)  Estimated W37 on")
    for p in review.TEAM + ("frances",):
        r = c["rows"][p]
        lines.append(f"   {p:<9} {_n(r['planned']):>7}  {_n(r['estimated35']):>13}  "
                     f"{r['measured'][35]:>12} ({r['disagreement'][35]:>3})  "
                     f"{r['measured'][36]:>21} ({r['disagreement'][36]:>3})  "
                     f"{_n(c['estimate37']['people'].get(p)):>16}")
    e = c["estimate37"]
    lines.append(f"   Hana and Teodor: planned {c['planned_team']}; estimated W35 "
                 f"{c['estimated35_team']}; measured W35 {c['team'][35]['measured']}, W36 "
                 f"{c['team'][36]['measured']}; estimated W37 on {e['total']} "
                 f"({e['team_over']} over), assuming no review of flagged items replaces the "
                 "summary")
    lines.append("   Estimate if flagged items replace it (15 min each, assumed): " + ", ".join(
        f"{n} a week {t}" for n, t in c["flagged"].items()))
    lines.append(f"   Available from Week 39: {c['available39']['available']} (analyst time "
                 "requested from Edmund is not counted until he approves)")
    lines.append("Week 37 review decisions:")
    lines += [f"   {i} {choice} (owner {owner}, Week {due})"
              for i, kind, choice, (owner, due) in o["week37"]]
    lines.append("Still open at the end of the Week 37 review: " + ", ".join(
        f"{i} ({who}, Week {due})" for i, kind, who, due in o["open_at_end"]))
    lines.append("Edmund's Week 35 commitment (D037): " + "; ".join(
        f"{i} {choice}" for i, choice, _ in o["edmund"]))
    lines.append(f"Gleaner and Plumbline: {o['statuses']}, mandates {o['mandate_versions']}; "
                 f"the planning agent: owner {o['client_agent']['owner']}, changes by "
                 f"Kellbrook {len(o['client_agent']['changes'])}")
    return lines


def options_lines(rows):
    lines = ["   Handling     Analysis             Kellbrook min (by person)                "
             "Gleaner  Client  Reached Maud                Fact checked"]
    for r in rows:
        people = ", ".join(f"{p} {m}" for p, m in r["people"].items())
        checked = "yes" if r["reached"]["fact"].startswith("checked") else "no"
        lines.append(f"   {r['handling']:<12} {r['analysis']:<20} {r['kellbrook_minutes']:>4} "
                     f"({people:<34}) {r['gleaner_requests']:>7} {r['client_minutes']:>7}  "
                     f"{r['reached_at']:<26}  {checked}")
    lines.append("   What each handling leaves (any analysis):")
    seen = []
    for r in rows:
        if r["handling"] not in seen:
            seen.append(r["handling"])
            lines.append(f"      {r['handling']}: {r['consequence']}")
    return lines


def consequences(choices):
    o = ch10.outcome(choices)
    return o, outcome_lines(o)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--handling", choices=list(HANDLING))
    parser.add_argument("--analysis", choices=list(ANALYSIS))
    args = parser.parse_args(argv)
    print("\n1. Week 35, Wednesday 14:00: two recommendations")
    for line in opening_lines():
        print("   " + line)
    handling = args.handling or ask("How does the disagreement reach Maud?", HANDLING)
    analysis = args.analysis or ask("Who does the work?", ANALYSIS)
    o, lines = consequences({"handling": handling, "analysis": analysis})
    print(f"\n2. Your decisions: {handling}; {analysis}")
    print(f"\n3. What happened, to the Week 37 review ({describe(ch10.END)})")
    for line in lines:
        print("   " + line)
    print("\n4. Every option, side by side")
    for line in options_lines(ch10.options()):
        print(line)
    print("\nFrances chose: take it apart; Gleaner gathers, Teodor checks. Compare what each "
          "option cost and what it left open.")


if __name__ == "__main__":
    main()
