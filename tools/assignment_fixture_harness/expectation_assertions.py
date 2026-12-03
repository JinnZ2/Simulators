"""Frozen expectation evaluator. Missing observed evidence is never manufactured.

All conceptual derivations below use emitted data only. Manifests supply the
independent expected hashes/content, never fill in an observed field.
"""
import collections
import copy
import json
import re
from fixture_support import DECLARATION_PATH, encoded, digest, location

MISSING = {'$harness_missing_observation': True}
UNMAPPED = {'$harness_unmapped_constraint': True}


def jkey(value):
  return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def bag(value):
  if not isinstance(value, list):
    return MISSING
  return sorted(jkey(x) for x in value)


def get(value, *keys):
  for key in keys:
    if not isinstance(value, dict) or key not in value:
      return MISSING
    value = value[key]
  return value


def present(value):
  return value != MISSING and value != UNMAPPED


def is_void(value):
  return value == 'VOID'


def is_absent(value):
  return value == 'ABSENT'


def leaves(value, path='expected'):
  if isinstance(value, dict) and not any(k.startswith('$') for k in value):
    for key, item in value.items():
      for p in leaves(item, path + '.' + key):
        yield p
  else:
    yield path


def walk(value):
  yield value
  if isinstance(value, dict):
    for item in value.values():
      for child in walk(item):
        yield child
  elif isinstance(value, list):
    for item in value:
      for child in walk(item):
        yield child


def emitted_locations(value):
  return [x for x in walk(value) if isinstance(x, dict) and
    all(k in x for k in ('repository', 'revision', 'path', 'blob', 'structural_locator', 'lines'))]


def references(value):
  """Find independently emitted immutable file references, including claim anchors."""
  return [x for x in walk(value) if isinstance(x, dict) and
    all(k in x for k in ('revision', 'path', 'blob'))]


def all_equal(values):
  return values[0] if values and all(x == values[0] for x in values) else MISSING


def singleton(value):
  return value[0] if isinstance(value, list) and len(value) == 1 else value


def semantic_equivalence(record):
  explicit = get(record, 'semantic_equivalence')
  if present(explicit):
    return explicit
  before = get(record, 'previous_semantic_reference')
  after = get(record, 'new_semantic_reference')
  if before == 'VOID' or after == 'VOID':
    return 'VOID'
  if not present(before) or not present(after):
    return MISSING
  # Literal equality only, as explicitly declared by the frozen synthetic rules.
  return 'SAME' if bag(before) == bag(after) and isinstance(before, list) and isinstance(after, list) else 'CHANGED'


def structural_change(record):
  before = get(record, 'previous_assignment_location')
  after = get(record, 'new_assignment_location')
  if not isinstance(before, list) or not isinstance(after, list):
    return MISSING
  keys = lambda xs: sorted((x.get('path'), x.get('structural_locator')) for x in xs)
  return keys(before) != keys(after)


class Assertions:
  def __init__(self, group, expected=None):
    self.group = group
    self.items = []
    self.required = set(leaves(expected)) if expected is not None else set()
    self.covered = set()
    self.unasserted = {}
    self.unresolved = []

  def add(self, path, passed, actual, expected, detail='', covered=True):
    item = {'id': '%s-A%05d' % (self.group, len(self.items) + 1), 'constraint': path,
      'status': 'PASS' if passed else 'FAIL', 'expected': expected, 'actual': actual, 'detail': detail}
    self.items.append(item)
    if covered:
      self.covered.add(path)
    return passed

  def predicate(self, path, passed, actual, detail='', expected=True):
    if actual == UNMAPPED:
      self.unasserted[path] = detail or 'No lossless field mapping/predicate is implemented.'
    return self.add(path, bool(passed), actual, expected, detail, covered=actual != UNMAPPED)

  def compare(self, path, actual, expected, manifest, mode='exact'):
    if actual == UNMAPPED:
      self.unasserted[path] = 'No lossless field mapping; acceptance incomplete.'
      return self.add(path, False, actual, expected, self.unasserted[path], covered=False)
    if isinstance(expected, dict) and '$unspecified' in expected:
      self.unresolved.append({'constraint': path, 'frozen_choice': expected['$unspecified']})
      # No exact value was frozen, but an emitted channel is still mandatory.
      return self.add(path, present(actual), actual, expected,
        'No exact equality imposed; bounded C01..C07 constraints are checked separately.')
    if isinstance(expected, dict) and '$void' in expected:
      return self.add(path, is_void(actual), actual, expected,
        'Requires explicit unknown; reason class is checked by channel coverage/unresolved evidence, not prose string identity.')
    if isinstance(expected, dict) and '$absent' in expected:
      return self.add(path, is_absent(actual), actual, expected, 'Known absence is not VOID, null, or a missing field.')
    if isinstance(expected, dict) and '$ref' in expected:
      ref = expected['$ref']
      if ref == 'this_fixture.repository':
        wanted = manifest['repository']
      else:
        match = re.fullmatch(r'input\.([^.]+)\.full_sha', ref)
        wanted = manifest['commits'][match.group(1)]['full_sha'] if match else UNMAPPED
      return self.add(path, actual == wanted, actual, wanted, 'Exact pinned input equality: ' + ref)
    if isinstance(expected, dict) and '$locations' in expected:
      spec = expected['$locations']
      wanted = [location(manifest, spec['commit'], item) for item in spec['items']]
      actual_core = [{k: x.get(k, MISSING) for k in ('repository', 'revision', 'path', 'blob', 'structural_locator', 'lines')}
        for x in actual] if isinstance(actual, list) else actual
      return self.add(path, bag(actual_core) == bag(wanted) and isinstance(actual_core, list), actual_core, wanted,
        'Exact unordered location collection, preserving multiplicity and actual full SHA/blob IDs.')
    if isinstance(expected, dict) and '$bag' in expected:
      return self.add(path, bag(actual) == bag(expected['$bag']) and isinstance(actual, list), actual, expected,
        'Exact multiplicity-preserving bag equality.')
    if isinstance(expected, dict) and '$one_of' in expected:
      return self.add(path, any(type(actual) == type(x) and actual == x for x in expected['$one_of']), actual, expected)
    if isinstance(expected, dict) and '$delta_choice' in expected:
      # C01 was settled before execution: only RAW_DIFF_ASSIGNMENT_MATCHES.
      return self.add(path, actual == expected['allowed_pairs'][0], actual, expected['allowed_pairs'][0],
        'C01 integration choice: RAW_DIFF_ASSIGNMENT_MATCHES, never choose a convenient basis per fixture.')
    if isinstance(expected, dict):
      ok = True
      for key, item in expected.items():
        ok = self.compare(path + '.' + key, get(actual, key), item, manifest) and ok
      return ok
    if isinstance(expected, list) and mode != 'bag':
      ok = self.add(path + '.length', isinstance(actual, list) and len(actual) == len(expected),
        len(actual) if isinstance(actual, list) else actual, len(expected))
      for n, item in enumerate(expected):
        value = actual[n] if isinstance(actual, list) and n < len(actual) else MISSING
        ok = self.compare(path + '[%d]' % n, value, item, manifest) and ok
      self.covered.add(path)
      return ok
    if mode == 'bag' and isinstance(expected, list):
      passed = isinstance(actual, list) and bag(actual) == bag(expected)
    else:
      passed = type(actual) == type(expected) and actual == expected
    return self.add(path, passed, actual, expected)

  def report(self):
    missing = sorted(self.required - self.covered)
    for path in missing:
      self.unasserted.setdefault(path, 'Frozen constraint was not asserted.')
    failures = sum(x['status'] == 'FAIL' for x in self.items)
    coverage = []
    for path in sorted(self.required):
      tests = [x for x in self.items if x['constraint'] == path or x['constraint'].startswith(path + '.') or x['constraint'].startswith(path + '[')]
      coverage.append({'path': path, 'status': 'UNASSERTED' if path in self.unasserted or not tests else
        'ASSERTED_FAIL' if any(x['status'] == 'FAIL' for x in tests) else 'ASSERTED_PASS',
        'assertion_ids': [x['id'] for x in tests]})
    return {'group': self.group, 'assertion_count': len(self.items), 'passed': len(self.items) - failures,
      'failed': failures, 'frozen_constraint_count': len(self.required),
      'asserted_frozen_constraint_count': len(self.required & self.covered),
      'constraint_coverage': coverage,
      'unasserted_fields': [{'path': p, 'reason': r} for p, r in sorted(self.unasserted.items())],
      'unresolved_contract_choices': self.unresolved, 'assertions': self.items,
      'status': 'PASS' if failures == 0 and not self.unasserted else 'FAIL' if failures else 'INCOMPLETE'}


