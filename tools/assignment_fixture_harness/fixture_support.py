"""WO-M3 frozen synthetic input materialization; Python 3.8+, stdlib/local Git.

No implementation under test or expected result is executed by this module.
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess

DECLARATION_PATH = '.fixture/assignment-declarations.json'
FREEZE = 'f4e4fb1e52cbaaed2905f95e0097e395b6439086'


def encoded(value):
  return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8')


def save(path, value):
  path = Path(path)
  path.parent.mkdir(parents=True, exist_ok=True)
  path.write_bytes(encoded(value))


def digest(data):
  return hashlib.sha256(data).hexdigest()


def git(repo, *args, data=None, env=None, check=True):
  clean = dict(os.environ)
  for key in list(clean):
    if key.startswith('GIT_') or key in ('ID_REGEX', 'ID_ASSIGN_REGEX'):
      clean.pop(key, None)
  clean.update({'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
    'GIT_TERMINAL_PROMPT': '0', 'LC_ALL': 'C', 'TZ': 'UTC'})
  if env:
    clean.update(env)
  proc = subprocess.run(['git', '-c', 'core.hooksPath=' + os.devnull,
    '-c', 'protocol.allow=never', '-C', str(repo)] + list(args),
    input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=clean)
  if check and proc.returncode:
    raise RuntimeError('git %s: %s' % (' '.join(args), proc.stderr.decode('utf-8', 'replace')))
  return proc.stdout.decode('utf-8', 'replace').strip()


def inherited(catalog, name):
  item = copy.deepcopy(catalog[name])
  parent = item.pop('inherits_explicit_fields_from', None)
  if parent:
    result = inherited(catalog, parent)
    result.update(item)
    return result
  return item


def declaration(catalog, name):
  """Translate only the prose grammar fixed in INTEGRATION_CONTRACT lines 33-37."""
  raw = inherited(catalog, name)
  spaces = raw.get('namespaces', [raw])
  result = []
  for entry in spaces:
    entry = copy.deepcopy(entry)
    parent = entry.pop('inherits_explicit_fields_from', None)
    if parent:
      merged = inherited(catalog, parent)
      merged.update(entry)
      entry = merged
    card = entry['permitted_cardinality']
    ns = {
      'namespace': entry['namespace'], 'paths': entry['assignment_paths'],
      'exclude': entry['explicit_excluded_paths'],
      'identifier_pattern': entry['reference_pattern'],
      'record_start_pattern': '^record: (.+)$',
      'semantic_rule_version': entry['semantic_rule_version'],
      'semantic_group': 1, 'metadata_pattern': '^meta: (.*)$',
      'normalizations': [], 'cardinality': {'min': card['minimum'], 'max': card['maximum']},
      'authorization': entry['authorization_by_operation'],
      'reference_pattern': entry['reference_pattern'],
      'history': {'scope': 'ALL_AVAILABLE', 'required': True},
      'reuse_permission': 'VOID', 'version': entry.get('version', raw['version'])
    }
    if isinstance(entry.get('assignment_pattern'), str):
      ns['assignment_pattern'] = entry['assignment_pattern']
      ns['id_group'] = entry['identifier_capture_group']
    if isinstance(entry.get('semantic_extraction_rule'), str):
      ns['semantic_pattern'] = '^ref: (.+)$'
    result.append(ns)
  return {'schema_version': '1', 'version': raw['version'],
    'provenance': {'source': 'WO-M3 frozen independently provisioned fictional declaration',
      'freeze': FREEZE, 'catalog_id': name, 'test_only': True}, 'namespaces': result}


def resolve_input(suite, fixture):
  value = copy.deepcopy(fixture['input'])
  if 'same_assignment_commits_as' in value:
    target = next(x for x in suite['fixtures'] if x['id'] == value['same_assignment_commits_as'])
    value['commits'] = resolve_input(suite, target)['commits']
  return value


def tree_from_files(repo, files):
  """Use Git plumbing, not a checkout or a patch; every file map is a full tree."""
  blobs = {}
  nested = {}
  for path, content in sorted(files.items()):
    parts = Path(path).parts
    if Path(path).is_absolute() or '..' in parts or '.git' in parts:
      raise ValueError('Unsafe frozen fixture path: ' + path)
    oid = git(repo, 'hash-object', '-w', '--stdin', data=content.encode('utf-8'))
    blobs[path] = oid
    here = nested
    for part in parts[:-1]:
      here = here.setdefault(part, {})
    here[parts[-1]] = oid
  def materialize(node):
    records = []
    for key, val in sorted(node.items()):
      if isinstance(val, dict):
        records.append('040000 tree %s\t%s\0' % (materialize(val), key))
      else:
        records.append('100644 blob %s\t%s\0' % (val, key))
    return git(repo, 'mktree', '-z', data=''.join(records).encode('utf-8'))
  return materialize(nested), blobs


def materialize(suite, fixture, directory, variant='baseline', transform=None):
  directory = Path(directory)
  directory.mkdir(parents=True, exist_ok=False)
  repo = directory / 'candidate.git'
  repo.mkdir()
  git(repo, 'init', '--bare', '--quiet')
  inp = resolve_input(suite, fixture)
  contents = suite['content_catalog']
  manifest = {'fixture': fixture['id'], 'variant': variant,
    'repository': 'fixture://WO-M3/' + fixture['id'], 'repo': str(repo.resolve()),
    'freeze': FREEZE, 'declaration_path': DECLARATION_PATH,
    'input': copy.deepcopy(inp), 'commits': {}, 'declarations': {},
    'fixed_dates': True, 'synthetic_only': True}
  for name in sorted(suite['declaration_catalog']):
    wire = declaration(suite['declaration_catalog'], name)
    manifest['declarations'][name] = {'wire': wire, 'sha256': digest(encoded(wire))}
  hidden = None
  if inp.get('history', {}).get('kind') == 'SHALLOW':
    empty, _ = tree_from_files(repo, {})
    env = {'GIT_AUTHOR_NAME': 'Fictional Fixture', 'GIT_AUTHOR_EMAIL': 'fixture@example.invalid',
      'GIT_COMMITTER_NAME': 'Fictional Fixture', 'GIT_COMMITTER_EMAIL': 'fixture@example.invalid',
      'GIT_AUTHOR_DATE': '2020-01-01T00:00:00Z', 'GIT_COMMITTER_DATE': '2020-01-01T00:00:00Z'}
    hidden = git(repo, 'commit-tree', empty, data=('Unavailable ancestor ' + fixture['id'] + '\n').encode(), env=env)
  for index, commit in enumerate(inp['commits']):
    label = commit['id']
    files = {path: contents[name] for path, name in commit['files'].items()}
    files[DECLARATION_PATH] = encoded(manifest['declarations'][commit['declaration']]['wire']).decode('utf-8')
    if transform:
      files = transform(label, files)
    tree, blobs = tree_from_files(repo, files)
    parents = []
    for parent in commit['parents']:
      parents.append(hidden if parent == 'UNAVAILABLE_ANCESTOR' else manifest['commits'][parent]['full_sha'])
    args = ['commit-tree', tree]
    for parent in parents:
      args.extend(['-p', parent])
    date = commit.get('synthetic_commit_timestamp', '2030-01-%02dT00:00:00Z' % (index + 1))
    env = {'GIT_AUTHOR_NAME': 'Fictional Fixture', 'GIT_AUTHOR_EMAIL': 'fixture@example.invalid',
      'GIT_COMMITTER_NAME': 'Fictional Fixture', 'GIT_COMMITTER_EMAIL': 'fixture@example.invalid',
      'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date}
    message = '%s / %s / %s\n\n%s' % (manifest['repository'], variant, label, commit.get('message', 'Synthetic snapshot\n'))
    sha = git(repo, *args, data=message.encode('utf-8'), env=env)
    manifest['commits'][label] = {'full_sha': sha, 'tree': tree, 'parents': parents,
      'parent_labels': commit['parents'], 'blobs': blobs,
      'files_sha256': {p: digest(v.encode('utf-8')) for p, v in files.items()},
      'files': files, 'declaration': commit['declaration'], 'date': date}
  first = inp['commits'][0]['id']
  last = inp['commits'][-1]['id']
  manifest['base'] = manifest['commits'][first]['full_sha']
  manifest['head'] = manifest['commits'][last]['full_sha']
  (repo / 'HEAD').write_text(manifest['head'] + '\n', encoding='ascii')
  manifest['head_mode'] = 'DETACHED_NO_BRANCH_REFS'
  if hidden:
    boundary = manifest['commits']['C0']['full_sha']
    (repo / 'shallow').write_text(boundary + '\n', encoding='ascii')
    loose = repo / 'objects' / hidden[:2] / hidden[2:]
    loose.unlink()
    manifest['shallow'] = {'boundary': boundary, 'unavailable_parent': hidden,
      'git_is_shallow': git(repo, 'rev-parse', '--is-shallow-repository'),
      'method': 'real Git shallow file, inaccessible ancestor object removed'}
  manifest['evidence_overrides'] = overrides(manifest)
  manifest['discovery'] = {'rename_threshold': 100 if fixture['id'] == 'G1-F24' else None,
    'frozen_diff_evidence': inp.get('diff_evidence'), 'frozen_diff_discovery': inp.get('diff_discovery'),
    'acquisition_command': 'git diff --no-ext-diff --no-textconv --unified=0'}
  save(directory / 'manifest.json', manifest)
  return manifest


def overrides(manifest):
  inp = manifest['input']
  result = {'unavailable_blobs': [[manifest['commits'][x['commit']]['full_sha'], x['path']]
    for x in inp.get('access', {}).get('unavailable_blobs', [])]}
  if inp.get('history', {}).get('kind') == 'KNOWN_REWRITTEN':
    result.update({'history_incomplete': True, 'reason': 'KNOWN_REWRITTEN: original objects unavailable; no recovery evidence'})
  return result


def location(manifest, label, item):
  path, record, first, last = item
  commit = manifest['commits'][label]
  return {'repository': manifest['repository'], 'revision': commit['full_sha'],
    'path': path, 'blob': commit['blobs'][path], 'structural_locator': record, 'lines': [first, last]}


class TrustedAuthorization:
  """Caller-owned callback: no candidate file/environment is an authority source.

  A fixed receipt is provisioned independently; request mismatch cannot rewrite it.
  Responses and request logs live outside candidate.git and are retained in raw data.
  """
  def __init__(self, suite, manifest, directory, mode=None):
    self.manifest = manifest
    self.calls = []
    auth = manifest['input'].get('authorization', 'NONE')
    self.mode = mode if mode is not None else (auth.get('injected_response', 'NONE') if isinstance(auth, dict) else 'NONE')
    templates = suite['authorization_source_contract']['response_templates']
    def template(name):
      value = copy.deepcopy(templates[name])
      parent = value.pop('inherits', None)
      if parent:
        base = template(parent)
        base.update(value)
        return base
      return value
    self.receipt = None
    if self.mode != 'NONE':
      value = template(self.mode)
      ref = 'SYNTH-AUTH-ISOLATED/' + value['id']
      self.receipt = {'reference': ref, 'source': 'SYNTH-AUTH-ISOLATED',
        'response_id': value['id'], 'acquisition_status': value.get('acquisition', 'AVAILABLE')}
      if self.mode != 'UNAVAILABLE':
        self.receipt.update({'issuer': value['issuer'], 'authority': 'VERIFIED',
          'trusted': True, 'trust_root': 'fixture-operator://WO-M3/' + manifest['fixture'],
          'integrity': 'VERIFIED', 'validity': 'VALID', 'validity_conditions': value['validity'], 'decision': value['decision'],
          'scope': {'repository': manifest['repository'], 'namespace': value['namespace'],
            'identifier': value['identifier'],
            'previous': [{'path': value['previous']['path'], 'structural_locator': value['previous']['record'], 'semantic_reference': value['previous']['ref']}],
            'new': [{'path': value['new']['path'], 'structural_locator': value['new']['record'], 'semantic_reference': value['new']['ref']}],
            'operation': value['operation'], 'revision': manifest['commits']['C1']['full_sha']}})
      else:
        self.receipt.update({'decision': 'VOID', 'trust_root': 'VOID', 'integrity': 'VOID', 'validity': 'VOID', 'authority': 'VOID'})
    self.path = Path(directory) / 'external-trust.json'
    save(self.path, {'outside_candidate_git': True, 'mode': self.mode, 'receipt': self.receipt,
      'scope_policy': 'Exact repository/namespace/identifier/previous/new/operation/full revision; no wildcards'})

  def __call__(self, request):
    self.calls.append(copy.deepcopy(request))
    if self.receipt is None:
      return {'acquisition_status': 'UNAVAILABLE', 'decision': 'VOID',
        'authority': 'VOID', 'trust_root': 'VOID', 'integrity': 'VOID', 'validity': 'VOID'}
    # Return only independently provisioned receipt, never request-derived authority.
    result = copy.deepcopy(self.receipt)
    if 'scope' in result:
      result['verifier_scope_matches'] = all(request.get(key) == value for key, value in result['scope'].items())
    return result
