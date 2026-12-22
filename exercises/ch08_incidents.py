"""Chapter 8 exercise: Plumbline gets it wrong, and what Frances does next.

Run from the repository folder:
    python -m exercises.ch08_incidents
or choose without prompts:
    python -m exercises.ch08_incidents --status restrict --notice now

It is 11:15 on Wednesday of Week 30. Maud Hartigan has just shown that three milestones in
Kellbrook's steering pack are not complete. You make Frances's two decisions: keep
Plumbline active, restrict it or suspend it; and tell Maud now or once the cause is known.
All people, agents and figures are fictional. Educational code, not production software.
"""
import argparse

from maw.core.clock import describe
from maw.sim import kellbrook_ch8 as ch8

STATUS = {"keep": "keep Plumbline active and ask Hana to look harder",
          "restrict": "Plumbline drafts, but a person reads every line before it is published",
          "suspend": "nothing runs; Teodor builds the summary by hand"}
NOTICE = {"now": "call Maud at 13:00 with what you know and what you do not",
          "after_cause": "wait until the cause is known, then tell her everything at once"}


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


def consequences(choices):
    """What the choice produces, as plain lines a reader can compare."""
    wf = ch8.run_chapter8(choices)
    o = ch8.outcome(choices)
    inc = wf.incidents[wf.ch8["incident"]]
    lines = [f"Kind: {inc['kind'].replace('_', ' ')}; cause: {inc['cause']['cause']}",
             f"Maud first told: {o['told']}; wrong pack with the client for {o['pack_hours']}",
             f"Wrong statuses in Monday's call with Maud: {o['wrong_week31']}",
             f"Monday's summary ready at {o['ready']}; blocked attempts that morning: {o['blocked']}",
             f"Incident work {o['incident']} min; summary work {o['summary']} min",
             f"Total measured human effort: {o['total']} (other operational costs excluded)",
             f"Plumbline back: {o['back']}"]
    for n in inc["notices"]:
        lines.append(f"Notice, {describe(n['time'])}: {n['told']}")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--status", choices=list(STATUS))
    parser.add_argument("--notice", choices=list(NOTICE))
    args = parser.parse_args(argv)
    status = args.status or ask("Plumbline's authority while you find out?", STATUS)
    notice = args.notice or ask("When do you tell Maud?", NOTICE)
    print("\nWhat happened, Wednesday 11:15 of Week 30 to Wednesday noon of Week 31")
    for line in consequences({"status": status, "notice": notice}):
        print("   " + line)
    print("\nFrances chose: restrict, and tell Maud now. Compare your row with hers.")


if __name__ == "__main__":
    main()
