"""Instrument-local generic tests; no frozen expected results are imported."""
import copy
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import mg003


def mapping(source='q', target='p', scale=1.0, offset=0.0, source_units='m', target_units='m'):
    return {'type': 'affine', 'source': source, 'target': target,
            'matrix': [[scale]], 'offset': [offset],
            'inverse': {'matrix': [[1/scale]], 'offset': [-offset/scale]},
            'source_units': [source_units], 'target_units': [target_units],
            'domain': 'declared coordinates', 'invertible': True}


def model(rate=1.0, center=0.0, units='m'):
    return {'type': 'polynomial_ode', 'equations': {'position': 'provenance only, not evaluated'},
            'terms': [{'derivative': 'position', 'coefficient': -rate, 'coefficient_units': 's^-1', 'powers': {'position': 1}},
                      {'derivative': 'position', 'coefficient': rate*center, 'coefficient_units': units+'/s', 'powers': {}}],
            'time_domain': {'start': 0.0, 'end': None, 'physical_units': 's'}}


def system(identifier, rate=1.0, center=0.0, initial=1.0, units='m'):
    return {'system_identifier': identifier, 'substrate': 'independent synthetic test',
            'state_space_dimension': 1,
            'state_variables': [{'identifier': 'position', 'dimension': {'X': 1}, 'physical_units': units,
                                 'domain': {'lower': None, 'upper': None}}],
            'model': model(rate, center, units),
            'parameters': {'rate': {'value': rate, 'physical_units': 's^-1', 'dimension': {'T': -1},
                                    'domain': {'lower': 0, 'lower_inclusive': False, 'upper': None}},
                           'reference': {'value': center, 'physical_units': units, 'dimension': {'X': 1},
                                         'domain': {'lower': None, 'upper': None}}},
            'initial_state': {'position': initial}, 'initial_time': 0.0,
            'boundary_conditions': {'type': 'reference', 'reference': center, 'physical_units': units},
            'constraints': [{'constraint_identifier': 'restore', 'role': 'restoration', 'active': True,
                             'equation': 'audit text', 'parameter_identifiers': ['rate', 'reference']}],
            'measurement_projection': {'observed_variables': ['position'], 'matrix': [[1]], 'offset': [0],
                                       'physical_units': [units], 'unobserved_variables': []},
            'openness': {'material': 'unobserved', 'energy': 'unobserved', 'exchange_terms': [],
                         'thermodynamic_boundary': 'NOT_ESTABLISHED'},
            'basin': {'initial_state_membership': True, 'domain': 'declared real line'}}


def data():
    return {'requested_execution': 'EXECUTE', 'systems': [system('p'), system('q')],
            'comparison_systems': ['p', 'q'],
            'observation_boundary': {'start': 0.0, 'end': 0.2, 'sampling_times': [0.0, 0.1, 0.2],
                                     'time_units': 's', 'spatial_boundary': 'lumped test', 'coverage': 'listed samples'},
            'comparisons': {'geometry': {'representation': 'analytical_stationary_set', 'mapping': mapping(),
                                         'coordinate_frame': 'absolute', 'absolute_geometry': True,
                                         'required_dimensions': ['position']},
                            'dynamics': {'state_mapping': mapping(),
                                         'time_mapping': {'type': 'affine', 'scale': 1, 'offset': 0, 'inverse_scale': 1,
                                                          'inverse_offset': 0, 'source_units': 's', 'target_units': 's',
                                                          'domain': [0, 0.2]},
                                         'sampling_times': [0.0, 0.1, 0.2], 'compared_variables': ['position'],
                                         'coverage': 'finite_transient_samples', 'requires_full_state': True,
                                         'full_state_mapping_established': True},
                            'constraints': {'paired_roles': ['restoration'], 'scope': 'declared law'}, 'operation': None},
            'metrology': {'physical_units': 'm', 'physical_difference_tolerance': 1e-6,
                          'pairwise_difference_resolution': 1e-6, 'pairwise_uncertainty_bound': 0},
            'numerics': {'requested_method': 'RK4', 'step_h': 0.001, 'step_half_h': 0.0005, 'time_units': 's',
                         'floating_point_tolerance': 1e-12, 'integration_absolute_tolerance': 1e-6,
                         'step_sensitivity_absolute_tolerance': 1e-6, 'analytical_reference_required': True},
            'interventions': [], 'operations': [], 'calibration_observations': [],
            'evidence_boundary': {'data_origin': 'SYNTHETIC', 'candidate_inventory': 'open-ended',
                                  'empirical_validation': 'NOT_EXECUTED'}}


