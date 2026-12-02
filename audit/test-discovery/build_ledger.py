#!/usr/bin/env python3
"""SIM-AUD-004 step 5: join static enumeration, discovery and execution records into
ledger.csv (SIM-AUD-02 section 5 fields, in that order) and coverage.json.

Inputs are the JSONL files under evidence/. No test is run here.
Usage: python build_ledger.py <audit/test-discovery dir> <frozen_sha> <known_red_path>
"""
import csv
import json
import os
import re
import sys

D, SHA, KNOWN_RED = sys.argv[1:4]
E = os.path.join(D, "evidence")
FIELDS = ["test_id", "source_path", "source_commit", "discovery_mechanism", "execution_command",
          "dependency_requirements", "eligibility", "execution_status", "exit_code",
          "expected_outcome", "observed_outcome", "evidence_reference", "nonexecution_reason"]


def jl(name):
    return [json.loads(l) for l in open(os.path.join(E, name))]


def key(path, cls, name):
    return f"{path}::{cls}::{name}" if cls else f"{path}::{name}"


static = jl("static.jsonl")
disc = jl("discovered.jsonl")
exe = {r["key"]: r for r in jl("executions.jsonl")}
ci_instr = jl("ci_crosscheck_outcomes.jsonl")
run_manifest = {r["path"]: r["class"] for r in jl("run_manifest.jsonl")}
known_red = open(KNOWN_RED, errors="replace").read()

mech = {}
not_static = {}
for r in disc:
    m = r["mechanism"]
    if m in ("CI", "AGENTS"):
        if r.get("failed_import"):
            k = "IMPORT_FAILURE:" + r["id"]
        else:
            k = key(r["path"], r["cls"], r["name"])
    else:  # PYTEST: normalise the nodeid path to the file collected (rootdir may differ)
        parts = re.sub(r"\[.*\]$", "", r["nodeid"]).split("::")
        k = "::".join([r["source"]] + parts[1:])
    mech.setdefault(k, set()).add(m)
    not_static.setdefault(k, r)

ci_out = {}
for r in ci_instr:
    ci_out.setdefault(r["key"], []).append((" ".join(r["argv"]), r["outcome"]))

rows, static_keys = [], set()


def expected(decos):
    d = " ".join(decos)
    if "expectedFailure" in d or "xfail" in d:
        return "FAIL (declared: decorator)"
    if re.search(r"\bskip(If|Unless)?\b|mark\.skip", d):
        return "SKIP_OR_PASS (declared: conditional skip decorator)"
    return "PASS (convention: framework default; nothing stated in the test)"


def classify_item(x):
    if x is None:
        return "NOT_EXECUTED", "VOID", "VOID", "no execution record"
    o, code = x["outcome"], x["exit"]
    code_s = "VOID" if code is None else str(code)
    if o in ("PASSED", "FAILED", "XFAILED", "XPASSED"):
        return "EXECUTED", code_s, o, "N/A"
    if o == "TIMEOUT":
        return "TIMEOUT", code_s, "NO_VERDICT", "timeout >300 s"
    tail = x.get("tail", "")
    reason = x.get("msg") or ""
    m = re.search(r"(ModuleNotFoundError: No module named '[^']+')", tail)
    if m:
        reason = "DEPENDENCY_MISSING: " + m.group(1)
    elif "SystemExit" in tail:
        reason = "COLLECTION_ABORTED: module-level sys.exit() during import"
    elif o == "SKIPPED":
        reason = "SKIPPED: " + (x.get("msg") or "")
    return "NOT_EXECUTED", code_s, o or "NO_RESULT", reason[:300]


