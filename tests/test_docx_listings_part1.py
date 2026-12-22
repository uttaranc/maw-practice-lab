"""The Word editions of Chapters 1 to 3 must print the same code as the repository."""
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
LISTINGS = {
    "1.1": "maw/modules/registry.py", "1.2": "maw/modules/registry.py",
    "2.1": "maw/modules/delegation.py", "2.2": "maw/core/model.py",
    "3.1": "maw/modules/workmap.py", "3.2": "maw/modules/workmap.py",
}


def docx_paragraphs(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    return ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]


def source_listing(number, path):
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(rf"# LISTING {re.escape(number)} START\n(.*?)# LISTING {re.escape(number)} END", text, re.S)
    return [line if line else " " for line in match.group(1).strip("\n").split("\n")]


class WordListingsPart1(unittest.TestCase):
    def test_word_listings_match_source(self):
        for number, path in LISTINGS.items():
            docx = ROOT / "manuscript" / f"ch{int(number.split('.')[0]):02d}.docx"
            if not docx.exists():
                self.skipTest(f"{docx.name} not present")
            paragraphs = docx_paragraphs(docx)
            lines = source_listing(number, path)
            found = any(paragraphs[i:i + len(lines)] == lines for i in range(len(paragraphs) - len(lines) + 1))
            self.assertTrue(found, f"Listing {number} in the Word edition does not match {path}")


if __name__ == "__main__":
    unittest.main()
