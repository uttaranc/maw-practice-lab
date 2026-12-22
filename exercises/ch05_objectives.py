"""Chapter 5 exercise: setting Plumbline's goals.

Run from the repository folder:
    python -m exercises.ch05_objectives
or choose without prompts:
    python -m exercises.ch05_objectives --success balanced --recognition team

You make two of Frances's decisions in Week 21. The simulation shows what follows
over the next two Monday summaries. All people, agents and figures are fictional.
"""
import argparse
import os

from maw.sim import kellbrook_ch5 as ch5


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


def week_line(wf, week):
    f = ch5.week_figures(wf, week)
    return (f"   {week:>4}   {ch5.clock_time(f['ready_minute'])}   {f['stops']:>5}   "
            f"{f['word_only']:>9}   {f['unresolved']:>10}   {f['sample_supported']:>2} of {ch5.SAMPLE_SIZE}   "
            f"{f['out_of_hours']:>5} min")


def report(wf):
    print("\n" + "=" * 72)
    print(f"Storyline: {wf.storyline}  (the book follows the canonical storyline)")
    print("=" * 72)
    header = "   Week   Ready   Stops   Word only   Unresolved   Sample      Early work"

    print("\n1. Weeks 17 to 20: one target, ready by Monday 08:00")
    print(header)
    for week in range(ch5.FIRST_WEEK, ch5.DECISION_WEEK):
        print(week_line(wf, week))

    sheet = wf.objectives_sheet("plumbline")
    print(f"\n2. The objectives sheet you chose (version {sheet.version})")
    for m in sheet.measures:
        side = "at most" if m.direction == "at_most" else "at least"
        extra = f", balances {m.balances}" if m.balances else ""
        print(f"   {m.kind:<9} {m.name}: {side} {m.threshold}{extra}; if missed: "
              f"{m.consequence.replace('_', ' ')}; read by {wf.people[m.reader].name}")
    print("   What this alternative assumes from Week 21:")
    for key, value in ch5.assumptions(wf.choices).items():
        print(f"     {key.replace('_', ' ')}: {value}")

    print("\n3. The same weeks, checked against your sheet")
    for week in range(ch5.FIRST_WEEK, ch5.DECISION_WEEK):
        r = ch5.results_for(wf, week)
        print(f"   Week {week}: " + ("; ".join(r["warnings"]) or "no warnings"))
    for item in wf.interventions.values():
        closed = (f"closed by {item['decision_id']}: {wf.decisions[item['decision_id']].choice}"
                  if item["status"] == "closed" else "still open")
        print(f"   Intervention {item['intervention_id']} (Week {item['period']}, {item['measure_id']} "
              f"{item['value']}, owner {wf.people[item['owner']].name}): {closed}")

    print("\n4. Weeks 21 and 22, after your decisions")
    print(header)
    for week in range(ch5.DECISION_WEEK, ch5.LAST_WEEK + 1):
        print(week_line(wf, week))
    for week in range(ch5.DECISION_WEEK, ch5.LAST_WEEK + 1):
        r = ch5.results_for(wf, week)
        state = "marked provisional" if r["provisional"] else "released normally"
        print(f"   Week {week}: summary {state}; " + ("; ".join(r["warnings"]) or "no warnings"))
        for u in r["unsupported"]:
            print(f"     Unsupported status {u['status']}: {u['finding']}")
    for week in range(ch5.DECISION_WEEK, ch5.LAST_WEEK + 1):
        f = ch5.week_figures(wf, week)
        people = ", ".join(f"{wf.people[p].name} {n} min" for p, n in f["total_by_person"].items())
        print(f"   Week {week} human effort (queue and sampling): {people}; "
              f"outside working hours: {f['out_of_hours'] + f['sampling_out_of_hours']} min")
    unchecked = [w for w in range(ch5.DECISION_WEEK, ch5.LAST_WEEK + 1)
                 if ch5.week_figures(wf, w)["sample_supported"] < ch5.SAMPLE_SIZE
                 and "evidence_sample" not in {m.measure_id for m in sheet.measures}]
    if unchecked:
        print("   Hana's sample still found unsupported statuses, but nothing on your sheet reads it.")

    print("\n5. Decision record")
    for d in list(wf.decisions.values())[-9:]:
        print(f"   {d.decision_id} {d.kind}: {d.choice} ({wf.people[d.decided_by].name})")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--success", choices=ch5.SUCCESS_OPTIONS)
    parser.add_argument("--recognition", choices=ch5.RECOGNITION_OPTIONS)
    parser.add_argument("--save", help="folder to save the event record (JSON Lines)")
    args = parser.parse_args(argv)
    print("Chapter 5: Setting Goals and Expectations. Plumbline's summary has been ready earlier")
    print("every week since April, and it is stopping on fewer items. Hana's sample shows why.")
    success = args.success or ask("Decision 1. What does success mean for Plumbline from Week 21?",
                                  ch5.SUCCESS_OPTIONS)
    recognition = args.recognition or ask("Decision 2. What will Hana and Teodor be recognized for?",
                                          ch5.RECOGNITION_OPTIONS)
    wf = ch5.run_chapter5({"success": success, "recognition": recognition})
    report(wf)
    if args.save:
        os.makedirs(args.save, exist_ok=True)
        path = os.path.join(args.save, f"ch05_{wf.storyline}_{success}_{recognition}.jsonl")
        wf.log.save(path)
        print(f"\nEvent record saved to {path}")
    return wf


if __name__ == "__main__":
    main()