class GenericAnalysisTests(unittest.TestCase):
    def analyze(self, value):
        result = mg003.analyze(value)
        self.assertEqual(result['execution_status'], 'EXECUTED', result['raw'].get('blockers'))
        return result

    def test_generic_names_and_independent_references(self):
        result = self.analyze(data())
        state = result['raw']['systems']['p']['trajectories']['half_step'][-1]['state']['position']
        self.assertAlmostEqual(state, math.exp(-0.2), places=12)
        self.assertTrue(result['raw']['numerics']['p']['analytical_reference_passed'])
        self.assertFalse(result['channels']['MG003-C02']['measured_value']['global_equivalence_established'])

    def test_envelopes_and_null_void(self):
        result = self.analyze(data())
        required = {'channel_identifier', 'measured_value', 'physical_units', 'uncertainty', 'measurement_resolution',
                    'applicable_scope', 'observation_boundary', 'assumptions', 'evidence_references', 'validity_status',
                    'outcome_status', 'unresolved_variables', 'expiry_condition', 'evidence_classification'}
        self.assertEqual(set(result['channels']), set(mg003.CHANNELS))
        for channel in result['channels'].values():
            self.assertTrue(required <= set(channel))
            self.assertEqual(channel['evidence_classification'], 'PROPOSED')
            if channel['outcome_status'] == 'VOID':
                self.assertIsNone(channel['measured_value'])
        self.assertIsNone(result['raw']['systems']['p']['exchange']['energy'])

    def test_no_input_mutation(self):
        value = data(); original = copy.deepcopy(value)
        self.analyze(value)
        self.assertEqual(value, original)

    def test_system_order_invariance(self):
        value = data(); initial = self.analyze(value)
        value['systems'].reverse()
        self.assertEqual(initial['channels'], self.analyze(value)['channels'])

    def test_pair_swap_symmetry(self):
        value = data(); value['systems'][1] = system('q', rate=2)
        first = self.analyze(value)
        value['comparison_systems'] = ['q', 'p']
        for category, key in [('geometry', 'mapping'), ('dynamics', 'state_mapping')]:
            value['comparisons'][category][key] = mapping('p', 'q')
        second = self.analyze(value)
        for identifier in mg003.CHANNELS:
            self.assertEqual(first['channels'][identifier]['outcome_status'], second['channels'][identifier]['outcome_status'])

    def test_explicit_unit_conversion(self):
        value = data(); value['systems'][1] = system('q', initial=100, units='cm')
        for category, key in [('geometry', 'mapping'), ('dynamics', 'state_mapping')]:
            value['comparisons'][category][key] = mapping(scale=0.01, source_units='cm')
        result = self.analyze(value)
        self.assertEqual(result['channels']['MG003-C02']['outcome_status'], 'MATCH_WITHIN_TOLERANCE')
        self.assertAlmostEqual(result['raw']['systems']['q']['trajectories']['half_step'][-1]['state']['position'], 100*math.exp(-0.2), places=10)

    def test_geometry_and_dynamic_translation_separate(self):
        value = data(); value['systems'][1] = system('q', center=3, initial=4)
        value['comparisons']['dynamics']['state_mapping'] = mapping(offset=-3)
        result = self.analyze(value)
        self.assertEqual(result['channels']['MG003-C01']['outcome_status'], 'DIFFERENCE_DETECTED')
        self.assertEqual(result['channels']['MG003-C02']['outcome_status'], 'MATCH_WITHIN_TOLERANCE')

    def test_resolution_separate_from_numerical_tolerance(self):
        value = data(); value['systems'][1] = system('q', rate=1.01)
        value['metrology']['pairwise_difference_resolution'] = 0.01
        result = self.analyze(value)
        self.assertEqual(result['channels']['MG003-C02']['outcome_status'], 'NOT_DISCRIMINATED')
        self.assertTrue(result['raw']['numerics']['q']['analytical_reference_passed'])
        value['metrology']['pairwise_difference_resolution'] = 1e-6
        self.assertEqual(self.analyze(value)['channels']['MG003-C02']['outcome_status'], 'DIFFERENCE_DETECTED')

    def test_missing_mapping_does_not_guess(self):
        value = data(); value['comparisons']['dynamics']['state_mapping'] = None
        result = self.analyze(value)
        self.assertIsNone(result['channels']['MG003-C02']['measured_value'])
        self.assertEqual(result['channels']['MG003-C01']['outcome_status'], 'MATCH_WITHIN_TOLERANCE')

    def test_bad_inverse_affects_only_comparison(self):
        value = data(); value['comparisons']['dynamics']['state_mapping']['inverse']['matrix'] = [[2]]
        result = self.analyze(value)
        self.assertEqual(result['channels']['MG003-C02']['outcome_status'], 'VOID')
        self.assertEqual(result['channels']['MG003-C01']['outcome_status'], 'MATCH_WITHIN_TOLERANCE')

    def test_time_mapping_outside_domain(self):
        value = data(); value['comparisons']['dynamics']['time_mapping']['domain'] = [0, 0.05]
        self.assertEqual(self.analyze(value)['channels']['MG003-C02']['outcome_status'], 'VOID')

    def test_dimension_error_blocks(self):
        value = data(); value['systems'][0]['model']['terms'][0]['coefficient_units'] = 'm/s'
        result = mg003.analyze(value)
        self.assertEqual(result['execution_status'], 'BLOCKED')
        self.assertTrue(all(c['measured_value'] is None for c in result['channels'].values()))

    def test_state_domain_error_blocks(self):
        value = data(); value['systems'][0]['state_variables'][0]['domain']['upper'] = 0.5
        self.assertEqual(mg003.analyze(value)['execution_status'], 'BLOCKED')

    def test_parameter_domain_error_blocks(self):
        value = data(); value['systems'][0]['parameters']['rate']['value'] = -1
        self.assertEqual(mg003.analyze(value)['execution_status'], 'BLOCKED')

    def test_bad_polynomial_ast_blocks(self):
        value = data(); value['systems'][0]['model']['terms'][0]['powers'] = {'not_a_state': 1}
        self.assertEqual(mg003.analyze(value)['execution_status'], 'BLOCKED')
        value = data(); value['systems'][0]['model']['terms'][0]['powers'] = {'position': -1}
        self.assertEqual(mg003.analyze(value)['execution_status'], 'BLOCKED')

    def test_equation_strings_never_executed(self):
        value = data(); value['systems'][0]['model']['equations']['position'] = '__import__("os").system("false")'
        self.assertEqual(self.analyze(value)['channels']['MG003-C02']['outcome_status'], 'MATCH_WITHIN_TOLERANCE')

    def test_unsupported_root_and_stability_remain_void(self):
        value = data()
        for s in value['systems']:
            s['model']['terms'] = [{'derivative': 'position', 'coefficient': -1, 'coefficient_units': 'm^-1 s^-1', 'powers': {'position': 2}}]
        result = self.analyze(value)
        self.assertEqual(result['raw']['systems']['p']['equilibrium']['status'], 'VOID')
        self.assertEqual(result['raw']['systems']['p']['stability']['status'], 'VOID')
        self.assertEqual(result['raw']['systems']['p']['equilibrium']['locations'], [])
        self.assertIsNone(result['raw']['numerics']['p']['analytical_reference_passed'])

    def test_outside_declared_basin_no_stability_promotion(self):
        value = data(); value['systems'][0]['basin']['initial_state_membership'] = False
        self.assertEqual(self.analyze(value)['raw']['systems']['p']['stability']['status'], 'VOID')

    def test_unknown_model_no_predictions(self):
        value = data(); value['systems'][1]['model']['type'] = 'unavailable'
        result = self.analyze(value)
        self.assertEqual(result['raw']['systems']['q']['trajectories']['half_step'], [])
        self.assertEqual(result['raw']['systems']['q']['equilibrium']['locations'], [])
        self.assertIsNone(result['channels']['MG003-C02']['measured_value'])

    def test_event_endpoint_fixed_regime_no_impulse(self):
        value = data()
        event = {'intervention_identifier': 'forcing', 'system_identifier': 'q', 'control_system_identifier': 'p',
                 'time': 0.1, 'end_time': None, 'time_units': 's', 'type': 'input_change', 'condition': 'sustained',
                 'affected_constraints': ['restore'], 'replacement_model': model(center=2), 'physical_change': True}
        value['interventions'] = [event]
        result = self.analyze(value)
        trajectory = result['raw']['systems']['q']['trajectories']['half_step']
        self.assertAlmostEqual(trajectory[1]['state']['position'], math.exp(-0.1), places=12)
        self.assertAlmostEqual(trajectory[2]['state']['position'], 2+(math.exp(-0.1)-2)*math.exp(-0.1), places=12)
        self.assertTrue(result['raw']['numerics']['q']['step_sensitivity_passed'])

    def test_pulse_requires_explicit_termination(self):
        value = data(); value['interventions'] = [
            {'intervention_identifier': 'forcing', 'system_identifier': 'q', 'control_system_identifier': 'p',
             'time': 0.1, 'end_time': 0.15, 'time_units': 's', 'type': 'input_change', 'condition': 'pulse',
             'affected_constraints': ['restore'], 'replacement_model': model(center=2), 'physical_change': True}]
        self.assertEqual(mg003.analyze(value)['execution_status'], 'BLOCKED')

    def test_endpoint_uncertainty_does_not_supply_transients(self):
        value = data(); value['systems'][1] = system('q', rate=2)
        value['comparisons']['dynamics']['coverage'] = 'finite_endpoint_only'
        value['comparisons']['dynamics']['sampling_times'] = [0.2]
        value['calibration_observations'] = [{'stage': 'endpoint', 'candidate_systems': ['p', 'q'], 'time': 0.2,
                                              'state': {'position': 0.8}, 'uncertainty_bound': 0.2, 'physical_units': 'm'}]
        result = self.analyze(value)
        self.assertEqual(result['channels']['MG003-C02']['outcome_status'], 'NOT_DISCRIMINATED')
        self.assertEqual(result['raw']['candidate_compatibility']['transient']['q'], 'NOT_TESTED')
        self.assertIsNone(result['raw']['candidate_selection'])

    def test_not_executed_retains_envelopes(self):
        result = mg003.analyze({'requested_execution': 'NOT_EXECUTED'})
        self.assertEqual(result['execution_status'], 'NOT_EXECUTED')
        self.assertEqual(len(result['channels']), 5)
        self.assertTrue(all(c['measured_value'] is None for c in result['channels'].values()))

    def test_fixture_envelope_rejected(self):
        self.assertEqual(mg003.analyze({'requested_execution': 'EXECUTE', 'fixtures': []})['execution_status'], 'BLOCKED')

    def test_null_uncertainty_not_zero(self):
        value = data(); value['metrology']['pairwise_uncertainty_bound'] = None
        result = self.analyze(value)
        self.assertIsNone(result['channels']['MG003-C02']['measured_value'])
        self.assertIsNone(result['channels']['MG003-C02']['uncertainty']['pairwise_uncertainty_bound'])

    def test_damped_oscillator_reference_with_renamed_states(self):
        m = {'type': 'polynomial_ode', 'terms': [
            {'derivative': 'displacement', 'coefficient': 1, 'powers': {'speed': 1}},
            {'derivative': 'speed', 'coefficient': -1, 'powers': {'speed': 1}},
            {'derivative': 'speed', 'coefficient': -1, 'powers': {'displacement': 1}}]}
        law = mg003.law_description(m, ['displacement', 'speed'], 1e-12)
        state = mg003.exact_advance(law, [1, 0], 2)
        self.assertAlmostEqual(state[0], 0.15057436514588768, places=14)
        self.assertAlmostEqual(state[1], -0.41927962966633187, places=14)

    def test_shifted_cubic_reference_from_terms(self):
        m = {'type': 'polynomial_ode', 'terms': [
            {'derivative': 'position', 'coefficient': -2, 'powers': {'position': 3}},
            {'derivative': 'position', 'coefficient': 6, 'powers': {'position': 2}},
            {'derivative': 'position', 'coefficient': -6, 'powers': {'position': 1}},
            {'derivative': 'position', 'coefficient': 2, 'powers': {}}]}
        law = mg003.law_description(m, ['position'], 1e-12)
        self.assertAlmostEqual(mg003.exact_advance(law, [3], 0.4)[0], 1+2/math.sqrt(1+16*0.4), places=14)

    def test_discrete_exact_and_finite_not_equilibrium(self):
        value = data()
        value['numerics'] = {'requested_method': 'EXACT_DISCRETE_UPDATE', 'step_h': None, 'step_half_h': None,
                              'time_units': 's', 'floating_point_tolerance': 0, 'analytical_reference_required': True}
        value['comparisons']['geometry']['representation'] = 'finite_final_projected_state'
        for s in value['systems']:
            s['initial_state']['position'] = 10
            s['state_variables'][0]['domain'] = {'lower': 0, 'upper': 20, 'integer_only': True}
            s['model'] = {'type': 'discrete_update', 'equations': {'position': 'explicit integer updates'},
                          'update_times': [0.1, 0.2], 'increments': {'position': [-2, -1]},
                          'time_domain': {'start': 0, 'end': 0.2, 'physical_units': 's'}}
        result = self.analyze(value)
        self.assertEqual([point['state']['position'] for point in result['raw']['systems']['p']['trajectories']['half_step']], [10, 8, 7])
        self.assertEqual(result['raw']['systems']['p']['equilibrium']['status'], 'NOT_ESTABLISHED')
        self.assertEqual(result['raw']['systems']['p']['stability']['status'], 'NOT_ESTABLISHED')
        value['observation_boundary']['end'] = 0.3
        self.assertEqual(mg003.analyze(value)['execution_status'], 'BLOCKED')

    def test_hidden_state_coverage_cannot_be_assumed_from_empty_inventory(self):
        value = data()
        for s in value['systems']:
            s['state_space_dimension'] = 2
            s['state_variables'].append({'identifier': 'internal', 'physical_units': 'm', 'dimension': {'X': 1},
                                         'domain': {'lower': None, 'upper': None}})
            s['initial_state']['internal'] = 1
            s['model']['equations']['internal'] = 'internal decay'
            s['model']['terms'].append({'derivative': 'internal', 'coefficient': -2, 'coefficient_units': 's^-1', 'powers': {'internal': 1}})
            s['measurement_projection']['matrix'] = [[1, 0]]
        result = self.analyze(value)
        self.assertEqual(result['channels']['MG003-C02']['measured_value']['full_state_correspondence'], 'VOID')
        self.assertEqual(result['channels']['MG003-C02']['outcome_status'], 'PARTIAL_CORRESPONDENCE')

    def test_mixed_native_coefficient_units_not_silently_wrong(self):
        value = data(); value['systems'][1] = system('q', center=2, initial=100, units='cm')
        value['systems'][1]['model']['terms'][1]['coefficient_units'] = 'm/s'
        # The coefficient 2 m/s must not be mistaken for 2 cm/s.
        result = mg003.analyze(value)
        self.assertEqual(result['execution_status'], 'BLOCKED')


