"""Code printed in Chapter 15 must match the repository exactly (Markdown edition).

Chapter 15 adds no listing markers: the laboratory code is not changed for the manuscript.
Each listing is a contiguous run of lines inside one named function, printed verbatim with
its indentation, and this test finds it there. Every printed line fits 88 characters (the
Chapter 14 production note).
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# number: (file, function, first line, last line)
LISTINGS = {
    "15.1": ("maw/modules/simulation.py", "onboard", "    _requires(wf, agent_id, ONBOARDING)",
             "            gaps.append(f\"no named {label} (a group is not a named person)\")"),
    "15.2": ("maw/modules/simulation.py", "decide_from", "    if values[\"net_share\"] is None:",
             "    return {\"adjust\"}, [], DAY90_NOTES[\"undone\"] if held[\"stop\"] else \"\""),
}


def function_lines(path, name):
    lines = (ROOT / path).read_text(encoding="utf-8").split("\n")
    start = [i for i, x in enumerate(lines) if x.startswith(f"def {name}(")]
    if len(start) != 1:
        raise AssertionError(f"{name} in {path}: {len(start)} definitions")
    end = next((i for i in range(start[0] + 1, len(lines))
                if lines[i].startswith(("def ", "class ", "# ----"))), len(lines))
    return lines[start[0]:end]


def from_chapter(number):
    text = (ROOT / "manuscript" / "ch15.md").read_text(encoding="utf-8")
    match = re.search(rf"\*\*Implementation {re.escape(number)}:[^\n]*\*\*\s*\n+```\n(.*?)```", text, re.S)
    return match.group(1).rstrip("\n").split("\n")


def from_source(number):
    path, name, first, last = LISTINGS[number]
    body = function_lines(path, name)
    self_check = [x for x in body if x == first], [x for x in body if x == last]
    if len(self_check[0]) != 1 or len(self_check[1]) != 1:
        raise AssertionError(f"Listing {number}: first or last line is not unique in {name}")
    a, b = body.index(first), body.index(last)
    return body[a:b + 1]


class PrintedListingsCh15(unittest.TestCase):
    def test_listings_match(self):
        for number in LISTINGS:
            self.assertEqual(from_chapter(number), from_source(number), f"Listing {number}")

    def test_listings_are_contiguous_in_their_function(self):
        for number, (path, name, _, _) in LISTINGS.items():
            body, printed = function_lines(path, name), from_chapter(number)
            found = any(body[i:i + len(printed)] == printed for i in range(len(body)))
            self.assertTrue(found, f"Listing {number} is not a contiguous part of {name}")

    def test_listings_are_short(self):
        for number in LISTINGS:
            self.assertLess(len(from_source(number)), 30, f"Listing {number}")

    def test_listings_fit_88_characters(self):
        for number in LISTINGS:
            self.assertLessEqual(max(len(x) for x in from_source(number)), 88, f"Listing {number}")

    def test_listing_comments_have_no_codes(self):
        for number in LISTINGS:
            text = "\n".join(from_source(number))
            self.assertNotIn("proven", text.lower(), f"Listing {number}")
            self.assertIsNone(re.search(r"\b(MAW-D\d+|C1\d-\d+|C09-\d+|D\d{3}|AR\d{3}|INC\d{3}|RT\d{3}|CR\d{3})\b",
                                        text), f"Listing {number}")

    def test_no_markers_added_to_the_laboratory(self):
        self.assertNotIn("# LISTING 15", (ROOT / "maw/modules/simulation.py").read_text(encoding="utf-8"))

    def test_two_listings_only(self):
        text = (ROOT / "manuscript" / "ch15.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^\*\*Implementation (15\.\d):", text, re.M), ["15.1", "15.2"])
        self.assertEqual(text.count("```"), 4)

    def test_no_dashes_in_chapter(self):
        text = (ROOT / "manuscript" / "ch15.md").read_text(encoding="utf-8")
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)


if __name__ == "__main__":
    unittest.main()
