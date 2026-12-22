"""Release v1.0.3: the Chapter 8 client notice states what was actually done to Plumbline.

Found in the author's demo: with the status choice keep, the 13:00 notice told Maud that
Plumbline had been narrowed. The canonical storyline (restrict) and the printed chapter
are unchanged; only the alternative runs now report the truth."""
import itertools
import unittest

from maw.sim import kellbrook_ch8 as ch8


def notices(choices):
    wf = ch8.run_chapter8(choices)
    wf = wf if hasattr(wf, "log") else wf[0]
    return wf, [n for inc in wf.incidents.values() for n in inc["notices"]]


class NoticeMatchesTheStatusDecision(unittest.TestCase):
    def test_every_notice_agrees_with_what_was_done(self):
        for status, notice, restore in itertools.product(
                ch8.STATUS_OPTIONS, ch8.NOTICE_OPTIONS, ch8.RESTORE_OPTIONS):
            wf, sent = notices({"status": status, "notice": notice, "restore": restore})
            narrowed = bool(wf.incidents["INC001"]["status_actions"])
            text = " ".join(str(n) for n in sent)
            with self.subTest(status=status, notice=notice, restore=restore):
                self.assertEqual(narrowed, status != "keep")
                if not narrowed:
                    self.assertNotIn("Plumbline narrowed", text)
                if status == "suspend":
                    self.assertNotIn("Plumbline narrowed", text)
                if notice == "now":
                    said = {"keep": "Plumbline kept running", "restrict": "Plumbline narrowed",
                            "suspend": "Plumbline suspended"}[status]
                    self.assertIn(said, text)
                    self.assertEqual(sum(x in text for x in ("kept running", "Plumbline narrowed",
                                                             "Plumbline suspended")), 1)
