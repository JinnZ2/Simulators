#!/usr/bin/env python3
"""SIM-MG-002: scoped persistence, exposure, recovery and provenance accounting.

License: CC0. Standard library only. analyze accepts one measurement input, never
fixture/test envelopes. No expected-answer access, ID dispatch, score, PH fitting,
correlation estimate, witness-count shortcut, or effective-sample-size estimate.
"""

import argparse
from collections import Counter, defaultdict, deque
from copy import deepcopy
import json
import math
from pathlib import Path
import sys

INSTRUMENT = 'SIM-MG-002'
CHANNELS = tuple('MG002-C%02d' % i for i in range(1, 15))
LINEAGE_RELATIONS = frozenset({
    'DERIVED_FROM', 'COPIED_FROM', 'TRANSMITTED_FROM', 'TRANSFORMED_FROM'
})


class InputError(ValueError):
    """A structurally unusable local declaration, not a scientific failure."""


class ModelError(ValueError):
    def __init__(self, reason, status='BLOCKED_MODEL', invalid=False):
        super().__init__(reason)
        self.status = status
        self.invalid = invalid


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def object_or_empty(value):
    return value if isinstance(value, dict) else {}


def unique_records(records, key):
    if not isinstance(records, list):
        raise InputError('%s inventory is not a list' % key)
    found = {}
    for record in records:
        if not isinstance(record, dict):
            raise InputError('%s record is not an object' % key)
        identifier = record.get(key)
        if not isinstance(identifier, str) or not identifier or identifier in found:
            raise InputError('missing or duplicate %s' % key)
        found[identifier] = record
    return found


def intervals(records):
    if not isinstance(records, list):
        raise InputError('interval inventory is not a list')
    result = []
    for record in records:
        if not isinstance(record, dict):
            raise InputError('interval is not an object')
        a, b = record.get('start'), record.get('end')
        if not number(a) or not number(b) or b < a:
            raise InputError('interval endpoints missing, nonfinite or reversed')
        if b > a:
            result.append((a, b))
    return union(result)


def union(values):
    merged = []
    for a, b in sorted(values):
        if b <= a:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def intersect(left, right):
    return union((max(a, c), min(b, d)) for a, b in left for c, d in right
                 if min(b, d) > max(a, c))


def subtract(left, right):
    result = []
    for a, b in union(left):
        cursor = a
        for c, d in union(right):
            if d <= cursor or c >= b:
                continue
            if c > cursor:
                result.append((cursor, min(c, b)))
            cursor = max(cursor, d)
            if cursor >= b:
                break
        if cursor < b:
            result.append((cursor, b))
    return result


def duration(values):
    return sum(b - a for a, b in values)


def interval_records(values):
    return [{'start': a, 'end': b} for a, b in values]


def envelope(identifier, data, value=None, *, units=None, uncertainty=None,
             resolution=None, scope=None, boundary=None, assumptions=None,
             references=None, validity='NOT_ASSESSED', outcome='VOID',
             unresolved=None, classification=None):
    """Serialization metadata only; measurement logic remains instrument-local."""
    if outcome == 'VOID':
        value = None
    return {
        'channel_identifier': identifier,
        'measured_value': deepcopy(value),
        'physical_units': deepcopy(units),
        'uncertainty': deepcopy(uncertainty),
        'measurement_resolution': deepcopy(resolution),
        'applicable_scope': deepcopy(data.get('claim_scope') if scope is None else scope),
        'observation_boundary': deepcopy(boundary),
        'assumptions': deepcopy(data.get('assumptions', []) if assumptions is None else assumptions),
        'evidence_references': deepcopy(data.get('source_references', []) if references is None else references),
        'validity_status': validity,
        'outcome_status': outcome,
        'unresolved_variables': deepcopy(unresolved or []),
        'expiry_condition': deepcopy(data.get('expiry_condition')),
        'evidence_classification': classification or ('DERIVED' if value is not None else 'VOID'),
    }


def initial_result(data, status='EXECUTED', reason=None):
    metadata = object_or_empty(data)
    result = {
        'instrument_identifier': INSTRUMENT,
        'execution_status': status,
        'channels': {identifier: envelope(identifier, metadata) for identifier in CHANNELS},
        'raw': {'input': deepcopy(data)},
    }
    if reason:
        result['raw']['execution_reason'] = reason
    return result


