"""The Word edition of Chapter 15 must print the same code and text as the repository."""
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
LISTINGS = {
    "15.1": ("maw/modules/simulation.py", "onboard", "    _requires(wf, agent_id, ONBOARDING)",
             "            gaps.append(f\"no named {label} (a group is not a named person)\")"),
    "15.2": ("maw/modules/simulation.py", "decide_from", "    if values[\"net_share\"] is None:",
             "    return {\"adjust\"}, [], DAY90_NOTES[\"undone\"] if held[\"stop\"] else \"\""),
}
MESSAGE = ("A pilot succeeds when it ends in a decision the evidence supports. Scaling, adjusting and "
           "stopping can each be that decision.")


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


def markdown_paragraphs():
    """Every Markdown paragraph outside tables and code, as the Word edition prints it."""
    text = (ROOT / "manuscript" / "ch15.md").read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    out = []
    for line in text.split("\n"):
        s = line.strip()
        if not s or s.startswith("|"):
            continue
        if s.startswith("#"):
            s = s.lstrip("#").strip()
        elif s.startswith("- "):
            s = s[2:]
        elif re.match(r"^\d+\. ", s):
            s = re.sub(r"^\d+\. ", "", s)
        if s.startswith("*") and s.endswith("*") and not s.startswith("**"):
            out.append(s[1:-1])
            continue
        out.append(re.sub(r"\*\*([^*]+)\*\*|\*([^*]+)\*", lambda m: m.group(1) or m.group(2), s))
    return out


class WordListingsCh15(unittest.TestCase):
    def test_word_listings_match_source(self):
        docx = ROOT / "manuscript" / "ch15.docx"
        if not docx.exists():
            self.skipTest("ch15.docx not present")
        paragraphs = docx_paragraphs(docx)
        for number, (path, _, _, _) in LISTINGS.items():
            lines = source_listing(number)
            found = any(paragraphs[i:i + len(lines)] == lines for i in range(len(paragraphs) - len(lines) + 1))
            self.assertTrue(found, f"Listing {number} in the Word edition does not match {path}")

    def test_word_edition_has_every_markdown_paragraph(self):
        docx = ROOT / "manuscript" / "ch15.docx"
        if not docx.exists():
            self.skipTest("ch15.docx not present")
        paragraphs = docx_paragraphs(docx)
        missing = [p[:60] for p in markdown_paragraphs() if p not in paragraphs]
        self.assertEqual(missing, [])

    def test_word_edition_has_the_chapter_text(self):
        docx = ROOT / "manuscript" / "ch15.docx"
        if not docx.exists():
            self.skipTest("ch15.docx not present")
        text = "\n".join(docx_paragraphs(docx))
        for x in ("Your First 90 Days as an Agentic Manager", MESSAGE,
                  "Nothing on the capacity line was wrong. What was wrong was the hour.",
                  "She decided to keep all three agents as they were",
                  "Nothing was planned after six.", "Consider an alternative scenario.",
                  "Tool: The 90-Day Plan",
                  "An operational improvement may justify considering a controlled expansion. It does not, by "
                  "itself, establish business value."):
            self.assertEqual(text.count(x), 1, x)
        for x in ("No choice is free", "PROVISIONAL", "canonical"):
            self.assertNotIn(x, text, x)
        self.assertIsNone(re.search("[\u2013\u2014]", text))


if __name__ == "__main__":
    unittest.main()