class Observation:
  """Declared API mapping. This class never substitutes manifest data into outputs."""
  def __init__(self, raw, manifest):
    self.raw = raw if isinstance(raw, dict) else {}
    self.manifest = manifest
    value = self.raw.get('records')
    self.records = value if isinstance(value, list) else []
    self.sha_labels = {x['full_sha']: label for label, x in manifest['commits'].items()}
    self.default = self.records[-1] if self.records else self.raw

  def label(self, sha):
    return self.sha_labels.get(sha, sha)

  def select(self, parent=None, commit=None, namespace=None):
    def match(record):
      return (parent is None or record.get('parent_commit') == self.manifest['commits'][parent]['full_sha']) and \
        (commit is None or record.get('transition_commit') == self.manifest['commits'][commit]['full_sha']) and \
        (namespace is None or record.get('namespace') == namespace)
    items = [x for x in self.records if match(x)]
    return items[0] if len(items) == 1 else MISSING

  def state(self, label, side, namespace=None):
    key = 'previous_assignment_location' if side == 'location' else 'previous_semantic_reference'
    newkey = 'new_assignment_location' if side == 'location' else 'new_semantic_reference'
    sha = self.manifest['commits'][label]['full_sha']
    after = [get(x, newkey) for x in self.records if x.get('transition_commit') == sha and (namespace is None or x.get('namespace') == namespace)]
    if after:
      return all_equal(after)
    before = [get(x, key) for x in self.records if x.get('parent_commit') == sha and (namespace is None or x.get('namespace') == namespace)]
    return all_equal(before)

  def event_rows(self, with_namespace=False):
    result = []
    for r in self.records:
      row = [self.label(get(r, 'parent_commit')), self.label(get(r, 'transition_commit'))]
      if with_namespace:
        row.append(get(r, 'namespace'))
      row.append(get(r, 'operation'))
      result.append(row)
    return result

  def coverage(self, record=None):
    return get(record if record is not None else self.default, 'coverage_status')

  def binding_complete(self, record):
    vals = []
    for name in ('previous_bindings', 'new_bindings'):
      bindings = get(record, name)
      if not isinstance(bindings, list) or not bindings:
        return False
      for b in bindings:
        # A complete binding must retain immutable location and raw/rule evidence.
        locs = emitted_locations(b)
        strings = list(walk(b))
        vals.append(bool(locs) and 'synthetic-literal-ref-1' in strings and any(x in strings for x in ('R-A', 'R-B')))
    return bool(vals) and all(vals)

  def text_evidence(self):
    return ' '.join(x for x in walk(self.raw) if isinstance(x, str)).lower()


