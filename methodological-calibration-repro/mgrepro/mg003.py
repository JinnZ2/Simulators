"""SIM-MG-003 independent reproduction: model-system correspondence instrument.

Written from WO-G2 section 5 and the frozen fixture inputs. Manus's code was not
read. Five separately reported channels, no composite score. PROPOSED.

Channels
  MG003-C01 geometry      stationary set / final projected state / supplied endpoints
  MG003-C02 dynamics      projected trajectories at declared samples
  MG003-C03 constraints   declared process terms per regime, compared in the
                          geometry (absolute) frame
  MG003-C04 operation     declared functional requirement, evaluated per system
  MG003-C05 inventory     always UNRESOLVED: the candidate inventory is open-ended

Evidence classification: channels computed from declared inputs are tagged
DERIVED (WO-G2 2.3). C05 carries VOID.
"""
import math
from fractions import Fraction

from .common import channel, blocked_result

INSTRUMENT = "SIM-MG-003"
CHANNELS = [f"MG003-C0{i}" for i in range(1, 6)]
MATCH = "MATCH_WITHIN_TOLERANCE"
DIFF = "DIFFERENCE_DETECTED"
NOTDISC = "NOT_DISCRIMINATED"
PARTIAL = "PARTIAL_CORRESPONDENCE"
ZERO_EPS = 1e-12


# ---------------------------------------------------------------- models

class Regime:
    """One model regime: polynomial ODE terms or a discrete update table."""

    def __init__(self, model, variables):
        self.model = model or {}
        self.kind = self.model.get("type")
        self.vars = variables
        self.terms = []
        if self.kind == "polynomial_ode":
            for t in self.model.get("terms") or []:
                c = float(t["coefficient"])
                if c == 0:
                    continue
                self.terms.append((t["derivative"], c, dict(t.get("powers") or {})))

    @property
    def available(self):
        return self.kind in ("polynomial_ode", "discrete_update")

    def rhs(self, state):
        d = {v: 0.0 for v in self.vars}
        for der, c, pw in self.terms:
            m = c
            for v, p in pw.items():
                m *= state[v] ** p
            d[der] += m
        return d

    def is_affine(self):
        return all(sum(pw.values()) <= 1 for _, _, pw in self.terms)

    def affine(self):
        n = len(self.vars)
        idx = {v: i for i, v in enumerate(self.vars)}
        A = [[Fraction(0)] * n for _ in range(n)]
        b = [Fraction(0)] * n
        for der, c, pw in self.terms:
            cf = Fraction(repr(c))
            if not pw or sum(pw.values()) == 0:
                b[idx[der]] += cf
            else:
                (v, _), = [(k, p) for k, p in pw.items() if p]
                A[idx[der]][idx[v]] += cf
        return A, b

    def poly1d(self):
        """Coefficient list (ascending powers) for a 1-D polynomial ODE."""
        v = self.vars[0]
        deg = max([pw.get(v, 0) for _, _, pw in self.terms] + [0])
        co = [0.0] * (deg + 1)
        for _, c, pw in self.terms:
            co[pw.get(v, 0)] += c
        return co


def rk4_segment(reg, state, t0, t1, h):
    if t1 <= t0:
        return dict(state)
    n = max(1, int(math.ceil((t1 - t0) / h - 1e-9)))
    hh = (t1 - t0) / n
    s = dict(state)
    for _ in range(n):
        k1 = reg.rhs(s)
        k2 = reg.rhs({v: s[v] + hh / 2 * k1[v] for v in s})
        k3 = reg.rhs({v: s[v] + hh / 2 * k2[v] for v in s})
        k4 = reg.rhs({v: s[v] + hh * k3[v] for v in s})
        s = {v: s[v] + hh / 6 * (k1[v] + 2 * k2[v] + 2 * k3[v] + k4[v]) for v in s}
    return s


def rk4_grid(reg, state, t0, t1, h):
    """Yield (t, state) at every RK4 step inside [t0, t1]."""
    out = [(t0, dict(state))]
    if t1 <= t0:
        return out
    n = max(1, int(math.ceil((t1 - t0) / h - 1e-9)))
    hh = (t1 - t0) / n
    s = dict(state)
    for i in range(n):
        s = rk4_segment(reg, s, t0 + i * hh, t0 + (i + 1) * hh, hh)
        out.append((t0 + (i + 1) * hh, s))
    return out


