# WO-M4r: resync and re-run by a second agent (Perplexity), 2026-12-02

CC0. Requested by the repository owner, 2026-12-02 15:30 CST. Manus, which wrote
WO-M4, was out of credits. The work order text was supplied by the owner. This
folder only adds files; no frozen file and no file in formal_run_01 or
formal_run_02 is changed.

## Who ran this

OBSERVED: Agent Perplexity, operator the Perplexity app (Perplexity Computer). The
model is claude-opus-5-5. This is a self-report: the runtime does not show it to the
owner independently.

OBSERVED: Manus's WO-M4 commits (d0ba7b6, ffb7ddf, 1f53f50, 23a3f72) carry
`Operator: Manus` and `Model: unknown`.

DERIVED: The operator differs from Manus's. Whether the model differs is UNKNOWN,
because Manus's model is not recorded. The owner's rule says this run counts as a
second operator only if its model is not Manus's. That condition is not
established, so this is not recorded as an independent second-operator
reproduction. It is recorded as a re-run by a different operator, with the model
relation unknown.

Re-open when Manus or its operator publishes the serving model for the WO-M4
commits. At that point the second-operator status can be settled.

OBSERVED: The owner's work order reports that Claude got 101 OK. Claude's commits
self-report `Model: Claude Opus 5.5 (self-report)` (for example JinnZ2/JinnZ2
d406f88). Perplexity's self-reported model is the same, so this unit-test result
is not a cross-model check against Claude's.

## A1. Resync

OBSERVED: Merge commit 6b711ac merges main 6155237 into
manus/calibration/wo-m4-instruments-20261202. It is a merge, not a rebase, and
nothing was force-pushed. The only incoming change is tools/agent_preflight.py
(+24/-12, from #361), and no methodological-calibration path changed. Local
preflight at 6b711ac: G1 PASS, G3 PASS, G4 NOT_CONFIGURED, G5 PASS.

OBSERVED: `git diff ffb7ddf 6b711ac` is empty for the methodological-calibration
code (*.py, common/), fixtures/, EXPECTED_RESULTS.json and FIXTURE_MANIFEST.json.
Commit d0ba7b6 is unchanged.

## A2. Clean checkout and unit tests

OBSERVED: A fresh clone was checked out at 6b711ac, and `git status --porcelain`
was empty. The test command, run inside methodological-calibration, was
`PYTHONDONTWRITEBYTECODE=1 python -B -m unittest discover -s . -p 'test_*.py'`.

- Python 3.12.15 (Clang 23.1.3), Linux x86_64: Ran 101 tests, OK, exit 0
  (unittest_py312.txt).
- Python 3.14.8, same host: Ran 101 tests, OK, exit 0 (unittest_py314.txt).

## A3. Two formal runs

OBSERVED: Both runs used `run_calibration.py --isolation --metamorphic
--fixture-revision d0ba7b6...`, which is the same command as formal_run_01 and
formal_run_02, under Python 3.12.15.

- run_a: from the clean clone at 6b711ac, labelled implementation revision 6b711ac.
  Result: VERDICT: PASS, checks=3686, failed=0, exit 0.
- run_b: from a fresh `git archive ffb7ddf methodological-calibration`, labelled
  ffb7ddf. Result: VERDICT: PASS, checks=3686, failed=0, exit 0.

Each run has 124 records, with 119 EXECUTED, 3 BLOCKED and 2 NOT_EXECUTED, plus 8
metamorphic files. Full outputs are in run_a.tar.gz and run_b.tar.gz, which are
deterministic tarballs. Per-file sha256 is in run_a_FILES.sha256 and
run_b_FILES.sha256.

## A4. Comparison with formal_run_01 after canonical JSON

Method (compare_runs.py): canonical JSON is
`json.dumps(sort_keys=True, separators=(',',':'), ensure_ascii=False)`. For each
record, it compares the inputs, status, exit code, stdout, stderr, the
per-assertion comparisons, the fixture, expectation and implementation digests,
and every output channel separately (raw_outputs.channels.<id>).

Fields that describe the run itself are reported apart and are not counted as
differences: duration, the temporary-directory command, the interpreter, the
platform and the revision labels.

OBSERVED:
- formal_run_01 vs run_a: 132 files, 132 identical, 0 different, 0 missing.
- formal_run_01 vs run_b: 132 files, 132 identical, 0 different, 0 missing.
- formal_run_01 vs formal_run_02 (control): 132 identical.

Differences by fixture and channel: none.

The run-metadata fields that differ are duration_seconds, execution_command,
environment_manifest and interpreter_version, plus implementation_revision in
run_a, which is labelled 6b711ac.

OBSERVED: The environment differs from Manus's. Manus ran Python 3.12.3 (GCC 13.3.0)
on Linux aarch64 with glibc 2.39. This run used Python 3.12.15 (Clang 23.1.3) on
Linux x86_64 with glibc 2.43. The outputs are identical anyway, including the
approx-compared floats.

OBSERVED: The canonical-JSON sha256 of raw_outputs reproduces all 124
`raw_output_canonical_sha256` values in REPEATABILITY.json.

OBSERVED (tool check): changing one channel value (MG001-F01-base, MG001-C01) gives
`different=1` with the channel named, and exit 1. Deleting one record gives
`missing=1` and exit 3. See compare_selftest_*.json.

## Not established

- Agreement with the synthetic expectations. It shows that the code reproduces its
  own frozen answers in a second environment, not that the instruments are
  scientifically adequate.
- Blind review. This agent read the implementation and the README before running.
- Independence of model lineage (see above).
- The empirical arms. They are WO-M4b, in separate commits.
