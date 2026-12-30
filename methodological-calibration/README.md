# Independent methodological calibration instruments

| Instrument | Entry point | Separately reported channels |
|---|---|---|
| SIM-MG-001 | `mg001.py` | Residual, uncertainty, closure, candidate compatibility, structural identifiability, practical discrimination, evidence lineage, inventory limits, proposed observations |
| SIM-MG-002 | `mg002.py` | Persistence, events, magnitudes, diversity, dependence, frequency, recovery, failure margin, artifacts, origins, dependencies, statistical diagnostics, transmission, missing conditions |
| SIM-MG-003 | `mg003.py` | Geometry, dynamics, constraints, operations, unresolved correspondence |

OBSERVED: WO-M4 fixes this folder as the implementation home. The pinned GPT design is preserved in [provenance/WO-G2_DESIGN_GPT-6.2.txt](provenance/WO-G2_DESIGN_GPT-6.2.txt), SHA-256 `885a3818cc4f8ed1f9e89b9aa84b4a5140a0e1432b73d5691c3406b21ec84a51`, from dispatch `12e28aab15a0bd37f105e90553fc3e500182b946`. The original SIM-AUD-02 and Kimi return are retained separately. Source reading conditions are copied verbatim per entry in [SOURCE_LEDGER.json](SOURCE_LEDGER.json); original publications and empirical data were not independently acquired.

OBSERVED: Fixture-only first commit `d0ba7b6a7c677e16fc517a8d09d3e16d44f5ff22` contains exactly seven JSON files: five fixture packs, [FIXTURE_MANIFEST.json](FIXTURE_MANIFEST.json), and [EXPECTED_RESULTS.json](EXPECTED_RESULTS.json). It precedes all instrument code. All 46 fixture IDs from design sections 3.5, 4.6, 5.7 and 7 are present among 58 rows, including unavailable-data and unsupported-analysis companions. Frozen files must never be overwritten; corrections require a versioned amendment preserving these bytes and their provenance.

## Independent use

OBSERVED: Each instrument consumes an individual input object, not a fixture ID, answer key or another instrument's output. Save one case's `input` object from its fixture pack as a JSON file and invoke the appropriate entry point:

```sh
python3 methodological-calibration/mg001.py --input methodological-calibration/samples/mg001_input.json --output mg001_output.json
python3 methodological-calibration/mg002.py --input methodological-calibration/samples/mg002_input.json --output mg002_output.json
python3 methodological-calibration/mg003.py --input methodological-calibration/samples/mg003_input.json --output mg003_output.json
```

OBSERVED: The three [samples](samples/) are individual synthetic input objects copied from frozen cases MG001-F01-base, MG002-F01-P1 and MG003-F01-AB. They do not introduce new expected answers.

OBSERVED: Each output contains its own execution status, independent channel envelopes and raw intermediates. Every channel carries value, units, uncertainty, measurement resolution, scope, observation boundary, assumptions, evidence references, validity, outcome, unresolved variables, expiry and evidence classification. Missing values remain JSON null / VOID. A valid unresolved result is not an execution failure. All definitions, mappings, sensitivity, taxonomy, independence and operating criteria are per-input declarations, not universal defaults.

OBSERVED: CLI exit 0 with `VERDICT: PASS` means the instrument executed; it is not a score of scientific adequacy. Exit 3 with `VERDICT: SKIP` means blocked or unexecuted work, with output retained. Calibration assertions can correctly expect such a disposition. No composite score, weighted combination or cross-instrument ranking exists. `common/` contains validation and serialization only.

## Reproduction

OBSERVED: The formal runs used implementation commit `ffb7ddfb00bd39b028f750b02d4fa39bcf9f5185`. Run an independent instrument's frozen fixtures or the separate isolation checks locally with Python's standard library. The harness denies socket connection, bind and name-resolution audit events. It does not fetch anything, fit an optional Cox model or acquire empirical data.

