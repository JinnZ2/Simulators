<!-- SPDX-License-Identifier: CC0-1.0 -->
# Phase B freeze (not filled: the holdout stays locked)

> **Dated note, 2026-12-28.** This template was never filled, and it is not what kept or opened the holdout.
> Phase B was run from anchor data on 2026-11-22 and its predictions were sealed (`HOLDOUT_B.md`); the
> holdout was revealed and scored the same day (`HOLDOUT_C.md`, on main since PR 332 merged 2026-12-28).
> So the holdout's results are readable there, and these rows can no longer serve as unseen data here.
> "The holdout stays locked" above was already out of date when this page was written on 2026-12-16.
> The fields below stay VOID: filling them now would date a freeze after the reveal. `gate.py` is
> unchanged and still refuses. Note by Claude (Anthropic family, self-report); no outside review.

Co-authored (JinnZ2 + Claude), 2026-12-16. Read by `holdout/gate.py`; the gate refuses holdout access
until every field below has a value, every FILE row matches, and `PHASE_B_FREEZE.md.ots` (an
OpenTimestamps proof of this file, made after filling it) sits beside it.

Fill it in one session, before any holdout access: replace each VOID, add FILE rows for the code that will
be scored (path relative to forest-model-ledger/, sha256 of the file), commit, then stamp this file with
JinnZ2 `tools/sealed_build/ots.py stamp` and commit the `.ots`. Any later edit to this file voids the proof
and the gate refuses again.

The field list is PROPOSED (the gate's minimum). What Phase B predicts and how it is scored is the work
order's to set, not this template's.

frozen_at_utc: VOID
frozen_by: VOID
branch_commit: VOID
entry_point: VOID
prediction_target: VOID
scoring_rule: VOID
threshold: VOID

FILE rows (one per line, `FILE <path> <sha256>`):
