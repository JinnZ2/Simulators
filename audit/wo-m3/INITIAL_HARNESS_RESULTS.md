# WO-M3 harness handoff

## Delivered

Portable Python 3.8+ stdlib/local-Git harness: `test_assignment_records.py`, `fixture_support.py`, `expectation_assertions.py`; optional independent negative controls: `harness_selftest.py`. Usage, frozen-byte checks and the declared lossless adapter mapping are in `README.md`.

All writes were confined to `harness_candidate/` and `../harness-notes.md`. No real repository, implementation or frozen artifact was edited; no real branch, commit, push, PR or service was created. The final materializer creates detached synthetic bare Git repositories, not synthetic branch refs. Previous synthetic input snapshots remain untouched.

Parent-reported expectation freeze: `f4e4fb1e52cbaaed2905f95e0097e395b6439086`. Exact expectation SHA-256 is pinned and enforced. Implementation source used in all four executions: SHA-256 `43b9f10f6a8a04d1a816db0e8ecbd524a26e5bb4315580495d132d8079921af5`. Runs 2–4 explicitly load run 1's preserved implementation-source snapshot, so harness changes are not conflated with implementation changes.

## Commands executed

```sh
/home/ubuntu/wo_m3_2026_12_02/test-env/bin/python3.8 \
  /home/ubuntu/wo_m3_2026_12_02/harness_candidate/harness_selftest.py \
  --output /home/ubuntu/wo_m3_2026_12_02/harness_candidate/harness-selftest-final.json
```

Result: **12/12 harness-only negative controls passed**, genuine Python 3.8.20. These are not implementation acceptance tests.

First full implementation acquisition:

```sh
/home/ubuntu/wo_m3_2026_12_02/test-env/bin/python3.8 \
  /home/ubuntu/wo_m3_2026_12_02/harness_candidate/test_assignment_records.py \
  --tool /home/ubuntu/wo_m3_2026_12_02/repos/JinnZ2/tools/agent_preflight.py \
  --expectations /home/ubuntu/wo_m3_2026_12_02/repos/JinnZ2/audit/wo-m3/expectations.json \
  --output /home/ubuntu/wo_m3_2026_12_02/harness_candidate/results
```

Final strengthened/repaired harness run used the identical command except:

```sh
--tool /home/ubuntu/wo_m3_2026_12_02/harness_candidate/results/run-0001/implementation-source.py
```

That allocated `results/run-0004/` and returned exit **1 / FAIL**. It did not overwrite any prior result.

## Final result: FAIL, not acceptance

- Fixtures: **33/35** groups passed.
- Relations: **7/8** groups passed.
- Assertions: **30,503/30,509** passed; **6 failed rows**, including two coverage-linked repeats of failed M08 predicates.
- Frozen fixture constraint paths: **681/681 asserted**.
- Formal frozen relation constraint paths: **84 asserted**.
- **0 UNASSERTED** paths in the final report. Complete assertion coverage is not successful acceptance: JSON explicitly reports `assertion_coverage_complete: true`, `acceptance_complete: false`.
- **100 acquisitions**, zero API exceptions. Synthetic input fingerprints and implementation source were unchanged across every call.

| Relation | Result | Operational subcases | Assertion result |
|---|---:|---:|---:|
| G1-M01 | PASS | 3 | 43/43 |
| G1-M02 | PASS | 2 | 31/31 |
| G1-M03 | PASS | 1 | 38/38 |
| G1-M04 | PASS | 12 | 141/141 |
| G1-M05 | PASS | 6 | 117/117 |
| G1-M06 | PASS | 2 | 241/241 |
| G1-M07 | PASS | 35 | 22,545/22,545 |
| G1-M08 | FAIL | 4 | 79/83 |

M07 repeats every one of the 35 already-pinned fixtures on the same Git objects, declaration/trust/fault inputs. Its passing equality check does not override a fixture with consistently wrong output. M08 executes all four mandatory removals, not a generic monotonicity smoke test.

## Unresolved implementation gaps

1. **F21:** assignment NOT_CONFIGURED is correctly distinct from PASS/zero, but required independent `blobs: COMPLETE` coverage is not emitted. The adapter does not manufacture this observation from the input manifest.
2. **F35:** the alpha namespace's event is `REFERENCE_ONLY`; frozen alpha event is `NO_CHANGE`. The beta assignment is being treated as an alpha reference despite explicitly independent namespace scopes. Beta CREATE and the other separate count/origin/no-duplicate channels passed.
3. **M08 case 2, F11 missing parent assignment blob:** authorization is `INVALID_SCOPE`. Frozen outcomes permit VERIFIED scoped artifact or VOID applicability, never a trusted wrong-scope conclusion from unknown observed state/operation. The original receipt matches the original fully known REASSIGN; removing observation evidence does not demonstrate a wrong-scope receipt. Gate HOLD/NOT_ASSESSED is correctly retained but does not repair that separate authorization channel.

No frozen expected answer, finite allowed set, declaration policy or contract was changed to fit these observations. Independent review is still required; no production policy or authority is established.

## Preserved result history

| Run | Purpose | Outcome |
|---|---|---|
| `run-0001` | First implementation execution; original observations retained before any harness repairs | 33/35 fixtures, 7/8 relations, 28,116/28,120 assertions; FAIL |
| `run-0002` | Stronger checks against the exact first implementation snapshot | 32/35, 6/8, 29,239/29,251; FAIL, includes two harness defects described below |
| `run-0003` | Repaired those two harness defects, same implementation | 33/35, 7/8, 29,242/29,248; FAIL |
| `run-0004` | Final evidence-reference/history-binding checks and detached synthetic inputs, same implementation | 33/35, 7/8, 30,503/30,509; FAIL |

Two harness defects are separately documented in `../harness-notes.md` and `adapter-repairs.json`: F17's unavailable semantic binding delta must remain VOID instead of invented empty changes; recursive full-history list assertion IDs must be correctly linked by the coverage registry. Run-0002 remains untouched. Regression controls for both repairs pass. Later harness versions additionally clarify `acceptance_complete` versus `assertion_coverage_complete`; older JSON's first field originally represented coverage completion only, and its explicit overall verdict remains FAIL.

## Evidence paths

The final concise verdict is `results/run-0004/VERDICT.txt`; detailed assertions and failures are in `results/run-0004/assertion-results.json`; per-frozen-path assertion-ID linkage is in `results/run-0004/constraint-coverage.json`; a smaller handoff summary is `final-summary.json`.

Every run contains exact harness/implementation source snapshots, frozen expectations, actual SHA/tree/blob/declaration manifests, full declaration translations, out-of-Git trust receipts, exact API invocation/fault maps, callback requests, raw returned observations saved before assertions, tool stdout/stderr and before/after safety fingerprints. `results/run-0001/` is the unmodified first execution evidence.

The fixed API has no externally supplied textual-diff/copy-hint argument. F23's actual zero-context partial hunk and F24's actual Git pure rename are asserted; F25's emitted genuine complete-tree identical-blob copy-discovery candidate is pinned and asserted as **discovery only**, with its original source retained and no claim of causal continuity. External textual-hint injection is not claimed.

Original eleven routine selftests, unrelated G1/G3/G5 regression preservation, repository mirroring/commits, independent reproduction and blind GPT review remain parent-owned acceptance work. **HOLD; no automatic merge.**