```sh
python3 methodological-calibration/run_calibration.py \
  --instrument SIM-MG-001 --output /tmp/mg001_run \
  --fixture-revision d0ba7b6a7c677e16fc517a8d09d3e16d44f5ff22 \
  --implementation-revision YOUR_CODE_SHA --metamorphic

python3 methodological-calibration/run_calibration.py \
  --output /tmp/all_instrument_runs --isolation --metamorphic \
  --fixture-revision d0ba7b6a7c677e16fc517a8d09d3e16d44f5ff22 \
  --implementation-revision YOUR_CODE_SHA
```

OBSERVED: Output directories must be new; existing raw runs are not overwritten. Each record includes the input, output, expectation, comparisons, stdout, stderr, exit code, digests, revision labels, interpreter and environment, unresolved conditions and unexecuted assertions. Caller-supplied revision labels are recorded as declarations; byte hashes establish the local content, not Git ancestry. Scientific outcomes and calibration-test verdicts remain separate.

DERIVED: Synthetic known answers test this implementation within deliberately constructed conditions. They do not supply missing publication measurements or validate field prevalence. Carbon-budget empirical acquisition and the optional proportional-hazards analysis remain explicitly unexecuted. Numerical, physical-resolution and uncertainty tolerances are separate; matching finite trajectories does not establish global equivalence.

## Anchor recovery and contract tests

OBSERVED: `verify_provenance.py` checks ten pinned upstream/frozen artifacts without requiring branch names, repository navigation or a network. It can find renamed local files by their SHA-256. Missing bytes remain VOID; neither a later summary nor a missing manifest is silently reconstructed. Its scope is content identity, not correctness of the original sources. [provenance/CHAIN.json](provenance/CHAIN.json) preserves revisions, digests, parent references, supplied dates and validity limits.

```sh
python3 methodological-calibration/verify_provenance.py --output /tmp/anchor_check.json
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s methodological-calibration -p 'test_*.py' -v
```

## Observed execution and pending review

OBSERVED: Both formal runs passed 3,686 literal assertions and 20 additional metamorphic comparisons, with 124 preserved invocation records each. Each run contains 119 EXECUTED, three BLOCKED and two NOT_EXECUTED dispositions. The complete channel outputs, comparisons and stdout/stderr are in [results/formal_run_01](results/formal_run_01/) and [results/formal_run_02](results/formal_run_02/). Run 2 used a fresh archive of the exact implementation commit; all 124 raw outputs, inputs, comparison records, stdout/stderr and exits matched Run 1. [results/REPEATABILITY.json](results/REPEATABILITY.json) records that comparison. All 101 local contract/instrument unit tests passed.

OBSERVED: [results/SUMMARY.json](results/SUMMARY.json) separates each instrument's fixture assertions, cross checks, unavailable work and pre-existing baseline failures. Original development failures and repairs are preserved in [results/DEVELOPMENT_EVIDENCE.zip](results/DEVELOPMENT_EVIDENCE.zip), not erased or turned into new frozen expectations. Existing repository CI does not automatically exercise this folder; the separate local suite and guarded formal runs are the evidence for it.

OBSERVED (OPEN): Independent operator/model reproduction and blind review remain NOT_EXECUTED. The fresh-process repeat is same-operator reproducibility, not independence. A blind-review package must expose specification, frozen fixtures, expectations and raw records before this README or other implementer interpretation. See [LIMITATIONS.md](LIMITATIONS.md) for unsupported representations, empirical/source acquisition and unresolved boundaries.

OBSERVED (SUBMISSION UPDATE): Main advanced to `6155237181f8edfb40bfc0e28d01762d1252205c` through PR #361 (preflight self-test fake-gh handling only). Final submission preflight at `1f53f50e4c0d3b63f25dcbba8a1e24fb272aaf07` reports G1 HOLD, two commits behind; G3/G5 PASS and G4 NOT_CONFIGURED. There is no methodological-calibration path overlap. The incoming tool change was read. Both repository test CI jobs pass, while the preflight CI job fails for that G1 HOLD. The immutable published freeze and normal commit history are preserved: no rebase, merge or force push. Leave this as a draft with the HOLD disclosed; same-operator raw calibration results are unchanged.