def analyze_time(data, result):
    p = object_or_empty(data.get('persistence'))
    m = object_or_empty(data.get('monitoring'))
    x = object_or_empty(data.get('exposure'))
    w = object_or_empty(p.get('window'))
    start, end, units = w.get('start'), w.get('end'), w.get('time_units')
    if not number(start) or not number(end) or end < start:
        raise InputError('observation window is missing, nonfinite or reversed')
    window = [(start, end)] if end > start else []
    elapsed = end - start
    gaps = intersect(intervals(p.get('observation_gaps', [])), window)
    interruptions = intersect(intervals(p.get('known_interruptions', [])), window)
    operational = None
    if p.get('operational_monitoring_coverage') is not None:
        operational = subtract(intersect(intervals(p['operational_monitoring_coverage']), window), union(gaps + interruptions))
    covered = None
    if m.get('coverage_intervals') is not None:
        covered = subtract(intersect(intervals(m['coverage_intervals']), window),
                           intersect(intervals(m.get('gap_intervals', [])), window))
        # Event monitoring cannot count an operationally unobserved interval as
        # established event coverage in the declared operational-risk boundary.
        if operational is not None:
            covered = intersect(covered, operational)
    missing = subtract(window, covered) if covered is not None else window
    at_risk = None
    if covered is not None and x.get('risk_intervals') is not None:
        at_risk = intersect(covered, intersect(intervals(x['risk_intervals']), window))
    right = object_or_empty(p.get('right_censoring'))
    left = object_or_empty(p.get('left_truncation'))
    result['raw']['persistence'] = {
        'duration': elapsed,
        'observed_operational_time': duration(operational) if operational is not None else None,
        'observation_gap_duration': duration(gaps),
        'right_censored': right.get('present'),
        'left_truncated': left.get('present'),
        'termination_observed': p.get('termination_observed'),
        'operational_observation_intervals': interval_records(operational) if operational is not None else None,
        'known_interruption_duration': duration(interruptions),
    }
    result['raw']['monitoring'] = {
        'covered_duration': duration(covered) if covered is not None else None,
        'gap_duration': duration(missing),
        'coverage_fraction': duration(covered) / elapsed if covered is not None and elapsed > 0 else None,
        'covered_intervals': interval_records(covered) if covered is not None else None,
        'missing_intervals': interval_records(missing),
    }
    complete_op = operational is not None and duration(operational) == elapsed
    unresolved = []
    if not complete_op:
        unresolved.append('Operational continuity outside observed coverage is unresolved.')
    if left.get('present'):
        unresolved.append('Lifetime before entry is not inferred.')
    if right.get('present'):
        unresolved.append('Termination after censoring is not observed.')
    usable = bool(units and p.get('criterion') and p.get('failure_definition'))
    result['channels']['MG002-C01'] = envelope(
        'MG002-C01', data, elapsed if usable else None, units=units,
        uncertainty=p.get('uncertainty'), resolution=p.get('measurement_resolution'),
        boundary=w, validity=('VALID_WITHIN_SCOPE' if complete_op else 'PARTIAL') if usable else 'NOT_ASSESSED',
        outcome=('WINDOW_DURATION' if complete_op else 'WINDOW_DURATION_CONTINUITY_UNRESOLVED') if usable else 'VOID',
        unresolved=unresolved if usable else unresolved + ['Persistence criterion, failure definition or time units absent.'])
    return p, m, x, w, covered, missing, at_risk


