"""Author development tests, not an independent blind review.

No fixture identifiers or frozen expected-results file is used by these tests.
The parent calibration runner owns the separate frozen 2,820 assertions.
"""
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

MODULE_PATH = Path(__file__).with_name('mg002.py')
SPEC = importlib.util.spec_from_file_location('mg002_under_test', MODULE_PATH)
mg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mg)


def base():
    return {
        'schema_version': 1, 'instrument_identifier': 'SIM-MG-002',
        'system_identifier': 'arbitrary locally constructed system',
        'claim_scope': 'declared local operation and signal',
        'evidence_classification': 'PROPOSED', 'data_origin': 'SYNTHETIC',
        'source_references': [], 'source_ledger': [],
        'assumptions': ['Constructed local test conditions only.'],
        'expiry_condition': 'Changed local declarations.', 'requested_analysis': 'DESCRIPTIVE',
        'persistence': {
            'criterion': 'Declared functional operating region.', 'failure_definition': 'Observed loss of operation.',
            'window': {'start': 0, 'end': 20, 'time_units': 'minute'},
            'known_interruptions': [], 'observation_gaps': [],
            'operational_monitoring_coverage': [{'start': 0, 'end': 20}],
            'left_truncation': {'present': False, 'entry_time': 0, 'prior_history_known': True},
            'right_censoring': {'present': False, 'time': None, 'reason': None},
            'termination_observed': False,
            'measurement_resolution': {'value': 0.5, 'units': 'minute'},
            'uncertainty': {'kind': 'bounded endpoint', 'value': 0.1, 'units': 'minute'},
        },
        'monitoring': {
            'coverage_intervals': [{'start': 0, 'end': 20}], 'gap_intervals': [],
            'categories_monitored': ['load'], 'detection_thresholds': [{'category': 'load', 'value': 0.2, 'units': 'N'}],
            'sensitivity_status': 'ESTABLISHED_WITHIN_DECLARED_SCOPE',
            'event_inventory_completeness': 'COMPLETE_WITHIN_DECLARED_SENSITIVITY',
            'temporal_resolution': {'value': 0.5, 'units': 'minute'},
        },
        'exposure': {
            'event_segmentation_rule': 'Declared episode is one observed event.',
            'event_overlap_rule': 'Positive-duration interval intersections.',
            'category_taxonomy': ['load'], 'novel_categories': [],
            'risk_intervals': [{'start': 0, 'end': 20}], 'events': [],
            'generator_inventory': [],
            'dependence_evidence': {'status': 'ESTABLISHED', 'basis': 'Constructed empty inventory.', 'evidence_references': ['local:empty']},
        },
        'failure_boundary': None,
        'provenance': {
            'completeness': 'COMPLETE', 'nodes': [], 'edges': [],
            'originating_events': [], 'origin_group_assignments': [],
            'independence_evidence': {'status': 'ESTABLISHED', 'basis': 'Local independence certificate.', 'evidence_references': ['local:certificate'], 'independent_group_sets': [[]]},
            'unknown_origin_bounds_assumptions': {},
            'content_metric': {'units': 'signal item', 'uncertainty': 0.3, 'measurement_resolution': 0.1},
        },
        'statistical_model': None,
    }


def event(identifier, onset, length, outcome='SURVIVED'):
    return {
        'event_identifier': identifier, 'onset': onset, 'duration': length,
        'category': 'load', 'magnitude': {'value': 7, 'units': 'N', 'uncertainty': 0.4, 'measurement_resolution': 0.1},
        'generator_identifier': None, 'outcome': outcome,
        'outcome_observation_boundary': {'start': onset, 'end': onset + length},
        'recovery': {'status': 'UNOBSERVED', 'criterion': None, 'state_units': None, 'trajectory': [], 'observation_gaps': []},
    }


