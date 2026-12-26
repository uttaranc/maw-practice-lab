"""Chapter 13: every laboratory figure the chapter prints is produced by the laboratory.

Each test reads the figure from the run with Frances's two decisions (extend the analyst; let
the posting trial expire) or from the option named, and checks that the chapter prints the same
figure. It also pins the author's rulings for Chapter 13 (MAW-D101, MAW-D102, MAW-D104): the
central message appears once, at the turn; the four measures are never summed; the research
passage cites the March 2026 revision and carries no numbers from the study held for
verification; the evidence gap is phrased as ruled; no option is labeled correct; the
chapter-end order of Chapters 9 to 12; one tool; the prose word range; no dashes, no internal
codes and no decision ids; and no number outside the pinned set. Figures from the cited
studies are checked against the evidence register, not the laboratory.
"""
import re
import unittest
import zipfile
from decimal import Decimal
from pathlib import Path

from maw.core.clock import describe
from maw.modules import economics
from maw.sim import kellbrook_ch12 as ch12
from maw.sim import kellbrook_ch13 as ch13

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch13.md").read_text(encoding="utf-8")
BODY = CHAPTER.split("\n## Notes")[0]
NOTES = CHAPTER.split("\n## Notes")[1]
CENTRAL = ("Saving time is not the same as creating value. A manager must be able to show where "
           "the time went and what it achieved.")
QUESTION = ("when an agent saves time, how does a manager establish whether the organization has "
            "actually gained economic value?")
GAP = ("Our search did not identify a sufficiently transparent study measuring financial returns "
       "from autonomous agents in established firms.")


def prose_words(text):
    """Counted as for Chapters 9 to 12: excluding headings, tables, code, captions,
    Implementation titles, Notes and References."""
    text = re.sub(r"```.*?```", "", text.split("\n## Notes")[0], flags=re.S)
    kept = []
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("#") or s.startswith("|") or s.startswith("**Implementation"):
            continue
        if s.startswith("*") and s.endswith("*") and not s.startswith("**"):
            continue
        kept.append(s)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.:,]*", " ".join(kept)))


def section(heading, level="###"):
    return CHAPTER.split(f"{level} {heading}\n")[1].split(f"\n{level} ")[0].split("\n## ")[0]


def row(text, label):
    lines = [l for l in text.split("\n") if l.startswith(f"| {label}")]
    if len(lines) != 1:
        raise AssertionError(f"{label}: {len(lines)} rows")
    return [c.strip() for c in lines[0].split("|")[1:-1]]


def n(x):
    return f"{x:,}"


def usd(x):
    return f"${Decimal(x):,.2f}"


class ProseFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = ch13.outcome(ch13.CANONICAL_CHOICES)
        cls.wf = ch13.run_chapter13(ch13.CANONICAL_CHOICES)
        cls.e = cls.o["economics"]
        cls.cap = {r["option"]: r for r in ch13.capacity_options()}
        cls.trial = {r["option"]: r for r in ch13.trial_options()}

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_the_flagging_agreement_comes_first(self):
        wf = self.wf
        a, check = wf.decisions[wf.ch13["agreement"]], wf.decisions[wf.ch13["arrangement_check"]]
        self.assertEqual((a.decided_by, describe(a.decided_at)), ("maud", "Week 46, Monday 11:30"))
        self.assertIn("Recorded by: edmund", a.evidence)
        self.assertIn("Closes D064", check.evidence)
        self.assertEqual(check.decided_by, "frances")
        self.assertIn(f"({economics.FLAG_REVIEW_MINUTES} min each", " ".join(a.evidence))
        self.printed("the request Frances Arden had made in Week 37",
                     "overdue since Week 38 and escalated since Week 41",
                     "Edmund recorded the agreement before anything else, with four responsibilities",
                     "Maud owned the arrangement at Harrowmere",
                     "Edmund confirmed the agreement and what it asked of the client",
                     "Teodor Corwin would review each flagged recommendation, at about 15 minutes each",
                     "Frances would watch the workload and whether the arrangement worked",
                     "Only once the agreement was on the record did the request close",
                     "An agreement is not yet an arrangement that works.")
        self.assertLess(BODY.index("Edmund recorded the agreement"), BODY.index("Frances chose to ask Edmund"))

    def test_the_capacity_decision_and_its_history(self):
        wf = self.wf
        d = wf.decisions[wf.ch13["capacity_decision"]]
        self.assertEqual(describe(d.decided_at), "Week 46, Monday 11:30")
        self.assertIn("first due Week 37, rescheduled 3 times (to Week 39 (D063), to Week 42 (D069), "
                      "to Week 46 (D090)), 9 weeks since its first date", d.evidence[0])
        self.assertIn("teodor 280 of 255 (25 over)", d.evidence[1])
        self.printed("first been due in Week 37", "She had moved it to Week 39, then to Week 42, then to Week 46",
                     "it was now nine weeks old. There would be no fourth deferral.",
                     "Teodor had measured 280 minutes of agent work in Week 45 against the 255",
                     "The 255 was his plan, set in March. The 280 was Chapter 11's estimate",
                     "Staying under the threshold is not being within plan.",
                     "25 minutes over his plan")
        self.assertEqual([ch12.week_line(wf, "teodor", w) for w in (42, 43, 44, 45)], [280] * 4)
        self.printed("Teodor had sat at 280 for four weeks")
        ans = wf.decisions["D133"]
        self.assertEqual((ans.decided_by, describe(ans.decided_at)), ("edmund", "Week 46, Monday 12:00"))
        alloc = wf.decisions["D134"]
        self.assertEqual(describe(alloc.decided_at), "Week 46, Monday 12:15")
        self.assertEqual(ch13.EXTEND["minutes"], 42)
        self.printed("Edmund approved at noon", "at a quarter past twelve",
                     "The desk's extra 42 minutes were transferred work and a cost, not a saving")
        c = self.o["capacity"]
        self.assertEqual((c["rows"]["hana"][46], ch13.PLAN["hana"]), (474, 480))
        w45 = sum(ch12.week_line(wf, p, 45) for p in ("hana", "teodor", ch13.ANALYST))
        self.assertEqual((c["with_analyst"][46], w45), (859, 864))
        self.assertEqual((c["rows"]["teodor"][46], self.o["follow_up"]["open"]), (238, False))
        closed = [x for x in wf.decisions.values() if x.choice.startswith("Capacity follow-up D035-F closed")]
        self.assertEqual(describe(closed[0].decided_at), "Week 47, Monday 11:30")
        self.printed("Hana Liu stayed at her limit, 474 of her 480.",
                     "measured 859 minutes in Week 46, against 864 the week before",
                     "Teodor measured 238 that week, within his 255, and at the Week 47 review the follow-up closed")

    def test_capacity_options_table(self):
        table = section("Two decisions at the review")
        labels = {"extend_analyst": "**Extend the analyst.**", "remove_work": "**Remove work.**",
                  "change_plan": "**Change the plan.**", "accept_bounded": "**Accept it for a fixed period.**",
                  "pause_development": "**Pause development.**"}
        for option, label in labels.items():
            r, cells = self.cap[option], row(table, label)
            t = r["minutes"]["teodor"]
            self.assertEqual(cells[1], ", ".join(str(t[w]) for w in ch13.WEEKS) + f" ({r['teodor_plan'][46]})", option)
            self.assertEqual(cells[2], str(r["research_desk"][46]), option)
            f = r["follow_up"]
            self.assertEqual(cells[3], "Open, escalated in Week 48" if f["open"] and f["escalated"]
                             else "Closed in Week 47", option)
            self.assertEqual(cells[4], "Week 47" if r["intervention"] else "No", option)
        self.assertEqual(self.cap["change_plan"]["minutes"]["teodor"][47], 295)
        self.assertEqual(self.cap["change_plan"]["intervention"], [48])
        self.assertEqual(ch13.MAILBOX["minutes"], 50)
        self.assertEqual((ch13.BOUND_END, ch13.PAUSE_UNTIL), (50, 50))
        moved = [x for x in self.cap["pause_development"]["time_moved"] if x[0] == "transferred"]
        self.assertEqual((moved[0][3], moved[0][5]), ("frances", 45))
        cost = {k: r["people_cost_total"] for k, r in self.cap.items()}
        mins = {k: sum(r["people_minutes_by_week"].values()) for k, r in self.cap.items()}
        self.assertEqual(len({cost[k] for k in cost if k != "remove_work"}), 1)
        self.assertEqual(cost["extend_analyst"] - cost["remove_work"], Decimal("525.00"))
        self.assertEqual(mins["extend_analyst"] - mins["remove_work"], 315)
        self.assertEqual((mins["extend_analyst"], mins["remove_work"]), (2937, 2622))
        self.printed("Only removing work lowers it: 315 fewer minutes over the three weeks, $525 at the loaded rate",
                     "it gives up a brief whose value nobody has measured",
                     "leave Teodor at 295 in Week 47", "Frances takes the watch in Week 48",
                     "It is an operational responsibility", "that person's time enters the calculation",
                     "Changing the plan still closes the follow-up, because it is judged against the new plan of "
                     "305; the threshold of 280 is a separate control, and it still applies.",
                     "with the posting trial as Frances later decided it")
        self.assertEqual(self.cap["extend_analyst"]["minutes"]["analysts"][46], 147)

    def test_anjali_and_the_report_date(self):
        ask = [x for x in self.wf.issues if x["raised_by"] == "anjali"][0]
        self.assertEqual(describe(ask["time"]), "Week 46, Tuesday 09:00")
        self.assertIn("One number for the board", ask["about"])
        r = self.wf.decisions[self.wf.ch13["report"]]
        self.assertEqual(describe(r.decided_at), "Week 49, Monday 11:15")
        self.printed("On Tuesday at nine Anjali Nandakumar, Kellbrook's chief executive",
                     "one number she could take to the board",
                     "Frances said she would bring her answer on Monday of Week 49",
                     "she wanted Week 48 fully measured before she reported on it",
                     "On Monday of Week 49, at a quarter past eleven, with Week 48 fully measured")

    def test_gross_time_saved(self):
        g = self.e["four_measures"]["gross_time_saved"]
        b = economics.BASELINES
        self.assertEqual((b["brief"]["timings"], b["brief"]["minutes"], b["summary"]["timings"],
                          b["summary"]["minutes"], b["brief"]["manual_volume"]), (15, 80, 2, 240, 12))
        self.assertEqual((g["total"]["value"], g["brief"]["value"], g["summary"]["value"]), (36400, 29680, 6720))
        self.assertIn("371 briefs counted x 80 min", g["brief"]["basis"])
        self.assertIn("846 accepted at first review in these weeks, of which 822 still correct", g["brief"]["basis"])
        self.assertIn("28 summaries x 240 min", g["summary"]["basis"])
        self.assertEqual((len(self.e["year_weeks"]), self.e["year_weeks"][0], self.e["year_weeks"][-1]), (38, 10, 48))
        self.assertEqual(round(36400 / 60), 607)
        self.assertEqual(sorted(economics.UNMEASURED_WORK), ["analysis", "posting", "watch_gathering"])
        for k in ("brief", "summary", "total"):
            self.assertEqual(g[k]["evidence"], economics.BASELINE_ESTIMATE, k)          # C13-10
        self.assertIn("complexity assumed comparable to February's manual briefs, not measured",
                      economics.BASELINE_ESTIMATE)
        self.printed("15 research briefs averaging 80 minutes", "timed twice, averaging 240",
                     "no week counted more than twelve", "Of 846 accepted over the year, 24 were later found wrong",
                     "If they were simpler, the figure is too high.",
                     "it was an estimate based on a baseline: the February timings were measured, but their fit to "
                     "Gleaner's briefs was assumed",
                     "Over the 38 weeks in which the record holds agent work, from Week 10 to Week 48, that came to "
                     "36,400 minutes, about 607 hours: 371 briefs at 80 minutes and 28 summaries at 240")

    def test_net_released_capacity(self):
        nrc = self.e["four_measures"]["net_released_capacity"]
        self.assertEqual((nrc["value"]["value"], nrc["created"]["value"]), (6092, 30308))
        table = section("What the agents created")
        for label, key in (("Hana", "hana"), ("Teodor", "teodor"), ("Platform team", "platform"),
                           ("Research desk", "analysts"), ("Frances", "frances"), ("Edmund", "edmund"),
                           ("Julia Brandt", "julia")):
            self.assertEqual(row(table, label + " |")[1], n(nrc["created_by_person"][key]), label)
        self.assertEqual(row(table, "**Created in all**")[1], "**30,308**")
        self.assertEqual(row(table, "Gross time saved, a baseline-based estimate")[1], "36,400")
        self.assertEqual(row(table, "**Net released capacity, a baseline-based estimate**")[1], "**6,092**")
        self.assertEqual(nrc["value"]["evidence"], economics.NET_ESTIMATE)              # C13-10
        self.assertEqual(nrc["created"]["evidence"], economics.MEASURED_EFFORT)
        # C13-06: the adjusted estimate sits beside the figure from logged minutes, which is unchanged
        self.assertEqual((nrc["adjusted"]["value"], nrc["review_estimate"]["value"]), (5522, 570))
        self.assertEqual(nrc["adjusted"]["evidence"], economics.ADJUSTED_ESTIMATE)
        self.assertEqual(570, economics.REVIEW_MINUTES_ESTIMATE * len(self.e["year_weeks"]))
        self.assertEqual(row(table, "Net, adjusted for Frances's weekly review (estimated)")[1], "5,522")
        self.assertEqual(round(6092 / 60), 102)
        self.printed("6,092 minutes, about 102 hours across the year, a sixth of the first number",
                     "an estimate based on the February baseline, less measured effort",
                     "beside the figure from logged minutes she put an adjusted estimate: 15 minutes in each of the "
                     "38 weeks, 570 in all, leaves 5,522",
                     "The minutes created are measured effort; gross and net are estimates")

    def test_where_the_time_went_and_flagging(self):
        rows = {r["decision"]: r for r in self.e["where_time_went"]}
        self.assertEqual((rows["D035"]["to"], rows["D035"]["from_week"]), ("hana", 35))
        self.assertEqual((rows["D069"]["to"], rows["D069"]["from_week"]), ("analysts", 39))
        self.assertEqual((rows["D134"]["to"], rows["D134"]["from_week"]), ("analysts", 46))
        self.assertEqual(rows["D063"]["class"], "removed")
        f = self.e["flagging"]
        self.assertEqual((f["original_weekly_review"]["value"], f["avoided_so_far"]["value"]), (45, 540))
        self.assertEqual(f["avoided_so_far"]["evidence"], economics.PLANNED)
        self.assertEqual({w: x["value"] for w, x in f["flagged_review_workload"].items()}, {46: 0, 47: 15, 48: 0})
        self.assertEqual(f["sustainable_net_capacity_released"]["value"], "not established")
        self.assertEqual(f["realized_financial_savings"]["value"], "none demonstrated")
        self.printed("Chapter 2 began with a baseline because the time would go somewhere",
                     "went to Hana in Week 35, a second went to the research desk in Week 39",
                     "Until Week 36 Teodor had spent 45 minutes each week",
                     "The summary was removed. Noticing which recommendations mattered was transferred",
                     "was left undone, without anyone knowing",
                     "those minutes were avoided by decision, 540 of them by Week 48",
                     "Flagged-review time could be measured only from Week 46",
                     "one item in Week 47, a carrier recommendation at Depot 3 that took Teodor 15 minutes",
                     "Sustainable net capacity released was not yet established, and no financial saving was shown.",
                     "Zero flagged is an absence, not evidence that nothing needed Kellbrook's view")

    def test_running_costs(self):
        c = self.e["operating_costs"]
        table = section("What it cost to run")
        tasks = [x for x in economics.usage_rows(self.wf, economics.USAGE_FROM, ch13.END)
                 if x["work_week"] in ch13.WEEKS and x["agent_id"] in economics.AGENTS]
        self.assertEqual(len(tasks), 102)
        self.assertEqual(row(table, "Agent usage, 102 tasks")[1], usd(c["usage"]["value"]))
        self.assertEqual(row(table, "Platform license")[1], usd(c["platform_fee"]["value"]))
        self.assertEqual(row(table, f"People's time around the agents, {n(c['human_minutes']['value'])} minutes")[1],
                         usd(c["human_time"]["value"]))
        self.assertEqual(row(table, "Frances's weekly review")[1], usd(c["review_estimate"]["value"]))
        self.assertEqual(row(table, "Annualized operating cost")[1], usd(c["annualized_operating_cost"]["value"]))
        self.assertEqual(row(table, "Annualized operating cost")[2], "A projection, not actual expenditure")
        # C13-06 and C13-07
        self.assertEqual(row(table, "All technology spend, usage and license")[1], usd(c["technology_spend"]["value"]))
        self.assertEqual(c["technology_spend"]["value"], Decimal("1363.41"))
        self.assertEqual(row(table, "Annualized, with Frances's weekly review")[1], usd(c["annualized_adjusted"]["value"]))
        self.assertEqual(c["annualized_adjusted"]["value"], Decimal("109259.11"))
        self.assertEqual(c["annualized_adjusted"]["evidence"], economics.ADJUSTED_PROJECTION)
        self.assertEqual(c["human_to_technology_ratio"], Decimal("3.57"))
        self.assertEqual(c["annualized_operating_cost"]["evidence"], economics.PROJECTION)
        self.assertTrue(c["human_exceeds_usage"] and c["human_exceeds_usage_and_fee"])
        self.assertEqual(round(c["human_to_usage_ratio"]), 363)
        self.assertEqual(economics.unlogged_requests(self.wf)["before_logging_unknown"], 863)
        self.assertEqual(economics.WEEKS_A_YEAR, 52)
        self.printed("From Monday of Week 46, at twenty past eleven", "The usage of the 863 requests before that "
                     "moment is unknown, not zero", "people's time around the agents, $4,865.00, cost about 3.57 times "
                     "everything spent on the technology, usage and license together, $1,363.41",
                     "Against usage alone, $13.41, it was about 363 times, but that comparison leaves out the license",
                     "A manager who watches the token bill can miss the checking bill.",
                     "averaged and multiplied by 52", "With her own unlogged review added, it was $109,259.11")
        # C13-07: the broader comparison comes first, and 363 is never set against the technology as a whole
        self.assertLess(BODY.index("3.57 times everything spent"), BODY.index("about 363 times"))
        self.assertEqual(BODY.count("363 times"), 1)
        self.assertNotIn("363 times the technology", CHAPTER)

    def test_financial_savings_and_business_value(self):
        m = self.e["four_measures"]
        self.assertEqual(m["realized_financial_savings"]["value"]["value"], "none demonstrated")
        v = [x["value"] for x in m["business_value"]["measured_outcomes"]]
        self.assertEqual(v, [3, 2, 9, 0])
        self.assertEqual(m["business_value"]["in_money"]["value"], "not measured")
        self.printed("Realized financial savings: none demonstrated.",
                     "because it can improve without any expenditure falling",
                     "3 depot network options taken to the steering group with Gleaner's research, 2 of them accepted",
                     "9 steering-pack milestones reported complete in June, of which the client later had to reopen 0",
                     "None was valued in money.", "Maud's decision was not recorded")

    def test_cost_per_accepted_outcome(self):
        g, p = self.e["cost_per_outcome"]["gleaner"], self.e["cost_per_outcome"]["plumbline"]
        s = self.e["shared"]
        table = section("Cost per accepted outcome")
        self.assertEqual(s["basis_minutes"], {"gleaner": 2445, "plumbline": 474})
        self.assertEqual(row(table, "People's time")[1:], [f"2,445 minutes, {usd(economics.labour_cost(2445))}",
                                                           f"474 minutes, {usd(economics.labour_cost(474))}"])
        use = {a: {x["item"]: x["cost"] for x in c["numerator_items"]} for a, c in (("g", g), ("p", p))}
        self.assertEqual(use["g"]["usage, completed tasks"] + use["g"]["usage, failed or refused attempts (0)"],
                         Decimal("12.39"))
        self.assertEqual(use["p"]["usage, completed tasks"] + use["p"]["usage, failed or refused attempts (4)"],
                         Decimal("1.02"))
        self.assertEqual(use["p"]["usage, failed or refused attempts (4)"], Decimal("0.04"))
        self.assertEqual(row(table, "Usage")[1:], ["$12.39", "$1.02, of which $0.04 on 4 refused attempts"])
        self.assertEqual(row(table, "Share of the license")[1:], [usd(s["allocation"]["platform licence"]["gleaner"]),
                                                                  usd(s["allocation"]["platform licence"]["plumbline"])])
        self.assertEqual(row(table, "Share of the review")[1:], [usd(s["allocation"]["Frances's weekly review"]["gleaner"]),
                                                                 usd(s["allocation"]["Frances's weekly review"]["plumbline"])])
        self.assertEqual(row(table, "**All costs**")[1:], [f"**{usd(g['numerator']['value'])}**",
                                                           f"**{usd(p['numerator']['value'])}**"])
        self.assertEqual(g["denominator_items"], {"briefs accepted and still correct": 87,
                                                  "watch gatherings reviewed, report accepted": 3})
        self.assertEqual(p["denominator_items"], {"statuses read and supported": 68})
        self.assertEqual(row(table, "Accepted and still correct")[1:], ["87 briefs and 3 watch reports",
                                                                        "68 statuses read and supported"])
        self.assertEqual(g["excluded_from_denominator"]["briefs rejected at first review"], 3)
        self.assertEqual(p["excluded_from_denominator"]["statuses issued unread: correctness not established"], 28)
        self.assertEqual(row(table, "**Cost per accepted outcome**")[1:], [f"**{usd(g['per_outcome']['value'])}**",
                                                                           f"**{usd(p['per_outcome']['value'])}**"])
        self.assertEqual(g["minutes_per_outcome"], 27.2)
        self.assertEqual(economics.money(economics.labour_cost(2445) / 90), Decimal("45.28"))
        self.printed("27.2 minutes of someone's time for each accepted outcome",
                     "Its people's time alone came to $45.28 an outcome",
                     "A status nobody checked is not an accepted outcome.",
                     "each was split once, in proportion to the people's minutes each agent took, 2,445 for Gleaner "
                     "and 474 for Plumbline", "The period was Weeks 46 to 48, by the week the work was done.",
                     "In plain words, the top of the fraction", "The bottom is only the outcomes that were accepted "
                     "and are still correct.", "did not fold the two into a score",
                     "Gleaner's $58.68, for accepted briefs and watch reports, and Plumbline's $15.04, for reviewed, "
                     "supported statuses, measure each agent's own operation; they are not comparable measures of "
                     "relative efficiency, because the outputs differ.")

    def test_week48_trial(self):
        wf = self.wf
        rv = wf.decisions[wf.ch13["trial_review"]]
        self.assertEqual(describe(rv.decided_at), "Week 48, Tuesday 10:00")
        for x in ("Postings: 4", "Statuses posted: 20", "Read after posting: 20 of 20",
                  "Longest wait before a read (min): 304", "Exceptions: 0"):
            self.assertIn(x, rv.evidence)
        self.assertEqual(ch12.MAX_DELAY, 325)
        self.printed("4 postings, 20 statuses, every one read after posting, the longest wait 5 hours and 4 minutes "
                     "against a limit of 5 hours and 25 minutes, and no exceptions")
        t = {k: r for k, r in self.trial.items()}
        self.assertEqual([t[k]["hana_read"][49] for k in ("renew", "expire")], [69, 66])
        self.assertTrue(all(r["reading_saved"] == 0 for r in t.values()))
        table = section("Week 48: what to stop")
        for label, k in (("**Renew**", "renew"), ("**Let it expire**", "expire"), ("**Narrow.**", "narrow")):
            cells = row(table, label)
            self.assertEqual(cells[1], usd(t[k]["plumbline_cost_per_outcome"]), k)
            self.assertEqual(cells[2], "None")
            self.assertEqual(cells[3], "Not measured")
            self.assertIn("Not measured", t[k]["speed_to_client"])
        self.assertEqual(row(table, "**Renew**")[4], f"{t['renew']['hana_read'][49]} a week")
        self.assertEqual(row(table, "**Let it expire**")[4], f"{t['expire']['hana_read'][49]} a week")
        self.assertEqual(row(table, "**Narrow.**")[4], f"{t['narrow']['hana_week48']} in Week 48, against her 480")
        self.assertEqual(t["renew"]["expires"], 52)
        self.assertEqual(t["narrow"]["plumbline"][0], "restricted")
        self.assertEqual((t["narrow"]["plumbline_denominator"], t["expire"]["plumbline_denominator"]), (78, 68))
        d = wf.decisions[wf.ch13["trial_decision"]]
        self.assertEqual((d.choice, describe(d.decided_at)), ("The trial expires at the end of Week 48; it is not "
                                                              "renewed", "Week 48, Tuesday 10:30"))
        self.assertIn(ch13.NEW_TRIAL_WOULD_NEED, d.evidence)
        self.assertIn(ch13.NEW_TRIAL_ROUTE, d.evidence)
        mr = [x for x in wf.decisions.values() if x.kind == "mandate_review" and x.decided_at >= ch13.START][0]
        self.assertEqual(describe(mr.decided_at), "Week 48, Tuesday 14:00")
        told = [x for x in wf.decisions.values() if x.kind == "client_told" and x.decided_at >= ch13.START][0]
        self.assertEqual((told.decided_by, describe(told.decided_at)), ("edmund", "Week 48, Wednesday 10:00"))
        self.assertEqual(self.o["trial"]["refused_postings_from_week46"][0][1], "Recheck: Task outside mandate")
        self.assertEqual(wf.agents["plumbline"].mandate_version, 3)
        self.printed("Hana still read every posted status, so posting had saved no reading time: her read stood at 69 "
                     "minutes a week, the 66 she had read before the trial plus 3 for the read after posting",
                     "Nobody had measured whether Harrowmere used them any sooner.",
                     "Hana reads all 32 statuses", "A lower cost per outcome is not a lower cost.",
                     "Frances let the trial expire.",
                     "a measure of when Harrowmere uses a posted status, and evidence that an earlier status changes "
                     "what Harrowmere does", "decided through the full authority review",
                     "On Monday of Week 49 the scheduled posting was refused by the narrower mandate, and Hana's read "
                     "returned to 66.", "Stopping was a decision, not a failure.")

    def test_four_lines(self):
        r = self.wf.decisions[self.wf.ch13["report"]]
        self.assertEqual(r.choice, "Four lines, not one number")
        heads = [x.split(":")[0].split(",")[0] for x in r.evidence[:4]]
        self.assertEqual(heads, ["Gross time saved", "Net released capacity", "Realized financial savings",
                                 "Business value"])
        self.assertIn("Not known: usage before Week 46", r.evidence[5])
        s = section("Four lines, not one number")
        self.assertIn("adjusted for Frances's weekly review: 5522 min", r.evidence[1])
        self.assertIn("3.57 times all technology spend", r.evidence[4])
        self.assertIn("adjusted for Frances's review 109259.11", r.evidence[4])
        for x in ("Gross time saved: 36,400 minutes over the 38 recorded weeks, an estimate based on February's hand "
                  "timings", "their complexity assumed comparable",
                  "Net released capacity: 6,092 minutes, also an estimate, after 30,308 measured minutes",
                  "or 5,522 adjusted for her unlogged review",
                  "with people's time at about 3.57 times all technology spend",
                  "Realized financial savings: none demonstrated.",
                  "Business value: four measured outcomes, counts only, none in money."):
            self.assertIn(x, s)
        self.assertLess(s.index("Gross time saved:"), s.index("Net released capacity:"))
        self.assertLess(s.index("Net released capacity:"), s.index("Realized financial savings:"))
        self.assertLess(s.index("Realized financial savings:"), s.index("Business value:"))

    def test_lab_assumptions(self):
        self.assertEqual((economics.LOADED_RATE_PER_HOUR, economics.PRICE_PER_MILLION_TOKENS_IN,
                          economics.PRICE_PER_MILLION_TOKENS_OUT, economics.PRICE_PER_TOOL_CALL,
                          economics.PLATFORM_FEE_PER_WEEK, economics.REVIEW_MINUTES_ESTIMATE),
                         (Decimal("100.00"), Decimal("3.00"), Decimal("15.00"), Decimal("0.002"),
                          Decimal("450.00"), 15))
        self.assertEqual(ch12.ANALYST_PACE, 21)
        self.assertEqual(ch13.FLAGGED, {47: 1})
        table = section("In the practice laboratory")
        self.assertIn("$100 an hour", row(table, "Loaded rate")[1])
        self.assertIn("$3 per million tokens in, $15 per million out and $0.002 a tool call", row(table, "Usage prices")[1])
        self.assertIn("$450 a week", row(table, "Platform license")[1])
        self.assertIn("15 minutes a week", row(table, "Frances's weekly review")[1])
        self.assertIn("21 minutes a first review", row(table, "Analyst's pace")[1])
        self.assertEqual(describe(ch13.END), "Week 49, Monday 11:20")
        self.printed("to Week 49, Monday 11:20")

    def test_tool_example_column(self):
        tool = section("Tool: The Net Value Worksheet")
        self.assertIn("36,400 minutes, a baseline-based estimate: 371 briefs at 80 and 28 summaries at 240",
                      row(tool, "1. Gross")[3])
        self.assertIn("30,308 minutes, the research desk's 1,155 included", row(tool, "2. Costs")[3])
        self.assertEqual(row(tool, "3. Net")[3], "6,092 minutes, an estimate; 5,522 adjusted for the unlogged weekly review")
        self.assertEqual(row(tool, "5. Realized")[3], "None demonstrated")
        self.assertEqual(row(tool, "7. Running")[3], "Weeks 46 to 48: usage $13.41, license $1,350.00, people's time "
                                                    "$4,865.00, about 3.57 times all technology spend")
        self.assertEqual(row(tool, "8. Cost per")[3], "Gleaner $58.68; Plumbline $15.04; not comparable, because the "
                                                      "outputs differ")

    def test_no_other_numbers(self):
        """Every numeral in the text before the Notes is a pinned laboratory figure, a week, a chapter, a time,
        a part or question number, or a figure from a cited study (checked against the evidence register)."""
        body = re.sub(r"```.*?```", "", BODY, flags=re.S)
        lab = {"0", "2", "3", "4", "9", "15", "20", "21", "24", "25", "27.2", "28", "32", "42", "45", "50",
               "52", "66", "68", "69", "80", "87", "102", "105", "147", "155", "175", "190", "235", "238",
               "240", "250", "253", "255", "280", "295", "305", "315", "363", "371", "474", "480", "510",
               "540", "564", "570", "607", "846", "859", "863", "864", "1,155", "2,445", "2,660", "2,919",
               "5,522", "6,092", "3.57", "$1,363.41", "$109,259.11",
               "9,906", "15,927", "30,308", "36,400",
               "$0.002", "$0.04", "$1.02", "$3", "$12.18", "$12.39", "$13.41", "$13.75", "$14.91", "$15",
               "$15.04", "$45.28", "$58.68", "$62.82", "$75.00", "$100", "$219.22", "$450", "$525",
               "$790.00", "$1,022.42", "$1,130.78", "$1,350.00", "$4,075.00", "$4,865.00", "$5,280.99",
               "$107,959.11", "5"}                                  # 5 hours and 4 / 25 minutes
        weeks = {str(w) for w in range(10, 53)}
        chapters = {"2", "11", "12", "13", "13.1", "13.2"}
        parts = {"1", "6", "7", "8"}                                 # tool parts, questions, Depot 3 and 7
        times = {"00", "14", "40", "11", "20"}                       # 00:00, 14:40, 11:20
        cited = {"5,172", "30", "2024", "2025", "2026", "9,000", "83", "800", "74"}
        found = set(re.findall(r"\$?\d[\d,.]*\d|\$?\d", body))
        stray = found - lab - weeks - chapters - parts - times - cited
        self.assertEqual(stray, set(), stray)


