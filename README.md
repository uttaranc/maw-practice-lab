# Managing the Agentic Workforce: practice laboratory (Stage 1)

Companion software for *Managing the Agentic Workforce* by Uttaran Chakrabarti (Writ & Ledger Books).
This repository will be published with the book, with a release tag that matches the edition (this
release candidate: `book-v1.0-rc1`). Educational and illustrative only; not production-ready or
certified. All people, organizations, agents and figures are fictional.

Requirements: Python 3.11 or later. No other packages, accounts or internet connection.

## Run a chapter exercise (from this folder)

    python -m exercises.ch01_inventory     # Chapter 1: the inventory and its owners
    python -m exercises.ch02_delegation    # Chapter 2: what to delegate, and the baseline
    python -m exercises.ch03_workmap       # Chapter 3: the work map and reviewers' hours
    python -m exercises.ch04_onboarding    # Chapter 4: onboarding Gleaner and Plumbline
    python -m exercises.ch05_objectives    # Chapter 5: setting Plumbline's goals
    python -m exercises.ch06_review        # Chapter 6: the Week 26 review
    python -m exercises.ch07_changes       # Chapter 7: an outside change, and restoring authority
    python -m exercises.ch08_incidents     # Chapter 8: when Plumbline gets it wrong
    python -m exercises.ch09_review        # Chapter 9: the hybrid team meeting
    python -m exercises.ch10_disagreement  # Chapter 10: when humans and agents disagree
    python -m exercises.ch12_authority     # Chapter 12: when to widen, keep or narrow authority
    python -m exercises.ch13_economics     # Chapter 13: the economics of your agentic team
    python -m exercises.ch14_portfolio     # Chapter 14: scaling without losing control
    python -m exercises.ch15_first_90_days # Chapter 15: your first 90 days

Each exercise asks for the manager's decisions, or takes them as options (see the top of each file).

Chapter 11 has no exercise by design.

## Run every test

From this folder, in a clean environment (Python 3.11 or later, nothing else installed):

    python3 -m unittest discover -s tests -t .

Expected for this edition (book copyedit release v1.0.1, integrated edition v1.0 RC): 1,136 tests,
all passing (0 failures, 0 errors, 0 skipped). The manuscript fingerprints the tests check are in
`LOCKS.md`, section "Copyedit release v1.0.1".

## Release history

Parts I and II final release v1.0.2: 330 tests, all passing (308 chapter tests, 20
cross-chapter integration tests in `tests/test_integration_parts1_2.py`, and 2 release tests for the
Chapter 6 capacity ruling in `tests/test_release_v1_0_2.py`).
Release v1.0.3 adds 1 test (`tests/test_release_v1_0_3.py`): 331 in all for Parts I and II.
Release v1.0.5 adds 1 test (`tests/test_release_v1_0_5.py`): 332 for Parts I and II.
Release v1.0.6 adds 10 tests (`tests/test_release_v1_0_6.py`): 342 for Parts I and II. Once the
authority rule is recorded, `mandate.issue_mandate` refuses any widening that does not cite an
approved authority activation bound to the exact change; before it, behavior is unchanged.
Release v1.0.7 (code only) adds `tests/test_release_v1_0_7.py`. Once the retirement rule is
recorded, every path to retired (`registry.retire`, `mandate.change_status`,
`portfolio.complete_retirement`) consults `safeguard.retirement_holds`, and an active central
restriction is a hold in `safeguard.outstanding`; before the rule, and for suspension, behavior
is unchanged.
Release v1.0.8 (code only, with Chapter 15 Part A) adds `tests/test_release_v1_0_8.py`. Once a
role change is recorded (`portfolio.record_role_change`), it supersedes that person's Chapter 3
plan line from its week: `portfolio.capacity_of`, `reviewer_load`, `transfer_review`,
`review.workforce_view`, `over_plan`, `last_measured` and `projected` read the capacity the new
team recorded for the new role (`record_capacity` with `from_week`), or none, never the old line.
A second review transfer to the same receiver now adds to the first, and a giver keeps any rest
of their allocation. Before any role change, dated capacity, second transfer to one receiver or
partial transfer is on the record, every figure is as Chapters 1 to 14 print it.
Release v1.0.9 (code only, with Chapter 15 v0.2, C15-08) changes `maw/modules/review.py` only.
A person's escalation contact (`review.escalation_contact`, read by `obligations` in place of
`MANAGER`) and a movable task's holder (`review.holder`) now follow a recorded move
(`review.move_escalation_contact`, `review.hand_over_task`), made while the holder's recorded
role change is in effect and naming the receiver and the handover. No minutes move with it. Before
any such move is on the record, `MANAGER`, the Week 26 holder and every allocation read exactly
as before: all 437 earlier canonical and variant records are byte-identical.

## Contents

- `maw/core`: shared workforce record, decisions, event record, simulated clock, validation, and the one
  restoration safeguard consulted on an agent's routes back to active (see Known limitations)
- `maw/modules`: Chapter 1 registry; Chapter 2 delegation; Chapter 3 workmap; Chapter 4 mandate, policy,
  exceptions; Chapter 5 objectives; Chapter 6 scorecard; Chapter 7 changes; Chapter 8 incidents;
  Chapter 9 review; Chapter 10 conflicts; Chapter 12 authority; Chapter 13 economics; Chapter 14
  portfolio; Chapter 15 simulation (the 90-day pilot: sequence, day-90 reading, decision, score)
