#!/usr/bin/env python3
"""Run the independent reproduction against Manus's frozen fixtures and the empirical arms.

Usage: python3 run_reproduction.py [--out RESULTS.json] [--instrument SIM-MG-00k]
Stdlib only, no network. Evaluation follows COMPARISON_RULE.md. No composite score.
"""
import argparse
import copy
import hashlib
import importlib
import json
import os
import platform
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

MODULES = {"SIM-MG-001": "mgrepro.mg001", "SIM-MG-002": "mgrepro.mg002", "SIM-MG-003": "mgrepro.mg003"}
FILE_INSTRUMENT = {"mg001.json": "SIM-MG-001", "mg002.json": "SIM-MG-002", "mg003.json": "SIM-MG-003"}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def verify_pins():
    pin = json.load(open(os.path.join(HERE, "PIN.json")))
    bad = {}
    for rel, h in list(pin["frozen_files"].items()) + list(pin["own_frozen_files"].items()):
        got = sha(os.path.join(HERE, rel))
        if got != h:
            bad[rel] = {"expected": h, "actual": got}
    return pin, bad


def get_path(obj, path):
    cur = obj
    for seg in path.split("."):
        if isinstance(cur, list):
            if not seg.isdigit() or int(seg) >= len(cur):
                return False, None
            cur = cur[int(seg)]
        elif isinstance(cur, dict):
            if seg not in cur:
                return False, None
            cur = cur[seg]
        else:
            return False, None
    return True, cur


def _same_type(a, b):
    def t(x):
        if isinstance(x, bool):
            return "bool"
        if isinstance(x, (int, float)):
            return "number"
        if x is None:
            return "null"
        return type(x).__name__
    return t(a) == t(b)


