# REVIEW-342 — evidence for the decision on PR #342 (not merged, not edited)

Date: 2026-12-03
Writer: Perplexity Computer, self-reported model Claude Fable 5.2, operator Perplexity app
Work order: `WORK_ORDER_as_relayed.md` (drafted by Muse, pasted by the user)
Reviewed: PR #342, draft, branch `claude/preexisting-test-breaks`, head 341b60dd,
3 commits by Claude (self-reported Claude Opus 5.5), 2026-11-30, merge-base b40dfdee,
64 commits behind main f4efb0bc. GitHub reports it mergeable.
Independence: reviewer and author are the same model family under different operators.
By the routine's rule (independence by model) this is not an independent second reader.

Nothing on `claude/preexisting-test-breaks` was changed. This folder is the only thing written.

## 1. Files changed in #342 (9 files, +291 / −24; line numbers are the new side)

- `KNOWN_RED.md` (pin block near 1396–1411; appended 1602–1669): removes 6 pins
  (3 crediting-rate `rm.*` pins, 3 `cg.duplicate tools/known_answer.py::*` pins) and appends
  "### 19.9 Pass of 2026-11-30" and "## 22. 2026-11-30 — rule (d)".
- `grounding-layers/ai_observer_state.py` (11–14, 29–31): guards the psutil import; memory and
  cpu usage read None when psutil is absent.
- `grounding-layers/l_epsilon_epistemic.py` (27–28, 142, 166, 190): moves matplotlib and scipy
  imports to the places that use them.
- `instrument-index/GAPS.md` (new, 1–26): labels gap INX-01-COVERAGE-SELFTEST-ABSENT
  (`test_index.py` was never committed); label only, no repair.
- `tests/test_compile_gate.py` (44–62, 116–118, 155–173): adds `is_excerpt()`, a content-based
  exemption (header `# Excerpt of `, every non-blank line numbered `N| ` or `...`), reports those
  files as SKIP, and adds `test_excerpt_exemption_is_content_bound`.
- `tests/test_study_watch.py` (64–78): removes `test_opens_a_pull_request` and adds
  `test_pushes_a_branch_and_opens_an_issue_linking_it` and
  `test_does_not_create_a_pull_request_itself`.
- `tools/known_answer.py` (984–988, 1002–1006, 1020–1024): renames the 3 earlier shadowed
  function copies to `<name>__shadowed_first_copy`; nothing deleted.
- `tools/known_red_check.py` (194–197, 285, 294–302, 433–438): rows that `run_manifest` cannot
  verify in the current clone read NOT_CHECKED; one selftest case added.
- `tools/run_manifest.py` (283–315, 329–345, 368–379, 387–390, 645, 654–655, 661–690): adds
  rule (d): a redirect under `<folder>/archive/<sha>/` is resolved with
  `git cat-file -e <sha>:<target>` and reads RESOLVES_AT_COMMIT, ARCHIVED_TARGET_MISSING, or
  ARCHIVE_UNVERIFIABLE_HERE (the last stays a violation); selftest cases added.

## 2. The 5 causes #342 records, against WO-8-FAILURES

Log: `audit/2026-12-03/logs/unittest-discover-after-resync.log` (line of the FAIL header).
All five agree on cause.

- Item 1, `tests/test_compile_gate.py::test_every_py_file_compiles`, log line 9429.
  Cause: 12 Grok packet excerpts, numbered text saved under `.py`. AGREE.
- Item 2, `tests/test_compile_gate.py::test_no_module_binds_a_toplevel_name_twice`, line 9465.
  Cause: 8 duplicate top-level names. AGREE. #342 takes 8 to 5 by rename; test stays red.
- Item 6, `tests/test_run_manifest.py::test_no_redirect_names_a_target_that_is_missing`, line 9584.
  Cause: redirects name missing targets. AGREE. #342 takes missing 4 to 3; test stays red.
- Item 7, `tests/test_run_manifest.py::test_the_one_known_violation_is_pinned`, line 9603.
  Same cause as item 6. AGREE. Test stays red.
- Item 8, `tests/test_study_watch.py::test_opens_a_pull_request`, line 9635.
  Cause: PR #340 replaced the PR step with a branch push plus an issue. AGREE.

Items 3, 4, 5 (fitness-bin, lines 9509 / 9542 / 9551) are not in #342; they are in #367.

## 3. Item 8

- Old assertion: `self.assertIn("gh pr create", _uncommented(WORKFLOW))`.
- New assertions: `git push -u origin "$branch"`, `gh issue create`, and `compare` are present in
  the uncommented workflow; separately `assertNotIn("gh pr create", ...)`.
- Why the old one is stale: PR #340 (merged 2026-11-24 by JinnZ2, option (b): Actions is not
  permitted to create pull requests) removed `gh pr create` from the workflow. The old test
  asserts text that the merged workflow no longer has.
- What the new ones check: the workflow pushes a branch, opens an issue that carries a compare
  link, and does not create a PR itself.
- Probes I ran: putting `gh pr create` back in place of `gh issue create` fails both new tests;
  adding `gh pr merge --auto` fails the existing `test_no_merge_invocation`.

## 4. Test edited to pass, or code fixed so the existing test passes

Tests edited so they pass (2):
- `tests/test_compile_gate.py` — item 1 goes green because the gate now exempts the 12 files.
  The 12 files are unchanged.
- `tests/test_study_watch.py` — item 8 goes green because the stale test is removed and replaced.

