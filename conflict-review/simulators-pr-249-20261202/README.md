# IMPLEMENT — conflict review of Simulators #249

Status: CLAIMED DRAFT; not a merge authorization or semantic resolution.

| source | frozen SHA | URL |
|---|---|---|
| original PR #249 head | `0d5aa58a8423db254b3e6858d9e265d296d4cd55` | https://github.com/JinnZ2/Simulators/pull/249 |
| current default main | `aba60efa6931e9e4d44c759562e780ae2a97270c` | https://github.com/JinnZ2/Simulators/commit/aba60efa6931e9e4d44c759562e780ae2a97270c |
| merge base | `dd8beb28b248277183611a4144f6a9ed1fcb5818` | https://github.com/JinnZ2/Simulators/commit/dd8beb28b248277183611a4144f6a9ed1fcb5818 |

`git merge-tree --write-tree <main> <original-head>` exited 1 and identified exactly one content conflict, `CLAUDE.md`. Both other modified canonical paths auto-merged. All 83 original additions are absent on main; the original intended change is not fully carried.

## Preservation plan

Keep canonical `CLAUDE.md` exactly as main. Preserve exact merge-base, main, and original-head versions of all three modified canonical paths under `snapshots/`, with Git blob and SHA-256 hashes. Preserve original catalogue additions separately; adopting them into agent rules is OPEN. Integrate the original's 83 new files byte-for-byte, including all delivered and pinned artifacts. Integrate the two compatible calibration-file changes only after preservation checks. No original branch modification, no deletion, no license change, no merge.

SAL-WO5 decision D2 in the original PR body remains carried: keep the lab separate; no adapter is built by this work. Original citation claims remain carried historical source statements, not reverified external findings.

## Reasoning

OBSERVED: gh PR/API reads and fetched Git objects; frozen merge-tree conflict and path-blob comparison above.

DERIVED: #249 is not SUPERSEDED because its 83 additions are absent; Git-level preservation does not establish scientific correctness.

PROPOSED: new draft from frozen main, both sides preserved, compatible non-rule additions integrated.

OPEN: catalogue adoption into canonical CLAUDE.md; independent review of preserved contributions; targeted checks and preflight pending.

FALSIFIER: a missing or altered source artifact, an unarchived side, a changed pinned/verbatim existing record, or an unexplained calibration difference invalidates the preservation claim.

## Provenance

Agent: Manus

Model: unknown

Session: https://manus.im/app/7CHpscabHrc1asY69WMNwg

Based-on: aba60efa6931e9e4d44c759562e780ae2a97270c

Scope: conflict-review/simulators-pr-249-20261202; planned model-relay/, optical-switching-constraint-chain/, scope-audit-lab/, tools/known_answer.py, tests/test_known_answer_gate.py.

Not-checked: external sources, physical barrier measurements, whole-repository audit, independent review; local checks and CI pending.

## Final review

Status: RESOLUTION_DRAFT_WITH_OPEN_CHOICES; HOLD for catalogue adoption and review.

See [FINAL_REVIEW.md](FINAL_REVIEW.md) for both-side changes, exact provenance, checks, failed attempts and limitations. The original claim above is preserved as the first-commit record; pending items are updated by the final review rather than silently overwritten.
