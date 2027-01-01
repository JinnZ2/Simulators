#!/usr/bin/env python3
"""Gap G2 synthetic audit: diversity-first vs selection-first search on NK landscapes.

Standard library only. Protocol in README.md of this directory.
Written by Perplexity (GLM 5.3, self-report; Perplexity Computer session).
"""

import argparse
import random
import statistics
import time

# ---------------------------------------------------------------- landscapes


class NK:
    """NK landscape, N loci, neighborhood = locus i and the K following loci
    (wrapping). Contribution tables uniform in [0, 1)."""

    def __init__(self, n, k, rng):
        self.n = n
        self.k = k
        self.tables = [[rng.random() for _ in range(1 << (k + 1))] for _ in range(n)]
        # bit positions in locus i's neighborhood: i, i+1, ..., i+K (mod n)
        self.hood = [[(i + j) % n for j in range(k + 1)] for i in range(n)]
        self._memo = {}

    def fitness(self, g):
        """g: integer whose bit p is locus p. Returns sum of contributions."""
        f = self._memo.get(g)
        if f is not None:
            return f
        total = 0.0
        for i in range(self.n):
            idx = 0
            for b in self.hood[i]:
                idx = (idx << 1) | ((g >> b) & 1)
            total += self.tables[i][idx]
        self._memo[g] = total
        return total

    def global_optimum(self):
        """Exact maximum by gray-code enumeration. Flipping bit p changes only
        the contributions of loci whose neighborhood contains p; per-locus
        neighborhood indexes update by +/- a precomputed power of two."""
        n, k = self.n, self.k
        # affected[p] = list of (locus i, weight of bit p in locus i's index)
        affected = [[] for _ in range(n)]
        for i in range(n):
            for rank, b in enumerate(self.hood[i]):
                affected[b].append((i, 1 << (k - rank)))
        # start at genome 0
        idx = [0] * n
        best = cur = sum(self.tables[i][0] for i in range(n))
        for step in range(1, 1 << n):
            p = (step & -step).bit_length() - 1  # bit flipped by gray step
            bit_on = ((step ^ (step >> 1)) >> p) & 1
            for i, w in affected[p]:
                old = idx[i]
                new = old + w if bit_on else old - w
                cur += self.tables[i][new] - self.tables[i][old]
                idx[i] = new
            if cur > best:
                best = cur
        return best


class TrapNK:
    """Deceptive-task NK variant: each locus's neighborhood carries a standard
    trap function of k=K+1 bits: trap(u) = k if u == k else k-1-u, where u is
    the number of 1-bits in the neighborhood. The all-ones genome is the sole
    global optimum (fitness N*(K+1)); all-zeros is the deceptive attractor
    (fitness N*K). Ruggedness still rises with K via linkage size."""

    def __init__(self, n, k, rng):
        self.n = n
        self.k = k
        self.hood = [[(i + j) % n for j in range(k + 1)] for i in range(n)]
        self._memo = {}

    def fitness(self, g):
        f = self._memo.get(g)
        if f is not None:
            return f
        total = 0.0
        for i in range(self.n):
            u = 0
            for b in self.hood[i]:
                u += (g >> b) & 1
            size = self.k + 1
            total += size if u == size else size - 1 - u
        self._memo[g] = total
        return total

    def global_optimum(self):
        return float(self.n * (self.k + 1))


# ---------------------------------------------------------------- methods


class Budget:
    def __init__(self, landscape):
        self.lk = landscape
        self.count = 0
        self.best = float("-inf")
        self.first_at = {}  # threshold key -> eval index

    def eval(self, g, thresholds):
        self.count += 1
        f = self.lk.fitness(g)
        if f > self.best:
            self.best = f
        for t in thresholds:
            if f >= t and t not in self.first_at:
                self.first_at[t] = self.count
        return f


def hamming(a, b, n):
    return bin(a ^ b).count("1")


def hill_climber(lk, n, rng, budget, thresholds):
    g = rng.getrandbits(n)
    budget.eval(g, thresholds)
    f = lk.fitness(g)
    while budget.count < BUDGET:
        p = rng.randrange(n)
        cand = g ^ (1 << p)
        fc = budget.eval(cand, thresholds)
        if fc >= f:  # accept if not worse (stochastic hill walker)
            g, f = cand, fc


def ga(lk, n, rng, budget, thresholds, pop_size=40, tourn=3, cx=0.9, pm=None):
    pm = pm or (1.0 / n)
    pop = [rng.getrandbits(n) for _ in range(pop_size)]
    fit = [budget.eval(g, thresholds) for g in pop]
    while budget.count < BUDGET:
        new = []
        for _ in range(pop_size):
            if rng.random() < cx:
                a, b = _pick(pop, fit, rng, tourn), _pick(pop, fit, rng, tourn)
                cut = rng.randrange(1, n)
                mask = (1 << cut) - 1
                child = (a & mask) | (b & ~mask)
            else:
                child = _pick(pop, fit, rng, tourn)
            m = 0
            for p in range(n):
                if rng.random() < pm:
                    m |= 1 << p
            child ^= m
            new.append(child)
        pop = new
        fit = [budget.eval(g, thresholds) for g in pop]


