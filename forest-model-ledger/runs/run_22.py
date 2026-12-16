"""run_22: parameter_recovery on run_10's trigger (card CC_001; run_14 inherits it).

    python3 runs/run_22.py     # about two minutes on 4 workers; reproduces samples/run_22.sample.txt

Trigger: N misclosure near-identical across seeds (run_10). run_14 found the cause: the
deposition counter's roundoff, constant across seeds. The question parameter_recovery asks
of this trigger: does the misclosure, read as an output beside run_11's nine, carry
information about a parameter, and which one? A method artifact that tracks a biological
parameter would make that parameter look identifiable from bookkeeping.

Parameters, one at a time, the rest at DEFAULTS:
  dep     the parameter the counter integrates (run_14: the misclosure goes with the counter)
  dt      the integration step, a METHOD parameter, read as a parameter here [declared]
  p_ign   the fire term run_14's fire-off arm touched (residual moves -2.8e-13 there)
Two profiles per parameter on the same simulations: run_11's nine outputs alone, and the nine
plus N_mis. The difference between the two is what the misclosure adds.
Seeds: observation 100..104, fit 0..4 at every grid value (as run_17). Tool frozen, unedited.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from model import base, l0_audit
from ledger.toolkit import parameter_recovery as pr
from runs import run_11

GRID = [0.6, 0.8, 1.0, 1.2, 1.4]          # multiples of the DEFAULTS value (dt: of base dt 1/52) [CHOICE]
PARAMS = ["dep", "dt", "p_ign"]
DT0 = 1 / 52


def sim(args):
    import warnings
    warnings.simplefilter("ignore")
    name, mult, seed = args
    if name == "dt":
        r = base.simulate(seed=seed, dt=DT0 * mult)
    else:
        r = base.simulate(seed=seed, params={name: base.DEFAULTS[name] * mult})
    out = run_11.outputs(r)
    out["N_mis"] = float(l0_audit.audit(r)["N"]["misclosure"])
    return (name, mult, seed), out


def main():
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(n, g, s) for n in PARAMS for g in GRID for s in list(range(100, 105)) + list(range(5))]
    with ProcessPoolExecutor(4) as ex:
        cache = dict(ex.map(sim, jobs))
    print(f"grid (x DEFAULTS; dt x 1/52) {GRID}; obs seeds 100-104; fit seeds 0-4; {pr.CHOICES} [CHOICE]")
    print(f"simulations: {len(cache)}")
    for name in PARAMS:
        for label, drop in (("nine outputs", ("N_mis",)), ("nine + N_mis", ())):
            def outputs_at(mult, seed, name=name, drop=drop):
                return {k: v for k, v in cache[(name, mult, seed)].items() if k not in drop}
            r = pr.recover(outputs_at, 1.0, GRID, range(100, 105), range(5))
            chi = "  ".join(f"{g}:{r['chi2'][g]:10.1f}" for g in GRID)
            print(f"{name:6s} {label:13s} {r['verdict']:16s} theta_hat x{r['theta_hat']}  plausible {r['plausible']}")
            print(f"       chi2 {chi}   skipped (se 0): {r['skipped'] or '-'}")
    print("\nN_mis by grid value (mean over fit seeds 0-4; sd across them)")
    for name in PARAMS:
        cells = []
        for g in GRID:
            xs = [cache[(name, g, s)]["N_mis"] for s in range(5)]
            m = sum(xs) / 5
            sd = (sum((x - m) ** 2 for x in xs) / 4) ** 0.5
            cells.append(f"{g}: {m:+.3e} ({sd:.1e})")
        print(f"  {name:6s} " + "  ".join(cells))


if __name__ == "__main__":
    main()
