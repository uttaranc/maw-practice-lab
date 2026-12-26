"""Chapter 15: every laboratory figure the chapter prints is produced by the laboratory.

Each test reads the figure from the run in the world as told, with Hana's decisions as the
chapter describes them (the laboratory's canonical choices) and the author's day-90 decision
(MAW-D120: keep all three agents, a decision with a fixed next review date), or from the
option or world named, and checks that the chapter prints the same figure. It also pins the
author's rulings for Chapter 15 (MAW-D118 and MAW-D120, C15-01 to C15-05): the central
message once, verbatim; the central question once; convention A for weeks, no calendar year;
the C15-01 order before each activation; the evening queue, its redesign and the Chapter 4
echo; the day-90 decision framed as a decision with its next review; Frances's items left
hers; the Leadership Decision; one tool, the 90-Day Plan, in three phases, naming earlier
tools by their printed names; the research passage; the prose word range; and the style
rules: no dashes, US spelling, no codes, agents never called employees or mentored, no new
named people and no number outside the pinned set.
"""
import re
import unittest
import zipfile
from decimal import Decimal
from pathlib import Path

from maw.core.clock import at, describe
from maw.modules import economics, exceptions, portfolio, review, simulation
from maw.sim import kellbrook_ch15 as ch15

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch15.md").read_text(encoding="utf-8")
BODY = CHAPTER.split("\n## Notes")[0]
NOTES = CHAPTER.split("\n## Notes")[1].split("\n## References")[0]
REFERENCES = CHAPTER.split("\n## References\n")[1]
MESSAGE = ("A pilot succeeds when it ends in a decision the evidence supports. Scaling, adjusting and "
           "stopping can each be that decision.")
QUESTION = ("when you take over a team of people and agents, how do you use your first 90 days to find "
            "out, on evidence, whether its agent work should grow, change or stop?")
# The author's canonical day-90 decision (MAW-D120): keep all three agents.
DAY90 = {ch15.NOTES: "keep", ch15.PACK: "keep", ch15.QUESTIONS: "keep"}
SECOND, SENIOR = ch15.SECOND, ch15.SENIOR
TOOLS = {1: ["Agent and Owner Inventory", "The Builder Conversation"],
         2: ["Baseline Timing Sheet", "Delegation Assessment"],
         3: ["Human and Agent Responsibility Map", "Capacity Check for Reviewers and Receivers"],
         4: ["Agent Onboarding Checklist", "The Manager's Test Pack"],
         5: ["The Agent Objectives Sheet", "Before a Number Goes on a Dashboard"],
         6: ["The Agent Activity Review", "The Four-Part Scorecard"],
         7: ["The Change and Re-test Record", "Questions to ask after any change"],
         8: ["The Incident Response Card", "A short blameless review"],
         9: ["The Weekly Hybrid Operating Review"], 10: ["The Disagreement Record"],
         11: ["The Development Protection Plan"], 12: ["The Authority Review"],
         13: ["The Net Value Worksheet"], 14: ["The Portfolio and Retirement Checklist"]}