def analyze_exposure(data, result, time):
    p, m, x, w, covered, missing, at_risk = time
    if x.get('events') is None:
        return {'unknown_magnitude': None, 'unknown_generator': None, 'unobserved_recovery': None}
    events = x['events']
    unique_records(events, 'event_identifier')
    categories = Counter()
    generators = Counter()
    magnitudes = defaultdict(list)
    magnitude_uncertainty, magnitude_resolution = [], []
    outcomes = Counter()
    recovery_statuses = Counter()
    recovery_times, residuals = [], []
    event_intervals, overlap_pairs, overlaps = [], [], []
    unknown_magnitude, unknown_generator = 0, 0
    recovery_units, recovery_gaps = set(), []
    for event in events:
        onset, length = event.get('onset'), event.get('duration')
        if not number(onset) or not number(length) or length <= 0:
            raise InputError('event onset/duration missing, nonfinite or nonpositive')
        if onset < w['start'] or onset + length > w['end']:
            raise InputError('Observed event interval lies outside the declared observation window.')
        event_intervals.append((onset, onset + length))
        outcome = event.get('outcome')
        if outcome not in ('SURVIVED', 'FAILED', 'UNOBSERVED'):
            raise InputError('unknown event outcome declaration')
        outcomes[outcome] += 1
        category = event.get('category')
        if category is not None:
            categories[category] += 1
        magnitude = object_or_empty(event.get('magnitude'))
        value, units = magnitude.get('value'), magnitude.get('units')
        if value is not None and not number(value):
            raise InputError('magnitude must be finite numeric or null')
        if value is None or not units or category is None:
            unknown_magnitude += 1
        else:
            magnitudes[(category, units)].append(value)
        magnitude_uncertainty.append({'event_identifier': event['event_identifier'], 'units': units, 'uncertainty': magnitude.get('uncertainty')})
        magnitude_resolution.append({'event_identifier': event['event_identifier'], 'units': units, 'measurement_resolution': magnitude.get('measurement_resolution')})
        generator = event.get('generator_identifier')
        if generator is None:
            unknown_generator += 1
        else:
            generators[generator] += 1
        recovery = object_or_empty(event.get('recovery'))
        rs = recovery.get('status', 'UNOBSERVED')
        if rs not in ('RECOVERED', 'INCOMPLETE', 'UNOBSERVED'):
            raise InputError('unknown recovery status declaration')
        # Recovery is an explicitly criterion-scoped observation, not inferred
        # from survival or a free-text condition parsed into a new model.
        if rs != 'UNOBSERVED' and not (recovery.get('criterion') and recovery.get('state_units') and recovery.get('trajectory')):
            rs = 'UNOBSERVED'
        recovery_statuses[rs] += 1
        if recovery.get('recovery_time') is not None and rs == 'RECOVERED':
            if not number(recovery['recovery_time']) or recovery['recovery_time'] < 0:
                raise InputError('recovery time must be finite and nonnegative')
            recovery_times.append(recovery['recovery_time'])
        if recovery.get('residual_state_change') is not None and rs != 'UNOBSERVED':
            residuals.append(recovery['residual_state_change'])
        if recovery.get('state_units'):
            recovery_units.add(recovery['state_units'])
        recovery_gaps.append({'event_identifier': event['event_identifier'], 'observation_gaps': deepcopy(recovery.get('observation_gaps', []))})
    for i, (a, b) in enumerate(event_intervals):
        for j in range(i + 1, len(event_intervals)):
            c, d = event_intervals[j]
            start, end = max(a, c), min(b, d)
            if end > start:
                overlaps.append((start, end))
                overlap_pairs.append({'event_identifiers': [events[i]['event_identifier'], events[j]['event_identifier']], 'start': start, 'end': end, 'duration': end - start})
    risk_duration = duration(at_risk) if at_risk is not None else None
    count = len(events)
    raw = {
        'event_count': count,
        'survived_count': outcomes['SURVIVED'],
        'failed_count': outcomes['FAILED'],
        'unobserved_outcome_count': outcomes['UNOBSERVED'],
        'covered_time_at_risk': risk_duration,
        'duration_distribution': [event['duration'] for event in events],
        'overlap_pair_count': len(overlap_pairs),
        'overlap_duration_union': duration(union(overlaps)),
        'overlap_pairs': overlap_pairs,
        'occupied_duration_union': duration(union(event_intervals)),
        'overlap_intervals': interval_records(union(overlaps)),
        'occupied_intervals': interval_records(union(event_intervals)),
        'covered_risk_intervals': interval_records(at_risk) if at_risk is not None else None,
        'unknown_generator_event_count': unknown_generator,
        'unknown_magnitude_event_count': unknown_magnitude,
    }
    result['raw']['exposure'] = raw
    segmentation = x.get('event_segmentation_rule')
    full_coverage = covered is not None and duration(covered) == w['end'] - w['start']
    sensitivity = (m.get('sensitivity_status') == 'ESTABLISHED_WITHIN_DECLARED_SCOPE'
                   and m.get('event_inventory_completeness') == 'COMPLETE_WITHIN_DECLARED_SENSITIVITY'
                   and bool(m.get('categories_monitored')) and bool(m.get('detection_thresholds'))
                   and all(number(t.get('value')) and t.get('units') and t.get('category') in m['categories_monitored']
                           for t in m['detection_thresholds'])
                   and set(m['categories_monitored']).issubset({t.get('category') for t in m['detection_thresholds']}))
    absent = not count and full_coverage and sensitivity and bool(p.get('criterion'))
    count_available = bool(segmentation) and (bool(count) or absent)
    result['channels']['MG002-C02'] = envelope(
        'MG002-C02', data, count if count_available else None, units='event', boundary=w,
        validity='VALID_WITHIN_SCOPE' if count_available else 'NOT_ASSESSED',
        outcome=('ABSENT_AT_SENSITIVITY' if absent else 'OBSERVED_EVENT_COUNT') if count_available else 'VOID',
        unresolved=[] if count_available else ['Zero exposure not established without segmentation, complete coverage and scoped sensitivity.'])
    groups = [{'category': category, 'units': units, 'magnitudes': values}
              for (category, units), values in sorted(magnitudes.items())]
    result['channels']['MG002-C03'] = envelope(
        'MG002-C03', data, {'by_category': groups} if groups else None,
        units={'by_category': [{'category': group['category'], 'units': group['units']} for group in groups]} if groups else None,
        uncertainty={'by_event': magnitude_uncertainty}, resolution={'by_event': magnitude_resolution}, boundary=w,
        validity=('PARTIAL' if unknown_magnitude else 'VALID_WITHIN_SCOPE') if groups else 'NOT_ASSESSED',
        outcome='MAGNITUDES_BY_CATEGORY_AND_UNIT' if groups else 'VOID',
        unresolved=['Unknown magnitudes/units retained; dimensions never summed.'] if unknown_magnitude or not groups else [])
    taxonomy = x.get('category_taxonomy')
    classified = isinstance(taxonomy, list) and bool(taxonomy) and all(category in taxonomy for category in categories) and sum(categories.values()) == count
    result['channels']['MG002-C04'] = envelope(
        'MG002-C04', data, {'category_counts': dict(categories), 'observed_category_count': len(categories), 'novel_categories': deepcopy(x.get('novel_categories', []))} if classified else None,
        boundary=w, validity='VALID_WITHIN_SCOPE' if classified else 'NOT_ASSESSED',
        outcome='DIVERSITY_WITHIN_TAXONOMY' if classified else 'VOID',
        unresolved=[] if classified else ['Category taxonomy or complete classification absent.'])
    dependence = object_or_empty(x.get('dependence_evidence'))
    inventory = unique_records(x.get('generator_inventory', []), 'generator_identifier')
    established = dependence.get('status') == 'ESTABLISHED' and bool(dependence.get('evidence_references'))
    known = not unknown_generator and set(generators).issubset(inventory)
    classification = dependence.get('classification')
    dep_status = None
    if not count and absent and established:
        dep_status = 'NO_OBSERVED_EVENTS'
    elif known and established and classification == 'SHARED_GENERATOR':
        dep_status = classification
    elif known and established and classification == 'ESTABLISHED_INDEPENDENT':
        if all(n == 1 for n in generators.values()) and any(set(generators).issubset(group) for group in dependence.get('independent_generator_sets', [])):
            dep_status = classification
    result['channels']['MG002-C05'] = envelope(
        'MG002-C05', data, {'dependence_status': dep_status, 'generator_event_counts': dict(generators), 'shared_generator_count': sum(n > 1 for n in generators.values())} if dep_status else None,
        boundary=w, references=dependence.get('evidence_references', []),
        validity='VALID_WITHIN_SCOPE' if dep_status else 'NOT_ASSESSED', outcome='DEPENDENCE_WITHIN_SCOPE' if dep_status else 'VOID',
        unresolved=['No correlation or effective-sample-size estimate follows from overlap or generator labels.'] + ([] if dep_status else ['Generator/dependence evidence not established.']))
    usable_frequency = count_available and number(risk_duration) and risk_duration > 0 and bool(w.get('time_units'))
    result['channels']['MG002-C06'] = envelope(
        'MG002-C06', data, count / risk_duration if usable_frequency else None,
        units='event/' + w['time_units'] if w.get('time_units') else None,
        resolution=m.get('temporal_resolution'), boundary=interval_records(at_risk) if at_risk is not None else None,
        validity=('VALID_WITHIN_SCOPE' if full_coverage else 'PARTIAL') if usable_frequency else 'NOT_ASSESSED',
        outcome='COVERED_TIME_AT_RISK_FREQUENCY' if usable_frequency else 'VOID',
        unresolved=['Unmonitored exposure is not extrapolated.'] if not full_coverage else [])
    recovery_value = {'recovered_event_count': recovery_statuses['RECOVERED'],
                      'incomplete_recovery_event_count': recovery_statuses['INCOMPLETE'],
                      'unobserved_recovery_event_count': recovery_statuses['UNOBSERVED'],
                      'recovery_times': recovery_times, 'residual_state_changes': residuals}
    result['raw']['recovery'] = {'summary': recovery_value, 'observation_gaps_by_event': recovery_gaps}
    result['channels']['MG002-C07'] = envelope(
        'MG002-C07', data, recovery_value if count else None,
        units={'recovery_times': w.get('time_units'), 'residual_state_changes': sorted(recovery_units) or None},
        boundary=[{'event_identifier': e['event_identifier'], 'window': deepcopy(object_or_empty(e.get('recovery')).get('observation_window'))} for e in events],
        validity=('PARTIAL' if recovery_statuses['UNOBSERVED'] else 'VALID_WITHIN_SCOPE') if count else 'NOT_ASSESSED',
        outcome='RECOVERY_ACCOUNTING' if count else 'NO_OBSERVED_EVENTS',
        unresolved=['Unobserved recovery is not inferred from event outcome.'] if recovery_statuses['UNOBSERVED'] else [])
    return {'unknown_magnitude': unknown_magnitude, 'unknown_generator': unknown_generator,
            'unobserved_recovery': recovery_statuses['UNOBSERVED']}


