"""Closing v0.1, "The Manager Still Answers": the prose rules (MAW-D133; MAW-D135 INT-05; Introduction
Blueprint v0.1 section 8; Chapter Architecture v0.2, "A short return to Frances, a year on").

Modeled on tests/test_introduction_prose.py and counted with the same prose_words method. It pins: the
structure (no sections, apparatus, tables, lists or code); the prose word range; no dashes; US spelling;
the forbidden phrases, agents never called employees or mentored, no INT-01 message, no approved chapter
message and no Preface sentence; only the allowed names, all of them people, firms or agents already in
the story; the deliberate return to Monday of Week 53 in the opening lines, and that the record really
is quiet that day; every figure the Closing states, checked against the laboratory's record; Frances's
items acknowledged as open, never reported as done; Hana's 90 days in one sentence at most; no
eight-word run shared with the Introduction, the Preface or any locked chapter (exempting tool names,
chapter titles and unavoidable terms, as INT-03 does for the Introduction); the final sentence verbatim,
once in the whole manuscript, and last, with nothing after it; the Word edition; and every locked
fingerprint unchanged.
"""
import hashlib
import re
import unittest
import zipfile
from pathlib import Path

from maw.core.clock import at, describe
from maw.modules import economics, review
from maw.sim import kellbrook_ch14 as ch14
from maw.sim import kellbrook_ch15 as ch15

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscript"
CLOSING = (MANUSCRIPT / "closing.md").read_text(encoding="utf-8")
INTRO = (MANUSCRIPT / "intro.md").read_text(encoding="utf-8")
CH = {n: (MANUSCRIPT / f"ch{n:02d}.md").read_text(encoding="utf-8") for n in range(1, 16)}
PREFACE_PATH = ROOT.parents[1] / "artifacts" / "MAW_Preface_v0.2.md"

FINAL = "The work has changed, and the accountability has not."
PROSE_WORDS_V01 = 1027
INT01 = ("Decide what the agent may do before it begins. Judge what it achieves by the evidence of how the "
         "whole team performs.")
APPROVED_MESSAGES = [
    "Saving time is not the same as creating value.",
    "A manager must be able to show where the time went and what it achieved.",
    "A firm-wide view shows what the agents share.",
    "Switching an agent off is not retirement.",
    "A pilot succeeds when it ends in a decision the evidence supports."]
PREFACE_SENTENCES = [
    "What happens when the manager's workforce no longer consists entirely of people?",
    "An agent can be given an objective, but it cannot answer for the result.",
    "Those remain the responsibilities of management.",
    "Their experiences are fictional. The management problems they encounter are not.",
    "Yet the manager must still decide what should be done, who should do it and what counts as acceptable "
    "performance.",
    "The agents will keep changing.",
    "The obligation to manage them well, and to answer for the result, will not."]
DAY90 = {ch15.NOTES: "keep", ch15.PACK: "keep", ch15.QUESTIONS: "keep"}


def prose_words(text):
    """Counted as for Chapters 9 to 15 and the Introduction: excluding headings, tables, code, captions,
    Implementation titles, Notes and References."""
    text = re.sub(r"```.*?```", "", text.split("\n## Notes")[0], flags=re.S)
    kept = []
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("#") or s.startswith("|") or s.startswith("**Implementation"):
            continue
        if s.startswith("*") and s.endswith("*") and not s.startswith("**"):
            continue
        kept.append(s)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.:,]*", " ".join(kept)))


def body():
    return CLOSING.split("## The Manager Still Answers\n", 1)[1]


def paragraphs():
    return [p.strip() for p in body().split("\n\n") if p.strip()]


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!])\s+|\n", text) if s.strip()]


def printed_tools():
    out = {}
    for n, text in CH.items():
        tools = text.split("## Leadership Tool")[1].split("## Notes")[0]
        out[n] = re.findall(r"^### (?:Tool[^:]*: )?(.+)$", tools, re.M)
    return out


def exempt_phrases():
    """As INT-03 (T-07) for the Introduction: tool names, chapter titles and unavoidable terms."""
    tools = [t for v in printed_tools().values() for t in v]
    bare = [t[4:] if t.startswith("The ") else t for t in tools]
    titles = [CH[n].split("\n")[2][3:] for n in CH]
    unavoidable = ["Key Takeaways", "The Leadership Decision", "Discussion Questions", "Leadership Tools",
                   "Notes and References", "Writ & Ledger Books", "capability", "responsibility",
                   "delegated authority", "human accountability", "who answers for the result"]
    return sorted(set(tools + bare + titles + unavoidable), key=len, reverse=True)