def node(identifier, parents=None, origin=None, time=0):
    return {
        'node_identifier': identifier, 'parent_identifiers': parents or [],
        'originating_event_identifier': origin, 'kind': 'ORIGINAL_OBSERVATION' if origin else 'COPY',
        'claim': 'declared local signal', 'observer_or_process': 'same observer',
        'transmission_medium': 'oral', 'transmission_time': time,
        'shared_instrument_identifier': None, 'shared_upstream_data_identifiers': [],
        'content_value': 3, 'content_units': 'signal item',
        'recorded_uncertainty': 0.3, 'measurement_resolution': 0.1,
        'transformation_history': [], 'novel_independently_acquired_information': False,
    }


def relation(parent, child, kind='COPIED_FROM'):
    return {'parent_identifier': parent, 'child_identifier': child, 'relation': kind, 'claim_scope': 'declared local signal', 'evidence_references': ['local:relation']}


def with_lineage():
    d = base()
    p = d['provenance']
    p['nodes'] = [node('first', origin='acquisition', time=0), node('copy', ['first'], time=2)]
    p['edges'] = [relation('first', 'copy')]
    p['originating_events'] = [{'event_identifier': 'acquisition', 'origin_group_identifier': 'process-group', 'evidence_references': ['local:acquisition']}]
    p['origin_group_assignments'] = [{'node_identifier': 'first', 'origin_group_identifier': 'process-group', 'basis': 'Local acquisition.'}]
    p['independence_evidence']['independent_group_sets'] = [['process-group']]
    return d


def model():
    return {
        'model_identifier': 'BROWNIAN_INDEPENDENT_CONTRASTS', 'character_change_model': 'BROWNIAN_MOTION',
        'applicability_status': 'DECLARED_COMPATIBLE', 'root_identifier': 'r',
        'tree_time_units': 'generation', 'character_units': 'trait',
        'brownian_rate': {'value': 2, 'units': 'trait^2/generation'},
        'root_state_assumption': 'Fixed root; covariance conditional on root state.',
        'assumptions': ['Independent Gaussian increments and zero tip measurement error, within this constructed tree.'],
        'evidence_references': ['local:model'],
        'nodes': [
            {'node_identifier': 'r', 'ordered_children': ['internal', 'c'], 'tip_value': None},
            {'node_identifier': 'internal', 'ordered_children': ['a', 'b'], 'tip_value': None},
            {'node_identifier': 'a', 'ordered_children': [], 'tip_value': 0},
            {'node_identifier': 'b', 'ordered_children': [], 'tip_value': 4},
            {'node_identifier': 'c', 'ordered_children': [], 'tip_value': 8},
        ],
        'edges': [
            {'parent_identifier': 'r', 'child_identifier': 'internal', 'branch_length': 2},
            {'parent_identifier': 'r', 'child_identifier': 'c', 'branch_length': 3},
            {'parent_identifier': 'internal', 'child_identifier': 'a', 'branch_length': 1},
            {'parent_identifier': 'internal', 'child_identifier': 'b', 'branch_length': 1},
        ],
    }