def equal(a, b):
    a = json.loads(json.dumps(a)); b = json.loads(json.dumps(b))
    if not _same_type(a, b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


def approx(a, b, tol):
    if isinstance(a, bool) or isinstance(b, bool):
        return False
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(approx(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(approx(a[k], b[k], tol) for k in a)
    return False


def assertion_class(path):
    if path.endswith(".channel_identifier") or path == "raw.input" or path.startswith("raw.input.") \
            or ".raw.input." in path:
        return "STRUCTURAL"
    return "SUBSTANTIVE"


def evaluate(output, a):
    ok, actual = get_path(output, a["path"])
    rec = {"assertion_identifier": a["assertion_identifier"], "path": a["path"], "operator": a["operator"],
           "class": assertion_class(a["path"])}
    if not ok:
        rec.update(result="FAIL", reason="MISSING_PATH", expected=a["expected"])
        return rec
    if a["operator"] == "equal":
        passed = equal(actual, a["expected"])
    elif a["operator"] == "approx":
        passed = approx(actual, a["expected"], float(a.get("tolerance", 1e-9)))
    else:
        rec.update(result="ERROR", reason="UNKNOWN_OPERATOR")
        return rec
    rec["result"] = "PASS" if passed else "FAIL"
    if not passed:
        rec["expected"] = a["expected"]
        rec["actual"] = actual
    return rec


def call(instrument, inp):
    mod = importlib.import_module(MODULES[instrument])
    return mod.run(copy.deepcopy(inp))


def canonical_json(x):
    return json.dumps(x, sort_keys=True)


def transform(kind, inp):
    x = copy.deepcopy(inp)
    if kind == "REVERSE_CANDIDATES":
        x["candidate_inventory"]["candidates"].reverse()
    elif kind == "REVERSE_OBSERVATIONS":
        x["observations"].reverse()
    elif kind == "RENAME_CANDIDATES":
        for i, c in enumerate(x["candidate_inventory"]["candidates"]):
            c["candidate_identifier"] = f"RENAMED-{i:03d}"
    elif kind == "REVERSE_PROVENANCE_NODES":
        x["provenance"]["nodes"].reverse()
    elif kind == "CHANGE_MEDIUM":
        # Fixture nodes carry the medium in "transmission_medium" (lower case); "medium" kept for
        # other schemas. Cyclic substitution so every node's medium actually changes.
        cycle = {"oral": "written", "written": "digital", "digital": "instrument_log",
                 "instrument_log": "oral"}
        for n in x["provenance"].get("nodes") or []:
            for key in ("transmission_medium", "medium"):
                v = n.get(key)
                if isinstance(v, str) and v.lower() in cycle:
                    nv = cycle[v.lower()]
                    n[key] = nv.upper() if v.isupper() else nv
    elif kind == "RENAME_OBSERVERS":
        mapping = {}
        def ren(d):
            for key in ("observer_or_process", "observer_identifier", "observer"):
                if d.get(key) is not None:
                    mapping.setdefault(d[key], f"OBSERVER-RENAMED-{len(mapping):03d}")
                    d[key] = mapping[d[key]]
        for n in x["provenance"].get("nodes") or []:
            ren(n)
        for ev in x["provenance"].get("originating_events") or []:
            ren(ev)
    elif kind == "REVERSE_SYSTEM_STORAGE_ORDER":
        if isinstance(x.get("systems"), dict):
            x["systems"] = dict(reversed(list(x["systems"].items())))
        elif isinstance(x.get("systems"), list):
            x["systems"].reverse()
    else:
        raise ValueError("unknown transformation " + kind)
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "RESULTS.json"))
    ap.add_argument("--instrument", default=None)
    args = ap.parse_args()
    pin, bad = verify_pins()
    if bad:
        print("PIN MISMATCH", json.dumps(bad, indent=1))
        return 2
    fz = os.path.join(HERE, "frozen")
    expected = json.load(open(os.path.join(fz, "EXPECTED_RESULTS.json")))
    inputs = {}
    for fn, inst in FILE_INSTRUMENT.items():
        for f in json.load(open(os.path.join(fz, "fixtures", fn)))["fixtures"]:
            for c in f["cases"]:
                inputs[c["case_identifier"]] = (inst, c["input"])
    cases_out = []
    totals = {}

    def tally(inst, rec):
        t = totals.setdefault(inst, {"PASS": 0, "FAIL": 0, "ERROR": 0,
                                     "SUBSTANTIVE": {"PASS": 0, "FAIL": 0, "ERROR": 0},
                                     "STRUCTURAL": {"PASS": 0, "FAIL": 0, "ERROR": 0}})
        t[rec["result"]] += 1
        t[rec["class"]][rec["result"]] += 1

    for key, block in expected["instruments"].items():
        inst = block["instrument_identifier"]
        if args.instrument and inst != args.instrument:
            continue
        for f in block["fixtures"]:
            for c in f["cases"]:
                cid = c["case_identifier"]
                entry = {"case_identifier": cid, "fixture_identifier": f["fixture_identifier"],
                         "instrument_identifier": inst,
                         "input_sha256": hashlib.sha256(json.dumps(inputs[cid][1], sort_keys=True).encode()).hexdigest()}
                try:
                    out = call(inst, inputs[cid][1])
                    entry["execution_status"] = out.get("execution_status")
                    recs = [evaluate(out, a) for a in c["assertions"]]
                except Exception as e:  # recorded, never hidden
                    entry["error"] = "".join(traceback.format_exception_only(type(e), e)).strip()
                    entry["traceback"] = traceback.format_exc()
                    recs = [{"assertion_identifier": a["assertion_identifier"], "path": a["path"],
                             "class": assertion_class(a["path"]), "result": "ERROR"} for a in c["assertions"]]
                for r in recs:
                    tally(inst, r)
                entry["assertions"] = recs
                cases_out.append(entry)
    # Isolation fixtures.
    cross = {c["case_identifier"]: c for f in json.load(open(os.path.join(fz, "fixtures", "cross.json")))["fixtures"]
             for c in f["cases"]}
    if not args.instrument:
        for f in expected["isolation_fixtures"]:
            for c in f["cases"]:
                cid = c["case_identifier"]
                entry = {"case_identifier": cid, "fixture_identifier": f["fixture_identifier"],
                         "instrument_identifier": "ISOLATION"}
                try:
                    outs = {inst: call(inst, inp) for inst, inp in cross[cid]["inputs_by_instrument"].items()}
                    recs = [evaluate({"instruments": outs}, a) for a in c["assertions"]]
                except Exception as e:
                    entry["error"] = "".join(traceback.format_exception_only(type(e), e)).strip()
                    recs = [{"assertion_identifier": a["assertion_identifier"], "path": a["path"],
                             "class": assertion_class(a["path"]), "result": "ERROR"} for a in c["assertions"]]
                for r in recs:
                    tally("ISOLATION", r)
                entry["assertions"] = recs
                cases_out.append(entry)
        # Metamorphic.
        meta = {f["fixture_identifier"]: f for f in json.load(open(os.path.join(fz, "fixtures", "metamorphic.json")))["fixtures"]}
        for me in expected["metamorphic_expectations"]:
            fid = me["fixture_identifier"]; fx = meta[fid]
            inst = fx["instrument_identifier"]
            tol = float(me.get("floating_point_tolerance", 1e-9))
            entry = {"case_identifier": fid, "fixture_identifier": fid, "instrument_identifier": "METAMORPHIC",
                     "transformation": fx["transformation"]}
            recs = []
            try:
                tin = transform(fx["transformation"], fx["input"])
                # Non-vacuity: a transformation that leaves the input unchanged proves nothing.
                entry["transform_changed_input"] = canonical_json(tin) != canonical_json(fx["input"])
                o1 = call(inst, fx["input"]); o2 = call(inst, tin)
                for p in me["comparison_paths"]:
                    k1, v1 = get_path(o1, p); k2, v2 = get_path(o2, p)
                    passed = k1 and k2 and (approx(v1, v2, tol) if isinstance(v1, (int, float)) and not isinstance(v1, bool) else equal(v1, v2))
                    recs.append({"assertion_identifier": f"{fid}:{p}", "path": p, "class": "SUBSTANTIVE",
                                 "result": "PASS" if passed else "FAIL",
                                 **({} if passed else {"original": v1, "transformed": v2})})
            except Exception as e:
                entry["error"] = "".join(traceback.format_exception_only(type(e), e)).strip()
                recs = [{"assertion_identifier": f"{fid}:{p}", "path": p, "class": "SUBSTANTIVE", "result": "ERROR"}
                        for p in me["comparison_paths"]]
            for r in recs:
                tally("METAMORPHIC", r)
            entry["assertions"] = recs
            cases_out.append(entry)
    # Empirical arms (own frozen expectations).
    emp = json.load(open(os.path.join(HERE, "empirical", "fixtures.json")))["fixtures"]
    emp_exp = json.load(open(os.path.join(HERE, "empirical", "EXPECTED_RESULTS.json")))["fixtures"]
    if not args.instrument:
        for fx in emp:
            fid = fx["fixture_identifier"]
            entry = {"case_identifier": fid, "fixture_identifier": fid, "instrument_identifier": "EMPIRICAL:" + fx["instrument_identifier"]}
            try:
                mod = importlib.import_module("mgrepro.empirical")
                out = mod.run(copy.deepcopy(fx))
                entry["execution_status"] = out.get("execution_status")
                recs = [evaluate(out, a) for a in emp_exp[fid]]
            except Exception as e:
                entry["error"] = "".join(traceback.format_exception_only(type(e), e)).strip()
                recs = [{"assertion_identifier": a["assertion_identifier"], "path": a["path"], "class": "SUBSTANTIVE",
                         "result": "ERROR"} for a in emp_exp[fid]]
            for r in recs:
                tally("EMPIRICAL", r)
            entry["assertions"] = recs
            cases_out.append(entry)
    record = {
        "schema": "perplexity-mg-repro-results/1",
        "interpreter": sys.version, "platform": platform.platform(),
        "command": " ".join([os.path.basename(sys.executable)] + sys.argv),
        "pins_verified": True, "frozen_inputs_origin": pin["frozen_inputs_origin"],
        "totals": totals, "cases": cases_out,
    }
    with open(args.out, "w") as fh:
        json.dump(record, fh, indent=1, ensure_ascii=False, default=str)
    for k, t in totals.items():
        n = t["PASS"] + t["FAIL"] + t["ERROR"]
        s = t["SUBSTANTIVE"]; sn = s["PASS"] + s["FAIL"] + s["ERROR"]
        print(f"{k}: {t['PASS']}/{n} pass, {t['FAIL']} fail, {t['ERROR']} error; substantive {s['PASS']}/{sn}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
