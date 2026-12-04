# WO-8-FAILURES report (2026-12-03, PROPOSED)

Agent: Perplexity (Operator: Perplexity app, Perplexity Computer).
Model: Claude Fable 5.2 (self-report).
Session: https://www.perplexity.ai/computer/tasks/3850ace2-a673-4a6f-baa4-e27a0edb2a2e
Order: WO-8-FAILURES, relayed from Muse, pasted by the user 2026-12-03 14:43 CST
(verbatim in WORK_ORDER_as_relayed.md).
Based-on: main f4efb0bc. Interpreters here: Python 3.14.8 and Python 3.12.15.

Result in one line: 3 of the 8 repaired (one character, in tools/), 5 remain,
each with cause and the reason it remains. Suite after: 205 tests, 5 failures,
exit 1.

## 1. Corrections to the order as relayed

Dated notes beside the order, 2026-12-03. The order text is not edited.

- BASE. f4efb0b is itself the merge commit of PR #353, not a commit that #353
  is added to. Base = main f4efb0bc.
- Named folders. The order carries WO-R2's three folder names
  (blind-reader-void12, earth_economics, fitness-bin). Read from the logs, the
  8 sit in four test files and reach more paths than those: also
  grounding-layers/, play-sims/atmospheric-heating/, tools/known_answer.py,
  tools/fitness_bin_self_test.py (there is no fitness-bin folder),
  instrument-index/, archive/instrument-index/, crediting-rate/archive/f168f79/
  and .github/workflows/study-watch.yml.
- "Pre-existing". True of 5. The 3 fitness-bin failures exist only on
  Python 3.14: on Python 3.12.15 the same unrepaired file passes 19 of 19, and
  KNOWN_RED.md section 21 records 19 OK on 3.13. All three WO-R2 logs were run
  on 3.14.8 (each log prints it).
- Prior work not named in the order. Draft PR #342 (Claude,
  claude/preexisting-test-breaks, 2026-11-30) already records a cause for 5 of
  these 8 and edits the files that repair 2 of them. KNOWN_RED.md pins 3 of
  the 8 as known red with the choice parked for the owner (19.4, 19.6, 19.7).
- "Do not close #353 / #249 / #345 / #364". #353 was already merged and #249
  already closed at 2026-12-03 11:41 CST. #345 and #364 are notification
  issues the study-watch workflow opened. None of the four was touched.
- "Do not edit checker files to make failures pass". Kept. It is also why two
  of the five remain: the only repairs for them are an edit to a test file or
  an edit to archived / delivered files (section 4).

## 2. Task 1: the 8, in each of the three logs

Method: the block from the first `=====` line to `Ran N tests` cut out of each
log, repo and temp paths normalised, compared byte for byte. Record:
logs/three-log-comparison.txt.

- unittest-discover-tests.log: 204 tests, 8 failures.
- unittest-discover-control-without-union.log: 204 tests, 8 failures. Block
  byte-identical to the first.
- unittest-discover-after-resync.log: 204 tests, 8 failures. Same 8 names and
  same error text. One difference, twice: the compile gate's count line reads
  "compiled 1561 files" where the other two read "compiled 1554 files" (the
  resync brought in 7 more .py files).
- This session, main f4efb0bc, Python 3.14.8: 204 tests, 8 failures. Block
  byte-identical to after-resync.

So: the set is identical across the three logs, names and error text, apart
from that one file count. WO-R2's "identical failure set" holds.

The 8 (all FAIL, 0 ERROR), file :: test, error as printed:

1. tests/test_compile_gate.py :: test_every_py_file_compiles
   12 files RED, each "line 3: unexpected indent".
2. tests/test_compile_gate.py :: test_no_module_binds_a_toplevel_name_twice
   8 duplicate top-level names.
3. tests/test_fitness_bin_self_test.py :: test_archive_export_is_full_json
   returncode 1 != 0, "ValueError: badly formed help string".