class GenericMeasurementTests(unittest.TestCase):
    def test_envelopes_and_input_immutability(self):
        d = base()
        d['source_ledger'] = [{'kimi_reported_evidence_classification': 'OBSERVED', 'kimi_reported_reading_status': 'abstract only', 'gpt_acquisition_status': 'NOT_ACQUIRED', 'permitted_use': 'PROPOSED synthetic condition'}]
        before = deepcopy(d)
        result = mg.analyze(d)
        self.assertEqual(d, before)
        self.assertEqual(result['raw']['input'], before)
        self.assertEqual(mg.validate_local_result(result), 14)
        result['raw']['input']['source_ledger'][0]['permitted_use'] = 'altered result copy'
        self.assertEqual(d, before)

    def test_interval_union_subtraction_and_adjacency(self):
        self.assertEqual(mg.union([(0, 5), (4, 7), (7, 8), (10, 12)]), [(0, 8), (10, 12)])
        self.assertEqual(mg.subtract([(0, 12)], [(2, 4), (3, 7), (9, 10)]), [(0, 2), (7, 9), (10, 12)])
        self.assertEqual(mg.intersect([(0, 2)], [(2, 5)]), [])

    def test_coverage_risk_and_frequency_distinct_from_elapsed(self):
        d = base()
        d['monitoring']['coverage_intervals'] = [{'start': 0, 'end': 8}, {'start': 6, 'end': 12}]
        d['monitoring']['gap_intervals'] = [{'start': 5, 'end': 7}]
        d['exposure']['risk_intervals'] = [{'start': 2, 'end': 18}]
        d['exposure']['events'] = [event('one', 2, 1), event('two', 3, 1), event('three', 8, 1)]
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C01']['measured_value'], 20)
        self.assertEqual(r['raw']['monitoring']['covered_duration'], 10)
        self.assertEqual(r['raw']['exposure']['covered_time_at_risk'], 8)
        self.assertAlmostEqual(r['channels']['MG002-C06']['measured_value'], 3 / 8)
        self.assertEqual(r['channels']['MG002-C06']['validity_status'], 'PARTIAL')

    def test_overlap_sweep_equivalent_and_adjacent_segments(self):
        d = base()
        d['exposure']['events'] = [event('a', 1, 4), event('b', 2, 4), event('c', 3, 4), event('adjacent', 7, 1)]
        r = mg.analyze(d)
        self.assertEqual(r['raw']['exposure']['overlap_pair_count'], 3)
        self.assertEqual(r['raw']['exposure']['overlap_duration_union'], 4)
        self.assertEqual(r['raw']['exposure']['occupied_duration_union'], 7)
        self.assertIsNone(r['channels']['MG002-C05']['measured_value'])

    def test_survival_failure_unobserved_and_recovery_are_separate(self):
        d = base()
        d['exposure']['events'] = [event('survived', 1, 1), event('failed', 5, 1, 'FAILED'), event('unknown', 10, 1, 'UNOBSERVED')]
        recovery = {'status': 'INCOMPLETE', 'criterion': 'Explicit return criterion.', 'state_units': 'state', 'trajectory': [{'time': 2, 'value': 3}], 'residual_state_change': 3, 'recovery_time': None}
        d['exposure']['events'][0]['recovery'] = recovery
        r = mg.analyze(d)
        self.assertEqual([r['raw']['exposure'][key] for key in ('survived_count', 'failed_count', 'unobserved_outcome_count')], [1, 1, 1])
        self.assertEqual(r['channels']['MG002-C07']['measured_value']['incomplete_recovery_event_count'], 1)
        self.assertEqual(r['channels']['MG002-C07']['measured_value']['unobserved_recovery_event_count'], 2)
        self.assertIsNone(r['channels']['MG002-C08']['measured_value'])

    def test_missing_sensitivity_does_not_mean_zero_exposure(self):
        for key in ('sensitivity_status', 'categories_monitored', 'detection_thresholds', 'event_inventory_completeness'):
            with self.subTest(key=key):
                d = base()
                d['monitoring'].pop(key)
                r = mg.analyze(d)
                self.assertIsNone(r['channels']['MG002-C02']['measured_value'])
                self.assertNotEqual(r['channels']['MG002-C02']['outcome_status'], 'ABSENT_AT_SENSITIVITY')

    def test_missing_criterion_taxonomy_and_units_not_invented(self):
        d = base()
        d['persistence']['criterion'] = None
        d['persistence']['window']['time_units'] = None
        d['exposure']['category_taxonomy'] = None
        d['exposure']['events'] = [event('ordinary', 1, 1)]
        d['exposure']['events'][0]['magnitude']['units'] = None
        r = mg.analyze(d)
        for identifier in ('MG002-C01', 'MG002-C03', 'MG002-C04', 'MG002-C06'):
            self.assertIsNone(r['channels'][identifier]['measured_value'])
        self.assertEqual(r['raw']['exposure']['unknown_magnitude_event_count'], 1)

    def test_frequency_resolution_not_numeric_uncertainty(self):
        d = base()
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C06']['measurement_resolution'], d['monitoring']['temporal_resolution'])
        self.assertIsNone(r['channels']['MG002-C06']['uncertainty'])
        self.assertEqual(r['channels']['MG002-C01']['uncertainty'], d['persistence']['uncertainty'])
        self.assertNotEqual(r['channels']['MG002-C01']['uncertainty'], r['channels']['MG002-C01']['measurement_resolution'])

    def test_boundary_reversed_failure_direction(self):
        d = base()
        d['failure_boundary'] = {'established': True, 'independently_measured': True, 'representation': 'Minimum operating state.', 'failure_direction': 'BELOW_THRESHOLD', 'threshold': 4, 'current_state': 9, 'units': 'state', 'evidence_references': ['local:independent-boundary'], 'uncertainty': {'threshold': 0.4, 'current_state': 0.1, 'units': 'state', 'interpretation': 'bounded absolute half-widths'}, 'measurement_resolution': {'value': 0.2, 'units': 'state'}}
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C08']['measured_value'], 5)
        self.assertEqual(r['channels']['MG002-C08']['uncertainty'], {'kind': 'bounded_interval', 'lower': 4.5, 'upper': 5.5, 'units': 'state'})
        d['failure_boundary']['independently_measured'] = False
        self.assertIsNone(mg.analyze(d)['channels']['MG002-C08']['measured_value'])

    def test_roots_do_not_supply_origins_or_bounds(self):
        d = base()
        p = d['provenance']
        p['nodes'] = [node('one'), node('two')]
        p['independence_evidence']['independent_group_sets'] = [['one', 'two']]
        r = mg.analyze(d)
        self.assertIsNone(r['channels']['MG002-C10']['measured_value'])
        self.assertEqual(r['raw']['provenance']['identified_origin_count'], 0)
        self.assertEqual(r['raw']['provenance']['origin_count_bounds'], {'lower': None, 'upper': None})

    def test_duplication_preserves_origins_and_archival_graph(self):
        d = with_lineage()
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C10']['measured_value'], 1)
        d['provenance']['nodes'].append(node('another-copy', ['first'], time=3))
        d['provenance']['edges'].append(relation('first', 'another-copy'))
        s = mg.analyze(d)
        self.assertEqual(s['channels']['MG002-C09']['measured_value'], 3)
        self.assertEqual(s['channels']['MG002-C10']['measured_value'], 1)
        self.assertEqual(s['raw']['provenance']['established_dependent_record_count'], 2)
        self.assertEqual(s['channels']['MG002-C11']['measured_value']['edges'], d['provenance']['edges'])

    def test_evidence_withdrawal_cannot_strengthen_independence(self):
        d = with_lineage()
        d['provenance']['independence_evidence']['evidence_references'] = []
        self.assertIsNone(mg.analyze(d)['channels']['MG002-C10']['measured_value'])
        d['provenance']['independence_evidence']['evidence_references'] = ['local:restored']
        d['provenance']['originating_events'][0]['evidence_references'] = []
        self.assertIsNone(mg.analyze(d)['channels']['MG002-C10']['measured_value'])

    def test_joint_certificate_not_union_of_separate_groups(self):
        d = with_lineage()
        p = d['provenance']
        p['nodes'].append(node('other', origin='second-acquisition', time=1))
        p['originating_events'].append({'event_identifier': 'second-acquisition', 'origin_group_identifier': 'second-group', 'evidence_references': ['local:second']})
        p['independence_evidence']['independent_group_sets'] = [['process-group'], ['second-group']]
        self.assertIsNone(mg.analyze(d)['channels']['MG002-C10']['measured_value'])
        p['independence_evidence']['independent_group_sets'] = [['process-group', 'second-group']]
        self.assertEqual(mg.analyze(d)['channels']['MG002-C10']['measured_value'], 2)

    def test_multi_parent_unknown_origin_and_association_retention(self):
        d = with_lineage()
        p = d['provenance']
        p['nodes'].append(node('unknown', [None], time=1))
        composite = node('combined', ['copy', 'unknown'], time=3)
        composite['kind'] = 'COMPOSITE_REPORT'
        p['nodes'].append(composite)
        p['edges'] += [relation('copy', 'combined', 'DERIVED_FROM'), relation('unknown', 'combined', 'DERIVED_FROM'), relation('first', 'unknown', 'SHARES_INSTRUMENT')]
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C11']['measured_value']['nodes'], p['nodes'])
        self.assertEqual(r['channels']['MG002-C11']['measured_value']['edges'], p['edges'])
        self.assertEqual(r['raw']['provenance']['multi_parent_node_count'], 1)
        self.assertIsNone(r['channels']['MG002-C10']['measured_value'])

    def test_reordering_renaming_and_media_do_not_change_origins(self):
        d = with_lineage()
        p = d['provenance']
        p['nodes'].reverse()
        for n in p['nodes']:
            n['observer_or_process'] = 'renamed'
            n['transmission_medium'] = 'instrument_log'
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C10']['measured_value'], 1)
        self.assertEqual(r['channels']['MG002-C13']['measured_value']['maximum_transmission_depth'], 1)

    def test_cycle_is_investigated_not_erased(self):
        d = with_lineage()
        p = d['provenance']
        p['nodes'][0]['parent_identifiers'] = ['copy']
        p['edges'].append(relation('copy', 'first'))
        r = mg.analyze(d)
        self.assertTrue(r['raw']['provenance']['cycle_nodes'])
        self.assertEqual(r['channels']['MG002-C11']['measured_value']['nodes'], p['nodes'])
        self.assertEqual(r['channels']['MG002-C11']['measured_value']['edges'], p['edges'])
        self.assertIsNone(r['channels']['MG002-C10']['measured_value'])
        self.assertIsNone(r['channels']['MG002-C13']['measured_value'])

    def test_time_resolved_feedback_is_not_static_cycle(self):
        d = with_lineage()
        p = d['provenance']
        p['nodes'].append(node('later-first-process', ['copy'], time=4))
        p['edges'].append(relation('copy', 'later-first-process', 'TRANSMITTED_FROM'))
        r = mg.analyze(d)
        self.assertEqual(r['raw']['provenance']['cycle_nodes'], [])
        self.assertEqual(r['channels']['MG002-C10']['measured_value'], 1)
        self.assertEqual(r['channels']['MG002-C13']['measured_value']['maximum_transmission_depth'], 2)

    def test_backward_time_is_reported_with_graph_preserved(self):
        d = with_lineage()
        d['provenance']['nodes'][1]['transmission_time'] = -2
        r = mg.analyze(d)
        self.assertTrue(r['raw']['provenance']['time_order_issues'])
        self.assertEqual(r['channels']['MG002-C11']['measured_value']['edges'], d['provenance']['edges'])
        self.assertIsNone(r['channels']['MG002-C10']['measured_value'])

    def test_three_tip_pic_actual_rate_and_covariance(self):
        d = base()
        d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
        d['statistical_model'] = model()
        r = mg.analyze(d)
        c = r['channels']['MG002-C12']['measured_value']
        self.assertEqual(c['tip_count'], 3)
        self.assertEqual(c['contrast_count'], 2)
        self.assertEqual(c['tip_covariance_matrix'], [[6, 4, 0], [4, 6, 0], [0, 0, 6]])
        self.assertEqual(c['contrasts'][0], {'node_identifier': 'internal', 'raw_difference': -4, 'variance': 4, 'standardized_value': -2, 'reconstructed_value': 2, 'propagated_variance': 1})
        root = c['contrasts'][1]
        self.assertEqual(root['variance'], 11)
        self.assertAlmostEqual(root['standardized_value'], -6 / math.sqrt(11))
        self.assertAlmostEqual(root['reconstructed_value'], 52 / 11)
        self.assertAlmostEqual(root['propagated_variance'], 30 / 11)
        self.assertIsNone(c['effective_sample_size'])
        self.assertEqual(r['channels']['MG002-C10']['measured_value'], 0)

    def test_pic_orientation_follows_ordered_children(self):
        d = base()
        d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
        d['statistical_model'] = model()
        d['statistical_model']['nodes'][1]['ordered_children'].reverse()
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C12']['measured_value']['contrasts'][0]['raw_difference'], 4)
        self.assertEqual(r['raw']['statistical_model']['tip_order'], ['b', 'a', 'c'])

    def test_pic_missing_lengths_preserves_other_channels(self):
        d = base()
        d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
        d['statistical_model'] = model()
        d['statistical_model']['edges'][0]['branch_length'] = None
        r = mg.analyze(d)
        self.assertEqual(r['execution_status'], 'BLOCKED')
        self.assertEqual(r['channels']['MG002-C12']['validity_status'], 'NOT_ASSESSED')
        self.assertEqual(r['channels']['MG002-C01']['measured_value'], 20)
        self.assertEqual(r['raw']['input'], d)

    def test_missing_pic_applicability_is_not_incompatibility(self):
        d = base()
        d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
        d['statistical_model'] = model()
        d['statistical_model'].pop('applicability_status')
        r = mg.analyze(d)
        self.assertEqual(r['execution_status'], 'BLOCKED')
        self.assertEqual(r['channels']['MG002-C12']['validity_status'], 'NOT_ASSESSED')
        self.assertEqual(r['channels']['MG002-C12']['outcome_status'], 'VOID')

    def test_pic_incompatible_model_and_nonpositive_length(self):
        d = base()
        d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
        d['statistical_model'] = model()
        d['statistical_model']['character_change_model'] = 'correlated jumps'
        r = mg.analyze(d)
        self.assertEqual(r['channels']['MG002-C12']['validity_status'], 'INVALID')
        self.assertIsNone(r['channels']['MG002-C12']['measured_value'])
        d['statistical_model'] = model()
        d['statistical_model']['edges'][0]['branch_length'] = 0
        self.assertEqual(mg.analyze(d)['execution_status'], 'BLOCKED')

    def test_ph_placeholder_preserves_every_channel_and_input(self):
        d = with_lineage()
        d['requested_analysis'] = 'COX_PROPORTIONAL_HAZARDS'
        r = mg.analyze(d)
        self.assertEqual(r['execution_status'], 'NOT_EXECUTED')
        self.assertEqual(r['raw']['input'], d)
        for channel in r['channels'].values():
            self.assertIsNone(channel['measured_value'])
            self.assertEqual(channel['outcome_status'], 'NOT_EXECUTED')
            self.assertEqual(channel['validity_status'], 'NOT_ASSESSED')
            self.assertEqual(channel['evidence_classification'], 'PROPOSED')

    def test_invalid_input_and_duplicate_identifiers(self):
        for d in (None, [], {}, {'schema_version': 2}):
            self.assertEqual(mg.analyze(d)['execution_status'], 'BLOCKED')
            self.assertEqual(len(mg.analyze(d)['channels']), 14)
        d = base()
        d['exposure']['events'] = [event('same', 1, 1), event('same', 3, 1)]
        r = mg.analyze(d)
        self.assertEqual(r['execution_status'], 'BLOCKED')
        self.assertEqual(r['raw']['input'], d)
        self.assertEqual(r['channels']['MG002-C01']['measured_value'], 20)

    def test_malformed_component_shapes_preserve_other_channels(self):
        for component in ('threshold', 'boundary', 'model_edge'):
            with self.subTest(component=component):
                d = base()
                if component == 'threshold':
                    d['monitoring']['detection_thresholds'] = [1]
                elif component == 'boundary':
                    d['failure_boundary'] = {'established': True, 'independently_measured': True, 'representation': 'state boundary', 'evidence_references': ['local:boundary'], 'threshold': 10, 'current_state': 2, 'units': 'state', 'failure_direction': 'ABOVE_THRESHOLD', 'uncertainty': {'threshold': 0.2, 'current_state': 0.1, 'units': 'state', 'interpretation': 1}}
                else:
                    d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
                    d['statistical_model'] = model()
                    d['statistical_model']['edges'][0] = 1
                r = mg.analyze(d)
                self.assertEqual(r['execution_status'], 'BLOCKED')
                self.assertEqual(r['raw']['input'], d)
                self.assertEqual(r['channels']['MG002-C01']['measured_value'], 20)

    def test_events_outside_declared_window_are_blocked(self):
        for onset, length in ((-1, 1), (19, 3), (1, 0)):
            with self.subTest(onset=onset, length=length):
                d = base()
                d['exposure']['events'] = [event('out-of-bound', onset, length)]
                r = mg.analyze(d)
                self.assertEqual(r['execution_status'], 'BLOCKED')
                self.assertEqual(r['channels']['MG002-C01']['measured_value'], 20)
                self.assertEqual(r['raw']['input'], d)

    def test_inconsistent_brownian_rate_units_are_blocked(self):
        d = base()
        d['requested_analysis'] = 'BROWNIAN_INDEPENDENT_CONTRASTS'
        d['statistical_model'] = model()
        d['statistical_model']['brownian_rate']['units'] = 'meter/second'
        r = mg.analyze(d)
        self.assertEqual(r['execution_status'], 'BLOCKED')
        self.assertIsNone(r['channels']['MG002-C12']['measured_value'])
        self.assertEqual(r['channels']['MG002-C01']['measured_value'], 20)


