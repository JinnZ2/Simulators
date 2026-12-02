"""Empirical arms for the reproduction (Foken 2008 / Wilson 2002 values from K1d).

Every input value is a Kimi K3 transcription that has not been checked against the
PDFs. Values stay decimal strings; arithmetic is exact (decimal.Decimal), no
interpolation and no filled values. Dispatch is on empirical_kind, never on a
fixture identifier. PROPOSED.
"""
import re
from decimal import Decimal

from .common import channel


def D(x):
    return Decimal(str(x))


def ds(x):
    """Decimal to string, keeping the printed scale of the operands."""
    return format(x, "f")


def source_status(src):
    srcs = src if isinstance(src, list) else [src]
    sts = {s.get("source_status") for s in srcs}
    return sts.pop() if len(sts) == 1 else "MIXED_SEE_SOURCES"


def ch(cid, mv, fx, **kw):
    kw.setdefault("evidence_classification", "DERIVED")
    rec = channel(cid, mv, **kw)
    rec["source_status"] = source_status(fx["source"])
    rec["evidence_references"] = fx["source"] if isinstance(fx["source"], list) else [fx["source"]]
    return rec


def blocked(fx, reason, detail):
    return {"instrument_identifier": fx["instrument_identifier"], "execution_status": "BLOCKED",
            "channels": {}, "raw": {"blockers": [{"reason_code": reason, "detail": detail}],
                                    "fixture_identifier": fx["fixture_identifier"]}}


def executed(fx, channels, raw=None):
    return {"instrument_identifier": fx["instrument_identifier"], "execution_status": "EXECUTED",
            "channels": channels, "raw": raw or {}}


def fmt_change(q):
    s = f"{q['comparator']}{q['value']} {q['units']}"
    if q.get("qualifier_as_printed"):
        s = f"{q['qualifier_as_printed']} {s}"
    return s


def inventory_channel(fx, inv):
    return ch("MG001-C08", {"inventory_boundary": inv.get("boundary"),
                            "candidates": [c["candidate_identifier"] for c in inv.get("candidates") or []],
                            "unique_physical_attribution_established": False},
              fx, outcome_status="UNRESOLVED", evidence_classification="PROPOSED",
              unresolved_variables=["undeclared candidates"])


# ---------------------------------------------------------------- kinds

def residual_table(fx):
    inp = fx["input"]
    rows, nums, interval_ids = {}, [], []
    units = None
    has_interval_without_nominal = False
    for r in inp["rows"]:
        q = r["residual"]
        units = units or q["units"]
        if q["kind"] == "point":
            rows[r["row_identifier"]] = {"value": q["value"], "comparator": q["comparator"]}
            nums.append(D(q["value"]))
        else:
            rows[r["row_identifier"]] = {"lower": q["lower"], "upper": q["upper"],
                                         "nominal": q.get("nominal"), "comparator": q["comparator"]}
            interval_ids.append(r["row_identifier"])
            nums += [D(q["lower"]), D(q["upper"])]
            if q.get("nominal") is None:
                has_interval_without_nominal = True
    mv = {"row_count": len(inp["rows"]), "rows": rows, "interval_row_identifiers": interval_ids,
          "minimum_reported": ds(min(nums)), "maximum_reported": ds(max(nums)),
          "mean": None,
          "mean_reason_code": ("INTERVAL_ROW_WITHOUT_NOMINAL" if has_interval_without_nominal
                               else "ROWS_NOT_DECLARED_EXCHANGEABLE"),
          "residual_definition_as_printed": inp.get("residual_definition_as_printed")}
    chans = {"MG001-C01": ch("MG001-C01", mv, fx, physical_units=units,
                             evidence_classification=fx.get("value_classification"),
                             outcome_status="REPORTED", validity_status="NOT_ASSESSED")}
    if not inp.get("per_row_uncertainty_supplied"):
        chans["MG001-C02"] = ch("MG001-C02", None, fx, evidence_classification="VOID",
                                outcome_status="VOID", reason_code="PER_ROW_UNCERTAINTY_NOT_SUPPLIED")
    chans["MG001-C03"] = ch("MG001-C03", None, fx, evidence_classification="VOID", outcome_status="VOID",
                            reason_code="NO_CONTROLLED_COMPARISON_IN_SOURCE_ROWS")
    inv = inp.get("candidate_inventory") or {}
    specific = inp.get("candidate_specific_observations") or []
    cand = {}
    for c in inv.get("candidates") or []:
        hits = [o for o in specific if o.get("candidate_identifier") == c["candidate_identifier"]]
        cand[c["candidate_identifier"]] = "NOT_DISCRIMINATED" if not hits else "SEE_OBSERVATIONS"
    chans["MG001-C04"] = ch("MG001-C04", cand, fx, outcome_status="NOT_DISCRIMINATED",
                            reason_code="NO_CANDIDATE_SPECIFIC_OBSERVATION")
    chans["MG001-C08"] = inventory_channel(fx, inv)
    return executed(fx, chans)


