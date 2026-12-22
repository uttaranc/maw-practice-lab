"""Code printed in the chapters must match the repository exactly."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LISTINGS = {
    "1.1": "maw/modules/registry.py", "1.2": "maw/modules/registry.py",
    "2.1": "maw/modules/delegation.py", "2.2": "maw/core/model.py",
    "3.1": "maw/modules/workmap.py", "3.2": "maw/modules/workmap.py",
    "4.1": "maw/modules/policy.py", "4.2": "maw/core/model.py",
}


def from_source(number, path):
    text = (ROOT / path).read_text(encoding="utf-8")
    match = re.search(rf"# LISTING {re.escape(number)} START\n(.*?)# LISTING {re.escape(number)} END", text, re.S)
    return match.group(1).strip("\n")


def from_chapter(number):
    chapter = f"ch{int(number.split('.')[0]):02d}.md"
    text = (ROOT / "manuscript" / chapter).read_text(encoding="utf-8")
    match = re.search(rf"\*\*Implementation {re.escape(number)}:[^\n]*\*\*\s*\n+```\n(.*?)```", text, re.S)
    return match.group(1).strip("\n")


class PrintedListings(unittest.TestCase):
    def test_listings_match(self):
        for number, path in LISTINGS.items():
            self.assertEqual(from_chapter(number), from_source(number, path), f"Listing {number}")

    def test_listings_are_short(self):
        for number, path in LISTINGS.items():
            self.assertLessEqual(len(from_source(number, path).split("\n")), 25, f"Listing {number}")


if __name__ == "__main__":
    unittest.main()
