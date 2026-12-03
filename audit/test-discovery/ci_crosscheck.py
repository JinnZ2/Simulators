#!/usr/bin/env python3
"""SIM-AUD-004 step 4: run the CI unittest commands verbatim (-v added) and record the
per-test outcome unittest reports, for comparison with the per-node pytest run.

Same command list as discover.py (copied from .github/workflows/test.yml at the frozen
ref), plus AGENTS.md's `python3 -m unittest discover tests`.
Usage: python ci_crosscheck.py <worktree> <out.jsonl>

Per-test outcomes come from a second, instrumented run of the same argv through
unittest.main with a result class that writes one JSON line per test (the -v text is
interleaved with test output and could not be parsed for 12 of 204 AGENTS tests).
The verbatim run supplies run_exit and the summary line.
"""
import json
import os
import re
import subprocess
import sys

WT, OUT = sys.argv[1:3]
PY = sys.executable
CMDS = [
    ("CI", ["-m", "unittest", "discover", "-s", d, "-p", "test_*.py", "-v"], d) for d in (
        "grounding-layers", "substrate-emergence/tests", "continuity-audit/tests",
        "emergence-stability-simulator/tests", "incentive-blindspot-sim",
        "antifungal-mechanism-sim/tests", "enclosure-first-residual/tests", "threshold-states")
] + [
    ("CI", ["-m", "unittest", "tests.test_narrative_check", "-v"], "."),
    ("AGENTS", ["-m", "unittest", "discover", "tests", "-v"], "tests"),
]
LINE = re.compile(r"^(\w+) \(([\w.]+)\)(?:\n.*?)? \.\.\. (ok|FAIL|ERROR|skipped.*|expected failure|unexpected success)$", re.M)
MAP = {"ok": "PASSED", "FAIL": "FAILED", "ERROR": "ERROR", "expected failure": "XFAILED",
       "unexpected success": "XPASSED"}


INSTR = r'''
import json, sys, unittest, inspect, os
out = sys.argv[1]; argv = sys.argv[2:]
root = os.getcwd()
fh = open(out, "a")
class R(unittest.TextTestResult):
    def _w(self, t, o):
        try:
            path = os.path.relpath(inspect.getsourcefile(type(t)), root)
            key = f"{path}::{type(t).__name__}::{t._testMethodName}"
        except Exception:
            key = "UNMAPPED:" + t.id()
        fh.write(json.dumps({"key": key, "outcome": o, "argv": argv}) + "\n"); fh.flush()
    def addSuccess(self, t): super().addSuccess(t); self._w(t, "PASSED")
    def addFailure(self, t, e): super().addFailure(t, e); self._w(t, "FAILED")
    def addError(self, t, e): super().addError(t, e); self._w(t, "ERROR")
    def addSkip(self, t, r): super().addSkip(t, r); self._w(t, "SKIPPED")
    def addExpectedFailure(self, t, e): super().addExpectedFailure(t, e); self._w(t, "XFAILED")
    def addUnexpectedSuccess(self, t): super().addUnexpectedSuccess(t); self._w(t, "XPASSED")
unittest.main(module=None, argv=["python -m unittest"] + argv,
              testRunner=unittest.TextTestRunner(resultclass=R, verbosity=0), exit=False)
'''


def main():
    with open(OUT, "w") as fh:
        for mech, args, start in CMDS:
            p = subprocess.run([PY] + args, cwd=WT, capture_output=True, text=True, timeout=1800)
            text = p.stderr
            n = 0
            for name, dotted, res in LINE.findall(text):
                parts = dotted.split(".")
                mod, cls = ".".join(parts[:-2]), parts[-2]
                path = os.path.normpath(os.path.join(start, mod.replace(".", "/") + ".py"))
                if start == ".":
                    path = mod.replace(".", "/") + ".py"
                fh.write(json.dumps({"mechanism": mech, "cmd": "python " + " ".join(args),
                                     "key": f"{path}::{cls}::{name}",
                                     "outcome": MAP.get(res, "SKIPPED")}) + "\n")
                n += 1
            ip = OUT + ".instr"
            subprocess.run([PY, "-c", INSTR, ip] + [a for a in args[2:] if a != "-v"], cwd=WT,
                           capture_output=True, text=True, timeout=1800)
            summary = re.findall(r"^(Ran \d+ tests? in .*|OK.*|FAILED.*)$", text, re.M)
            fh.write(json.dumps({"mechanism": mech, "cmd": "python " + " ".join(args),
                                 "run_exit": p.returncode, "parsed": n, "summary": summary[-3:]}) + "\n")


if __name__ == "__main__":
    main()
