"""SIM-MG-002 — persistence, exposure, recovery and lineage, as separate channels.

Independent reproduction from WO-G2 section 4 (GPT-6.2 design) and the frozen fixture inputs.
No robustness score, no composite, no medium weight. PROPOSED code; results are DERIVED from
declared SYNTHETIC inputs only.

Channels (WO-G2 4.3/4.4 as read by this reproduction):
  C01 persistence window duration          C08 failure-boundary margin (only if supplied)
  C02 observed perturbation-event count    C09 recorded artifact (node) count
  C03 magnitudes by category               C10 established independent-origin count
  C04 category diversity                   C11 lineage relations (edges, as supplied)
  C05 generator dependence                 C12 statistical-model output (only if declared)
  C06 event rate over covered time-at-risk C13 transmission / content retention
  C07 recovery                             C14 unresolved variables
"""
import math
from fractions import Fraction

from .common import F, fnum, channel, canonical

INSTRUMENT = "SIM-MG-002"
CHANNELS = [f"MG002-C{i:02d}" for i in range(1, 15)]


# ---------------------------------------------------------------- interval helpers

def _iv(lst):
    return [(F(d["start"]), F(d["end"])) for d in (lst or []) if d.get("start") is not None
            and d.get("end") is not None]


def _merge(ivs):
    out = []
    for a, b in sorted(i for i in ivs if i[1] > i[0]):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _length(ivs):
    return sum((b - a for a, b in _merge(ivs)), Fraction(0))


def _intersect(x, y):
    out = []
    for a, b in _merge(x):
        for c, d in _merge(y):
            lo, hi = max(a, c), min(b, d)
            if hi > lo:
                out.append((lo, hi))
    return _merge(out)


def _ivjson(ivs):
    return [{"start": fnum(a), "end": fnum(b)} for a, b in ivs]


def _inside(t, ivs):
    return any(a <= t < b for a, b in ivs)


# ---------------------------------------------------------------- not executed

def _not_executed(inp, reason_code, detail):
    """Requested analysis has no implementation here: the run is NOT_EXECUTED.

    PROPOSED (WO-G2 2.3): an unexecuted analytical extension is classified PROPOSED, not VOID;
    nothing is measured, so every measured_value is null.
    """
    chans = {c: channel(c, None, validity_status="NOT_ASSESSED", outcome_status="NOT_EXECUTED",
                        evidence_classification="PROPOSED", reason_code=reason_code)
             for c in CHANNELS}
    return {"instrument_identifier": INSTRUMENT, "execution_status": "NOT_EXECUTED",
            "channels": chans,
            "raw": {"blockers": [{"reason_code": reason_code, "detail": detail}],
                    "input": inp}}


# ---------------------------------------------------------------- statistical model