def analyze_boundary(data, result):
    b = object_or_empty(data.get('failure_boundary'))
    current, threshold, units = b.get('current_state'), b.get('threshold'), b.get('units')
    direction = b.get('failure_direction')
    established = (b.get('established') is True and b.get('independently_measured') is True
                   and bool(b.get('evidence_references')) and bool(b.get('representation'))
                   and number(current) and number(threshold) and bool(units)
                   and direction in ('ABOVE_THRESHOLD', 'BELOW_THRESHOLD'))
    margin, uncertainty = None, None
    if established:
        margin = threshold - current if direction == 'ABOVE_THRESHOLD' else current - threshold
        u = object_or_empty(b.get('uncertainty'))
        if number(u.get('threshold')) and number(u.get('current_state')) and u['threshold'] >= 0 and u['current_state'] >= 0 and u.get('units') == units and 'half-width' in u.get('interpretation', ''):
            width = u['threshold'] + u['current_state']
            uncertainty = {'kind': 'bounded_interval', 'lower': margin - width, 'upper': margin + width, 'units': units}
        elif b.get('uncertainty') is not None:
            uncertainty = {'supplied': deepcopy(b['uncertainty']), 'propagation_status': 'NOT_ASSESSED'}
    result['raw']['failure_boundary'] = {'established': established, 'margin': margin, 'representation': deepcopy(data.get('failure_boundary'))}
    result['channels']['MG002-C08'] = envelope(
        'MG002-C08', data, margin, units=units, uncertainty=uncertainty, resolution=b.get('measurement_resolution'),
        boundary=b.get('representation'), references=b.get('evidence_references', []),
        validity='VALID_WITHIN_SCOPE' if established else 'NOT_ASSESSED', outcome='DECLARED_FAILURE_MARGIN' if established else 'VOID',
        unresolved=[] if established else ['Independent failure-boundary and current-state evidence not established; survival supplies no margin.'])
    return established


def topological_order(node_ids, parents):
    indegree = {n: len(parents[n]) for n in node_ids}
    children = defaultdict(list)
    for child, ps in parents.items():
        for parent in ps:
            children[parent].append(child)
    ready = deque(n for n in node_ids if indegree[n] == 0)
    ordered = []
    while ready:
        n = ready.popleft()
        ordered.append(n)
        for child in children[n]:
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    return ordered, [n for n in node_ids if indegree[n] > 0]