def eight_grams(text, n=8):
    for phrase in exempt_phrases():
        text = re.sub(re.escape(phrase), " zzbreak ", text, flags=re.I)
    words = re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1) if "zzbreak" not in words[i:i + n]}


class ClosingProse(unittest.TestCase):
    def test_structure(self):
        self.assertTrue(CLOSING.startswith("# Closing\n\n## The Manager Still Answers\n\n"))
        self.assertEqual(re.findall(r"^#+ (.+)$", CLOSING, re.M), ["Closing", "The Manager Still Answers"])
        for apparatus in ("Key Takeaways", "The Leadership Decision", "Discussion Questions", "Leadership Tools",
                          "## Notes", "## References", "**Implementation", "Figure", "Table"):
            self.assertNotIn(apparatus, CLOSING, apparatus)
        self.assertNotIn("```", CLOSING)
        self.assertNotIn("|", CLOSING)
        self.assertIsNone(re.search(r"^\s*(- |\* |\d+\. )", body(), re.M))         # no list of lessons
        self.assertNotIn("*", CLOSING)                                              # no note, caption or ornament

    def test_word_range(self):
        """About 1,000 words (architecture); within the 900 to 1,400 allowed, aiming for economy."""
        self.assertEqual(prose_words(CLOSING), PROSE_WORDS_V01)
        self.assertTrue(900 <= prose_words(CLOSING) <= 1400)

    def test_no_dashes(self):
        for ch in ("\u2014", "\u2013"):
            self.assertNotIn(ch, CLOSING)
        self.assertNotIn(" -- ", CLOSING)
        self.assertNotIn(" - ", CLOSING)

    def test_us_spelling(self):
        for uk in ("licence", "labelled", "cancelled", "organisation", "organise", "analyse", "favour", "programme",
                   "judgement", "behaviour", "colour", "centre", "modelled", "recognise", "realise", "whilst",
                   "towards", "learnt", "travelled", "comes round", "fulfil "):
            self.assertNotIn(uk, CLOSING.lower(), uk)

    def test_forbidden_phrases(self):
        self.assertIsNone(re.search(r"\bmentor", CLOSING, re.I))
        self.assertIsNone(re.search(r"\b(employees?|staff|colleagues?|coworkers?|hires?|hired|fired|"
                                    r"promoted?|team members?)\b", CLOSING, re.I))
        self.assertNotIn("No choice is free", CLOSING)
        self.assertNotIn("Decide what the agent may do", CLOSING)                  # INT-01 not repeated
        self.assertNotIn(INT01, CLOSING)
        for m in APPROVED_MESSAGES:
            self.assertNotIn(m, CLOSING, m)
        for s in PREFACE_SENTENCES:
            self.assertNotIn(s, CLOSING, s)
        for x in ("When People Need You Less", "Book 1", "earlier book", "previous book", "this book", "reader",
                  "lesson", "takeaway", "Uttaran", "laboratory", "simulation", "exercise", "code", "software",
                  "Python", "fictional", "will keep changing", "In summary", "To sum up"):
            self.assertNotIn(x.lower(), CLOSING.lower(), x)
        self.assertIsNone(re.search(r"\bChapters?\s+\d", CLOSING))                 # not a tour of the book

    def test_names(self):
        """Frances, and only people, firms and agents the story already has: no new named people."""
        names = {"Kellbrook", "Frances", "Arden", "Hana", "Teodor", "Maud", "Harrowmere", "Relay", "Scribe",
                 "Gleaner", "Plumbline", "Depot"}
        words = {"Closing", "The", "Manager", "Still", "Answers", "Monday", "Tuesday", "Friday", "Week", "New",
                 "Year", "Day", "November", "December", "January", "March"}
        caps = set()
        for s in re.split(r"(?<=[.?!:;])\s+|\n", CLOSING):
            for tk in re.findall(r"[A-Za-z][A-Za-z']*", s)[1:]:
                if tk[0].isupper():
                    caps.add(tk[:-2] if tk.endswith("'s") else tk.rstrip("'"))
        self.assertEqual(caps - names - words, set())
        self.assertIn("Frances Arden", CLOSING)
        self.assertEqual(CLOSING.count("Frances Arden"), 1)
        wf = ch15.cached_run(day90=DAY90)
        people = {p.lower() for p in wf.people}
        for person in ("Frances", "Hana", "Teodor", "Maud"):
            self.assertIn(person.lower(), people, person)
        for agent in ("Relay", "Scribe", "Gleaner", "Plumbline"):
            self.assertIn(agent, {a.name.split(" (")[0] for a in wf.agents.values()}, agent)
        for other in ("Edmund", "Julia", "Anjali", "Imre", "Callum", "Mereside"):
            self.assertNotIn(other, CLOSING, other)

    def test_return_to_week_53_is_deliberate(self):
        """INT-05: Chapter 15 ends at Week 65, so the opening lines mark a return, not a continuity error."""
        first = paragraphs()[0]
        self.assertTrue(first.startswith("Go back three months, before Hana's quarter began"))
        self.assertIn("Monday of Week 53 was New Year's Day, the day before Hana started with her own team.",
                      first)
        self.assertIn("every item on Frances Arden's own list was still open", first)
        # The record agrees: Monday of Week 53 is quiet, and Hana's first working day is the Tuesday.
        wf = ch15.cached_run(day90=DAY90)
        events = list(wf.log)
        self.assertEqual([e for e in events if at(53, 1) <= e.time < at(53, 2)], [])
        self.assertTrue(any(at(53, 2) <= e.time < at(53, 3) for e in events))
        self.assertEqual(ch15.handover_figures(wf)["role_change"]["when"], "Week 53, Tuesday 10:00")
        self.assertIn("Monday of Week 53 is New Year's Day", CH[15])
        self.assertIn("Hana's first working day is Tuesday", CH[15])
        self.assertIn("the last week of March would be Week 65", CH[15])
        # Three months back: Week 65, the last week of March, to Week 53, the first week of January.
        self.assertEqual(65 - 53 + 1, 13)

    def test_numbers(self):
        """Every numeral and number word is a figure the record holds, and there are few."""
        self.assertEqual(set(re.findall(r"\d+", CLOSING)), {"53", "56", "65", "7"})
        self.assertNotIn("$", CLOSING)
        self.assertNotIn("%", CLOSING)
        found = {m.lower() for m in re.findall(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
                                                r"twelve|thirteen|ninety|hundred|half|quarter|first|second|"
                                                r"third)\b", CLOSING, re.I)}
        self.assertEqual(found, {"one", "two", "three", "four", "six", "first", "second", "quarter"})

    def test_frances_items_match_the_record(self):
        wf = ch15.cached_run(day90=DAY90)
        rows = [r for r in ch15.frances_items(wf) if r["status"] == "Harrowmere team, outside this simulation"]
        by_week = {}
        for r in rows:
            by_week.setdefault(r["due_week"], set()).add(r["id"])
        self.assertEqual(sorted(by_week), [53, 56, 65])
        # "Two of the items were weekly checks, and both fell due that week"
        self.assertEqual(by_week[53], {"D089", "D131"})
        self.assertIn("Two of the items were weekly checks, and both fell due that week", CLOSING)
        live = {r["id"]: r for r in review.obligations(wf, 53) if r["owner"] == "frances"}
        d089, d131 = live["D089"], live["D131"]
        self.assertTrue(d089["open"] and d131["open"])
        self.assertIn("above 280, or agent work after 18:00", d089["description"])
        self.assertIn("after six in the evening", CLOSING)
        self.assertIn("what Harrowmere flagged, Teodor's minutes, and whether it works", d131["description"])
        self.assertIn("how long each flagged item had taken him, and whether the arrangement Maud had agreed to "
                      "was working", CLOSING)
        # "as they had every week since the autumn": each deferred week by week since Weeks 43 and 47.
        self.assertEqual((d089["original_due_week"], d131["original_due_week"]), (43, 47))
        self.assertEqual([x["week"] for x in d089["deferrals"]], list(range(43, 53)))
        self.assertEqual([x["week"] for x in d131["deferrals"]], list(range(47, 53)))
        # "The agreement had been on the record since November" (Week 46) and is not shown to work.
        self.assertEqual(describe(wf.decisions["D127"].decided_at), "Week 46, Monday 11:30")
        self.assertIn("Not established: whether the arrangement works", " ".join(wf.decisions["D131"].evidence))
        # "two reviews in Week 56: Teodor's development plan, and Scribe's first mandate"
        self.assertEqual(by_week[56], {"DP-teodor-W56", "MR-scribe-W56"})
        self.assertEqual(live["MR-scribe-W56"]["description"], "Mandate review: scribe version 1")
        self.assertIn("two reviews in Week 56: Teodor's development plan, and Scribe's first mandate", CLOSING)
        # "in Week 65 ... the mandates of Gleaner and Plumbline and their objectives sheets"
        self.assertEqual(by_week[65], {"MR-gleaner-W65", "MR-plumbline-W65", "OS-gleaner-W65",
                                       "OS-plumbline-W65"})
        self.assertIn("in Week 65, at the end of March, were the mandates of Gleaner and Plumbline and their "
                      "objectives sheets", CLOSING)
        # "every line on it had a person and a date": every item is Frances's.
        self.assertTrue(all(r["owner"] == "frances" for r in live.values()))

    def test_items_acknowledged_not_reported(self):
        """The Closing never reports a result for any open item, adds minutes or invents an outcome."""
        for x in ("was confirmed", "were confirmed", "completed", "passed", "was closed", "were closed",
                  "had closed", "minutes a week", "turned out to work", "it works"):
            self.assertNotIn(x, CLOSING, x)
        self.assertIn("Nothing had yet shown that it worked.", CLOSING)
        self.assertIn("her decision was still not on the record", CLOSING)

    def test_relay_and_scribe_match_the_record(self):
        wf = ch15.cached_run(day90=DAY90)
        relay = [a for a in wf.agents.values() if a.name.startswith("Relay")]
        self.assertEqual(len(relay), 1)
        self.assertEqual(relay[0].status, "retired")
        retired = [d for d in wf.decisions.values() if d.kind == "agent_status" and d.subject == relay[0].agent_id
                   and d.choice == "retired"]
        self.assertEqual([describe(d.decided_at) for d in retired], ["Week 52, Friday 16:00"])
        self.assertIn("Relay had been retired on Friday.", CLOSING)
        # "two of its duties turned out to be written down nowhere, and one of them had been reaching
        # people outside the firm"
        unwritten = [d for d in ch14.DUTIES if d[1] != "purpose"]
        self.assertEqual(len(unwritten), 2)
        self.assertEqual([d[2] for d in unwritten].count(True), 1)
        self.assertEqual(relay[0].mandate_version, 0)                              # never had a mandate
        scribe = wf.agents["scribe"]
        self.assertEqual((scribe.status, scribe.owner, scribe.mandate_version), ("active", "frances", 1))
        self.assertIn("Most of its work had gone to Scribe", CLOSING)
        self.assertEqual(sum(1 for d in ch14.DUTIES if not d[2]), 3)               # three of four to Scribe

    def test_other_facts_match_the_record(self):
        wf = ch15.cached_run(day90=DAY90)
        # The handover the next morning: capacity on the record first, then each review moved.
        h = ch15.handover_figures(wf)
        recorded = int(h["consultant"]["capacity"][1].split("(D")[1].split(")")[0])
        for t in h["transfers"].values():
            self.assertGreater(int(t["id"][1:]), recorded)
        self.assertEqual(h["residual"], [])                                         # nothing left unowned
        self.assertIn("only after the consultant's room for them was on the record", CLOSING)
        # The reopening watch: Teodor recommends, Frances decides, Maud keeps the network decision.
        reports = [d for d in wf.decisions.values() if d.kind == "reopening_watch_report"]
        self.assertTrue(reports)
        self.assertTrue(all("Frances decides whether to reopen" in d.rationale for d in reports))
        self.assertFalse([d for d in wf.decisions.values() if d.decided_by == "maud"
                          and "Depot 7" in (str(d.subject) + str(d.choice))])
        self.assertIn("Depot 7", CH[13])
        # "the four lines the board had been promised"
        self.assertEqual(len([x for x in economics.four_measures(wf, range(10, 49)) if x != "weeks"]), 4)
        self.assertIn("In a year, the board would have four lines it could trust.", CH[13])
        self.assertIn("one of the four that had joined the platform in December", CH[15])

    def test_hanas_ninety_days_in_one_sentence_at_most(self):
        hits = [s for s in sentences(body()) if re.search(r"\b(quarter|90|ninety|day 30|day 60|day 90)\b", s,
                                                         re.I)]
        self.assertLessEqual(len(hits), 1)

    def test_no_eight_word_run_from_the_introduction_preface_or_any_locked_chapter(self):
        mine = eight_grams(CLOSING)
        sources = [("Introduction", INTRO)] + [(f"Chapter {n}", t) for n, t in CH.items()]
        if PREFACE_PATH.exists():
            sources.append(("Preface", PREFACE_PATH.read_text(encoding="utf-8")))
        for name, text in sources:
            shared = mine & eight_grams(text)
            self.assertEqual(shared, set(), (name, [" ".join(x) for x in shared]))

    def test_does_not_repeat_the_preface_ending(self):
        if not PREFACE_PATH.exists():
            self.skipTest("Preface file not present outside the author's workspace")
        preface = PREFACE_PATH.read_text(encoding="utf-8")
        ending = preface.split("*Uttaran")[0].strip().split("\n\n")[-1]
        self.assertTrue(ending.startswith("The agents will keep changing."))
        for s in sentences(ending):
            self.assertNotIn(s, CLOSING, s)

    def test_final_sentence_verbatim_once_and_last(self):
        self.assertTrue(CLOSING.endswith(FINAL + "\n"))
        self.assertEqual(CLOSING.rstrip(), CLOSING.rstrip("\n"))
        self.assertEqual(CLOSING.count(FINAL), 1)
        self.assertEqual(sentences(body())[-1], FINAL)
        self.assertEqual(paragraphs()[-1].split(". ")[-1], FINAL)
        self.assertEqual(CLOSING.count("accountability has not"), 1)
        for name, text in [("Introduction", INTRO)] + [(f"Chapter {n}", t) for n, t in CH.items()]:
            self.assertNotIn("accountability has not", text, name)
        if PREFACE_PATH.exists():
            self.assertNotIn(FINAL, PREFACE_PATH.read_text(encoding="utf-8"))

    def test_word_edition(self):
        docx = MANUSCRIPT / "closing.docx"
        if not docx.exists():
            self.skipTest("closing.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(MANUSCRIPT / "ch15.docx") as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
            document = a.read("word/document.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Closing v1.0, locked, not for circulation", header)
        self.assertNotIn("draft", header)
        self.assertIn('<w:pStyle w:val="Kicker"/>', document)
        self.assertIn('<w:pStyle w:val="ChapTitle"/>', document)
        self.assertNotIn('<w:pStyle w:val="Heading3"/>', document)
        self.assertNotIn('<w:pStyle w:val="Note"/>', document)
        self.assertNotIn("<w:tbl>", document)
        paras = re.findall(r"<w:p>.*?</w:p>", document.split("<w:body>")[1])
        last = "".join(re.findall(r'<w:t xml:space="preserve">([^<]*)</w:t>', paras[-1]))
        self.assertTrue(last.endswith(FINAL), last[-80:])
        self.assertEqual(len(paras), 2 + len(paragraphs()))

    def test_locked_fingerprints_unchanged(self):
        """The 30 current fingerprints in LOCKS.md match the files."""
        locks = (ROOT / "LOCKS.md").read_text(encoding="utf-8")
        tables = [locks.split("## v1.0.2 (current)")[1].split("## v1.0.1")[0],
                  locks.split("## Part III v1.0.1")[1].split("Chapters 1 to 8 (v1.0.2)")[0],
                  locks.split("## Part IV")[1].split("Chapter 13 locked")[0],
                  locks.split("## Copyedit release v1.0.1 (Dec 2026, MAW-D150)")[1].split("\n## ")[0]]  # supersedes
        rows = {}
        for t in tables:
            for m in re.finditer(r"^\| (\d+) \| ([0-9a-f]{64}) \| ([0-9a-f]{64}) \|", t, re.M):
                rows[int(m.group(1))] = (m.group(2), m.group(3))
        self.assertEqual(sorted(rows), list(range(1, 16)))
        matched = 0
        for n, (md, wd) in rows.items():
            for suffix, want in ((".md", md), (".docx", wd)):
                got = hashlib.sha256((MANUSCRIPT / f"ch{n:02d}{suffix}").read_bytes()).hexdigest()
                self.assertEqual(got, want, f"ch{n:02d}{suffix}")
                matched += 1
        self.assertEqual(matched, 30)


if __name__ == "__main__":
    unittest.main()
