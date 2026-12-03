# SIM-AUD-004: test discovery and execution ledger (Simulators)

Status: DRAFT, PROPOSED. Not merged. Every number below was produced by the scripts in this folder
against the frozen reference and can be regenerated (section 9).

```
work order    JinnZ2/JinnZ2 audit/work-orders/2026-12-02/WO-P2_test-discovery-ledger.md @ 681726b
fields        audit/outside-review/SIM-AUD-02_gpt_2026-12-02/SIM-AUD-02.txt section 5 (GPT-6.2)
frozen ref    e5daa923944c6f07e3144583bd56cba38d054e43  (main head at SYNC, merge of #330)
ran by        Perplexity (orchestrator model claude-opus-5-5), 2026-12-02
environment   Python 3.11.17 (CI pins 3.11), numpy scipy matplotlib psutil (CI's soft deps)
              + pytest 9.2.0 as the per-test runner; exact list in evidence/environment.txt
branch base   9ffcc26 (main at RESYNC). e5daa92..9ffcc26 changes 4 files: tools/agent_preflight.py,
              .github/pull_request_template.md, audit/outside-review/SIM-AUD-005_E01_2026-12-02/{KEY,RESULTS}.md.
              None is a test file or defines a test item (AST checked), so the populations are the
              same at both SHAs. Outcomes were measured at e5daa92 only.
worktree      throwaway `git worktree` at the frozen ref, cwd = repo root, one subprocess per test
```

Files: `ledger.csv` (one row per test, the 13 SIM-AUD-02 fields in order), `coverage.json` (the three
ratios per population and mechanism, runner agreement, mismatch list), `evidence/*.jsonl` (raw records the
CSV is built from), and the six scripts that produced them.

## 1. Populations (PROPOSED definitions)

```
ITEM     a framework test item, found by AST, executing nothing:
           (a) method test* on a class whose base name ends in "TestCase", any tracked .py
           (b) module-level function test* in a file named test_*.py or *_test.py
           (c) method test* on a class Test* with no __init__, in a file matching (b)
         inherited methods, parametrisations and subTests are not separately enumerated
SCRIPT   a tracked file named test_*.py or *_test.py that contains no ITEM;
         executed as `python <path> [--selftest]`, read under EXIT_CONTRACT.md
ARCHIVED path has a directory component named archive or legacy; else ACTIVE
```

The four populations are kept apart in every ratio: ACTIVE:ITEM 2269, ARCHIVED:ITEM 0, ACTIVE:SCRIPT 75,
ARCHIVED:SCRIPT 4 (the `eligibility` column carries the population). One more row, eligibility
OUTSIDE_STATIC_RULE, is an id a runner found that the static rule does not count (section 4, F12).

Not in any population: the 191 modules `tools/run_manifest.py` classes SELFTEST that are not named
test_*/ *_test, `tools/known_answer.py` metrics, CLAIM_TABLE falsifiers, and the two non-unittest CI steps
(`narrative_check.py --selftest`, `check_cards.py`). They are a separate ledger.

## 2. Discovery mechanisms

```
CI            the unittest commands in .github/workflows/test.yml at the frozen ref (8 discover + 1 by name)
AGENTS        `python3 -m unittest discover tests` (AGENTS.md section 1; default pattern test*.py)
PYTEST        `pytest --collect-only -q <file>` once per name-matching file (auditor's mechanism)
RUN_MANIFEST  `tools/run_manifest.py --jsonl` class of the file (declared lister; file level, not item level)
```

CI and AGENTS ids were mapped to source by `inspect.getsourcefile`, not by name.

## 3. The three ratios

C_discovery = N_discovered / N_eligible; C_execution = N_executed / N_discovered;
C_outcome = N_expected_outcome / N_executed. EXECUTED means the test body ran to a verdict (PASSED, FAILED,
XFAILED, XPASSED for items; EXIT_0 or EXIT_1 without a traceback for scripts). SKIPPED, collection errors,
crashes and redirects are not executed and carry a `nonexecution_reason`.