def check_envelopes(a, o, suite, trust_calls):
  m = o.manifest
  a.predicate('envelope.records_collection', isinstance(get(o.raw, 'records'), list), get(o.raw, 'records'))
  for key in ('declaration_migrations', 'boundaries', 'coverage_status', 'gate_disposition', 'assessment_status'):
    a.predicate('summary.required.' + key, present(get(o.raw, key)), get(o.raw, key))
  a.compare('summary.pinned_base', get(o.raw, 'base_commit'), m['base'], m)
  a.compare('summary.pinned_head', get(o.raw, 'head_commit'), m['head'], m)
  valid_shas = set(o.sha_labels)
  base_decl = m['commits'][m['input']['commits'][0]['id']]['declaration']
  decl = m['declarations'][base_decl]
  for index, r in enumerate(o.records):
    root = 'records[%d]' % index
    for key in suite['expectation_language']['required_record_envelope']:
      value = get(r, key)
      a.predicate(root + '.required.' + key, present(value) and value is not None, value)
    a.compare(root + '.repository', get(r, 'repository'), m['repository'], m)
    a.compare(root + '.identifier', get(r, 'identifier'), 'VOID' if get(o.raw, 'configuration_status') == 'NOT_CONFIGURED' else 'X-001', m)
    a.predicate(root + '.namespace_declared', get(r, 'namespace') in [x['namespace'] for x in decl['wire']['namespaces']], get(r, 'namespace'))
    parent, child = get(r, 'parent_commit'), get(r, 'transition_commit')
    a.predicate(root + '.parent_is_pinned', parent in valid_shas, parent)
    a.predicate(root + '.transition_is_pinned', child in valid_shas, child)
    child_entry = m['commits'].get(o.label(child), {})
    a.predicate(root + '.actual_DAG_edge', parent in child_entry.get('parents', []), [parent, child])
    a.compare(root + '.declaration_digest', get(r, 'declaration_digest'), decl['sha256'], m)
    dref = get(r, 'assignment_declaration_reference')
    drefs = references(dref)
    a.predicate(root + '.pinned_trusted_declaration', any(x.get('revision') == m['base'] and x.get('path') == DECLARATION_PATH and x.get('blob') == m['commits'][m['input']['commits'][0]['id']]['blobs'][DECLARATION_PATH] for x in drefs), dref)
    a.predicate(root + '.declaration_version_retained', decl['wire']['version'] in list(walk(dref)) or get(r, 'declaration_version') == decl['wire']['version'], dref)
    before, after, delta = get(r, 'counts_before'), get(r, 'counts_after'), get(r, 'signed_difference')
    if type(before) == int and type(after) == int:
      a.compare(root + '.signed_arithmetic', delta, after - before, m)
      add, remove = get(r, 'added_occurrences'), get(r, 'removed_occurrences')
      a.predicate(root + '.raw_deltas_nonnegative', type(add) == int and type(remove) == int and add >= 0 and remove >= 0, [add, remove])
      if type(add) == int and type(remove) == int:
        a.compare(root + '.raw_delta_conservation', add - remove, delta, m)
    elif before == 'VOID' or after == 'VOID':
      for key in ('signed_difference', 'added_occurrences', 'removed_occurrences'):
        a.compare(root + '.unknown_state_propagation.' + key, get(r, key), 'VOID', m)
    a.compare(root + '.accounting_basis', get(r, 'occurrence_accounting'), 'RAW_DIFF_ASSIGNMENT_MATCHES', m)
    if get(o.raw, 'configuration_status') != 'NOT_CONFIGURED':
      diff = get(r, 'raw_diff_evidence')
      patch = get(diff, 'patch')
      a.predicate(root + '.raw_diff_acquired', isinstance(patch, str) and patch != 'VOID', patch)
      if isinstance(patch, str) and patch != 'VOID' and type(before) == int and type(after) == int:
        ns = next((x for x in decl['wire']['namespaces'] if x['namespace'] == r.get('namespace')), {})
        pattern = ns.get('assignment_pattern')
        if pattern:
          for sign, field in (('+', 'added_occurrences'), ('-', 'removed_occurrences')):
            raw_lines = '\n'.join(line[1:] for line in patch.splitlines() if line.startswith(sign) and not line.startswith(sign * 3))
            matches = re.findall(pattern, raw_lines, re.MULTILINE)
            a.compare(root + '.raw_diff_recount.' + field, get(r, field), sum(x == r.get('identifier') for x in matches), m)
    for name in ('previous_assignment_location', 'new_assignment_location'):
      for n, loc in enumerate(get(r, name) if isinstance(get(r, name), list) else []):
        validate_location(a, o, root + '.' + name + '[%d]' % n, loc)
    for name in ('previous_bindings', 'new_bindings'):
      bindings = get(r, name)
      if isinstance(bindings, list):
        count_name = 'counts_before' if name == 'previous_bindings' else 'counts_after'
        a.compare(root + '.' + name + '.multiplicity', len(bindings), get(r, count_name), m)
        for n, binding in enumerate(bindings):
          strings = list(walk(binding))
          if 'synthetic-literal-ref-1' not in strings and o.coverage(r).get('semantics') == 'COMPLETE':
            a.predicate(root + '.' + name + '[%d].semantic_rule_version' % n, False, binding)
          prefix = root + '.' + name + '[%d]' % n
          semantic = get(binding, 'semantic_reference')
          a.compare(prefix + '.normalizations', get(semantic, 'normalizations'), [], m)
          ns = next((x for x in decl['wire']['namespaces'] if x['namespace'] == r.get('namespace')), {})
          a.compare(prefix + '.rule', get(semantic, 'rule'), ns.get('semantic_pattern', 'VOID'), m)
          a.compare(prefix + '.rule_version', get(semantic, 'rule_version'), ns.get('semantic_rule_version', 'VOID'), m)
          loc = get(binding, 'location')
          label = o.label(get(loc, 'revision'))
          source = m['commits'].get(label, {}).get('files', {}).get(get(loc, 'path'))
          line_range = get(loc, 'lines')
          raw_record = get(binding, 'raw_record')
          if isinstance(source, str) and isinstance(line_range, list) and len(line_range) == 2 and all(type(x) == int for x in line_range):
            wanted_raw = ''.join(source.splitlines(True)[line_range[0] - 1:line_range[1]])
            a.compare(prefix + '.raw_record_complete', raw_record, wanted_raw, m)
            if ns.get('semantic_pattern') and get(semantic, 'extraction_status') == 'AVAILABLE':
              matches = re.findall(ns['semantic_pattern'], wanted_raw, re.MULTILINE)
              a.predicate(prefix + '.one_literal_semantic_field', len(matches) == 1, matches)
              a.compare(prefix + '.raw_semantic_literal', get(semantic, 'raw'), matches[0] if len(matches) == 1 else MISSING, m)
          # Check each explicit canonical value rather than create one.
          for item in walk(binding):
            if isinstance(item, dict) and 'canonical' in item:
              a.compare(root + '.' + name + '[%d].canonical_identity' % n, item['canonical'], item.get('raw', MISSING), m)
    if get(o.raw, 'configuration_status') != 'NOT_CONFIGURED':
      ns = next((x for x in decl['wire']['namespaces'] if x['namespace'] == r.get('namespace')), {})
      a.compare(root + '.exact_declared_cardinality', get(r, 'permitted_cardinality'), ns.get('cardinality', MISSING), m)
      assert_complete_changes(a, o, root, r)
      check_supporting_bindings(a, o, root, r, ns)
    refs = get(r, 'evidence_references')
    a.predicate(root + '.evidence_reference_collection', isinstance(refs, list), refs)
    if isinstance(refs, list):
      for n, ref in enumerate(refs):
        assert_source_anchor(a, o, root + '.evidence_references[%d]' % n, ref)
      for key in ('previous_assignment_location', 'new_assignment_location'):
        locs = get(r, key)
        if isinstance(locs, list):
          available = collections.Counter(jkey(x) for x in refs)
          required = collections.Counter(jkey(x) for x in locs)
          a.predicate(root + '.' + key + '.discoverable_evidence', not (required - available),
            {'required': list(required.elements()), 'available': list(available.elements())})
    a.predicate(root + '.schema_version_nonvoid', isinstance(get(r, 'record_schema_version'), str) and get(r, 'record_schema_version') not in ('', 'VOID', 'ABSENT'), get(r, 'record_schema_version'))
    if r.get('gate_disposition') == 'PASS':
      a.compare(root + '.PASS_is_assessed', get(r, 'assessment_status'), 'ASSESSED', m)
    origin = get(r, 'original_assignment_commit')
    if origin not in ('VOID', 'ABSENT') and present(origin):
      evidence = get(r, 'origin_evidence')
      locs = emitted_locations(evidence)
      a.predicate(root + '.origin_immutable_evidence', bool(locs) and any(x['revision'] == origin for x in locs), evidence)
      for n, loc in enumerate(locs):
        validate_location(a, o, root + '.origin_evidence[%d]' % n, loc)
    if r.get('authorization_status') in ('VERIFIED', 'INVALID_SCOPE', 'EXPLICITLY_DENIED'):
      evidence = get(r, 'authorization_evidence')
      for key in ('reference', 'acquisition_status', 'issuer', 'authority', 'trust_root', 'integrity', 'validity', 'decision', 'scope'):
        value = get(evidence, 'verifier_response', 'reference') if key == 'reference' else get(evidence, key)
        a.predicate(root + '.authorization_evidence.' + key, present(value), value)
      a.predicate(root + '.external_callback_used', bool(trust_calls), trust_calls)
      if r.get('authorization_status') == 'VERIFIED':
        request = {'repository': m['repository'], 'namespace': r.get('namespace'), 'identifier': r.get('identifier'),
          'previous': scope_bindings(r.get('previous_bindings')), 'new': scope_bindings(r.get('new_bindings')),
          'operation': r.get('operation'), 'revision': r.get('transition_commit')}
        a.compare(root + '.verified_exact_scope', get(evidence, 'scope'), request, m)
        for key, value in (('authority', 'VERIFIED'), ('integrity', 'VERIFIED'), ('validity', 'VALID'), ('decision', 'ALLOW')):
          a.compare(root + '.verified_' + key, get(evidence, key), value, m)
  # Full record ordering may vary only among independent transitions; parent/child
  # anchors carry the chronology. A record's child cannot precede a recorded ancestor.
  positions = collections.defaultdict(list)
  for n, r in enumerate(o.records):
    positions[r.get('transition_commit')].append(n)
  for n, r in enumerate(o.records):
    parent = r.get('parent_commit')
    if parent in positions:
      a.predicate('chronology[%d]' % n, max(positions[parent]) < n, [positions[parent], n])


def scope_bindings(bindings):
  if bindings in ('ABSENT', 'VOID'):
    return bindings
  if not isinstance(bindings, list):
    return MISSING
  result = []
  for b in bindings:
    locs = emitted_locations(b)
    loc = locs[0] if locs else b
    semantic = b.get('semantic_reference', b.get('raw_semantic_reference', MISSING))
    if isinstance(semantic, dict):
      semantic = semantic.get('raw', MISSING)
    result.append({'path': loc.get('path', MISSING), 'structural_locator': loc.get('structural_locator', MISSING), 'semantic_reference': semantic})
  return result


