# WO-M4b: MG-001 empirical arm, results per fixture (2026-12-02)

CC0. Builder: Perplexity, operator the Perplexity app; model claude-opus-5-5
(self-report). Manus wrote WO-M4 and was out of credits.

The source for every value here is a Kimi transcription that has not been
checked against the PDFs. It is K1d_TABLES_Kimi-K3.txt at JinnZ2/JinnZ2 d406f88,
sha256 feb4ad9f...df1. Neither Perplexity nor Claude opened Foken 2008 or
Wilson 2002. A result below is about these transcribed numbers inside a declared
linear model. It is not a finding about the energy balance closure problem.

## Order and evidence

OBSERVED: The order was:
- Freeze commit 46db5e3: fixtures/mg001_empirical.json (sha256 b206185f...a098) and
  EXPECTED_RESULTS_MG001_EMPIRICAL.json (sha256 c124a595...280c), pushed before
  mg001.py had run on any of these inputs.
- Code commit 26b8d45: run_empirical.py and build_mg001_empirical.py. The builder
  reproduces both frozen files byte for byte. mg001.py, run_calibration.py and
  common/ were not changed, and no code change to the instrument was needed.
- Runs from a clean clone at 26b8d45:
  - emp_a: Python 3.12.15, VERDICT PASS, 16 cases, 404 checks, 0 failed.
  - emp_b: fresh git archive, Python 3.14.8, VERDICT PASS, 404 checks, 0 failed.
  - All 16 records are identical between the two runs after canonical JSON
    (cmp_emp_a_vs_b.json). Only duration, command path and interpreter differ.
- The first run of the frozen expectations also passed. No expectation was
  amended.

OBSERVED: Not blind. The expectations were written by an agent that had read
mg001.py. One E03 expectation was corrected before the freeze, still before any
run: it changed from "independence unresolved" to "one shared lineage", because
both class rows come through one table and one transcription.

## MG001-E01: Foken 2008 Table 2 (8 cases)

There is one case per point-valued row. LITFASS-2003 ("20-30") is not
represented: it is a range, and no nominal value was chosen for it.

The model is residual = E + S + T, in % of available energy:
- E: aggregate measurement error.
- S: storage.
- T: advection or landscape-scale transport.

The balance is 100 minus (100 - R) minus 0. The interval comes from
printed-integer quantization only (half a unit).

OBSERVED, all 8 cases:
- C01 residual:
  - FIFE-89: 10
  - Muencheberg: 14
  - LINEX-96/2: 20
  - KUREX-88: 23
  - LINEX-97/1: 32
  - TARTEX-90: 33
  - KUREX-91: 33
  - LITFASS-98: 37
- C02: interval R +/- 1/2. Systematic coverage is not complete.
- C03 VOID: data coverage within each campaign is not in the transcription.
  This is not a negative closure finding.
- C04: K-E, K-S and K-T are all COMPATIBLE. None is unique.
- C05: rank 1, nullity 2, NON_IDENTIFIABLE.
- C06: NOT_DISCRIMINATED.
- C08: OPEN_ENDED, unresolved term U, unique physical attribution not established.
- C09: three proposed direct observations (E, S, T) and a boundary audit, all
  NOT_EXECUTED.

DERIVED: The residual is preserved and unattributed. Table 2 alone gives no
per-campaign error bound, so the measurement-error branch is not excluded in E01.
"Cannot carry it alone" is tested in E02, not here.

## MG001-E02: Wilson 2002 aggregate (2 cases)

The model is residual = E + X:
- E: random error in available energy.
- X: the unattributed remainder.

Threshold and value are kept apart:
- Foken Table 1 component error: 5-20 %.
- Wilson's required random error: threshold > 20 %, with no value.
- MM slope pairs (assumed error % to slope, dimensionless): 10 to 0.78,
  20 to 0.82, 40 to 0.99, 50 to 1.17.

The two cases:
- ols-baseline: R = (1 - 0.79) x 100 = 21. E upper bound = (0.82 - 0.79) x 100 = 3.
  This mixes the OLS and MM estimators.
- mm-baseline: R = (1 - 0.78) x 100 = 22. E upper bound = (0.82 - 0.78) x 100 = 4.
  This uses one estimator.

The mapping assumption is that the shortfall equals (1 - slope) x 100, with the
intercept ignored.