for s in static:
    k = key(s["path"], s["cls"], s["name"])
    static_keys.add(k)
    pop = "ARCHIVED" if s["archived"] else "ACTIVE"
    st, code, obs, why = classify_item(exe.get(k))
    x = exe.get(k)
    if x and x["outcome"] == "SKIPPED" and x["exit"] == 0:
        why = "SKIPPED: " + (x.get("msg") or "")
    ms = ["AST"] + sorted(mech.get(k, set())) + [f"RUN_MANIFEST:{run_manifest.get(s['path'], 'ABSENT')}"]
    deps = s["third_party"] or ["none (stdlib only by AST)"]
    rows.append({
        "test_id": k, "source_path": s["path"], "source_commit": SHA,
        "discovery_mechanism": ";".join(ms),
        "execution_command": (x or {}).get("cmd", "VOID"),
        "dependency_requirements": "python3.11; third-party imports: " + ",".join(deps),
        "eligibility": f"ELIGIBLE:{pop}:ITEM", "execution_status": st, "exit_code": code,
        "expected_outcome": expected(s["decorators"]), "observed_outcome": obs,
        "evidence_reference": f"evidence/executions.jsonl key={k}",
        "nonexecution_reason": why,
    })

# name-matching files with no framework items, executed as scripts
for k, x in exe.items():
    if x["kind"] != "SCRIPT":
        continue
    path = x["node"]
    pop = "ARCHIVED" if any(p in ("archive", "legacy") for p in path.split("/")[:-1]) else "ACTIVE"
    code = x["exit"]
    tb = "Traceback (most recent call last)" in x["tail"]
    if code is None:
        st, obs, why = "TIMEOUT", "NO_VERDICT", "timeout >300 s"
    elif code in (0, 1) and not (code == 1 and tb):
        st, obs, why = "EXECUTED", f"EXIT_{code}", "N/A"
    elif code == 1 and tb:
        st, obs = "NO_VERDICT", "EXIT_1_WITH_TRACEBACK"
        last = [l for l in x["tail"].strip().splitlines() if l.strip()][-1:]
        why = "uncaught exception (EXIT_CONTRACT: crash is state 3, not a FAIL): " + (last[0][:200] if last else "")
    elif code == 2:
        st, obs, why = "NOT_EXECUTED", "EXIT_2", "REDIRECT or usage error (EXIT_CONTRACT state 2); tail in evidence"
    else:
        st, obs, why = "NOT_EXECUTED", f"EXIT_{code}", "could not run (EXIT_CONTRACT state 3 or undefined)"
    ms = ["AST_FILE_NAME", f"RUN_MANIFEST:{run_manifest.get(path, 'ABSENT')}"]
    rows.append({
        "test_id": k, "source_path": path, "source_commit": SHA,
        "discovery_mechanism": ";".join(ms) + " (pytest collects 0 items)",
        "execution_command": x["cmd"], "dependency_requirements": "python3.11; see file imports",
        "eligibility": f"ELIGIBLE:{pop}:SCRIPT", "execution_status": st,
        "exit_code": "VOID" if code is None else str(code),
        "expected_outcome": "EXIT_0 (convention: EXIT_CONTRACT section 1; no file-specific expectation declared)",
        "observed_outcome": obs, "evidence_reference": f"evidence/executions.jsonl key={k}",
        "nonexecution_reason": why,
    })

# runner-discovered ids with no static row
for k, ms in mech.items():
    if k in static_keys:
        continue
    r = not_static[k]
    rows.append({
        "test_id": k, "source_path": r.get("path") or r.get("source") or "VOID", "source_commit": SHA,
        "discovery_mechanism": ";".join(sorted(ms)), "execution_command": "VOID",
        "dependency_requirements": "VOID", "eligibility": "OUTSIDE_STATIC_RULE",
        "execution_status": "NOT_EXECUTED", "exit_code": "VOID", "expected_outcome": "VOID",
        "observed_outcome": "VOID", "evidence_reference": "evidence/discovered.jsonl",
        "nonexecution_reason": "DISCOVERED_NOT_STATIC: not in the static population; not run by this ledger",
    })

