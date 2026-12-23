"""Chapter 11: every laboratory figure the chapter prints comes from an earlier exercise.

Chapter 11 is code-free by design (Architecture v0.2). It prints only figures that the
Chapter 4, 9 and 10 exercises already produce; each is read from the laboratory here and
checked against the text. The Week 39 arithmetic (840, 29, 235, 280, 25 and 16) is checked
as arithmetic from those pinned values under the assumptions the chapter states. The file
also pins the author's rulings (MAW-D87): the central message appears once, the chapter has
no listings or code, no dashes, the chapter-end order of Chapters 9 and 10, one tool, the
prose word range, and no "mentor" or "employee" applied to agents. Figures from the cited
studies (Notes) are not laboratory figures and are not tested here.
"""
import re
import unittest
import zipfile
from pathlib import Path

from maw.modules import review
from maw.sim import kellbrook
from maw.sim import kellbrook_ch7 as ch7
from maw.sim import kellbrook_ch10 as ch10

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch11.md").read_text(encoding="utf-8")
CENTRAL = ("When agents take over the work through which people once developed judgment, managers "
           "must deliberately create new opportunities to develop that judgment. Development is no "
           "longer something they can assume will happen alongside the work.")


def prose_words(text):
    """Counted as for Chapters 9 and 10: excluding headings, tables, code, captions,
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


def section(heading):
    return CHAPTER.split(f"## {heading}\n")[1].split("\n## ")[0]


class LaboratoryFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = ch10.outcome()
        cls.e = cls.o["capacity"]["estimate37"]

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_plans_and_week37_estimate(self):
        self.assertEqual((review.PLANNED["hana"], review.PLANNED["teodor"]), (480, 255))
        self.assertEqual(self.e["team_planned"], 735)
        self.assertEqual((self.e["people"], self.e["total"]), ({"hana": 471, "teodor": 340}, 811))
        self.assertEqual(self.e["over"], {"teodor": 85})
        self.assertEqual(480 - 471, 9)
        self.printed("| Plan, Hana and Teodor together | 735 |", "| Estimated recurring work, from Week 37 | 811 |",
                     "Hana's estimate was 471 of 480, with nine minutes left",
                     "Teodor's was 340 of 255, 85 over")

    def test_analyst_minutes(self):
        self.assertEqual(ch10.ANALYST_REQUEST, ("analysts", 105, 39))
        self.assertEqual(self.o["capacity"]["available39"]["available"], 735)   # nothing counted before approval
        self.assertIn(("D035-F", "capacity follow-up", "frances", 39), self.o["open_at_end"])
        self.printed("| Analyst time approved by Edmund | 105 |", "105 minutes a week of analyst time from Week 39",
                     "the request Frances had made in Week 37", "which she had deferred to Week 39")

    def test_week39_arithmetic_on_paper(self):
        available = self.e["team_planned"] + ch10.ANALYST_REQUEST[1]
        spare = available - self.e["total"]
        self.assertEqual((available, spare), (840, 29))
        hana_left = review.PLANNED["hana"] - self.e["people"]["hana"]
        self.assertEqual(hana_left + ch10.ANALYST_REQUEST[1] - self.e["over"]["teodor"], spare)
        self.printed("| Available | 840 |", "| To spare | 29 |",
                     "The 29 minutes to spare were Hana's nine and the analyst's 105, less Teodor's 85",
                     "assumes that all 105 minutes can be used and that work can move into them")

    def test_what_moves(self):
        self.assertEqual(ch7.TEODOR_MINUTES, 21)
        move = review.MOVABLE["first_afternoon_check"]
        self.assertEqual(move["units"] * move["minutes"]["teodor"], 105)   # one afternoon check, five weekdays
        after = self.e["people"]["teodor"] - 5 * ch7.TEODOR_MINUTES
        self.assertEqual(after, 235)
        self.printed("at 21 minutes: 105 minutes a week at his pace", "fell from 340 to 235",
                     "the record called the figure an assumption")

    def test_what_the_watch_costs(self):
        self.assertEqual(ch10.SUMMARY_MINUTES, 45)
        teodor = self.e["people"]["teodor"] - 5 * ch7.TEODOR_MINUTES + ch10.SUMMARY_MINUTES
        self.assertEqual((teodor, teodor - review.PLANNED["teodor"]), (280, 25))
        team_over = self.e["total"] + ch10.SUMMARY_MINUTES - (self.e["team_planned"] + ch10.ANALYST_REQUEST[1])
        self.assertEqual(team_over, 16)
        self.printed("estimated it at 45 minutes a week", "Teodor's line at 280 against 255: 25 over his plan, down from 85",
                     "spent the team's 29 spare minutes and 16 more")

    def test_reopening_conditions(self):
        r = ch10.REOPEN_TAKE_APART
        self.assertEqual(len(r), 4)
        self.assertIn("above 73,000 pallets", r[0])
        self.assertIn("Carrier rates change again", r[1])
        self.assertIn("4 accounts with contracted next-day delivery declines to renegotiate", r[2])
        self.assertIn("below 62,000 pallets a year", r[3])
        self.printed("annual rate above 73,000 pallets", "falling below 62,000 pallets a year",
                     "any of the four accounts with contracted next-day delivery declining to renegotiate",
                     "above the 73,000 pallets in the first condition")

    def test_week35_figures(self):
        self.assertEqual(ch10.saving(62000, "pre") - ch10.saving(62000, "current"), 279000)
        self.assertEqual(ch10.EVIDENCE[0][2], 65000)
        self.assertEqual(self.o["assess"]["P2"]["supported"], "A")              # Teodor's volume view was weaker
        self.printed("overstated the saving by $279,000 a year", "the 65,000 a year the recent shipments had shown",
                     "he trusted the three-year history over the recent shipments")

    def test_hanas_share(self):
        r = kellbrook.first_month_review(kellbrook.run_chapter4())
        self.assertEqual((r["verification_by_person"]["hana"], r["verification_minutes"]), (29 * 60, 36 * 60))
        # v1.0.1 (S6): the share before Week 26 and since, verified in the laboratory
        self.printed("Since March she had done most of Gleaner's early checking: four fifths of it "
                     "until Week 26, and about half of the briefs' first reviews since.")
        self.assertNotIn("29 of its first 36 hours", CHAPTER)

    def test_no_other_numbers(self):
        """Every numeral in the prose is one of the pinned figures, a week, a chapter or a count."""
        body = CHAPTER.split("\n## Notes")[0]
        allowed = {"735", "480", "471", "255", "340", "811", "105", "840", "29", "85", "235", "280", "25", "16",
                   "45", "21", "73,000", "62,000", "65,000", "$279,000", "36", "13", "2019", "1991",
                   "26"}                                       # v1.0.1 (S6): Week 26
        weeks = {str(w) for w in range(32, 45)}
        chapters = {"1", "2", "3", "4", "5", "6", "7", "9", "10", "11", "15"}   # chapters, figure and tool part numbers
        found = set(re.findall(r"\$?\d[\d,]*\d|\$?\d", body))
        stray = found - allowed - weeks - chapters
        self.assertEqual(stray, set(), stray)


class Rulings(unittest.TestCase):
    def test_central_message_once(self):
        self.assertEqual(CHAPTER.count(CENTRAL), 1)
        self.assertEqual(CHAPTER.count("Development is no longer something"), 1)

    def test_no_listings_or_code(self):
        self.assertNotIn("```", CHAPTER)
        self.assertNotIn("Implementation 11", CHAPTER)
        self.assertNotIn("def ", CHAPTER)
        self.assertIsNone(re.search(r"^( {4}|\t)\S", CHAPTER, re.M))

    def test_no_dashes(self):
        self.assertNotIn("\u2014", CHAPTER)
        self.assertNotIn("\u2013", CHAPTER)
        self.assertNotIn(" -- ", CHAPTER)

    def test_wording(self):
        self.assertNotIn("No choice is free", CHAPTER)
        self.assertNotIn("mentor", CHAPTER.lower())          # agents are never mentored; nor is anyone here
        self.assertIsNone(re.search(r"\bemployees?\b", CHAPTER, re.I))
        self.assertNotIn("deliberate practice", CHAPTER.lower())
        self.assertIn("Released time does not become development time by itself.", CHAPTER)
        self.assertIn("Teodor recommends; Frances decides whether to reopen Kellbrook's advice; "
                      "Maud keeps the decision on the network", CHAPTER)
        self.assertIn("An accepted report is performance on one occasion.", CHAPTER)
        self.assertIn("is early evidence, not mastery", CHAPTER)
        self.assertIn("She gave none of them a score.", CHAPTER)
        for study in ("The study concerns surgical trainees and surgical robots, not AI agents",
                      "The book does not concern AI agents"):
            self.assertIn(study, CHAPTER)

    def test_structure(self):
        self.assertTrue(CHAPTER.startswith("# Chapter 11\n\n## Developing People in an Agentic Workforce\n"))
        heads = re.findall(r"^## (.+)$", CHAPTER, re.M)
        self.assertEqual(heads, ["Developing People in an Agentic Workforce", "Key Takeaways", "The Leadership Decision",
                                 "Discussion Questions", "Leadership Tools", "Notes", "References"])
        self.assertTrue(3 <= section("Key Takeaways").count("\n- ") <= 5)
        self.assertTrue(4 <= len(re.findall(r"^\d\. ", section("Discussion Questions"), re.M)) <= 5)
        self.assertEqual(re.findall(r"^### Tool: (.+)$", CHAPTER, re.M), ["The Development Protection Plan"])
        tool = section("Leadership Tools")
        parts = re.findall(r"^\| (\d)\. ", tool, re.M)
        self.assertEqual(parts, ["1", "2", "3", "4", "5", "6"])
        decision = section("The Leadership Decision")
        self.assertTrue(decision.startswith("\n*Consider an alternative scenario.*"))
        for month in ("September", "October"):
            self.assertNotIn(month, decision)
        self.assertIn("A first-year analyst joins the team next month", decision)
        lab = CHAPTER.split("### In the practice laboratory\n")[1].split("\n## ")[0].strip()
        self.assertEqual(len([p for p in lab.split("\n\n") if p.strip()]), 1)
        self.assertTrue(lab.startswith("This chapter has no exercise, by design."))

    def test_word_range(self):
        self.assertTrue(4200 <= prose_words(CHAPTER) <= 4500, prose_words(CHAPTER))

    def test_word_edition(self):
        docx = ROOT / "manuscript" / "ch11.docx"
        ch10docx = ROOT / "manuscript" / "ch10.docx"
        if not docx.exists():
            self.skipTest("ch11.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(ch10docx) as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
            doc = a.read("word/document.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Chapter 11 v1.0.1, locked, not for circulation", header)
        self.assertNotIn('w:val="CodeLine"', doc)


if __name__ == "__main__":
    unittest.main()