def analyze_provenance(data, result):
    p = object_or_empty(data.get('provenance'))
    if p.get('nodes') is None or p.get('edges') is None:
        return None
    nodes, edges = p['nodes'], p['edges']
    by_id = unique_records(nodes, 'node_identifier')
    event_by_id = unique_records(p.get('originating_events', []), 'event_identifier')
    parents = {n: set() for n in by_id}
    graph_issues, temporal_issues = [], []
    for node in nodes:
        ps = node.get('parent_identifiers')
        if not isinstance(ps, list) or any(parent is not None and not isinstance(parent, str) for parent in ps):
            raise InputError('provenance parent array missing or malformed')
        if len([parent for parent in ps if parent is not None]) != len(set(parent for parent in ps if parent is not None)):
            graph_issues.append('Duplicate parent declaration on ' + node['node_identifier'])
        for parent in ps:
            if parent is not None and parent not in by_id:
                graph_issues.append('Unrepresented parent %s of %s' % (parent, node['node_identifier']))
    relation_pairs = set()
    for edge in edges:
        if not isinstance(edge, dict) or not edge.get('relation'):
            raise InputError('provenance edge missing type')
        parent, child = edge.get('parent_identifier'), edge.get('child_identifier')
        if child not in by_id or parent is not None and parent not in by_id:
            graph_issues.append('Edge endpoint not represented in node inventory.')
            continue
        if edge['relation'] in LINEAGE_RELATIONS:
            relation_pairs.add((parent, child))
            if parent not in by_id[child]['parent_identifiers']:
                graph_issues.append('Parent-edge mismatch on ' + child)
            if parent is not None:
                parents[child].add(parent)
                pt, ct = by_id[parent].get('transmission_time'), by_id[child].get('transmission_time')
                if number(pt) and number(ct) and pt > ct:
                    temporal_issues.append({'parent_identifier': parent, 'child_identifier': child, 'parent_time': pt, 'child_time': ct, 'status': 'INVESTIGATE_TIME_ORDER'})
    for node in nodes:
        for parent in node['parent_identifiers']:
            if parent is not None and (parent, node['node_identifier']) not in relation_pairs:
                graph_issues.append('Parent relation without typed lineage edge on ' + node['node_identifier'])
    order, cycle_nodes = topological_order(by_id, parents)
    if cycle_nodes:
        graph_issues.append('Cyclic provenance requires investigation; time-resolved successive event nodes are not inferred or erased.')
    assignments = defaultdict(set)
    for a in p.get('origin_group_assignments', []):
        if not isinstance(a, dict) or a.get('node_identifier') not in by_id or not a.get('origin_group_identifier'):
            graph_issues.append('Origin assignment missing node or group.')
        else:
            assignments[a['node_identifier']].add(a['origin_group_identifier'])
    lineage_groups, lineage_closed, dependent = {}, {}, 0
    for identifier in order:
        n = by_id[identifier]
        event_identifier = n.get('originating_event_identifier')
        own = event_by_id.get(event_identifier)
        own_group = own.get('origin_group_identifier') if own else None
        direct = {own_group} if own_group and own.get('evidence_references') else set()
        if assignments[identifier] and assignments[identifier] != direct:
            graph_issues.append('Origin assignment lacks corresponding acquisition on ' + identifier)
        inherited = set().union(*(lineage_groups[parent] for parent in parents[identifier])) if parents[identifier] else set()
        lineage_groups[identifier] = inherited | direct
        lineage_closed[identifier] = (None not in n['parent_identifiers']
                                      and all(parent in by_id for parent in n['parent_identifiers'])
                                      and all(lineage_closed[parent] for parent in parents[identifier])
                                      and bool(inherited or direct))
        if parents[identifier] and not direct and lineage_closed[identifier]:
            dependent += 1
    groups = {event.get('origin_group_identifier') for event in event_by_id.values() if event.get('origin_group_identifier') and event.get('evidence_references')}
    identified = len(groups)
    independence = object_or_empty(p.get('independence_evidence'))
    certified = (independence.get('status') == 'ESTABLISHED' and bool(independence.get('evidence_references'))
                 and bool(independence.get('basis'))
                 and any(groups.issubset(set(group)) for group in independence.get('independent_group_sets', [])))
    closed = (p.get('completeness') == 'COMPLETE' and not graph_issues and not temporal_issues
              and len(order) == len(nodes) and all(lineage_closed.values())
              and groups == set().union(*lineage_groups.values()))
    exact = identified if closed and certified else None
    unresolved = sum(not lineage_closed.get(n, False) or not certified or p.get('completeness') != 'COMPLETE' for n in by_id)
    if graph_issues or temporal_issues:
        unresolved = len(nodes)
    bounds_assumptions = object_or_empty(p.get('unknown_origin_bounds_assumptions'))
    lower, upper = None, None
    if exact is not None:
        lower = upper = exact
    elif nodes:
        if bounds_assumptions.get('minimum_one_origin_per_nonempty_inventory') is True and bounds_assumptions.get('scope'):
            lower = 1
        # An explicit single-origin-per-artifact assumption is not extended to
        # known composites or multi-parent records.
        single = not any(n.get('kind') == 'COMPOSITE_REPORT' or len([parent for parent in n['parent_identifiers'] if parent is not None]) > 1 for n in nodes)
        if bounds_assumptions.get('maximum_one_origin_per_artifact') is True and bounds_assumptions.get('scope') and single:
            upper = len(nodes)
    common = []
    for key in ('shared_instrument_identifier', 'shared_upstream_data_identifiers'):
        members = defaultdict(list)
        for n in nodes:
            values = n.get(key) if key.endswith('identifiers') else [n.get(key)]
            for value in values or []:
                if value is not None:
                    members[value].append(n['node_identifier'])
        for value in sorted(members):
            if len(members[value]) > 1:
                common.append({'dependency_type': 'SHARES_INSTRUMENT' if key == 'shared_instrument_identifier' else 'SHARES_UPSTREAM_DATA', 'dependency_identifier': value, 'node_identifiers': members[value]})
    raw = {
        'recorded_artifact_count': len(nodes),
        'recorded_observation_event_count': len(event_by_id) if event_by_id or not nodes and p.get('completeness') == 'COMPLETE' else None,
        'identified_origin_count': identified,
        'established_dependent_record_count': dependent,
        'unresolved_lineage_record_count': unresolved,
        'origin_count_bounds': {'lower': lower, 'upper': upper},
        'exact_origin_count_status': 'ESTABLISHED_WITHIN_SCOPE' if exact is not None else 'VOID',
        'node_count': len(nodes), 'edge_count': len(edges),
        'multi_parent_node_count': sum(len([parent for parent in n['parent_identifiers'] if parent is not None]) > 1 for n in nodes),
        'cycle_nodes': cycle_nodes,
        'graph_validation_issues': graph_issues,
        'time_order_issues': temporal_issues,
        'independence_certificate_established': certified,
        'closed_lineage_established': closed,
        'lineage_origin_groups_by_node': {n: sorted(lineage_groups.get(n, set())) for n in by_id},
        'lineage_resolution_by_node': {n: lineage_closed.get(n, False) for n in by_id},
    }
    result['raw']['provenance'] = raw
    result['channels']['MG002-C09'] = envelope('MG002-C09', data, len(nodes), units='artifact', validity='VALID_WITHIN_SCOPE', outcome='RECORDED_ARTIFACT_COUNT')
    reasons = [] if exact is not None else ['Closed lineage and evidenced joint process independence not established; roots, observers and media are not certificates.']
    result['channels']['MG002-C10'] = envelope('MG002-C10', data, exact, units='independent origin', references=independence.get('evidence_references', []), validity='VALID_WITHIN_SCOPE' if exact is not None else 'NOT_ASSESSED', outcome='ESTABLISHED_WITHIN_SCOPE' if exact is not None else 'VOID', unresolved=reasons)
    result['channels']['MG002-C11'] = envelope('MG002-C11', data, {'nodes': nodes, 'edges': edges, 'common_upstream_dependencies': common}, validity='PARTIAL' if graph_issues or temporal_issues else 'VALID_WITHIN_SCOPE', outcome='PROVENANCE_REQUIRES_INVESTIGATION' if graph_issues or temporal_issues else 'DEPENDENCY_INVENTORY', unresolved=graph_issues + (['Time-resolved feedback/order requires investigation; original declarations retained.'] if temporal_issues else []))
    depths = {}
    for n in order:
        depths[n] = max((depths[parent] + 1 for parent in parents[n]), default=0)
    outgoing = {parent for ps in parents.values() for parent in ps}
    terminals = sorted((n for n in nodes if n['node_identifier'] not in outgoing), key=lambda n: (n.get('transmission_time') is None, n.get('transmission_time') if number(n.get('transmission_time')) else 0, n['node_identifier']))
    novel_events = set()
    for n in nodes:
        if n.get('novel_independently_acquired_information') is True and certified and lineage_closed.get(n['node_identifier'], False) and n.get('originating_event_identifier') in event_by_id:
            novel_events.add(n['originating_event_identifier'])
    additions = 0
    for n in nodes:
        for t in n.get('transformation_history', []):
            verification = t.get('verification_parent_identifiers', [])
            if t.get('externally_verified_addition') is True and t.get('evidence_references') and verification and all(v in by_id and by_id[v].get('originating_event_identifier') in novel_events for v in verification):
                additions += 1
    transmission = {'maximum_transmission_depth': max(depths.values(), default=0), 'terminal_content_values': [n.get('content_value') for n in terminals], 'novel_information_event_count': len(novel_events), 'externally_verified_addition_count': additions}
    result['raw']['transmission'] = {'depth_by_node': depths, 'terminal_node_identifiers': [n['node_identifier'] for n in terminals], 'terminal_records': deepcopy(terminals), 'summary': transmission}
    result['channels']['MG002-C13'] = envelope('MG002-C13', data, transmission if not graph_issues and not temporal_issues else None,
        units=object_or_empty(p.get('content_metric')).get('units'), uncertainty=object_or_empty(p.get('content_metric')).get('uncertainty'), resolution=object_or_empty(p.get('content_metric')).get('measurement_resolution'),
        validity='VALID_WITHIN_SCOPE' if not graph_issues and not temporal_issues else 'NOT_ASSESSED', outcome='TRANSMISSION_ACCOUNTING' if not graph_issues and not temporal_issues else 'VOID', unresolved=graph_issues + reasons)
    return unresolved