Code changed, existing tests unedited and still red (2):
- `tools/known_answer.py` rename — item 2 count 8 to 5.
- `tools/run_manifest.py` rule (d) — items 6, 7 missing count 4 to 3.

No existing test goes green in #342 from a code fix alone.

## 5. Touches

- CLAUDE.md: NONE
- preservation checker: NONE
- WO-R2 summary (`audit/2026-12-03/WO-R2-claude-catalogue-union.md`): NONE
- KNOWN_RED.md: YES — 6 pins removed, sections "19.9 Pass of 2026-11-30" and "22" appended.

## 6. Conflict with #367

NONE. #342 touches neither `tools/fitness_bin_self_test.py` nor
`tests/test_fitness_bin_self_test.py`. A real local merge of main + #342 + #367 was clean.

## Evidence for landing — runs I did

Command: `python3 -m unittest discover tests`. Extracts in `logs/`.

- #342 head 341b60dd alone: Python 3.14.8 → 206 tests, 6 failures (items 2, 3, 4, 5, 6, 7), exit 1.
  Python 3.12.15 → 206 tests, 3 failures (2, 6, 7), exit 1.
- main f4efb0bc + #342 (local merge): 3.14.8 → 206, 6 failures, exit 1. 3.12.15 → 206, 3 failures, exit 1.
- main + #342 + #367 (local merge): 3.14.8 → 207 tests, 3 failures (2, 6, 7), exit 1.
  3.12.15 → 207 tests, 3 failures, exit 1.
- Red before, passing after #342: `test_every_py_file_compiles`. `test_opens_a_pull_request` is
  gone; its two replacements pass. New `test_excerpt_exemption_is_content_bound` passes.
- The 3 that remain are exactly the ones KNOWN_RED pins as UNINTENDED.
- Compile gate on the merge: 1549 compiled, 0 red, 12 skipped (all under the blind-reader-void12
  Grok 2026-11-19 packets), 5 duplicates.
- Exemption probes: numbered excerpt → SKIP; header plus one unnumbered line → RED; header plus
  real broken code → RED; plain broken file → RED.
- `tools/known_answer.py`: the 3 names are referenced after the later definitions, so the later
  copies were already the live ones; known-answer tests pass in the suite.
- `run_manifest` on the merge, full clone: crediting row RESOLVES_AT_COMMIT (f168f79 holds
  `crediting-rate/test_crediting_v2.py`). Selftests: run_manifest 57 checks 0 failed,
  known_red_check 31 checks 0 failed.
- `known_red_check.py --suite` on main + #342 + #367, 3.14.8: 19 pins, 19 MATCH, 0 MISMATCH.
- grounding-layers, psutil absent: main → 495 run, 2 import errors; with #342 → 493 run, OK.

## Evidence against landing

- Contract change: rule (d) changes the redirect contract. KNOWN_RED 19.3 had left that untaken.
  #342 records it as "Decision (operator, 2026-11-30)". I cannot verify that record from here.
- Test edited to pass without fixing the files: item 1 (gate exemption). It is narrow and
  counter-tested, and the 12 skips are printed, but it is the route WO-8-FAILURES forbade for me.
- Test replaced: item 8. It matches the merged #340 workflow.
- ID collision: #342 adds "### 19.9 Pass of 2026-11-30"; main already has "### 19.9 Re-pin
  @46a849f". The new 19.9 also sits after section 21, and `tools/known_answer.py` comments cite
  "KNOWN_RED 19.9". Routine gate G4.
- KNOWN_RED 19.7 named removal of the 3 dead copies as the author's call; #342 renames and
  removes their 3 pins instead.
- Stale: 64 commits behind. Its recorded figure (206 tests, 3 failures) holds on 3.12; on 3.14
  without #367 it is 6 failures.
- Shallow clone: the crediting row reads ARCHIVE_UNVERIFIABLE_HERE and stays a violation, but
  `known_red_check` shows it NOT_CHECKED and VERDICT PASS (21 pins, 16 MATCH, 5 NOT_CHECKED).
  Main already has this convention (25 pins, 22 MATCH, 3 NOT_CHECKED, PASS).
- No probe I ran showed a change hiding a real failure.

## Recommendation (the decision is hers)

The evidence supports landing #342 after two things, in this order:
1. She confirms the two decisions it records: rule (d), and exempting the 12 excerpts by content
   rather than renaming them.
2. Claude resyncs the branch to main and renumbers the second 19.9 heading (and the comments
   that cite it), then reruns.
Then #367 after it, resynced by me.

## Tests that would change the recommendation

- Any file outside the 12 excerpts reported SKIP by the compile gate.
- Any known-answer value changing between main and the #342 rename.
- A shallow clone reading the crediting row as MATCH or resolved.
- Her saying the 2026-11-30 decision was not hers.

## What this does not establish

- #342's own pytest figures ("518 pass, 7 FAIL"); no pytest here.
- Behaviour on Python 3.11 or 3.13.
- The content of the test at f168f79, only that the path exists there.
- That the WO-R2 union is reviewed. That other folders are tested.
- That #342 after resync behaves as the local merges did; that is Claude's rerun.

## Corrections to the order

- "#342 holds test assertion fix for item 8": it replaces the test with two new ones; the old
  assertion survives only in a comment.
- "Items 1, 2, 6, 7, 8 remain": #342 turns 1 and 8 green; 2, 6, 7 stay red after it.
