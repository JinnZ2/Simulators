# run_24 -- parameter_recovery on run_11's trigger as re-run in run_15 (card CC_003): the twelve parameters run_17 left out

```text
status     : COMPLETE -- answered with a gated tool; no new trigger fired (flag 3 read, not opened as a trigger). run_15 keeps its other owed rows
code       : runs/run_24.py
seed       : observation 100..104 ; section 2 also 105..109 ; fit 0..4 at every grid value
params     : run_17.GRID and run_17.outputs_at imported, unedited ; one parameter at a time at x0.6 .. x1.4 of DEFAULTS ; kG, Wh, KG, aT, b, Kf, W_dry, kill_T, season, et, drain, drought_sd
results    : 9 RECOVERED, 3 PARTIAL (kill_T, season, drought_sd), 0 NOT_IDENTIFIABLE, 0 BIASED ;
             on a second observation set kill_T and season read RECOVERED, drought_sd and p_ign stay PARTIAL
flags      : 4 (below)
provenance : DERIVED -- recomputed in this tree: python3 runs/run_24.py ; pinned in samples/run_24.sample.txt (2026-12-16)
feeds      : parameter_recovery ; CC_003_nudges_that_move_nothing ; ledger/NEEDS_TOOL.md (parameter_recovery / run_15 cleared)
l0_closure : not re-read here
```

## Reading (with run_17's six, all 18 parameters of run_15's 33 are now profiled)

```text
param       recovery (obs 100-104)  plausible        run_15 x1.1 / x0.9
kG          RECOVERED               x0.8 .. x1.0     HIDDEN / HIDDEN
Wh          RECOVERED               x1.0             HIDDEN / HIDDEN
KG          RECOVERED               x1.0 .. x1.2     ABSORBED / HIDDEN
aT          RECOVERED               x0.8 .. x1.2     ABSORBED / ABSORBED
b           RECOVERED               x1.0             HIDDEN / HIDDEN
Kf          RECOVERED               x1.0             HIDDEN / HIDDEN
W_dry       RECOVERED               x1.0             HIDDEN / (x0.9 moved in run_11)
kill_T      PARTIAL                 x1.0 .. x1.4     HIDDEN / ABSORBED
season      PARTIAL                 x1.0 .. x1.4     ABSORBED / SEED_SPECIFIC
et          RECOVERED               x1.0             HIDDEN / HIDDEN
drain       RECOVERED               x1.0             HIDDEN / HIDDEN
drought_sd  PARTIAL                 x1.0 .. x1.4     SEED_SPECIFIC / UNRESOLVED
```

## Section 2: the x1.2 shape on a second observation set

```text
param       obs 100-104                 obs 105-109
p_ign       PARTIAL, hat x1.2           PARTIAL, hat x1.2, plausible x0.8 .. x1.4
kill_T      PARTIAL, hat x1.2           RECOVERED, hat x1.0
season      PARTIAL, hat x1.2           RECOVERED, hat x1.0
drought_sd  PARTIAL, hat x1.2           PARTIAL, hat x1.2, plausible x0.8 .. x1.4
```

## Flags

```text
1  run_17's ordering ("HIDDEN -> RECOVERED, ABSORBED -> not identifiable") does not hold on the wider
   set. aT is ABSORBED on both nudges and RECOVERED here (x0.8 .. x1.2); KG ABSORBED at x1.1 is
   RECOVERED. aG (run_17) is the only NOT_IDENTIFIABLE among 18. ABSORBED (below 0.5 sd material at
   +-10%) and identifiable at +-20..40% are different questions; run_15's class does not predict this verdict.
2  Every HIDDEN_IN_NOISE pair is RECOVERED: the moves run_11 could not see are large enough at x0.6 /
   x1.4 for five observation seeds to place the parameter.
3  Four parameters read theta_hat x1.2, bounded below only, on observation seeds 100-104: p_ign
   (run_17), kill_T, season, drought_sd. All act through stochastic channels (fire events or the
   precipitation draw). On seeds 105-109 kill_T and season read RECOVERED: their PARTIAL is the
   observation draw. p_ign and drought_sd stay PARTIAL with a wider plausible set: the nine outputs
   bound them from below only. The verdict on these two terms depends on the observation set.
   Read as a curiosity here; whether it is a trigger is not decided by this run.
4  One parameter at a time; joint identifiability is not read.
```