def brownian_contrasts(model):
    if model.get('model_identifier') != 'BROWNIAN_INDEPENDENT_CONTRASTS':
        raise ModelError('Unsupported statistical estimator.', 'UNSUPPORTED_MODEL')
    if not model.get('character_change_model') or not model.get('applicability_status'):
        raise ModelError('Brownian increment model or applicability evidence absent.', 'BLOCKED_MISSING_APPLICABILITY')
    if model.get('character_change_model') == 'BROWNIAN_MOTION' and model.get('applicability_status') == 'MISSING_REQUIRED_LENGTHS':
        raise ModelError('Required branch lengths missing; applicability cannot be assessed.', 'BLOCKED_MISSING_LENGTHS')
    if model.get('character_change_model') != 'BROWNIAN_MOTION' or model.get('applicability_status') != 'DECLARED_COMPATIBLE':
        raise ModelError('Brownian applicability/increment model incompatible or absent.', 'INVALID_MODEL', True)
    if not model.get('assumptions') or not model.get('evidence_references') or not model.get('root_state_assumption'):
        raise ModelError('Brownian model assumptions and applicability evidence absent.')
    rate = object_or_empty(model.get('brownian_rate'))
    if not number(rate.get('value')) or rate['value'] <= 0 or not rate.get('units') or not model.get('tree_time_units') or not model.get('character_units'):
        raise ModelError('Brownian rate/units unavailable.')
    if not all(isinstance(value, str) for value in (rate['units'], model['tree_time_units'], model['character_units'])):
        raise ModelError('Brownian unit declarations must be strings.', 'INVALID_MODEL', True)
    char, time_unit = model['character_units'], model['tree_time_units']
    supported_rate_units = {''.join((char + exponent + '/' + time_unit).split()) for exponent in ('2', '^2', '**2', '²')}
    if ''.join(rate['units'].split()) not in supported_rate_units:
        raise ModelError('Brownian rate units do not match declared character squared / tree time.', 'INVALID_MODEL', True)
    try:
        by_id = unique_records(model.get('nodes'), 'node_identifier')
    except InputError as exc:
        raise ModelError(str(exc), 'INVALID_TREE', True) from exc
    root = model.get('root_identifier')
    if root not in by_id:
        raise ModelError('Root node missing.', 'INVALID_TREE', True)
    edges = model.get('edges')
    if not isinstance(edges, list):
        raise ModelError('Branch inventory unavailable.', 'BLOCKED_MISSING_LENGTHS')
    lengths, incoming = {}, Counter()
    for edge in edges:
        if not isinstance(edge, dict):
            raise ModelError('Branch record must be an object.', 'INVALID_TREE', True)
        parent, child = edge.get('parent_identifier'), edge.get('child_identifier')
        length = edge.get('branch_length')
        if length is None:
            raise ModelError('Required branch lengths missing.', 'BLOCKED_MISSING_LENGTHS')
        if parent not in by_id or child not in by_id or (parent, child) in lengths or not number(length) or length <= 0:
            raise ModelError('Branch endpoint, uniqueness or positive length invalid.', 'INVALID_TREE', True)
        lengths[parent, child] = length
        incoming[child] += 1
    if incoming[root] or any(incoming[n] != 1 for n in by_id if n != root):
        raise ModelError('Not a rooted single-parent tree.', 'INVALID_TREE', True)
    active, visited, contrasts, paths, tips = set(), set(), [], {}, []

    def visit(identifier, path):
        if identifier in active or identifier in visited:
            raise ModelError('Tree cyclic or node multiply visited.', 'INVALID_TREE', True)
        active.add(identifier)
        node = by_id[identifier]
        children = node.get('ordered_children')
        if not isinstance(children, list) or len(children) not in (0, 2) or len(set(children)) != len(children):
            raise ModelError('Tree must declare ordered bifurcating children.', 'INVALID_TREE', True)
        if not children:
            value = node.get('tip_value')
            if not number(value):
                raise ModelError('Known finite tip character missing.')
            tips.append(identifier)
            paths[identifier] = path
            reconstructed, propagated = value, 0
        else:
            values, variances = [], []
            for child in children:
                if (identifier, child) not in lengths:
                    raise ModelError('Required child branch length unavailable.', 'BLOCKED_MISSING_LENGTHS')
                length = lengths[identifier, child]
                child_value, propagated_child = visit(child, path + [(identifier, child)])
                values.append(child_value)
                variances.append(propagated_child + length * rate['value'])
            left, right = variances
            difference = values[0] - values[1]
            variance = left + right
            reconstructed = (values[0] / left + values[1] / right) / (1 / left + 1 / right)
            propagated = left * right / variance
            contrasts.append({'node_identifier': identifier, 'raw_difference': difference, 'variance': variance, 'standardized_value': difference / math.sqrt(variance), 'reconstructed_value': reconstructed, 'propagated_variance': propagated})
        active.remove(identifier)
        visited.add(identifier)
        return reconstructed, propagated

    visit(root, [])
    declared_pairs = {(n, c) for n, record in by_id.items() for c in record.get('ordered_children', [])}
    if visited != set(by_id) or declared_pairs != set(lengths):
        raise ModelError('Disconnected tree or child-edge mismatch.', 'INVALID_TREE', True)
    covariance = [[sum(lengths[edge] * rate['value'] for edge in paths[a] if edge in set(paths[b])) for b in tips] for a in tips]
    return {'model_identifier': 'BROWNIAN_INDEPENDENT_CONTRASTS', 'tip_count': len(tips), 'contrast_count': len(contrasts), 'contrasts': contrasts, 'tip_covariance_matrix': covariance, 'effective_sample_size': None}, tips