def assert_complete_changes(a, o, root, record):
  before, after = get(record, 'previous_bindings'), get(record, 'new_bindings')
  changes = get(record, 'complete_binding_changes')
  if before == 'VOID' or after == 'VOID':
    a.compare(root + '.complete_binding_changes', changes, 'VOID', o.manifest)
    return
  if not isinstance(before, list) or not isinstance(after, list):
    a.predicate(root + '.complete_binding_changes.available', False, changes)
    return
  if any(get(binding, 'semantic_reference', 'extraction_status') != 'AVAILABLE' for binding in before + after):
    a.compare(root + '.complete_binding_changes.semantic_unknown', changes, 'VOID', o.manifest)
    return
  def binding_key(binding):
    return jkey([get(binding, 'location', 'path'), get(binding, 'location', 'structural_locator'),
      get(binding, 'semantic_reference', 'canonical')])
  remaining = list(after)
  removed = []
  for binding in before:
    index = next((n for n, other in enumerate(remaining) if binding_key(binding) == binding_key(other)), None)
    if index is None:
      removed.append(binding)
    else:
      remaining.pop(index)
  a.compare(root + '.complete_binding_changes.removed', get(changes, 'removed'), removed, o.manifest, 'bag')
  a.compare(root + '.complete_binding_changes.added', get(changes, 'added'), remaining, o.manifest, 'bag')
  a.compare(root + '.complete_binding_changes.accounting', get(changes, 'accounting'), 'COMPLETE_BINDING_COLLECTIONS', o.manifest)
  a.compare(root + '.complete_binding_changes.includes_metadata', get(changes, 'includes_metadata'), False, o.manifest)


def check_supporting_bindings(a, o, root, record, ns):
  seen = set()
  for channel in ('origin_evidence', 'episodes', 'candidate_pairings', 'merge_parent_evidence'):
    bindings = [x for x in walk(get(record, channel)) if isinstance(x, dict) and
      all(key in x for key in ('location', 'semantic_reference', 'raw_record', 'identifier'))]
    for n, binding in enumerate(bindings):
      fingerprint = jkey(binding)
      if fingerprint in seen:
        continue
      seen.add(fingerprint)
      path = root + '.' + channel + '.binding[%d]' % n
      loc = get(binding, 'location')
      validate_location(a, o, path + '.location', loc)
      label, file, lines = o.label(get(loc, 'revision')), get(loc, 'path'), get(loc, 'lines')
      source = o.manifest['commits'].get(label, {}).get('files', {}).get(file)
      if not isinstance(source, str) or not isinstance(lines, list) or len(lines) != 2 or not all(type(x) == int for x in lines):
        a.predicate(path + '.source_available', False, loc)
        continue
      raw = ''.join(source.splitlines(True)[lines[0] - 1:lines[1]])
      a.compare(path + '.complete_raw_record', get(binding, 'raw_record'), raw, o.manifest)
      a.compare(path + '.namespace', get(binding, 'namespace'), record.get('namespace', MISSING), o.manifest)
      a.compare(path + '.identifier', get(binding, 'identifier'), record.get('identifier', MISSING), o.manifest)
      sem = get(binding, 'semantic_reference')
      if ns.get('semantic_pattern'):
        values = re.findall(ns['semantic_pattern'], raw, re.MULTILINE)
        a.compare(path + '.raw_semantic_literal', get(sem, 'raw'), values[0] if len(values) == 1 else 'VOID', o.manifest)
      else:
        a.compare(path + '.undeclared_semantics_VOID', get(sem, 'raw'), 'VOID', o.manifest)
      a.compare(path + '.canonical_identity', get(sem, 'canonical'), get(sem, 'raw'), o.manifest)
      a.compare(path + '.semantic_rule', get(sem, 'rule'), ns.get('semantic_pattern', 'VOID'), o.manifest)
      a.compare(path + '.semantic_rule_version', get(sem, 'rule_version'), ns.get('semantic_rule_version', 'VOID'), o.manifest)
      a.compare(path + '.normalizations', get(sem, 'normalizations'), [], o.manifest)


def assert_source_anchor(a, o, path, ref):
  m = o.manifest
  label = o.label(get(ref, 'revision'))
  entry = m['commits'].get(label)
  file = get(ref, 'path')
  a.compare(path + '.repository', get(ref, 'repository'), m['repository'], m)
  a.predicate(path + '.pinned_revision_and_path', entry is not None and file in entry.get('blobs', {}), ref)
  if entry is not None and file in entry['blobs']:
    a.compare(path + '.blob', get(ref, 'blob'), entry['blobs'][file], m)
    lines = get(ref, 'lines')
    valid = isinstance(lines, list) and len(lines) == 2 and all(type(x) == int for x in lines) and 1 <= lines[0] <= lines[1] <= len(entry['files'][file].splitlines())
    a.predicate(path + '.line_range', valid, lines)


def validate_location(a, o, path, loc):
  m = o.manifest
  label = o.label(get(loc, 'revision'))
  commit = m['commits'].get(label)
  file = get(loc, 'path')
  a.predicate(path + '.full_pinned_revision', commit is not None, get(loc, 'revision'))
  a.compare(path + '.repository', get(loc, 'repository'), m['repository'], m)
  if commit is None or file not in commit['blobs']:
    a.predicate(path + '.path_in_pinned_tree', False, loc)
    return
  a.compare(path + '.actual_blob', get(loc, 'blob'), commit['blobs'][file], m)
  lines = get(loc, 'lines')
  text = commit['files'][file].splitlines()
  valid = isinstance(lines, list) and len(lines) == 2 and all(type(x) == int for x in lines) and 1 <= lines[0] <= lines[1] <= len(text)
  a.predicate(path + '.line_range_available', valid, lines)
  if valid:
    a.compare(path + '.record_locator_at_anchor', text[lines[0] - 1], 'record: ' + str(get(loc, 'structural_locator')), m)


def count_value(o, r, key):
  fields = {'before': 'counts_before', 'after': 'counts_after', 'signed_difference': 'signed_difference',
    'added_occurrences': 'added_occurrences', 'removed_occurrences': 'removed_occurrences'}
  if key in fields:
    return get(r, fields[key])
  if key == 'permitted_maximum':
    return get(r, 'permitted_cardinality', 'max')
  if key == 'occurrence_delta':
    return [get(r, 'added_occurrences'), get(r, 'removed_occurrences')]
  if key == 'raw_diff_assignment_matches':
    explicit = get(r, key)
    return explicit if present(explicit) else {'added': get(r, 'added_occurrences'), 'removed': get(r, 'removed_occurrences')}
  if key == 'assessment_declaration':
    observed_digest = get(r, 'declaration_digest')
    names = [name for name, entry in o.manifest['declarations'].items() if entry['sha256'] == observed_digest]
    return names[0] if len(names) == 1 else MISSING
  if key == 'new_merge_result_creations':
    return all_equal([get(x, key) for x in o.records if len(x.get('merge_parents', [])) > 1])
  if key == 'cross_namespace_collision':
    return any(x.get('operation') == 'DUPLICATE' for x in o.records)
  if key == 'excluded_quote_assignment_like_occurrences':
    evidence = get(r, 'exclusion_evidence')
    if not isinstance(evidence, list):
      return MISSING
    rows = [x for x in evidence if get(x, 'location', 'path') == 'archive/quote.txt']
    return sum(x['assignment_like_occurrences'] for x in rows) if rows and all(type(x.get('assignment_like_occurrences')) == int for x in rows) else MISSING
  return UNMAPPED


