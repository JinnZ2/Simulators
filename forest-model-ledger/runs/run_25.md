# run_25 -- residual_regression on run_11's trigger as re-run in run_15 (card CC_003)

```text
status     : COMPLETE -- answered with a gated tool; no new trigger fired. run_11 / run_15 keep their other owed rows
code       : runs/run_25.py
seed       : reading 0..2 (run_11's seeds, paired) ; effect 3..12 (paired, disjoint from the reading)
params     : the 60 single-parameter +-10% nudges of run_11 (its 4 structural / planted rows left out) ; DEFAULTS otherwise
results    : run_11's reading is BIOLOGY: on the 33 read inside noise, the effect on seeds 3-12 explains it at R2 0.927,
             the three-seed scatter adds 0.006 (p 0.124). On all 60: R2 0.995, dB 0.704 (p 0.002)
flags      : 3 (below)
provenance : DERIVED -- recomputed in this tree: python3 runs/run_25.py (793 simulations, about two minutes on 4 workers) ;
             pinned in samples/run_25.sample.txt (2026-12-16). run_11's reading recomputed on seeds 0-2: worst relative
             difference from samples/run_11.json 3.7e-13
feeds      : residual_regression ; CC_003_nudges_that_move_nothing ; ledger/NEEDS_TOOL.md (two rows cleared)
l0_closure : not re-read per nudge here (run_11 closed N and water on every single-parameter nudge)
```

## Fields, declared

```text
residual  read11   run_11's reading |diff_k*| / sd_k*, k* = the output with run_11's largest |diff| / sd
method    scatter  sd across seeds 0-2 of the per-seed paired difference of k*, / sd_k*
biology   effect   |mean paired difference of k*| over seeds 3-12 / sd_k*
```

## Reading

```text
fit           n   R2 method  R2 biology  R2 both  dM (p)          dB (p)          collinear  verdict
all           60  0.291      0.995       0.995    0.000 (0.116)   0.704 (0.002)   0.279      BIOLOGY
inside noise  33  0.002      0.927       0.932    0.006 (0.124)   0.931 (0.002)   0.001      BIOLOGY
```

The three paired seeds read each nudge's size correctly: what run_11 saw on seeds 0-2 is what the
nudge does on ten other seeds. The 33 were not mis-measured. They were read against run_11's band,
2 sd of the anchor's UNPAIRED seed spread, while the paired scatter of the same differences is 0.02
to 0.99 sd (median about 0.3). The band, not the draw, put them inside noise. run_15's
HIDDEN_IN_NOISE 18 is the same finding from the other side.

## Flags

```text
1  Two nudges read larger on seeds 0-2 than on seeds 3-12 by more than their scatter: p_ign x1.1
   (read 0.47, effect 0.01, scatter 0.99) and season x0.9 (0.32 / 0.15 / 0.56). Both are stochastic-channel
   terms where three seeds disagree with each other; the regression's BIOLOGY is the population verdict,
   not theirs.
2  "biology" here is the model's own response on other seeds, declared as such; it is not field data.
3  k* is chosen on run_11's reading, so read11 is the maximum of nine; effect is read on that same output,
   not maximised again. A per-output fit (60 x 9 rows) is not run: rows would not be independent.
```
