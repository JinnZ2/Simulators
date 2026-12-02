"""Validation and serialization helpers shared by the three instruments.

No scoring, no cross-instrument logic. PROPOSED.
"""
import json
from fractions import Fraction

CHANNEL_FIELDS = (
    "channel_identifier", "measured_value", "physical_units", "uncertainty",
    "measurement_resolution", "applicable_scope", "observation_boundary",
    "assumptions", "evidence_references", "validity_status", "outcome_status",
    "unresolved_variables", "expiry_condition", "evidence_classification",
)


def F(x):
    """Parse a rational string, int or float into a Fraction. None stays None."""
    if x is None:
        return None
    if isinstance(x, bool):
        raise TypeError("boolean is not a number")
    if isinstance(x, Fraction):
        return x
    if isinstance(x, int):
        return Fraction(x)
    if isinstance(x, float):
        return Fraction(repr(x))
    return Fraction(str(x).strip())


def fs(x):
    """Encode a Fraction as the canonical rational string used in the fixtures."""
    if x is None:
        return None
    x = Fraction(x)
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def fnum(x):
    """Encode a Fraction as a JSON number: int when integral, else float."""
    if x is None:
        return None
    x = Fraction(x)
    return x.numerator if x.denominator == 1 else float(x)


def channel(identifier, measured_value=None, *, physical_units=None, uncertainty=None,
            measurement_resolution=None, applicable_scope=None, observation_boundary=None,
            assumptions=None, evidence_references=None, validity_status="NOT_ASSESSED",
            outcome_status="VOID", unresolved_variables=None, expiry_condition=None,
            evidence_classification="VOID", **extra):
    rec = {
        "channel_identifier": identifier,
        "measured_value": measured_value,
        "physical_units": physical_units,
        "uncertainty": uncertainty,
        "measurement_resolution": measurement_resolution,
        "applicable_scope": applicable_scope,
        "observation_boundary": observation_boundary,
        "assumptions": list(assumptions or []),
        "evidence_references": list(evidence_references or []),
        "validity_status": validity_status,
        "outcome_status": outcome_status,
        "unresolved_variables": list(unresolved_variables or []),
        "expiry_condition": expiry_condition,
        "evidence_classification": evidence_classification,
    }
    rec.update(extra)
    return rec


def void_channel(identifier, reason_code):
    return channel(identifier, None, validity_status="NOT_ASSESSED", outcome_status="VOID",
                   evidence_classification="VOID", reason_code=reason_code)


def unexecuted(assertion_requests, reason_code):
    out = []
    for req in assertion_requests or []:
        aid = req.get("assertion_identifier")
        if aid is not None:
            out.append({"assertion_identifier": aid, "evaluation_status": "UNEXECUTED",
                        "reason_code": reason_code})
    return out


def blocked_result(instrument, channel_ids, inp, reason_code, execution_status="BLOCKED",
                   detail=None):
    return {
        "instrument_identifier": instrument,
        "execution_status": execution_status,
        "channels": {c: void_channel(c, reason_code) for c in channel_ids},
        "raw": {
            "blockers": [{"reason_code": reason_code, "detail": detail}],
            "unexecuted_assertions": unexecuted(inp.get("assertion_requests"), reason_code),
            "input": inp,
        },
    }


def canonical(x):
    return json.loads(json.dumps(x))


def rank_and_basis(rows):
    """Exact row-echelon rank of a list of Fraction rows. Returns (rank, pivot_row_indices)."""
    m = [list(r) for r in rows]
    if not m:
        return 0, []
    ncol = len(m[0])
    order = list(range(len(m)))
    rank = 0
    pivots = []
    work = [list(r) for r in m]
    used = []
    basis_rows = []
    # Greedy: keep a row if it is independent of rows kept so far (input order).
    reduced = []
    for idx, row in enumerate(work):
        v = list(row)
        for piv_col, prow in reduced:
            if v[piv_col] != 0:
                f = v[piv_col] / prow[piv_col]
                v = [a - f * b for a, b in zip(v, prow)]
        nz = [j for j in range(ncol) if v[j] != 0]
        if nz:
            reduced.append((nz[0], v))
            basis_rows.append(idx)
    return len(reduced), basis_rows


def solve_square(A, y):
    """Solve A x = y exactly (A square, nonsingular). Returns (x, Ainv)."""
    n = len(A)
    M = [list(A[i]) + [Fraction(1 if i == j else 0) for j in range(n)] for i in range(n)]
    for c in range(n):
        p = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[p] = M[p], M[c]
        pv = M[c][c]
        M[c] = [v / pv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    Ainv = [row[n:] for row in M]
    x = [sum(Ainv[i][j] * y[j] for j in range(n)) for i in range(n)]
    return x, Ainv


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=False, ensure_ascii=False)
