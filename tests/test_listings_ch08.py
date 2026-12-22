"""Code printed in Chapter 8 must match the repository exactly (Markdown edition)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LISTINGS = {"8.1": "maw/modules/incidents.py", "8.2": "maw/modules/incidents.py",
            "8.3": "maw/modules/incidents.py"}


def from_source(number, path):
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(rf"# LISTING {re.escape(number)} START\n(.*?)# LISTING {re.escape(number)} END", text, re.S)
    return match.group(1).strip("\n")


def from_chapter(number):
    text = (ROOT / "manuscript" / "ch08.md").read_text(encoding="utf-8")
    match = re.search(rf"\*\*Implementation {re.escape(number)}:[^\n]*\*\*\s*\n+```\n(.*?)```", text, re.S)
    return match.group(1).strip("\n")


class PrintedListingsCh08(unittest.TestCase):
    def test_listings_match(self):
        for number, path in LISTINGS.items():
            self.assertEqual(from_chapter(number), from_source(number, path), f"Listing {number}")

    def test_listings_are_short(self):
        for number, path in LISTINGS.items():
            self.assertLessEqual(len(from_source(number, path).split("\n")), 25, f"Listing {number}")

    def test_listings_are_narrow(self):
        for number, path in LISTINGS.items():
            self.assertLessEqual(max(len(x) for x in from_source(number, path).split("\n")), 90, f"Listing {number}")

    def test_no_dashes_in_chapter(self):
        text = (ROOT / "manuscript" / "ch08.md").read_text(encoding="utf-8")
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)


if __name__ == "__main__":
    unittest.main()