rows.sort(key=lambda r: (r["eligibility"], r["test_id"]))
with open(os.path.join(D, "ledger.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)


def match(r):
    e, o = r["expected_outcome"], r["observed_outcome"]
    if e.startswith("PASS"):
        return o == "PASSED"
    if e.startswith("FAIL"):
        return o == "XFAILED"
    if e.startswith("SKIP_OR_PASS"):
        return o == "PASSED"
    if e.startswith("EXIT_0"):
        return o == "EXIT_0"
    return None


def ratio(n, d):
    return {"num": n, "den": d, "value": (round(n / d, 4) if d else "VOID")}


cov = {"frozen_ref": SHA, "populations": {}}
for pop in ("ACTIVE:ITEM", "ARCHIVED:ITEM", "ACTIVE:SCRIPT", "ARCHIVED:SCRIPT"):
    P = [r for r in rows if r["eligibility"] == f"ELIGIBLE:{pop}"]
    out = {"N_eligible": len(P), "by_mechanism": {}}
    mechs = (("CI", "AGENTS", "CI_OR_AGENTS", "PYTEST", "RUN_MANIFEST:TEST_FILE", "POPULATION")
             if pop.endswith("ITEM") else ("PYTEST_ITEMS", "RUN_MANIFEST:TEST_FILE", "POPULATION"))
    for m in mechs:
        if m == "CI_OR_AGENTS":
            Dm = [r for r in P if {"CI", "AGENTS"} & set(r["discovery_mechanism"].split(";"))]
        elif m == "PYTEST_ITEMS":
            Dm = []   # by construction: these files are the ones pytest finds no items in
        elif m == "POPULATION":
            Dm = P    # no discovery filter: C_discovery is circular here and is reported NOT_APPLICABLE
        else:
            Dm = [r for r in P if m in r["discovery_mechanism"].split(" ")[0].split(";")]
        X = [r for r in Dm if r["execution_status"] == "EXECUTED"]
        ok = [r for r in X if match(r)]
        out["by_mechanism"][m] = {
            "C_discovery": (ratio(len(Dm), len(P)) if m != "POPULATION" else
                            {"num": len(P), "den": len(P), "value": "NOT_APPLICABLE (population itself)"}),
            "C_execution": ratio(len(X), len(Dm)),
            "C_outcome": ratio(len(ok), len(X)),
            "C_outcome_explicit_expectation_only": ratio(
                len([r for r in ok if "(declared" in r["expected_outcome"]]),
                len([r for r in X if "(declared" in r["expected_outcome"]])),
        }
    cov["populations"][pop] = out

# runner agreement: CI/AGENTS unittest outcome vs per-node pytest outcome, same test
agree = {"same": 0, "differ": [], "no_unittest_outcome": 0}
for r in rows:
    if r["eligibility"] != "ELIGIBLE:ACTIVE:ITEM" or not ({"CI", "AGENTS"} & set(r["discovery_mechanism"].split(";"))):
        continue
    u = ci_out.get(r["test_id"])
    if not u:
        agree["no_unittest_outcome"] += 1
        continue
    uo = {o for _, o in u}
    if uo == {r["observed_outcome"]}:
        agree["same"] += 1
    else:
        agree["differ"].append({"test_id": r["test_id"], "unittest": sorted(uo), "pytest_per_node": r["observed_outcome"]})
cov["runner_agreement_CI_AGENTS_vs_pytest_per_node"] = agree
cov["outside_static_rule"] = len([r for r in rows if r["eligibility"] == "OUTSIDE_STATIC_RULE"])
cov["mismatches"] = [
    {"test_id": r["test_id"], "expected": r["expected_outcome"].split(" ")[0], "observed": r["observed_outcome"],
     "mechanisms": r["discovery_mechanism"],
     "name_in_KNOWN_RED": (r["test_id"].split("::")[-1] in known_red) or (r["source_path"] in known_red)}
    for r in rows if r["execution_status"] == "EXECUTED" and match(r) is False]
cov["status_counts"] = {}
for r in rows:
    k = f'{r["eligibility"]} | {r["execution_status"]} | {r["observed_outcome"]}'
    cov["status_counts"][k] = cov["status_counts"].get(k, 0) + 1
with open(os.path.join(D, "coverage.json"), "w") as fh:
    json.dump(cov, fh, indent=1, sort_keys=True)
print(json.dumps({p: v["N_eligible"] for p, v in cov["populations"].items()}), len(rows))