def _brownian_contrasts(sm):
    """Felsenstein (1985) independent contrasts on a declared rooted bifurcating tree.

    Returns (status, value). status in DECLARED_OK, BLOCKED_MISSING_LENGTHS, INVALID_MODEL.
    """
    if sm.get("character_change_model") != "BROWNIAN_MOTION" or \
            str(sm.get("applicability_status", "")).startswith("INCOMPATIBLE"):
        return "INVALID_MODEL", None
    edges = sm.get("edges") or []
    lengths = {}
    for e in edges:
        bl = e.get("branch_length")
        if bl is None:
            return "BLOCKED_MISSING_LENGTHS", None
        bl = F(bl)
        if bl <= 0:
            return "BLOCKED_MISSING_LENGTHS", None
        lengths[e["child_identifier"]] = bl
    if sm.get("applicability_status") == "MISSING_REQUIRED_LENGTHS":
        return "BLOCKED_MISSING_LENGTHS", None
    nodes = {n["node_identifier"]: n for n in sm.get("nodes") or []}
    root = sm.get("root_identifier")
    rate = F((sm.get("brownian_rate") or {}).get("value", 1))
    contrasts = []

    def post(nid):
        """Return (value, extra_branch_variance) for a subtree in tree-time units."""
        n = nodes[nid]
        kids = n.get("ordered_children") or []
        if not kids:
            return F(n["tip_value"]), Fraction(0)
        if len(kids) != 2:
            raise ValueError("NOT_BIFURCATING")
        (x1, d1), (x2, d2) = post(kids[0]), post(kids[1])
        v1 = lengths[kids[0]] + d1
        v2 = lengths[kids[1]] + d2
        raw = x1 - x2
        var = v1 + v2
        recon = (x1 / v1 + x2 / v2) / (1 / v1 + 1 / v2)
        prop = v1 * v2 / (v1 + v2)
        contrasts.append({
            "node_identifier": nid,
            "raw_difference": fnum(raw),
            "variance": fnum(var * rate),
            "standardized_value": float(raw) / math.sqrt(float(var * rate)),
            "reconstructed_value": fnum(recon),
            "propagated_variance": fnum(prop),
        })
        return recon, prop

    post(root)
    for c in contrasts:  # integral standardized values stay integers
        sv = c["standardized_value"]
        if float(sv).is_integer():
            c["standardized_value"] = int(sv)
    # Tip covariance under Brownian motion: shared root-to-tip path length times rate.
    parent = {e["child_identifier"]: e["parent_identifier"] for e in edges}

    def path(nid):
        p = []
        while nid in parent:
            p.append(nid)
            nid = parent[nid]
        return p

    tips = []

    def order(nid):
        kids = nodes[nid].get("ordered_children") or []
        if not kids:
            tips.append(nid)
        for k in kids:
            order(k)

    order(root)
    cov = []
    for a in tips:
        pa = set(path(a))
        row = []
        for b in tips:
            shared = pa & set(path(b))
            row.append(fnum(sum((lengths[s] for s in shared), Fraction(0)) * rate))
        cov.append(row)
    return "DECLARED_OK", {
        "tip_count": len(tips),
        "tip_identifiers": tips,
        "contrast_count": len(contrasts),
        "contrasts": contrasts,
        "tip_covariance_matrix": cov,
        "effective_sample_size": None,
        "effective_sample_size_reason": "Contrast count is not an independent-origin or "
                                        "effective-sample-size estimate (WO-G2 4.6 F05).",
    }


# ---------------------------------------------------------------- main

