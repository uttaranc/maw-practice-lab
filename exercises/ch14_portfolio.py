"""Chapter 14 exercise: the portfolio, and retiring Relay.

Run from the repository folder:
    python -m exercises.ch14_portfolio
or choose without prompts:
    python -m exercises.ch14_portfolio --retirement staged --reminders cannot_be_established

It is Monday of Week 49. Four more teams join Frances's, five in all. You read the first
firm-wide inventory, decide how Relay is retired before its version loses standard support
at the end of December, and see how the treatment of its client reminders follows from what
the record holds. Every retirement option is printed side by side, measured the same way.
The canonical run is the author's ruling: staged retirement, and the reminders treated as
cannot_be_established; not_authorized stays runnable. Extended support is shown only for
comparison: it is noncompliant, running without a mandate. All people, agents, clients,
prices and figures are fictional. Educational code, not production software.
"""
import argparse

from maw.modules import portfolio
from maw.sim import kellbrook_ch14 as ch14

RETIREMENT = dict(ch14.RETIREMENT_OPTIONS)
REMINDERS = dict(ch14.REMINDER_TREATMENTS)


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


def inventory_lines(wf):
    out = []
    for r in portfolio.portfolio_view(wf):
        if r["origin"] != "kellbrook":
            out.append(f"{r['agent_id']:<10} {r['name']:<34} the client's own system")
            continue
        dep = r["dependencies"]
        out.append(f"{r['agent_id']:<10} {r['name']:<34} {r['team']:<22} owner {r['owner']:<17} "
                   f"mandate {r['mandate'] if r['mandate'] else 'none':<4} "
                   f"model {dep.get('model version', '-'):<7} "
                   f"pack {'yes' if r['test_pack'] else 'none'}"
                   + (f"  MISSING: {', '.join(r['missing'])}" if r["missing"] else ""))
    return out


def shared_lines(wf):
    out = []
    for kind, found in portfolio.shared_dependencies(wf).items():
        for value, x in found.items():
            if x["across_teams"]:
                out.append(f"{kind} {value}: {', '.join(a for _, a in x['agents'])} "
                           f"({len(x['teams'])} teams)")
    return out


def reviewer_lines(figures):
    out = []
    for p, f in figures.items():
        out.append(f"{p}: nominal {f['nominal_minutes']} min a week, available "
                   f"{f['available_minutes']}, carried by {f['carried_by']} {f['carried']}; "
                   f"capacity for agent work {f['capacity']}")
        for w, load in f["weeks"].items():
            teams = "; ".join(f"{t} planned {x['planned']}, projected {x['projected']}, measured "
                              f"{x['measured']}" for t, x in load["teams"].items()) or \
                "named as reviewer by no team"
            c = load["combined"]
            out.append(f"  Week {w}: {teams} | combined planned {c['planned']}, projected "
                       f"{c['projected']}, measured {c['measured']} of {load['capacity']}"
                       + (" | OVER: " + ", ".join(x.split(":")[0] for x in load["flags"])
                          + " exceed capacity; each team fits alone" if load["flags"]
                          else " | within"))
    return out


def transfer_lines(t):
    """C14-06: how Teodor's combined load was resolved, from the record."""
    if not t["transfer"]:
        return [f"No qualified capacity: the Procurement work is restricted ({t['restricted']})"]
    out = [f"Decision {t['transfer']} ({t['decided']}, {t['decided_by']}): {t['choice']}"]
    out += [f"  {x}" for x in t["evidence"]]
    out.append(f"Handover {t['handover']} ({t['handed_over_at']}): " + "; ".join(t["handed_over"]))
    out.append(f"pc01's named reviewer now: {t['pc01_reviewer']}")
    return out


