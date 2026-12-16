# run_22 -- parameter_recovery on run_10's trigger (card CC_001; run_14 inherits it)

```text
status     : COMPLETE -- answered with a gated tool; no new trigger fired. run_10 / run_14 keep their other owed rows
code       : runs/run_22.py
seed       : observation 100..104 ; fit 0..4 at every grid value (as run_17)
params     : one parameter at a time at x0.6 .. x1.4 (dt: of 1/52), the rest at DEFAULTS ; dep, dt, p_ign
results    : N_mis carries information: dt NOT_IDENTIFIABLE from run_11's nine outputs, RECOVERED once N_mis is added ;
             dep RECOVERED either way ; p_ign PARTIAL -> BIASED when N_mis is added
flags      : 4 (below)
provenance : DERIVED -- recomputed in this tree: python3 runs/run_22.py ; pinned in samples/run_22.sample.txt (2026-12-16)
feeds      : parameter_recovery ; CC_001 (no slot change; RESOLVED by run_14) ; ledger/NEEDS_TOOL.md (two rows cleared)
l0_closure : N misclosure is an output here; mean and seed sd per grid value in the sample's last block ; water not re-read ; C / P / energy VOID
```

## Reading

```text
param  outputs        verdict           plausible      what N_mis adds
dep    nine           RECOVERED         x1.0           sharper profile; same verdict
dep    nine + N_mis   RECOVERED         x1.0
dt     nine           NOT_IDENTIFIABLE  x0.6 .. x1.4   the nine outputs do not see the integration step
dt     nine + N_mis   RECOVERED         x1.0           the step is read through the counter's roundoff alone
p_ign  nine           PARTIAL           x1.0 .. x1.4   as run_17
p_ign  nine + N_mis   BIASED            x1.2 .. x1.4   chi2 at x1.0 rises 7.4 -> 12.6; excluded by 0.9 over DCHI2
```

N_mis by grid value: tracks dep (-3.3e-11 at x0.6 to -7.9e-11 at x1.4, monotone); jagged in dt
(-6.0e-11 at x0.6 and x0.8, -5.0e-11 at x1.0, -5.2e-11 at x1.2 and x1.4); flat in p_ign
(-4.99e-11 .. -5.03e-11). Seed sd 1.5e-13 .. 4.1e-13 throughout.

## Flags

```text
1  A method artifact made a method parameter identifiable. With N_mis as an output, dt is RECOVERED
   from bookkeeping alone; the model's outputs cannot see it. Any fit that includes a budget
   misclosure as data would report the step as constrained. Same mechanism as run_18 (counter
   roundoff, jagged in dt).
2  p_ign BIASED with N_mis is the tool's se built from five fit seeds meeting an output whose seed
   sd is 2e-13: the obs-vs-fit offset of N_mis at x1.0 contributes chi2 5.2, enough to push x1.0
   0.9 past DCHI2 9 [CHOICE]. Not a parameter effect: N_mis is flat in p_ign. Reported, not retuned.
3  dep: N_mis scales with dep, so a bookkeeping error adds chi2 to a real recovery. The verdict does
   not change; the profile is no longer the model's alone.
4  One parameter at a time; joint identifiability is not read (tool cannot_see).
```
