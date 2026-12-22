"""Chapter 9 exercise: the hybrid team meeting.

Run from the repository folder:
    python -m exercises.ch09_review
or choose without prompts:
    python -m exercises.ch09_review --review by_person --allocation controls_first

It is noon on Monday of Week 32. Frances has just run the usual review: nothing is stuck on
Gleaner or Plumbline. Leaving, Hana asks whether Teodor's field cases went into Plumbline's
standing test pack last week. You make Frances's two decisions: how the review is read
from now on, and what comes first for the people who carry the work. All people, agents
and figures are fictional. Educational code, not production software.
"""
import argparse

from maw.core.clock import describe
from maw.sim import kellbrook_ch9 as ch9

REVIEW = {"by_agent": "keep the review as it is: one line per agent",
          "by_person": "read it by person and by date: load across agents, then the dates"}
ALLOCATION = {
    "controls_first": "protect time for the field cases this week; pause Teodor's practice "
                      "brief for two weeks; decide any move of checking in Week 34 on "
                      "measured figures",
    "move_check": "move the first afternoon brief check from Teodor to Hana now",
    "sample_checks": "check a sample of the afternoon briefs yourself, one a day",
    "defer_benchmarking": "ask Edmund to defer Teodor's benchmarking for two weeks",
}
PEOPLE = ("hana", "teodor", "platform", "frances")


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


def _weeks(n):
    return f"{n} week" if n == 1 else f"{n} weeks"


def _n(value):
    return "-" if value is None else str(value)


def week32_lines(wf):
    """What Frances sees at noon on Monday of Week 32, before she decides."""
    f = ch9.week32_figures(wf)
    v, last = f["view"], f["view"]["last_measured"]
    lines = ["The review as she runs it, by agent:"] + ["   " + x for x in f["by_agent"]]
    lines.append(f"Workforce view, Week 32 (minutes a week for agent work). Planned: Chapter 3 "
                 f"plan. Projected: the Week 26 decision. Last measured: {last['window']}, "
                 f"{last['weeks']} full weeks ({last['source']}).")
    lines.append("   Person    Planned  Projected  Last measured (of planned)")
    for p, r in v["rows"].items():
        lm = last["rows"].get(p, {})
        lines.append(f"   {p:<9} {_n(r['planned']):>7}  {_n(r['projected']):>9}  "
                     f"{_n(lm.get('measured'))} of {_n(lm.get('planned'))}")
    t = v["team"]["projected"]
    lines.append(f"   Hana and Teodor, projected: {t['total']} of {t['planned']}; "
                 f"{', '.join(v['flags'])}")
    lines.append("Dates (obligations past due):")
    lines += [f"   {r['id']}: {r['description']}; owner {r['owner']}; due Week {r['due_week']}; "
              f"{_weeks(r['weeks_overdue'])} overdue" for r in f["dates"]]
    return lines


def outcome_lines(o):
    """Week 34: what the two choices produced, by person and by date."""
    load = o["load"]
    w = load["windows"]
    lines = [f"Measured windows: Week 32 = {w[32]}; Week 33 = {w[33]}.",
             "   Person    Planned  Projected 32/33/35  Measured 32/33 (recurring 32/33)"]
    for p in PEOPLE:
        r = load["people"][p]
        pr, m, rc = r["projected"], r["measured"], r["recurring"]
        lines.append(f"   {p:<9} {_n(r['planned']):>7}  {_n(pr[32]):>5} {_n(pr[33]):>5} "
                     f"{_n(pr[35]):>5}  {m[32]:>5} {m[33]:>5} ({rc[32]} / {rc[33]})")
    for week in (32, 33):
        t = load["team"][week]["measured"]
        lines.append(f"   Hana and Teodor, measured Week {week}: {t['total']} of {t['planned']}; "
                     f"over plan: {', '.join(t['over']) or 'nobody'}")
    lines.append("Preventive actions from INC001:")
    lines += [f"   {a['number']}. {a['owner']}: {a['completed'] or 'open'}"
              for a in o["actions"] if a["kind"] == "preventive"]
    lines.append("Mandate reviews: " + ("; ".join(f"{a} {c} ({n})" for a, c, n in o["mandate_reviews"])
                                        or "none recorded"))
    lines.append("Week 34 agenda, dates:")
    lines += [f"   {r['id']} ({r['owner']}): due Week {r['due_week']}, carried "
              f"{r['times_carried']}{', escalated' if r['escalated'] else ''}"
              for r in o["agenda34_dates"]] or ["   (not on this agenda)"]
    lines.append(f"Week 34 review, {o['week34_review_by'].lower()}, ends in "
                 f"{len(o['week34_decisions'])} decisions:")
    lines += [f"   {d['id']} {d['choice']} (owner {d['owner']}, Week {d['due_week']})"
              for d in o["week34_decisions"]]
    e = o["estimate35"]
    lines.append("Week 35, an estimate, not measured (recurring Week 33 plus recorded moves): " +
                 ", ".join(f"{p} {e[p]} of {ch9.review.PLANNED[p]}" for p in e) +
                 f"; Hana and Teodor {sum(e.values())} of "
                 f"{sum(ch9.review.PLANNED[p] for p in e)}")
    lines += [f"Still open after the review: {i} {what} (owner {who}, due Week {due})"
              for i, what, who, due in o["follow_ups"]] or ["Still open after the review: "
                                                            "no capacity follow-up"]
    b, g = o["briefs"], o["g1"]
    lines.append(f"Gleaner's afternoon briefs with no first review, Weeks 32 and 33: "
                 f"{b[32]['unchecked'] + b[33]['unchecked']} (held, not released); first "
                 f"brief ready on average {o['first_brief_turnaround']} minutes after its request")
    lines.append(f"G1 on what was read: {g['accepted']} of {g['reviewed']} accepted on first "
                 f"review, of {g['drafted']} drafted")
    return lines


def consequences(choices):
    o = ch9.outcome(choices)
    return o, outcome_lines(o)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--review", choices=list(REVIEW))
    parser.add_argument("--allocation", choices=list(ALLOCATION))
    args = parser.parse_args(argv)
    print("\n1. Week 32, Monday noon")
    for line in week32_lines(ch9.run_chapter9()):
        print("   " + line)
    review = args.review or ask("How is the review read from now on?", REVIEW)
    allocation = args.allocation or ask("What comes first this week?", ALLOCATION)
    o, lines = consequences({"review": review, "allocation": allocation})
    print("\n2. Your decisions, Monday of Week 32")
    for d in o["week32_decisions"]:
        print(f"      {d['id']} {d['choice']} (owner {d['owner']}, Week {d['due_week']})")
    print(f"\n3. What happened, to the Week 34 review ({describe(ch9.END)})")
    for line in lines:
        print("   " + line)
    print("\nFrances chose: by person, controls first. Compare your row with hers.")


if __name__ == "__main__":
    main()
