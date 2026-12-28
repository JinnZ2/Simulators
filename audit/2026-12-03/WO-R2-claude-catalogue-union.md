# WO-R2: CLAUDE.md catalogue union record (2026-12-03)

Agent: Perplexity (Operator: Perplexity app, Perplexity Computer).
Model: GLM 5.3 (self-report; not a Claude model).
Session: https://www.perplexity.ai/computer/tasks/2eeab17f-aaec-46a4-a31f-47c2eb0b2d15
Order: WO-R2, owner message 2026-12-03 11:29 CST ("catalogue union, decided
by evidence 2026-12-03").

## 1. The union (item 1)

PR #249's CLAUDE.md delta was exactly three added lines (archived verbatim in
conflict-review/simulators-pr-249-20261202/evidence/original-catalogue-additions.diff):
the model-relay top-index entry, and the optical-switching-constraint-chain
and scope-audit-lab catalogue entries later in the file.

Applied to this branch (commit on this branch, on top of 5a09fca9):

- Top index: every main entry kept in place, byte-unchanged; the original
  model-relay entry inserted AFTER main's entries (immediately after the
  `tools/` entry, the last top-index entry, before the `## Reconciliation
  and conventions` break) — per the order's placement instruction, not at
  its original mid-list position.
- Later list: the optical-switching-constraint-chain and scope-audit-lab
  entries inserted at their original anchor (immediately after the
  `habitat-lag-dependency/` entry). These two lines were not part of the
  Git conflict (main did not touch that region), so the union keeps them at
  their original positions. This is my reading of "catalogue union": the
  union of main's catalogue and #249's three catalogue lines, with the one
  conflicting insertion placed per the order's explicit instruction.

Result: CLAUDE.md = main's file + exactly the original three lines, verbatim;
no deletion, no edit (verified line-by-line by
audit/2026-12-03/checks/check_claude_union.py, 12/12 PASS).

## 2. Gates (raw logs in audit/2026-12-03/logs/)

- check_claude_union.py: 12 checks, 0 failed, exit 0.
- check_preservation.py (rerun as ordered):
  - With the union applied: VErDICT FAIL, exit 1. The failing assertion is
    the byte-identity of CLAUDE.md with main (checker line: `assert
    (REPO / 'CLAUDE.md').read_bytes() == git('show', main + ':CLAUDE.md')`),
    which the owner's union decision supersedes. The checker is dated
    evidence and was NOT edited.
  - Control, same tree with only the CLAUDE.md union stashed: VERDICT PASS,
    137 checks, 0 failed, exit 0 — i.e. the union is the only difference
    and every other preservation invariant still holds.
  - The FAIL line prints an empty reason because that assertion carries no
    message; the control run localizes the failure to the union.
- Known-answer gate (tests/test_known_answer_gate.py): 23 tests, OK, exit 0.
- Full `python3 -m unittest discover tests`: 204 tests, 8 failures, exit 1.
  Control run without the union (CLAUDE.md stashed): identical failure set —
  all 8 pre-exist on the branch head and are not caused by the union. They
  are pre-existing compile-gate / self-test failures in other folders
  (blind-reader-void12, earth_economics, fitness-bin), named here, not
  fixed here (out of WO-R2 scope).
- agent_preflight.py (local, with Manus's SAL/OSC id regexes): HOLD before
  resync — G1 behind origin/main by 37 commits (main advanced since the
  branch's base aba60ef; none of the 37 commits touch CLAUDE.md, and
  tools/known_answer.py / tests/test_known_answer_gate.py differ only by
  #249's own additions). Resolution: merged origin/main into the branch
  (resync per the routine), reran preflight (log:
  agent-preflight-after-resync.log).
- CI: this repository has a pull_request-triggered agent-preflight workflow
  (.github/workflows/agent-preflight.yml). Pushing to the PR branch makes CI
  REPORT; the check result is recorded on PR #353. Not NOT_REPORTED.

## 3. Post-resync rerun (after merging origin/main, commit 3c2520b6)

All gates rerun on the resynced head (raw logs, *-after-resync.log):

- check_claude_union.py: 12/12 PASS, exit 0 (union intact; main's 37 new
  commits do not touch CLAUDE.md).
- check_preservation.py: with union FAIL (same superseded assertion);
  control with main's CLAUDE.md restored: PASS 137/137.
- Known-answer gate: 23 tests, OK, exit 0.
- agent_preflight.py (Manus's SAL/OSC id regexes): PASS — G1=PASS, G3=PASS
  (overlaps with open PRs #260, #249, #248 and their branches named as
  notes), G4=PASS, G5=PASS.
- Full unittest discovery: 204 tests, the same 8 pre-existing failures
  (identical failure set to the pre-union control), exit 1 for those.
- CI: push to the PR branch triggers .github/workflows/agent-preflight.yml
  (pull_request: synchronize); the check result is recorded on PR #353.

## 4. What this does not establish

- No independent semantic review of #249's content; the union is a
  catalogue/text operation, not a scientific verdict.
- The 8 pre-existing test failures are named, not repaired.
- Overlaps with open PRs #248, #342 and branch claude/skill-drain-simulator
  (#249 itself) are named in the PR body; #249 closes as superseded by the
  same owner order. Any later overlapping PR must resync after this merge
  (routine rule).
