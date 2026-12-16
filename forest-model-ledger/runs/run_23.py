"""run_23: parameter_recovery on run_11's trigger as re-run in run_15 (card CC_003): the twelve
parameters of run_15's 33 nudges that run_17 did not profile.

    python3 runs/run_23.py     # about two minutes on 4 workers; reproduces samples/run_23.sample.txt

run_17 profiled dep, kT, uG, aG, kill_G, p_ign against run_11's trigger and cleared
parameter_recovery / run_11. run_15 is that trigger re-run on 20 paired seeds; its row is
still owed. This run takes every other parameter in run_15's 33: kG, Wh, KG, aT, b, Kf,
W_dry, kill_T, season, et, drain, drought_sd. Same settings as run_17 (imported, not copied):
run_11's nine outputs, one parameter at a time, grid x0.6..x1.4, observation seeds 100-104,
fit seeds 0-4. Section 2 re-reads the PARTIAL ones on a second observation set. Question: does run_15's class for a parameter's +-10% nudges predict whether
the outputs can give the parameter back? Tool frozen, unedited.
"""
import functools, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ledger.toolkit import parameter_recovery as pr
from runs import run_17

GRID = run_17.GRID
PARAMS = ["kG", "Wh", "KG", "aT", "b", "Kf", "W_dry", "kill_T", "season", "et", "drain", "drought_sd"]
SHAPE = ["p_ign", "kill_T", "season", "drought_sd"]     # theta_hat x1.2, bounded below only (p_ign from run_17)
# run_15 classes of the x1.1 / x0.9 nudges (samples/run_15.sample.txt section 1)
CLASS15 = dict(kG="HIDDEN / HIDDEN", Wh="HIDDEN / HIDDEN", KG="ABSORBED / HIDDEN", aT="ABSORBED / ABSORBED",
               b="HIDDEN / HIDDEN", Kf="HIDDEN / HIDDEN", W_dry="HIDDEN / (x0.9 not in the 33)",
               kill_T="HIDDEN / ABSORBED", season="ABSORBED / SEED_SPECIFIC", et="HIDDEN / HIDDEN",
               drain="HIDDEN / HIDDEN", drought_sd="SEED_SPECIFIC / UNRESOLVED")


def main():
    from concurrent.futures import ProcessPoolExecutor
    print(f"grid (x DEFAULTS) {GRID}; obs seeds 100-104; fit seeds 0-4; {pr.CHOICES} [CHOICE]")
    counts = {}
    with ProcessPoolExecutor(4) as ex:
        for name in PARAMS:
            r = pr.recover(functools.partial(run_17.outputs_at, name), 1.0, GRID, range(100, 105), range(5), mapper=ex.map)
            counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
            chi = "  ".join(f"{g}:{r['chi2'][g]:8.1f}" for g in GRID)
            print(f"{name:10s} {r['verdict']:16s} theta_hat x{r['theta_hat']}  plausible {r['plausible']}   run_15 x1.1 / x0.9: {CLASS15[name]}")
            print(f"           chi2 {chi}   outputs skipped (se 0): {r['skipped'] or '-'}")
    print("counts:", dict(sorted(counts.items())))
    # section 2: the PARTIAL shape (theta_hat x1.2, bounded below only) is the shape run_17 found on p_ign.
    # Same grid and fit seeds, a second observation set: if theta_hat goes back to x1.0, the x1.2 is the
    # observation draw, not the parameter.
    print("\n== 2. PARTIAL / theta_hat x1.2 re-read on a second observation set (seeds 105-109), fit seeds 0-4")
    with ProcessPoolExecutor(4) as ex:
        for name in SHAPE:
            for obs in (range(100, 105), range(105, 110)):
                r = pr.recover(functools.partial(run_17.outputs_at, name), 1.0, GRID, obs, range(5), mapper=ex.map)
                chi = "  ".join(f"{g}:{r['chi2'][g]:8.1f}" for g in GRID)
                print(f"{name:10s} obs {obs.start}-{obs.stop - 1}  {r['verdict']:16s} theta_hat x{r['theta_hat']}  plausible {r['plausible']}")
                print(f"           chi2 {chi}")


if __name__ == "__main__":
    main()