def error_branch(fx):
    inp = fx["input"]
    target = D(inp["closure_target_slope"]["value"])
    sweep = [(D(r["assumed_random_error_in_available_energy"]["value"]),
              r["assumed_random_error_in_available_energy"]["value"],
              r["mm_slope"]["value"]) for r in inp["wilson_mm_sweep"]]
    reaching = [s for s in sorted(sweep) if D(s[2]) >= target]
    wt = inp.get("wilson_required_random_error_for_substantial_improvement") or {}
    thr = wt.get("threshold") or {}
    cid = inp["candidate"]["candidate_identifier"]
    model = inp.get("combination_model")
    if not model:
        cstat = {"status": "NOT_DISCRIMINATED", "reason_code": "COMBINATION_MODEL_NOT_DECLARED",
                 "conditional_on": None}
    else:
        e = D(model["assumed_random_error_in_available_energy"]["value"])
        row = [s for s in sweep if s[0] == e]
        if not row:
            cstat = {"status": "NOT_DISCRIMINATED",
                     "reason_code": "DECLARED_ERROR_NOT_LISTED_NO_INTERPOLATION",
                     "conditional_on": model["model_identifier"]}
        else:
            slope = row[0][2]
            ok = D(slope) >= target
            cstat = {"status": "COMPATIBLE" if ok else "INCOMPATIBLE_WITH_DECLARED_MODEL",
                     "reason_code": ("MM_SLOPE_REACHES_TARGET_AT_DECLARED_ERROR" if ok
                                     else "MM_SLOPE_BELOW_TARGET_AT_DECLARED_ERROR"),
                     "mm_slope_at_declared_error": slope,
                     "conditional_on": model["model_identifier"]}
    mv = {cid: cstat,
          "table1_error_nature": inp.get("table1_error_nature"),
          "table1_error_nature_status": "VOID" if inp.get("table1_error_nature") is None else "AS_PRINTED",
          "smallest_listed_error_reaching_target": reaching[0][1] if reaching else None,
          "closure_target_slope": inp["closure_target_slope"]["value"],
          "interpolation_used": False,
          "wilson_threshold": {"comparator": thr.get("comparator"), "value": thr.get("value"),
                               "units": thr.get("units")},
          "wilson_threshold_measured_value": wt.get("value")}
    return executed(fx, {"MG001-C04": ch("MG001-C04", mv, fx, outcome_status=cstat["status"],
                                         assumptions=([model["statement"]] if model else []))})


