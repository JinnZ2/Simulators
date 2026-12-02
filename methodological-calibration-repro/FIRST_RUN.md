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

2026-12-02 SIM-MG-003 (OBSERVED)
  First complete run: 579/604 PASS, 25 FAIL, 0 ERROR (SUBSTANTIVE 579/604).
  Two code fixes before that first complete run, both crashes or input-key slips found
    while writing, not fits to a failing assertion: discrete-update regime selection
    rewritten to use the regime active at time t; exchange signature read
    state_coefficients from the system instead of the exchange term (typo).
  All 25 FAILs are one assertion repeated per case: A07,
    channels.MG003-C01.evidence_classification, expected PROPOSED, emitted DERIVED.
    DERIVED: WO-G2 2.3 defines DERIVED as "result calculated from declared inputs and
    assumptions" and PROPOSED as "unexecuted design, candidate mechanism, fixture or
    analytical extension". C01 is computed from the declared fixture inputs, so this
    reproduction tags it DERIVED. The fixture truth stays PROPOSED in
    evidence_boundary; the computed channel is a different thing.
    Classified DISPUTED_DESIGN_POINT, not a defect on either side; owner or GPT to rule.
    Not changed in code.
  Every other MG-003 assertion passes on the first complete run, including all trajectory
    values (RK4 half-step vs closed form, tolerance 1e-6), equilibria, stability,
    candidate compatibility, intervention records and operation checks.
  Metamorphic MG003-META01..02 (REVERSE_SYSTEM_STORAGE_ORDER): PASS, transform_changed_input true.

2026-12-02 Isolation (OBSERVED)
  128/128 PASS once MG-003 existed (earlier 20/128 with the rest ERROR from the missing module).

2026-12-02 Empirical arms (OBSERVED)
  First complete run: 110/110 PASS against empirical/EXPECTED_RESULTS.json.
  Caveat (DERIVED): I wrote both those expectations and this code. The expectations were
    frozen in commit 1 before the code, but the same agent wrote both, so this is a
    consistency check, not an independent reproduction. Every input value remains a Kimi
    transcription not checked against the Foken 2008 or Wilson 2002 PDFs.
  EMP-MG001-E05 and EMP-MG002-E01 end BLOCKED as designed (SOURCE_ROWS_IMAGE_ONLY,
    SOURCE_DATA_NOT_ACQUIRED). EMP-MG001-E06 is NOT_EXECUTED in the manifest and not run.

2026-12-02 Guard test
  tests/test_no_fixture_literals.py: PASS (no fixture-id literals in mgrepro/*.py).
