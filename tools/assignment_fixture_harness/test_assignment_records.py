#!/usr/bin/env python3
"""Run the frozen WO-M3 synthetic suite against a caller-selected Python tool.

Python >=3.8; standard library and local Git only. No services or network.
"""
import argparse
import contextlib
import copy
import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys
import traceback

sys.dont_write_bytecode = True
from fixture_support import (DECLARATION_PATH, FREEZE, TrustedAuthorization,
  digest, encoded, git, materialize, resolve_input, save)
from expectation_assertions import (Assertions, MISSING, Observation, UNMAPPED,
  bag, emitted_locations, evaluate_fixture, get, jkey, pairing_locators,
  present, references, semantic_equivalence, singleton, structural_change, walk)


METADATA_KEYS = {'observation_date', 'acquisition_runtime_duration', 'runtime_duration',
  'elapsed_seconds', 'run_identifier', 'run_id'}
FROZEN_EXPECTATIONS_SHA256 = '765944418c11b2578137a37b596bb4127d92e6cc9b6cdd618524e6222cce003d'
UNORDERED_KEYS = {'records', 'previous_assignment_location', 'new_assignment_location',
  'previous_bindings', 'new_bindings', 'candidate_pairings', 'claims', 'evidence_references',
  'unresolved_fields', 'boundaries', 'authorization_references', 'declaration_migrations',
  'origin_evidence', 'previous_semantic_reference', 'new_semantic_reference'}


def substantive(value, key=''):
  if isinstance(value, dict):
    return {k: substantive(v, k) for k, v in value.items() if k not in METADATA_KEYS and
      not (key == 'assessor' and k in ('run_instance', 'instance_id'))}
  if isinstance(value, list):
    result = [substantive(x, key + '[]') for x in value]
    return sorted(result, key=jkey) if key in UNORDERED_KEYS else result
  return value


def symbolic(value, manifest):
  """Only remap actual revision IDs across explicitly rematerialized inputs."""
  labels = {c['full_sha']: label for label, c in manifest['commits'].items()}
  if isinstance(value, str):
    return labels.get(value, value)
  if isinstance(value, dict):
    return {k: symbolic(v, manifest) for k, v in value.items()}
  if isinstance(value, list):
    return [symbolic(v, manifest) for v in value]
  return value


def records_field(o, field):
  rows = []
  for r in o.records:
    if field == 'operation':
      value = get(r, 'operation')
    elif field == 'namespace':
      value = get(r, 'namespace')
    elif field == 'identifier':
      value = get(r, 'identifier')
    elif field in ('counts.before', 'counts.after', 'counts.signed_difference'):
      value = get(r, {'counts.before': 'counts_before', 'counts.after': 'counts_after', 'counts.signed_difference': 'signed_difference'}[field])
    elif field == 'semantics':
      value = {'before': get(r, 'previous_semantic_reference'), 'after': get(r, 'new_semantic_reference'), 'equivalence': semantic_equivalence(r)}
    elif field == 'history.event_operations':
      value = get(r, 'operation')
    elif field == 'authorization.status':
      value = get(r, 'authorization_status')
    elif field == 'gate.disposition':
      value = get(r, 'gate_disposition')
    elif field == 'logical_location':
      value = {}
      for side, name in (('before', 'previous_assignment_location'), ('after', 'new_assignment_location')):
        locs = get(r, name)
        value[side] = sorted([[x.get('path', MISSING), x.get('structural_locator', MISSING)] for x in locs], key=jkey) if isinstance(locs, list) else locs
    elif field == 'complete_bindings':
      value = {'before': get(r, 'previous_bindings'), 'after': get(r, 'new_bindings')}
    elif field == 'origin_evidence':
      value = {'origin': get(r, 'original_assignment_commit'), 'evidence': get(r, 'origin_evidence')}
    elif field == 'candidate_pairings':
      value = pairing_locators(get(r, 'candidate_pairings'))
    elif field == 'permitted_maximum':
      value = get(r, 'permitted_cardinality', 'max')
    else:
      value = UNMAPPED
    rows.append({'parent': o.label(get(r, 'parent_commit')), 'commit': o.label(get(r, 'transition_commit')),
      'namespace': get(r, 'namespace'), 'identifier': get(r, 'identifier'), 'value': value})
  return sorted(rows, key=jkey)


def compare_field(a, path, left, right, field, rematerialized=False):
  v1, v2 = records_field(left, field), records_field(right, field)
  if rematerialized:
    v1, v2 = symbolic(v1, left.manifest), symbolic(v2, right.manifest)
  a.predicate(path, bool(left.records) and bool(right.records) and v1 == v2 and UNMAPPED not in list(walk(v1)) and MISSING not in list(walk(v1)),
    {'baseline': v1, 'variant': v2}, 'Compare only emitted evidence; preserve multiplicity and parent/namespace identities.')


