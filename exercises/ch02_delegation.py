"""Chapter 2 exercise: what to delegate, and the February baseline.

Run from the repository folder:
    python -m exercises.ch02_delegation
or choose without prompts:
    python -m exercises.ch02_delegation --briefs "agent with review" --benchmark "measure first"

You make two of Frances's decisions. The briefs decision is projected through Gleaner's first
month using the Chapter 4 simulation. All people, organizations, agents and figures are fictional.
"""
import argparse
import os

from maw.modules import delegation, workmap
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


def show(minutes):
    return "not measured" if minutes is None else workmap.hm(minutes)


def report(wf, briefs):
    f = part1.chapter2_figures(wf)
    print("\n" + "=" * 64)
    print(f"Storyline: {wf.storyline}  (the book follows the canonical storyline)")
    print("=" * 64)
    print(f"\n1. The assessment Frances read on Week 7, Friday ({f['timings']} timings taken by hand)")
    print(f"   {'Task':<44}{'A week':>10}  {'Recommended':<19}Chosen")
    for r in f["rows"]:
        print(f"   {r['description']:<44}{show(r['weekly_minutes']):>10}  {r['recommendation']:<19}{r['choice']}")
    print(f"\n   Measured work: {show(f['measured_weekly_minutes'])} a week. "
          f"Edmund asked for agents on {f['edmund_list']} of {f['tasks']} tasks.")
    print(f"   Handed to agents: {len(f['delegated_tasks'])} tasks, {show(f['delegated_weekly_minutes'])} a week. "
          f"Agreed with the recommendation on {f['agreed']} of {f['tasks']}.")
    print("\n2. Your briefs decision, projected through Gleaner's first month")
    p = part1.brief_projection(briefs)
    print(f"   Briefs produced: {p['briefs']}")
    print(f"   Checking and correction: {workmap.hm(p['checking_minutes'])}")
    print(f"   Briefs that would fail review and go out unchecked: {p['unchecked_failures']}")
    print(f"   Analysts' time writing by hand: {workmap.hm(p['analyst_minutes'])}")
    print("\n3. Your benchmarking decision")
    task = wf.tasks["T8"]
    if delegation.can_judge(task):
        print(f"   Baseline: {task.baseline_minutes:.0f} minutes from {task.timings} studies done by hand.")
        print("   A later review can say what the agent saved, net of checking.")
    else:
        print("   No baseline. A later review cannot say whether the agent saved any time.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--briefs", choices=part1.BRIEF_OPTIONS)
    parser.add_argument("--benchmark", choices=part1.BENCHMARK_OPTIONS)
    parser.add_argument("--save", help="folder to save the event record (JSON Lines)")
    args = parser.parse_args(argv)
    print("Chapter 2: What to Delegate to an Agent. Edmund wants agents on seven of the team's")
    print("nine recurring tasks. Hana has timed the work for two weeks.")
    briefs = args.briefs or ask("Decision 1. Who does the research briefs from March?", part1.BRIEF_OPTIONS)
    bench = args.benchmark or ask("Decision 2. The new competitor benchmarking:", part1.BENCHMARK_OPTIONS)
    wf = part1.run_part1({"briefs": briefs, "benchmark": bench})
    report(wf, briefs)
    if args.save:
        os.makedirs(args.save, exist_ok=True)
        path = os.path.join(args.save, f"ch02_{wf.storyline}.jsonl")
        wf.log.save(path)
        print(f"\nEvent record saved to {path}")
    return wf


if __name__ == "__main__":
    main()