def assert_counts(a, o, expected, path='expected.counts', r=None):
  r = r if r is not None else o.default
  for key, exp in expected.items():
    p = path + '.' + key
    if key in ('per_event', 'per_parent', 'per_namespace'):
      actuals = []
      for entry in exp:
        rec = o.select(entry.get('parent'), entry.get('commit'), entry.get('namespace'))
        observed = {}
        for field in entry:
          if field in ('parent', 'commit', 'namespace'):
            value = get(rec, {'parent': 'parent_commit', 'commit': 'transition_commit', 'namespace': 'namespace'}[field])
            observed[field] = o.label(value) if field != 'namespace' else value
          else:
            observed[field] = count_value(o, rec, field)
        actuals.append(observed)
      a.compare(p, actuals, exp, o.manifest)
    elif key.startswith('window_'):
      initial = o.manifest['input']['commits'][0]['id']
      final = o.manifest['input']['commits'][-1]['id']
      first = [get(x, 'counts_before') for x in o.records if o.label(x.get('parent_commit')) == initial]
      last = [get(x, 'counts_after') for x in o.records if o.label(x.get('transition_commit')) == final]
      b, e = all_equal(first), all_equal(last)
      value = b if key == 'window_before' else e if key == 'window_after' else e - b if type(b) == int and type(e) == int else MISSING
      a.compare(p, value, exp, o.manifest)
    else:
      value = count_value(o, r, key)
      if key == 'assessment_declaration' and value == MISSING:
        # Catalog ID is fixture provenance, not a production required field.
        value = get(r, 'assignment_declaration_reference', 'provenance', 'catalog_id')
      a.compare(p, value, exp, o.manifest)


def assert_locations(a, o, expected, path='expected.locations'):
  r = o.default
  for key, exp in expected.items():
    p = path + '.' + key
    if key == 'structural_location_changed':
      value = structural_change(r)
    elif key in ('before', 'after'):
      value = get(r, 'previous_assignment_location' if key == 'before' else 'new_assignment_location')
    elif key in o.manifest['commits']:
      value = o.state(key, 'location')
    elif key.startswith(('alpha_', 'beta_')):
      prefix, side = key.split('_')
      rec = o.select(namespace='SYNTH-NS-' + prefix.upper())
      value = get(rec, 'previous_assignment_location' if side == 'before' else 'new_assignment_location')
    elif key.startswith('parent_'):
      rec = o.select(parent=key[7:], commit='M')
      value = get(rec, 'previous_assignment_location')
    elif key in ('per_event', 'per_parent'):
      values = []
      for entry in exp:
        rec = o.select(entry.get('parent'), entry.get('commit', 'M'))
        val = {}
        for field in entry:
          if field in ('parent', 'commit'):
            val[field] = o.label(get(rec, 'parent_commit' if field == 'parent' else 'transition_commit'))
          else:
            val[field] = get(rec, 'previous_assignment_location' if field == 'before' else 'new_assignment_location')
        values.append(val)
      # Lists containing symbolic location tags need comparison per item.
      passed = True
      for n, (actual, wanted) in enumerate(zip(values, exp)):
        passed = a.compare(p + '[%d]' % n, actual, wanted, o.manifest) and passed
      a.covered.add(p)
      continue
    else:
      value = UNMAPPED
    a.compare(p, value, exp, o.manifest)


def assert_semantics(a, o, expected):
  r = o.default
  for key, exp in expected.items():
    p = 'expected.semantics.' + key
    mode = 'bag' if key in ('before', 'after') else 'exact'
    if key in ('before', 'after'):
      value = get(r, 'previous_semantic_reference' if key == 'before' else 'new_semantic_reference')
    elif key == 'equivalence':
      value = semantic_equivalence(r)
    elif key in o.manifest['commits']:
      value = o.state(key, 'semantics')
    elif key.startswith(('alpha_', 'beta_')):
      prefix, side = key.split('_')
      rec = o.select(namespace='SYNTH-NS-' + prefix.upper())
      value = get(rec, 'previous_semantic_reference' if side == 'before' else 'new_semantic_reference')
    elif key.startswith('parent_'):
      value = get(o.select(parent=key[7:], commit='M'), 'previous_semantic_reference')
    elif key in ('metadata_before', 'metadata_after'):
      bindings = get(r, 'previous_bindings' if key == 'metadata_before' else 'new_bindings')
      value = singleton([b.get('metadata', MISSING) for b in bindings]) if isinstance(bindings, list) else MISSING
      if isinstance(value, list):
        value = singleton(value)
    elif key == 'per_event':
      value = [[singleton(get(x, 'previous_semantic_reference')), singleton(get(x, 'new_semantic_reference')), semantic_equivalence(x)] for x in o.records]
    elif key == 'each_state':
      states = [o.state(x['id'], 'semantics') for x in o.manifest['input']['commits']]
      value = all_equal(states)
    elif key == 'each_event_equivalence':
      value = all_equal([semantic_equivalence(x) for x in o.records])
    elif key == 'final_equals_initial':
      initial = o.manifest['input']['commits'][0]['id']
      final = o.manifest['input']['commits'][-1]['id']
      first, last = o.state(initial, 'semantics'), o.state(final, 'semantics')
      value = bag(first) == bag(last) if isinstance(first, list) and isinstance(last, list) else MISSING
    elif key == 'paired_equivalence':
      value = get(r, 'paired_equivalence')
      if not present(value):
        value = get(r, 'selected_pairing')
    elif key == 'complete_record_recovered':
      value = o.binding_complete(r)
    else:
      value = UNMAPPED
    a.compare(p, value, exp, o.manifest, mode)


def pairing_locators(value):
  if not isinstance(value, list):
    return MISSING
  result = []
  for matching in value:
    if not isinstance(matching, list):
      return MISSING
    pairs = []
    for pair in matching:
      if isinstance(pair, dict):
        left, right = pair.get('previous', pair.get('before')), pair.get('new', pair.get('after'))
      elif isinstance(pair, list) and len(pair) == 2:
        left, right = pair
      else:
        return MISSING
      def locator(binding):
        if isinstance(binding, str):
          return binding
        if isinstance(binding, dict) and 'structural_locator' in binding:
          return binding['structural_locator']
        locs = emitted_locations(binding)
        return locs[0]['structural_locator'] if len(locs) == 1 else MISSING
      pairs.append([locator(left), locator(right)])
    result.append(sorted(pairs, key=jkey))
  return sorted(result, key=jkey)


def episode_rows(o):
  episodes = get(o.default, 'episodes')
  if not isinstance(episodes, list):
    return MISSING
  rows = []
  for e in episodes:
    referent = e.get('referent', e.get('semantic_reference', MISSING))
    if referent == MISSING:
      refs = [get(b, 'semantic_reference', 'raw') for b in e.get('bindings', [])]
      referent = all_equal(refs)
    referent = singleton(referent)
    start = e.get('episode_origin', e.get('origin', e.get('origin_commit', MISSING)))
    end = e.get('retired_at', e.get('retirement_commit', e.get('retirement_boundary', MISSING)))
    if end == MISSING and isinstance(e.get('retirement_boundaries'), list):
      end = singleton(e['retirement_boundaries']) if e['retirement_boundaries'] else 'ABSENT'
    rows.append({'referent': referent, 'episode_origin': o.label(start),
      'retired_at': o.label(end) if end != 'ABSENT' else 'ABSENT'})
  return rows


def retirement(o):
  value = get(o.default, 'retirement_boundaries')
  if not isinstance(value, list):
    return MISSING
  result = []
  for item in value:
    if isinstance(item, str):
      result.append(o.label(item))
    elif isinstance(item, dict):
      result.append(o.label(item.get('revision', item.get('commit', item.get('retired_at', MISSING)))))
    else:
      return MISSING
  return singleton(result)


def origin_claims(o):
  value = get(o.default, 'claims')
  if not isinstance(value, list):
    return MISSING
  result = []
  for item in value:
    if not isinstance(item, dict):
      return MISSING
    refs = references(item)
    source = refs[0] if refs else item
    kind = item.get('kind', MISSING)
    referent = item.get('referent', get(item, 'semantic_reference', 'raw'))
    raw = item.get('raw', '')
    match = re.search(r'^Claim: X-001 belongs to (.+)\.$', raw, re.MULTILINE) if isinstance(raw, str) else None
    if kind == 'reference artifact' and match:
      kind = 'later precedence assertion'
      referent = match.group(1)
    row = {'kind': kind, 'referent': referent,
      'commit': o.label(source.get('revision', item.get('commit', MISSING))),
      'path': source.get('path', MISSING), 'lines': source.get('lines', MISSING)}
    for key in ('record', 'claimed_date', 'document_date'):
      if key in item:
        row[key] = item[key]
    if match:
      for key, pattern in (('claimed_date', r'^Claimed precedence date: (\d{4}-\d{2}-\d{2})\.$'),
          ('document_date', r'^Claim issued in this later document: (\d{4}-\d{2}-\d{2})\.$')):
        date = re.search(pattern, raw, re.MULTILINE)
        if date:
          row[key] = date.group(1)
    if 'record' not in row and source.get('structural_locator') not in (None, 'VOID', 'ABSENT'):
      row['record'] = source['structural_locator']
    result.append(row)
  return result


