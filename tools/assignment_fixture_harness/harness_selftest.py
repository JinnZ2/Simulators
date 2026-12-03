#!/usr/bin/env python3
"""Harness negative controls; never import or execute an implementation."""
import argparse
import copy
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
from expectation_assertions import Assertions, MISSING, UNMAPPED, Observation, assert_complete_changes, bag
from fixture_support import TrustedAuthorization, location, save
from test_assignment_records import register_relation_coverage, substantive


class AssertionNegativeControls(unittest.TestCase):
  def setUp(self):
    self.manifest = {'repository': 'fixture://WO-M3/control', 'fixture': 'control',
      'commits': {'C0': {'full_sha': 'a' * 40, 'blobs': {'active/a.txt': 'b' * 40}},
        'C1': {'full_sha': 'c' * 40, 'blobs': {'active/a.txt': 'd' * 40}}}}

  def match(self, actual, expected):
    a = Assertions('control', expected)
    a.compare('expected', actual, expected, self.manifest)
    return a.report()

  def test_void_does_not_accept_absence_null_zero_or_missing(self):
    for wrong in ('ABSENT', None, 0, False, [], MISSING):
      self.assertGreater(self.match(wrong, {'$void': 'unavailable'})['failed'], 0)
    self.assertEqual(self.match('VOID', {'$void': 'unavailable'})['failed'], 0)

  def test_absence_does_not_accept_unknown(self):
    for wrong in ('VOID', None, 0, False, [], MISSING):
      self.assertGreater(self.match(wrong, {'$absent': True})['failed'], 0)
    self.assertEqual(self.match('ABSENT', {'$absent': True})['failed'], 0)

  def test_location_requires_exact_revision_blob_and_multiplicity(self):
    expected = {'$locations': {'commit': 'C0', 'items': [['active/a.txt', 'slot-a', 1, 4]]}}
    correct = location(self.manifest, 'C0', ['active/a.txt', 'slot-a', 1, 4])
    self.assertEqual(self.match([correct], expected)['failed'], 0)
    for key in ('revision', 'blob', 'repository', 'path', 'structural_locator', 'lines'):
      wrong = copy.deepcopy(correct)
      wrong[key] = 'incorrect-but-present'
      self.assertGreater(self.match([wrong], expected)['failed'], 0)
    self.assertGreater(self.match([correct, correct], expected)['failed'], 0)

  def test_bags_preserve_duplicate_occurrences(self):
    self.assertGreater(self.match(['R-A'], {'$bag': ['R-A', 'R-A']})['failed'], 0)
    self.assertEqual(self.match(['R-A', 'R-B'], {'$bag': ['R-B', 'R-A']})['failed'], 0)

  def test_signed_integer_and_boolean_are_distinct(self):
    self.assertGreater(self.match(False, 0)['failed'], 0)
    self.assertGreater(self.match(0, -1)['failed'], 0)
    self.assertEqual(self.match(-1, -1)['failed'], 0)

  def test_raw_basis_does_not_select_convenient_allowed_pair(self):
    exp = {'$delta_choice': 'C01', 'allowed_pairs': [[0, 0], [1, 1]]}
    self.assertEqual(self.match([0, 0], exp)['failed'], 0)
    self.assertGreater(self.match([1, 1], exp)['failed'], 0)

  def test_nested_tags_are_checked(self):
    exp = [{'parent': 'C0', 'before': {'$void': 'missing'}, 'after': 1}]
    self.assertEqual(self.match([{'parent': 'C0', 'before': 'VOID', 'after': 1}], exp)['failed'], 0)
    self.assertGreater(self.match([{'parent': 'C0', 'before': 0, 'after': 1}], exp)['failed'], 0)

  def test_unmapped_constraints_block_acceptance(self):
    report = self.match(UNMAPPED, 'REASSIGN')
    self.assertTrue(report['unasserted_fields'])
    self.assertNotEqual(report['status'], 'PASS')

  def test_pinned_reference_is_equality_not_sha_shape(self):
    expected = {'$ref': 'input.C0.full_sha'}
    self.assertGreater(self.match('e' * 40, expected)['failed'], 0)
    self.assertEqual(self.match('a' * 40, expected)['failed'], 0)

  def test_repeat_normalization_retains_substantive_evidence(self):
    base = {'records': [{'parent_commit': 'a' * 40, 'authorization_status': 'VOID',
      'unresolved_fields': ['precedence_resolution'], 'observation_date': 'one'}]}
    repeat = copy.deepcopy(base)
    repeat['records'][0]['observation_date'] = 'two'
    self.assertEqual(substantive(base), substantive(repeat))
    for key in ('parent_commit', 'authorization_status', 'unresolved_fields'):
      changed = copy.deepcopy(repeat)
      changed['records'][0][key] = 'incorrect'
      self.assertNotEqual(substantive(base), substantive(changed))

  def test_semantic_unknown_does_not_become_empty_binding_delta(self):
    binding = {'semantic_reference': {'raw': 'VOID', 'canonical': 'VOID', 'extraction_status': 'UNAVAILABLE'}}
    record = {'previous_bindings': [binding], 'new_bindings': [binding], 'complete_binding_changes': 'VOID'}
    a = Assertions('unknown-control')
    o = Observation({'records': [record]}, self.manifest)
    assert_complete_changes(a, o, 'record', record)
    self.assertEqual(a.report()['failed'], 0)
    record['complete_binding_changes'] = {'added': [], 'removed': [], 'accounting': 'COMPLETE_BINDING_COLLECTIONS', 'includes_metadata': False}
    a = Assertions('invented-empty-control')
    assert_complete_changes(a, o, 'record', record)
    self.assertGreater(a.report()['failed'], 0)

  def test_recursive_full_history_constraints_link_to_actual_assertions(self):
    a = Assertions('G1-M06')
    a.compare('G1-F10.full_operations', ['REASSIGN', 'REASSIGN'], ['REASSIGN', 'REASSIGN'], self.manifest)
    inv = {'id': 'G1-M06', 'expected_full_history': {'G1-F10': ['REASSIGN', 'REASSIGN']}}
    register_relation_coverage(a, inv)
    report = a.report()
    self.assertEqual(report['failed'], 0)
    self.assertFalse(report['unasserted_fields'])
    self.assertEqual(report['constraint_coverage'][0]['status'], 'ASSERTED_PASS')


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--output', required=True)
  args = parser.parse_args()
  result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AssertionNegativeControls))
  save(Path(args.output), {'kind': 'HARNESS_ONLY_NEGATIVE_CONTROLS', 'implementation_invoked': False,
    'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
    'success': result.wasSuccessful(), 'not_implementation_acceptance': True})
  return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
  sys.exit(main())
