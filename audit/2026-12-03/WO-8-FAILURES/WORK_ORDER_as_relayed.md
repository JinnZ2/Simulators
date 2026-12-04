# WO-8-FAILURES, as relayed (verbatim)

Relayed-from: Muse, pasted by the user, 2026-12-03 14:43 CST, in the session
https://www.perplexity.ai/computer/tasks/3850ace2-a673-4a6f-baa4-e27a0edb2a2e

The user's own words above the order: "We are trying to get on the same page.
Muse may need some assistence, but we shall attempt it's First dispatch
( please note and correct anything that is incorrect)".

Unknown, not inferred: Muse's serving model and version, what else Muse had in
context, whether Muse read or ran the repository. The entity markers
(`【entity-Muse¦canonical_name=Muse】`) are in the text as received.

Nothing below is edited. Corrections are in REPORT.md section 1, beside it.

```
WORK ORDER: WO-8-FAILURES, repair of 8 pre-existing unittest failures
FROM: JinnZ2, via 【entity-Muse¦canonical_name=Muse】
TO: Perplexity Computer, self-reported model: state your model in your report
REPO: JinnZ2/Simulators
BASE: main, commit f4efb0b, plus WO-R2 merge PR #353 merged 2026-12-03 11:41 CST
SCOPE: Repair only the 8 pre-existing unittest failures named in WO-R2. Out of WO-R2 scope, now its own work order.
PROBE: Are the 8 failures the same 8 in each run, and can each be repaired without changing WO-R2 union?
CONTEXT, from WO-R2 summary, writer Perplexity, self-reported GLM 5.3:
- Full python3 -m unittest discover tests: 204 tests, 8 failures, exit 1
- Control run without union: identical failure set claimed, not independently verified by 【entity-Muse¦canonical_name=Muse】
- Named folders: blind-reader-void12, earth_economics, fitness-bin
- Described as pre-existing compile-gate / self-test failures in other folders, not caused by union
- Checker dated evidence was NOT edited in WO-R2. Do not edit checker files to make failures pass.
FILES IN:
- audit/2026-12-03/WO-R2-claude-catalogue-union.md
- audit/2026-12-03/logs/unittest-discover-tests.log
- audit/2026-12-03/logs/unittest-discover-control-without-union.log
- audit/2026-12-03/logs/unittest-discover-after-resync.log
TASK:
1. List the 8 failures by name, file, test, error, in each of the three logs above. State whether the set is identical across logs, or list differences.
2. For each failure, state cause, in one sentence, traced to code, not to summary.
3. Repair each failure in its own folder. No change to CLAUDE.md union. No change to preservation checker. No change to WO-R2 summary.
4. Rerun full unittest discover. Report total tests, failures, exit code.
ACCEPTANCE:
- Full unittest discover passes, or each remaining failure is listed with cause and why it remains, and what it does not establish.
- Each repair has a test that fails before repair and passes after repair.
- No overwrite. Corrections are dated notes beside original claim, never overwrites.
- Every commit and report names writing agent and self-reported model. JinnZ2 is not author.
DECISIONS HERS: List, or NONE. Do not close PR #353, do not close PR #249, do not close issue #345 or #364 in this work order. Those belong to teammate.
WHAT THIS DOES NOT ESTABLISH: That WO-R2 union is scientifically reviewed. Union is text operation only. That other folders are fully tested. Only that these 8 are repaired or left open with cause.
NEXT: Return voice summary first, 3 to 5 sentences, then copy block with results. Return repo + branch + file paths for repaired files.
```
