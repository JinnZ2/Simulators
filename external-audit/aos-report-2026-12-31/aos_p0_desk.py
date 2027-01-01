#!/usr/bin/env python3
"""
aos_p0_desk.py -- Build 0 (desk prototype) for the all-optical-switching grain-scale test.

Deliberately minimal model. It is NOT a prediction of all-optical switching physics.
Its only jobs:
  1. print the barrier and attempt-budget numbers that size the hardware build;
  2. show which term (attempt budget, grain-size spread, absorption spread) dominates
     the ensemble switching curve;
  3. give the sample sizes a switching-probability experiment needs.

Model: single-domain Stoner-Wohlfarth grain, thermally activated over one barrier
during the hot window of the pulse:
    P_i = 1 - exp( -A * exp(-dE_i) ),   A = t_hot / tau0
    dE_i = dE0_i * max(0, 1 - Tpk_i / Tc)      (linear barrier reduction near Tc)
    dE0_i = Ku * V_i / (kB T)                  (V from a log-normal grain diameter)
    Tpk_i = T0 + (Tref - T0) * (F/Fnom) * a_i  (a_i = log-normal absorption/near-field factor)
Clamp Tpk at Tc: above Tc the barrier is zero and the grain is unstable for the window.
"""
import math, random

kB = 1.380649e-23
T0 = 300.0
Tc = 750.0          # FePt Curie temperature, K (Weller 2016)
Ku = 4.5e6          # J/m^3, granular FePt (Weller 2016; single crystal 6.6e6)
Tref = 700.0        # K, median peak temperature reached at nominal fluence F=f_nom
Dm = 8.4e-9         # m, median grain diameter
sigD = 0.18         # sigma_D / D (Weller 2016)

def lnsigma(s):
    return math.sqrt(math.log(1.0 + s * s))

def barrier_kT(D, ku=Ku, T=T0):
    V = math.pi / 6.0 * D**3
    return ku * V / (kB * T)

print("=== 1. Grain barriers (kT at 300 K) ===")
for D_nm in (4.0, 6.0, 8.4, 10.0):
    print(f"D={D_nm:4.1f} nm  Ku=4.5 MJ/m3: dE0={barrier_kT(D_nm*1e-9):7.1f} kT"
          f"   Ku=6.6 MJ/m3: dE0={barrier_kT(D_nm*1e-9, 6.6e6):7.1f} kT")

# size spread of the barrier: V ~ D^3
s_lnD = lnsigma(sigD)
print(f"\nlog-normal diameter spread sigma_D/D={sigD}: sigma_lnD={s_lnD:.3f}")
print(f"barrier spread if V~D^3: sigma_dE/dE = {3*s_lnD:.2f}  (if V~D^2: {2*s_lnD:.2f})")

print("\n=== 2. Attempt budget: what a single pulse can deliver ===")
print("P = 1 - exp(-A exp(-dE)); A = t_hot/tau0 (attempts inside the hot window)")
for A in (0.2, 1.0, 3.0, 10.0, 100.0):
    pmax = 1.0 - math.exp(-A)
    # barrier (kT) at which P reaches 0.5 and 0.99
    def dE_for_P(P):
        y = -math.log(1.0 - P)       # = A exp(-dE)
        return math.log(A / y)
    d50 = dE_for_P(0.5) if pmax >= 0.5 else None
    d99 = dE_for_P(0.99) if pmax >= 0.99 else None
    s50 = "unreachable (needs barrier < 0)" if d50 is None else f"dE_eff={d50:5.2f} kT"
    s99 = "unreachable at any barrier >= 0" if d99 is None else f"dE_eff <= {d99:5.2f} kT"
    print(f"A={A:5.1f}: P_max(barrier fully gone)={pmax:7.4f};  P=0.5 at {s50};  P=0.99 at {s99}")

print("\n=== 3. Ensemble curve under a structured pulse ===")
print("N grains drawn with sigma_D/D=0.18; absorption/near-field spread a_i log-normal;")
print("A = t_hot/tau0; median grain hits Tref=700 K at F/Fnom=1.")
random.seed(7)
N = 200000

def ensemble(sigA, A):
    grains = []
    for _ in range(N):
        D = Dm * math.exp(random.gauss(0.0, s_lnD))
        a = math.exp(random.gauss(0.0, sigA)) if sigA > 0 else 1.0
        grains.append((barrier_kT(D), a))
    # find F at which ensemble P = 0.1, 0.5, 0.9 by bisection over F
    def P_of_F(F):
        tot = 0.0
        for dE0, a in grains:
            Tpk = T0 + (Tref - T0) * F * a
            if Tpk >= Tc:
                tot += 1.0 - math.exp(-A)
            else:
                dE = dE0 * (1.0 - Tpk / Tc)
                tot += 1.0 - math.exp(-A * math.exp(-dE))
        return tot / N
    lo, hi = 0.2, 4.0
    res = {}
    pmax = 1.0 - math.exp(-A)
    for target in (0.1, 0.5, 0.9):
        if target > pmax - 1e-9:
            res[target] = None
            continue
        l, h = lo, hi
        for _ in range(40):
            m = 0.5 * (l + h)
            if P_of_F(m) < target:
                l = m
            else:
                h = m
        res[target] = 0.5 * (l + h)
    return res

for A in (1.0, 3.0, 10.0):
    for sigA in (0.0, 0.05, 0.15, 0.30):
        r = ensemble(sigA, A)
        pm = 1.0 - math.exp(-A)
        f10 = f"{r[0.1]:5.3f}"
        f50 = f"{r[0.5]:5.3f}"
        if r[0.9] is None:
            print(f"A={A:4.1f} sigma_lnA={sigA:4.2f}: F10={f10} F50={f50} F90= n/a   "
                  f"(P_max={pm:.3f} < 0.90: F90 unreachable)")
        else:
            w = r[0.9] / r[0.1]
            print(f"A={A:4.1f} sigma_lnA={sigA:4.2f}: F10={f10} F50={f50} F90={r[0.9]:5.3f}  "
                  f"width F90/F10={w:5.2f}  (P_max={pm:.3f})")

print("\n=== 4. Sample sizes for a per-grain probability test ===")
print("Two-proportion test, one-sided alpha=0.05, power 0.80, p0=0.5 (no bias) vs p1=0.5+dp")
z_a, z_b = 1.6449, 0.8416
def n_per_arm(p0, p1):
    return ((z_a*math.sqrt(p0*(1-p0)) + z_b*math.sqrt(p1*(1-p1))) / (p1-p0))**2
for dp in (0.02, 0.05, 0.10, 0.20):
    p0 = 0.5
    p1 = p0 + dp
    n = n_per_arm(p0, p1)
    print(f"bias dp={dp:4.2f} (p0={p0}, p1={p1}): ~{math.ceil(n):6d} grains per arm at one fluence")

print("\n=== 5. Grains under a write footprint (hex packing, 8.4 nm grains, area per grain ~ 61.5 nm^2) ===")
a_grain = math.pi/4*Dm**2/0.9 * 1e18  # nm^2
for d_nm in (10.0, 20.0, 100.0, 240.0, 500.0, 1360.0):
    area = math.pi/4*d_nm**2
    print(f"spot/patch {d_nm:6.1f} nm across: area {area:9.0f} nm^2 -> ~{area/a_grain:7.1f} grains (area/grain={a_grain:.1f} nm^2)")
