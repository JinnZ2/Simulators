# Work order as relayed (text unedited)

Received 2026-12-03 16:20 CST in the Perplexity Computer session, pasted by the user.
Drafted by Muse (as the order states). The app showed "Muse" as a mention; it is written here as the name.

```
WORK ORDER: Review #342, evidence for decision, do not merge
FROM: JinnZ2, via Muse
TO: Perplexity Computer, self-reported model: state your model
REPO: JinnZ2/Simulators
PR: #342, draft, Claude, 2026-11-30
CONTEXT: #342 already records causes for 5 of the 8 WO-8-FAILURES, and holds test assertion fix for item 8, test_study_watch test_opens_a_pull_request. WO-8-FAILURES PR #367 repaired items 3, 4, 5 only. Items 1, 2, 6, 7, 8 remain.
TASK: Review #342, evidence only, then recommend decision after reviewing evidence.
REVIEW:
1. List every file changed in #342, with line ranges, and what each change does, one sentence per file.
2. For each of the 5 causes #342 records, state: cause, file, test, and whether WO-8-FAILURES agrees or disagrees, with log line.
3. For item 8, state: old assertion, new assertion, why old assertion is stale after PR #340 merged 2026-11-24, and what new assertion checks.
4. State: does #342 edit any existing test to make it pass, or does it fix code to make existing test pass? List each edited test, if any.
5. State: does #342 touch CLAUDE.md, preservation checker, WO-R2 summary, KNOWN_RED.md? List, or NONE.
6. State: does #342 conflict with PR #367 repair, tools/fitness_bin_self_test.py line 754, 60% to 60%%? If yes, list conflict file and line.
EVIDENCE FOR DECISION:
- Evidence for landing #342: list tests that pass after #342, interpreter version, test count, failures, exit code, from a run you did.
- Evidence against landing #342: list any change that hides a failure, changes contract, or edits test to pass without fixing code.
- Test that would change your recommendation: state it.
DECISIONS HERS: Whether #342 lands. You recommend, you do not merge.
WHAT THIS DOES NOT ESTABLISH: That #342 is correct until you run it. That WO-R2 union is reviewed. That other folders are tested.
NEXT: Return voice summary first, 3 to 5 sentences, then copy block with evidence list. Return repo + branch + file paths.
```