4. tests/test_fitness_bin_self_test.py :: test_invalid_budget_is_skip_not_a_failed_measurement
   returncode 1 != 3.
5. tests/test_fitness_bin_self_test.py :: test_sample_is_complete_default_output
   returncode 1 != 0, "ValueError: badly formed help string".
6. tests/test_run_manifest.py :: test_no_redirect_names_a_target_that_is_missing
   4 redirects name a missing file.
7. tests/test_run_manifest.py :: test_the_one_known_violation_is_pinned
   5 violations where the test pins 1.
8. tests/test_study_watch.py :: test_opens_a_pull_request
   'gh pr create' not found in the workflow.

## 3. Task 2: cause of each, traced to code

1. Twelve files under blind-reader-void12/studies/packets/grok_2026-11-19/ and
   grok_2026-11-19_v2/ (packet/sources/P1..P3) are named .py but are numbered
   text excerpts: line 1 is a comment, line 3 begins `    1| """`, which is an
   indented line where Python expects none.
2. Eight names are bound twice by a top-level def/class in one module:
   earth_economics/asteroid_mining_audit.py (main 157, 476;
   run_asteroid_fermi 124, 437), grounding-layers/cultural_lens.py
   (CulturalLens 14, 149), grounding-layers/run_grounding_pipeline.py
   (run_pipeline 57, 261), play-sims/atmospheric-heating/meteor_heating_bins.py
   (density 30, 281), tools/known_answer.py (_cpd_stability_product 1002, 2126;
   _drc_count_relation 1016, 2095; _rcl_composed_bias 988, 2112).
3, 4, 5. One cause. tools/fitness_bin_self_test.py line 754 passes
   `help="... 40/50/60% pairwise-distance readings"` to argparse, which
   %-formats help strings; Python 3.14 checks the string inside
   add_argument() and raises, so every invocation of the tool exits 1 before
   it does anything. Earlier interpreters raise only when --help is asked for.
6. Four REDIRECT files name a target that is not in the tree:
   instrument-index/coverage.py and archive/instrument-index/build_index.py and
   coverage.py all name test_index.py, which was never committed;
   crediting-rate/archive/f168f79/crediting_rate_v2.py names
   crediting-rate/test_crediting_v2.py, present only at commit f168f79.
7. The test's expected list is the single path anchor-position/normalize.py;
   tools/run_manifest.py violations() returns that path plus the four in 6.
8. tests/test_study_watch.py line 65 asserts the string `gh pr create` in
   .github/workflows/study-watch.yml; PR #340 (merged 2026-11-24) replaced that
   step with `git push` + `gh issue create`, and the test was not changed.

## 4. Task 3: repairs

Repaired (3 of 8), one change:

- tools/fitness_bin_self_test.py line 754: `60%` -> `60%%`. The rendered help
  text is unchanged ("40/50/60% pairwise-distance readings").
- Test that fails before and passes after, on both interpreters:
  tests/test_fitness_bin_self_test.py :: test_help_renders_on_this_interpreter
  (added; no existing test edited). It runs the tool with --help.

    interpreter   tool unrepaired            tool repaired
    3.14.8        20 run, 4 FAIL (3 + new)   20 run, OK
    3.12.15       20 run, 1 FAIL (new)       20 run, OK

Not repaired (5 of 8), and why each remains:

- 1 (12 excerpts). Two repairs exist. Rename the 12 files: they sit inside a
  sent reading packet (packet/, packet.zip, SENT_RECORD.json beside them), so
  that edits a delivered record (routine G7). Or exempt them inside
  tests/test_compile_gate.py: that edits the gate so that it passes, which the
  order forbids. Draft #342 takes the second route. Hers.