def mat_exp(M):
    """exp(M) by scaling and squaring with a Taylor series (floats)."""
    n = len(M)
    norm = max(sum(abs(x) for x in row) for row in M) if n else 0.0
    k = 0
    while norm > 0.5:
        norm /= 2
        k += 1
    S = [[M[i][j] / (2 ** k) for j in range(n)] for i in range(n)]
    E = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    T = [row[:] for row in E]
    for m in range(1, 30):
        T = [[sum(T[i][l] * S[l][j] for l in range(n)) / m for j in range(n)] for i in range(n)]
        E = [[E[i][j] + T[i][j] for j in range(n)] for i in range(n)]
    for _ in range(k):
        E = [[sum(E[i][l] * E[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
    return E


def analytic_segment(reg, state, t0, t1):
    """Closed-form propagation where the declared model admits one, else None."""
    dt = t1 - t0
    if dt <= 0:
        return dict(state)
    v = reg.vars
    if reg.kind != "polynomial_ode":
        return None
    if reg.is_affine():
        A, b = reg.affine()
        n = len(v)
        M = [[float(A[i][j]) for j in range(n)] + [float(b[i])] for i in range(n)]
        M.append([0.0] * (n + 1))
        E = mat_exp([[x * dt for x in row] for row in M])
        y = [state[x] for x in v] + [1.0]
        return {v[i]: sum(E[i][j] * y[j] for j in range(n + 1)) for i in range(n)}
    if len(v) == 1:
        co = reg.poly1d()
        if len(co) == 4 and co[3] != 0:
            a3 = co[3]
            c = -co[2] / (3 * a3)
            # check co == a3*(x-c)^3
            exp = [-a3 * c ** 3, 3 * a3 * c ** 2, -3 * a3 * c, a3]
            if all(abs(exp[i] - co[i]) <= 1e-9 * max(1.0, abs(co[i])) for i in range(4)):
                k = -a3
                u0 = state[v[0]] - c
                return {v[0]: c + u0 / math.sqrt(1 + 2 * k * u0 * u0 * dt)}
    return None


class System:
    def __init__(self, spec, interventions, t0):
        self.spec = spec
        self.id = spec["system_identifier"]
        self.vars = [s["identifier"] for s in spec.get("state_variables") or []]
        if not self.vars:
            self.vars = list((spec.get("initial_state") or {}).keys())
        self.x0 = {k: float(x) for k, x in (spec.get("initial_state") or {}).items()}
        self.t0 = float(spec.get("initial_time", t0) or 0)
        self.proj = spec.get("measurement_projection") or {}
        base = Regime(spec.get("model"), self.vars)
        self.regimes = [(self.t0, base)]
        for iv in sorted([i for i in interventions if i.get("system_identifier") == self.id],
                         key=lambda i: i.get("time") or 0):
            if iv.get("physical_change") is False:
                continue
            rm = iv.get("replacement_model")
            if rm:
                self.regimes.append((float(iv.get("time") or 0), Regime(rm, self.vars)))
        self.regimes.sort(key=lambda r: r[0])

    @property
    def available(self):
        return all(r.available for _, r in self.regimes)

    @property
    def discrete(self):
        return any(r.kind == "discrete_update" for _, r in self.regimes)

    def terminal(self):
        return self.regimes[-1][1]

    # ---- discrete
    def discrete_state(self, t):
        """Apply the update table of the regime active at t, for update times <= t."""
        active = self.regime_at(t)
        s = dict(self.x0)
        times = active.model.get("update_times") or []
        inc = active.model.get("increments") or {}
        for j, tj in enumerate(times):
            if tj <= t + 1e-12:
                for v in s:
                    s[v] += float((inc.get(v) or [0] * len(times))[j])
        return s

    # ---- continuous
    def _breaks(self, t_end):
        return [ts for ts, _ in self.regimes if self.t0 < ts < t_end]

    def states_at(self, times, h, analytic=False):
        times = sorted(set(float(t) for t in times))
        if self.discrete:
            return {t: self.discrete_state(t) for t in times}
        out = {}
        s = dict(self.x0)
        t = self.t0
        edges = sorted(set([ts for ts, _ in self.regimes if ts > self.t0] + times))
        for e in edges:
            if e < t:
                continue
            reg = self.regime_at(t)
            if analytic:
                s2 = analytic_segment(reg, s, t, e)
                if s2 is None:
                    return None
                s = s2
            else:
                s = rk4_segment(reg, s, t, e, h)
            t = e
            if e in times:
                out[e] = dict(s)
        for tt in times:
            if tt <= self.t0 and tt not in out:
                out[tt] = dict(self.x0)
        return out

    def grid(self, t_start, t_end, h):
        if self.discrete:
            return [(t_start, self.discrete_state(t_start)), (t_end, self.discrete_state(t_end))]
        pts = []
        s = dict(self.x0)
        t = self.t0
        edges = sorted(set([ts for ts, _ in self.regimes if ts > self.t0] + [t_end]))
        for e in edges:
            if e > t_end:
                break
            seg = rk4_grid(self.regime_at(t), s, t, e, h)
            pts.extend(seg if not pts else seg[1:])
            s = seg[-1][1]
            t = e
        return [(tt, ss) for tt, ss in pts if t_start - 1e-12 <= tt <= t_end + 1e-12]

    def regime_at(self, t):
        reg = self.regimes[0][1]
        for ts, r in self.regimes:
            if ts <= t + 1e-12:
                reg = r
        return reg

    def project(self, state):
        M = self.proj.get("matrix")
        off = self.proj.get("offset") or []
        obs = self.proj.get("observed_variables") or []
        if not M:
            return [state[v] for v in obs]
        y = []
        for i, row in enumerate(M):
            val = sum(float(row[j]) * state[self.vars[j]] for j in range(len(row)))
            y.append(val + float(off[i] if i < len(off) else 0))
        return y


def apply_map(mapping, sysobj, state):
    """Apply an affine mapping to a system state (observed vector or full state)."""
    M = mapping["matrix"]
    off = mapping.get("offset") or [0] * len(M)
    obs = sysobj.project(state)
    src = obs if len(M[0]) == len(obs) else [state[v] for v in sysobj.vars]
    return [sum(float(M[i][j]) * src[j] for j in range(len(src))) + float(off[i]) for i in range(len(M))]


def identity_like(sysobj, state):
    return sysobj.project(state)


# ---------------------------------------------------------------- equilibria / stability

def poly_eval(co, x):
    r = 0.0
    for c in reversed(co):
        r = r * x + c
    return r


def poly_der(co):
    return [i * co[i] for i in range(1, len(co))]


def trim(co):
    co = list(co)
    while len(co) > 1 and abs(co[-1]) <= ZERO_EPS:
        co.pop()
    return co


def real_roots(co):
    """Real roots of a polynomial (ascending coefficients), including multiple roots."""
    co = trim(co)
    deg = len(co) - 1
    if deg <= 0:
        return None if abs(co[0]) <= ZERO_EPS else []
    if deg == 1:
        return [-co[0] / co[1]]
    crit = real_roots(poly_der(co)) or []
    bound = 1 + max(abs(c / co[-1]) for c in co[:-1])
    pts = [-bound] + sorted(crit) + [bound]
    roots = []
    scale = max(abs(c) for c in co)
    for c in crit:
        if abs(poly_eval(co, c)) <= 1e-12 * scale:
            roots.append(c)
    for a, b in zip(pts[:-1], pts[1:]):
        fa, fb = poly_eval(co, a), poly_eval(co, b)
        if fa == 0 or fb == 0 or (fa > 0) == (fb > 0):
            continue
        for _ in range(200):
            m = (a + b) / 2
            fm = poly_eval(co, m)
            if (fm > 0) == (fa > 0):
                a, fa = m, fm
            else:
                b = m
        r = (a + b) / 2
        if all(abs(r - q) > 1e-7 for q in roots):
            roots.append(r)
    out = []
    for r in sorted(roots):
        if not out or abs(r - out[-1]) > 1e-7:
            out.append(r)
    return out


def tidy(x):
    y = float(f"{x:.12g}")
    if y == 0:
        return 0
    return int(y) if y == int(y) and abs(y) < 1e15 else y


def char_poly(A):
    """Faddeev-LeVerrier: coefficients of det(lambda I - A), highest first (Fractions)."""
    n = len(A)
    I = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    M = [[Fraction(0)] * n for _ in range(n)]
    c = [Fraction(1)]
    for k in range(1, n + 1):
        AM = [[sum(A[i][l] * M[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
        M = [[AM[i][j] + c[-1] * I[i][j] for j in range(n)] for i in range(n)]
        AM = [[sum(A[i][l] * M[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
        c.append(-sum(AM[i][i] for i in range(n)) / k)
    return c


def hurwitz_stable(c):
    """Routh array on a monic polynomial, highest power first. True/False/None."""
    if any(x <= 0 for x in c):
        return False if any(x < 0 for x in c) else None
    n = len(c) - 1
    r1 = c[0::2]
    r2 = c[1::2]
    first = [r1[0]]
    rows = [r1, r2]
    for _ in range(n):
        a, b = rows[-2], rows[-1]
        if not b or b[0] == 0:
            break
        first.append(b[0])
        new = []
        for j in range(len(a) - 1):
            bj = b[j + 1] if j + 1 < len(b) else Fraction(0)
            new.append((b[0] * a[j + 1] - a[0] * bj) / b[0])
        if not new:
            break
        rows.append(new)
    if len(first) < n + 1:
        return None
    return all(x > 0 for x in first)


def equilibrium_and_stability(sysobj):
    if not sysobj.available or sysobj.discrete:
        return ({"status": "NOT_ESTABLISHED", "locations": [],
                 "reason_code": "MODEL_UNAVAILABLE" if not sysobj.available else "DISCRETE_UPDATE_MODEL_NO_STATIONARY_CLAIM"},
                {"status": "NOT_ESTABLISHED"})
    reg = sysobj.terminal()
    v = reg.vars
    if reg.is_affine():
        A, b = reg.affine()
        n = len(v)
        rank = _rank(A)
        if rank < n:
            return ({"status": "NOT_ESTABLISHED", "locations": [],
                     "reason_code": "NO_ISOLATED_EQUILIBRIUM_IN_DECLARED_MODEL"},
                    {"status": "NOT_ESTABLISHED"})
        x = _solve(A, [-bi for bi in b])
        loc = {v[i]: tidy(float(x[i])) for i in range(n)}
        cp = char_poly(A)
        st = hurwitz_stable(cp)
        status = ("ASYMPTOTICALLY_STABLE_WITHIN_MODEL" if st else
                  "NOT_ASYMPTOTICALLY_STABLE_WITHIN_MODEL" if st is False else "NOT_ESTABLISHED")
        return ({"status": "MODEL_EQUILIBRIUM_ESTABLISHED", "locations": [loc],
                 "method": "exact linear solve of terminal regime"},
                {"status": status, "method": "Routh-Hurwitz on Jacobian characteristic polynomial"})
    if len(v) == 1:
        co = reg.poly1d()
        roots = real_roots(co)
        if not roots:
            return ({"status": "NOT_ESTABLISHED", "locations": [],
                     "reason_code": "NO_REAL_ROOT" if roots == [] else "DEGENERATE"},
                    {"status": "NOT_ESTABLISHED"})
        locs = [{v[0]: tidy(r)} for r in roots]
        stats = []
        for r in roots:
            d = co
            order = 0
            val = 0.0
            while True:
                d = poly_der(d)
                order += 1
                if not d:
                    break
                val = poly_eval(d, r)
                if abs(val) > 1e-9:
                    break
            if not d:
                stats.append("NOT_ESTABLISHED")
            elif order % 2 == 1 and val < 0:
                stats.append("ASYMPTOTICALLY_STABLE_WITHIN_MODEL")
            elif order % 2 == 1:
                stats.append("NOT_ASYMPTOTICALLY_STABLE_WITHIN_MODEL")
            else:
                stats.append("NOT_ESTABLISHED")
        status = stats[0] if len(set(stats)) == 1 else "MIXED_SEE_PER_LOCATION"
        return ({"status": "MODEL_EQUILIBRIUM_ESTABLISHED", "locations": locs,
                 "method": "real-root isolation of terminal-regime polynomial"},
                {"status": status, "per_location": stats,
                 "method": "sign of first non-vanishing derivative at the root"})
    return ({"status": "NOT_ESTABLISHED", "locations": [],
             "reason_code": "MULTIVARIATE_NONLINEAR_SOLVER_NOT_IMPLEMENTED"},
            {"status": "NOT_ESTABLISHED"})


def _rank(A):
    m = [list(r) for r in A]
    rank = 0
    n = len(m)
    cols = len(m[0]) if m else 0
    for c in range(cols):
        p = next((r for r in range(rank, n) if m[r][c] != 0), None)
        if p is None:
            continue
        m[rank], m[p] = m[p], m[rank]
        for r in range(n):
            if r != rank and m[r][c] != 0:
                f = m[r][c] / m[rank][c]
                m[r] = [a - f * b for a, b in zip(m[r], m[rank])]
        rank += 1
    return rank


def _solve(A, y):
    n = len(A)
    M = [list(A[i]) + [y[i]] for i in range(n)]
    for c in range(n):
        p = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[p] = M[p], M[c]
        pv = M[c][c]
        M[c] = [x / pv for x in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]


# ---------------------------------------------------------------- comparison helpers

def classify(diffs, phys_tol, res, bounds):
    """diffs and bounds are parallel lists. Returns outcome."""
    if all(d <= phys_tol for d in diffs):
        return MATCH
    if any(d > max(phys_tol, res, b) for d, b in zip(diffs, bounds)):
        return DIFF
    return NOTDISC


def hausdorff(P, Q):
    def d(p, q):
        return max(abs(a - b) for a, b in zip(p, q))
    a = max(min(d(p, q) for q in Q) for p in P)
    b = max(min(d(p, q) for p in P) for q in Q)
    return max(a, b)


def term_signature(reg, mapping=None, dims_equal=True):
    """Normalized nonzero terms; transformed into target frame by a diagonal affine map."""
    if reg.kind == "discrete_update":
        return ("discrete", tuple(reg.model.get("update_times") or []),
                tuple(sorted((k, tuple(float(x) for x in v)) for k, v in (reg.model.get("increments") or {}).items())))
    poly = {}
    v = reg.vars
    diag = None
    if mapping and dims_equal:
        M = mapping["matrix"]
        if len(M) == len(v) and all(len(r) == len(v) for r in M) and \
                all(M[i][j] == 0 for i in range(len(v)) for j in range(len(v)) if i != j):
            diag = [(float(M[i][i]), float((mapping.get("offset") or [0] * len(v))[i])) for i in range(len(v))]
    for der, c, pw in reg.terms:
        i_der = v.index(der)
        if diag is None:
            key = (der, tuple(pw.get(x, 0) for x in v))
            poly[key] = poly.get(key, 0.0) + c
            continue
        # source x = (y - b)/a ; d y_der / dt = a_der * c * prod((y-b)/a)^p
        expanded = {tuple([0] * len(v)): c * diag[i_der][0]}
        for j, x in enumerate(v):
            p = pw.get(x, 0)
            a, b = diag[j]
            new = {}
            for mono, coef in expanded.items():
                for k in range(p + 1):
                    co = math.comb(p, k) * ((-b) ** (p - k)) / (a ** p)
                    m2 = list(mono)
                    m2[j] += k
                    new[tuple(m2)] = new.get(tuple(m2), 0.0) + coef * co
            expanded = new
        for mono, coef in expanded.items():
            key = (der, mono)
            poly[key] = poly.get(key, 0.0) + coef
    return ("ode", tuple(sorted((k, round(c, 9)) for k, c in poly.items() if abs(c) > 1e-12)))


def exchange_signature(spec):
    out = []
    for e in (spec.get("openness") or {}).get("exchange_terms") or []:
        out.append((e.get("quantity"), e.get("direction"), float(e.get("constant") or 0),
                    tuple(sorted((e.get("state_coefficients") or {}).items()))))
    return tuple(sorted(out))


# ---------------------------------------------------------------- run

def run(inp):
    if inp.get("requested_execution") not in (None, "EXECUTE"):
        return blocked_result(INSTRUMENT, CHANNELS, inp, "EXECUTION_NOT_REQUESTED",
                              execution_status="NOT_EXECUTED")
    specs = {s["system_identifier"]: s for s in inp.get("systems") or []}
    cmp_ids = inp.get("comparison_systems") or []
    if len(cmp_ids) != 2 or any(c not in specs for c in cmp_ids):
        return blocked_result(INSTRUMENT, CHANNELS, inp, "COMPARISON_SYSTEMS_NOT_DECLARED")
    numerics = inp.get("numerics") or {}
    h = float(numerics.get("step_h") or 0.001)
    hh = float(numerics.get("step_half_h") or h / 2)
    itol = float(numerics.get("integration_absolute_tolerance") or 1e-6)
    stol = float(numerics.get("step_sensitivity_absolute_tolerance") or 1e-6)
    ob = inp.get("observation_boundary") or {}
    samples = [float(t) for t in ob.get("sampling_times") or []]
    met = inp.get("metrology") or {}
    phys_tol = float(met.get("physical_difference_tolerance") or 0)
    res = float(met.get("pairwise_difference_resolution") or 0)
    unc = float(met.get("pairwise_uncertainty_bound") or 0)
    interventions = inp.get("interventions") or []
    cal = inp.get("calibration_observations") or []
    comps = inp.get("comparisons") or {}

    systems = {sid: System(sp, interventions, ob.get("start", 0) or 0) for sid, sp in specs.items()}

    # ---- raw per system
    raw_sys, raw_num = {}, {}
    traj_half = {}
    for sid in sorted(systems):
        s = systems[sid]
        eq, stab = equilibrium_and_stability(s)
        rec = {"state_space_dimension": specs[sid].get("state_space_dimension", len(s.vars)),
               "model_available": s.available, "equilibrium": eq, "stability": stab}
        if s.available:
            half = s.states_at(samples, hh)
            full = s.states_at(samples, h)
            traj_half[sid] = half
            rec["trajectories"] = {
                "half_step": [{"time": tidy(t), "state": half[t]} for t in samples],
                "step": [{"time": tidy(t), "state": full[t]} for t in samples],
            }
            sens = max([abs(half[t][v] - full[t][v]) for t in samples for v in s.vars] + [0.0])
            ref = None if s.discrete else s.states_at(samples, h, analytic=True)
            if s.discrete:
                ana_passed, ana_dev, ana_status = True, 0.0, "EXACT_DISCRETE_UPDATE"
            elif ref is None:
                ana_passed, ana_dev, ana_status = None, None, "NO_CLOSED_FORM_FOR_DECLARED_MODEL"
            else:
                ana_dev = max([abs(half[t][v] - ref[t][v]) for t in samples for v in s.vars] + [0.0])
                ana_passed, ana_status = ana_dev <= itol, "CLOSED_FORM_COMPARED"
            raw_num[sid] = {"method": "RK4", "step_h": h, "step_half_h": hh,
                            "step_sensitivity_max_abs": sens, "step_sensitivity_passed": sens <= stol,
                            "analytical_reference_status": ana_status,
                            "analytical_reference_max_abs": ana_dev,
                            "analytical_reference_passed": ana_passed}
            rec["state_derivative_at_initial"] = (s.regime_at(s.t0).rhs(s.x0) if not s.discrete
                                                  else None)
            omap = s.proj.get("observable_map") or {}
            if omap:
                rec["observables"] = {}
                for oid, om in omap.items():
                    rec["observables"][oid] = [
                        {"time": tidy(t), "value": tidy(float(om.get("scale", 1)) * half[t][om["source_state"]]
                                                        + float(om.get("offset", 0))),
                         "physical_units": om.get("physical_units")} for t in samples]
        else:
            rec["trajectories"] = None
            raw_num[sid] = {"analytical_reference_passed": None, "step_sensitivity_passed": None,
                            "reason_code": "MODEL_UNAVAILABLE"}
        ex = {}
        for e in (specs[sid].get("openness") or {}).get("exchange_terms") or []:
            ex.setdefault(e.get("quantity"), {})[e["identifier"]] = e.get("constant")
        if ex:
            rec["exchange"] = ex
        raw_sys[sid] = rec

    tgt_sid, src_sid = None, None
    channels = {}

    # ---- C01 geometry
    geo = comps.get("geometry") or {}
    gmap = geo.get("mapping") or {}
    if gmap.get("matrix"):
        src_sid, tgt_sid = gmap.get("source"), gmap.get("target")
    else:
        tgt_sid, src_sid = cmp_ids[0], cmp_ids[1]
    rep = geo.get("representation")
    S, T = systems[src_sid], systems[tgt_sid]

    def target_pts(sysobj, states):
        return [sysobj.project(st) for st in states]

    c01 = None
    reason = None
    pts_src = pts_tgt = None
    if not gmap.get("matrix"):
        reason = "GEOMETRY_MAPPING_NOT_DECLARED"
    elif rep in ("analytical_stationary_set", "terminal_stationary_set"):
        es, et = raw_sys[src_sid]["equilibrium"], raw_sys[tgt_sid]["equilibrium"]
        if es["status"] != "MODEL_EQUILIBRIUM_ESTABLISHED" or et["status"] != "MODEL_EQUILIBRIUM_ESTABLISHED":
            reason = "STATIONARY_SET_NOT_ESTABLISHED"
        else:
            pts_src = [apply_map(gmap, S, {k: float(x) for k, x in loc.items()}) for loc in es["locations"]]
            pts_tgt = target_pts(T, [{k: float(x) for k, x in loc.items()} for loc in et["locations"]])
    elif rep == "finite_final_projected_state":
        if not (S.available and T.available) or not samples:
            reason = "MODEL_UNAVAILABLE"
        else:
            tf = samples[-1]
            pts_src = [apply_map(gmap, S, traj_half[src_sid][tf])]
            pts_tgt = [T.project(traj_half[tgt_sid][tf])]
    elif rep == "supplied_finite_endpoint_observations":
        def endpoint(sid):
            obs = [o for o in cal if o.get("stage") == "endpoint" and
                   (o.get("system_identifier") == sid or sid in (o.get("candidate_systems") or []))]
            if not obs:
                return None
            o = max(obs, key=lambda o: o.get("time") or 0)
            return {k: float(x) for k, x in o["state"].items()}
        es, et = endpoint(src_sid), endpoint(tgt_sid)
        if es is None or et is None:
            reason = "ENDPOINT_OBSERVATIONS_NOT_SUPPLIED"
        else:
            # supplied observations are already in observed coordinates
            M = gmap["matrix"]
            off = gmap.get("offset") or [0] * len(M)
            keys = list(es.keys())
            pts_src = [[sum(float(M[i][j]) * es[keys[j]] for j in range(len(keys))) + float(off[i])
                        for i in range(len(M))]]
            pts_tgt = [[et[k] for k in et]]
    else:
        reason = "GEOMETRY_REPRESENTATION_NOT_IMPLEMENTED"
    if reason:
        channels["MG003-C01"] = channel("MG003-C01", None, outcome_status="VOID",
                                        evidence_classification="VOID", reason_code=reason,
                                        physical_units=geo.get("physical_units"))
    else:
        d = hausdorff(pts_src, pts_tgt)
        out = classify([d], phys_tol, res, [unc])
        obs_vars = set(T.proj.get("observed_variables") or [])
        missing = [r for r in geo.get("required_dimensions") or [] if r not in obs_vars]
        if out == MATCH and missing:
            out = PARTIAL
        channels["MG003-C01"] = channel(
            "MG003-C01",
            {"representation": rep, "max_absolute_difference": tidy(d),
             "source_system": src_sid, "target_system": tgt_sid,
             "source_points_in_target_frame": pts_src, "target_points": pts_tgt,
             "required_dimensions_not_represented": missing},
            physical_units=geo.get("physical_units"),
            uncertainty={"pairwise_uncertainty_bound": unc},
            measurement_resolution={"pairwise_difference_resolution": res,
                                    "physical_difference_tolerance": phys_tol},
            applicable_scope="declared models and declared geometry mapping only",
            observation_boundary=ob, validity_status="VALID_WITHIN_SCOPE",
            outcome_status=out, unresolved_variables=missing,
            evidence_classification="DERIVED",
            assumptions=["mapping applied exactly as declared; no silent normalization"])

    # ---- C02 dynamics
    dyn = comps.get("dynamics") or {}
    dmap = dyn.get("state_mapping") or {}
    cov = dyn.get("coverage")
    if not dmap.get("matrix"):
        channels["MG003-C02"] = channel("MG003-C02", None, outcome_status="VOID",
                                        evidence_classification="VOID",
                                        reason_code="STATE_MAPPING_NOT_DECLARED")
    else:
        ds, dt_ = dmap.get("source"), dmap.get("target")
        if not (systems[ds].available and systems[dt_].available):
            channels["MG003-C02"] = channel("MG003-C02", None, outcome_status="VOID",
                                            evidence_classification="VOID",
                                            reason_code="DYNAMICS_UNAVAILABLE_FOR_COMPARED_SYSTEM")
        else:
            tm = dyn.get("time_mapping") or {"scale": 1, "offset": 0}
            if cov == "finite_transient_samples":
                pts = [(float(t), unc) for t in dyn.get("sampling_times") or samples]
            elif cov == "finite_endpoint_only":
                pts = [(float(o["time"]), max(unc, float(o.get("uncertainty_bound") or 0)))
                       for o in cal if o.get("stage") == "endpoint"]
            elif cov == "finite_calibration_transients":
                pts = [(float(o["time"]), max(unc, float(o.get("uncertainty_bound") or 0))) for o in cal]
            else:
                pts = None
            if not pts:
                channels["MG003-C02"] = channel("MG003-C02", None, outcome_status="VOID",
                                                evidence_classification="VOID",
                                                reason_code="DYNAMICS_COVERAGE_NOT_IMPLEMENTED")
            else:
                Ssys, Tsys = systems[ds], systems[dt_]
                sc, so = float(tm.get("scale", 1)), float(tm.get("offset", 0))
                ttimes = [p[0] for p in pts]
                stimes = [(t - so) / sc for t in ttimes]
                st_t = Tsys.states_at(ttimes, hh)
                st_s = Ssys.states_at(stimes, hh)
                diffs, per = [], []
                for (t, b), ts in zip(pts, stimes):
                    a = apply_map(dmap, Ssys, st_s[ts])
                    y = Tsys.project(st_t[t])
                    dd = max(abs(p - q) for p, q in zip(a, y))
                    diffs.append(dd)
                    per.append({"time": tidy(t), "source_mapped": a, "target": y,
                                "absolute_difference": dd, "uncertainty_bound": b})
                out = classify(diffs, phys_tol, res, [p[1] for p in pts])
                full_void = bool(dyn.get("requires_full_state")) and not dyn.get("full_state_mapping_established")
                if out == MATCH and full_void:
                    out = PARTIAL
                channels["MG003-C02"] = channel(
                    "MG003-C02",
                    {"coverage": cov, "max_absolute_difference": max(diffs),
                     "samples": per, "compared_variables": dyn.get("compared_variables"),
                     "full_state_correspondence": "VOID" if full_void else
                     ("ESTABLISHED_BY_DECLARATION" if dyn.get("full_state_mapping_established") else "NOT_REQUIRED"),
                     "global_equivalence_established": False},
                    physical_units=(dmap.get("target_units") or [None])[0],
                    uncertainty={"pairwise_uncertainty_bound": unc,
                                 "per_sample_bounds": [p[1] for p in pts]},
                    measurement_resolution={"pairwise_difference_resolution": res,
                                            "physical_difference_tolerance": phys_tol},
                    applicable_scope="listed samples only; no claim between samples or beyond horizon",
                    observation_boundary=ob, validity_status="VALID_WITHIN_SCOPE",
                    outcome_status=out,
                    unresolved_variables=(["full_state_correspondence"] if full_void else []),
                    evidence_classification="DERIVED")

    # ---- C03 constraints
    if not (S.available and T.available):
        channels["MG003-C03"] = channel("MG003-C03", None, outcome_status="VOID",
                                        evidence_classification="VOID",
                                        reason_code="MODEL_UNAVAILABLE_FOR_COMPARED_SYSTEM")
    else:
        dims_eq = len(S.vars) == len(T.vars)

        def sig(sysobj, mapping):
            regs = [(tidy(ts), term_signature(r, mapping, dims_eq)) for ts, r in sysobj.regimes]
            return {"regimes": regs, "exchange": exchange_signature(sysobj.spec),
                    "roles": tuple(sorted(c.get("role") for c in sysobj.spec.get("constraints") or []
                                          if c.get("active", True)))}
        ss, st = sig(S, gmap if gmap.get("matrix") else None), sig(T, None)
        same = ss == st
        obs_s = set(S.proj.get("observed_variables") or [])
        obs_t = set(T.proj.get("observed_variables") or [])

        def obs_only(sg, obsv):
            regs = []
            for ts, sgn in sg["regimes"]:
                if sgn[0] == "ode":
                    regs.append((ts, tuple(x for x in sgn[1] if x[0][0] in obsv)))
                else:
                    regs.append((ts, sgn))
            return regs
        hidden = bool(S.proj.get("unobserved_variables") or T.proj.get("unobserved_variables"))
        # observed-variable terms compared by exponent on observed variables only
        def obs_terms(sysobj, sg):
            res_ = []
            for ts, sgn in sg["regimes"]:
                if sgn[0] != "ode":
                    res_.append((ts, sgn))
                    continue
                keep = []
                for (der, mono), c in sgn[1]:
                    if der in sysobj.proj.get("observed_variables", []):
                        named = tuple(sorted((sysobj.vars[i], p) for i, p in enumerate(mono) if p))
                        keep.append(((der, named), c))
                res_.append((ts, tuple(sorted(keep))))
            return res_
        if same:
            out = MATCH
        elif hidden and obs_terms(S, ss) == obs_terms(T, st) and ss["exchange"] == st["exchange"]:
            out = PARTIAL
        else:
            out = DIFF
        channels["MG003-C03"] = channel(
            "MG003-C03",
            {"source_system": src_sid, "target_system": tgt_sid,
             "frame": "geometry mapping (absolute frame)" if gmap.get("matrix") else "source coordinates",
             "source_signature": _jsonable(ss), "target_signature": _jsonable(st),
             "paired_roles": (comps.get("constraints") or {}).get("paired_roles")},
            applicable_scope=(comps.get("constraints") or {}).get("scope"),
            validity_status="VALID_WITHIN_SCOPE", outcome_status=out,
            evidence_classification="DERIVED",
            unresolved_variables=["undeclared constraints"],
            assumptions=["declared terms are the full declared constraint inventory; physical inventory open"])

    # ---- C04 operation
    ops = inp.get("operations") or ([comps["operation"]] if comps.get("operation") else [])
    if not ops:
        channels["MG003-C04"] = channel("MG003-C04", None, outcome_status="VOID",
                                        evidence_classification="VOID",
                                        reason_code="NO_OPERATION_DECLARED")
    else:
        opres = {}
        all_flags = []
        for op in ops:
            lo, hi = [float(x) for x in op["output_band"]]
            ftol = float(op.get("functional_tolerance") or 0)
            t0, t1 = [float(x) for x in op.get("time_domain") or [0, 0]]
            sysres = {}
            for sid in op.get("systems") or []:
                so = systems[sid]
                mp = (op.get("state_mappings") or {}).get(sid)
                if not so.available or not mp:
                    sysres[sid] = {"passed": None, "reason_code": "MODEL_OR_MAPPING_UNAVAILABLE"}
                    all_flags.append(None)
                    continue
                st = so.states_at([float(t) for t in op.get("sample_times") or []], hh)
                vals = [apply_map(mp, so, st[t])[0] for t in sorted(st)]
                gridvals = [apply_map(mp, so, s_)[0] for _, s_ in so.grid(t0, t1, hh)] if t1 > t0 else []
                allv = vals + gridvals
                ok = all(lo - ftol <= x <= hi + ftol for x in allv)
                sysres[sid] = {"passed": ok, "sample_values": vals,
                               "minimum": min(allv), "maximum": max(allv),
                               "basis": "listed sample times plus RK4 half-step grid in time_domain"}
                all_flags.append(ok)
            opres[op["operation_identifier"]] = {"requirement": op.get("requirement"),
                                                 "output_band": op["output_band"],
                                                 "physical_units": op.get("physical_units"),
                                                 "systems": sysres}
        if any(f is None for f in all_flags):
            out = "VOID"
        elif all(all_flags):
            out = MATCH
        elif any(all_flags):
            out = DIFF
        else:
            out = "NOT_SATISFIED_BY_ANY_COMPARED_SYSTEM"
        channels["MG003-C04"] = channel(
            "MG003-C04", {"operations": opres, "resource_correspondence": None},
            physical_units=ops[0].get("physical_units"),
            applicable_scope="declared operation, declared input domain, declared horizon only",
            validity_status="VALID_WITHIN_SCOPE", outcome_status=out,
            evidence_classification="DERIVED",
            unresolved_variables=["resource cost (resource observations unavailable)"])

    # ---- C05 inventory
    eb = inp.get("evidence_boundary") or {}
    unresolved = ["candidate inventory open-ended"]
    for sid in sorted(systems):
        uv = systems[sid].proj.get("unobserved_variables") or []
        if uv:
            unresolved.append(f"{sid}: unobserved {uv}")
        if not systems[sid].available:
            unresolved.append(f"{sid}: dynamics unavailable")
    if eb.get("resource_observations") == "unavailable":
        unresolved.append("resource observations unavailable")
    if eb.get("thermodynamic_observations") == "unavailable":
        unresolved.append("thermodynamic observations unavailable")
    channels["MG003-C05"] = channel("MG003-C05", {"unresolved": unresolved},
                                    outcome_status="UNRESOLVED", validity_status="NOT_ASSESSED",
                                    evidence_classification="VOID", unresolved_variables=unresolved)

    # ---- raw extras
    raw = {"systems": raw_sys, "numerics": raw_num,
           "interventions": {iv["intervention_identifier"]: {
               "type": iv.get("type"), "system_identifier": iv.get("system_identifier"),
               "time": iv.get("time"), "end_time": iv.get("end_time"),
               "condition": iv.get("condition"),
               "affected_constraints": iv.get("affected_constraints"),
               "physical_change": iv.get("physical_change", True),
               "data_origin": iv.get("data_origin")} for iv in interventions},
           "supporting": {"thermodynamic_equilibrium": "NOT_ESTABLISHED",
                          "note": "never inferred from stationarity"}}
    inv = inp.get("candidate_inventory")
    if inv:
        stages = ["endpoint", "transient"] + sorted({o.get("stage") for o in cal} - {"endpoint", "transient"})
        compat = {}
        for stg in stages:
            obs = [o for o in cal if o.get("stage") == stg]
            compat[stg] = {}
            for cid in inv.get("identifiers") or []:
                if not obs:
                    compat[stg][cid] = "NOT_TESTED"
                    continue
                so = systems.get(cid)
                if so is None or not so.available:
                    compat[stg][cid] = "VOID"
                    continue
                st = so.states_at([float(o["time"]) for o in obs], hh)
                ok = True
                for o in obs:
                    for k, val in o["state"].items():
                        if abs(st[float(o["time"])][k] - float(val)) > float(o.get("uncertainty_bound") or 0):
                            ok = False
                compat[stg][cid] = "COMPATIBLE" if ok else "INCOMPATIBLE_WITH_DECLARED_MODEL"
        raw["candidate_compatibility"] = compat
        raw["candidate_selection"] = None
        raw["candidate_selection_reason"] = "selection_rule not declared; inventory open-ended"
    return {"instrument_identifier": INSTRUMENT, "execution_status": "EXECUTED",
            "channels": channels, "raw": raw}


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    return x
