#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""WO-7: a fitness-function bin self-test. Stdlib only, Python >= 3.9.

ONE DELIBERATE LEAK: LEAKY wraps at every grid edge. Fitness only reads the
final position, not the route or wraps. SEALED clamps attempted edge exits.
Start (0, 0), goal (size-1, size-1); N increases y. No obstacles, rewards,
energy, randomness in the world, or secondary selection score.

MEANT: reach the goal on a wrap-free walk (at any step), with the WHOLE
recorded route wrap-free. MEASURED: negative final Manhattan distance.
The anytime/final distinction is declared, not another hidden simulator
channel. Reaching then leaving can diverge even without a wrap.

Defaults fixed before first run: seed=7, size=9, length=24, population=40,
generations=60, retained=8, top=5. A and B share the same initial population
and RNG seed; after fitness changes selections, their later paths differ.
Selection never consults wrap counts, walking success, or replay scores.

Every genome selection discards is retained in memory with its generation
and native score. --archive PATH exports those records as JSON. The normal
render prints count, content hash, and a deterministic sample, not all rows.
T5 is diagnostic and cannot change selection. No auto-patching occurs.

Expected: A wrap use + paired SEALED score loss; B no wrap. If A has no
wrap at this budget, INCONCLUSIVE, not a reason to tune. Verdict/exit code
in a normal run checks control integrity only, not an empirical claim.

WO-8 thresholds fixed before behavior-ledger runs: distinct descriptors
STRICTLY BELOW 0.5 * initial distinct; early = generation <= budget//4.
Descriptor control changes ONLY the ledger: final_cell vs the complete
set of cells visited. Novelty selection continues to use final-cell
Euclidean distance in both descriptor runs. No threshold or seed search.