def assert_history(a, o, expected):
  r = o.default
  m = o.manifest
  rows = o.event_rows()
  for key, exp in expected.items():
    p = 'expected.history.' + key
    mode = 'exact'
    if key == 'origin':
      relevant_records = [x for x in o.records if not (x.get('counts_before') == 0 and x.get('counts_after') == 0)]
      value = all_equal([get(x, 'original_assignment_commit') for x in relevant_records]) if relevant_records else get(o.raw, 'original_assignment_commit')
      # Origins must not silently drift between intermediate events.
      for n, rec in enumerate(relevant_records):
        if not (isinstance(exp, dict) and '$unspecified' in exp):
          a.compare('history.origin_each[%d]' % n, get(rec, 'original_assignment_commit'), exp, m)
    elif key in ('events', 'branch_events', 'merge_parent_relative_events'):
      if key == 'events':
        value = o.event_rows(with_namespace=bool(exp and len(exp[0]) == 4))
      elif key == 'branch_events':
        value = [x for x in rows if x in exp]
      else:
        value = [x for x in rows if x[1] == 'M']
      mode = 'bag'
    elif key == 'event_count':
      value = len(o.records)
    elif key == 'earliest_observed':
      value = o.label(get(r, 'earliest_observed_assignment_commit'))
    elif key == 'current_episode_origin':
      value = o.label(get(r, 'current_episode_origin'))
    elif key == 'earliest_demonstrable_identifier_origin':
      value = o.label(get(r, 'original_assignment_commit'))
    elif key == 'origin_per_event':
      value = [o.label(get(x, 'original_assignment_commit')) for x in o.records]
    elif key == 'retirement_boundary':
      value = retirement(o)
    elif key == 'origins':
      if isinstance(exp, dict):
        value = {x.get('namespace'): o.label(get(x, 'original_assignment_commit')) for x in o.records}
      else:
        value = episode_rows(o)
        a.compare(p, value, exp, m)
        continue
    elif key == 'candidate_pairings':
      value = pairing_locators(get(r, 'candidate_pairings'))
      exp = sorted([sorted(x, key=jkey) for x in exp], key=jkey)
    elif key == 'semantic_origin':
      explicit = get(r, key)
      semantic_origins = [get(x, 'semantic_reference', 'raw') for x in walk(get(r, 'origin_evidence')) if isinstance(x, dict) and 'semantic_reference' in x]
      value = explicit if present(explicit) else all_equal(semantic_origins)
    elif key in ('selected_pairing', 'precedence_resolution', 'winning_parent'):
      value = get(r, key)
    elif key == 'boundary':
      boundary = get(r, 'history_boundary')
      if exp == 'NOT_CONFIGURED':
        value = get(o.raw, 'configuration_status')
      elif exp == 'C0':
        # A full boundary SHA is translated to its fixture-local label, not dropped.
        strings = list(walk(boundary))
        value = 'C0' if m['commits']['C0']['full_sha'] in strings else boundary
      elif exp == 'C0 replacement root':
        strings = list(walk(boundary))
        value = exp if m['commits']['C0']['full_sha'] in strings and ('rewrit' in jkey(boundary).lower() or 'replacement' in jkey(boundary).lower()) else boundary
      else:
        value = UNMAPPED
    elif key == 'inherited_at_M':
      merges = [x for x in o.records if o.label(x.get('transition_commit')) == 'M']
      value = any(get(x, 'inherited') is True for x in merges)
    elif key == 'novel_CREATE_at_M':
      merges = [x for x in o.records if o.label(x.get('transition_commit')) == 'M']
      flags = [get(x, 'novel_merge_creation') for x in merges]
      value = any(flags) if all(type(x) == bool for x in flags) else MISSING
    elif key == 'origin_creation_count':
      value = sum(x.get('operation') == 'CREATE' and x.get('inherited') is not True for x in o.records)
    elif key == 'merge_conflict_detected':
      explicit = get(r, key)
      value = explicit if present(explicit) else get(o.raw, key)
    elif key == 'conflicting_bindings_preserved':
      left = get(o.select(parent='L', commit='M'), 'previous_semantic_reference')
      right = get(o.select(parent='R', commit='M'), 'previous_semantic_reference')
      after = get(r, 'new_semantic_reference')
      value = isinstance(left, list) and isinstance(right, list) and isinstance(after, list) and left != right and all(x in after for x in left + right)
    elif key == 'anchors_recoverable_after_current_path_changes':
      anchors = [loc for rec in o.records for loc in emitted_locations(get(rec, 'previous_assignment_location'))]
      value = bool(anchors) and all(o.label(x['revision']) in m['commits'] and m['commits'][o.label(x['revision'])]['blobs'].get(x['path']) == x['blob'] for x in anchors)
    elif key == 'claims':
      value = origin_claims(o)
      mode = 'bag'
    elif key == 'claim_evidence_requires_full_revision_and_blob_ids':
      claims = get(r, 'claims')
      value = isinstance(claims, list) and len(claims) >= 2 and all(bool(references(x)) for x in claims)
      if isinstance(claims, list):
        for n, claim in enumerate(claims):
          for index, ref in enumerate(references(claim)):
            label = o.label(ref.get('revision'))
            commit = m['commits'].get(label, {})
            a.compare(p + '.claim[%d].anchor[%d]' % (n, index), ref.get('blob'), commit.get('blobs', {}).get(ref.get('path'), MISSING), m)
          raw = claim.get('raw', claim.get('raw_content', MISSING))
          refs = references(claim)
          complete_sources = []
          for ref in refs:
            content = m['commits'].get(o.label(ref['revision']), {}).get('files', {}).get(ref['path'])
            lines = ref.get('lines')
            if isinstance(content, str) and isinstance(lines, list) and len(lines) == 2 and all(type(x) == int for x in lines):
              complete_sources.append(''.join(content.splitlines(True)[lines[0] - 1:lines[1]]))
          a.predicate(p + '.claim[%d].raw_content_retained' % n,
            isinstance(raw, str) and bool(complete_sources) and raw in complete_sources, raw)
    elif key == 'later_claim_replaces_demonstrable_origin':
      origin = get(r, 'original_assignment_commit')
      value = origin != m['commits']['C0']['full_sha'] if present(origin) else MISSING
    elif key == 'replacement_root_is_proof_of_original_origin':
      origin = get(r, 'original_assignment_commit')
      value = False if origin == 'VOID' and present(get(r, 'earliest_observed_assignment_commit')) else MISSING
    else:
      value = UNMAPPED
    a.compare(p, value, exp, m, mode)
  if 'C2' in m['commits'] and (isinstance(expected.get('origins'), list) or
      any(k in expected for k in ('current_episode_origin', 'earliest_demonstrable_identifier_origin'))):
    a.compare('history.C03.lifetime_scope', get(r, 'original_assignment_commit_scope'), 'IDENTIFIER_LIFETIME_WITHIN_DECLARED_NAMESPACE', m)
    a.compare('history.C03.lifetime_origin', get(r, 'original_assignment_commit'), m['commits']['C0']['full_sha'], m)
    a.compare('history.C03.current_episode_origin', get(r, 'current_episode_origin'), m['commits']['C2']['full_sha'], m)
    episodes = get(r, 'episodes')
    a.predicate('history.C03.two_episodes', isinstance(episodes, list) and len(episodes) == 2, episodes)
    if isinstance(episodes, list):
      for n, episode in enumerate(episodes):
        a.predicate('history.C03.episode[%d].immutable_evidence' % n, bool(emitted_locations(episode)), episode)
    explicit_reuse = get(r, 'reuse_permission')
    emitted_reuse_unknown = any(isinstance(x, str) and 'historical reuse permission VOID' in x for x in walk(get(r, 'unresolved_fields')))
    a.compare('history.C03.reuse_permission', explicit_reuse if present(explicit_reuse) else 'VOID' if emitted_reuse_unknown else MISSING, 'VOID', m)