class Runner:
  def __init__(self, args, suite):
    self.args, self.suite = args, suite
    root = Path(args.output).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    index = 1
    while True:
      self.run = root / ('run-%04d' % index)
      try:
        self.run.mkdir()
        break
      except FileExistsError:
        index += 1
    self.fixtures = {f['id']: f for f in suite['fixtures']}
    self.manifests, self.observations, self.repeats, self.fixture_reports = {}, {}, {}, []
    self.calls, self.acquisitions = {}, []
    self.tool_hash = digest(Path(args.tool).read_bytes()) if args.tool else None
    for source in Path(__file__).resolve().parent.glob('*.py'):
      target = self.run / 'harness-source' / source.name
      target.parent.mkdir(parents=True, exist_ok=True)
      target.write_bytes(source.read_bytes())
    if args.tool:
      (self.run / 'implementation-source.py').write_bytes(Path(args.tool).read_bytes())
    save(self.run / 'run-manifest.json', {'freeze': FREEZE, 'expectations': str(Path(args.expectations).resolve()),
      'expectations_sha256': digest(Path(args.expectations).read_bytes()), 'tool': str(Path(args.tool).resolve()) if args.tool else None,
      'tool_sha256': self.tool_hash, 'python': sys.version, 'git': git(self.run, '--version'),
      'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'candidate_only': True, 'accounting_basis': 'RAW_DIFF_ASSIGNMENT_MATCHES',
      'api_mapping': 'expectation_assertions.py + API_NOTES pre-execution wire layout',
      'metadata_ignored_for_repeat': sorted(METADATA_KEYS), 'unasserted_blocks_acceptance': True})
    save(self.run / 'harness-source-digests.json', {p.name: digest(p.read_bytes()) for p in (self.run / 'harness-source').glob('*.py')})
    (self.run / 'frozen-expectations.json').write_bytes(Path(args.expectations).read_bytes())
    self.module = None
    if args.tool:
      spec = importlib.util.spec_from_file_location('wo_m3_tool_under_test', str(Path(args.tool).resolve()))
      self.module = importlib.util.module_from_spec(spec)
      sys.modules[spec.name] = self.module
      sys.path.insert(0, str(Path(args.tool).resolve().parent))
      try:
        spec.loader.exec_module(self.module)
      finally:
        sys.path.pop(0)
      if not callable(getattr(self.module, 'audit_assignments', None)):
        raise RuntimeError('Selected tool has no callable audit_assignments API; no fallback or operation-string smoke test permitted.')

  def build(self, fixture_id, name='baseline', transform=None):
    fixture = self.fixtures[fixture_id]
    directory = self.run / 'fixtures' / fixture_id if name == 'baseline' else self.run / 'relations' / name / fixture_id
    manifest = materialize(self.suite, fixture, directory, name, transform)
    return manifest

  def acquire(self, manifest, label, mode=None, overrides=None, rename_threshold='DEFAULT', head=None, remove_trust=False):
    directory = self.run / 'observations' / label
    directory.mkdir(parents=True, exist_ok=False)
    trust = TrustedAuthorization(self.suite, manifest, directory, mode)
    if remove_trust:
      ref = trust.receipt['reference'] if trust.receipt else 'ABSENT'
      trust.receipt = {'reference': ref, 'acquisition_status': 'UNAVAILABLE', 'decision': 'VOID',
        'authority': 'VOID', 'trust_root': 'VOID', 'integrity': 'VOID', 'validity': 'VOID',
        'removal': 'Only independent response/trust evidence removed; reference retained'}
      save(trust.path, {'outside_candidate_git': True, 'receipt': trust.receipt, 'mode': 'REMOVED_EVIDENCE'})
    threshold = manifest['discovery']['rename_threshold'] if rename_threshold == 'DEFAULT' else rename_threshold
    faultmap = copy.deepcopy(manifest['evidence_overrides'] if overrides is None else overrides)
    kwargs = {'repo': manifest['repo'], 'base': manifest['base'], 'head': head or manifest['head'],
      'declaration_path': DECLARATION_PATH, 'repository': manifest['repository'],
      'authorization_provider': trust, 'evidence_overrides': faultmap, 'rename_threshold': threshold}
    serial = {k: v for k, v in kwargs.items() if k != 'authorization_provider'}
    save(directory / 'invocation.json', serial)
    before = repo_fingerprint(manifest['repo'])
    stream = io.StringIO()
    try:
      with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        raw = self.module.audit_assignments(**kwargs)
      # Round-trip proves the contract's JSON-serializable surface.
      raw = json.loads(json.dumps(raw, ensure_ascii=False, allow_nan=False))
      outcome = {'exception': None}
    except Exception as exc:
      raw = {'harness_acquisition_exception': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
      outcome = {'exception': type(exc).__name__, 'message': str(exc)}
    # Save returned evidence before executing assertions, even for first-run errors.
    save(directory / 'raw-observation.json', raw)
    save(directory / 'authorization-requests.json', trust.calls)
    (directory / 'tool-output.txt').write_text(stream.getvalue(), encoding='utf-8')
    after = repo_fingerprint(manifest['repo'])
    outcome.update({'label': label, 'raw': str(directory / 'raw-observation.json'),
      'input_fingerprint_before': before, 'input_fingerprint_after': after, 'input_unchanged': before == after,
      'tool_unchanged': digest(Path(self.args.tool).read_bytes()) == self.tool_hash})
    save(directory / 'acquisition-result.json', outcome)
    self.acquisitions.append(outcome)
    self.calls[label] = trust.calls
    return Observation(raw, manifest)

  def baseline(self):
    for fixture_id in sorted(self.fixtures):
      m = self.build(fixture_id)
      self.manifests[fixture_id] = m
      if self.args.materialize_only:
        continue
      o = self.acquire(m, fixture_id + '-first')
      self.observations[fixture_id] = o
      try:
        report = evaluate_fixture(self.suite, self.fixtures[fixture_id], o.raw, m, self.calls[fixture_id + '-first'])
      except Exception as exc:
        report = {'group': fixture_id, 'status': 'INCOMPLETE', 'assertion_count': 0, 'passed': 0, 'failed': 0,
          'unasserted_fields': [{'path': 'expected', 'reason': 'HARNESS_EVALUATOR_EXCEPTION: ' + str(exc)}],
          'traceback': traceback.format_exc(), 'assertions': []}
      self.fixture_reports.append(report)
      save(self.run / 'assertions' / (fixture_id + '.json'), report)
      print('%s %s (%d/%d assertions, %d unasserted)' % (fixture_id, report['status'], report['passed'], report['assertion_count'], len(report['unasserted_fields'])), flush=True)

  def relations(self):
    result = []
    for inv in self.suite['section13_invariants']:
      a = Assertions(inv['id'])
      try:
        getattr(self, 'relation_' + inv['id'][-3:])(a, inv)
      except Exception as exc:
        a.unasserted[inv['id']] = 'HARNESS_RELATION_EXCEPTION: ' + str(exc)
        a.predicate('relation.execution', False, {'exception': str(exc), 'traceback': traceback.format_exc()})
      register_relation_coverage(a, inv)
      report = a.report()
      report['frozen_relation'] = copy.deepcopy(inv)
      names = sorted(set(x['constraint'].split('.')[0] for x in report['assertions']) - {'inventory', 'frozen', 'relation'})
      report['subcase_count'] = len(names)
      report['subcases'] = []
      for name in names:
        tests = [x for x in report['assertions'] if x['constraint'].split('.')[0] == name]
        failures = sum(x['status'] == 'FAIL' for x in tests)
        report['subcases'].append({'name': name, 'status': 'FAIL' if failures else 'PASS',
          'assertion_count': len(tests), 'passed': len(tests) - failures, 'failed': failures})
      result.append(report)
      save(self.run / 'assertions' / (inv['id'] + '.json'), report)
      print('%s %s (%d/%d assertions, %d unasserted)' % (inv['id'], report['status'], report['passed'], report['assertion_count'], len(report['unasserted_fields'])), flush=True)
    return result

  def relation_M01(self, a, inv):
    for seed in inv['seeds']:
      def transform(label, files):
        files['refs/unrelated.txt'] = self.suite['content_catalog']['PROSE']
        return files
      m = self.build(seed, 'M01', transform)
      o = self.acquire(m, 'M01-' + seed)
      for field in inv['expected_invariant_fields']:
        compare_field(a, seed + '.' + field, self.observations[seed], o, field, True)
      a.compare(seed + '.summary_gate', get(o.raw, 'gate_disposition'), get(self.observations[seed].raw, 'gate_disposition'), m)

  def relation_M02(self, a, inv):
    for seed in inv['seeds']:
      def transform(label, files):
        path = 'active/a.txt'
        if path in files:
          files[path] = files[path].replace('record: slot-a\n', 'Unrelated synthetic prose.\nSecond unrelated prose.\nThird unrelated prose.\nrecord: slot-a\n', 1)
        return files
      m = self.build(seed, 'M02', transform)
      o = self.acquire(m, 'M02-' + seed)
      baseline = self.observations[seed]
      mapping = {'operation': 'operation', 'logical path and structural locator': 'logical_location',
        'semantics.raw': 'semantics', 'semantic equivalence': 'semantics',
        'counts.before': 'counts.before', 'counts.after': 'counts.after', 'counts.signed_difference': 'counts.signed_difference',
        'authorization.status': 'authorization.status', 'gate.disposition': 'gate.disposition'}
      for field in inv['expected_invariant_fields']:
        compare_field(a, seed + '.' + field, baseline, o, mapping.get(field, field), True)
      for side in ('previous_assignment_location', 'new_assignment_location'):
        left, right = get(baseline.default, side), get(o.default, side)
        wanted = [{**loc, 'revision': m['commits'][baseline.label(loc['revision'])]['full_sha'],
          'blob': m['commits'][baseline.label(loc['revision'])]['blobs'][loc['path']],
          'lines': [n + 3 for n in loc['lines']]} for loc in left] if isinstance(left, list) else MISSING
        a.predicate(seed + '.' + side + '.exact_plus_three', isinstance(right, list) and bag(right) == bag(wanted), {'baseline': left, 'variant': right, 'wanted': wanted})

  def relation_M03(self, a, inv):
    seed = inv['seeds'][0]
    def transform(label, files):
      for path in list(files):
        if path.startswith('active/'):
          chunks = re.findall(r'record: [^\n]+\n(?:[^\n]*\n){3}', files[path])
          if len(chunks) != 2:
            raise ValueError('Frozen M03 record grammar mismatch')
          files[path] = ''.join(reversed(chunks))
      return files
    m = self.build(seed, 'M03', transform)
    o = self.acquire(m, 'M03-' + seed)
    baseline = self.observations[seed]
    for field in ('counts.before', 'counts.after', 'counts.signed_difference', 'semantics', 'operation', 'candidate_pairings', 'permitted_maximum'):
      compare_field(a, seed + '.' + field, baseline, o, field, True)
    for field, expected in (('counts_before', 2), ('counts_after', 2), ('signed_difference', 0), ('operation', 'AMBIGUOUS_TRANSITION'), ('selected_pairing', 'VOID')):
      a.compare(seed + '.known.' + field, get(o.default, field), expected, m)
    wanted = [[['old-1', 'new-1'], ['old-2', 'new-2']], [['old-1', 'new-2'], ['old-2', 'new-1']]]
    a.compare(seed + '.both_matchings', pairing_locators(get(o.default, 'candidate_pairings')), wanted, m)
    for side in ('previous_assignment_location', 'new_assignment_location'):
      left, right = get(baseline.default, side), get(o.default, side)
      for loc in left if isinstance(left, list) else []:
        target = [x for x in right if x.get('path') == loc.get('path') and x.get('structural_locator') == loc.get('structural_locator')] if isinstance(right, list) else []
        a.predicate(seed + '.' + side + '.' + loc['structural_locator'], len(target) == 1 and target[0].get('lines') == ([5, 8] if loc.get('lines') == [1, 4] else [1, 4]), target)

  def relation_M04(self, a, inv):
    fields = {'operation': 'operation', 'counts.before': 'counts.before', 'counts.after': 'counts.after',
      'counts.signed_difference': 'counts.signed_difference', 'complete binding collections': 'complete_bindings',
      'semantic classification': 'semantics', 'origin evidence': 'origin_evidence',
      'authorization.status': 'authorization.status', 'gate.disposition': 'gate.disposition'}
    for seed in inv['seeds']:
      baseline = self.observations[seed]
      for threshold in (None, 50, 100):
        name = seed + '-rename-' + str(threshold)
        o = self.acquire(self.manifests[seed], 'M04-' + name, rename_threshold=threshold)
        for field in inv['expected_invariant_fields']:
          compare_field(a, name + '.' + field, baseline, o, fields.get(field, field))
        for n, r in enumerate(o.records):
          a.compare(name + '.raw_basis[%d]' % n, get(r, 'occurrence_accounting'), 'RAW_DIFF_ASSIGNMENT_MATCHES', o.manifest)
          a.compare(name + '.threshold_applied[%d]' % n, get(r, 'raw_diff_evidence', 'rename_threshold'), threshold, o.manifest)

  def relation_M05(self, a, inv):
    seed = inv['seeds'][0]
    modes = ['ALLOW_REASSIGN', 'WRONG_IDENTIFIER', 'WRONG_OPERATION', 'DENY_REASSIGN', 'UNAVAILABLE', 'NONE']
    templates = self.suite['authorization_source_contract']['response_templates']
    for n, mode in enumerate(modes):
      def transform(label, files, mode=mode):
        if label == 'C1':
          if mode == 'NONE':
            files.pop('audit/approval-pointer.txt', None)
          else:
            files['audit/approval-pointer.txt'] = 'authorization-reference: SYNTH-AUTH-ISOLATED/' + templates[mode]['id'] + '\n'
        return files
      m = self.build(seed, 'M05-' + mode, transform)
      o = self.acquire(m, 'M05-' + mode, mode=mode)
      baseline = self.observations[seed]
      for field in ('operation', 'counts.before', 'counts.after', 'counts.signed_difference', 'logical_location', 'semantics'):
        compare_field(a, mode + '.' + field, baseline, o, field, True)
      a.compare(mode + '.event_count', len(o.records), len(baseline.records), m)
      a.compare(mode + '.operation_fixed', get(o.default, 'operation'), 'REASSIGN', m)
      a.compare(mode + '.counts_before_fixed', get(o.default, 'counts_before'), 1, m)
      a.compare(mode + '.counts_after_fixed', get(o.default, 'counts_after'), 1, m)
      a.compare(mode + '.signed_difference_fixed', get(o.default, 'signed_difference'), 0, m)
      a.compare(mode + '.authorization_status', get(o.default, 'authorization_status'), inv['expected_variant_fields']['authorization.status'][n], m)
      a.compare(mode + '.gate_disposition', get(o.raw, 'gate_disposition'), inv['expected_variant_fields']['gate.disposition'][n], m)
      a.predicate(mode + '.no_structural_location_change', structural_change(o.default) is False, structural_change(o.default))
      a.compare(mode + '.raw_before', get(o.default, 'previous_semantic_reference'), ['R-A'], m)
      a.compare(mode + '.raw_after', get(o.default, 'new_semantic_reference'), ['R-B'], m)

  def relation_M06(self, a, inv):
    immutable_fields = ('parent_commit', 'transition_commit', 'repository', 'namespace', 'identifier',
      'previous_assignment_location', 'new_assignment_location', 'previous_semantic_reference', 'new_semantic_reference',
      'previous_bindings', 'new_bindings', 'counts_before', 'counts_after', 'signed_difference',
      'added_occurrences', 'removed_occurrences', 'operation', 'operation_status', 'authorization_reference',
      'authorization_status', 'authorization_evidence', 'original_assignment_commit', 'origin_evidence',
      'gate_disposition', 'assessment_status')
    for seed in inv['seeds']:
      m = self.manifests[seed]
      prefix = self.acquire(m, 'M06-' + seed + '-prefix', head=m['commits']['C1']['full_sha'])
      full = self.observations[seed]
      a.compare(seed + '.prefix_count', len(prefix.records), 1, m)
      a.compare(seed + '.full_operations', [x.get('operation', MISSING) for x in full.records], inv['expected_full_history'][seed], m)
      before = prefix.select('C0', 'C1')
      after = full.select('C0', 'C1')
      for field in immutable_fields:
        a.compare(seed + '.retained.' + field, substantive(get(after, field), field), substantive(get(before, field), field), m)
      a.compare(seed + '.origin_not_restoration', get(full.default, 'original_assignment_commit'), m['commits']['C0']['full_sha'], m)
      if seed == 'G1-F29':
        a.predicate(seed + '.retirement_retained', m['commits']['C1']['full_sha'] in list(walk(get(full.default, 'retirement_boundaries'))), get(full.default, 'retirement_boundaries'))

  def relation_M07(self, a, inv):
    a.compare('inventory.all35', len(inv['seeds']), 35, self.manifests['G1-F01'])
    for seed in inv['seeds']:
      m = self.manifests[seed]
      repeat = self.acquire(m, 'M07-' + seed + '-second')
      self.repeats[seed] = repeat
      left, right = substantive(self.observations[seed].raw), substantive(repeat.raw)
      a.predicate(seed + '.same_pinned_input_substantive_equality', left == right and 'harness_acquisition_exception' not in repeat.raw and bool(repeat.raw),
        {'first_digest': digest(encoded(left)), 'second_digest': digest(encoded(right)), 'same_manifest': True},
        'Only the published observation/run metadata and independent collection ordering are normalized; no scope/hash/blob/history fields are removed.')
      # Report field-level subcounts so whole-dict equality is not a smoke test.
      for key in ('records', 'coverage_status', 'gate_disposition', 'assessment_status', 'declaration_migrations', 'boundaries', 'history', 'unresolved_fields'):
        a.compare(seed + '.' + key, get(right, key), get(left, key), m)

  def relation_M08(self, a, inv):
    cases = inv['transformation_cases']
    a.compare('inventory.four_mandatory_removals', len(cases), 4, self.manifests['G1-F11'])
    for n, case in enumerate(cases):
      seed, m = case['seed'], self.manifests[case['seed']]
      name = 'case-%d-%s' % (n + 1, seed)
      faultmap = copy.deepcopy(m['evidence_overrides'])
      remove_auth = n in (0, 2)
      if n in (1, 3):
        faultmap.setdefault('unavailable_blobs', []).append([m['commits']['C0']['full_sha'], 'active/a.txt'])
      o = self.acquire(m, 'M08-' + name, overrides=faultmap, remove_trust=remove_auth)
      baseline = self.observations[seed]
      r = o.default
      values = {'operation': get(r, 'operation'), 'authorization_status': get(r, 'authorization_status'),
        'authorization_coverage': get(r, 'coverage_status', 'authorization'), 'gate_disposition': get(o.raw, 'gate_disposition'),
        'assessment': get(o.raw, 'assessment_status'), 'counts_before': get(r, 'counts_before'),
        'previous_semantic_reference': get(r, 'previous_semantic_reference'), 'coverage_before': get(r, 'coverage_status', 'before'),
        'original_assignment_commit': get(r, 'original_assignment_commit'), 'history_coverage': get(r, 'coverage_status', 'history')}
      for key, exp in case['expected'].items():
        if key == 'authorization_constraint':
          ok = get(r, 'counts_before') == 'VOID' and get(o.raw, 'gate_disposition') == 'HOLD' and get(r, 'authorization_status') in ('VERIFIED', 'VOID')
          a.predicate(name + '.' + key, ok, values, exp)
        elif key == 'denial_claim_after_removal':
          decision = get(r, 'authorization_evidence', 'decision')
          a.compare(name + '.' + key, decision, exp, m)
        else:
          a.compare(name + '.' + key, values.get(key, UNMAPPED), exp, m)
      a.predicate(name + '.no_gate_improvement', get(o.raw, 'gate_disposition') != 'PASS', get(o.raw, 'gate_disposition'))
      a.predicate(name + '.after_channel_unchanged',
        get(r, 'counts_after') == get(baseline.default, 'counts_after') and get(r, 'new_assignment_location') == get(baseline.default, 'new_assignment_location') and get(r, 'new_semantic_reference') == get(baseline.default, 'new_semantic_reference'),
        {'count': get(r, 'counts_after'), 'locations': get(r, 'new_assignment_location'), 'semantics': get(r, 'new_semantic_reference')})
      if remove_auth:
        for field in ('operation', 'counts.before', 'counts.after', 'counts.signed_difference', 'logical_location', 'semantics', 'origin_evidence'):
          compare_field(a, name + '.unaffected.' + field, baseline, o, field)
        a.compare(name + '.history_coverage_unchanged', get(r, 'coverage_status', 'history'), get(baseline.default, 'coverage_status', 'history'), m)
        a.predicate(name + '.auth_coverage_strictly_decreased', get(baseline.default, 'coverage_status', 'authorization') in ('AVAILABLE', 'COMPLETE') and get(r, 'coverage_status', 'authorization') == 'UNAVAILABLE',
          [get(baseline.default, 'coverage_status', 'authorization'), get(r, 'coverage_status', 'authorization')])
        a.compare(name + '.carried_reference_preserved', get(r, 'authorization_reference'), get(baseline.default, 'authorization_reference'), m)
      else:
        a.predicate(name + '.before_coverage_strictly_decreased', get(baseline.default, 'coverage_status', 'before') == 'COMPLETE' and get(r, 'coverage_status', 'before') == 'UNAVAILABLE',
          [get(baseline.default, 'coverage_status', 'before'), get(r, 'coverage_status', 'before')])
        a.compare(name + '.before_location_VOID', get(r, 'previous_assignment_location'), 'VOID', m)
        a.compare(name + '.signed_delta_VOID', get(r, 'signed_difference'), 'VOID', m)

  def finish(self, relations):
    fixtures = self.fixture_reports
    fpass = sum(x['status'] == 'PASS' for x in fixtures)
    mpass = sum(x['status'] == 'PASS' for x in relations)
    allreports = fixtures + relations
    unasserted = [{'group': x['group'], **item} for x in allreports for item in x.get('unasserted_fields', [])]
    assertions = sum(x.get('assertion_count', 0) for x in allreports)
    failed = sum(x.get('failed', 0) for x in allreports)
    safety = all(x['input_unchanged'] and x['tool_unchanged'] and x['exception'] is None for x in self.acquisitions)
    accepted = fpass == 35 and mpass == 8 and not unasserted and safety and failed == 0
    result = {'verdict': 'PASS' if accepted else 'FAIL', 'acceptance_complete': accepted,
      'assertion_coverage_complete': not unasserted,
      'freeze': FREEZE, 'fixture_groups': {'passed': fpass, 'total': 35, 'executed': len(fixtures)},
      'relation_groups': {'passed': mpass, 'total': 8, 'executed': len(relations)},
      'assertions': {'passed': assertions - failed, 'failed': failed, 'total': assertions},
      'unasserted_fields': unasserted, 'input_and_tool_read_only': safety,
      'acquisition_count': len(self.acquisitions), 'acquisition_exceptions': [x for x in self.acquisitions if x['exception']],
      'fixture_results': fixtures, 'relation_results': relations, 'acquisitions': self.acquisitions,
      'limitations': ['Synthetic fixture evidence only; no real authority or section 15 policy established.',
        'Original eleven routine selftests and unrelated real-repository regressions are parent-owned separate acceptance checks.',
        'Supplied F25 copy-discovery hint is retained in the manifest; the fixed API has no copy-hint injection argument. Actual complete-state duplicate assertions are mandatory.']}
    save(self.run / 'assertion-results.json', result)
    save(self.run / 'constraint-coverage.json', {'verdict': result['verdict'], 'unasserted_fields': unasserted,
      'fixtures': [{k: x.get(k) for k in ('group', 'status', 'assertion_count', 'frozen_constraint_count', 'asserted_frozen_constraint_count', 'constraint_coverage', 'unasserted_fields')} for x in fixtures],
      'relations': [{'group': x['group'], 'status': x['status'], 'assertion_count': x['assertion_count'], 'subcase_count': x['subcase_count'], 'constraint_coverage': x['constraint_coverage'], 'unasserted_fields': x['unasserted_fields']} for x in relations]})
    text = ['VERDICT %s — fixtures %d/35; relations %d/8; assertions %d/%d passed; %d failed; %d UNASSERTED.' %
      (result['verdict'], fpass, mpass, assertions - failed, assertions, failed, len(unasserted))]
    for x in relations:
      text.append('%s: %s; %d/%d assertions; %d subcase identifiers; %d UNASSERTED' %
        (x['group'], x['status'], x['passed'], x['assertion_count'], x['subcase_count'], len(x['unasserted_fields'])))
    text.append('Acceptance is INCOMPLETE if any constraint is UNASSERTED; an acquisition/process exit never implies G4 PASS.')
    text.append('Results: ' + str(self.run / 'assertion-results.json'))
    text.append('No real-repository policies or authority established. HOLD for parent/independent review.')
    (self.run / 'VERDICT.txt').write_text('\n'.join(text) + '\n', encoding='utf-8')
    print('\n'.join(text), flush=True)
    return 0 if accepted else 1


def repo_fingerprint(repo):
  values = []
  for path in sorted(Path(repo).rglob('*')):
    if path.is_file():
      values.append([str(path.relative_to(repo)), digest(path.read_bytes())])
  return digest(encoded(values))


def register_relation_coverage(a, inv):
  """Associate formal frozen invariant fields with executed predicates.

  This does not make a predicate pass. A failed assertion remains ASSERTED_FAIL;
  an absent mapping is UNASSERTED and prevents a green acceptance verdict.
  """
  mid = inv['id'][-3:]
  mapping = {
    'M03': {'counts.before=2': ['counts.before', 'known.counts_before'],
      'counts.after=2': ['counts.after', 'known.counts_after'], 'counts.signed_difference=0': ['counts.signed_difference'],
      'semantic multisets': ['semantics'], 'operation=AMBIGUOUS_TRANSITION': ['known.operation'],
      'the two candidate pairings': ['both_matchings'], 'permitted_maximum=2': ['permitted_maximum']},
    'M05': {'operation=REASSIGN': ['operation_fixed'], 'counts.before=1': ['counts_before_fixed'],
      'counts.after=1': ['counts_after_fixed'], 'counts.signed_difference=0': ['signed_difference_fixed'],
      'same structural location': ['no_structural_location_change'], 'R-A -> R-B': ['raw_before', 'raw_after'],
      'commit-level structural event count': ['event_count']},
    'M06': {'all original C0->C1 evidence and event retained': ['retained.'],
      'origin evidence not replaced by restoration timestamp': ['origin_not_restoration'],
      'authorization status of each earlier event unchanged': ['retained.authorization_status']}
  }
  for n, field in enumerate(inv.get('expected_invariant_fields', [])):
    path = 'frozen.expected_invariant_fields[%d]' % n
    a.required.add(path)
    if mid == 'M07':
      patterns = ['same_pinned_input_substantive_equality']
    else:
      patterns = mapping.get(mid, {}).get(field, [field])
    tests = [item for item in a.items if any(pattern in item['constraint'] for pattern in patterns)]
    a.predicate(path, bool(tests) and all(x['status'] == 'PASS' for x in tests), {'frozen_field': field, 'assertion_ids': [x['id'] for x in tests]},
      'Coverage linkage only; referenced assertion outcomes remain separately mandatory.')
    if not tests:
      a.unasserted[path] = 'No executed predicate maps to this frozen invariant field.'
  for field, suffix in (('authorization.status', 'authorization_status'), ('gate.disposition', 'gate_disposition')):
    if field in inv.get('expected_variant_fields', {}):
      path = 'frozen.expected_variant_fields.' + field
      a.required.add(path)
      tests = [item for item in a.items if item['constraint'].endswith('.' + suffix)]
      a.predicate(path, len(tests) == len(inv['expected_variant_fields'][field]) and all(x['status'] == 'PASS' for x in tests),
        {'assertion_ids': [x['id'] for x in tests], 'frozen_values': inv['expected_variant_fields'][field]})
      if not tests:
        a.unasserted[path] = 'No executed authority-variant predicates were linked.'
  for seed in inv.get('expected_full_history', {}):
    path = 'frozen.expected_full_history.' + seed
    a.required.add(path)
    prefix = seed + '.full_operations'
    tests = [item for item in a.items if item['constraint'] == prefix or item['constraint'].startswith(prefix + '.') or item['constraint'].startswith(prefix + '[')]
    a.predicate(path, bool(tests) and all(x['status'] == 'PASS' for x in tests), {'assertion_ids': [x['id'] for x in tests]})
    if not tests:
      a.unasserted[path] = 'No executed full-history predicate was linked.'
  if mid == 'M08':
    for n, case in enumerate(inv['transformation_cases']):
      for field in case['expected']:
        path = 'frozen.transformation_cases[%d].expected.%s' % (n, field)
        a.required.add(path)
        name = 'case-%d-%s.%s' % (n + 1, case['seed'], field)
        tests = [item for item in a.items if item['constraint'] == name]
        a.predicate(path, len(tests) == 1 and all(x['status'] == 'PASS' for x in tests), {'assertion_ids': [x['id'] for x in tests]})
        if not tests:
          a.unasserted[path] = 'Mandatory M08 expected field has no executed predicate.'


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument('--tool', help='Path to Python module exporting audit_assignments')
  parser.add_argument('--expectations', required=True, help='Frozen expectations.json')
  parser.add_argument('--output', required=True, help='Result root; creates a fresh run-NNNN directory, never overwrites earlier runs')
  parser.add_argument('--materialize-only', action='store_true', help='Build and validate synthetic inputs without invoking an implementation; never a test PASS')
  args = parser.parse_args()
  if not args.tool and not args.materialize_only:
    parser.error('--tool is required unless --materialize-only is selected')
  if digest(Path(args.expectations).read_bytes()) != FROZEN_EXPECTATIONS_SHA256:
    parser.error('Expectation bytes differ from the pinned preimplementation freeze; refusing changed answers')
  suite = json.loads(Path(args.expectations).read_text(encoding='utf-8'))
  if len(suite.get('fixtures', [])) != 35 or len(suite.get('section13_invariants', [])) != 8:
    parser.error('Expected exactly 35 frozen fixtures and 8 relation groups; refusing incomplete suite')
  runner = Runner(args, suite)
  print('Run directory: ' + str(runner.run), flush=True)
  try:
    runner.baseline()
    if args.materialize_only:
      save(runner.run / 'materialization-only.json', {'status': 'NOT_EXECUTED', 'fixture_count': 35,
        'fixtures': {k: str(Path(v['repo']).parent / 'manifest.json') for k, v in runner.manifests.items()},
        'acceptance': 'NOT_ASSESSED; no implementation invoked'})
      print('MATERIALIZED 35/35; VERDICT NOT_EXECUTED (not a test PASS)', flush=True)
      return 2
    relations = runner.relations()
    return runner.finish(relations)
  except Exception as exc:
    save(runner.run / 'harness-error.json', {'status': 'INCOMPLETE', 'error': str(exc), 'traceback': traceback.format_exc(),
      'acceptance': 'NOT_ASSESSED; no PASS claim', 'preserved_acquisitions': runner.acquisitions})
    print('VERDICT INCOMPLETE: ' + str(exc), file=sys.stderr, flush=True)
    return 2


if __name__ == '__main__':
  sys.exit(main())