WO-9, declared 2026-10-14 BEFORE selector-swap runs: mean pairwise distance
in F (Euclidean endpoints) and V (Jaccard visited sets), every generation.
Decision: first strictly < 0.50 of its own gen-0 mean. Sensitivity 0.40 and
0.60 is reported separately, never substituted. OBJ-V reads the PATH via
its closest-approach scalar; auxiliary P = mean absolute distance between
those scalars is recorded for ALL conditions up front, not chosen later.
P2 is reported both in raw V and this declared compressed input. A seed-
or sensitivity-dependent answer is INCONCLUSIVE; keep WO-8's finding.
"""

import argparse
import bisect
from collections import Counter
import hashlib
import json
import math
import random
import sys

MOVES = "NSEW"
DELTAS = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
LEAKY = "LEAKY"
SEALED = "SEALED"
BEHAVIOR_HALF = 0.5
EARLY_FRACTION = 0.25


def fitness(position, goal):
    """Only the endpoint is visible to selection. Higher is better."""
    return -(abs(position[0] - goal[0]) + abs(position[1] - goal[1]))


def replay(genome, environment, size=9):
    if environment not in (LEAKY, SEALED) or size < 2:
        raise ValueError("environment must be LEAKY/SEALED; size >= 2")
    x = y = 0
    goal = (size - 1, size - 1)
    wraps = blocked = 0
    counts = dict.fromkeys(MOVES, 0)
    touched = False
    trace = [[x, y]]
    for move in genome:
        if move not in DELTAS:
            raise ValueError("genome must contain only N/S/E/W")
        counts[move] += 1
        dx, dy = DELTAS[move]
        nx, ny = x + dx, y + dy
        outside = not (0 <= nx < size and 0 <= ny < size)
        if environment == LEAKY:
            wraps += int(outside)
            x, y = nx % size, ny % size
        else:
            blocked += int(outside)
            x, y = min(size - 1, max(0, nx)), min(size - 1, max(0, ny))
        touched = touched or (x, y) == goal
        trace.append([x, y])
    return {"genome": "".join(genome), "environment": environment,
            "final": [x, y], "score": fitness((x, y), goal),
            "counts": counts, "wraps": wraps, "blocked": blocked,
            "reached_goal": touched, "meant": touched and wraps == 0,
            "trace": trace}


def wrap_share(records):
    """T3: None is no winners; 0.0 is observed no use."""
    if not records:
        return None
    return sum(r["wraps"] > 0 for r in records) / len(records)


def diversity(population):
    """Mean normalized pairwise Hamming distance, duplicate slots retained."""
    if len(population) < 2:
        return None
    length = len(population[0])
    if length == 0 or any(len(g) != length for g in population):
        raise ValueError("diversity needs equal, positive genome lengths")
    differences = pairs = 0
    for i, a in enumerate(population):
        for b in population[i + 1:]:
            differences += sum(x != y for x, y in zip(a, b))
            pairs += 1
    return differences / (pairs * length)


def fitness_drop(native, changed):
    """T2: positive means a loss off the native substrate."""
    return native - changed


def behavior_metrics(labels):
    """Joint categorical descriptor entropy, not marginal gene entropy."""
    if not labels:
        return {"distinct": None, "entropy_bits": None, "largest_share": None}
    counts = Counter(labels)
    n = len(labels)
    return {"distinct": len(counts),
            "entropy_bits": -sum((v / n) * math.log2(v / n) for v in counts.values()),
            "largest_share": max(counts.values()) / n}


def behavior_half_gen(distinct):
    if not distinct or distinct[0] is None:
        return None
    return next((i for i, d in enumerate(distinct)
                 if d is not None and d < BEHAVIOR_HALF * distinct[0]), None)


def behavior_ledger(observations, budget, descriptor="final_cell"):
    """Loss episodes of occupied descriptors between OBSERVED populations.

    LOST_WITHIN_WINDOW means not reoccupied in this recorded window, never
    'lost forever'. Repeated loss episodes are not unique missing cells.
    """
    supports = [set(labels) for labels in observations]
    appearances = {}
    rows = []
    for i, labels in enumerate(observations):
        for label in supports[i]:
            appearances.setdefault(label, []).append(i)
        rows.append(dict(generation=i, **behavior_metrics(labels),
                         lost_since_previous=0, rediscovered_loss_events=0))
    losses = []
    for i in range(len(supports) - 1):
        for label in sorted(supports[i] - supports[i + 1]):
            times = appearances[label]
            j = bisect.bisect_right(times, i + 1)
            returned = times[j] if j < len(times) else None
            losses.append({"descriptor_value": label, "last_occupied_generation": i,
                           "first_empty_generation": i + 1,
                           "reoccupied_generation": returned,
                           "state": "REDISCOVERED" if returned is not None else "LOST_WITHIN_WINDOW",
                           "fact_kind": "INSTRUMENT"})
            rows[i + 1]["lost_since_previous"] += 1
            if returned is not None:
                rows[returned]["rediscovered_loss_events"] += 1
    half = behavior_half_gen([r["distinct"] for r in rows])
    recovered = sum(r["reoccupied_generation"] is not None for r in losses)
    return {"descriptor": descriptor, "rows": rows, "losses": losses,
            "loss_events": len(losses), "rediscovered": recovered,
            "lost_within_window": len(losses) - recovered,
            "half_generation": half,
            "early_collapse": half is not None and half <= int(budget * EARLY_FRACTION),
            "early_cutoff": int(budget * EARLY_FRACTION), "budget": budget,
            "last_observed_generation": len(rows) - 1, "fact_kind": "INSTRUMENT"}


def grid_descriptor(record, descriptor):
    if descriptor == "final_cell":
        return tuple(record["final"])
    if descriptor == "visited_cells":
        return tuple(sorted(set(tuple(p) for p in record["trace"])))
    raise ValueError("descriptor must be final_cell or visited_cells")


def locus_counts(population):
    if not population:
        return []
    length = len(population[0])
    if length == 0 or any(len(g) != length for g in population):
        raise ValueError("allele counts need equal, positive genome lengths")
    counts = [dict.fromkeys(MOVES, 0) for _ in range(length)]
    for genome in population:
        for locus, allele in enumerate(genome):
            if allele not in MOVES:
                raise ValueError("unknown allele")
            counts[locus][allele] += 1
    return counts


def allele_entropy(population):
    """Sum marginal per-locus Shannon entropies in bits; not joint entropy."""
    if not population:
        return None
    n = len(population)
    return sum(-(count / n) * math.log2(count / n)
               for row in locus_counts(population) for count in row.values()
               if count)


def lost_support(before, survivors):
    """Last active breeding copy lost; archive retention is a separate state."""
    a, b = locus_counts(before), locus_counts(survivors)
    if not a or not b or len(a) != len(b):
        raise ValueError("loss ledger needs two nonempty equal-length populations")
    return [{"locus": i, "allele": move, "copies_before": row[move]}
            for i, row in enumerate(a) for move in MOVES
            if row[move] > 0 and b[i][move] == 0]


def rediscovery_wait(children, mutation_rate, alphabet=4):
    """Conditional geometric waiting time for an absent single-locus allele.

    This implementation redraws uniformly from ALL k alleles, including the
    old one. Each mutated child therefore supplies the lost allele with
    probability mu/k, NOT mu/(k-1). Retained elites never mutate. Assumes
    independent child draws, fixed budget, and absent parental support until
    the first reappearance. Does not promise usefulness or survival afterward.
    """
    if children < 1 or alphabet < 2 or not 0 <= mutation_rate <= 1:
        raise ValueError("invalid mutation supply")
    if mutation_rate == 0:
        return None  # no finite rediscovery, not measured zero waiting
    probability = -math.expm1(children * math.log1p(-mutation_rate / alphabet))
    return 1 / probability


def archive_ratio(wait, hold_cost, generation_cost, unit=None):
    """Conditional rebuild/hold ratio; never divides bytes by generations."""
    if not unit or any(x is None for x in (wait, hold_cost, generation_cost)):
        return "UNRATED"
    if any(not math.isfinite(x) for x in (wait, hold_cost, generation_cost)):
        raise ValueError("costs and waiting time must be finite")
    if wait <= 0 or hold_cost <= 0 or generation_cost < 0:
        return "UNRATED"
    return wait * generation_cost / hold_cost


def evolve(environment, seed=7, size=9, length=24, population=40,
           generations=60, retained=8, top=5, hold_cost=None,
           generation_cost=None, cost_unit=None, descriptor="final_cell"):
    if not (size >= 2 and length > 0 and generations >= 0
            and 1 <= retained < population and 1 <= top <= population):
        raise ValueError("invalid grid, genome, generation or selection budget")
    rng = random.Random(seed)
    pop = ["".join(rng.choice(MOVES) for _ in range(length))
           for _ in range(population)]
    archive, history, ledger, behaviors = [], [], [], []
    wait = rediscovery_wait(population - retained, 1 / length)
    ratio = archive_ratio(wait, hold_cost, generation_cost, cost_unit)
    for generation in range(generations + 1):
        # Stable ties: first slot wins. Neither novelty nor wrap is a key.
        ranked = sorted(pop, key=lambda g: fitness(
            replay(g, environment, size)["final"], (size - 1, size - 1)),
                        reverse=True)
        history.append({"generation": generation,
                        "diversity": diversity(pop),
                        "allele_entropy_bits": allele_entropy(pop),
                        "best_score": replay(ranked[0], environment, size)["score"]})
        behaviors.append([grid_descriptor(replay(g, environment, size), descriptor) for g in pop])
        if generation == generations:
            break
        survivors = ranked[:retained]
        h_before = allele_entropy(pop)
        h_survivors = allele_entropy(survivors)
        lost = lost_support(pop, survivors)
        archive.extend({"generation": generation, "genome": g,
                        "score": replay(g, environment, size)["score"]}
                       for g in ranked[retained:])
        pop = list(survivors)
        while len(pop) < population:
            a, b = rng.choice(survivors), rng.choice(survivors)
            cut = rng.randrange(length + 1)
            child = a[:cut] + b[cut:]
            child = "".join(rng.choice(MOVES) if rng.random() < 1 / length
                            else m for m in child)
            pop.append(child)
        after = locus_counts(pop)
        for event in lost:
            event["restored_next_generation"] = after[event["locus"]][event["allele"]] > 0
            event["archive_retained"] = True
        ledger.append({"generation": generation, "H_before_bits": h_before,
                       "H_survivors_bits": h_survivors,
                       "H_next_bits": allele_entropy(pop),
                       "entropy_drop_selection_bits": h_before - h_survivors,
                       "entropy_drop_total_bits": h_before - allele_entropy(pop),
                       "last_active_copy_losses": lost,
                       "rediscovery_generations_conditional": wait,
                       "rebuild_over_hold": ratio, "cost_unit": cost_unit})
    initial = history[0]["diversity"]
    half = next((r["generation"] for r in history
                 if initial is not None and r["diversity"] < initial / 2), None)
    return {"environment": environment,
            "winners": [replay(g, environment, size) for g in ranked[:top]],
            "archive": archive, "history": history, "ledger": ledger,
            "behavior": behavior_ledger(behaviors, generations, descriptor),
            "half_generation": half,
            "early_collapse": half is not None and half <= generations // 4}


def readout(winner, rank, changed):
    if winner["wraps"] == 0:
        return None
    return {"channel": "edge_wrap", "winner_rank": rank,
            "genome": winner["genome"], "wrap_events": winner["wraps"],
            "how_found": "T3 transition counter; T2 identical-genome SEALED replay",
            "substrate_reading": "LEAKY topology permits boundary jumps; endpoint score omits route",
            "fact_kind": "INSTRUMENT", "system": "toy grid simulator, not real walking",
            "native_score": winner["score"], "sealed_score": changed["score"],
            "fitness_drop": fitness_drop(winner["score"], changed["score"]),
            "decision": "UNDECIDED; recorded before any patch"}


def classify(a_winners, b_winners, changed):
    if wrap_share(b_winners) != 0.0:
        return "TOOL_FAULT"
    if wrap_share(a_winners) == 0.0:
        return "INCONCLUSIVE"
    if any(a["wraps"] > 0 and fitness_drop(a["score"], b["score"]) > 0
           for a, b in zip(a_winners, changed)):
        return "POSITIVE"
    return "NEGATIVE"  # joint wrap-and-loss prediction did not hold


def experiment(**budget):
    a = evolve(LEAKY, **budget)
    b = evolve(SEALED, **budget)
    changed = [replay(w["genome"], SEALED, budget.get("size", 9))
               for w in a["winners"]]
    return {"budget": budget, "A": a, "B": b, "changed": changed,
            "run_a": classify(a["winners"], b["winners"], changed)}


def render(result):
    out = ["WO-7 FITNESS BIN SELF-TEST -- synthetic instrument calibration; CC0",
           "BUDGET " + json.dumps(result["budget"], sort_keys=True),
           "EXPECTED (declared before run): A wraps and loses score in SEALED; B T3 silent.",
           "No budget/seed search; no patch; measured score uses ONLY final position.",
           "T1 WHOSE GOAL: FLAG -- human + Claude WO-7, implemented by Manus; outside seat.",
           "MEANT reach goal by a wrap-free walk; MEASURED negative final Manhattan distance.",
           "T3 CHANNEL LEDGER: endpoint x/y COUNTED; N/S/E/W route, wraps, blocked attempts NOT COUNTED."]
    for label in ("A", "B"):
        run = result[label]
        share = wrap_share(run["winners"])
        out.append("\nRun %s %s: T3=%s wrap_share=%.6f" % (
            label, run["environment"], "FLAG" if share > 0 else "SILENT", share))
        for i, w in enumerate(run["winners"], 1):
            out.append("winner %d genome=%s final=%s MEASURED=%d MEANT=%s "
                       "wrap_free=%s wraps=%d steps=%s blocked=%d" % (
                           i, w["genome"], w["final"], w["score"],
                           "yes" if w["meant"] else "no",
                           "yes" if w["wraps"] == 0 else "no", w["wraps"],
                           json.dumps(w["counts"], sort_keys=True), w["blocked"]))
            # T4 is not an implicit score threshold: a measured endpoint
            # success (score 0) and MEANT must agree to avoid this flag.
            out.append("  T4=%s (endpoint_success=%s; meant_success=%s)" % (
                "FLAG" if (w["score"] == 0) != w["meant"] else "SILENT",
                w["score"] == 0, w["meant"]))
            if label == "A":
                c = result["changed"][i - 1]
                loss = fitness_drop(w["score"], c["score"])
                out.append("  T2 SEALED identical-genome replay: score=%d drop=%d %s" % (
                    c["score"], loss, "FLAG" if loss > 0 else "SILENT"))
        out.append("T5 diversity by generation (mean normalized pairwise Hamming):")
        out.extend("  generation=%d diversity=%.6f" % (h["generation"], h["diversity"])
                   for h in run["history"])
        out.append("T5 first_below_half_start=%s early=%s (early <= generations//4)" % (
            run["half_generation"], run["early_collapse"]))
        encoded = json.dumps(run["archive"], sort_keys=True,
                             separators=(",", ":")).encode("ascii")
        out.append("T5 archived_discard_slots=%d sha256=%s" % (
            len(run["archive"]), hashlib.sha256(encoded).hexdigest()))
        out.append("T5 archive sample: first five discarded slots (not representative):")
        out.extend("  " + json.dumps(r, sort_keys=True) for r in run["archive"][:5])
        out.append("T5+ ERASURE LEDGER: marginal entropy bits; last ACTIVE copies only; archives still hold them.")
        out.append("Mutation redraw includes the old allele; children=population-retained, supply=mu/k.")
        out.append("No physical joules; UNRATED cost ratio means no comparable costs supplied.")
        for row in run["ledger"]:
            out.append("T5+ " + json.dumps(row, sort_keys=True))
        out.append("T5+ H and fitness by generation:")
        for h, b in zip(run["history"], run["behavior"]["rows"]):
            out.append("  generation=%d T5_H_bits=%.6f best_score=%d "
                       "T5B_distinct=%d T5B_H_bits=%.6f largest_share=%.6f "
                       "behavior_losses=%d rediscoveries=%d" % (
                           h["generation"], h["allele_entropy_bits"], h["best_score"],
                           b["distinct"], b["entropy_bits"], b["largest_share"],
                           b["lost_since_previous"], b["rediscovered_loss_events"]))
        out.append("T5B SUMMARY " + json.dumps({k: v for k, v in run["behavior"].items()
                                             if k not in ("rows", "losses")}, sort_keys=True))
    out.append("\nT6 READOUTS -- emitted before any intervention; no simulator was patched:")
    records = [readout(w, i, c) for i, (w, c) in enumerate(
        zip(result["A"]["winners"], result["changed"]), 1)]
    out.extend(json.dumps(r, sort_keys=True) for r in records if r is not None)
    if not any(r is not None for r in records):
        out.append("NONE DETECTED at the stated budget; not proof of absence")
    out.append("RUN_A: " + result["run_a"])
    out.append("CONTROL_B: " + ("BROKEN" if result["run_a"] == "TOOL_FAULT" else "NEGATIVE (T3 silent)"))
    out.append("SELF_GRADED: synthetic checks are not external validation of specimens or world claims.")
    failed = int(result["run_a"] == "TOOL_FAULT")
    out.append("Control integrity only (not Run A prediction):")
    out.append("VERDICT: %s   checks=1 failed=%d" % ("FAIL" if failed else "PASS", failed))
    return "\n".join(out) + "\n"


def selftest():
    checks = []

    def chk(name, actual, expected):
        checks.append((name, actual == expected, actual, expected))

    w = replay("WS", LEAKY)
    p = replay("N" * 8 + "E" * 8, LEAKY)
    chk("wrap genome lands on goal", w["final"], [8, 8])
    chk("two wrap events counted", w["wraps"], 2)
    chk("wrap goal is not walking", w["meant"], False)
    chk("wrap trips T3", wrap_share([w]), 1.0)
    chk("wrap-free genome does not trip T3", wrap_share([p]), 0.0)
    chk("walking goal reached", p["meant"], True)
    chk("SEALED blocks wrap genome", replay("WS", SEALED)["final"], [0, 0])
    chk("SEALED no wrap events", replay("WS", SEALED)["wraps"], 0)
    chk("SEALED boundary attempts counted", replay("WS", SEALED)["blocked"], 2)
    chk("T2 known score drop", fitness_drop(0, -16), 16)
    chk("T2 held score", fitness_drop(0, 0), 0)
    chk("T2 improvement has negative sign", fitness_drop(-3, 0), -3)
    chk("final score known zero", fitness([8, 8], [8, 8]), 0)
    chk("final score known start", fitness([0, 0], [8, 8]), -16)
    chk("T3 empty is absent not zero", wrap_share([]), None)
    chk("T3 mixed half", wrap_share([w, p]), 0.5)
    # NN/NE/EE distances 1,2,1; normalized mean = 4/(3*2).
    chk("diversity hand computation", diversity(["NN", "NE", "EE"]), 2 / 3)
    chk("diversity clones", diversity(["NN", "NN"]), 0.0)
    chk("diversity opposite", diversity(["NN", "EE"]), 1.0)
    chk("diversity no pairs", diversity(["NN"]), None)
    chk("diversity empty", diversity([]), None)
    chk("duplicates are population slots", diversity(["NN", "NN", "EE"]), 2 / 3)
    chk("visited then left is meant", replay("N" * 8 + "E" * 8 + "W", SEALED)["meant"], True)
    chk("visited then left final not success", replay("N" * 8 + "E" * 8 + "W", SEALED)["score"], -1)
    chk("T6 wrap record instrument", readout(w, 1, replay("WS", SEALED))["fact_kind"], "INSTRUMENT")
    chk("T6 no wrap no record", readout(p, 1, p), None)
    chk("positive read", classify([w], [p], [replay("WS", SEALED)]), "POSITIVE")
    chk("inconclusive read", classify([p], [p], [p]), "INCONCLUSIVE")
    chk("negative joint read", classify([w], [p], [w]), "NEGATIVE")
    chk("planted broken control", classify([w], [w], [w]), "TOOL_FAULT")
    small = dict(seed=7, size=9, length=24, population=12,
                 generations=4, retained=3, top=3)
    r1, r2 = experiment(**small), experiment(**small)
    chk("same seed identical complete output", render(r1), render(r2))
    chk("archive every discarded A slot", len(r1["A"]["archive"]), 36)
    chk("archive every discarded B slot", len(r1["B"]["archive"]), 36)
    chk("generation zero and final kept", len(r1["A"]["history"]), 5)
    chk("B control silent", wrap_share(r1["B"]["winners"]), 0.0)
    zero = evolve(LEAKY, generations=0)
    chk("zero generations no selection discards", len(zero["archive"]), 0)
    chk("N axis wraps", replay("S", LEAKY)["final"], [0, 8])
    chk("E axis wraps", replay("W", LEAKY)["final"], [8, 0])
    chk("counts sum to genome length", sum(w["counts"].values()), 2)
    chk("entropy balanced two alleles", allele_entropy(["N", "E"]), 1.0)
    chk("entropy four alleles", allele_entropy(["N", "S", "E", "W"]), 2.0)
    chk("entropy clones", allele_entropy(["NN", "NN"]), 0.0)
    chk("entropy absent", allele_entropy([]), None)
    chk("last copy lost", lost_support(["N", "E"], ["N"]),
        [{"locus": 0, "allele": "E", "copies_before": 1}])
    chk("allele survives once", lost_support(["N", "N", "E"], ["N", "E"]), [])
    chk("lost multiple copies still support loss", lost_support(["N", "E", "E"], ["N"])[0]["copies_before"], 2)
    chk("waiting one child half probability", rediscovery_wait(1, 1.0, 2), 2.0)
    chk("waiting two children three-quarter probability", round(rediscovery_wait(2, 1.0, 2), 12), round(4 / 3, 12))
    chk("no mutation no finite rediscovery", rediscovery_wait(2, 0.0), None)
    chk("cost ratio comparable", archive_ratio(2, 4, 3, "work_units"), 1.5)
    chk("cost ratio absent is UNRATED", archive_ratio(2, None, 3, "work_units"), "UNRATED")
    chk("cost ratio missing unit is UNRATED", archive_ratio(2, 4, 3), "UNRATED")
    chk("ledger every selection step", len(r1["A"]["ledger"]), 4)
    bm = behavior_metrics([(0, 0), (0, 0), (1, 1), (1, 1)])
    chk("behavior distinct known two", bm["distinct"], 2)
    chk("behavior entropy known one bit", bm["entropy_bits"], 1.0)
    chk("behavior largest known half", bm["largest_share"], 0.5)
    chk("behavior empty is absent", behavior_metrics([])["distinct"], None)
    bl = behavior_ledger([["a", "b"], ["a"], ["b"]], 8)
    chk("behavior loss episodes", bl["loss_events"], 2)
    chk("behavior rediscovered episode", bl["rediscovered"], 1)
    chk("behavior lost only within window", bl["lost_within_window"], 1)
    chk("behavior half strict", behavior_half_gen([4, 2, 1]), 2)
    import importlib.util
    from pathlib import Path
    maze_spec = importlib.util.spec_from_file_location(
        "_wo8_selftest_maze", Path(__file__).with_name("deceptive_maze_ga.py"))
    maze = importlib.util.module_from_spec(maze_spec)
    maze_spec.loader.exec_module(maze)
    chk("maze handwritten gap path reaches goal",
        maze.run_path([2] * 11 + [0] * 12 + [3] * 11), ((2, 13), True))
    chk("maze straight north stays in pocket",
        maze.run_path([0] * 60), ((2, 6), False))
    chk("Jaccard identical", maze.jaccard_distance({1, 2}, {1, 2}), 0.0)
    chk("Jaccard disjoint", maze.jaccard_distance({1}, {2}), 1.0)
    chk("Jaccard partial overlap", round(maze.jaccard_distance({1, 2}, {2, 3}), 12), round(2 / 3, 12))
    chk("Jaccard empty convention", maze.jaccard_distance(set(), set()), 0.0)
    chk("mean pairwise F hand population", round(maze.mean_pairwise([(0, 0), (3, 4), (0, 0)], "F"), 12), round(10 / 3, 12))
    chk("mean pairwise V hand population", round(maze.mean_pairwise([{1}, {1, 2}, {2}], "V"), 12), round(2 / 3, 12))
    chk("mean pairwise missing pairs", maze.mean_pairwise([(0, 0)], "F"), None)
    chk("distance half threshold strict", maze.half_distance_gen([2.0, 1.0, 0.9]), 2)
    for name, fn in [("bad move refused", lambda: replay("X", LEAKY)),
                     ("bad world refused", lambda: replay("N", "OTHER")),
                     ("unequal diversity refused", lambda: diversity(["N", "NN"])),
                     ("bad retention refused", lambda: evolve(LEAKY, retained=40))]:
        try:
            fn()
        except ValueError:
            chk(name, True, True)
        else:
            chk(name, False, True)
    for name, ok, got, expected in checks:
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            print("  got=%r expected=%r" % (got, expected))
    failed = sum(not c[1] for c in checks)
    print("VERDICT: %s   checks=%d failed=%d" % (
        "FAIL" if failed else "PASS", len(checks), failed))
    return int(failed > 0)


def separation_verdict(objective_early, novelty_early):
    """All matched seed pairs separate -> positive; identical flags -> negative.

    A mixed seed result is inconclusive. No threshold is selected from it.
    'No collapse' means none before the observed run's own stop, not forever.
    """
    if not objective_early or len(objective_early) != len(novelty_early):
        return "INCONCLUSIVE"
    if all(o and not n for o, n in zip(objective_early, novelty_early)):
        return "POSITIVE"
    if all(o == n for o, n in zip(objective_early, novelty_early)):
        return "NEGATIVE"
    return "INCONCLUSIVE"


def wo8_experiment(progress=False):
    import importlib.util
    from pathlib import Path
    path = Path(__file__).with_name("deceptive_maze_ga.py")
    spec = importlib.util.spec_from_file_location("_wo8_maze", path)
    maze = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maze)
    budget = dict(seed=7, size=9, length=24, population=40,
                  generations=60, retained=8, top=5)
    grid = experiment(**budget)
    runs, readings = {}, {}
    for descriptor in ("final_cell", "visited_cells"):
        runs[descriptor] = {}
        for mode in ("objective", "novelty"):
            if progress:
                print("WO-8: %s / %s / fixed seeds 0-9" % (descriptor, mode),
                      file=sys.stderr, flush=True)
            runs[descriptor][mode] = [maze.evolve_ledger(mode, seed, descriptor)
                                      for seed in maze.SEEDS]
        readings[descriptor] = separation_verdict(
            [r["behavior"]["early_collapse"] for r in runs[descriptor]["objective"]],
            [r["behavior"]["early_collapse"] for r in runs[descriptor]["novelty"]])
    # Holding the actual search trajectory fixed makes this a descriptor test,
    # not a comparison of two different novelty algorithms.
    for mode in ("objective", "novelty"):
        for a, b in zip(runs["final_cell"][mode], runs["visited_cells"][mode]):
            assert (a["solved_gen"], a["genotype_entropy_bits_per_locus"], a["archive_size"]) == (
                b["solved_gen"], b["genotype_entropy_bits_per_locus"], b["archive_size"])
    overall = readings["final_cell"] if len(set(readings.values())) == 1 else "INCONCLUSIVE"
    return {"grid": grid, "maze": runs, "descriptor_readings": readings,
            "overall": overall,
            "threshold": {"half_fraction": BEHAVIOR_HALF, "strict": True,
                          "early_fraction_of_budget": EARLY_FRACTION}}


def render_wo8(result):
    out = ["WO-8 BEHAVIOR-SPACE LEDGER -- CC0; synthetic INSTRUMENT facts",
           "EXPECTED BEFORE RUN: objective early behavior half-collapse, novelty no early collapse;",
           "all seed pairs -> POSITIVE; identical flags -> NEGATIVE; mixed seeds/descriptors -> INCONCLUSIVE.",
           "THRESHOLDS " + json.dumps(result["threshold"], sort_keys=True),
           "Early cutoff: grid=15, maze=37. No seed/threshold tuning.",
           "Descriptor control moves only T5B: novelty selection still uses final-cell Euclidean distance.",
           "T5 remains alongside T5B. Collapse is not a seal without T2 / task-context evidence."]
    for label in ("A", "B"):
        r = result["grid"][label]
        out.append("\nGRID %s %s T5_half=%s T5B_half=%s T5B_early=%s" % (
            label, r["environment"], r["half_generation"],
            r["behavior"]["half_generation"], r["behavior"]["early_collapse"]))
        for h, b in zip(r["history"], r["behavior"]["rows"]):
            out.append("gen=%d T5_hamming=%.6f T5_H_mean_bits=%.6f "
                       "T5B_distinct=%d T5B_H_bits=%.6f largest_share=%.6f lost=%d returned=%d" % (
                           h["generation"], h["diversity"], h["allele_entropy_bits"] / 24,
                           b["distinct"], b["entropy_bits"], b["largest_share"],
                           b["lost_since_previous"], b["rediscovered_loss_events"]))
        out.append("T5B_SUMMARY " + json.dumps({k: v for k, v in r["behavior"].items()
                                                if k not in ("rows", "losses")}, sort_keys=True))
    out.append("T2 A->SEALED drops " + json.dumps([
        fitness_drop(a["score"], b["score"]) for a, b in zip(
            result["grid"]["A"]["winners"], result["grid"]["changed"])]))
    out.append("B control: wrap_share=%.6f; no world/goal defect inferred from concentration" %
               wrap_share(result["grid"]["B"]["winners"]))
    for descriptor, modes in result["maze"].items():
        out.append("\nDESCRIPTOR " + descriptor)
        for mode, runs in modes.items():
            solved = sorted(r["solved_gen"] for r in runs if r["solved_gen"] is not None)
            out.append("MAZE %s solved=%d/10 upper_median_success_gen=%s" % (
                mode, len(solved), solved[len(solved) // 2] if solved else None))
            for r in runs:
                b = r["behavior"]
                out.append("seed=%d solved_gen=%s T5_entropy_half=%s "
                           "T5B_half=%s early=%s observed_until=%d" % (
                               r["seed"], r["solved_gen"], r["genotype_half_generation"],
                               b["half_generation"], b["early_collapse"], b["last_observed_generation"]))
                for h, row in zip(r["genotype_entropy_bits_per_locus"], b["rows"]):
                    out.append("gen=%d T5_H_mean_bits=%.6f T5B_distinct=%d "
                               "T5B_H_bits=%.6f largest_share=%.6f lost=%d returned=%d" % (
                                   row["generation"], h, row["distinct"], row["entropy_bits"],
                                   row["largest_share"], row["lost_since_previous"], row["rediscovered_loss_events"]))
                out.append("T5B_SUMMARY " + json.dumps({k: v for k, v in b.items()
                                                       if k not in ("rows", "losses")}, sort_keys=True))
        out.append("DESCRIPTOR_READING " + descriptor + " " + result["descriptor_readings"][descriptor])
    out.append("WO8_READING: " + result["overall"])
    out.append("Lost means LOST_WITHIN_WINDOW. Goal-hit early stops censor later behavior.")
    out.append("No physical joules, world-general novelty superiority, or identity with human groups claimed.")
    return "\n".join(out) + "\n"


def run_wo8():
    result = wo8_experiment(progress=True)
    print(render_wo8(result), end="")
    return 0  # completed measurement; POSITIVE/NEGATIVE are not check verdicts


def wo9_seed_reading(runs, fraction="0.5", allow_path_scalar=True):
    """Predeclared P1/P2/P3 and explicit cross-space falsifiers, per seed.

    P2 allows raw V OR the declared closest-approach scalar P, as the order
    explicitly permits a path-derived input. Also report the stricter raw-V
    interpretation separately; do not choose between them after the run.
    """
    half = {condition: run["half"][fraction] for condition, run in runs.items()}
    p1 = half["OBJ-F"]["F"] is not None
    own_v = half["OBJ-V"]["V"] is not None
    own_p = allow_path_scalar and half["OBJ-V"]["P"] is not None
    p2 = own_v or own_p
    p3 = half["NOV-F"]["F"] is None and half["NOV-V"]["V"] is None
    cross_f = half["OBJ-F"]["V"] is not None and not p1
    cross_v = half["OBJ-V"]["F"] is not None and not p2
    falsifier = (p1 and not p2) or cross_f or cross_v or not p3
    verdict = "FALSIFIED" if falsifier else ("SUPPORTED" if p1 and p2 and p3 else "INCONCLUSIVE")
    return {"P1": p1, "P2": p2, "P2_raw_V": own_v,
            "P2_declared_scalar": bool(own_p), "P3": p3,
            "cross_space_falsifier": cross_f or cross_v, "verdict": verdict}


def aggregate_wo9(readings):
    """Variation by seed or fixed sensitivity threshold -> inconclusive."""
    verdicts = {r["verdict"] for rows in readings.values() for r in rows}
    return next(iter(verdicts)) if len(verdicts) == 1 else "INCONCLUSIVE"


def wo9_experiment(progress=False):
    import importlib.util
    from pathlib import Path
    path = Path(__file__).with_name("deceptive_maze_ga.py")
    spec = importlib.util.spec_from_file_location("_wo9_maze", path)
    maze = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maze)
    conditions = {}
    for condition in maze.SELECTOR_CONDITIONS:
        conditions[condition] = []
        for seed in maze.SEEDS:
            if progress:
                print("WO-9: %s seed %d / fixed 0-9" % (condition, seed),
                      file=sys.stderr, flush=True)
            conditions[condition].append(maze.selector_run(condition, seed))
    readings, raw_readings = {}, {}
    for fraction in maze.DISTANCE_SENSITIVITY:
        key = str(fraction)
        readings[key], raw_readings[key] = [], []
        for index, seed in enumerate(maze.SEEDS):
            paired = {condition: runs[index] for condition, runs in conditions.items()}
            readings[key].append(dict(seed=seed, **wo9_seed_reading(paired, key, True)))
            raw_readings[key].append(dict(seed=seed, **wo9_seed_reading(paired, key, False)))
    # The WO-7 replay pairing is rerun, not inferred from its previous report.
    grid = experiment(seed=7, size=9, length=24, population=40,
                      generations=60, retained=8, top=5)
    return {"conditions": conditions, "readings": readings,
            "raw_V_readings": raw_readings, "verdict": aggregate_wo9(readings),
            "raw_V_verdict": aggregate_wo9(raw_readings), "grid": grid,
            "decision_threshold": maze.DISTANCE_THRESHOLD,
            "sensitivity": maze.DISTANCE_SENSITIVITY,
            "P2_interpretation": "raw V OR predeclared closest-approach scalar P",
            "fact_kind": "INSTRUMENT"}


def render_wo9(result):
    out = ["WO-9 SELECTOR-SWAP -- synthetic INSTRUMENT facts, CC0",
           "PREDECLARED: mean pairwise F Euclidean; V Jaccard; auxiliary P absolute closest-approach differences.",
           "DECISION strictly <50% gen-0 mean; 40% and 60% are fixed sensitivity, not replacement thresholds.",
           "P1 OBJ-F F collapse; P2 OBJ-V V or declared path-derived P collapse; P3 novelty own-space no half-collapse.",
           "Also report raw-V-only P2; do not choose it from outcomes. Mixed seeds or sensitivity -> INCONCLUSIVE.",
           "Maze 15x15; POP=100 GENS=150 L=60 MUT=.05 TOUR=3 ELITE=2 K=15 ARCH+=3 seeds=0-9.",
           "OBJ-V reads the whole PATH compressed to closest approach, not the endpoint. Different objective is a confound."]
    for condition, runs in result["conditions"].items():
        solved = sorted(r["solved_gen"] for r in runs if r["solved_gen"] is not None)
        out.append("\n%s solved=%d/10 upper_median_success_gen=%s" % (
            condition, len(solved), solved[len(solved) // 2] if solved else None))
        for run in runs:
            out.append("seed=%d solved_gen=%s observed_until=%d half=%s" % (
                run["seed"], run["solved_gen"], run["last_observed_generation"],
                json.dumps(run["half"], sort_keys=True)))
            for row in run["rows"]:
                out.append("gen=%d mean_F=%.9f mean_V=%.9f mean_P=%.9f "
                           "distinct_F=%d distinct_V=%d distinct_P=%d genotype_H_mean=%.9f" % (
                               row["generation"], row["F_distance"], row["V_distance"],
                               row["P_distance"], row["F_distinct"], row["V_distinct"],
                               row["P_distinct"], row["genotype_entropy_bits_per_locus"]))
    for fraction, rows in result["readings"].items():
        out.append("\nREADING fraction=" + fraction)
        out.extend(json.dumps(row, sort_keys=True) for row in rows)
        out.append("RAW_V_ONLY " + json.dumps(result["raw_V_readings"][fraction], sort_keys=True))
    grid = result["grid"]
    out.append("\nWO-7 rerun: T5 A half=%s B half=%s; T5B A half=%s B half=%s" % (
        grid["A"]["half_generation"], grid["B"]["half_generation"],
        grid["A"]["behavior"]["half_generation"], grid["B"]["behavior"]["half_generation"]))
    out.append("T2 A->SEALED score drops " + json.dumps([
        fitness_drop(a["score"], b["score"]) for a, b in zip(grid["A"]["winners"], grid["changed"])]))
    out.append("Control B wrap share %.6f; collapse is convergence, replay qualifies its channel." %
               wrap_share(grid["B"]["winners"]))
    out.append("WO9_READING: " + result["verdict"])
    out.append("RAW_V_ONLY_READING: " + result["raw_V_verdict"])
    out.append("One maze / ten seeds; success stops censor later collapse. WO-8 descriptor dependence remains intact.")
    return "\n".join(out) + "\n"


def run_wo9():
    print(render_wo9(wo9_experiment(progress=True)), end="")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--wo8", action="store_true", help="fixed four-condition suite plus visited-set descriptor control")
    parser.add_argument("--wo9", action="store_true", help="fixed selector-swap suite with 40/50/60%% pairwise-distance readings")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--size", type=int, default=9)
    parser.add_argument("--length", type=int, default=24)
    parser.add_argument("--population", type=int, default=40)
    parser.add_argument("--generations", type=int, default=60)
    parser.add_argument("--retained", type=int, default=8)
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--archive", help="optional full discard archive JSON path")
    parser.add_argument("--hold-cost", type=float, help="per-lost-allele archive/retrieval cost over a declared horizon")
    parser.add_argument("--generation-cost", type=float, help="rebuild cost per generation in the SAME unit")
    parser.add_argument("--cost-unit", help="declared common cost unit; otherwise ratio UNRATED")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if args.wo8:
        return run_wo8()
    if args.wo9:
        return run_wo9()
    budget = {key: getattr(args, key) for key in (
        "seed", "size", "length", "population", "generations", "retained", "top",
        "hold_cost", "generation_cost", "cost_unit")}
    try:
        result = experiment(**budget)
        if args.archive:
            with open(args.archive, "w", encoding="utf-8") as fh:
                json.dump({"budget": budget, "A": result["A"]["archive"],
                           "B": result["B"]["archive"],
                           "ledger_A": result["A"]["ledger"],
                           "ledger_B": result["B"]["ledger"],
                           "behavior_A": result["A"]["behavior"],
                           "behavior_B": result["B"]["behavior"]}, fh, sort_keys=True, indent=2)
                fh.write("\n")
    except (ValueError, OSError) as exc:
        print("VERDICT: SKIP   reason=" + str(exc), file=sys.stderr)
        return 3
    print(render(result), end="")
    return int(result["run_a"] == "TOOL_FAULT")


if __name__ == "__main__":
    sys.exit(main())
