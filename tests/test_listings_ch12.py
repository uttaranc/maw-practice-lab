"""Code printed in Chapter 12 must match the repository exactly (Markdown edition)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LISTINGS = {"12.1": "maw/modules/authority.py", "12.2": "maw/modules/authority.py"}


def from_source(number, path):
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(rf"# LISTING {re.escape(number)} START\n(.*?)# LISTING {re.escape(number)} END", text, re.S)
    return match.group(1).strip("\n")


def from_chapter(number):
    text = (ROOT / "manuscript" / "ch12.md").read_text(encoding="utf-8")
    match = re.search(rf"\*\*Implementation {re.escape(number)}:[^\n]*\*\*\s*\n+```\n(.*?)```", text, re.S)
    return match.group(1).strip("\n")


class PrintedListingsCh12(unittest.TestCase):
    def test_listings_match(self):
        for number, path in LISTINGS.items():
            self.assertEqual(from_chapter(number), from_source(number, path), f"Listing {number}")

    def test_listings_are_short(self):
        for number, path in LISTINGS.items():
            self.assertLessEqual(len(from_source(number, path).split("\n")), 26, f"Listing {number}")   # 12.2 is 26 lines

    def test_listings_are_narrow(self):
        for number, path in LISTINGS.items():
            self.assertLessEqual(max(len(x) for x in from_source(number, path).split("\n")), 90, f"Listing {number}")

    def test_listing_comments_have_no_codes(self):
        for number, path in LISTINGS.items():
            text = from_source(number, path)
            self.assertNotIn("proven", text.lower(), f"Listing {number}")
            self.assertIsNone(re.search(r"\b(MAW-D\d+|C12-\d+|D\d{3}|AR\d{3}|INC\d{3})\b", text),
                              f"Listing {number}")

    def test_no_dashes_in_chapter(self):
        text = (ROOT / "manuscript" / "ch12.md").read_text(encoding="utf-8")
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)


if __name__ == "__main__":
    unittest.main()
