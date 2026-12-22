"""Release v1.0.2 (N-1 ruling): the capacity position Chapter 6 now states, read from the laboratory.

The author ruled Option A for N-1. Frances's evidence for adjusting Gleaner now says that sharing the
checking brings it within Hana's and Teodor's combined planned capacity while Teodor stays seventy minutes
a week over his own. The first test computes that position from the lab's adjust projection for Week 26
(Gleaner checking plus Plumbline summary effort, per person), exactly as the v1.0.1 change register did,
and compares it with the Chapter 3 baseline in AGENT_MINUTES_A_WEEK. The second checks that the approved
sentence is printed in both the Markdown and the Word edition, and the superseded wording in neither.
"""
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from maw.sim import kellbrook_ch6 as ch6

ROOT = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
N1_SENTENCE = ("The capacity line was her evidence: the checking did not fit Hana's plan. Redistributing it "
               "between Hana and Teodor would bring the work within their combined planned capacity, but "
               "Teodor would still be seventy minutes over his own weekly allowance. The adjustment reduced "
               "the imbalance without resolving it.")
N1_OLD = "the checking did not fit Hana's plan, and it would fit Teodor's"
PEOPLE = ("hana", "teodor")


def docx_paragraphs(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    return ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]


class N1Release(unittest.TestCase):
    def test_n1_capacity_position_from_the_adjust_projection(self):
        self.assertEqual(ch6.CANONICAL_CHOICES["gleaner"], "adjust")
        o = ch6.outcome({"gleaner": "adjust"})
        c = o["checking_by_person"]
        # Three briefs each, five weekdays, at each reviewer's minutes per first review.
        self.assertEqual((c["hana"], c["teodor"]), (3 * 5 * ch6.HANA_MINUTES, 3 * 5 * ch6.TEODOR_MINUTES))
        used = {p: c.get(p, 0) + o["summary_effort"].get(p, 0) for p in PEOPLE}
        planned = {p: ch6.AGENT_MINUTES_A_WEEK[p] for p in PEOPLE}
        for p in PEOPLE:   # the Chapter 3 baseline: available less carried
            self.assertEqual(planned[p], ch6.CHAPTER3_AVAILABLE[p] - ch6.CHAPTER3_CARRIED[p], p)
        self.assertEqual((used["hana"], planned["hana"], planned["hana"] - used["hana"]), (361, 480, 119))
        self.assertEqual((used["teodor"], planned["teodor"], used["teodor"] - planned["teodor"]), (325, 255, 70))
        self.assertEqual(round(100 * used["hana"] / planned["hana"], 1), 75.2)
        self.assertEqual(round(100 * used["teodor"] / planned["teodor"], 1), 127.5)
        total_used, total_planned = sum(used.values()), sum(planned.values())
        self.assertEqual((total_used, total_planned, total_planned - total_used), (686, 735, 49))
        self.assertEqual(round(100 * total_used / total_planned, 1), 93.3)
        # The ruled insight: sufficient aggregate capacity coexists with an overloaded individual.
        self.assertEqual([p for p in PEOPLE if used[p] > planned[p]], ["teodor"])
        self.assertEqual({70: "seventy"}[used["teodor"] - planned["teodor"]], "seventy")

    def test_n1_sentence_in_markdown_and_word(self):
        md = (ROOT / "manuscript" / "ch06.md").read_text(encoding="utf-8")
        self.assertEqual(md.count(N1_SENTENCE), 1)
        self.assertNotIn(N1_OLD, md)
        paragraphs = docx_paragraphs(ROOT / "manuscript" / "ch06.docx")
        self.assertEqual(sum(1 for p in paragraphs if N1_SENTENCE in p), 1)
        self.assertFalse(any(N1_OLD in p for p in paragraphs))


if __name__ == "__main__":
    unittest.main()
