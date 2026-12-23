"""Part III v1.0.1 (MAW-D98): the approved corrections are in the chapters, in the approved
words, and the figures they print are the laboratory's.

B1 and B2/S8 in Chapter 12; S1, S2 and m10 in Chapter 12; S3 and S7 in Chapter 10, and the
consequence of B2 for the items open at the end of Chapter 10; S4, S5 and m1 in Chapter 9;
S6 in Chapter 11, with Hana's shares verified against the laboratory. The Word editions
carry the same text and the v1.0.1 header.
"""
import re
import unittest
import zipfile
from pathlib import Path

from maw.modules import review
from maw.sim import kellbrook_ch10 as ch10
from maw.sim import kellbrook_ch12 as ch12
from maw.core.clock import at

ROOT = Path(__file__).resolve().parents[1]
CH = {n: (ROOT / "manuscript" / f"ch{n:02d}.md").read_text(encoding="utf-8") for n in (9, 10, 11, 12)}


def body(n):
    return CH[n].split("\n## Notes")[0]


class Chapter12(unittest.TestCase):
    def test_b1_one_paragraph_states_the_open_request(self):
        para = [p for p in body(12).split("\n\n") if p.startswith("One older item stayed open.")]
        self.assertEqual(len(para), 1)
        p = para[0]
        for s in ("Maud had not answered Frances's Week 37 request that Harrowmere flag its "
                  "planning agent's recommendations that needed Kellbrook's view",
                  "Harrowmere had flagged none", "That did not mean none had needed it.",
                  "Overdue since Week 38 and escalated since Week 41",
                  "it went to Edmund, who would raise it directly with Maud at the Week 46 review"):
            self.assertIn(s, p)
        self.assertNotIn("answered", p.replace("had not answered", ""))   # nothing resolved

    def test_b1_no_sentence_infers_nothing_needed_attention(self):
        for n in (9, 10, 11, 12):
            for m in review._ABSENCE.finditer(body(n)):
                start = body(n).rfind(".", 0, m.start()) + 1
                sentence = body(n)[start:m.end() + 40]
                self.assertRegex(sentence, r"(not mean|not establish|does not show)", sentence)

    def test_b2_s8_reviews_at_their_dates_with_qualifications(self):
        b = body(12)
        self.assertIn("That week she had also confirmed both mandates and kept both objectives "
                      "sheets, all due again in Week 52; Gleaner's sheet kept its target of 95 "
                      "percent of briefs accepted on first review, which no measured period had "
                      "yet tested.", b)
        self.assertIn("At the Week 44 review she also kept Teodor's development plan unchanged, "
                      "due again in Week 50; his reports so far were early evidence, not mastery.", b)
        wf = ch12.run_chapter12()
        self.assertEqual(ch12.NEXT_MANDATE_REVIEW, 52)
        self.assertEqual((ch12.NEXT_OBJECTIVES_REVIEW, ch12.PLAN_NEXT_REVIEW), (52, 50))
        self.assertEqual(wf.objectives_sheet("gleaner").measures[0].threshold, 95)

    def test_s1_s2_and_m10(self):
        b = body(12)
        self.assertIn("She set the decision for Tuesday of Week 44, the week before the steering "
                      "group,", b)
        self.assertNotIn("two days before the steering group", b)
        self.assertIn("Frances wrote two things into the capacity decision.", b)
        self.assertNotIn("Hana's weeks were 486, 476 and 479", b)
        self.assertEqual(ch12.trial_minutes_against_keep(), {43: 15, 44: 0, 45: 3})
        self.assertEqual(ch12.STEERING_AT, at(45, 4, 10, 0))


class Chapter10(unittest.TestCase):
    def test_s3_inputs_in_prose_and_arithmetic_in_notes(self):
        b, notes = body(10), CH[10].split("\n## Notes")[1]
        self.assertIn("$2,350,000 a year, less $15.50 for each pallet moved to Depot 4", b)
        self.assertIn("beyond Depot 4's spare capacity of 70,000, overflowing at $35 each", b)
        for s in ("2,350,000 - 15.50 x 62,000 = 2,350,000 - 961,000 = $1,389,000",
                  "2,350,000 - 15.50 x 84,000 - 35 x (84,000 - 70,000) = 2,350,000 - 1,302,000 "
                  "- 490,000 = $558,000",
                  "2,350,000 - 11.00 x 62,000 = 2,350,000 - 682,000 = $1,668,000"):
            self.assertIn(s, notes)
        self.assertEqual(round(15.50 * 62_000), 961_000)
        self.assertEqual((round(15.50 * 84_000), 35 * (84_000 - ch10.DEPOT4_SPARE)), (1_302_000, 490_000))
        self.assertEqual(84_000 - 62_000, 22_000)

    def test_s7_fewer_neither_nor_pairs(self):
        self.assertNotIn("neither a hero", body(10))
        self.assertNotIn("neither infallible nor incompetent", body(10))
        self.assertLessEqual(len(re.findall(r"\bneither\b", body(10), re.I)), 12)

    def test_b2_consequence_seven_items_open(self):
        o = ch10.outcome()
        self.assertEqual(len(o["open_at_end"]), 7)
        self.assertIn("seven items stayed open", body(10))


class Chapters9and11(unittest.TestCase):
    def test_s4_s5_m1(self):
        b = body(9)
        self.assertIn("His plan for March allowed him", b)
        self.assertIn("That is the measured figure, and it exists only once a week is over, so "
                      "Frances would not have one under the new split for two weeks.", b)
        self.assertNotIn("Frances would have it in two weeks", b)
        self.assertIn("For Week 35 she had an estimate, a projection built this time from "
                      "measured weeks, and still not a measurement.", b)

    def test_s6_verified_against_the_laboratory(self):
        wf = ch12.run_chapter12()
        def share(lo, hi):
            out = {}
            for e in wf.efforts:
                if e.agent_id == "gleaner" and e.category == "verification" and lo <= e.at < hi:
                    m, n = out.get(e.person_id, (0, 0))
                    out[e.person_id] = (m + e.minutes, n + 1)
            return out
        before = share(0, at(26, 1))
        minutes = sum(m for m, _ in before.values())
        self.assertEqual((before["hana"][0], minutes), (3680, 4394))      # 84 percent
        self.assertTrue(0.75 <= before["hana"][0] / minutes < 0.85)       # four fifths
        since = share(at(26, 1), at(38, 1))
        reviews = sum(n for _, n in since.values())
        self.assertEqual((since["hana"][1], reviews), (160, 313))         # 51 percent
        self.assertTrue(0.45 <= since["hana"][1] / reviews <= 0.55)       # about half
        self.assertIn("four fifths of it until Week 26, and about half of the briefs' first "
                      "reviews since", body(11))


class WordEditions(unittest.TestCase):
    def test_docx_header_and_text(self):
        for n in (9, 10, 11, 12):
            path = ROOT / "manuscript" / f"ch{n:02d}.docx"
            with zipfile.ZipFile(path) as z:
                headers = "".join(z.read(x).decode("utf-8") for x in z.namelist()
                                  if x.startswith("word/header"))
                doc = z.read("word/document.xml").decode("utf-8")
            self.assertIn(f"Chapter {n} v1.0.1, locked, not for circulation", headers)
            self.assertNotIn(f"Chapter {n} v1.0,", headers)
        with zipfile.ZipFile(ROOT / "manuscript" / "ch12.docx") as z:
            doc = z.read("word/document.xml").decode("utf-8")
        self.assertIn("One older item stayed open.", doc)
        self.assertIn("the week before the steering group", doc)


if __name__ == "__main__":
    unittest.main()