def analyze_model(data, result):
    model = data.get('statistical_model')
    requested = data.get('requested_analysis')
    if model is None and requested == 'DESCRIPTIVE':
        result['raw']['statistical_model'] = {'status': 'NO_STATISTICAL_MODEL', 'effective_sample_size': None}
        result['channels']['MG002-C12'] = envelope('MG002-C12', data, outcome='NO_STATISTICAL_MODEL', unresolved=['No statistical independence/ESS estimator declared.'])
        return
    if requested == 'DESCRIPTIVE':
        result['raw']['statistical_model'] = {'status': 'NOT_REQUESTED', 'effective_sample_size': None}
        result['channels']['MG002-C12'] = envelope('MG002-C12', data, outcome='MODEL_NOT_REQUESTED', unresolved=['Supplied model retained, but fitting not requested.'])
        return
    if requested != 'BROWNIAN_INDEPENDENT_CONTRASTS':
        result['execution_status'] = 'BLOCKED'
        result['raw']['execution_reason'] = 'Unsupported requested analysis.'
        result['raw']['statistical_model'] = {'status': 'UNSUPPORTED_MODEL', 'effective_sample_size': None}
        return
    m = object_or_empty(model)
    try:
        value, tips = brownian_contrasts(m)
    except ModelError as exc:
        result['execution_status'] = 'BLOCKED'
        result['raw']['execution_reason'] = str(exc)
        result['raw']['statistical_model'] = {'status': exc.status, 'reason': str(exc), 'effective_sample_size': None}
        result['channels']['MG002-C12'] = envelope('MG002-C12', data, validity='INVALID' if exc.invalid else 'NOT_ASSESSED', outcome='MODEL_INCOMPATIBLE' if exc.status == 'INVALID_MODEL' else 'VOID', unresolved=[str(exc)], references=m.get('evidence_references', []), assumptions=data.get('assumptions', []) + m.get('assumptions', []))
        return
    result['raw']['statistical_model'] = {'status': 'COMPUTED_WITHIN_DECLARED_MODEL', 'tip_order': tips, 'effective_sample_size': None, 'assumptions': deepcopy(m['assumptions']), 'brownian_rate': deepcopy(m['brownian_rate']), 'root_state_assumption': m['root_state_assumption']}
    result['channels']['MG002-C12'] = envelope('MG002-C12', data, value,
        units={'raw_difference': m['character_units'], 'variance': m['character_units'] + '^2', 'standardized_value': 'dimensionless', 'reconstructed_value': m['character_units'], 'propagated_variance': m['character_units'] + '^2', 'tip_covariance_matrix': m['character_units'] + '^2'},
        validity='VALID_WITHIN_SCOPE', outcome='BROWNIAN_CONTRASTS_WITHIN_MODEL', assumptions=data.get('assumptions', []) + m['assumptions'], references=m['evidence_references'], unresolved=['No independent-witness count or effective sample size is inferred.'])


