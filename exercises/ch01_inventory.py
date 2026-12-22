"""Chapter 1 exercise: the inventory and its owners.

Run from the repository folder:
    python -m exercises.ch01_inventory
or choose without prompts:
    python -m exercises.ch01_inventory --chart retire --inbox retire

You make two of Frances's decisions. The simulation runs Weeks 3 to 9 and shows what follows.
All people, organizations, agents and figures are fictional.
"""
import argparse
import os

from maw.modules import registry, workmap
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


def report(wf):
    f = part1.chapter1_figures(wf)
    c = part1.chapter1_consequences(wf)
    print("\n" + "=" * 64)
    print(f"Storyline: {wf.storyline}  (the book follows the canonical storyline)")
    print("=" * 64)
    print(f"\n1. The list as it arrived (Week 1): {f['listed']} entries, {f['client_owned']} owned by Harrowmere")
    print(f"   As listed: {f['listed_by_kind']}")
    print(f"   After Frances's test (how it chooses its actions): {f['by_kind_after_sorting']}")
    print(f"   What starts them (a separate field): {f['listed_by_initiation']}")
    print(f"   Oversight as found (a separate field): {f['listed_by_oversight']}")
    print(f"   No owner: {len(f['unowned_listed'])}  Could reach the client unseen: {len(f['external_listed'])}")
    print("\n2. The register after your decisions (Week 2): name, kind, started by, oversight, status, owner, reviewer")
    for line in registry.owner_report(wf):
        print("   " + line)
    print(f"   In use: {f['in_use']}  Retired: {len(f['retired'])}  Proposed: {len(f['proposed'])}  "
          f"In use with no owner: {f['unowned_now']}")
    print("\n3. Weeks 3 to 9")
    print(f"   Reached the client with nobody at Kellbrook seeing it first: {c['unreviewed_to_client']}")
    print(f"   Reached the client after a person's check: {c['reviewed_to_client']}")
    for issue in c["client_issues"]:
        print(f"   Raised by the client: {issue}")
    print(f"   Teodor's time sorting the mailbox by hand: {workmap.hm(c['teodor_mailbox_minutes'])}")
    print(f"   Hana's time checking the chart before it went out: {workmap.hm(c['hana_chart_minutes'])}")
    print("\n4. Decision record")
    for d in wf.decisions.values():
        if d.decided_at < part1.at(3, 1):
            print(f"   {d.decision_id} {d.kind} {d.subject}: {d.choice} ({wf.people[d.decided_by].name}): {d.rationale}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chart", choices=part1.CHART_OPTIONS)
    parser.add_argument("--inbox", choices=part1.INBOX_OPTIONS)
    parser.add_argument("--save", help="folder to save the event record (JSON Lines)")
    args = parser.parse_args(argv)
    print("Chapter 1: Your New Workforce. A chart went to the client at 06:00 on Monday, and nobody")
    print("at Kellbrook owned it. Hana's list has 23 entries; seven have no owner.")
    chart = args.chart or ask("Decision 1. The Monday on-time chart, paused since Week 1:", part1.CHART_OPTIONS)
    inbox = args.inbox or ask("Decision 2. The engagement inbox agent, paused since Week 1:", part1.INBOX_OPTIONS)
    wf = part1.run_part1({"chart": chart, "inbox": inbox})
    report(wf)
    if args.save:
        os.makedirs(args.save, exist_ok=True)
        path = os.path.join(args.save, f"ch01_{wf.storyline}_{chart}_{inbox}.jsonl")
        wf.log.save(path)
        print(f"\nEvent record saved to {path}")
    return wf


if __name__ == "__main__":
    main()
