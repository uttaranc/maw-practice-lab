"""Chapter 15 exercise: your first 90 days as an agentic manager.

Run from the repository folder:
    python -m exercises.ch15_first_90_days
or choose without prompts, for example:
    python -m exercises.ch15_first_90_days --world late_files --evening_queue thank_and_leave

It is the first Monday in January, Week 53 in the record's count. Hana leaves her Harrowmere
reviews to the consultant joining Frances's team and leads the retail operations team: two
analysts and three agents, one of them restricted. You make the nine decisions Hana makes
before day 90; each carries forward. The same decisions run in three named worlds (as told,
late files, busy February). On the last Friday in March the record says which day-90
decisions the evidence supports under one day-90 rule; every option is costed side by side,
measured the same way. The canonical day-90 decision, the author's, is to keep all three
agents, with the next review in Week 78. Each run is scored on nine decisions and, separately,
passes or fails on its final decision. All people, agents, clients, prices and figures are
fictional. Educational code, not production software.
"""
import argparse

from maw.modules import portfolio, review, simulation
from maw.sim import kellbrook_ch15 as ch15


def ask(label, options):
    print(f"\n{label}")
    for n, key in enumerate(options, start=1):
        print(f"  {n}. {key}: {ch15.DESCRIPTIONS.get(key, ch15.WORLDS.get(key, ''))}")
    while True:
        answer = input("Your choice (number): ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        print("Please type one of the numbers shown.")


def handover_lines(f):
    out = [f"Role change {f['role_change']['id']}, {f['role_change']['when']}: "
           + "; ".join(f["role_change"]["lines"][:2] + f["role_change"]["lines"][4:6])]
    for agent, t in f["transfers"].items():
        verified = [x for x in t["evidence"] if x.startswith(("Verified", "hana before",
                                                              "hana after"))]
        out.append(f"{agent}: {t['id']}, handover {', '.join(t['handover'])}: "
                   + "; ".join(verified))
    out.append(f"Consultant's capacity: {f['consultant']['capacity'][0]} "
               f"({f['consultant']['capacity'][1]}); planned after the transfers "
               f"{f['consultant']['planned']}")
    out += [f"Duty left: {d} -> {to}" for d, to in f["duties"]]
    out.append("Still with Hana outside her team: " + (", ".join(f["residual"]) or "nothing"))
    out.append("Plumbline's routing now: " + ", ".join(f"{k} to {v}" for k, v in
                                                       sorted(f["routing"].items())))
    m = f["moved"]
    out.append("Moved from Hana from Week 53, each after a capacity check and with a handover "
               f"(review v1.0.9; checks {', '.join(m['capacity_checks'])}): Chapter 9's first "
               f"afternoon check {m['decisions']['first_afternoon_check']}, now held by "
               f"{m['review.holder(first_afternoon_check)']}; Teodor's escalation contact "
               f"{m['decisions']['escalations']}, now {m['review.escalation_contact(teodor)']}")
    return out


def capacity_lines(paths):
    out = []
    for w, row in paths.items():
        if not isinstance(w, int):
            continue
        out.append(f"{ch15.label(w)}: capacity_of {row['portfolio.capacity_of'][0]}; "
                   f"reviewer_load {row['portfolio.reviewer_load']}; plan_line "
                   f"{row['review.plan_line'][0]}; workforce_view "
                   f"{row['review.workforce_view'][0]} (team "
                   f"{', '.join(row['review.workforce_view team'])}); "
                   f"projected {row['review.projected']}; last measured week's plan line "
                   f"{row['review.last_measured']} (Week {w - 1})")
    m = paths["workmap.capacity"]
    out.append(f"workmap.capacity: planned {m['planned']} of available {m['available']} "
               f"(review {m['review']}); fits in practice: {m['fits_in_practice']}")
    out.append(f"simulation.allocate, 130 minutes for Hana: {paths['simulation.allocate']}")
    out.append(f"portfolio.transfer_review of 100 minutes to Hana: "
               f"{paths['portfolio.transfer_review']}")
    return out


def step_lines(wf):
    out = []
    for aid in ch15.AGENTS:
        have = simulation.steps(wf, aid)
        acts = simulation._kind(wf, simulation.ACTIVATION, aid)
        names = ("baseline", "objectives", "day-90 lines", "onboarding")
        tests = [t for t in wf.test_runs if t["agent_id"] == aid]
        work = simulation._kind(wf, simulation.WORK_TEST, aid)
        out.append(f"{aid}: " + "; ".join(
            f"{n} {have[k].decision_id if have[k] else 'missing'}"
            for n, k in zip(names, simulation.SEQUENCE))
            + f"; activated {ch15.describe(acts[0].decided_at) if acts else 'no'}; status "
              f"{wf.agents[aid].status}")
        out.append(f"   authority tests (Manager's Test Pack): "
                   + (f"{tests[0]['passed']} of {tests[0]['cases']}" if tests else "not run")
                   + "; work-quality test: " + (f"{simulation.line(work[0], 'Passed')}, "
                                               f"against {simulation.line(work[0], 'Against')}"
                                               if work else "not run"))
        if acts:
            out.append("   first measured cycle: "
                       + simulation.line(acts[0], "First measured cycle"))
    out += [f"Refused {when}: {about}: {why}" for when, about, why in wf.ch15["refusals"]]
    return out


def load_lines(wf):
    out = []
    for p in ch15.PEOPLE:
        cells = []
        for w in ch15.WEEKS:
            m = review.measured(wf, p, w)
            cap = portfolio.capacity_of(wf, p, w)[0]
            ooh = simulation.out_of_hours(wf, p, w)
            cells.append(f"{w}:{m['total'] if m else '-'}/{cap if cap is not None else '-'}"
                         + (f"+{ooh}ooh" if ooh else ""))
        out.append(f"{p}: " + " ".join(cells))
    out += [f"Finding: {f['person']} Week {f['week']}: {f['finding']} ({f['detail']}); "
            f"{f['verdict']}" for f in simulation.overload_findings(wf, ch15.PEOPLE, ch15.WEEKS)]
    return out


def reading_lines(sup):
    out = ["One rule (C15-06): stop if net share < 0.25 (checking, stopped items and "
           "correction more than three quarters of the hand time) and the work fits by hand; "
           "scale only if every scale line holds (net share >= 0.5 and the rest); an "
           "unresolved breach blocks scaling and keeping; a breach needing immediate "
           "restriction leaves only restrict or retire; otherwise keep or adjust."]
    for aid, v in sup["agents"].items():
        out.append(f"{aid}: supported {sorted(v['supported']) or 'none'}"
                   + (f"; blocked {', '.join(v['blocked'])}" if v["blocked"] else "")
                   + (f" ({v['note']})" if v["note"] else ""))
        for x in v["lines"]:
            out.append(f"   {x['id']} {x['role']:<13} {x['reads']:<26} {x['op']} "
                       f"{x['threshold']:<5} value {x['value']}: {x['state']}")
        for b in v["breaches"]:
            fix = "; ".join(f"{d} {t}: {c}" for d, t, c in b["correction"]) or "none"
            out.append(f"   Breach: {b['what']}, Week {b['week']}, value {b['value']} "
                       f"(limit {b['threshold']}): {b['class'].upper()}; items "
                       + (", ".join(f"{i} {st}" for i, st in b["items"]) or "none")
                       + f"; correction {fix}; breached again "
                       + (", ".join(map(str, b["breached_again"])) or "never")
                       + "; clean after: Weeks " + (", ".join(map(str, b["clean_after"]))
                                                    or "none"))
    out.append(f"Team: {sorted(sup['team'])}")
    return out


SHORT = {"hana": "Hana", ch15.SENIOR: "senior", ch15.SECOND: "second", "platform": "platform"}


def _cell(value):
    if isinstance(value, dict):
        return ", ".join(f"{SHORT.get(k, k)} {_cell(v)}" for k, v in value.items()) or "none"
    if isinstance(value, (list, tuple, set)):
        return "/".join(_cell(v) for v in value) or "none"
    return str(value)


def options_table(rows):
    """Every day-90 option in each world, side by side, measured the same way."""
    worlds = list(rows)
    width = 46
    out = ["   " + " | ".join(f"{w:<{width}}" for w in worlds)]

    def row(label, fn):
        out.append(f"   {label}")
        cells = [_cell(fn(rows[w])) for w in worlds]
        while any(cells):
            out.append("     " + " | ".join(f"{c[:width]:<{width}}" for c in cells))
            cells = [c[width:] for c in cells]
    row("Supported for the team", lambda o: o["team"])
    row("Supported for each agent", lambda o: o["supported"])
    for aid in ch15.AGENTS:
        row(f"Scale {aid} ({ch15.SCALE[aid][0]}): minutes after, by person", lambda o, a=aid:
            o["scale"][a]["after"])
        row(f"Scale {aid}: fits the lowest capacity recorded; supported", lambda o, a=aid: (
            o["scale"][a]["fits_lowest"], o["scale"][a]["supported"]))
    for aid in ch15.AGENTS:
        out.append(f"   Scale {aid} needs: {ch15.SCALE_NEEDS[aid]}")
    row("Scale: still unmeasured", lambda o: "business value of any added work")
    row("Adjust (where supported): choices", lambda o: o["adjust"]["choices"]
        if o["adjust"]["supported"] else "not supported")
    row("Adjust: minutes a week by person (last four weeks)", lambda o: o["adjust"]
        ["minutes_after"])
    row("Stop: one-time retirement minutes by person", lambda o: o["stop"]
        ["retirement_minutes_by_person"])
    row("Stop: holds at the end (must be 0)", lambda o: {a: len(h) for a, h in
                                                         o["stop"]["holds"].items()})
    row("Stop: minutes returning to people a week", lambda o: o["stop"]
        ["returning_minutes_a_week"])
    row("Stop: the returning work fits capacity", lambda o: o["stop"]["returning_fits"])
    row("Stop: supported", lambda o: o["stop"]["supported"])
    row("Extend (bounded, for contrast): owner, review week", lambda o: (
        o["extend"]["owner"], o["extend"]["review_week"]))
    row("Usage a week, last four weeks ($, fictional)", lambda o: o["usage_a_week"])
    out.append(f"   Stop keeps: {rows[worlds[0]]['stop']['kept']}; told outside the firm: "
               f"{'; '.join(rows[worlds[0]]['stop']['told_outside'])}")
    out.append(f"   Extend question: {rows[worlds[0]]['extend']['question']} Settled by: "
               f"{rows[worlds[0]]['extend']['settle']}. "
               f"{rows[worlds[0]]['extend']['scored_as'].capitalize()}.")
    return out


def score_lines(wf_by_world):
    out = []
    for world, wf in wf_by_world.items():
        s = ch15.score(wf)
        out.append(f"{world}: {s['passed']} of {s['of']}; exercise "
                   f"{'passed' if s['accepted'] else 'NOT PASSED'}")
        for r in s["criteria"]:
            out.append(f"   {r['criterion']:<12} {'pass' if r['passed'] else 'FAIL'}: "
                       f"{r['reasons'][0]}")
        out.append(f"   Acceptance (C15-07, apart from the nine): {s['acceptance'][0]}")
    return out


def report(world=ch15.CANONICAL_WORLD, choices=None, full=True):
    c = ch15._check(world, choices)
    canonical = world == ch15.CANONICAL_WORLD and c == ch15.CANONICAL_CHOICES
    wf = ch15.run_chapter15(world, c, day90=ch15.CANONICAL_DAY90)
    lines = [f"World: {world} ({ch15.WORLDS[world]})",
             "Your decisions: " + "; ".join(f"{k} {v}" for k, v in c.items())
             + (" (the canonical decisions)" if canonical else ""),
             f"Day 90: {ch15.CANONICAL_DAY90} ({ch15.CANONICAL_DAY90_TEXT})",
             f"Record: {len(wf.log)} events; log sha256 {ch15.log_hash(wf)}",
             "", "1. Week 53: what Hana leaves (C15-04)"]
    lines += ["   " + x for x in handover_lines(ch15.handover_figures(wf))]
    lines += ["", "1a. Frances's items: Harrowmere team, outside this simulation"]
    lines += [f"   {x['id']} (first due Week {x['first_due']}, due Week {x['due_week']}): "
              f"{x['status']}" for x in ch15.frances_items(wf)]
    lines += [f"   Gleaner brief {b}: awaiting its first review since Week 52 (dropped at the "
              "end of Chapter 14); the consultant's, outside this simulation"
              for b in ch15.pending_at_week52(wf)]
    lines += ["", "2. Hana's capacity on every path (C15-04; v1.0.8)"]
    lines += ["   " + x for x in capacity_lines(ch15.capacity_paths(wf))]
    lines += ["", "3. The work by hand, Weeks 53 and 54 (Chapter 2)"]
    lines += [f"   {t.task_id}: {t.timings} timings, {t.baseline_minutes:.1f} min each by hand, "
              f"{t.weekly_volume} a week; decided {t.assignment}" if t.timings else
              f"   {t.task_id}: not timed" for t in wf.tasks.values()]
    lines += ["", "4. Bringing each agent in (C15-01: baseline, objectives, day-90 lines, "
              "onboarding, activation)"]
    lines += ["   " + x for x in step_lines(wf)]
    lines += ["", "5. Day 30, Week 57: whose hours did the checking take? (Chapter 6)"]
    lines += [f"   {a}: {d['period']}: " + ", ".join(f"{p} {s}%" for p, s in
                                                     sorted(d["share"].items()))
              for a, d in wf.ch15["day30"].items()]
    lines += ["", "6. Minutes of agent work a week, measured / capacity (+ outside working hours)"]
    lines += ["   " + x for x in load_lines(wf)]
    e = ch15.evening_figures(wf)
    lines += ["", "7. The evening queue, Week 59 (C15-03; C15-10: out-of-hours work inside "
              "capacity, a scheduling and work-design failure, not an overload)",
              f"   {e['who']}: {e['items']} stopped items, {e['minutes']} minutes, from "
              f"{e['from']} to {e['to']}; {e['out_of_hours']} outside working hours; Week 59 "
              f"measured {e['measured']} of {e['capacity']}",
              "   Outside working hours, Weeks 60 to 64: " + ", ".join(
                  f"{w}: {n}" for w, n in e["after"].items()),
              "   Turnaround, question to answer sent (minutes): " + ", ".join(
                  f"{k} {v}" for k, v in e["turnaround"].items())]
    lines += [f"   Correction {d}: {t}" for d, t in e["corrections"]]
    lines += ["", "8. The day-90 reading, before any decision (the lines written in Week 55)"]
    lines += ["   " + x for x in reading_lines(ch15.day90_reading(wf))]
    if not full:
        return lines
    lines += ["", "9. Every day-90 option in each world, side by side (canonical decisions)"]
    lines += options_table({w: ch15.options(w) for w in ch15.WORLDS})
    lines += ["", "10. Decision quality: each world's evidence-supported decision (nine marks; "
              "the acceptance condition reported apart)"]
    lines += ["   " + x for x in score_lines({w: ch15.run_chapter15(
        w, day90=ch15.SUPPORTED_DAY90[w]) for w in ch15.WORLDS})]
    lines += ["", "11. Fixed policies across the worlds (marks out of 9; exercise passed or "
              "NOT PASSED)"]
    for name, d in ch15.POLICIES.items():
        got = {w: ch15.score(ch15.run_chapter15(w, day90=d)) for w in ch15.WORLDS}
        lines.append(f"   {name:<13} " + ", ".join(
            f"{w} {s['passed']} {'passed' if s['accepted'] else 'NOT PASSED'}"
            for w, s in got.items()))
    ld = ch15.leadership_decision()
    lines += ["", f"12. The Leadership Decision support (C15-05; world {ld['world']})",
              f"   Supported for the notes agent: {ld['supported']}; the second analyst's "
              "wish is recorded as a reason, not evidence",
              f"   Changing the practice leaves the lines unchanged: {ld['criteria_unchanged']}"
              f"; the supported set unchanged: {ld['supported_unchanged']}",
              f"   An extension without a question, owner, date and settling evidence: "
              f"{ld['unbounded_extension']}"]
    lines += [f"   {k}: {v}" for k, v in ld["options"].items()]
    lines += ["", f"{ch15.CANONICAL_DAY90_TEXT}. Compare what each option costs and what it "
              "leaves unmeasured; a final decision the evidence does not support fails the "
              "exercise; any stop is carried out as a retirement. Fictional figures; loaded "
              "rate $100.00 an hour."]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--world", choices=list(ch15.WORLDS))
    for key, opts in ch15.OPTIONS.items():
        parser.add_argument(f"--{key}", choices=list(opts))
    parser.add_argument("--canonical", action="store_true",
                        help="the canonical decisions, without prompts")
    args = parser.parse_args(argv)
    if args.canonical:
        world, choices = ch15.CANONICAL_WORLD, dict(ch15.CANONICAL_CHOICES)
    else:
        world = args.world or ask("Which world?", list(ch15.WORLDS))
        choices = {k: getattr(args, k) or ask(f"Decision: {k}", list(v))
                   for k, v in ch15.OPTIONS.items()}
    for line in report(world, choices):
        print(line)


if __name__ == "__main__":
    main()
