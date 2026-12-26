"""Chapter 12: every laboratory figure the chapter prints is produced by the laboratory.

Each test reads the figure from the canonical run (widen with conditions, on evidence for
the new responsibility) or from the alternative named, and checks that the chapter prints
the same figure in the same words. The Weeks 39 to 41 figures are the Chapter 12
laboratory's fictional measurements, printed beside Chapter 11's estimates, which stand.
The file also pins the author's rulings for Chapter 12: the central message and the closing
distinction appear once each; the OpenAI passage is attributed to AP's reporting of OpenAI's
preliminary findings; the direct path "would be refused" and nothing says the audit would
catch it; no option is labeled correct; the chapter-end order of Chapters 9 and 10; one tool;
the prose word range; no dashes, no internal codes and no decision ids. Figures from the
cited studies (Notes) are not laboratory figures and are not tested here.
"""
import re
import unittest
import zipfile
from pathlib import Path

from maw.core.clock import describe
from maw.modules import authority
from maw.modules import mandate as mandate_module
from maw.sim import kellbrook_ch12 as ch12

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = (ROOT / "manuscript" / "ch12.md").read_text(encoding="utf-8")
BODY = CHAPTER.split("\n## Notes")[0]
CENTRAL = ("A good record shows what an agent has done with the authority it has. It does not "
           "show what it will do with authority it has never had.")
CLOSING = ("Trust can grow through demonstrated performance. Authority must grow through "
           "deliberate decisions. Accountability remains with people.")


