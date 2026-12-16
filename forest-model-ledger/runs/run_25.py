"""run_25: residual_regression on run_13 (card CC_005): the detector's misses, read against the relay.

    python3 runs/run_25.py     # seconds; reproduces samples/run_25.sample.txt

run_13 ran attribution_directionality on first-hand records and diffed them against run_12's
second-hand records. Its trigger (CC_005): the open-slot shape is present on 3 of 4 in-scope cases,
and the detector stays silent on some of them. No model run; residual_regression is owed under
"run the full toolbox".

Rows: the five cases on each hand, 10 records (both files read as committed, neither edited).
  residual  miss       1 when the record carries FILLS_OPEN_SLOT and the detector is silent, else 0
  method    hand       0 second hand (run_12), 1 first hand (run_13): how the record was taken [declared]
  biology   evidence   1 when evidence_for_it is stated, else 0                         [declared]
            n_alts     number of alternatives examined                                  [declared]
The "biology" slot here holds case content, not biology: the tool's block names are kept so the
declaration prints as the tool prints it. evidence and n_alts are the detector's own inputs, so a
content verdict partly restates the detector's rule (flag in runs/run_25.md). Tool unedited.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ledger.toolkit import attribution_directionality as ad
from ledger.toolkit import residual_regression as rr


def rows_for(path, hand):
    recs = ad.load_cases(path)
    out = []
    for rec, row in zip(recs, ad.read(recs)["rows"]):
        out.append(dict(id=row["id"], hand=hand, miss=int("FILLS_OPEN_SLOT" in row["flags"] and not row["detector"]),
                        evidence=int(rec["evidence_for_it"] != ad.NONE_STATED), n_alts=len(rec["alternatives_examined"]),
                        detector=row["detector"], fits=row["fits"]))
    return out


def main():
    rows = rows_for(ad.CASES, 0) + rows_for(ad.CASES_FIRST, 1)
    print("thresholds [CHOICE]:", rr.CHOICES)
    print("rows: id  hand(0 second,1 first)  miss  evidence  n_alts  detector  fits")
    for r in rows:
        print(f"  {r['id']:26s} {r['hand']}  {r['miss']}  {r['evidence']}  {r['n_alts']}  {r['detector']!s:5s}  {r['fits']}")
    print(f"misses {sum(r['miss'] for r in rows)} of {len(rows)}")
    print("\n== fit: miss on hand (method) vs evidence, n_alts (case content)")
    print(rr.render(rr.fit(rows, "miss", ["hand"], ["evidence", "n_alts"])))


if __name__ == "__main__":
    main()
