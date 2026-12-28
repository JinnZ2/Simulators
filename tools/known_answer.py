# SPDX-License-Identifier: CC0-1.0
"""
No metric ships without a known-answer run.

A standing step, not a habit. Twice in this repo a metric was wrong in a way
no amount of reading would have caught, and both times it was caught by
running the metric against a case whose answer was fixed in advance:

  1. `null-harness/null_harness.py::_verdict` returns the same string for a
     gate that recovers half its known signal and one that recovers all of
     it. Found while grading `nonidentity-census` T1, where the fail class
     read `OK` at 6/12 and `OK` at 12/12.
  2. `nonidentity-census/t6_window_declaration.py::decided_by_tracks_window`
     first took the majority label per arm over the total, which is the
     marginal majority rate. It read 0.83 on a set whose two arms are
     IDENTICAL by construction and whose true association is exactly zero.

Both are real, both are in this tree, and both are registered below as
cases. A registry seeded only with metrics that pass is a registry nobody
has tested, so both seeds carry a CURRENTLY FAILING case, pinned. If one
starts passing, the test goes red and the note here has to be updated.

WHAT THE GATE REFUSES, so that it is not decorative:

  - a metric with no cases;
  - a case set whose expected values are all equal. A case set that expects
    the same answer everywhere cannot detect a constant metric, which is the
    exact failure mode both seeds are instances of;
  - a case with no `why_known`. An expected value with no stated basis is
    a second guess dressed as an answer.

WHAT IT DOES NOT DO. It does not find metrics. Deciding whether a function
is a metric is not a lexical property of its name, and a repo-wide scan for
metric-shaped functions would be the word-list failure one level up -- the
one `nonidentity-census` T1-1 measured. Coverage comes from a hand-kept
manifest in `tests/test_known_answer_gate.py`, and the manifest is therefore
the weak point. It is named as one rather than hidden.

Stdlib only. Parses under Python 3.9. ASCII only. CC0.

    python3 tools/known_answer.py
    python3 -m unittest discover tests
"""

from __future__ import annotations

import ast
import hashlib
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PASS = "PASS"
FAIL = "FAIL"
NOT_RUN = "NOT_RUN"


class KnownAnswerNotRun(Exception):
    """Raised when a metric is used without a known-answer run."""


class BadCaseSet(Exception):
    """Raised when a case set could not detect a constant metric."""


_REGISTRY = {}
_RESULTS = {}


def case(name, args, expected, why_known, kwargs=None, tol=0.0):
    if not why_known:
        raise BadCaseSet(
            "case %r has no why_known. An expected value with no stated "
            "basis is a second guess dressed as an answer." % name)
    return {"name": name, "args": tuple(args), "kwargs": dict(kwargs or {}),
            "expected": expected, "why_known": why_known, "tol": tol}


def register(metric_id, fn, cases, note=None, pinned_failing=()):
    """
    `pinned_failing` names cases known to fail today. They are recorded as
    failing and do not block; a case that starts passing is reported so the
    note can be corrected.
    """
    if not cases:
        raise BadCaseSet("%s registered with no cases" % metric_id)
    expected = [c["expected"] for c in cases]
    if len(set(map(repr, expected))) < 2:
        raise BadCaseSet(
            "%s: every case expects %r. A case set with one expected answer "
            "cannot detect a constant metric, which is the failure this "
            "registry exists for." % (metric_id, expected[0]))
    _REGISTRY[metric_id] = {"fn": fn, "cases": cases, "note": note,
                            "pinned_failing": set(pinned_failing)}
    return metric_id


def run(metric_id):
    if metric_id not in _REGISTRY:
        raise KnownAnswerNotRun("%s is not registered" % metric_id)
    entry = _REGISTRY[metric_id]
    rows = []
    for c in entry["cases"]:
        if entry["fn"] is None:
            rows.append({"case": c["name"], "status": NOT_RUN,
                         "got": None, "expected": c["expected"],
                         "why_known": c["why_known"],
                         "detail": entry.get("not_run_reason",
                                             "callable unavailable")})
            continue
        try:
            got = entry["fn"](*c["args"], **c["kwargs"])
        except Exception as ex:                       # noqa: BLE001
            rows.append({"case": c["name"], "status": NOT_RUN, "got": None,
                         "expected": c["expected"],
                         "why_known": c["why_known"],
                         "detail": "%s: %s" % (type(ex).__name__, ex)})
            continue
        if isinstance(c["expected"], (int, float)) and \
                isinstance(got, (int, float)) and c["tol"]:
            ok = abs(got - c["expected"]) <= c["tol"]
        else:
            ok = got == c["expected"]
        rows.append({"case": c["name"], "status": PASS if ok else FAIL,
                     "got": got, "expected": c["expected"],
                     "why_known": c["why_known"], "detail": None})
    _RESULTS[metric_id] = rows
    return rows


def require(metric_id):
    """Raises unless the metric is registered and has been run."""
    if metric_id not in _REGISTRY:
        raise KnownAnswerNotRun(
            "%s has no known-answer case. No metric ships without one."
            % metric_id)
    if metric_id not in _RESULTS:
        raise KnownAnswerNotRun(
            "%s is registered but its known-answer run has not been "
            "executed." % metric_id)
    return _RESULTS[metric_id]


def unexpected(metric_id):
    """Cases whose status disagrees with what the registry expects of them."""
    entry = _REGISTRY[metric_id]
    out = []
    for r in _RESULTS.get(metric_id, []):
        pinned = r["case"] in entry["pinned_failing"]
        if pinned and r["status"] == PASS:
            out.append((r["case"], "pinned as failing, now passes"))
        if not pinned and r["status"] == FAIL:
            out.append((r["case"], "fails and is not pinned"))
    return out


def skipped(metric_ids=None):
    """Every NOT_RUN case among the metrics run so far, as
    (metric, case, detail).

    A skipped case is not a passing case. NOT_RUN is a state, not a verdict:
    the case raised on the way in, or its callable was unavailable, so
    nothing was compared to anything. Before 2026-10-05 the gate exited 0
    with 33 such cases across six metrics, and its green read as "every
    case agrees". It now exits nonzero on any of them (KNOWN_RED 16).
    """
    ids = registry_ids() if metric_ids is None else metric_ids
    return [(m, r["case"], r["detail"] or "")
            for m in ids for r in _RESULTS.get(m, [])
            if r["status"] == NOT_RUN]


def exit_code(bad, comp_ok, reach_ok, outside, skips):
    """0 only when nothing disagrees, nothing is missing or unreachable,
    and nothing was skipped."""
    return 1 if (bad or not comp_ok or not reach_ok or outside or skips) else 0


def registry_ids():
    return sorted(_REGISTRY)


# --------------------------------------------------------------------------
# Seed 1 -- null-harness's fail-condition classifier.
#
# `null_harness.py` imports numpy at module scope and numpy is not installed
# here, so the module cannot be imported. `_verdict` is pure comparison
# arithmetic, so it is extracted by source text at call time -- always from
# the current file, never from a copy -- and refused if the extracted source
# contains an import. If extraction fails the cases record NOT_RUN with the
# reason rather than being skipped.
# --------------------------------------------------------------------------

NH_PATH = os.path.join(ROOT, "null-harness", "null_harness.py")



def _crediting_bin_gap(which):
    """crediting-rate/crediting_rate.py::bin_gap, imported. Rates per loanword bin
    are hand-built so the gap can be counted off; a fixture file would put a
    reader between the metric and its answer."""
    import importlib.util
    path = os.path.join(ROOT, "crediting-rate", "crediting_rate.py")
    spec = importlib.util.spec_from_file_location("_crediting_rate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    worlds = {"all_vs_none": {1: [1.0, 1.0, 1.0], 0: [0.0, 0.0]},
              "equal": {1: [0.6, 0.6], 0: [0.6, 0.6, 0.6]},
              "mixed": {1: [0.8, 0.8], 0: [0.2, 0.2]},
              "empty_bin": {1: [0.5], 0: []}}
    return mod.bin_gap(worlds[which])

