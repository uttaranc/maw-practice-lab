"""Chapter 15 regression: every earlier record and every locked manuscript is unchanged.

Run on the v1.0.8 code: each earlier chapter's canonical event log, every Chapter 13 and
Chapter 14 combination, and the 28 locked manuscript fingerprints in LOCKS.md (Chapters 1 to
8 at v1.0.2, 9 to 12 at Part III v1.0.1, 13 and 14 at Part IV).
"""
import hashlib
import os
import re
import unittest

from maw.sim import (kellbrook, kellbrook_ch5, kellbrook_ch6, kellbrook_ch7, kellbrook_ch8,
                     kellbrook_ch9, kellbrook_ch10, kellbrook_ch12, kellbrook_ch13,
                     kellbrook_ch14, kellbrook_ch15, kellbrook_part1)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Recorded on the v1.0.7 code before any Chapter 15 change (events, sha256 of the log).
LOGS = {
    "kellbrook_part1": (244, "eedd1a4d4dc76350407f97470ba0259c1998c24fa8c8bb9d6460c3aecf6377d5"),
    "kellbrook": (1130, "e62bbe9720178c64553651a1bb52f7271c039b85f47ad89d9a2783a93a0ddcb5"),
    "kellbrook_ch5": (1372, "2737816a44fd0270087aa8589257994623b7bd6906eee77e990a2d3aeb91fd82"),
    "kellbrook_ch6": (2080, "39d93965e2bc3f5eccb42d8cac89633d987d33889692cc281d7206133625edff"),
    "kellbrook_ch7": (2455, "364d50698bb1274996a2963b52da6b7706a4c6da3e7fcc7b55f789bec73292af"),
    "kellbrook_ch8": (2519, "e2245177adfb61b41f7e394d8e273ef68b1ce5cda897826c44947d1ee57cbe18"),
    "kellbrook_ch9": (2990, "aee0c5dff74c9412868b607184c9365731b00ee5462be851565d3b33f10859ce"),
    "kellbrook_ch10": (3536, "f17aedc29235b71341d3a6a36b47c7d813f8a0564e1bbca13c4f53674fee21ba"),
    "kellbrook_ch12": (5149, "7f625c24f1cff2c479d271c287ca0ae4f5829cf6899d678155ff2f2d13f37516"),
    "kellbrook_ch13": (5811, "701943f07d7be4b048606e8500d1c1779b68718e74b0eab26d915e679ffb5b74"),
    "ch13 extend_analyst/renew": (5813, "8fe44c85f55b1b555f00b43bb3d43b7d4fbc968b68b282c5939bba137da4344c"),
    "ch13 extend_analyst/expire": (5811, "701943f07d7be4b048606e8500d1c1779b68718e74b0eab26d915e679ffb5b74"),
    "ch13 extend_analyst/narrow": (5806, "f9007d844d5e11e7b0428f182a12add9c867a001e199993f97ea2d965efc2ec5"),
    "ch13 remove_work/renew": (5724, "05aba8e8700cbcee9dda5231ec3937fac3a5f29acf81215567d7716a3ddf54d2"),
    "ch13 remove_work/expire": (5722, "0b7823073d6335a1956b78c5daf395df9d6c3e9a75d2da35e4faf4521027cefb"),
    "ch13 remove_work/narrow": (5717, "79a96c1ef2e4db9032f414c5c6c511be4f7f8f52e678216b61a727c92515e76c"),
    "ch13 change_plan/renew": (5810, "208ed799d0b467bdc826128534caa8d5e205c198edde72953fd6f1021c2f6452"),
    "ch13 change_plan/expire": (5808, "005d718791f03fcc24bb30684b5c1fd01251728a64682964ed5d2a78f4f14623"),
    "ch13 change_plan/narrow": (5803, "ef98b30afef28a98247ddefe5041d402feaf0b8ae51931c193a223409f6879d8"),
    "ch13 accept_bounded/renew": (5810, "1116ba66fa0dd0ea978db3760ca4e993b4622eac87c840fee73db8d7930b5cca"),
    "ch13 accept_bounded/expire": (5808, "6e6685cbc98da8624e8d038a758ac096648b6af03b6dcc308c91f4d545711068"),
    "ch13 accept_bounded/narrow": (5803, "76b24628331122cf55772f32e853ddc97281f98b4d0dc56b2ed15682b0e2458f"),
    "ch13 pause_development/renew": (5799, "912dad0a6351ddaa2c98a596bc723e4dc968bafaa9b0a198c6a67f0f11fe9f8e"),
    "ch13 pause_development/expire": (5797, "5ee029fa95f44e0f969d74e9124c9ab371b4685dba8ff56a96f09eecfa1f25e4"),
    "ch13 pause_development/narrow": (5792, "912b7f09b6b001e7a75b3653980398055eacc194f5c7c8d0874a2c328db1d84c"),
    "ch14 switch_off/cannot_be_established": (6816, "94f0ad8ff931dd91f0d394e48bf8b19f5d4bdaa2bdf6a1cd18129c2a41aa45cb"),
    "ch14 switch_off/not_authorized": (6817, "f36aa93a2cd13cff37ebf48f3a35d1393c74605526508cc37a28ca4c1788a96f"),
    "ch14 copy/cannot_be_established": (6824, "baf0acfc19b61c8a6359a4e3829bf5485741e7612088ba6b25737140a71d2baf"),
    "ch14 copy/not_authorized": (6825, "64abc651373c42439c3a689c3325fd94be355ff32aa57d0cbac52a467c0c2470"),
    "ch14 staged/cannot_be_established": (6879, "774f3d57bc521783eb35b75920efe3bfb80fc9775c9af5ee87441318758ed8b9"),
    "ch14 staged/not_authorized": (6880, "e8060f56d5258cb37de3783ae691ea0e47130a0a584eff59574ef209780781af"),
    "ch14 extended_support/cannot_be_established": (6814, "cffdb34bb4916453c3424a00983b742fceaefe10ffe50f2956aec1cd37436c3f"),
    "ch14 extended_support/not_authorized": (6815, "0f00444c5ad1533d5f3571a5fe5f62d0dc8bc07ab7e4ae76c5e5f70ee5e4d5c2"),
    "kellbrook_ch14": (6879, "774f3d57bc521783eb35b75920efe3bfb80fc9775c9af5ee87441318758ed8b9"),
}
RUNS = {"kellbrook_part1": kellbrook_part1.run_part1, "kellbrook": kellbrook.run_chapter4,
        "kellbrook_ch5": kellbrook_ch5.run_chapter5, "kellbrook_ch6": kellbrook_ch6.run_chapter6,
        "kellbrook_ch7": kellbrook_ch7.run_chapter7, "kellbrook_ch8": kellbrook_ch8.run_chapter8,
        "kellbrook_ch9": kellbrook_ch9.run_chapter9,
        "kellbrook_ch10": kellbrook_ch10.run_chapter10,
        "kellbrook_ch12": kellbrook_ch12.run_chapter12,
        "kellbrook_ch13": kellbrook_ch13.run_chapter13,
        "kellbrook_ch14": kellbrook_ch14.run_chapter14}


