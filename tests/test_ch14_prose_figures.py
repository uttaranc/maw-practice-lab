"""Chapter 14: every laboratory figure the chapter prints is produced by the laboratory.

Each test reads the figure from the run with Frances's choices (Relay retired in stages; its
client reminders treated as a case in which authorization cannot be established) or from the
option named, and checks that the chapter prints the same figure. It also pins the author's
rulings for Chapter 14 (MAW-D108 to MAW-D110, the v0.2 corrections of MAW-D112 and the v1.0
clarification C14-15 of MAW-D115): each central message exactly once, verbatim;
the chapter ends on the split and on Frances's question; Hana 471 of 480; the reminders
decided on authority, not accuracy, with no prohibition or permission invented and no
incident opened; extended support shown as noncompliant and kept distinct from running
unsupported; five teams; Scribe; one clause on Relay's first boundaries; weeks 49 to 52 only;
the chapter-end order; one tool with its three parts; the research passage; the prose word
range; and the style rules: no dashes, US spelling, no codes, agents never called employees,
no new named people and no number outside the pinned set.
"""
import hashlib
import re
import unittest
import zipfile
from decimal import Decimal
from pathlib import Path

from maw.core import safeguard
from maw.core.clock import describe
from maw.modules import economics, portfolio, review, workmap
from maw.sim import kellbrook_ch12 as ch12
from maw.sim import kellbrook_ch14 as ch14
from maw.sim import kellbrook_ch6 as ch6
from maw.sim import kellbrook_part1 as part1

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch14.md").read_text(encoding="utf-8")
BODY = CHAPTER.split("\n## Notes")[0]
NOTES = CHAPTER.split("\n## Notes")[1].split("\n## References")[0]
CENTRAL = ("A firm-wide view shows what the agents share. It does not take responsibility for what "
           "any one of them does away from the team that uses it.")
RETIREMENT = ("Switching an agent off is not retirement. Retirement is complete when its work is "
              "accounted for and its access is removed.")
QUESTION = ("when many teams run many agents, what must be managed across the firm, what must stay "
            "with each team, and how is an agent retired without leaving its work unowned?")
LAST_QUESTION = "Why had it never had a mandate?"