def prose_words(text):
    """Counted as for Chapters 9 to 14: excluding headings, tables, code, captions,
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


def kind(wf, k, subject=None):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == k and d.decided_at >= ch15.START and (subject is None or d.subject == subject)]


def when(d):
    return describe(d.decided_at)


def minutes(wf, person, weeks, categories=None):
    return sum(e.minutes for e in wf.efforts if e.person_id == person and e.agent_id in ch15.AGENTS
               and portfolio.week_of(e.at) in weeks and (categories is None or e.category in categories))


class ProseFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch15.cached_run(day90=DAY90)
        cls.pre = ch15.cached_run()
        cls.reading = ch15.day90_reading(cls.pre)
        cls.handover = ch15.handover_figures(cls.wf)
        cls.evening = ch15.evening_figures(cls.wf)

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_the_record_and_the_decision(self):
        wf = self.wf
        self.assertEqual(DAY90, ch15.CANONICAL_DAY90)   # the same pinned record (9,022 events)
        self.assertEqual(wf.ch15["choices"], ch15.CANONICAL_CHOICES)
        self.assertEqual((len(wf.log), ch15.log_hash(wf)),
                         (9022, "eac3c830d2f4a4a62187c119ed80da589cb05434c25f0919a4fd380e2d44aba1"))
        self.assertEqual((len(self.pre.log), ch15.log_hash(self.pre)[:12]), (9021, "ce896ba0ad6f"))
        d = simulation.day90(wf)
        self.assertEqual((d["choices"], d["family"]), (DAY90, "adjust"))
        rec = kind(wf, simulation.DAY90)[0]
        self.assertEqual((when(rec), rec.decided_by), ("Week 65, Friday 15:00", "hana"))
        self.assertIn("Next review: Week 78", rec.evidence)
        self.assertIn("Would change it: Queue work outside working hours again; a balancing measure missed "
                      "two weeks running; the client's files late again", rec.evidence)
        for level in simulation.LEVELS:
            self.assertEqual(sum(1 for x in rec.evidence if x.startswith(f"Level: {level}: ")), 1, level)
        self.assertEqual(sum(1 for x in rec.evidence if x.startswith("Carries: ")), 3)
        self.assertEqual({a: wf.agents[a].status for a in ch15.AGENTS}, {a: "active" for a in ch15.AGENTS})
        self.printed("She decided to keep all three agents as they were, and recorded it as a decision",
                     "the four levels reported separately, who carries each piece of work from tomorrow and that "
                     "it fits in working hours, what would change the decision, and the next review, in Week 78.",
                     "queue work outside working hours again, a balancing measure missed two weeks running, or "
                     "the client's files arriving late again")

    def test_calendar(self):
        self.assertEqual((ch15.label(53), ch15.label(57), ch15.label(61), ch15.label(65)),
                         ("Week 53 (January)", "Week 57 (January)", "Week 61 (February)", "Week 65 (March)"))
        self.assertEqual(ch15.CHECKPOINTS, {30: 57, 60: 61, 90: 65})
        self.assertEqual(describe(ch15.DAY90_AT), "Week 65, Friday 15:00")
        self.assertFalse([e for e in self.wf.efforts if at(53, 1) <= e.at < at(53, 2)])
        self.assertEqual(len(ch15.WEEKS), 13)
        self.printed("started her new role on a Tuesday", "The Monday had been New Year's Day.",
                     "so this January began in Week 53, and the last week of March would be Week 65. Those thirteen "
                     "weeks were the 90 days", "Day 30 fell in Week 57.", "Day 60 fell in Week 61",
                     "Day 90 was the last Friday in March.")

    def test_hana_leaves(self):
        h, wf = self.handover, self.wf
        self.assertEqual(h["hana_week52"], {"planned": 480, "projected": 471, "measured": 471})
        self.assertEqual(review.measured(wf, "hana", 52)["by_agent"], {"gleaner": 380, "plumbline": 91})
        self.assertEqual(h["role_change"]["when"], "Week 53, Tuesday 10:00")
        self.assertEqual(ch15.CAPACITY["hana"], (2280, 2160))
        self.assertEqual(portfolio.capacity_of(wf, "hana", 53)[0], 120)
        conf = {d.subject: d for d in kind(wf, "capacity_confirmation")}
        self.assertEqual((conf["hana"].decided_by, conf[ch15.CONSULTANT].decided_by), (ch15.PARTNER, "edmund"))
        self.assertEqual(ch15.CONSULTANT_CAPACITY, (2400, 1860))
        self.assertEqual((h["consultant"]["capacity"][0], h["consultant"]["planned"]), (540, 471))
        self.assertEqual([x["choice"].split(", ")[1] for x in h["transfers"].values()],
                         ["380 min a week", "91 min a week"])
        self.assertTrue(all(x["handover"] for x in h["transfers"].values()))
        hand = [e for e in wf.efforts if e.category == "coordination" and e.note.startswith("handover of the")
                and portfolio.week_of(e.at) == 53]
        self.assertEqual(sorted((e.person_id, e.minutes) for e in hand),
                         sorted([("hana", 15), ("hana", 15), (ch15.CONSULTANT, 15), (ch15.CONSULTANT, 15)]))
        self.assertEqual(len(h["duties"]), 9)
        self.assertEqual({to for _, to in h["duties"]}, {ch15.CONSULTANT})
        self.assertEqual(h["residual"], [])
        route = [d for d in kind(wf, "queue_ownership") if d.subject == "plumbline"][0]
        self.assertEqual(when(route), "Week 53, Tuesday 11:30")
        self.assertEqual(h["routing"], {"conflicting_sources": ch15.CONSULTANT, "missing_evidence": "teodor",
                                        "outside_mandate": ch15.CONSULTANT})
        self.assertTrue(any("Plumbline's stopped items" in d for d, _ in h["duties"]))
        self.assertTrue(any("Supervising Teodor" in d for d, _ in h["duties"]))
        self.printed("she had measured 471 minutes of agent work in each of the last four weeks",
                     "2,280 available minutes a week less the 2,160 that the team's plan carried for leading it, the "
                     "weekly trading call with the client and her own development, which left 120 for agent work",
                     "The partner who leads the retail practice confirmed it.",
                     "2,400 less 1,860, or 540, and Edmund Pryor confirmed there was room",
                     "Gleaner's, 380 minutes a week, then Plumbline's, 91, its stopped items included",
                     "Hana handed each over in 15 minutes.",
                     "At half past eleven it went across in daylight, its routing changed on the record.",
                     "Nine duties had gone, each to a receiver on the record, and nothing was left with her outside "
                     "her new team.", "her part in supervising Teodor Corwin, his escalations included, and Chapter 9's first "
                     "afternoon check.")
        for w in (49, 50, 51, 52):
            self.assertEqual(review.measured(wf, "hana", w)["total"], 471, w)

    def test_frances_items_stay_hers(self):
        rows = ch15.frances_items(self.wf)
        self.assertTrue(rows)
        self.assertFalse([r for r in rows if r["status"].startswith("closed")])
        self.assertEqual(len(ch15.pending_at_week52(self.wf)), 4)
        self.printed("The items on Frances's own list stayed on it, hers to close.",
                     "never as completed; so are four of Gleaner's Friday briefs from Week 52")
        self.assertNotIn("Frances closed", CHAPTER)

    def test_what_she_inherits(self):
        base = ch15.base_record()
        self.assertEqual(base.agents[ch15.NOTES].status, "restricted")
        self.assertFalse([t for t in base.test_runs if t["agent_id"] == ch15.NOTES])
        conv = kind(self.wf, "builder_conversation")[0]
        self.assertEqual((when(conv), conv.decided_by), ("Week 53, Tuesday 13:00", "hana"))
        self.assertIn("Found: nobody timed the work by hand; no checking or usage was logged", conv.evidence)
        self.assertIn("Found: the pack and question agents were approved to start in January on Frances's four "
                      "conditions (Chapter 13)", conv.evidence)
        own = [d for d in kind(self.wf, "ownership") if when(d) == "Week 53, Tuesday 13:00"]
        self.assertEqual(sorted(d.subject for d in own), sorted(ch15.AGENTS))
        self.assertTrue(all(d.choice.startswith("owner hana, reviewer retail_team") for d in own))
        prev = [e for e in self.wf.efforts if e.person_id == ch15.PREVIOUS_LEAD]
        self.assertEqual([e.minutes for e in prev], [20])
        self.printed("Hana named herself owner of all three agents. She named no reviewer, because nobody's "
                     "capacity was yet on the record.", "Nobody had, and no checking or usage had been logged.",
                     "a second analyst in their first year")

    def test_the_work_by_hand(self):
        wf = self.wf
        got = {t: (x.timings, x.baseline_minutes, x.weekly_volume) for t, x in wf.tasks.items()}
        self.assertEqual(got, {"visit_writeup": (12, 50.0, 6), "trading_pack": (2, 240.0, 1),
                               "store_answer": (45, 12.0, 25)})
        dec = kind(wf, "delegation")
        self.assertEqual([d.choice for d in dec], ["agent with review"] * 3)
        self.assertEqual({when(d) for d in dec}, {"Week 54, Monday 14:00"})
        self.assertIn("writing up visits is how they are learning the stores",
                      [d for d in dec if d.subject == "visit_writeup"][0].rationale)
        self.assertEqual((ch15.WRITEUP_TIMINGS, ch15.PACK_TIMINGS, ch15.ANSWER_TIMINGS),
                         ((45, 55, 50, 48, 52, 50), (235, 245), (10, 14, 12, 11, 13)))
        self.printed("12 visit write-ups, averaging 50 minutes each; two Monday packs, averaging 240; and 45 answers "
                     "to store managers, averaging 12. A normal week held six visits, one pack and 25 questions.",
                     "because writing up visits was how they were learning the stores")

    def test_capacity_and_the_map(self):
        wf = self.wf
        self.assertEqual((ch15.CAPACITY[SENIOR], ch15.CAPACITY[SECOND]), ((2400, 1920), (2400, 1980)))
        self.assertEqual((portfolio.capacity_of(wf, SENIOR, 54)[0], portfolio.capacity_of(wf, SECOND, 54)[0]),
                         (480, 420))
        alloc = sorted(d.choice for d in kind(wf, "reviewer_allocation") if when(d) == "Week 54, Monday 14:00")
        self.assertEqual(alloc, ["hana 30 min a week", f"{SECOND} 200 min a week", f"{SENIOR} 160 min a week"])
        self.assertEqual(ch15.HANA_REVIEW + ch15.HANA_NOTE, 30)
        d = ch15.DESIGNS["split_by_capacity"]
        self.assertEqual((d["notes"], d["pack"], d["queue"]), ("visitor", SENIOR, SECOND))
        self.assertEqual(d["drafts"], {1: SECOND, 2: SENIOR, 3: SECOND, 4: SENIOR, 5: SECOND})
        self.assertEqual(ch15.OFFICE[SECOND], (1, 3, 5))
        self.assertEqual({wf.agents[a].reviewer for a in ch15.AGENTS} - {SECOND, SENIOR}, set())
        self.assertFalse([a for a in ch15.AGENTS if wf.agents[a].reviewer == "hana"])
        self.printed("The senior analyst had 480 minutes a week for agent work, the 2,400 available less the 1,920 "
                     "the team's plan carried; the second analyst had 420, 2,400 less 1,980.",
                     "She planned 160 of the senior analyst's minutes and 200 of the second analyst's.",
                     "As the team's lead she planned 30 for agent work", "She named herself reviewer of nothing.",
                     "Her old 480 minutes belonged to her old plan.")

    def test_bringing_them_in(self):
        wf = self.wf
        for aid in ch15.AGENTS:
            s = simulation.steps(wf, aid)
            self.assertEqual({when(s[k]) for k in (simulation.BASELINE, simulation.OBJECTIVES,
                                                   simulation.CRITERION)}, {"Week 55, Monday 08:30"}, aid)
            ids = [s[k].decision_id for k in simulation.SEQUENCE]
            act = kind(wf, simulation.ACTIVATION, aid)[0]
            self.assertEqual(ids + [act.decision_id], sorted(ids + [act.decision_id]), aid)
            self.assertTrue(all(c["before_evidence"] for c in simulation.criteria(wf, aid)), aid)
        acts = {a: when(kind(wf, simulation.ACTIVATION, a)[0]) for a in ch15.AGENTS}
        self.assertEqual(acts, {ch15.NOTES: "Week 55, Monday 11:50", ch15.PACK: "Week 55, Monday 11:50",
                                ch15.QUESTIONS: "Week 56, Monday 09:00"})
        self.assertEqual([len(simulation.criteria(wf, a)) for a in ch15.AGENTS], [12, 11, 11])
        tests = [t for t in wf.test_runs if t["agent_id"] == ch15.NOTES]
        self.assertEqual((describe(tests[0]["time"]), tests[0]["passed"], tests[0]["cases"]),
                         ("Week 55, Monday 11:50", 3, 3))
        sheets = {a: {m.measure_id: (m.kind, m.threshold) for m in wf.objectives_sheet(a).measures}
                  for a in ch15.AGENTS}
        self.assertEqual(sheets[ch15.PACK]["ready_by"][1], 600)
        self.assertEqual(sheets[ch15.PACK]["sample_agrees"], ("balancing", 100))
        self.assertEqual(sheets[ch15.QUESTIONS]["drafted_in_day"], ("target", 95))
        self.assertEqual(sheets[ch15.NOTES]["notes_changed"], ("balancing", 25))
        self.assertEqual({s["out_of_hours"] for s in sheets.values()}, {("limit", 0)})
        lines = [(x["role"], x["reads"], x["op"], x["threshold"]) for x in ch15._lines(ch15.NOTES)]
        self.assertEqual(lines[0], ("scale", "net_share", ">=", "0.5"))
        self.assertIn(("stop", "net_share", "<", "0.25"), lines)
        self.assertIn(("stop", "practice_weeks_lost", ">=", "2"), lines)
        self.assertIn(("stop_requires", "manual_fits", "==", "True"), lines)
        self.assertEqual(lines[-2:], [("hold", "unresolved", ">=", "1"), ("restrict", "immediate", ">=", "1")])
        self.assertEqual({x["role"] for x in ch15._lines(ch15.NOTES)},
                         {"scale", "stop", "stop_requires", "hold", "restrict"})
        self.assertEqual([len(ch15._operating(wf, a)) for a in ch15.AGENTS], [9, 9, 8])
        self.assertEqual(review.measured(wf, "hana", 52)["total"], 471)
        self.printed("Nothing would run until five things were on the record for it, in order.",
                     "On Monday of Week 55, at half past eight", "The pack was to be ready by ten on Monday",
                     "on a fixed sample of ten stores", "no queue work outside working hours, nine to six",
                     "net released time at least half the hand time its outputs replaced",
                     "net released time below a quarter of the hand time, that is, checking, stopped items and "
                     "correction taking more than three quarters of it",
                     "Once the lines were written, she did not rewrite them.",
                     "At ten to twelve the notes agent's first Manager's Test Pack ran",
                     "the question agent started on Monday of Week 56",
                     "the notes and pack agents would have run nine full weeks, the question agent eight",
                     "Day 30 would be the first time anyone judged their work, not the first time anyone said what "
                     "success meant.")

    def test_day30(self):
        wf = self.wf
        got = {a: d["share"] for a, d in wf.ch15["day30"].items()}
        self.assertEqual(got, {ch15.NOTES: {SECOND: "60", SENIOR: "40"}, ch15.PACK: {SENIOR: "100"},
                               ch15.QUESTIONS: {SECOND: "60", SENIOR: "40"}})
        self.assertEqual((minutes(wf, SECOND, (55, 56), ("verification",)),
                          minutes(wf, SENIOR, (55, 56), ("verification",))), (216, 204))
        reviews = kind(wf, "agent_review")
        self.assertEqual([(d.choice, when(d)) for d in reviews], [("keep", "Week 57, Tuesday 14:30")] * 3)
        for aid in ch15.AGENTS:
            card = wf.scorecards[(aid, wf.ch15["day30"][aid]["period"])]
            self.assertTrue(card["basis"]["sheet_all_met"], aid)
            self.assertTrue(all(p["fits"] for p in card["capacity"]["people"].values()), aid)
        self.printed("Over Weeks 55 and 56 the second analyst had spent 216 minutes checking and the senior analyst "
                     "204.", "the second analyst carried 60 percent of the checking on the notes and on the answers",
                     "The senior analyst checked every pack", "Hana kept all three agents and recorded why")

    def test_the_change(self):
        wf = self.wf
        rel = kind(wf, "change_release")[0]
        self.assertEqual(when(rel), "Week 58, Thursday 10:30")
        self.assertIn("Re-test: authority 3 of 3, work 3 of 3 (pass mark 3)", rel.evidence)
        prop = [e for e in wf.efforts if e.note == "change proposed: new visit format"][0]
        self.assertEqual((prop.person_id, describe(prop.at)), (SECOND, "Week 58, Wednesday 10:30"))
        self.printed("In Week 58 the client changed the format of its store visits",
                     "with three cases of real work. On Thursday morning it passed every case")

    def test_the_incident(self):
        wf = self.wf
        inc = wf.incidents[wf.ch15["incident"]]
        self.assertEqual((inc["kind"], inc["reached_client"], inc["status"]), ("performance_failure", True, "closed"))
        self.assertEqual(describe(inc["opened_at"]), "Week 59, Wednesday 11:30")
        self.assertEqual((inc["notices"][0]["owner"], describe(inc["notices"][0]["time"])),
                         (ch15.PARTNER, "Week 59, Wednesday 13:30"))
        self.assertEqual(inc["cause"]["cause"], "upstream")
        self.assertIn("The client's promotions file had not been updated since Week 57", inc["cause"]["evidence"])
        self.assertEqual(describe(inc["cause"]["time"]), "Week 59, Thursday 10:30")
        self.assertEqual((inc["review"]["facilitator"], describe(inc["review"]["time"])),
                         ("julia", "Week 59, Friday 10:30"))
        self.assertIn("Ask why the check had no time, not who was careless", inc["review"]["lessons"])
        self.assertEqual(inc["actions"][1]["description"], "Give the question queue's checking a fixed slot, with "
                                                           "time for it")
        self.assertEqual((inc["actions"][1]["owner"], inc["actions"][1]["due_week"]), ("hana", 60))
        self.assertEqual(inc["recovery"]["recovered_by"], SECOND)
        sent = [e for e in wf.efforts if e.agent_id == ch15.QUESTIONS and portfolio.week_of(e.at) == 59
                and describe(e.at) == "Week 59, Tuesday 15:30"]
        self.assertEqual({(e.person_id, e.minutes) for e in sent}, {(SENIOR, 2)})
        self.assertEqual(wf.mandate(ch15.QUESTIONS).version, 2)
        self.assertIn(ch15.DATED, wf.mandate(ch15.QUESTIONS).purpose)
        acted = [e for e in wf.log if e.type == "outside_event" and e.data.get("kind") == "answer_acted_on"][0]
        self.assertEqual(describe(acted.time), "Week 59, Wednesday 09:00")
        self.printed("checked the day's drafts in two minutes each and sent them",
                     "One cited a promotion that had ended the week before. On Wednesday morning a store manager "
                     "acted on it.", "It was a performance failure: allowed work with a wrong result, not a breach "
                     "of the mandate, and it had reached the client.",
                     "At half past one the partner who leads the retail practice told the client's head of stores",
                     "the client's promotions file had not been updated since Week 57",
                     "On Friday Julia Brandt ran a short blameless review",
                     "give the question queue's checking a fixed slot, with time for it")

    def test_the_evening_queue(self):
        e, wf = self.evening, self.wf
        self.assertEqual((e["who"], e["items"], e["minutes"], e["out_of_hours"], e["from"], e["to"],
                          e["measured"], e["capacity"]),
                         (SECOND, 6, 60, 60, "Week 59, Thursday 21:10", "Week 59, Thursday 22:10", 281, 420))
        self.assertEqual(e["findings"][0][1:3], ("unplanned out-of-hours work corrected promptly",
                                                 "effective management"))
        self.assertEqual(e["after"], {60: 0, 61: 0, 62: 0, 63: 0, 64: 0})
        self.assertEqual(e["turnaround"], {"Weeks 57 to 59": 764, "Weeks 60 to 64": 685})
        fix = kind(wf, simulation.CORRECTION)[0]
        self.assertEqual(when(fix), "Week 60, Monday 11:35")
        self.assertIn("15:00 every day, the senior analyst covering on visit days; answers by the following "
                      "afternoon instead of the following morning", fix.choice)
        self.assertIn("Change the design of the work, not the person", fix.rationale)
        told = kind(wf, "turnaround_notice")[0]
        self.assertEqual((told.decided_by, when(told)), (ch15.PARTNER, "Week 60, Monday 11:35"))
        inc = wf.incidents[wf.ch15["incident"]]
        self.assertEqual(describe(inc["actions"][1]["completed_at"]), "Week 60, Monday 11:35")
        res = [r for r in wf.results if r["agent_id"] == ch15.QUESTIONS and r["period"] == 59][0]
        self.assertEqual((res["values"]["out_of_hours"], res["met"]["out_of_hours"], describe(res["time"])),
                         ("60", False, "Week 59, Friday 17:30"))
        items = [x for x in wf.efforts if x.person_id == SECOND and x.category == "exception"
                 and portfolio.week_of(x.at) == 59 and exceptions.out_of_hours_minutes(x.at, x.minutes)]
        self.assertEqual((len(items), {describe(x.at)[:17] for x in items}), (6, {"Week 59, Thursday"}))
        self.printed("The limit on the question agent's sheet tripped that Friday at half past five",
                     "back from a day of store visits, the second analyst had opened the team mailbox at ten past "
                     "nine and cleared the six questions the agent had stopped for want of a dated source",
                     "It took an hour. Their week came to 281 minutes of agent work, well inside their 420.",
                     "Nothing on the capacity line was wrong. What was wrong was the hour.",
                     "Nobody had asked them to. Hana asked why.",
                     "She did not thank the second analyst for the evening.",
                     "The queue would have a fixed slot at three every afternoon. On the second analyst's visit days "
                     "the senior analyst would cover it.",
                     "by the following afternoon instead of the following morning",
                     "From Week 60 to Week 64 the second analyst's minutes outside working hours were zero.",
                     "764 minutes on average in Weeks 57 to 59, and 685 in Weeks 60 to 64",
                     "Now she decided who carried it, and when in the day.")

    def test_the_chapter4_echo(self):
        ch4 = (ROOT / "manuscript" / "ch04.md").read_text(encoding="utf-8")
        for x in ("Plumbline had stopped, exactly as designed, on 31 items in its first week",
                  "She had cleared them in the evenings, because the summary had to be ready for Monday and she did "
                  "not want to be the reason it was late.", "all of it after eight at night",
                  "She put the review queue into the team's plan as real w"):
            self.assertIn(x, ch4, x)
        self.printed("In Plumbline's first week she had cleared its 31 stopped items in her evenings, all of it after "
                     "eight at night, because the summary had to be ready for Monday and she did not want to be the "
                     "reason it was late.", "and then to put the queue into the team's plan as real work.")

    def test_the_disagreement(self):
        wf = self.wf
        d = kind(wf, "disagreement")[0]
        self.assertEqual((when(d), d.choice), ("Week 60, Tuesday 14:30",
                                              "Why are one store's sales falling: stock or staffing?"))
        recs = [x.choice for x in kind(wf, "recommendation")]
        self.assertEqual(recs, ["A stock problem: replenish the six lines out of stock",
                                "A staffing problem: two tills closed at peak hours"])
        self.assertEqual(kind(wf, "point_check")[0].choice, "Checked: Four of the six lines were out of stock")
        out = kind(wf, "disagreement_outcome")[0]
        self.assertIn("Reopen if: A week of till data at the lunchtime peak", out.evidence)
        self.assertEqual(out.rationale, "The decision is the client's")
        self.printed("with six lines out of stock", "two registers closed at the lunchtime peak",   # v1.0.1, F-03
                     "four of the six lines had been out of stock, which settled neither view",
                     "a week of register data at the lunchtime peak")

    def test_development(self):
        wf = self.wf
        plan = kind(wf, "development_plan", SECOND)[0]
        self.assertEqual(when(plan), "Week 61, Tuesday 14:30")
        self.assertIn("read by Hana on Fridays at 14:00", plan.choice)
        self.assertIn("the first check of the question agent's drafts on store operations, within a boundary",
                      plan.choice)
        own = kind(wf, "development_plan", "hana")[0]
        self.assertEqual(when(own), "Week 53, Tuesday 13:00")
        self.assertIn("she does not become her own team's reviewer of last resort", own.choice)
        self.assertIn("Frances reads three of the notes, at days 30, 60 and 90 (stated fictional assumption",
                      " ".join(own.evidence))
        hana = [review.measured(wf, "hana", w)["total"] for w in range(53, 66)]
        self.assertEqual(hana, [45, 80, 90, 45, 60, 30, 80, 50, 45, 60, 30, 60, 60])
        self.assertEqual((min(hana), max(hana)), (30, 90))
        self.assertEqual({portfolio.capacity_of(wf, "hana", w)[0] for w in range(53, 66)}, {120})
        self.assertEqual(ch15.PRACTICE_REVIEW, 15)
        self.printed("read by Hana on Fridays at two", "within a boundary",
                     "Frances would read three of them, at days 30, 60 and 90.",
                     "she would not become her own team's reviewer of last resort",
                     "her agent work stayed between 30 and 90 minutes a week, inside her 120")

    def test_authority(self):
        wf = self.wf
        rev = kind(wf, "authority_review")[0]
        self.assertEqual(when(rev), "Week 62, Tuesday 10:30")
        self.assertEqual(kind(wf, "authority_decision")[0].choice.split(":")[0], "Keep the authority as it is")
        plan = kind(wf, "authority_plan")[0]
        self.assertIn("four weeks of dated drafts with no answer later found wrong; a shadow trial in which the "
                      "drafts are read beside what was sent; the head of stores' authorization recorded", plan.choice)
        self.assertNotIn("send_store_answer", wf.mandate(ch15.QUESTIONS).permitted_tasks)
        self.printed("She declined for now, and recorded what would justify a trial: four weeks of dated drafts with "
                     "no answer later found wrong, a shadow trial in which the drafts are read beside what was sent, "
                     "and the head of stores' authorization on the record.",
                     "No mandate widens without an approved review.", "but a reason is not evidence")

    def test_net_value(self):
        wf = self.wf
        usage = {}
        for aid in ch15.AGENTS:
            rows = [x for x in wf.runs if x.get("what") == "usage" and wf.requests[x["request_id"]].agent_id == aid]
            usage[aid] = economics.money(sum(economics.usage_price(x) for x in rows))
        self.assertEqual(usage, {ch15.NOTES: Decimal("3.30"), ch15.PACK: Decimal("2.60"),
                                 ch15.QUESTIONS: Decimal("5.94")})
        ws = kind(wf, "net_value_worksheet")[0]
        self.assertEqual(when(ws), "Week 64, Monday 14:00")
        self.assertEqual(sum(1 for x in ws.evidence if "realized financial savings: none" in x), 3)
        reports = {r["agent_id"]: r["value"] for r in wf.outcome_reports if r["agent_id"] in ch15.AGENTS}
        self.assertEqual(reports, {ch15.PACK: 600, ch15.QUESTIONS: 697})
        self.assertEqual(set(wf.ch15["pack_ready"].values()), {600})
        self.assertFalse(self.reading["agents"][ch15.NOTES]["values"]["outcome_measured"])
        self.printed("every request to day 90: the notes agent cost $3.30, the pack agent $2.60 and the question "
                     "agent $5.94, at fictional prices", "Realized financial savings were none: no expenditure had been "
                     "avoided.", "the pack ready by ten every Monday", "the notes agent's unmeasured value became "
                     "Hana's question for the Week 78 review")

    def test_day90_table(self):
        r = self.reading
        nv = {a: r["agents"][a]["values"]["net"] for a in ch15.AGENTS}
        self.assertEqual({a: (int(v["net"]), int(v["gross"])) for a, v in nv.items()},
                         {ch15.NOTES: (735, 2250), ch15.PACK: (1495, 2160), ch15.QUESTIONS: (676, 1896)})
        self.assertEqual({a: str(v["net_share"]) for a, v in nv.items()},
                         {ch15.NOTES: "0.327", ch15.PACK: "0.692", ch15.QUESTIONS: "0.357"})
        self.assertEqual({a: r["agents"][a]["supported"] for a in ch15.AGENTS},
                         {ch15.NOTES: {"adjust"}, ch15.PACK: {"adjust", "scale"}, ch15.QUESTIONS: {"adjust"}})
        self.assertEqual(r["team"], {"adjust", "scale"})
        self.assertEqual(r["agents"][ch15.QUESTIONS]["values"]["quality_missed"], 2)
        self.assertFalse(r["agents"][ch15.NOTES]["values"]["outcome_measured"])
        self.assertEqual([r["agents"][a]["values"]["weeks"] for a in ch15.AGENTS],
                         [list(range(56, 65)), list(range(56, 65)), list(range(57, 65))])
        q59 = [x for x in self.wf.results if x["agent_id"] == ch15.QUESTIONS and x["period"] == 59][0]
        self.assertEqual(sorted(k for k, v in q59["met"].items() if not v), ["found_wrong", "out_of_hours"])
        t = section("Day 90")
        self.assertEqual(row(t, "The store-visit notes agent")[1:], ["735 of 2,250 minutes",
                                                                     "Its value to the trading call not measured",
                                                                     "Keep, or adjust"])
        self.assertEqual(row(t, "The store-performance pack agent")[1:], ["1,495 of 2,160 minutes",
                                                                          "Every line for scaling met",
                                                                          "Scale on conditions, or keep"])
        self.assertEqual(row(t, "The store question agent")[1:], ["676 of 1,896 minutes",
                                                                  "Two measures missed in Week 59, both since corrected",
                                                                  "Keep, or adjust"])
        for a in ch15.AGENTS:
            self.assertFalse([x for x in r["agents"][a]["lines"] if x["role"] == "stop" and x["state"] == "met"], a)

    def test_day90_options_and_loads(self):
        wf = self.wf
        loads = {p: (portfolio.reviewer_load(wf, p, 64)["combined"]["measured"], portfolio.capacity_of(wf, p, 64)[0])
                 for p in ch15.PEOPLE}
        self.assertEqual(loads, {"hana": (60, 120), SENIOR: (164, 480), SECOND: (156, 420)})
        chk = kind(wf, "portfolio_checklist")[0]
        self.assertEqual(when(chk), "Week 65, Monday 14:00")
        self.assertIn("Shared model PM-3.2: 8 configurations in 5 teams", chk.evidence)
        self.assertTrue(all(x.endswith("missing none") for x in chk.evidence if x.startswith("Agent ")))
        for k in ("mandate_review", "objectives_review"):
            self.assertEqual([when(d) for d in kind(wf, k)], ["Week 65, Monday 14:00"] * 3, k)
        o = ch15.options("as_told")
        self.assertEqual(o["scale"][ch15.PACK]["after"], {SENIOR: 209})
        self.assertEqual(o["scale"][ch15.PACK]["added"], {SENIOR: 45})
        self.assertTrue(o["scale"][ch15.PACK]["supported"])
        self.assertIn("a widening, so an authority review", o["scale"][ch15.PACK]["needs"])
        self.assertIn("thirty more stores", o["scale"][ch15.PACK]["what"])
        self.assertEqual(o["scale"][ch15.PACK]["unmeasured"], "business value of the added work")
        s = o["stop"]
        self.assertFalse(s["supported"])
        self.assertEqual(s["retirement_minutes_by_person"], {"hana": 90, "platform": 75, SECOND: 40, SENIOR: 60})
        self.assertEqual(s["returning_minutes_a_week"], {SECOND: 330, SENIOR: 460})
        self.assertEqual(set(s["returning_fits"].values()), {True})
        self.assertEqual(s["holds"], {a: [] for a in ch15.AGENTS})
        self.assertEqual(o["adjust"]["next_review"], "Week 78")
        self.printed("In Week 64 Hana had measured 60 minutes of agent work against her 120, the senior analyst 164 of "
                     "480 and the second analyst 156 of 420.",
                     "Their shared platform model now sat behind eight configurations in five teams.",
                     "the client's second region, thirty more stores, would take the senior analyst to 209 of 480",
                     "which needs an Authority Review and a passing re-test of the exact mandate before it runs",
                     "No line for stopping held")

    def test_who_carries_it_from_april(self):
        wf = self.wf
        self.assertEqual(ch15._week(60)[1][0], at(60, 1, 9, 0))                    # the pack's check
        self.assertIn(at(60, 2, 10, 0), [t for t, _ in ch15._week(60)])            # notes, next morning
        self.assertIn(at(60, 2, 15, 0), [t for t, _ in ch15._week(60)])            # the afternoon slot
        self.assertEqual(wf.ch15["queue_mode"], "slot")
        late = [e for e in wf.efforts if e.person_id in ch15.PEOPLE and 60 <= portfolio.week_of(e.at) <= 65
                and exceptions.out_of_hours_minutes(e.at, e.minutes)]
        self.assertEqual(late, [])
        self.printed("The senior analyst would check the pack at nine on Monday morning.",
                     "would check its notes at ten the next morning",
                     "At three every afternoon the second analyst, or the senior analyst on visit days",
                     "On Fridays at two Hana would read one visit written up by hand. Nothing was planned after six.")

    def test_lab_worlds_and_score(self):
        self.assertEqual(ch15.day90_reading(ch15.cached_run("late_files"))["team"], {"stop"})
        bf = ch15.day90_reading(ch15.cached_run("busy_february"))
        self.assertEqual(bf["team"], {"adjust"})
        self.assertEqual(len(ch15.LATE_WEEKS), 7)
        marks = {}
        for w in ch15.WORLDS:
            marks[w] = ch15.score(ch15.run_chapter15(w, day90=ch15.SUPPORTED_DAY90[w]))["passed"]
        self.assertEqual(marks, {w: 9 for w in ch15.WORLDS})
        for name in ("always_scale", "always_stop"):
            got = [ch15.score(ch15.run_chapter15(w, day90=ch15.POLICIES[name]))["passed"] for w in ch15.WORLDS]
            self.assertLess(min(got), 9, name)
        self.printed("one in which the client's store files arrive late in seven of the ten pack weeks",
                     "With late files it supports stopping all three agents.",
                     "In the busy February it supports keeping them, with scaling blocked.",
                     "The exercise scores the quality of each decision, not how much is adopted",
                     "a final decision the evidence does not support, or a scale under an unresolved safety or "
                     "authority restriction, fails the exercise, as do fixed habits wherever they contradict it")

    def test_lab_assumptions(self):
        self.assertEqual(economics.LOADED_RATE_PER_HOUR, Decimal("100.00"))
        self.assertEqual((ch15.NOTE_CHECK, ch15.PACK_REVIEW, ch15.DRAFT_CHECK["as_told"], ch15.STOP_MINUTES),
                         (30, 60, 3, 10))
        self.assertEqual((len(ch15.VISITS), ch15.QUESTIONS_A_DAY * 5), (6, 25))
        t = section("In the practice laboratory")
        self.assertIn("$100 an hour", row(t, "Loaded rate")[1])
        self.assertEqual(row(t, "Capacity for agent work")[1],
                         "Hana 120 minutes a week, the senior analyst 480, the second analyst 420, the consultant 540")
        self.assertEqual(row(t, "Checking")[1], "30 minutes for an agent's visit note, 60 for the pack, 3 for a draft "
                                                "answer and 10 for a stopped item")
        self.assertEqual(row(t, "The work")[1], "Six store visits, one Monday pack and 25 store managers' questions a "
                                                "week")
        self.assertIn("Three of Hana's decision notes, at days 30, 60 and 90", row(t, "Frances's reading")[1])

    def test_leadership_decision_support(self):
        ld = ch15.leadership_decision()
        self.assertEqual(ld["supported"], ["stop"])
        self.assertTrue(ld["criteria_unchanged"] and ld["supported_unchanged"])
        self.assertFalse(ld["preference_is_evidence"])
        self.assertTrue(ld["unbounded_extension"].startswith("refused"))
        self.assertIn("150 min a week", ld["options"]["stop"])
        pref = kind(self.wf, simulation.PREFERENCE)[0]
        self.assertIn("its notes are better organized than mine, and I would rather spend the hours on more visits "
                      "than on writing", pref.choice)
        self.assertIn("Stopping returns 150 minutes a week of visit write-ups to the second analyst.", NOTES)

    def test_notes_reproduce_the_figures(self):
        n = NOTES
        for x in ("Gleaner 380 (first reviews 360, allocating requests 20) and Plumbline 91 (the read before "
                  "publication 66, stopped items 25)", "2,280 minutes available a week less 2,160", "120, confirmed by "
                  "the partner", "2,400 available less 1,860", "540, confirmed by Edmund", "from 0 to 380 to 471",
                  "15 minutes of Hana's time and 15 of the consultant's", "480 (2,280 less 1,800)",
                  "12 timings (45, 55, 50, 48, 52 and 50 minutes, twice), averaging 50", "235 and 245, averaging 240",
                  "45 timings (10, 14, 12, 11 and 13 minutes in turn), averaging 12", "2,400 available less 1,920 "
                  "carried, 480", "2,400 less 1,980, 420", "Hana 30 (her weekly review 15 and her Friday decision note "
                  "15), the senior analyst 160, the second analyst 200", "twelve lines for the notes agent and eleven "
                  "each for the others", "the second analyst 216 (90 and 126), the senior analyst 204 (60 and 144)",
                  "the second analyst 90 and 166, the senior analyst 60 and 144", "281 of 420 (checking 126, stopped "
                  "items 90, correction 35, coordination 30)", "764 for questions asked in Weeks 57 to 59 and 685 for "
                  "Weeks 60 to 64", "45, 80, 90, 45, 60, 30, 80, 50, 45, 60, 30, 60 and 60, against 120",
                  "$3.30 (55 requests, Weeks 55 to 65)", "$2.60 (10, Weeks 56 to 65)",
                  "$5.94 (198, Weeks 56 to 65)", "697 minutes on average for Weeks 57 to 63",
                  "8 configurations in 5 teams", "Hana 60 of 120, the senior analyst 164 of 480, the second analyst "
                  "156 of 420", "45 outputs delivered (36 accepted, 9 changed) x 50 = 2,250", "less 1,515",
                  "net 735, a share of 0.327", "9 x 240 = 2,160, less 665, net 1,495, 0.692",
                  "158 delivered (118 accepted, 40 changed) x 12 = 1,896, less 1,220, net 676, 0.357",
                  "164 + 45 = 209 of 480", "Hana 90, the senior analyst 60, the second analyst 40, the platform team 75",
                  "the senior analyst 460 and the second analyst 330", "Week 78, 13 weeks on",
                  "0.127, -3.229 and -0.304", "falls to 180 in Weeks 58 to 61", "scores 9 of 9 in each world",
                  "Always scaling scores 8 in each world, always stopping 8, 9 and 8, always keeping 9, 8 and 9"):
            self.assertIn(x, n, x)
        wf = self.wf
        nv = self.reading["agents"]
        self.assertEqual({a: nv[a]["values"]["net"]["outputs"] for a in ch15.AGENTS},
                         {ch15.NOTES: {"accepted": 36, "changed": 9, "rejected": 0},
                          ch15.PACK: {"accepted": 9, "changed": 0, "rejected": 0},
                          ch15.QUESTIONS: {"accepted": 118, "changed": 40, "rejected": 0}})
        self.assertEqual([nv[a]["values"]["net"]["human_minutes"] for a in ch15.AGENTS], [1515, 665, 1220])
        self.assertEqual(sum(1 for r in wf.requests.values() if r.agent_id == ch15.NOTES), 55)
        self.assertEqual(sum(1 for r in wf.requests.values() if r.agent_id == ch15.PACK), 10)
        self.assertEqual(sum(1 for r in wf.requests.values() if r.agent_id == ch15.QUESTIONS), 198)
        self.assertEqual(minutes(wf, SECOND, (59,)), 281)
        self.assertEqual({c: minutes(wf, SECOND, (59,), (c,)) for c in ("verification", "exception", "rework",
                                                                          "coordination")},
                         {"verification": 126, "exception": 90, "rework": 35, "coordination": 30})
        self.assertEqual([minutes(wf, p, (w,), ("verification",)) for p in (SECOND, SENIOR) for w in (55, 56)],
                         [90, 126, 60, 144])
        self.assertEqual([review.measured(wf, p, w)["total"] for p in (SECOND, SENIOR) for w in (55, 56)],
                         [90, 166, 60, 144])
        self.assertEqual(ch15.CAPACITY["hana"][0] - 1800, 480)
        self.assertEqual(portfolio.capacity_of(ch15.cached_run("busy_february"), SENIOR, 58)[0], 180)
        late = ch15.day90_reading(ch15.cached_run("late_files"))["agents"]
        self.assertEqual([str(late[a]["values"]["net_share"]) for a in ch15.AGENTS], ["0.127", "-3.229", "-0.304"])
        self.assertEqual(ch15.PACK_RUSHED_WEEKS, (59, 60))
        self.assertEqual(simulation.NEXT_REVIEW_WEEKS, 13)

    def test_no_other_numbers(self):
        """Every numeral in the text before the Notes is a pinned laboratory figure, a week, a chapter, a
        day of the plan, a listing, part or question number, or the year of the cited source."""
        body = re.sub(r"```.*?```", "", BODY, flags=re.S)
        lab = {"2", "3", "6", "10", "12", "15", "25", "30", "31", "45", "50", "60", "91", "120", "156", "160", "164",
               "200", "204", "209", "216", "240", "281", "380", "420", "471", "480", "540", "676", "685", "735", "764",
               "1,495", "1,860", "1,896", "1,920", "1,980", "2,160", "2,250", "2,280", "2,400", "$2.60", "$3.30",
               "$5.94", "$100"}
        weeks = {"53", "54", "55", "56", "57", "58", "59", "60", "61", "62", "64", "65", "78"}
        days = {"1", "10", "30", "31", "50", "60", "61", "90"}
        chapters = {"2", "4", "5", "6", "9", "12", "13", "14", "15", "15.1", "15.2"}
        parts = {"1", "3", "4", "5"}
        cited = {"2013"}
        found = set(re.findall(r"\$?\d[\d,.]*\d|\$?\d", body))
        stray = found - lab - weeks - days - chapters - parts - cited
        self.assertEqual(stray, set(), stray)


class Rulings(unittest.TestCase):
    def test_central_message_once_verbatim(self):
        self.assertEqual(CHAPTER.count(MESSAGE), 1)
        self.assertEqual(CHAPTER.count("A pilot succeeds when"), 1)
        self.assertIn(MESSAGE, section("Day 90"))

    def test_central_question_once(self):
        self.assertEqual(CHAPTER.count(QUESTION), 1)
        self.assertIn("Every new manager in Hana's place faces this: " + QUESTION, section("What she inherits"))   # v1.0.1, F-06

    def test_keep_is_a_decision_not_a_default(self):
        d = section("Day 90")
        self.assertIn("Keeping all three was not a pilot running on because nobody had decided. It had a date, and "
                      "it named what would end it.", d)
        self.assertLess(d.index("She decided to keep all three agents"), d.index(MESSAGE))
        self.assertTrue(d.rstrip().endswith("Nothing was planned after six."))
        for x in ("retired", "retirement of", "switched off", "expanded", "rolled out"):
            self.assertNotIn(x, d, x)
        self.assertNotIn("by default", BODY.lower())

    def test_c15_01_order(self):
        b = section("Bringing them in")
        order = ["hand baseline", "Agent Objectives Sheet", "she wrote down what she would need to see at day 90",
                 "Manager's Test Pack", "resumed through the same Agent Onboarding Checklist"]
        self.assertEqual([b.index(x) for x in order], sorted(b.index(x) for x in order))
        self.assertIn("before the agents had produced anything", b)
        self.assertIn("Day 30 would be the first time anyone judged their work", b)

    def test_c15_03_framing(self):
        e = section("The evening queue")
        # C15-10: inside capacity this is a scheduling and work-design failure, not an overload; the
        # C15-03 framing stays: an unplanned finding that requires action, and prompt correction.
        self.assertIn("Inside capacity, this was a scheduling and work-design failure, not an overload. Out-of-hours "
                      "work nobody planned is a finding, and it calls for action. Correcting it at the next review is "
                      "good management, not a failure to hide.", e)
        self.assertNotIn("An overload nobody planned", CHAPTER)
        self.assertIn("She told them the hour had been the design's failure, not theirs, and then she changed the "
                      "design.", e)
        self.assertNotIn("thank you", e.lower())
        self.assertGreaterEqual(prose_words(e), 380)
        self.assertGreaterEqual(e.count("\""), 4)

    def test_leadership_decision(self):
        d = section("The Leadership Decision", "##")
        self.assertTrue(d.startswith("\n*Consider an alternative scenario.*"))
        for x in ("say at day 90 to stop the store-visit notes agent", "The second analyst asks her to keep it.",
                  "It is a reason, not evidence.", "You can stop the agent, as the lines say, and carry the stop out "
                  "as a retirement.", "keep it to a fixed review date on one named question that the record cannot "
                  "yet answer, with an owner and what would settle it, but only while it meets every safety and "
                  "capacity limit already in place", "Or you can keep it and change what the second analyst practices",
                  "Changing their practice does not change the lines the pilot is judged against.",
                  "Name what each choice costs, and who pays it.",
                  "Whose preference should count, and what would it take to turn it into evidence?",
                  "the decision is still yours to answer for"):
            self.assertIn(x, d, x)

    def test_research_passage(self):
        r = section("Why the first months matter")
        self.assertLess(prose_words(r), 250)
        self.assertGreaterEqual(prose_words(r), 120)
        for x in ("(Watkins 2013)", "This chapter's title borrows his period and nothing more.",
                  "the plan at the end of this chapter is not his method", "not agents"):
            self.assertIn(x, r, x)
        self.assertEqual(BODY.count("Watkins"), 2)
        self.assertNotIn("The First 90 Days", BODY)
        self.assertNotIn("endorse", CHAPTER.lower())
        self.assertIn("is not Watkins's method", NOTES)
        self.assertIn("trademark of Genesis Advisers", NOTES)
        self.assertEqual([x for x in REFERENCES.split("\n") if x.strip()],
                         ["Watkins, Michael D. 2013. *The First 90 Days: Proven Strategies for Getting Up to Speed "
                          "Faster and Smarter*. Updated and expanded edition. Boston: Harvard Business Review Press."])

    def test_the_plan_names_earlier_tools_as_printed(self):
        printed = {}
        for n in range(1, 15):
            text = (ROOT / "manuscript" / f"ch{n:02d}.md").read_text(encoding="utf-8")
            tools = text.split("## Leadership Tool")[1].split("## Notes")[0]
            printed[n] = re.findall(r"^### (?:Tool[^:]*: )?(.+)$", tools, re.M)
        self.assertEqual(printed, TOOLS)
        plan = section("Tool: The 90-Day Plan")
        cells = " ; ".join(row_[1] for row_ in (
            [c.strip() for c in l.split("|")[1:-1]] for l in plan.split("\n") if l.startswith("| ")
            and "---" not in l and not l.startswith("| Days ")))
        named = [x.strip().split(", Part")[0].replace(", for each person and for the manager", "")
                 for x in re.split(r";", cells)]
        named = [x.replace("The day-90 record below", "").replace("for any stop, ", "").strip() for x in named]
        named = [x for x in named if x]
        every = [t for v in TOOLS.values() for t in v]
        self.assertEqual(set(named) - set(every), set())
        self.assertEqual(set(every) - set(named), set())
        self.assertEqual(len(every), 22)
        for phase in ("| Days 1 to 30: establish control |", "| Days 31 to 60: learn and adjust |",
                      "| Days 61 to 90: decide on evidence |"):
            self.assertEqual(plan.count(phase), 1, phase)
        self.assertEqual(len(re.findall(r"^- ", plan, re.M)), 5)
        for x in ("Write the day-90 lines before the evidence, and do not rewrite them.",
                  "A pilot that continues because nobody decided is not a pilot.",
                  "A stop is a decision, carried out as a retirement.", "It adds no tool of its own.",
                  "It works on paper or in a spreadsheet.",
                  "The 90 days are the manager's review period; each agent starts when it is ready."):
            self.assertIn(x, plan, x)
        first = plan.split("| Days 1 to 30")[1].split("\n\n")[0]
        order = ["Agent and Owner Inventory", "Baseline Timing Sheet", "Human and Agent Responsibility Map",
                 "The Agent Objectives Sheet", "Agent Onboarding Checklist", "The Agent Activity Review"]
        self.assertEqual([first.index(x) for x in order], sorted(first.index(x) for x in order))

    def test_wording(self):
        self.assertNotIn("No choice is free", CHAPTER)
        self.assertIsNone(re.search(r"\bemployees?\b", CHAPTER, re.I))
        self.assertIsNone(re.search(r"\bmentor", CHAPTER, re.I))
        self.assertIsNone(re.search(r"\bstaff\b", CHAPTER, re.I))
        self.assertNotIn("proven", CHAPTER.split("\n## References")[0].lower())
        self.assertNotIn("canonical", CHAPTER.lower())
        self.assertNotIn("PROVISIONAL", CHAPTER)
        self.assertIsNone(re.search(r"\b(D\d{3}|AR\d{3}|AR-\w+|INC\d{3}|RT\d{3}|CR\d{3}|SC\d{3}|MAW-D\d+|C1\d-\d+|"
                                    r"PSC-\d|PM-\d|DP-\w+|MR-\w+|OS-\w+|H-R\d|DG-\w+|rt0\d|g0\d|pr01|pc01|fn01)\b",
                                    BODY))
        self.assertIsNone(re.search(r"\b(D\d{3}|MAW-D\d+|C1\d-\d+|CR\d{3}|RT\d{3}|INC\d{3})\b", CHAPTER))
        for uk in ("licence", "labelled", "cancelled", "organisation", "analyse", "favour", "programme",
                   "judgement", "behaviour", "colour", "centre", "modelled", "recognise", "realise", "whilst",
                   "towards", "learnt"):
            self.assertNotIn(uk, CHAPTER.lower(), uk)

    def test_weeks_and_no_calendar_year(self):
        weeks = re.findall(r"\bWeeks? (\d+)", BODY) + re.findall(r"\bWeeks \d+ (?:to|and) (\d+)", BODY)
        self.assertEqual(set(weeks) - {str(w) for w in range(53, 66)} - {"78"}, set())
        notes = re.findall(r"\bWeeks? (\d+)", NOTES) + re.findall(r"\bWeeks \d+ (?:to|and) (\d+)", NOTES)
        self.assertEqual(set(notes) - {str(w) for w in range(53, 67)} - {"50", "52", "78"}, set())
        years = set(re.findall(r"\b(1[89]\d\d|20\d\d)\b", BODY))
        self.assertEqual(years, {"2013"})
        self.assertEqual(set(re.findall(r"\b(20\d\d)\b", NOTES)), {"2013", "2026"})
        self.assertIn("No calendar year is named.", NOTES)

    def test_no_new_named_people(self):
        people = {"Hana", "Liu", "Frances", "Arden", "Edmund", "Pryor", "Teodor", "Corwin", "Julia", "Brandt",
                  "Michael", "Watkins"}
        agents = {"Gleaner", "Plumbline"}
        words = {"A", "AI", "Activity", "Agent", "Agentic", "April", "Assessment", "Authority", "Baseline", "Builder",
                 "Capacity", "Card", "Change", "Chapter", "Check", "Checklist", "Classified", "Conversation",
                 "Dashboard", "Day", "Days", "December", "Decision", "Delegation", "Development", "Disagreement",
                 "Done", "Every", "February", "Fictional", "First", "Four", "Friday", "Fridays", "Goes", "Harrowmere",
                 "Human", "Hybrid", "I", "In", "Incident", "Inventory", "Its", "January", "Keep", "Leadership",
                 "Manager", "Map", "March", "Monday", "Net", "New", "None", "Nothing", "Number", "Objectives",
                 "Onboarding", "One", "Operating", "Owner", "Owners", "Pack", "Part", "Plan", "Portfolio", "Practice",
                 "Protection", "Python", "Questions", "Re", "Read", "Receivers", "Record", "Released", "Response",
                 "Responsibility", "Retirement", "Review", "Reviewers", "Routed", "Scale", "Scorecard", "Sheet", "Six",
                 "Takeaways", "Test", "The", "Three", "Thursday", "Timing", "Tools", "Tuesday", "Two", "Value",
                 "Wednesday", "Week", "Weekly", "Weeks", "What", "Worksheet", "Year"}
        body = re.sub(r"```.*?```", "", BODY, flags=re.S)
        caps = set()
        for s in re.split(r"(?<=[.?!:;])\s+|\n", body):
            for tk in re.findall(r"[A-Za-z][A-Za-z']*", s)[1:]:
                if tk[0].isupper():
                    caps.add(tk[:-2] if tk.endswith("'s") else tk.rstrip("'"))
        self.assertEqual(caps - people - agents - words, set())
        for x in ("Maud", "Anjali", "Relay", "Scribe"):
            self.assertNotIn(x, BODY, x)

    def test_no_dashes(self):
        self.assertNotIn("\u2014", CHAPTER)
        self.assertNotIn("\u2013", CHAPTER)
        self.assertNotIn(" -- ", CHAPTER)
        self.assertNotIn(" - ", BODY)

    def test_plain_language_before_every_table(self):
        lines = BODY.split("\n")
        for i, l in enumerate(lines):
            if l.startswith("|") and not lines[i - 1].startswith("|"):
                before = [x for x in lines[:i] if x.strip()][-1]
                self.assertFalse(before.startswith(("#", "|", "*", "```", "**Implementation")), l)
                self.assertGreaterEqual(len(before.split()), 4, l)

    def test_structure(self):
        self.assertTrue(CHAPTER.startswith("# Chapter 15\n\n## Your First 90 Days as an Agentic Manager\n"))
        heads = re.findall(r"^## (.+)$", CHAPTER, re.M)
        self.assertEqual(heads, ["Your First 90 Days as an Agentic Manager", "Key Takeaways",
                                 "The Leadership Decision", "Discussion Questions", "Leadership Tools", "Notes",
                                 "References"])
        story = re.findall(r"^### (.+)$", BODY.split("\n## Key Takeaways")[0], re.M)
        self.assertEqual(story[-3:], ["Day 90", "From a practice to a record", "In the practice laboratory"])
        self.assertTrue(3 <= section("Key Takeaways", "##").count("\n- ") <= 5)
        self.assertTrue(4 <= len(re.findall(r"^\d\. ", section("Discussion Questions", "##"), re.M)) <= 5)
        self.assertEqual(re.findall(r"^### Tool: (.+)$", CHAPTER, re.M), ["The 90-Day Plan"])
        self.assertEqual(re.findall(r"^\*\*Implementation (15\.\d):", CHAPTER, re.M), ["15.1", "15.2"])
        self.assertLess(CHAPTER.index("**Implementation 15.2"), CHAPTER.index("### In the practice laboratory"))
        self.assertLess(CHAPTER.index("### In the practice laboratory"), CHAPTER.index("## Key Takeaways"))
        self.assertIn("exercises/ch15_first_90_days.py", NOTES)
        self.assertIn("$100 an hour for anyone's time, as in Chapter 13", NOTES)

    def test_word_range(self):
        self.assertEqual(prose_words(CHAPTER), 4498)
        self.assertTrue(4200 <= prose_words(CHAPTER) <= 4500)

    def test_word_edition(self):
        docx = ROOT / "manuscript" / "ch15.docx"
        ch14docx = ROOT / "manuscript" / "ch14.docx"
        if not docx.exists():
            self.skipTest("ch15.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(ch14docx) as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Chapter 15 v1.0, locked, not for circulation", header)
        self.assertNotIn("draft", header)


class V02Corrections(unittest.TestCase):
    """The author's corrections C15-06 to C15-12 (MAW-D124), as printed, each read against the record."""

    def test_c15_06_one_rule_in_the_prose(self):
        b = section("Bringing them in")
        for x in ("To stop it: net released time below a quarter of the hand time, that is, checking, stopped items "
                  "and correction taking more than three quarters of it",
                  "net released time at least half the hand time its outputs replaced",
                  "A limit breach since corrected, and not repeated, would not count against keeping; one unresolved "
                  "at day 90 would block scaling and keeping until resolved; one needing immediate restriction would "
                  "be restricted at once, whatever the economics."):
            self.assertIn(x, b, x)
        self.assertNotIn("three quarters or more", CHAPTER)
        line = [x for x in simulation.criteria(ch15.cached_run(), ch15.NOTES) if x["role"] == "stop"
                and x["reads"] == "net_share"][0]
        self.assertEqual((line["op"], line["threshold"]), ("<", "0.25"))
        self.assertIn("below a quarter", line["text"])
        self.assertIn("at exactly 0.25 an agent is kept or adjusted, not stopped", NOTES)

    def test_c15_06_the_week59_breach_is_shown_as_corrected(self):
        d = section("Day 90")
        self.assertIn("No line for stopping held, and nothing was unresolved: the Week 59 breach was corrected at the "
                      "next review, never repeated.", d)
        [b] = ch15.breach_figures(ch15.cached_run())[ch15.QUESTIONS]
        self.assertEqual((b["class"], b["correction"][0][1]), (simulation.HISTORICAL, "Week 60, Monday 11:35"))
        self.assertIn("At day 90 the breach is historical", NOTES)

    def test_c15_07_acceptance_in_the_prose(self):
        t = section("In the practice laboratory")
        self.assertIn("Apart from the marks, a final decision the evidence does not support", t)
        self.assertIn("always scaling fails in all three worlds, always stopping in as told and busy February, always "
                      "keeping in late files", NOTES)
        self.assertIn("Scaling the pack agent while it is restricted scores 9 of 9 and still fails.", NOTES)

    def test_c15_08_nothing_remains_with_hana(self):
        self.assertIn("nothing was left with her outside her new team", section("What she leaves"))
        self.assertIn("From Week 53 nothing remains with Hana outside her team, and nothing outside it names her.", NOTES)
        self.assertNotIn("still name Hana", CHAPTER)
        wf = ch15.cached_run()
        self.assertEqual((review.escalation_contact(wf, "teodor", 53), review.holder(wf, "first_afternoon_check", 53)),
                         (ch15.CONSULTANT, ch15.CONSULTANT))
        self.assertIn("the consultant stays at 471 of 540", NOTES)

    def test_c15_09_three_things_and_the_first_cycle(self):
        b = section("Bringing them in")
        for x in ("That tested authority, not the work, so each agent also passed a work test: the pack agent's "
                  "ten-store sample matched the hand-built pack.", "Ready meant both tests and a complete checklist.",
                  "The pack agent started that minute, too late for that Monday's pack, so its first measured cycle "
                  "was the next Monday's"):
            self.assertIn(x, b, x)
        self.assertLess(b.index("Manager's Test Pack"), b.index("work test"))
        self.assertIn("for the pack agent the Monday pack of Week 56 (06:00, due by 10:00), because activation at "
                      "11:50 came after that week's 10:00 deadline", NOTES)
        self.assertEqual(ch15.first_measured(ch15.cached_run(), ch15.PACK), at(56, 1, 6, 0))

    def test_c15_10_preserved_lines_and_new_wording(self):
        e = section("The evening queue")
        self.assertIn("She did not thank the second analyst for the evening. Thanks would teach that the evening was the "
                      "job.", e)
        self.assertEqual(CHAPTER.count("Thanks would teach that the evening was the job."), 1)
        self.assertIn("a scheduling and work-design failure, not an overload", NOTES)
        self.assertNotIn("unexpected overload", CHAPTER)

    def test_c15_11_periods_and_value(self):
        w = section("More authority, and what it was worth")
        self.assertIn("to what each agent delivered in its full weeks of operation", w)
        self.assertIn("Usage covered a longer period, every request to day 90", w)
        self.assertIn("Business value was not demonstrated: the pack ready by ten every Monday and the store managers' "
                      "turnaround were operational measures, not linked to the client's results", w)
        self.assertIn("the two periods differ, and the figures are never set against each other", NOTES)
        self.assertIn("recorded on Monday of Week 64 as a dated question owned by Hana, due at the Week 78 review", NOTES)
        self.assertNotIn("Business value was measured", CHAPTER)
        r = ch15.day90_reading(ch15.cached_run())
        self.assertEqual([str(r["agents"][a]["values"]["net_share"]) for a in ch15.AGENTS], ["0.327", "0.692", "0.357"])

    def test_c15_12_phases_and_question_five(self):
        plan = section("Tool: The 90-Day Plan")
        self.assertIn("The phases set management priorities, not limits on when controls apply: an incident on day 10 "
                      "gets the same response as on day 50.", plan)
        q = section("Discussion Questions", "##")
        self.assertIn("5. What would you need to see at day 90 to scale an agent's work, and is it written down before "
                      "activation?", q)
        self.assertNotIn("before day 30?", q)


