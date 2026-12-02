# WO-M3 submission checkpoint — no merge authorization

The local real-repository preflight returned exit 0 in all four repositories. It printed **G1=PASS, G3=PASS, G4=NOT_CONFIGURED(merge-policy VOID), G5=PASS**. An explicit assignment report without a declaration confirms NOT_CONFIGURED, not assessed assignments or authority. No real declaration or ID pattern was invented to turn G4 green.

The observed GitHub checks on the separately committed navigation heads were all SUCCESS: root JinnZ2 preflight; Simulators preflight, grounding-layers and simulator-smoke; Sensors validate/preflight/test checks; method-layer preflight. The local preflight summaries and exact CI check URLs/timestamps are in `FINAL_PREFLIGHT.json` and `FINAL_CI_SNAPSHOT.json`. Those files identify the tested navigation head, rather than claiming to test the later commit that stores this record. All code at those heads is the final SHA-256 `00328438ac4794278e63e26030103c265133b87e47a81e0d5afee0e465773800`.

Passing process/check status does not settle the merge routine. In particular, G3's printed PASS means its acquisition did not fail; its overlap diagnostics below remain material and are not an automatic permission to merge. G9 owner approval and later GPT blind review remain pending. **Merge disposition: HOLD.**

## Newly observed duplicate implementation claim

A second Manus task, session `dXx8Td3sUDWKbLWSWv28uH`, has published another WO-M3 draft set on `manus/preflight/wo-m3-dxx8td3s`:

- [JinnZ2 #67](https://github.com/JinnZ2/JinnZ2/pull/67), overlapping our #66.
- [Simulators #359](https://github.com/JinnZ2/Simulators/pull/359), overlapping our #358.
- [AI-Consciousness-Sensors #97](https://github.com/JinnZ2/AI-Consciousness-Sensors/pull/97), overlapping our #96.
- [method-layer #66](https://github.com/JinnZ2/method-layer/pull/66), overlapping our #65.

All four overlap `tools/agent_preflight.py`. Their source fingerprint, measured at the recorded fetched heads, is `adc10d1c8d5ac30fd4b05963bb114f6f63e8e3bd49ef126ab0c81db85c88b74e`; this task's four tools instead share `00328438ac4794278e63e26030103c265133b87e47a81e0d5afee0e465773800`. They are separate implementations, not byte-identical drafts of one implementation.

The other task's PR bodies and claim metadata were read; its source was fingerprinted, not correctness-reviewed, and its fixture results were not independently validated. Its separate expectation catalog and reported test denominator must not be substituted for this task's frozen catalog and 35/8 group results. Both tasks identify Operator Manus: a separate task is not, by itself, independent operator review or the later GPT blind review.

No commit, branch, PR, expectation or result in the other task was modified. Both published histories are retained. **Duplicate-claim reconciliation remains OPEN for the owner; neither candidate is silently adopted.** PR-number ordering and resync/retest apply before any eventual merge, but do not themselves decide which candidate to adopt. Exact claim heads and measured tool hashes are in `CONCURRENT_CLAIMS.json`.

## Other overlaps retained

Perplexity WO-P1a is now merged: JinnZ2 #64, Simulators #356, Sensors #94 and method-layer #63. Those G3 helpers and the full 16-check selftest were retained, with AST equality to main checked separately. This is the implemented G3 reconciliation, not approval of other open claims.

The additive entry-point links overlap existing README claims in Simulators #248 and #260, and method-layer #28. Their bodies were read; their gap-instruments/meander content is not altered or incorporated by WO-M3. These older open claims must be considered in number order and resynced before a merge.

Fetched-branch diagnostics additionally name root `origin/claude/corpus-prior-audit` on the discovery cache and `origin/claude/drift-archive-audit-s2wrfa` on README; Simulators `origin/archive/aos-constraint-chain-corpus`, `origin/claude/aos-constraint-chain-corpus` and `origin/claude/reversible-loop-triage-rubric-2vu4tt` on README; and method-layer `origin/claude/reversible-loop-triage-rubric-2vu4tt` on README. The duplicate WO-M3 branch appears in each repository. All raw diagnostics are preserved in `FINAL_PREFLIGHT.log`. None of these branches was rewritten or deleted.

## Remaining gates

G1 and G5 were observed passing on the exact recorded heads. The final delivery additionally checks published heads, freeze ancestry, all mandatory trailers, main ancestry, unchanged frozen bytes, clean working trees and tool-byte parity. G2's green workflow checks do not cover every local broader test: the same five Simulators root-suite baseline failures and its manifest violations remain documented separately.

G6 repository rules were read and existing scoped conventions retained. G7 uses additive commits/merges, not force-push, amendment, history rewriting, deletion of others' files or changes to frozen artifacts. The rebase preference was deliberately replaced by an additive main merge to preserve already published expectation-freeze and first-failure commit identifiers. G8's policy decisions remain VOID. G9 still requires the owner because this work changes the preflight tool. No automatic merge, owner approval, policy activation or GPT blind review occurred.