OBSERVED, both cases:
- C04: W-E (error alone) is INCOMPATIBLE_WITH_DECLARED_MODEL, with reason
  PARAMETER_OUTSIDE_DOMAIN on model.parameter_domains.E. W-EMAX-X and W-X are
  COMPATIBLE.
- C05: rank 1, nullity 1, NON_IDENTIFIABLE.
- C06: NOT_DISCRIMINATED.
- C08: OPEN_ENDED.
- C09: the proposed observation would split X. Branch values are W-EMAX-X 18 and
  W-X 21 or 22. NOT_EXECUTED.

DERIVED: With random error at Table 1's upper end (20 %), the error branch
carries at most 3-4 of the 21-22 points. At least 18 points stay unattributed.
The error branch cannot carry the residual alone.

OBSERVED (exploratory control, after the frozen run, not frozen;
control_E_bound_sweep.json): only the E bound was varied.
- ols-baseline: W-E is excluded at bounds 3, 4 and 20, and COMPATIBLE at 21 and 22.
- mm-baseline: W-E is excluded up to 21, and COMPATIBLE at 22.

So the exclusion still holds if Table 1's 20 % is read directly as a bound in
percentage points of available energy. The margin is then 1-2 points, and it
rests on the slope-to-residual mapping.

## MG001-E03: Foken 2008 Table 3 footprint contrast (6 cases)

There is one case for every class-2 x class-1 station pair:
- Class 2 (residual): FR2 11, GE1 23, FR1 29.
- Class 1 (residual): BE1 7, GE2 8.

The model is:
- class-2 residual = R0 + F + D
- class-1 residual = R0

where F is the footprint increment and D is any other station difference
(species, instruments, climate). Equating R0 across stations is a declared
assumption.

OBSERVED, all 6 cases:
- C01 = the class-2 residual.
- C04: P-NOCHANGE is INCOMPATIBLE (OUTSIDE_INCLUSIVE_OBSERVATION_INTERVAL on
  OBS-CLASS1). P-FOOTPRINT and P-SITE are NOT_DISCRIMINATED.
- C05: rank 2, nullity 1, NON_IDENTIFIABLE.
- C06: two pairs are distinguished (each against P-NOCHANGE).
  P-FOOTPRINT vs P-SITE is unresolved.
- C07: the candidate set went from 3 before to 2 after (P-FOOTPRINT, P-SITE).
  There are 2 recorded observations but 1 lineage: the shared table and
  transcription, so 0 independent origins were added.
- C08: OPEN_ENDED.
- C09: the proposed footprint-stratified observation at one station gives these
  F branch values (P-FOOTPRINT / P-SITE), with sensitivity adequate in every case.
  NOT_EXECUTED.
  - FR2-vs-BE1: 4 / 0
  - FR2-vs-GE2: 3 / 0
  - GE1-vs-BE1: 16 / 0
  - GE1-vs-GE2: 15 / 0
  - FR1-vs-BE1: 22 / 0
  - FR1-vs-GE2: 21 / 0

DERIVED: Footprint class changes the residual, in the sense that the no-change
branch is excluded in every pair. The contrast does not separate footprint from
other station differences. C09 names the observation that would.

Limits:
- There are five stations.
- Foken presents the comparison "for orientation".
- Residuals within class 2 spread 11-29 points, which is wider than the FR2 gap
  of 3-4 points.
- The encoding would also exclude "no change" for any two stations with different
  residuals.

## Not established

- That Kimi's transcription matches Foken 2008 or Wilson 2002.
- Any per-site Wilson row: these are image-only and VOID in the transcription.
  The Wilson r2 upper bound is also VOID.
- Blind review, and independent reproduction by a model known to differ from the
  builder's.
- MG-002 (citation chain) and MG-003 (Wilson u* and day/night as natural
  perturbations). These are not in this work order's commits. The Wilson rows are
  stored as source rows only.

## Files

- emp_a.tar.gz, emp_b.tar.gz: full run output, as deterministic tar (mtime 0, sorted).
- emp_*_EXECUTION_RECORD.json: copies of each run's summary.
- cmp_emp_a_vs_b.json: comparison of the 16 records.
- control_E_bound_sweep.json: the exploratory control. It is not frozen.
- SHA256SUMS

The console output of emp_a and emp_b was not saved to a file. The verdict and
counts above come from each run's EXECUTION_RECORD.json.
