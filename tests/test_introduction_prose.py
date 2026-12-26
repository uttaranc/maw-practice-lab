"""Introduction v0.1, "Monday Morning, Again": the prose rules (Introduction Blueprint v0.1 as amended by
MAW-D133 and MAW-D135, INT-01 to INT-05, with the INT-03 test corrections).

Modeled on tests/test_ch15_prose_figures.py and counted with the same prose_words method. It pins: the
prose word range; no dashes; US spelling; the forbidden phrases, and agents never called employees or
mentored; the INT-01 central message exactly once, verbatim; the four distinctions as plain questions,
then labels, in Constitution order; only the allowed names (Kellbrook Partners, Frances Arden, Hana Liu,
Harrowmere Freight, Writ & Ledger Books and Python, plus chapter, Part and tool names); software terms
only in sections I-2 and I-7 and the optional laboratory section (T-12 as corrected); no eight-word run
shared with the Preface or Chapter 1, exempting tool names, chapter titles and unavoidable terms (T-07 as
corrected), and, more strictly, none with any locked chapter; the companion-lab wording, Option A; the
opening scene away from Kellbrook and from the earlier book's opening; the 23 tools and three reading
paths; the Figure I.1 callout and placeholder; and every locked fingerprint unchanged. T-11 (the Figure
I.1 checks) runs against the built figure and is skipped only where the figure files are absent.
"""
import hashlib
import re
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscript"
INTRO = (MANUSCRIPT / "intro.md").read_text(encoding="utf-8")
CH = {n: (MANUSCRIPT / f"ch{n:02d}.md").read_text(encoding="utf-8") for n in range(1, 16)}

MESSAGE = ("Decide what the agent may do before it begins. Judge what it achieves by the evidence of how the "
           "whole team performs.")
OPTION_A = ("The laboratory is not part of this book and is not needed to use it. How to obtain it, and which "
            "version matches this edition, is set out on the Writ & Ledger Books website.")
NO_CODE_NEEDED = ("Every chapter, tool and decision in this book can be read and applied by a manager who never "
                  "writes or runs a line of code.")
CALLOUT = "Figure I.1 shows how the practices connect, and what runs through all of them."
SECTIONS = ["Before the first meeting", "The problem this book takes up", "Four questions to keep apart",
            "One operating model", "Managing agents is not managing people", "A year at one firm",
            "How to use the tools", "If you want to try it: the practice laboratory (optional)", "Monday, again"]
LAB = SECTIONS[7]
SOFTWARE_ALLOWED = {SECTIONS[1], SECTIONS[6], LAB}          # I-2, I-7 and the laboratory section (T-12)
SOFTWARE = re.compile(r"\b(python|code|coding|listings?|install\w*|software|programming|exercises?|simulat\w*|"
                      r"automated|repositor\w*|download\w*|scripts?)\b", re.I)