def obligation_lines(rows):
    """C14-07: every review or other dated obligation due by the end of Week 52."""
    out = []
    for r in rows:
        if r["status"] == "completed":
            out.append(f"{r['id']} ({r['owner']}, due Week {r['due_week']}): completed "
                       f"{r['closed']} by {r['closed_by']} ({r['decision']}), "
                       f"{r['outcome']}; next Week {r['next_week']}")
        else:
            out.append(f"{r['id']} ({r['owner']}, first due Week {r['due_week']}): "
                       f"{r['status']}"
                       + (f" to Week {r['now_due_week']} by {r['deferred_by']} ({r['reason']}), "
                          "a recurring weekly check" if r["deferred"]
                          else ": NOT COMPLETED AND NOT DEFERRED"))
    return out


def restriction_lines(r):
    out = [f"Central restriction {r['restriction']}; notices to {r['notices']} teams"]
    for aid, x in r["agents"].items():
        out.append(f"{aid:<10} {x['team']:<22} client data {'yes' if x['client_data'] else 'no ':<3} "
                   f"restricted {'yes' if x['restricted'] else 'no ':<3} test pack "
                   f"{'yes' if x['test_pack'] else 'no ':<3} now {x['status_now']}"
                   + (f" (held by {', '.join(x['holds_now'])})" if x["holds_now"] else ""))
    out += [f"Refused at {t}: {a}: {why}" for t, a, why in r["refusals"]]
    return out


def authority_lines(a):
    ev = a["listing_event"]
    out = [f"Chapter 1 record (Part I), event {x['seq']} ({x['time']}, {x['type']}): " + ", ".join(
        f"{k} {v!r}" for k, v in x["fields"].items()) for x in ch14.week1_listing()]
    out.append(f"Brought into this record as a finding, event {ev['seq']} ({ev['time']}): "
               + ", ".join(f"{k} {v!r}" for k, v in ev["fields"].items()))
    out += [f"Mandates for Relay in the record: {a['mandates_for_relay'] or 'none'}",
            f"Authorizations in the record: {a['authorizations'] or 'none'}",
            f"Prohibitions in the record: {a['prohibitions'] or 'none'}",
            f"What the record holds: {a['evidence']} ({portfolio.EVIDENCE[a['evidence']]})",
            f"Treatments it allows: {', '.join(a['allowed'])}",
            f"Treatment in this run: {a['treatment']}"
            + (" (the author's ruling)" if a["ruled"] else " (alternative)"),
            f"External sending stopped: {', '.join(a['stopped_at'])}",
            f"Evidence preserved: {a['evidence_preserved']}"]
    if a["deficiency"]:
        d = a["deficiency"]
        out.append(f"Recorded separately ({d['id']}, an ordinary decision): {d['text']}")
    if a["incident"]:
        i = a["incident"]
        out.append(f"Incident {i['id']}: {i['status']}, {i['kind']}; contained; told "
                   f"{', '.join(i['notices'])}; still needs {', '.join(i['missing'])}")
    return out


MEASURES = (("Compliance", lambda f: f["compliance"]),
            ("Relay at the end of Week 52", lambda f: f["relay_status"]),
            ("Recorded as a retirement", lambda f: "yes" if f["recorded_as_retirement"] else "no"),
            ("Holds the safeguard names", lambda f: len(f["holds"])),
            ("Duties without a disposition", lambda f: len(f["without_disposition"])),
            ("Handoffs not re-pointed", lambda f: len(f["handoffs_unmoved"])),
            ("Required notices not made", lambda f: len(f["notices_missing"])),
            ("Access items remaining", lambda f: len(f["access_remaining"])),
            ("Replacement fit", lambda f: "; ".join(f"{k} {', '.join(v)}" for k, v in
                                                    f["replacements"].items()) or "none"),
            ("Parallel-run tests passed", lambda f: sum(f["parallel_tests"].values())),
            ("External action carried over", lambda f: "yes" if f["external_carried_over"]
             else "no"),
            ("People's minutes on the steps", lambda f: f["minutes"]),
            ("People's cost", lambda f: f"${f['people_cost']}"),
            ("Fee", lambda f: f"${f['fee']}"),
            ("Total cost", lambda f: f"${f['total_cost']}"),
            ("Replacement minutes a week, W51/W52", lambda f: "; ".join(
                f"{k} {'/'.join(map(str, v))}" for k, v in f["replacement_minutes_a_week"].items())
             or "none"),
            ("Hana measured W49 to W52 (of 480)", lambda f: "/".join(
                str(v) for v in f["hana_measured"].values())),
            ("Running without a mandate at the end", lambda f: "yes" if f["mandate_missing"]
             else "no"),
            ("After the record", lambda f: f["after_the_record"]))


