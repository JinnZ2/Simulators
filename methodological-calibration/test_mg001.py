#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Development calibration tests; expectations are read here, NEVER by mg001."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('mg001', HERE / 'mg001.py')
mg001 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mg001)
FIXTURES = json.loads((HERE / 'fixtures' / 'mg001.json').read_text())
INPUTS = {c['case_identifier']: c['input'] for row in FIXTURES['fixtures'] for c in row['cases']}
EXPECTED = json.loads((HERE / 'EXPECTED_RESULTS.json').read_text())['instruments']['001']


def supplied(identifier='MG001-F01-base'):
    return copy.deepcopy(INPUTS[identifier])


def value(result, number):
    return result['channels']['MG001-C%02d' % number]['measured_value']


def canonical_labels(obj, inverse):
    """Comparison normalization only; label permutation carries no physics."""
    if isinstance(obj, str):
        return inverse.get(obj, obj)
    if isinstance(obj, dict):
        return {inverse.get(k, k): canonical_labels(v, inverse) for k, v in obj.items()}
    if isinstance(obj, list):
        return sorted((canonical_labels(v, inverse) for v in obj), key=lambda v: json.dumps(v, sort_keys=True))
    return obj


class MG001Tests(unittest.TestCase):
    def assertBlocked(self, data, reason=None):
        result = mg001.analyze(data)
        self.assertEqual(result['execution_status'], 'BLOCKED')
        mg001.validate_output(result)
        if reason:
            self.assertEqual(result['raw']['blockers'][0]['reason_code'], reason)
        for channel in result['channels'].values():
            self.assertIsNone(channel['measured_value'])
            self.assertEqual(channel['outcome_status'], 'VOID')
            self.assertEqual(channel['evidence_classification'], 'VOID')
        return result

    def test_frozen_134_assertions(self):
        count = 0
        for row in EXPECTED['fixtures']:
            for case in row['cases']:
                result = mg001.analyze(INPUTS[case['case_identifier']])
                mg001.validate_output(result)
                for assertion in case['assertions']:
                    count += 1
                    with self.subTest(assertion=assertion['assertion_identifier']):
                        actual = result
                        for component in assertion['path'].split('.'):
                            actual = actual[int(component)] if isinstance(actual, list) else actual[component]
                        self.assertEqual(actual, assertion['expected'])
        self.assertEqual(count, 134)

    def test_exact_nullspaces(self):
        first = mg001.analyze(supplied())
        second = mg001.analyze(supplied('MG001-F02-base'))
        self.assertEqual(value(first, 5)['nullspace_basis'], [['-1', '1', '0'], ['-1', '0', '1']])
        self.assertEqual(value(second, 5)['nullspace_basis'], [['0', '-1', '1']])
        self.assertIsNone(value(first, 5)['nominal_solution'])
        self.assertIsNone(value(first, 5)['solution_intervals'])

    def test_input_immutable(self):
        for data in INPUTS.values():
            original = copy.deepcopy(data)
            mg001.analyze(data)
            self.assertEqual(data, original)

    def test_input_and_candidate_order(self):
        for cid, data in INPUTS.items():
            if not data.get('observations'):
                continue
            reordered = copy.deepcopy(data)
            for key in ('measurements', 'observations'):
                reordered[key].reverse()
            reordered['candidate_inventory']['candidates'].reverse()
            actual, original = mg001.analyze(reordered), mg001.analyze(data)
            self.assertEqual(actual['channels'], original['channels'], cid)
            self.assertEqual(actual['execution_status'], original['execution_status'], cid)
            for key in ('observations', 'candidate_identifiers', 'residual_exact', 'solution_intervals'):
                self.assertEqual(actual['raw'].get(key), original['raw'].get(key), cid)

    def test_candidate_renaming(self):
        for cid, data in INPUTS.items():
            if not data.get('observations'):
                continue
            renamed = copy.deepcopy(data)
            candidates = renamed['candidate_inventory']['candidates']
            mapping = {c['candidate_identifier']: 'unfamiliar-%04d' % (len(candidates) - i)
                       for i, c in enumerate(candidates)}
            for candidate in candidates:
                candidate['candidate_identifier'] = mapping[candidate['candidate_identifier']]
            original, actual = mg001.analyze(data), mg001.analyze(renamed)
            inverse = {v: k for k, v in mapping.items()}
            for number in (4, 5, 6, 7, 8, 9):
                # Exclusion evidence reference strings are intentionally provenance,
                # not equations; observation evidence references are unchanged here.
                self.assertEqual(canonical_labels(value(actual, number), inverse),
                                 canonical_labels(value(original, number), {}), (cid, number))

    def test_construction_metadata_not_evidence(self):
        data = supplied('MG001-F09-base')
        original = mg001.analyze(data)
        data['provenance']['synthetic_construction_record'] = {'truth': {'L': '999', 'B': '-900', 'U': '11'},
                                                               'admissible_measurement_evidence': True}
        actual = mg001.analyze(data)
        self.assertEqual(actual['channels'], original['channels'])
        self.assertEqual(actual['raw']['candidate_identifiers'], original['raw']['candidate_identifiers'])

    def test_unsupported_model_not_linear_default(self):
        for model_class in ('NONLINEAR', 'DISCONTINUOUS', None, 'REQUESTED_LINEAR'):
            data = supplied()
            data['model']['model_class'] = model_class
            self.assertBlocked(data, 'UNSUPPORTED_MODEL')

    def test_missing_numeric_and_unit_boundaries(self):
        for field in ('measurement_resolution', 'sampling_interval', 'observation_window', 'calibration_record'):
            data = supplied()
            data['measurements'][0].pop(field)
            self.assertBlocked(data)
        data = supplied()
        data['measurements'][0]['physical_units'] = 'different_unit'
        self.assertBlocked(data, 'INCONSISTENT_MEASUREMENT_UNITS')
        data = supplied()
        data['measurements'][0]['value'] = 110.0
        self.assertBlocked(data, 'INVALID_EXACT_NUMBER')
        data = supplied()
        data['measurements'][0]['uncertainty']['includes_quantization'] = False
        self.assertBlocked(data, 'UNSUPPORTED_MEASUREMENT_UNCERTAINTY')

    def test_malformed_whole_input_retains_schema(self):
        for data in (None, [], 'bad'):
            self.assertBlocked(data)
        for key in ('measurements', 'discrimination', 'control_volume', 'model', 'candidate_inventory'):
            for bad in (None, 'bad', [], 42):
                data = supplied()
                data[key] = bad
                self.assertBlocked(data)

    def test_absence_requires_sensitivity_and_coverage(self):
        for field, val in (('detection_sensitivity', None), ('observation_window', None)):
            data = supplied('MG001-F03-base')
            measurement = next(m for m in data['measurements'] if m['measurement_identifier'] == 'm-leakage')
            measurement[field] = val
            result = mg001.analyze(data)
            if field == 'detection_sensitivity':
                self.assertEqual(result['execution_status'], 'EXECUTED')
                self.assertEqual(value(result, 6)['component_detection']['L'], 'VOID')
            else:
                self.assertEqual(result['execution_status'], 'BLOCKED')
        data = supplied('MG001-F03-base')
        observation = next(o for o in data['observations'] if o['observation_identifier'] == 'OBS-L')
        observation['coverage'] = 'UNESTABLISHED'
        result = mg001.analyze(data)
        self.assertEqual(value(result, 6)['component_detection']['L'], 'VOID')

    def test_closure_requires_coverage(self):
        data = supplied()
        data['discrimination']['closure_policy']['coverage_established'] = False
        result = mg001.analyze(data)
        self.assertEqual(result['execution_status'], 'EXECUTED')
        self.assertIsNone(value(result, 3))
        self.assertEqual(result['channels']['MG001-C03']['outcome_status'], 'VOID')

    def test_independence_must_include_other_origins(self):
        data = supplied('MG001-F10-base')
        for declaration in data['discrimination']['independent_source_declarations']:
            declaration['independent_of'] = ['SRC-BALANCE']
        result = mg001.analyze(data)
        self.assertEqual(result['execution_status'], 'EXECUTED')
        self.assertIsNone(value(result, 7)['independent_lineage_count'])
        self.assertIsNone(value(result, 7)['added_independent_origin_count'])
        self.assertEqual(value(result, 5)['rank'], 3)
        self.assertEqual(result['channels']['MG001-C07']['validity_status'], 'PARTIAL')

    def test_shared_upstream_overrides_independence_declarations(self):
        data = supplied('MG001-F10-base')
        data['provenance']['source_nodes'].append({'source_identifier': 'shared-original', 'kind': 'SENSOR'})
        for source in ('SRC-BALANCE', 'SRC-OBS-L', 'SRC-OBS-B'):
            data['provenance']['dependency_edges'].append({'from': source, 'to': 'shared-original', 'relationship': 'DERIVED_FROM'})
        result = mg001.analyze(data)
        self.assertEqual(value(result, 7)['independent_lineage_count'], 1)
        self.assertEqual(value(result, 5)['rank'], 3)

    def test_multiple_roots_require_mutual_independence(self):
        data = supplied()
        data['provenance']['source_nodes'].append({'source_identifier': 'joint-origin', 'kind': 'SENSOR'})
        data['observations'][0]['lineage_roots'].append('joint-origin')
        result = mg001.analyze(data)
        self.assertIsNone(value(result, 7)['independent_lineage_count'])
        data['discrimination']['independent_source_declarations'].append({
            'source_identifier': 'joint-origin', 'independent_of': ['SRC-BALANCE'],
            'coverage': 'DECLARED_SYNTHETIC_INDEPENDENCE_ONLY', 'shared_calibration_or_upstream_data': False})
        result = mg001.analyze(data)
        self.assertEqual(value(result, 7)['independent_lineage_count'], 2)
        self.assertEqual(value(result, 7)['added_independent_origin_count'], 0)
        self.assertEqual(value(result, 5)['rank'], 1)

    def test_exact_references_do_not_add_equation_origins(self):
        data = supplied()
        data['observations'][0]['lineage_roots'].append('SRC-REFERENCE-OUTFLOW')
        result = mg001.analyze(data)
        self.assertEqual(value(result, 7)['independent_lineage_count'], 1)

    def test_common_validator_integration(self):
        spec = importlib.util.spec_from_file_location('mg001_common_envelope', HERE / 'common' / 'envelope.py')
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        for data in INPUTS.values():
            self.assertTrue(helper.validate_result(mg001.analyze(data)))

    def test_provenance_cycle_blocked(self):
        data = supplied()
        data['provenance']['dependency_edges'].append({'from': 'SRC-BALANCE', 'to': 'OBS-R001', 'relationship': 'DERIVED_FROM'})
        self.assertBlocked(data, 'CYCLIC_PROVENANCE')

    def test_all_requests_preserved_when_blocked(self):
        data = supplied()
        data['model']['model_class'] = 'NONLINEAR'
        data['assertion_requests'].append({'assertion_identifier': 'arbitrary-deferred', 'request_identifier': 'opaque',
                                           'required_channels': ['MG001-C01']})
        result = self.assertBlocked(data)
        self.assertEqual(result['raw']['unexecuted_requests'], data['assertion_requests'])
        self.assertEqual(len(result['raw']['unexecuted_assertions']), 2)
        self.assertEqual(result['raw']['unexecuted_assertions'][-1]['assertion_identifier'], 'arbitrary-deferred')
        self.assertEqual(result['raw']['observation_requests'], data['discrimination']['observation_requests'])

    def test_widening_and_evidence_removal(self):
        data = supplied('MG001-F05-fine-measurement')
        first = mg001.analyze(data)
        measurement = next(m for m in data['measurements'] if m['measurement_identifier'] == 'm-leakage')
        measurement['uncertainty']['interval'] = ['0', '10']
        wider = mg001.analyze(data)
        self.assertTrue(set(value(first, 4)['compatible_candidate_identifiers']) <= set(value(wider, 4)['compatible_candidate_identifiers']))
        self.assertEqual(value(first, 5)['rank'], value(wider, 5)['rank'])

    def test_inconsistent_observation_constraints_blocked(self):
        data = supplied('MG001-F03-base')
        measurement = next(m for m in data['measurements'] if m['measurement_identifier'] == 'm-bias-calibration')
        measurement['value'] = '100'
        measurement['uncertainty']['interval'] = ['100', '100']
        self.assertBlocked(data, 'INCONSISTENT_DECLARED_MODEL')

    def test_nonzero_offsets_and_generic_parameters(self):
        data = supplied('MG001-F10-base')
        mapping = {'L': 'leak_term', 'B': 'bias_term', 'A': 'storage_term'}
        def rename(obj):
            if isinstance(obj, dict):
                return {mapping.get(k, k): rename(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [rename(v) for v in obj]
            return mapping.get(obj, obj) if isinstance(obj, str) else obj
        data = rename(data)
        result = mg001.analyze(data)
        self.assertEqual(value(result, 5)['nominal_solution'], {'leak_term': '3', 'bias_term': '2', 'storage_term': '5'})
        data['model']['offset'] = '2'
        data['observations'][0]['offset'] = '2'
        for candidate in data['candidate_inventory']['candidates']:
            candidate['mechanism_equations'][0]['offset'] = '2'
            candidate['parameter_values']['storage_term'] = str(mg001.rational(candidate['parameter_values']['storage_term']) - 2)
        result = mg001.analyze(data)
        self.assertEqual(value(result, 5)['nominal_solution'], {'leak_term': '3', 'bias_term': '2', 'storage_term': '3'})
        self.assertEqual(value(result, 5)['solution_intervals']['storage_term'], ['72/25', '78/25'])

    def test_cli_success_skip_and_missing_bad_inputs(self):
        # Portable scratch storage; callers may supply an existing development directory.
        log_dir = os.environ.get('MG001_DEVELOPMENT_DIR')
        with tempfile.TemporaryDirectory(prefix='mg001-cli-development-', dir=log_dir) as temp:
            temp = Path(temp)
            inp, out = temp / 'input.json', temp / 'output.json'
            def cli(*args):
                return subprocess.run([sys.executable, str(HERE / 'mg001.py'), *args],
                                      capture_output=True, text=True,
                                      env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            inp.write_text(json.dumps(supplied()))
            run = cli('--input', str(inp), '--output', str(out))
            self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
            self.assertRegex(run.stdout, r'VERDICT: PASS checks=\d+ failed=0')
            self.assertEqual(json.loads(out.read_text())['execution_status'], 'EXECUTED')
            run = cli('--input', str(inp))
            self.assertEqual(run.returncode, 0)
            self.assertTrue(run.stdout.startswith('{'))
            self.assertIn('\nVERDICT: PASS', run.stdout)
            inp.write_text(json.dumps(supplied('MG001-F07-EMPIRICAL-base')))
            run = cli('--input', str(inp), '--output', str(out))
            self.assertEqual(run.returncode, 3)
            self.assertIn('VERDICT: SKIP reason=SOURCE_NOT_ACQUIRED', run.stdout)
            self.assertEqual(json.loads(out.read_text())['execution_status'], 'NOT_EXECUTED')
            inp.write_text('{malformed')
            run = cli('--input', str(inp), '--output', str(out))
            self.assertEqual(run.returncode, 3)
            self.assertEqual(json.loads(out.read_text())['execution_status'], 'BLOCKED')
            run = cli('--input', str(temp / 'missing.json'), '--output', str(out))
            self.assertEqual(run.returncode, 3)
            self.assertIn('VERDICT: SKIP', run.stdout)
            run = cli('--output', str(out))
            self.assertEqual(run.returncode, 3)
            self.assertEqual(json.loads(out.read_text())['raw']['blockers'][0]['reason_code'], 'INVALID_COMMAND_LINE')
            inp.write_text(json.dumps(supplied()))
            original = inp.read_bytes()
            run = cli('--input', str(inp), '--output', str(inp))
            self.assertEqual(run.returncode, 3)
            self.assertEqual(inp.read_bytes(), original)


if __name__ == '__main__':
    print('DEVELOPMENT CODE SHA256=' + hashlib.sha256((HERE / 'mg001.py').read_bytes()).hexdigest(), flush=True)
    unittest.main(verbosity=2)
