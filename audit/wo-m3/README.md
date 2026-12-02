# WO-M3: synthetic assignment-evidence suite passes; review remains open

Manus implemented the WO-G1 assignment-location, semantic-ownership and authorization-record mechanism in `tools/agent_preflight.py`. The four copies in JinnZ2, Simulators, AI-Consciousness-Sensors and method-layer are byte-identical, SHA-256 `00328438ac4794278e63e26030103c265133b87e47a81e0d5afee0e465773800`. This is an opt-in evidence mechanism, not adoption of real repository assignment policies. All four pull requests remain drafts. No merge, permission approval or GPT blind review has occurred.

Live local preflights and the observed GitHub checks are green, with real G4 explicitly NOT_CONFIGURED. A second Manus task has also published overlapping WO-M3 drafts: [JinnZ2 #67](https://github.com/JinnZ2/JinnZ2/pull/67), [Simulators #359](https://github.com/JinnZ2/Simulators/pull/359), [Sensors #97](https://github.com/JinnZ2/AI-Consciousness-Sensors/pull/97) and [method-layer #66](https://github.com/JinnZ2/method-layer/pull/66). Its measured tool hash differs from this implementation. Both histories are preserved, and duplicate-claim reconciliation remains OPEN for the owner. No correctness comparison or independent GPT review of that task is claimed. See the [submission checkpoint](FINAL_PREFLIGHT.md). **Merge disposition remains HOLD despite green automated checks.**

## Frozen inputs and published chronology

The dispatch is JinnZ2/JinnZ2 commit `38afe1a42731493308984df74dd59c1a5b7110a8`, `audit/work-orders/2026-12-02/README.md`, section WO-M3. The verbatim GPT-6.2 design has SHA-256 `a5467b88c4f690cde08a2d8f1da4cd60f7d6483754957f1676a2c00cc7b398d6`. The expectation JSON has SHA-256 `765944418c11b2578137a37b596bb4127d92e6cc9b6cdd618524e6222cce003d` in every target.

The expectation JSON, fixture contract, integration contract and verbatim design were committed, pushed and remotely checked before implementation. They remain byte-for-byte equal to those commits. The portable harness uses the root freeze identifier as its canonical catalog identifier; this does not replace the separate freeze commit in each repository.

| Repository / draft | Expectation freeze | First implementation and failing assessment |
|---|---|---|
| [JinnZ2 #66](https://github.com/JinnZ2/JinnZ2/pull/66) | `f4e4fb1e52cbaaed2905f95e0097e395b6439086` | `9a275c6a88a71d45f3efdd4020dd377ab4958764` |
| [Simulators #358](https://github.com/JinnZ2/Simulators/pull/358) | `2dd7d97678303e6fcb1c60aa934f3e6a4ef35e77` | `e1d4a22c550ca07b0f05c072b314a2e4bf41d5d9` |
| [AI-Consciousness-Sensors #96](https://github.com/JinnZ2/AI-Consciousness-Sensors/pull/96) | `20915e076f303db612fc9f51115328cf703107bd` | `ee2ef5764fa3c70dee5f38fb2426a7fa1d2a7cbe` |
| [method-layer #65](https://github.com/JinnZ2/method-layer/pull/65) | `3de1ec62c40b91d7b9515787fe4050720b6434be` | `eb5168e45131e04d58d74e76e5624729516ed185` |

The initial tool, SHA-256 `43b9f10f6a8a04d1a816db0e8ecbd524a26e5bb4315580495d132d8079921af5`, failed: **33/35 fixtures, 7/8 invariant groups, 30,503/30,509 assertions** in the final strengthened initial assessment. There were six failed rows, zero unasserted constraints and zero API exceptions. The initial implementation, initial verdicts, assertion summary, two separately documented harness repairs and original raw runs were preserved before implementation repairs. A passing assertion-coverage measure was not represented as passing acceptance.

Current main had meanwhile acquired Perplexity's WO-P1a G3 failure handling. The work branches were resynced using additive, attributed merges rather than rebasing published freeze/assessment history. This deliberately preserves the published evidence commits and avoids force-push or history rewriting. No merge to main was performed.

| Repository | Resynced main | Additive resync commit |
|---|---|---|
| JinnZ2 | `043012e0c2596d0319ad16177af30d8d4bbb7764` | `dade530c1184975597f2355d0b5f28bcc670f247` |
| Simulators | `e73b259e373f981d5133648ee857eb71737f153a` | `e1364deefba03bb52d39b57fbf4b9889202d7fd5` |
| AI-Consciousness-Sensors | `fe658d1e39350155ac35590a9e6184fbd298aa95` | `f3fa42ca51df39d95df5f566c758d44d5e124f40` |
| method-layer | `23d4fa5ec90ab459f4de2d98d0b3bed507ba0058` | `ee9e39d20a6e091d6f09b435ff74e6b9d2d90e87` |

## Three bounded repairs

**F21 — independent blob availability.** The tool now genuinely reads all declared-scope blobs across the acquired revisions, including required parent revisions, even when an assignment extraction pattern is absent. It retains revision/path/blob read evidence and reports blob coverage separately. Counts, locations, operation, semantics and authorization do not become configured merely because blob acquisition succeeded. An intermediate repair run passed 34/35 fixtures and all eight invariants but still lacked the blob status on the unconfigured record itself; that failed run is also preserved. The final repair exposes the measured status both in the summary and the affected record.

**F35 — independent namespaces.** Active assignment record ranges in a peer namespace are not treated as new reference artifacts in an unchanged namespace. This is generic declaration-based behavior, not a fixture-ID special case. Ordinary references and excluded historical quotations remain reference evidence. Alpha now reports NO_CHANGE while beta independently reports CREATE.

**M08 case 2 — unknown authorization applicability.** When an observed previous/new binding or operation is VOID, the independently acquired verifier artifact is retained but applicability remains VOID. A concrete receipt compared against unknown evidence does not demonstrate INVALID_SCOPE. Fully observed wrong-identifier and wrong-operation receipts still produce INVALID_SCOPE; verified matching denial remains distinct from missing evidence.

No frozen expectation, finite allowed-answer set, synthetic declaration policy or integration choice was changed during these repairs. The final harness Python files are byte-identical to the strengthened harness used for the initial failing assessment.

## Final reproduction

Each repository copy was independently invoked through the committed harness under genuine CPython 3.8.20. Each invocation built its own synthetic Git inputs and completed **100 acquisitions**. Every copy returned:

- **35/35 fixture groups and 8/8 invariant groups passed.**
- **30,497/30,497 assertions passed; zero failed and zero UNASSERTED.**
- **681/681 frozen fixture constraint paths and 84/84 formal relation paths asserted.**
- Zero API exceptions; synthetic input and tool fingerprints unchanged throughout acquisition.

M07 repeats all 35 fixtures on the same pinned objects, not newly rematerialized substitutes. M08 executes all four mandatory evidence removals. The other invariant subcase counts are M01 3, M02 2, M03 1, M04 12, M05 6 and M06 2. These are subcases, not extra invariant groups.

The final assertion denominator is twelve lower than the initial 30,509. All twelve are per-anchor checks for the three spurious cross-namespace reference anchors removed from F35. The harness was not relaxed: all 681 fixture paths and 84 relation paths remain asserted. Full per-assertion and per-constraint mappings are retained.

The independent harness-only negative controls pass **12/12** under Python 3.8. A separate, explicitly post-repair exploratory control removes one actual F21 blob: all **6/6** checks pass, with blob coverage degrading to UNAVAILABLE while assignment configuration remains NOT_CONFIGURED and counts remain VOID. It is not counted as another frozen fixture or preregistered result.

From any target repository root:

```sh
python3 tools/assignment_fixture_harness/test_assignment_records.py \
  --tool "$PWD/tools/agent_preflight.py" \
  --expectations "$PWD/audit/wo-m3/expectations.json" \
  --output /tmp/wo-m3-reproduction

python3 tools/assignment_fixture_harness/harness_selftest.py \
  --output /tmp/wo-m3-harness-controls.json

python3 tools/agent_preflight.py --selftest
```

Use Python 3.8 or later, standard library and local Git. Each harness invocation allocates a new `run-NNNN` directory and never overwrites an earlier run. For exact interpreter paths, commands, hashes and exit codes see `FINAL_COMPATIBILITY.json`. Archived absolute sandbox paths record original invocations; rerun the harness to materialize inputs in another location rather than treating those paths as portable commands.

## Routine checks and broader regressions

All four tools compile under Python 3.8.20 and Python 3.12.3. All **16/16 routine selftests** pass under both interpreters in every repository. The entire selftest function and both newly merged G3 helper functions are AST-identical to current main. Thus the original eleven checks and Perplexity's five additional failure cases are preserved, not replaced with new assertions.

Broader checks were kept separate from WO-M3's synthetic acceptance:

- **method-layer:** 249 unittest tests pass on Python 3.12, 21.835 seconds reported by unittest. This was already above the approximate ten-second target in the original baseline; no unrelated optimization was attempted.
- **AI-Consciousness-Sensors:** 106 pytest tests pass on Python 3.12, 25.78 seconds, using its declared `pytest` and `numpy` dependencies in an isolated sandbox venv. The earlier provisioned Python 3.8 run also passed 106 tests but was not substituted for this later-version run. The original system-Python attempt lacked pytest; that was a dependency blocker, not failed assertions.
- **Simulators known-answer gate:** 89/89 metrics registered and exercised, zero NOT_RUN, zero registry disagreements, exit 0. The registry's two expected pinned red cases remain pinned.
- **Simulators root unittest suite:** 204 tests run; the same five baseline failure identities persist. They are `test_every_py_file_compiles`, `test_no_module_binds_a_toplevel_name_twice`, `test_no_redirect_names_a_target_that_is_missing`, `test_the_one_known_violation_is_pinned` and `test_opens_a_pull_request`. No unrelated baseline was repaired or relabeled green.
- **Simulators manifest enumeration:** 1,525 tracked Python files, five contract violations and twelve unparseable archived files; exit 1. This is enumeration, not execution. The earlier inventory contained 1,515 files; the new main discovery scripts and committed harness account for the expanded inventory. The existing violation/archive findings remain outside this work order.

Local real-repository preflight and live CI snapshots are recorded separately in `FINAL_PREFLIGHT.md`; a synthetic PASS does not assert that all repository CI is green. G9 still requires the owner because the preflight tool itself changes.

## Evidence and boundaries

The repository's `audit/wo-m3/` retains frozen inputs, immutable initial failure records, `FINAL_ASSESSMENT.json`, `FINAL_VERDICT.txt`, `FINAL_CONSTRAINT_COVERAGE.json`, `FINAL_COMPATIBILITY.json` and `FINAL_RUN_EVIDENCE.zip`. The ZIP contains that repository's full final raw run, including exact source snapshots, frozen inputs, assertions, bare synthetic Git objects/manifests, declaration translations, scoped fictional receipts, callback requests, observations and safety fingerprints. `REGRESSION_LOGS.zip` preserves original and final broad-regression logs and declared dependency versions. The separately delivered complete evidence bundle also preserves all four initial runs, the intermediate repair failure, all four final runs, runner scripts and live submission snapshots.

The implementation uses the frozen C01 raw-diff accounting choice while preserving complete binding changes separately. It emits chronological, parent-specific records and keeps inherited merge evidence distinct from novel creation. Semantic identity is literal declared extraction, not fuzzy or LLM equivalence. There is no production verifier, credential, authority list, network backend or real declaration installed. The CLI does not load an in-tree approval as authority. History is limited to locally reachable evidence; shallow, missing and explicitly reported rewritten history remain bounded rather than being invented.

The declaration inventory is complete only for the four pinned workflow reads, PARTIAL for ecosystem-wide discovery and NOT_ACQUIRED for effective runtime environment values. No real declaration location has been selected, so discovery from a real authoritative declaration remains unavailable, not silently satisfied by the synthetic path.

All nine section 15 decisions remain **VOID**: relocation authorization boundaries; namespaces allowing multiplicity; authoritative semantic fields; permitted normalization; authorizing actors or records; NOT_CONFIGURED merge effects; historical reuse; cross-repository shared namespaces; and authoritative declaration location. Synthetic declarations and grants are test inputs, not defaults or real permissions.

The later GPT blind results review has **not** occurred. Draft publication, local checks and synthetic success do not complete that review or approve G9. The owner retains all merge and policy decisions.

## Routine reasoning and provenance

**OBSERVED:** Hash-pinned design and frozen expectations; original failing results; exact repaired outputs; independent four-copy invocations; current-main G3 work; compatible selftests; broad-regression baselines and reruns.

**DERIVED:** The final mechanism satisfies the frozen synthetic fixture and invariant predicates. This follows from assertion-level results with complete constraint coverage, not from a process exit or count conservation alone.

**PROPOSED:** Keep the additive evidence mechanism available for explicit, independently provisioned declarations and authorization verification. No real policy activation is proposed by these drafts.

**OPEN:** Owner review, G9 permission decision, GPT blind review and all real section 15 policies remain unresolved. Existing Simulators broad failures are not repaired here.

**FALSIFIER:** Any frozen constraint failure, evidence loss improving a gate, incorrect immutable anchor, cross-namespace contamination, missing intermediate transition, authorization inferred from Git assertions, changed frozen bytes or nonidentical tool copies invalidates the corresponding completion claim.

Agent: Manus. Operator: Manus. Model: unknown. Session: `https://manus.im/app/7CHpscabHrc1asY69WMNwg`. Relayed design: GPT-6.2 via owner dispatch. Every new commit includes Agent, Operator, Model, Session, Based-on, Scope and Not-checked trailers; design-derived content also identifies the relay. Content and navigation are committed separately. Drafts only; no merges.

Local evidence: [final verdict](FINAL_VERDICT.txt), [assessment](FINAL_ASSESSMENT.json), [constraint mapping](FINAL_CONSTRAINT_COVERAGE.json), [raw final run ZIP](FINAL_RUN_EVIDENCE.zip), [compatibility](FINAL_COMPATIBILITY.json), [preflight and CI status](FINAL_PREFLIGHT.md), and [frozen fixture catalog](expectations.json).
