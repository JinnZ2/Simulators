#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Exact, offline residual-identifiability instrument (declared linear models only).

analyze accepts one whole case INPUT, not a fixture wrapper. Physical numbers
are integer/rational strings. Intervals are inclusive conditional bounds, not
confidence intervals. Algebraic rank, origin independence and finite candidate
discrimination are separate outputs. No construction metadata is used as data.
"""

import argparse
import copy
from fractions import Fraction
from itertools import combinations
import json
import math
from pathlib import Path
import sys

INSTRUMENT = 'SIM-MG-001'
CHANNELS = tuple('MG001-C%02d' % i for i in range(1, 10))
ENVELOPE_KEYS = (
    'channel_identifier', 'measured_value', 'physical_units', 'uncertainty',
    'measurement_resolution', 'applicable_scope', 'observation_boundary',
    'assumptions', 'evidence_references', 'validity_status', 'outcome_status',
    'unresolved_variables', 'expiry_condition', 'evidence_classification',
)


class PrerequisiteError(ValueError):
    def __init__(self, reason, detail):
        super().__init__(detail)
        self.reason = reason


def require(condition, reason, detail):
    if not condition:
        raise PrerequisiteError(reason, detail)


def rational(value):
    require(isinstance(value, str), 'INVALID_EXACT_NUMBER',
            'Physical numbers must be integer or rational strings, not floats.')
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError):
        raise PrerequisiteError('INVALID_EXACT_NUMBER', repr(value)) from None


def interval(value):
    require(isinstance(value, (list, tuple)) and len(value) == 2,
            'MISSING_OR_INVALID_INTERVAL', 'An inclusive pair of bounds is required.')
    lo, hi = map(rational, value)
    require(lo <= hi, 'REVERSED_INTERVAL', repr(value))
    return lo, hi


def scale_interval(bounds, coefficient):
    a, b = (x * coefficient for x in bounds)
    return min(a, b), max(a, b)


def add_intervals(a, b):
    return a[0] + b[0], a[1] + b[1]


def strings(bounds):
    return [str(x) for x in bounds]


def dot(a, b):
    return sum((x * y for x, y in zip(a, b)), Fraction(0))


def rows_rref(rows, n):
    """Rational RREF, with pivot columns restricted to the coefficient block."""
    work = [list(row) for row in rows]
    pivots, r = [], 0
    for col in range(n):
        pivot = next((i for i in range(r, len(work)) if work[i][col]), None)
        if pivot is None:
            continue
        work[r], work[pivot] = work[pivot], work[r]
        divisor = work[r][col]
        work[r] = [x / divisor for x in work[r]]
        for i in range(len(work)):
            if i != r and work[i][col]:
                factor = work[i][col]
                work[i] = [x - factor * y for x, y in zip(work[i], work[r])]
        pivots.append(col)
        r += 1
        if r == len(work):
            break
    return work, pivots


def nullspace(rows, n):
    reduced, pivots = rows_rref(rows, n)
    basis = []
    for free in range(n):
        if free in pivots:
            continue
        vector = [Fraction(0)] * n
        vector[free] = Fraction(1)
        for r, pivot in enumerate(pivots):
            vector[pivot] = -reduced[r][free]
        basis.append(strings(vector))
    return pivots, basis


def compact_inequalities(inequalities):
    """Normalize positive scalings, retain strongest duplicate constraints."""
    strongest = {}
    for a, b in inequalities:
        first = next((abs(v) for v in a if v), None)
        if first is None:
            require(b >= 0, 'INCONSISTENT_DECLARED_MODEL',
                    'The interval equations and parameter domains have no common solution.')
            continue
        key = tuple(v / first for v in a)
        bound = b / first
        if key not in strongest or bound < strongest[key]:
            strongest[key] = bound
    return [(a, strongest[a]) for a in sorted(strongest)]


def eliminate(inequalities, column):
    positive, negative, zero = [], [], []
    for a, b in inequalities:
        (positive if a[column] > 0 else negative if a[column] < 0 else zero).append((a, b))
    require(len(positive) * len(negative) + len(zero) <= 20000,
            'UNSUPPORTED_INTERVAL_COMPLEXITY',
            'Exact interval projection exceeded the declared 20000-constraint work limit.')
    result = list(zero)
    for a, b in positive:
        for c, d in negative:
            ap, cp = a[column], -c[column]
            result.append((tuple(x / ap + y / cp for x, y in zip(a, c)), b / ap + d / cp))
    return compact_inequalities(result)


def feasible_intervals(observations, parameters, domains, full_rank):
    """Exact Fourier-Motzkin feasibility/projection, with no float LP solver.

    Redundant equations and parameter bounds remain constraints. Full-rank
    interval solutions are projections of their joint feasible polytope; an
    underdetermined model deliberately returns no unique solution intervals.
    """
    n = len(parameters)
    inequalities = []
    for obs in observations:
        a = tuple(obs['row'])
        lo, hi = obs['interval']
        offset = obs['offset']
        inequalities.extend([(a, hi - offset), (tuple(-x for x in a), offset - lo)])
    for i, p in enumerate(parameters):
        a = tuple(Fraction(int(j == i)) for j in range(n))
        lo, hi = domains[p]
        inequalities.extend([(a, hi), (tuple(-x for x in a), -lo)])
    inequalities = compact_inequalities(inequalities)
    if not full_rank:
        check = inequalities
        for col in range(n):
            check = eliminate(check, col)
        return None
    projected = {}
    for target, p in enumerate(parameters):
        check = inequalities
        for col in range(n):
            if col != target:
                check = eliminate(check, col)
        lower, upper = None, None
        for a, b in check:
            c = a[target]
            if c > 0:
                upper = b / c if upper is None else min(upper, b / c)
            elif c < 0:
                lower = b / c if lower is None else max(lower, b / c)
        require(lower is not None and upper is not None and lower <= upper,
                'INCONSISTENT_DECLARED_MODEL', 'Empty or unbounded parameter projection: ' + p)
        projected[p] = strings((lower, upper))
    return projected


def window_bounds(window):
    require(isinstance(window, dict) and window.get('physical_units'),
            'MISSING_OBSERVATION_WINDOW', 'A time window and time unit are required.')
    start, end = rational(window['start']), rational(window['end'])
    require(start < end, 'INVALID_OBSERVATION_WINDOW', 'Window must have positive duration.')
    coverage = rational(window['coverage_fraction'])
    require(0 <= coverage <= 1 and isinstance(window['gaps'], list),
            'INVALID_COVERAGE', 'Coverage and gaps must be explicitly declared.')
    for gap in window['gaps']:
        require(isinstance(gap, dict), 'UNSUPPORTED_GAP_REPRESENTATION', repr(gap))
        lo, hi = rational(gap['start']), rational(gap['end'])
        require(start <= lo < hi <= end, 'INVALID_COVERAGE', 'Gap outside observation window.')
    return start, end, coverage


def full_window(window, required):
    try:
        start, end, coverage = window_bounds(window)
        rs, re, rc = window_bounds(required)
        return (window['physical_units'] == required['physical_units'] and
                start <= rs and end >= re and coverage == rc == 1 and
                not window['gaps'] and not required['gaps'])
    except (PrerequisiteError, KeyError, TypeError):
        return False


def indexed(records, key):
    require(isinstance(records, list), 'INVALID_INPUT_SCHEMA', key + ' records must be a list.')
    result = {}
    for record in records:
        require(isinstance(record, dict) and isinstance(record.get(key), str) and record[key],
                'INVALID_INPUT_SCHEMA', 'Missing record identifier: ' + key)
        require(record[key] not in result, 'DUPLICATE_IDENTIFIER', record[key])
        result[record[key]] = record
    return result


def coefficient_row(coefficients, parameters):
    require(isinstance(coefficients, dict) and set(coefficients) == set(parameters),
            'INCOMPLETE_PARAMETER_MODEL', 'Coefficient map must name every declared parameter exactly.')
    return [rational(coefficients[p]) for p in parameters]


def metadata_map(data, key):
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def metadata_list(data, key):
    value = data.get(key)
    return value if isinstance(value, list) else []


def envelope(identifier, value, data, *, units=None, uncertainty=None,
             resolution=None, outcome='AVAILABLE_WITHIN_SCOPE', validity='VALID_WITHIN_SCOPE',
             evidence='DERIVED', unresolved=None, references=None):
    cv = metadata_map(data, 'control_volume')
    model = metadata_map(data, 'model')
    inv = metadata_map(data, 'candidate_inventory')
    return dict(zip(ENVELOPE_KEYS, (
        identifier, value, units, uncertainty, resolution,
        {'control_volume_identifier': cv.get('control_volume_identifier'),
         'model_class': model.get('model_class'), 'model_scope': model.get('scope'),
         'parameter_identifiers': model.get('parameter_identifiers'),
         'inventory_boundary': inv.get('inventory_boundary'), 'data_origin': data.get('data_origin')},
        copy.deepcopy(cv),
        {'uncertainty_model': copy.deepcopy(data.get('uncertainty_model')),
         'calibration_records': {m['measurement_identifier']: copy.deepcopy(m.get('calibration_record'))
                                 for m in metadata_list(data, 'measurements')
                                 if isinstance(m, dict) and isinstance(m.get('measurement_identifier'), str)},
         'dependency_assumptions': copy.deepcopy(metadata_map(data, 'discrimination').get('independent_source_declarations')),
         'interpretation': 'Declared equations and bounded-error intervals only; no unique physical attribution.'},
        list(references or []), validity, outcome, list(unresolved or []),
        ['Changed control volume, window, coverage, calibration, dependencies, uncertainty, model, or inventory.'],
        evidence,
    )))


def blocked(data, reason, detail, status='BLOCKED'):
    safe = data if isinstance(data, dict) else {}
    # Echo request identifiers only. Their labels never select calculations.
    requests = metadata_list(safe, 'assertion_requests')
    dispositions = [{'assertion_identifier': r.get('assertion_identifier'),
                     'evaluation_status': 'UNEXECUTED', 'reason_code': reason}
                    for r in requests if isinstance(r, dict)]
    unresolved = [{'reason_code': reason, 'detail': detail}]
    return {
        'instrument_identifier': INSTRUMENT, 'execution_status': status,
        'channels': {cid: envelope(cid, None, safe, validity='NOT_ASSESSED', outcome='VOID',
                                   evidence='VOID', unresolved=unresolved) for cid in CHANNELS},
        'raw': {'input_data': copy.deepcopy(data), 'blockers': unresolved,
                'unexecuted_assertions': dispositions,
                'unexecuted_requests': copy.deepcopy(requests),
                'observation_requests': copy.deepcopy(metadata_map(safe, 'discrimination').get('observation_requests', [])),
                'unexecuted_interventions': copy.deepcopy(metadata_map(safe, 'discrimination').get('interventions', [])),
                'unexecuted_sham_interventions': copy.deepcopy(metadata_map(safe, 'discrimination').get('sham_interventions', [])),
                'source_request': copy.deepcopy(safe.get('source_request'))},
    }


def provenance_diagnostics(data, observations, baseline_rank):
    provenance = data['provenance']
    nodes = indexed(provenance['source_nodes'], 'source_identifier')
    all_obs = indexed(data['observations'], 'observation_identifier')
    graph = {}
    unknown_edges = []
    dependencies = {'DERIVED_FROM', 'COPIED_FROM', 'SHARES_INSTRUMENT', 'SHARES_UPSTREAM_DATA',
                    'TRANSMITTED_FROM', 'TRANSFORMED_FROM'}
    for edge in provenance['dependency_edges']:
        relationship = edge['relationship']
        if relationship in dependencies:
            graph.setdefault(edge['from'], set()).add(edge['to'])
        elif relationship != 'OBSERVED_INDEPENDENTLY':
            unknown_edges.append(copy.deepcopy(edge))
    for identifier, obs in all_obs.items():
        graph.setdefault(identifier, set()).update(obs['transformation_parents'])
        graph[identifier].update(obs['lineage_roots'])
    cache = {}

    def roots(identifier, visiting):
        require(identifier not in visiting, 'CYCLIC_PROVENANCE', identifier)
        if identifier in cache:
            return cache[identifier]
        require(identifier in nodes or identifier in all_obs,
                'MISSING_PROVENANCE_NODE', identifier)
        parents = graph.get(identifier, set())
        found = set()
        for parent in sorted(parents):
            found.update(roots(parent, visiting | {identifier}))
        if not parents and identifier in nodes:
            found.add(identifier)
        cache[identifier] = found
        return found

    reference_roots = {identifier for identifier, node in nodes.items()
                       if node.get('kind') in {'EXACT_SYNTHETIC_REFERENCE', 'EXACT_REFERENCE'}}
    origins = {obs['identifier']: roots(obs['identifier'], set()) - reference_roots for obs in observations}
    require(all(origins.values()), 'MISSING_PROVENANCE_ROOT', 'Equation origin unresolved.')
    groups = []
    for identifier in sorted(origins):
        shared = [g for g in groups if g['roots'] & origins[identifier]]
        merged = {'roots': set(origins[identifier]), 'observations': {identifier}}
        for g in shared:
            merged['roots'].update(g['roots'])
            merged['observations'].update(g['observations'])
            groups.remove(g)
        groups.append(merged)
    groups.sort(key=lambda g: sorted(g['roots']))
    declarations = indexed(data['discrimination']['independent_source_declarations'], 'source_identifier')
    all_origins = set().union(*origins.values())
    pair_diagnostics, unknown = [], []
    for a, b in combinations(sorted(all_origins), 2):
        da, db = declarations.get(a), declarations.get(b)
        declared = [d for d in (da, db) if d is not None]
        ok = bool(declared) and all(
            d.get('shared_calibration_or_upstream_data') is False and bool(d.get('coverage')) and
            (b if d is da else a) in d.get('independent_of', []) for d in declared)
        pair_diagnostics.append({'source_pair': [a, b], 'mutual_independence_established': ok})
        if not ok:
            unknown.append([a, b])
    baseline_roots = set().union(*(origins[o['identifier']] for o in observations if o['kind'] == 'BALANCE'))
    independent_count = None if unknown or unknown_edges else len(all_origins)
    added = None if independent_count is None else len(all_origins - baseline_roots)
    rows = [o['row'] for o in observations]
    rank = len(rows_rref(rows, len(rows[0]))[1])
    return {
        'recorded_observation_count': len(observations),
        'independent_lineage_count': independent_count,
        'added_independent_origin_count': added,
        'independent_observation_direction_count': rank,
        'added_structural_rank': rank - baseline_rank,
        'shared_dependency_groups': [{'lineage_roots': sorted(g['roots']),
                                      'observation_identifiers': sorted(g['observations'])}
                                     for g in groups if len(g['observations']) > 1],
    }, {'observation_lineage_roots': {k: sorted(v) for k, v in sorted(origins.items())},
        'mutual_independence_diagnostics': sorted(pair_diagnostics, key=lambda p: p['source_pair']),
        'unestablished_independence_pairs': unknown, 'unknown_dependency_edges': unknown_edges,
        'source_nodes': copy.deepcopy(provenance['source_nodes']),
        'dependency_edges': copy.deepcopy(provenance['dependency_edges']),
        'excluded_exact_reference_roots': sorted(reference_roots),
        'origin_count_scope': 'Equation-observation origins only; exact reference components are not added origins.'}


def execute(data):
    require(data['input_schema_version'] == 1, 'UNSUPPORTED_INPUT_SCHEMA', 'Input schema version must be 1.')
    require(data.get('instrument_identifier', INSTRUMENT) == INSTRUMENT,
            'WRONG_INSTRUMENT', 'Input is not for ' + INSTRUMENT)
    require(data.get('data_origin') in {'SYNTHETIC', 'EMPIRICAL', 'ACQUIRED_EMPIRICAL'},
            'UNESTABLISHED_DATA_ORIGIN', 'Origin must be explicitly declared.')
    require(data.get('evidence_classification') in {'PROPOSED', 'OBSERVED', 'DERIVED'},
            'UNESTABLISHED_EVIDENCE_CLASSIFICATION', 'Input evidence classification unavailable.')
    cv, quantity = data['control_volume'], data['quantity']
    require(cv.get('control_volume_identifier') and cv.get('storage_representation'),
            'MISSING_CONTROL_VOLUME_BOUNDARY', 'Identifier and storage representation required.')
    window_bounds(cv['observation_window'])
    units = quantity['physical_units']
    require(units and quantity['dimensions'] and rational(quantity['unit_scale_to_reference']) > 0,
            'INVALID_PHYSICAL_UNITS', 'Quantity units, dimensions and positive reference scale required.')
    balance, model, discrimination = data['balance'], data['model'], data['discrimination']
    require(model['model_class'] == 'LINEAR_ADDITIVE' and
            model.get('nullspace_applicability') == 'DECLARED_LINEAR_MODEL_ONLY',
            'UNSUPPORTED_MODEL', 'Only explicitly declared LINEAR_ADDITIVE models are implemented.')
    require(balance['sign_convention'] == 'INFLOW_MINUS_OUTFLOW_MINUS_ACCUMULATION',
            'UNSUPPORTED_SIGN_CONVENTION', 'Convert signs consistently before providing this representation.')
    require(balance.get('apply_calibration_corrections') is False,
            'UNSUPPORTED_CALIBRATION_CORRECTION', 'This instrument reports the raw signed balance.')
    require(isinstance(balance['boundary_flow_inventory'], list) and
            isinstance(balance['known_unmeasured_exchanges'], list),
            'MISSING_BOUNDARY_FLOW_INVENTORY', 'Explicit measured and unmeasured flow inventory required.')
    require(data['uncertainty_model']['propagation'] == 'SIGNED_INTERVAL_ARITHMETIC' and
            data['uncertainty_model']['representation'] == 'CONDITIONAL_INTERVAL',
            'UNSUPPORTED_UNCERTAINTY_MODEL', 'Only declared conditional signed interval propagation is implemented.')
    require(isinstance(data['uncertainty_model']['systematic_coverage_complete'], bool) and
            isinstance(data['uncertainty_model']['unbounded_systematic_terms'], list) and
            isinstance(data['uncertainty_model']['covariance'], dict),
            'MISSING_SYSTEMATIC_UNCERTAINTY_DECLARATION', 'Systematic coverage and covariance status required.')
    require(not (data['uncertainty_model']['systematic_coverage_complete'] and
                 data['uncertainty_model']['unbounded_systematic_terms']),
            'INCONSISTENT_UNCERTAINTY_COVERAGE', 'Unbounded terms cannot have complete finite coverage.')
    require(discrimination['practical_pair_rule'] ==
            'EXCLUSION_UNDER_INCLUSIVE_INTERVAL_AND_ADEQUATE_PHYSICAL_RESOLUTION' and
            discrimination['select_by_smallest_nominal_error'] is False,
            'UNSUPPORTED_DISCRIMINATION_RULE', 'No nominal-error winner or implicit alternative rule is implemented.')
    parameters = model['parameter_identifiers']
    require(isinstance(parameters, list) and parameters and len(set(parameters)) == len(parameters) and
            all(isinstance(p, str) for p in parameters),
            'INCOMPLETE_PARAMETER_MODEL', 'Distinct named parameters required.')
    n = len(parameters)
    require(set(model['parameter_domains']) == set(parameters) and
            set(model['parameter_physical_units']) == set(parameters) and
            all(model['parameter_physical_units'][p] == units for p in parameters),
            'INCONSISTENT_PARAMETER_UNITS', 'Convert all represented quantities to the declared common unit.')
    domains = {p: interval([model['parameter_domains'][p]['lower'], model['parameter_domains'][p]['upper']])
               for p in parameters}
    residual_row = coefficient_row(model['residual_coefficients'], parameters)
    residual_offset = rational(model['offset'])
    measurements = indexed(data['measurements'], 'measurement_identifier')
    parsed = {}
    for identifier, m in sorted(measurements.items()):
        require(m['physical_units'] == units, 'INCONSISTENT_MEASUREMENT_UNITS', identifier)
        uncertainty = m['uncertainty']
        require(uncertainty['representation'] == 'ABSOLUTE_INCLUSIVE_INTERVAL' and
                uncertainty.get('includes_quantization') is True and uncertainty.get('coverage'),
                'UNSUPPORTED_MEASUREMENT_UNCERTAINTY', 'Inclusive quantization-containing bounds required: ' + identifier)
        bounds, value = interval(uncertainty['interval']), rational(m['value'])
        require(bounds[0] <= value <= bounds[1], 'NOMINAL_OUTSIDE_INTERVAL', identifier)
        resolution = rational(m['measurement_resolution'])
        require(resolution >= 0 and rational(m['sampling_interval']) > 0 and
                isinstance(m['calibration_record'], dict) and m.get('source_reference'),
                'MISSING_MEASUREMENT_BOUNDARY', identifier)
        window_bounds(m['observation_window'])
        sensitivity = rational(m['detection_sensitivity']) if m.get('detection_sensitivity') is not None else None
        require(sensitivity is None or sensitivity >= 0, 'INVALID_SENSITIVITY', identifier)
        parsed[identifier] = {'value': value, 'interval': bounds, 'resolution': resolution,
                              'sensitivity': sensitivity, 'record': m}
    signed = {}
    for identifier in balance['inflow_measurement_identifiers']:
        signed[identifier] = signed.get(identifier, 0) + 1
    for identifier in balance['outflow_measurement_identifiers']:
        signed[identifier] = signed.get(identifier, 0) - 1
    identifier = balance['accumulation_measurement_identifier']
    signed[identifier] = signed.get(identifier, 0) - 1
    require(balance['inflow_measurement_identifiers'] and identifier in parsed,
            'MISSING_BALANCE_MEASUREMENTS', 'Inflow and accumulation measurements required.')
    nominal, bounds = Fraction(0), (Fraction(0), Fraction(0))
    components = {}
    for identifier, sign in sorted(signed.items()):
        require(identifier in parsed, 'MISSING_BALANCE_MEASUREMENTS', str(identifier))
        m = parsed[identifier]
        nominal += sign * m['value']
        contribution = scale_interval(m['interval'], sign)
        bounds = add_intervals(bounds, contribution)
        components[identifier] = {'sign': sign, 'value': str(m['value']),
                                  'interval': strings(m['interval']), 'signed_interval': strings(contribution)}
    residual_resolution = sum((abs(sign) * parsed[k]['resolution'] for k, sign in signed.items()), Fraction(0))
    observation_records = indexed(data['observations'], 'observation_identifier')
    observations, unexecuted_observations = [], []
    for identifier, obs in sorted(observation_records.items()):
        if obs.get('admissible_for_analysis') is not True:
            unexecuted_observations.append({'observation_identifier': identifier, 'evaluation_status': 'UNEXECUTED',
                                           'reason_code': 'OBSERVATION_NOT_ADMISSIBLE'})
            continue
        require(obs['physical_units'] == units, 'INCONSISTENT_OBSERVATION_UNITS', identifier)
        window_bounds(obs['observation_window'])
        row, offset = coefficient_row(obs['coefficients'], parameters), rational(obs['offset'])
        kind = obs['measured_from']['kind']
        if kind == 'BALANCE':
            require(row == residual_row and offset == residual_offset,
                    'INCONSISTENT_BALANCE_MODEL', identifier)
            value, observed_interval, resolution, measurement_id = nominal, bounds, residual_resolution, None
        elif kind == 'MEASUREMENT':
            measurement_id = obs['measured_from']['measurement_identifier']
            require(measurement_id in parsed, 'MISSING_OBSERVATION_MEASUREMENT', identifier)
            m = parsed[measurement_id]
            value, observed_interval, resolution = m['value'], m['interval'], m['resolution']
        else:
            raise PrerequisiteError('UNSUPPORTED_OBSERVATION_MODEL', kind)
        observations.append({'identifier': identifier, 'row': row, 'offset': offset, 'kind': kind,
                             'value': value, 'interval': observed_interval, 'resolution': resolution,
                             'measurement_identifier': measurement_id, 'record': obs})
    baseline = [o for o in observations if o['kind'] == 'BALANCE']
    require(baseline, 'MISSING_BALANCE_OBSERVATION', 'A declared balance equation is required.')
    supplemental = [o for o in observations if o['kind'] != 'BALANCE']
    rows = [o['row'] for o in observations]
    pivots, basis = nullspace(rows, n)
    rank = len(pivots)
    structural_status = ('STRUCTURALLY_IDENTIFIABLE_WITHIN_DECLARED_MODEL' if rank == n else
                         'NON_IDENTIFIABLE_WITHIN_DECLARED_MODEL')
    solution_intervals = feasible_intervals(observations, parameters, domains, rank == n)
    augmented, _ = rows_rref([o['row'] + [o['value'] - o['offset']] for o in observations], n)
    nominal_consistent = not any(not any(row[:n]) and row[n] for row in augmented)
    nominal_solution = ({p: str(augmented[i][n]) for i, p in enumerate(parameters)}
                        if rank == n and nominal_consistent else None)
    inventory = data['candidate_inventory']
    require(inventory['inventory_boundary'] == 'OPEN_ENDED' and inventory['completeness_verified'] is False,
            'UNSUPPORTED_INVENTORY_BOUNDARY', 'This implementation never establishes an exhaustive physical inventory.')
    candidates = indexed(inventory['candidates'], 'candidate_identifier')
    records, predictions, vectors, before, after = {}, {}, {}, [], []
    comparators = {'greater_or_equal': lambda a, b: a >= b, 'less_or_equal': lambda a, b: a <= b,
                   'equal': lambda a, b: a == b, 'greater': lambda a, b: a > b, 'less': lambda a, b: a < b}
    for cid, candidate in sorted(candidates.items()):
        require(set(candidate['parameter_values']) == set(parameters),
                'INCOMPLETE_CANDIDATE', cid)
        require(candidate['expected_observable_consequences']['prediction_rule'] ==
                'LINEAR_COEFFICIENT_DOT_PARAMETER_VECTOR' and
                candidate['expected_observable_consequences']['observable_equations_reference'] == 'observations',
                'UNSUPPORTED_CANDIDATE_MODEL', cid)
        vector = [rational(candidate['parameter_values'][p]) for p in parameters]
        vectors[cid] = vector
        failures = []
        for p, value in zip(parameters, vector):
            if not domains[p][0] <= value <= domains[p][1]:
                failures.append({'reason_code': 'PARAMETER_OUTSIDE_DOMAIN', 'evidence_reference': 'model.parameter_domains.' + p})
        for constraint in candidate['physical_feasibility_constraints']:
            operator, p = constraint['operator'], constraint['parameter_identifier']
            require(operator in comparators and p in parameters, 'UNSUPPORTED_FEASIBILITY_CONSTRAINT', cid)
            if not comparators[operator](vector[parameters.index(p)], rational(constraint['value'])):
                failures.append({'reason_code': 'PHYSICAL_FEASIBILITY_CONSTRAINT', 'evidence_reference': 'candidate_inventory.' + cid})
        for equation in candidate['mechanism_equations']:
            equation_row = coefficient_row(equation['coefficients'], parameters)
            equation_offset = rational(equation['offset'])
            matching = [o for o in observations if o['record']['observable_identifier'] == equation['observable_identifier']]
            require(matching and all(equation_row == o['row'] and equation_offset == o['offset'] for o in matching),
                    'INCONSISTENT_CANDIDATE_EQUATION', cid)
        predictions[cid] = {o['identifier']: dot(o['row'], vector) + o['offset'] for o in observations}
        baseline_compatible = not failures and all(o['interval'][0] <= predictions[cid][o['identifier']] <= o['interval'][1] for o in baseline)
        if baseline_compatible:
            before.append(cid)
        for o in observations:
            prediction = predictions[cid][o['identifier']]
            if not o['interval'][0] <= prediction <= o['interval'][1]:
                failures.append({'reason_code': 'OUTSIDE_INCLUSIVE_OBSERVATION_INTERVAL',
                                 'evidence_reference': o['identifier'],
                                 'measurement_identifier': o['measurement_identifier'],
                                 'predicted_value': str(prediction), 'observed_interval': strings(o['interval'])})
        if not failures:
            after.append(cid)
        records[cid] = {'status': 'INCOMPATIBLE_WITH_DECLARED_MODEL' if failures else 'COMPATIBLE',
                        'active_terms': sorted(p for p, v in zip(parameters, vector) if v),
                        'predicted_observations': {k: str(v) for k, v in predictions[cid].items()},
                        'evidence_references': sorted({f['evidence_reference'] for f in failures}),
                        'assumptions': copy.deepcopy(candidate['candidate_specific_assumptions']),
                        'exclusions': failures, 'candidate_provenance': copy.deepcopy(candidate['candidate_provenance'])}
    distinguished, unresolved_pairs, pair_diagnostics, separations = [], [], [], []
    for a, b in combinations(before, 2):
        separating = []
        for o in observations:
            pa, pb = predictions[a][o['identifier']], predictions[b][o['identifier']]
            difference = abs(pa - pb)
            lo, hi = o['interval']
            exclusive = (lo <= pa <= hi) != (lo <= pb <= hi)
            adequate = difference > 0 and difference > o['resolution']
            if o['kind'] != 'BALANCE' and difference:
                separations.append(difference)
            if exclusive and adequate:
                separating.append(o['identifier'])
            pair_diagnostics.append({'candidate_pair': [a, b], 'observation_identifier': o['identifier'],
                                     'predicted_difference': str(difference), 'interval': strings(o['interval']),
                                     'measurement_resolution': str(o['resolution']),
                                     'inclusive_interval_exclusion': exclusive, 'adequate_resolution': adequate})
        if separating:
            distinguished.append([a, b])
        elif a in after or b in after:
            unresolved_pairs.append([a, b])
    practical_status = ('NO_COMPATIBLE_DECLARED_CANDIDATE' if not after else
                        'NOT_DISCRIMINATED' if unresolved_pairs or len(after) > 1 else
                        'DISCRIMINATED_WITHIN_DECLARED_INVENTORY')
    if supplemental:
        for pair in unresolved_pairs:
            for cid in pair:
                if cid in after:
                    records[cid]['status'] = 'NOT_DISCRIMINATED'
    component_detection = {p: 'VOID' for p in parameters}
    component_diagnostics = {p: [] for p in parameters}
    for o in supplemental:
        indices = [i for i, coefficient in enumerate(o['row']) if coefficient]
        if len(indices) != 1:
            continue
        i = indices[0]
        p, coefficient = parameters[i], o['row'][i]
        m = parsed[o['measurement_identifier']]
        sensitivity = m['sensitivity']
        covered = (o['record']['coverage'] == 'DECLARED_FULL' and
                   full_window(o['record']['observation_window'], cv['observation_window']) and
                   full_window(m['record']['observation_window'], cv['observation_window']))
        term_interval = scale_interval((o['interval'][0] - o['offset'], o['interval'][1] - o['offset']), 1 / coefficient)
        outcome = 'VOID'
        threshold = None if sensitivity is None else sensitivity / abs(coefficient)
        if covered and threshold is not None:
            lo, hi = term_interval
            outcome = ('ABSENT_AT_SENSITIVITY' if -threshold <= lo <= hi <= threshold else
                       'PRESENT_AT_SENSITIVITY' if hi < -threshold or lo > threshold else
                       'NOT_RESOLVED_AT_SENSITIVITY')
        component_detection[p] = outcome
        component_diagnostics[p].append({'observation_identifier': o['identifier'], 'assessment': outcome,
                                         'term_interval': strings(term_interval), 'threshold': None if threshold is None else str(threshold),
                                         'physical_units': units, 'coverage_established': covered,
                                         'observation_window': copy.deepcopy(o['record']['observation_window'])})
    baseline_rank = len(rows_rref([o['row'] for o in baseline], n)[1])
    origins_value, provenance_raw = provenance_diagnostics(data, observations, baseline_rank)
    origins_value.update(candidate_set_before=before, candidate_set_after=after)
    equivalence = {}
    for cid in sorted(candidates):
        key = tuple(predictions[cid][o['identifier']] for o in observations)
        equivalence.setdefault(key, []).append(cid)
    classes = sorted(equivalence.values(), key=lambda ids: ids)
    unresolved_terms = sorted({term['term_identifier'] for term in model['unrepresented_terms']})
    requests = []
    for request in discrimination['observation_requests']:
        proposed = copy.deepcopy(request)
        request_row = coefficient_row(request['coefficients'], parameters)
        resolution = rational(request['required_resolution'])
        half_width = rational(request['required_uncertainty_half_width'])
        require(resolution >= 0 and half_width >= 0, 'INVALID_PROPOSED_SENSITIVITY', repr(request))
        window_bounds(request['observation_window'])
        branch_predictions = {cid: dot(request_row, vectors[cid]) for cid in after}
        differences = [{'candidate_pair': [a, b], 'predicted_difference': str(abs(branch_predictions[a] - branch_predictions[b])),
                        'proposed_sensitivity_adequate': abs(branch_predictions[a] - branch_predictions[b]) > max(resolution, 2 * half_width)}
                       for a, b in combinations(after, 2) if branch_predictions[a] != branch_predictions[b]]
        proposed.update(execution_status='NOT_EXECUTED', evidence_classification='PROPOSED',
                        predicted_branch_values={k: str(v) for k, v in branch_predictions.items()},
                        branch_differences=differences,
                        required_mutual_independence_from=sorted(set().union(*(set(v) for v in provenance_raw['observation_lineage_roots'].values()))))
        requests.append(proposed)
    if unresolved_terms:
        requests.append({'request_kind': 'UNREPRESENTED_BOUNDARY_AUDIT', 'unresolved_terms': unresolved_terms,
                         'control_volume_identifier': cv['control_volume_identifier'],
                         'observation_window': copy.deepcopy(cv['observation_window']),
                         'required_resolution': None, 'required_uncertainty_half_width': None,
                         'required_independence': 'Audit shared sensors, calibration, upstream data, and exchanges before interpreting attribution.',
                         'execution_status': 'NOT_EXECUTED', 'evidence_classification': 'PROPOSED'})
    closure = discrimination.get('closure_policy')
    closure_status, closure_value, closure_unresolved = 'VOID', None, []
    if closure and closure.get('coverage_established') is True and full_window(closure.get('window'), cv['observation_window']):
        require(closure['rule'] == 'RESIDUAL_INTERVAL_INTERSECTS_ZERO_SENSITIVITY_BAND' and closure['physical_units'] == units,
                'UNSUPPORTED_CLOSURE_POLICY', 'Explicit common-unit zero-band interval rule required.')
        zero_band = interval(closure['zero_sensitivity_band'])
        require(zero_band[0] == -zero_band[1] and zero_band[1] >= 0,
                'INVALID_ZERO_SENSITIVITY_BAND', 'A symmetric finite zero band is required.')
        closure_status = ('CLOSURE_COMPATIBLE_AT_SENSITIVITY' if max(bounds[0], zero_band[0]) <= min(bounds[1], zero_band[1]) else
                          'NONCLOSURE_DETECTED')
        closure_value = {'assessment': closure_status, 'mechanism_absence_established': False}
    else:
        closure_unresolved = ['Unestablished closure sensitivity, window, or coverage.']
    half_width = (bounds[1] - bounds[0]) / 2
    uncertainty = {'residual_interval': strings(bounds), 'half_width': str(half_width),
                   'uncertainty_kind': 'CONDITIONAL_INTERVAL',
                   'systematic_coverage_complete': data['uncertainty_model']['systematic_coverage_complete']}
    common_unresolved = unresolved_terms + list(data['uncertainty_model']['unbounded_systematic_terms']) + list(cv.get('unobserved_conditions', []))
    common_unresolved = sorted(set(common_unresolved))
    references = sorted(set(signed) | {o['identifier'] for o in observations})
    resolutions = {k: str(m['resolution']) for k, m in sorted(parsed.items())}
    scalar = int(nominal) if nominal.denominator == 1 else float(nominal)
    require(not isinstance(scalar, float) or math.isfinite(scalar), 'NONFINITE_SCALAR_OUTPUT', 'Residual cannot be represented as a finite JSON number.')
    values = [scalar, uncertainty, closure_value,
              {'records': records, 'compatible_candidate_identifiers': after,
               'unique_within_inventory': after[0] if len(after) == 1 else None},
              {'model_class': model['model_class'], 'parameter_dimension': n,
               'observation_count': len(observations), 'rank': rank, 'nullity': n - rank,
               'structural_status': structural_status, 'nominal_solution': nominal_solution,
               'solution_intervals': solution_intervals, 'nullspace_basis': basis, 'equivalence_classes': classes},
              {'observation_count': len(observations), 'distinguishable_candidate_pairs': distinguished,
               'unresolved_candidate_pairs': unresolved_pairs,
               'minimum_supplemental_separation': str(min(separations)) if separations else None,
               'component_detection': component_detection, 'practical_status': practical_status},
              origins_value,
              {'inventory_boundary': 'OPEN_ENDED', 'unresolved_terms': unresolved_terms,
               'omitted_mechanisms': copy.deepcopy(inventory['omitted_mechanisms']),
               'unique_physical_attribution_established': False}, {'requests': requests}]
    unit_maps = [units, {'residual_interval': units, 'half_width': units},
                 {'assessment': 'dimensionless', 'mechanism_absence_established': 'dimensionless'},
                 {'status': 'dimensionless', 'predicted_observations': units, 'active_terms': 'parameter identifiers'},
                 {'rank': 'dimensionless', 'nullity': 'dimensionless', 'parameter_dimension': 'dimensionless',
                  'observation_count': 'dimensionless', 'nominal_solution': model['parameter_physical_units'],
                  'solution_intervals': model['parameter_physical_units'], 'nullspace_basis': 'dimensionless'},
                 {'observation_count': 'dimensionless', 'minimum_supplemental_separation': units,
                  'component_detection': 'dimensionless', 'practical_status': 'dimensionless'},
                 {'recorded_observation_count': 'dimensionless', 'independent_lineage_count': 'dimensionless',
                  'added_independent_origin_count': 'dimensionless', 'independent_observation_direction_count': 'dimensionless',
                  'added_structural_rank': 'dimensionless'},
                 {'inventory_boundary': 'dimensionless', 'unique_physical_attribution_established': 'dimensionless'},
                 {'required_resolution': units, 'required_uncertainty_half_width': units, 'predicted_branch_values': units}]
    outcomes = ['RESIDUAL_CALCULATED', 'CONDITIONAL_INTERVAL_CALCULATED', closure_status,
                'CANDIDATE_COMPATIBILITY_WITHIN_DECLARED_MODEL', structural_status, practical_status,
                'INDEPENDENT_ORIGIN_CONTRIBUTION_WITHIN_DECLARED_PROVENANCE' if origins_value['independent_lineage_count'] is not None else
                'INDEPENDENCE_UNRESOLVED', 'OPEN_INVENTORY_UNRESOLVED', 'PROPOSED_NOT_EXECUTED']
    channels = {}
    for i, cid in enumerate(CHANNELS):
        extra = closure_unresolved if i == 2 else []
        if i == 6 and origins_value['independent_lineage_count'] is None:
            extra = ['Mutual source independence or dependency edges not established.']
        channels[cid] = envelope(cid, values[i], data, units=unit_maps[i], uncertainty=uncertainty,
                                 resolution=str(residual_resolution) if i < 3 else resolutions,
                                 outcome=outcomes[i], validity='NOT_ASSESSED' if values[i] is None else
                                 'PARTIAL' if i == 6 and extra else 'VALID_WITHIN_SCOPE',
                                 evidence='VOID' if values[i] is None else 'PROPOSED' if i == 8 else 'DERIVED',
                                 unresolved=common_unresolved + extra, references=references)
    noise_model = data['uncertainty_model'].get('repeated_observation_noise_model')
    dependent_repeats = noise_model == 'DETERMINISTIC_COPIES_NO_NEW_NOISE_REALIZATIONS' or bool(origins_value['shared_dependency_groups'])
    noise = {'status': 'NOT_JUSTIFIED_FOR_DEPENDENT_REPEATS' if dependent_repeats else 'NO_STATISTICAL_NOISE_REDUCTION_ASSUMPTION',
             'factor': '1', 'model': noise_model, 'uncertainty_half_width_retained': str(half_width)}
    return {'instrument_identifier': INSTRUMENT, 'execution_status': 'EXECUTED', 'channels': channels,
            'raw': {'input_data': copy.deepcopy(data), 'balance_components': components,
                    'residual_exact': str(nominal), 'residual_interval': strings(bounds),
                    'candidate_identifiers': sorted(candidates),
                    'observations': {o['identifier']: {'coefficients': {p: str(c) for p, c in zip(parameters, o['row'])},
                                                     'offset': str(o['offset']), 'value': str(o['value']),
                                                     'interval': strings(o['interval']), 'measurement_resolution': str(o['resolution']),
                                                     'measurement_identifier': o['measurement_identifier']}
                                     for o in observations},
                    'nominal_equations_consistent': nominal_consistent,
                    'solution_intervals': solution_intervals, 'provenance': provenance_raw,
                    'practical_pair_diagnostics': pair_diagnostics, 'component_detection_boundaries': component_diagnostics,
                    'resolution_diagnostics': resolutions, 'conditional_uncertainty': copy.deepcopy(data['uncertainty_model']),
                    'coverage_diagnostics': {k: copy.deepcopy(m['record']['observation_window']) for k, m in sorted(parsed.items())},
                    'noise_reduction': noise, 'blockers': [], 'unexecuted_assertions': [],
                    'unexecuted_observations': unexecuted_observations,
                    'unexecuted_requests': copy.deepcopy(requests),
                    'unexecuted_interventions': copy.deepcopy(discrimination.get('interventions', [])),
                    'unexecuted_sham_interventions': copy.deepcopy(discrimination.get('sham_interventions', []))}}


def analyze(data):
    """Return all nine enveloped channels; invalid prerequisites never disappear."""
    if not isinstance(data, dict):
        return blocked(data, 'INVALID_INPUT_SCHEMA', 'Input must be a whole case input dictionary.')
    source = data.get('source_request')
    if isinstance(source, dict) and (source.get('acquisition_status') != 'ACQUIRED' or
                                     source.get('availability_status') != 'AVAILABLE'):
        return blocked(data, 'SOURCE_NOT_ACQUIRED', 'Requested source is not locally acquired and available.', 'NOT_EXECUTED')
    if data.get('data_origin') == 'EMPIRICAL_REQUEST_NOT_ACQUIRED':
        return blocked(data, 'SOURCE_NOT_ACQUIRED', 'Source data have not been acquired.', 'NOT_EXECUTED')
    if not isinstance(data.get('control_volume'), dict) or not data['control_volume'].get('spatial_boundary'):
        return blocked(data, 'MISSING_CONTROL_VOLUME_BOUNDARY', 'A mandatory spatial boundary is absent.')
    try:
        return execute(data)
    except PrerequisiteError as error:
        return blocked(data, error.reason, str(error))
    except (KeyError, TypeError, IndexError, AttributeError, ValueError, ZeroDivisionError, OverflowError) as error:
        return blocked(data, 'INVALID_OR_INCOMPLETE_INPUT', type(error).__name__ + ': ' + str(error))


def validate_output(result):
    """Local schema validation only, deliberately not a calibration oracle."""
    require(set(result['channels']) == set(CHANNELS), 'OUTPUT_SCHEMA_ERROR', 'All nine channels must be present.')
    checks = 0
    for cid in CHANNELS:
        channel = result['channels'][cid]
        require(set(channel) == set(ENVELOPE_KEYS) and channel['channel_identifier'] == cid,
                'OUTPUT_SCHEMA_ERROR', cid)
        require(channel['outcome_status'] != 'VOID' or channel['measured_value'] is None,
                'OUTPUT_SCHEMA_ERROR', 'VOID must have a null measured value: ' + cid)
        checks += 2
    json.dumps(result, allow_nan=False)
    return checks + 1


class InputParser(argparse.ArgumentParser):
    def error(self, message):
        raise PrerequisiteError('INVALID_COMMAND_LINE', message)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = InputParser(description=__doc__)
    parser.add_argument('--input', required=True, help='Whole case input JSON, not a fixture wrapper.')
    parser.add_argument('--output', help='Output JSON path; without it print JSON before the verdict.')
    output = None
    # Retain a usable output destination even when argparse rejects other flags.
    if '--output' in argv and argv.index('--output') + 1 < len(argv):
        output = argv[argv.index('--output') + 1]
    try:
        args = parser.parse_args(argv)
        output = args.output
        require(not output or Path(args.input).resolve() != Path(output).resolve(),
                'OUTPUT_OVERWRITES_INPUT', 'Input and output must be different paths.')
        with open(args.input, encoding='utf-8') as handle:
            data = json.load(handle, parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON number: ' + value)))
        result = analyze(data)
    except (PrerequisiteError, OSError, ValueError) as error:
        reason = error.reason if isinstance(error, PrerequisiteError) else 'MISSING_OR_BAD_INPUT'
        result = blocked(None, reason, type(error).__name__ + ': ' + str(error))
        if reason == 'OUTPUT_OVERWRITES_INPUT':
            output = None
    try:
        checks = validate_output(result)
        encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n'
        if output:
            with open(output, 'w', encoding='utf-8') as handle:
                handle.write(encoded)
        else:
            print(encoded, end='')
    except (OSError, ValueError, TypeError) as error:
        failure = blocked(None, 'OUTPUT_WRITE_OR_SCHEMA_ERROR', type(error).__name__ + ': ' + str(error))
        print(json.dumps(failure, indent=2, sort_keys=True, allow_nan=False))
        print('VERDICT: SKIP reason=OUTPUT_WRITE_OR_SCHEMA_ERROR')
        return 3
    if result['execution_status'] != 'EXECUTED':
        print('VERDICT: SKIP reason=' + result['raw']['blockers'][0]['reason_code'])
        return 3
    print('VERDICT: PASS checks=%d failed=0' % checks)
    return 0


if __name__ == '__main__':
    sys.exit(main())
