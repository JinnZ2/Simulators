# IMPLEMENT — WO-C1: Simulators #249

| field | result |
|---|---|
| Outcome | **RESOLUTION_DRAFT_WITH_OPEN_CHOICES — HOLD for catalogue adoption and review; no merge** |
| Original PR | https://github.com/JinnZ2/Simulators/pull/249 — OPEN, original branch unchanged |
| Replacement draft | https://github.com/JinnZ2/Simulators/pull/353 |
| New branch | `manus/conflict/simulators-249-20261202` |
| Default-main anchor | `aba60efa6931e9e4d44c759562e780ae2a97270c` |
| Original head | `0d5aa58a8423db254b3e6858d9e265d296d4cd55` |
| Merge base | `dd8beb28b248277183611a4144f6a9ed1fcb5818` |
| Actual conflicting paths | **`CLAUDE.md` only** |
| Carrying commit for the complete intended change | VOID — not superseded |
| Original PR API base SHA | `0655e8be2d090030f8e568a8b68b36afdc98fbec`; base ref `main` |
| Analysis base | Current default-main branch API SHA above, not the older PR API base snapshot |
| Claim commit | `2eef3102eeb9033d4280c051fd990ffdd5d7ed0f` |
| Integration commit | `e9ca3fe3143ed8f000f62687c32c59a78d328677` |
| CI | NOT_REPORTED: workflows exist, but no check runs or workflow runs reported for the integration head; not a green-CI claim |

