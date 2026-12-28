#!/usr/bin/env python3
"""SIM-AUD-004 supplement: re-run each non-matching or no-verdict row with cwd set to the
test file's own directory instead of the repo root. Does not change ledger.csv; it records
whether the ledger's outcome depends on the cwd choice.
Usage: python cwd_probe.py <worktree> <ledger.csv> <out.jsonl>
"""
import csv, json, os, subprocess, sys
WT, LEDGER, OUT = sys.argv[1:4]
PY = sys.executable
rows = [r for r in csv.DictReader(open(LEDGER))
        if r["eligibility"].startswith("ELIGIBLE") and (
            r["observed_outcome"] in ("FAILED", "EXIT_1", "EXIT_1_WITH_TRACEBACK"))]
with open(OUT, "w") as fh:
    for r in rows:
        d = os.path.dirname(r["source_path"]) or "."
        base = os.path.basename(r["source_path"])
        if r["test_id"].endswith("::<script>"):
            argv = [PY, base] + (["--selftest"] if "--selftest" in r["execution_command"] else [])
        else:
            argv = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", base + "::" + r["test_id"].split("::", 1)[1]]
        p = subprocess.run(argv, cwd=os.path.join(WT, d), capture_output=True, text=True, timeout=300)
        fh.write(json.dumps({"test_id": r["test_id"], "cwd": d, "argv": argv[1:], "exit": p.returncode,
                             "root_cwd_observed": r["observed_outcome"],
                             "tail": (p.stdout + p.stderr)[-600:]}) + "\n")