def run(inp):
    inp = canonical(inp)
    sm = inp.get("statistical_model")
    if sm and sm.get("implementation_status") == "NOT_IMPLEMENTED":
        return _not_executed(inp, "STATISTICAL_MODEL_NOT_IMPLEMENTED", sm.get("model_identifier"))

    per = inp.get("persistence") or {}
    mon = inp.get("monitoring") or {}
    exp_ = inp.get("exposure") or {}
    prov = inp.get("provenance") or {}
    fb = inp.get("failure_boundary")
    win = per.get("window") or {}
    tu = win.get("time_units")
    w0, w1 = F(win.get("start")), F(win.get("end"))
    window = [(w0, w1)]
    window_len = w1 - w0

    # ---- persistence (C01)
    op_cov = _iv(per.get("operational_monitoring_coverage")) or window
    per_gaps = _merge(_iv(per.get("observation_gaps")))
    observed_operational = _length(_intersect(op_cov, window))
    gap_dur = _length(per_gaps)
    rc = per.get("right_censoring") or {}
    lt = per.get("left_truncation") or {}
    continuity_unresolved = bool(per_gaps) or bool(per.get("known_interruptions"))
    c01 = channel(
        "MG002-C01", fnum(window_len), physical_units=tu,
        uncertainty=per.get("uncertainty"), measurement_resolution=per.get("measurement_resolution"),
        observation_boundary=win,
        assumptions=[per.get("criterion"), per.get("failure_definition")],
        validity_status="PARTIAL" if continuity_unresolved else "VALID_WITHIN_SCOPE",
        outcome_status="WINDOW_DURATION_CONTINUITY_UNRESOLVED" if continuity_unresolved
        else "DURATION_MEASURED_WITHIN_WINDOW",
        unresolved_variables=["operational state during observation gaps"] if continuity_unresolved else [],
        evidence_classification="DERIVED")

    # ---- monitoring coverage
    mcov = _merge(_intersect(_iv(mon.get("coverage_intervals")), window))
    mgaps = _merge(_iv(mon.get("gap_intervals")))
    covered = _length(mcov)
    mgap_dur = _length(mgaps)
    coverage_fraction = (covered / window_len) if window_len else None
    complete_monitoring = (coverage_fraction == 1 and not mgaps
                           and mon.get("sensitivity_status") == "ESTABLISHED_WITHIN_DECLARED_SCOPE"
                           and str(mon.get("event_inventory_completeness", "")).startswith("COMPLETE"))

    # ---- events
    events = exp_.get("events") or []
    n_ev = len(events)
    risk = _iv(exp_.get("risk_intervals")) or window
    at_risk = _intersect(_intersect(risk, mcov), op_cov)
    at_risk_len = _length(at_risk)
    outcomes = [e.get("outcome") for e in events]
    survived = sum(o == "SURVIVED" for o in outcomes)
    failed = sum(o == "FAILED" for o in outcomes)
    unobs_outcome = sum(o not in ("SURVIVED", "FAILED") for o in outcomes)

    # C02 event count
    if n_ev == 0 and complete_monitoring:
        c02_out, c02_val = "ABSENT_AT_SENSITIVITY", "VALID_WITHIN_SCOPE"
    elif n_ev == 0:
        c02_out, c02_val = "NONE_RECORDED_IN_COVERED_INTERVALS", "PARTIAL"
    else:
        c02_out = "OBSERVED_WITHIN_COVERED_INTERVALS"
        c02_val = "VALID_WITHIN_SCOPE" if complete_monitoring else "PARTIAL"
    c02 = channel("MG002-C02", n_ev, physical_units="event", observation_boundary=_ivjson(mcov),
                  measurement_resolution=mon.get("temporal_resolution"),
                  assumptions=[exp_.get("event_segmentation_rule")],
                  validity_status=c02_val, outcome_status=c02_out,
                  unresolved_variables=["events during monitoring gaps"] if mgaps else [],
                  evidence_classification="DERIVED")

    # C03 magnitudes by category
    taxonomy = exp_.get("category_taxonomy")
    mags_known = all(e.get("category") is not None and (e.get("magnitude") or {}).get("value") is not None
                     for e in events)
    if events and not mags_known:
        c03 = channel("MG002-C03", None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                      evidence_classification="VOID", reason_code="EVENT_MAGNITUDE_OR_CATEGORY_UNKNOWN")
    else:
        cats = list(taxonomy or [])
        for e in events:
            if e["category"] not in cats:
                cats.append(e["category"])
        by = []
        for cat in cats:
            evs = [e for e in events if e["category"] == cat]
            if not evs:
                continue
            units = sorted({e["magnitude"]["units"] for e in evs})
            by.append({"category": cat, "magnitudes": [e["magnitude"]["value"] for e in evs],
                       "units": units[0] if len(units) == 1 else units})
        c03 = channel("MG002-C03", {"by_category": by}, validity_status="VALID_WITHIN_SCOPE",
                      outcome_status="MAGNITUDES_REPORTED_BY_CATEGORY",
                      evidence_classification="DERIVED")

    # C04 category diversity
    if taxonomy is None:
        c04 = channel("MG002-C04", None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                      evidence_classification="VOID", reason_code="CATEGORY_TAXONOMY_NOT_DECLARED")
    else:
        counts = {}
        for e in events:
            counts[e["category"]] = counts.get(e["category"], 0) + 1
        c04 = channel("MG002-C04", {"category_counts": counts,
                                    "observed_category_count": len(counts),
                                    "novel_categories": list(exp_.get("novel_categories") or [])},
                      physical_units="category", validity_status="VALID_WITHIN_SCOPE",
                      outcome_status="CATEGORY_COUNTS_REPORTED", evidence_classification="DERIVED")

    # C05 generator dependence
    dep = exp_.get("dependence_evidence") or {}
    gen_counts = {}
    for e in events:
        g = e.get("generator_identifier")
        if g is not None:
            gen_counts[g] = gen_counts.get(g, 0) + 1
    unknown_gen = sum(e.get("generator_identifier") is None for e in events)
    if n_ev == 0:
        c05 = channel("MG002-C05", {"dependence_status": "NO_OBSERVED_EVENTS",
                                    "shared_generator_count": 0, "generator_event_counts": {}},
                      validity_status="VALID_WITHIN_SCOPE", outcome_status="NO_OBSERVED_EVENTS",
                      evidence_classification="DERIVED")
    elif dep.get("status") != "ESTABLISHED" or unknown_gen:
        c05 = channel("MG002-C05", None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                      evidence_classification="VOID", reason_code="GENERATOR_DEPENDENCE_NOT_ESTABLISHED")
    else:
        c05 = channel("MG002-C05", {"dependence_status": dep.get("classification"),
                                    "shared_generator_count": sum(v >= 2 for v in gen_counts.values()),
                                    "generator_event_counts": gen_counts},
                      evidence_references=dep.get("evidence_references"),
                      validity_status="VALID_WITHIN_SCOPE", outcome_status="DEPENDENCE_DECLARED_AND_REPORTED",
                      evidence_classification="DERIVED")

    # C06 rate over covered time at risk
    ev_in_cov = sum(_inside(F(e["onset"]), at_risk) for e in events)
    rate = (Fraction(ev_in_cov) / at_risk_len) if at_risk_len else None
    c06 = channel("MG002-C06", float(rate) if rate is not None else None,
                  physical_units=f"event/{tu}", measurement_resolution=mon.get("temporal_resolution"),
                  observation_boundary=_ivjson(at_risk),
                  validity_status="VALID_WITHIN_SCOPE" if coverage_fraction == 1 else "PARTIAL",
                  outcome_status="RATE_OVER_COVERED_TIME_AT_RISK" if rate is not None else "VOID",
                  unresolved_variables=["events in uncovered intervals"] if coverage_fraction != 1 else [],
                  evidence_classification="DERIVED" if rate is not None else "VOID")

    # C07 recovery
    rec = [e.get("recovery") or {} for e in events]
    unobs_rec = sum(r.get("status") not in ("RECOVERED", "INCOMPLETE") for r in rec)
    if n_ev == 0:
        c07 = channel("MG002-C07", None, validity_status="NOT_ASSESSED", outcome_status="NO_OBSERVED_EVENTS",
                      evidence_classification="VOID")
    else:
        c07 = channel("MG002-C07", {
            "recovered_event_count": sum(r.get("status") == "RECOVERED" for r in rec),
            "incomplete_recovery_event_count": sum(r.get("status") == "INCOMPLETE" for r in rec),
            "unobserved_recovery_event_count": unobs_rec,
            "recovery_times": [r.get("recovery_time") for r in rec if r.get("status") == "RECOVERED"],
            "residual_state_changes": [r.get("residual_state_change") for r in rec
                                       if r.get("status") in ("RECOVERED", "INCOMPLETE")],
        }, physical_units=tu,
            validity_status="VALID_WITHIN_SCOPE" if unobs_rec == 0 else "PARTIAL",
            outcome_status="RECOVERY_REPORTED" if unobs_rec < n_ev else "RECOVERY_UNOBSERVED",
            evidence_classification="DERIVED")

    # C08 failure boundary margin
    fb_ok = bool(fb) and fb.get("established") is True and fb.get("threshold") is not None \
        and fb.get("current_state") is not None
    if not fb_ok:
        c08 = channel("MG002-C08", None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                      evidence_classification="VOID", reason_code="FAILURE_BOUNDARY_NOT_SUPPLIED")
    else:
        th, cs = F(fb["threshold"]), F(fb["current_state"])
        margin = th - cs if fb.get("failure_direction") == "ABOVE_THRESHOLD" else cs - th
        u = fb.get("uncertainty") or {}
        half = F(u.get("threshold", 0)) + F(u.get("current_state", 0))
        c08 = channel("MG002-C08", fnum(margin), physical_units=fb.get("units"),
                      uncertainty={"kind": "bounded_interval", "lower": fnum(margin - half),
                                   "upper": fnum(margin + half), "units": fb.get("units")},
                      measurement_resolution=fb.get("measurement_resolution"),
                      evidence_references=fb.get("evidence_references"),
                      validity_status="VALID_WITHIN_SCOPE", outcome_status="MARGIN_TO_DECLARED_BOUNDARY",
                      evidence_classification="DERIVED")

    # ---- provenance (C09..C11, C13)
    nodes = prov.get("nodes") or []
    edges = prov.get("edges") or []
    by_id = {n["node_identifier"]: n for n in nodes}
    oe = prov.get("originating_events") or []
    og = prov.get("origin_group_assignments") or []
    ie = prov.get("independence_evidence") or {}
    established_indep = ie.get("status") == "ESTABLISHED"

    def parents_known(n):
        ps = n.get("parent_identifiers")
        return ps is not None and all(p is not None for p in ps)

    dependents = [n for n in nodes if parents_known(n) and n.get("parent_identifiers")
                  and n.get("originating_event_identifier") is None]
    unknown_parent = [n for n in nodes if not parents_known(n)]
    origin_groups = []
    for a in og:
        g = a.get("origin_group_identifier")
        if g is not None and g not in origin_groups:
            origin_groups.append(g)
    if established_indep:
        declared = set(x for s in ie.get("independent_group_sets") or [] for x in s)
        indep = [g for g in origin_groups if g in declared]
        unresolved = len(unknown_parent)
        bounds = {"lower": len(indep), "upper": len(indep)}
    else:
        indep = None
        unresolved = len(nodes) - len(dependents)
        ub = prov.get("unknown_origin_bounds_assumptions") or {}
        lower = 1 if (nodes and ub.get("minimum_one_origin_per_nonempty_inventory")) else 0
        upper = len(nodes) if ub.get("maximum_one_origin_per_artifact") else None
        bounds = {"lower": lower, "upper": upper}
    recorded_oe = 0 if not nodes else (len(oe) if oe else None)

    c09 = channel("MG002-C09", len(nodes), physical_units="artifact",
                  validity_status="VALID_WITHIN_SCOPE", outcome_status="ARTIFACTS_COUNTED",
                  evidence_classification="DERIVED")
    if established_indep:
        c10 = channel("MG002-C10", len(indep), physical_units="independent origin",
                      evidence_references=ie.get("evidence_references"),
                      assumptions=[ie.get("basis")],
                      validity_status="VALID_WITHIN_SCOPE", outcome_status="ESTABLISHED_WITHIN_SCOPE",
                      evidence_classification="DERIVED")
    else:
        c10 = channel("MG002-C10", None, uncertainty={"kind": "bounds", **bounds},
                      validity_status="NOT_ASSESSED", outcome_status="VOID",
                      evidence_classification="VOID", reason_code="INDEPENDENCE_NOT_ESTABLISHED")
    c11 = channel("MG002-C11", {"edges": edges, "multi_parent_node_identifiers":
                                [n["node_identifier"] for n in nodes
                                 if len(n.get("parent_identifiers") or []) >= 2]},
                  validity_status="VALID_WITHIN_SCOPE" if prov.get("completeness") == "COMPLETE"
                  else "PARTIAL", outcome_status="RELATIONS_AS_SUPPLIED",
                  evidence_classification="DERIVED")

    children = {}
    for e in edges:
        children.setdefault(e["parent_identifier"], []).append(e["child_identifier"])
    depth_memo = {}

    def depth(nid, seen=()):
        if nid in depth_memo:
            return depth_memo[nid]
        n = by_id.get(nid)
        ps = [p for p in (n.get("parent_identifiers") or []) if p in by_id] if n else []
        d = 0 if not ps else 1 + max(depth(p, seen + (nid,)) for p in ps if p not in seen)
        depth_memo[nid] = d
        return d

    max_depth = max((depth(n["node_identifier"]) for n in nodes), default=0)
    terminals = [n for n in nodes if n["node_identifier"] not in children]
    ext_add = sum(bool(t.get("externally_verified_addition"))
                  for n in nodes for t in n.get("transformation_history") or [])
    novel = sum(bool(n.get("novel_independently_acquired_information")) for n in nodes)
    cm = prov.get("content_metric") or {}
    c13 = channel("MG002-C13", {
        "maximum_transmission_depth": max_depth,
        "terminal_node_identifiers": [n["node_identifier"] for n in terminals],
        "terminal_content_values": [n.get("content_value") for n in terminals],
        "externally_verified_addition_count": ext_add,
        "novel_information_event_count": novel,
        "transmission_media": sorted({n.get("transmission_medium") for n in nodes
                                      if n.get("transmission_medium") is not None}),
    }, physical_units=cm.get("units"), measurement_resolution=cm.get("measurement_resolution"),
        assumptions=[prov.get("medium_independence_rule")],
        validity_status="VALID_WITHIN_SCOPE", outcome_status="CONTENT_RETENTION_AS_SUPPLIED",
        evidence_classification="DERIVED")

    # ---- C12 statistical model
    sm_status = None
    if not sm:
        c12 = channel("MG002-C12", None, validity_status="NOT_ASSESSED",
                      outcome_status="NO_STATISTICAL_MODEL", evidence_classification="VOID")
    elif sm.get("model_identifier") == "BROWNIAN_INDEPENDENT_CONTRASTS":
        sm_status, val = _brownian_contrasts(sm)
        if sm_status == "DECLARED_OK":
            c12 = channel("MG002-C12", val, physical_units=sm.get("character_units"),
                          assumptions=sm.get("assumptions"),
                          evidence_references=sm.get("evidence_references"),
                          validity_status="VALID_WITHIN_SCOPE", outcome_status="CONTRASTS_COMPUTED",
                          evidence_classification="DERIVED")
        elif sm_status == "BLOCKED_MISSING_LENGTHS":
            c12 = channel("MG002-C12", None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                          evidence_classification="VOID", reason_code="BRANCH_LENGTHS_MISSING")
        else:
            c12 = channel("MG002-C12", None, validity_status="INVALID",
                          outcome_status="MODEL_INCOMPATIBLE", evidence_classification="VOID",
                          reason_code="CHARACTER_MODEL_INCOMPATIBLE_WITH_BROWNIAN_CONTRASTS")
    else:
        sm_status = "UNSUPPORTED_MODEL"
        c12 = channel("MG002-C12", None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                      evidence_classification="VOID", reason_code="UNSUPPORTED_MODEL")

    # ---- C14 unresolved variables
    missing_exposure = _merge(_iv(mon.get("gap_intervals")) + per_gaps)
    c14 = channel("MG002-C14", {
        "failure_boundary_established": fb_ok,
        "unresolved_lineage_record_count": unresolved,
        "missing_exposure_intervals": _ivjson(missing_exposure),
        "unknown_magnitude_event_count": sum((e.get("magnitude") or {}).get("value") is None for e in events),
        "unknown_generator_event_count": unknown_gen,
        "unobserved_recovery_event_count": unobs_rec,
    }, validity_status="VALID_WITHIN_SCOPE", outcome_status="UNRESOLVED_VARIABLES_LISTED",
        evidence_classification="DERIVED")

    # ---- overlap
    ev_iv = [(F(e["onset"]), F(e["onset"]) + F(e["duration"])) for e in events]
    pairs, ov = 0, []
    for i in range(len(ev_iv)):
        for j in range(i + 1, len(ev_iv)):
            lo, hi = max(ev_iv[i][0], ev_iv[j][0]), min(ev_iv[i][1], ev_iv[j][1])
            if hi > lo:
                pairs += 1
                ov.append((lo, hi))

    chans = [c01, c02, c03, c04, c05, c06, c07, c08, c09, c10, c11, c12, c13, c14]
    requested = inp.get("requested_analysis")
    if requested not in (None, "DESCRIPTIVE") and sm_status not in (None, "DECLARED_OK"):
        execution_status = "BLOCKED"
    else:
        execution_status = "EXECUTED"
    raw = {
        "persistence": {
            "window_duration": fnum(window_len),
            "observed_operational_time": fnum(observed_operational),
            "observation_gap_duration": fnum(gap_dur),
            "right_censored": bool(rc.get("present")),
            "right_censoring_time": rc.get("time"),
            "left_truncated": bool(lt.get("present")),
            "termination_observed": bool(per.get("termination_observed")),
            "termination_time": per.get("termination_time"),
            "time_units": tu,
        },
        "monitoring": {
            "covered_duration": fnum(covered),
            "gap_duration": fnum(mgap_dur),
            "coverage_fraction": float(coverage_fraction) if coverage_fraction is not None else None,
        },
        "exposure": {
            "event_count": n_ev,
            "survived_count": survived,
            "failed_count": failed,
            "unobserved_outcome_count": unobs_outcome,
            "covered_time_at_risk": fnum(at_risk_len),
            "overlap_pair_count": pairs,
            "overlap_duration_union": fnum(_length(ov)),
            "occupied_duration_union": fnum(_length(ev_iv)),
        },
        "provenance": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "multi_parent_node_count": sum(len(n.get("parent_identifiers") or []) >= 2 for n in nodes),
            "recorded_observation_event_count": recorded_oe,
            "identified_origin_count": len(origin_groups),
            "established_dependent_record_count": len(dependents),
            "unresolved_lineage_record_count": unresolved,
            "origin_count_bounds": bounds,
            "independence_status": ie.get("status"),
        },
        "statistical_model": {"status": sm_status} if sm else None,
        "blockers": [] if execution_status == "EXECUTED" else [{"reason_code": sm_status}],
        "input": inp,
    }
    return {"instrument_identifier": INSTRUMENT, "execution_status": execution_status,
            "channels": {c["channel_identifier"]: c for c in chans}, "raw": raw}