Frozen Git source URLs: [main](https://github.com/JinnZ2/Simulators/commit/aba60efa6931e9e4d44c759562e780ae2a97270c), [original](https://github.com/JinnZ2/Simulators/commit/0d5aa58a8423db254b3e6858d9e265d296d4cd55), [merge base](https://github.com/JinnZ2/Simulators/commit/dd8beb28b248277183611a4144f6a9ed1fcb5818), [original API base](https://github.com/JinnZ2/Simulators/commit/0655e8be2d090030f8e568a8b68b36afdc98fbec). GitHub reads used authenticated preconfigured `gh`; no browser, login, global configuration change, or central-register edit.

## Both-side changes since the merge base

| path | Default main | Original #249 head | Preservation / integration |
|---|---|---|---|
| **`CLAUDE.md` — actual content conflict** | +189/−4 lines. Adds nine top-index entries including forest-model-ledger, relational-playground, crossrun, blind-reader, mode sequence, warnings, configuration, load-withheld and reasoning-toolkit; expands the tools index. Also adds later TOOL_FINDER, concept-map, channel, ICSC, orientation, law-audit and potential catalogue details. | +3/−0 lines: top-index model-relay entry plus optical-switching and scope-audit-lab catalogue statements later in the file. | Main's entire canonical file is byte-unchanged. Exact base/main/original files are named snapshots; exact original catalogue patch is retained. Catalogue adoption is OPEN, not silently discarded or approved. |
| `tools/known_answer.py` — changed on both sides, **not** a Git conflict | +84/−1. Three relational-playground registrations, their expected IDs, seed call and helpers; docstring repaired to say **both** seeds are pinned failing. Carrying docstring repair is [918bbcca](https://github.com/JinnZ2/Simulators/commit/918bbcca11aaab98a23b161958d247126181b66c). | +140/−0. Four SAL/OSC expected metrics, three seed calls, loaders and nonconstant known-answer cases for null expectation, energy per bit, retention line and Sharrock fit. | Clean merged blob, all main lines retained in order and every original insertion retained. Exact three inputs archived. Main docstring repair remains. |
| `tests/test_known_answer_gate.py` — changed on both sides, **not** a Git conflict | +3/−0: relational-playground manifest entries. | +4/−0: SAL/OSC manifest entries. | Both additions kept. Existing PINNED tuples unchanged. Exact three inputs archived. |
| 83 new paths | All absent. | model-relay: 4 files; optical-switching: 22 files; scope-audit-lab: 57 files. | Every new file imported at its original path with exact Git-source bytes. All SHA-256 hashes and source URLs are in `MANIFEST.json`. |

The conflict is the competing insertion after `extraction-chain-join` in the top index: main's later catalogue versus the original model-relay entry. The original PR body's October claim of a clean merge is not current evidence. Frozen `git merge-tree --write-tree <main> <original>` exits **1**, reports `CONFLICT (content): Merge conflict in CLAUDE.md`, and only auto-merges the other two modified paths.

Main does **not** carry the complete intended change: all 83 additions are absent and all three modified originals differ from main. The clone-refspec note is already common to the merge base, main and original head; it is not one of #249's three root additions and does not supersede this PR. TAF #88 was not processed under this unit.

## Preservation boundary and exact paths

Review directory: `conflict-review/simulators-pr-249-20261202/`.

- `MANIFEST.json`: frozen source URLs, source SHAs, Git blobs, SHA-256 hashes, and all 85 integrated paths.
- `snapshots/{merge-base,main,original-head}/CLAUDE.md.snapshot`.
- `snapshots/{merge-base,main,original-head}/tools/known_answer.py.snapshot`.
- `snapshots/{merge-base,main,original-head}/tests/test_known_answer_gate.py.snapshot`.
- `evidence/original-catalogue-additions.diff`: the named original alternative to canonical catalogue adoption.
- `evidence/merge-base-to-{main,original}.diff`: exact full both-side diffs, evidence only, not a whole-repository audit. These are large (approximately 11 MiB and 1.3 MiB).
- `evidence/merge-tree.txt`, `original-pr.json`, `main-branch.json`: frozen conflict/API evidence.
- `check_preservation.py`: opt-in byte-preservation, additive integration and scoped compile check. Snapshots use `.snapshot`, not executable `.py`, so archived registrations are not mistaken for active code.

No existing files deleted, pinned/verbatim records overwritten, licenses changed, conflict markers left in scoped executable files, original refs modified, or PRs closed/merged. Delivered lab files, reports, sample outputs and preregistration (including its original erroneous pin and append-only correction) remain exact. SAL-WO5 decision **D2 KEEP SEPARATE** is carried from the original PR body; this task builds no adapter and makes no fold-in decision. Historical source status text is preserved, not recast as newly verified truth.

## Targeted checks and failed attempts

All Python runs used `PYTHONDONTWRITEBYTECODE=1`, avoiding cache files entering the delivered-file hash boundary.

| check | actual result |
|---|---|
| New preservation / scoped Python compilation | **137 checks, 0 failed**; exact 9 snapshots, 83 original new files, two compatible integrated files; canonical root unchanged |
| Lab 0.1 / 0.2 / 0.3 unittest suites, run separately | **11 / 31 / 56 tests, all pass** |
| Standalone SAL checks | confound 22/22; fold probe 2/2 (numpy available); null expectation 19/19; claim tracker 14/14 |
| Standalone OSC checks | barrier 26/26; citations 12/12; decision 18/18; Sharrock 9/9 |
| Delivered-file checks | scope 15/15; optical 29/29; both pinned hashes hold |
| Real scan `run_scan.py --check` | `stream and series reproduce: True`; no write |
| Relay check / selftest | 7/7 real rows OK; 9/9 selftest |
| Baseline and integrated calibration gate tests | 23 tests pass on each |
| Existing calibration-output comparison | **89 metrics / 371 case records byte-equivalent as JSON objects**; baseline 369 PASS + 2 pinned FAIL; integration adds 18 PASS cases over four metrics, yielding 387 PASS + 2 pinned FAIL; 0 NOT_RUN or unexpected disagreements |
| Repository preflight with SAL/OSC assignment regex | **PASS**, G1/G3/G4/G5 PASS; overlaps are notes, not silently waived |
| Authored/code-only `git diff --check` | PASS |
| Full staged `git diff --check` | Exit **2**, 2,510 whitespace diagnostics over three exact evidence diffs and the exact original relay sample. Bytes deliberately not cleaned. |
| Initial manifest required by AGENTS | 1,514 files enumerated; exit 1, 5 contract violations and 12 UNPARSEABLE records. Existing recorded paths, not new #249 findings; full output retained. |
| Failed discovery attempts | SAL discovery exit 1 with 3 loader errors; OSC discovery exit 1 with 4 loader errors, each **SystemExit: 0** from standalone scripts. Every script printed passing checks, and direct documented entry points subsequently exited 0. Attempts retained, not erased. |
| GitHub CI | Checks/workflow runs not reported. Workflow presence does not prove execution or success. |

Local full evidence is under `/home/ubuntu/wo_2026_12_02/items/c1-04/`: `checks/`, `checks.json`, `targeted-check-run.log`, `preflight-integration.log`, `staged-diff-check.log`, `manifest-initial.log`, `calibration-{main,integration}.json`, `calibration-comparison.json`, frozen API JSON and both diffs. Failed attempts and the detached `baseline-main` worktree remain available.

## Overlap and outstanding choices — HOLD

| item | current evidence / remaining action |
|---|---|
| Canonical catalogue | Main remains unchanged; the full original alternative and the +3 patch are retained. Adopting catalogue text into `CLAUDE.md` changes an agent-rule file, so this draft does not approve it. |
| [Original #249](https://github.com/JinnZ2/Simulators/pull/249) | Explicit source overlap; this is a preservation draft, not a second independent build or an instruction to close the original. |
| [#248](https://github.com/JinnZ2/Simulators/pull/248) | Frozen head `75b5f7f879ec9136496a44eb3a67e1317efa2971`; adds gap-instruments registrations in `tools/known_answer.py`. Read and retained as a separate concern, not imported. |
| [Draft #342](https://github.com/JinnZ2/Simulators/pull/342) | Frozen head `341b60dd0640b7e57dc927a765dee627b1d00b34`; renames three shadowed known-answer helpers while keeping them. Not imported. |
| Ordering | #248/#249/#342 overlaps and corresponding fetched branches named by preflight. Any later submission after their integration must resync, reread and rerun; this task merges nothing. #260 overlaps only the unchanged canonical root, not this draft's written paths. |
| Scientific/semantic claims | Preserving both sides and running self-tests is not independent semantic resolution. External claims and physical measurements remain unverified here; the optical protocol remains written, not run. |
| CI | G2 not held: no reported run/check result. No assertion that CI is absent or green. |
| Independence | Same-session preservation self-review, L0; model family, memory and project features VOID. No independent REVIEW-2/AUDIT-2 claimed. |

## Evidence commands

```sh
gh api repos/JinnZ2/Simulators/branches/main
gh api repos/JinnZ2/Simulators/pulls/249
git fetch origin '+refs/heads/*:refs/remotes/origin/*' 'refs/pull/249/head:refs/remotes/origin/pr-249-head'
git merge-base aba60efa6931e9e4d44c759562e780ae2a97270c 0d5aa58a8423db254b3e6858d9e265d296d4cd55
git diff --binary dd8beb28b248277183611a4144f6a9ed1fcb5818 aba60efa6931e9e4d44c759562e780ae2a97270c
git diff --binary dd8beb28b248277183611a4144f6a9ed1fcb5818 0d5aa58a8423db254b3e6858d9e265d296d4cd55
git merge-tree --write-tree aba60efa6931e9e4d44c759562e780ae2a97270c 0d5aa58a8423db254b3e6858d9e265d296d4cd55
python3 conflict-review/simulators-pr-249-20261202/check_preservation.py
python3 tools/agent_preflight.py . --base main --id-regex 'SAL_\d+|OSC_\d+' --id-assign-regex '^\| (SAL_\d+|OSC_\d+) \|'
gh pr checks 353 --repo JinnZ2/Simulators
gh run list --repo JinnZ2/Simulators --branch manus/conflict/simulators-249-20261202
```

## Reasoning slots

**OBSERVED:** Frozen gh API and Git objects; one actual merge-tree conflict; 83 missing additions; exact hash and insertion-preservation assertions; targeted runs and both baseline/integrated case records. Main/original heads unchanged at resync; scoped default-main diff empty.

**DERIVED:** The original is not SUPERSEDED. Both calibration contributions can coexist without loss in this finite check set. Root catalogue semantics/permissions are not resolved by Git preservation, and a green local tool is not a CI or scientific verdict.

**PROPOSED:** Retain canonical main root, import original additions unchanged, retain both compatible calibration sets, keep all three root versions and original patch inspectable in this separate draft.

**OPEN:** Catalogue adoption, independent review, overlap ordering after future changes, unreported CI, historical external claims and optical lab measurement.

**FALSIFIER:** Any source/hash mismatch, missing archived side, changed existing pinned case, existing calibration output difference, new marker/compile error in scoped code, or moved source/main head without renewed analysis falsifies the applicable preservation/synchronization claim.

## Provenance and limits

Agent: Manus

Model: unknown

Session: https://manus.im/app/7CHpscabHrc1asY69WMNwg

Based-on: aba60efa6931e9e4d44c759562e780ae2a97270c

Scope: conflict-review/simulators-pr-249-20261202/, model-relay/, optical-switching-constraint-chain/, scope-audit-lab/, tools/known_answer.py, tests/test_known_answer_gate.py; read: supplied register then routine, root CLAUDE/AGENTS, contributing files and relevant scoped READMEs, tools README, EXIT_CONTRACT, AUDIT_CONTRACT, MODE_SEQUENCE, KNOWN_RED, original PR and both-side Git diffs.

Not-checked: whole-repository semantic audit, unrelated exhaustive suites, tree-wide census/retrievability, full CLAIM_TABLE falsifiers as stated, new external-source verification, physical experiments, independent review, CI success. Imported source statements are carried historical text. Git-level preservation is the measured result; scientific correctness is not claimed.

Relayed-from: exact original Git blobs from JinnZ2/Simulators #249 at 0d5aa58a8423db254b3e6858d9e265d296d4cd55; historical Claude/Kimi/GPT attribution is source-reported, not invented for this writer.