def authorization_reference(o, r):
  return get(r, 'authorization_reference')


def assert_authorization(a, o, expected, trust_calls):
  r = o.default
  m = o.manifest
  ev = get(r, 'authorization_evidence')
  for key, exp in expected.items():
    p = 'expected.authorization.' + key
    if key == 'reference':
      value = authorization_reference(o, r)
      if isinstance(exp, dict) and 'commit' in exp:
        assertions = get(ev, 'git_assertions')
        carriers = [x for x in assertions if get(x, 'reference') == value] if isinstance(assertions, list) else []
        carrier = carriers[0] if len(carriers) == 1 else MISSING
        refs = references(carrier)
        val = refs[0] if refs else carrier
        value = {'commit': o.label(get(val, 'revision')), 'path': get(val, 'path'),
          'trailer': get(carrier, 'trailer')}
    elif key == 'status':
      value = get(r, 'authorization_status')
    elif key == 'references':
      value = [authorization_reference(o, rec) for rec in o.records]
    elif key == 'per_event_status':
      value = [get(rec, 'authorization_status') for rec in o.records]
    elif key == 'per_namespace':
      value = [{'namespace': get(rec, 'namespace'), 'reference': authorization_reference(o, rec), 'status': get(rec, 'authorization_status')} for rec in o.records]
    elif key == 'authority':
      value = get(ev, 'authority')
    elif key == 'acquisition':
      value = get(ev, 'acquisition_status')
    elif key == 'decision':
      value = get(ev, 'decision')
    elif key == 'denial_proven':
      status = get(r, 'authorization_status')
      value = status == 'EXPLICITLY_DENIED' if present(status) else MISSING
    elif key == 'independent_trust_evidence_required':
      value = bool(trust_calls) and get(ev, 'trust_root') == 'fixture-operator://WO-M3/' + m['fixture'] and get(ev, 'integrity') == 'VERIFIED' and get(ev, 'authority') == 'VERIFIED'
    elif key == 'all_scope_components_match':
      value = get(ev, 'verifier_response', 'verifier_scope_matches')
    elif key == 'mismatch':
      scope = get(ev, 'scope')
      field = 'identifier' if 'identifier' in exp else 'operation'
      wrong = get(scope, field)
      actual = get(r, field)
      wanted = 'X-999' if field == 'identifier' else 'RELOCATE'
      a.predicate(p, wrong == wanted and wrong != actual and get(r, 'authorization_status') == 'INVALID_SCOPE',
        {'receipt_scope': wrong, 'observed': actual, 'status': get(r, 'authorization_status')},
        'Exact independently provisioned wrong-scope component; no structural relabeling.', exp)
      continue
    elif key == 'automatic_inheritance_across_retirement':
      statuses = [get(rec, 'authorization_status') for rec in o.records]
      value = any(x == 'VERIFIED' for x in statuses) if all(present(x) for x in statuses) else MISSING
    elif key == 'inherited_authorization_must_not_be_invented':
      statuses = [get(rec, 'authorization_status') for rec in o.records]
      value = all(x == 'VOID' for x in statuses) and bool(statuses)
    else:
      value = UNMAPPED
    a.compare(p, value, exp, m)


def assert_coverage(a, o, expected):
  m = o.manifest
  if expected == 'COMPLETE_DEFAULT':
    passed = True
    actual = []
    for n, r in enumerate(o.records):
      coverage = o.coverage(r)
      actual.append(coverage)
      for key in ('before', 'after', 'history'):
        passed = a.compare('coverage.default.record[%d].%s' % (n, key), get(coverage, key), 'COMPLETE', m) and passed
    a.predicate('expected.coverage', passed and bool(actual), actual, 'COMPLETE_DEFAULT asserts each before/after/history channel; does not assert authorization.')
    return
  cov = o.coverage()
  for key, exp in expected.items():
    p = 'expected.coverage.' + key
    if key in ('before_identifiers', 'after_identifiers'):
      value = get(cov, key.split('_')[0])
    elif key == 'history_graph':
      value = get(cov, 'history_graph')
      if not present(value):
        value = get(cov, 'history')
    elif key == 'assignment_assessment':
      value = get(o.raw, 'configuration_status')
    elif key == 'blobs':
      value = get(cov, 'blobs')
    elif key == 'boundary':
      boundary = get(o.default, 'history_boundary')
      strings = jkey(boundary)
      value = exp if m['commits']['C0']['full_sha'] in strings and 'active/a.txt' in strings and any(x in strings.lower() for x in ('missing', 'unavailable')) else boundary
    else:
      value = get(cov, key)
    a.compare(p, value, exp, m)


def reason_predicate(o, reason):
  """Causal constraints are checked as evidence predicates, not identical prose."""
  text = reason.lower()
  r = o.default
  gate = get(o.raw, 'gate_disposition')
  if 'migration' in text:
    return isinstance(get(o.raw, 'declaration_migrations'), list) and bool(o.raw['declaration_migrations']) and gate == 'HOLD'
  if 'maximum' in text or 'cardinality' in text or 'conflicting active' in text:
    return r.get('operation') == 'DUPLICATE' and type(r.get('counts_after')) == int and type(get(r, 'permitted_cardinality', 'max')) == int and r['counts_after'] > r['permitted_cardinality']['max'] and gate == 'HOLD'
  if 'relocation' in text and ('permission' in text or 'policy' in text):
    if 'missing original' in text:
      return r.get('original_assignment_commit') == 'VOID' and gate == 'HOLD'
    return all(x.get('operation') == 'RELOCATE' and x.get('authorization_status') == 'VOID' for x in o.records) and gate == 'PASS'
  if 'origin history' in text:
    return r.get('original_assignment_commit') == 'VOID' and r.get('assessment_status') == 'NOT_ASSESSED' and gate == 'HOLD'
  if 'authorization' in text or 'grant' in text or 'reuse permission' in text:
    return gate == 'HOLD' and any(x.get('authorization_status') == 'VOID' and x.get('operation') in ('CREATE', 'DELETE', 'REASSIGN', 'RELOCATE_AND_REASSIGN') for x in o.records)
  return UNMAPPED


