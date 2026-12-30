#!/usr/bin/env python3
"""SIM-MG-003: independent, scoped correspondence channels (CC0).

Input is one self-contained data object, never a fixture/expectation envelope.
Polynomial terms are the executable model; equation strings are retained as
provenance and never evaluated. Synthetic calculation outputs remain PROPOSED.
Only explicit affine scalar, shifted-cubic and damped-oscillator laws receive
closed-form references; other polynomial laws receive no invented root proof.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
from pathlib import Path

INSTRUMENT = "SIM-MG-003"
CHANNELS = tuple("MG003-C%02d" % n for n in range(1, 6))
UNIT_BASES = {
    "1": ({}, 1.0), "m": ({"X": 1}, 1.0),
    "cm": ({"X": 1}, 0.01), "kg": ({"M": 1}, 1.0),
    "species": ({"N": 1}, 1.0), "count": ({"N": 1}, 1.0),
    "s": ({"T": 1}, 1.0), "year": ({"T": 1}, 31557600.0),
}
MAX_STEPS_PER_RUN = 2000000


class InputError(ValueError):
    """Invalid or unsupported declaration; no scientific result is invented."""


def finite(value, label="number"):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(label + " must be a finite number")
    if not math.isfinite(value):
        raise InputError(label + " must be finite")
    return value


def clean_dimension(d):
    if not isinstance(d, dict) or any(type(v) is not int for v in d.values()):
        raise InputError("dimensions must be integer-exponent dictionaries")
    return {k: v for k, v in d.items() if v}


def unit_info(units):
    """Small declarative unit grammar, not Python expressions."""
    if not isinstance(units, str) or not units.strip():
        raise InputError("missing physical units")
    parts = units.strip().replace("*", " ").split("/")
    if len(parts) > 2:
        raise InputError("unsupported unit syntax: " + units)
    dimension, scale = {}, 1.0
    for side, text in enumerate(parts):
        for token in text.split():
            match = re.fullmatch(r"([A-Za-z]+|1)(?:\^(-?\d+))?", token)
            if not match or match[1] not in UNIT_BASES:
                raise InputError("unsupported unit: " + token)
            power = int(match[2] or 1) * (-1 if side else 1)
            base, factor = UNIT_BASES[match[1]]
            scale *= factor ** power
            for name, exponent in base.items():
                dimension[name] = dimension.get(name, 0) + exponent * power
    return clean_dimension(dimension), scale


def in_domain(value, domain, label):
    finite(value, label)
    if not isinstance(domain, dict):
        raise InputError(label + " requires a declared domain")
    for side, relation in (("lower", -1), ("upper", 1)):
        limit = domain.get(side)
        if limit is not None:
            finite(limit, label + " domain limit")
            if (value - limit) * relation > 0 or (
                value == limit and not domain.get(side + "_inclusive", True)
            ):
                raise InputError(label + " outside declared domain")
    if domain.get("integer_only") and value != int(value):
        raise InputError(label + " must be an integer")


def validate_parameters(parameters):
    for identifier, parameter in parameters.items():
        if unit_info(parameter["physical_units"])[0] != clean_dimension(parameter["dimension"]):
            raise InputError("parameter dimension mismatch: " + identifier)
        values = parameter["value"]
        for value in values if isinstance(values, list) else [values]:
            in_domain(value, parameter["domain"], "parameter " + identifier)


def validate_model(model, variables, initial_time, end_time, time_units):
    domain = model["time_domain"]
    if domain["physical_units"] != time_units:
        raise InputError("model and observation time units must agree explicitly")
    lower, upper = domain["start"], domain.get("end")
    finite(lower, "model start")
    if initial_time < lower or (upper is not None and end_time > finite(upper, "model end")):
        raise InputError("requested trajectory outside model time domain")
    kind = model["type"]
    if kind == "unavailable":
        return
    if kind == "polynomial_ode":
        terms = model["terms"]
        if not isinstance(terms, list) or not isinstance(model.get("equations"), dict):
            raise InputError("polynomial terms and equation inventory required")
        if set(model["equations"]) != set(variables):
            raise InputError("derivative equation inventory differs from state")
        seen = set()
        for term in terms:
            derivative = term["derivative"]
            if derivative not in variables:
                raise InputError("unknown differentiated variable")
            seen.add(derivative)
            finite(term["coefficient"], "polynomial coefficient")
            required = dict(variables[derivative]["dimension"])
            required["T"] = required.get("T", 0) - 1
            native_scale = unit_info(variables[derivative]["physical_units"])[1] / unit_info(time_units)[1]
            if not isinstance(term["powers"], dict):
                raise InputError("powers must be an object")
            for name, power in term["powers"].items():
                if name not in variables or type(power) is not int or power < 0 or power > 32:
                    raise InputError("invalid polynomial state reference or exponent")
                native_scale /= unit_info(variables[name]["physical_units"])[1] ** power
                for dimension, exponent in variables[name]["dimension"].items():
                    required[dimension] = required.get(dimension, 0) - exponent * power
            if unit_info(term["coefficient_units"])[0] != clean_dimension(required):
                raise InputError("polynomial coefficient dimension mismatch")
            declared_scale = unit_info(term["coefficient_units"])[1]
            if not math.isclose(declared_scale, native_scale, rel_tol=1e-12, abs_tol=0):
                raise InputError("coefficient units must use declared native state/time basis; explicitly convert coefficient first")
        if seen != set(variables):
            raise InputError("each state derivative requires explicit terms")
    elif kind == "discrete_update":
        times, increments = model["update_times"], model["increments"]
        if times != sorted(times) or len(times) != len(set(times)):
            raise InputError("discrete updates require unique ordered times")
        if set(increments) != set(variables):
            raise InputError("discrete increments must cover all states")
        for time in times:
            finite(time, "update time")
            if time < lower or (upper is not None and time > upper):
                raise InputError("discrete event outside model domain")
        for name, values in increments.items():
            if len(values) != len(times):
                raise InputError("increment schedule length mismatch")
            for value in values:
                finite(value, "increment")
                if variables[name]["domain"].get("integer_only") and value != int(value):
                    raise InputError("count increments must be signed integers")
    else:
        raise InputError("unsupported generating model type: " + str(kind))


def matrix_shape(matrix, rows, columns):
    if not isinstance(matrix, list) or len(matrix) != rows:
        raise InputError("matrix row count mismatch")
    for row in matrix:
        if not isinstance(row, list) or len(row) != columns:
            raise InputError("matrix column count mismatch")
        for value in row:
            finite(value, "matrix coefficient")


def affine(vector, mapping):
    return [sum(coefficient * x for coefficient, x in zip(row, vector)) + offset
            for row, offset in zip(mapping["matrix"], mapping["offset"])]


def validate_mapping(mapping, source_units, target_units, tolerance):
    if mapping is None:
        return False
    if mapping.get("type") != "affine" or not mapping.get("domain"):
        raise InputError("affine mapping and mapping domain required")
    if mapping.get("source_units") != source_units or mapping.get("target_units") != target_units:
        raise InputError("mapping units do not match compared projections")
    rows, columns = len(target_units), len(source_units)
    matrix_shape(mapping["matrix"], rows, columns)
    if len(mapping["offset"]) != rows:
        raise InputError("affine offset shape mismatch")
    for offset in mapping["offset"]:
        finite(offset, "affine offset")
    for i, row in enumerate(mapping["matrix"]):
        for j, coefficient in enumerate(row):
            if coefficient and unit_info(source_units[j])[0] != unit_info(target_units[i])[0]:
                raise InputError("mapping combines incompatible coordinate dimensions")
    if mapping.get("invertible"):
        if rows != columns or not mapping.get("inverse"):
            raise InputError("declared invertible map lacks square inverse")
        inverse = mapping["inverse"]
        matrix_shape(inverse["matrix"], columns, rows)
        if len(inverse["offset"]) != columns:
            raise InputError("inverse offset shape mismatch")
        for offset in inverse["offset"]:
            finite(offset, "inverse offset")
        for first, second in ((mapping, inverse), (inverse, mapping)):
            zero = affine(affine([0.0] * columns, first), second)
            if any(abs(value) > tolerance for value in zero):
                raise InputError("invalid affine inverse offset")
            for j in range(columns):
                basis = [float(i == j) for i in range(columns)]
                restored = affine(affine(basis, first), second)
                if any(abs(value - basis[i]) > tolerance for i, value in enumerate(restored)):
                    raise InputError("invalid affine inverse matrix")
    return True


def projection(state, system):
    p = system["measurement_projection"]
    return affine([state[v["identifier"]] for v in system["state_variables"]], p)


def matrix_rank(matrix, tolerance):
    """Rank of the declared projection; an inventory label is not coverage."""
    if not matrix:
        return 0
    work = [list(row) for row in matrix]
    row = 0
    for column in range(len(work[0])):
        pivot = max(range(row, len(work)), key=lambda i: abs(work[i][column]), default=None)
        if pivot is None or abs(work[pivot][column]) <= tolerance:
            continue
        work[row], work[pivot] = work[pivot], work[row]
        value = work[row][column]
        work[row] = [x/value for x in work[row]]
        for i in range(len(work)):
            if i != row:
                factor = work[i][column]
                work[i] = [x-factor*y for x, y in zip(work[i], work[row])]
        row += 1
        if row == len(work):
            break
    return row


def validate_system(system, boundary):
    names = [v["identifier"] for v in system["state_variables"]]
    if len(names) != len(set(names)) or len(names) != system["state_space_dimension"] or not names:
        raise InputError("state dimension or identifier mismatch")
    variables = {v["identifier"]: v for v in system["state_variables"]}
    if set(system["initial_state"]) != set(names):
        raise InputError("initial state keys differ from state variables")
    for name, variable in variables.items():
        if unit_info(variable["physical_units"])[0] != clean_dimension(variable["dimension"]):
            raise InputError("state unit dimension mismatch")
        in_domain(system["initial_state"][name], variable["domain"], name)
    time = finite(system["initial_time"], "initial time")
    if time > boundary["start"]:
        raise InputError("initial state later than observation start")
    validate_model(system["model"], variables, time, boundary["end"], boundary["time_units"])
    validate_parameters(system["parameters"])
    p = system["measurement_projection"]
    rows = len(p["observed_variables"])
    matrix_shape(p["matrix"], rows, len(names))
    if len(p["offset"]) != rows or len(p["physical_units"]) != rows:
        raise InputError("projection metadata shape mismatch")
    for i, (row, units) in enumerate(zip(p["matrix"], p["physical_units"])):
        finite(p["offset"][i], "projection offset")
        dimension = unit_info(units)[0]
        for coefficient, variable in zip(row, system["state_variables"]):
            if coefficient and dimension != clean_dimension(variable["dimension"]):
                raise InputError("projection mixes incompatible dimensions")
    constraint_ids = [c["constraint_identifier"] for c in system["constraints"]]
    if len(constraint_ids) != len(set(constraint_ids)):
        raise InputError("duplicate constraints")
    for constraint in system["constraints"]:
        if type(constraint["active"]) is not bool or not constraint.get("role"):
            raise InputError("constraint requires active boolean and role")
        if any(name not in system["parameters"] for name in constraint["parameter_identifiers"]):
            raise InputError("unknown constraint parameter")
    for exchange in system["openness"]["exchange_terms"]:
        if exchange["quantity"] not in ("material", "energy"):
            raise InputError("unknown exchange channel")
        finite(exchange["constant"], "exchange constant")
        unit_info(exchange["physical_units"])
        for name, coefficient in exchange["state_coefficients"].items():
            if name not in variables:
                raise InputError("exchange refers to unknown state")
            finite(coefficient, "exchange coefficient")
    return variables


def event_snapshot(system, events, time):
    result = copy.deepcopy(system)
    for event in events:
        if event["time"] > time:
            break
        if event.get("replacement_model") is not None:
            result["model"] = copy.deepcopy(event["replacement_model"])
        if event.get("replacement_parameters") is not None:
            result["parameters"] = copy.deepcopy(event["replacement_parameters"])
        for name, patch in event.get("parameter_patch", {}).items():
            if patch["before"] != result["parameters"][name]["value"]:
                raise InputError("parameter patch before-value mismatch")
            result["parameters"][name]["value"] = patch["after"]
            if patch["before"] != patch["after"] and event.get("replacement_model") is None:
                raise InputError("changed parameter requires explicit replacement terms")
        for name, patch in event.get("constraint_updates", {}).items():
            constraints = [c for c in result["constraints"] if c["constraint_identifier"] == name]
            if not constraints:
                raise InputError("update of unknown constraint")
            constraints[0].update(copy.deepcopy(patch))
        for name, value in event.get("exchange_updates", {}).items():
            exchanges = [e for e in result["openness"]["exchange_terms"] if e["identifier"] == name]
            if not exchanges:
                raise InputError("update of unknown exchange")
            exchanges[0]["constant"] = value
    return result


def polynomial(model, names):
    result = {}
    for term in model["terms"]:
        key = (names.index(term["derivative"]), tuple(term["powers"].get(name, 0) for name in names))
        result[key] = result.get(key, 0.0) + term["coefficient"]
    return {key: value for key, value in result.items() if value != 0}


def vector_field(model, names):
    """Compile an immutable arithmetic AST, without eval/exec or equation parsing."""
    terms = [(row, coefficient, tuple((i, p) for i, p in enumerate(powers) if p))
             for (row, powers), coefficient in polynomial(model, names).items()]
    size = len(names)

    def derivative(state):
        result = [0.0] * size
        for row, coefficient, powers in terms:
            value = coefficient
            for i, power in powers:
                value *= state[i] ** power
            result[row] += value
        return result
    return derivative


def law_description(model, names, tolerance):
    """Recognize eligible laws from coefficients, never parameter/fixture names."""
    if model["type"] != "polynomial_ode":
        return None
    poly = polynomial(model, names)
    size = len(names)
    independent = []
    for row in range(size):
        coefficients = {}
        for (derivative, powers), value in poly.items():
            if derivative != row:
                continue
            if any(power for i, power in enumerate(powers) if i != row):
                break
            coefficients[powers[row]] = value
        else:
            a, b = coefficients.get(1, 0.0), coefficients.get(0, 0.0)
            if max(coefficients, default=0) <= 1:
                independent.append({"type": "affine", "a": a, "b": b})
                continue
            c3 = coefficients.get(3, 0.0)
            if c3 < 0 and max(coefficients, default=0) <= 3:
                center = -coefficients.get(2, 0.0) / (3 * c3)
                expected = {3: c3, 2: -3*c3*center, 1: 3*c3*center**2, 0: -c3*center**3}
                if all(abs(coefficients.get(power, 0) - expected[power]) <= tolerance
                       for power in range(4)):
                    independent.append({"type": "shifted_cubic", "k": -c3, "center": center})
                    continue
        break
    else:
        return {"type": "independent_scalar", "laws": independent}
    if size == 2:
        # Permit either ordering and a dimensional coefficient dx/dt=c*v.
        for displacement, velocity in ((0, 1), (1, 0)):
            p_x = tuple(int(i == displacement) for i in range(2))
            p_v = tuple(int(i == velocity) for i in range(2))
            c = poly.get((displacement, p_v), 0)
            r = -poly.get((velocity, p_x), 0)
            damping = -poly.get((velocity, p_v), 0)
            allowed = {(displacement, p_v), (velocity, p_x), (velocity, p_v)}
            if c > 0 and r > 0 and damping > 0 and set(poly) <= allowed:
                return {"type": "damped_oscillator", "displacement": displacement,
                        "velocity": velocity, "c": c, "r": r, "damping": damping}
    return None


def exact_advance(description, state, elapsed):
    """Independent closed form from eligible coefficients, not RK4 results."""
    if description is None:
        return None
    if description["type"] == "independent_scalar":
        result = []
        for initial, law in zip(state, description["laws"]):
            if law["type"] == "affine":
                a, b = law["a"], law["b"]
                if a:
                    result.append(initial * math.exp(a * elapsed) + b * math.expm1(a * elapsed) / a)
                else:
                    result.append(initial + b * elapsed)
            else:
                error = initial - law["center"]
                result.append(law["center"] + error / math.sqrt(1 + 2*law["k"]*error**2*elapsed))
        return result
    i, j = description["displacement"], description["velocity"]
    c, r, damping = description["c"], description["r"], description["damping"]
    x0, derivative0 = state[i], c * state[j]
    alpha = damping / 2
    squared = c*r - alpha**2
    if squared > 0:
        frequency = math.sqrt(squared)
        sine, cosine = math.sin(frequency*elapsed), math.cos(frequency*elapsed)
        b = (derivative0 + alpha*x0) / frequency
        core = x0*cosine + b*sine
        core_derivative = -x0*frequency*sine + b*frequency*cosine
    elif squared == 0:
        b = derivative0 + alpha*x0
        core, core_derivative = x0 + b*elapsed, b
    else:
        frequency = math.sqrt(-squared)
        # c*r>0 makes both characteristic roots negative.
        root1, root2 = -alpha + frequency, -alpha - frequency
        b1 = (derivative0 - root2*x0) / (root1-root2)
        b2 = x0 - b1
        result = list(state)
        result[i] = b1*math.exp(root1*elapsed) + b2*math.exp(root2*elapsed)
        result[j] = (root1*b1*math.exp(root1*elapsed) + root2*b2*math.exp(root2*elapsed))/c
        return result
    decay = math.exp(-alpha*elapsed)
    result = list(state)
    result[i] = decay*core
    result[j] = decay*(core_derivative-alpha*core)/c
    return result


def stationary_assessment(system, tolerance):
    names = [v["identifier"] for v in system["state_variables"]]
    domain = {v["identifier"]: v["domain"] for v in system["state_variables"]}
    equilibrium = {"status": "NOT_ESTABLISHED", "locations": [],
                   "assessment_scope": "declared terminal model and state domain only"}
    stability = {"status": "NOT_ESTABLISHED", "basis": None,
                 "domain": {"state_domains": domain, "basin": system["basin"]}}
    description = law_description(system["model"], names, tolerance)
    if description is None:
        if system["model"]["type"] == "polynomial_ode":
            equilibrium["status"] = "VOID"
            stability["status"] = "VOID"
            stability["basis"] = "unsupported polynomial root/stability model"
        return equilibrium, stability, description
    if description["type"] == "damped_oscillator":
        location = dict.fromkeys(names, 0.0)
        stable, continuum = True, False
        basis = {"method": "characteristic_roots", "damping": description["damping"],
                 "restoring_product": description["c"]*description["r"]}
    else:
        location, stable, continuum = {}, True, False
        for name, law in zip(names, description["laws"]):
            if law["type"] == "shifted_cubic":
                location[name] = law["center"]
            elif law["a"]:
                location[name] = -law["b"] / law["a"]
                stable = stable and law["a"] < 0
            elif law["b"] == 0:
                location[name] = system["initial_state"][name]
                continuum, stable = True, False
            else:
                return equilibrium, stability, description
        basis = {"method": "independent_scalar_closed_forms", "laws": description["laws"],
                 "non_exponential_decay": any(law["type"] == "shifted_cubic" for law in description["laws"])}
    try:
        for name, value in location.items():
            in_domain(value, domain[name], "equilibrium " + name)
    except InputError:
        equilibrium["status"] = "NO_EQUILIBRIUM_WITHIN_DECLARED_DOMAIN"
        return equilibrium, stability, description
    equilibrium.update(status="STATIONARY_CONTINUUM_WITHIN_MODEL" if continuum else "MODEL_EQUILIBRIUM_ESTABLISHED",
                       locations=[location])
    if continuum:
        equilibrium["stationary_set"] = {"type": "continuum", "domain": domain}
    basin = system["basin"].get("initial_state_membership")
    if stable and basin is not False:
        stability.update(status="ASYMPTOTICALLY_STABLE_WITHIN_MODEL", basis=basis)
    elif stable:
        stability.update(status="VOID", basis="initial-state basin membership explicitly excluded")
    elif continuum:
        stability.update(status="STATIONARY_NOT_ASYMPTOTICALLY_STABLE", basis=basis)
    else:
        stability.update(status="UNSTABLE_WITHIN_MODEL", basis=basis)
    return equilibrium, stability, description


def rk4_step(derivative, state, dt):
    k1 = derivative(state)
    k2 = derivative([x + dt*k/2 for x, k in zip(state, k1)])
    k3 = derivative([x + dt*k/2 for x, k in zip(state, k2)])
    k4 = derivative([x + dt*k for x, k in zip(state, k3)])
    return [x + dt*(a+2*b+2*c+d)/6 for x, a, b, c, d in zip(state, k1, k2, k3, k4)]


def integrate(system, events, times, step, tolerance):
    names = [v["identifier"] for v in system["state_variables"]]
    initial_time = system["initial_time"]
    boundaries = sorted(set([initial_time] + list(times) +
                            [e["time"] for e in events if initial_time <= e["time"] <= max(times)]))
    state = [system["initial_state"][name] for name in names]
    exact_state = list(state)
    samples, references, count = {}, {}, 0
    if initial_time in times:
        samples[initial_time] = dict(zip(names, state))
        references[initial_time] = dict(zip(names, exact_state))
    for start, end in zip(boundaries, boundaries[1:]):
        snapshot = event_snapshot(system, events, start)
        model = snapshot["model"]
        if model["type"] != "polynomial_ode":
            raise InputError("within-trajectory model-type switch unsupported")
        derivative = vector_field(model, names)
        description = law_description(model, names, tolerance)
        # Integer indexing avoids time drift; all stages including k4 use this
        # interval's immutable regime. Events apply before the NEXT interval.
        length = end - start
        steps = max(1, math.ceil(length / step - 1e-10))
        if count + steps > MAX_STEPS_PER_RUN:
            raise InputError("declared run exceeds bounded RK4 step budget")
        for index in range(steps):
            dt = min(step, max(0.0, length - index*step))
            if dt:
                state = rk4_step(derivative, state, dt)
            if any(not math.isfinite(value) for value in state):
                raise InputError("non-finite RK4 state")
            for variable, value in zip(system["state_variables"], state):
                in_domain(value, variable["domain"], "integrated " + variable["identifier"])
        count += steps
        exact_state = exact_advance(description, exact_state, length) if exact_state is not None else None
        if end in times:
            samples[end] = dict(zip(names, state))
            references[end] = dict(zip(names, exact_state)) if exact_state is not None else None
    return samples, references, count


def discrete_samples(system, events, times):
    state = dict(system["initial_state"])
    names = list(state)
    boundaries = {system["initial_time"], *times}
    for snapshot in [system] + [event_snapshot(system, events, e["time"]) for e in events]:
        if snapshot["model"]["type"] != "discrete_update":
            raise InputError("within-trajectory model-type switch unsupported")
        boundaries.update(t for t in snapshot["model"]["update_times"] if t <= max(times))
    boundaries.update(e["time"] for e in events)
    result = {}
    for time in sorted(boundaries):
        if time < system["initial_time"] or time > max(times):
            continue
        snapshot = event_snapshot(system, events, time)
        model = snapshot["model"]
        if time in model["update_times"]:
            index = model["update_times"].index(time)
            for name in names:
                state[name] += model["increments"][name][index]
        for variable in system["state_variables"]:
            in_domain(state[variable["identifier"]], variable["domain"], "updated state")
        if time in times:
            result[time] = dict(state)
    return result


def maximum_difference(first, second):
    differences = [abs(value - second[time][name]) for time, state in first.items()
                   for name, value in state.items()]
    return max(differences, default=0.0)


def compute_system(system, events, times, output_times, numerics, boundary):
    sid = system["system_identifier"]
    final = event_snapshot(system, events, boundary["end"])
    equilibrium, stability, description = stationary_assessment(final, numerics["floating_point_tolerance"])
    kind = system["model"]["type"]
    raw = copy.deepcopy(system)
    raw.update(equilibrium=equilibrium, stability=stability,
               observation_window_duration=boundary["end"]-boundary["start"],
               terminal_declaration=final, prediction_provenance="declared model calculation; not acquired observations")
    raw["exchange"] = {"material": None, "energy": None}
    raw["exchange_units"] = {"material": {}, "energy": {}}
    for exchange in system["openness"]["exchange_terms"]:
        channel = exchange["quantity"]
        if raw["exchange"][channel] is None:
            raw["exchange"][channel] = {}
        raw["exchange"][channel][exchange["identifier"]] = exchange["constant"] + sum(
            coefficient*system["initial_state"][name] for name, coefficient in exchange["state_coefficients"].items())
        raw["exchange_units"][channel][exchange["identifier"]] = exchange["physical_units"]
    raw["trajectories"] = {"h_step": [], "half_step": []}
    numerical = {"method": "NOT_APPLICABLE", "h": None, "half_h": None,
                 "max_step_difference": None, "max_analytical_error_h": None,
                 "max_analytical_error_half_h": None, "step_sensitivity_passed": None,
                 "analytical_reference_passed": None}
    if kind == "unavailable":
        raw["state_derivative_at_initial"] = None
        raw["numerical_validity"] = "NOT_ASSESSED"
        return raw, numerical, {}, final
    if kind == "discrete_update":
        samples = discrete_samples(system, events, times)
        h_samples, references = samples, samples
        numerical.update(method="EXACT_DISCRETE_UPDATE", integration="NOT_APPLICABLE",
                         analytical_reference_passed=True, exact_update_schedule_verified=True)
        raw["state_derivative_at_initial"] = None
    else:
        initial = event_snapshot(system, events, system["initial_time"])
        names = [v["identifier"] for v in system["state_variables"]]
        derivative = vector_field(initial["model"], names)([system["initial_state"][name] for name in names])
        raw["state_derivative_at_initial"] = dict(zip(names, derivative))
        h, half_h = numerics["step_h"], numerics["step_half_h"]
        h_samples, h_refs, h_count = integrate(system, events, times, h, numerics["floating_point_tolerance"])
        samples, references, half_count = integrate(system, events, times, half_h, numerics["floating_point_tolerance"])
        step_difference = maximum_difference(h_samples, samples)
        ref_available = all(value is not None for value in references.values()) and all(value is not None for value in h_refs.values())
        h_error = maximum_difference(h_samples, h_refs) if ref_available else None
        half_error = maximum_difference(samples, references) if ref_available else None
        numerical.update(method="RK4", h=h, half_h=half_h, max_step_difference=step_difference,
                         max_analytical_error_h=h_error, max_analytical_error_half_h=half_error,
                         step_sensitivity_passed=step_difference <= numerics["step_sensitivity_absolute_tolerance"],
                         analytical_reference_passed=(max(h_error, half_error) <= numerics["integration_absolute_tolerance"] if ref_available else None),
                         h_step_count=h_count, half_step_count=half_count,
                         error_assessment_scope="requested samples and supplemental declared times in native state units",
                         event_policy="split at event; fixed regime for all RK4 stages of preceding step")
    for key, trajectory in (("h_step", h_samples), ("half_step", samples)):
        raw["trajectories"][key] = [{"time": time, "state": trajectory[time]} for time in output_times]
    raw["analytical_reference"] = [{"time": time, "state": references.get(time)} for time in output_times]
    raw["supplemental_predictions"] = [{"time": time, "state": samples[time]} for time in sorted(times) if time not in output_times]
    raw["numerical_validity"] = "VALID_WITHIN_SCOPE" if (
        kind == "discrete_update" or numerical["step_sensitivity_passed"] and numerical["analytical_reference_passed"]
    ) else "PARTIAL"
    raw["observables"] = {}
    for identifier, observable in system["measurement_projection"].get("observable_map", {}).items():
        raw["observables"][identifier] = [
            {"time": time, "value": observable["scale"]*samples[time][observable["source_state"]]+observable["offset"],
             "physical_units": observable["physical_units"], "evidence_classification": "PROPOSED"}
            for time in output_times]
    return raw, numerical, samples, final


def canonical_model(system, observed_only=False):
    names = [v["identifier"] for v in system["state_variables"]]
    model = system["model"]
    if model["type"] == "discrete_update":
        return {"type": "discrete_update", "times": model["update_times"], "increments": model["increments"]}
    if model["type"] != "polynomial_ode":
        return None
    factors = [unit_info(v["physical_units"])[1] for v in system["state_variables"]]
    time_factor = unit_info(model["time_domain"]["physical_units"])[1]
    observed = system["measurement_projection"]["observed_variables"]
    result = []
    for (row, powers), coefficient in sorted(polynomial(model, names).items()):
        if observed_only and names[row] not in observed:
            continue
        value = coefficient * factors[row] / time_factor
        for factor, power in zip(factors, powers):
            value /= factor ** power
        result.append([names[row], [[name, power] for name, power in zip(names, powers) if power], value])
    return result


def same_values(first, second, tolerance):
    if type(first) in (int, float) and type(second) in (int, float):
        return abs(first-second) <= tolerance
    if isinstance(first, dict) and isinstance(second, dict):
        return set(first) == set(second) and all(same_values(first[k], second[k], tolerance) for k in first)
    if isinstance(first, list) and isinstance(second, list):
        return len(first) == len(second) and all(same_values(a, b, tolerance) for a, b in zip(first, second))
    return first == second


def parameter_signature(system, observed_only):
    included = set()
    roles = []
    for constraint in system["constraints"]:
        if observed_only and str(constraint.get("observational_coverage", "")).startswith("unobserved"):
            continue
        roles.append([constraint["role"], constraint["active"]])
        included.update(constraint["parameter_identifiers"])
    parameters = {}
    for identifier in sorted(included):
        parameter = system["parameters"][identifier]
        factor = unit_info(parameter["physical_units"])[1]
        value = parameter["value"]
        parameters[identifier] = [clean_dimension(parameter["dimension"]),
                                 [x*factor for x in value] if isinstance(value, list) else value*factor]
    return {"roles": sorted(roles), "parameters": parameters}


def boundary_signature(system):
    boundary = system["boundary_conditions"]
    signature = {"type": boundary["type"]}
    if "reference" in boundary:
        dimension, factor = unit_info(boundary["physical_units"])
        signature["reference"] = [dimension, boundary["reference"]*factor]
    if "flux_boundary" in boundary:
        flux = boundary["flux_boundary"]
        dimension, factor = unit_info(flux["physical_units"])
        signature["flux_boundary"] = {k: v*factor for k, v in flux.items() if k != "physical_units"}
        signature["flux_dimension"] = dimension
    signature["exchange"] = [
        [e["quantity"], e["direction"], e["identifier"], e["constant"]*unit_info(e["physical_units"])[1], e["state_coefficients"]]
        for e in system["openness"]["exchange_terms"]]
    signature["openness"] = {k: system["openness"][k] for k in ("material", "energy")}
    return signature


def make_channel(identifier, value, outcome, data, scope, unresolved=None, validity=None):
    metrology = data.get("metrology", {})
    return {
        "channel_identifier": identifier, "measured_value": None if outcome == "VOID" else value,
        "physical_units": metrology.get("physical_units") if identifier != "MG003-C05" else None,
        "uncertainty": {"pairwise_uncertainty_bound": metrology.get("pairwise_uncertainty_bound"),
                        "representation": metrology.get("uncertainty_representation"),
                        "parameter_uncertainty": metrology.get("parameter_uncertainty")},
        "measurement_resolution": {"pairwise_difference_resolution": metrology.get("pairwise_difference_resolution")},
        "applicable_scope": scope, "observation_boundary": data.get("observation_boundary"),
        "assumptions": {"model_terms_authoritative": True, "no_empirical_validation": True,
                        "physical_difference_tolerance": metrology.get("physical_difference_tolerance")},
        "evidence_references": ["input systems", "input comparisons", "raw systems", "raw interventions"],
        "validity_status": validity or ("NOT_ASSESSED" if outcome == "VOID" else "PARTIAL" if outcome == "PARTIAL_CORRESPONDENCE" else "VALID_WITHIN_SCOPE"),
        "outcome_status": outcome, "unresolved_variables": unresolved or [],
        "expiry_condition": "Changed model, mapping, constraints, domain, observation coverage or metrology requires reassessment",
        "evidence_classification": "PROPOSED",
    }


def empty_result(data, status, reason):
    if not isinstance(data, dict):
        data = {}
    return {"instrument_identifier": INSTRUMENT, "execution_status": status,
            "channels": {key: make_channel(key, None, "VOID", data, None, [reason]) for key in CHANNELS},
            "raw": {"blockers": [{"reason_code": reason}], "unexecuted_assertions": [],
                    "computational_provenance": {"data_origin": data.get("evidence_boundary", {}).get("data_origin"),
                                                 "empirical_validation": "NOT_EXECUTED"}}}


def validate_boundary(data):
    if not isinstance(data, dict) or "fixtures" in data or "input" in data:
        raise InputError("input must be an individual data object")
    boundary = data["observation_boundary"]
    start, end = finite(boundary["start"], "observation start"), finite(boundary["end"], "observation end")
    if start > end or not boundary.get("spatial_boundary") or not boundary.get("coverage"):
        raise InputError("invalid or incomplete observation boundary")
    if unit_info(boundary["time_units"])[0] != {"T": 1}:
        raise InputError("observation time units must have time dimension")
    times = boundary["sampling_times"]
    if not times or times != sorted(times) or len(times) != len(set(times)):
        raise InputError("unique ordered observation times required")
    for time in times:
        if not start <= finite(time, "sample time") <= end:
            raise InputError("sample outside observation boundary")
    numerics = data["numerics"]
    if finite(numerics["floating_point_tolerance"], "floating tolerance") < 0:
        raise InputError("negative tolerance")
    for key in ("physical_difference_tolerance", "pairwise_difference_resolution", "pairwise_uncertainty_bound"):
        value = data["metrology"].get(key)
        if value is not None and finite(value, key) < 0:
            raise InputError("negative metrology value")
    return boundary


def assess_operation(operation, systems, samples, finals, tolerance, boundary):
    """Independent operational proof, never inferred from matching dynamics."""
    lower, upper = operation["output_band"]
    finite(lower, "operation band lower"); finite(upper, "operation band upper")
    if lower > upper:
        raise InputError("reversed operation band")
    start, end = operation["time_domain"]
    if start < boundary["start"] or end > boundary["end"] or start > end:
        raise InputError("operation time domain outside observation boundary")
    functional_tolerance = finite(operation["functional_tolerance"], "functional tolerance")
    if functional_tolerance < 0:
        raise InputError("negative functional tolerance")
    records = {}
    for sid in operation["systems"]:
        system = systems[sid]
        mapping = operation["state_mappings"].get(sid)
        if mapping is None or not samples[sid]:
            records[sid] = {"passed": None, "status": "VOID", "reason": "missing operational mapping or predictions"}
            continue
        validate_mapping(mapping, system["measurement_projection"]["physical_units"], [operation["physical_units"]], tolerance)
        selected = operation["sample_times"]
        if any(time < start or time > end for time in selected):
            raise InputError("operation sample outside operation domain")
        values = [affine(projection(samples[sid][time], system), mapping)[0] for time in selected]
        passed = all(lower-functional_tolerance <= value <= upper+functional_tolerance for value in values)
        proof = {"method": "declared_discrete_samples", "sample_times": selected, "values": values}
        status = "TESTED_WITHIN_SCOPE"
        if operation.get("continuous_time_requirement"):
            final = finals[sid]
            names = [v["identifier"] for v in final["state_variables"]]
            description = law_description(final["model"], names, tolerance)
            # Proof is restricted to a constant, one-dimensional supported law,
            # scalar affine observation and operation mapping. No sampled claim
            # about unsampled extrema is made for arbitrary polynomials.
            if len(names) != 1 or description is None or description["type"] != "independent_scalar" or final["model"] != system["model"]:
                passed, status = None, "VOID"
                proof = {"method": "NOT_ESTABLISHED", "reason": "unsupported continuous-time band proof"}
            else:
                law = description["laws"][0]
                coefficient = mapping["matrix"][0][0]*system["measurement_projection"]["matrix"][0][0]
                offset = mapping["matrix"][0][0]*system["measurement_projection"]["offset"][0]+mapping["offset"][0]
                if coefficient == 0:
                    passed, status = None, "VOID"
                    proof = {"method": "NOT_ESTABLISHED", "reason": "constant observation cannot establish state band"}
                else:
                    native_bounds = sorted([(lower-offset)/coefficient, (upper-offset)/coefficient])
                    field = vector_field(final["model"], names)
                    inward_lower = field([native_bounds[0]])[0]
                    inward_upper = field([native_bounds[1]])[0]
                    stable = law["type"] == "shifted_cubic" or law["a"] < 0
                    native_initial = system["initial_state"][names[0]]
                    target = law["center"] if law["type"] == "shifted_cubic" else -law["b"]/law["a"] if law["a"] else None
                    valid_initial = native_bounds[0] <= native_initial <= native_bounds[1]
                    domain_input = operation["input_domain"]
                    if "initial_state" in domain_input and domain_input["initial_state"] != system["initial_state"]:
                        raise InputError("operation initial state differs from declared system")
                    declared_target = domain_input.get("tested_constant_target")
                    if declared_target is not None and (target is None or abs(coefficient*target+offset-declared_target) > tolerance):
                        raise InputError("tested operation target differs from polynomial-law target")
                    target_range = domain_input.get("constant_target_range")
                    range_proof = bool(target_range and lower <= target_range[0] <= target_range[1] <= upper and stable)
                    if target_range and not target_range[0] <= declared_target <= target_range[1]:
                        raise InputError("tested target outside declared input range")
                    passed = passed and stable and valid_initial and inward_lower >= -tolerance and inward_upper <= tolerance
                    proof = {"method": "closed_form_monotonicity_and_inward_boundary_field", "native_band": native_bounds,
                             "boundary_derivatives": [inward_lower, inward_upper], "target": target,
                             "constant_target_range_established": range_proof,
                             "constant_target_range": target_range, "tested_constant_target": declared_target,
                             "proof_scope": "declared stable scalar polynomial family; constant target only; no resource claim"}
        records[sid] = {"passed": passed, "status": status, "evidence": proof}
    return {"systems": records, "tested_input_domain": operation["input_domain"],
            "time_domain": operation["time_domain"], "declared_operation": copy.deepcopy(operation)}


def _analyze(data):
    boundary = validate_boundary(data)
    systems = {s["system_identifier"]: s for s in data["systems"]}
    if len(systems) != len(data["systems"]) or len(data["comparison_systems"]) != 2:
        raise InputError("unique systems and an explicit pair required")
    first_id, second_id = data["comparison_systems"]
    if first_id == second_id or first_id not in systems or second_id not in systems:
        raise InputError("comparison pair must identify two declared systems")
    for system in systems.values():
        validate_system(system, boundary)
    numerics = data["numerics"]
    if any(s["model"]["type"] == "polynomial_ode" for s in systems.values()):
        if numerics["requested_method"] != "RK4" or numerics["time_units"] != boundary["time_units"]:
            raise InputError("continuous models require declared native-time RK4")
        h, half_h = finite(numerics["step_h"], "step h"), finite(numerics["step_half_h"], "half step")
        if h <= 0 or half_h <= 0 or abs(half_h*2-h) > 1e-15:
            raise InputError("positive h and h/2 required")
        for key in ("integration_absolute_tolerance", "step_sensitivity_absolute_tolerance"):
            if finite(numerics[key], key) < 0:
                raise InputError("negative numerical tolerance")
    tolerance = numerics["floating_point_tolerance"]
    events = {sid: [] for sid in systems}
    event_ids = set()
    for event in data["interventions"]:
        sid = event["system_identifier"]
        if sid not in systems or event["control_system_identifier"] not in systems:
            raise InputError("unknown intervention system/control")
        if event["intervention_identifier"] in event_ids:
            raise InputError("duplicate intervention identifier")
        event_ids.add(event["intervention_identifier"])
        time = finite(event["time"], "event time")
        if event["time_units"] != boundary["time_units"] or not systems[sid]["initial_time"] <= time <= boundary["end"]:
            raise InputError("event outside declared time/unit domain")
        if event.get("end_time") is not None:
            end_time = finite(event["end_time"], "event end")
            if not time <= end_time <= boundary["end"]:
                raise InputError("invalid event interval")
            if event.get("replacement_model") is not None and not any(
                e["system_identifier"] == sid and e["time"] == end_time and e.get("replacement_model") is not None
                for e in data["interventions"]
            ):
                raise InputError("finite forcing regime requires explicit terminating replacement")
        declared_constraints = {c["constraint_identifier"] for c in systems[sid]["constraints"]}
        if not set(event["affected_constraints"]) <= declared_constraints:
            raise InputError("intervention refers to unknown constraint")
        events[sid].append(event)
    for sid in systems:
        events[sid].sort(key=lambda e: e["time"])
        if len({e["time"] for e in events[sid]}) != len(events[sid]):
            raise InputError("simultaneous regime replacements require an explicit combined event")
        for event in events[sid]:
            validate_system(event_snapshot(systems[sid], events[sid], event["time"]), boundary)
    comparisons = data["comparisons"]
    mapping_errors = {}
    for category, key in (("geometry", "mapping"), ("dynamics", "state_mapping")):
        mapping = comparisons[category].get(key)
        if mapping is None:
            mapping_errors[category] = "MISSING_" + category.upper() + "_MAPPING"
            continue
        try:
            if mapping["source"] != second_id or mapping["target"] != first_id:
                raise InputError("mapping direction differs from declared comparison pair")
            validate_mapping(mapping, systems[second_id]["measurement_projection"]["physical_units"],
                             systems[first_id]["measurement_projection"]["physical_units"], tolerance)
        except (InputError, KeyError, TypeError) as error:
            mapping_errors[category] = str(error)
    dynamic = comparisons["dynamics"]
    time_mapping = dynamic.get("time_mapping")
    try:
        if time_mapping is None or time_mapping["type"] != "affine":
            raise InputError("missing affine time mapping")
        scale, offset = finite(time_mapping["scale"]), finite(time_mapping["offset"])
        inverse_scale, inverse_offset = finite(time_mapping["inverse_scale"]), finite(time_mapping["inverse_offset"])
        if scale <= 0 or abs(scale*inverse_scale-1) > tolerance or abs(offset*inverse_scale+inverse_offset) > tolerance:
            raise InputError("invalid affine time inverse")
        if time_mapping["source_units"] != boundary["time_units"] or time_mapping["target_units"] != boundary["time_units"]:
            raise InputError("time mapping units differ from model times")
        lower, upper = time_mapping["domain"]
        for time in dynamic["sampling_times"]:
            source_time = (finite(time)-offset)/scale
            if not lower <= source_time <= upper or not boundary["start"] <= source_time <= boundary["end"]:
                raise InputError("dynamic comparison outside time-map domain")
    except (InputError, KeyError, TypeError) as error:
        mapping_errors["dynamics"] = str(error)
    output_times = list(boundary["sampling_times"])
    requested_times = {sid: set(output_times) | {boundary["end"]} for sid in systems}
    if "dynamics" not in mapping_errors:
        requested_times[first_id].update(dynamic["sampling_times"])
        requested_times[second_id].update((time-time_mapping["offset"])/time_mapping["scale"] for time in dynamic["sampling_times"])
    for observation in data["calibration_observations"]:
        time = finite(observation["time"], "calibration time")
        if not boundary["start"] <= time <= boundary["end"]:
            raise InputError("calibration observation outside boundary")
        if observation["stage"] not in ("endpoint", "transient"):
            raise InputError("unsupported observation stage")
        if finite(observation["uncertainty_bound"], "observation uncertainty") < 0:
            raise InputError("negative observation uncertainty")
        for name, value in observation["state"].items():
            finite(value, "observed " + name)
        ids = observation.get("candidate_systems", [observation.get("system_identifier")])
        for sid in ids:
            if sid not in systems:
                raise InputError("unknown calibration candidate")
            observed = systems[sid]["measurement_projection"]["observed_variables"]
            if any(name not in observed for name in observation["state"]):
                raise InputError("observation refers to unobserved state")
            if [observation["physical_units"]] != systems[sid]["measurement_projection"]["physical_units"]:
                raise InputError("calibration observation units require explicit mapping")
            requested_times[sid].add(time)
    operation_ids = set()
    for operation in data["operations"]:
        oid = operation["operation_identifier"]
        if oid in operation_ids:
            raise InputError("duplicate operation identifier")
        operation_ids.add(oid)
        for sid in operation["systems"]:
            if sid not in systems:
                raise InputError("operation refers to unknown system")
            requested_times[sid].update(operation["sample_times"])
    raw = {"systems": {}, "numerics": {}, "interventions": {}, "candidate_compatibility": {"endpoint": {}, "transient": {}},
           "candidate_selection": None, "supporting": {"thermodynamic_equilibrium": "NOT_ESTABLISHED"},
           "blockers": [], "unexecuted_assertions": [],
           "computational_provenance": {"method": "local standard-library arithmetic from declared inputs",
                                        "data_origin": data["evidence_boundary"]["data_origin"],
                                        "classification": "PROPOSED", "empirical_validation": "NOT_EXECUTED"},
           "mapping_errors": mapping_errors, "evidence_boundary": copy.deepcopy(data["evidence_boundary"])}
    samples, finals = {}, {}
    for sid, system in systems.items():
        for time in requested_times[sid]:
            if not boundary["start"] <= time <= boundary["end"]:
                raise InputError("requested supplemental sample outside observation boundary")
        raw_system, numeric, prediction, final = compute_system(system, events[sid], sorted(requested_times[sid]), output_times, numerics, boundary)
        raw["systems"][sid], raw["numerics"][sid] = raw_system, numeric
        samples[sid], finals[sid] = prediction, final
    metrology = data["metrology"]
    measurement_available = all(metrology.get(key) is not None for key in (
        "physical_difference_tolerance", "pairwise_difference_resolution", "pairwise_uncertainty_bound"))
    threshold = max(metrology[key] for key in ("physical_difference_tolerance", "pairwise_difference_resolution", "pairwise_uncertainty_bound")) if measurement_available else None
    channels, unresolved = {}, []
    first, second = systems[first_id], systems[second_id]
    geometry = comparisons["geometry"]
    geometry_value, geometry_outcome = None, "VOID"
    if "geometry" not in mapping_errors and measurement_available:
        representation = geometry["representation"]
        vectors = {}
        if representation in ("analytical_stationary_set", "terminal_stationary_set"):
            for sid in (first_id, second_id):
                equilibrium = raw["systems"][sid]["equilibrium"]
                if equilibrium["status"] == "MODEL_EQUILIBRIUM_ESTABLISHED" and len(equilibrium["locations"]) == 1:
                    vectors[sid] = projection(equilibrium["locations"][0], systems[sid])
        elif representation == "finite_final_projected_state":
            for sid in (first_id, second_id):
                if samples[sid]:
                    vectors[sid] = projection(samples[sid][boundary["end"]], systems[sid])
        elif representation == "supplied_finite_endpoint_observations":
            for sid in (first_id, second_id):
                observations = [o for o in data["calibration_observations"] if o["stage"] == "endpoint" and
                                (o.get("system_identifier") == sid or sid in o.get("candidate_systems", []))]
                if observations:
                    last = max(observations, key=lambda o: o["time"])
                    names = systems[sid]["measurement_projection"]["observed_variables"]
                    vectors[sid] = [last["state"][name] for name in names]
        else:
            unresolved.append("unsupported_geometry_representation")
        if len(vectors) == 2:
            mapped = affine(vectors[second_id], geometry["mapping"])
            components = [abs(a-b) for a, b in zip(vectors[first_id], mapped)]
            difference = max(components, default=0)
            geometry_outcome = "DIFFERENCE_DETECTED" if difference > threshold else "MATCH_WITHIN_TOLERANCE"
            required = geometry["required_dimensions"]
            coverage = first["measurement_projection"]["observed_variables"]
            if difference <= threshold and any(name not in coverage for name in required) and not geometry.get("full_state_mapping"):
                geometry_outcome = "PARTIAL_CORRESPONDENCE"
            geometry_value = {"max_absolute_difference": difference, "coordinate_differences": components,
                              "comparison_space": geometry["coordinate_frame"], "mapping": geometry["mapping"],
                              "projected_dimensions": coverage, "required_dimensions": required,
                              "representation": representation, "full_state_mapping": geometry.get("full_state_mapping"),
                              "geometry_values": vectors, "detection_threshold": threshold}
    if geometry_outcome == "VOID":
        unresolved.append("geometry_correspondence")
    channels[CHANNELS[0]] = make_channel(CHANNELS[0], geometry_value, geometry_outcome, data, geometry)
    dynamic_value, dynamic_outcome = None, "VOID"
    if "dynamics" not in mapping_errors and measurement_available and samples[first_id] and samples[second_id]:
        compared = []
        for time in dynamic["sampling_times"]:
            source_time = (time-time_mapping["offset"])/time_mapping["scale"]
            a = projection(samples[first_id][time], first)
            b = affine(projection(samples[second_id][source_time], second), dynamic["state_mapping"])
            compared.append({"target_time": time, "source_time": source_time, "target": a, "mapped_source": b,
                             "coordinate_differences": [abs(x-y) for x, y in zip(a, b)]})
        difference = max((x for point in compared for x in point["coordinate_differences"]), default=0)
        if dynamic["coverage"] == "finite_endpoint_only":
            endpoint_evidence = []
            for sid in (first_id, second_id):
                observations = [o for o in data["calibration_observations"] if o["stage"] == "endpoint" and
                                (o.get("system_identifier") == sid or sid in o.get("candidate_systems", []))]
                fits = []
                for observation in observations:
                    names = systems[sid]["measurement_projection"]["observed_variables"]
                    prediction = dict(zip(names, projection(samples[sid][observation["time"]], systems[sid])))
                    residual = max(abs(prediction[name]-value) for name, value in observation["state"].items())
                    fits.append(residual <= max(observation["uncertainty_bound"], threshold))
                endpoint_evidence.append(bool(fits) and all(fits))
            # Nominal model trajectories are predictions, not newly acquired
            # transient evidence. Both fitting the declared endpoint intervals
            # leaves their unobserved transient difference undiscriminated.
            if all(endpoint_evidence):
                dynamic_outcome = "NOT_DISCRIMINATED"
            elif any(endpoint_evidence):
                dynamic_outcome = "DIFFERENCE_DETECTED"
            else:
                dynamic_outcome = "VOID"
        elif difference > threshold:
            dynamic_outcome = "DIFFERENCE_DETECTED"
        elif difference > tolerance:
            dynamic_outcome = "NOT_DISCRIMINATED"
        else:
            dynamic_outcome = "MATCH_WITHIN_TOLERANCE"
        full = dynamic.get("full_state_mapping_established", False) and dynamic["state_mapping"].get("invertible", False) and first["state_space_dimension"] == second["state_space_dimension"] and all(
            matrix_rank(s["measurement_projection"]["matrix"], tolerance) == s["state_space_dimension"]
            for s in (first, second)) and set(dynamic["compared_variables"]) >= set(first["measurement_projection"]["observed_variables"]) and not any(
            name in {v["identifier"] for v in s["state_variables"]} for s in (first, second)
            for name in s["measurement_projection"]["unobserved_variables"])
        if not full and dynamic_outcome == "MATCH_WITHIN_TOLERANCE":
            dynamic_outcome = "PARTIAL_CORRESPONDENCE"
        dynamic_value = {"max_absolute_difference": difference, "compared_samples": compared,
                         "state_dimensions": {sid: systems[sid]["state_space_dimension"] for sid in (first_id, second_id)},
                         "state_mapping": dynamic["state_mapping"], "time_mapping": time_mapping,
                         "full_state_correspondence": dynamic_outcome if full else "VOID",
                         "global_equivalence_established": False, "detection_threshold": threshold,
                         "stability_evidence_references": ["raw.systems."+sid+".stability" for sid in (first_id, second_id)],
                         "intervention_evidence_references": ["raw.interventions."+key for key in sorted(event_ids)],
                         "coverage": dynamic["coverage"]}
        if not full:
            unresolved.append("full_state_mapping")
    if dynamic_outcome == "VOID":
        unresolved.append("dynamic_correspondence")
    channels[CHANNELS[1]] = make_channel(CHANNELS[1], dynamic_value, dynamic_outcome, data, dynamic)
    hidden_constraints = any(str(c.get("observational_coverage", "")).startswith("unobserved") for s in (first, second) for c in s["constraints"])
    constraint_value, constraint_outcome = None, "VOID"
    if all(finals[sid]["model"]["type"] != "unavailable" for sid in (first_id, second_id)):
        a, b = finals[first_id], finals[second_id]
        law_same = same_values(canonical_model(a, hidden_constraints), canonical_model(b, hidden_constraints), tolerance)
        parameter_same = same_values(parameter_signature(a, hidden_constraints), parameter_signature(b, hidden_constraints), tolerance)
        boundary_same = same_values(boundary_signature(a), boundary_signature(b), tolerance)
        constraint_outcome = "MATCH_WITHIN_TOLERANCE" if law_same and parameter_same and boundary_same else "DIFFERENCE_DETECTED"
        if hidden_constraints and constraint_outcome == "MATCH_WITHIN_TOLERANCE":
            constraint_outcome = "PARTIAL_CORRESPONDENCE"
        constraint_value = {"declared_law_relation": "SAME_WITHIN_DECLARED_UNITS" if law_same else "DIFFERENT_DECLARED_LAWS",
                            "parameter_difference_detected": not parameter_same,
                            "boundary_difference_detected": not boundary_same,
                            "constraint_pairing": comparisons["constraints"]["paired_roles"],
                            "effective_constraints": {sid: finals[sid]["constraints"] for sid in (first_id, second_id)},
                            "intervention_coverage": [], "removal_responses": {}, "substitution_responses": {}, "sham_responses": {}}
    for event in data["interventions"]:
        record = copy.deepcopy(event)
        sid, control = event["system_identifier"], event["control_system_identifier"]
        response = {"endpoint_change": None, "max_trajectory_change": None,
                    "status": "VOID", "control_system_identifier": control,
                    "scope": "declared compared arms over observation boundary; not exclusive causal attribution"}
        if samples[sid] and samples[control] and systems[sid]["measurement_projection"]["physical_units"] == systems[control]["measurement_projection"]["physical_units"]:
            differences = [max(abs(x-y) for x, y in zip(projection(samples[sid][time], systems[sid]), projection(samples[control][time], systems[control])))
                           for time in output_times]
            response.update(endpoint_change=differences[-1], max_trajectory_change=max(differences), status="CALCULATED_WITHIN_SCOPE")
            eq_s, eq_c = raw["systems"][sid]["equilibrium"], raw["systems"][control]["equilibrium"]
            if eq_s["status"] == eq_c["status"] == "MODEL_EQUILIBRIUM_ESTABLISHED":
                response["stationary_geometry_change"] = max(abs(x-y) for x, y in zip(projection(eq_s["locations"][0], systems[sid]), projection(eq_c["locations"][0], systems[control])))
            else:
                response["stationary_geometry_change"] = None
        record["measured_response"] = response
        raw["interventions"][event["intervention_identifier"]] = record
        if constraint_value is not None:
            identifier = event["intervention_identifier"]
            constraint_value["intervention_coverage"].append(identifier)
            kind = event["type"]
            destination = "removal_responses" if kind == "constraint_removal" else "substitution_responses" if kind == "constraint_substitution" else "sham_responses" if kind == "placebo" else None
            if destination:
                constraint_value[destination][identifier] = response
            # Endpoint persistence cannot erase a declared removal/substitution
            # effect. Changes to forcing schedules also remain distinct.
            if response["max_trajectory_change"] is not None and response["max_trajectory_change"] > (threshold if threshold is not None else tolerance):
                constraint_outcome = "DIFFERENCE_DETECTED"
    if constraint_outcome == "VOID":
        unresolved.append("constraint_correspondence")
    channels[CHANNELS[2]] = make_channel(CHANNELS[2], constraint_value, constraint_outcome, data, comparisons["constraints"])
    operation_value, operation_outcome = None, "VOID"
    if data["operations"]:
        records = {operation["operation_identifier"]: assess_operation(operation, systems, samples, finals, tolerance, boundary)
                   for operation in data["operations"]}
        passed = [r["passed"] for operation in records.values() for r in operation["systems"].values()]
        if all(value is not None for value in passed):
            operation_outcome = "MATCH_WITHIN_TOLERANCE" if all(passed) else "DIFFERENCE_DETECTED"
            operation_value = {"operations": records, "resource_correspondence": None,
                               "exchange_correspondence": None, "coverage": "independently declared operations and input domain only"}
        else:
            raw["unresolved_operation_results"] = records
    if operation_outcome == "VOID":
        unresolved.append("untested_or_unestablished_operations")
    channels[CHANNELS[3]] = make_channel(CHANNELS[3], operation_value, operation_outcome, data, data["operations"])
    compatibility_evidence = {"endpoint": {}, "transient": {}}
    for stage in ("endpoint", "transient"):
        for sid in systems:
            relevant = [o for o in data["calibration_observations"] if o["stage"] == stage and
                        (o.get("system_identifier") == sid or sid in o.get("candidate_systems", []))]
            status, details = "NOT_TESTED", []
            if relevant:
                status = "COMPATIBLE" if samples[sid] else "VOID"
                for observation in relevant:
                    if not samples[sid]:
                        continue
                    names = systems[sid]["measurement_projection"]["observed_variables"]
                    prediction = dict(zip(names, projection(samples[sid][observation["time"]], systems[sid])))
                    difference = max(abs(prediction[name]-value) for name, value in observation["state"].items())
                    bound = max(observation["uncertainty_bound"], metrology.get("physical_difference_tolerance") or 0, metrology.get("pairwise_difference_resolution") or 0)
                    compatible = difference <= bound
                    if not compatible:
                        status = "INCOMPATIBLE_WITH_DECLARED_MODEL"
                    details.append({"time": observation["time"], "prediction": prediction,
                                    "observation": observation, "max_absolute_difference": difference,
                                    "compatibility_bound": bound, "compatible": compatible})
            raw["candidate_compatibility"][stage][sid] = status
            compatibility_evidence[stage][sid] = details
    raw["candidate_compatibility_evidence"] = compatibility_evidence
    unresolved.extend(["global_dynamic_equivalence", "resource_correspondence", "thermodynamic_conditions"])
    if data["evidence_boundary"].get("candidate_inventory") != "exhaustive":
        unresolved.append("candidate_inventory_completeness")
    for sid, system in systems.items():
        if system["model"]["type"] == "unavailable":
            unresolved.append("unknown_dynamics:"+sid)
        for name in system["measurement_projection"]["unobserved_variables"]:
            unresolved.append("unobserved_state:"+sid+":"+name)
        if raw["systems"][sid]["numerical_validity"] == "PARTIAL":
            unresolved.append("numerical_validity:"+sid)
        if raw["systems"][sid]["equilibrium"]["status"] in ("VOID", "NOT_ESTABLISHED"):
            unresolved.append("equilibrium:"+sid)
    if hidden_constraints:
        unresolved.append("internal_constraint_coverage")
    if not measurement_available:
        unresolved.append("measurement_sensitivity")
    unresolved = sorted(set(unresolved))
    channels[CHANNELS[4]] = make_channel(CHANNELS[4], {"variables": unresolved}, "UNRESOLVED" if unresolved else "NONE_WITHIN_SCOPE", data,
                                        "inventory of missing evidence, not a numeric score", unresolved)
    for channel in channels.values():
        if channel["outcome_status"] == "VOID":
            channel["unresolved_variables"] = list(unresolved)
    raw["unresolved_variables"] = unresolved
    return {"instrument_identifier": INSTRUMENT, "execution_status": "EXECUTED", "channels": channels, "raw": raw}


def analyze(data):
    """Return all five envelopes, including on blocked/not-executed inputs."""
    if isinstance(data, dict) and data.get("requested_execution") == "NOT_EXECUTED":
        return empty_result(data, "NOT_EXECUTED", "REQUESTED_NOT_EXECUTED")
    try:
        if not isinstance(data, dict) or data.get("requested_execution") != "EXECUTE":
            raise InputError("requested_execution must be EXECUTE or NOT_EXECUTED")
        return _analyze(data)
    except (InputError, KeyError, TypeError, IndexError, OverflowError, ZeroDivisionError) as error:
        result = empty_result(data, "BLOCKED", "INVALID_OR_UNSUPPORTED_INPUT")
        result["raw"]["blockers"][0]["detail"] = str(error)
        return result


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input")
    parser.add_argument("--output")
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        if error.code:
            print("VERDICT: SKIP reason=BAD_ARGUMENTS")
        return 0 if error.code == 0 else 3
    if not args.output:
        print("VERDICT: SKIP reason=MISSING_OUTPUT_ARGUMENT")
        return 3
    try:
        if not args.input:
            raise InputError("missing --input argument")
        with open(args.input, encoding="utf-8") as handle:
            data = json.load(handle, parse_constant=lambda token: (_ for _ in ()).throw(InputError("non-finite JSON token " + token)))
        result = analyze(data)
    except (OSError, ValueError) as error:
        result = empty_result({}, "BLOCKED", "MISSING_OR_BAD_INPUT")
        result["raw"]["blockers"][0]["detail"] = str(error)
    try:
        write_json(args.output, result)
    except (OSError, ValueError) as error:
        print("VERDICT: SKIP reason=OUTPUT_WRITE_FAILED detail=" + str(error))
        return 3
    if result["execution_status"] != "EXECUTED":
        print("VERDICT: SKIP reason=" + result["execution_status"])
        return 3
    print("VERDICT: PASS checks=%d failed=0" % len(result["channels"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