class Rulings(unittest.TestCase):
    def test_central_question_and_message(self):
        self.assertEqual(CHAPTER.count(CENTRAL), 1)
        self.assertEqual(CHAPTER.count("Saving time is not the same as creating value"), 1)
        self.assertEqual(CHAPTER.count(QUESTION), 1)
        self.assertIn("Behind that one number lay this chapter's question: " + QUESTION, BODY)   # copyedit v1.0.1, F-06
        turn = section("What the money shows")
        self.assertTrue(turn.rstrip().endswith(CENTRAL))
        self.assertLess(BODY.index(CENTRAL), BODY.index("### Cost per accepted outcome"))

    def test_four_measures_kept_separate(self):
        for m in ("gross time saved", "net released capacity", "realized financial savings", "business value"):
            self.assertIn(m, CHAPTER.lower())
        self.assertIn("none of them is added to another", CHAPTER)
        self.assertIn("Nothing on the page is added to anything else.", CHAPTER)
        self.assertIn("none of them is the sum of the others", CHAPTER)
        self.assertNotIn("in total, the agents", CHAPTER.lower())
        self.assertIn("because it can improve without any expenditure falling", CHAPTER)

    def test_research_passage(self):
        r = section("What others have measured")
        self.assertTrue(250 <= prose_words(r) <= 350, prose_words(r))
        self.assertIn("In the March 2026 revision of their working paper", r)
        self.assertIn("revised March 2026", CHAPTER)
        self.assertIn('Humlum, Anders, and Emilie Vestergaard. 2025. "Still Waters, Rapid Currents: Early Labor '
                      'Market Transformation under Generative AI." NBER Working Paper 33777, revised March 2026.',
                      CHAPTER)
        self.assertIn("raised issues resolved per hour by 15 percent on average", r)
        self.assertIn("about 30 percent in the working-paper version", r)
        self.assertIn("These are perceived returns, judged from internal conversations, not verified financial "
                      "returns", r)
        self.assertIn("The four figures, 15 percent, about 3 percent, 83 percent and 74 percent, measure different "
                      "things in different populations", r)
        self.assertIn("none of them establishes a return on agents", r)
        self.assertEqual(CHAPTER.count(GAP), 1)
        self.assertIn(GAP, r)
        self.assertNotIn("no such study", CHAPTER.lower())
        self.assertNotIn("14 percent", CHAPTER)
        self.assertNotIn("1 percent", r.replace("41 percent", ""))
        self.assertNotIn("June 2024", r)
        notes = NOTES
        for t in ("from the journal abstract", "from the working-paper version", "self-reported",
                  "not peer reviewed", "not measurements", "Recruitment and weighting are not described"):
            self.assertIn(t, notes)

    def test_kim_kim_koning_no_numbers(self):
        self.assertNotIn("Koning", BODY)
        for x in ("1.9", "515", "44 percent", "39.5", "18 percent", "12 percent", "90th", "44%"):
            self.assertNotIn(x, CHAPTER, x)
        para = [p for p in NOTES.split("\n\n") if "Koning" in p and not p.startswith("Kim, Hyunjin")]
        self.assertEqual(len(para), 1)
        self.assertEqual(re.findall(r"\d+", para[0].replace("2026", "").replace("December 22", "")), [])

    def test_no_option_labeled_correct(self):
        self.assertIsNone(re.search(r"\b(correct|right|best|recommended|preferred)\s+(option|choice|answer|path)\b",
                                    CHAPTER, re.I))
        self.assertNotIn("canonical", CHAPTER.lower())
        self.assertIn("It is the cheapest option, and it gives up a brief whose value nobody has measured.", CHAPTER)

    def test_wording(self):
        self.assertNotIn("No choice is free", CHAPTER)
        self.assertIsNone(re.search(r"\bemployees?\b", CHAPTER, re.I))
        self.assertNotIn("proven", CHAPTER.lower())
        self.assertNotIn("tokenomics", CHAPTER.lower())
        self.assertIsNone(re.search(r"\b(D\d{3}|AR\d{3}|INC\d{3}|MAW-D\d+|C1\d-\d+|D035-F|MR-\w+)\b", CHAPTER))
        for uk in ("licence", "labelled", "cancelled", "organisation", "analyse", "favour", "programme"):
            self.assertNotIn(uk, CHAPTER.lower(), uk)
        for frame in ("valuation", "competitive strategy", "market share", "industry economics"):
            self.assertNotIn(frame, CHAPTER.lower(), frame)

    def test_no_dashes(self):
        self.assertNotIn("\u2014", CHAPTER)
        self.assertNotIn("\u2013", CHAPTER)
        self.assertNotIn(" -- ", CHAPTER)

    def test_structure(self):
        self.assertTrue(CHAPTER.startswith("# Chapter 13\n\n## The Economics of Your Agentic Team\n"))
        heads = re.findall(r"^## (.+)$", CHAPTER, re.M)
        self.assertEqual(heads, ["The Economics of Your Agentic Team", "Key Takeaways", "The Leadership Decision",
                                 "Discussion Questions", "Leadership Tools", "Notes", "References"])
        self.assertTrue(3 <= section("Key Takeaways", "##").count("\n- ") <= 5)
        self.assertTrue(4 <= len(re.findall(r"^\d\. ", section("Discussion Questions", "##"), re.M)) <= 5)
        self.assertEqual(re.findall(r"^### Tool: (.+)$", CHAPTER, re.M), ["The Net Value Worksheet"])
        parts = re.findall(r"^\| (\d)\. ", section("Tool: The Net Value Worksheet"), re.M)
        self.assertEqual(parts, [str(i) for i in range(1, 10)])
        self.assertIn("It works on paper or in a spreadsheet.", CHAPTER)
        self.assertIn("To fill it in without the laboratory you need four sources", CHAPTER)
        decision = section("The Leadership Decision", "##")
        self.assertTrue(decision.startswith("\n*Consider an alternative scenario.*"))
        self.assertIn('"hours saved by agents this year,"', decision)
        for option in ("give the gross figure with a note", "refuse a single figure and give the four lines",
                       "give net released capacity as the headline, with the other three beside it"):
            self.assertIn(option, decision)
        self.assertEqual(re.findall(r"^\*\*Implementation (13\.\d):", CHAPTER, re.M), ["13.1", "13.2"])
        self.assertIn("### In the practice laboratory\n", CHAPTER)
        self.assertLess(CHAPTER.index("**Implementation 13.2"), CHAPTER.index("### In the practice laboratory"))
        self.assertLess(CHAPTER.index("### In the practice laboratory"), CHAPTER.index("## Key Takeaways"))

    def test_word_range(self):
        self.assertEqual(prose_words(CHAPTER), 4448)
        self.assertTrue(4200 <= prose_words(CHAPTER) <= 4500)

    def test_word_edition(self):
        docx = ROOT / "manuscript" / "ch13.docx"
        ch12docx = ROOT / "manuscript" / "ch12.docx"
        if not docx.exists():
            self.skipTest("ch13.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(ch12docx) as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Chapter 13 v1.0, locked, not for circulation", header)


if __name__ == "__main__":
    unittest.main()