def options_table(options):
    keys = list(options)
    out = []
    for label, fn in MEASURES:
        out.append(f"  {label}:")
        for k in keys:
            out.append(f"      {k:<17} {fn(options[k])}")
    return out


def readiness_lines(wf):
    out = []
    for r in portfolio.parallel_results(wf, wf.ch14["rid"], ch14.PARALLEL_WEEKS):
        out.append(f"{r['number']}. {r['test']}: {'pass' if r['passed'] else 'FAIL'}")
        out += [f"     {x}" for x in r["detail"]]
    return out


def report(retirement, reminders):
    """Every line the exercise prints, for the choices given."""
    wf = ch14.run_chapter14({"retirement": retirement, "reminders": reminders})
    f = ch14.retirement_figures(wf)
    canonical = {"retirement": retirement, "reminders": reminders} == ch14.CANONICAL_CHOICES
    lines = [f"Your decisions: retirement {retirement}; reminders {reminders}"
             + (" (the canonical run: the author's rulings)" if canonical else " (an alternative)")
             + (f"; extended support is {ch14.NONCOMPLIANT}" if retirement == "extended_support"
                else ""),
             "", "1. The firm-wide inventory, Week 49"]
    then = ch14.as_of(wf, ch14.INVENTORY_AT)
    lines += ["   " + x for x in inventory_lines(then)]
    lines += ["", "2. What the agents share across teams, Week 49"]
    lines += ["   " + x for x in shared_lines(then)]
    lines += ["", "3. One reviewer in two teams (C14-03)"]
    lines += ["   " + x for x in reviewer_lines(ch14.reviewer_figures(wf))]
    lines += ["", "3a. Teodor's combined load, resolved inside the Procurement team (C14-06)"]
    lines += ["   " + x for x in transfer_lines(ch14.transfer_figures(wf))]
    lines += ["", "4. Relay's client reminders: what the record holds (C14-01)"]
    lines += ["   " + x for x in authority_lines(ch14.authority_finding(wf))]
    lines += ["", "5. Week 50: a shared change and a central stop (C14-04)"]
    lines += ["   " + x for x in restriction_lines(ch14.restriction_figures(wf))]
    lines += ["", f"6. Retirement readiness: the five parallel-run tests ({retirement})"]
    lines += ["   " + x for x in readiness_lines(wf)]
    lines += ["", "7. What still holds Relay"] + ["   " + x for x in (f["holds"] or ["nothing"])]
    lines += ["", f"8. Every retirement option, side by side (reminders {reminders})"]
    lines += options_table(ch14.retirement_options(reminders))
    lines += ["", "9. Reviews and other dated obligations due by the end of Week 52 (C14-07)"]
    lines += ["   " + x for x in obligation_lines(ch14.obligation_status(wf))]
    lines += ["", "Staged retirement is the approved canonical choice. Extended support is "
              f"labeled \"{ch14.NONCOMPLIANT}\": vendor support is not operational authority "
              "(Chapter 4), so it is not a legitimate way to keep Relay operating, and its costs "
              "are shown only for comparison. Compare what each option costs and what it leaves. "
              "Fictional figures; loaded rate $100.00 an hour."]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--retirement", choices=list(RETIREMENT))
    parser.add_argument("--reminders", choices=list(REMINDERS))
    args = parser.parse_args(argv)
    retirement = args.retirement or ask("How is Relay retired?", RETIREMENT)
    reminders = args.reminders or ask("How are Relay's client reminders treated?", REMINDERS)
    for line in report(retirement, reminders):
        print(line)


if __name__ == "__main__":
    main()
