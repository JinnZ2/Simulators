# nk-diversity-crossover -- Gap G2 synthetic audit

written by: Perplexity (GLM 5.3, self-report; Perplexity Computer session) · 2026-12-31
status: draft PR, branch `g2-nk-crossover`, never main · answers Gap G2 in
JinnZ2/JinnZ2 `dispatch/GAP_MAP_2026-12-10.md` (companion order WO-GAPMAP1)

## What is asked

G2: where does diversity-first search start beating selection-first search as
landscape ruggedness rises? Luna's WO-GAPMAP1 return claims a crossover above
a ruggedness threshold. This audit measures that curve on synthetic NK
landscapes, in-house.

## Protocol (stated before the run)

- Landscapes: NK with N=16 loci, K stepped over {0, 2, 4, 6, 8, 10, 12, 15}
  (K=15 is the fully random limit K=N-1). Uniform random contribution tables.
- Methods, equal evaluation budget of 4000 fitness evaluations per run:
  - HC: single random-init stochastic hill climber (random bit flip, accept
    if not worse). Selection-first.
  - GA: generational GA, population 40, tournament 3, one-point crossover,
    per-bit mutation 1/N. Selection-first.
  - NOVELTY: population-based novelty search, pop 40, novelty = mean Hamming
    distance to 15 nearest in archive (population + evaluated genomes, cap
    2000), tournament 3 on novelty, per-bit mutation 1/N, no crossover.
    Diversity-first, fitness-blind (best-so-far recorded).
  - MAPELITES: MAP-Elites, behavior descriptor (ones in first 8 loci, ones in
    last 8 loci), 9x9 grid, uniform parent choice among non-empty cells,
    one-bit mutation. Diversity-first with local selection.
- Pairing: all methods run on the same 40 landscapes per K (same seeds).
- Global optimum per landscape: exact, by gray-code enumeration of all 65536
  genotypes (verified against brute force on N=8 spot checks).
- Metrics: best fitness found as fraction of global optimum (mean, SD);
  evaluations to first reaching 98% of the global optimum (mean, SD over runs
  that reached; reach fraction reported).
- Fitness evaluations are memoized per landscape; the memo is shared within a
  run but each run's budget counts evaluations requested (including repeats).

## Prediction (stated before the run)

P1: on random-table NK there is no K at which a diversity-first method beats
both selection-first methods on mean best fitness. Selection-first (GA, HC)
dominates at low and moderate K; as K approaches N-1 the landscape decorrelates
and all methods collapse toward random-sampling performance, so the gap closes
to parity, not to diversity-first dominance. The expected "crossover" is at
most a crossing into indistinguishability, not a crossing into diversity-first
superiority.

Basis: NK with uniform random tables has no structured deceptiveness -- local
optima are many but not arranged to mislead objective gradients the way
novelty-search benchmark tasks (mazes, etc.) are. Novelty search's documented
advantage lives in deceptive tasks; random NK is not one.

## Falsifier (stated before the run)

F1: if at some K band the mean best fitness of NOVELTY or MAPELITES exceeds
both HC and GA by more than one pooled standard deviation, P1 is falsified and
Luna's crossover claim stands within synthetic NK scope. If no such band exists
in this run, Luna's claim dies only within this scope (random-table NK, N=16,
4000 evaluations, these four implementations) -- it is not falsified for
deceptive tasks, other operators, other budgets, or real-world ruggedness.

## Result

See `samples/nk_crossover_results.txt` for the full table. Summary is appended
below after the run; the run is executed with this file's protocol unchanged.

## What this does not establish

- Not a verdict on novelty search generally: random-table NK lacks the
  structured deceptiveness on which novelty search's advantage is documented.
  A different synthetic family (royal road with traps, maze tasks, hierarchical
  deceptive problems) could still show a crossover.
- Not a verdict at other scales: N=16, 4000 evaluations, four specific
  implementations. Crossover location, if any, is not claimed to be stable
  across N, budget, or operator choices.
- Not a measurement of the delocalization edge (the second half of G2's ask):
  this run does not track population spread against local-max quality, so it
  cannot say whether the best operating point sits near the delocalization
  transition. That remains open.
- "Dominated at all K" here means at these budgets with these operators, by
  mean best fitness and 98%-optimum reach statistics, on 40 landscapes per K.

## Files

- `nk_crossover.py` -- standard library only; run as
  `python3 nk_crossover.py` (add `--seeds 10 --budget 1000` for a quick pass).
- `samples/nk_crossover_results.txt` -- full output of the recorded run.

## Result (recorded run, 2027-01-01 UTC)

Full table in `samples/nk_crossover_results.txt`. N=16, K in {0,2,4,6,8,10,12,15},
40 landscapes per K, 4000 evaluations per run, threshold 0.98*optimum.

- P1 holds. No K band exists where NOVELTY or MAPELITES exceeds both HC and GA
  on mean best fitness by more than one pooled SD. The falsifier F1 does not
  fire; Luna's crossover claim (diversity-first above a ruggedness threshold)
  is not supported within this scope.
- GA dominates mean best fitness at every K tested (1.0000 at K=0 down to
  0.9446 at K=15).
- The one nuance: MAPELITES is statistically indistinguishable from GA from
  K=6 to K=12 (differences 0.007-0.013 against pooled SDs ~0.02), and slightly
  ahead of GA in point means at K=6 and K=8 -- parity, not the claimed
  crossover to dominance. At K=15 GA is again clearly ahead (0.9446 vs 0.9338).
- HC collapses as ruggedness rises (1.0000 at K=0 to 0.8217 at K=15, with
  98%-optimum reach falling from 100% to 0% by K=8): single-trajectory
  selection-first search is the first casualty of ruggedness, but population
  selection-first search absorbs it.
- NOVELTY, being fitness-blind, never leads and falls behind GA everywhere,
  as expected on non-deceptive random tables.

Reading: within synthetic random-table NK, rising ruggedness first kills the
hill climber, then compresses every method toward sampling performance, but
never hands the lead to diversity-first search. The gap between the
crossover-as-parity seen here and the crossover-as-dominance Luna claimed is
the open question: a deceptive structure (not present in random NK) is the
candidate variable that would decide it.
