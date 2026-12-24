"""The Word edition of Chapter 14 must print the same code as the repository."""
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
LISTINGS = {
    "14.1": ("maw/core/safeguard.py", "retirement_holds", "    listed = duties(wf, rid)",
             "              if p not in told]"),
    "14.2": ("maw/modules/portfolio.py", "reviewer_load", "    combined, flags = {}, []",
             "                            f\"({', '.join(alone)} alone exceeds it)\"))"),
}


def docx_paragraphs(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    return ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]


def source_listing(number):
    path, name, first, last = LISTINGS[number]
    lines = (ROOT / path).read_text(encoding="utf-8").split("\n")
    start = [i for i, x in enumerate(lines) if x.startswith(f"def {name}(")][0]
    a = lines.index(first, start)
    b = lines.index(last, a)
    return [line if line else " " for line in lines[a:b + 1]]


class WordListingsCh14(unittest.TestCase):
    def test_word_listings_match_source(self):
        docx = ROOT / "manuscript" / "ch14.docx"
        if not docx.exists():
            self.skipTest("ch14.docx not present")
        paragraphs = docx_paragraphs(docx)
        for number, (path, _, _, _) in LISTINGS.items():
            lines = source_listing(number)
            found = any(paragraphs[i:i + len(lines)] == lines for i in range(len(paragraphs) - len(lines) + 1))
            self.assertTrue(found, f"Listing {number} in the Word edition does not match {path}")

    def test_word_edition_has_the_chapter_text(self):
        docx = ROOT / "manuscript" / "ch14.docx"
        if not docx.exists():
            self.skipTest("ch14.docx not present")
        text = "\n".join(docx_paragraphs(docx))
        for x in ("Scaling Without Losing Control",
                  "Switching an agent off is not retirement. Retirement is complete when its work is "
                  "accounted for and its access is removed.",
                  "A firm-wide view shows what the agents share. It does not take responsibility for what "
                  "any one of them does away from the team that uses it.",
                  "Why had it never had a mandate?",
                  # v0.2 (MAW-D112): C14-11, C14-12, C14-13 and C14-14 in the Word edition too.
                  "without being able to establish whether it had permission to do so.",
                  "Nobody had intended to leave the work unaccounted for.",
                  "Shared dependencies can expose several teams to the same failure.",
                  "Still running; noncompliant: running without a mandate",
                  "You can decline the extension and complete the retirement.",
                  # v1.0 (MAW-D115): C14-15, Frances's minutes a stated assumption.
                  "Before approving, he had confirmed with Frances that her week had room for the 40 minutes",
                  "Her capacity for this work is a stated fictional assumption.",
                  "\"If one had been wrong,\" he said slowly, \"I would have asked Hana. And she would not have "
                  "known what I was talking about.\""):
            self.assertEqual(text.count(x), 1, x)
        for x in ("careless", "fail together", "without ever deciding", "grant the extension",
                  "came out of her own week", "2,220"):
            self.assertNotIn(x, text, x)
        self.assertIsNone(re.search("[\u2013\u2014]", text))


if __name__ == "__main__":
    unittest.main()
