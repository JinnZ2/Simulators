# WO-S3 raw logs (2026-12-03)

Written by Perplexity Computer, Model: Claude Opus 5.5 (self-report).

Each log starts with a header line: HEAD, shallow flag, Python version, then the command, then raw output, then "exit N".

Clones used
- shallow-base: git clone --depth 1 of claude/preexisting-test-breaks (#342, e5b4fca). 1 commit. Code before this change.
- shallow-fix: git clone --depth 1 of this branch. 1 commit.
- deepclone: the working clone. It is NOT a full clone: 1714 commits, 6 shallow boundaries, rule (d)'s archive commit f168f79 present. So rule (d) rows are verifiable there and only suite pins can be NOT_CHECKED.

Files
- shallow-base-default.log: the bug. 5 NOT_CHECKED, "VERDICT: PASS", exit 0.
- shallow-fix-default.log: same clone shape, after. PASS_WITH_UNCHECKED, exit 3.
- shallow-fix-suite-py312.log: --suite on a depth-1 clone. The suite pins are checked; 2 rule (d) rows stay NOT_CHECKED -> PASS_WITH_UNCHECKED, exit 3.
- deepclone-default-py314.log: no --suite -> 3 suite pins NOT_CHECKED -> PASS_WITH_UNCHECKED, exit 3.
- deepclone-suite-py312.log: PASS, exit 0.
- deepclone-suite-py314.log: FAIL, exit 1 (3 unpinned fitness-bin failures on 3.14, see #367; the same on e5b4fca, WO-S1 #371 logs).
- selftest-py312.log, selftest-py314.log: 38 checks, 0 failed (31 before).
- test_known_red_pins-py314.log (deepclone) and test_known_red_pins-shallow-py312.log: 3 tests OK.
- suite-py312.log, suite-py314.log: full suite, 206 tests; failure set identical to e5b4fca (3 on 3.12, 6 on 3.14), compared against #371's base-py312/base-py314 logs.