def footprint_contrast(fx):
    inp = fx["input"]
    by = {}
    surf = {}
    for r in inp["rows"]:
        k = str(r["footprint_class"])
        by.setdefault(k, []).append(D(100) - D(r["closure"]["value"]))
        surf.setdefault(k, set()).add(r["surface"])
    keys = sorted(by, key=int)
    res = {k: [ds(x) for x in sorted(by[k])] for k in keys}
    disjoint, gap = None, None
    if len(keys) == 2:
        a, b = by[keys[0]], by[keys[1]]
        disjoint = max(a) < min(b) or max(b) < min(a)
        gap = ds(min(b) - max(a)) if max(a) < min(b) else ds(min(a) - max(b)) if disjoint else None
    m = re.search(r"according to (.+?) \((\d{4})\)", inp.get("closure_definition") or "")
    ref = f"{m.group(1)} {m.group(2)}" if m else "as printed"
    confounds = []
    if len(keys) == 2 and surf[keys[0]] != surf[keys[1]]:
        confounds.append("surface and species differ between footprint classes")
    cands = {}
    lower_in_homog = disjoint and max(by[keys[0]]) < min(by[keys[1]])
    for c in (inp.get("candidate_inventory") or {}).get("candidates") or []:
        if c["prediction_footprint_dependence"] == "RESIDUAL_LOWER_IN_HOMOGENEOUS_FOOTPRINT":
            cands[c["candidate_identifier"]] = "COMPATIBLE" if lower_in_homog else "NOT_DISCRIMINATED"
        else:
            cands[c["candidate_identifier"]] = "NOT_DISCRIMINATED"
    mv = {"residual_by_class": res, "row_count_by_class": {k: len(by[k]) for k in keys},
          "class_ranges_disjoint": disjoint, "gap_between_class_ranges": gap,
          "excluded_without_footprint": list(inp.get("stations_without_footprint_analysis") or []),
          "residual_derivation": f"100 - closure; conditional on the closure definition ({ref}), which is not transcribed",
          "significance": None,
          "significance_status": "VOID",
          "significance_reason_code": "MINIMUM_ROWS_PER_CLASS_NOT_DECLARED_AND_NO_UNCERTAINTY",
          "confounds_unresolved": confounds, "candidates": cands,
          "presentation_note_as_printed": inp.get("presentation_note_as_printed")}
    chans = {"MG001-C09": ch("MG001-C09", mv, fx, physical_units="%",
                             outcome_status="CONTRAST_REPORTED_EXCLUSION_NOT_ESTABLISHED",
                             assumptions=["footprint class 1 read as the more homogeneous footprint (as transcribed)"]),
             "MG001-C08": inventory_channel(fx, inp.get("candidate_inventory") or {})}
    return executed(fx, chans)


def aggregate_closure(fx):
    inp = fx["input"]
    one = D(1)
    ols = inp["ols_slope"]["mean"]["value"]
    ebr = inp["mean_annual_ebr"]["mean"]["value"]
    icpt = inp["ols_intercept"]["mean"]
    r2 = inp.get("ols_r2_range") or {}
    mv = {"residual_from_mean_ols_slope": {"value": ds(one - D(ols)), "definition": "1 - mean OLS slope"},
          "residual_from_mean_annual_ebr": {"value": ds(one - D(ebr)), "definition": "1 - mean annual EBR"},
          "definitions_merged": False, "merged_value": None,
          "slope_residual_is_closure_residual": False if D(icpt["value"]) != 0 else None,
          "slope_residual_reason_code": "NONZERO_MEAN_INTERCEPT" if D(icpt["value"]) != 0 else None,
          "intercept_mean": icpt["value"], "intercept_units": icpt["units"],
          "site_years": inp.get("site_years"),
          "r2_lower": r2.get("lower"), "r2_upper": r2.get("upper"),
          "r2_upper_status": "VOID" if r2.get("upper") is None else "AS_PRINTED"}
    eff = [{"term": e["term"], "sites": e["sites"], "slope_change": fmt_change(e["slope_change"]),
            "intercept_change": e.get("intercept_change")} for e in inp.get("term_inclusion_effects") or []]
    chans = {"MG001-C01": ch("MG001-C01", mv, fx, physical_units="dimensionless", outcome_status="REPORTED"),
             "MG001-C07": ch("MG001-C07", {"term_inclusion_effects": eff, "attribution_established": False},
                             fx, outcome_status="REPORTED",
                             unresolved_variables=["site overlap between term-inclusion subsets"])}
    return executed(fx, chans)