```
ACTIVE:ITEM  N_eligible = 2269
  CI             C_discovery  877/2269 = 0.3865   C_execution  875/877  = 0.9977   C_outcome  875/875   = 1.0000
  AGENTS         C_discovery  204/2269 = 0.0899   C_execution  204/204  = 1.0000   C_outcome  198/204   = 0.9706
  CI or AGENTS   C_discovery 1077/2269 = 0.4747   C_execution 1075/1077 = 0.9981   C_outcome 1069/1075  = 0.9944
  PYTEST         C_discovery 2136/2269 = 0.9414   C_execution 2126/2136 = 0.9953   C_outcome 2110/2126  = 0.9925
  RUN_MANIFEST   C_discovery 2269/2269 = 1.0000   (file level: every item file is classed TEST_FILE)
  no filter      C_discovery NOT_APPLICABLE        C_execution 2126/2269 = 0.9370   C_outcome 2110/2126  = 0.9925

ARCHIVED:ITEM  N_eligible = 0  ->  every ratio VOID (zero denominator)

ACTIVE:SCRIPT  N_eligible = 75
  PYTEST items   C_discovery    0/75   = 0.0000   C_execution VOID (0/0)         C_outcome VOID (0/0)
  RUN_MANIFEST as TEST_FILE      64/75 = 0.8533   C_execution   59/64  = 0.9219   C_outcome   57/59    = 0.9661
  no filter      C_discovery NOT_APPLICABLE        C_execution   67/75  = 0.8933   C_outcome   65/67    = 0.9701

ARCHIVED:SCRIPT  N_eligible = 4
  RUN_MANIFEST as TEST_FILE       4/4  = 1.0000   C_execution    2/4   = 0.5000   C_outcome    2/2     = 1.0000
```

Expected outcome. No test in the tree states its expected result apart from 3 conditional-skip decorators,
and none of those 3 ran. So every C_outcome above uses the framework convention (an item is expected to pass;
a script is expected to exit 0 under EXIT_CONTRACT section 1), tagged `(convention ...)` in the CSV. The
ratio restricted to declared expectations is VOID (0/0) in every population (`coverage.json`,
`C_outcome_explicit_expectation_only`). KNOWN_RED.md is prose about entry points, not a per-test
expectation list, so it was not used to set `expected_outcome`; section 4 says which mismatches it names.

DERIVED, from the table: CI's 875/875 outcome ratio sits on a 0.3865 discovery ratio. Per SIM-AUD-02 that
does not compensate; a green CI run is evidence about 877 of 2269 items.

## 4. Findings

F1 OBSERVED. 1192 ACTIVE items in 28 top-level folders are discovered by neither CI nor AGENTS. Largest:
combined-playground 225, automation-gap 164, blind-reader-void12 79, reasoning-gate 70, crossdomain-eval 68,
floor-resilience 55, relational-playground 53, fourd-municipal-engine-v2 49.

F2 OBSERVED. grounding-layers has 525 items: 493 unittest methods (all found by CI) and 32 pytest-style
functions in grounding-layers/tests/ that unittest does not collect. 7 of those 32 FAIL under pytest
(test_human_centrism, test_epsilon_bias_aware, test_thermal_rise, test_demo_pinned, test_bias_integration,
test_latency, test_le_integration). DERIVED: CI is green on this folder while 7 failing tests sit in it,
because the mechanism cannot see them, not because they pass. Open PR #342 reports the same 7 as
"7 substantive FAIL unchanged".

F3 OBSERVED. The CI step `unittest discover -s incentive-blindspot-sim` discovers 0 tests and exits 0
under Python 3.11 ("Ran 0 tests ... OK"). The folder has 27 items in sim/tests/ (all PASS under pytest);
sim/ has no __init__.py, so discovery does not descend. The same command under the sandbox's Python 3.14
exits 5 (NO TESTS RAN). DERIVED: this CI step reports green with an empty population, and would turn red
on a Python upgrade without any test changing.

F4 OBSERVED. AGENTS.md says "~105 tests"; the command discovers 204 and exits 1 with 6 failures:
test_compile_gate (2), test_fitness_bin_self_test (1, a float difference in the last digits of a 317k-char
sample), test_run_manifest redirect contract (2), test_study_watch test_opens_a_pull_request (1). All 6 are
named in open PR #342; for 5 of them the test name or file path appears in KNOWN_RED.md at the frozen
ref (string match only, `coverage.json` mismatches).

