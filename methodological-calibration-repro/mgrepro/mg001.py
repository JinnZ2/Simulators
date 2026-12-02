"""SIM-MG-001 residual identifiability (WO-G2 section 3). Independent reproduction. PROPOSED.

Computes from the case input only. Never reads provenance.synthetic_construction_record.
"""
import itertools
import json
import sys
from fractions import Fraction

from .common import F, fs, fnum, channel, blocked_result, rank_and_basis, solve_square

INSTRUMENT = "SIM-MG-001"
CHANNELS = tuple(f"MG001-C0{i}" for i in range(1, 10))


def _interval(meas):
    unc = meas.get("uncertainty") or {}
    iv = unc.get("interval")
    if iv is None:
        v = F(meas["value"])
        return v, v
    return F(iv[0]), F(iv[1])


def _window_established(w):
    if not w:
        return False
    return F(w.get("coverage_fraction", "0")) == 1 and not w.get("gaps")


def run(inp):
    req = inp.get("source_request")
    if req is not None and req.get("acquisition_status") != "ACQUIRED":
        return blocked_result(INSTRUMENT, CHANNELS, inp, "SOURCE_NOT_ACQUIRED",
                              execution_status="NOT_EXECUTED",
                              detail="source_request.acquisition_status=" + str(req.get("acquisition_status")))
    cv = inp.get("control_volume") or {}
    if not cv.get("spatial_boundary"):
        return blocked_result(INSTRUMENT, CHANNELS, inp, "MISSING_CONTROL_VOLUME_BOUNDARY")
    meas = {m["measurement_identifier"]: m for m in inp.get("measurements") or []}
    bal = inp.get("balance") or {}
    needed = list(bal.get("inflow_measurement_identifiers") or []) + \
        list(bal.get("outflow_measurement_identifiers") or [])
    if bal.get("accumulation_measurement_identifier"):
        needed.append(bal["accumulation_measurement_identifier"])
    missing = [m for m in needed if m not in meas]
    if missing or not needed:
        return blocked_result(INSTRUMENT, CHANNELS, inp, "MISSING_BALANCE_MEASUREMENT", detail=missing)
    qunits = (inp.get("quantity") or {}).get("physical_units")
    bad_units = [m for m in needed if meas[m].get("physical_units") != qunits]
    if bad_units:
        return blocked_result(INSTRUMENT, CHANNELS, inp, "UNIT_MISMATCH", detail=bad_units)

    # C01/C02: residual and its interval (signed interval arithmetic).
    R = Fraction(0)
    lo = Fraction(0)
    hi = Fraction(0)
    for m in bal.get("inflow_measurement_identifiers") or []:
        a, b = _interval(meas[m]); R += F(meas[m]["value"]); lo += a; hi += b
    outs = list(bal.get("outflow_measurement_identifiers") or [])
    if bal.get("accumulation_measurement_identifier"):
        outs.append(bal["accumulation_measurement_identifier"])
    for m in outs:
        a, b = _interval(meas[m]); R -= F(meas[m]["value"]); lo -= b; hi -= a
    res_resolution = max([F(meas[m].get("measurement_resolution") or 0) for m in needed] or [Fraction(0)])

    model = inp.get("model") or {}
    params = list(model.get("parameter_identifiers") or [])
    domains = model.get("parameter_domains") or {}
    unc_model = inp.get("uncertainty_model") or {}

    # Observations: coefficient rows and observed intervals.
    obs = []
    for o in inp.get("observations") or []:
        if not o.get("admissible_for_analysis", False):
            continue
        mf = o.get("measured_from") or {}
        if mf.get("kind") == "BALANCE":
            nom, a, b, res = R, lo, hi, res_resolution
            meas_id = None
        else:
            meas_id = mf.get("measurement_identifier")
            if meas_id not in meas:
                return blocked_result(INSTRUMENT, CHANNELS, inp, "MISSING_OBSERVATION_MEASUREMENT", detail=meas_id)
            m = meas[meas_id]
            nom = F(m["value"]); a, b = _interval(m); res = F(m.get("measurement_resolution") or 0)
        coef = [F((o.get("coefficients") or {}).get(p, "0")) for p in params]
        obs.append({"id": o["observation_identifier"], "kind": mf.get("kind"), "measurement": meas_id,
                    "coef": coef, "offset": F(o.get("offset") or 0), "nominal": nom, "lo": a, "hi": b,
                    "resolution": res, "roots": list(o.get("lineage_roots") or []),
                    "window": o.get("observation_window")})

    def predict(theta, ob):
        return sum(c * t for c, t in zip(ob["coef"], theta)) + ob["offset"]

    def assess(cand, use_obs):
        pv = cand.get("parameter_values") or {}
        if any(p not in pv or pv[p] is None for p in params):
            return {"status": "VOID", "reason_code": "MISSING_PARAMETER_VALUE", "evidence": []}
        theta = [F(pv[p]) for p in params]
        evidence = []
        for p, t in zip(params, theta):
            d = domains.get(p)
            if d and (t < F(d["lower"]) or t > F(d["upper"])):
                evidence.append({"kind": "DOMAIN", "parameter_identifier": p, "value": fs(t)})
        for con in cand.get("physical_feasibility_constraints") or []:
            p = con["parameter_identifier"]; v = F(con["value"]); t = theta[params.index(p)]
            ok = {"greater_or_equal": t >= v, "less_or_equal": t <= v, "greater": t > v,
                  "less": t < v, "equal": t == v}.get(con["operator"])
            if ok is False:
                evidence.append({"kind": "FEASIBILITY", "parameter_identifier": p, "value": fs(t)})
        unresolved = []
        for ob in use_obs:
            y = predict(theta, ob)
            if ob["lo"] <= y <= ob["hi"]:
                continue
            dist = ob["lo"] - y if y < ob["lo"] else y - ob["hi"]
            rec = {"kind": "OBSERVATION", "observation_identifier": ob["id"], "predicted": fs(y),
                   "observed_interval": [fs(ob["lo"]), fs(ob["hi"])], "distance": fs(dist),
                   "resolution": fs(ob["resolution"])}
            if ob["resolution"] == 0 or dist >= ob["resolution"]:
                evidence.append(rec)
            else:
                unresolved.append(rec)
        if evidence:
            return {"status": "INCOMPATIBLE_WITH_DECLARED_MODEL", "evidence": evidence, "theta": theta}
        if unresolved:
            return {"status": "NOT_DISCRIMINATED", "evidence": unresolved, "theta": theta,
                    "reason_code": "OUTSIDE_INTERVAL_BY_LESS_THAN_RESOLUTION"}
        return {"status": "COMPATIBLE", "evidence": [], "theta": theta}

    inv = inp.get("candidate_inventory") or {}
    cands = list(inv.get("candidates") or [])
    records = {}
    for c in cands:
        records[c["candidate_identifier"]] = assess(c, obs)
    compat = sorted(k for k, r in records.items() if r["status"] in ("COMPATIBLE", "NOT_DISCRIMINATED"))
    # Compatible candidates whose predictions differ on an available observation are not discriminated.
    pairs = []
    for x, y in itertools.combinations(compat, 2):
        tx, ty = records[x]["theta"], records[y]["theta"]
        pairs.append([x, y])
        if any(predict(tx, ob) != predict(ty, ob) for ob in obs):
            for k in (x, y):
                if records[k]["status"] == "COMPATIBLE":
                    records[k]["status"] = "NOT_DISCRIMINATED"
                    records[k]["reason_code"] = "PREDICTIONS_DIFFER_WITHIN_OBSERVED_INTERVALS"
    pairs.sort()
    all_ids = sorted(records)
    distinguishable = sorted([x, y] for x, y in itertools.combinations(all_ids, 2) if [x, y] not in pairs)

    # C05 structural identifiability.
    rows = [ob["coef"] for ob in obs]
    rank, basis_idx = rank_and_basis(rows) if rows else (0, [])
    nullity = len(params) - rank
    nominal_solution = None
    solution_intervals = None
    if rows and nullity == 0:
        A = [obs[i]["coef"] for i in basis_idx]
        y = [obs[i]["nominal"] - obs[i]["offset"] for i in basis_idx]
        x, Ainv = solve_square(A, y)
        nominal_solution = {p: fs(v) for p, v in zip(params, x)}
        # Outer enclosure: intersect the interval solutions of every nonsingular square row subset.
        enc = None
        for sub in itertools.combinations(range(len(obs)), len(params)):
            Asub = [obs[i]["coef"] for i in sub]
            if rank_and_basis(Asub)[0] < len(params):
                continue
            _, Ai = solve_square(Asub, [Fraction(0)] * len(params))
            ivs = []
            for i in range(len(params)):
                l = h = Fraction(0)
                for j, oi in enumerate(sub):
                    w = Ai[i][j]
                    a, b = obs[oi]["lo"] - obs[oi]["offset"], obs[oi]["hi"] - obs[oi]["offset"]
                    l += w * (a if w >= 0 else b); h += w * (b if w >= 0 else a)
                ivs.append((l, h))
            enc = ivs if enc is None else [(max(p[0], q[0]), min(p[1], q[1])) for p, q in zip(enc, ivs)]
        solution_intervals = {p: [fs(a), fs(b)] for p, (a, b) in zip(params, enc)}
    # Null-space basis (rational) for reporting.
    null_basis = _null_basis(rows, len(params)) if rows else []
    equivalence = {}
    for k in all_ids:
        r = records[k]
        if "theta" not in r:
            continue
        sig = tuple(predict(r["theta"], ob) for ob in obs)
        equivalence.setdefault(sig, []).append(k)
    eq_classes = sorted(sorted(v) for v in equivalence.values())

    # C06 practical discrimination.
    if len(compat) == 1:
        practical = "DISCRIMINATED_WITHIN_DECLARED_INVENTORY"
    elif len(compat) == 0:
        practical = "NO_COMPATIBLE_CANDIDATE_IN_DECLARED_INVENTORY"
    else:
        practical = "NOT_DISCRIMINATED"
    disc = inp.get("discrimination") or {}
    requests = list(disc.get("observation_requests") or [])
    min_sep = None
    for x, y in pairs:
        d = [a - b for a, b in zip(records[x]["theta"], records[y]["theta"])]
        seps = [abs(sum(F(rq["coefficients"].get(p, "0")) * dv for p, dv in zip(params, d))) for rq in requests]
        if seps:
            s = max(seps)
            min_sep = s if min_sep is None else min(min_sep, s)
    detection = {}
    for i, p in enumerate(params):
        direct = [ob for ob in obs if ob["kind"] == "MEASUREMENT" and ob["offset"] == 0 and
                  all((c == 1) if j == i else (c == 0) for j, c in enumerate(ob["coef"]))]
        if not direct:
            detection[p] = "VOID"
            continue
        ob = direct[0]
        m = meas[ob["measurement"]]
        sens = F(m.get("detection_sensitivity")) if m.get("detection_sensitivity") is not None else None
        if sens is None or not _window_established(m.get("observation_window")):
            detection[p] = "VOID"
        elif -sens <= ob["lo"] and ob["hi"] <= sens:
            detection[p] = "ABSENT_AT_SENSITIVITY"
        elif ob["lo"] > 0 or ob["hi"] < 0:
            detection[p] = "DETECTED_ABOVE_SENSITIVITY"
        else:
            detection[p] = "NOT_RESOLVED_AT_SENSITIVITY"

    # C07 independent evidence contribution.
    declared = {d["source_identifier"]: d for d in disc.get("independent_source_declarations") or []
                if not d.get("shared_calibration_or_upstream_data", True)}
    balance_roots = set(r for ob in obs if ob["kind"] == "BALANCE" for r in ob["roots"])
    groups = set()
    undeclared = []
    if balance_roots:
        groups.add("BALANCE")
    for ob in obs:
        for r in ob["roots"]:
            if r in balance_roots:
                continue
            if r in declared:
                groups.add(r)
            elif r not in undeclared:
                undeclared.append(r)
    base_obs = [ob for ob in obs if ob["kind"] == "BALANCE"]
    base_rank = rank_and_basis([ob["coef"] for ob in base_obs])[0] if base_obs else 0
    base_compat = sorted(k for k, c in zip([c["candidate_identifier"] for c in cands], cands)
                         if assess(c, base_obs)["status"] in ("COMPATIBLE", "NOT_DISCRIMINATED"))
    added_origins = len(groups) - (1 if "BALANCE" in groups else 0)

    # Noise reduction from repeated observations.
    repeated = len(obs) > 1 and len(groups) <= 1
    cov = unc_model.get("covariance") or {}
    if repeated:
        noise = {"status": "NOT_JUSTIFIED_FOR_DEPENDENT_REPEATS", "factor": "1",
                 "covariance_status": cov.get("status"),
                 "repeated_observation_noise_model": unc_model.get("repeated_observation_noise_model")}
    else:
        noise = {"status": "NOT_APPLIED", "factor": "1", "covariance_status": cov.get("status"),
                 "repeated_observation_noise_model": unc_model.get("repeated_observation_noise_model")}

    # C08 unrepresented mechanism coverage.
    unresolved_terms = []
    for t in (model.get("unrepresented_terms") or []) + (bal.get("known_unmeasured_exchanges") or []):
        if t.get("value") is None and t["term_identifier"] not in unresolved_terms:
            unresolved_terms.append(t["term_identifier"])
    unresolved_terms.sort()
    boundary = inv.get("inventory_boundary") or "OPEN_ENDED"
    unique = (boundary == "EXHAUSTIVE" and inv.get("completeness_verified") is True and
              not unresolved_terms and len(compat) == 1)

    # C09 proposed discriminating observations.
    proposals = []
    for rq in requests:
        separates = []
        for x, y in pairs:
            d = [a - b for a, b in zip(records[x]["theta"], records[y]["theta"])]
            if sum(F(rq["coefficients"].get(p, "0")) * dv for p, dv in zip(params, d)) != 0:
                separates.append([x, y])
        if separates:
            proposals.append({"request": rq, "separates_pairs": separates, "execution_status": "NOT_EXECUTED"})

    # C03 closure.
    pol = disc.get("closure_policy")
    if not pol or not pol.get("coverage_established"):
        closure = "VOID"
    else:
        z0, z1 = F(pol["zero_sensitivity_band"][0]), F(pol["zero_sensitivity_band"][1])
        closure = "CLOSURE_COMPATIBLE_AT_SENSITIVITY" if (lo <= z1 and hi >= z0) else "NONCLOSURE_DETECTED"

    window = cv.get("observation_window")
    scope = model.get("scope")
    ch = {}
    ch["MG001-C01"] = channel("MG001-C01", fnum(R), physical_units=qunits,
        uncertainty={"interval": [fs(lo), fs(hi)], "representation": unc_model.get("representation")},
        measurement_resolution=fs(res_resolution), observation_boundary=window, applicable_scope=scope,
        validity_status="VALID_WITHIN_SCOPE", outcome_status="MEASURED", evidence_classification="DERIVED",
        calculation={"sign_convention": bal.get("sign_convention"), "nominal": fs(R)})
    ch["MG001-C02"] = channel("MG001-C02", {
            "residual_interval": [fs(lo), fs(hi)], "half_width": fs((hi - lo) / 2), "nominal": fs(R),
            "propagation": unc_model.get("propagation"), "covariance_status": cov.get("status"),
            "systematic_coverage_complete": unc_model.get("systematic_coverage_complete"),
            "unbounded_systematic_terms": list(unc_model.get("unbounded_systematic_terms") or []),
            "measurement_intervals": {k: [fs(a), fs(b)] for k, (a, b) in ((k, _interval(meas[k])) for k in needed)}},
        physical_units=qunits, uncertainty={"interval": [fs(lo), fs(hi)]},
        measurement_resolution=fs(res_resolution), assumptions=unc_model.get("conditional_on"),
        validity_status="PARTIAL" if not unc_model.get("systematic_coverage_complete") else "VALID_WITHIN_SCOPE",
        outcome_status="INTERVAL_PROPAGATED", evidence_classification="DERIVED",
        unresolved_variables=list(unc_model.get("unbounded_systematic_terms") or []))
    ch["MG001-C03"] = channel("MG001-C03", {"residual_interval": [fs(lo), fs(hi)],
            "zero_sensitivity_band": (pol or {}).get("zero_sensitivity_band"),
            "mechanism_absence_established": False},
        physical_units=qunits, outcome_status=closure,
        validity_status="VALID_WITHIN_SCOPE" if closure != "VOID" else "NOT_ASSESSED",
        evidence_classification="DERIVED" if closure != "VOID" else "VOID")
    ch["MG001-C04"] = channel("MG001-C04", {
            "records": {k: {"status": r["status"], "evidence": r["evidence"],
                            "reason_code": r.get("reason_code"),
                            "active_terms": sorted(p for p, t in zip(params, r.get("theta", [])) if t != 0)}
                        for k, r in records.items()},
            "compatible_candidate_identifiers": compat, "forced_selection": None},
        physical_units=qunits, validity_status="VALID_WITHIN_SCOPE", outcome_status="ASSESSED",
        evidence_classification="DERIVED")
    ch["MG001-C05"] = channel("MG001-C05", {
            "model_class": model.get("model_class"), "parameter_identifiers": params,
            "observable_variables": list(model.get("observable_variables") or []),
            "parameter_dimension": len(params), "rank": rank, "nullity": nullity,
            "null_space_basis": [[fs(v) for v in vec] for vec in null_basis],
            "equivalence_classes": eq_classes,
            "structural_status": "STRUCTURALLY_IDENTIFIABLE_WITHIN_DECLARED_MODEL" if nullity == 0
                else "NOT_STRUCTURALLY_IDENTIFIABLE_WITHIN_DECLARED_MODEL",
            "nominal_solution": nominal_solution, "solution_intervals": solution_intervals,
            "applicability": model.get("nullspace_applicability")},
        applicable_scope=scope, validity_status="VALID_WITHIN_SCOPE", outcome_status="ASSESSED",
        evidence_classification="DERIVED")
    ch["MG001-C06"] = channel("MG001-C06", {
            "practical_status": practical, "unresolved_candidate_pairs": pairs,
            "distinguishable_candidate_pairs": distinguishable,
            "minimum_supplemental_separation": fs(min_sep), "observation_count": len(obs),
            "component_detection": detection,
            "intervention_coverage": disc.get("intervention_coverage"),
            "noise_conditions": unc_model.get("repeated_observation_noise_model")},
        measurement_resolution={k: m.get("measurement_resolution") for k, m in meas.items()},
        validity_status="VALID_WITHIN_SCOPE", outcome_status=practical, evidence_classification="DERIVED")
    ch["MG001-C07"] = channel("MG001-C07", {
            "recorded_observation_count": len(obs), "independent_lineage_count": len(groups),
            "added_independent_origin_count": added_origins,
            "undeclared_independence_roots": undeclared,
            "added_structural_rank": rank - base_rank,
            "independent_observation_direction_count": rank,
            "compatible_with_balance_only": base_compat, "compatible_with_all": compat,
            "removed_by_added_evidence": sorted(set(base_compat) - set(compat))},
        validity_status="VALID_WITHIN_SCOPE", outcome_status="ASSESSED", evidence_classification="DERIVED")
    ch["MG001-C08"] = channel("MG001-C08", {
            "inventory_boundary": boundary, "completeness_verified": inv.get("completeness_verified"),
            "omitted_mechanisms": [m.get("term_identifier") for m in inv.get("omitted_mechanisms") or []],
            "unresolved_terms": unresolved_terms,
            "unique_physical_attribution_established": unique},
        validity_status="VALID_WITHIN_SCOPE", outcome_status="ASSESSED", evidence_classification="DERIVED",
        unresolved_variables=unresolved_terms)
    ch["MG001-C09"] = channel("MG001-C09", {"proposals": proposals},
        validity_status="NOT_ASSESSED", outcome_status="PROPOSED_NOT_EXECUTED",
        evidence_classification="PROPOSED")
    return {"instrument_identifier": INSTRUMENT, "execution_status": "EXECUTED", "channels": ch,
            "raw": {"blockers": [], "unexecuted_assertions": [], "input": inp,
                    "candidate_identifiers": [c["candidate_identifier"] for c in cands],
                    "observation_intervals": {ob["id"]: [fs(ob["lo"]), fs(ob["hi"])] for ob in obs},
                    "noise_reduction": noise}}


def _null_basis(rows, n):
    # Reduced row echelon form, then free-variable basis.
    m = [list(r) for r in rows]
    piv = []
    r = 0
    for c in range(n):
        p = next((i for i in range(r, len(m)) if m[i][c] != 0), None)
        if p is None:
            continue
        m[r], m[p] = m[p], m[r]
        pv = m[r][c]
        m[r] = [v / pv for v in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c] != 0:
                f = m[i][c]
                m[i] = [a - f * b for a, b in zip(m[i], m[r])]
        piv.append(c)
        r += 1
        if r == len(m):
            break
    free = [c for c in range(n) if c not in piv]
    basis = []
    for fcol in free:
        v = [Fraction(0)] * n
        v[fcol] = Fraction(1)
        for i, pc in enumerate(piv):
            v[pc] = -m[i][fcol]
        basis.append(v)
    return basis


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    data = json.load(open(argv[0])) if argv else json.load(sys.stdin)
    print(json.dumps(run(data), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
