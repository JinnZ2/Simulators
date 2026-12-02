FIRST_RUN log — first execution of each instrument against the frozen contract

Purpose: record each instrument's result on its first complete run, before any change made
after seeing failures. Later fixes, if any, are listed beneath as dated notes; this record
is not rewritten.

Agent: Perplexity Computer. Model: Claude Opus 5.5. Interpreter: CPython 3.14.8.

2026-12-02 SIM-MG-001 (OBSERVED)
  First complete run: 134/134 PASS, 0 FAIL, 0 ERROR (SUBSTANTIVE 134/134).
  No code change between first run and commit.

2026-12-02 SIM-MG-002 (OBSERVED)
  First complete run: 2819/2820 PASS, 1 FAIL, 0 ERROR
  (SUBSTANTIVE 1954/1955, STRUCTURAL 865/865).
  The FAIL: MG002-F01-P4-A072, path channels.MG002-C03.measured_value (equal).
    Expected by_category in alphabetical category order
    (pressure, supply, thermal, vibration). This reproduction emits the declared
    category_taxonomy order (pressure, thermal, vibration, supply). Same contents and
    units for every category; only list order differs.
    DERIVED: WO-G2 section 4 does not specify an order for magnitudes by category.
    Classified DESIGN_ARTIFACT_CANDIDATE (ordering convention not in the spec).
    Not changed in code: matching it would be fitting to the expectation, not to WO-G2.
  Runner change made BEFORE this first MG-002 run (not after a failure): the metamorphic
    transforms CHANGE_MEDIUM and RENAME_OBSERVERS were written for keys "medium" and
    "observer", which the MG-002 inputs do not use ("transmission_medium",
    "observer_or_process"). As first written they would have been no-ops and passed
    vacuously. They now act on the fixture keys, and every metamorphic record carries
    transform_changed_input.
  Metamorphic first run: MG002-META01..03 PASS with transform_changed_input = true.
  OBSERVED: MG001-META02 (REVERSE_OBSERVATIONS) has transform_changed_input = false —
    its input holds one observation, so reversal cannot change it. The PASS is vacuous.
    Classified DESIGN_ARTIFACT_CANDIDATE against the frozen fixture.
