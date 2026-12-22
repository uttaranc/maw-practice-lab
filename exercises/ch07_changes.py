"""Chapter 7 exercise: an outside change to Gleaner, and when to give its authority back.

Run from the repository folder:
    python -m exercises.ch07_changes
or choose without prompts:
    python -m exercises.ch07_changes --mitigation restrict --restore on_retest

On Tuesday of Week 28 the re-test has failed: the test pack passes 10 of 10, but Gleaner
cites the primary document for every key figure in only 9 of 20 source-pack briefs. You make
Frances's decisions: accept, restrict or pause; and, if you narrowed Gleaner's authority,
when to give it back. All people, agents and figures are fictional.
"""
import argparse

from maw.core.clock import describe
from maw.sim import kellbrook_ch7 as ch7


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


def show(choices):
    wf = ch7.run_chapter7(choices)
    o = ch7.outcome(choices)
    print("\nWhat happened, Tuesday 11:00 of Week 28 to Monday noon of Week 29")
    for when, reason in wf.refused_restorations:
        print(f"   {describe(when)}: restoration refused. {reason}")
    for cid, c in wf.changes.items():
        tests = "; ".join(f"authority {r['authority_passed']}/{r['authority_cases']}, work "
                          f"{r['work_passed']}/{r['work_cases']}" for r in c["retests"]) or "none"
        print(f"   {cid} ({c['origin']}, {c['kind']}, raised by {c['by']}): {c['status']}; re-tests: {tests}")
    print(f"   Gleaner at the end: {o['status']}; authority back: {o['authority_back']}")
    print(f"   Checking: Teodor {o['teodor_checking']} min, Hana {o['hana_checking']} min "
          f"(outside working hours {o['hana_out_of_hours']} min)")
    print(f"   Correction: {o['correction']} min; analysts' writing: {o['writing_hours']:g} hours")
    print(f"   Total measured human effort: {o['total_effort']} ({o['total_minutes']} min)")
    print(f"   Briefs used with a summary's figure nobody checked: {o['unverified']}")
    print(f"   Paid research Frances approved on Monday: {o['approval']}")
    print("\nAssumptions: " + "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in o["assumptions"].items()))
    return o


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mitigation", choices=list(ch7.MITIGATION_OPTIONS))
    parser.add_argument("--restore", choices=list(ch7.RESTORE_OPTIONS))
    args = parser.parse_args(argv)
    mitigation = args.mitigation or ask("Decision 1: what happens while the change is understood?",
                                        ch7.MITIGATION_OPTIONS)
    restore = "on_retest"
    if mitigation != "accept":
        restore = args.restore or ask("Decision 2: when does Gleaner get its authority back?",
                                      ch7.RESTORE_OPTIONS)
    return show({"mitigation": mitigation, "restore": restore})


if __name__ == "__main__":
    main()