def natural_perturbation(fx):
    inp = fx["input"]
    conds = {c["condition_identifier"]: c for c in inp["conditions"]}
    day, night = conds.get("DAY_RN_POSITIVE"), conds.get("NIGHT_RN_NEGATIVE")
    if day is None or night is None:
        ids = list(conds)
        day, night = conds[ids[0]], conds[ids[1]]

    def iv(c):
        m, pm = D(c["mean"]["value"]), D(c["plus_minus"])
        return m - pm, m + pm
    a, b = iv(day), iv(night)
    ra = (D(day["range"]["lower"]), D(day["range"]["upper"]))
    rb = (D(night["range"]["lower"]), D(night["range"]["upper"]))
    us = inp["ustar_median_split"]
    lu = inp["low_ustar_row"]
    se = inp["seasonal"]
    mv = {"perturbation_kind": inp["perturbation_kind"], "intervention_executed": False,
          "day_minus_night_mean": ds(D(day["mean"]["value"]) - D(night["mean"]["value"])),
          "stated_intervals_disjoint": a[1] < b[0] or b[1] < a[0],
          "plus_minus_meaning": inp.get("plus_minus_meaning"),
          "plus_minus_meaning_status": "VOID" if inp.get("plus_minus_meaning") is None else "AS_PRINTED",
          "site_ranges_overlap": not (ra[1] < rb[0] or rb[1] < ra[0]),
          "ustar_split_difference": ds(D(us["above"]["value"]) - D(us["below"]["value"])),
          "ustar_split_fraction_significant": f"{us['site_years_significantly_greater_above']}/{us['site_years_total']}",
          "low_ustar": {"threshold": {k: lu["threshold"][k] for k in ("quantity", "comparator", "value", "units")},
                        "value": {k: lu["value"][k] for k in ("quantity", "comparator", "value", "units")},
                        "applies_to": lu.get("applies_to"),
                        "as_delivered_units_column": lu.get("as_delivered_units_column")},
          "seasonal_change": ds(D(se["to"]["mean"]["value"]) - D(se["from"]["mean"]["value"])),
          "response_quantity": inp.get("response_quantity"), "response_units": inp.get("response_units")}
    chans = {"MG003-C03": ch("MG003-C03", mv, fx, physical_units=inp.get("response_units"),
                             outcome_status="DEPENDENCE_OBSERVED_WITHIN_CONDITIONS",
                             assumptions=["± treated as an interval half-width only for the disjointness check; meaning VOID"]),
             "MG003-C05": ch("MG003-C05", {"confounds_unresolved": list(inp.get("declared_confounds") or []),
                                           "constraint_attribution_established": False},
                             fx, outcome_status="NOT_ESTABLISHED", evidence_classification="VOID",
                             unresolved_variables=list(inp.get("declared_confounds") or []))}
    return executed(fx, chans)


KINDS = {
    "RESIDUAL_TABLE": residual_table,
    "ERROR_BRANCH": error_branch,
    "FOOTPRINT_CONTRAST": footprint_contrast,
    "AGGREGATE_CLOSURE": aggregate_closure,
    "NATURAL_PERTURBATION": natural_perturbation,
}


def run(fx):
    kind = fx.get("empirical_kind")
    inp = fx.get("input") or {}
    if kind == "SOURCE_ROWS" and inp.get("rows") is None:
        return blocked(fx, "SOURCE_ROWS_IMAGE_ONLY", inp.get("rows_status"))
    if kind == "CITATION_CHAIN" and inp.get("chain_records") is None:
        return blocked(fx, "SOURCE_DATA_NOT_ACQUIRED", inp.get("chain_records_status"))
    if kind not in KINDS:
        return blocked(fx, "EMPIRICAL_KIND_NOT_IMPLEMENTED", kind)
    return KINDS[kind](fx)
