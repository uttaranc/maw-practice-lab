# Managing the Agentic Workforce: practice laboratory (Stage 1)

Companion software for *Managing the Agentic Workforce* by Uttaran Chakrabarti (Writ & Ledger Books).
Private repository. Educational and illustrative only; not production-ready or certified. Release timing
is the author's decision. All people, organizations, agents and figures are fictional.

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

Each exercise asks for the manager's decisions, or takes them as options (see the top of each file).

## Run every test

    python -m unittest discover -s tests -t .

Expected at the Parts I and II final release v1.0.2: 330 tests, all passing (308 chapter tests, 20
cross-chapter integration tests in `tests/test_integration_parts1_2.py`, and 2 release tests for the
Chapter 6 capacity ruling in `tests/test_release_v1_0_2.py`).
Release v1.0.3 adds 1 test (`tests/test_release_v1_0_3.py`): 331 in all for Parts I and II.
Release v1.0.5 adds 1 test (`tests/test_release_v1_0_5.py`): 332 for Parts I and II.
Release v1.0.6 adds 10 tests (`tests/test_release_v1_0_6.py`): 342 for Parts I and II. Once the
authority rule is recorded, `mandate.issue_mandate` refuses any widening that does not cite an
approved authority activation bound to the exact change; before it, behavior is unchanged.

## Contents

- `maw/core`: shared workforce record, decisions, event record, simulated clock, validation, and the one
  restoration safeguard used on every route back to active
- `maw/modules`: Chapter 1 registry; Chapter 2 delegation; Chapter 3 workmap; Chapter 4 mandate, policy,
  exceptions; Chapter 5 objectives; Chapter 6 scorecard; Chapter 7 changes; Chapter 8 incidents
- `maw/sim`: the Kellbrook story (`kellbrook_part1` Weeks 1 to 9, `kellbrook` Chapter 4, then `kellbrook_ch5`
  to `kellbrook_ch8`)
- `exercises`, `tests`
- `manuscript`: the locked chapter text, used by the tests that check every printed listing against the code
- `results`: lock records and canonical exercise outputs

## Status

Parts I and II (Chapters 1 to 8) frozen at v1.0.2, the integrated final release (v1.0 and v1.0.1 kept as
historical baselines). See `LOCKS.md` for fingerprints.

Chapter 9 (Part III) locked at v1.0: 410 tests in all, all passing.
Chapter 10 locked at v1.0: 495 tests in all, all passing.
Chapter 11 locked at v1.0 (no exercise by design): 511 tests in all, all passing.
Release part2-v1.0.6 (code only; no manuscript changed): 575 tests in all, all passing (342 Parts I
and II, 79 Chapter 9, 84 Chapter 10, 16 Chapter 11, 54 Chapter 12 Part A, not yet locked).
Chapter 12 locked at v1.0 (`python -m exercises.ch12_authority`): 625 tests in all, all passing (342 Parts I
and II, 79 Chapter 9, 84 Chapter 10, 16 Chapter 11, 104 Chapter 12).
