#!/usr/bin/env python3
"""SIM-AUD-004 step 2: what each declared discovery mechanism finds. Runs no test body.

Mechanisms (each in its own interpreter, so module caches do not leak between them):
  CI      the unittest commands in .github/workflows/test.yml at the frozen ref
  AGENTS  `python3 -m unittest discover tests` (AGENTS.md section 1)
  PYTEST  `pytest --collect-only -q <file>`, once per name-matching file (auditor's
          mechanism, not one the repository declares)

unittest discovery IMPORTS each matched module (module-level code runs); pytest
collection does the same. "Runs no test body" is the claim, not "runs no code".

Usage: python discover.py <repo_root> <out_dir>
"""
import json
import os
import re
import subprocess
import sys

ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PY = sys.executable

# Copied from .github/workflows/test.yml at e5daa923 (OBSERVED). start_dir, pattern.
CI = [
    ("grounding-layers", "test_*.py"),
    ("substrate-emergence/tests", "test_*.py"),
    ("continuity-audit/tests", "test_*.py"),
    ("emergence-stability-simulator/tests", "test_*.py"),
    ("incentive-blindspot-sim", "test_*.py"),
    ("antifungal-mechanism-sim/tests", "test_*.py"),
    ("enclosure-first-residual/tests", "test_*.py"),
    ("threshold-states", "test_*.py"),
]
CI_NAMES = ["tests.test_narrative_check"]
AGENTS = [("tests", "test*.py")]   # unittest default pattern

LISTER = r'''
import inspect, json, os, sys, unittest
root, mode, arg, pat = sys.argv[1:5]
os.chdir(root)
loader = unittest.TestLoader()
if mode == "discover":
    sys.path.insert(0, os.path.abspath(arg))   # what `-m unittest discover -s` does
    suite = loader.discover(arg, pattern=pat, top_level_dir=None)
else:
    sys.path.insert(0, root)
    suite = loader.loadTestsFromName(arg)
def walk(s):
    for t in s:
        if isinstance(t, unittest.TestSuite):
            yield from walk(t)
        else:
            yield t
for t in walk(suite):
    cls = type(t)
    rec = {"id": t.id()}
    if cls.__name__ == "_FailedTest" or cls.__module__ == "unittest.loader":
        rec["failed_import"] = True
        rec["error"] = (getattr(t, "_exception", None) and repr(t._exception))
    else:
        try:
            rec["path"] = os.path.relpath(inspect.getsourcefile(cls), root)
        except Exception as e:
            rec["path"] = None; rec["error"] = repr(e)
        rec["cls"] = cls.__name__
        rec["name"] = t._testMethodName
    print(json.dumps(rec))
for e in getattr(loader, "errors", []):
    print(json.dumps({"loader_error": e[-2000:]}))
'''


def run_lister(mech, mode, arg, pat=""):
    p = subprocess.run([PY, "-c", LISTER, ROOT, mode, arg, pat], capture_output=True,
                       text=True, timeout=600)
    recs = []
    for line in p.stdout.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        r.update({"mechanism": mech, "source": f"{mode}:{arg}:{pat}"})
        recs.append(r)
    return recs, {"mechanism": mech, "source": f"{mode}:{arg}:{pat}", "exit": p.returncode,
                  "stderr_tail": p.stderr[-1500:], "n": len(recs)}


def main():
    os.makedirs(OUT, exist_ok=True)
    found, runs = [], []
    for start, pat in CI:
        r, m = run_lister("CI", "discover", start, pat); found += r; runs.append(m)
    for name in CI_NAMES:
        r, m = run_lister("CI", "name", name); found += r; runs.append(m)
    for start, pat in AGENTS:
        r, m = run_lister("AGENTS", "discover", start, pat); found += r; runs.append(m)
    files = [f for f in subprocess.run(["git", "-C", ROOT, "ls-files", "*.py"], capture_output=True,
             text=True, check=True).stdout.split()
             if re.match(r"^(test_.*|.*_test)\.py$", os.path.basename(f))]
    for f in files:
        try:
            p = subprocess.run([PY, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", f],
                               cwd=ROOT, capture_output=True, text=True, timeout=300)
            out, code = p.stdout, p.returncode
        except subprocess.TimeoutExpired:
            out, code = "", "TIMEOUT"
        n = 0
        for line in out.splitlines():
            if "::" in line and not line.startswith(("ERROR", "FAILED")):
                found.append({"mechanism": "PYTEST", "source": f, "nodeid": line.strip()}); n += 1
        runs.append({"mechanism": "PYTEST", "source": f, "exit": code, "n": n,
                     "stderr_tail": (out[-1500:] if code not in (0, 5) else "")})
    with open(os.path.join(OUT, "discovered.jsonl"), "w") as fh:
        for r in found:
            fh.write(json.dumps(r) + "\n")
    with open(os.path.join(OUT, "discovery_runs.jsonl"), "w") as fh:
        for r in runs:
            fh.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
