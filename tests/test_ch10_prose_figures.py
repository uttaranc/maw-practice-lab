"""Chapter 10: every number the chapter prints is produced by the laboratory.

Each test reads the figure from the canonical run (take the disagreement apart; Gleaner
gathers the evidence and Teodor checks it) or from the alternative named, and checks that
the chapter prints the same figure. It also pins the author's wording rulings (MAW-D75):
the central message appears once, nothing is called proven, and no option is labeled
correct. Figures from the cited studies (Notes) are not laboratory figures and are not
tested here.
"""
import math
import re
import unittest
from pathlib import Path

from maw.core.clock import describe
from maw.sim import kellbrook_ch10 as ch10

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch10.md").read_text(encoding="utf-8")
DAYS = {"Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3, "Friday": 4}
CENTRAL = ("The manager's responsibility is not to decide whom to believe. It is to determine "
           "what the evidence supports, what remains uncertain and who has the authority to "
           "decide.")


def minutes(when):
    """'Week 35, Thursday 17:00' as minutes from the start of Week 35 (for differences)."""
    m = re.fullmatch(r"Week (\d+), (\w+) (\d\d):(\d\d)", when)
    week, day, hh, mm = int(m.group(1)), DAYS[m.group(2)], int(m.group(3)), int(m.group(4))
    return ((week - 35) * 7 + day) * 1440 + hh * 60 + mm


def prose_words(text):
    """Counted as for Chapter 9: excluding headings, tables, code, captions,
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


class ProseFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = ch10.outcome()
        cls.rows = {(r["handling"], r["analysis"]): r for r in ch10.options()}
        cls.rerun = ch10.outcome({"handling": "take_apart", "analysis": "harrowmere_rerun"})

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_the_week_opens(self):
        self.assertEqual(describe(ch10.EDMUND_AT), "Week 35, Tuesday 11:00")
        self.assertEqual(ch10.NOTICE_FROM, 38)
        self.assertEqual(self.o["edmund"][0][2], "Owner edmund; due Week 38")
        self.assertTrue(self.o["inc001_4_open"])
        self.assertEqual(describe(ch10.AGENT_RUN_AT), "Week 35, Wednesday 06:00")
        self.assertEqual(describe(ch10.MAUD_ASKS_AT), "Week 35, Wednesday 09:30")
        self.assertEqual(describe(ch10.STEERING_AT), "Week 36, Thursday 10:00")
        self.assertEqual(describe(ch10.READ_AT), "Week 35, Wednesday 10:00")
        self.assertEqual(describe(ch10.LINE_AT), "Week 35, Wednesday 10:45")
        self.assertEqual((describe(ch10.REASONS_AT), ch10.REASONS_MINUTES),
                         ("Week 35, Wednesday 11:00", 30))
        self.assertEqual(ch10.SUMMARY_MINUTES, 45)
        self.printed("On Tuesday at eleven Edmund met it", "from Week 38", "it was not escalated",
                     "On Wednesday at six in the morning", "At half past nine Maud asked",
                     "Thursday of the following week at ten", "At ten Teodor Corwin",
                     "the 45 minutes", "At a quarter to eleven", "From eleven he spent half an hour")
        self.assertEqual(CHAPTER.count("Kellbrook cannot change the client's planning agent"), 1)

    def test_two_recommendations_in_their_own_words(self):
        self.printed('"' + ch10.REC["A"]["recommends"] + '."', '"' + ch10.REC["B"]["recommends"] + '."')
        self.assertEqual(ch10.VOLUME, {"A": 62000, "B": 84000})
        self.assertEqual(ch10.DEPOT4_SPARE, 70000)
        self.assertEqual([bool(c) for _, c in ch10.REC["A"]["evidence"]], [False] * 4)
        self.assertEqual(sum(bool(c) for _, c in ch10.REC["B"]["evidence"]), 1)
        self.assertEqual((describe(ch10.OPEN_AT), ch10.OPEN_MINUTES), ("Week 35, Wednesday 14:00", 30))
        self.assertEqual(describe(ch10.DECIDE_AT), "Week 35, Wednesday 14:30")
        self.assertEqual(describe(ch10.WORK_FROM), "Week 35, Wednesday 14:45")
        self.printed("62,000 pallets, down from 84,000", "spare capacity of 70,000 pallets a year",
                     "Nobody had checked any of them", "84,000 pallets", "only the brief had been checked",
                     "At two o'clock she read both", "At half past two Frances recorded",
                     "At a quarter to three Gleaner carried out four requests")

    def test_the_fact(self):
        p1 = self.o["assess"]["P1"]
        self.assertEqual((p1["supports"], p1["checked_by"], p1["party"]), ("B", "teodor", True))
        self.assertEqual((ch10.saving(62000, "pre"), ch10.saving(62000, "current")), (1668000, 1389000))
        self.assertEqual(round(279000 / 1668000, 3), 0.167)          # about a sixth
        self.printed("the saving was $1,389,000 a year, not $1,668,000: smaller by $279,000, about a sixth, "
                     "and still a saving", "one of the two parties to the disagreement")

    def test_the_assumption(self):
        p2 = self.o["assess"]["P2"]
        self.assertTrue(p2["results"]["A"].startswith("$1,389,000"))
        self.assertTrue(p2["results"]["B"].startswith("$558,000"))
        self.assertEqual(ch10.saving(84000, "current"), 558000)
        self.assertEqual((84000 - ch10.DEPOT4_SPARE, ch10.OVERFLOW_PER_PALLET), (14000, 35))
        self.assertEqual([v for _, _, v in ch10.EVIDENCE], [65000, 57000, 78000])
        self.assertIn("96,000, 90,000 and 84,000", ch10.EVIDENCE[2][1])
        self.assertEqual((p2["for"], p2["supported"], p2["standing"]), ({"A": 2, "B": 1}, "A", "better supported"))
        self.printed("At current rates, closing Depot 7 saved $2,350,000 a year, less $15.50 for each "
                     "pallet moved to Depot 4.", "On the agent's forecast of 62,000 pallets, that left "
                     "$1,389,000.", "On Teodor's 84,000, it left $558,000: 22,000 more pallets to move, "
                     "and 14,000 of them beyond Depot 4's spare capacity of 70,000, overflowing at $35 each.",
                     "2,350,000 - 1,302,000 - 490,000 = $558,000",       # v1.0.1 (S3), Notes
                     "running at 65,000 pallets a year",
                     "came to 57,000", "96,000, 90,000 and 84,000, gave a trend of 78,000",
                     "Two items favored the agent's forecast and one favored Teodor's",
                     "the agent's forecast was better supported")

    def test_objective_and_risk(self):
        self.assertEqual((ch10.SLOWER, ch10.ACCOUNTS), (9, 23))
        self.assertEqual(self.o["assess"]["P3"]["owner"], "maud")
        items = self.o["assess"]["P4"]["items"]
        self.assertEqual({i: r["class"] for i, r in items.items()},
                         {"R1": "commercial", "R2": "commitment", "R3": "others"})
        self.assertTrue(items["R1"]["exposure"].startswith("5 accounts with no contracted delivery time"))
        self.assertTrue(items["R2"]["exposure"].startswith("4 accounts with contracted next-day delivery"))
        self.assertEqual([r["may_accept"] for r in items.values()], [True, False, False])
        self.assertFalse(any(r["accepted"] for r in items.values()))
        self.printed("Nine of Depot 7's 23 accounts", "Five of the nine accounts had no contracted delivery time",
                     "Four accounts had next-day delivery written into their contracts",
                     "fell on Depot 7's staff")

    def test_the_note(self):
        a = self.o["advice"]
        self.assertEqual((a["by"], a["role"]), ("frances", "advice"))
        self.printed('"' + a["choice"] + '."')
        self.assertIn("above 73,000 pallets", ch10.REOPEN_TAKE_APART[0])
        self.assertIn("below 62,000", ch10.REOPEN_TAKE_APART[3])
        self.assertEqual(len(ch10.REOPEN_TAKE_APART), 4)
        self.assertEqual((self.o["ready"], self.o["reached_at"]), ("Week 35, Thursday 14:00", "Week 35, Thursday 17:00"))
        self.assertEqual((self.o["hours_after_question"], self.o["minutes_before_steering"]), (31.5, 161 * 60))
        w = self.o["work"]
        self.assertEqual((w["kellbrook_minutes"], w["people"], w["gleaner_requests"], w["client_minutes"]),
                         (240, {"frances": 90, "teodor": 150}, 4, 0))
        p = self.rows[("pass_agent", "gleaner_then_teodor")]
        self.assertEqual((p["kellbrook_minutes"], p["reached_at"]), (96, "Week 35, Wednesday 16:15"))
        self.assertEqual(minutes(self.o["reached_at"]) - minutes(p["reached_at"]), 24 * 60 + 45)
        self.printed("annual rate above 73,000 pallets, midway between the two forecasts",
                     "falling below 62,000 pallets a year", "from four to five on Thursday",
                     "The note reached Maud at five on Thursday, 31.5 hours after she had asked and 161 hours",
                     "240 minutes of people's time, 150 of them Teodor's", "and 90 of them Frances's",
                     "four of Gleaner's requests", "would have cost 96 minutes and reached her 24 hours and 45 minutes sooner")

    def test_whose_time(self):
        left = {k: r["left_for_maud"] for k, r in self.rows.items() if r["handling"] == "send_both"}
        self.assertEqual(left[("send_both", "teodor")], 240)
        self.assertEqual(left[("send_both", "harrowmere_rerun")], 180)
        alone, canon = self.rows[("take_apart", "teodor")], self.rows[("take_apart", "gleaner_then_teodor")]
        self.assertEqual(alone["reached_at"], canon["reached_at"])
        self.assertEqual(alone["people"]["teodor"] - canon["people"]["teodor"], 120)
        self.assertEqual(ch10.FIRST_REVIEW * 4 + 36, 120)                       # expected cost to Teodor
        self.assertEqual(canon["people"]["teodor"] - ch10.REASONS_MINUTES - 4 * ch10.FIRST_REVIEW, 36)
        hana = self.rows[("take_apart", "hana")]
        self.assertEqual((hana["people"]["hana"], hana["hana_w35"]), (300, 753))
        self.assertEqual(math.ceil(300 / (480 - 471)), 34)
        self.assertEqual(self.rows[("take_apart", "harrowmere_rerun")]["reached_at"], "Week 36, Monday 17:00")
        self.assertEqual(self.rows[("pass_agent", "gleaner_then_teodor")]["reached_at"], "Week 35, Wednesday 16:15")
        self.printed("at a quarter past four", "an estimated 240 minutes of their time at Teodor's pace",
                     "an estimated 385 minutes of agent work a week against a plan of 255",
                     "nine minutes a week left within her plan", "cost him 120 more minutes",
                     "about 120 minutes of Teodor's time, four requests to Gleaner and none of Harrowmere's",
                     "at 21 minutes each, and then spent 36 minutes", "put her Week 35 at 753 of 480",
                     "34 weeks")

    def test_capacity_table(self):
        c = self.o["capacity"]
        r = c["rows"]
        self.assertEqual((r["hana"]["estimated35"], r["teodor"]["estimated35"], c["estimated35_team"]), (471, 385, 856))
        self.assertEqual((r["hana"]["measured"][35], r["teodor"]["measured"][35], c["team"][35]["measured"]),
                         (453, 535, 988))
        self.assertEqual((r["teodor"]["disagreement"][35], c["team"][35]["disagreement"]), (150, 150))
        self.assertEqual((r["hana"]["measured"][36], r["teodor"]["measured"][36], c["team"][36]["measured"]),
                         (471, 385, 856))
        self.assertEqual((r["frances"]["measured"], r["frances"]["planned"]), ({35: 90, 36: 0}, None))
        e = c["estimate37"]
        self.assertEqual((e["people"], e["total"]), ({"hana": 471, "teodor": 340}, 811))
        self.printed("| Hana | 480 | 471 | 453 (0) | 471 | 471 |", "| Teodor | 255 | 385 | 535 (150) | 385 | 340 |",
                     "| Hana and Teodor together | 735 | 856 | 988 (150) | 856 | 811 |",
                     "| Frances | No plan line | None | 90 (90) | 0 | None |",
                     "856 minutes for the two of them against 735", "Week 35 was higher, 988",
                     "came to 453 rather than 471")

    def test_week37_decisions(self):
        c = self.o["capacity"]
        e = c["estimate37"]
        self.assertEqual((e["team_over"], e["over"]), (76, {"teodor": 85}))
        self.assertEqual(ch10.FLAGGED_PER_WEEK, 0)
        self.assertEqual((c["flagged"], ch10.MINUTES_PER_FLAGGED), ({0: 811, 1: 826, 2: 841, 3: 856}, 15))
        self.assertEqual(ch10.ANALYST_REQUEST, ("analysts", 105, 39))
        self.assertEqual(c["available39"], {"planned": 735, "approved_extra": 0, "available": 735})
        self.assertEqual([(i, owner, due) for i, _, _, (owner, due) in self.o["week37"]],
                         [("D063", "teodor", 37), ("D064", "maud", 38), ("D065", "edmund", 38)])
        self.assertEqual(len(self.o["open_at_end"]), 7)      # v1.0.1 (B2): six in v1.0
        self.assertIn(("D035-F", "capacity follow-up", "frances", 39), self.o["open_at_end"])
        self.printed("estimate of 811 minutes for the two of them, still 76 over their plan, with Teodor alone 85 over",
                     "105 minutes a week", "remained the plan's 735 minutes", "She deferred it to Week 39",
                     "385 of 255", "was 340", "seven items stayed open", "and the two mandate reviews and Gleaner's objectives review due in Week 39",
                     "one a week would make it 826, two 841 and three 856")
        self.assertEqual(CHAPTER.count("826"), 1)                      # the sensitivity, stated once

    def test_laboratory_tables(self):
        want = {"pass_agent": (96, "Week 35, Wednesday 16:15", "Wednesday 16:15", "No"),
                "back_person": (162, "Week 35, Thursday 16:30", "Thursday 16:30", "Yes"),
                "send_both": (101, "Week 35, Wednesday 16:20", "Wednesday 16:20", "No"),
                "take_apart": (240, "Week 35, Thursday 17:00", "Thursday 17:00", "Yes")}
        for h, (mins, when, short, checked) in want.items():
            r = self.rows[(h, "gleaner_then_teodor")]
            self.assertEqual((r["kellbrook_minutes"], r["reached_at"]), (mins, when), h)
            self.assertEqual(r["reached"]["fact"].startswith("checked"), checked == "Yes", h)
            self.assertIn(f"| {mins} | {short} | {checked} |", CHAPTER, h)
        self.assertTrue(self.rows[("pass_agent", "gleaner_then_teodor")]["reached"]["fact"].startswith("$1,668,000")
                        or "1,668,000" in self.rows[("pass_agent", "gleaner_then_teodor")]["reached"]["fact"])
        analysis = {"teodor": "| Teodor alone | 360 (Frances 90, Teodor 270) | 0 | 0 | Week 35, Thursday 17:00 |",
                    "gleaner_then_teodor": "| Gleaner, then Teodor | 240 (Frances 90, Teodor 150) | 4 | 0 | Week 35, Thursday 17:00 |",
                    "harrowmere_rerun": "| Harrowmere reruns | 210 (Frances 90, Teodor 120) | 0 | 180 | Week 36, Monday 17:00 |",
                    "hana": "| Hana | 420 (Frances 90, Hana 300, Teodor 30) | 0 | 0 | Week 35, Friday 17:00 |"}
        for a, line in analysis.items():
            r = self.rows[("take_apart", a)]
            people = ", ".join(f"{p.capitalize()} {m}" for p, m in sorted(r["people"].items()))
            self.assertIn(f"| {r['kellbrook_minutes']} ({people}) | {r['gleaner_requests']} | "
                          f"{r['client_minutes']} | {r['reached_at']} |", line, a)
            self.printed(line)
        self.assertEqual(self.rerun["capacity"]["team"][36]["measured"], 946)
        late = minutes(self.rows[("take_apart", "harrowmere_rerun")]["reached_at"]) - minutes(
            self.rows[("pass_agent", "harrowmere_rerun")]["reached_at"])
        self.assertEqual(late, 72 * 60 + 45)
        self.assertEqual({r["analysis"]: r["hana_w35"] for r in self.rows.values()
                          if r["handling"] != "take_apart" and r["analysis"] != "hana"},
                         {"teodor": 453, "gleaner_then_teodor": 453, "harrowmere_rerun": 453})
        self.assertEqual(ch10.ADVICE_MINUTES, {"pass_agent": 15, "back_person": 30, "send_both": 20, "take_apart": 60})
        self.printed("by 24 hours and 45 minutes with Gleaner, or 72 hours and 45 minutes with a rerun",
                     "making it 946", "(note, 15 min)", "(note, 30 min)", "(note, 20 min)", "(note, 60 min)")

    def test_wording_rulings(self):
        self.assertTrue(CHAPTER.startswith("# Chapter 10\n\n## When Humans and Agents Disagree\n"))
        self.assertEqual(CHAPTER.count(CENTRAL), 1)
        self.assertNotIn("proven", CHAPTER.lower())
        self.assertIsNone(re.search(r"\bprov(e|es|ed|en|ing)\b", CHAPTER, re.I))
        self.assertIsNone(re.search(r"\bcorrect\b", CHAPTER, re.I))
        self.assertNotIn("the agent was right", CHAPTER.lower())
        self.assertNotIn("No choice is free", CHAPTER)
        self.assertNotIn("First-Reading", CHAPTER)
        self.assertNotIn("\u2014", CHAPTER)
        self.assertNotIn("\u2013", CHAPTER)
        self.assertIn("The exercise does not mark any option as the one to choose.", CHAPTER)
        self.printed("when a person and an agent disagree, how does the manager decide which recommendation to act on?",
                     "Teodor was right about the rates and probably wrong about the volume",
                     "He had not caught the machine out, and he had not slowed the work down.",   # v1.0.1 (S7)
                     "it was not infallible, and it was not incompetent", "Neither study concerns modern autonomous agents")

    def test_v02_corrections_in_prose(self):
        """C10-06 to C10-08: approver authority, the count's limits and conclusive checks."""
        self.printed("The check was conclusive, and the fact went with Teodor",
                     "but the reason was not the count: recent shipments and contracted volumes sit "
                     "closer to the coming year than a three-year trend",
                     "Counting items is a simplification: one highly reliable observation can outweigh "
                     "several weak ones, and a manager weighs reliability, not the tally",
                     "each source and each kind of data once", "The count is a simplification",
                     "or the change approved by whoever could vary them",
                     "by the person its record names, citing the recorded renegotiation of that contract",
                     "The decision owner cannot supply it, and for Depot 7 the record names no one",
                     "Settled only by a recorded check with a conclusive result",
                     "weigh how reliable it is, not how many items there are",
                     "name who may approve each risk, or say that no one is named",
                     "The record names neither, so neither is approved")
        items = self.o["assess"]["P4"]["items"]
        self.assertEqual((items["R2"]["authorized"], items["R3"]["authorized"]), ("", ""))
        self.assertEqual(self.o["assess"]["P1"]["outcome"], "confirmed")
        self.assertEqual(self.o["assess"]["P2"]["repeats"], [])
        self.assertIn("Kellbrook's record names neither person, so neither risk can yet be approved",
                      self.o["advice"]["choice"])
        self.assertNotIn("majority of", CHAPTER)

    def test_structure(self):
        heads = re.findall(r"^## (.+)$", CHAPTER, re.M)
        self.assertEqual(heads, ["When Humans and Agents Disagree", "Key Takeaways", "The Leadership Decision",
                                 "Discussion Questions", "Leadership Tools", "Notes", "References"])
        section = lambda h: CHAPTER.split(f"## {h}\n")[1].split("\n## ")[0]
        self.assertTrue(3 <= section("Key Takeaways").count("\n- ") <= 5)
        self.assertTrue(4 <= len(re.findall(r"^\d\. ", section("Discussion Questions"), re.M)) <= 5)
        self.assertEqual(re.findall(r"^### Tool: (.+)$", CHAPTER, re.M), ["The Disagreement Record"])
        self.assertTrue(section("The Leadership Decision").startswith("\n*Consider an alternative scenario.*"))
        self.assertIn("### In the practice laboratory", CHAPTER)
        self.assertTrue(4200 <= prose_words(CHAPTER) <= 4500, prose_words(CHAPTER))
        for month in ("September", "October"):
            self.assertNotIn(month, CHAPTER)


if __name__ == "__main__":
    unittest.main()