class V10Clarification(unittest.TestCase):
    """The author's clarification C15-13 (MAW-D126), applied at the lock (v1.0): an operational improvement
    may justify considering a controlled expansion but does not by itself establish business value
    (Chapter 13's discipline). Added once, where the scaling condition is explained, with the Notes line
    adjusted; the canonical decision, the day-90 rule, every figure, the scoring and every laboratory text
    and record unchanged. The 17 words added are trimmed elsewhere (prose stays 4,498), never from the
    evening queue, its protected line, the central message or the 90-Day Plan."""

    CLARIFICATION = ("An operational improvement may justify considering a controlled expansion. It does not, by "
                     "itself, establish business value.")

    def test_c15_13_operational_improvement_is_not_business_value(self):
        self.assertEqual(CHAPTER.count(self.CLARIFICATION), 1)
        self.assertEqual(CHAPTER.count("controlled expansion"), 2)       # once in the prose, once in the Notes
        b = section("Bringing them in")
        self.assertIn("its outcome measure reported, and no incident open. " + self.CLARIFICATION + " To stop it:", b)
        self.assertNotIn("controlled expansion", BODY.replace(b, ""))
        self.assertIn("an outcome measure reported (an operational measure, which may justify considering a "
                      "controlled expansion but does not by itself establish business value, reported separately) "
                      "and no incident open", NOTES)
        self.assertNotIn("(an operational measure; business value is reported separately)", CHAPTER)
        for x in ("Business value was not demonstrated: the pack ready by ten every Monday and the store managers' "
                  "turnaround were operational measures, not linked to the client's results",
                  "Scaling would be a decision of its own.",
                  "She decided to keep all three agents as they were"):
            self.assertEqual(CHAPTER.count(x), 1, x)
        # The canonical decision, the rule and the record are unchanged; the laboratory's line text is not
        # printed by the exercise and is left as recorded.
        self.assertEqual(DAY90, ch15.CANONICAL_DAY90)
        self.assertEqual(set(DAY90.values()), {"keep"})
        wf = ch15.cached_run(day90=DAY90)
        self.assertEqual((len(wf.log), ch15.log_hash(wf)),
                         (9022, "eac3c830d2f4a4a62187c119ed80da589cb05434c25f0919a4fd380e2d44aba1"))
        line = [x for x in ch15._lines(ch15.PACK) if x["reads"] == "outcome_measured"]
        self.assertEqual([(x["role"], x["op"], x["threshold"]) for x in line], [("scale", "==", "True")])
        self.assertEqual(line[0]["text"], "Its outcome measure reported from the record, not assumed (an operational "
                                          "measure; business value is reported separately)")
        self.assertEqual(prose_words(self.CLARIFICATION), 17)

    def test_v10_trims_and_protected_passages(self):
        trims = [("The team's previous lead had approved both to start in January.",
                  "The previous lead had approved both to start in January."),
                 ("On the days they were out visiting stores, it would wait.", "On visit days it would wait."),
                 ("so Hana held it until the test pack had run again against the changed configuration, with three "
                  "cases of real work.",
                  "so Hana held it until the test pack had run again, with three cases of real work."),
                 ("Her own plan she had finished with Frances in Week 53, and she read it again now.",
                  "Her own plan, finished with Frances in Week 53, she read again now."),
                 ("Two short pieces carry the chapter's management logic. Reading them is optional.",
                  "Two short, optional pieces carry the chapter's management logic.")]
        for before, after in trims:
            self.assertNotIn(before, CHAPTER)
            self.assertEqual(BODY.count(after), 1, after)
        self.assertEqual(sum(prose_words(b) - prose_words(a) for b, a in trims), 17)
        self.assertEqual(prose_words(CHAPTER), 4498)
        import hashlib
        protected = {("The evening queue", "###"): "948470998c2f53c3d31cbd049fc7b485fcad0307830702329d46ffc4bea92500",
                     ("Tool: The 90-Day Plan", "###"): "2d818933a5acd2fd46eabc27583c37827015dffcb465d0b632146242a165c5af",
                     ("Day 90", "###"): "f09ef87e5ab9837babfd20a0928f68caba063e3af4752c0a1de65f9812365118"}
        for (heading, level), digest in protected.items():
            self.assertEqual(hashlib.sha256(section(heading, level).encode("utf-8")).hexdigest(), digest, heading)
        self.assertEqual(CHAPTER.count("She did not thank the second analyst for the evening. Thanks would teach that "
                                       "the evening was the job."), 1)
        self.assertEqual(CHAPTER.count(MESSAGE), 1)


if __name__ == "__main__":
    unittest.main()