class CLITests(unittest.TestCase):
    def invoke(self, arguments):
        return subprocess.run([sys.executable, str(Path(mg003.__file__)), *arguments], capture_output=True, text=True,
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'), timeout=20)

    def test_pass_and_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source, target = root/'input.json', root/'output.json'
            source.write_text(json.dumps(data()))
            result = self.invoke(['--input', str(source), '--output', str(target)])
            self.assertEqual(result.returncode, 0)
            self.assertIn('VERDICT: PASS checks=5 failed=0', result.stdout)
            self.assertEqual(json.loads(target.read_text())['execution_status'], 'EXECUTED')

    def test_bad_and_missing_file_skip_with_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source, target = root/'input.json', root/'output.json'
            for contents in [None, '{bad', '{"requested_execution":"EXECUTE","bad":NaN}']:
                if contents is not None:
                    source.write_text(contents)
                result = self.invoke(['--input', str(source), '--output', str(target)])
                self.assertEqual(result.returncode, 3)
                self.assertIn('VERDICT: SKIP', result.stdout)
                self.assertEqual(json.loads(target.read_text())['execution_status'], 'BLOCKED')

    def test_missing_input_argument_skip_with_json(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/'output.json'
            result = self.invoke(['--output', str(target)])
            self.assertEqual(result.returncode, 3)
            self.assertIn('VERDICT: SKIP', result.stdout)
            self.assertEqual(json.loads(target.read_text())['execution_status'], 'BLOCKED')

    def test_not_executed_exit_three(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source, target = root/'input.json', root/'output.json'
            source.write_text(json.dumps({'requested_execution': 'NOT_EXECUTED'}))
            result = self.invoke(['--input', str(source), '--output', str(target)])
            self.assertEqual(result.returncode, 3)
            self.assertEqual(json.loads(target.read_text())['execution_status'], 'NOT_EXECUTED')


if __name__ == '__main__':
    unittest.main(verbosity=2)
