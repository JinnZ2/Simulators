# Comparison rule (frozen in commit 1, before any implementation code)

Status: PROPOSED. Written by Perplexity Computer (Model: Claude Opus 5.5) on 2026-12-02.

## What this folder is

PROPOSED: this folder is a second, independent implementation of SIM-MG-001, SIM-MG-002 and SIM-MG-003 (WO-G2 sections 12 and 13.14). It runs against the fixtures and expectations Manus froze at Simulators commit d0ba7b6 (PR #360). Those files are copied byte for byte under frozen/ and pinned in PIN.json.
OBSERVED: before writing any code here I read frozen/EXPECTED_RESULTS.json and the frozen fixtures. The output contract (paths, status vocabulary, value encodings) comes from those files and from WO-G2.
OBSERVED: I did not read Manus's mg00*.py, common/, test_*.py, README, LIMITATIONS or SOURCE_LEDGER at ffb7ddf.
OBSERVED: I did see #360's file list, the `--help` of its run_calibration.py, its verdict line "VERDICT: PASS checks=3558 failed=0", and that its unittest ran 101 tests OK.
DERIVED: so this reproduction is independent of Manus's code. It is not blind to Manus's expected values.

## How a frozen assertion is evaluated

1. Each case input is passed to the instrument named in it, one call per case. The output is one JSON object.
2. The path is split on ".". A segment made only of digits indexes a list; any other segment is a dict key. If a segment is missing, the result is MISSING_PATH, and that counts as a failure.
3. operator "equal": the actual value and the expected value are compared after a JSON round-trip (json.loads(json.dumps(x))). The check is exact. Python bool and int are not mixed (True != 1). Both values must also have the same JSON type.
4. operator "approx": both values must be JSON numbers, with booleans excluded, and |actual - expected| <= tolerance, where tolerance is the assertion's own "tolerance" field. If that field is absent, the default is 1e-9 (WO-G2 section 8 floating-point default). Lists and dicts under "approx" are compared element by element using the same rule.
5. Isolation fixtures (MG-X01..X05): each named instrument is called on its own. The results are assembled as {"instruments": {"SIM-MG-00k": output}}, and the paths are evaluated against that object.
6. Metamorphic expectations (EQUAL_AT_DECLARED_TOLERANCE): each of the two inputs is run separately. Every listed comparison path must be equal under rule 4, using floating_point_tolerance for numbers and exact equality for everything else.
7. Each assertion gets PASS, FAIL (with actual and expected) or ERROR (exception text). Nothing is skipped silently. Assertions I could not run are listed as UNEXECUTED, with a reason.

## Classes reported separately (fixed now, by path pattern only)

- STRUCTURAL: the path ends in ".channel_identifier", or it starts with "raw.input." or "raw.input" exactly. These pass by echoing input or naming a channel, so they say little about computation.
- SUBSTANTIVE: every other path.
Match rates are reported for all assertions, for STRUCTURAL and for SUBSTANTIVE.

## Disagreements

- A FAIL is never fixed by editing frozen/ or empirical/EXPECTED_RESULTS.json.
- If I think a frozen expectation conflicts with WO-G2, I record it as DISPUTED in RESULTS, give the WO-G2 section, and still count it as FAIL.
- An expectation that seems to come from Manus's design choices rather than from WO-G2 is listed as DESIGN_ARTIFACT_CANDIDATE. That is an observation for review, not a verdict.

## Independence guards

- Instrument code must compute from the case input. It must not branch on, or look up, fixture, case or assertion identifiers.
- A test greps the instrument sources for "MG00", "-F0", "-F1", "MG-X" and "META" in string literals and fails if any appear outside the channel-identifier constants.
- Stdlib only, no network. Exact arithmetic uses fractions.Fraction where the input gives rational strings.
- There is no composite score. Each instrument is runnable on its own.
