# WO-M3 measured handoff — JinnZ2/Simulators

Draft PR: https://github.com/JinnZ2/Simulators/pull/359. No merge; independent GPT review and owner G9 review pending.

## Frozen inputs and validated code

Design source: `JinnZ2/JinnZ2@dbcfc04829e9d3c7c6d35ffb8251ecce115cb1ed`, `audit/work-orders/2026-12-02/WO-G1_DESIGN_GPT-6.2.txt`; SHA256 `a5467b88c4f690cde08a2d8f1da4cd60f7d6483754957f1676a2c00cc7b398d6`. All nine policies are the decided README sections at that revision. No policy is supplied for a real repository.

FIRST commit `5376e75479d94b6586009150c8b5148f42e5ac0b` contains only `tools/fixtures/wo_g1_expectations.json`, SHA256 `8218147dda2aaa10821267dfadab72c8bcecb87e7e1452a51adc2e0e41b7716b`. Implementation is its immediate child `01bdf5528f11772a825c03d08e750ec5a8ade02c`. Validated code head after main resync: `719d64cc27d4a45fe511692d90b5b236e2486e67`. Current base used at resync: `e73b259e373f981d5133648ee857eb71737f153a`.

Shared module SHA256: `adc10d1c8d5ac30fd4b05963bb114f6f63e8e3bd49ef126ab0c81db85c88b74e`. Identical across the four repos. Runner SHA256: `ebbfcec491a6695cd030a7194064c13d3601a67ab694b4b79a6ede37c084d73b`. No `ASSIGNMENT_DECLARATIONS.json`, real patterns, or statement fields were declared. The interface in `tools/assignment-contract.md` is not a production declaration.

## Expected versus observed

`wo_g1_results.json` contains every full frozen expected object and its measured observed projection. G1-F01..F35: 35/35 match. Section 13 G1-N01..N08: 8/8 match. Additional frozen owner-policy cases G1-P01..P15: 15/15 match. Total 58/58, zero mismatches. Raw API records, pinned commits/blob content, impaired Git object stores and source snapshots are retained in the delivered evidence archive.

The original 11-check selftest passed before and after implementation. Main subsequently merged WO-P1a G3 failure-handling checks; the resulting 16-check selftest, its G3 helpers and G3 block are preserved verbatim. Final `--selftest`: 16 checks, zero failed. Legacy G4 regex regression checks remain present. Four postimplementation policy regressions pass separately; they are not preregistered cases.

Measured failure before repair: 57/58, G1-F21 falsely PASSed because an empty LABEL placeholder concealed missing assignment extraction. The seven exact comparisons are preserved in `wo_g1_first_observation.json`. Frozen expectations were not changed. Initial runner construction failures and later corrected runner comparisons are also retained outside production repos in the evidence archive.

## Repository preflight

```text
PASS
 - G3 open PR #358 (manus/preflight/wo-m3-assignment-records, draft) touches: tools/agent_preflight.py -> name it; overlapping PRs merge in PR-number order, the later one resyncs
 - G3 branch origin/manus/preflight/wo-m3-assignment-records also touches: tools/agent_preflight.py (name it in the PR or reconcile)
 - G4_NOT_CONFIGURED: semantic assignment declarations absent; legacy regex compatibility only
 - gates: G1=PASS, G3=PASS, G4=NOT_CONFIGURED, G5=PASS
 - G2 CI, G6 repo rules, G7 destructive ops, G8 user decisions: checked by the agent, not here
```

NOT_CONFIGURED stays visible and does not block. This is not a claim that real assignment semantics were assessed.

## Resync and overlap

Upstream WO-P1a #356 was merged during this task; all of its G3 changes and 16-check tests are retained, not overwritten. A normal resync merge preserves the published frozen commit and avoids force-push/history rewrite. This is a documented departure from routine step 3's rebase preference to preserve G7 and preregistration continuity.

Other WO-M3 session: https://github.com/JinnZ2/Simulators/pull/358. Its code and fixture results were not inspected. Distinct branch `manus/preflight/wo-m3-dxx8td3s` preserves this independent implementation. Owner resolves duplicate work; no merge approval is claimed.

## Unbuilt or unverified

No WO-M3 implementation blocker remains. Python 3.8 runtime was not available for execution; code uses stdlib and Python 3.8-compatible assessor syntax, with execution measured on Python 3.12. No real repo declaration, external authorization service, or independent GPT assessment was performed. Final GitHub CI is a separate post-push status, not inferred from local tests.

Broader baselines, not repaired in this work: Simulators unittest 204 tests / five failures, manifest five redirect-contract violations plus 12 unparseable packet-source files; full census timed out after 175 seconds with no verdict. Simulators known-answer registry 89 metrics and retrievability gates pass. method-layer 249 tests pass. Sensors pytest was unavailable (`pytest: command not found`), so that broader suite was not run. Those baselines precede the resync and do not assert current whole-tree health.

## Reproduce

```sh
python3 tools/agent_preflight.py --selftest
python3 tools/agent_preflight_g1_fixtures.py --output /tmp/wo-m3-results.json --keep-repos /tmp/wo-m3-fresh-inputs
python3 tools/agent_preflight_g1_policy_regressions.py --output /tmp/wo-m3-policy.json
```

The retained-input directory must be fresh. The runner refuses to overwrite it or alter the frozen expectation artifact. Existing preserved inputs can also be reacquired directly using their `ACQUISITION.json` full base/head SHAs; impaired inputs must not be repaired before reproducing missing-evidence cases.

Agent: Manus  
Operator: Manus  
Model: unknown (self-report unavailable)  
Session: dXx8Td3sUDWKbLWSWv28uH  
Relayed-from: GPT-6.2 design and Claude WO-M3 via repository owner

OBSERVED: exact pinned design/policy files, commit identities and test outputs above. DERIVED: the frozen comparisons discriminate relocation/reassignment/combined changes and retain history, missing-evidence and authorization channels. PROPOSED: owner and independent GPT review of this draft. OPEN: real repo declarations and duplicate WO-M3 work resolution. FALSIFIER: any reproducible mismatch against unchanged frozen data, missing evidence improving a gate, trailer-only authority, lost transient transitions, or nonidentical tool bytes.
