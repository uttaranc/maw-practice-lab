"""Chapter 3 exercise: the work map, its handoffs and the reviewers' hours.

Run from the repository folder:
    python -m exercises.ch03_workmap
or choose without prompts:
    python -m exercises.ch03_workmap --reviews split --planning teodor

You make two of Frances's decisions. The map shows each reviewer's planned load against
nominal and available hours (steps carried plus handoffs received), any flags for anyone
carrying planned work, and what happens in Week 9.
All people, organizations, agents and figures are fictional.
"""
import argparse
import os

from maw.modules import workmap
from maw.sim import kellbrook_part1 as part1


def ask(label, options):
    print(f"\n{label}")
    keys = list(options)
    for n, key in enumerate(keys, start=1):
        print(f"  {n}. {options[key]}")
    while True:
        answer = input("Your choice (number): ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(keys):
            return keys[int(answer) - 1]
        print("Please type one of the numbers shown.")


def capacity_line(wf, name, c):
    spare = c["headroom"]
    verdict = f"{workmap.hm(spare)} to spare" if spare >= 0 else f"{workmap.hm(-spare)} short"
    print(f"   {name:<14} planned {workmap.hm(c['planned']):>8} (review {workmap.hm(c['review'])}, "
          f"receiving {workmap.hm(c['receiving'])}) | nominal {workmap.hm(c['nominal'])} "
          f"| available {workmap.hm(c['available'])} | {verdict}")


def report(wf):
    f = part1.chapter3_figures(wf)
    draft, draft_flags = part1.first_draft_capacity()
    print("\n" + "=" * 64)
    print(f"Storyline: {wf.storyline}  (the book follows the canonical storyline)")
    print("=" * 64)
    print(f"\n1. The whiteboard (Week 8, Tuesday): {f['steps_on_board']} steps, {f['handoffs']} handoffs, "
          f"{len(f['unowned_on_board'])} with nobody on the receiving end")
    for hid in f["unowned_on_board"]:
        h = wf.handoffs[hid]
        print(f"   {hid}: {h.what}")
    print("\n2. The map as first drawn")
    capacity_line(wf, "Hana Liu", draft["hana"])
    capacity_line(wf, "Teodor Corwin", draft["teodor"])
    print("\n3. After your decisions (Week 8, Friday)")
    capacity_line(wf, "Hana Liu", f["hana"])
    capacity_line(wf, "Teodor Corwin", f["teodor"])
    print(f"   Flags: {f['flags']}")
    print("\n4. Weeks 8 and 9")
    for hid, description in f["missed"]:
        print(f"   Missed ({hid}): {description}")
    for e in wf.log:
        if e.type == "handoff_received":
            print(f"   Received ({e.subject}) by {wf.people[e.data['person_id']].name}: {e.data['note']}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviews", choices=part1.REVIEW_OPTIONS)
    parser.add_argument("--planning", choices=part1.PLANNING_OPTIONS)
    parser.add_argument("--save", help="folder to save the event record (JSON Lines)")
    args = parser.parse_args(argv)
    print("Chapter 3: Designing the Agentic Team. A steering decision never reached the warehouse")
    print("workstream. Frances draws the work for March, when Gleaner and Plumbline arrive.")
    reviews = args.reviews or ask("Decision 1. How is the review of the agents' work arranged?", part1.REVIEW_OPTIONS)
    planning = args.planning or ask("Decision 2. Who reads Harrowmere's planning agent's recommendations?",
                                    part1.PLANNING_OPTIONS)
    wf = part1.run_part1({"reviews": reviews, "planning": planning})
    report(wf)
    if args.save:
        os.makedirs(args.save, exist_ok=True)
        path = os.path.join(args.save, f"ch03_{wf.storyline}_{reviews}_{planning}.jsonl")
        wf.log.save(path)
        print(f"\nEvent record saved to {path}")
    return wf


if __name__ == "__main__":
    main()
