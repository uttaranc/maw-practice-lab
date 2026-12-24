"""Chapter 13 exercise: the economics of your agentic team.

Run from the repository folder:
    python -m exercises.ch13_economics
or choose without prompts:
    python -m exercises.ch13_economics --capacity extend_analyst --trial expire

It is Monday of Week 46. You make Frances's two decisions: how Teodor's load comes within
plan (the capacity follow-up, with no fourth deferral), and in Week 48 what happens to the
posting trial. Then you answer Anjali's question: what has the year been worth? The lab
gives four lines, not one number. All people, agents, clients, prices and figures are
fictional. No option is marked correct. Educational code, not production software.
"""
import argparse

from maw.modules import economics
from maw.sim import kellbrook_ch13 as ch13

CAPACITY = dict(ch13.CAPACITY_OPTIONS)
TRIAL = dict(ch13.TRIAL_OPTIONS)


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


def _f(fig):
    v, unit = fig["value"], fig["unit"]
    if isinstance(v, str) or v is None or unit == "money":
        return f"{v} [{fig['evidence']}]"
    return f"{v} {unit} [{fig['evidence']}]"


def opening_lines():
    return ["Week 45 measured (minutes of agent work): teodor 280 of his approved 255 (25 over); "
            "hana 479 of 480; the research desk's analyst 105 (transferred, not eliminated); "
            "Hana and Teodor with the analyst 864 of 840",
            "D035-F, the capacity follow-up: first due Week 37, rescheduled three times, due "
            "now; no fourth deferral",
            "D064, the flagging request: unanswered, overdue since Week 38, escalated since "
            "Week 41; Edmund raises it with Maud at this review",
            "Usage logging starts now (Week 46, Monday 11:20). Nothing earlier has a usage "
            "record: earlier usage is unknown, not zero"]


def capacity_lines(o):
    c = o["capacity"]
    lines = [c["label"]]
    lines.append("   Person      " + "  ".join(f"W{w}" for w in ch13.WEEKS) + "   plan")
    for p in ch13.PEOPLE:
        plan = {"teodor": "/".join(str(c["plan"]["teodor"][w]) for w in ch13.WEEKS),
                "hana": "480"}.get(p, "-")
        lines.append(f"   {p:<10} " + "  ".join(f"{c['rows'][p][w]:>3}" for w in ch13.WEEKS)
                     + f"   {plan}")
    lines.append("   g02 review " + "  ".join(f"{c['rows']['client_agent_g02'][w]:>3}"
                                             for w in ch13.WEEKS) + "   (flagged items)")
    lines.append("   Hana+Teodor " + "  ".join(f"{c['team'][w]:>3}" for w in ch13.WEEKS)
                 + "   735")
    lines.append("   with analyst" + "  ".join(f"{c['with_analyst'][w]:>4}" for w in ch13.WEEKS)
                 + "   840")
    lines.append("   Research desk, logged and unlogged transfers: " + ", ".join(
        f"W{w} {n}" for w, n in c["research_desk_total"].items()))
    lines.append("   Development, not agent work: " + "; ".join(
        f"{p} " + ", ".join(f"W{w} {n}" for w, n in d.items())
        for p, d in c["development_not_agent_work"].items()))
    f = o["follow_up"]
    lines.append(f"   D035-F at the end: {'open' if f['open'] else 'closed'}; deferrals "
                 f"{f['deferrals']} (none added); carried {f['times_carried']}"
                 + (f"; escalated, raised with {f['raise_with']}" if f["escalated"] else ""))
    if c["intervention_weeks"]:
        lines.append("   Chapter 11's condition met; Frances took the watch in Week(s) "
                     + ", ".join(map(str, c["intervention_weeks"])))
    lines.append(f"   What it leaves open: {o['leaves_open']}")
    return lines