- `maw/sim`: the Kellbrook story (`kellbrook_part1` Weeks 1 to 9, `kellbrook` Chapter 4, then `kellbrook_ch5`
  to `kellbrook_ch15`)
- `exercises`, `tests`
- `manuscript`: the locked text of the Introduction, Chapters 1 to 15 and the Closing, used by the tests that
  check every printed listing and figure against the code
- `results`: lock records and canonical exercise outputs

## Status

Book copyedit release v1.0.1 (December 24, 2026): controlled production copyedits to the text of
Chapters 1 to 15 (US English, one pronoun, one repeated sentence, two set phrases, reference page
ranges, the opening signposts of Chapters 11 to 15, and seven localized edits to number-dense
passages). No laboratory code, canonical output or event log changed. 1,136 tests, all passing.
The locked originals are kept in `results/locked_v1.0_originals/`. See `LOCKS.md`.

Earlier status, kept as history:

Parts I and II (Chapters 1 to 8) frozen at v1.0.2, the integrated final release (v1.0 and v1.0.1 kept as
historical baselines). See `LOCKS.md` for fingerprints.

Chapter 9 (Part III) locked at v1.0: 410 tests in all, all passing.
Chapter 10 locked at v1.0: 495 tests in all, all passing.
Chapter 11 locked at v1.0 (no exercise by design): 511 tests in all, all passing.
Release part2-v1.0.6 (code only; no manuscript changed): 575 tests in all, all passing (342 Parts I
and II, 79 Chapter 9, 84 Chapter 10, 16 Chapter 11, 54 Chapter 12 Part A, not yet locked).
Chapter 12 locked at v1.0 (`python -m exercises.ch12_authority`): 625 tests in all, all passing (342 Parts I
and II, 79 Chapter 9, 84 Chapter 10, 16 Chapter 11, 104 Chapter 12).
Chapter 13 (Part IV) locked at v1.0 (`python -m exercises.ch13_economics`): 743 tests in all, all passing (342 Parts I
and II, 79 Chapter 9, 84 Chapter 10, 16 Chapter 11, 136 Chapter 12 with the Part III v1.0.1 correction, 86 Chapter 13).
Release v1.0.7 and Chapter 14 Part A (laboratory only, not locked; `python -m exercises.ch14_portfolio`):
the 743 earlier tests unchanged and passing, plus Chapter 14's tests (`test_portfolio`,
`test_release_v1_0_7`, `test_ch14_figures`, `test_integration_ch14`).
Chapter 14 Part A v0.2 (corrections C14-06 to C14-10, MAW-D109) adds `test_ch14_corrections`.
The canonical run is staged retirement with Relay's reminders treated as cannot_be_established.
Chapter 14 locked at v1.0 (`python -m exercises.ch14_portfolio`): 877 tests in all, all passing (743
earlier, 134 Chapter 14). See `results/CH14_LOCK_RECORD.txt`.
Release v1.0.8 and Chapter 15 Part A (laboratory only, not locked; `python -m
exercises.ch15_first_90_days`): the 877 earlier tests unchanged and passing, plus Chapter 15's
tests (`test_release_v1_0_8`, `test_simulation`, `test_ch15_scoring`, `test_ch15_figures`,
`test_integration_ch15`, `test_ch15_regression`). Chapter 15 v0.2 (corrections C15-06 to C15-12,
MAW-D124) adds `test_ch15_v02_corrections` and release v1.0.9. The canonical day-90 decision is
settled: keep all three agents, with the next review in Week 78. The exercise scores nine
decisions and, separately, passes or fails the final decision.
Chapter 15 locked at v1.0 (`python -m exercises.ch15_first_90_days`): 1,088 tests in all, all passing
(877 earlier, 211 Chapter 15). See `results/CH15_LOCK_RECORD.txt`.

## Known limitations

This is educational code. Its safeguards apply to the paths named in this file, inside this
laboratory; nothing here claims that enforcement is universal across all automated systems.
Two engineering limits are recorded and not fixed (Chapter 14 Part A, C14-10):

1. Chapter 8's locked incident code cannot classify or close an incident for an agent with no
   mandate. `incidents.missing` and `incidents.required_status` read `mandate.stopping_rule`, and
   an agent with no mandate has none, so the closure checks fail (`AttributeError`). In the
   Chapter 14 alternative that treats Relay's reminders as not authorized, INC002 therefore stays
   open and unclassified. The canonical run opens no incident.
2. The restoration safeguard does not cover Chapter 1's resume path for workflows and
   assistants. `registry.resume` returns a workflow or an assistant to active on an owner and
   evidence alone, without consulting `safeguard.outstanding`; only agents pass through
   `mandate.change_status` and the safeguard. For this reason `portfolio.central_restriction`
   accepts agent entries only.

Both are pinned, as limits, by `tests/test_ch14_corrections.py` (`C1410KnownLimitations`).

Chapter 15 records two more, neither of them a capacity path (C15-04):

3. The Harrowmere engagement is not run after the handover on Tuesday of Week 53 (MAW-D118
   ruling 6). Frances's open items stay hers and are reported as "Harrowmere team, outside this
   simulation", never completed; the four Gleaner briefs of Friday of Week 52 whose first reviews
   Chapter 14 dropped at the end of December are reported as awaiting review, now the
   consultant's.
4. `review.record_review` is Frances's Harrowmere review (its team, managers and carry rule are
   that team's), and every `weekly_review` decision counts toward every obligation's carry rule.
   Hana's weekly review is therefore recorded as `team_review`, read by person and by date from
   the same functions, so that it never carries or escalates Frances's items.