def analyze(data):
    """Return every channel and a lossless input echo, including blocked results."""
    result = initial_result(data)
    if not isinstance(data, dict):
        result['execution_status'] = 'BLOCKED'
        result['raw']['execution_reason'] = 'Individual input must be a JSON object.'
        return result
    if data.get('schema_version') != 1 or data.get('instrument_identifier') != INSTRUMENT or not data.get('claim_scope') or not data.get('requested_analysis'):
        result['execution_status'] = 'BLOCKED'
        result['raw']['execution_reason'] = 'Input schema, instrument, declared scope or analysis missing/incompatible.'
        return result
    if data['requested_analysis'] == 'COX_PROPORTIONAL_HAZARDS':
        result['execution_status'] = 'NOT_EXECUTED'
        result['raw']['execution_reason'] = 'Optional proportional-hazards companion is not implemented; no hazard fitting or score.'
        result['channels'] = {identifier: envelope(identifier, data, outcome='NOT_EXECUTED', classification='PROPOSED') for identifier in CHANNELS}
        return result
    errors = []
    time = None
    try:
        time = analyze_time(data, result)
    except (InputError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError) as exc:
        errors.append('Time declarations: ' + str(exc))
    exposure = {'unknown_magnitude': None, 'unknown_generator': None, 'unobserved_recovery': None}
    if time is not None:
        try:
            exposure = analyze_exposure(data, result, time)
        except (InputError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError) as exc:
            errors.append('Exposure declarations: ' + str(exc))
    failure = False
    try:
        failure = analyze_boundary(data, result)
    except (InputError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError) as exc:
        errors.append('Failure-boundary declarations: ' + str(exc))
    unresolved_lineage = None
    try:
        unresolved_lineage = analyze_provenance(data, result)
    except (InputError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError) as exc:
        errors.append('Provenance declarations: ' + str(exc))
    try:
        analyze_model(data, result)
    except (InputError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError, RecursionError) as exc:
        result['execution_status'] = 'BLOCKED'
        result['raw']['execution_reason'] = 'Model declarations unusable: ' + str(exc)
    missing = interval_records(time[5]) if time is not None else None
    inventory = {'missing_exposure_intervals': missing,
                 'unknown_magnitude_event_count': exposure['unknown_magnitude'],
                 'unknown_generator_event_count': exposure['unknown_generator'],
                 'unresolved_lineage_record_count': unresolved_lineage,
                 'unobserved_recovery_event_count': exposure['unobserved_recovery'],
                 'failure_boundary_established': failure}
    unresolved = []
    if missing:
        unresolved.append('Missing exposure history remains unobserved.')
    if unresolved_lineage:
        unresolved.append('Origin/dependence evidence incomplete; conditional bounds are not exact counts.')
    if not failure:
        unresolved.append('Failure boundary not independently established.')
    if data.get('statistical_model') is None:
        unresolved.append('No statistical model available.')
    if exposure['unobserved_recovery']:
        unresolved.append('Recovery gaps and missing observations retained in raw input.')
    result['channels']['MG002-C14'] = envelope('MG002-C14', data, inventory, validity='PARTIAL' if errors else 'VALID_WITHIN_SCOPE', outcome='UNOBSERVED_CONDITIONS_INVENTORY', unresolved=unresolved + errors)
    if errors:
        result['execution_status'] = 'BLOCKED'
        result['raw']['validation_errors'] = errors
        result['raw']['execution_reason'] = '; '.join(errors)
    return result


def validate_local_result(result):
    required = {'channel_identifier', 'measured_value', 'physical_units', 'uncertainty', 'measurement_resolution', 'applicable_scope', 'observation_boundary', 'assumptions', 'evidence_references', 'validity_status', 'outcome_status', 'unresolved_variables', 'expiry_condition', 'evidence_classification'}
    if set(result['channels']) != set(CHANNELS):
        raise ValueError('Channel inventory incomplete')
    for identifier, record in result['channels'].items():
        if set(record) != required or record['channel_identifier'] != identifier:
            raise ValueError('Envelope contract mismatch')
        if record['outcome_status'] == 'VOID' and record['measured_value'] is not None:
            raise ValueError('VOID value must be null')
    json.dumps(result, allow_nan=False)
    return len(CHANNELS)


class LocalArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise InputError('CLI arguments: ' + message)


def finite_json_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise InputError('Nonfinite or out-of-range JSON number: ' + text)
    return value


def reject_json_constant(text):
    raise InputError('Nonfinite JSON number: ' + text)


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError('Ambiguous duplicate JSON key: ' + key)
        result[key] = value
    return result


def main(argv=None):
    parser = LocalArgumentParser(description=__doc__)
    parser.add_argument('--input')
    parser.add_argument('--output')
    tokens = list(sys.argv[1:] if argv is None else argv)
    fallback_output = None
    for index, token in enumerate(tokens):
        if token.startswith('--output='):
            fallback_output = token.split('=', 1)[1]
        elif token == '--output' and index + 1 < len(tokens) and not tokens[index + 1].startswith('--'):
            fallback_output = tokens[index + 1]
    args = argparse.Namespace(input=None, output=fallback_output)
    data, input_text = None, None
    try:
        args, unknown = parser.parse_known_args(tokens)
        if unknown or not args.input or not args.output:
            raise InputError('Require --input INPUT.json --output OUTPUT.json with one individual input.')
        with open(args.input, encoding='utf-8') as stream:
            input_text = stream.read()
        data = json.loads(input_text, parse_float=finite_json_float,
                          parse_constant=reject_json_constant, object_pairs_hook=unique_json_object)
        result = analyze(data)
        checks = validate_local_result(result)
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        result = initial_result(data, 'BLOCKED', 'Missing/bad input or execution boundary: ' + str(exc))
        if data is None and input_text is not None:
            result['raw']['input_text'] = input_text
        checks = 0
    try:
        if args.output:
            serialized = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + '\n'
            with open(args.output, 'w', encoding='utf-8') as stream:
                stream.write(serialized)
    except (OSError, ValueError) as exc:
        print('VERDICT: SKIP reason=output_unavailable:' + str(exc).replace('\n', ' '))
        return 3
    if result['execution_status'] == 'EXECUTED':
        print('VERDICT: PASS checks=%d failed=0' % checks)
        return 0
    print('VERDICT: SKIP reason=' + result['raw'].get('execution_reason', result['execution_status']).replace('\n', ' '))
    return 3


if __name__ == '__main__':
    sys.exit(main())