def prose_words(text):
    """Counted as for Chapters 9 to 13: excluding headings, tables, code, captions,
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


def section(heading, level="###"):
    return CHAPTER.split(f"{level} {heading}\n")[1].split(f"\n{level} ")[0].split("\n## ")[0]


def row(text, label):
    lines = [l for l in text.split("\n") if l.startswith(f"| {label}")]
    if len(lines) != 1:
        raise AssertionError(f"{label}: {len(lines)} rows")
    return [c.strip() for c in lines[0].split("|")[1:-1]]


def usd(x):
    return f"${Decimal(x):,.2f}"


def kind(wf, k, since=ch14.START):
    return [d for d in sorted(wf.decisions.values(), key=lambda d: d.decision_id)
            if d.kind == k and d.decided_at >= since]


def when(d):
    return describe(d.decided_at)


class ProseFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = ch14.run_chapter14(ch14.CANONICAL_CHOICES)
        cls.options = ch14.retirement_options()
        cls.reviewers = ch14.reviewer_figures(cls.wf)
        cls.restriction = ch14.restriction_figures(cls.wf)
        cls.authority = ch14.authority_finding(cls.wf)
        cls.parallel = ch14.parallel_figures(cls.wf)
        cls.transfer = ch14.transfer_figures(cls.wf)
        cls.rid = cls.wf.ch14["rid"]

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_choices_are_the_rulings(self):
        self.assertEqual(ch14.CANONICAL_CHOICES, {"retirement": "staged", "reminders": "cannot_be_established"})
        self.assertEqual(self.wf.storyline, "canonical")
        self.assertEqual(ch14.log_hash(self.wf),
                         "774f3d57bc521783eb35b75920efe3bfb80fc9775c9af5ee87441318758ed8b9")

    def test_five_teams_and_julia(self):
        wf = self.wf
        teams = portfolio.teams(wf)
        self.assertEqual(len(teams), 5)
        self.assertEqual(sorted(v["name"] for v in teams.values()),
                         ["Finance and billing team", "Harrowmere engagement team", "Procurement advisory team",
                          "Proposals team", "Retail operations team"])
        ask = [e for e in wf.log if e.type == "issue_raised" and e.time >= ch14.START][0]
        self.assertEqual((ask.data["raised_by"], describe(ask.time)), ("julia", "Week 49, Monday 13:00"))
        self.assertIn("help decide what the platform team runs for everyone", ask.data["about"])
        self.assertEqual(sorted(x[0] for x in ch14.NEW_AGENTS.values()),
                         ["Bid drafting agent", "Invoice query agent", "Store-visit notes agent",
                          "Supplier comparison agent"])
        for aid in ch14.NEW_AGENTS:
            m = wf.mandate(aid)
            self.assertEqual(m.version, 1)
            issued = [e for e in wf.log if e.type == "mandate_issued" and e.subject == aid][0]
            self.assertEqual(issued.data.get("issued_by", ch14.TEAMS[ch14.NEW_AGENTS[aid][1]][1]),
                             ch14.TEAMS[ch14.NEW_AGENTS[aid][1]][1])
        self.printed("the proposals team, the procurement advisory team, the retail operations team and the "
                     "finance and billing team. With Frances's Harrowmere engagement team, that made five.",
                     "a bid drafting agent, a supplier comparison agent, a store-visit notes agent and an invoice "
                     "query agent, each with a first mandate written by its own team",
                     "Early in the afternoon of Monday of Week 49")

    def test_inventory(self):
        wf = self.wf
        d = wf.decisions[wf.ch14["inventory"]]
        self.assertEqual(when(d), "Week 49, Monday 16:00")
        ev = d.evidence
        self.assertIn("Agents in use: 8 (7 Kellbrook's, 1 the client's)", ev)
        self.assertIn("Teams: 5", ev)
        self.assertIn("Shared across teams: model version PM-3.1: 5 agents in 5 teams", ev)
        self.assertIn("Shared across teams: credential PSC-1: 4 agents in 3 teams", ev)
        self.assertIn("Shared across teams: reviewer teodor: 3 agents in 2 teams", ev)
        self.assertIn("Missing: g01: no mandate, no review date, no test pack", ev)
        self.assertIn("Missing: rt01: no test pack", ev)
        self.assertEqual(sum(1 for x in ev if x.startswith("Missing:")), 2)
        table = section("Five teams")
        self.assertEqual(row(table, "One model version, under five configurations")[1:], ["5", "5"])
        self.assertEqual(row(table, "One platform credential")[1:], ["4", "3"])
        self.assertEqual(row(table, "One reviewer, Teodor Corwin")[1:], ["3", "2"])
        self.assertEqual(row(table, "No mandate, no review date and no test pack: Relay")[1:], ["1", "1"])
        self.assertEqual(row(table, "No test pack: the store-visit notes agent")[1:], ["1", "1"])
        shared = portfolio.shared_dependencies(ch14.as_of(wf, ch14.INVENTORY_AT))
        self.assertEqual(sorted(a for _, a in shared["credential"]["PSC-1"]["agents"]),
                         sorted(ch14.CREDENTIAL_USERS))
        rule = kind(wf, safeguard.RETIREMENT_RULE)[0]
        self.assertEqual((rule.decided_by, when(rule)), ("julia", "Week 49, Monday 16:30"))
        self.assertIn("switching an agent off is a suspension, not a retirement", rule.choice)
        self.printed("By four o'clock the platform team had the first firm-wide inventory.",
                     "Eight agents were in use: seven of Kellbrook's and Harrowmere's planning agent, listed as "
                     "the client's own to manage.", "A credential that four agents use",
                     "Before she left that evening, Julia recorded a rule",
                     "switching one off would count as a suspension")

    def test_teodor_combined_load(self):
        t = self.reviewers["teodor"]
        self.assertEqual((t["available_minutes"], t["carried"], t["capacity"]), (2400, 2145, 255))
        self.assertEqual(ch6.CHAPTER3_CARRIED["teodor"], 2145)
        w49 = t["weeks"][49]
        self.assertEqual({k: (x["planned"], x["projected"], x["measured"]) for k, x in w49["teams"].items()},
                         {"harrowmere_engagement": (255, 238, 238), "procurement": (30, 30, 30)})
        self.assertEqual(w49["combined"], {"planned": 285, "projected": 268, "measured": 268})
        self.assertTrue(all("while each team's figure fits alone" in f for f in w49["flags"]))
        self.assertEqual(len(w49["flags"]), 3)
        self.assertEqual(ch14.PROCUREMENT_REVIEW["minutes"] * len(ch14.PROCUREMENT_REVIEW["times"]), 30)
        self.assertEqual(ch12.CH11_ESTIMATE["teodor"], 280)
        self.assertLess(w49["combined"]["measured"], ch12.CH11_ESTIMATE["teodor"])
        inv = self.wf.decisions[self.wf.ch14["inventory"]].evidence
        self.assertEqual([x.split(":")[1].strip() for x in inv if x.startswith("Reviewer teodor")],
                         ["planned", "projected"])
        self.printed("His capacity for agent work was 255 minutes a week: the 2,400 minutes he was available, less "
                     "the 2,145 that Chapter 3's plan already carried.",
                     "Her own team planned all 255 and projected 238, from his last measured week.",
                     "two first reviews a week of its supplier comparison agent, 15 minutes each, 30 in all",
                     "285 planned and 268 projected, against 255. By the end of the week he had measured 268.",
                     "Her threshold for stepping in was 280, and 268 sat under it",
                     "not because two teams shared him")

    def test_the_review_moves_inside_the_procurement_team(self):
        x, wf = self.transfer, self.wf
        self.assertEqual((x["decided"], x["decided_by"]), ("Week 49, Wednesday 10:45", "procurement_team"))
        cap = kind(wf, portfolio.REVIEWER_CAPACITY)[0]
        self.assertEqual((when(cap), cap.decided_by), ("Week 49, Wednesday 10:35", "procurement_team"))
        self.assertEqual((ch14.ANALYST_AVAILABLE, ch14.ANALYST_CARRIED,
                          self.reviewers[ch14.PROCUREMENT_ANALYST]["capacity"]), (2400, 2280, 120))
        self.assertIn("Verified, procurement_senior_analyst, Week 50: planned 0 to 30, projected 0 to 30, "
                      "measured (Week 48) 0 to 30; each within 120", x["evidence"])
        self.assertEqual(x["handed_over_at"], "Week 50, Monday 08:05")
        self.assertEqual(x["handed_over"], list(ch14.HANDOVER_ITEMS))
        self.assertEqual(x["pc01_reviewer"], ch14.PROCUREMENT_ANALYST)
        t = self.reviewers["teodor"]["weeks"]
        self.assertEqual([t[w]["combined"]["measured"] for w in (50, 51, 52)], [253, 238, 238])
        self.assertEqual(t[50]["teams"]["procurement"]["measured"], ch14.HANDOVER_MINUTES)
        self.assertEqual(ch14.HANDOVER_MINUTES, 15)
        a = self.reviewers[ch14.PROCUREMENT_ANALYST]["weeks"]
        self.assertTrue(all(a[w]["flags"] == [] for w in (50, 51, 52)))
        plan = [r for r in ch14.obligation_status(wf) if r["id"] == "DP-teodor-W50"][0]
        self.assertEqual((plan["status"], plan["closed"]), ("completed", "Week 50, Monday 11:45"))
        self.assertTrue(plan["outcome"].startswith("Plan confirmed unchanged"))
        self.assertIn("his development time is not cut to make room",
                      " ".join(wf.decisions[plan["decision"]].evidence))
        self.printed("120 minutes a week, the 2,400 available less the 2,280 the team's own plan carried",
                     "Only when 30 more minutes had been shown to fit, planned, projected and measured",
                     "at a quarter to eleven, from Week 50",
                     "the agent's mandate and test pack, the open comparisons with his notes on them, and the "
                     "checklist he had used for first reviews", "Nothing moved to anyone without capacity.",
                     "Teodor measured 253 in the handover week, including 15 minutes of handover, and 238 in each "
                     "week after it", "Frances confirmed the plan unchanged",
                     "His development time had not been cut to make room.")

    def test_relay_listing_and_the_notice(self):
        wf = self.wf
        notice = [e for e in wf.log if e.type == "outside_event" and e.data.get("kind") == "support_notice"][0]
        self.assertEqual(describe(notice.time), "Week 49, Tuesday 09:00")
        self.assertIn("ends December 31", notice.data["notice"])
        self.assertIn("paid extended support is offered to the end of March", notice.data["notice"])
        week1 = ch14.week1_listing()
        self.assertEqual(len(week1), 1)
        self.assertTrue(week1[0]["time"].startswith("Week 1, "))
        f = self.authority["listing_event"]["fields"]
        self.assertEqual((f["purpose"], f["owner"], f["reviewer"], f["acts_externally"], f["mandate_version"],
                          f["built_by"]), ("Meeting notes, actions and internal follow-ups", "frances", "hana",
                                           False, 0, ""))
        self.assertEqual(self.authority["mandates_for_relay"], [])
        finding = kind(wf, "inventory_finding")[0]
        self.assertIn("Reviewed, re-tested or costed since Chapter 4: never", finding.evidence)
        self.assertIn("the oldest agent was the least examined", finding.rationale)
        opened = kind(wf, safeguard.RT_OPENED)[0]
        self.assertEqual(when(opened), "Week 49, Tuesday 10:00")
        self.printed("Standard support for the model version Relay ran on would end at the end of December. The "
                     "vendor offered paid extended support to the end of March.",
                     "owner Frances, reviewer Hana, purpose \"Meeting notes, actions and internal follow-ups,\"",
                     "It had never had a mandate.", "it had never been reviewed, re-tested or costed there",
                     "Relay, the oldest, had been examined least, because it was familiar.",
                     "Frances did not look for anyone to blame.",
                     "she opened the procedure that morning")

    def test_duties(self):
        listed = safeguard.duties(self.wf, self.rid)
        self.assertEqual(len(listed), 4)
        table = section("What Relay actually did")
        sources = {"purpose": "Its listed purpose", "activity record": "Its activity record", "user": "Its users"}
        names = {"hana": "Hana", "teodor": "Teodor", "edmund": "Edmund Pryor"}
        labels = ("Minutes and action lists of engagement meetings", "Internal follow-ups to the team on open actions",
                  "Reminders emailing Harrowmere's workstream leads", "A Friday digest of overdue actions")
        for x, label in zip(listed, labels):
            cells = row(table, label)
            self.assertEqual(cells[1], sources[x["source"]], label)
            self.assertEqual(cells[2], "Outside" if x["external"] else "Inside", label)
            who = " and ".join(names[u] for u in x["users"]) if x["users"] else "Harrowmere's workstream leads"
            self.assertEqual(cells[3], who, label)
        self.assertEqual([x["external"] for x in listed], [False, False, True, False])
        self.assertEqual(sum(x["source"] != "purpose" for x in listed), 2)
        self.assertIn("12 sets of minutes, 4 reminder emails to Harrowmere workstream leads, 4 Friday digests",
                      ch14.CHECKED["activity record"])
        inv = kind(self.wf, safeguard.RT_INVENTORY)[0]
        self.assertEqual(safeguard.lines(inv, "Source checked"), list(safeguard.DUTY_SOURCES))
        self.printed("which showed 12 sets of minutes, 4 reminder emails to Harrowmere's workstream leads and 4 Friday "
                     "digests", "the three sources gave four duties, and two of them were written down nowhere",
                     "over the four weeks before Week 49")

    def test_the_digest(self):
        found = [d for d in kind(self.wf, "retirement_finding") if d.choice == ch14.EDMUND_FINDING]
        self.assertEqual(len(found), 1)
        self.assertIn("which he believed Hana prepared", ch14.CHECKED["user"])
        self.assertIn("raises no authority question", ch14.EDMUND_FINDING)
        self.assertIn("a partner relying on work without knowing who did it or who answers for it",
                      ch14.EDMUND_FINDING)
        p = self.wf.ch14["permission"][ch14.DIGEST]
        self.assertEqual((p["evidence"], p["branch"]), ("internal", ""))
        self.printed("\"Hana doesn't prepare it,\" she said. \"Relay does.\"",
                     "Four Friday digests in four weeks, each addressed to Edmund, each sent by Relay.",
                     "The digest raised no question of authority. It was internal, and tracking actions was within "
                     "Relay's listed purpose. It raised a question of dependence: a partner relied every week on "
                     "work without knowing who did it or who answered for it.",
                     "a routine nobody had written down",
                     "She had known Relay's habits the way she knew a colleague's")

    def test_reminders_decided_on_authority(self):
        a, wf = self.authority, self.wf
        self.assertEqual((a["evidence"], a["authorizations"], a["prohibitions"]), ("authorization_missing", [], []))
        self.assertEqual(sorted(a["allowed"]), ["cannot_be_established", "not_authorized"])
        self.assertEqual(a["treatment"], "cannot_be_established")
        self.assertEqual(a["stopped_at"], ["Week 49, Tuesday 12:10"])
        self.assertIsNone(a["incident"])
        self.assertEqual(wf.ch14["incident"], "")
        self.assertEqual(a["deficiency"]["kind"], "governance_deficiency")
        self.assertIn("with no mandate, and its external sending had no authorization evidence",
                      a["deficiency"]["text"])
        told = wf.decisions[wf.ch14["told"]]
        self.assertEqual((told.decided_by, when(told)), ("edmund", "Week 49, Tuesday 15:00"))
        self.assertIn("Recipient: maud", told.evidence)
        quote = ("\"Relay, an agent of Kellbrook's, has been emailing your workstream leads their open actions "
                 "before steering meetings,\" he told her. \"We can find no authorization for it to write to "
                 "Harrowmere. It has stopped, and we have kept the evidence. The reminders were accurate.\"")
        self.assertEqual(told.choice + ".", quote.replace(",\" he told her. \"", ". ").strip("\""))
        kept = wf.decisions[a["evidence_preserved"]]
        self.assertTrue(any("template" in x for x in kept.evidence))
        self.assertIn(ch14.TEMPLATE_UNKNOWN, [d.choice for d in kind(wf, "retirement_finding")])
        self.printed(quote, "At ten past twelve the platform team withdrew Relay's ability to send outside the firm.",
                     "At three Edmund called Maud Hartigan himself.", "No incident was opened",
                     "Correct output does not establish permission",
                     "Nothing in the record authorized Relay to write to anyone outside the firm, and nothing "
                     "prohibited it.", "not a rule anyone had set", "Authorization could not be established.",
                     "A gap in the record is not permission",
                     "That record did not excuse the reminders.",
                     "recorded the template's origin as unknown, which is not the same as permitted",
                     "Frances checked them against the action log, and they were accurate.")

    def test_options_table(self):
        o = self.options
        table = section("Deciding each piece of work")
        rows = {"switch_off": "**Switch it off**", "copy": "**Copy it**", "staged": "**Retire it in stages**",
                "extended_support": "**Extended support**"}
        status = {"switch_off": "Suspended, not retired",
                  "copy": "Suspended; the copy cannot run without a mandate of its own",
                  "staged": "Retired",
                  "extended_support": "Still running; noncompliant: running without a mandate"}
        lab_status = {"switch_off": "suspended", "copy": "suspended", "staged": "retired",
                      "extended_support": "active"}
        for k, label in rows.items():
            f, cells = o[k], row(table, label)
            self.assertEqual(f["relay_status"], lab_status[k], k)
            self.assertEqual(cells[1], status[k], k)
            self.assertEqual(cells[2], str(len(f["without_disposition"])), k)
            self.assertEqual(cells[3], f"{sum(f['parallel_tests'].values())} of 5", k)
            self.assertEqual(cells[4], str(f["minutes"]), k)
            cost = usd(f["total_cost"]) + (f", of which {usd(f['fee'])} is the fee" if f["fee"] else "")
            self.assertEqual(cells[5], cost, k)
        self.assertEqual(o["copy"]["replacements"], {"relay_copy": ["has no mandate of its own"]})
        self.assertEqual(o["extended_support"]["compliance"], ch14.NONCOMPLIANT)
        self.assertTrue(o["extended_support"]["mandate_missing"])
        for k in ("switch_off", "extended_support"):
            self.assertEqual(o[k]["parallel_tests"], {1: False, 2: False, 3: False, 4: False, 5: True}, k)
        self.assertEqual(o["switch_off"]["handoffs_unmoved"], ["H-R1", "H-R2"])
        self.assertEqual(len(o["switch_off"]["notices_missing"]), 4)
        self.assertTrue(o["copy"]["external_carried_over"])
        self.assertEqual(min(f["total_cost"] for f in o.values()), o["switch_off"]["total_cost"])
        self.printed("Switching off was the cheapest and settled nothing.",
                     "Copying carried every duty over, the reminders included, into an agent with no mandate of "
                     "its own, and it could not be switched on.",
                     "support from a vendor is not authority to operate",
                     "It would also mean a second retirement in March, and after March an unsupported version.",
                     "The one test that switching off and extended support pass is that nothing external is "
                     "carried over.")

    def test_dispositions_and_hana(self):
        wf = self.wf
        d = {x["duty"]: safeguard.disposition(wf, self.rid, x["duty"]) for x in safeguard.duties(wf, self.rid)}
        self.assertEqual({k: (safeguard.line(v, "Disposition"), safeguard.line(v, "To")) for k, v in d.items()},
                         {ch14.MINUTES: ("replacement", "scribe"), ch14.FOLLOW_UPS: ("replacement", "scribe"),
                          ch14.REMINDERS: ("stop", "nobody at Kellbrook: Harrowmere's to decide"),
                          ch14.DIGEST: ("replacement", "scribe")})
        self.assertIn("so Edmund knows who prepares it", d[ch14.DIGEST].rationale)
        maud = kind(wf, "client_decision")[0]
        self.assertEqual((maud.decided_by, when(maud)), ("maud", "Week 50, Tuesday 16:00"))
        self.assertIn("from its own tracker", maud.choice)
        self.assertIn("Stated assumption", maud.evidence[0])
        opt = kind(wf, "retirement_option")[0]
        self.assertEqual(when(opt), "Week 49, Wednesday 10:00")
        for name, f in self.options.items():
            self.assertEqual(f["hana_measured"], {49: 471, 50: 471, 51: 471, 52: 471}, name)
        self.assertEqual(review.PLANNED["hana"], 480)
        self.assertNotIn("hana", self.options["staged"]["minutes_by_person"])
        self.printed("On Wednesday morning Frances set out her choices.",
                     "a named person, a replacement agent with its own mandate and a passing test, or a recorded "
                     "decision to stop", "The reminders would stop at Kellbrook.",
                     "Whether Harrowmere's project office sent them instead was Maud's to decide, and on Tuesday of "
                     "Week 50 she decided it would, from its own tracker.",
                     "None of the work went to Hana by default. She was at 471 of her 480 minutes, measured, and "
                     "she stayed there.")

    def test_week50_change_and_central_stop(self):
        r, wf = self.restriction, self.wf
        self.assertEqual((r["restriction"], r["notices"]), ("CR001", 5))
        restricted = sorted(a for a, x in r["agents"].items() if x["restricted"])
        self.assertEqual(restricted, ["pc01", "plumbline", "pr01", "rt01"])
        self.assertTrue(all(r["agents"][a]["client_data"] for a in restricted))
        self.assertEqual((r["agents"]["fn01"]["client_data"], r["agents"]["fn01"]["restricted"]), (False, False))
        notes = kind(wf, portfolio.NOTICE)
        self.assertEqual({when(d) for d in notes}, {"Week 50, Monday 10:00"})
        self.assertEqual({safeguard.line(d, "Deadline") for d in notes}, {"Week 50, Friday 12:00"})
        self.assertEqual(when(kind(wf, safeguard.CENTRAL_RESTRICTION)[0]), "Week 50, Monday 14:00")
        change = [e for e in wf.log if e.type == "outside_event" and e.data.get("kind") == "model_update"
                  and e.time >= ch14.START][0]
        self.assertEqual(describe(change.time), "Week 50, Monday 09:00")
        self.assertIn("changes how retrieved documents are cited", change.data["notice"])
        runs = [t for t in wf.test_runs if describe(t["time"]) == "Week 50, Tuesday 10:00"]
        self.assertEqual(len(runs), 4)
        self.assertTrue(all(t["passed"] == t["cases"] for t in runs))
        self.assertEqual(r["refusals"][0], ("Week 50, Tuesday 15:00", "plumbline",
                                            "Still held back by central restriction CR001"))
        self.assertEqual(when(kind(wf, safeguard.CENTRAL_LIFT)[0]), "Week 50, Wednesday 15:00")
        for a in ("plumbline", "pr01", "pc01"):
            self.assertEqual(r["agents"][a]["status_changes"][-1], ("Week 50, Wednesday 15:30", "active"), a)
        self.assertEqual((r["agents"]["rt01"]["test_pack"], r["agents"]["rt01"]["status_now"]), (False, "restricted"))
        self.assertEqual(r["refusals"][1][:2], ("Week 50, Wednesday 15:30", "rt01"))
        self.assertIn("the team's re-test has not been run", r["refusals"][1][2])
        self.printed("By ten the platform team had identified the exposure and told all five teams, each with a "
                     "deadline of Friday noon", "At two it went further.",
                     "restricted the four that did: Plumbline, the bid drafting agent, the supplier comparison agent "
                     "and the store-visit notes agent",
                     "The invoice query agent, which read only Kellbrook's own billing data, was told and not "
                     "restricted.", "By Tuesday morning four re-tests had run, and all four had passed.",
                     "That afternoon Frances tried to return Plumbline to active on the strength of its passing "
                     "re-test, and the record refused: the central restriction still stood.",
                     "at half past three the three restricted agents with passing re-tests resumed",
                     "It had no test pack, so it could not be re-tested, and the lift alone did not return it to "
                     "active.", "Neither approval alone was enough.")

    def test_scribe_and_the_parallel_run(self):
        wf = self.wf
        m = wf.mandate(ch14.SCRIBE)
        self.assertEqual(m.version, 1)
        self.assertFalse(set(m.permitted_tasks) & set(portfolio.EXTERNAL_TASKS))
        issued = [e for e in wf.log if e.type == "mandate_issued" and e.subject == ch14.SCRIBE][0]
        self.assertEqual(describe(issued.time), "Week 50, Thursday 10:00")
        test = [t for t in wf.test_runs if t["agent_id"] == ch14.SCRIBE][0]
        self.assertEqual((test["passed"], test["cases"], describe(test["time"])), (3, 3, "Week 50, Thursday 10:00"))
        self.assertEqual(safeguard.replacement_fit(wf, ch14.SCRIBE), [])
        rep = kind(wf, safeguard.RT_REPOINT)
        self.assertEqual([when(d) for d in rep], ["Week 50, Friday 11:00"] * 2)
        told = {safeguard.line(d, "To"): d for d in kind(wf, safeguard.RT_NOTICE) if when(d) == "Week 50, Friday 11:00"}
        self.assertEqual(sorted(told), ["edmund", "hana", "teodor"])
        self.assertTrue(told["edmund"].choice.startswith("Your Friday digest was Relay's, not Hana's. From Week 51 "
                                                         "it is Scribe's, and Frances answers for it"))
        cap = kind(wf, portfolio.CAPACITY)[0]
        self.assertEqual((cap.decided_by, safeguard.line(cap, "Minutes a week")), ("edmund", "40"))
        on = [e for e in wf.log if e.type == "agent_status_changed" and e.subject == ch14.SCRIBE
              and e.data["status"] == "active"][0]
        self.assertEqual(describe(on.time), "Week 51, Monday 08:30")
        p = self.parallel
        self.assertEqual((p["requiring_review"], p["assessed"], p["met"], p["internal_steps"]), (14, 14, 14, 0))
        self.assertEqual(p["by_duty"], {ch14.MINUTES: 6, ch14.FOLLOW_UPS: 6, ch14.DIGEST: 2})
        self.assertEqual([(t["number"], t["passed"]) for t in wf.ch14["parallel"]],
                         [(1, True), (2, True), (3, True), (4, True), (5, True)])
        self.assertEqual(self.options["staged"]["replacement_minutes_a_week"], {"scribe: frances": [40, 40]})
        self.assertFalse(any(r["reached_client"] for r in wf.runs if r["agent_id"] == ch14.SCRIBE))
        self.assertEqual(list(portfolio.PARALLEL_TESTS)[4], "no undocumented external action is carried over")
        self.printed("Scribe was configured on Thursday of Week 50 with a mandate of its own",
                     "nothing that wrote to a client. It passed a test of that mandate. It inherited none of "
                     "Relay's familiarity.", "On Friday Frances re-pointed the two handoffs",
                     "His Friday digest had been Relay's, not Hana's; from Week 51 it would be Scribe's, and she "
                     "would answer for it.", "Edmund approved 40 minutes a week of her time to read every Scribe "
                     "output.", "From Monday of Week 51 Scribe ran beside Relay for two weeks, and the run had to "
                     "show five things.", "14 in all, 6 sets of minutes, 6 of follow-ups and 2 digests, and all 14 "
                     "met the agreed standard", "Frances's reading came to 40 of her 40 approved minutes in each "
                     "week.", "Scribe's mandate permitted no message to a client, and it sent none.")

    def test_access_and_retirement(self):
        wf, s = self.wf, self.options["staged"]
        run = kind(wf, safeguard.RT_PARALLEL)[0]
        self.assertEqual((when(run), run.choice), ("Week 52, Friday 13:00", "Parallel run: 5 of 5 passed"))
        items = safeguard.access_items(wf, self.rid)
        self.assertEqual(len(items), 6)
        gone = kind(wf, safeguard.RT_ACCESS_REMOVED)
        self.assertEqual([when(d) for d in gone], ["Week 49, Tuesday 12:10"] + ["Week 52, Friday 14:00"] * 5)
        self.assertEqual(safeguard.line(gone[0], "Item"), ch14.EXTERNAL_SEND)
        others = [a for a in ch14.CREDENTIAL_USERS if a != ch14.RELAY]
        self.assertEqual(len(others), 3)
        self.assertEqual(len({portfolio.entry(wf, a)["team"] for a in others}), 3)
        cred = [d for d in gone if "credential" in safeguard.line(d, "Item")][0]
        self.assertIn("rotated after removal and those teams told", cred.rationale)
        self.assertEqual(when(kind(wf, safeguard.RT_RECORD)[0]), "Week 52, Friday 15:00")
        last = [d for d in kind(wf, safeguard.RT_NOTICE) if when(d) == "Week 52, Friday 15:30"]
        self.assertEqual(sorted(safeguard.line(d, "To") for d in last), ["edmund", "hana", "teodor"])
        retired = [e for e in wf.log if e.type == "agent_status_changed" and e.subject == ch14.RELAY][-1]
        self.assertEqual((describe(retired.time), retired.data["status"]), ("Week 52, Friday 16:00", "retired"))
        self.assertEqual((s["holds"], s["access_remaining"], s["notices_missing"]), ([], [], []))
        self.assertEqual(s["minutes_by_person"], {"edmund": 25, "frances": 230, "platform": 190})
        self.assertEqual((s["minutes"], s["people_cost"]), (445, Decimal("741.67")))
        self.printed("On Friday of Week 52 the run was recorded, all five passing.",
                     "At two the platform team removed Relay's access item by item, the five that remained of six; "
                     "sending outside the firm had gone in Week 49.",
                     "because three other agents in three teams still used it",
                     "the credential was rotated and those teams were told",
                     "At four Frances retired it, and nothing held it.",
                     "The procedure had taken 445 minutes of people's time, $741.67: 230 of Frances's, 190 of the "
                     "platform team's and 25 of Edmund's.")

    def test_reviews_held_on_their_dates(self):
        rows = {r["id"]: r for r in ch14.obligation_status(self.wf)}
        for k in ("MR-gleaner-W52", "OS-gleaner-W52", "MR-plumbline-W52", "OS-plumbline-W52"):
            self.assertEqual((rows[k]["status"], rows[k]["closed_by"]), ("completed", "frances"), k)
            self.assertTrue(rows[k]["closed"].startswith("Week 52, "), k)
        for aid, (_, team, *_rest) in ch14.NEW_AGENTS.items():
            r = rows[f"MR-{aid}-W52"]
            self.assertEqual((r["status"], r["closed_by"]), ("completed", ch14.TEAMS[team][1]), aid)
        self.assertEqual(rows["MR-scribe-W52"]["status"], "completed")
        self.assertFalse([r for r in rows.values() if r["status"] == "open"])
        self.printed("In Week 52 Frances confirmed Gleaner's and Plumbline's mandates and objectives, and each new "
                     "team reviewed its own agent's first mandate.")

    def test_lab_assumptions(self):
        self.assertEqual(economics.LOADED_RATE_PER_HOUR, Decimal("100.00"))
        self.assertEqual((ch14.EXTENDED_FEE_PER_MONTH, ch14.EXTENDED_MONTHS), (Decimal("1200.00"), 3))
        self.assertEqual((len(ch14.MEETINGS), ch14.SCRIBE_REVIEW, ch14.SCRIBE_APPROVED, ch14.COMPARE_MINUTES),
                         (3, 10, 40, 20))
        self.assertEqual((len(ch14.MEETINGS) + 1) * ch14.SCRIBE_REVIEW, ch14.SCRIBE_APPROVED)
        table = section("In the practice laboratory")
        self.assertIn("$100 an hour", row(table, "Loaded rate")[1])
        self.assertIn("Three engagement meetings a week and one Friday digest", row(table, "Relay's activity")[1])
        self.assertIn("12 sets of minutes, 4 reminder emails and 4 digests", row(table, "Relay's activity")[1])
        self.assertIn("in 10 minutes; Edmund approves 40 minutes a week", row(table, "Reading Scribe's work")[1])
        self.assertIn("20 minutes a week", row(table, "Comparing the two agents")[1])
        self.assertIn("Two first reviews a week, 15 minutes each", row(table, "The procurement review")[1])
        self.assertIn("120 minutes a week", row(table, "The procurement review")[1])
        self.assertIn("a handover of 15 minutes each", row(table, "The procurement review")[1])
        self.assertIn("$1,200 a month for three months", row(table, "Extended support")[1])
        self.assertIn("from its own tracker", row(table, "Maud's choice")[1])
        self.assertIn("from its own tracker", ch14.MAUD_CHOICE)

    def test_tool_example_column(self):
        tool = section("Tool: The Portfolio and Retirement Checklist")
        self.assertEqual(row(tool, "Does anyone's combined review load")[1],
                         "Teodor: 285 planned and 268 projected and measured, against 255")
        self.assertEqual(row(tool, "Which dependencies are shared")[1],
                         "One model version in five teams, one credential in three, one reviewer in two")
        self.assertEqual(row(tool, "Run in parallel and confirm five things")[2], "5 of 5 in Weeks 51 and 52")
        self.assertEqual(row(tool, "Remove each access")[2], "All six items")
        self.assertEqual(row(tool, "List the work")[2], "Four duties, two of them written down nowhere")

    def test_notes_reproduce_the_figures(self):
        o, n = self.options, NOTES
        common = ("inventory", "permission", "stop external sending", "outside notice", "findings")
        steps = o["staged"]["steps"]
        self.assertEqual(sum(sum(steps[s].values()) for s in common), 120)
        self.assertIn("That is 120 minutes.", n)
        for k, extra in (("switch_off", ("suspend",)), ("copy", ("copy", "suspend")),
                         ("extended_support", ("extension",))):
            self.assertEqual(sum(sum(o[k]["steps"][s].values()) for s in extra) + 120, o[k]["minutes"], k)
        self.assertEqual(sum(sum(v.values()) for v in steps.values()), 445)
        self.assertEqual(steps["parallel run"], {"frances": 2 * ch14.COMPARE_MINUTES})
        for s, who in (("dispositions", "Frances 30"), ("replacement test", "platform team 30"),
                       ("handoffs", "Frances 15"), ("user notices", "Frances 20"),
                       ("access removal", "platform team 45"), ("record", "platform team 15"),
                       ("retire", "Frances 10")):
            self.assertEqual(sum(steps[s].values()), int(who.split()[-1]), s)
            self.assertIn(who, n, s)
        self.assertEqual(steps["replacement build"], {"platform": 90, "frances": 30})
        self.assertEqual(o["extended_support"]["people_cost"], Decimal("250.00"))
        self.assertEqual(len(o["switch_off"]["holds"]), 17)
        self.assertEqual(len(o["copy"]["holds"]), 17)
        self.assertEqual(len(o["extended_support"]["holds"]), 17)
        for x in ("130 minutes, $216.67", "190 minutes, $316.67", "150 minutes, $250.00", "$3,600.00",
                  "total $3,850.00", "445 x $100 / 60 = $741.67", "names 17 holds", "4 x 10 = 40 a week",
                  "Frances 2 x 20 = 40", "2,400 minutes available a week less the 2,145",
                  "2,400 minutes available less 2,280", "2,280 minutes available less 1,800",
                  "471 in each week, under every retirement option", "Six items were listed",
                  "four agents in three teams", "three agents in two teams",
                  "noncompliant, running without a mandate"):
            self.assertIn(x, n, x)
        self.assertEqual(ch6.CHAPTER3_CARRIED["hana"], 1800)
        self.assertEqual(self.reviewers["hana"]["available_minutes"], 2280)
        a = self.reviewers[ch14.PROCUREMENT_ANALYST]["weeks"]
        self.assertEqual([a[w]["combined"]["projected"] for w in (50, 51, 52)], [30, 45, 30])
        self.assertEqual([a[w]["combined"]["measured"] for w in (50, 51, 52)], [45, 30, 30])
        self.assertIn("30, 45 and 30 projected; 45, 30 and 30 measured", n)

    def test_no_other_numbers(self):
        """Every numeral in the text before the Notes is a pinned laboratory figure, a week, a chapter, a
        listing number, a part or question number, or a date or version of a cited source."""
        body = re.sub(r"```.*?```", "", BODY, flags=re.S)
        lab = {"0", "1", "2", "3", "4", "5", "6", "10", "12", "14", "15", "20", "25", "30", "40", "120",
               "115", "130", "150", "180", "190", "230", "238", "253", "255", "268", "280", "285", "445", "471", "480",
               "2,145", "2,280", "2,400", "$100", "$216.67", "$316.67", "$741.67", "$1,200",
               "$3,600.00", "$3,850.00"}
        weeks = {"49", "50", "51", "52"}
        chapters = {"3", "7", "13", "14", "14.1", "14.2"}
        cited = {"2003", "2023", "1.0"}
        found = set(re.findall(r"\$?\d[\d,.]*\d|\$?\d", body))
        stray = found - lab - weeks - chapters - cited
        self.assertEqual(stray, set(), stray)


class Rulings(unittest.TestCase):
    def test_central_question_and_messages(self):
        self.assertEqual(CHAPTER.count(QUESTION), 1)
        self.assertIn("Julia's problem, put generally, runs through this chapter: " + QUESTION, BODY)   # copyedit v1.0.1, F-06
        self.assertEqual(CHAPTER.count(CENTRAL), 1)
        self.assertEqual(CHAPTER.count(RETIREMENT), 1)
        self.assertEqual(CHAPTER.count("A firm-wide view shows what the agents share"), 1)
        self.assertEqual(CHAPTER.count("Switching an agent off is not retirement"), 1)
        self.assertIn(CENTRAL, section("What is central and what stays with the team"))
        self.assertIn(RETIREMENT, section("Deciding each piece of work"))

    def test_the_chapter_ends_on_the_split_and_the_question(self):
        last = section("What is central and what stays with the team")
        heads = re.findall(r"^### (.+)$", BODY, re.M)
        self.assertEqual(heads.index("What is central and what stays with the team") + 1,
                         heads.index("From a practice to a record"))
        self.assertTrue(last.rstrip().endswith(LAST_QUESTION))
        self.assertEqual(CHAPTER.count(LAST_QUESTION), 1)
        self.assertIn("Relay had been the agent she trusted most", last)
        for x in ("The platform team keeps the inventory", "Each team sets its own agents' mandates",
                  "it stays accountable for the outcomes", "An agent no team owns does not run."):
            self.assertIn(x, last)
        self.assertLess(last.index("An agent no team owns does not run."), last.index(CENTRAL))
        self.assertLess(last.index(CENTRAL), last.index(LAST_QUESTION))

    def test_relay_at_the_center_and_one_clause_on_its_history(self):
        self.assertEqual(CHAPTER.count("first boundaries"), 1)
        self.assertIn("years earlier she had set its first boundaries herself", CHAPTER)
        self.assertNotIn("book", BODY.split("first boundaries")[0][-200:] + BODY.split("first boundaries")[1][:200])
        self.assertGreaterEqual(BODY.count("Relay"), 50)
        scene = section("The digest Edmund thought was Hana's")
        self.assertGreaterEqual(prose_words(scene), 300)
        self.assertGreaterEqual(scene.count("\""), 12)

    def test_reminders_never_permission_or_prohibition(self):
        # C14-11 (MAW-D112): the author's sentence asks whether permission existed; it asserts none.
        self.assertEqual(CHAPTER.lower().count("whether it had permission to do so"), 1)
        low = CHAPTER.lower().replace("whether it had permission to do so", "")
        for x in ("was prohibited from", "had permission to", "was authorized to", "was permitted to",
                  "prohibition in the record", "permission in the record"):
            self.assertNotIn(x, low, x)
        self.assertNotIn("incident was opened", low.replace("no incident was opened", ""))
        self.assertIn("No incident was opened", CHAPTER)
        self.assertNotIn("universal", low)

    def test_research_passage(self):
        r = section("Why a listing is not the work")
        self.assertLess(prose_words(r), 350)
        self.assertGreaterEqual(prose_words(r), 200)
        for x in ("a voluntary framework", "A revision of the framework is in draft; this chapter cites version 1.0.",
                  "(NIST 2023)", "(Feldman and Pentland 2003)",
                  "Their work concerns routines in organizations, not AI.", "As Chapter 7 showed"):
            self.assertIn(x, r)
        self.assertNotIn("mandatory", CHAPTER.lower())
        self.assertNotIn("GOVERN", BODY)
        self.assertNotIn("ostensive", BODY)
        self.assertIn("GOVERN 1.6", NOTES)
        self.assertIn("GOVERN 1.7", NOTES)
        self.assertIn("draft revision on December 9, 2026", NOTES)
        refs = CHAPTER.split("\n## References\n")[1]
        self.assertIn("Feldman, Martha S., and Brian T. Pentland. 2003. \"Reconceptualizing Organizational Routines "
                      "as a Source of Flexibility and Change.\" *Administrative Science Quarterly* 48 (1): 94-118. "
                      "https://doi.org/10.2307/3556620.", refs)
        self.assertIn("National Institute of Standards and Technology. 2023. *Artificial Intelligence Risk "
                      "Management Framework (AI RMF 1.0)*. NIST AI 100-1.", refs)
        self.assertEqual(len([x for x in refs.split("\n") if x.strip()]), 2)

    def test_no_option_labeled_correct(self):
        self.assertIsNone(re.search(r"\b(correct|right|best|recommended|preferred)\s+(option|choice|answer|path)\b",
                                    CHAPTER, re.I))
        self.assertNotIn("canonical", CHAPTER.lower())

    def test_extended_support_kept_distinct_from_running_unsupported(self):
        d = section("The Leadership Decision", "##")
        self.assertTrue(d.startswith("\n*Consider an alternative scenario.*"))
        for x in ("In Week 51 one of the new teams asks to keep Relay until March",
                  "paid extended support to the end of March: for a fee, the version stays supported until then, "
                  "and after March it is unsupported", "It does not give Relay authority to operate",
                  "which only a mandate can, so no way of keeping Relay running is open without one",
                  "You can keep Relay temporarily under Frances's ownership, with a new mandate, appropriate tests "
                  "and a fixed retirement date.", "You can decline the extension and complete the retirement.",
                  "Or you can transfer ownership to the requesting team, subject to its own mandate, its own testing "
                  "and capacity that has been verified first.", "pays the fee", "schedules a second retirement",
                  "running on an unsupported version that nobody decided to run",
                  "time work it has never done and show the capacity for it",
                  "Name what each choice costs, and who pays it."):
            self.assertIn(x, d, x)
        self.assertNotIn("grant the extension", d)
        self.assertIn("| Still running; noncompliant: running without a mandate |", section("Deciding each piece of work"))
        self.assertIn("noncompliant, running without a mandate", NOTES)

    def test_wording(self):
        self.assertNotIn("No choice is free", CHAPTER)
        self.assertIsNone(re.search(r"\bemployees?\b", CHAPTER, re.I))
        self.assertIsNone(re.search(r"\bmentor", CHAPTER, re.I))
        self.assertNotIn("proven", CHAPTER.lower())
        self.assertIsNone(re.search(r"\b(D\d{3}|AR\d{3}|INC\d{3}|RT\d{3}|CR\d{3}|SC\d{3}|MAW-D\d+|C1\d-\d+|PSC-\d|"
                                    r"PM-\d|RM-\d|DP-\w+|MR-\w+|OS-\w+|H-R\d|g0\d|pr01|pc01|rt01|fn01)\b", BODY))
        self.assertIsNone(re.search(r"\b(D\d{3}|MAW-D\d+|C1\d-\d+|CR\d{3}|SC\d{3}|RT\d{3})\b", CHAPTER))
        for uk in ("licence", "labelled", "cancelled", "organisation", "analyse", "favour", "programme",
                   "judgement", "behaviour", "colour", "centre", "modelled"):
            self.assertNotIn(uk, CHAPTER.lower(), uk)
        self.assertNotIn("479", CHAPTER)

    def test_weeks_stay_within_49_to_52(self):
        weeks = re.findall(r"\bWeeks? (\d+)", CHAPTER) + re.findall(r"\bWeeks \d+ (?:to|and) (\d+)", CHAPTER)
        self.assertTrue(weeks)
        self.assertEqual(set(weeks) - {"49", "50", "51", "52"}, set())

    def test_no_new_named_people(self):
        people = {"Anjali", "Nandakumar", "Julia", "Brandt", "Edmund", "Pryor", "Maud", "Hartigan", "Hana", "Liu",
                  "Teodor", "Corwin", "Frances", "Arden", "Martha", "Feldman", "Brian", "Pentland"}
        agents = {"Relay", "Gleaner", "Plumbline", "Scribe"}
        words = {"A", "AI", "Agent", "All", "An", "Approve", "Assess", "Chapter", "Checklist", "Control", "Cost",
                 "December", "Decide", "Decision", "Duties", "Every", "Fixed", "Four", "Framework", "Friday",
                 "Harrowmere", "I", "In", "Inside", "Institute", "It", "Item", "January", "Kellbrook", "Leadership",
                 "Losing", "Management", "March", "Meeting", "Monday", "NIST", "National", "Note", "Outside",
                 "Parallel", "People", "Portfolio", "Python", "Question", "Re", "Retired", "Retirement", "Review",
                 "Risk", "Set", "Standard", "Standards", "Its", "Teams", "Tools", "Weeks", "Agents", "Notes", "Questions", "Still", "Suspended", "Takeaways", "Team", "Technology", "The", "Three",
                 "Thursday", "Tool", "Tuesday", "Two", "US", "Wednesday", "Week", "What", "Where", "Who", "Without"}
        body = re.sub(r"```.*?```", "", BODY, flags=re.S)
        caps = set()
        for s in re.split(r"(?<=[.?!:;])\s+|\n", body):
            for tk in re.findall(r"[A-Za-z][A-Za-z']*", s)[1:]:
                if tk[0].isupper():
                    caps.add(tk[:-2] if tk.endswith("'s") else tk.rstrip("'"))
        self.assertEqual(caps - people - agents - words, set())
        self.assertNotIn("Imre", CHAPTER)

    def test_no_dashes(self):
        self.assertNotIn("\u2014", CHAPTER)
        self.assertNotIn("\u2013", CHAPTER)
        self.assertNotIn(" -- ", CHAPTER)
        self.assertNotIn(" - ", BODY)

    def test_plain_language_before_every_table(self):
        lines = BODY.split("\n")
        for i, l in enumerate(lines):
            if l.startswith("|") and not lines[i - 1].startswith("|"):
                before = [x for x in lines[:i] if x.strip()][-1]
                self.assertFalse(before.startswith(("#", "|", "*", "```", "**Implementation")), l)
                self.assertGreaterEqual(len(before.split()), 4, l)

    def test_structure(self):
        self.assertTrue(CHAPTER.startswith("# Chapter 14\n\n## Scaling Without Losing Control\n"))
        heads = re.findall(r"^## (.+)$", CHAPTER, re.M)
        self.assertEqual(heads, ["Scaling Without Losing Control", "Key Takeaways", "The Leadership Decision",
                                 "Discussion Questions", "Leadership Tools", "Notes", "References"])
        self.assertTrue(3 <= section("Key Takeaways", "##").count("\n- ") <= 5)
        self.assertTrue(4 <= len(re.findall(r"^\d\. ", section("Discussion Questions", "##"), re.M)) <= 5)
        self.assertEqual(re.findall(r"^### Tool: (.+)$", CHAPTER, re.M), ["The Portfolio and Retirement Checklist"])
        tool = section("Tool: The Portfolio and Retirement Checklist")
        for part in ("| Part 1. The firm-wide view |", "| Part 2. Platform team, across the firm |",
                     "| Part 3. Retirement step |"):
            self.assertIn(part, tool)
        split = [l for l in tool.split("\n") if l.startswith("| ") and "Part" not in l and "---" not in l]
        pairs = [tuple(c.strip() for c in l.split("|")[1:-1]) for l in split]
        blueprint = [("Keep the inventory, with an owner for every agent", "Set the mandate and its limits"),
                     ("Identify shared exposure and notify affected teams", "Assess the impact on its own work"),
                     ("Impose a safety restriction when a shared dependency is unsafe",
                      "Re-test against its own mandate and show it is ready to resume"),
                     ("Enforce common access controls", "Approve permitted local use"),
                     ("Set the standard for logging checking time and usage", "Review: keep, adjust, restrict or retire"),
                     ("Run the retirement procedure and access removal",
                      "Decide each duty's disposition, and remain accountable for outcomes")]
        for p in blueprint:
            self.assertIn(p, pairs, p)
        for x in ("An agent no team owns does not run.", "A safety restriction is lifted only when the platform team "
                  "lifts it and the team's re-test has passed.", "Stopping an unsafe agent is different, and never "
                  "waits for this list.", "It works on paper or in a spreadsheet.", "It is not a dashboard"):
            self.assertIn(x, tool, x)
        self.assertEqual(len(re.findall(r"^\| (?!Part|---)", tool.split("| Part 1.")[1].split("Part 2 says")[0],
                                        re.M)), 5)
        self.assertEqual(re.findall(r"^\*\*Implementation (14\.\d):", CHAPTER, re.M), ["14.1", "14.2"])
        self.assertIn("### In the practice laboratory\n", CHAPTER)
        self.assertLess(CHAPTER.index("**Implementation 14.2"), CHAPTER.index("### In the practice laboratory"))
        self.assertLess(CHAPTER.index("### In the practice laboratory"), CHAPTER.index("## Key Takeaways"))
        self.assertIn("exercises/ch14_portfolio.py", NOTES)

    def test_word_range(self):
        self.assertEqual(prose_words(CHAPTER), 4436)   # copyedit v1.0.1, ND-7: implication sentence leads (+3)
        self.assertTrue(4200 <= prose_words(CHAPTER) <= 4500)

    def test_word_edition(self):
        docx = ROOT / "manuscript" / "ch14.docx"
        ch13docx = ROOT / "manuscript" / "ch13.docx"
        if not docx.exists():
            self.skipTest("ch14.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(ch13docx) as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Chapter 14 v1.0, locked, not for circulation", header)


DIGEST_SCENE_SHA = "e4274c1b46aa08b41d534354058eb7803e261eddacf66d8c0cb24ab22d6a8777"


class V02Corrections(unittest.TestCase):
    """MAW-D112: C14-11 to C14-14, and the passages the author asked to keep unchanged."""

    @classmethod
    def setUpClass(cls):
        cls.wf = ch14.run_chapter14(ch14.CANONICAL_CHOICES)
        cls.rid = cls.wf.ch14["rid"]
        cls.options = ch14.retirement_options()
        cls.plan = part1.run_part1()

    def test_c14_11_missing_evidence_stays_missing(self):
        new = ("It said that the firm had let an agent act in its name toward a client without being able to "
               "establish whether it had permission to do so.")
        self.assertEqual(CHAPTER.count(new), 1)
        self.assertIn(new + " It recorded the template's origin as unknown, which is not the same as permitted.",
                      CHAPTER)
        self.assertNotIn("without ever deciding", CHAPTER)
        self.assertIsNone(re.search(r"never (decided|authori[sz]ed|permitted|allowed) (whether|it|Relay)|"
                                    r"no (decision|permission) (was|had) ever|nobody ever decided", CHAPTER, re.I))
        # The record holds no authorization and no prohibition: missing evidence, read as such.
        self.assertEqual(ch14.authority_finding(self.wf)["treatment"], "cannot_be_established")
        self.assertIn("The record holds no mandate for Relay, no authorization and no prohibition.", NOTES)

    def test_c14_12_every_continuation_requires_a_mandate(self):
        d = section("The Leadership Decision", "##")
        choices = [s for s in re.split(r"(?<=\.) ", d) if s.startswith(("You can ", "Or you can "))]
        self.assertEqual(len(choices), 3, choices)
        keep, decline, transfer = choices
        self.assertIn("under Frances's ownership, with a new mandate, appropriate tests and a fixed retirement date",
                      keep)
        self.assertEqual(decline, "You can decline the extension and complete the retirement.")
        self.assertIn("transfer ownership to the requesting team, subject to its own mandate, its own testing and "
                      "capacity that has been verified first", transfer)
        self.assertLess(d.index("which only a mandate can"), d.index(keep))
        for cost in ("Keeping it pays the fee", "Declining it leaves the partner without the minutes",
                     "Transferring it asks a team to time work"):
            self.assertIn(cost, d, cost)
        self.assertIn("Name what each choice costs, and who pays it.", d)
        self.assertIn("after March it is unsupported", d)
        self.assertLess(d.index("paid extended support to the end of March"),
                        d.index("running on an unsupported version"))
        o = self.options["extended_support"]
        self.assertEqual((o["relay_status"], o["compliance"]), ("active", ch14.NONCOMPLIANT))
        self.assertTrue(o["mandate_missing"])
        self.assertEqual(row(section("Deciding each piece of work"), "**Extended support**")[1],
                         "Still running; noncompliant: running without a mandate")

    def test_c14_13_frances_minutes_a_stated_assumption(self):
        """C14-15 (v1.0): Frances's capacity is a stated, bounded fictional assumption that Edmund
        verified before approving; no capacity figure is derived for her from a plan of her week."""
        wf, rid = self.wf, self.rid
        # The record holds no full plan of her week: no plan line, no recorded capacity.
        self.assertNotIn("frances", review.PLANNED)
        self.assertEqual(portfolio.capacity_of(wf, "frances")[0], None)
        self.assertEqual([d for d in kind(wf, portfolio.REVIEWER_CAPACITY) if d.subject == "frances"], [])
        # Edmund's approval, and what Frances measured.
        cap = kind(wf, portfolio.CAPACITY)
        self.assertEqual(len(cap), 1)
        self.assertEqual((cap[0].decided_by, when(cap[0]), safeguard.line(cap[0], "Minutes a week")),
                         ("edmund", "Week 50, Friday 11:00", "40"))
        measured = {w: review.measured(wf, "frances", w) for w in ch14.WEEKS}
        self.assertEqual({w: m["total"] for w, m in measured.items()}, {49: 115, 50: 115, 51: 60, 52: 70})
        self.assertEqual(measured[49]["by_agent"], {ch14.RELAY: 115})
        week49 = [e for e in wf.efforts if e.person_id == "frances" and e.agent_id and portfolio.week_of(e.at) == 49]
        self.assertTrue(all(e.note.startswith(rid + " ") for e in week49))
        st = self.options["staged"]["steps"]
        self.assertEqual(sum(st[k]["frances"] for k in ("inventory", "permission", "findings", "dispositions")), 115)
        for w, extra in ((51, 0), (52, ch14.STEPS["retire"][0][1])):
            self.assertEqual(measured[w]["by_agent"], {ch14.SCRIBE: ch14.SCRIBE_APPROVED,
                                                        ch14.RELAY: ch14.COMPARE_MINUTES + extra}, w)
        # The verified assumption: 40 a week, plus 20 in each of Weeks 51 and 52, plus 10 in Week 52.
        verified = {51: 40 + 20, 52: 40 + 20 + 10}
        planned = {51: ch14.SCRIBE_APPROVED + ch14.COMPARE_MINUTES,
                   52: ch14.SCRIBE_APPROVED + ch14.COMPARE_MINUTES + ch14.STEPS["retire"][0][1]}
        self.assertEqual(planned, verified)
        self.assertEqual(planned, {51: 60, 52: 70})
        for w in (51, 52):
            self.assertLessEqual(measured[w]["total"], verified[w], w)
        projected = measured[49]["total"] + ch14.SCRIBE_APPROVED + ch14.COMPARE_MINUTES
        self.assertEqual(projected, 175)
        # The parallel run's fourth test compares against the recorded approval only, and passes.
        fourth = portfolio.parallel_results(wf, rid, ch14.PARALLEL_WEEKS)[3]
        self.assertEqual((fourth["number"], fourth["test"]), (4, portfolio.PARALLEL_TESTS[3]))
        self.assertTrue(fourth["passed"])
        self.assertEqual(fourth["detail"], ["scribe Week 51: frances 40 of 40", "scribe Week 52: frances 40 of 40"])
        self.assertTrue(all(x["passed"] for x in portfolio.parallel_results(wf, rid, ch14.PARALLEL_WEEKS)))
        # One-time retirement effort is not the replacement's workload.
        self.assertEqual(st["parallel run"], {"frances": 2 * ch14.COMPARE_MINUTES})
        self.assertEqual(self.options["staged"]["minutes"], 445)
        self.assertEqual(usd(self.options["staged"]["total_cost"]), "$741.67")
        self.assertEqual(self.options["staged"]["replacement_minutes_a_week"], {"scribe: frances": [40, 40]})
        self.assertEqual(BODY.count(
            "Before approving, he had confirmed with Frances that her week had room for the 40 minutes of "
            "recurring review, plus 20 minutes in each week of the run for comparing the two agents and 10 for "
            "the final retirement step. The 20 minutes a week and the 10 belonged to the procedure's one-time "
            "cost, not to Scribe's workload."), 1)
        for x in ("**Frances's minutes.** Her capacity for this work is a stated fictional assumption.",
                  "Edmund verified with Frances that her week had room for it, 4 x 10 = 40 a week, plus the weekly "
                  "comparison, 20 in each of Weeks 51 and 52, plus the retirement step, 10 in Week 52.",
                  "The record holds no full plan of her week",
                  "so no capacity figure is derived for her.", "Planned: 60 and 70.",
                  "115 (the procedure's own steps: inventory 60, permission 15, findings 10, dispositions 30), plus "
                  "40 and 20, 175", "Measured: 60 and 70, within what Edmund verified.",
                  "counted once in its 445 minutes ($741.67)"):
            self.assertEqual(NOTES.count(x), 1, x)

    def test_c14_15_no_derived_capacity_for_frances(self):
        """C14-15: 2,220 and the 2,400 less 180 derivation for Frances appear nowhere in Chapter 14,
        in the Markdown, the Word edition or the laboratory's Chapter 14 output."""
        for x in ("2,220", "2220", "came out of her own week", "of her 2,400 available minutes",
                  "less the 180", "Each is within", "Chapter 3's plan carried 180"):
            self.assertNotIn(x, CHAPTER, x)
        docx = ROOT / "manuscript" / "ch14.docx"
        if docx.exists():
            with zipfile.ZipFile(docx) as z:
                xml = z.read("word/document.xml").decode("utf-8")
            text = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", xml))
            for x in ("2,220", "2220", "came out of her own week", "less the 180"):
                self.assertNotIn(x, text, x)
        for f in ("results/exercise_ch14_portfolio_canonical.txt", "maw/sim/kellbrook_ch14.py",
                  "maw/modules/portfolio.py", "exercises/ch14_portfolio.py"):
            src = (ROOT / f).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"2,?220", src), f)
        # Teodor's and the analyst's figures stay.
        for x in ("2,400 minutes available a week less the 2,145", "2,400 minutes available less 2,280"):
            self.assertEqual(NOTES.count(x), 1, x)

    def test_c14_14_shared_dependencies_wording(self):
        for x in ("Nobody had intended to leave the work unaccounted for.",
                  "Shared dependencies can expose several teams to the same failure."):
            self.assertEqual(CHAPTER.count(x), 1, x)
        self.assertNotIn("careless", CHAPTER)
        self.assertIsNone(re.search(r"fail(s|ed)? (together|at once|simultaneously)", CHAPTER, re.I))
        self.assertIn("then five teams can have the same problem in the same week", CHAPTER)

    def test_digest_scene_and_messages_unchanged(self):
        sec = section("The digest Edmund thought was Hana's")
        end = '"So nobody would ever have known," she said, "until it stopped coming."'
        scene = sec.split(end)[0] + end
        self.assertEqual(hashlib.sha256(scene.encode("utf-8")).hexdigest(), DIGEST_SCENE_SHA)
        line = ('"If one had been wrong," he said slowly, "I would have asked Hana. And she would not have known '
                'what I was talking about."')
        self.assertEqual(CHAPTER.count(line), 1)
        self.assertEqual(CHAPTER.count(CENTRAL), 1)
        self.assertEqual(CHAPTER.count(RETIREMENT), 1)


if __name__ == "__main__":
    unittest.main()
