# WO-X1: cross-model reproduction of WO-M4, both builds (2026-12-02)

CC0. Order: WO-X1 (owner dispatch, 2026-12-02). Model run as for this whole
record: GLM 5.3 (Perplexity Computer, self-report). Not a Claude model, so under
the order's rule these runs count as a second model for both builds. Earlier
WO-M4r / WO-M4b and the #362 build were run by this operator's app
self-reporting Claude Opus 5.5; model identity is a self-report everywhere,
including here.

Full item-1 PDF check and the fixture-to-cell map are filed separately in
JinnZ2/JinnZ2, audit/work-orders/2026-12-02/ (dispatch branch), file
WO-X1_PDF-VERIFY_CROSS-REPRO_Perplexity-GLM.txt. This folder holds only the
item-2 evidence.

## What was run

OBSERVED: heads reproduced, exactly as dispatched:

- PR #360 head a465cd9b (branch manus/calibration/wo-m4-instruments-20261202):
  - unit tests: `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s . -p 'test_*.py'`
    inside methodological-calibration. Python 3.14.8 (Clang 23.1.3), Linux
    x86_64. Ran 101 tests, OK, exit 0 (logs/sim360_unittest_py314.txt).
  - formal run A: clean clone at a465cd9b;
    `run_calibration.py --isolation --metamorphic --fixture-revision d0ba7b6a7c677e16fc517a8d09d3e16d44f5ff22 --implementation-revision a465cd9b`.
    VERDICT: PASS checks=3686 failed=0, exit 0; 124 records (119 EXECUTED,
    3 BLOCKED, 2 NOT_EXECUTED) + 8 metamorphic files (logs/sim360_run_a_console.txt).
  - formal run B: fresh `git archive` of the same tree. VERDICT: PASS
    checks=3686 failed=0, exit 0 (logs/sim360_run_b_console.txt).
  - empirical arm: `run_empirical.py` twice (clean clone at a465cd9b; fresh
    git archive). VERDICT: PASS cases=16 checks=404 failed=0, both
    (logs/sim360_emp_{a,b}_console.txt).
- PR #362 head 4618f2b0 (branch perplexity/calibration/mg-independent-repro):
  - guard test `tests/test_no_fixture_literals.py`: PASS
    (logs/sim362_guard_test.txt).
  - its runner `run_reproduction.py`: SIM-MG-001 134/134; SIM-MG-002 2819/2820
    (1 FAIL); SIM-MG-003 579/604 (25 FAIL); ISOLATION 128/128; METAMORPHIC
    20/20; EMPIRICAL 110/110; exit 0 (logs/sim362_runner_console.txt).

## Comparison to the stored results

OBSERVED, differences by fixture and channel: NONE in either build.

- #360 formal runs vs results/formal_run_01, using the repo's own
  `compare_runs.py` (canonical JSON; per record: raw inputs, status, exit code,
  stdout, stderr, per-assertion comparisons, digests, every output channel
  `raw_outputs.channels.<id>`): 132/132 files IDENTICAL, 0 different, 0 missing,
  for both run A and run B. Only run metadata differs (duration,
  environment_manifest, execution_command, implementation_revision,
  interpreter_version). Comparison files: cmp_ref01_vs_run_a.json,
  cmp_ref01_vs_run_b.json.
- #360 empirical runs vs results/empirical_mg001_wo_m4b (stored emp_a tarball),
  same canonical-JSON record comparison excluding run metadata: 16/16 records
  identical, for both emp_a and emp_b. Files: cmp_storedemp_vs_emp_a.json,
  cmp_storedemp_vs_emp_b.json.
- #362 runner vs its committed RESULTS.json: totals identical; 110/110 case
  records identical; 0 differences in execution_status, fixture_identifier,
  instrument_identifier, input_sha256; 0 assertion-level differences (every
  assertion object identical after canonical JSON). My output:
  sim362_RESULTS.json (compare against ../methodological-calibration-repro/
  RESULTS.json at 4618f2b0).

OBSERVED: the 26 FAILs in #362 reproduce identically and are the two already
ruled points, not new differences: 1x MG002-F01-P4-A072 (category list order;
R-M4-1, set comparison per GPT-6.2 adjudication, qualified-confirmed) and 25x
MG003-C01 evidence tag (PROPOSED-vs-DERIVED; R-M4-2, confirmed). Under GLM 5.3
the same 26 comparisons fail in the same way.

## Environment axes

OBSERVED: #360's formal_run_01 was produced under Python 3.12.3 (GCC 13.3.0)
on aarch64; this reproduction used Python 3.14.8 (Clang 23.1.3) on x86_64.
Interpreter version, compiler and architecture all differ; outputs identical.

OBSERVED: #362's committed RESULTS.json records the same interpreter
(3.14.8, Clang 23.1.3) and platform (Linux-6.1.155-x86_64) strings as this run,
so for build B the environment axis is NOT varied; only the model axis differs
(GLM 5.3 vs the builder's self-reported Claude Opus 5.5).

OBSERVED: repeatability within this report: #360 formal run A was executed
twice (an unlogged pass, then the logged pass filed here); 0 different
records between the two executions.

## Files

- RECORD.md (this file)
- logs/: console output of every run above
- sim360_{run_a,run_b,emp_a,emp_b}.tar.gz: deterministic tarballs
  (sort=name, mtime=0) of the raw run output directories
- sim360_*_FILES.sha256: per-file sha256 inside each tarball
- cmp_ref01_vs_run_{a,b}.json: compare_runs.py output vs formal_run_01
- cmp_storedemp_vs_emp_{a,b}.json: empirical-arm record comparison
- sim362_RESULTS.json: this run of run_reproduction.py for build B

## Reasoning block

OBSERVED: the runs and comparisons above, at the heads named in the order.
DERIVED: both builds reproduce byte-identically under a second model; the
recorded FAILs are the two ruled comparison-rule/evidence-tag points and are
unchanged; nothing in either build's outputs depends on which model ran it.
PROPOSED: nothing; this folder adds files only, touches no frozen file.
OPEN: #362 was not re-run under a differing interpreter or architecture;
Manus's model for #360's original commits remains unknown; blind conditions do
not apply to this reproduction (implementations and expectations were read
before running).
FALSIFIER: any future execution of either build at the same heads producing a
different output for the same frozen inputs, or a channel-level difference
appearing in the comparison JSONs filed here.
