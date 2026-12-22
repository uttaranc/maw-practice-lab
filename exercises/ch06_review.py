"""Chapter 6 exercise: the quarterly review of Gleaner and Plumbline.

Run from the repository folder:
    python -m exercises.ch06_review
or choose without prompts:
    python -m exercises.ch06_review --gleaner adjust --plumbline keep

You make Frances's two decisions at noon on Monday of Week 26: keep, adjust, restrict or
retire each agent. The simulation shows June's scorecards, then Week 26 under your
decisions. All people, agents and figures are fictional.
"""
import argparse
import os

from maw.modules import scorecard
from maw.sim import kellbrook_ch6 as ch6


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


def show_card(wf, agent_id):
    card = wf.scorecards[(agent_id, ch6.PERIOD)]
    b = card["basis"]
    print(f"\n   {wf.agents[agent_id].name}: measured against")
    for x in b["segments"]:
        print(f"     from minute {x['start']}: mandate version {x['mandate_version']}, "
              f"objectives sheet version {x['sheet_version'] or 'none'}")
    print(f"   Interventions open at the end of the period {b['interventions_open_at_end']}, "
          f"open now {b['interventions_open_now']}")
    print("   Agent performance: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in card["agent"].items()))
    for person, row in card["effort"].items():
        kinds = ", ".join(f"{k} {row[k]}" for k in scorecard.DIMENSIONS["effort"])
        print(f"   Human effort, {wf.people[person].name}: {kinds}; outside hours {row['out_of_hours']} (min)")
    for person, row in card.get("capacity", {}).get("people", {}).items():
        print(f"   Capacity, {wf.people[person].name}: planned {row['planned']}, this agent "
              f"{row['this_agent']}, all agents {row['all_agents']} (min); fits: {row['fits']}")
    t = card["team"]
    print(f"   Team performance: delivered {t['delivered']}, no later errors {t['no_later_errors']}, "
          f"correct after remediation {t['correct_after_remediation']}; "
          f"cycle time {t['cycle_minutes']} min ({t['cycle_measure']})")
    if "exception_resolution_minutes" in t:
        print(f"   Exception resolution (stopped to cleared): {t['exception_resolution_minutes']} min")
    for o in card["outcomes"]:
        if o["status"] == "not yet measured":
            state = f"not yet measured; {o['owner']} by Week {o['expected_week']}"
            print(f"   Business outcome: {o['measure']} ({o['source']}, {state})")
            continue
        state = "confirmed" if o["confirmed"] else "not yet confirmed"
        print(f"   Business outcome: {o['measure']}: {o['value']} ({o['source']}, {state})")
    for part, text in scorecard.signals(card):
        print(f"   Signal [{part}]: {text}")
    causes = scorecard.causes(wf, agent_id, ch6.START, ch6.REVIEW_AT)
    if causes:
        print("   Where the stops came from: " + ", ".join(f"{k} {v}" for k, v in causes.items()))


def report(choices):
    wf = ch6.run_chapter6(choices)
    o = ch6.outcome(choices)
    print("\n" + "=" * 72)
    print(f"Storyline: {wf.storyline}  (the book follows the canonical storyline)")
    print("=" * 72)
    print("\n1. June scorecards (Weeks 23 to 25). The four parts are never added together.")
    for agent_id in ("gleaner", "plumbline"):
        show_card(wf, agent_id)
    print("\n2. Your decisions, as recorded")
    for r in wf.reviews:
        d = wf.decisions[r["decision_id"]]
        print(f"   {wf.agents[r['agent_id']].name}: {d.choice}. {d.rationale}")
        if d.conditions:
            print(f"     Conditions: {d.conditions}")
    for d in wf.decisions.values():
        if d.kind in ("agent_status", "upstream_request", "evidence_rule") and d.decided_at == ch6.REVIEW_AT:
            print(f"   {d.kind.replace('_', ' ')}: {d.subject} {d.choice} ({wf.people[d.decided_by].name})")
    print("   What your choices assume for Week 26:")
    for key, value in o["assumptions"].items():
        print(f"     {key.replace('_', ' ')}: {value}")
    print("\n3. Week 26, under your decisions")
    c = o["checking_by_person"]
    print(f"   Gleaner ({o['status']['gleaner']}): {o['briefs']} briefs; {o['cycle_hours']} hours from request "
          f"to accepted brief; checking Hana {c.get('hana', 0)} / Teodor {c.get('teodor', 0)} min; Hana outside "
          f"hours {o['hana_out_of_hours']} min; analysts' writing {o['writing_hours']} hours; "
          f"Monday's approved research: {o['approval']}")
    e = o["summary_effort"]
    print(f"   Plumbline ({o['status']['plumbline']}): {o['stops']} stops; summary ready {o['ready']}; sample "
          f"{o['sample_supported']} of 20; provisional {o['provisional']}; effort Hana {e.get('hana', 0)} / "
          f"Teodor {e.get('teodor', 0)} min")
    return wf


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gleaner", choices=list(ch6.GLEANER_OPTIONS))
    parser.add_argument("--plumbline", choices=list(ch6.PLUMBLINE_OPTIONS))
    parser.add_argument("--save", help="write the event record to this file")
    args = parser.parse_args(argv)
    choices = {"gleaner": args.gleaner or ask("Gleaner: what do you decide?", ch6.GLEANER_OPTIONS),
               "plumbline": args.plumbline or ask("Plumbline: what do you decide?", ch6.PLUMBLINE_OPTIONS)}
    wf = report(choices)
    if args.save:
        wf.log.save(os.path.abspath(args.save))
        print(f"\nEvent record saved to {args.save}")


if __name__ == "__main__":
    main()