class CliTests(unittest.TestCase):
    def run_cli(self, input_text=None, extra=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / 'result.json'
            source = root / 'data.json'
            if input_text is not None:
                source.write_text(input_text)
            command = [sys.executable, str(MODULE_PATH), '--input', str(source), '--output', str(output)]
            if extra is not None:
                command = [sys.executable, str(MODULE_PATH)] + extra + ['--output', str(output)]
            proc = subprocess.run(command, capture_output=True, text=True)
            return proc, json.loads(output.read_text()) if output.exists() else None

    def test_executed_cli(self):
        proc, result = self.run_cli(json.dumps(base()))
        self.assertEqual(proc.returncode, 0)
        self.assertIn('VERDICT: PASS checks=14 failed=0', proc.stdout)
        self.assertEqual(result['execution_status'], 'EXECUTED')

    def test_missing_and_bad_file_cli(self):
        for content in (None, '{bad-json', '[1, 2]', 'null'):
            with self.subTest(content=content):
                proc, result = self.run_cli(content)
                self.assertEqual(proc.returncode, 3)
                self.assertIn('VERDICT: SKIP reason=', proc.stdout)
                self.assertEqual(result['execution_status'], 'BLOCKED')
                self.assertEqual(len(result['channels']), 14)

    def test_missing_option_argument_exit_three_and_output_preserved(self):
        proc, result = self.run_cli(extra=['--input'])
        self.assertEqual(proc.returncode, 3)
        self.assertIn('VERDICT: SKIP reason=', proc.stdout)
        self.assertEqual(result['execution_status'], 'BLOCKED')

    def test_nonfinite_bad_json_still_produces_valid_output(self):
        for content in ('{"x": NaN}', '{"x": 1e309}'):
            with self.subTest(content=content):
                proc, result = self.run_cli(content)
                self.assertEqual(proc.returncode, 3)
                self.assertIn('VERDICT: SKIP reason=', proc.stdout)
                self.assertEqual(result['execution_status'], 'BLOCKED')

    def test_blocked_and_unexecuted_cli(self):
        for mode in ('BROWNIAN_INDEPENDENT_CONTRASTS', 'COX_PROPORTIONAL_HAZARDS'):
            d = base()
            d['requested_analysis'] = mode
            proc, result = self.run_cli(json.dumps(d))
            self.assertEqual(proc.returncode, 3)
            self.assertIn('VERDICT: SKIP reason=', proc.stdout)
            self.assertEqual(result['raw']['input'], d)


if __name__ == '__main__':
    unittest.main()