def prose_words(text):
    """Counted as for Chapters 9 to 11: excluding headings, tables, code, captions,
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
    return CHAPTER.split(f"## {heading}\n")[1].split("\n## ")[0]


def hm(minutes):
    return f"{minutes // 60}h {minutes % 60:02d}m"


def words(minutes):
    return f"{minutes // 60} hours and {minutes % 60} minutes"


class ProseFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = ch12.outcome()
        cls.wf = ch12.run_chapter12()
        cls.alt = {(d, e): ch12.outcome({"decision": d, "evidence": e})
                   for d in ("widen", "widen_with_conditions", "keep", "keep_and_gather", "narrow")
                   for e in ("current_record", "with_self_assessment", "new_responsibility")}
        cls.ev = {e["id"]: e for e in cls.o["evidence"]}

    def printed(self, *texts):
        for t in texts:
            self.assertIn(t, CHAPTER, t)

    def test_measured_weeks_beside_chapter11_estimates(self):
        cap = self.o["capacity"]
        rows, est = cap["rows"], cap["estimate_ch11"]
        self.assertEqual((cap["planned"]["hana"], cap["planned"]["teodor"], cap["team_planned"]),
                         (480, 255, 735))
        self.assertEqual((est["hana"], est["teodor"], est["analysts"], est["team"]),
                         (471, 280, 105, 751))
        for name, label, plan in (("hana", "Hana", 480), ("teodor", "Teodor", 255),
                                  ("analysts", "Analysts", 105)):
            line = f"| {label} | {plan} | {est[name]} | " + " | ".join(
                str(rows[name][w]) for w in (39, 40, 41)) + " |"
            self.printed(line)
        team = " | ".join(str(cap["team"][w]) for w in (39, 40, 41))
        self.printed(f"| Hana and Teodor | 735 | {est['team']} | {team} |")
        self.assertEqual((cap["with_analyst"][40], cap["available39"]), (856, 840))
        self.assertEqual(est["team"] - est["team_plan"], 16)
        self.printed("the team's 856 stood against 840 available, the 16 over Chapter 11 had expected",
                     "Fictional measurements produced by the Chapter 12 laboratory",
                     "it stands, unchanged, as what Frances knew then")

    def test_the_two_weeks_over_and_why(self):
        i, c = self.o["capacity"]["intervention"], self.o["capacity"]["causes"]
        self.assertEqual((i["over_estimate"], i["evenings"]), ({39: 301, 41: 310}, 0))
        self.assertIn("(21 min;", c[39][0])
        self.assertIn("rewritten after feedback (30 min), part of the watch", c[41][0])
        self.printed("Teodor measured 301 and 310 against the 280 Frances had estimated",
                     "one second afternoon check he gave before the move took effect, 21 minutes",
                     "the report he rewrote after her question, 30 minutes, which was part of the watch")

    def test_the_lapse(self):
        x = ch12.lapse(self.wf)
        self.assertEqual((x["weeks"], x["first_visible"], x["delay_weeks"]), ([39, 41], 40, 2))
        d = self.wf.decisions[self.wf.ch12["lapse"]]
        self.assertEqual(describe(d.decided_at), "Week 42, Monday 11:30")
        self.assertIn("a sentence in D069, not a dated item", d.rationale)
        self.printed("the condition met in Weeks 39 and 41; first visible on Monday of Week 40; "
                     "a detection delay of two weeks",
                     "Frances did not miss the number. She missed that nothing asked her to test it.",
                     "The condition was a sentence in her allocation decision, not a dated item on "
                     "the weekly agenda",
                     "as a dated item from Week 43",
                     "Having a control is not the same as operating it effectively.")
        tests = [self.wf.decisions[t] for t in self.wf.ch12["condition_tests"]]
        self.assertEqual([t.choice for t in tests],
                         [f"Intervention condition tested on Week {w}: not met" for w in (42, 43, 44)])
        self.assertEqual([describe(t.decided_at)[:7] for t in tests], ["Week 43", "Week 44", "Week 45"])
        self.assertEqual([self.o["capacity"]["rows"]["teodor"][w] for w in (42, 43, 44)], [280] * 3)
        self.printed("At the reviews of Weeks 43, 44 and 45 the item was tested on the week before, "
                     "and each time Teodor's line was 280 with no agent work after six in the evening. "
                     "Not met.")

    def test_capacity_decision_is_a_separate_record(self):
        d = self.wf.decisions[self.o["capacity_decision"]]
        self.assertEqual(describe(d.decided_at), "Week 42, Monday 11:30")
        self.assertIn("Defers D035-F to Week 46", d.evidence)
        self.assertIn("Not counted here: no minute that automated publication might release; "
                      "protected development is not traded for it", d.evidence)
        self.assertEqual(describe(authority.state(self.wf, ch12.RID)["opened_at"]),
                         "Week 42, Monday 14:00")
        self.printed("her follow-up stayed open to Week 46", "It counted no minute that posting might release.",
                     "nothing in it came out of Teodor's protected development",
                     "The authority question would be a separate record")

    def test_the_request_and_the_reasons(self):
        self.assertEqual(self.o["responsibility"], "Plumbline posts its weekly summary directly to "
                         "Harrowmere's portal, without a person reading it first.")
        self.printed(self.o["responsibility"][:-1])
        self.assertEqual(describe(ch12.STEERING_AT), "Week 45, Thursday 10:00")
        self.assertEqual([r["kind"] for r in self.o["reasons"]], ["request", "time_pressure", "capacity_relief"])
        self.assertIn("66 minutes a week", self.o["reasons"][2]["text"])
        self.printed("The quarter-end steering group met on Thursday of Week 45",
                     "posting would give back Hana's 66 minutes a week",
                     "Relief for people's time is a reason to want a change. It is not evidence that the "
                     "change will work.")

    def test_the_current_record_and_the_dashboard(self):
        self.assertIn("11 summaries published, 33 stops cleared, 0 unsupported", self.ev["E1"]["claim"])
        self.assertFalse(self.ev["E1"]["counts"])
        self.assertIn("98 percent", self.ev["E2"]["claim"])
        self.assertEqual((self.ev["E2"]["category"], self.ev["E2"]["counts"]), ("agent_self_assessment", False))
        self.printed("it had published 11 summaries, 33 of its stops had been cleared",
                     "Plumbline reported its own confidence at 98 percent",
                     'with "no errors detected" in the eleven weeks since restoration',
                     "Frances recorded it, and recorded that it did not count.",
                     "She would no more ask Plumbline to certify its own readiness to post")

    def test_evidence_for_the_new_responsibility(self):
        ev = self.ev
        self.assertTrue(all(ev[k]["counts"] for k in ("E3", "E4", "E5", "S42", "E6", "S43")))
        self.assertIn("22 of 32 statuses read each week, 0 found unsupported", ev["E3"]["claim"])
        self.assertIn("10 statuses a week are never read", ev["E3"]["claim"])
        self.assertIn("fired 0 times in operation since Week 31", ev["E4"]["claim"])
        self.assertIn("Confirmed against the standing pack in Week 32", ev["E4"]["claim"])
        self.assertIn("every Monday from Week 38 (5 by now); 0 announced a change", ev["E5"]["claim"])
        self.assertIn("in 35 minutes (platform 20, Hana 15)", ev["E6"]["claim"])
        self.printed("she had read 22 of the 32 statuses in each summary before publication and found 0 unsupported",
                     "10 statuses a week were never read by anyone",
                     "had fired 0 times in operation since Week 31",
                     "the standing test pack confirmed the stop in Week 32",
                     "It had arrived every Monday from Week 38, 5 of them by now, and none had announced a change",
                     "a test posting withdrawn and corrected in 35 minutes, 20 of them the platform team's and 15 Hana's")

    def test_shadow_trial(self):
        t = self.o["trial"]
        self.assertEqual({w: (r["would_post"], r["read_first"], r["caught"], r["never_read"])
                          for w, r in t["shadow"].items()},
                         {42: (32, 22, [], 10), 43: (32, 22, ["W43-13"], 10)})
        self.assertEqual(t["shadow"][43]["caught_workstreams"], ["Warehouse operations"])
        self.printed("| 42 | 32 | 22 | 0 | 10 |", "| 43 | 32 | 22 | 1 (W43-13, Warehouse operations) | 10 |",
                     "Its status W43-13, in Warehouse operations, claimed progress that its attached document "
                     "did not support", "Ten statuses a week were read by nobody even now. Posting would add "
                     "the other 22 to them.")

    def test_retest(self):
        r = self.o["trial"]["retests"]
        self.assertEqual([(x["cases"], x["passed"]) for x in r], [(14, 14)])
        s = authority.state(self.wf, ch12.RID)
        self.assertEqual((s["retests"][0]["run_by"], describe(s["retests"][0]["time"])),
                         ("platform", "Week 44, Tuesday 10:00"))
        self.printed("On Tuesday of Week 44 at ten the platform team re-tested the new responsibility",
                     "14 cases, 14 passed")

    def test_accountability(self):
        a = self.o["accountability"]
        self.assertEqual((a["tells_client"], a["withdraws"], a["corrects"], a["decides_stop"], a["agent_owner"]),
                         ("edmund", "platform", "hana", "frances", "frances"))
        self.assertTrue(a["accountable_agent"].startswith("none"))
        self.printed("Edmund would tell Maud Hartigan.", "answered to Maud for what Kellbrook put in front of her people",
                     "The platform team would withdraw the posting.", "Hana would correct the status",
                     "Frances would decide whether posting stopped, because she owned Plumbline",
                     "Nobody on the list was Plumbline.", "because it is not accountable")

    def test_the_decision_and_its_conditions(self):
        d = self.o["trial"]["decision"]
        self.assertEqual(describe(d["at"]), "Week 44, Tuesday 14:00")
        self.assertEqual((d["choice"], d["workstreams"], d["excluded"]),
                         ("widen_with_conditions", ["Customer service and returns"],
                          ["steering-pack milestone", "contracted commitment"]))
        self.assertEqual((d["max_detection_delay"], d["trial_end_week"], d["review_week"]), (325, 48, 48))
        self.assertIn("drilled: 35 min", d["withdrawal"])
        self.assertIn("restricted under its existing stopping rule", d["stop"])
        rationale = self.wf.decisions[d["id"]].rationale
        for ws in ("Carrier procurement excluded", "Data and systems excluded", "Depot network excluded",
                   "Warehouse operations excluded"):
            self.assertIn(ws, rationale)
        self.printed("Posting would cover one workstream, Customer service and returns.",
                     "Steering-pack milestones and contracted commitments would never be posted",
                     words(325), "A read after posting detects; it does not prevent.",
                     "Plumbline would be restricted under its existing stopping rule",
                     "The trial would run from Week 45 to Week 48 and expire at the end of Week 48 unless "
                     "Frances renewed it by a recorded decision")
        self.assertEqual(words(325), "5 hours and 25 minutes")

    def test_v02_the_delay_stops_posting_and_renewal_needs_review(self):
        """v0.2: the prose says what the laboratory enforces, once each."""
        delay = ("The delay was a condition, not a measure: if a posted status went unread past it, "
                 "nothing more would be posted until its read was recorded or posting stopped.")
        renewal = ("A renewal would need a reviewed trial and Maud's continued authorization, "
                   "recorded through Edmund.")
        for t in (delay, renewal):
            self.assertEqual(BODY.count(t), 1, t)
        s = authority.state(self.wf, ch12.RID)
        self.assertEqual((len(s["reads"]), s["renewals"], authority.overdue(self.wf, ch12.RID)),
                         (2, [], []))

    def test_authorization_activation_and_setting(self):
        s = authority.state(self.wf, ch12.RID)
        auth, act, setting = s["authorizations"][0], s["activations"][0], s["settings"][0]
        self.assertEqual((auth["by"], auth["recorded_by"], describe(auth["at"])),
                         ("maud", "edmund", "Week 44, Wednesday 10:00"))
        self.assertIn("Harrowmere is told what is automated", auth["scope"])
        self.assertEqual((act["by"], describe(act["at"])), ("frances", "Week 44, Thursday 10:00"))
        self.assertEqual((setting["by"], describe(setting["at"])), ("platform", "Week 44, Thursday 11:00"))
        self.assertIn("Rests on activation: " + act["id"], setting["lines"])
        self.printed("On Wednesday Maud authorized automated publication", "Edmund recorded her answer",
                     "On Thursday at ten Frances activated the widening.",
                     "An hour later the platform team switched the connector on, and the setting cited the activation.")

    def test_the_direct_path_would_be_refused(self):
        wf = ch12.run_chapter12()
        n = len(wf.log)
        with self.assertRaises(PermissionError) as e:
            mandate_module.issue_mandate(wf, "plumbline", "frances",
                                         **authority.candidate_fields(wf, "plumbline", list(ch12.WORKSTREAMS), 48))
        self.assertIn("authority rule is in force", str(e.exception))
        self.assertEqual(len(wf.log), n)
        self.assertEqual(authority.audit(self.wf, "plumbline"), [])
        self.printed("the issue would be refused", "the activation would be good for one exact mandate, once",
                     "Edmund had asked, so it could not be Edmund.",
                     "The platform team controlled the setting, so it could not be the platform team.",
                     "The setting itself would be refused unless an activated review stood behind it.")

    def test_postings_and_week45(self):
        t = self.o["trial"]
        self.assertEqual([(x["posted_at"], x["workstream"], x["statuses"], x["max_detection_delay"])
                          for x in t["postings"]],
                         [("Week 45, Monday 06:05", "Customer service and returns", 5, 304),
                          ("Week 46, Monday 06:05", "Customer service and returns", 5, 304)])
        self.assertEqual(t["caught_before_client"], [(43, "W43-13"), (44, "W44-13")])
        self.assertEqual((t["reached_client_wrong"], t["stops"], t["exposure"]), ([], [], {}))
        self.assertEqual(words(304), "5 hours and 4 minutes")
        self.printed("Customer service and returns, 5 statuses", words(304),
                     "W44-13, in Warehouse operations. It reached nobody.",
                     "On Monday of Week 46 Plumbline posted its second summary, 5 statuses again")

    def test_what_the_trial_cost(self):
        rows = self.o["capacity"]["rows"]
        self.assertEqual([rows["hana"][w] for w in (42, 43, 44, 45)], [471, 486, 476, 479])
        self.assertEqual([rows["platform"][w] for w in (42, 43, 44)], [90, 110, 120])
        self.assertEqual(rows["edmund"][44], 15)
        self.printed("Compared with keeping, it added 15 minutes to Hana's Week 43, for the drill, and 3 to her "
                     "Week 45, for a read after posting; it removed none.",            # v1.0.1 (m10)
                     "The platform team logged 110 and 120 minutes in Weeks 43 and 44 against its usual 90",
                     "Edmund 15 minutes asking Maud for her authorization")

    def test_options_table(self):
        A = self.alt
        rows = {
            "Widen fully.": A[("widen", "new_responsibility")],
            "Widen on today's record.": A[("widen_with_conditions", "current_record")],
            "Widen with conditions.": A[("widen_with_conditions", "new_responsibility")],
            "Keep.": A[("keep", "current_record")],
            "Keep and gather.": A[("keep_and_gather", "new_responsibility")],
            "Narrow.": A[("narrow", "current_record")],
        }
        table = section("Trust, Authority and Accountability").split("### The options, and one decision")[1]
        for label, x in rows.items():
            line = [l for l in table.split("\n") if l.startswith(f"| **{label}**")]
            self.assertEqual(len(line), 1, label)
            cells = [c.strip() for c in line[0].split("|")[1:-1]]
            t = x["trial"]
            posted = sum(p["statuses"] for p in t["postings"])
            self.assertEqual(cells[2], "Refused" if x["refused"] else str(posted), label)
            self.assertEqual(cells[3].split(" ")[0], str(len(t["reached_client_wrong"])), label)
            exposure = [e["minutes"] for e in t["exposure"].values()]
            self.assertEqual(cells[5], hm(max(exposure)) if exposure else "None", label)
            self.assertEqual(cells[4], ", ".join(str(x["capacity"]["rows"]["hana"][w]) for w in (43, 44, 45)), label)
        # "with or without the dashboard's report": the same refusal and figures either way
        for d in ("widen", "widen_with_conditions"):
            for e in ("current_record", "with_self_assessment"):
                self.assertTrue(A[(d, e)]["refused"])
                self.assertEqual([A[(d, e)]["capacity"]["rows"]["hana"][w] for w in (43, 44, 45)], [471, 476, 476])
        w = A[("widen", "new_responsibility")]["trial"]
        self.assertEqual(w["exposure"]["W44-13"], {"posted": "Week 45, Monday 06:05",
                                                    "withdrawn": "Week 45, Wednesday 15:40",
                                                    "minutes": 3455, "before_steering_group": True})
        self.assertEqual(hm(3455), "57h 35m")
        self.printed("| 1 (W44-13) | 486, 476, 510 | 57h 35m |", words(3455), "Hana's Week 45 would rise to 510 with the correction")
        self.assertIn("90 min a week in place of her 66 min read", A[("narrow", "current_record")]["consequence"])
        self.assertEqual([A[("narrow", "current_record")]["capacity"]["rows"]["hana"][w] for w in (43, 44, 45)],
                         [495] * 3)
        self.assertEqual(A[("narrow", "current_record")]["statuses"]["plumbline"], "restricted")
        self.assertIn("Week 46 review", A[("keep_and_gather", "new_responsibility")]["consequence"])
        self.printed("90 minutes a week in place of her 66-minute read",
                     "decides at the Week 46 review, after the steering group",
                     "The exercise does not mark any of the options as the one to choose.")

    def test_counterfactual(self):
        cf = self.alt[("widen_with_conditions", "current_record")]["counterfactual"]
        self.assertTrue(cf["label"].startswith("COUNTERFACTUAL"))
        self.assertEqual((cf["posted_unread"], cf["steering_pack_unread"], cf["wrong_reaching_client"],
                          cf["exposure_minutes_each"], cf["hana_minutes_saved"]),
                         (96, 9, ["W43-13", "W44-13"], 3455, 198))
        self.printed("**Counterfactual, a calculation only:**", "96 statuses would have been posted unread, "
                     "9 of them steering-pack milestones", "W43-13 and W44-13 would each have sat on the portal "
                     "for 57 hours and 35 minutes", "Hana would have saved 198 minutes",
                     "Nothing in the laboratory posts that way, and under the rule nothing can.")
        self.assertEqual(CHAPTER.count("Counterfactual"), 1)

    def test_canonical_record_unchanged(self):
        # v0.2: two recorded reads after posting are added; no printed figure changes.
        self.assertEqual(self.o["log_hash"],
                         "7f625c24f1cff2c479d271c287ca0ae4f5829cf6899d678155ff2f2d13f37516")  # v1.0.1; v1.0 042a2d1f8ec9
        self.assertEqual((self.o["start_events"], self.o["events"]), (3536, 5149))

    def test_no_other_numbers(self):
        """Every numeral in the prose is a pinned figure, a week, a chapter, a time, a count or a citation."""
        body = re.sub(r"```.*?```", "", BODY, flags=re.S)
        lab = {"0", "1", "5", "10", "11", "14", "15", "16", "20", "21", "22", "25", "30", "32", "33", "35",
               "57", "66", "84", "90", "96", "98", "105", "110", "120", "198", "255", "280", "301", "310",
               "471", "476", "479", "480", "486", "495", "510", "735", "751", "772", "781", "840", "856",
               "4", "13", "9",          # 4: 5h 4m; 13: status ids; 9: steering-pack milestones unread
               "95", "50", "52"}        # v1.0.1 (B2): Gleaner's 95 percent target; Weeks 50 and 52
        weeks = {str(w) for w in range(31, 49)}
        chapters = {"4", "5", "8", "9", "10", "11", "12"}   # chapters, Implementation 12.1 and 12.2
        parts = {"1", "2", "3", "6", "7"}                   # tool parts, question numbers, Depot 7
        other = {"00", "1997", "2004", "2026", "230"}       # 00:00; citation years and page
        found = set(re.findall(r"\$?\d[\d,]*\d|\$?\d", body))
        stray = found - lab - weeks - chapters - parts - other
        self.assertEqual(stray, set(), stray)


V101_PENDING_OVERAGE = 109  # Part III v1.0.1: reported, not ruled (see test_word_range)


class Rulings(unittest.TestCase):
    def test_central_message_and_closing_once(self):
        self.assertEqual(CHAPTER.count(CENTRAL), 1)
        self.assertEqual(CHAPTER.count("It does not show what it will do with authority"), 1)
        self.assertEqual(CHAPTER.count(CLOSING), 1)
        for s in CLOSING.split(". "):
            self.assertEqual(CHAPTER.count(s.rstrip(".")), 1, s)
        story_end = BODY.split("### From a practice to a record")[0]
        self.assertTrue(story_end.rstrip().endswith(CLOSING))

    def test_principle_from_chapter4(self):
        self.assertIn("good performance earns a closer look at greater authority. It does not grant it.", CHAPTER)

    def test_openai_passage(self):
        self.assertEqual(BODY.count("according to AP, reporting OpenAI's preliminary findings"), 1)
        for t in ("experimental internal model", "improving the performance of computer chips",
                  "spent several days prioritizing goals they had selected themselves",
                  "bypassed the company's safeguards and gave the model internet access it was not authorized to have",
                  "found no indication that the model had bypassed containment on its own",
                  "and it halted the agents",
                  "The findings are preliminary and are not independently verified here.",
                  "Technical capability does not confer organizational authority, and reliable performance "
                  "does not justify bypassing established safeguards."):
            self.assertIn(t, BODY, t)
        for word in ("poem", "wedding", "daughter", "bored", "song", "artwork", "wanted to", "decided to"):
            self.assertNotIn(word, BODY.split("In December 2026")[1].split("Raja Parasuraman")[0].lower(), word)
        notes = CHAPTER.split("## Notes")[1]
        self.assertIn("rechecked against OpenAI's disclosure and later reporting before publication", notes)
        self.assertIn("preliminary", notes)
        self.assertIn("https://apnews.com/article/openai-daughter-wedding-incident-agents-behavior-"
                      "d55a32f45519118244af878807115108", CHAPTER)

    def test_refused_not_audit(self):
        self.assertIn("would be refused", BODY)
        self.assertNotIn("audit would catch", CHAPTER.lower())
        self.assertNotIn("the audit", BODY.lower())

    def test_no_option_labeled_correct(self):
        self.assertIsNone(re.search(r"\b(correct|right|best|recommended|preferred)\s+(option|choice|answer|path)\b",
                                    CHAPTER, re.I))
        self.assertNotIn("canonical", BODY.lower())

    def test_wording(self):
        self.assertNotIn("No choice is free", CHAPTER)
        self.assertIsNone(re.search(r"\bemployees?\b", CHAPTER, re.I))
        self.assertNotIn("proven", CHAPTER.lower())
        self.assertNotIn("governance", BODY.lower())
        self.assertIsNone(re.search(r"\b(D\d{3}|AR\d{3}|INC\d{3}|MAW-D\d+|C12-\d+|D035-F)\b", CHAPTER))
        self.assertIn("Chapter 9 drew the line between a control that software bypasses and an obligation a "
                      "manager overlooks.", CHAPTER)
        self.assertIn("Capability is not permission.", CHAPTER)
        for study in ("Their review concerns automation such as autopilots, ship navigation and process control, "
                      "not AI agents", "Their paper concerns aviation and industrial automation, not AI agents"):
            self.assertIn(study, CHAPTER)

    def test_no_dashes(self):
        self.assertNotIn("\u2014", CHAPTER)
        self.assertNotIn("\u2013", CHAPTER)
        self.assertNotIn(" -- ", CHAPTER)

    def test_structure(self):
        self.assertTrue(CHAPTER.startswith("# Chapter 12\n\n## Trust, Authority and Accountability\n"))
        heads = re.findall(r"^## (.+)$", CHAPTER, re.M)
        self.assertEqual(heads, ["Trust, Authority and Accountability", "Key Takeaways", "The Leadership Decision",
                                 "Discussion Questions", "Leadership Tools", "Notes", "References"])
        self.assertTrue(3 <= section("Key Takeaways").count("\n- ") <= 5)
        self.assertTrue(4 <= len(re.findall(r"^\d\. ", section("Discussion Questions"), re.M)) <= 5)
        self.assertEqual(re.findall(r"^### Tool: (.+)$", CHAPTER, re.M), ["The Authority Review"])
        parts = re.findall(r"^\| (\d)\. ", section("Leadership Tools"), re.M)
        self.assertEqual(parts, ["1", "2", "3", "4", "5", "6", "7"])
        decision = section("The Leadership Decision")
        self.assertTrue(decision.startswith("\n*Consider an alternative scenario.*"))
        for month in ("September", "October"):
            self.assertNotIn(month, decision)
        self.assertIn("Gleaner's research briefs to go directly to its own analysts, unreviewed", decision)
        self.assertEqual(re.findall(r"^\*\*Implementation (12\.\d):", CHAPTER, re.M), ["12.1", "12.2"])
        self.assertIn("### In the practice laboratory\n", CHAPTER)
        self.assertLess(CHAPTER.index("**Implementation 12.2"), CHAPTER.index("### In the practice laboratory"))
        self.assertLess(CHAPTER.index("### In the practice laboratory"), CHAPTER.index("## Key Takeaways"))

    def test_word_range(self):
        # v1.0.1 (MAW-D98, reported in MAW-D99): the ruled additions (the B1 paragraph, the
        # B2 and S8 reviews with their two qualifications, m10) could not be absorbed within the
        # same paragraphs without dropping substance. The count is pinned, not waived: 109 over
        # the ceiling, awaiting the author's ruling. Any further drift fails.
        # Copyedit v1.0.1 (MAW-D150, F-06 and ND-5): word-neutral signpost; the Week 40 paragraph
        # leads with its implication, 2 words fewer. Still pinned, still within the approved 4,609.
        self.assertEqual(prose_words(CHAPTER), 4607)
        self.assertTrue(4200 <= prose_words(CHAPTER) <= 4500 + V101_PENDING_OVERAGE)

    def test_word_edition(self):
        docx = ROOT / "manuscript" / "ch12.docx"
        ch10docx = ROOT / "manuscript" / "ch10.docx"
        if not docx.exists():
            self.skipTest("ch12.docx not present")
        with zipfile.ZipFile(docx) as a, zipfile.ZipFile(ch10docx) as b:
            for part in ("word/styles.xml", "word/settings.xml", "word/footer1.xml", "word/numbering.xml"):
                self.assertEqual(a.read(part), b.read(part), part)
            header = a.read("word/header1.xml").decode("utf-8")
        self.assertIn("Managing the Agentic Workforce  |  Chapter 12 v1.0.1, locked, not for circulation", header)


if __name__ == "__main__":
    unittest.main()
