#!/usr/bin/env python3
"""SIM-AUD-004 step 3: execute every static test item, one subprocess each, and every
name-matching file with no framework items as a script. Records; does not judge.

ITEM   cmd: <py> -m pytest -q -p no:cacheprovider --junitxml=<tmp> "<path>::<cls>::<name>"
SCRIPT cmd: <py> <path> --selftest   if the file contains the string "--selftest"
            <py> <path>              otherwise
Timeout 300 s per command. cwd = repo root of a throwaway worktree at the frozen ref.

Usage: python execute.py <worktree> <static.jsonl> <out.jsonl> [workers]
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

WT, STATIC, OUT = sys.argv[1:4]
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 2
PY = sys.executable
TIMEOUT = 300


def junit_outcome(path):
    try:
        root = ET.parse(path).getroot()
    except Exception as e:
        return None, f"junit unreadable: {e!r}"
    cases = list(root.iter("testcase"))
    if not cases:
        errs = [e.get("message", "") for e in root.iter("error")]
        return "NO_TESTCASE", "; ".join(errs)[:500]
    # Aggregate over every testcase (a parametrised node yields several): the worst wins.
    # In the 2026-12-02 run no parametrised node reached execution, so this changed nothing.
    rank = {"PASSED": 0, "SKIPPED": 1, "XFAILED": 2, "FAILED": 3, "ERROR": 4}
    worst, wmsg = "PASSED", ""
    for tc in cases:
        o, m = "PASSED", ""
        for tag, label in (("failure", "FAILED"), ("error", "ERROR"), ("skipped", "SKIPPED")):
            el = tc.find(tag)
            if el is not None:
                m = (el.get("message") or "")[:500]
                o = "XFAILED" if (tag == "skipped" and el.get("type") == "pytest.xfail") else label
                break
        if rank[o] > rank[worst]:
            worst, wmsg = o, m
    if worst != "PASSED":
        return worst, wmsg
    return "PASSED", ""


def run_item(rec):
    node = f"{rec['path']}::{rec['cls']}::{rec['name']}" if rec["cls"] else f"{rec['path']}::{rec['name']}"
    fd, jx = tempfile.mkstemp(suffix=".xml"); os.close(fd)
    cmd = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={jx}", node]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=WT, capture_output=True, text=True, timeout=TIMEOUT)
        code, out = p.returncode, (p.stdout + p.stderr)
        outcome, msg = junit_outcome(jx)
    except subprocess.TimeoutExpired as e:
        code, out, outcome, msg = None, str(e.stdout or "")[-1500:], "TIMEOUT", f">{TIMEOUT}s"
    os.unlink(jx)
    return {"key": node, "kind": "ITEM", "node": node,
            "cmd": "python -m pytest -q -p no:cacheprovider " + json.dumps(node),
            "exit": code, "outcome": outcome, "msg": msg, "secs": round(time.time() - t0, 2),
            "tail": out[-1500:]}


VERDICT = re.compile(r"^\s*VERDICT\b.*$", re.M)


def run_script(path):
    src = open(os.path.join(WT, path), errors="replace").read()
    args = [path, "--selftest"] if "--selftest" in src else [path]
    t0 = time.time()
    try:
        p = subprocess.run([PY] + args, cwd=WT, capture_output=True, text=True, timeout=TIMEOUT)
        code, out = p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired as e:
        code, out = None, str(e.stdout or "")[-1500:]
    v = VERDICT.findall(out)
    return {"key": f"{path}::<script>", "kind": "SCRIPT", "node": path,
            "cmd": "python " + " ".join(args), "exit": code,
            "verdict_line": (v[-1].strip()[:300] if v else None),
            "secs": round(time.time() - t0, 2), "tail": out[-1500:]}


def main():
    recs = [json.loads(l) for l in open(STATIC)]
    items = [r for r in recs if r["kind"] == "ITEM"]
    have = {r["path"] for r in items}
    files = [f for f in subprocess.run(["git", "-C", WT, "ls-files", "*.py"], capture_output=True,
             text=True, check=True).stdout.split()
             if re.match(r"^(test_.*|.*_test)\.py$", os.path.basename(f)) and f not in have]
    done = set()
    if os.path.exists(OUT):
        done = {json.loads(l)["key"] for l in open(OUT)}
    with open(OUT, "a") as fh, cf.ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_item, r) for r in items
                if (f"{r['path']}::{r['cls']}::{r['name']}" if r["cls"] else f"{r['path']}::{r['name']}") not in done]
        futs += [ex.submit(run_script, f) for f in files if f"{f}::<script>" not in done]
        for i, f in enumerate(cf.as_completed(futs)):
            fh.write(json.dumps(f.result()) + "\n"); fh.flush()
            if i % 100 == 0:
                print(i, len(futs), flush=True)


if __name__ == "__main__":
    main()