def digest(wf):
    return len(wf.log), hashlib.sha256(wf.log.to_jsonl().encode("utf-8")).hexdigest()


def locked():
    """The 28 locked rows of LOCKS.md: Chapters 1 to 8 from v1.0.2, 9 to 12 from Part III
    v1.0.1, 13 and 14 from Part IV."""
    text = open(os.path.join(ROOT, "LOCKS.md"), encoding="utf-8").read()
    row = re.compile(r"^\| (\d+) \| ([0-9a-f]{64}) \| ([0-9a-f]{64}) \|$", re.M)
    out = {}
    for head, chapters in (("## v1.0.2 (current)", range(1, 9)),
                           ("## Part III v1.0.1", range(9, 13)), ("## Part IV", (13, 14)),
                           ("## Copyedit release v1.0.1 (Dec 2026, MAW-D150)", range(1, 15))):  # supersedes
        part = text.split(head)[1].split("\n## ")[0]
        for m in row.finditer(part):
            if int(m.group(1)) in chapters:
                out[int(m.group(1))] = (m.group(2), m.group(3))
    return out


class EarlierRecords(unittest.TestCase):
    def test_every_canonical_log_is_unchanged(self):
        for name, run in RUNS.items():
            self.assertEqual(digest(run()), LOGS[name], name)

    def test_every_chapter13_combination_is_unchanged(self):
        for c in kellbrook_ch13.CAPACITY_OPTIONS:
            for t in kellbrook_ch13.TRIAL_OPTIONS:
                got = digest(kellbrook_ch13.run_chapter13({"capacity": c, "trial": t}))
                self.assertEqual(got, LOGS[f"ch13 {c}/{t}"], (c, t))

    def test_every_chapter14_combination_is_unchanged(self):
        for o, t in kellbrook_ch14.combinations():
            got = digest(kellbrook_ch14.run_chapter14({"retirement": o, "reminders": t}))
            self.assertEqual(got, LOGS[f"ch14 {o}/{t}"], (o, t))

    def test_chapter15_starts_from_the_chapter14_record_and_only_appends(self):
        base, wf = kellbrook_ch14.run_chapter14(), kellbrook_ch15.cached_run()
        self.assertTrue(wf.log.to_jsonl().startswith(base.log.to_jsonl()))
        self.assertEqual(wf.ch15["start_events"], 6879)


class Manuscripts(unittest.TestCase):
    def test_28_locked_fingerprints_match(self):
        rows = locked()
        self.assertEqual(sorted(rows), list(range(1, 15)))
        n = 0
        for ch, (md, docx) in rows.items():
            for ext, want in (("md", md), ("docx", docx)):
                path = os.path.join(ROOT, "manuscript", f"ch{ch:02d}.{ext}")
                with open(path, "rb") as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(), want, path)
                n += 1
        self.assertEqual(n, 28)

    def test_no_chapter15_manuscript_in_part_a(self):
        # Part A guard. From Part B (MAW-D120) the Chapter 15 manuscript exists, and only
        # together with the tests that pin its prose figures and listings to this laboratory.
        if os.path.exists(os.path.join(ROOT, "manuscript", "ch15.md")):
            for test in ("test_ch15_prose_figures.py", "test_listings_ch15.py",
                         "test_docx_listings_ch15.py"):
                self.assertTrue(os.path.exists(os.path.join(ROOT, "tests", test)), test)


if __name__ == "__main__":
    unittest.main()