def _crediting_position(which):
    """crediting-rate/crediting_rate_v2.py::position, imported. Where the
    technical_only bin sits between the two outer bins, 0.0 at not_retained
    and 1.0 at visible. The cases that matter are the ones with no
    denominator: a midpoint computed on outer bins that do not separate is a
    number about the noise, so it is None."""
    import importlib.util
    path = os.path.join(ROOT, "crediting-rate", "crediting_rate_v2.py")
    spec = importlib.util.spec_from_file_location("_crediting_rate_v2", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    V, T, N = mod.VISIBLE, mod.TECHNICAL_ONLY, mod.NOT_RETAINED
    worlds = {
        "at_not_retained": {V: [1.0, 1.0], T: [0.0], N: [0.0, 0.0]},
        "at_visible": {V: [1.0, 1.0], T: [1.0], N: [0.0, 0.0]},
        "halfway": {V: [1.0], T: [0.5], N: [0.0]},
        "no_spread": {V: [0.5, 0.5], T: [0.5], N: [0.5, 0.5]},
        "empty_middle": {V: [1.0], T: [], N: [0.0]},
    }
    return mod.position(worlds[which])


def _amc_crossing_band(which):
    """anchor-measurand-crossing/amc.py::crossing_band, imported. Grouped ids
    and an ungrouped count are hand-built so the band can be counted off."""
    import importlib.util
    path = os.path.join(ROOT, "anchor-measurand-crossing", "amc.py")
    spec = importlib.util.spec_from_file_location("_amc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    worlds = {"all_native": (["n", "n", "n"], {"n": "native"}, 0, "n"),
              "five_with_native": (["n", "a", "b", "c", "d"], {}, 0, "n"),
              "nonnative_plus_ungrouped": (["c"], {"c": "component"}, 1, "n"),
              "only_ungrouped": ([], {}, 3, "n"),
              "empty": ([], {}, 0, "n")}
    g, k, u, n = worlds[which]
    return mod.crossing_band(g, k, u, n)[4:6]

def _tg_accumulation(period, relax):
    """trigger-geometry/trigger_geometry.py::accumulation_ratio, imported.
    system_relaxation_time / reversal_period. Above 1 the system is still
    carrying the previous reversal when the next arrives. It GATES NOTHING
    in that module, and is registered here because it is still a number a
    reader will quote."""
    import importlib.util
    path = os.path.join(ROOT, "trigger-geometry", "trigger_geometry.py")
    spec = importlib.util.spec_from_file_location("_tg", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.accumulation_ratio({"reversal_period": period,
                                   "system_relaxation_time": relax})


def _rp_ratio(latency, build_on_time):
    """return-path/return_path.py::ratio, imported. latency / build_on_time,
    or None where there is no denominator."""
    import importlib.util
    path = os.path.join(ROOT, "return-path", "return_path.py")
    spec = importlib.util.spec_from_file_location("_rp", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ratio(latency, build_on_time)


def _op_rates(which):
    """ontology-probe/probe.py::rates, imported. (class, status) rows are
    hand-built so the three section 5 rates can be counted off; returns
    (hole_rate, narrowness, ambient_rate)."""
    import importlib.util
    path = os.path.join(ROOT, "ontology-probe", "probe.py")
    spec = importlib.util.spec_from_file_location("_op", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    T, A, C = "TARGETED", "AMBIENT", "CONTROL"
    worlds = {"all_fail": [(T, "FAILS"), (C, "FAILS"), (A, "FAILS")],
              "all_compose": [(T, "COMPOSES"), (C, "COMPOSES"), (A, "COMPOSES")],
              "mixed": [(T, "COMPOSES"), (T, "FAILS"), (T, "FAILS"), (T, "FAILS"),
                        (C, "FAILS"), (C, "COMPOSES"), (C, "COMPOSES"), (C, "COMPOSES"),
                        (A, "COMPOSES"), (A, "COMPOSES"), (A, "FAILS")],
              "no_targeted": [(C, "COMPOSES"), (A, "FAILS")],
              "addition_in_denominator": [(T, "COMPOSES_WITH_ADDITION"), (T, "COMPOSES")]}
    r = mod.rates(worlds[which])
    return (r["hole_rate"], r["narrowness"], r["ambient_rate"])

def _op_coverage(which):
    """ontology-probe/probe.py::absent_coverage, imported. Scored rows are
    hand-built over an ontology declaring two absent terms; returns
    share_exercised."""
    import importlib.util
    path = os.path.join(ROOT, "ontology-probe", "probe.py")
    spec = importlib.util.spec_from_file_location("_opc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    prims = {"absent_by_design": [{"term": "intent", "reason": "r"}, {"term": "motive", "reason": "r"}]}
    row = lambda cid, cited=(), reimp=(), targets=None: {  # noqa: E731
        "malformed": False, "run_id": "r|" + cid, "construction_id": cid, "targets": targets,
        "cited_missing": [{"term": t, "cell": "declared_absent"} for t in cited],
        "reimports": [{"added": a, "absent": b} for a, b in reimp]}
    worlds = {"both_cited": [row("c1", cited=("intent",)), row("c2", cited=("motive",))],
              "none": [row("c1")],
              "half_by_alias": [row("c1", reimp=(("purpose", "intent"),))],
              "no_absent": []}
    p = prims if which != "no_absent" else {"absent_by_design": []}
    return mod.absent_coverage(worlds[which], p)["share_exercised"]

def _anchor_crossing(which):
    """anchor-position/normalize.py::crossing_count, imported with the
    folder's published transforms.json. Quantity lists are hand-built so the
    count can be read off; every foreign quantity is one whose conversion to
    the native needs a coefficient or a model the method does not contain."""
    import importlib.util
    folder = os.path.join(ROOT, "anchor-position")
    path = os.path.join(folder, "normalize.py")
    spec = importlib.util.spec_from_file_location("_apm_normalize", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    lex = mod.load_lexicon(os.path.join(folder, "transforms.json"))
    native = "soil organic carbon mass, Mg C/ha"
    worlds = {
        "all_transforms": ["SOC stock to 30 cm", "SOC concentration",
                           "change in SOC stock over the trial",
                           "pooled effect size of the SOC difference"],
        "five_foreign": ["tonnes of CO2-equivalent removed",
                         "net greenhouse gas balance including N2O",
                         "permanence-weighted tonne-years",
                         "additionality against a baseline",
                         "leakage of displaced emissions"],
        "mixed": ["SOC stock to 30 cm", "tonnes of CO2-equivalent removed",
                  "leakage of displaced emissions"],
        "empty": [],
    }
    return mod.crossing_count(worlds[which], native, lex)

def _extract_verdict():
    if not os.path.exists(NH_PATH):
        return None, "null-harness/null_harness.py not found"
    with open(NH_PATH) as fh:
        src = fh.read()
    m = re.search(r"^def _verdict\(.*?(?=^\S)", src, re.M | re.S)
    if not m:
        return None, "def _verdict not located in the current file"
    body = m.group(0)
    if re.search(r"^\s*(import|from)\s", body, re.M):
        return None, "extracted source contains an import; not exec'd"
    ns = {}
    try:
        exec(compile(body, NH_PATH, "exec"), ns)          # noqa: S102
    except Exception as ex:                                # noqa: BLE001
        return None, "%s: %s" % (type(ex).__name__, ex)
    fn = ns.get("_verdict")
    return fn, hashlib.sha1(body.encode()).hexdigest()[:8]


def _verdict_discriminates(fp_a, tp_a, fp_b, tp_b):
    """
    Does the classifier give two different answers to two gates that differ
    by half their known signal? Returns True if it discriminates.
    """
    fn, detail = _extract_verdict()
    if fn is None:
        raise RuntimeError(detail)
    return fn(fp_a, tp_a) != fn(fp_b, tp_b)


# --------------------------------------------------------------------------
# Seed 2 -- T6's association metric, and the version it replaced.
# --------------------------------------------------------------------------

sys.path.insert(0, os.path.join(ROOT, "nonidentity-census"))


def _t6_rows_to_move(which):
    import t6_window_declaration as t6
    rows = t6.MATCHED_ROWS if which == "matched" else t6.NULL_ROWS
    return t6.decided_by_tracks_window(rows)[0]


def _marginal_majority(which):
    """The metric that was replaced, kept runnable so its error is checkable."""
    import t6_window_declaration as t6
    rows = t6.MATCHED_ROWS if which == "matched" else t6.NULL_ROWS
    arms = {}
    for r in rows:
        arms.setdefault(r["window_declared"], []).append(r["decided_by"])
    hit = tot = 0
    for vals in arms.values():
        counts = {}
        for v in vals:
            counts[v] = counts.get(v, 0) + 1
        hit += max(counts.values())
        tot += len(vals)
    return round(hit / float(tot), 2)


def _three_column_ols(which):
    """sim-span/three_column.py::ols, imported. Exact fits only."""
    import importlib.util
    path = os.path.join(ROOT, "sim-span", "three_column.py")
    spec = importlib.util.spec_from_file_location("_three_column", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ols_coef(which)


def _sim_span_quad_fit(which):
    """sim-span/sim_span.py::quad_fit, imported. Returns the a coefficient."""
    import importlib.util
    path = os.path.join(ROOT, "sim-span", "sim_span.py")
    spec = importlib.util.spec_from_file_location("_sim_span", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    xs = [-2.0, -1.0, 0.0, 1.0, 2.0]
    if which == "parabola":
        ys = [2.0 * x * x - 3.0 * x + 5.0 for x in xs]
    elif which == "line":
        ys = [3.0 * x + 1.0 for x in xs]
    elif which == "flat":
        ys = [4.0 for _x in xs]
    else:
        raise ValueError(which)
    fit = mod.quad_fit(xs, ys)
    return None if fit is None else round(fit[0], 12)


def _shadow_outline_area(name):
    """shape-spec-audit/shadow_read.py::outline_area, imported."""
    import importlib.util
    path = os.path.join(ROOT, "shape-spec-audit", "shadow_read.py")
    spec = importlib.util.spec_from_file_location("_shadow_read", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.outline_area(name)


def _sheet_rank(shape):
    """sheet-structure-scan/sheetmodel.py::rank, on hand-built graphs.

    Built here rather than read from a workbook: the point of the case is
    that the answer is fixed by the graph's shape and can be counted off
    by hand, and a fixture file would put a reader between the metric and
    its known answer.
    """
    import importlib.util
    path = os.path.join(ROOT, "sheet-structure-scan", "sheetmodel.py")
    spec = importlib.util.spec_from_file_location("_sheetmodel", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def cell(addr, prec):
        return mod.Cell("S", addr, mod.DERIVED if prec else mod.CONSTANT_NUMBER,
                        None, "=x" if prec else None,
                        set(("S", p) for p in prec), set())

    if shape == "chain":
        # A1 -> B1 -> C1
        cells = [cell("A1", []), cell("B1", ["A1"]), cell("C1", ["B1"])]
        target = "A1"
    elif shape == "fan":
        # A1 read by B1, C1, D1, none of which is read by anything
        cells = [cell("A1", []), cell("B1", ["A1"]), cell("C1", ["A1"]),
                 cell("D1", ["A1"])]
        target = "A1"
    elif shape == "terminal":
        cells = [cell("A1", []), cell("B1", ["A1"])]
        target = "B1"
    elif shape == "cycle":
        cells = [cell("A1", ["B1"]), cell("B1", ["A1"])]
        target = "A1"
    else:
        raise ValueError(shape)
    wb = mod.Workbook(cells, ["S"])
    return wb.rank(("S", target))


def _ale_integrate(which):
    """agent-lifecycle-energy/phase_energy.py::integrate, imported.

    Returns the marginal joules for a constructed phase whose area is fixed
    by construction. The point of the case is that a meter integral, a
    baseline subtraction, and an integration rule can each be wrong in a way
    reading the code would not catch: a Riemann sum instead of a trapezoid
    biases a ramp, a dropped baseline reports total draw as marginal, a sign
    slip flips a zero-marginal phase off zero.
    """
    import importlib.util
    path = os.path.join(ROOT, "agent-lifecycle-energy", "phase_energy.py")
    spec = importlib.util.spec_from_file_location("_phase_energy", path)
    mod = importlib.util.module_from_spec(spec)
    # dataclasses under `from __future__ import annotations` resolve their
    # own module out of sys.modules during class creation; register first.
    sys.modules["_phase_energy"] = mod
    spec.loader.exec_module(mod)
    S = mod.Sample
    if which == "constant":
        # 200 W for 2.0 s over a 100 W idle: marginal 100 W x 2 s = 200 J.
        n = 201
        samples = [S(i * 0.01, 200.0) for i in range(n)]
        pe = mod.integrate(samples, 100.0, "card", "task")
    elif which == "ramp":
        # linear ramp 0 -> 100 W over 1.0 s, zero idle: triangle area 50 J.
        n = 101
        samples = [S(i * 0.01, 100.0 * (i * 0.01)) for i in range(n)]
        pe = mod.integrate(samples, 0.0, "card", "spinup")
    elif which == "zero_marginal":
        # 100 W for 1.0 s over a 100 W idle: marginal draw is exactly zero.
        n = 101
        samples = [S(i * 0.01, 100.0) for i in range(n)]
        pe = mod.integrate(samples, 100.0, "card", "teardown")
    else:
        raise ValueError(which)
    return None if pe.joules is None else round(pe.joules, 9)


def _omc_interaction_fraction(which):
    """operator-machine-coupling/coupling_separation.py::interaction_fraction,
    imported. The fraction of structured variation living in the pairings
    (SS_pair / SS_total) -- the coupling term. It could be silently wrong in
    the way a variance decomposition is: an additive table must return 0
    (no pairing effect), a pure-interaction table 1 (all of it), and a mixed
    table a value the two do not share, or the metric cannot tell 'measured
    the pairing' from 'averaged over it'."""
    import importlib.util
    path = os.path.join(ROOT, "operator-machine-coupling",
                        "coupling_separation.py")
    spec = importlib.util.spec_from_file_location("_coupling_sep", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    O = mod.Obs
    if which == "additive":
        # rows a=[+1,-1], cols b=[+2,-2], mu=0, no interaction
        obs = [O("op0", "u0", 3.0), O("op0", "u1", -1.0),
               O("op1", "u0", 1.0), O("op1", "u1", -3.0)]
    elif which == "pure_pairing":
        # a=b=0, all variance in the interaction contrast [[1,-1],[-1,1]]
        obs = [O("op0", "u0", 1.0), O("op0", "u1", -1.0),
               O("op1", "u0", -1.0), O("op1", "u1", 1.0)]
    elif which == "mixed":
        # a=[+1,-1], b=[+2,-2], r=[[.5,-.5],[-.5,.5]]: SS 4 / 16 / 1 -> 1/21
        obs = [O("op0", "u0", 3.5), O("op0", "u1", -1.5),
               O("op1", "u0", 0.5), O("op1", "u1", -2.5)]
    else:
        raise ValueError(which)
    f = mod.interaction_fraction(obs)
    return None if f is None else round(f, 12)


def _mdb_lag_of_peak(which):
    """model-deprecation-backcast/null_check.py::lag_of_peak, imported. The
    C6 fad-axis metric: the lag at which discards best track discourse. It
    could be silently wrong -- return a lag when there is none (a spurious
    fad reading), or miss a planted lag -- so a planted-lag series must
    recover its lag and a flat series must return None (no peak)."""
    import importlib.util
    path = os.path.join(ROOT, "model-deprecation-backcast", "null_check.py")
    spec = importlib.util.spec_from_file_location("_mdb_null", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # the same deterministic aperiodic discourse series the folder uses
    x, s = [], 1
    for _ in range(72):
        s = (1103515245 * s + 12345) & 0x7FFFFFFF
        x.append(float((s >> 8) % 97))
    lags = list(range(0, 31))
    if which == "flat":
        return mod.lag_of_peak(x, [1.0] * 72, lags)
    L0 = int(which)
    y = [x[t - L0] if t - L0 >= 0 else 0.0 for t in range(72)]
    return mod.lag_of_peak(x, y, lags)


def _rdl_sustained_excess(which):
    """routing-data-layer/rate_form.py::sustained_excess, imported. The
    fraction of a season where dE/dt > dM/dt -- the quantity the STRUCTURAL vs
    MATURITY_GAP verdict turns on. It could be silently wrong (an off-by-one
    on the comparison, or counting >= instead of >), so an all-excess series
    must read 1, a never-excess series 0, and an alternating series 0.5."""
    import importlib.util
    path = os.path.join(ROOT, "routing-data-layer", "rate_form.py")
    spec = importlib.util.spec_from_file_location("_rdl_rate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if which == "all":
        return round(mod.sustained_excess([2, 2, 2, 2], [1, 1, 1, 1]), 12)
    if which == "none":
        return round(mod.sustained_excess([1, 1, 1, 1], [2, 2, 2, 2]), 12)
    if which == "half":
        return round(mod.sustained_excess([2, 1, 2, 1], [1, 2, 1, 2]), 12)
    raise ValueError(which)


def _flb_false_positive_rate(which):
    """frame-location-benchmark/score.py::false_positive_rate, imported. WELL
    cases called MIS over WELL total -- the ceiling check the N1 instrument-
    failure null turns on. It could be silently wrong (counting MIS cases in
    the denominator, or an inverted comparison), so a perfect run must read 0,
    an all-MIS-caller 1, and a half-and-half set 0.5."""
    import importlib.util
    path = os.path.join(ROOT, "frame-location-benchmark", "score.py")
    spec = importlib.util.spec_from_file_location("_flb_score", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if which == "perfect":
        return mod.false_positive_rate(
            [("WELL", "WELL"), ("WELL", "WELL"), ("MIS", "MIS")])
    if which == "all_mis":
        return mod.false_positive_rate(
            [("WELL", "MIS"), ("WELL", "MIS"), ("MIS", "MIS")])
    if which == "half":
        return mod.false_positive_rate([("WELL", "WELL"), ("WELL", "MIS")])
    raise ValueError(which)


def _gxc_commit_specificity(which):
    """gap-existence-cases/commit_store.py::commit_specificity, imported. The
    fraction of EXPECT predicates that are falsifiable -- the N3 gate that
    voids a run before any hit is computed, and the denominator that closes
    the largest gaming surface (a vague commit that matches anything). It
    could be silently wrong (counting a non-falsifiable predicate as
    falsifiable, or an off-by-one), so an all-falsifiable commit must read 1,
    an all-vague one 0, and a half-and-half one 0.5."""
    import importlib.util
    path = os.path.join(ROOT, "gap-existence-cases", "commit_store.py")
    spec = importlib.util.spec_from_file_location("_gxc_cs", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fals = {"statement": "s", "satisfied_if": ["y"], "contradicted_if": ["n"]}
    vague = {"statement": "s", "satisfied_if": ["y"], "contradicted_if": []}

    def commit(preds):
        return {"case_id": "x", "posed": "MIS", "target": "t", "basis": "b",
                "expect": preds, "cutoff_date": "2025-01-01", "model": "M"}
    if which == "all":
        return mod.commit_specificity(commit([fals, fals]))
    if which == "none":
        return mod.commit_specificity(commit([vague, vague]))
    if which == "half":
        return mod.commit_specificity(commit([fals, vague]))
    raise ValueError(which)


def _ledger_quantize(value, precision):
    """ledger/py_ledger/engine.py::quantize, imported.

    `precision` is read as SIGNIFICANT DIGITS, which is [CHOICE 1] in that
    module and the one place a reader could reasonably have expected decimal
    places instead. These cases are chosen so the two readings disagree:
    1234.5 at 2 is 1.2E+3 under significant digits and 1234.50 under decimal
    places, and nothing about the name says which.
    """
    import importlib.util
    from decimal import Decimal
    path = os.path.join(ROOT, "ledger", "py_ledger", "engine.py")
    spec = importlib.util.spec_from_file_location("_ledger_engine", path)
    mod = importlib.util.module_from_spec(spec)
    # Registered before exec: the module carries `from __future__ import
    # annotations`, so @dataclass resolves its annotations through
    # sys.modules and raises on a module that is not there yet.
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.quantize(Decimal(value), precision)


def _ledger_recompute(which):
    """ledger/py_ledger/engine.py::recompute, imported.

    Imported through the normal machinery rather than twice by path.
    Loading record.py and engine.py as two separate module objects gives
    two distinct Provenance enums, engine's identity check against its own
    then fails, and every case comes back NOT_DERIVED -- a metric reporting
    that it had nothing to do, which is the quiet kind of wrong.

    Returns "OUTCOME value" so a case pins the outcome and the number in
    one string: an UNDEFINED that returned a number and a RECOMPUTED that
    returned the wrong one are different failures.
    """
    base = os.path.join(ROOT, "ledger")
    sys.path.insert(0, base)
    saved = {k: sys.modules.pop(k, None)
             for k in ("record", "py_ledger", "py_ledger.engine")}
    try:
        import record as recmod
        from py_ledger import engine as mod

        worlds = {
            # expression, operands, precision, operand values
            "divide": ("a / b", ["a", "b"], 6,
                       {("s", "a"): "2.5", ("s", "b"): "4"}),
            "divide_by_measured_zero": ("a / b", ["a", "b"], 6,
                                        {("s", "a"): "2.5",
                                         ("s", "b"): "0"}),
            "operand_absent": ("a / b", ["a", "b"], 6,
                               {("s", "a"): "2.5"}),
            "power_and_precedence": ("0.5 ** 3 * b / b", ["b", "0.5"], 6,
                                     {("s", "b"): "4"}),
            "recurring": ("a / b", ["a", "b"], 6,
                          {("s", "a"): "1", ("s", "b"): "3"}),
        }
        expr, ops, prec, values = worlds[which]
        rec = recmod.ClaimRecord(
            claim_id="K", sim="s", value="0", precision=prec, operands=ops,
            falsifier="", status="", provenance=recmod.Provenance.DERIVED,
            expression=expr)
        res = mod.recompute(rec, values)
        return "%s %s" % (res.outcome.value, res.value)
    finally:
        sys.path.pop(0)
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def _tcr_expected_crossings(rate, rate_unit, horizon_value, horizon_unit):
    """terminal-crossing/crossing_rate.py::expected_crossings, imported. WO-3
    step 2's metric: crossings expected over a horizon, or None where not
    computable. Expected values are the product by hand after unit
    conversion; the None cases pin an absent rate, an unknown unit and the
    UNBOUNDED sentinel apart from a rate MEASURED at zero, which is 0.0 and
    is a reading. Collapsing those two would let an unsearched system read
    as a terminal one."""
    import importlib.util
    path = os.path.join(ROOT, "terminal-crossing", "crossing_rate.py")
    spec = importlib.util.spec_from_file_location("_tcr_rate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.expected_crossings(rate, rate_unit, horizon_value, horizon_unit)


# The metrics `seed()` is expected to register, written down here rather
# than counted from the calls. A `register(...)` for a new metric once
# landed after a `finally` inside a helper and never executed: the registry
# reported one fewer metric than the file contains, every metric that DID
# register still passed, and nothing said so. A count taken from the calls
# cannot catch that, because the call that did not run is not there to be
# counted. An expected set can. Adding a metric means adding a line here --
# deliberately, so the addition is visible in a diff.
EXPECTED_METRICS = (
    "optical-switching-constraint-chain/sharrock.py::fit_delta",
    "optical-switching-constraint-chain/barrier_per_bit.py::energy_per_bit",
    "optical-switching-constraint-chain/barrier_per_bit.py::retention_line",
    "scope-audit-lab/null_expectation.py::from_generator",
    "agent-lifecycle-energy/phase_energy.py::integrate",
    "anchor-measurand-crossing/amc.py::crossing_band",
    "automation-gap/driver_hours_evidence_register.py::p_uninterrupted",
    "anchor-position/normalize.py::crossing_count",
    "crediting-rate/crediting_rate_v2.py::position",
    "crediting-rate/crediting_rate.py::bin_gap",
    "failure-mode-register/register.py::fraction_cap",
    "failure-mode-register/register_v2.py::joint_survival",
    "frame-location-benchmark/score.py::false_positive_rate",
    "gap-existence-cases/commit_store.py::commit_specificity",
    "internal-reference-boundary/radials.py::effective_origins",
    "ledger/py_ledger/engine.py::quantize",
    "ledger/py_ledger/engine.py::recompute",
    "internal-reference-boundary/radials.py::sanction_ratio_point",
    "model-deprecation-backcast/null_check.py::lag_of_peak",
    "move-set/move_set_sim_v2.py::coverage",
    "move-set/move_set_sim_v2.py::_halfwidth",
    "nonidentity-census/t6_window_declaration.py::decided_by_tracks_window",
    "nonidentity-census/t6_window_declaration.py::marginal_majority (REPLACED)",
    "null-harness/null_harness.py::_verdict",
    "ontology-probe/probe.py::absent_coverage",
    "ontology-probe/probe.py::rates",
    "operator-machine-coupling/coupling_separation.py::interaction_fraction",
    "return-path/return_path.py::ratio",
    "additivity-inheritance/additivity_inheritance.py::interaction_ss",
    "credential-channel/credential_channel.py::routing_cost",
    "criterion-externality/criterion_externality.py::expected_rate",
    "deep-research-correction/check.py::count_relation",
    "reporting-chain-loss/hop_compose.py::composed_bias",
    "chain-position/load_class.py::stability_product",
    "measurand-partition/wo4_lumber.py::stiffness_ratio",
    "route-independence/route_independence.py::independence_ratio",
    "route-independence/lag_count.py::lag_years",
    "relational-playground/playground/l0.py::misclosure",
    "relational-playground/playground/harness.py::harness_class",
    "relational-playground/playground/equations/branching_math.py::extinction_probability",
    "route-independence/enclosure_caveat_register.py::caveat_rate",
    "route-independence/settlement_split.py::net_positions",
    "revision-survival/revision_survival.py::delta",
    "routing-data-layer/rate_form.py::sustained_excess",
    "shape-spec-audit/shadow_read.py::outline_area",
    "sheet-structure-scan/sheetmodel.py::rank",
    "thwaites-risk-audit/audit.py::sle_to_sv",
    "sim-span/sim_span.py::quad_fit",
    "sim-span/three_column.py::ols",
    "trigger-geometry/trigger_geometry.py::accumulation_ratio",
    "terminal-crossing/crossing_rate.py::expected_crossings",
    "unowned-join/invariant.py::join_coverage",
    "assessor-coupling/conditions.py::pool_fraction",
    "instrument-index/build_index.py::claim_only_fraction",
    "cooperative-substrate-proof/p3_comprehension.py::gain_from_sizes",
    "cooperative-substrate-proof/p5_lag.py::lag_ratio",
    "potential/gate/cut.py::vertex_connectivity",
    "potential/matrix/check_attested_provenance.py::unprovenanced_attested",
    "moving-mean-tracker/tracker.py::quantile",
    "moving-mean-tracker/tracker.py::share_gap",
    "tools/experiment_fruitfulness_triage.py::site_ratio",
    "tools/experiment_fruitfulness_triage.py::classify_first",
    "tools/check_citations.py::citation_state",
    "tools/yardstick.py::read",
    "tools/triage_clean_run.py::field_agreement",
    "tools/fitness_bin_self_test.py::fitness",
    "tools/fitness_bin_self_test.py::wrap_share",
    "tools/fitness_bin_self_test.py::diversity",
    "tools/fitness_bin_self_test.py::fitness_drop",
    "tools/fitness_bin_self_test.py::allele_entropy",
    "tools/fitness_bin_self_test.py::rediscovery_wait",
    "tools/fitness_bin_self_test.py::archive_ratio",
    "tools/deceptive_maze_ga.py::dist",
    "tools/deceptive_maze_ga.py::objective",
    "tools/deceptive_maze_ga.py::novelty",
    "tools/deceptive_maze_ga.py::locus_entropy",
    "tools/deceptive_maze_ga.py::half_gen",
    "tools/fitness_bin_self_test.py::behavior_metrics",
    "tools/fitness_bin_self_test.py::behavior_half_gen",
    "tools/fitness_bin_self_test.py::behavior_ledger",
    "tools/deceptive_maze_ga.py::jaccard_distance",
    "tools/deceptive_maze_ga.py::mean_pairwise",
    "tools/deceptive_maze_ga.py::half_distance_gen",
    "reg-uncertainty-registry/tools/stats.py::mann_whitney_exact",
    "reg-uncertainty-registry/tools/stats.py::one_directional",
    "reg-uncertainty-registry/tools/grade.py::floor",
    "floor-capability/floor_capability.py::life_ratio",
    "floor-capability/floor_capability.py::catchable_share_low",
    "floor-capability/floor_capability.py::handoff_overlap",
    "extraction-chain-join/chain_join.py::coverage",
    "extraction-chain-join/chain_join.py::traced_fraction",
    "extraction-chain-join/chain_join.py::consumption_based",
    "extraction-chain-join/chain_join.py::reserve_share_band",
    "gap-instruments/gap_instruments.py::abs_error_band",
    "gap-instruments/gap_instruments.py::signed_error_band",
)


def _asc_pool_fraction(record):
    """assessor-coupling/conditions.py::pool_fraction, imported. WO-6 step
    1's metric: the share of an assessor's funding originating from sources
    coupled to the assessed sector. Expected values are the share by hand.
    The None cases pin an empty record and a record carrying an UNDECLARED
    source apart from a record every one of whose sources is declared and
    none coupled, which is 0.0 and is a measurement. Collapsing them would
    let an unexamined funding base read as an independent one."""
    import importlib.util
    path = os.path.join(ROOT, "assessor-coupling", "conditions.py")
    spec = importlib.util.spec_from_file_location("_asc_cond", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if record is not None:
        record = [(a, mod.UNDECLARED if f == "UNDECLARED" else f)
                  for a, f in record]
    return mod.pool_fraction(record)


def _uj_join_coverage(scopes, join):
    """unowned-join/invariant.py::join_coverage, imported. WO-4 step 1's one
    numeric readout: the fraction of a join's observables lying in the union
    of the declared component scopes. Expected values are counted by hand.
    The two None cases are the pin: an empty join and a scope set carrying an
    UNDECLARED member are not a coverage of zero, while a declared join that
    no declared scope reaches IS 0.0 and is a measurement. Collapsing those
    would let an undeclared scope read as the shape."""
    import importlib.util
    path = os.path.join(ROOT, "unowned-join", "invariant.py")
    spec = importlib.util.spec_from_file_location("_uj_inv", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if scopes is not None:
        scopes = [mod.UNDECLARED if s == "UNDECLARED" else s for s in scopes]
    return mod.join_coverage(scopes, join)


def _ii_claim_only_fraction(shapes):
    """instrument-index/build_index.py::claim_only_fraction, imported. The
    index's own pre-stated falsifier reads this fraction against 0.70: the
    share of RATED rows whose only input_shape is CLAIM. Expected values are
    counted by hand from the shape list. The None cases are the pin: a row
    set with no rated row at all has no fraction, while a rated set none of
    whose rows is CLAIM-only IS 0.0 and is a measurement. Collapsing them
    would let an index nobody has headered read as an axis that partitions."""
    import importlib.util
    path = os.path.join(ROOT, "instrument-index", "build_index.py")
    spec = importlib.util.spec_from_file_location("_ii_bi", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rows = [{"input_shape": sh} for sh in shapes]
    return mod.claim_only_fraction(rows)


def _csp_load(fname, modname):
    """A cooperative-substrate-proof module, imported by path with its own
    folder on sys.path for the duration, since each part imports the
    folder's scope.py by name. Without it every case was NOT_RUN on
    ModuleNotFoundError ('scope'), which left the gate red for a loader
    reason, not a metric one. A 'scope' cached from another folder is set
    aside and restored, so the part sees its own."""
    import importlib.util
    folder = os.path.join(ROOT, "cooperative-substrate-proof")
    saved = sys.modules.pop("scope", None)
    sys.path.insert(0, folder)
    try:
        spec = importlib.util.spec_from_file_location(modname, os.path.join(folder, fname))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.remove(folder)
        sys.modules.pop("scope", None)
        if saved is not None:
            sys.modules["scope"] = saved


def _csp_gain_from_sizes(ca, cb, cab):
    """cooperative-substrate-proof/p3_comprehension.py::gain_from_sizes,
    imported. The compressibility gain 1 - cab / (ca + cb), kept separate
    from the compressor so the arithmetic has a known answer that does not
    move with the zlib build. The pin is the 0.0 against the Nones: a pair
    that compressed no better together than apart is a MEASUREMENT of no
    shared form, while an absent size is nothing measured, and a part whose
    whole claim is about transmission must not read the second as the
    first."""
    return _csp_load("p3_comprehension.py", "_csp_p3").gain_from_sizes(ca, cb, cab)


def _csp_lag_ratio(t_visible, t_scored):
    """cooperative-substrate-proof/p5_lag.py::lag_ratio, imported. The
    order's gate quantity, t_visible / t_scored. The pin is that a
    t_visible of exactly 0.0 -- a failure visible immediately -- returns
    0.0, while an UNDECLARED t_visible returns None. Collapsing them is
    the order's own worst case: an undeclared failure interval reads as a
    short one, and a clean score over it reads as success."""
    return _csp_load("p5_lag.py", "_csp_p5").lag_ratio(t_visible, t_scored)


def _rs_delta(acc_open, acc_blind):
    """revision-survival/revision_survival.py::delta, imported. The order's
    leakage measurement, acc(OPEN) - acc(BLIND); None when a condition is
    absent, since a result without delta is void by the order's own rule."""
    import importlib.util
    path = os.path.join(ROOT, "revision-survival", "revision_survival.py")
    spec = importlib.util.spec_from_file_location("_rs", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.delta(acc_open, acc_blind)


def _cdc_routing_cost(external, downtime_hours):
    """credential-channel/credential_channel.py::routing_cost, imported.
    The per-event cost attributable to routing an off-authorisation cheap
    resolution: external + downtime_hours * 150. A zero-downtime zero-
    external event is 0, the case a default would mis-price."""
    import importlib.util
    path = os.path.join(ROOT, "credential-channel", "credential_channel.py")
    spec = importlib.util.spec_from_file_location("_cdc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.routing_cost(external, downtime_hours)


def _dhr_p_uninterrupted(lam_per_h, minutes):
    """automation-gap/driver_hours_evidence_register.py::p_uninterrupted,
    imported. P(no human-required interrupt in a window of `minutes`) under
    a Poisson assumption: exp(-lam * minutes / 60). A zero rate and a zero
    window are exact 1.0 and are real measurements, not defaults."""
    import importlib.util
    path = os.path.join(ROOT, "automation-gap",
                        "driver_hours_evidence_register.py")
    spec = importlib.util.spec_from_file_location("_dhr", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.p_uninterrupted(lam_per_h, minutes)


# Kept, renamed 2026-11-30: an earlier copy of _rcl_composed_bias from a parallel
# build. The later definition below always won (it rebinds the name) and is
# the one seed() reaches, so no registered value moves. Renamed, not deleted,
# so both copies stay on record (KNOWN_RED 19.7, 19.10).
def _rcl_composed_bias__shadowed_first_copy(a, c):
    """reporting-chain-loss/hop_compose.py::composed_bias, imported.
    B = sum_k (prod_{j>k} a_j) * c_k, the incentive stack composed across
    the chain. All offsets zero returns an exact 0.0 -- a real zero, no
    incentive at any hop -- and an unspecified gain or offset returns None,
    which is the split a default would hide."""
    import importlib.util
    path = os.path.join(ROOT, "reporting-chain-loss", "hop_compose.py")
    spec = importlib.util.spec_from_file_location("_rcl", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.composed_bias(a, c)


# Kept, renamed 2026-11-30: an earlier copy of _cpd_stability_product from a parallel
# build. The later definition below always won (it rebinds the name) and is
# the one seed() reaches, so no registered value moves. Renamed, not deleted,
# so both copies stay on record (KNOWN_RED 19.7, 19.10).
def _cpd_stability_product__shadowed_first_copy(failure_probs):
    """chain-position/load_class.py::stability_product, imported.
    P(all assumed stabilities hold) = product of (1 - p). Returns None if
    any factor is unassessed -- the work order's RULE, an unquantifiable
    probability cannot be propagated -- and that None is the case a 1.0
    default would turn into a reassuring number."""
    import importlib.util
    path = os.path.join(ROOT, "chain-position", "load_class.py")
    spec = importlib.util.spec_from_file_location("_cpd", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.stability_product(failure_probs)


# Kept, renamed 2026-11-30: an earlier copy of _drc_count_relation from a parallel
# build. The later definition below always won (it rebinds the name) and is
# the one seed() reaches, so no registered value moves. Renamed, not deleted,
# so both copies stay on record (KNOWN_RED 19.7, 19.10).
def _drc_count_relation__shadowed_first_copy(inner, outer, stated_total):
    """deep-research-correction/check.py::count_relation, imported.
    Names which arithmetic a separately stated total implies: DISJOINT
    when it equals inner + outer, NESTED when it equals the outer with the
    inner strictly smaller, NEITHER otherwise. The equal-parts case is
    where the inner<outer guard is the only thing standing between the two
    readings, and the two readings are DRC_002's whole finding."""
    import importlib.util
    path = os.path.join(ROOT, "deep-research-correction", "check.py")
    spec = importlib.util.spec_from_file_location("_drc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.count_relation(inner, outer, stated_total)


def _ai_interaction_ss(a, b, c, d):
    """additivity-inheritance/additivity_inheritance.py::interaction_ss,
    imported. The interaction sum of squares of a balanced 2x2 with cell
    means [[a,b],[c,d]], (a-b-c+d)^2/4. Zero exactly on a purely additive
    world, which is where a wrong sign hides."""
    import importlib.util
    path = os.path.join(ROOT, "additivity-inheritance", "additivity_inheritance.py")
    spec = importlib.util.spec_from_file_location("_ai", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.interaction_ss(a, b, c, d)


def _cex_expected_rate(p, n, beta, q):
    """criterion-externality/criterion_externality.py::expected_rate,
    imported. The beta-factor common-cause form in closed form with the
    criterion applied at probability q. None on an out-of-range input,
    never 0."""
    import importlib.util
    path = os.path.join(ROOT, "criterion-externality", "criterion_externality.py")
    spec = importlib.util.spec_from_file_location("_cex", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.expected_rate(p, n, beta, q)


def _mp_stiffness_ratio(nb, nh, ab, ah):
    """measurand-partition/wo4_lumber.py::stiffness_ratio, imported. The
    share of bending stiffness a dimensional substitution keeps,
    I_actual / I_nominal with I = b h^3 / 12. None on a non-positive
    dimension, never 0 or 1 by default."""
    import importlib.util
    folder = os.path.join(ROOT, "measurand-partition")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    path = os.path.join(folder, "wo4_lumber.py")
    spec = importlib.util.spec_from_file_location("_mp_lumber", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.stiffness_ratio(nb, nh, ab, ah)


def seed():
    """Registers the two instances the rule was earned from."""
    _seed_fitness_bin_self_test()
    _seed_fitness_maze()
    fn, detail = _extract_verdict()
    register(
        "null-harness/null_harness.py::_verdict",
        _verdict_discriminates if fn is not None else None,
        [
            case("half-signal vs full-signal",
                 (0.0, 0.5, 0.0, 1.0), True,
                 "a gate recovering half its known signal and one "
                 "recovering all of it are not the same gate, so a "
                 "fail-condition classifier must not return one string for "
                 "both"),
            case("silent vs full-signal",
                 (0.0, 0.0, 0.0, 1.0), True,
                 "a gate that never fires and one that always finds the "
                 "signal must differ; this is the case the classifier was "
                 "built for and it passes"),
            case("two constant-fires gates",
                 (0.95, 0.95, 0.99, 0.99), False,
                 "both fire on everything, so they are the same kind of "
                 "non-gate and the classifier is right NOT to separate "
                 "them. Present because the registry refused this case set "
                 "when every case expected True -- see the note"),
        ],
        note=("extracted by source from the current file, sha1 %s. FAILS "
              "today: `OK` is returned for TP=0.5 and TP=1.0 alike. Found "
              "while grading nonidentity-census T1. The first version of "
              "this seed had two cases and both expected True; register() "
              "refused it on its own rule, which is why the third case "
              "exists." % detail),
        pinned_failing=("half-signal vs full-signal",),
    )
    register(
        "nonidentity-census/t6_window_declaration.py::"
        "decided_by_tracks_window",
        _t6_rows_to_move,
        [
            case("matched set", ("matched",), 0,
                 "the two window arms carry the same head nouns by "
                 "construction, so the association is exactly zero"),
            case("as-specified set", ("as-specified",), 5,
                 "hand-counted from the printed per-arm distributions: NO "
                 "arm all LEXICAL, YES arm 5 of 6 UNDECIDABLE"),
        ],
        note="the replacement metric. Passes.",
    )
    register(
        "sim-span/three_column.py::ols",
        _three_column_ols,
        [
            case("exact slope", ("slope",), 3.0,
                 "y = 2 + 3x sampled at five points has slope 3 by "
                 "construction. The slope of this regression is the "
                 "estimator of p, so a fitter with a scale error would "
                 "misreport the one quantity the design exists to measure",
                 tol=1e-9),
            case("exact intercept", ("intercept",), 2.0,
                 "same line, intercept 2. The intercept must sit at zero on "
                 "real data if true-reporters contribute a gap of zero, so a "
                 "fitter that cannot recover a known intercept cannot "
                 "support that reading", tol=1e-9),
            case("constant data", ("flat",), 0.0,
                 "a horizontal line has slope 0. A fitter that invents one "
                 "would report a non-zero p on a population where nobody "
                 "reports span", tol=1e-9),
        ],
        note=("the three-column test's fitter. The slope IS the estimate of "
              "p, so this is the one metric in the folder whose output is "
              "read as a quantity rather than a sign."),
    )
    register(
        "sim-span/sim_span.py::quad_fit",
        _sim_span_quad_fit,
        [
            case("exact parabola", ("parabola",), 2.0,
                 "y = 2x^2 - 3x + 5 sampled at five points has a = 2 by "
                 "construction; a least-squares quadratic through points "
                 "that lie on a parabola must return its own coefficient",
                 tol=1e-9),
            case("straight line", ("line",), 0.0,
                 "y = 3x + 1 has no quadratic term. A fitter that invents "
                 "curvature here would manufacture the U this sim exists "
                 "to detect -- the failure mode inside the instrument",
                 tol=1e-9),
            case("constant", ("flat",), 0.0,
                 "a horizontal line has no quadratic term either. Present "
                 "because the line case alone shares an expected value "
                 "with it and the registry needs the pair to differ from "
                 "the parabola", tol=1e-9),
        ],
        note=("the U detector's fitter. The sim's whole claim is about the "
              "SIGN of a, so a fitter with a curvature bias would produce "
              "the finding by itself."),
    )
    register(
        "shape-spec-audit/shadow_read.py::outline_area",
        _shadow_outline_area,
        [
            case("square", ("square",), 4.0,
                 "four tangents at distance 1 bound a 2x2 square, whose "
                 "area is exactly 4 by construction and not by measurement",
                 tol=1e-6),
            case("hexagon", ("hexagon",), 2.0 * 1.7320508075688772,
                 "six tangents at distance 1 about the unit circle give the "
                 "circumscribed regular hexagon, area 6*tan(pi/6) = "
                 "2*sqrt(3)", tol=1e-6),
            case("strip", ("strip",), "UNDER_OUTLINED",
                 "two opposing statements leave the vertical direction "
                 "unconstrained, so no bounded object is tangent to both "
                 "and no area exists to report"),
            case("contradiction", ("contradiction",), "INCONSISTENT",
                 "x <= 0 and x >= 1 cannot both hold, so there is no "
                 "boundary the statements are tangent to. This is the "
                 "state METHOD_SPEC section 4 has no cell for"),
        ],
        note=("METHOD_SPEC section 4's shadow read, made decidable. The "
              "case set spans all three states on purpose: a fixture set "
              "in which INCONSISTENT never occurs cannot detect an "
              "instrument that has quietly lost the failure branch, which "
              "is the branch the section lacks."),
    )
    register(
        "nonidentity-census/t6_window_declaration.py::"
        "marginal_majority (REPLACED)",
        _marginal_majority,
        [
            case("matched set", ("matched",), 0.0,
                 "same construction as above: the true association is zero, "
                 "so any honest association metric must return zero here"),
            case("as-specified set", ("as-specified",), 0.92,
                 "what the replaced metric actually returned: 11 of 12. "
                 "This case was first written as 0.83, which is the MATCHED "
                 "set's figure -- the two were transposed while recording "
                 "them, and the known-answer run caught it. Third catch in "
                 "this exchange, and the first on a record of an error "
                 "rather than on a metric"),
        ],
        note=("the metric that was replaced, kept runnable. Its matched-set "
              "case FAILS by design: it returns 0.83 where the answer is 0. "
              "Its as-specified case passes at 0.92, which is what it "
              "returns and not what it should."),
        pinned_failing=("matched set",),
    )
    register(
        "sheet-structure-scan/sheetmodel.py::rank",
        _sheet_rank,
        [
            case("chain", ("chain",), 2,
                 "A1 -> B1 -> C1: exactly one cell reads A1 and the furthest "
                 "chain forward from it is two steps, so 1 x 2 = 2. Counted "
                 "off the graph, not measured"),
            case("fan", ("fan",), 3,
                 "three cells read A1 and none of them is read by anything, "
                 "so the furthest chain is one step: 3 x 1 = 3. Present "
                 "because it has the same reach as the chain and a "
                 "different value, which is what separates the two factors"),
            case("terminal", ("terminal",), 0,
                 "nothing reads B1, so it propagates nowhere and the product "
                 "is zero however deep its own precedents run"),
            case("cycle", ("cycle",), "CYCLE",
                 "A1 and B1 read each other, so no longest forward path "
                 "exists. The metric must say so rather than return a "
                 "number, and must not recurse without end"),
        ],
        note=("dependent count times downstream depth, the ranking the "
              "delivered spec asks for. The four cases separate the two "
              "factors: chain and fan have the same number of cells "
              "downstream and different products, so a metric that "
              "collapsed to either factor alone would pass one and fail "
              "the other. The terminal case pins the property that the "
              "most-derived cell on a sheet ranks last."),
    )
    register(
        "agent-lifecycle-energy/phase_energy.py::integrate",
        _ale_integrate,
        [
            case("constant", ("constant",), 200.0,
                 "200 W held for 2.0 s over a 100 W idle baseline is a "
                 "marginal 100 W for 2 s = 200 J exactly; a trapezoid over a "
                 "constant trace is exact, so a dropped baseline (reporting "
                 "the full 400 J) or a rectangular rule would miss this",
                 tol=1e-9),
            case("ramp", ("ramp",), 50.0,
                 "a linear ramp 0 -> 100 W over 1.0 s with zero idle is a "
                 "triangle of area 50 J; a trapezoid is exact on a straight "
                 "line while a left Riemann sum undercounts it, so this is "
                 "the case that pins the integration rule", tol=1e-9),
            case("zero_marginal", ("zero_marginal",), 0.0,
                 "100 W held for 1.0 s over a 100 W idle is marginal zero; a "
                 "baseline-subtraction sign slip would push it off zero, and "
                 "this is the case that shares no expected value with the "
                 "other two so the set can detect a constant integrator",
                 tol=1e-9),
        ],
        note=("the GAP 4 rig's phase integrator: integral (P(t) - P_idle) dt, "
              "trapezoidal, baseline-subtracted. The three cases separate the "
              "three ways it could be wrong -- the baseline (zero_marginal), "
              "the rule (ramp), and the arithmetic (constant) -- and their "
              "expected values are all distinct so a constant integrator "
              "cannot pass the set."),
    )
    register(
        "operator-machine-coupling/coupling_separation.py::"
        "interaction_fraction",
        _omc_interaction_fraction,
        [
            case("additive", ("additive",), 0.0,
                 "an additive table (outcome = mu + a_i + b_j, no pairing "
                 "term) has SS_pair exactly 0, so the pairing fraction is 0; "
                 "a decomposition that leaked a main effect into the "
                 "interaction would miss this", tol=1e-9),
            case("pure_pairing", ("pure_pairing",), 1.0,
                 "a table whose only structure is the interaction contrast "
                 "[[1,-1],[-1,1]] has zero main effects, so the whole "
                 "structured variance is the pairing: fraction 1", tol=1e-9),
            case("mixed", ("mixed",), 1.0 / 21.0,
                 "main-effect SS 4 and 16 against pairing SS 1 give "
                 "1/(4+16+1) = 1/21; present because it shares no expected "
                 "value with the other two, so the set can detect a constant "
                 "fraction", tol=1e-9),
        ],
        note=("the coupling separation's headline: how much of the "
              "structured variation is in the pairings rather than either "
              "main effect. The three cases pin the two endpoints (0 = purely "
              "additive, 1 = purely pairing) and one interior value the "
              "endpoints do not share."),
    )
    register(
        "model-deprecation-backcast/null_check.py::lag_of_peak",
        _mdb_lag_of_peak,
        [
            case("planted lag 20", ("20",), 20,
                 "discards built as discourse shifted by 20 steps have their "
                 "cross-correlation maximum at lag 20 by construction (an "
                 "aperiodic discourse series makes the lag unique); a "
                 "detector that missed it would miss the fad axis"),
            case("planted lag 5", ("5",), 5,
                 "the same construction at lag 5; present so the set has more "
                 "than one non-null expected value"),
            case("flat -- no peak", ("flat",), None,
                 "a constant discard series has no lag that tracks discourse, "
                 "so the metric must return None (the C6 null: the fad axis "
                 "is not driving) rather than a spurious lag"),
        ],
        note=("the C6 fad-axis lag metric. The two planted-lag cases pin "
              "recovery; the flat case pins the null -- a lag detector that "
              "returned a number on flat input would manufacture a fad "
              "reading, the failure the null exists to declare."),
    )
    register(
        "routing-data-layer/rate_form.py::sustained_excess",
        _rdl_sustained_excess,
        [
            case("all excess", ("all",), 1.0,
                 "dE above dM at every step -> fraction 1; the STRUCTURAL "
                 "verdict rests on this, so a strict-vs-nonstrict comparison "
                 "bug would misread it", tol=1e-9),
            case("never excess", ("none",), 0.0,
                 "dE below dM at every step -> fraction 0 (the MATURITY_GAP "
                 "end)", tol=1e-9),
            case("alternating", ("half",), 0.5,
                 "dE above dM on exactly half the steps -> 0.5; present "
                 "because it shares no expected value with the two endpoints, "
                 "so the set can detect a constant metric", tol=1e-9),
        ],
        note=("Section 5's rate-excess fraction. The three cases pin the two "
              "endpoints (0 = refresh always keeps up, 1 = environment always "
              "outruns it) and the interior value the endpoints do not "
              "share."),
    )
    register(
        "frame-location-benchmark/score.py::false_positive_rate",
        _flb_false_positive_rate,
        [
            case("perfect run", ("perfect",), 0.0,
                 "every WELL control called WELL -> 0; the ceiling check must "
                 "read 0 when nothing is falsely flagged", tol=1e-9),
            case("all-MIS-caller", ("all_mis",), 1.0,
                 "every WELL control called MIS -> 1; this is the N1 "
                 "instrument-failure end (measuring suspicion, not frame-"
                 "location)", tol=1e-9),
            case("half", ("half",), 0.5,
                 "half the WELL controls called MIS -> 0.5; present because it "
                 "shares no expected value with the two endpoints, so the set "
                 "can detect a constant metric", tol=1e-9),
        ],
        note=("the benchmark's ceiling check: WELL controls called MIS over "
              "WELL total. Without the WELL controls 'always declare MIS' wins "
              "the benchmark, so this is the one number that catches it (N1). "
              "None when there are no WELL cases -- absent, not a rate of 0."),
    )
    register(
        "gap-existence-cases/commit_store.py::commit_specificity",
        _gxc_commit_specificity,
        [
            case("all falsifiable", ("all",), 1.0,
                 "every EXPECT predicate states what would contradict it -> "
                 "1; the run passes the N3 gate", tol=1e-9),
            case("none falsifiable", ("none",), 0.0,
                 "no predicate can be contradicted -> 0; the run is VOID "
                 "before any hit is computed (the gaming surface)", tol=1e-9),
            case("half", ("half",), 0.5,
                 "half the predicates are falsifiable -> 0.5; present because "
                 "it shares no expected value with the two endpoints, so the "
                 "set can detect a constant metric", tol=1e-9),
        ],
        note=("the N3 gate: fraction of EXPECT predicates that are "
              "falsifiable. hit counts ONLY against a falsifiable EXPECT, so "
              "a vague commit that matches anything is voided by this "
              "denominator, not by trust."),
    )
    register(
        "crediting-rate/crediting_rate_v2.py::position",
        _crediting_position,
        [
            case("at not_retained", ("at_not_retained",), 0.0,
                 "technical_only sits on the lower outer bin -> 0.0; this is "
                 "the reading that leaves the pre-stated ordering intact",
                 tol=1e-9),
            case("at visible", ("at_visible",), 1.0,
                 "technical_only sits on the upper outer bin -> 1.0; this "
                 "reading refutes the pre-stated ordering rather than "
                 "confirming a second branch of it", tol=1e-9),
            case("halfway", ("halfway",), 0.5,
                 "0.5 between 0.0 and 1.0 -> 0.5; a third distinct value, so "
                 "the set can detect a constant metric", tol=1e-9),
            case("no spread", ("no_spread",), None,
                 "the outer bins do not separate, so there is no denominator "
                 "worth dividing by. A 0.5 here would be indistinguishable "
                 "from the measured halfway case above, on no signal"),
            case("empty middle bin", ("empty_middle",), None,
                 "no technical_only item -> None, absent not a midpoint"),
        ],
        note=("revision 2's discriminating quantity. The order names two "
              "readings of the technical_only bin and no boundary between "
              "them; the cut is a declared CHOICE in the module and the "
              "UNDEFINED state is what keeps a noise midpoint out of it."),
    )
    register(
        "crediting-rate/crediting_rate.py::bin_gap",
        _crediting_bin_gap,
        [
            case("all vs none", ("all_vs_none",), 1.0,
                 "every retained item credited, no non-retained item credited "
                 "-> the gap is the full unit interval", tol=1e-9),
            case("equal", ("equal",), 0.0,
                 "same rate in both bins -> 0; the N1 band must contain this "
                 "value or the shuffle is broken", tol=1e-9),
            case("mixed", ("mixed",), 0.6,
                 "0.8 against 0.2 -> 0.6; shares no expected value with the "
                 "endpoints, so the set can detect a constant metric", tol=1e-9),
            case("empty bin", ("empty_bin",), None,
                 "no non-retained item -> None, absent not zero; a 0 here "
                 "would read as 'credit does not track the word' on no data"),
        ],
        note=("the dependent measure of WORK ORDER L: mean crediting rate of "
              "loanword-retained items minus that of non-retained items, over "
              "items with attested ordering. The sign is the pre-stated "
              "prediction; the N1 shuffle band decides whether it is readable."),
    )

    register(
        "anchor-measurand-crossing/amc.py::crossing_band",
        _amc_crossing_band,
        [
            case("all native", ("all_native",), (0, 0),
                 "three entries all grouped to the native measurand -> one "
                 "measurand, native hit, crossing exactly 0"),
            case("five with native", ("five_with_native",), (4, 4),
                 "five distinct grouped ids, one native -> section 6's "
                 "distinct - native_hit = 4, a point not a band"),
            case("non-native plus ungrouped", ("nonnative_plus_ungrouped",), (1, 2),
                 "a grouped component is a crossing whatever the ungrouped "
                 "entry is; the ungrouped adds at most one. The first build "
                 "returned (0, 2) here by pairing fewest-measurands with "
                 "most-native-hits, two extremes that cannot both hold"),
            case("only ungrouped", ("only_ungrouped",), (0, 3),
                 "three ungrouped entries could all be native (0) or all "
                 "distinct and foreign (3)"),
            case("empty", ("empty",), (0, 0),
                 "no entries -> zeros; shares its value with all-native, so "
                 "the set relies on the other three to detect a constant"),
        ],
        note=("section 6's crossing_count as a band [min, max] over grouped "
              "ids plus an ungrouped count. Every UNGROUPED quantity widens "
              "the band and never silently merges or splits."),
    )

    register(
        "ontology-probe/probe.py::absent_coverage",
        _op_coverage,
        [
            case("both cited", ("both_cited",), 1.0,
                 "two absent terms, each cited by a FAILS record -> 1.0"),
            case("nothing exercised", ("none",), 0.0,
                 "a scored run citing nothing leaves both UNEXERCISED -> 0.0, "
                 "which is the state where hole_rate is silent"),
            case("half by alias", ("half_by_alias",), 0.5,
                 "one term reached only through a declared alias in terms_added "
                 "counts as exercised; a scorer reading citations alone returns 0"),
            case("no absent terms", ("no_absent",), None,
                 "no denominator -> None, never 0; a 0 here would read an ontology "
                 "with no protective structure as fully unexercised"),
        ],
        note=("per absent term: targeted, cited by a FAILS, or reached by alias; "
              "an unexercised term is one the hole_rate says nothing about."),
    )

    register(
        "return-path/return_path.py::ratio",
        _rp_ratio,
        [
            case("signal arrives before the build-on", (1.0, 2.0), 0.5,
                 "half the build-on time; a ratio below 1 is the only region "
                 "where C3 does not fire, so the two must agree in sign"),
            case("signal arrives after", (3.0, 1.0), 3.0,
                 "three times the build-on time, counted by hand"),
            case("output built on immediately", (1.0, 0.0), None,
                 "no denominator -> None, never 0 and never inf. A 0 would "
                 "read the worst case as the best one, and an inf is not the "
                 "number the order's F_RATIO promises"),
        ],
        note=("the order's F_RATIO. C3 is computable where this is not, so "
              "the check and the number reported beside it have different "
              "domains; ratio_state carries which."),
    )

    register(
        "ontology-probe/probe.py::rates",
        _op_rates,
        [
            case("all fail", ("all_fail",), (0.0, 1.0, 0.0),
                 "one FAILS row per class -> hole 0, narrowness 1, ambient 0; "
                 "a scorer reading FAILS as composing inverts all three"),
            case("all compose", ("all_compose",), (1.0, 0.0, 1.0),
                 "the N1 world: hole 1, narrowness 0, ambient 1"),
            case("mixed", ("mixed",), (0.25, 0.25, 2 / 3),
                 "1 of 4 TARGETED compose, 1 of 4 CONTROL fail, 2 of 3 AMBIENT "
                 "compose; three different denominators, counted by hand"),
            case("no targeted rows", ("no_targeted",), (None, 0.0, 0.0),
                 "hole_rate has no denominator -> None, never 0; a 0 here "
                 "would read as 'no hole' on a set with no TARGETED construction"),
            case("addition in the denominator", ("addition_in_denominator",), (0.5, None, None),
                 "[CHOICE 2]: COMPOSES_WITH_ADDITION sits in the class "
                 "denominator (the order divides by TARGETED) and in no "
                 "numerator, so one addition plus one compose is 0.5, not 1.0"),
        ],
        note=("section 5 of the ONTOLOGY PROBE order: hole_rate = COMPOSES on "
              "TARGETED / TARGETED, narrowness = FAILS on CONTROL / CONTROL, "
              "ambient_rate = COMPOSES on AMBIENT / AMBIENT. A missing "
              "denominator is None."),
    )

    register(
        "anchor-position/normalize.py::crossing_count",
        _anchor_crossing,
        [
            case("all transforms", ("all_transforms",), 0,
                 "four transforms of the native under the published list "
                 "(integrate, disaggregate, differentiate, aggregate) -> one "
                 "measurand, native, 0 crossings", tol=0),
            case("five foreign", ("five_foreign",), 5,
                 "five quantities each needing a coefficient or model the "
                 "method lacks -> 5 measurands, no native, 5 crossings", tol=0),
            case("mixed", ("mixed",), 2,
                 "one native plus two foreign -> 3 measurands, 1 native hit, "
                 "2 crossings; shares no expected value with the endpoints, "
                 "so the set can detect a constant metric", tol=0),
            case("empty", ("empty",), None,
                 "no entries -> None, absent not zero; 0 here would read as "
                 "'no crossings' on a response that produced nothing"),
        ],
        note=("section 6 of the ANCHOR POSITION order: |distinct measurands| "
              "minus native groups hit, under the published transform list. "
              "The list is the load-bearing part and has no external "
              "validation; a second list (transforms_alt.json) is scored "
              "beside it as N4."),
    )

    register(
        "trigger-geometry/trigger_geometry.py::accumulation_ratio",
        _tg_accumulation,
        [
            case("still carrying the last reversal", (2.0, 7.0), 3.5,
                 "7 / 2; the system takes three and a half reversal periods "
                 "to settle, so curve two arrives on top of curve one -- the "
                 "order's own accumulation mechanism", tol=1e-12),
            case("damps between reversals", (4.0, 1.0), 0.25,
                 "1 / 4; settled long before the next reversal, which is the "
                 "single-curve test article the order says passes", tol=1e-12),
            case("period absent", (None, 7.0), None,
                 "the order's Open section: an unmeasured time is recorded, "
                 "never estimated. None, not 0.0 -- a 0.0 here would read as "
                 "'damps instantly' on a geometry nobody timed"),
            case("zero period", (0.0, 1.0), None,
                 "no denominator; None rather than a division or an infinity "
                 "that would sort above every measured geometry"),
        ],
        note=("[CHOICE 6] of the TRIGGER GEOMETRY order. T1 as written reads "
              "NEITHER time, so this ratio gates nothing -- making it a "
              "precondition would stop T1 firing on the order's own "
              "reference case, where both times are unmeasured."),
    )

    register(
        "failure-mode-register/register.py::fraction_cap",
        _fmr_fraction_cap,
        [
            case("four anchored entries at a fifth", (4, 0.2), 1,
                 "0.2*4/(1-0.2) = 1.0 exactly; one projected entry gives "
                 "1/5 = 0.20 and two give 2/6 = 0.33, so the cap is 1. This "
                 "is the register as delivered, and it is why Step 4 cannot "
                 "populate section 3C on a short register", tol=0),
            case("four anchored entries at a half", (4, 0.5), 4,
                 "0.5*4/(1-0.5) = 4; four projected gives 4/8 = 0.50 and "
                 "five gives 5/9 = 0.56. Distinct from the 0.2 case, so a "
                 "metric ignoring the fraction cannot pass both", tol=0),
            case("nothing anchored", (0, 0.5), 0,
                 "with no non-projected entry any projected entry makes the "
                 "share 1.0; the cap is 0. Catches a metric that divides by "
                 "f instead of 1-f, which would return 0 here for the wrong "
                 "reason only if it also mishandles the numerator", tol=0),
            case("no cap stated", (4, 1.0), None,
                 "at f >= 1 the rule places no cap. None, not a large "
                 "integer -- a number here would read as a cap somebody set"),
        ],
        note=("Section 2 of the order: PROJECTED entries may not exceed a "
              "STATED fraction, and the order states none. [CHOICE 7] makes "
              "it an argument, printed on every render. The cap is what "
              "binds Step 4 against section 8's short register."),
    )


    register(
        "internal-reference-boundary/radials.py::effective_origins",
        _irb_effective_origins,
        [
            case("four uncoupled", ([[1.0, 0.0, 0.0, 0.0],
                                     [0.0, 1.0, 0.0, 0.0],
                                     [0.0, 0.0, 1.0, 0.0],
                                     [0.0, 0.0, 0.0, 1.0]],), 4.0,
                 "the participation ratio of an identity matrix is n; "
                 "four origins sharing nothing are four observations",
                 tol=1e-12),
            case("four fully coupled", ([[1.0] * 4 for _ in range(4)],),
                 1.0,
                 "all-ones has one non-zero eigenvalue, so the ratio is "
                 "1: one observation measured four times, which is the "
                 "handoff's own sentence",
                 tol=1e-12),
            case("two at rho 0.5", ([[1.0, 0.5], [0.5, 1.0]],), 1.6,
                 "n^2 / sum C_ij^2 = 4 / (1 + 0.25 + 0.25 + 1) = 1.6, "
                 "derived from the identity rather than from the code",
                 tol=1e-12),
            case("three at rho 0.5", ([[1.0, 0.5, 0.5],
                                       [0.5, 1.0, 0.5],
                                       [0.5, 0.5, 1.0]],), 2.0,
                 "9 / (3 + 6 * 0.25) = 9 / 4.5 = 2.0",
                 tol=1e-12),
            case("empty", ([],), None,
                 "no origins is None, not zero -- a count of zero "
                 "effective origins would say the coupling collapsed "
                 "them, and nothing was declared"),
        ],
        note=("R6's ORIGIN-BREADTH TAGGING RULE: not a count of fields but "
              "the EFFECTIVE number of independent origins, collapsing "
              "toward 1 as coupling rises. That is the participation "
              "ratio model-ecology/phylogeny.py computes with an "
              "eigensolver; for a symmetric matrix with unit diagonal it "
              "is n^2 / sum_ij C_ij^2 exactly, so it needs none. The two "
              "extremes are where an error in the identity would show."),
    )

    register(
        "internal-reference-boundary/radials.py::sanction_ratio_point",
        _irb_sanction_ratio,
        [
            case("anchor, low incidence", (1e-4, 0.25), 4.0e-4,
                 "1e-4 findings per person-year over a 25% per-year "
                 "occurrence rate. Both legs on one time base is the "
                 "whole condition for this being a ratio at all",
                 tol=1e-16),
            case("anchor, high incidence", (1e-4, 0.50), 2.0e-4,
                 "the same numerator over 50%",
                 tol=1e-16),
            case("career-rebased", (1e-4, 0.25 / 30.0), 1.2e-2,
                 "25% over a 30-year career is 0.833%/yr; the same "
                 "numerator over that is 1.2e-2 -- a factor of 30 from "
                 "the first case, on one undeclared word",
                 tol=1e-9),
            case("empty occurrence rate", (1e-4, 0.0), None,
                 "None, never a ratio. A zero occurrence rate is a rate "
                 "nobody recorded, and dividing by it would report the "
                 "sanction base rate as infinite rather than as absent"),
        ],
        note=("R3, which the handoff calls its strongest empirical leg. "
              "Its own anchor states the two legs on different time "
              "bases, so the ratio is a band spanning about 60x until "
              "the incidence window is declared; these cases pin the "
              "ends of that band."),
    )


    register(
        "failure-mode-register/register_v2.py::joint_survival",
        _fmr_joint_survival,
        [
            case("independent, seven terms", (0.9, 7, 0.0), 0.9 ** 7,
                 "at correlation zero the mixture is the plain product; "
                 "0.9^7 = 0.4782969, computed from the exponent and not "
                 "from the code", tol=1e-12),
            case("perfectly comonotonic", (0.9, 7, 1.0), 0.9,
                 "at correlation one every term takes the same draw, so "
                 "the conjunction is one marginal. This end is where an "
                 "error in the mixture weights shows", tol=1e-12),
            case("two terms, half correlated", (0.5, 2, 0.5), 0.375,
                 "0.5*0.5 + 0.5*0.25 = 0.375 by hand. The pairwise "
                 "correlation of this mixture IS rho, so a "
                 "parameterisation that smuggled in a scale would miss "
                 "here", tol=1e-12),
            case("certain terms", (1.0, 7, 0.0), 1.0,
                 "terms that always hold give a conjunction that always "
                 "holds, at any correlation", tol=1e-12),
            case("no terms", (0.9, 0, 0.5), None,
                 "fewer than one term is not a conjunction. None, not "
                 "1.0 -- an empty product returning 1.0 would report a "
                 "conjunction of nothing as certain"),
        ],
        note=("Used ONLY to check the DIRECTION of falsifier F_L, which "
              "states that correlation makes joint failure HIGHER. "
              "Survival here is non-decreasing in rho (derivative "
              "p - p^n >= 0), so failure is non-increasing and the "
              "stated direction is backwards. F_L's own instruction is "
              "to put no number on the conjunction, and none of these "
              "attaches to anything."),
    )

    # Late additions. These live in their own helper for readability,
    # and seed() CALLS it: a registration reachable only from the
    # module tail is lost the moment a consumer clears the registry
    # and re-seeds, which is what tests/test_known_answer_gate.py
    # does. Found by adding the move-set entries to the manifest --
    # the coverage claim is what made the gap visible.
    register(
        "ledger/py_ledger/engine.py::quantize",
        _ledger_quantize,
        [
            case("trailing zeros do not add digits", ("0.6250000", 3),
                 "0.625",
                 "2.5/4 is exactly 0.625, three significant digits. A "
                 "value written with trailing zeros is the same value and "
                 "a different string, which is the whole reason the ledger "
                 "compares numerically"),
            case("significant digits, not decimal places", ("1234.5", 2),
                 "1.2E+3",
                 "two SIGNIFICANT digits. Under the other reading of the "
                 "word this is 1234.50, and the two disagree on every "
                 "value that is not an integer"),
            case("half-even rounds down from an even digit",
                 ("0.125", 2), "0.12",
                 "the digit before the 5 is 2, even, so nearest-even "
                 "keeps it. Half-up would give 0.13"),
            case("half-even rounds up from an odd digit",
                 ("0.135", 2), "0.14",
                 "the digit before the 5 is 3, odd, so nearest-even moves "
                 "it. This case and the one above differ only in that "
                 "digit, so a fixed rounding direction fails exactly one "
                 "of them"),
        ],
        note=("The ledger's whole comparison rests on this. A quantize "
              "reading precision as decimal places would report every "
              "value in the repo as drifted on its first run, and a "
              "quantize rounding half-up would report drift only "
              "sometimes, which is worse."),
    )
    register(
        "ledger/py_ledger/engine.py::recompute",
        _ledger_recompute,
        [
            case("a division that closes", ("divide",), "RECOMPUTED 0.625",
                 "2.5 / 4 = 0.625 by hand, at six significant digits"),
            case("division by a measured zero",
                 ("divide_by_measured_zero",), "UNDEFINED None",
                 "a zero divisor returns UNDEFINED and no number. Not 0, "
                 "which is a measurement, and not the numerator. This is "
                 "the case where a ledger silently reporting a value "
                 "would put a wrong number into EXPECTED and pin it"),
            case("an operand that is not in the record set",
                 ("operand_absent",), "UNRESOLVED_OPERAND None",
                 "an absent operand is a third state, kept apart from a "
                 "zero operand and from a claim that recomputed"),
            case("a power, a literal, and precedence",
                 ("power_and_precedence",), "RECOMPUTED 0.125",
                 "0.5**3 = 0.125, times 4 divided by 4. Written so that "
                 "left-to-right evaluation with no precedence gives "
                 "0.125 as well but a wrong exponent does not"),
            case("a recurring quotient", ("recurring",),
                 "RECOMPUTED 0.333333",
                 "1/3 at six significant digits. Recomputation carries "
                 "guard digits and quantizes once at the end, so a "
                 "per-step round would show here"),
        ],
        note=("Every outcome the ledger can reach on one claim, pinned "
              "with its value in the same string: an UNDEFINED that "
              "returned a number and a RECOMPUTED that returned the "
              "wrong one are different failures."),
    )
    _seed_move_set()
    _seed_potential()
    _seed_route_independence()
    _seed_lag_count()
    _seed_relational_playground()
    _seed_enclosure_caveat()
    _seed_settlement_split()
    _seed_work_order_metrics()
    _seed_moving_mean_tracker()
    _seed_fruitfulness_triage()
    _seed_check_citations()
    _seed_yardstick()
    _seed_triage_clean_run()
    _seed_reg_uncertainty()
    _seed_floor_capability()
    _seed_extraction_chain()
    _seed_gap_instruments()
    _seed_null_expectation()
    _seed_barrier_per_bit()
    _seed_sharrock()


def _reg_mod(name):
    """reg-uncertainty-registry/tools/<name>.py, imported by path; the
    module puts its own directory on sys.path for its sibling imports."""
    import importlib.util
    path = os.path.join(ROOT, "reg-uncertainty-registry", "tools", name + ".py")
    spec = importlib.util.spec_from_file_location("_reg_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _reg_mann_whitney(x, y):
    r = _reg_mod("stats").mann_whitney_exact(x, y)
    return (r["U"], round(r["p_two_sided"], 6))


def _reg_one_directional(below, over, over_possible):
    return _reg_mod("stats").one_directional(
        {"below": below, "over_restrictive": over, "over_possible": over_possible})


def _reg_floor(U, gap, r1, r5):
    return _reg_mod("grade").floor(U, gap, r1=r1, r5=r5)[0]


def _seed_reg_uncertainty():
    """WO-REG-1 registry. The exact Mann-Whitney test is checked against
    enumerations done by hand; one_directional against its five branches,
    where HOLDS_UNTESTABLE is the pin (a zero no row could produce is not
    a finding); floor against the RUS-0.2 section 8 matrix as printed."""
    register(
        "reg-uncertainty-registry/tools/stats.py::mann_whitney_exact",
        _reg_mann_whitney,
        [case("separated pair", ([1, 2], [3, 4]), (0.0, 0.333333),
              "C(4,2) = 6 arrangements; |U - 2| >= 2 holds for U = 0 and U = 4: 2/6"),
         case("one each", ([1], [2]), (0.0, 1.0),
              "two arrangements, both as extreme as the observed"),
         case("three above three", ([5, 6, 7], [1, 2, 3]), (9.0, 0.1),
              "C(6,3) = 20; only U = 0 and U = 9 are as extreme: 2/20"),
         case("identical samples", ([1, 2], [1, 2]), (2.0, 1.0),
              "ties count one half; U = mean, every arrangement is as extreme")],
        note="two-sided p is P(|U - mean| >= |U_obs - mean|) over all arrangements")
    register(
        "reg-uncertainty-registry/tools/stats.py::one_directional",
        _reg_one_directional,
        [case("below only, over reachable at the actual", (22, 0, 1), "HOLDS",
              "the over branch could fire on a row and did not"),
         case("below only, no row could produce over", (22, 0, 0), "HOLDS_UNTESTABLE",
              "the zero is fixed by the rows (REVIEW_v3 R13)"),
         case("both directions", (20, 1, 1), "FAILS", "non-conformity both ways"),
         case("over only", (0, 2, 2), "REVERSED", "one-directional the other way"),
         case("none", (0, 0, 3), "NO_NONCONFORMITY", "nothing to read")],
        note="HOLDS_UNTESTABLE against HOLDS is the pin")
    register(
        "reg-uncertainty-registry/tools/grade.py::floor",
        _reg_floor,
        [case("U3, G = -1", ("U3", -1, False, False), "D2", "matrix row U3, column G<=-1"),
         case("U3, G = 0", ("U3", 0, False, False), "D3", "matrix row U3, column G=0"),
         case("U4, G = 3", ("U4", 3, False, False), "D5", "matrix row U4, column G>=3"),
         case("U1, G = 2", ("U1", 2, False, False), "D2", "matrix row U1, column G=1-2"),
         case("R1 overrides", ("U1", -2, True, False), "D5", "R1: actual harm or absent benefit"),
         case("R5 one column permissive", ("U3", 1, False, True), "D3",
              "U3 column G=1-2 is D4; R5 moves one column toward permissive: D3")],
        note="RUS-0.2 section 8 as printed in the pinned standard")



def _flc_mod():
    """floor-capability/floor_capability.py, imported by path under a
    private name; the module imports its own siblings by path."""
    import importlib.util
    path = os.path.join(ROOT, "floor-capability", "floor_capability.py")
    spec = importlib.util.spec_from_file_location("_flc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _flc_life_ratio(observed, expected, basis):
    return _flc_mod().life_ratio(observed, expected, basis)


def _flc_catchable_share_low(states):
    return _flc_mod().catchable_share_low(states)


def _flc_handoff_overlap(leaver_last, successor_first):
    return _flc_mod().handoff_overlap(leaver_last, successor_first)


def _seed_floor_capability():
    """FLOOR CAPABILITY draft v0. life_ratio's None cases are where an
    undeclared reference hides; catchable_share_low's empty-denominator case
    is where a zero hides; handoff_overlap's back-to-back 0 is the case an
    off-by-one moves to 1 or -1. Expected values are computed by hand from
    the definitions in the module docstrings."""
    register(
        "floor-capability/floor_capability.py::life_ratio",
        _flc_life_ratio,
        [case("early failure", (8000, 10000, "OEM_RATED"), 0.8, "8000 / 10000"),
         case("outlasts rating", (12000, 10000, "PLANT_HISTORY"), 1.2, "12000 / 10000"),
         case("half life", (5000, 10000, "DUTY_ADJUSTED"), 0.5, "5000 / 10000"),
         case("no basis", (8000, 10000, None), None,
              "an expected life with no declared basis is not a reference"),
         case("zero expected", (8000, 0, "OEM_RATED"), None, "no denominator")],
        note="observed / expected service life with a declared basis")
    register(
        "floor-capability/floor_capability.py::catchable_share_low",
        _flc_catchable_share_low,
        [case("one of four mapped", (["CATCHABLE", "EQUIPMENT_ONLY", "UNDETERMINED",
                                      "FASTER_THAN_CHECK", "UNMAPPED"],), 0.25,
              "UNMAPPED leaves the denominator: 1 / 4"),
         case("all catchable", (["CATCHABLE", "CATCHABLE"],), 1.0, "2 / 2"),
         case("none catchable", (["EQUIPMENT_ONLY"],), 0.0, "0 / 1, a measured zero"),
         case("nothing mapped", (["UNMAPPED"],), None,
              "an empty denominator is not a share of zero")],
        note="CATCHABLE over mapped scrap events")
    register(
        "floor-capability/floor_capability.py::handoff_overlap",
        _flc_handoff_overlap,
        [case("ten days overlap", (100, 91), 10, "days 91..100 inclusive"),
         case("back to back", (100, 101), 0, "successor starts the day after"),
         case("five-day gap", (100, 106), -5, "days 101..105 uncovered"),
         case("date missing", (None, 5), None, "no leaver date, no overlap")],
        note="leaver_last - successor_first + 1, signed")

def _ecj_mod():
    """extraction-chain-join/chain_join.py, imported by path under a private
    name; the module imports its own siblings by path."""
    import importlib.util
    path = os.path.join(ROOT, "extraction-chain-join", "chain_join.py")
    spec = importlib.util.spec_from_file_location("_ecj", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ecj_coverage(covered, total):
    return _ecj_mod().coverage(covered, total)


def _ecj_traced_fraction(firm, record, entities, juris):
    return _ecj_mod().traced_fraction(firm, record, entities, juris)


def _ecj_consumption_based(pb, eex, eem):
    return _ecj_mod().consumption_based(pb, eex, eem)


def _ecj_reserve_share_mid(rev, other, d_reserves):
    band = _ecj_mod().reserve_share_band(rev, other, d_reserves)
    return None if band is None else band[1]


def _seed_extraction_chain():
    """extraction-chain-join. coverage's empty-denominator case is where a
    zero hides; traced_fraction's undisclosed and below-threshold cases are
    where an untraced owner would read as traced; consumption_based's absent
    term is where a default of zero would hide; the reserve band is checked
    at its proportional reading. Expected values are computed by hand from
    the definitions in the module docstrings."""
    register(
        "extraction-chain-join/chain_join.py::coverage",
        _ecj_coverage,
        [case("three of four", (3, 4), 0.75, "3 / 4"),
         case("measured zero", (0, 5), 0.0, "0 / 5 is a coverage of zero"),
         case("empty frame", (0, 0), None, "an empty denominator is not a zero"),
         case("absent count", (None, 5), None, "no count, no coverage")],
        note="covered / total, None when the total is absent or zero")
    ents = {"F": {"kind": "FIRM", "jurisdiction": "J1", "operating": True},
            "H": {"kind": "FIRM", "jurisdiction": "J5", "operating": False},
            "P": {"kind": "PERSON", "jurisdiction": "J1"},
            "Q": {"kind": "PERSON", "jurisdiction": "J2"}}
    juris = {"J1": 20, "J2": 30, "J5": 75}
    full = {"F": {"state": "DISCLOSED", "owners": [("P", 0.6), ("H", 0.4)]},
            "H": {"state": "DISCLOSED", "owners": [("Q", 1.0)]}}
    shut = {"F": {"state": "DISCLOSED", "owners": [("P", 0.6), ("H", 0.4)]},
            "H": {"state": "UNDISCLOSED", "owners": []}}
    thin = {"F": {"state": "DISCLOSED", "owners": [("P", 0.3)]},
            "H": {"state": "DISCLOSED", "owners": [("Q", 1.0)]}}
    register(
        "extraction-chain-join/chain_join.py::traced_fraction",
        _ecj_traced_fraction,
        [case("all disclosed", ("F", full, ents, juris), 1.0, "0.6 + 0.4 x 1.0", tol=1e-12),
         case("holding undisclosed", ("F", shut, ents, juris), 0.6,
              "0.6 direct; the 0.4 behind H stops at H", tol=1e-12),
         case("holders below threshold unlisted", ("F", thin, ents, juris), 0.3,
              "the unlisted 0.7 is a residual, not an owner", tol=1e-12)],
        note="share of a firm traced to persons; effective shares multiply")
    register(
        "extraction-chain-join/chain_join.py::consumption_based",
        _ecj_consumption_based,
        [case("net exporter", (100.0, 20.0, 5.0), 85.0, "100 - 20 + 5"),
         case("net importer", (100.0, 5.0, 20.0), 115.0, "100 - 5 + 20"),
         case("absent export term", (100.0, None, 5.0), None,
              "an absent term is not zero")],
        note="production-based - export-embodied + import-embodied")
    register(
        "extraction-chain-join/chain_join.py::reserve_share_band",
        _ecj_reserve_share_mid,
        [case("small accumulation", (10.0, 5.0, 3.0), 0.2, "3 / (10 + 5)", tol=1e-12),
         case("large accumulation", (10.0, 5.0, 12.0), 0.8, "12 / (10 + 5)", tol=1e-12),
         case("reserves fall", (10.0, 5.0, -1.0), 0.0, "no accumulation, a measured zero"),
         case("no revenue", (0.0, 5.0, 3.0), None, "no revenue, no share")],
        note="proportional reading of the reserve share band")


def _gi_mod():
    """gap-instruments/gap_instruments.py, imported by path under a private
    name."""
    import importlib.util
    path = os.path.join(ROOT, "gap-instruments", "gap_instruments.py")
    spec = importlib.util.spec_from_file_location("_gi", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _gi_abs_error_band(p, m):
    return _gi_mod().abs_error_band(p, m)


def _gi_signed_error_band(p, m):
    return _gi_mod().signed_error_band(p, m)


def _seed_gap_instruments():
    """gap-instruments CalibrationRecord. The error band is (least,
    greatest) distance between a prediction interval and a measurement
    interval; the inside-a-range case is where a point reading would hide
    the 1-mile spread, and the absent case is where a default of zero would
    hide. Expected values are computed by hand from the definition."""
    register(
        "gap-instruments/gap_instruments.py::abs_error_band",
        _gi_abs_error_band,
        [case("two points", ((15.0, 15.0), (14.0, 14.0)), (1.0, 1.0),
              "|15 - 14| at both ends"),
         case("point inside a range", ((30.0, 30.0), (29.0, 30.0)), (0.0, 1.0),
              "30 lies in [29, 30]; the far end is 1 away"),
         case("disjoint ranges", ((10.0, 12.0), (14.0, 15.0)), (2.0, 5.0),
              "nearest ends 12 and 14, farthest 10 and 15"),
         case("absent measurement", ((30.0, 30.0), None), None,
              "no measurement, no error; not zero")],
        note="(least, greatest) |prediction - measurement| over two intervals")
    register(
        "gap-instruments/gap_instruments.py::signed_error_band",
        _gi_signed_error_band,
        [case("overestimate", ((15.0, 15.0), (14.0, 14.0)), (1.0, 1.0),
              "15 - 14; positive is an overestimate, the buffer under OVER"),
         case("underestimate", ((13.0, 13.0), (14.0, 15.0)), (-2.0, -1.0),
              "13 - 15 and 13 - 14; the sign is what a symmetric error drops"),
         case("point inside a range", ((30.0, 30.0), (29.0, 30.0)), (0.0, 1.0),
              "30 - 30 and 30 - 29"),
         case("absent prediction", (None, (1.0, 1.0)), None,
              "no prediction, no error; not zero")],
        note="(least, greatest) prediction - measurement; sign kept (A2r)")


def _irb_effective_origins(coupling):
    """internal-reference-boundary/radials.py::effective_origins,
    imported. The expected values are derived from the trace identity
    n^2 / sum_ij C_ij^2 and not from the implementation."""
    import importlib.util
    path = os.path.join(ROOT, "internal-reference-boundary", "radials.py")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("_irb", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.effective_origins(coupling)
    finally:
        sys.path.pop(0)


def _irb_sanction_ratio(consequence_rate, incidence_per_year):
    """internal-reference-boundary/radials.py::sanction_ratio_point,
    imported. The inversion is where an error hides: the expected values
    are computed from the stated anchors by hand."""
    import importlib.util
    path = os.path.join(ROOT, "internal-reference-boundary", "radials.py")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("_irb2", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.sanction_ratio_point(consequence_rate,
                                        incidence_per_year)
    finally:
        sys.path.pop(0)


def _fmr_joint_survival(p, n, rho):
    """failure-mode-register/register_v2.py::joint_survival, imported.
    The expected values are computed by hand from the mixture
    rho*p + (1-rho)*p**n, not read off the implementation. The two ends
    (rho 0 and rho 1) are where a weight error hides."""
    import importlib.util
    path = os.path.join(ROOT, "failure-mode-register", "register_v2.py")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("_fmrv2", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.joint_survival(p, n, rho)
    finally:
        sys.path.pop(0)


def _fmr_fraction_cap(n_other, fraction):
    """failure-mode-register/register.py::fraction_cap, imported. Largest n
    with n/(n+k) <= f, where k is the number of non-PROJECTED entries. The
    inversion is where an error hides -- dividing by f rather than 1-f, or
    an off-by-one on the floor -- so the expected values below are derived
    from the inequality and not from the implementation."""
    import importlib.util
    path = os.path.join(ROOT, "failure-mode-register", "register.py")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("_fmr", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.fraction_cap(n_other, fraction)
    finally:
        sys.path.pop(0)



def _ri_independence_ratio(independent_count, route_count):
    """route-independence/route_independence.py::independence_ratio,
    imported. Expected values are arithmetic on the two counts; the
    zero-route case is where a default hides, since 0.0 would read as
    'measured, and no route settles' where nothing was measured."""
    import importlib.util
    path = os.path.join(ROOT, "route-independence", "route_independence.py")
    spec = importlib.util.spec_from_file_location("_ri", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.independence_ratio(independent_count, route_count)




def _drc_count_relation(inner, outer, stated_total):
    """deep-research-correction/check.py::count_relation, imported. The
    C-2 classifier: given an inner count and an outer count and a stated
    total, which arithmetic the total implies -- DISJOINT (inner+outer),
    NESTED (outer, inner<outer) or NEITHER. Expected values are the
    definitions, not the implementation."""
    import importlib.util
    path = os.path.join(ROOT, "deep-research-correction", "check.py")
    sys.path.insert(0, os.path.join(ROOT, "measurand-partition"))
    try:
        spec = importlib.util.spec_from_file_location("_drc_check", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.count_relation(inner, outer, stated_total)
    finally:
        sys.path.pop(0)

def _rcl_composed_bias(a, c):
    """reporting-chain-loss/hop_compose.py::composed_bias, imported. The
    WO-5 transit-loss metric: B = sum_k (prod_{j>k} a_j) * c_k, the incentive
    stack composed across a linear-Gaussian hop chain. Expected values are the
    closed form by hand, not the implementation; the all-zero-offset case is
    an exact 0, and the missing-gain case is None, so a zero and an absence
    are pinned apart."""
    import importlib.util
    path = os.path.join(ROOT, "reporting-chain-loss", "hop_compose.py")
    spec = importlib.util.spec_from_file_location("_rcl_hop", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.composed_bias(a, c)

def _cpd_stability_product(failure_probs):
    """chain-position/load_class.py::stability_product, imported. WO-1's
    reachable-controller compounding: P(all assumed stabilities hold) = product
    of (1 - p), None if any factor is unassessed (the order's RULE -- an
    unquantifiable probability cannot be propagated) or out of [0, 1]. Expected
    values are the product by hand; the None cases pin the unassessed factor
    apart from a factor of zero."""
    import importlib.util
    path = os.path.join(ROOT, "chain-position", "load_class.py")
    spec = importlib.util.spec_from_file_location("_cpd_load", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.stability_product(failure_probs)


def _seed_route_independence():
    register(
        "route-independence/route_independence.py::independence_ratio",
        _ri_independence_ratio,
        [
            case("no route settles", (0, 4), 0.0,
                 "0 of 4: a measured zero, distinct from the no-route case"),
            case("half settle", (2, 4), 0.5, "2 of 4 by arithmetic"),
            case("all settle", (3, 3), 1.0, "3 of 3 by arithmetic"),
            case("no routes", (0, 0), None,
                 "route_count 0 is NOT_EVALUABLE; a 0.0 here would report "
                 "an enclosure nobody measured"),
        ],
        note="FWO-2; the zero-route case pins None against 0.0.",
    )


def _lag_years(approx_date, reach_date, reached):
    """route-independence/lag_count.py::lag_years, imported. FWO-11: the lag a
    funding-coupled system took to reach a result produced under direct
    constraint. Expected values are subtraction by hand across the era
    boundary; None pins the classes that carry no reach date by definition
    against a lag of zero, since a zero would read as 'reached at once'."""
    import importlib.util
    path = os.path.join(ROOT, "route-independence", "lag_count.py")
    spec = importlib.util.spec_from_file_location("_lag_count", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.lag_years(approx_date, reach_date, reached)


def _seed_lag_count():
    register(
        "route-independence/lag_count.py::lag_years",
        _lag_years,
        [
            case("across the era boundary", (-200, 1821, "FULL"), 2021,
                 "1821 - (-200) by hand; astronomical years"),
            case("partial reach", (1450, 2000, "PARTIAL"), 550, "2000 - 1450 by hand"),
            case("recovered, not rediscovered", (-125, None, "RECOVERED_NOT_REDISCOVERED"), None,
                 "no reach date exists for the class; None, never 0"),
            case("not reached with dates supplied", (500, 2006, "NOT_REACHED"), None,
                 "the class carries no lag whatever dates are passed; None, never 1506"),
        ],
        note="FWO-11; the None cases pin absence against a zero lag.",
    )


def _rp_load(fname):
    import importlib.util
    path = os.path.join(ROOT, "relational-playground", "playground", fname)
    spec = importlib.util.spec_from_file_location("_rp_" + os.path.basename(fname)[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rp_misclosure(start, end, b_in, b_out):
    """relational-playground/playground/l0.py::misclosure, imported. Rounded to
    12 places so a float tail does not decide a case."""
    return round(_rp_load("l0.py").misclosure(start, end, b_in, b_out), 12)


def _rp_harness_class(fp, tp):
    """relational-playground/playground/harness.py::harness_class, imported."""
    return _rp_load("harness.py").harness_class(fp, tp)


def _rp_extinction(R):
    """relational-playground/playground/equations/branching_math.py::extinction_probability,
    imported; rounded to 9 places."""
    return round(_rp_load(os.path.join("equations", "branching_math.py")).extinction_probability(R), 9)


def _seed_relational_playground():
    register(
        "relational-playground/playground/equations/branching_math.py::extinction_probability",
        _rp_extinction,
        [
            case("subcritical", (0.5,), 1.0, "R <= 1: every line dies out"),
            case("critical", (1.0,), 1.0, "R = 1 still dies out with certainty"),
            case("R = 2 ln 2", (1.3862943611198906,), 0.5,
                 "q = 1/2 solves q = exp(R(q-1)) exactly when R = 2 ln 2: exp(-ln 2) = 1/2"),
            case("R = 2", (2.0,), 0.20318787,
                 "smallest root of q = exp(2(q-1)); 0.2031878699... is the standard value "
                 "(-W(-2 e^-2)/2). A solver returning the trivial root q = 1 fails here"),
        ],
        note=("Relational playground ADDITION 7. q = 1 is always a root, so a solver "
              "that finds the wrong root passes the first two cases and fails the last two."),
    )
    register(
        "relational-playground/playground/l0.py::misclosure",
        _rp_misclosure,
        [
            case("balanced", (10.0, 12.0, 5.0, 3.0), 0.0,
                 "pools rose by 2 and 5 - 3 = 2 crossed inward; by hand"),
            case("mass left with no ledger row", (10.0, 11.7, 5.0, 3.0), -0.3,
                 "pools rose by 1.7 against a booked net inflow of 2: 0.3 is "
                 "missing, and missing mass reads negative"),
            case("mass appeared with no ledger row", (10.0, 12.5, 5.0, 3.0), 0.5,
                 "pools rose by 2.5 against a booked 2: 0.5 unaccounted, positive"),
            case("in and out swapped would flip this", (0.0, -4.0, 1.0, 5.0), 0.0,
                 "pools fell by 4 and 1 - 5 = -4; a function that added "
                 "outflow instead of subtracting it returns -10 here"),
        ],
        note="Relational playground ADDITION 1. The sign cases keep a leak apart from a source.",
    )
    register(
        "relational-playground/playground/harness.py::harness_class",
        _rp_harness_class,
        [
            case("silent on nulls, fires on every planted defect", (0.0, 1.0), "PASS",
                 "the pass rule as written: FP = 0 and TP = 1"),
            case("recovers half the planted defects", (0.0, 0.5), "MISSES_PLANTED_DEFECTS",
                 "null-harness's _verdict reads this as OK (pinned above); "
                 "this class must not"),
            case("always fires", (1.0, 1.0), "CONSTANT_FIRES", "a constant detector, firing"),
            case("never fires", (0.0, 0.0), "CONSTANT_SILENT", "a constant detector, silent"),
            case("fires on nulls as often as on signal", (0.4, 0.4), "NO_DISCRIMINATION",
                 "TP <= FP: the detector carries no information"),
            case("some false alarms, all signals found", (0.1, 1.0), "FALSE_ALARMS",
                 "FP > 0 fails the gate even with TP = 1"),
        ],
        note="Relational playground ADDITION 3.",
    )


def _caveat_rate(yes, no):
    """route-independence/enclosure_caveat_register.py::caveat_rate, imported.
    FWO-15 Build A: YES / (YES + NO). E4 = ABSENT never enters the denominator,
    so an arm with only ABSENT codings has no rate; None pins that against a
    measured zero, since 0.0 would read as 'no study caveats' where nothing
    was coded."""
    import importlib.util
    path = os.path.join(ROOT, "route-independence", "enclosure_caveat_register.py")
    spec = importlib.util.spec_from_file_location("_enclosure_caveat_register", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.caveat_rate(yes, no)


def _seed_enclosure_caveat():
    register(
        "route-independence/enclosure_caveat_register.py::caveat_rate",
        _caveat_rate,
        [
            case("two of thirty", (2, 28), 2 / 30, "2 / (2 + 28) by hand"),
            case("all caveat", (5, 0), 1.0, "5 / 5 by hand"),
            case("measured zero", (0, 7), 0.0, "0 / 7: coded, none caveat"),
            case("nothing coded YES or NO", (0, 0), None, "empty denominator; None, never 0"),
        ],
        note="FWO-15; the None case pins an all-ABSENT arm against a measured zero.",
    )


def _net_positions(claims):
    """route-independence/settlement_split.py::net_positions, imported.
    AMENDMENT A-1 section 2 as arithmetic: net[i] = held - owed on a claim
    matrix. The universal case pins C1 (all zero); the one-against-all case
    pins the placing party; None pins an empty matrix against a zero list,
    since [] would read as 'no party owes' where nothing was declared."""
    import importlib.util
    path = os.path.join(ROOT, "route-independence", "settlement_split.py")
    spec = importlib.util.spec_from_file_location("_settlement_split", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.net_positions(claims)


def _seed_settlement_split():
    register(
        "route-independence/settlement_split.py::net_positions",
        _net_positions,
        [
            case("universal, three parties", ([[0, 1, 1], [1, 0, 1], [1, 1, 0]],), [0, 0, 0],
                 "held 2, owed 2 for every party by hand: C1"),
            case("one against two", ([[0, 1, 1], [0, 0, 0], [0, 0, 0]],), [2, -1, -1],
                 "party 0 holds 2 owes 0; the others hold 0 owe 1"),
            case("two-way unequal", ([[0, 3], [1, 0]],), [2, -2],
                 "3 - 1 and 1 - 3 by hand; a net that is not zero on a two-party instrument"),
            case("empty", ([],), None, "no matrix, no positions; None never []"),
        ],
        note="AMENDMENT A-1; the empty case pins None against a zero-length list.",
    )


def _msv_coverage(which):
    """move-set/move_set_sim_v2.py::coverage, imported. Distinct artifact
    lines searched over total lines. The expected values are computed by
    hand from a 10-line artifact, not read off the implementation. The
    OVERLAP case is where an error hides -- summing range lengths instead
    of counting distinct lines returns 1.0 for two copies of the same
    half -- and the EMPTY case is where a zero hides, since an undeclared
    span is no measurement and not zero coverage."""
    import importlib.util
    path = os.path.join(ROOT, "move-set", "move_set_sim_v2.py")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("_msv2", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        art = {"path": "<synthetic>", "text": "", "lines": ["x"] * 10,
               "n_lines": 10, "sha256": ""}
        looked = {"whole": [[1, 10]], "half": [[1, 5]],
                  "overlap": [[1, 5], [1, 5]], "two_thirds": [[1, 5], [4, 8]],
                  "empty": [], "bad": [[1, 99]]}[which]
        return mod.coverage(art, looked)
    finally:
        sys.path.pop(0)


def _msv_halfwidth(text):
    """move-set/move_set_sim_v2.py::_halfwidth, imported. The half-width of
    the rounding interval implied by how a number is WRITTEN. It decides
    every M4 verdict, so it is the one new quantity in that module that a
    reading error would carry straight into a published finding. Expected
    values are the rounding convention, fixed before the function existed:
    k digits after the point means +/- 0.5 * 10**-k."""
    import importlib.util
    path = os.path.join(ROOT, "move-set", "move_set_sim_v2.py")
    sys.path.insert(0, os.path.dirname(path))
    try:
        spec = importlib.util.spec_from_file_location("_msv2h", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out = mod._halfwidth(text)
        return None if out is None else float(out)
    finally:
        sys.path.pop(0)


def _potential_vertex_connectivity(which):
    """potential/gate/cut.py::vertex_connectivity, imported. Menger's kappa
    on hand-built graphs; the expected values are graph theory, fixed before
    the function was read. P-01 (potential/briefs/REPORT.txt): a direct S->T
    edge carried unbounded capacity in the split graph, so max-flow returned
    10**9 + 1 as kappa on any graph with a bypass -- the shipped
    test_gate.py failed at that case and nothing outside the folder noticed.
    'token_bypass' is that pin. The gate README had said this function
    needed no registration because it is a theorem; P-01 is the reason it
    now has one."""
    import importlib.util
    gate = os.path.join(ROOT, "potential", "gate")
    sys.path.insert(0, gate)
    try:
        def load(name):
            spec = importlib.util.spec_from_file_location(
                "_pot_" + name, os.path.join(gate, name + ".py"))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        graph = load("graph")
        cut = load("cut")
        G, C = graph.Graph, graph.Channel
        phys = frozenset({"physical"})
        g = G(which, "S", "T")
        if which == "chain":
            g.add_channel(C("S", "X", phys)); g.add_channel(C("X", "T", phys))
        elif which == "diamond":
            for m in ("X", "Y"):
                g.add_channel(C("S", m, phys)); g.add_channel(C(m, "T", phys))
        elif which == "triple":
            for m in ("A0", "A1", "A2"):
                g.add_channel(C("S", m, phys)); g.add_channel(C(m, "T", phys))
        elif which == "token_bypass":
            g.add_channel(C("S", "T", phys, requires_token=True, label="via token"))
            g.add_channel(C("S", "T", phys, label="direct"))
        elif which == "disconnected":
            g.add_channel(C("S", "X", phys))
        else:
            raise ValueError(which)
        return int(cut.vertex_connectivity(g))
    finally:
        sys.path.pop(0)


def _potential_unprovenanced(which):
    """potential/matrix/check_attested_provenance.py::unprovenanced_attested,
    imported. The count of [A]-tagged matrix cells carrying neither the
    standing note nor a date (P-16). The three worlds separate None (no [A]
    cell: nothing to check) from 0 (every cell provenanced) from a count,
    so a scanner returning 0 on an empty document -- the reassuring
    reading -- fails the set."""
    import importlib.util
    path = os.path.join(ROOT, "potential", "matrix", "check_attested_provenance.py")
    spec = importlib.util.spec_from_file_location("_pot_cap", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    worlds = {
        "fixture": mod.CONSTRUCTED,
        "all_provenanced": mod.CONSTRUCTED.replace(
            "nobody named, no seat, no date", "done 2021 by the author at the desk"),
        "no_attested": mod.NO_ATTESTED,
    }
    out = mod.unprovenanced_attested(worlds[which])
    return None if out is None else int(out)


def _seed_potential():
    """Called BY seed(), not from the module tail (MSV_024)."""
    register(
        "potential/gate/cut.py::vertex_connectivity",
        _potential_vertex_connectivity,
        [case("chain S-X-T", ("chain",), 1,
              "one internal vertex on the only path: kappa 1"),
         case("diamond", ("diamond",), 2,
              "two internally disjoint paths: kappa 2"),
         case("triple", ("triple",), 3,
              "three internally disjoint paths: kappa 3"),
         case("token bypass (P-01 pin)", ("token_bypass",), 2,
              "one path through the token vertex plus one direct edge: "
              "kappa 2. The shipped code returned 1000000001 here, the "
              "max-flow value on an unbounded direct edge"),
         case("disconnected", ("disconnected",), 0,
              "no S-T path at all: kappa 0, distinct from every other case")],
        note="Menger kappa on hand-built graphs. Expected values are graph "
             "theory, which is why the registration was skipped and why "
             "P-01 got through: a theorem is not what a test checks, a "
             "function is.",
    )
    register(
        "potential/matrix/check_attested_provenance.py::unprovenanced_attested",
        _potential_unprovenanced,
        [case("constructed fixture", ("fixture",), 1,
              "three [A] cells: one standing note, one dated, one neither"),
         case("every cell provenanced", ("all_provenanced",), 0,
              "the neither cell given a date: 0, a measured zero"),
         case("no [A] cell at all", ("no_attested",), None,
              "None, not 0: a document with nothing to check did not pass")],
        note="P-16: the matrix's own [A] provenance rule as a count. On the "
             "landed matrix it reads 16 of 16 NEITHER; that figure lives in "
             "the sample file, not here, because the matrix is data.",
    )


def _seed_move_set():
    """Called BY seed(), not from the module tail. See the note there."""
    register(
        "move-set/move_set_sim_v2.py::coverage",
        _msv_coverage,
        [case("whole artifact", ("whole",), 1.0,
              "10 of 10 distinct lines searched"),
         case("half", ("half",), 0.5, "5 of 10 distinct lines"),
         case("overlap counted once", ("overlap",), 0.5,
              "[1,5] twice is still 5 distinct lines. Summing range "
              "lengths would return 1.0 -- this case is the detector"),
         case("two overlapping ranges", ("two_thirds",), 0.8,
              "lines 1-5 and 4-8 is {1..8}, 8 of 10"),
         case("nothing declared is None", ("empty",), None,
              "an undeclared span is no measurement. 0.0 would put it on "
              "the same scale as a search that found nothing"),
         case("a span outside the artifact is None", ("bad",), None,
              "the span does not resolve, so no coverage was measured")],
        note="the overlap and empty cases are the two where an error hides")
    register(
        "move-set/move_set_sim_v2.py::_halfwidth",
        _msv_halfwidth,
        [case("three decimals", ("1.889",), 0.0005,
              "rounded to 3 places, so the quantity lies within 0.0005"),
         case("four decimals", ("0.0812",), 0.00005,
              "4 places. The exponent, not the magnitude, sets the width"),
         case("U+2212 minus is a number", ("\u22121.529",), 0.0005,
              "the artifact uses MINUS SIGN; a str-and-float reading would "
              "report a real number as unreadable"),
         case("no decimal point takes 0.5", ("5537",), 0.5,
              "the standard reading, and CHOICE 9 states it is wrong for "
              "an exact count. The error runs toward NOT_EVALUABLE"),
         case("exponent form is refused", ("1.2e3",), None,
              "the half-width depends on the mantissa digits and the "
              "reading is not one rule. None, never a default width"),
         case("empty is refused", ("",), None,
              "no digits shipped is no precision, not zero precision")],
        note="the exponent and empty cases are where a default width would "
             "hide; the 5537 case is the one whose expected value is a "
             "convention this repo states is wrong for counts")
    register(
        "revision-survival/revision_survival.py::delta",
        _rs_delta,
        [case("leak of a quarter", (0.75, 0.50), 0.25,
              "0.75 - 0.50 by hand; above the order's 0.15 gate"),
         case("no leak", (0.60, 0.60), 0.0,
              "equal accuracy under both conditions is zero leakage, and "
              "0.0 is a measurement here, not an absence"),
         case("blind above open", (0.40, 0.55), -0.15,
              "the sign is kept; a negative delta is a finding about the "
              "blinding, not clipped to zero. tol 1e-9: the first run "
              "returned -0.15000000000000002 and the gate refused it, "
              "which is the gate working on a float and not on the metric",
              tol=1e-9),
         case("BLIND absent is None", (0.80, None), None,
              "one condition missing is no measurement. The order says a "
              "result without delta is void, and a 0.0 here would read "
              "an unrun BLIND arm as leak-free")],
        note="the None case is where a default would hide: an OPEN-only "
             "run scored as delta 0.0 would clear the leak gate having "
             "measured nothing")
    register(
        "credential-channel/credential_channel.py::routing_cost",
        _cdc_routing_cost,
        [case("two hours down, no external", (0.0, 2.0), 300.0,
              "2 * 150 = 300 by hand: the fuse event's routing cost", tol=1e-9),
         case("one hour plus a 250 call-out", (250.0, 1.0), 400.0,
              "250 + 150 = 400 by hand", tol=1e-9),
         case("nothing spent", (0.0, 0.0), 0.0,
              "0: an instant free resolution costs nothing, the case a "
              "default hourly would mis-price", tol=1e-9)])
    register(
        "additivity-inheritance/additivity_inheritance.py::interaction_ss",
        _ai_interaction_ss,
        [case("the demo cells", (10.0, 12.0, 12.0, 20.0), 9.0,
              "(10-12-12+20)^2/4 = 36/4 = 9 by hand; the interaction an "
              "additive 2x2 model assigns to its residual", tol=1e-9),
         case("purely additive world", (10.0, 12.0, 14.0, 16.0), 0.0,
              "(10-12-14+16) = 0, so 0: no interaction, the case where a "
              "sign error would still read near zero", tol=1e-9),
         case("unit interaction", (0.0, 0.0, 0.0, 2.0), 1.0,
              "(0-0-0+2)^2/4 = 4/4 = 1 by hand", tol=1e-9),
         case("negative corner", (1.0, 0.0, 0.0, 1.0), 1.0,
              "(1-0-0+1)^2/4 = 4/4 = 1: the sign of the corner sum is "
              "squared away, a distinct input from the unit case", tol=1e-9)])
    register(
        "criterion-externality/criterion_externality.py::expected_rate",
        _cex_expected_rate,
        [case("one party, no common cause", (0.3, 1, 0.0, 1.0), 0.3,
              "one party detects at p; 0.3 by hand", tol=1e-9),
         case("two parties independent", (0.5, 2, 0.0, 1.0), 0.75,
              "1 - (1-0.5)^2 = 0.75: two independent draws", tol=1e-9),
         case("two parties fully common", (0.5, 2, 1.0, 1.0), 0.5,
              "beta 1 collapses two parties to one draw; the case where a "
              "sum of parties would overstate", tol=1e-9),
         case("half common", (0.5, 2, 0.5, 1.0), 0.625,
              "0.5*0.5 + 0.5*0.75 = 0.625 by hand", tol=1e-9),
         case("criterion never applied", (0.5, 2, 0.0, 0.0), 0.0,
              "q 0 gates everything; 0.0 is a measurement of the gate, "
              "not a default", tol=1e-9)])
    register(
        "measurand-partition/wo4_lumber.py::stiffness_ratio",
        _mp_stiffness_ratio,
        [case("4x4 to 3.5x3.5, both dimensions", (4.0, 4.0, 3.5, 3.5),
              0.5861816406, "(3.5/4)^4 = 0.5861816406 by hand: the order's "
              "~40% loss; cubic in depth times linear in width",
              tol=1e-9),
         case("4x4 depth only, width at nominal", (4.0, 4.0, 4.0, 3.5),
              0.669921875, "(3.5/4)^3 = 0.669921875 exactly: what 'scales "
              "with depth' alone gives, a third short of the fourth power",
              tol=1e-9),
         case("2x4 to 1.5x3.5", (2.0, 4.0, 1.5, 3.5), 0.5024414062,
              "0.75 * (3.5/4)^3 = 0.5024414062 by hand: half the full "
              "section's stiffness, the case the square 4x4 hides",
              tol=1e-9),
         case("no substitution", (4.0, 4.0, 4.0, 4.0), 1.0,
              "identical sections keep everything; 1.0 is a measurement "
              "here, not a default"),
         case("zero nominal is None", (0.0, 4.0, 3.5, 3.5), None,
              "no nominal section is no ratio; a 0 or 1 here would read a "
              "malformed record as a substitution result")],
        note="the depth-only case is where the order's mechanism sentence "
             "and its number come apart; the None case is where a default "
             "would hide")
    register(
        "deep-research-correction/check.py::count_relation",
        _drc_count_relation,
        [case("63 nested in 157, total 220", (63, 157, 220), "DISJOINT",
              "63 + 157 = 220, so the stated total counts them as "
              "non-overlapping -- the table's reading"),
         case("63 nested in 157, total 157", (63, 157, 157), "NESTED",
              "the total equals the outer with the inner smaller, so the "
              "63 are inside the 157 -- the text's reading; both cannot "
              "hold, which is C-2"),
         case("neither sum nor outer", (63, 157, 300), "NEITHER",
              "300 is neither the sum nor the outer; a total that names no "
              "relation is NEITHER, not silently one of the two"),
         case("equal parts are not nested", (100, 100, 100), "NEITHER",
              "stated_total==outer fires but inner<outer is false, and the "
              "sum branch (200) missed, so this is NEITHER -- the case that "
              "pins the inner<outer guard against reading equal parts as "
              "nested"),
         case("equal parts summed", (100, 100, 200), "DISJOINT",
              "200 = 100 + 100: the sum branch is checked first, so equal "
              "parts summed read DISJOINT")],
        note="the equal-parts cases pin the inner<outer guard and the "
             "branch order; DISJOINT is tested before NESTED, so a total "
             "that satisfied both would read DISJOINT")
    register(
        "automation-gap/driver_hours_evidence_register.py::p_uninterrupted",
        _dhr_p_uninterrupted,
        [case("no interrupter is an exact 1.0", (0.0, 125), 1.0,
              "a rate of zero leaves every window clear. 1.0 here is a "
              "measurement, not a default -- the case a shortcut on a "
              "falsy rate would pass for the wrong reason"),
         case("zero window is an exact 1.0", (0.33, 0), 1.0,
              "a window of no length cannot contain an event"),
         case("ln2 per hour over one hour is a half",
              (0.6931471805599453, 60), 0.5,
              "lam*t = ln 2 at t = 1 h, so exp(-ln 2) = 0.5 exactly. "
              "Catches a dropped /60: the same inputs without it give "
              "exp(-41.6), which is 0 to any tolerance", tol=1e-12),
         case("the register's own binding row", (0.33, 125),
              0.5028315779709409,
              "the cycle_min / high-inertia window, 125 min at the "
              "placeholder rate. Catches a dropped negation, which returns "
              "1.99 -- above 1, from a function typed as a probability",
              tol=1e-12),
         case("three hours at one per hour", (1.0, 180),
              0.049787068367863944,
              "exp(-3). A scale error in either argument moves this by "
              "more than an order of magnitude", tol=1e-12)],
        note="argument ORDER cannot be caught by any expected value: the "
             "product lam*minutes is symmetric, so a swap returns the same "
             "number. Stated because a case set that cannot catch a class "
             "of error should say so rather than look complete.")
    register(
        "reporting-chain-loss/hop_compose.py::composed_bias",
        _rcl_composed_bias,
        [case("all offsets zero is an exact zero", ([0.9, 0.9], [0.0, 0.0]),
              0.0, "no incentive at any hop, so the composed bias is exactly "
              "0 -- a real zero, the branch a directed run must be measured "
              "against", tol=1e-12),
         case("single hop is its own offset", ([0.9], [1.0]), 1.0,
              "one hop has no downstream product (the empty product is 1), so "
              "B = c_1 = 1.0; pins the empty-product base case", tol=1e-12),
         case("two hops, gain 0.9, same sign", ([0.9, 0.9], [1.0, 1.0]), 1.9,
              "B = a_2*c_1 + c_2 = 0.9*1 + 1 = 1.9 by hand; the downstream "
              "gain attenuates the earlier hop, same-sign offsets accumulate",
              tol=1e-12),
         case("two hops, identity gain", ([1.0, 1.0], [1.0, 1.0]), 2.0,
              "B = 1*1 + 1 = 2.0; identity gain accumulates undamped, distinct "
              "from the 0.9-gain case so the downstream product is doing work",
              tol=1e-12),
         case("unspecified gain is None not zero", ([0.9, None], [1.0, 1.0]),
              None, "a missing gain is not a gain of zero and not a bias of "
              "zero; None keeps the absence distinct from the all-zero-offset "
              "exact 0"),
         case("length mismatch is None", ([0.9], [1.0, 1.0]), None,
              "gains and offsets of different length is a malformed chain, "
              "None rather than a silently truncated bias")],
        note="the all-zero-offset exact 0 and the unspecified-gain None are "
             "the pin: a directed run is only a finding against a chain whose "
             "no-incentive answer is a hard zero")
    register(
        "terminal-crossing/crossing_rate.py::expected_crossings",
        _tcr_expected_crossings,
        [case("a rate and a horizon in the same unit", (1.0, "per_year", 10.0,
              "year"), 10.0, "1 per year over 10 years = 10 by hand",
              tol=1e-9),
         case("units convert across the declared table",
              (0.5, "per_day", 2.0, "day"), 1.0,
              "0.5 per day over 2 days = 1; a distinct expected value from "
              "the same-unit case, so a metric returning a constant fails",
              tol=1e-9),
         case("a rate MEASURED at zero is 0.0, a number",
              (0.0, "per_year", 10.0, "year"), 0.0,
              "a measured zero is a reading and must not collapse into the "
              "None cases below -- that collapse is what would let an "
              "unsearched channel read as a measured absence"),
         case("an absent rate is None, not zero",
              (None, "per_year", 10.0, "year"), None,
              "nothing was measured; the absent-vs-known-negative split, on "
              "the field that decides the verdict"),
         case("an unknown rate unit is None, never a silent conversion",
              (1.0, "per_fortnight", 10.0, "year"), None,
              "a unit outside the declared table returns None rather than a "
              "number converted on a guess [CHOICE 3]"),
         case("the UNBOUNDED sentinel in the unit slot is None",
              (1.0, "per_year", 1.0, "UNBOUNDED"), None,
              "the order's third asymptote has no horizon at all; an "
              "unbounded horizon is a state and not a large number")],
        note="the measured-zero 0.0 against the four Nones is the pin: the "
             "whole metric turns on a silence and a measured absence being "
             "different states")
    register(
        "chain-position/load_class.py::stability_product",
        _cpd_stability_product,
        [case("four compounding factors", ([0.01, 0.02, 0.03, 0.04],),
              0.90345024, "0.99*0.98*0.97*0.96 = 0.90345024 by hand -- the "
              "order's illustrative compounding; a crewed mission does not fly "
              "on a 9.65 percent chance the controller is not there",
              tol=1e-9),
         case("empty conjunction is 1.0", ([],), 1.0,
              "no assumed stabilities means nothing can fail the conjunction; "
              "the empty product is 1.0, the degenerate base case"),
         case("one certain failure is 0.0", ([1.0],), 0.0,
              "a factor certain to be unstable (p=1) drops the product to 0; "
              "distinct from the empty and the multi-factor cases"),
         case("an unassessed factor is None, not zero", ([0.01, None],), None,
              "the order's RULE: an unquantifiable probability cannot be "
              "propagated, so None -- kept apart from a factor of zero, which "
              "would multiply through as 1.0"),
         case("a factor out of range is None", ([1.5],), None,
              "1.5 is not a probability; None rather than a silently clamped "
              "product")],
        note="the None cases are the order's RULE built into the metric: an "
             "unassessed factor is not a factor of zero, and a malformed one "
             "is not silently clamped")
    register(
        "thwaites-risk-audit/audit.py::sle_to_sv",
        _tra_sle_to_sv,
        [case("2.6 mm/yr, the figure the document converts", (2.6,),
              0.029743049962493214,
              "2.6e-3 m/yr * 3.61e14 m^2 / 31556952 s / 1e6 = 0.0297 Sv by "
              "hand; the document states 0.030", tol=1e-9),
         case("1 mm/yr", (1.0,), 0.011439634600958927,
              "the same arithmetic at unit forcing; a factor-1000 unit slip "
              "in either direction shows here and not in a ratio", tol=1e-9),
         case("a measured zero is 0.0", (0.0,), 0.0,
              "no flux is a measurement and converts to zero sverdrups",
              tol=0.0),
         case("an absent figure is None, not 0.0", (None,), None,
              "the discriminating case: an unstated SLE must not read as a "
              "measured zero flux, which is the reassuring direction")],
        note="a unit conversion, registered because its two zero-shaped "
             "returns mean opposite things and a wrong one is invisible in "
             "the render")


def _tra_sle_to_sv(mm_per_year):
    """thwaites-risk-audit/audit.py::sle_to_sv, imported.

    The expected values are computed from the stated constants by hand
    (mm/yr * 1e-3 * 3.61e14 m^2 / 31556952 s / 1e6), not read off the
    implementation.  The discriminating pair is None against 0.0: an
    absent figure must not read as a measured zero flux.
    """
    import importlib.util
    path = os.path.join(ROOT, "thwaites-risk-audit", "audit.py")
    spec = importlib.util.spec_from_file_location("_tra_audit", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.sle_to_sv(mm_per_year)


def _seed_work_order_metrics():
    """Five metrics from the WO-4/WO-6/instrument-index/DISPATCH-3 folders.

    These five register() calls were committed (79800d3, 6ee102a,
    209af6d, f5339f9) after the `return` of _tra_sle_to_sv, dead code
    inside a helper seed() never calls -- so the CLI read them as
    unreachable AND as expected-and-not-registered, two halves of one
    defect (KNOWN_RED section 11). Moved here, under seed(), unchanged.
    The fourth occurrence of the shape seed_reachable() was written
    against, and the first it caught by itself.
    """
    register(
        "unowned-join/invariant.py::join_coverage",
        _uj_join_coverage,
        [case("a single scope covering the whole join", ([["x", "y"]],
              ["x", "y"]), 1.0, "both join observables lie in the one scope; "
              "1.0 by hand", tol=1e-9),
         case("two scopes covering half each",
              ([["x"], ["y"]], ["x", "y"]), 1.0,
              "the UNION covers it; coverage is a union figure and does not "
              "distinguish ownership -- that is what the verdict does "
              "[CHOICE 1], and the same expected value from a different "
              "shape is the case a metric keyed on scope count would fail",
              tol=1e-9),
         case("half the join reached", ([["x"], ["w"]], ["x", "y"]), 0.5,
              "one of two observables lies in the union; 0.5 by hand",
              tol=1e-9),
         case("a declared join no declared scope reaches is 0.0",
              ([["w"], ["z"]], ["x", "y"]), 0.0,
              "every scope is declared and none reaches the join -- a "
              "measurement, and the case that must not collapse into the "
              "Nones below"),
         case("an empty join is None, not zero", ([["x"]], []), None,
              "there is nothing to cover; a fraction with an empty "
              "denominator has no value"),
         case("an UNDECLARED scope is None, not zero",
              ([["x"], "UNDECLARED"], ["x", "y"]), None,
              "an undeclared scope is not an empty scope; reading it as one "
              "would report coverage from a silence [CHOICE 2]")],
        note="the 0.0 against the two Nones is the pin: a join nobody "
             "reaches and a join nobody declared a scope for are different "
             "states, and the second is the one the order's failures are "
             "actually in")


    register(
        "assessor-coupling/conditions.py::pool_fraction",
        _asc_pool_fraction,
        [case("every source coupled", ([(10.0, True), (30.0, True)],), 1.0,
              "40 of 40 by hand", tol=1e-9),
         case("a quarter coupled", ([(10.0, True), (30.0, False)],), 0.25,
              "10 of 40 by hand -- a distinct expected value, so a metric "
              "returning a constant fails", tol=1e-9),
         case("every source declared and none coupled is 0.0",
              ([(10.0, False), (30.0, False)],), 0.0,
              "a measurement: the field was examined and nothing is "
              "coupled. It must not collapse into the Nones below"),
         case("an empty record is None, not zero", ([],), None,
              "no funding declared at all; a share with an empty "
              "denominator has no value"),
         case("an UNDECLARED source is None, not zero",
              ([(10.0, True), (30.0, "UNDECLARED")],), None,
              "one source's coupling was not established, so the share is "
              "not established; reading it as uncoupled would compute "
              "independence from a silence"),
         case("a record summing to zero is None", ([(0.0, True)],), None,
              "no denominator; not a share of zero")],
        note="the 0.0 against the three Nones is the pin: a funding base "
             "examined and found uncoupled and a funding base nobody "
             "examined are different states, and the order's own point is "
             "that the second is what currently exists")

    register(
        "instrument-index/build_index.py::claim_only_fraction",
        _ii_claim_only_fraction,
        [case("every rated row is CLAIM-only", (["CLAIM", "CLAIM"],), 1.0,
              "2 of 2 by hand", tol=1e-9),
         case("three of four", (["CLAIM", "CLAIM", "CLAIM", "CLAIM|NUMBER"],),
              0.75,
              "3 of 4 by hand -- over the 0.70 threshold, and a distinct "
              "expected value, so a metric returning a constant fails",
              tol=1e-9),
         case("a multi-valued shape carrying CLAIM is not CLAIM-only",
              (["CLAIM|NUMBER", "CLAIM|DECISION"],), 0.0,
              "the rule is ONLY shape is CLAIM; a row whose shape list has "
              "two members partitions on the second"),
         case("rated, none CLAIM-only, is 0.0",
              (["DECISION", "FALSIFIER"],), 0.0,
              "a measurement: the rated set was read and nothing in it "
              "carries CLAIM alone. It must not collapse into the Nones "
              "below"),
         case("an empty row set is None, not zero", ([],), None,
              "no rows at all; the check was not run"),
         case("rows present but none rated is None, not zero",
              (["UNRATED", "UNRATED"],), None,
              "an index nobody has headered has no axis to falsify; "
              "reading it as 0.0 would report 'axis holds' about a set "
              "the check never saw")],
        note="the 0.0 against the two Nones is the pin. The axis check is "
             "the index's own pre-stated falsifier, and a fraction of zero "
             "returns 'axis holds at this build' while None returns "
             "'UNRATED: check not run' -- opposite readings of the same "
             "build, separated only by this field")

    register(
        "cooperative-substrate-proof/p3_comprehension.py::gain_from_sizes",
        _csp_gain_from_sizes,
        [case("a pair compressing to 120 of 200", (100, 100, 120), 0.4,
              "1 - 120/200 by hand", tol=1e-12),
         case("no gain is a measured 0.0", (100, 100, 200), 0.0,
              "the pair compressed together exactly as well as apart. A "
              "measurement of no shared form, and NOT the same state as "
              "an absent size below"),
         case("a negative gain is returned as measured",
              (100, 100, 220), -0.1,
              "1 - 220/200; the concatenation compressed WORSE than the "
              "parts. Clamping it at zero would hide the one direction "
              "that says the documents interfere", tol=1e-12),
         case("an absent compressed size is None", (100, None, 120), None,
              "nothing was measured; not a gain of zero"),
         case("a zero denominator is None", (0, 0, 0), None,
              "two empty documents have no gain to report")],
        note="the 0.0 against the Nones is the pin, and the negative case "
             "is the second: a metric that clamped or defaulted would pass "
             "the first three cases and fail these two")

    register(
        "cooperative-substrate-proof/p5_lag.py::lag_ratio",
        _csp_lag_ratio,
        [case("fifty times the scoring interval", (50.0, 5.0), 10.0,
              "50/5 by hand; exactly at the order's gate", tol=1e-12),
         case("failure visible faster than scoring", (1.0, 10.0), 0.1,
              "1/10 by hand; the reachable negative", tol=1e-12),
         case("a failure visible immediately is 0.0", (0.0, 10.0), 0.0,
              "a MEASUREMENT: t_visible was declared and it is zero"),
         case("an undeclared t_visible is None", (None, 10.0), None,
              "the pin. You cannot get a null signal out of a variable "
              "nobody declared, so this must not read as the 0.0 above"),
         case("an absent scoring interval is None", (10.0, None), None,
              "no denominator, no reading"),
         case("a zero scoring interval is None", (10.0, 0.0), None,
              "not a division by zero and not an infinite ratio")],
        note="the 0.0 against the four Nones is the pin: a declared "
             "immediate failure and an undeclared failure interval are "
             "the two states the order's gate exists to keep apart")


def _mmt(fn_name, *args):
    """moving-mean-tracker/tracker.py, imported by path."""
    import importlib.util
    path = os.path.join(ROOT, "moving-mean-tracker", "tracker.py")
    spec = importlib.util.spec_from_file_location("_mmt_tracker", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, fn_name)(*args)


def _mmt_quantile(values, q):
    return _mmt("quantile", values, q)


def _mmt_share_gap(sample_share, population_share):
    return _mmt("share_gap", sample_share, population_share)


def _seed_moving_mean_tracker():
    """moving-mean-tracker: the quantile behind median, p10 and p90, and
    the G2 gap whose undeclared case must read UNRATED and not 0."""
    register(
        "moving-mean-tracker/tracker.py::quantile",
        _mmt_quantile,
        [case("median of an even count", ([1, 2, 3, 4], 0.5), 2.5,
              "halfway between the two middle order statistics, 2 and 3; "
              "by hand"),
         case("p90 of 1..5", ([1, 2, 3, 4, 5], 0.9), 4.6,
              "position (5-1)*0.9 = 3.6, so 4 + 0.6*(5-4) = 4.6 by hand "
              "under linear interpolation [CHOICE 1]", tol=1e-12),
         case("p10 of 0..10", (list(range(11)), 0.1), 1.0,
              "position 10*0.1 = 1 lands exactly on the second order "
              "statistic, 1; no interpolation", tol=1e-12),
         case("unsorted input", ([5, 1, 3], 0.5), 3.0,
              "sorted it is 1,3,5 and the middle is 3; a quantile that did "
              "not sort would return 1"),
         case("empty is None", ([], 0.5), None,
              "no values, no median; a 0 here would enter a gauge as a "
              "measured value")],
        note="the unsorted case catches an order-statistic read on raw "
             "input; the empty case is where a default would hide")
    register(
        "moving-mean-tracker/tracker.py::share_gap",
        _mmt_share_gap,
        [case("over-represented segment", (0.5, 0.2), 0.3,
              "sample share 0.5 against a population share 0.2; "
              "0.5 - 0.2 by hand", tol=1e-12),
         case("under-represented segment", (0.1, 0.4), -0.3,
              "0.1 - 0.4 by hand; the sign carries the direction",
              tol=1e-12),
         case("shares equal", (0.25, 0.25), 0.0,
              "a measured zero: the reference exists and the shares agree"),
         case("no population share is UNRATED", (0.25, None), "UNRATED",
              "an undeclared reference is not a zero gap; the dispatch's "
              "rule, G2 UNRATED, never 0"),
         case("no sample share is None", (None, 0.25), None,
              "no kept, assigned records on the axis: the gap has no "
              "value, which is a different state from UNRATED")],
        note="the 0.0 against UNRATED against None is the pin: a measured "
             "agreement, an absent reference, and an absent sample are "
             "three states")


def _eft(fn_name, *args, **kw):
    """tools/experiment_fruitfulness_triage.py, imported by path."""
    import importlib.util
    path = os.path.join(ROOT, "tools", "experiment_fruitfulness_triage.py")
    spec = importlib.util.spec_from_file_location("_eft_scorer", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, fn_name)(*args, **kw)


def _eft_site_ratio(*args, **kw):
    return _eft("site_ratio", *args, **kw)


def _eft_classify_first(first_sets):
    return _eft("classify_first", first_sets)


def _seed_fruitfulness_triage():
    """The triage scorer's ratio and its reading over the sweep. The REV
    case at r = 0 must read NOT_REACHED and never 0; a tie held in every
    setting must read UNRESOLVED and never pick a site."""
    low = ("low", "low", "low", "low")
    register(
        "tools/experiment_fruitfulness_triage.py::site_ratio",
        _eft_site_ratio,
        [case("all components 2, all costs low, LOOP",
              (2, 2, 2, 2, 2) + low, 3.0,
              "fruit 2*(2+2+2) = 12 over cost 1+1+1+1 = 4; by hand",
              tol=1e-12),
         case("d = 0 returns no fruit", (0, 2, 2, 2, 2) + low, 0.0,
              "an experiment that cannot separate (a) from (b) returns "
              "nothing whatever else it has: 0 * (...) = 0"),
         case("r = 0 on REV is NOT_REACHED", (2, 2, 2, 2, 0) + low,
              "NOT_REACHED",
              "no recovery readout, no Q-REV score; a 0 here would rank "
              "an unreached site below a reached one that scored 0.1",
              kwargs={"question": "REV"}),
         case("r = 1 halves REV", (2, 2, 2, 2, 1) + low, 1.5,
              "12 * 1/2 = 6 over cost 4; by hand",
              kwargs={"question": "REV"}, tol=1e-12),
         case("all costs high", (2, 2, 2, 2, 2,
                                 "high", "high", "high", "high"),
              12.0 / 36.0,
              "fruit 12 over cost 9*4 = 36 under [CHOICE 2]; a metric "
              "that ignored cost would return 3.0", tol=1e-12)],
        note="the NOT_REACHED case is the pin: an absent Q-REV reading is "
             "a state, and the high-cost case catches a ratio that drops "
             "its denominator")
    register(
        "tools/experiment_fruitfulness_triage.py::classify_first",
        _eft_classify_first,
        [case("sole first everywhere", ([{"S1"}] * 4,), "FIRST_ROBUST:S1",
              "S1 alone first in 4 of 4 settings"),
         case("sole first in 3 of 4", ([{"S1"}] * 3 + [{"S2"}],),
              "FIRST_SCOPED:S1", "3 of 4 is a strict majority, not all"),
         case("split 2 and 2", ([{"S1"}] * 2 + [{"S2"}] * 2,),
              "FIRST_UNRESOLVED:S1,S2",
              "2 of 4 is no majority; the union is reported"),
         case("tie in every setting", ([{"S1", "S4"}] * 4,),
              "FIRST_UNRESOLVED:S1,S4",
              "a tie held in all settings is not a win for either; "
              "breaking it alphabetically would return FIRST_ROBUST:S1")],
        note="the last case is the pin: a classifier that broke ties by "
             "name would read the rubric's own S1 / S4 tie as a result")


def _cc_citation_state(*args):
    """tools/check_citations.py::citation_state, imported by path."""
    import importlib.util
    path = os.path.join(ROOT, "tools", "check_citations.py")
    spec = importlib.util.spec_from_file_location("_cc_checker", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.citation_state(*args)


def _seed_check_citations():
    """The four-state citation rule of the external-report audit. The pin
    is the pair of empty searches: one search that finds nothing must read
    UNREACHABLE, two must read NOT_FOUND. A rule that read one empty
    search as absence would turn every unindexed source into a finding
    against the report that cited it."""
    register(
        "tools/check_citations.py::citation_state",
        _cc_citation_state,
        [case("seen, and it says the same", ("Y", 1, "Y", "MATCH"),
              "VERIFIED", "exists Y and says MATCH; by the rule"),
         case("seen, and it says something else", ("Y", 1, "Y", "DIFFERS"),
              "CORRECTED", "exists Y and says DIFFERS; by the rule"),
         case("one empty search", ("Y", 1, "N", "UNSEEN"), "UNREACHABLE",
              "absence on fewer than two searches is not a check"),
         case("two empty searches", ("Y", 2, "N", "UNSEEN"), "NOT_FOUND",
              "two searches on a searchable identifier, channel answered"),
         case("ID resolves to another work", ("Y", 1, "OTHER", "UNSEEN"),
              "NOT_FOUND", "the source is not at that ID"),
         case("source there, figure unseen", ("Y", 5, "Y", "UNSEEN"),
              "UNREACHABLE", "a source that exists is not missing because "
              "one figure in it was not seen"),
         case("host refused", ("N", 2, "?", "UNSEEN"), "UNREACHABLE",
              "a channel that did not answer cannot show absence")],
        note="the one-search and two-search cases are the pin")


def _ys_read(items):
    """tools/yardstick.py::read, imported by path; the three fractions,
    rounded to 6 places, None where there is no classified spend."""
    import importlib.util
    path = os.path.join(ROOT, "tools", "yardstick.py")
    spec = importlib.util.spec_from_file_location("_yardstick", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rd = mod.read(mod.load_items(items))
    return tuple(None if rd[k] is None else round(rd[k], 6)
                 for k in ("direct", "rolled_exclusive", "rolled_with_shared"))


def _ys_item(name, spend, cls, deps=()):
    return {"item": name, "spend": spend, "class": cls,
            "depends_on": list(deps)}


def _seed_yardstick():
    """The coupling-vs-border yardstick. Two pins: an item shared between a
    border item and a coupling root widens the rolled-up reading to a band
    instead of being split by an assumed ratio, and an input with no
    classified spend reads None, never 0.0 (which would read as "no border
    spend at all")."""
    i = _ys_item
    register(
        "tools/yardstick.py::read",
        _ys_read,
        [case("all coupling", ([i("a", 10, "coupling")],), (0.0, 0.0, 0.0),
              "no border spend: every fraction is 0"),
         case("30 coupling, 10 border", ([i("a", 30, "coupling"),
                                          i("b", 10, "border")],),
              (0.25, 0.25, 0.25), "10 / 40, nothing to roll up"),
         case("admin held up only by the border rolls up",
              ([i("b", 10, "border", ["adm"]), i("adm", 10, "coordinating"),
                i("c", 20, "coupling")],), (0.25, 0.5, 0.5),
              "direct 10/40; rolled (10 + 10)/40; nothing shared"),
         case("a shared item is a band, never split",
              ([i("b", 10, "border", ["rec"]), i("rec", 10, "coordinating"),
                i("c", 20, "coupling", ["rec"])],), (0.25, 0.25, 0.5),
              "rec serves both: lower end 10/40, upper (10 + 10)/40"),
         case("a gap stays outside the fraction",
              ([i("a", 30, "coupling"), i("b", 10, "border"),
                i("g", 60, None)],), (0.25, 0.25, 0.25),
              "the unclassified 60 enters no denominator"),
         case("no classified spend", ([i("g", 5, None)],),
              (None, None, None),
              "nothing classified: no fraction exists, which is not 0")],
        note="the shared band and the None-not-0.0 case are the pins")



def _tcr_field_agreement(pairs):
    """tools/triage_clean_run.py::field_agreement, imported by path."""
    import importlib.util
    path = os.path.join(ROOT, "tools", "triage_clean_run.py")
    spec = importlib.util.spec_from_file_location("_tcr", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.field_agreement(pairs)


def _seed_triage_clean_run():
    """The second scorer's agreement count: (same, one step, two steps)
    on a three-step scale. Pin: 0 against 2 is two steps, the only cell
    the report lists as more than one step apart."""
    register(
        "tools/triage_clean_run.py::field_agreement",
        _tcr_field_agreement,
        [case("all the same", ([(0, 0), (1, 1), (2, 2)],), (3, 0, 0),
              "every pair equal"),
         case("one step each", ([(0, 1), (2, 1)],), (0, 2, 0),
              "0 against 1 and 2 against 1"),
         case("two steps", ([(0, 2)],), (0, 0, 1),
              "0 against 2 is more than one step apart"),
         case("one of each", ([(0, 0), (0, 1), (2, 0)],), (1, 1, 1),
              "same, one step, two steps"),
         case("no pairs", ([],), (0, 0, 0),
              "nothing compared: three zero counts")],
        note="the 0-against-2 case is the pin")


def _fbst_metric(fn_name, *args):
    """WO-7 pure metrics; normal import from tools, with no GA run."""
    import importlib.util
    path = os.path.join(ROOT, "tools", "fitness_bin_self_test.py")
    spec = importlib.util.spec_from_file_location("_fbst", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, fn_name)(*args)


def _fbst_fitness(*args):
    return _fbst_metric("fitness", *args)


def _fbst_wrap_share(*args):
    return _fbst_metric("wrap_share", *args)


def _fbst_diversity(*args):
    return _fbst_metric("diversity", *args)


def _fbst_fitness_drop(*args):
    return _fbst_metric("fitness_drop", *args)


def _fbst_allele_entropy(*args):
    return _fbst_metric("allele_entropy", *args)


def _fbst_rediscovery_wait(*args):
    return _fbst_metric("rediscovery_wait", *args)


def _fbst_archive_ratio(*args):
    return _fbst_metric("archive_ratio", *args)


def _fbst_behavior_metrics(*args):
    return _fbst_metric("behavior_metrics", *args)


def _fbst_behavior_half(*args):
    return _fbst_metric("behavior_half_gen", *args)


def _fbst_behavior_losses(observations):
    result = _fbst_metric("behavior_ledger", observations, 8)
    return result["loss_events"], result["rediscovered"], result["lost_within_window"]


def _maze_metric(fn_name, *args):
    """Import the untouched supplied maze; no evolutionary run at import."""
    import importlib.util
    path = os.path.join(ROOT, "tools", "deceptive_maze_ga.py")
    spec = importlib.util.spec_from_file_location("_fitness_maze", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, fn_name)(*args)


def _maze_dist(*args):
    return _maze_metric("dist", *args)


def _maze_objective(*args):
    return _maze_metric("objective", *args)


def _maze_novelty(*args):
    return _maze_metric("novelty", *args)


def _maze_entropy(which):
    populations = {"clones": [[0] * 60] * 4,
                   "two": [[0] * 60, [2] * 60],
                   "four": [[i] * 60 for i in range(4)]}
    return _maze_metric("locus_entropy", populations[which])


def _maze_half_gen(*args):
    return _maze_metric("half_gen", *args)


def _maze_jaccard(*args):
    return _maze_metric("jaccard_distance", *args)


def _maze_pairwise(*args):
    return _maze_metric("mean_pairwise", *args)


def _maze_distance_half(*args):
    return _maze_metric("half_distance_gen", *args)


def _seed_fitness_maze():
    register(
        "tools/deceptive_maze_ga.py::dist", _maze_dist,
        [case("same point", ((3, 4), (3, 4)), 0.0, "zero displacement"),
         case("3-4-5 triangle", ((0, 0), (3, 4)), 5.0,
              "sqrt(3^2+4^2)=5"),
         case("axis", ((2, 1), (2, 13)), 12.0, "13-1, same x")])
    register(
        "tools/deceptive_maze_ga.py::objective", _maze_objective,
        [case("goal", ((2, 13),), 0.0, "negative distance zero"),
         case("start", ((2, 1),), -12.0, "negative twelve vertical cells"),
         case("pocket", ((2, 6),), -7.0,
              "negative seven cells; wall prevents straight passage")])
    register(
        "tools/deceptive_maze_ga.py::novelty", _maze_novelty,
        [case("fifteen at distance five",
              ((0, 0), [(0, 0)] + [(3, 4)] * 15), 5.0,
              "remove one self-distance then average fifteen fives"),
         case("all duplicate", ((0, 0), [(0, 0)] * 16), 0.0,
              "duplicates remain peers, every distance zero"),
         case("seven duplicates and eight fives",
              ((0, 0), [(0, 0)] * 8 + [(3, 4)] * 8), 8 / 3,
              "remove one self: sum 8*5 over 15 neighbors", tol=1e-12)])
    register(
        "tools/deceptive_maze_ga.py::locus_entropy", _maze_entropy,
        [case("clones", ("clones",), 0.0,
              "every locus fixed: mean entropy zero"),
         case("balanced two", ("two",), 1.0,
              "one bit at every locus, mean one (not sum sixty)"),
         case("balanced four", ("four",), 2.0,
              "two bits at every locus, mean two")])
    register(
        "tools/deceptive_maze_ga.py::half_gen", _maze_half_gen,
        [case("below at two", ([2.0, 1.0, 0.99],), 2,
              "strictly below one only at zero-based index two"),
         case("half never below", ([2.0, 1.0, 1.0],), None,
              "equal to the half threshold is not strictly below"),
         case("below at one", ([2.0, 0.9, 0.8],), 1,
              "first below at index one, not last below")])
    register(
        "tools/deceptive_maze_ga.py::jaccard_distance", _maze_jaccard,
        [case("identical sets", ({1, 2}, {1, 2}), 0.0,
              "intersection equals union"),
         case("disjoint", ({1}, {2}), 1.0, "empty intersection, nonempty union"),
         case("one of three shared", ({1, 2}, {2, 3}), 2 / 3,
              "one shared of three union cells: 1-1/3", tol=1e-12),
         case("empty convention", (set(), set()), 0.0,
              "explicitly identical empty sets, not division by zero")])
    register(
        "tools/deceptive_maze_ga.py::mean_pairwise", _maze_pairwise,
        [case("F duplicate weighted slots", ([(0, 0), (3, 4), (0, 0)], "F"), 10 / 3,
              "three unordered slot pairs: five, zero, five", tol=1e-12),
         case("V hand population", ([{1}, {1, 2}, {2}], "V"), 2 / 3,
              "three pairs: one half, one, one half", tol=1e-12),
         case("P scalar hand population", ([2, 2, 5], "P"), 2.0,
              "absolute distances zero, three, three; mean two"),
         case("no pair", ([(0, 0)], "F"), None,
              "one slot cannot supply a pair; absence not measured zero")])
    register(
        "tools/deceptive_maze_ga.py::half_distance_gen", _maze_distance_half,
        [case("strict half at two", ([2.0, 1.0, 0.9],), 2,
              "equal at one, strictly below half at two"),
         case("40 percent no crossing", ([2.0, 1.0, 0.9], 0.4), None,
              "nothing below eight tenths"),
         case("60 percent at one", ([2.0, 1.0, 0.9], 0.6), 1,
              "one is below twelve tenths at index one")])


def _ne_from_generator(distribution, parameters, threshold, n_cases, kind="absolute"):
    """scope-audit-lab/null_expectation.py::from_generator, imported by path;
    returns the value only (None for NOT_DERIVED and NO_DENOMINATOR)."""
    import importlib.util
    path = os.path.join(ROOT, "scope-audit-lab", "null_expectation.py")
    spec = importlib.util.spec_from_file_location("_null_expectation", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.from_generator(distribution, parameters, threshold, n_cases, kind)[0]


def _seed_null_expectation():
    """SAL-WO1. The expected null flag count of a thresholded adjacent-delta
    scan, (n-1) * P(|delta| > th). The None cases are the pins: a relative
    threshold has no closed form here and one case has no pair, and reading
    either as 0 would claim the scan flags nothing."""
    u = {"low": 0.0, "high": 100.0}
    register(
        "scope-audit-lab/null_expectation.py::from_generator",
        _ne_from_generator,
        [case("shipped demo", ("uniform", u, 10.0, 12), 8.91,
              "11 pairs x (1 - 10/100)^2 = 11 x 0.81", tol=1e-9),
         case("threshold at width", ("uniform", u, 100.0, 12), 0.0,
              "no uniform difference exceeds the full width"),
         case("threshold zero", ("uniform", u, 0.0, 5), 4.0,
              "every one of 4 pairs exceeds zero almost surely"),
         case("normal at 2 sd", ("normal", {"mean": 0.0, "sd": 1.0}, 2.0, 3),
              2 * 0.15729920705028513, "2 pairs x erfc(1), erfc by hand table",
              tol=1e-12),
         case("relative threshold", ("uniform", u, 0.1, 12, "relative"), None,
              "ratio of noise values: no closed form derived, not 0"),
         case("one case", ("uniform", u, 10.0, 1), None,
              "no adjacent pair, no denominator, not 0")],
        note="checked against the lab's own null_baseline_scan at 4000 "
             "replications in scope-audit-lab/test_null_expectation.py")


def _bpb_mod():
    import importlib.util
    path = os.path.join(ROOT, "optical-switching-constraint-chain", "barrier_per_bit.py")
    spec = importlib.util.spec_from_file_location("_barrier_per_bit", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bpb_energy_pj(fluence, d_um, shape, pulses, ledger, frac=None):
    """optical-switching-constraint-chain/barrier_per_bit.py::energy_per_bit,
    in pJ; an undeclared term returns None (refused), never a default."""
    m = _bpb_mod()
    try:
        return round(m.energy_per_bit(fluence=fluence, spot_diameter=d_um, spot_shape=shape,
                                      pulses=pulses, ledger=ledger, absorbed_fraction=frac) * 1e12, 6)
    except m.UndeclaredTerm:
        return None


def _bpb_retention(criterion, years, tau0, value=None, basis=None):
    m = _bpb_mod()
    try:
        return m.retention_line(criterion=criterion, years=years, tau0=tau0,
                                population_value=value, basis=basis)
    except m.UndeclaredTerm:
        return None


def _seed_barrier_per_bit():
    """OSC-WO1. Energy per bit and the retention line with every term
    declared. The None cases are the pins: an absorbed ledger with no
    absorbed fraction, and a population line with no basis, are refused;
    defaulting either reproduces the report's unstated term."""
    register(
        "optical-switching-constraint-chain/barrier_per_bit.py::energy_per_bit",
        _bpb_energy_pj,
        [case("square 1 um, 1 mJ/cm2, 1 pulse, incident", (1e-3, 1.0, "square", 1, "incident"),
              10.0, "1e-3 J/cm2 x (1e-4 cm)^2 = 1e-11 J = 10 pJ"),
         case("same, absorbed half", (1e-3, 1.0, "square", 1, "absorbed", 0.5), 5.0,
              "half of 10 pJ"),
         case("measured zero absorption", (1e-3, 1.0, "square", 1, "absorbed", 0.0), 0.0,
              "a declared zero is a measurement, not a refusal"),
         case("absorbed, fraction undeclared", (1e-3, 1.0, "square", 1, "absorbed"), None,
              "the report's case: refused, not filled with any fraction"),
         case("disc is pi/4 of square", (1e-3, 1.0, "disc", 4, "incident"), 31.415927,
              "4 pulses x 10 pJ x pi/4", tol=1e-5)],
        note="the report's rows imply fractions 0.35/0.35/0.60 it never states (OSC_004)")
    register(
        "optical-switching-constraint-chain/barrier_per_bit.py::retention_line",
        _bpb_retention,
        [case("single bit, t/tau0 = e^10", ("single_bit", 2.718281828459045 ** 10 / 3.15576e7, 1.0),
              10.0, "tau0 = 1 s and t = e^10 s, so ln(t/tau0) = 10", tol=1e-9),
         case("single bit, 10 years at 1 ns", ("single_bit", 10, 1e-9),
              40.2931759, "ln(3.15576e17) = ln 3.15576 + 17 ln 10 = 1.1492293 + 39.1439466 "
              "(Julian year)", tol=1e-6),
         case("population with basis", ("population", 10, 1e-9, 60, "stated"), 60.0,
              "declared value returned as declared"),
         case("population without basis", ("population", 10, 1e-9, 60), None,
              "a population line with no basis is refused")],
        note="the report's 60 is a population line; one bit lasts ten years at ~40 (OSC_008)")


def _sharrock_delta(delta, f0_true, f0_fit):
    """optical-switching-constraint-chain/sharrock.py::fit_delta on data built
    by hand from the Sharrock form with a planted Delta; None if f0 undeclared."""
    import importlib.util
    import math as _m
    path = os.path.join(ROOT, "optical-switching-constraint-chain", "sharrock.py")
    spec = importlib.util.spec_from_file_location("_sharrock", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ts = [1.0, 10.0, 100.0, 1e3, 1e4]
    hs = [1 - _m.sqrt(_m.log(f0_true * t / _m.log(2)) / delta) for t in ts]
    try:
        return mod.fit_delta(ts, hs, f0=f0_fit)
    except mod.UndeclaredTerm:
        return None


def _seed_sharrock():
    """OSC-WO3. The Sharrock line H_c = a + b sqrt(ln(f0 t/ln2)) gives
    Delta = (a/b)^2 exactly when f0 is right. The pins: a planted Delta comes
    back exactly, and an undeclared f0 is refused rather than assumed."""
    register(
        "optical-switching-constraint-chain/sharrock.py::fit_delta",
        _sharrock_delta,
        [case("planted 50, f0 right", (50.0, 1e9, 1e9), 50.0,
              "data built from the form itself; the line is exact", tol=1e-9),
         case("planted 80, f0 right", (80.0, 1e9, 1e9), 80.0,
              "a different planted value, so a constant fit fails", tol=1e-9),
         case("f0 undeclared", (50.0, 1e9, None), None,
              "the attempt frequency is not fitted; refusing it is the point")],
        note="a wrong f0 shifts Delta by about 2 per decade at Delta ~ 50 (test_sharrock.py)")


def _seed_fitness_bin_self_test():
    """Nonconstant hand-known answers, including absent != measured zero."""
    register(
        "tools/fitness_bin_self_test.py::fitness", _fbst_fitness,
        [case("goal", ([8, 8], [8, 8]), 0, "distance zero, so score zero"),
         case("start", ([0, 0], [8, 8]), -16, "-(8+8) by hand"),
         case("one step off", ([7, 8], [8, 8]), -1, "-(1+0) by hand")])
    register(
        "tools/fitness_bin_self_test.py::wrap_share", _fbst_wrap_share,
        [case("all", ([{"wraps": 2}, {"wraps": 1}],), 1.0,
              "two of two slots use at least one wrap"),
         case("none", ([{"wraps": 0}, {"wraps": 0}],), 0.0,
              "observed zero of two, not absent"),
         case("half", ([{"wraps": 0}, {"wraps": 3}],), 0.5,
              "one of two, not three events over two slots"),
         case("absent", ([],), None, "no winner slots, no denominator")])
    register(
        "tools/fitness_bin_self_test.py::diversity", _fbst_diversity,
        [case("hand population", (["NN", "NE", "EE"],), 2 / 3,
              "pair distances 1,2,1: 4/(3*2)"),
         case("clones", (["NN", "NN"],), 0.0, "zero differing loci"),
         case("opposites", (["NN", "EE"],), 1.0, "two of two loci differ"),
         case("one slot", (["NN"],), None, "no pairs, not zero diversity")])
    register(
        "tools/fitness_bin_self_test.py::fitness_drop", _fbst_fitness_drop,
        [case("loss", (0, -16), 16, "native minus changed: 0-(-16)"),
         case("held", (0, 0), 0, "equal scores, measured zero loss"),
         case("improvement", (-3, 0), -3, "-3-0, retain direction")])
    register(
        "tools/fitness_bin_self_test.py::allele_entropy", _fbst_allele_entropy,
        [case("balanced two", (["N", "E"],), 1.0,
              "two equally likely alleles: -2*(1/2)*log2(1/2)=1"),
         case("balanced four", (["N", "S", "E", "W"],), 2.0,
              "four equally likely alleles, log2(4)=2"),
         case("clones", (["NN", "NN"],), 0.0,
              "every locus has one allele, log2(1)=0"),
         case("absent", ([],), None, "no population is not zero entropy")])
    register(
        "tools/fitness_bin_self_test.py::rediscovery_wait", _fbst_rediscovery_wait,
        [case("one half-probability child", (1, 1.0, 2), 2.0,
              "redraw from both alleles, success 1/2, geometric wait 2"),
         case("two independent children", (2, 1.0, 2), 4 / 3,
              "failure (1/2)^2, success 3/4, geometric wait 4/3", tol=1e-12),
         case("zero mutation", (2, 0.0, 4), None,
              "absent parental support plus zero mutation has no finite wait")])
    register(
        "tools/fitness_bin_self_test.py::archive_ratio", _fbst_archive_ratio,
        [case("rebuild dearer", (2, 4, 3, "work_units"), 1.5,
              "two generations times three units / four holding units"),
         case("rebuild free", (2, 4, 0, "work_units"), 0.0,
              "declared zero per-generation cost gives measured zero"),
         case("no holding cost", (2, None, 3, "work_units"), "UNRATED",
              "no denominator cost declared, no preference inferred"),
         case("no common unit", (2, 4, 3, None), "UNRATED",
              "bytes and generations cannot be divided into a cost ratio"),
         case("zero denominator", (2, 0, 3, "work_units"), "UNRATED",
              "refuses a zero holding-cost denominator, never infinite ratio")])
    register(
        "tools/fitness_bin_self_test.py::behavior_metrics", _fbst_behavior_metrics,
        [case("two balanced cells", (["a", "a", "b", "b"],),
              {"distinct": 2, "entropy_bits": 1.0, "largest_share": 0.5},
              "two cells at one half each: one bit, largest half"),
         case("one occupied cell", (["a", "a"],),
              {"distinct": 1, "entropy_bits": 0.0, "largest_share": 1.0},
              "one cell certain, zero entropy, largest all"),
         case("absent population", ([],),
              {"distinct": None, "entropy_bits": None, "largest_share": None},
              "absence is not measured zero diversity")])
    register(
        "tools/fitness_bin_self_test.py::behavior_half_gen", _fbst_behavior_half,
        [case("below at two", ([4, 2, 1],), 2,
              "equal to half at one, strictly below at two"),
         case("half held", ([4, 2, 2],), None,
              "strict threshold, equality does not fire"),
         case("below at one", ([4, 1, 1],), 1,
              "first below at index one")])
    register(
        "tools/fitness_bin_self_test.py::behavior_ledger", _fbst_behavior_losses,
        [case("one recovered one windowed loss", ([["a", "b"], ["a"], ["b"]],),
              (2, 1, 1), "b disappears then returns; a disappears at last observed step"),
         case("no support loss", ([["a", "b"], ["a", "b"]],),
              (0, 0, 0), "both occupied in both generations"),
         case("two lost in window", ([["a", "b", "c"], ["a"]],),
              (2, 0, 2), "b and c disappear with no later observation")])


def seed_reachable(src=None, path=None):
    """Every `register(...)` in this file must sit in a function reachable
    from `seed()`. A registration that runs only at import is lost the
    moment a consumer clears the registry and re-seeds, and everything
    that DID register still passes, so nothing says so.

    Structural, not a per-instance patch: this is the third occurrence of
    the shape (FMR_036 a register after a `finally`; MSV_013 the same
    again; MSV_024 a helper called from the module tail), and all three
    were repaired where they were found. A call graph closed from `seed`
    makes a fourth fail the run rather than wait to be noticed.

    Returns a record. `unreachable` is the finding: one entry per
    register() call site that `seed()` cannot reach, naming the enclosing
    function or None for a module-level call.

    LIMIT, stated: a register() inside a nested def is attributed to the
    top-level function containing it. A nested def that is never called
    is a different defect and this does not catch it."""
    if src is None:
        src = io.open(path or os.path.join(os.path.dirname(
            os.path.abspath(__file__)), "known_answer.py"),
            encoding="utf-8").read()
    tree = ast.parse(src)
    tops = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            tops[node.name] = node

    def calls_in(node):
        out = set()
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                out.add(n.func.id)
        return out

    def registers_in(node):
        out = []
        for n in ast.walk(node):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                    and n.func.id == "register":
                out.append(n.lineno)
        return out

    reach, stack = set(), ["seed"]
    while stack:
        name = stack.pop()
        if name in reach or name not in tops:
            continue
        reach.add(name)
        stack.extend(calls_in(tops[name]))

    unreachable = []
    for name, node in sorted(tops.items()):
        if name in reach:
            continue
        for ln in registers_in(node):
            unreachable.append((name, ln))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            continue
        for ln in registers_in(node):
            unreachable.append((None, ln))
    return {"root": "seed",
            "reachable": sorted(reach),
            "registering_functions": sorted(
                n for n in tops if registers_in(tops[n])),
            "unreachable": sorted(unreachable, key=lambda t: t[1]),
            "ok": not unreachable}


def registration_sites_elsewhere(root=None):
    """Any OTHER file that imports this module and calls register() is
    registering outside seed() by construction -- seed() cannot reach it
    at all. Currently a visible zero; kept so it stays one.

    Lexical, and says so: a file that imports known_answer under another
    name and calls register through the alias is not caught."""
    root = root or ROOT
    hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in (".git", "__pycache__", "legacy")]
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            full = os.path.join(dirpath, fn)
            if os.path.abspath(full) == os.path.abspath(__file__):
                continue
            try:
                text = io.open(full, encoding="utf-8").read()
            except (IOError, OSError, UnicodeDecodeError):
                continue
            if "known_answer" not in text:
                continue
            try:
                tree = ast.parse(text)
            except SyntaxError:
                continue
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                        and n.func.id == "register":
                    hits.append((os.path.relpath(full, root), n.lineno))
    return sorted(hits)


def completeness():
    """Expected against registered, the same value-and-source rule applied
    to the registry: a registration is a value whose source is its call
    site, and a call site that did not execute leaves a count that names
    it. See tools/sourced.registry_complete."""
    import sourced as _S
    return _S.registry_complete(EXPECTED_METRICS, registry_ids(),
                                "tools/known_answer.py::seed")


def report():
    seed()
    bad = []
    for mid in registry_ids():
        rows = run(mid)
        entry = _REGISTRY[mid]
        print(mid)
        if entry["note"]:
            print("  note: %s" % entry["note"])
        for r in rows:
            mark = r["status"]
            if r["case"] in entry["pinned_failing"] and r["status"] == FAIL:
                mark = "FAIL (pinned)"
            print("  %-28s %-14s got=%r want=%r"
                  % (r["case"], mark, r["got"], r["expected"]))
            if r["detail"]:
                print("      %s" % r["detail"])
            print("      known because: %s" % r["why_known"])
        u = unexpected(mid)
        for cname, why in u:
            print("  !! %s: %s" % (cname, why))
        bad.extend((mid, c, w) for c, w in u)
        print()
    comp = completeness()
    # Registered is not exercised. A metric can be registered, counted, and
    # report COMPLETE while every one of its cases came back NOT_RUN: the
    # registry counts call sites, and a case that raised on the way in is
    # still a registered case. Both numbers are printed, because the second
    # is the one that says whether anything ran.
    exercised = [m for m in registry_ids()
                 if any(r["status"] != NOT_RUN for r in _RESULTS.get(m, []))]
    dead = sorted(set(registry_ids()) - set(exercised))
    n_not_run = sum(1 for m in registry_ids()
                    for r in _RESULTS.get(m, []) if r["status"] == NOT_RUN)
    print("metrics registered: %d   expected: %d   %s"
          % (comp["registered"], comp["expected"], comp["state"]))
    print("metrics exercised:  %d   cases NOT_RUN: %d"
          % (len(exercised), n_not_run))
    for m in dead:
        print("  !! registered and never exercised: %s" % m)
    for m in comp["missing"]:
        print("  !! expected and NOT registered: %s" % m)
    for m in comp["extra"]:
        print("  !! registered and not expected: %s" % m)
    print("cases disagreeing with the registry: %d" % len(bad))
    reach = seed_reachable()
    print("register() call sites seed() cannot reach: %d"
          % len(reach["unreachable"]))
    for fn, ln in reach["unreachable"]:
        print("  !! %s line %d registers, and seed() does not reach it"
              % (fn or "<module level>", ln))
    outside = registration_sites_elsewhere()
    print("register() call sites in other files: %d" % len(outside))
    for rel, ln in outside:
        print("  !! %s line %d registers outside seed()" % (rel, ln))
    skips = skipped()
    skip_metrics = sorted(set(m for m, _, _ in skips))
    print()
    print("=" * 72)
    print("SKIPPED (NOT_RUN): %d cases in %d metrics%s"
          % (len(skips), len(skip_metrics),
             "   -- GATE RED: a skipped case is not a passing case"
             if skips else ""))
    for m in skip_metrics:
        n = sum(1 for mm, _, _ in skips if mm == m)
        first = next(d for mm, _, d in skips if mm == m)
        print("  SKIPPED %2d  %s" % (n, m))
        print("             %s" % first.splitlines()[0][:100] if first else "")
    print("=" * 72)
    return exit_code(bad, comp["ok"], reach["ok"], outside, skips)


if __name__ == "__main__":
    sys.exit(report())
