"""run_24: residual_regression on run_11's trigger as re-run in run_15 (card CC_003).

    python3 runs/run_24.py     # about four minutes on 4 workers; reproduces samples/run_24.sample.txt

Trigger: 33 of 64 nudges leave every output inside noise (run_11: 3 paired seeds 0-2, band 2 sd
of the anchor's seeds 0-9). run_15 re-read the 33 on 20 paired seeds and found 18 hidden in noise.
residual_regression asks: is run_11's reading of a nudge set by how it was measured, or by what
the model does?

Rows: the 60 single-parameter +-10% nudges of run_11 (its 4 structural and planted rows left out).
Per row, k* = the output with run_11's largest |diff| / sd (read from samples/run_11.json).
  residual  read11   run_11's reading |diff_k*| / sd_k* at seeds 0-2 (recomputed here, checked
                     against samples/run_11.json)
  method    scatter  sd across seeds 0-2 of the per-seed paired difference of k*, / sd_k*: how much
                     the three draws disagreed with each other for this nudge [declared]
  biology   effect   |mean paired difference of k*| over seeds 3-12 / sd_k*: the nudge's effect on
                     seeds the reading did not use [declared]
Fit 1 on all 64; fit 2 on the 33 run_11 read inside noise. Thresholds as frozen; tool unedited.
"""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import numpy as np
from model import base
from ledger.toolkit import residual_regression as rr
from runs import run_11

READ_SEEDS = (0, 1, 2)
EFFECT_SEEDS = tuple(range(3, 13))
K_NOISE = 2.0          # run_11's band (assumption_nudge K_NOISE)


def one(args):
    import warnings
    warnings.simplefilter("ignore")
    label, params, seed = args
    return (label, seed), run_11.outputs(base.simulate(seed=seed, params=dict(params)))


def main():
    d = json.load(open(os.path.join(HERE, "samples", "run_11.json")))
    sd = d["sd"]
    rows11 = [r for r in d["rows"] if r.get("returned") and (r["label"].endswith(" x1.1") or r["label"].endswith(" x0.9"))]
    nudges = []
    for r in rows11:
        name, mult = r["label"].split(" x")
        nudges.append(dict(label=r["label"], params={name: base.DEFAULTS[name] * float(mult)}, diff=r["diff"],
                           inside=all(abs(r["diff"][k]) <= K_NOISE * sd[k] for k in sd)))
    jobs = [("anchor", {}, s) for s in READ_SEEDS + EFFECT_SEEDS]
    jobs += [(n["label"], n["params"], s) for n in nudges for s in READ_SEEDS + EFFECT_SEEDS]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        out = dict(ex.map(one, jobs, chunksize=4))
    print(f"nudges {len(nudges)} (run_11 inside noise: {sum(n['inside'] for n in nudges)}); simulations {len(out)}")
    print("thresholds [CHOICE]:", rr.CHOICES)
    rows, worst_check = [], 0.0
    for n in nudges:
        k = max(sd, key=lambda o: abs(n["diff"][o]) / sd[o])
        per = [out[(n["label"], s)][k] - out[("anchor", s)][k] for s in READ_SEEDS]
        recomputed = float(np.mean(per))
        worst_check = max(worst_check, abs(recomputed - n["diff"][k]) / (abs(n["diff"][k]) or 1.0))
        eff = float(np.mean([out[(n["label"], s)][k] - out[("anchor", s)][k] for s in EFFECT_SEEDS]))
        rows.append(dict(label=n["label"], k=k, inside=n["inside"], read11=abs(recomputed) / sd[k],
                         scatter=float(np.std(per, ddof=1)) / sd[k], effect=abs(eff) / sd[k]))
    print(f"run_11 reading recomputed on seeds 0-2: worst relative difference from samples/run_11.json {worst_check:.1e}")
    print(f"\n== fit 1: all {len(rows)} single-parameter nudges")
    print(rr.render(rr.fit(rows, "read11", ["scatter"], ["effect"])))
    inside = [r for r in rows if r["inside"]]
    print(f"\n== fit 2: the {len(inside)} run_11 read inside noise")
    print(rr.render(rr.fit(inside, "read11", ["scatter"], ["effect"])))
    print("\nper nudge: label  k*  run_11 inside  read11  scatter  effect(seeds 3-12)   [all in anchor sd units]")
    for r in rows:
        print(f"  {r['label']:16s} {r['k']:13s} {'inside' if r['inside'] else 'moved ':6s}  {r['read11']:6.2f}  {r['scatter']:6.2f}  {r['effect']:6.2f}")


if __name__ == "__main__":
    main()
