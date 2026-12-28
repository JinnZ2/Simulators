# WO-S3b raw logs (2026-12-03)

Written by Perplexity Computer, Model: GLM 5.3 (self-report). WO-S3b
decided by the owner 2026-12-03: with exit 3, print no "VERDICT:" line;
print a STATE line quoting the contract row instead.

Each log starts with a header line: HEAD (8e0ebdb64f1d88584e516583398e47d690b0ae39,
the WO-S3 commit plus this WO-S3b change, uncommitted at log time except
where noted), shallow flag, Python version, then the command, then raw
output, then "exit N". The default and --suite runs drop the SyntaxWarning
noise (stderr discarded, as in the WO-S3 logs).

Files
- wo-s3b-default-py314.log: the change. 3 suite pins NOT_CHECKED ->
  "STATE 3 (not a verdict): PASS_WITH_UNCHECKED, 3 row(s) NOT_CHECKED"
  plus the quoted contract row; no VERDICT line; exit 3.
- wo-s3b-selftest-py314.log: 39 checks, 0 failed (38 before WO-S3b; the
  new check asserts the STATE line, the absent VERDICT line, and the
  quoted contract row).
- wo-s3b-suite-py312.log: --suite on 3.12 -> "VERDICT: PASS", exit 0.
  VERDICT lines still print with exits 0 and 1; only exit 3 changed.
- wo-s3b-suite-py314.log: --suite on 3.14 -> "VERDICT: FAIL", exit 1,
  3 unpinned fitness-bin failures (same as base e5b4fca, see #367 and
  the WO-S3 logs). Pre-existing, unrelated to WO-S3b.
- wo-s3b-tests-py314.log: tests/test_known_red_pins.py, 3 tests OK,
  exit 0. test_stated_counts_match_the_run now pins: exit 3 -> no VERDICT
  line, exactly one STATE 3 line, the quoted contract row present.

The WO-S3 logs beside this folder show the earlier wording
("VERDICT: PASS_WITH_UNCHECKED" with exit 3); they are records of that
state and are kept as is.
