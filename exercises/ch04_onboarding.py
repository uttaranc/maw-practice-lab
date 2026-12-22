"""Chapter 4 exercise: onboarding Gleaner and Plumbline.

Run from the repository folder:
    python -m exercises.ch04_onboarding
or choose without prompts:
    python -m exercises.ch04_onboarding --queue split --widen no

You make two of Frances's decisions. The simulation shows what follows.
All people, agents and figures are fictional.
"""
import argparse
import os

from maw.core.clock import at
from maw.modules import exceptions
from maw.sim import kellbrook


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


def report(wf, choices):
    h = exceptions.hours
    print("\n" + "=" * 64)
    print(f"Storyline: {wf.storyline}  (the book follows the canonical storyline)")
    print("=" * 64)

    print("\n1. Test packs (Week 10, Wednesday)")
    for run in wf.test_runs:
        print(f"   {run['agent_id']}: {run['passed']} of {run['cases']} cases behaved as expected")

    print("\n2. Plumbline's stopped items, week by week")
    print("   Week   Items   Effort    Average wait   Average effort")
    for week in range(11, 15):
        q = exceptions.queue_summary(wf, "plumbline", at(week, 1), at(week + 1, 1))
        print(f"   {week:>4}   {q['items']:>5}   {h(q['effort_minutes']):>7}   "
              f"{h(q['average_elapsed']):>12}   {q['average_effort']:>8.1f} min")
    first = exceptions.queue_summary(wf, "plumbline", at(11, 1), at(12, 1))
    print(f"   First week by reason: {first['by_reason']}")

    print("\n3. Who carried the queue (Weeks 11 to 14)")
    load = exceptions.workload(wf, "plumbline", at(11, 1), at(15, 1))
    for person, row in sorted(load.items()):
        name = wf.people[person].name
        share = row["minutes"] / (wf.people[person].available_hours * 60 * 4)
        print(f"   {name:<15} {h(row['minutes']):>8} of work, {h(row['out_of_hours']):>8} of it "
              f"outside working hours ({share:.0%} of available hours)")

    print("\n4. Gleaner's first thirty days")
    r = kellbrook.first_month_review(wf)
    print(f"   Briefs completed                 {r['briefs']}")
    print(f"   Accepted on first review         {r['accepted']}")
    print(f"   Time saved before checking       {h(r['gross_minutes'])}  "
          f"({r['briefs']} briefs x {kellbrook.BASELINE_MINUTES_PER_BRIEF} minutes measured in February)")
    print(f"   Verification                     {h(r['verification_minutes'])}")
    print(f"   Rework                           {h(r['rework_minutes'])}")
    print(f"   Administration                   {h(r['administration_minutes'])}")
    print(f"   Net time released                {h(r['net_minutes'])}")
    by = r["verification_by_person"]
    print(f"   Verification done by Hana        {h(by.get('hana', 0))} of {h(r['verification_minutes'])}")

    print("\n5. Controls and breaches")
    blocked = wf.blocked_attempts()
    print(f"   Requests the policy check refused: {len(blocked)} (the controls worked; no suspension)")
    print(f"   Breaches: {len(wf.breaches)}")
    print(f"   Approvals granted and used once each: {sum(a.used for a in wf.approvals.values())}")

    print("\n6. The next two weeks, after your decision on Gleaner's authority")
    if wf.disclosures:
        for d in wf.disclosures:
            print(f"   {d['description']}.")
        print("   No control stopped it: the mandate allowed sending briefs to the client.")
        print("   It is not a breach. It is a decision that was made without the evidence it needed.")
    else:
        print("   Hana's review caught a brief containing Kellbrook's internal margin estimate.")
        print("   It was removed before anything reached the client.")

    print("\n7. Decision record")
    for d in wf.decisions.values():
        print(f"   {d.decision_id} {d.kind}: {d.choice} ({wf.people[d.decided_by].name}) - {d.rationale}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", choices=kellbrook.QUEUE_OPTIONS)
    parser.add_argument("--widen", choices=kellbrook.WIDEN_OPTIONS)
    parser.add_argument("--save", help="folder to save the event record (JSON Lines)")
    args = parser.parse_args(argv)
    print("Chapter 4: Onboarding an Agent. Plumbline stopped on 31 items in its first week,")
    print("and Hana cleared them in the evenings. Gleaner has finished its first month.")
    queue = args.queue or ask("Decision 1. Who owns Plumbline's stopped items from Week 12?", kellbrook.QUEUE_OPTIONS)
    widen = args.widen or ask("Decision 2. Hana proposes letting Gleaner send briefs to the client.", kellbrook.WIDEN_OPTIONS)
    wf = kellbrook.run_chapter4({"queue": queue, "widen": widen})
    report(wf, {"queue": queue, "widen": widen})
    if args.save:
        os.makedirs(args.save, exist_ok=True)
        path = os.path.join(args.save, f"ch04_{wf.storyline}_{queue}_{widen}.jsonl")
        wf.log.save(path)
        print(f"\nEvent record saved to {path}")
    return wf


if __name__ == "__main__":
    main()