def _pick(pop, fit, rng, tourn):
    best = rng.randrange(len(pop))
    for _ in range(tourn - 1):
        i = rng.randrange(len(pop))
        if fit[i] > fit[best]:
            best = i
    return pop[best]


def novelty_search(lk, n, rng, budget, thresholds, pop_size=40, tourn=3,
                   k_nn=15, pm=None):
    pm = pm or (1.0 / n)
    pop = [rng.getrandbits(n) for _ in range(pop_size)]
    archive = list(pop)
    for g in pop:
        budget.eval(g, thresholds)
    while budget.count < BUDGET:
        nov = []
        for g in pop:
            ds = sorted(hamming(g, a, n) for a in archive[-2000:])
            nov.append(sum(ds[:k_nn]) / k_nn)
        new = []
        for _ in range(pop_size):
            parent = _pick(pop, nov, rng, tourn)
            m = 0
            for p in range(n):
                if rng.random() < pm:
                    m |= 1 << p
            child = parent ^ m
            new.append(child)
            archive.append(child)
            budget.eval(child, thresholds)
            if budget.count >= BUDGET:
                break
        pop = new


def map_elites(lk, n, rng, budget, thresholds, half=8, init=100):
    grid = {}
    for _ in range(init):
        g = rng.getrandbits(n)
        f = budget.eval(g, thresholds)
        _elite_insert(grid, g, f, n, half)
    while budget.count < BUDGET:
        parents = list(grid.values())
        parent = parents[rng.randrange(len(parents))]
        p = rng.randrange(n)
        child = parent[0] ^ (1 << p)
        f = budget.eval(child, thresholds)
        _elite_insert(grid, child, f, n, half)


def _elite_insert(grid, g, f, n, half):
    lo = bin(g & ((1 << half) - 1)).count("1")
    hi = bin(g >> half).count("1")
    cell = (lo, hi)
    if cell not in grid or f > grid[cell][1]:
        grid[cell] = (g, f)


# ---------------------------------------------------------------- harness

BUDGET = 4000
K_VALUES = [0, 2, 4, 6, 8, 10, 12, 15]
THRESH_FRAC = 0.98  # fraction of global optimum for evals-to-target


def main():
    global BUDGET
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--budget", type=int, default=4000)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--mode", choices=("random", "trap"), default="random")
    args = ap.parse_args()
    BUDGET = args.budget
    n = args.n

    methods = [
        ("HC", hill_climber),
        ("GA", ga),
        ("NOVELTY", novelty_search),
        ("MAPELITES", map_elites),
    ]

    cls = NK if args.mode == "random" else TrapNK
    print(f"nk-diversity-crossover run ({args.mode} mode): N={n} "
          f"K={K_VALUES} seeds={args.seeds} "
          f"budget={BUDGET} threshold={THRESH_FRAC}*opt")
    print(f"started {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    header = (f"{'K':>3} {'method':<10} {'best/opt':>8} {'sd':>7} "
              f"{'evals-to-98%':>13} {'sd':>9} {'reach':>6}")
    print(header)
    print("-" * len(header))

    for K in K_VALUES:
        per_method = {name: {"frac": [], "evals": []} for name, _ in methods}
        for seed in range(args.seeds):
            rng_master = random.Random(10000 * seed + K)
            landscape = cls(n, K, random.Random(10000 * seed + K))
            opt = landscape.global_optimum()
            t = [THRESH_FRAC * opt]
            for name, fn in methods:
                rng = random.Random(rng_master.randint(0, 1 << 30))
                landscape._memo = {}
                b = Budget(landscape)
                fn(landscape, n, rng, b, t)
                per_method[name]["frac"].append(b.best / opt)
                if t[0] in b.first_at:
                    per_method[name]["evals"].append(b.first_at[t[0]])
        for name, _ in methods:
            d = per_method[name]
            fr = d["frac"]
            ev = d["evals"]
            ev_str = f"{statistics.mean(ev):13.0f}" if ev else " " * 13
            ev_sd = f"{statistics.stdev(ev):9.0f}" if len(ev) > 1 else " " * 9
            print(f"{K:>3} {name:<10} {statistics.mean(fr):8.4f} "
                  f"{statistics.stdev(fr):7.4f} {ev_str} {ev_sd} "
                  f"{len(ev)/args.seeds:>5.0%}")
        print()
    print(f"ended {time.strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
