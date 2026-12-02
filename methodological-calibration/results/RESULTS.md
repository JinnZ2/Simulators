# WO-M4 execution record

OBSERVED: Draft PR [JinnZ2/Simulators #360](https://github.com/JinnZ2/Simulators/pull/360) contains three separately invocable instruments. Fixture-only freeze: `d0ba7b6a7c677e16fc517a8d09d3e16d44f5ff22`. Implementation tested: `ffb7ddfb00bd39b028f750b02d4fa39bcf9f5185`. The results publication revision is recorded externally in the final PR body/report, avoiding self-referential file hashes. No merge, rebase, force push, frozen-byte change or unrelated baseline repair was performed.

## Frozen calibration and independent channels

| Instrument | Frozen instrument cases | Literal assertions | EXECUTED | BLOCKED | NOT_EXECUTED | Failed assertions |
|---|---:|---:|---:|---:|---:|---:|
| SIM-MG-001 | 19 | 134 | 17 | 1 | 1 | 0 |
| SIM-MG-002 | 40 | 2,820 | 37 | 2 | 1 | 0 |
| SIM-MG-003 | 25 | 604 | 25 | 0 | 0 | 0 |

OBSERVED: Each of two formal runs preserves 124 subprocess invocation records. The three instrument packs contribute 3,558 literal assertions; the five cross-instrument fixtures contribute 128 additional literal assertions over separate context-arm calls. All 3,686 passed. Eight additional frozen metamorphic relations contribute 20 comparisons; all passed. The metamorphic paths/tolerances also match their frozen EXPECTED_RESULTS registration. Every output has all required channel envelopes and separate execution/validity/outcome metadata. Per-channel counts are in [SUMMARY.json](SUMMARY.json).

OBSERVED: Per run, statuses are 119 EXECUTED, three BLOCKED, two NOT_EXECUTED and zero PARTIALLY_EXECUTED. MG001's missing-boundary case is BLOCKED and its unacquired empirical carbon-budget companion is NOT_EXECUTED. MG002's missing-length/incompatible-tree companions are BLOCKED; optional proportional-hazards fitting is NOT_EXECUTED. These are successful disposition assertions, not completed empirical/model analyses. No unavailable fixture was removed.

OBSERVED: Raw inputs, outputs, expectations, individual comparisons, stdout/stderr, exits, execution commands, revisions, digests, environment, unresolved conditions and unexecuted assertions are preserved in [formal_run_01](formal_run_01/) and [formal_run_02](formal_run_02/). The second run used a fresh archive of the exact implementation commit. All 124 outputs, inputs, comparison lists, stdout/stderr and exits matched exactly after canonical JSON serialization. Durations and temporary command paths naturally differ. [REPEATABILITY.json](REPEATABILITY.json) preserves the comparison; this is same-operator repeatability, not independent reproduction.

OBSERVED: All 101 local contract/instrument unit tests passed. The standalone tests copied one instrument plus serialization/validation helpers and an anonymous input into an otherwise empty directory, without another instrument or answer key. Frozen-file hashes, metadata fields, missing evidence, malformed inputs, no-overwrite raw-run behavior, meaningful metamorphic observer renaming and runtime socket denial were exercised. Six local anchor-recovery scenarios passed; missing upstream/manifest bytes remained VOID rather than being reconstructed from a later summary. See [ANCHOR_RESILIENCE.json](ANCHOR_RESILIENCE.json).

## Failure history and repository baseline

OBSERVED: Original development failures and their repairs were retained before edits. MG001's first frozen comparison passed 134/134; later generic tests exposed malformed-container and multi-parent independence defects. MG002's first frozen comparison passed 2,817/2,820, with three missing-PIC-length status errors, followed by generic boundary defects. MG003's first frozen comparison passed 603/604, with uncertain endpoint-only discrimination wrongly resolved, followed by generic CLI/projection/unit defects. Final development comparisons passed; expectations and tolerances were not adjusted. Full snapshots, raw records and repair histories are in [DEVELOPMENT_EVIDENCE.zip](DEVELOPMENT_EVIDENCE.zip), with [file digests](DEVELOPMENT_EVIDENCE_MANIFEST.json). Parent integration tests passed before and after a test-only portable scratch-directory correction; production code was unchanged by that correction.

OBSERVED: Required baseline commands ran before new implementation. The manifest enumerated the executable surface. Known-answer registry: 89 registered/expected/exercised metrics, zero NOT_RUN and zero disagreements; exit 0. Retrievability gate: four checks held; exit 0. Root unittest baseline: 204 tests, five failures; exit 1. The post-implementation root re-run also reported 204 tests and the same five failures. Compile RED and duplicate-binding lists were identical; only the compiled-file count grew from 1,521 to 1,532. No calibration path occurs in the actual failure diagnostics. Full before/after logs and [diagnostic comparison](root_failure_diagnostic_comparison.txt.gz) are retained.

Failure headings, verbatim:

```text
FAIL: test_every_py_file_compiles (test_compile_gate.EveryModuleCompiles.test_every_py_file_compiles)
FAIL: test_no_module_binds_a_toplevel_name_twice (test_compile_gate.EveryModuleCompiles.test_no_module_binds_a_toplevel_name_twice)
FAIL: test_no_redirect_names_a_target_that_is_missing (test_run_manifest.TestRedirectContract.test_no_redirect_names_a_target_that_is_missing)
FAIL: test_the_one_known_violation_is_pinned (test_run_manifest.TestRedirectContract.test_the_one_known_violation_is_pinned)
FAIL: test_opens_a_pull_request (test_study_watch.MergesNothing.test_opens_a_pull_request)
```

OBSERVED: The pre-implementation census completed with exit 0 but is not a whole-tree-green claim: 560 modules; GREEN 210, GREEN_UNCOUNTED 22, NONZERO_EXIT_NO_VERDICT 263, RAN_NO_VERDICT 33, SOME_FAILED 19, SOME_FAILED_UNCOUNTED 11, TIMEOUT_OR_ERROR 1, EXCLUDED_SELF_REFERENCE 1. External-audit crosscheck timed out at 300 seconds. All 29 test directories lacked pytest summaries because pytest was unavailable. The census was not repeated after implementation; the new instruments were measured separately.

OBSERVED: Implementation-revision CI reported all three jobs successful: preflight, grounding-layers and simulator-smoke. All job steps and logs were inspected. The warn-only TOOL_CARDS step reported 27 NOT_CHECKED rows due to unavailable repositories/commits, not 27 validated cards. Checkout's existing Node.js deprecation warning was retained. Existing CI does not automatically run methodological-calibration. Local preflight passed G1/G3/G5; G4 was NOT_CONFIGURED. Manual checks confirmed unique fixture manifest rows and inherited MG identifier references rather than a new competing instrument allocation. Preflight self-test: 16 checks, zero failed.

## Unresolved acceptance boundaries

DERIVED: The results calibrate declared synthetic models, not empirical mechanism attribution, field prevalence or universal robustness. Common code performs serialization and validation only; no composite scientific score, weighted aggregation or cross-instrument ranking exists. [LIMITATIONS.md](../LIMITATIONS.md) states supported representations and numerical/resource limits. The source ledger preserves each Kimi reading condition and source classification separately from GPT acquisition and permitted fixture use. Original publications, publication licences and empirical datasets remain unverified/NOT_ACQUIRED; no abstract-only or unread source was promoted into an OBSERVED empirical fixture.

OBSERVED (OPEN): Independent model/operator reproduction and blind review are NOT_EXECUTED. [BLIND_REVIEW_PROTOCOL.md](BLIND_REVIEW_PROTOCOL.md) and the separately delivered ordered bundle expose specification, frozen inputs, frozen expectations, raw evidence and exact code before implementer summaries. Reviewer identity, assessment and unresolved empirical evidence remain VOID. Submission is an implementation/evidence draft, not an independent acceptance decision.

PROPOSED (FALSIFIER): Any changed original frozen bytes, answer-key/fixture-ID production dispatch, lost channel/raw slot, copied report counted as independent evidence, finite geometry overwriting detected dynamics, unread literature promoted to empirical validation, or same-operator repeat relabeled independent review would falsify the corresponding submission claim. Leave the draft open for those checks and for the owner's acceptance decision.

OBSERVED: Copied raw text logs use lossless `.gz` packaging to retain their original whitespace and bytes. `PACKAGING_NOTES.json` records both compressed and uncompressed hashes; no diagnostic text was trimmed.

OBSERVED (SUBMISSION UPDATE): Main advanced to `6155237181f8edfb40bfc0e28d01762d1252205c` through PR #361 (preflight self-test fake-gh handling only). Final submission preflight at `1f53f50e4c0d3b63f25dcbba8a1e24fb272aaf07` reports G1 HOLD, two commits behind; G3/G5 PASS and G4 NOT_CONFIGURED. There is no methodological-calibration path overlap. The incoming tool change was read. Both repository test CI jobs pass, while the preflight CI job fails for that G1 HOLD. The immutable published freeze and normal commit history are preserved: no rebase, merge or force push. Leave this as a draft with the HOLD disclosed; same-operator raw calibration results are unchanged.