- 2 (8 duplicates). KNOWN_RED.md 19.7 parks all 8 by name: 5 are delivered
  drops ("parked"), 3 are dead copies in tools/known_answer.py ("SUGGESTED,
  the author's call, not done"). Pinned UNINTENDED red. Hers.
- 6 and 7 (redirects). KNOWN_RED.md 19.3 and 19.6: closing them changes the
  redirect contract, which was an operator decision on 2026-10-07 (rule (c)
  adopted, (b) rejected). Pinned UNINTENDED red. Draft #342 proposes a rule
  (d). Hers.
- 8 (study-watch). The workflow change was a merged decision (#340). The
  repair is to change the assertion in tests/test_study_watch.py to what the
  workflow now does. That is an edit to a test to make it pass, and draft #342
  already holds that file with that edit. Hers, via #342.

No change to CLAUDE.md, to the preservation checker, to the WO-R2 summary, to
KNOWN_RED.md, or to any test that existed before this branch.

## 5. Task 4: rerun

    python3 -m unittest discover tests       (branch head, raw extracts in logs/)
    Python 3.14.8    205 tests   5 failures   exit 1
    Python 3.12.15   205 tests   5 failures   exit 1

The 5 are items 1, 2, 6, 7, 8 above, same names, on both interpreters.

One further reading, not part of this branch. Draft #342 merged locally into
main f4efb0bc (no conflict, throwaway worktree, nothing pushed):

    #342 alone            Python 3.14.8   206 tests   6 failures  (2, 3, 4, 5, 6, 7)
    #342 + this repair    Python 3.14.8   207 tests   3 failures  (2, 6, 7)

Those 3 are the three KNOWN_RED.md pins as UNINTENDED red.

tools/known_red_check.py --suite on main f4efb0bc, Python 3.14.8: 30 pins,
25 MATCH, 5 MISMATCH (the 5 unpinned failures: items 1, 3, 4, 5, 8),
VERDICT FAIL. Rerun on this branch: see the PR body.

## 6. Acceptance, line by line

- Full discover passes, or each remaining failure listed with cause and why:
  second branch. 5 remain, listed in section 4.
- Each repair has a test red before and green after: yes, section 4.
- No overwrite: nothing overwritten; corrections to the order are section 1.
- Agent and model named: header, commit trailers, PR body. The git author
  field is pinned to the owner's account by the platform and records the
  pushing identity only (AGENT_ROUTINE.md dated note 2026-12-02).

## 7. Decisions hers

1. Draft #342: whether it lands. With it and this branch, 3 failures remain.
2. The 12 excerpt files: rename, exempt in the gate, or leave red.
3. The 8 duplicate names (KNOWN_RED 19.7).
4. The redirect contract for the 4 missing targets (KNOWN_RED 19.3, 19.6;
   #342's rule (d)).
5. Which Python the root suite is read on. CI (.github/workflows/test.yml)
   runs 3.11 and does not run `unittest discover tests`; it runs
   tests.test_narrative_check only. The root suite is run by agents, on
   whatever interpreter their sandbox has.
6. Whether KNOWN_RED.md gets a section for the 3.14 help-string failure. Not
   added here: #342 also appends to the end of that file and takes the
   section number 22.

## 8. What this does not establish

- That the WO-R2 union is reviewed. It is a text operation.
- That the 3 repaired tests pass on Python 3.11 or 3.13. Neither interpreter
  is in this sandbox. KNOWN_RED section 21 records
  test_sample_is_complete_default_output red on 3.11 for a different cause
  (last digits of floats); that cause is untouched.
- That fitness_bin_self_test.py is correct. Only that it starts on 3.14 and
  its 20 tests pass on 3.14.8 and 3.12.15.
- That #342 is correct. It was merged locally and the suite counted; its
  content was not reviewed.
- That other folders are tested. `unittest discover tests` reads tests/ only.
- Independence: the Model line is a self-report. WO-R2 was written by
  Perplexity self-reporting GLM 5.3; this report is Perplexity self-reporting
  Claude Fable 5.2. Same operator.
