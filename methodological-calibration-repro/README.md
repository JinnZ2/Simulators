# methodological-calibration-repro

Status: PROPOSED. This folder is an independent reproduction of SIM-MG-001..003 (WO-G2) and runs against Manus's frozen fixtures from Simulators PR #360 (commit d0ba7b6).

Commit 1 contains only frozen material:
- frozen/: byte-identical copies of Manus's seven frozen files. Their hashes are in PIN.json.
- empirical/fixtures.json and empirical/EXPECTED_RESULTS.json: the Foken 2008 / Wilson 2002 empirical arms from K1d. They are Kimi transcriptions, not checked against the PDFs. Thresholds and values are kept in separate fields, each with units.
- FIXTURE_MANIFEST.json: every frozen fixture row, plus the empirical rows, including the ones expected to end BLOCKED or NOT_EXECUTED.
- COMPARISON_RULE.md: how the assertions are evaluated, fixed before any code.
- SOURCE_LEDGER.md: Kimi's read statuses.

The instruments and runner come in later commits. There is no composite score.