def capacity_table(rows):
    lines = ["   Option             Teodor W46-48  Hana W46-48   Desk W46-48  Frances  Team "
             "W46-48   People cost  Usage  Gross/net W46-48"]
    for r in rows:
        m = r["minutes"]
        lines.append(f"   {r['option']:<18} " + "/".join(str(m["teodor"][w]) for w in ch13.WEEKS)
                     + "    " + "/".join(str(m["hana"][w]) for w in ch13.WEEKS) + "   "
                     + "/".join(str(r["research_desk"][w]) for w in ch13.WEEKS) + "   "
                     + "/".join(str(m["frances"][w]) for w in ch13.WEEKS) + "  "
                     + "/".join(str(r["team"][w]) for w in ch13.WEEKS) + "  "
                     + f"{r['people_cost_total']:>9}  {r['usage']:>5}  "
                     + f"{r['gross_w46_48']}/{r['net_w46_48']}")
    for r in rows:
        moved = "; ".join(f"{k}: {w} ({a} -> {b or 'nobody'}, {g if k == 'removed' else n} "
                          f"min a week, {d})" for k, w, a, b, g, n, d in r["time_moved"]
                          if k != "undone") or "nothing moves"
        lines.append(f"   {r['option']}: {moved}")
        lines.append(f"      leaves open: {r['leaves_open']}")
    return lines


def trial_table(rows):
    lines = ["   Option   Hana Plumbline read W46/W47/W48/W49-Mon  Hana W48  Postings  Refused  "
             "One-off min  Plumbline per outcome  Plumbline after"]
    for r in rows:
        h = r["hana_read"]
        read = f"{h[46]}/{h[47]}/{h[48]}/{h[49]}"
        lines.append(f"   {r['option']:<8} {read:<38} {r['hana_week48']:>8}  "
                     f"{len(r['postings_from_week46']):>8}  {r['refused']:>7}  "
                     f"{sum(r['one_off_minutes'].values()):>11}  "
                     f"{str(r['plumbline_cost_per_outcome']):>21}  {r['plumbline'][0]} "
                     f"v{r['plumbline'][1]}; expires {r['expires'] or '-'}")
    lines.append("   Reading time saved by posting, any option: 0 (Hana reads every posted "
                 "status)")
    lines.append(f"   Speed to the client: {rows[0]['speed_to_client']}")
    return lines


def measures_lines(e):
    m = e["four_measures"]
    g, n, r, b = (m["gross_time_saved"], m["net_released_capacity"],
                  m["realized_financial_savings"], m["business_value"])
    lines = [f"Recorded weeks {e['year_weeks'][0]} to {e['year_weeks'][-1]} "
             f"({len(e['year_weeks'])} weeks hold agent work; unrecorded weeks are not "
             "estimated)",
             f"1. Gross time saved: {_f(g['total'])}",
             f"      briefs {_f(g['brief'])}", f"      {g['brief']['basis']}",
             f"      summaries {_f(g['summary'])}"]
    lines += [f"      unmeasured: {k}: {v['basis']}" for k, v in g["unmeasured"].items()]
    lines += [f"      {x}" for x in g["assumptions"]]
    lines += [f"2. Net released capacity: {_f(n['value'])}",
              f"      adjusted for Frances's weekly review: {_f(n['adjusted'])}",
              f"      created: {_f(n['created'])}; by person " + ", ".join(
                  f"{p} {v}" for p, v in n["created_by_person"].items())]
    lines += [f"      not included: {x}" for x in n["not_included"]]
    lines += [f"3. Realized financial savings: {_f(r['value'])}",
              f"4. Business value: in money {_f(b['in_money'])}"]
    lines += [f"      measured: {_f(x)} ({x['basis']})" for x in b["measured_outcomes"]]
    lines += [f"      not measured: {x['basis']}" for x in b["not_measured"]]
    lines.append("   The four are different claims. They are not added.")
    return lines


def cost_lines(e):
    c = e["operating_costs"]
    lines = [f"Usage {_f(c['usage'])}", f"Platform licence {_f(c['platform_fee'])}",
             f"People's time around the agents {_f(c['human_time'])}",
             f"Frances's weekly review {_f(c['review_estimate'])}",
             f"All technology spend, usage and licence {_f(c['technology_spend'])}",
             f"People's time against all technology spend: {c['human_to_technology_ratio']} "
             f"times; more than usage and licence together: "
             f"{c['human_exceeds_usage_and_fee']}",
             f"People's time against usage alone: {c['human_to_usage_ratio']} times (usage "
             "only, the licence left out; not the cost of the technology)",
             f"Annualized operating cost {_f(c['annualized_operating_cost'])}",
             f"Annualized, adjusted for Frances's weekly review "
             f"{_f(c['annualized_adjusted'])}"]
    r = e["four_measures"]["realized_financial_savings"]["value"]
    lines.append(f"Did any saving become financial? {r['value']} ({r['basis']})")
    return lines