# The Preface v0.2 as approved (MAW-D129), embedded so that the check runs without the manuscript folder.
PREFACE = """# Preface

In *When People Need You Less*, I began with a question that I believe will define leadership in the age of artificial intelligence: when people no longer depend on their leaders for answers, what gives them a reason to follow?

That book examined what happens to leadership when knowledge becomes more widely accessible, judgment is exercised more independently, and the traditional dependence on managerial expertise begins to diminish. Its central argument was that leadership does not become less important as people become more capable. Rather, its nature changes.

But in writing that book, I encountered another question, one that deserved a book of its own.

What happens when the manager's workforce no longer consists entirely of people?

It is one thing to lead people whose capabilities have been extended by artificial intelligence. It is quite another to manage a team in which AI agents undertake work, exercise delegated authority, contribute to decisions, and become part of the organization's everyday operations.

The distinction matters. An agent can be given an objective, but it cannot answer for the result. It can perform work, but its performance does not tell us whether the people around it are becoming more effective. It can release time, but it cannot determine whether that time has been put to better use.

Those remain the responsibilities of management.

In these pages, we return to Kellbrook Partners, to Frances Arden and Hana Liu, and to a year-long engagement with a freight client. Their challenges are no longer confined to how people respond to a changing workplace. They must now decide what work to delegate to agents, what authority to grant them, how to evaluate their performance, how to respond when they get things wrong, and how to protect the development of the people whose work is being transformed.

Their experiences are fictional. The management problems they encounter are not.

The book is accompanied by practical tools and a working software laboratory, which the Introduction explains. No programming experience is needed to understand the book or to apply its principles.

Although this book continues the inquiry begun in *When People Need You Less*, it has been written to stand on its own. The earlier book asks what makes leadership meaningful when dependence diminishes. This one asks what makes management effective when the workforce itself changes.

Neither book assumes that greater adoption of artificial intelligence is in itself a measure of progress. What matters is whether an organization becomes better at accomplishing what it exists to do, while developing the people who carry its responsibilities.

The capabilities of agents will expand, and the boundaries between human and machine work will be redrawn many times. Yet the manager must still decide what should be done, who should do it and what counts as acceptable performance.

The agents will keep changing. The obligation to manage them well, and to answer for the result, will not.

*Uttaran Chakrabarti*  
December 2026
"""
PREFACE_SENTENCES = [
    "What happens when the manager's workforce no longer consists entirely of people?",
    "An agent can be given an objective, but it cannot answer for the result.",
    "It can perform work, but its performance does not tell us whether the people around it are becoming more "
    "effective.",
    "It can release time, but it cannot determine whether that time has been put to better use.",
    "Those remain the responsibilities of management.",
    "Their experiences are fictional. The management problems they encounter are not.",
    "No programming experience is needed to understand the book or to apply its principles.",
    "This one asks what makes management effective when the workforce itself changes.",
    "Neither book assumes that greater adoption of artificial intelligence is in itself a measure of progress.",
    "Yet the manager must still decide what should be done, who should do it and what counts as acceptable "
    "performance.",
    "The agents will keep changing. The obligation to manage them well, and to answer for the result, will not."]
APPROVED_MESSAGES = [
    "Saving time is not the same as creating value.",
    "A firm-wide view shows what the agents share.",
    "Switching an agent off is not retirement.",
    "A pilot succeeds when it ends in a decision the evidence supports.",
    "The work has changed, and the accountability has not."]