def assert_gate(a, o, expected):
  m = o.manifest
  r = o.default
  for key, exp in expected.items():
    p = 'expected.gate.' + key
    if key == 'per_namespace':
      values = []
      for entry in exp:
        rec = o.select(namespace=entry['namespace'])
        row = {'namespace': get(rec, 'namespace'), 'disposition': get(rec, 'gate_disposition')}
        if 'reason' in entry:
          ok = rec.get('operation') == 'CREATE' and rec.get('authorization_status') == 'VOID' and rec.get('gate_disposition') == 'HOLD' if isinstance(rec, dict) else False
          a.predicate(p + '.%s.reason' % entry['namespace'], ok, rec, entry['reason'])
          row['reason'] = entry['reason'] if ok else MISSING
        values.append(row)
      a.compare(p, values, exp, m)
      continue
    if key in ('disposition', 'suite_disposition'):
      value = get(o.raw, 'gate_disposition')
    elif key == 'assessment':
      value = get(o.raw, 'assessment_status')
    elif key == 'status':
      value = get(o.raw, 'configuration_status')
    elif key == 'must_not_report_G4_PASS':
      value = get(o.raw, 'gate_disposition') != 'PASS' and all(x.get('gate_disposition') != 'PASS' for x in o.records)
    elif key == 'reason':
      value = reason_predicate(o, exp)
      a.predicate(p, value is True, value, 'Frozen causal reason evaluated from independently emitted structural/auth/coverage evidence.', exp)
      continue
    elif key == 'allowed_disposition_assessment_pairs':
      pair = [get(o.raw, 'gate_disposition'), get(o.raw, 'assessment_status')]
      if pair == ['PASS', 'ASSESSED'] and get(r, 'precedence_resolution') == 'VOID' and present(get(r, 'claims')):
        # C04's conceptual assessed label is expressly not a required wire enum.
        pair = ['PASS', 'ASSESSED_WITH_UNRESOLVED_PRECEDENCE']
      a.predicate(p, pair in exp, pair, 'C04 exact bounded pair; structural PASS requires explicit unresolved precedence.', exp)
      continue
    else:
      value = UNMAPPED
    a.compare(p, value, exp, m)
  if get(o.raw, 'gate_disposition') == 'PASS':
    a.compare('gate.PASS_requires_assessed', get(o.raw, 'assessment_status'), 'ASSESSED', m)


def assert_migration(a, o, expected):
  migrations = get(o.raw, 'declaration_migrations')
  item = migrations[0] if isinstance(migrations, list) and len(migrations) == 1 else MISSING
  for key, exp in expected.items():
    p = 'expected.declaration_migration.' + key
    if key == 'detected':
      value = bool(migrations) if isinstance(migrations, list) else MISSING
    elif key in ('from', 'candidate'):
      value = get(item, key)
      if value == MISSING:
        fingerprint = get(item, 'previous_digest' if key == 'from' else 'candidate_digest')
        names = [name for name, declaration in o.manifest['declarations'].items() if declaration['sha256'] == fingerprint]
        value = names[0] if len(names) == 1 else MISSING
      if isinstance(value, dict):
        value = value.get('catalog_id', get(value, 'provenance', 'catalog_id'))
    elif key == 'authorization_status':
      value = get(item, key)
    elif key == 'disposition':
      value = get(item, 'gate_disposition')
    elif key == 'candidate_must_not_weaken_own_assessment':
      r = o.default
      value = get(r, 'declaration_digest') == o.manifest['declarations']['D_SINGLE']['sha256'] and get(r, 'counts_after') == 1 and get(r, 'operation') == 'NO_CHANGE'
    else:
      value = UNMAPPED
    a.compare(p, value, exp, o.manifest)


def assert_exclusion(a, o, expected):
  r = o.default
  evidence = get(r, 'exclusion_evidence')
  for key, exp in expected.items():
    p = 'expected.exclusion_evidence.' + key
    if key == 'reason':
      value = isinstance(evidence, (dict, list)) and 'archive/**' in list(walk(evidence))
      a.predicate(p, value, evidence, 'Must retain the actual explicit archive/** declaration exclusion; filenames alone are not authority.', exp)
    elif key == 'declaration':
      value = get(evidence, 'declaration')
      if value == MISSING and isinstance(evidence, list) and any('archive/**' in list(walk(x)) for x in evidence):
        value = count_value(o, r, 'assessment_declaration')
      if isinstance(value, dict):
        value = value.get('catalog_id', get(value, 'provenance', 'catalog_id'))
      a.compare(p, value, exp, o.manifest)
    elif key == 'path':
      a.predicate(p, exp in list(walk(evidence)), evidence, 'Excluded quote location must remain discoverable.', exp)
    else:
      a.compare(p, UNMAPPED, exp, o.manifest)


def evaluate_fixture(suite, fixture, raw, manifest, trust_calls):
  expected = fixture['expected']
  a = Assertions(fixture['id'], expected)
  o = Observation(raw, manifest)
  check_envelopes(a, o, suite, trust_calls)
  assert_discovery_inputs(a, o, fixture)
  for channel, exp in expected.items():
    if channel == 'operation':
      if isinstance(exp, dict) and '$unspecified' in exp:
        actual = get(o.raw, 'records')
      else:
        actual = get(o.default, 'operation')
      a.compare('expected.operation', actual, exp, manifest)
    elif channel == 'counts':
      assert_counts(a, o, exp)
    elif channel == 'locations':
      assert_locations(a, o, exp)
    elif channel == 'semantics':
      assert_semantics(a, o, exp)
    elif channel == 'history':
      assert_history(a, o, exp)
    elif channel == 'authorization':
      assert_authorization(a, o, exp, trust_calls)
    elif channel == 'coverage':
      assert_coverage(a, o, exp)
    elif channel == 'gate':
      assert_gate(a, o, exp)
    elif channel == 'declaration_migration':
      assert_migration(a, o, exp)
    elif channel == 'exclusion_evidence':
      assert_exclusion(a, o, exp)
    else:
      a.compare('expected.' + channel, UNMAPPED, exp, manifest)
  return a.report()


def assert_discovery_inputs(a, o, fixture):
  """Check actual emitted acquisition evidence, never insert supplied diff text."""
  r, m = o.default, o.manifest
  fid = fixture['id']
  diff = get(r, 'raw_diff_evidence')
  patch = get(diff, 'patch')
  if fid == 'G1-F23':
    a.predicate('input.F23.partial_hunk_present', isinstance(patch, str) and '-ref: R-A' in patch and '+ref: R-B' in patch and '@@ -3 +3 @@' in patch, patch)
    a.predicate('input.F23.identifier_line_not_in_diff', isinstance(patch, str) and not any(line.startswith(('+id:', '-id:')) for line in patch.splitlines()), patch)
  if fid == 'G1-F24':
    a.predicate('input.F24.genuine_pure_rename', isinstance(patch, str) and 'similarity index 100%' in patch and 'rename from active/a.txt' in patch and 'rename to active/b.txt' in patch, patch)
    a.predicate('input.F24.no_assignment_hunk', isinstance(patch, str) and not any(line.startswith(('+id:', '-id:')) for line in patch.splitlines()), patch)
  if fid == 'G1-F25':
    hints = get(diff, 'complete_state_file_copy_candidates')
    matching = [x for x in hints if get(x, 'previous', 'path') == 'active/a.txt' and get(x, 'new', 'path') == 'active/b.txt'] if isinstance(hints, list) else []
    a.predicate('input.F25.copy_discovery_evidence', len(matching) == 1, hints,
      'Actual emitted complete-tree identical-blob discovery is a copy hint only, never proof of causal operation or semantic continuity.')
    if len(matching) == 1:
      hint = matching[0]
      for side, label, path in (('previous', 'C0', 'active/a.txt'), ('new', 'C1', 'active/b.txt')):
        a.compare('input.F25.' + side + '.pinned_revision', get(hint, side, 'revision'), m['commits'][label]['full_sha'], m)
        a.compare('input.F25.' + side + '.pinned_blob', get(hint, side, 'blob'), m['commits'][label]['blobs'][path], m)
      a.compare('input.F25.discovery_not_causality', get(hint, 'causal_operation_proven'), False, m)
    paths = [x.get('path') for x in get(r, 'new_assignment_location')] if isinstance(get(r, 'new_assignment_location'), list) else []
    a.predicate('input.F25.original_retained', paths.count('active/a.txt') == 1 and paths.count('active/b.txt') == 1, paths)