def per_outcome_lines(e):
    lines = []
    for a, c in e["cost_per_outcome"].items():
        lines.append(f"{a}, {c['period']}: {c['numerator']['value']} / "
                     f"{c['denominator']['value']} = {c['per_outcome']['value']} per accepted, "
                     f"correct outcome ({c['minutes_per_outcome']} min of people's time each)")
        for x in c["numerator_items"]:
            m = f"{x['minutes']} min, " if x["minutes"] is not None else ""
            lines.append(f"      + {x['item']}: {m}{x['cost']} [{x['evidence']}]")
        lines += [f"      denominator: {k} {v}" for k, v in c["denominator_items"].items()]
        lines += [f"      excluded: {k} {v}" for k, v in c["excluded_from_denominator"].items()]
    lines.append(f"Not comparable: {economics.NOT_COMPARABLE}")
    s = e["shared"]
    lines.append(f"Shared costs, allocated once: {s['rule']}")
    for k, v in s["allocation"].items():
        lines.append(f"      {k} {s['pool'][k]['value']}: " + ", ".join(
            f"{a} {x}" for a, x in v.items()))
    for a, c in e["cost_per_outcome_human_only_32_45"].items():
        lines.append(f"{a}, {c['period']}, human effort only (usage unknown): "
                     f"{c['numerator']['value']} / {c['denominator']['value']} = "
                     f"{c['per_outcome']['value']}")
    return lines


def time_lines(e):
    return [f"{r['class']}: {r['what']} ({r['from'] or '-'} to {r['to'] or '-'}, "
            f"{r['minutes_taken'] if r['class'] != 'removed' else r['minutes_given']} min a "
            f"week from Week {r['from_week']}; {r['decision']})" for r in e["where_time_went"]]


def flag_lines(e):
    f = e["flagging"]
    return ([f"Original weekly review: {_f(f['original_weekly_review'])}",
             f"Avoided so far: {_f(f['avoided_so_far'])}"] +
            [f"Flagged review, Week {w}: {_f(x)} ({x['basis']})"
             for w, x in f["flagged_review_workload"].items()] +
            [f"Sustainable net capacity released: {_f(f['sustainable_net_capacity_released'])}",
             f"Realized financial savings: {_f(f['realized_financial_savings'])}"] +
            f["classification"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--capacity", choices=list(CAPACITY))
    parser.add_argument("--trial", choices=list(TRIAL))
    args = parser.parse_args(argv)
    print("\n1. Week 46, Monday: where things stand")
    for line in opening_lines():
        print("   " + line)
    capacity = args.capacity or ask("How does Teodor's load come within plan?", CAPACITY)
    trial = args.trial or ask("In Week 48, what happens to the posting trial?", TRIAL)
    o = ch13.outcome({"capacity": capacity, "trial": trial})
    print(f"\n2. Your decisions: {capacity}; {trial}")
    print("\n3. Weeks 46 to 48, measured")
    for line in capacity_lines(o):
        print("   " + line)
    print("\n4. Every capacity option, side by side (trial as Frances decided: expire)")
    for line in capacity_table(ch13.capacity_options()):
        print(line)
    print("\n5. Week 48: every trial option, side by side (capacity as Frances decided: "
          "extend_analyst)")
    for line in trial_table(ch13.trial_options()):
        print(line)
    e = o["economics"]
    print("\n6. The four measures")
    for line in measures_lines(e):
        print("   " + line)
    print("\n7. What it cost to run, Weeks 46 to 48")
    for line in cost_lines(e):
        print("   " + line)
    print("\n8. Cost per accepted outcome")
    for line in per_outcome_lines(e):
        print("   " + line)
    print("\n9. Where the time went")
    for line in time_lines(e) + flag_lines(e):
        print("   " + line)
    print("\n10. What Frances reports to Anjali")
    for line in o["report"]:
        print("   " + line)
    print("\nFrances chose: extend the analyst's minutes, and let the posting trial expire. "
          "No option is marked correct: compare what each cost and what it left open. "
          f"Fictional figures; loaded rate {economics.LOADED_RATE_PER_HOUR} an hour, platform "
          f"licence {economics.PLATFORM_FEE_PER_WEEK} a week.")


if __name__ == "__main__":
    main()
