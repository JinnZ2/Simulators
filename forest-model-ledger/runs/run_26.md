# run_26 -- residual_regression on run_13 (card CC_005): the detector's misses read against the relay

```text
status     : COMPLETE -- answered with a gated tool; no new trigger fired. run_13 keeps its other owed rows
code       : runs/run_26.py
seed       : none (permutation seed 0, the tool's default)
params     : the five cases on each hand: ledger/toolkit/cases/attribution_cases.yaml (second hand, run_12) and
             attribution_cases_firsthand.yaml (first hand, run_13), read as committed, neither edited
results    : UNEXPLAINED. n 10, misses 3 (b second hand; a, b first hand). R2 hand 0.048, content 0.392, both 0.413;
             dM 0.022 (p 0.719), dB 0.366 (p 0.198)
flags      : 3 (below)
provenance : DERIVED -- recomputed in this tree: python3 runs/run_26.py ; pinned in samples/run_26.sample.txt (2026-12-16)
feeds      : residual_regression ; CC_005_open_slot_filled_first_hand ; ledger/NEEDS_TOOL.md (residual_regression / run_13 cleared)
l0_closure : not applicable -- no model run; the forest model is not touched
```

## Fields, declared

```text
residual  miss      1 when the record carries FILLS_OPEN_SLOT and the detector is silent, else 0
method    hand      0 second hand, 1 first hand: how the record was taken
biology   evidence  1 when evidence_for_it is stated ; n_alts = alternatives examined
          (case content in the tool's "biology" slot; the block name is the tool's)
```

## Flags

```text
1  UNEXPLAINED is the tool's linear limit, not an absence: the detector fires only when evidence is
   unstated AND no alternative is examined, and a miss needs the shape as well. A three-way AND is
   not linear in these columns (tool cannot_see: non-linear dependence on a field).
2  evidence and n_alts are the detector's own inputs and were themselves changed by the relay (run_13:
   7 fields across 4 of 5 records). Content and hand are not independent here (collinear R2 0.329,
   below the 0.95 line); the split is reported as the tool computes it.
3  n 10 with 3 misses: the permutation test has little to work with. Read as "the relay alone does
   not explain the misses at this n", nothing stronger.
```