F5 OBSERVED. 123 ACTIVE items could not be collected because a dependency is absent from the CI
environment: crossdomain-eval 68 (sympy), floor-resilience 55 (its conftest imports the package
floor_resilience, which needs `pip install -e floor-resilience`). 9 more in fourd-municipal-engine-v2 skip at
collection (module-level importorskip of fastapi and psycopg2). 10 skip at run time for an absent sibling
checkout or file (TAF_PATH 5, method-layer 2, study-aperture 1, FORMULA_AUDIT_DIR 1, drift.db 1).

F6 OBSERVED. 3 items FAIL inside the test body with ModuleNotFoundError: jsonschema (gdprf-framework,
instrument-epistemology, proxy-investigation-lab). The framework counts these as FAILED and so does the
ledger. DERIVED: they are environment results, not evidence about the code under test.

F7 OBSERVED. pytest collection of 37 name-matching files ends in INTERNALERROR (exit 3) because the module
calls sys.exit() at import. One of them, route-independence/test_sourcing_a62.py, also defines an item
(test_span), which therefore cannot run under pytest (row NOT_EXECUTED, COLLECTION_ABORTED).

F8 OBSERVED (scripts). ACTIVE 75: 65 EXIT_0; 2 EXIT_1 with a verdict (deep-research-correction/test_check.py
"checks: 45 failed: 2", both FAIL lines say the ledger is absent in this checkout; forest-model-ledger/tests/
test_heldout.py "7 tools held out, 3 failed"); 4 crash with a traceback, which EXIT_CONTRACT files as state
3, not FAIL (grounding-layers/tests/test_full_stack.py, loop-weight/test_loop.py, return-path/test_return.py,
stability-trigger-envelope/test_envelope.py); 4 exit 2 (3 redirects as run_manifest classes them, plus
machine-record-format/test_case.py, a library that redirects when given --selftest). ARCHIVED 4: 2 EXIT_0,
2 crash (both copies of test_crediting_v2.py: No module named 'crediting_rate').

F9 OBSERVED (evidence/cwd_probe.jsonl). Re-running the 24 non-passing rows with cwd set to the test's own
folder: loop-weight/test_loop.py and return-path/test_return.py exit 0 there (they open a sibling file by
relative path). The other 22 are unchanged. DERIVED: those two outcomes depend on the cwd, which neither the
repo nor run_manifest's `invoke` field states.

F10 OBSERVED. For the 1077 items CI or AGENTS discover, the unittest outcome and the per-test pytest outcome
agree 1077/1077 (evidence/ci_crosscheck_outcomes.jsonl). The runner choice does not move any result there.

F11 OBSERVED. The per-test run modified two tracked files and created one: gdprf-framework/examples/
burnout-run-provenance.json, msiaf-gdprf-bridge/outputs/reefer-provenance-ledger.json, and gate_T.denied.json
at the root. Which test wrote them: VOID (two workers in parallel). The CI-command run left its worktree clean.

F12 OBSERVED. One pytest id has no static row: emergence-stability-simulator/tests/
test_balance_threshold.py::test_sustainability is a function imported from the module under test whose name
starts with "test", so pytest collects it. Not executed by this ledger.

F13 OBSERVED. `tools/run_manifest.py` at the frozen ref prints "VERDICT: FAIL checks=1515 failed=5"; it
classes 264 files TEST_FILE and 11 of the 79 SCRIPT files as CLI 4, SELFTEST 3, REDIRECT 3, LIBRARY 1.

## 5. What this does not establish

- Correctness of anything. C_outcome is agreement with a convention, not with a stated expectation.
- CI's real behaviour on GitHub. CI was replicated locally (same Python minor version, same soft deps);
  no GitHub Actions log was read.
- Completeness of the static rule. Items built dynamically, inherited, or defined in non-standard ways are
  missed by design; F12 shows the rule and pytest disagree in at least one place.
- Outcomes with the missing dependencies installed (sympy, jsonschema, fastapi, psycopg2, floor_resilience
  package). Those rows stay NOT_EXECUTED or FAILED as observed.