def prose_words(text):
    """Counted as for Chapters 9 to 15: excluding headings, tables, code, captions,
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


def section(heading):
    return INTRO.split(f"### {heading}\n")[1].split("\n### ")[0]


def printed_tools():
    out = {}
    for n, text in CH.items():
        tools = text.split("## Leadership Tool")[1].split("## Notes")[0]
        out[n] = re.findall(r"^### (?:Tool[^:]*: )?(.+)$", tools, re.M)
    return out


def bare(name):
    return name[4:] if name.startswith("The ") else name


def exempt_phrases():
    """INT-03 (T-07): tool names, chapter titles and terms no Introduction can avoid."""
    tools = [t for v in printed_tools().values() for t in v]
    titles = [CH[n].split("\n")[2][3:] for n in CH]
    unavoidable = ["Key Takeaways", "The Leadership Decision", "Discussion Questions", "Leadership Tools",
                   "Notes and References", "Writ & Ledger Books", "capability", "responsibility",
                   "delegated authority", "human accountability", "who answers for the result"]
    return sorted(set(tools + [bare(t) for t in tools] + titles + unavoidable), key=len, reverse=True)


def eight_grams(text, n=8):
    for phrase in exempt_phrases():
        text = re.sub(re.escape(phrase), " zzbreak ", text, flags=re.I)
    words = re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1) if "zzbreak" not in words[i:i + n]}


def sentences(text):
    return [s for s in re.split(r"(?<=[.?!])\s+|\n", text) if s.strip()]


class Introduction(unittest.TestCase):
    def test_structure(self):
        self.assertTrue(INTRO.startswith("# Introduction\n\n## Monday Morning, Again\n\n### Before the first meeting\n"))
        self.assertEqual(re.findall(r"^### (.+)$", INTRO, re.M), SECTIONS)
        self.assertEqual(re.findall(r"^## (.+)$", INTRO, re.M), ["Monday Morning, Again"])
        for apparatus in ("## Key Takeaways", "## The Leadership Decision", "## Discussion Questions",
                          "## Leadership Tools", "## Notes", "## References", "**Implementation"):
            self.assertNotIn(apparatus, INTRO, apparatus)
        self.assertNotIn("```", INTRO)
        self.assertNotIn("\n|", INTRO)

    def test_word_range(self):
        self.assertEqual(prose_words(INTRO), PROSE_WORDS_V02)
        self.assertTrue(2300 <= prose_words(INTRO) <= 2700)

    def test_no_dashes(self):
        for ch in ("\u2014", "\u2013"):
            self.assertNotIn(ch, INTRO)
        self.assertNotIn(" -- ", INTRO)
        self.assertNotIn(" - ", INTRO)

    def test_us_spelling(self):
        for uk in ("licence", "labelled", "cancelled", "organisation", "organise", "analyse", "favour", "programme",
                   "judgement", "behaviour", "colour", "centre", "modelled", "modelling", "recognise", "realise",
                   "whilst", "towards", "learnt", "travelled", "comes round"):
            self.assertNotIn(uk, INTRO.lower(), uk)

    def test_forbidden_phrases_and_agents_never_employees(self):
        self.assertNotIn("No choice is free", INTRO)
        self.assertIsNone(re.search(r"\bmentor", INTRO, re.I))
        self.assertIsNone(re.search(r"\b(staff|hires?|hired|fired|promoted?)\b", INTRO, re.I))
        self.assertIsNone(re.search(r"\bagents?\b[^.?!]*\b(is|are|as|become|becomes)\s+(an?\s+|our\s+|your\s+)?"
                                    r"(employees?|staff|colleagues?|hires?|team members?|coworkers?)\b", INTRO, re.I))
        # "employee" at most once, and only to deny it.
        found = [s for s in sentences(INTRO) if re.search(r"\bemployees?\b", s, re.I)]
        self.assertLessEqual(len(found), 1)
        for s in found:
            self.assertRegex(s, r"\b(None|not|never|no)\b")
        # "colleague" only for people.
        for s in sentences(INTRO):
            if re.search(r"\bcolleagues?\b", s, re.I):
                self.assertIn("technical colleagues", s)

    def test_central_message_once_verbatim(self):
        self.assertEqual(INTRO.count(MESSAGE), 1)
        self.assertEqual(INTRO.count("Decide what the agent may do"), 1)
        self.assertIn(MESSAGE, section("One operating model"))
        self.assertIn("If the model has to fit in two sentences, they are these. " + MESSAGE, INTRO)

    def test_dashboards_not_called_unreliable(self):
        """INT-01: the dashboard is right about what it counts; it is not the whole evidence."""
        opening = section("Before the first meeting")
        self.assertIn("Nothing on it is wrong. It counts what it was built to count", opening)
        self.assertIn("A good dashboard is part of that evidence. It is rarely all of it.", INTRO)
        for x in ("unreliable", "misleading", "cannot be trusted", "lie", "lies", "false picture"):
            self.assertIsNone(re.search(r"\b" + x + r"\b", INTRO, re.I), x)

    def test_the_four_distinctions(self):
        t = section("Four questions to keep apart")
        questions = ["What can the agent do?", "What has it been given to do?", "What may it do without asking?",
                     "who answers for the result?"]
        labels = ["capability", "responsibility", "delegated authority", "human accountability"]
        order = []
        for q, label in zip(questions, labels):
            self.assertEqual(t.count(q), 1, q)
            self.assertEqual(t.lower().count(label), 1, label)
            self.assertLess(t.index(q), t.lower().index(label), label)    # plain words first, label second
            order += [t.index(q), t.lower().index(label)]
        self.assertEqual(order, sorted(order))                             # Constitution order
        self.assertIn("It never passes to the agent.", t)
        self.assertIn("Chapter 1 is where the book starts to use the four, and Chapter 4 is where they are first "
                      "settled", t)
        # Seeded as plain questions in the opening before any label appears.
        opening = section("Before the first meeting").lower()
        for label in labels:
            self.assertNotIn(label, opening, label)
        for q in ("did it handle them well", "Was it meant to handle all of them", "Was it allowed to",
                  "who answers for it?"):
            self.assertIn(q, section("Before the first meeting"), q)

    def test_names(self):
        """T-05 with INT-03: the blueprint's four names plus Writ & Ledger Books and Python; every other
        capitalized word is a chapter, Part, tool, apparatus, calendar or ordinary word."""
        allowed = {"Kellbrook", "Partners", "Frances", "Arden", "Hana", "Liu", "Harrowmere", "Freight", "Writ",
                   "Ledger", "Books", "Python"}
        words = {"AI", "Again", "Agent", "Baseline", "Chapter", "Chapters", "Checklist", "Day", "Decision",
                 "Development", "Discussion", "Figure", "Four", "I", "Introduction", "Inventory", "January",
                 "Leadership", "Manager", "March", "Monday", "Morning", "November", "Onboarding", "Owner", "Pack",
                 "Part", "Plan", "Portfolio", "Protection", "Questions", "References", "Retirement", "Saturday",
                 "Scorecard", "Sheet", "Sunday", "Takeaways", "Test", "The", "Timing", "Tools", "Week", "Weeks"}
        caps = set()
        for s in re.split(r"(?<=[.?!:;])\s+|\n", INTRO):
            for tk in re.findall(r"[A-Za-z][A-Za-z']*", s)[1:]:
                if tk[0].isupper():
                    caps.add(tk[:-2] if tk.endswith("'s") else tk.rstrip("'"))
        self.assertEqual(caps - allowed - words, set())
        for full in ("Kellbrook Partners", "Frances Arden", "Hana Liu", "Harrowmere Freight", "Writ & Ledger Books"):
            self.assertIn(full, INTRO, full)
        for other in ("Teodor", "Corwin", "Edmund", "Pryor", "Maud", "Hartigan", "Julia", "Brandt", "Imre", "Anjali",
                      "Relay", "Gleaner", "Plumbline", "Scribe", "Callum", "Mereside", "Uttaran"):
            self.assertNotIn(other, INTRO, other)
        self.assertIsNone(re.search(r"\b(OpenAI|Anthropic|Microsoft|Google|Amazon|AWS|Salesforce|ChatGPT|Claude|"
                                    r"Copilot|Gemini|GitHub|GitLab|IBM|Meta)\b", INTRO))

    def test_software_terms_only_where_required(self):
        """T-12 as corrected by INT-03: software terms only in I-2, I-7 and the laboratory section."""
        for heading in SECTIONS:
            hits = SOFTWARE.findall(section(heading))
            if heading not in SOFTWARE_ALLOWED:
                self.assertEqual(hits, [], heading)
        self.assertIn(NO_CODE_NEEDED, section("The problem this book takes up"))
        self.assertIn("Most chapters also print short code listings. Each is optional", section("How to use the tools"))
        self.assertEqual([h for h in SECTIONS if SOFTWARE.search(section(h))],
                         ["The problem this book takes up", "How to use the tools", LAB])
        self.assertIn("Python", section(LAB))
        self.assertEqual(INTRO.count("Python"), 1)

    def test_no_eight_word_run_from_the_preface_or_chapter_1(self):
        """T-07 as corrected by INT-03."""
        mine = eight_grams(INTRO)
        for name, text in (("Preface", PREFACE), ("Chapter 1", CH[1])):
            shared = mine & eight_grams(text)
            self.assertEqual(shared, set(), (name, [" ".join(x) for x in shared]))
        for s in PREFACE_SENTENCES:
            self.assertNotIn(s, INTRO, s)
        self.assertNotIn("A manager cannot manage what she cannot see", INTRO)

    def test_no_eight_word_run_from_any_locked_chapter(self):
        mine = eight_grams(INTRO)
        for n, text in CH.items():
            shared = mine & eight_grams(text)
            self.assertEqual(shared, set(), (n, [" ".join(x) for x in shared]))
        for m in APPROVED_MESSAGES:
            self.assertNotIn(m, INTRO, m)
        self.assertNotIn("accountability has not", INTRO)        # reserved for the Closing

    def test_embedded_preface_matches_the_approved_file(self):
        path = ROOT.parents[1] / "artifacts" / "MAW_Preface_v0.2.md"
        if not path.exists():
            self.skipTest("Preface file not present outside the author's workspace")
        self.assertEqual(path.read_text(encoding="utf-8"), PREFACE)

    def test_stands_alone(self):
        """T-08: no mention of the author's other books."""
        for x in ("When People Need You Less", "Book 1", "first book", "earlier book", "previous book",
                  "my other books", "Uttaran"):
            self.assertNotIn(x, INTRO, x)

    def test_opening_scene(self):
        o = section("Before the first meeting")
        first = " ".join(sentences(o)[:3])
        self.assertTrue(o.strip().startswith("Imagine an ordinary Monday morning, before your first meeting."))
        self.assertIn("This Monday is an illustration.", o)
        self.assertIn("Its numbers are invented", o)
        self.assertGreaterEqual(len(re.findall(r"\byou(r)?\b", o, re.I)), 5)            # second person
        for x in ("Kellbrook", "Harrowmere", "Frances", "Hana", "freight", "logistic", "retail", "consult",
                  "depot", "inventory", "email", "six o'clock", "o'clock"):
            self.assertNotIn(x.lower(), o.lower(), x)
        for fig in ("200", "12"):
            self.assertIn(fig, o)
        self.assertIn("one recommendation", o)
        self.assertIn("someone on your team who has not yet seen them", o)          # the hidden handoff
        self.assertIn("a second agent, run by another department", o)               # the conflicting authority
        self.assertIn("neither agent can say who that person is", o)
        self.assertIn("how do you manage them so that, together, they deliver results?", o)

    def test_not_the_earlier_books_opening(self):
        """The echo is the title's "Again" only: no reuse of the earlier book's Tuesday scene."""
        for x in ("over the weekend", "7:40", "Tuesday", "Callum", "Relay", "Mereside", "already answered",
                  "crossed out", "no longer needed asking", "eleven questions", "notebook", "coffee", "the deck",
                  "dashboards could not", "led before she arrived", "reason to follow"):
            self.assertNotIn(x.lower(), INTRO.lower(), x)

    def test_numbers(self):
        """T-06: every numeral is an illustrative scene figure or a structural fact of the book."""
        scene = {"200", "12"}
        structure = {"1", "2", "4", "6", "11", "14", "15", "22", "23", "65", "90"}
        found = set(re.findall(r"\$?\d[\d,.]*\d|\$?\d", INTRO))
        self.assertEqual(found - scene - structure, set())
        self.assertNotIn("$", INTRO)
        self.assertIn("first ninety days of leading a team of her own", INTRO)
        self.assertIn("from Week 1 to Week 65", section(LAB))

    def test_tools_and_reading_paths(self):
        printed = printed_tools()
        every = [t for v in printed.values() for t in v]
        self.assertEqual(len(every), 23)
        self.assertEqual(len([t for n, v in printed.items() if n <= 14 for t in v]), 22)
        self.assertEqual(printed[15], ["The 90-Day Plan"])
        t = section("How to use the tools")
        self.assertIn("There are 23 tools in all: 22 across Chapters 1 to 14", t)
        self.assertIn("the 90-Day Plan in Chapter 15, which brings the other 22 together", t)
        self.assertIn("made to be used on paper or in a spreadsheet", t)
        named = ["Agent and Owner Inventory", "Portfolio and Retirement Checklist", "90-Day Plan",
                 "Agent Onboarding Checklist", "Manager's Test Pack", "Four-Part Scorecard", "Baseline Timing Sheet",
                 "Development Protection Plan"]
        bare_printed = {bare(x) for x in every}
        for x in named:
            self.assertIn(x, bare_printed, x)                                   # verbatim tool names
            self.assertIn(x, INTRO, x)
        self.assertIn("There are three ways to read the book.", t)
        for path in ("Reading straight through", "If you already have agents running", "If you are about to start "
                     "a pilot"):
            self.assertEqual(t.count(path), 1, path)
        for part in ("Key Takeaways", "The Leadership Decision", "Discussion Questions", "Leadership Tools",
                     "Notes and References"):
            self.assertIn(part, t, part)
        for n in CH:
            self.assertTrue(CH[n].split("## The Leadership Decision\n")[1].lstrip().startswith(
                "*Consider an alternative scenario.*"), n)

    def test_four_parts_as_questions(self):
        t = section("A year at one firm")
        firsts = ["The first part asks", "The second asks", "The third asks", "The fourth asks"]
        self.assertEqual([t.index(x) for x in firsts], sorted(t.index(x) for x in firsts))
        for title in ("Understanding Your New Workforce", "Managing Agents", "Managing Humans and Agents Together",
                      "Running the Agentic Organization", "Part I", "Part II", "Part III", "Part IV"):
            self.assertNotIn(title, INTRO, title)
        self.assertIn("The figure groups the practices by what they decide. The parts follow the order in which the "
                      "story needs them.", t)
        self.assertIn("Both firms and everyone in them are invented", t)
        self.assertNotIn("return", t)

    def test_messages_once(self):
        """T-17: the stopping expectation once; "one team" explained once."""
        self.assertEqual(INTRO.count("That decision can be to stop."), 1)
        self.assertEqual(INTRO.count("\"one team\""), 1)
        self.assertIn("That is what \"one team\" means here. The work of people and agents is planned, reviewed and "
                      "measured as one. The accountability is not shared with the agents.", INTRO)

    def test_managing_agents_is_prose(self):
        t = section("Managing agents is not managing people")
        self.assertNotIn("|", t)
        self.assertIn("They are analogies", t)
        self.assertIn("You are not developing its judgment.", t)
        self.assertIn("An approval lapses when the authority it approved changes.", t)
        self.assertIn("Familiarity is not evidence", t)

    def test_laboratory_section(self):
        """INT-04 and B3: optional, skippable, Option A, numbers versus teaching diagrams, Chapter 11."""
        t = section(LAB)
        self.assertTrue(LAB.endswith("(optional)"))
        self.assertTrue(t.strip().startswith("You can skip this section and lose nothing the book needs."))
        self.assertEqual(INTRO.count(OPTION_A), 1)
        self.assertIn(OPTION_A, t)
        self.assertNotIn("free of charge", INTRO)                             # Option B is not printed
        self.assertIsNone(re.search(r"https?://|www\.|\.com\b|\.org\b|\[address\]|version \[", INTRO))
        self.assertIn("The numbers in the story are produced by the laboratory and checked by automated tests", t)
        self.assertIn("are teaching diagrams", t)
        self.assertIn("The laboratory does not produce them.", t)
        self.assertNotIn("every figure", INTRO.lower())
        self.assertIn("Fourteen chapters have an exercise. Chapter 11 deliberately has none", t)
        self.assertIn("it is as practical as any tool in the book", t)
        self.assertIn("no AI account, no subscription and no internet connection", t)
        self.assertIn("It is not production software, and it does not monitor real agents.", t)
        exercises = sorted(p.name for p in (ROOT / "exercises").glob("ch*.py"))
        self.assertEqual(len(exercises), 14)
        self.assertFalse([p for p in exercises if p.startswith("ch11")])
        for n in CH:
            self.assertIn("### In the practice laboratory", CH[n], n)

    def test_figure_callout_and_placeholder(self):
        t = section("One operating model")
        self.assertEqual(INTRO.count(CALLOUT), 1)
        paras = [p for p in t.split("\n\n") if p.strip()]
        self.assertTrue(paras[0].rstrip().endswith(CALLOUT))
        self.assertTrue(paras[1].startswith("*Figure I.1 (placeholder; built after the Introduction prose locks). "
                                            "The management operating model"))
        self.assertTrue(paras[1].rstrip().endswith("*"))
        self.assertEqual(INTRO.count("*Figure I.1 (placeholder"), 1)
        for x in ("Delegation asks what work goes where", "Authority asks what each agent may do",
                  "Performance asks how well it is working", "Outcomes ask what value is created",
                  "At the center sits human development", "Under all of it runs human accountability",
                  "When something changes or goes wrong, the loop turns back on itself"):
            self.assertIn(x, paras[0], x)

    def test_t11_figure_i1(self):
        """T-11 (INT-02, INT-03, INTRO-03): Figure I.1 as built. Its labels come from this Introduction as it stands,
        no Part is named, no number appears in the artwork, substantive type is at least 8.5 pt and the palette is
        black and three grays, the accountability band runs under all four functions, and both return paths, review
        of authority and the change-and-incident path, are drawn and labeled. The full geometric check is
        tmp/maw_figures/check_fig_I1.py."""
        import json
        fig = ROOT.parents[1] / "artifacts" / "MAW_Figure_I.1_v0.1"
        if not (fig / "fig_I.1.json").exists():
            self.skipTest("Figure I.1 not present outside the author's workspace")
        spec = json.loads((fig / "fig_I.1.json").read_text(encoding="utf-8"))
        svg = (fig / (spec["file_base"] + ".svg")).read_text(encoding="utf-8")
        texts, sizes = [], []
        for g in re.findall(r'<g id="text_\d+">(.*?)</g>', svg, flags=re.S):
            texts.append(" ".join(re.findall(r"<text[^>]*>(.*?)</text>", g, flags=re.S)).replace("&apos;", "'"))
            sizes.append(float(re.findall(r"font-size: ([\d.]+)px", g)[0]))
        shown = {l["id"]: " ".join(l["shown"].split()) for l in spec["labels"]}
        self.assertEqual(sorted(texts), sorted(shown.values()))                 # every text is a spec label
        for l in spec["labels"]:
            for s in l["sources"]:
                if s["file"].endswith("intro.md"):
                    self.assertIn(s["quote"], INTRO, l["id"])                    # sourced in the Introduction now
        for heading in ("Delegation", "Authority", "Performance", "Outcomes", "Human development",
                        "Human accountability"):
            self.assertIn(heading, texts)
            self.assertIn(heading.lower(), section("One operating model").lower())
        self.assertIn("Review authority", texts)
        self.assertIn("Change or incident", texts)
        self.assertEqual(shown["change"], "Reassess authority; restrict where necessary; restore on evidence")
        self.assertIn("restores it only when the evidence supports doing so", section("One operating model"))
        self.assertIn("A named person answers for every result.", texts)
        joined = " ".join(texts) + " " + spec["caption"]
        self.assertIsNone(re.search(r"\bParts?\b|Understanding Your New Workforce|Running the Agentic Organization",
                                    joined))
        self.assertIsNone(re.search(r"\d", " ".join(texts)))                    # no number in the artwork
        self.assertIsNone(re.search(r"at once|immediately", joined, re.I))
        for ch in ("\u2014", "\u2013"):
            self.assertNotIn(ch, joined)
        for t, z in zip(texts, sizes):
            self.assertGreaterEqual(z, 7.5 if t.startswith("Teaching diagram") else 8.5, t)
        self.assertEqual(len([t for t in texts if t.startswith("Teaching diagram")]), 1)
        colors = {c.lower() for c in re.findall(r"(?:fill|stroke): (#[0-9A-Fa-f]{6})", svg)}
        self.assertLessEqual(colors, {"#000000", "#555555", "#9e9e9e", "#e3e3e3", "#ffffff"})
        self.assertEqual(set(re.findall(r"font-family: '([^']+)'", svg)), {"Liberation Sans"})
        self.assertRegex(svg, r'<svg[^>]*width="324pt"')
        band = spec["structure"]["accountability"]["band_in"]
        self.assertGreaterEqual(band[2], 4.3)                                    # runs under both columns
        self.assertEqual([p["id"] for p in spec["structure"]["return_paths"]], ["review", "change"])
        self.assertTrue(all(p["from"] == "Performance" and p["to"] == "Authority"
                            for p in spec["structure"]["return_paths"]))
        self.assertGreater(svg.count("stroke-dasharray: 3,2"), 2)                # the dashed return shafts
        self.assertTrue(spec["caption"].startswith("Figure I.1  " + spec["title"] + ". "))

    def test_word_edition(self):
        docx = MANUSCRIPT / "intro.docx"
        if not docx.exists():
            self.skipTest("intro.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(MANUSCRIPT / "ch15.docx") as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
            document = a.read("word/document.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Introduction v1.0, locked, not for circulation", header)
        self.assertNotIn("draft", header)
        text = "".join(re.findall(r'<w:t xml:space="preserve">([^<]*)</w:t>', document))
        self.assertIn(MESSAGE, text)
        self.assertIn("Writ &amp; Ledger Books website" if "&amp;" in text else "Writ & Ledger Books website", text)
        self.assertIn('<w:pStyle w:val="ChapTitle"/>', document)
        self.assertEqual(document.count('<w:pStyle w:val="Heading3"/>'), len(SECTIONS))
        self.assertEqual(document.count('<w:pStyle w:val="Note"/>'), 1)

    def test_locked_fingerprints_unchanged(self):
        """T-16: the 30 current fingerprints in LOCKS.md (Chapters 1 to 8 v1.0.2, 9 to 12 Part III v1.0.1,
        13 to 15 Part IV) match the files."""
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


PROSE_WORDS_V02 = 2410  # Introduction v0.2 (INTRO-01 to INTRO-05)


class IntroductionV02Corrections(unittest.TestCase):
    """INTRO-01 to INTRO-05 (author review of v0.1, MAW-D140)."""

    def test_corrections_present_once(self):
        for x in ("Imagine an ordinary Monday morning, before your first meeting.",
                  "flagged the proposed waiver as inconsistent with the pricing policy.",
                  "the manager reassesses authority, restricts it where necessary, and restores it only when the evidence supports doing so.",
                  "The story begins with one engagement at Kellbrook Partners and follows its management decisions through a year of change, before accompanying Hana Liu into the first ninety days of leading a team of her own.",
                  "The next Monday will come soon enough. The question is whether the manager will be ready for it."):
            self.assertEqual(INTRO.count(x), 1, x)

    def test_old_wording_gone(self):
        for x in ("Consider a Monday morning", "as a breach of the pricing policy", "narrowed at once",
                  "Chapter 1 begins on a Monday too", "What follows is an illustration"):
            self.assertNotIn(x, INTRO, x)

    def test_ends_on_the_transition(self):
        self.assertTrue(INTRO.rstrip().endswith("The question is whether the manager will be ready for it."))

    def test_illustration_note_follows_the_scene(self):
        o = section("Before the first meeting")
        self.assertLess(o.index("without an owner."), o.index("This Monday is an illustration."))
