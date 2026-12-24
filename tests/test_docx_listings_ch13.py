"""The Word edition of Chapter 13 must print the same code as the repository."""
import re
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
LISTINGS = {"13.1": "maw/modules/economics.py", "13.2": "maw/modules/economics.py"}


def docx_paragraphs(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    return ["".join(t.text or "" for t in p.iter(W + "t")) for p in root.iter(W + "p")]


def source_listing(number, path):
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(rf"# LISTING {re.escape(number)} START\n(.*?)# LISTING {re.escape(number)} END", text, re.S)
    return [line if line else " " for line in match.group(1).rstrip().strip("\n").split("\n")]


class WordListingsCh13(unittest.TestCase):
    def test_word_listings_match_source(self):
        docx = ROOT / "manuscript" / "ch13.docx"
        if not docx.exists():
            self.skipTest("ch13.docx not present")
        paragraphs = docx_paragraphs(docx)
        for number, path in LISTINGS.items():
            lines = source_listing(number, path)
            found = any(paragraphs[i:i + len(lines)] == lines for i in range(len(paragraphs) - len(lines) + 1))
            self.assertTrue(found, f"Listing {number} in the Word edition does not match {path}")


if __name__ == "__main__":
    unittest.main()