- Flakiness. Each test ran once.
- The cwd choice beyond the two values tried (root, the file's folder).
- Independence: runs and analysis by one agent. Nobody else has reproduced them yet.

## 6. OPEN / VOID

- Which test wrote the files in F11: VOID.
- Expected outcomes per test: VOID everywhere except 3 decorators. Writing them down is a repo decision,
  and it is what would make C_outcome mean more than "matches the framework default".
- Whether F3's empty CI step is intended: OPEN (owner).
- Whether the 1192 undiscovered items (F1) are meant to be in CI: OPEN (owner).

## 7. FALSIFIER

Wrong if regenerating from the frozen ref with the commands in section 9 gives different counts in
`coverage.json` (apart from timing-dependent rows, of which none were seen), or if a test the static rule
should count is missing from `ledger.csv`, or if any CSV row's observed outcome disagrees with its record
in `evidence/executions.jsonl`.

## 8. Provenance of the evidence files

`execute.py` was edited after the run to aggregate parametrised nodes (worst outcome wins). No parametrised
node reached execution in this run (all 4 are in floor-resilience, which failed at conftest import), so the
recorded outcomes are the same either way. All other scripts are as run.

```
sha256
8afc4bf838a2e99acb130a63fae93d88fd41b6cd1486a4da1b8f94bb02d41ca9 ledger.csv
4c74ef8d5ef9b39eaf9129c9829a41b660c1a27db97951f236c7ea9ee3efed08 coverage.json
2eb7f29fe9b4d039d60fc367ea658c6638ddb56240b8060d86d5b2a08e62b132 evidence/ci_crosscheck_outcomes.jsonl
70c9e007e0fab6407765f390dda732029cf720d05f48fb3a08934ad29a45ce03 evidence/ci_crosscheck_runs.jsonl
9a521005d3202424864e749d368aaadaaa6a80adce20315b124157b8b01c0bbc evidence/cwd_probe.jsonl
4f14cd7be31bfce0aca5ef71639bc1e2c7850e275d7f2174cf08edbdeb1e8195 evidence/discovered.jsonl
99087efbc216b44c17837f0a266dc3fe863f6fbc5659d4670e5cc9af58e94d68 evidence/discovery_runs.jsonl
3b193ab3194cd34d4ca007b519e11c0941dbf16d48132a56482b9f3a156ab1f6 evidence/environment.txt
362364eca7cc661c863b2c762fe6ce578e986711a3cfe2676df09029236294b3 evidence/executions.jsonl
ab1d5132098095faba4888b5180520a6911820117868330335b689c211b39e48 evidence/run_manifest.jsonl
71640e5636fdf7797929d92e12aacba3430f34ab3658a7daa15d8fa6177f291f evidence/static.jsonl
```

## 9. Reproduce

```
git worktree add --detach /tmp/wt e5daa923944c6f07e3144583bd56cba38d054e43
python3.11 -m venv /tmp/v && /tmp/v/bin/pip install numpy scipy matplotlib psutil pytest==9.2.0
D=audit/test-discovery; mkdir -p $D/evidence
/tmp/v/bin/python $D/enumerate_static.py /tmp/wt > $D/evidence/static.jsonl
/tmp/v/bin/python $D/discover.py /tmp/wt $D/evidence    # writes discovered.jsonl, discovery_runs.jsonl
/tmp/v/bin/python $D/execute.py /tmp/wt $D/evidence/static.jsonl $D/evidence/executions.jsonl 2
git worktree add --detach /tmp/wt2 e5daa923944c6f07e3144583bd56cba38d054e43   # clean tree for CI commands
/tmp/v/bin/python $D/ci_crosscheck.py /tmp/wt2 $D/evidence/ci_crosscheck_runs.jsonl
mv $D/evidence/ci_crosscheck_runs.jsonl.instr $D/evidence/ci_crosscheck_outcomes.jsonl
(cd /tmp/wt2 && /tmp/v/bin/python tools/run_manifest.py --jsonl) > $D/evidence/run_manifest.jsonl
python3 $D/build_ledger.py $D e5daa923944c6f07e3144583bd56cba38d054e43 /tmp/wt/KNOWN_RED.md
/tmp/v/bin/python $D/cwd_probe.py /tmp/wt2 $D/ledger.csv $D/evidence/cwd_probe.jsonl
```

Run time on 2 cores: discovery about 4 min, per-test execution about 12 min, CI commands about 1 min.
