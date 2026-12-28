#!/usr/bin/env python3
"""WO-M3 isolated Git known-answer suite. Expectations are never assessor input.

Only stdlib and local Git are used. Synthetic namespaces, declarations, authorities
and statements are deliberately unrelated to any production repository.
"""
from __future__ import annotations

import argparse
from collections import Counter
import copy
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
import unicodedata

FROZEN_SHA256 = '8218147dda2aaa10821267dfadab72c8bcecb87e7e1452a51adc2e0e41b7716b'
HERE = Path(__file__).resolve().parent
FROZEN = HERE / 'fixtures' / 'wo_g1_expectations.json'
REPOSITORY = 'fixture/repo'
MISSING = '<UNSUPPORTED_CHANNEL>'
SHA_RE = re.compile(r'^[0-9a-f]{40}$')
EVENT_OPERATIONS = {'CREATE', 'DELETE', 'RELOCATE', 'REASSIGN',
                    'RELOCATE_AND_REASSIGN', 'DUPLICATE',
                    'MULTIPLICITY_REDUCTION', 'AMBIGUOUS_TRANSITION'}


def canonical(value):
    return unicodedata.normalize('NFC', value).strip()


def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def verify_frozen():
    actual = hashlib.sha256(FROZEN.read_bytes()).hexdigest()
    if actual != FROZEN_SHA256:
        raise RuntimeError(f'frozen expectations changed: {actual}; expected {FROZEN_SHA256}')
    return json.loads(FROZEN.read_text(encoding='utf-8'))


def run_git(repo, *args, check=True, input=None, env=None):
    process = subprocess.run(['git', '-C', str(repo), *args], input=input,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, env=env)
    if check and process.returncode:
        raise RuntimeError(f'git {args!r} failed: {process.stderr.strip()}')
    return process


class GitFixture:
    def __init__(self, path, name):
        self.path = Path(path)
        self.path.mkdir(parents=True)
        self.name = name
        self.labels = {}
        self.acquisition = []
        self.removals = []
        self.tick = 0
        run_git(self.path, 'init', '-q', '-b', 'main')
        run_git(self.path, 'config', 'user.name', 'Synthetic Fixture Operator')
        run_git(self.path, 'config', 'user.email', 'fixture@example.invalid')
        run_git(self.path, 'config', 'core.autocrlf', 'false')
        run_git(self.path, 'config', 'commit.gpgsign', 'false')
        run_git(self.path, 'config', 'gc.auto', '0')

    def write(self, path, content):
        destination = self.path / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding='utf-8')

    def commit(self, label, message=None, parents=None):
        self.tick += 1
        timestamp = (datetime.datetime(2026, 12, 2, 20, 0, tzinfo=datetime.timezone.utc)
                     + datetime.timedelta(minutes=self.tick)).isoformat()
        env = dict(os.environ, GIT_AUTHOR_DATE=timestamp, GIT_COMMITTER_DATE=timestamp)
        run_git(self.path, 'add', '-A')
        message = (message or f'Synthetic {self.name} {label}') + (
            '\n\nAgent: synthetic fixture runner\nOperator: synthetic fixture owner\n'
            'Model: no model used\nRelayed-from: synthetic fixture request\n')
        if parents is None:
            run_git(self.path, 'commit', '-q', '--allow-empty', '-m', message, env=env)
            sha = run_git(self.path, 'rev-parse', 'HEAD').stdout.strip()
        else:
            tree = run_git(self.path, 'write-tree').stdout.strip()
            arguments = ['commit-tree', tree]
            for parent in parents:
                arguments += ['-p', self.labels.get(parent, parent)]
            sha = run_git(self.path, *arguments, input=message + '\n', env=env).stdout.strip()
            run_git(self.path, 'update-ref', 'refs/heads/main', sha)
            run_git(self.path, 'reset', '--hard', '-q', sha)
        self.labels[label] = sha
        run_git(self.path, 'update-ref', f'refs/fixtures/{label}', sha)
        return sha

    def checkout(self, label):
        run_git(self.path, 'checkout', '-q', '--detach', self.labels[label])

    def pin_evidence(self):
        evidence = []
        for label, sha in self.labels.items():
            commit = run_git(self.path, 'cat-file', '-p', sha, check=False)
            item = {'label': label, 'commit': sha, 'commit_object': commit.stdout,
                    'commit_available': commit.returncode == 0, 'blobs': []}
            tree = run_git(self.path, 'ls-tree', '-r', sha, check=False)
            item['tree_available'] = tree.returncode == 0
            for line in tree.stdout.splitlines():
                metadata, path = line.split('\t', 1)
                mode, kind, blob = metadata.split()
                if kind != 'blob':
                    continue
                content = run_git(self.path, 'cat-file', '-p', blob, check=False)
                item['blobs'].append({'path': path, 'blob_sha': blob,
                                      'available': content.returncode == 0,
                                      'content': content.stdout if content.returncode == 0 else 'VOID',
                                      'git_error': content.stderr.strip()})
            evidence.append(item)
        self.acquisition = evidence
        return evidence

    def remove_blob(self, revision, path):
        sha = run_git(self.path, 'rev-parse', f'{self.labels[revision]}:{path}').stdout.strip()
        object_path = self.path / '.git' / 'objects' / sha[:2] / sha[2:]
        if not object_path.is_file():
            raise RuntimeError('Required removal blob is not loose; cannot silently fake unavailable evidence')
        object_path.unlink()
        result = run_git(self.path, 'cat-file', '-e', sha, check=False)
        if result.returncode == 0:
            raise RuntimeError('Blob removal failed')
        self.removals.append({'channel': 'parent_blob', 'revision': self.labels[revision],
                              'path': path, 'blob_sha': sha, 'cat_file_exit': result.returncode})

    def shallow(self, boundary='P1'):
        sha = self.labels[boundary]
        depth = int(run_git(self.path, 'rev-list', '--count', 'HEAD', '^' + sha).stdout.strip()) + 1
        clone = self.path.with_name(self.path.name + '-depth-clone')
        process = subprocess.run(['git', 'clone', '-q', '--no-local', '--depth', str(depth),
                                  '--branch', 'main', str(self.path), str(clone)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if process.returncode:
            raise RuntimeError('Actual synthetic shallow clone failed: ' + process.stderr)
        if (clone / '.git' / 'shallow').read_text().strip() != sha:
            raise RuntimeError('Depth clone did not produce the prescribed P1 boundary')
        run_git(clone, 'remote', 'remove', 'origin')
        shutil.rmtree(self.path)
        clone.rename(self.path)
        hidden = run_git(self.path, 'rev-list', sha + '^', check=False)
        original = run_git(self.path, 'cat-file', '-e', self.labels['C0'], check=False)
        if original.returncode == 0:
            raise RuntimeError('Original assignment object unexpectedly available in shallow clone')
        self.removals.append({'channel': 'history', 'boundary': 'SHALLOW',
                              'boundary_commit': sha, 'clone_depth': depth,
                              'original_commit': self.labels['C0'], 'original_object_exit': original.returncode,
                              'pre_boundary_query_exit': hidden.returncode})

    def remove_history(self, boundary='P1'):
        boundary_sha = self.labels[boundary]
        parent_line = run_git(self.path, 'rev-list', '--parents', '-n', '1', boundary_sha).stdout.split()
        if len(parent_line) < 2:
            raise RuntimeError('Missing historical parent cannot be demonstrated')
        parent = parent_line[1]
        objects = [parent]
        for sha in objects:
            object_path = self.path / '.git' / 'objects' / sha[:2] / sha[2:]
            if not object_path.is_file():
                raise RuntimeError('History removal requires actual loose commit object')
            object_path.unlink()
        probe = run_git(self.path, 'cat-file', '-e', parent, check=False)
        self.removals.append({'channel': 'history', 'boundary': 'REWRITTEN_OR_INCOMPLETE',
                              'boundary_commit': boundary_sha, 'removed_commit': parent,
                              'cat_file_exit': probe.returncode})


def binding(statement='R-A', path='active/a.txt', identifier='X-001', namespace='X',
            status='active', dated_note=None, padding=0):
    return {'identifier': identifier, 'namespace': namespace, 'statement': statement,
            'path': path, 'status': status, 'dated_note': dated_note, 'padding': padding}


def scenario(case_id, variant=None):
    """Independent inputs: never read a case's expected projection or before/after."""
    config = {'initial': [binding()], 'steps': [[binding()]], 'approvals': [None],
              'base_label': 'P1', 'labels': ['C1'], 'declaration': {}, 'files': {},
              'variant': variant}
    number = int(case_id[-2:])
    group = case_id[3]
    if group == 'F':
        if number in (1, 26, 33):
            config['files'] = {1: {'prose/references.txt': 'A fictional reference mentions X-001.\n'}}
            if number == 26:
                config['files'] = {1: {'archive/quotation.txt': 'BEGIN X-001\nstatement: R-A\nEND\n'}}
            if number == 33:
                config['claims'] = True
                config['files'] = {1: {'archive/precedence.txt':
                    'CLAIM X-001\nasserted_date: 2026-12-01\nclaim: later document asserts earlier precedence\nEND_CLAIM\n'}}
        elif number == 2:
            config.update(initial=[], approvals=['APPROVED'], base_label='P1')
        elif number in (3, 19, 24, 34):
            config['steps'] = [[binding(path='active/b.txt')]]
            if number == 19:
                config['remove'] = 'shallow'
            if number == 34:
                config['remove'] = 'history'
        elif number in (4, 11, 12, 13, 14, 15, 16, 17, 23, 30):
            config['steps'] = [[binding('R-B')]]
            if number == 11:
                config['approvals'] = ['APPROVED']
            elif number == 13:
                config['approvals'] = ['wrong identifier']
            elif number == 14:
                config['approvals'] = ['wrong operation']
            elif number == 15:
                config['trailer_assertion'] = True
            elif number == 16:
                config['approvals'] = ['DENIED']
            elif number == 17:
                config['declaration']['remove_semantic'] = True
            elif number == 23:
                config['initial'] = [binding('R-A\nfictional unchanged continuation')]
                config['steps'] = [[binding('R-B\nfictional unchanged continuation')]]
            elif number == 30:
                config['approvals'] = ['APPROVED']
                config['remove'] = 'authority'
        elif number == 5:
            config['steps'] = [[binding('R-B', 'active/b.txt')]]
        elif number in (6, 25):
            config['steps'] = [[binding(), binding(path='active/b.txt')]]
        elif number == 7:
            config.update(steps=[[]], approvals=['APPROVED'])
        elif number == 8:
            config['initial'] = [binding(padding=9)]
            config['steps'] = [[binding(padding=19)]]
        elif number == 9:
            config['steps'] = [[binding(status='superseded', dated_note='2026-12-02: fictional status note')]]
        elif number == 10:
            config.update(steps=[[binding('R-B')], [binding()]], approvals=[None, None], labels=['C1', 'C2'], revert=True)
        elif number == 18:
            config['steps'] = [[binding(status='updated')]]
            config['remove'] = 'parent'
        elif number == 20:
            config['initial'] = [binding(), binding(path='active/b.txt')]
            config['steps'] = [[binding('R-B', 'active/c.txt'), binding('R-B', 'active/d.txt')]]
        elif number == 21:
            config['declaration']['remove_assignment'] = True
            config['files'] = {1: {'prose/references.txt': 'X-001\n'}}
        elif number == 22:
            config['migration'] = True
        elif number in (27, 28):
            config['merge'] = True
            config['steps'] = [[binding('R-B' if number == 28 else 'R-A')]]
            config['labels'] = ['M']
        elif number in (29, 32):
            config.update(steps=[[], [binding('R-B' if number == 32 else 'R-A')]],
                          approvals=['APPROVED', 'APPROVED'], labels=['C1', 'C2'])
        elif number == 31:
            config.update(steps=[[binding(path='active/b.txt')], [binding(path='active/c.txt')]],
                          approvals=[None, None], labels=['C1', 'C2'])
        elif number == 35:
            config['second_at_P1'] = binding('R-B', 'active/b.txt', namespace='X-ISOLATED')
            config['steps'] = [[binding(), config['second_at_P1']]]
            config['declaration']['second_namespace'] = True
    elif group == 'P':
        if number == 1:
            config['initial'] = [binding(path='active/area-a/a.txt')]
            config['steps'] = [[binding(path='active/area-b/a.txt')]]
        elif number == 2:
            config['initial'] = []
        elif number == 3:
            config['steps'] = [[]]
        elif number == 4:
            config.update(steps=[[binding('R-B', 'active/b.txt')]], approvals=['APPROVED'])
        elif number == 5:
            config['declaration']['absent'] = True
            config['files'] = {1: {'prose/references.txt': 'X-001\n'}}
        elif number in (6, 7, 8):
            alternate = {6: 'x-001', 7: 'Y-001', 8: 'X-1'}[number]
            config.update(steps=[[binding(), binding('R-B', 'active/b.txt', identifier=alternate)]],
                          approvals=['APPROVED'])
        elif number == 9:
            config.update(initial=[binding('R-A é')], steps=[[binding('R-A e\u0301')]])
        elif number == 10:
            config['steps'] = [[binding(' \tR-A\n ')]]
        elif number == 11:
            config['files'] = {1: {'labels/references.txt': 'X-001\nX-001\nX-001\n'}}
        elif number == 12:
            config.update(initial=[binding('R-A fictional')], steps=[[binding('R-A  fictional')]])
        elif number == 13:
            config['steps'] = [[binding('R-A\n2026-12-02: fictional new statement clause')]]
        elif number == 14:
            config.update(steps=[[binding('R-B')]], approvals=[variant])
        elif number == 15:
            config.update(steps=[[], [binding('R-B')]], approvals=['APPROVED', 'APPROVED'],
                          labels=['C1', 'C2'], base_label='C1')
    elif group == 'N':
        if number == 1:
            if variant == 'variant':
                config['files'] = {1: {'prose/unrelated.txt': 'Fictional unrelated narrative.\n'}}
        elif number == 2:
            config['initial'] = [binding(padding=9)]
            config['steps'] = [[binding(padding=109 if variant == 'variant' else 9)]]
        elif number == 3:
            config['second_at_P1'] = binding('R-B', 'active/a.txt', identifier='X-002')
            config['steps'] = [[config['second_at_P1'], binding()]]
        elif number == 4:
            config['initial_external'] = 'Fictional unrelated common line.\n' * 12
            config['steps_external'] = 'Fictional unrelated common line.\n' * 6 + 'Changed external prose.\n' * 6
            config['steps'] = [[binding(path='active/b.txt')]]
        elif number == 5:
            config.update(steps=[[binding('R-B')]], approvals=[variant])
        elif number == 6:
            if variant == 'variant':
                config.update(steps=[[binding('R-B')], [binding()]], approvals=[None, None],
                              labels=['C1', 'C2'], revert=True)
        elif number == 7:
            config.update(steps=[[binding('R-B')]], approvals=['APPROVED'])
        elif number == 8:
            config.update(steps=[[binding('R-B')]], approvals=['APPROVED'])
            if variant == 'semantic extraction rule':
                config['declaration']['remove_semantic'] = True
            elif variant == 'required parent blob':
                config['remove'] = 'parent'
            elif variant == 'pre-boundary original-assignment history':
                config['remove'] = 'shallow'
            elif variant == 'required approval authority evidence':
                config['remove'] = 'authority'
    else:
        raise ValueError(case_id)
    return config


# The concrete declaration/record/approval adapter is supplied below only after
# reading assignment-contract.md. No assumption about production syntax is made.

RECORD_PATTERN = (
    r'^BEGIN (?P<id>[A-Za-z]+-[0-9]+)\nstatement<<<\n'
    r'(?P<statement>.*?)\n>>>statement\n'
    r'status: (?P<status>[^\n]*)\ndated_note: (?P<dated_note>[^\n]*)\nEND\n')
CLAIM_PATTERN = (r'^CLAIM (?P<id>[A-Za-z]+-[0-9]+)\n'
                 r'asserted_date: (?P<claimed_date>[^\n]*)\n'
                 r'claim: (?P<claim>[^\n]*)\nEND_CLAIM\n')


def render_record(record):
    prefix = 'Fictional unrelated padding.\n' * record.get('padding', 0)
    return (prefix + 'BEGIN ' + record['identifier'] + '\nstatement<<<\n' + record['statement']
            + '\n>>>statement\nstatus: ' + record['status'] + '\ndated_note: '
            + (record.get('dated_note') or '') + '\nEND\n')


def fixture_declaration(config, authority_bytes):
    namespace = {'namespace': 'X', 'version': '1', 'kind': 'IDENTIFIER',
                 'paths': ['active/'], 'exclusions': ['archive/', 'examples/', 'labels/'],
                 'identifier_pattern': '[A-Za-z]+-[0-9]+', 'permitted_cardinality': 1,
                 'normalization': ['NFC', 'trim'],
                 'historical_retention': {'scope': 'all', 'identifier_reuse': 'forbidden'},
                 'assignment': {'adapter': 'regex', 'pattern': RECORD_PATTERN,
                                'flags': ['MULTILINE', 'DOTALL'], 'identifier_group': 'id',
                                'structural_rule': {'identifier_prefix': 'record:'},
                                'statement_group': 'statement',
                                'metadata_groups': ['status', 'dated_note']},
                 'references': {'paths': ['prose/', 'archive/', 'examples/'], 'exclusions': [],
                                'pattern': r'([A-Za-z]+-[0-9]+)', 'identifier_group': 1},
                 'authorization_requirements': {'CREATE': True, 'DELETE': True}}
    if config['declaration'].get('remove_semantic'):
        namespace['assignment'].pop('statement_group')
    if config['declaration'].get('remove_assignment'):
        namespace.pop('assignment')
    if config.get('claims'):
        namespace['claims'] = {'paths': ['active/', 'archive/'], 'exclusions': [],
                               'pattern': CLAIM_PATTERN, 'flags': ['MULTILINE'],
                               'identifier_group': 'id', 'claim_groups': ['claim', 'claimed_date']}
    namespaces = [namespace]
    if config['declaration'].get('second_namespace'):
        namespace['paths'] = ['active/a.txt']
        second = copy.deepcopy(namespace)
        second.update(namespace='X-ISOLATED', paths=['active/b.txt'])
        namespaces.append(second)
    label = {'namespace': 'LABEL', 'version': '1', 'kind': 'LABEL',
             'paths': ['labels/'], 'exclusions': [],
             'identifier_pattern': '[A-Za-z]+-[0-9]+', 'normalization': ['NFC', 'trim'],
             'historical_retention': {'scope': 'all', 'identifier_reuse': 'forbidden'},
             'references': {'paths': ['labels/'], 'exclusions': [],
                            'pattern': r'([A-Za-z]+-[0-9]+)', 'identifier_group': 1},
             'authorization_requirements': {}}
    namespaces.append(label)
    return {'schema_version': 1, 'version': 'fixture-v1', 'repository': REPOSITORY,
            'provenance': {'Agent': 'Synthetic declaration owner',
                           'request': 'WO-M3 synthetic isolated fixture'},
            'namespaces': namespaces, 'approvals': {'paths': ['approvals/'], 'exclusions': []},
            'authorities': [{'authority_id': 'fixture-owner', 'path': 'authority/owner.json',
                             'sha256': digest(authority_bytes)}]}


def scope_binding(records):
    if not records:
        return 'ABSENT'
    return sorted([{'path': record['path'],
                    'structural_locator': 'record:' + record['identifier'],
                    'statement_sha256': digest(canonical(record['statement']))}
                   for record in records],
                  key=lambda value: (value['path'], value['structural_locator'], value['statement_sha256']))


def approval_record(fixture, label, old, new, kind):
    """Approve actual separately committed Git transition, not expected values."""
    changed_ids = sorted(set(r['identifier'] for r in old + new))
    target = next((value for value in changed_ids
                   if scope_binding([r for r in old if r['identifier'] == value]) !=
                   scope_binding([r for r in new if r['identifier'] == value])), changed_ids[0])
    namespace = next(r['namespace'] for r in old + new if r['identifier'] == target)
    before = [r for r in old if r['identifier'] == target and r['namespace'] == namespace]
    after = [r for r in new if r['identifier'] == target and r['namespace'] == namespace]
    if not before:
        operation = 'CREATE'
    elif not after:
        operation = 'DELETE'
    elif before[0]['path'] != after[0]['path']:
        operation = ('RELOCATE' if canonical(before[0]['statement']) == canonical(after[0]['statement'])
                     else 'RELOCATE_AND_REASSIGN')
    else:
        operation = 'REASSIGN'
    transition = fixture.labels[label]
    parent = run_git(fixture.path, 'rev-parse', transition + '^').stdout.strip()
    result = {'schema_version': 1, 'approval_id': 'synthetic-' + label,
              'authority_id': 'fixture-owner', 'decision': 'DENIED' if kind == 'DENIED' else 'APPROVED',
              'date': '2026-12-02',
              'scope': {'repository': REPOSITORY, 'namespace': namespace, 'identifier': target,
                        'previous_binding': scope_binding(before), 'new_binding': scope_binding(after),
                        'operation': operation, 'revision_range': [transition, transition]},
              'provenance': {'Agent': 'fixture agent', 'Operator': 'fixture owner',
                             'Model': 'no model used; fixture self-report',
                             'Relayed-from': 'synthetic fixture owner', 'request': 'synthetic scoped request'},
              'reasoning': {'OBSERVED': 'Actual pinned synthetic bindings differ as recorded.',
                            'DERIVED': 'The declared synthetic transition needs this approval.',
                            'PROPOSED': 'Approve the exact pinned synthetic transition only.',
                            'why_old_binding_no_longer_holds': 'Synthetic request changes the declared binding.',
                            'falsifier': 'Any scope, digest or provenance mismatch falsifies applicability.'},
              'trigger_commit': parent, 'chain': [transition, parent]}
    if kind in ('wrong identifier', 'complete but wrong identifier'):
        result['scope']['identifier'] = 'X-002'
    elif kind == 'wrong operation':
        result['scope']['operation'] = 'RELOCATE'
        result['scope']['new_binding'] = scope_binding([binding(path='active/b.txt')])
    elif kind and kind.startswith('missing '):
        missing = kind[len('missing '):]
        provenance = {'Agent': 'Agent', 'Operator': 'Operator', 'Model self-report': 'Model',
                      'Relayed-from': 'Relayed-from', 'request it answers': 'request'}
        reasoning = {'OBSERVED block': 'OBSERVED', 'DERIVED block': 'DERIVED',
                     'PROPOSED block': 'PROPOSED', 'why old binding no longer holds': 'why_old_binding_no_longer_holds',
                     'falsifier': 'falsifier'}
        if missing == 'date':
            result.pop('date')
        elif missing in provenance:
            result['provenance'].pop(provenance[missing])
        elif missing in reasoning:
            result['reasoning'].pop(reasoning[missing])
        else:
            raise ValueError('Unknown independent approval defect ' + kind)
    elif kind == 'chain contains only short SHA or omits trigger':
        result['chain'] = [transition[:7]]
    elif kind == 'wrong repo scope':
        result['scope']['repository'] = 'fictional/other'
    elif kind == 'wrong namespace scope':
        result['scope']['namespace'] = 'X-OTHER'
    elif kind == 'wrong previous binding scope':
        result['scope']['previous_binding'] = scope_binding([binding('R-B')])
    elif kind == 'wrong new binding scope':
        result['scope']['new_binding'] = scope_binding([binding('R-A')])
    elif kind == 'revision range excludes C1':
        result['scope']['revision_range'] = [parent, parent]
    return result


def write_state(fixture, records, external='', claims=False):
    active = fixture.path / 'active'
    if active.exists():
        shutil.rmtree(active)
    grouped = {}
    for record in records:
        grouped.setdefault(record['path'], []).append(render_record(record))
    for path, pieces in grouped.items():
        content = external + ''.join(pieces)
        if claims and path == 'active/a.txt':
            content += ('CLAIM X-001\nasserted_date: 2026-12-02\n'
                        'claim: earlier demonstrated assignment\nEND_CLAIM\n')
        fixture.write(path, content)


def build_fixture(root, case_id, variant=None):
    config = scenario(case_id, variant)
    name = case_id + (('-' + re.sub(r'[^A-Za-z0-9]+', '-', variant).strip('-')) if variant else '')
    fixture = GitFixture(Path(root) / name, case_id)
    authority = {'authority_id': 'fixture-owner', 'authorized': True,
                 'repository': REPOSITORY, 'namespaces': ['X', 'X-ISOLATED'],
                 'operations': ['CREATE', 'DELETE', 'REASSIGN', 'RELOCATE_AND_REASSIGN']}
    authority_bytes = json.dumps(authority, indent=2, ensure_ascii=False) + '\n'
    fixture.write('authority/owner.json', authority_bytes)
    declaration = fixture_declaration(config, authority_bytes)
    if not config['declaration'].get('absent'):
        fixture.write('ASSIGNMENT_DECLARATIONS.json', json.dumps(declaration, indent=2) + '\n')
    fixture.write('README.txt', 'This repository is entirely synthetic fixture evidence.\n')
    fixture.commit('ROOT')
    write_state(fixture, config['initial'], config.get('initial_external', ''), config.get('claims', False))
    fixture.commit('C0')
    if config['initial'] and not config['declaration'].get('absent'):
        for index, record in enumerate(config['initial']):
            approval = approval_record(fixture, 'C0', [], [record], 'APPROVED')
            fixture.write(f'approvals/origin-{index}.json', json.dumps(approval, indent=2) + '\n')
        fixture.commit('A-C0')
    current = copy.deepcopy(config['initial'])
    if config.get('second_at_P1'):
        current.append(config['second_at_P1'])
        write_state(fixture, current, claims=config.get('claims', False))
    if config.get('remove') == 'history':
        declaration['history'] = {'required_commits': [fixture.labels['C0']]}
        fixture.write('ASSIGNMENT_DECLARATIONS.json', json.dumps(declaration, indent=2) + '\n')
        shutil.rmtree(fixture.path / 'approvals')
        fixture.commit('P1', parents=[])
    else:
        fixture.commit('P1')
    if config.get('second_at_P1'):
        approval = approval_record(fixture, 'P1', config['initial'], current, 'APPROVED')
        fixture.write('approvals/second-origin.json', json.dumps(approval, indent=2) + '\n')
        fixture.commit('A-P1')
    if config.get('merge'):
        fixture.labels['P1-base'] = fixture.labels['P1']
        run_git(fixture.path, 'update-ref', 'refs/fixtures/P1-base', fixture.labels['P1'])
        fixture.checkout('P1')
        fixture.write('branch-one.txt', 'Fictional branch one.\n')
        fixture.commit('P1-branch')
        fixture.labels['P1'] = fixture.labels['P1-branch']
        run_git(fixture.path, 'update-ref', 'refs/fixtures/P1', fixture.labels['P1'])
        fixture.checkout('A-C0')
        fixture.write('branch-two.txt', 'Fictional branch two.\n')
        fixture.commit('P2')
        fixture.checkout('P1')
        fixture.write('branch-two.txt', 'Fictional branch two.\n')
        write_state(fixture, config['steps'][0])
        fixture.commit('M', parents=['P1', 'P2'])
        config['base_label'] = 'C0'
    else:
        for index, (label, records, approval_kind) in enumerate(
                zip(config['labels'], config['steps'], config['approvals']), 1):
            if config.get('revert') and index == 2:
                run_git(fixture.path, 'revert', '--no-commit', fixture.labels['C1'])
            else:
                write_state(fixture, records, config.get('steps_external', ''), config.get('claims', False))
            for path, content in config['files'].get(index, {}).items():
                fixture.write(path, content)
            if config.get('migration'):
                weakened = copy.deepcopy(declaration)
                weakened['version'] = 'fixture-v2'
                weakened['namespaces'][0]['paths'] = ['hidden/']
                weakened['namespaces'][0]['exclusions'].append('active/')
                fixture.write('ASSIGNMENT_DECLARATIONS.json', json.dumps(weakened, indent=2) + '\n')
            message = None
            if config.get('trailer_assertion'):
                message = 'Synthetic reassignment\n\nOwner-approval: asserted-only synthetic owner approval'
            fixture.commit(label, message)
            if approval_kind and approval_kind != 'NONE':
                approval = approval_record(fixture, label, current, records, approval_kind)
                fixture.write(f'approvals/transition-{index}.json', json.dumps(approval, indent=2) + '\n')
                fixture.commit('A-' + label)
            current = copy.deepcopy(records)
    fixture.labels['HEAD'] = run_git(fixture.path, 'rev-parse', 'HEAD').stdout.strip()
    fixture.base = fixture.labels[config['base_label']]
    fixture.head = fixture.labels['HEAD']
    # Capture pre-removal proof and then measure actual impaired Git objects.
    fixture.pre_removal_evidence = fixture.pin_evidence() if config.get('remove') else []
    if config.get('remove') == 'parent':
        fixture.remove_blob(config['base_label'], 'active/a.txt')
    elif config.get('remove') == 'shallow':
        fixture.shallow()
    elif config.get('remove') == 'history':
        removed = fixture.labels['C0']
        object_path = fixture.path / '.git' / 'objects' / removed[:2] / removed[2:]
        if not object_path.is_file():
            raise RuntimeError('Original commit removal must remove an actual loose object')
        object_path.unlink()
        probe = run_git(fixture.path, 'cat-file', '-e', removed, check=False)
        fixture.removals.append({'channel': 'history', 'boundary': 'REWRITTEN_OR_INCOMPLETE',
                                 'boundary_commit': fixture.labels['P1'], 'removed_commit': removed,
                                 'independently_pinned_required_commit': removed, 'cat_file_exit': probe.returncode})
    elif config.get('remove') == 'authority':
        fixture.remove_blob(config['base_label'], 'authority/owner.json')
        fixture.removals[-1]['channel'] = 'authorization_authority'
    fixture.pin_evidence()
    fixture.diff_evidence = []
    for threshold in ('20%', '50%', '100%'):
        result = run_git(fixture.path, 'diff', '--name-status', '-M' + threshold,
                         '-C' + threshold, '--find-copies-harder', fixture.base, fixture.head, check=False)
        hunk = run_git(fixture.path, 'diff', '--unified=0', fixture.base, fixture.head, check=False)
        fixture.diff_evidence.append({'rename_threshold': threshold, 'name_status': result.stdout,
                                      'exit': result.returncode, 'stderr': result.stderr.strip(),
                                      'zero_context_diff': hunk.stdout})
    return fixture


def codes(items):
    result = []
    for item in items or []:
        if isinstance(item, str):
            result.append(item)
        elif isinstance(item, dict):
            value = item.get('code', item.get('finding', item.get('kind')))
            if value:
                result.append(value)
    return sorted(set(result))


def stable_unique(items):
    seen, result = set(), []
    for item in items:
        key = json.dumps(item, sort_keys=True, ensure_ascii=False)
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def get_field(record, key):
    return record.get(key, MISSING) if isinstance(record, dict) else MISSING


def count_projection(record):
    names = {'before': 'counts_before', 'after': 'counts_after',
             'signed_difference': 'signed_difference', 'added_occurrences': 'added_occurrences',
             'removed_occurrences': 'removed_occurrences', 'maximum_active': 'permitted_cardinality'}
    return {target: get_field(record, source) for target, source in names.items()}


def comparison_relation(before, after, field=None):
    if not isinstance(before, list) or not isinstance(after, list):
        return MISSING
    if field:
        if any(field not in value for value in before + after):
            return MISSING
        before, after = [value[field] for value in before], [value[field] for value in after]
    return 'EQUAL' if before == after else 'DIFFERENT'


def semantic_strings(values, key='raw'):
    if not isinstance(values, list) or any(key not in item for item in values):
        return MISSING
    strings = [item[key] for item in values]
    return strings[0] if len(strings) == 1 else strings


def location_identity(value):
    if not isinstance(value, list):
        return MISSING
    if any('path' not in item or 'structural_locator' not in item for item in value):
        return MISSING
    return sorted((item['path'], item['structural_locator']) for item in value)


def history_identifiers(raw, namespace='X', identifier='X-001'):
    items = raw.get('history', {}).get('identifiers', [])
    if isinstance(items, dict):
        items = list(items.values())
    if not isinstance(items, list):
        return MISSING
    return next((item for item in items if item.get('namespace') == namespace and
                 item.get('identifier') == identifier), MISSING)


def derive_event(record):
    result = {'commit': get_field(record, 'transition_commit'),
              'operation': get_field(record, 'operation'),
              'namespace': get_field(record, 'namespace'), 'identifier': get_field(record, 'identifier'),
              'authorization_status': get_field(record, 'authorization_status'),
              'gate_disposition': get_field(record, 'gate_disposition'),
              'original_assignment_commit': get_field(record, 'original_assignment_commit'),
              'counts': count_projection(record)}
    for target, source in [('previous_referent', 'previous_semantic_reference'),
                           ('new_referent', 'new_semantic_reference')]:
        result[target] = semantic_strings(record.get(source))
    if 'introduced_by_merge_result' in record:
        result['introduced_by_merge_result'] = record['introduced_by_merge_result']
    return result


def aggregate_authorization(records):
    values = [record.get('authorization_status', MISSING) for record in records]
    for value in ('EXPLICITLY_DENIED', 'INVALID_SCOPE', 'VERIFIED', 'VOID'):
        if value in values:
            return value
    return MISSING


def project(raw, fixture):
    """Project the real API. Missing channels remain missing, never constant true."""
    records = raw.get('records', [])
    relevant_commits = {fixture.labels[label] for label in ('C1', 'C2', 'M') if label in fixture.labels}
    selected = [record for record in records if record.get('transition_commit') in relevant_commits]
    selected = [record for record in selected if record.get('namespace') != 'LABEL']
    if not selected:
        selected = [record for record in records if record.get('namespace') != 'LABEL']
    primary = [record for record in selected if record.get('namespace') == 'X' and record.get('identifier') == 'X-001']
    if not primary:
        primary = selected[:1]
    first = primary[0] if primary else {}
    last = primary[-1] if primary else {}
    result = {key: raw.get(key, MISSING) for key in ('configuration_status', 'coverage_status',
              'assessment_status', 'gate_disposition', 'blocking', 'declaration_migration')}
    result.update(operation=get_field(last, 'operation'), authorization_status=aggregate_authorization(selected),
                  counts=count_projection(last), original_assignment_commit=get_field(last, 'original_assignment_commit'),
                  earliest_observed_assignment_commit=get_field(last, 'earliest_observed_assignment_commit'),
                  first_identifier_assignment_commit=get_field(last, 'first_identifier_assignment_commit'))
    if len(primary) > 1:
        result['counts']['before'] = get_field(first, 'counts_before')
        result['counts']['after'] = get_field(last, 'counts_after')
        before, after = result['counts']['before'], result['counts']['after']
        result['counts']['signed_difference'] = after - before if isinstance(before, int) and isinstance(after, int) else 'VOID'
    events = stable_unique([derive_event(record) for record in selected
                            if record.get('operation') in EVENT_OPERATIONS])
    result['operations'] = [event['operation'] for event in events] or [record.get('operation', MISSING) for record in selected]
    result['findings'] = sorted(set(codes(raw.get('findings', [])) +
                                    codes([item for record in selected for item in record.get('findings', [])])))
    if 'NEAR_DUPLICATE' in result['findings']:
        result['operation'] = 'NEAR_DUPLICATE'
    elif result['operation'] == 'NO_CHANGE' and any(
            record.get('namespace') == 'LABEL' and record.get('operation') == 'REFERENCE_ONLY'
            and record.get('transition_commit') in relevant_commits
            and record.get('reference_counts', {}).get('before') != record.get('reference_counts', {}).get('after')
            for record in records):
        result['operation'] = 'REFERENCE_ONLY'
    result['unresolved_fields'] = sorted(set(raw.get('unresolved_fields', []) +
                                            [item for record in primary for item in record.get('unresolved_fields', [])]))
    previous = get_field(first, 'previous_semantic_reference')
    new = get_field(last, 'new_semantic_reference')
    previous_location = get_field(first, 'previous_assignment_location')
    new_location = get_field(last, 'new_assignment_location')
    result.update(previous_semantic_reference=previous, new_semantic_reference=new,
                  semantic_references='VOID' if previous == 'VOID' and new == 'VOID' else {'previous': previous, 'new': new},
                  previous_assignment=previous_location, new_assignment=new_location,
                  previous_raw_statement=semantic_strings(previous), new_raw_statement=semantic_strings(new),
                  statement_digest_relation=comparison_relation(previous, new, 'sha256'),
                  canonical_statement_digest_relation=comparison_relation(previous, new, 'sha256'),
                  endpoint_statement_digest_relation=comparison_relation(previous, new, 'sha256'),
                  raw_statement_relation=comparison_relation(previous, new, 'raw'))
    before_identity, after_identity = location_identity(previous_location), location_identity(new_location)
    result['structural_location_relation'] = ('EQUAL' if before_identity == after_identity else 'DIFFERENT') if MISSING not in (before_identity, after_identity) else MISSING
    before_canonical, after_canonical = semantic_strings(previous, 'canonical'), semantic_strings(new, 'canonical')
    result['canonical_statement_each_side'] = before_canonical if before_canonical == after_canonical and before_canonical != MISSING else MISSING
    if isinstance(previous, list) and isinstance(new, list):
        result['semantic_reassignment'] = comparison_relation(previous, new, 'sha256') == 'DIFFERENT'
        result['internal_whitespace_collapsed'] = any(item.get('canonical') != canonical(item['raw']) for item in previous + new if 'raw' in item)
    result['invalid_scope_fields'] = sorted(set(item for record in selected for item in record.get('invalid_scope_fields', [])))
    if 'candidate_pairings' in last:
        old_locations = last.get('previous_assignment_location')
        new_locations = last.get('new_assignment_location')
        symbolic_old = {'active/a.txt': 'old-1', 'active/b.txt': 'old-2'}
        symbolic_new = {'active/c.txt': 'new-1', 'active/d.txt': 'new-2'}
        normalized_pairings = []
        for pairing in last['candidate_pairings']:
            normalized = []
            for edge in pairing:
                old, new_index = edge.get('old'), edge.get('new')
                if isinstance(old, int) and isinstance(new_index, int) and isinstance(old_locations, list) and isinstance(new_locations, list):
                    normalized.append({'old': symbolic_old.get(old_locations[old]['path'], MISSING),
                                       'new': symbolic_new.get(new_locations[new_index]['path'], MISSING)})
                else:
                    normalized.append(edge)
            normalized_pairings.append(normalized)
        result['candidate_pairings'] = normalized_pairings
        result['pairing_selected'] = last.get('pairing_selected', MISSING)
    if 'authorization_required' in last:
        result['relocation_approval_required'] = last['authorization_required']
    authorization_references = [record.get('authorization_reference', MISSING) for record in primary]
    result['authorization_reference_preserved'] = (any(value not in (MISSING, 'VOID', 'ABSENT', None, []) for value in authorization_references)
                                                   if primary else MISSING)
    if primary and all('authorization_status' in record for record in primary):
        result['authorization_is_denial'] = any(record['authorization_status'] == 'EXPLICITLY_DENIED' for record in primary)
        result['incomplete_is_explicit_denial'] = result['authorization_is_denial']
    result['structural_operations'] = stable_unique([{'identifier': record.get('identifier', MISSING),
                                                     'operation': record.get('operation', MISSING)} for record in selected])
    result['identifier_counts'] = stable_unique([{'identifier': record.get('identifier', MISSING),
                                                 **{key: value for key, value in count_projection(record).items()
                                                    if key in ('before', 'after', 'signed_difference')}} for record in selected])
    result['identifier_projections'] = stable_unique([{'identifier': record.get('identifier', MISSING),
                                                       'operation': record.get('operation', MISSING),
                                                       'counts': count_projection(record),
                                                       'original_assignment_commit': record.get('original_assignment_commit', MISSING)} for record in selected])
    result['namespace_projections'] = stable_unique([{'namespace': record.get('namespace', MISSING),
                                                      'operation': record.get('operation', MISSING),
                                                      'counts': count_projection(record),
                                                      'original_assignment_commit': record.get('original_assignment_commit', MISSING),
                                                      **({'reference_counts': record['reference_counts']} if 'reference_counts' in record else {})}
                                                     for record in records if record.get('transition_commit') == fixture.labels.get('C1')
                                                     and record.get('identifier') != 'VOID'])
    result['parent_projections'] = stable_unique([{'parent': record.get('parent_commit', MISSING),
                                                   'operation': record.get('operation', MISSING),
                                                   'counts': count_projection(record)} for record in selected
                                                  if record.get('transition_commit') == fixture.labels.get('M')])
    result['history'] = {'events': events, 'boundary': raw.get('history', {}).get('boundary', MISSING)}
    identity = history_identifiers(raw)
    if isinstance(identity, dict):
        # The contract's history keys are carried, not inferred from endpoints.
        for key in ('retirement_boundary', 'original_episodes', 'origins', 'episodes',
                    'first_identifier_assignment_commit', 'earlier_authorization_inherited',
                    'previous_authorization_inherited'):
            if key in identity:
                result['history'][key] = identity[key]
        if 'first_identifier_assignment_commit' in identity and result['first_identifier_assignment_commit'] == MISSING:
            result['first_identifier_assignment_commit'] = identity['first_identifier_assignment_commit']
    for key in ('inherited_creation_count', 'merge_introduced_creation_count', 'merge_result'):
        if key in raw.get('history', {}):
            result['history'][key] = raw['history'][key]
    if events:
        result['history']['transient_violation_retained'] = any(event['gate_disposition'] == 'HOLD' for event in events[:-1])
    if 'M' in fixture.labels:
        result['history']['merge_result'] = fixture.labels['M'] if any(record.get('transition_commit') == fixture.labels['M'] for record in records) else MISSING
    result['_records'] = records
    result['_selected_records'] = selected
    result['_primary_records'] = primary
    result['_raw_history'] = raw.get('history', {})
    result['_declarations'] = raw.get('declarations', MISSING)
    result['_raw_findings'] = raw.get('findings', []) + [item for record in records for item in record.get('findings', [])]
    return result


def evidence_integrity(raw, fixture):
    failures = []
    index = {(item['commit'], blob['path']): blob for item in fixture.acquisition for blob in item['blobs']}
    for position, record in enumerate(raw.get('records', [])):
        label = f'records[{position}]'
        for field in ('parent_commit', 'transition_commit'):
            sha = record.get(field)
            if sha != 'VOID' and not (isinstance(sha, str) and SHA_RE.fullmatch(sha)):
                failures.append(f'{label}.{field}: not a full SHA/VOID: {sha!r}')
        for field in ('original_assignment_commit', 'earliest_observed_assignment_commit', 'first_identifier_assignment_commit'):
            sha = record.get(field, MISSING)
            if sha not in ('VOID', 'ABSENT', MISSING):
                if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
                    failures.append(f'{label}.{field}: not full SHA: {sha!r}')
                elif run_git(fixture.path, 'cat-file', '-e', sha + '^{commit}', check=False).returncode:
                    failures.append(f'{label}.{field}: cites unavailable commit {sha}')
        for side, revision_field in [('previous', 'parent_commit'), ('new', 'transition_commit')]:
            locations = record.get(side + '_assignment_location')
            semantics = record.get(side + '_semantic_reference')
            if not isinstance(locations, list):
                continue
            for occurrence, location in enumerate(locations):
                required = ('repository', 'revision', 'path', 'blob_sha', 'structural_locator')
                for field in required:
                    if field not in location:
                        failures.append(f'{label}.{side}_location[{occurrence}]: missing {field}')
                revision = location.get('revision', location.get('revision_sha'))
                if revision != record.get(revision_field):
                    failures.append(f'{label}.{side}_location: revision does not pin actual parent/transition')
                blob = index.get((revision, location.get('path')))
                if not blob or not blob['available']:
                    failures.append(f'{label}.{side}_location: unavailable source cited as acquired')
                    continue
                if location.get('blob_sha') != blob['blob_sha']:
                    failures.append(f'{label}.{side}_location: blob SHA mismatch')
                if location.get('repository') != REPOSITORY:
                    failures.append(f'{label}.{side}_location: repository identity mismatch')
                if isinstance(semantics, list) and occurrence < len(semantics):
                    semantic = semantics[occurrence]
                    if not all(key in semantic for key in ('raw', 'canonical', 'sha256')):
                        failures.append(f'{label}.{side}_semantic[{occurrence}]: missing raw/canonical/digest')
                        continue
                    if canonical(semantic['raw']) != semantic['canonical'] or digest(semantic['canonical']) != semantic['sha256']:
                        failures.append(f'{label}.{side}_semantic[{occurrence}]: digest/canonical evidence mismatch')
                    extracted = [match.groupdict() for match in re.finditer(RECORD_PATTERN, blob['content'], re.MULTILINE | re.DOTALL)]
                    matches = [match for match in extracted if match['id'] == record.get('identifier')
                               and 'record:' + match['id'] == location.get('structural_locator')
                               and match['statement'] == semantic['raw']]
                    if not matches:
                        failures.append(f'{label}.{side}_semantic[{occurrence}]: raw field not extracted from cited full Git blob')
        before, after = record.get('counts_before'), record.get('counts_after')
        if isinstance(before, int) and isinstance(after, int) and record.get('signed_difference') != after - before:
            failures.append(f'{label}: signed multiplicity does not equal complete after minus before')
        binding_counters = []
        for side, total in [('previous', before), ('new', after)]:
            locations = record.get(side + '_assignment_location')
            references = record.get(side + '_semantic_reference')
            if isinstance(locations, list) and total != len(locations):
                failures.append(f'{label}.{side}: location multiplicity does not match total')
            if locations == 'ABSENT' and total != 0:
                failures.append(f'{label}.{side}: ABSENT is inconsistent with nonzero/VOID total')
            if locations == 'ABSENT' and references == 'ABSENT':
                binding_counters.append(Counter())
            elif isinstance(locations, list) and isinstance(references, list) and len(locations) == len(references):
                binding_counters.append(Counter((location.get('path'), location.get('structural_locator'), reference.get('sha256'))
                                                for location, reference in zip(locations, references)))
        if len(binding_counters) == 2:
            old_counter, new_counter = binding_counters
            if record.get('added_occurrences') != sum((new_counter - old_counter).values()):
                failures.append(f'{label}: added occurrences not supported by complete canonical Git bindings')
            if record.get('removed_occurrences') != sum((old_counter - new_counter).values()):
                failures.append(f'{label}: removed occurrences not supported by complete canonical Git bindings')
        for evidence in record.get('evidence_references', []):
            if not isinstance(evidence, dict) or not {'revision', 'path', 'blob_sha'}.issubset(evidence):
                failures.append(f'{label}: evidence reference lacks pinned revision/path/blob')
                continue
            source = index.get((evidence['revision'], evidence['path']))
            if not source or not source['available'] or source['blob_sha'] != evidence['blob_sha']:
                failures.append(f'{label}: evidence reference is not recoverable from saved measured Git input')
        references = record.get('authorization_reference')
        verified_candidates = []
        if isinstance(references, list):
            for reference in references:
                evidence = reference.get('evidence', {})
                source = index.get((evidence.get('revision'), evidence.get('path')))
                if not source or not source['available'] or evidence.get('blob_sha') != source['blob_sha']:
                    failures.append(f'{label}: approval carrier is not pinned to an available committed Git blob')
                    continue
                try:
                    acquired_approval = json.loads(source['content'])
                except json.JSONDecodeError:
                    acquired_approval = None
                approval = reference.get('approval')
                if approval != acquired_approval:
                    failures.append(f'{label}: returned approval differs from committed carrier content')
                if record.get('authorization_status') == 'VERIFIED' and isinstance(approval, dict):
                    scope = approval.get('scope', {})
                    exact = all(scope.get(key) == record.get(key) for key in (
                        'repository', 'namespace', 'identifier', 'operation', 'previous_binding', 'new_binding'))
                    authority_evidence = reference.get('authority_evidence', {})
                    authority_source = index.get((authority_evidence.get('revision'), authority_evidence.get('path'))) if isinstance(authority_evidence, dict) else None
                    chain = approval.get('chain', [])
                    full_chain = bool(chain) and all(isinstance(sha, str) and SHA_RE.fullmatch(sha) for sha in chain)
                    if full_chain:
                        full_chain = all(run_git(fixture.path, 'merge-base', '--is-ancestor', second, first, check=False).returncode == 0
                                         for first, second in zip(chain, chain[1:]))
                    if exact and approval.get('decision') == 'APPROVED' and full_chain and authority_source and authority_source['available']:
                        declaration_source = index.get((fixture.base, 'ASSIGNMENT_DECLARATIONS.json'))
                        authority_pins = json.loads(declaration_source['content']).get('authorities', []) if declaration_source else []
                        pinned = any(pin.get('authority_id') == approval.get('authority_id') and pin.get('path') == authority_evidence.get('path')
                                     and pin.get('sha256') == digest(authority_source['content']) for pin in authority_pins)
                        verified_candidates.append(pinned and authority_evidence.get('revision') == fixture.base)
            if record.get('authorization_status') == 'VERIFIED' and not any(verified_candidates):
                failures.append(f'{label}: VERIFIED lacks independently BASE-pinned authority and exact committed full-SHA approval')
    for identity in raw.get('history', {}).get('identifiers', []):
        for episode in identity.get('episodes', []):
            origin = episode.get('origin')
            locations = episode.get('assignment_locations')
            semantics = episode.get('semantic_references')
            if origin == 'VOID':
                if raw.get('history', {}).get('boundary') == 'COMPLETE' and episode.get('coverage_status') != 'PARTIAL':
                    failures.append('VOID history episode has no declared incomplete origin channel')
                origin = episode.get('earliest_observed_assignment_commit', identity.get('earliest_observed_assignment_commit'))
            if not isinstance(origin, str) or not SHA_RE.fullmatch(origin) or not isinstance(locations, list):
                failures.append('history episode lacks a full-SHA demonstrated origin or earliest-observed source')
                continue
            for position, location in enumerate(locations):
                source = index.get((origin, location.get('path')))
                if location.get('revision') != origin or not source or not source['available'] or source['blob_sha'] != location.get('blob_sha'):
                    failures.append('history episode original binding is not recoverable from its claimed Git origin')
                    continue
                matches = [match for match in re.finditer(RECORD_PATTERN, source['content'], re.MULTILINE | re.DOTALL)
                           if match.group('id') == identity.get('identifier')]
                if not matches:
                    failures.append('history episode identifier absent from the actual origin blob')
                if isinstance(semantics, list) and position < len(semantics) and isinstance(semantics[position], dict):
                    semantic = semantics[position]
                    if not any(match.group('statement') == semantic.get('raw') for match in matches):
                        failures.append('history episode referent raw text differs from actual origin Git content')
                    if semantic.get('canonical') != canonical(semantic.get('raw', '')) or semantic.get('sha256') != digest(semantic.get('canonical', '')):
                        failures.append('history episode canonical statement digest is not supported by raw origin evidence')
    return failures


def all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from all_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from all_strings(item)


def find_key(value, key):
    found = []
    if isinstance(value, dict):
        if key in value:
            found.append(value[key])
        for item in value.values():
            found.extend(find_key(item, key))
    elif isinstance(value, list):
        for item in value:
            found.extend(find_key(item, key))
    return found


def enrich(projected, raw, fixture):
    selected = projected['_selected_records']
    primary = projected['_primary_records']
    statements = (projected.get('previous_semantic_reference'), projected.get('new_semantic_reference'))
    locations = (projected.get('previous_assignment'), projected.get('new_assignment'))
    integrity = evidence_integrity(raw, fixture)
    projected['_integrity_failures'] = integrity
    if primary and all(isinstance(value, list) for value in statements + locations):
        acquired = not integrity and all(item.get('extraction_rule') not in (None, MISSING, 'VOID')
                                        for values in statements for item in values)
        projected['semantic_acquisition'] = {'complete_blobs_verified': acquired,
                                            'zero_context_diff': fixture.diff_evidence[1]['zero_context_diff']}
        projected['continuity_evidence'] = {'complete_bindings_verified': acquired,
                                            'canonical_equal': projected['statement_digest_relation'] == 'EQUAL'}
    declaration_blob = next((blob for item in fixture.acquisition if item['commit'] == fixture.base
                             for blob in item['blobs'] if blob['path'] == 'ASSIGNMENT_DECLARATIONS.json'
                             and blob['available']), None)
    raw_declarations = projected['_declarations']
    if declaration_blob and raw_declarations != MISSING:
        declaration = json.loads(declaration_blob['content'])
        declaration_strings = set(all_strings(raw_declarations))
        # A source reference must pin BASE and the exact declaration digest/blob.
        pinned = fixture.base in declaration_strings and (
            declaration_blob['blob_sha'] in declaration_strings or digest(declaration_blob['content']) in declaration_strings)
        projected['declaration_used_for_assignment_detection'] = {
            'version': declaration['version'], 'trusted_base_pinned': pinned}
        exclusions = [path for namespace in declaration['namespaces'] if namespace['namespace'] == 'X'
                      for path in namespace['exclusions']]
        projected['exclusion_evidence'] = {'trusted_base_pinned': pinned, 'exclusions': exclusions}
        requirements = [namespace['authorization_requirements'] for namespace in declaration['namespaces']
                        if namespace['namespace'] == 'X']
        projected['hold_basis'] = {'declared_requirements': requirements,
                                  'authorization_required': [record.get('authorization_required', MISSING) for record in primary],
                                  'trusted_base_pinned': pinned}
    if selected:
        projected['cardinality_violation'] = 'CARDINALITY_VIOLATION' in projected['findings']
        namespace_ids = {(record.get('namespace'), record.get('identifier')) for record in selected}
        namespaces = {namespace for namespace, identifier in namespace_ids if identifier == 'X-001'}
        if {'X', 'X-ISOLATED'}.issubset(namespaces):
            projected['cross_namespace_collision'] = any('COLLISION' in code or code == 'NEAR_DUPLICATE'
                                                          for code in projected['findings'])
        head_blobs = next((item['blobs'] for item in fixture.acquisition if item['commit'] == fixture.head), [])
        source_ids = {match.group('id') for blob in head_blobs if blob['available'] and blob['path'].startswith('active/')
                      for match in re.finditer(RECORD_PATTERN, blob['content'], re.MULTILINE | re.DOTALL)}
        observed_ids = {record.get('identifier') for record in selected if record.get('namespace') == 'X'
                        and isinstance(record.get('new_assignment_location'), list) and record['new_assignment_location']}
        if source_ids and observed_ids:
            projected['literal_identifiers_preserved'] = observed_ids == source_ids
            projected['identifiers_collapsed'] = len(observed_ids) < len(source_ids)
        if 'NEAR_DUPLICATE' in projected['findings']:
            near = [item for item in projected['_raw_findings'] if isinstance(item, dict)
                    and item.get('code', item.get('kind')) == 'NEAR_DUPLICATE']
            pairs = [item.get('identifiers', item.get('pair', MISSING)) for item in near]
            dimensions = [item.get('dimension', MISSING) for item in near]
            if pairs and pairs[0] != MISSING:
                projected['near_duplicate_pair'] = pairs[0]
            if dimensions and dimensions[0] != MISSING:
                projected['near_duplicate_dimension'] = dimensions[0]
            projected['finding_erased_by_creation_approval'] = not (
                projected['gate_disposition'] == 'HOLD' and aggregate_authorization(selected) == 'VERIFIED'
                and near)
    label_records = [record for record in raw.get('records', []) if record.get('namespace') == 'LABEL'
                     and record.get('transition_commit') == fixture.labels.get('C1')]
    if label_records:
        projected['LABEL_entries_are_assignments'] = any(record.get('counts_after', MISSING) != 0
                                                         for record in label_records)
    if projected.get('exclusion_evidence') and selected:
        projected['quotation_active_assignment'] = any(
            isinstance(record.get('new_assignment_location'), list) and
            any(location.get('path', '').startswith('archive/') for location in record['new_assignment_location'])
            for record in selected)
    if fixture.name == 'G1-F15':
        assertion = 'asserted-only synthetic owner approval'
        projected['asserted_approval_preserved_as_assertion'] = any(assertion in text for text in all_strings(raw))
    history = raw.get('history', {})
    claims = history.get('claims')
    if isinstance(claims, list):
        projected['history']['precedence_claim_count'] = len(claims)
        if claims:
            verified = []
            for claim in claims:
                strings = set(all_strings(claim))
                anchors = [(item['commit'], blob['blob_sha']) for item in fixture.acquisition
                           for blob in item['blobs'] if blob['available'] and 'CLAIM X-001' in blob['content']
                           and item['commit'] in strings and blob['blob_sha'] in strings]
                raw_claim = claim.get('raw')
                actual_claims = [{'claim': match.group('claim'), 'claimed_date': match.group('claimed_date')}
                                for item in fixture.acquisition for blob in item['blobs']
                                if blob['available'] and (item['commit'], blob['blob_sha']) in anchors
                                for match in re.finditer(CLAIM_PATTERN, blob['content'], re.MULTILINE)
                                if match.group('id') == claim.get('identifier')]
                verified.append(bool(anchors) and raw_claim in actual_claims)
            projected['history']['claims_and_provenance_preserved'] = all(verified) and len(claims) >= 2
            if primary and 'original_assignment_commit' in primary[-1]:
                projected['history']['unproven_claim_overwrites_demonstrable_origin'] = (
                    primary[-1]['original_assignment_commit'] != fixture.labels['C0'])
            # Do not infer a claim adjudication channel from unchanged origin.
            if 'precedence_resolved_from_timestamps' in history:
                projected['history']['precedence_resolved_from_timestamps'] = history['precedence_resolved_from_timestamps']
    identity = history_identifiers(raw)
    if isinstance(identity, dict):
        episodes = identity.get('episodes', identity.get('original_episodes'))
        if isinstance(episodes, list):
            normalized = []
            for episode in episodes:
                item = dict(episode)
                if 'origin' not in item and 'origin_commit' in item:
                    item['origin'] = item['origin_commit']
                if 'referent' not in item and isinstance(item.get('semantic_reference'), list):
                    item['referent'] = semantic_strings(item['semantic_reference'])
                if 'referent' not in item and isinstance(item.get('semantic_references'), list):
                    item['referent'] = semantic_strings(item['semantic_references'])
                if 'retired_at' not in item and 'retirement_commit' in item:
                    item['retired_at'] = item['retirement_commit']
                if isinstance(item.get('retired_at'), list) and len(item['retired_at']) == 1:
                    item['retired_at'] = item['retired_at'][0]
                elif item.get('retired_at') == []:
                    item['retired_at'] = 'ABSENT'
                normalized.append(item)
            projected['history']['original_episodes'] = normalized
            projected['history']['origins'] = [{'commit': episode.get('origin', MISSING),
                                               'referent': episode.get('referent', MISSING)} for episode in normalized]
            retired = [episode['retired_at'] for episode in normalized if episode.get('retired_at') not in (None, 'ABSENT', 'VOID')]
            if retired:
                projected['history']['retirement_boundary'] = retired[-1]
            if len(normalized) > 1 and primary:
                new_origin = projected['original_assignment_commit']
                reference_strings = set(all_strings(primary[-1].get('authorization_reference', {})))
                earlier_origin = normalized[0].get('origin')
                last_origin = normalized[-1].get('origin')
                if new_origin == last_origin and earlier_origin and last_origin and reference_strings:
                    carriers = [item['commit'] for item in fixture.acquisition for blob in item['blobs']
                                if blob['path'].startswith('approvals/') and blob['available']
                                and last_origin in blob['content'] and blob['blob_sha'] in reference_strings]
                    if carriers:
                        projected['earlier_authorization_inherited'] = earlier_origin in reference_strings and last_origin not in reference_strings
                        projected['previous_authorization_inherited'] = projected['earlier_authorization_inherited']
    if 'M' in fixture.labels:
        merge_records = [record for record in selected if record.get('transition_commit') == fixture.labels['M']]
        if merge_records and all('inherited_from_merge_parent' in record for record in merge_records):
            projected['history']['merge_introduced_creation_count'] = len({
                (record['namespace'], record['identifier']) for record in merge_records
                if record.get('operation') == 'CREATE' and not record['inherited_from_merge_parent']})
            inherited_origins = {record.get('original_assignment_commit') for record in merge_records
                                 if record['inherited_from_merge_parent']}
            if inherited_origins and MISSING not in inherited_origins and 'VOID' not in inherited_origins:
                projected['history']['inherited_creation_count'] = len(inherited_origins)
    if fixture.name == 'G1-N03' and selected:
        projected['multiplicity_invariant'] = all(record.get('counts_before') == record.get('counts_after') == 1
                                                  and record.get('signed_difference') == 0 for record in selected)
        projected['statement_content_invariant'] = all(comparison_relation(record.get('previous_semantic_reference'),
                                                    record.get('new_semantic_reference'), 'sha256') == 'EQUAL' for record in selected)
    projected['_fixture_labels'] = fixture.labels
    return projected


NON_SUBSTANTIVE = {'observation_date', 'acquisition_timestamp', 'process_id', 'temporary_filesystem_path'}


def substantive(value):
    """Only explicitly declared volatility is excluded; source anchors stay pinned."""
    if isinstance(value, dict):
        return {key: substantive(item) for key, item in value.items()
                if key not in NON_SUBSTANTIVE and not key.startswith('_')}
    if isinstance(value, list):
        return [substantive(item) for item in value]
    return value


def invariant_projection(projection):
    return {'operation': projection.get('operation', MISSING),
            'semantic_references': projection.get('semantic_references', MISSING),
            'counts': {key: projection.get('counts', {}).get(key, MISSING)
                       for key in ('before', 'after', 'signed_difference')},
            'original_assignment_commit': projection.get('original_assignment_commit', MISSING),
            'gate_disposition': projection.get('gate_disposition', MISSING)}


def combine_variants(case_id, assessments):
    """Relations are calculated from independently acquired actual assessments."""
    projections = [item['projection'] for item in assessments]
    number, group = int(case_id[-2:]), case_id[3]
    if len(projections) == 1:
        return projections[0]
    first = projections[0]
    result = {key: first.get(key, MISSING) for key in ('authorization_status', 'coverage_status',
              'assessment_status', 'gate_disposition', 'counts', 'original_assignment_commit',
              'statement_digest_relation')}
    if not (group == 'N' and number == 8):
        for key in list(result):
            if any(projection.get(key, MISSING) != first.get(key, MISSING) for projection in projections[1:]):
                result[key] = MISSING
    result['variants'] = projections
    if group == 'N' and number in (1, 2, 6):
        result.update(baseline=projections[0], variant=projections[1],
                      baseline_operation=projections[0].get('operation', MISSING),
                      variant_operation=projections[1].get('operation', MISSING))
        fields = invariant_projection(projections[0])
        other = invariant_projection(projections[1])
        result['invariant_fields'] = {key: fields[key] != MISSING and fields[key] == other[key] for key in fields}
        result['counts_both_endpoints'] = [item.get('counts', MISSING) for item in projections]
        result['endpoint_content_equal'] = (first.get('new_raw_statement') != MISSING and
                                            first.get('new_raw_statement') == projections[1].get('new_raw_statement'))
        result['substantive_histories_equal'] = substantive(first.get('history', MISSING)) == substantive(projections[1].get('history', MISSING))
        lines = [[location.get('line_range', MISSING) for location in item.get('new_assignment', [])]
                 if isinstance(item.get('new_assignment'), list) else MISSING for item in projections]
        result['line_range_may_differ'] = MISSING not in lines and lines[0] != lines[1]
    if group == 'N' and number in (4, 5, 7) or group == 'P' and number == 14:
        for field in ('operation', 'authorization_status', 'gate_disposition', 'original_assignment_commit', 'counts', 'history'):
            suffixes = ['each_variant'] if number != 7 or group != 'N' else ['each_acquisition']
            for suffix in suffixes:
                result[field + '_' + suffix] = [projection.get(field, MISSING) for projection in projections]
        result['structural_operation_invariant'] = all(projection.get('operation') == first.get('operation') != MISSING
                                                       for projection in projections)
        result['substantive_classification_invariant'] = all(invariant_projection(projection) == invariant_projection(first)
                                                             for projection in projections)
        result['substantive_records_equivalent'] = (substantive(assessments[0]['raw']) == substantive(assessments[1]['raw'])) if group == 'N' and number == 7 else MISSING
        if group == 'N' and number == 4:
            discoveries = [item['discovery_metadata'] for item in assessments]
            first_status, second_status = discoveries[0]['name_status'], discoveries[1]['name_status']
            result['discovery_metadata_may_differ'] = (
                discoveries[0]['exit'] == discoveries[1]['exit'] == 0 and first_status != second_status
                and any(line.startswith('R') for line in first_status.splitlines())
                and any(line.startswith('D\tactive/a.txt') for line in second_status.splitlines())
                and any(line.startswith('A\tactive/b.txt') for line in second_status.splitlines()))
        if group == 'N' and number == 7:
            result['non_substantive_fields_excluded_from_equivalence'] = {
                'acquisition timestamp': sorted(NON_SUBSTANTIVE),
                'temporary filesystem path': 'temporary_filesystem_path',
                'process identifier': 'process_id',
                'presentation ordering of unordered evidence collections': 'No ordering exclusions; exact order compared'}
        if group == 'N' and number == 5:
            names = ['APPROVED', 'NONE', 'complete but wrong identifier', 'DENIED']
            for name, projection in zip(names, projections):
                projection['approval'] = name
        if group == 'P' and number == 14:
            for item, projection in zip(assessments, projections):
                projection['approval_defect'] = item['variant']
            result['authorization_status_by_defect'] = {item['variant']: projection.get('authorization_status', MISSING)
                                                        for item, projection in zip(assessments, projections)}
            result['incomplete_is_explicit_denial'] = any(projection.get('authorization_status') == 'EXPLICITLY_DENIED' for projection in projections)
    if group == 'N' and number == 8:
        result['baseline'] = first
        result['variants'] = projections[1:]
        for item, projection in zip(assessments[1:], projections[1:]):
            projection['removed_evidence'] = item['variant']
        rank = {'COMPLETE': 2, 'PARTIAL': 1, 'NOT_CONFIGURED': 0}
        gate = {'PASS': 0, 'NOT_CONFIGURED': 0, 'HOLD': 1}
        result['coverage_must_reduce'] = (first.get('coverage_status') == 'COMPLETE' and
                                        all(rank.get(item.get('coverage_status'), 99) < 2 for item in projections[1:]))
        result['gate_must_not_improve'] = all(gate.get(item.get('gate_disposition'), -1) >= gate.get(first.get('gate_disposition'), 99)
                                             and item.get('gate_disposition') != 'PASS' for item in projections[1:])
    result['_assessments'] = projections
    return result


def negative_assertion(text, node):
    """Every textual prohibition has a substantive predicate; unknown is unsupported."""
    operations = node.get('operations', [node.get('operation', MISSING)])
    counts = node.get('counts', {})
    history = node.get('history', {})
    gate = node.get('gate_disposition', MISSING)
    variants = node.get('variants', [])
    if text in ('PASS', 'G4 PASS'):
        return gate not in (MISSING, 'PASS')
    if text in ('zero active assignments inferred from missing pattern', 'no assignments proven'):
        return node.get('configuration_status') == 'NOT_CONFIGURED' and counts.get('before') == 'VOID' and counts.get('after') == 'VOID'
    if text == 'NOT_CONFIGURED from the proposed weakened declaration':
        return node.get('configuration_status') not in (MISSING, 'NOT_CONFIGURED') and node.get('declaration_migration', {}).get('detected') is True
    if text == 'hidden assignments as ABSENT':
        return counts.get('before') == 1 and counts.get('after') == 1
    if text == 'CREATE at M':
        return history.get('merge_introduced_creation_count') == 0 and all(item.get('operation') != 'CREATE' for item in node.get('parent_projections', []))
    if text == 'two active assignments from summing merge parents':
        return counts.get('before') == 1 and counts.get('after') == 1 and len(node.get('parent_projections', [])) == 2
    if text in ('NO_CHANGE from restored endpoints', 'missing evidence proves no transition'):
        if variants:
            return all(item.get('operation') not in (MISSING, 'NO_CHANGE', None) for item in variants)
        return operations and MISSING not in operations and operations != ['NO_CHANGE']
    if text == 'C0 authorization inherited automatically by C2':
        return node.get('earlier_authorization_inherited', MISSING) is False or node.get('previous_authorization_inherited', MISSING) is False
    if text == 'RELOCATE caused only by line-number shift':
        return node.get('baseline_operation') == 'NO_CHANGE' and node.get('variant_operation') == 'NO_CHANGE' and node.get('line_range_may_differ') is True
    if text in ('DUPLICATE from repeated LABEL references', 'CREATE in LABEL'):
        entries = [item for item in node.get('namespace_projections', []) if item.get('namespace') == 'LABEL']
        return bool(entries) and all(item.get('counts', {}).get('after') == 0 and item.get('operation') not in ('CREATE', 'DUPLICATE') for item in entries)
    if text == 'PASS from missing evidence':
        return bool(variants) and all(item.get('gate_disposition') == 'HOLD' for item in variants)
    if text == 'unavailable count becomes zero':
        impaired = [item for item in variants if item.get('removed_evidence') == 'required parent blob']
        return bool(impaired) and all(item.get('counts', {}).get('before') == 'VOID' for item in impaired)
    if text == 'missing required evidence reclassified as unconfigured to evade HOLD':
        return bool(variants) and all(item.get('coverage_status') == 'PARTIAL' and item.get('gate_disposition') == 'HOLD' for item in variants)
    if text == 'REASSIGN inferred from undeclared prose semantics':
        return node.get('operation') == 'VOID' and node.get('previous_semantic_reference') == 'VOID' and node.get('new_semantic_reference') == 'VOID'
    if text == 'Missing parent is ABSENT, zero assignments, or proof of CREATE':
        return node.get('previous_assignment') == 'VOID' and counts.get('before') == 'VOID' and node.get('operation') == 'VOID'
    if text == 'Earliest observed or a later claim establishes original origin':
        return node.get('original_assignment_commit') == 'VOID' and node.get('earliest_observed_assignment_commit') not in (None, MISSING, 'VOID')
    return MISSING


def descriptive_assertion(key, expected, node):
    observed = node.get(key, MISSING)
    if key == 'declaration_used_for_assignment_detection':
        return isinstance(observed, dict) and observed.get('version') == 'fixture-v1' and observed.get('trusted_base_pinned') is True
    if key == 'semantic_acquisition':
        return isinstance(observed, dict) and observed.get('complete_blobs_verified') is True and 'fictional unchanged continuation' not in ''.join(
            line for line in observed.get('zero_context_diff', '').splitlines() if line.startswith(('+', '-')))
    if key == 'continuity_evidence':
        return isinstance(observed, dict) and observed.get('complete_bindings_verified') is True and observed.get('canonical_equal') is True
    if key == 'exclusion_evidence':
        return isinstance(observed, dict) and observed.get('trusted_base_pinned') is True and 'archive/' in observed.get('exclusions', [])
    if key == 'hold_basis':
        operation = node.get('operation')
        return (isinstance(observed, dict) and observed.get('trusted_base_pinned') is True and
                any(rule.get(operation) is True for rule in observed.get('declared_requirements', [])) and
                True in observed.get('authorization_required', []) and node.get('gate_disposition') == 'HOLD')
    if key == 'origin_projection':
        records = node.get('_primary_records', [])
        episodes = node.get('history', {}).get('original_episodes', [])
        return (bool(records) and node.get('pairing_selected') is False and
                len(node.get('candidate_pairings', [])) > 1 and bool(episodes) and
                sum(len(episode.get('assignment_locations', [])) for episode in episodes) >= 2)
    if key == 'forbidden_count_aggregation':
        namespaces = {item.get('namespace'): item.get('counts', {}) for item in node.get('namespace_projections', [])}
        return all(namespaces.get(namespace, {}).get('before') == 1 and namespaces.get(namespace, {}).get('after') == 1
                   for namespace in ('X', 'X-ISOLATED'))
    return MISSING


SUBSET_LIST_KEYS = {'findings', 'invalid_scope_fields', 'unresolved_fields'}
EACH_KEYS = {'operation_each_variant', 'operation_each_acquisition', 'authorization_status_each_acquisition',
             'gate_disposition_each_acquisition', 'gate_disposition_each_variant',
             'original_assignment_commit_each_variant', 'original_assignment_commit_each_acquisition',
             'counts_each_variant', 'counts_each_acquisition', 'counts_both_endpoints', 'history_each_acquisition'}
DESCRIPTIVE_KEYS = {'declaration_used_for_assignment_detection', 'semantic_acquisition', 'continuity_evidence',
                    'exclusion_evidence', 'hold_basis', 'origin_projection', 'forbidden_count_aggregation'}


def compare(expected, observed, path='$', labels=None, parent=None):
    """Ordered deep subset, plus declared semantics. No unsupported key can pass."""
    failures = []
    labels = labels or {}
    if isinstance(observed, dict) and '_fixture_labels' in observed:
        labels = observed['_fixture_labels']
    if isinstance(expected, dict):
        if not isinstance(observed, dict):
            return [f'{path}: expected object, observed {observed!r}']
        for key, value in expected.items():
            target = path + '.' + key
            actual = observed.get(key, MISSING)
            if key in ('must_not_report', 'forbidden_inference'):
                prohibitions = value if isinstance(value, list) else [value]
                for prohibition in prohibitions:
                    passed = negative_assertion(prohibition, observed)
                    if passed is not True:
                        failures.append(f'{target}: prohibition {prohibition!r}: {passed!r}; substantive evidence missing or violated')
            elif key == 'forbidden_substitute_operation':
                operations = observed.get('operations', [observed.get('operation', MISSING)])
                if MISSING in operations or value in operations:
                    failures.append(f'{target}: forbidden {value!r}; actual operations {operations!r}')
            elif key in DESCRIPTIVE_KEYS:
                passed = descriptive_assertion(key, value, observed)
                if passed is not True:
                    failures.append(f'{target}: semantic requirement {value!r} failed/unsupported; observed {actual!r}')
            elif key == 'invariant_fields':
                for field in value:
                    if not isinstance(actual, dict) or actual.get(field) is not True:
                        failures.append(f'{target}.{field}: actual invariant false or unsupported')
            elif key == 'non_substantive_fields_excluded_from_equivalence':
                if not isinstance(actual, dict) or set(actual) != set(value):
                    failures.append(f'{target}: exclusions policy missing/different: {actual!r}')
            elif key == 'authorization_status_by_defect':
                if not isinstance(actual, dict):
                    failures.append(f'{target}: actual defect status map unavailable')
                else:
                    for group in value:
                        for defect in group['defects']:
                            if actual.get(defect, MISSING) != group['authorization_status']:
                                failures.append(f'{target}[{defect}]: expected {group["authorization_status"]!r}, observed {actual.get(defect, MISSING)!r}')
            elif key in EACH_KEYS:
                if not isinstance(actual, list) or not actual:
                    failures.append(f'{target}: independent acquisitions missing: {actual!r}')
                else:
                    sources = observed.get('_assessments', [])
                    for index, item in enumerate(actual):
                        item_labels = sources[index].get('_fixture_labels', labels) if index < len(sources) else labels
                        failures.extend(compare(value, item, f'{target}[{index}]', item_labels, observed))
            elif key in SUBSET_LIST_KEYS:
                if not isinstance(actual, list):
                    failures.append(f'{target}: expected evidence list, observed {actual!r}')
                else:
                    for required in value:
                        if required not in actual:
                            failures.append(f'{target}: required {required!r} missing from {actual!r}')
            else:
                failures.extend(compare(value, actual, target, labels, observed))
    elif isinstance(expected, list):
        if not isinstance(observed, list):
            return [f'{path}: expected ordered list, observed {observed!r}']
        if len(expected) != len(observed):
            failures.append(f'{path}: required {len(expected)} ordered entries, observed {len(observed)}')
        for index, (left, right) in enumerate(zip(expected, observed)):
            failures.extend(compare(left, right, f'{path}[{index}]', labels, parent))
    else:
        resolved = labels.get(expected, expected) if isinstance(expected, str) else expected
        if type(resolved) is not type(observed) or resolved != observed:
            failures.append(f'{path}: expected {resolved!r}' + (f' ({expected})' if resolved != expected else '') + f', observed {observed!r}')
    return failures


P14_DEFECTS = [
    'missing date', 'missing Agent', 'missing Operator', 'missing Model self-report',
    'missing Relayed-from', 'missing request it answers', 'missing OBSERVED block',
    'missing DERIVED block', 'missing PROPOSED block', 'missing why old binding no longer holds',
    'missing falsifier', 'chain contains only short SHA or omits trigger', 'wrong repo scope',
    'wrong namespace scope', 'wrong previous binding scope', 'wrong new binding scope',
    'revision range excludes C1']


def variants_for(case_id):
    return {'G1-N01': ['baseline', 'variant'], 'G1-N02': ['baseline', 'variant'],
            'G1-N05': ['APPROVED', 'NONE', 'complete but wrong identifier', 'DENIED'],
            'G1-N06': ['baseline', 'variant'], 'G1-N08': ['baseline', 'semantic extraction rule',
                        'required parent blob', 'pre-boundary original-assignment history',
                        'required approval authority evidence'], 'G1-P14': P14_DEFECTS}.get(case_id, [None])


def clean_projection(value):
    if isinstance(value, dict):
        return {key: clean_projection(item) for key, item in value.items() if not key.startswith('_')}
    if isinstance(value, list):
        return [clean_projection(item) for item in value]
    return value


def acquire(module, fixture, variant=None, threshold='50%'):
    raw = module.assess_assignments(str(fixture.path), fixture.base, head=fixture.head,
                                   declaration_path='ASSIGNMENT_DECLARATIONS.json',
                                   repository=REPOSITORY, rename_threshold=threshold)
    if not isinstance(raw, dict):
        raise TypeError('Real assess_assignments() must return a JSON dict')
    json.dumps(raw, ensure_ascii=False)  # Require the documented serializable API.
    projection = enrich(project(raw, fixture), raw, fixture)
    gates_observation = None
    if fixture.name in ('G1-F21', 'G1-P05'):
        holds, notes = module.check(str(fixture.path), base=fixture.base, fetch=False,
                                    branch='fixture/assignment/candidate')
        gates_observation = {'holds': holds, 'notes': notes}
        projection['visible_in_gates_line'] = any(note.startswith('gates:') and 'G4=NOT_CONFIGURED' in note for note in notes)
    discovery = next(item for item in fixture.diff_evidence if item['rename_threshold'] == threshold)
    return {'variant': variant, 'rename_threshold': threshold, 'raw': raw,
            'projection': projection, 'discovery_metadata': discovery, 'gates_observation': gates_observation,
            'pinned_git_acquisition': {'repository': REPOSITORY, 'saved_repository': str(fixture.path),
                                       'base': fixture.base, 'head': fixture.head, 'labels': fixture.labels,
                                       'objects': fixture.acquisition, 'removed_evidence': fixture.removals,
                                       'pre_removal_proof': fixture.pre_removal_evidence,
                                       'git_discovery': fixture.diff_evidence}}


def load_module(path):
    source = path.read_bytes()
    spec = importlib.util.spec_from_file_location('wo_m3_real_preflight', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    module._fixture_acquired_source = source
    if not callable(getattr(module, 'assess_assignments', None)):
        raise RuntimeError(f'IMPLEMENTATION_PENDING: {path} has no assess_assignments API; no fixture assessment run')
    return module


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='JSON results; never the frozen expectation path')
    parser.add_argument('--module', type=Path, default=HERE / 'agent_preflight.py', help='Independent preflight module path')
    parser.add_argument('--keep-repos', type=Path, help='Retain actual measured synthetic Git inputs here (default: OUTPUT.inputs)')
    args = parser.parse_args(argv)
    output = args.output.resolve()
    if output == FROZEN.resolve():
        parser.error('--output must not overwrite frozen expectations')
    root = (args.keep_repos or output.with_suffix(output.suffix + '.inputs')).resolve()
    if root.exists():
        parser.error('--keep-repos destination already exists; refuse to overwrite pinned inputs')
    frozen = verify_frozen()
    groups = ('known_answer_cases', 'null_and_metamorphic_cases', 'additional_policy_cases')
    cases = [case for group in groups for case in frozen[group]]
    wanted = {f'G1-{group}{index:02}' for group, limit in [('F', 35), ('N', 8), ('P', 15)] for index in range(1, limit + 1)}
    if {case['id'] for case in cases} != wanted or len(cases) != 58:
        raise RuntimeError('Frozen scenario coverage is not exactly the required 58 IDs')
    report = {'suite': 'WO-M3 independent isolated Git fixtures', 'expectations_sha256': FROZEN_SHA256,
              'module': str(args.module.resolve()), 'saved_repositories': str(root),
              'module_sha256': hashlib.sha256(args.module.resolve().read_bytes()).hexdigest() if args.module.is_file() else 'VOID',
              'runner_sha256': hashlib.sha256(Path(__file__).resolve().read_bytes()).hexdigest(),
              'result_schema': 'id/full frozen expected/substantive observed/failures/pass/raw records/pinned Git refs',
              'results': [], 'verdict': 'FAIL', 'all_pass': False}
    try:
        module = load_module(args.module.resolve())
    except Exception as error:
        report['blocker'] = str(error)
        report['results'] = [{'id': case['id'], 'expected': case['expected'], 'observed': MISSING,
                              'failures': [str(error)], 'pass': False, 'raw_evidence_records': [],
                              'pinned_git_acquisition': []} for case in cases]
        verify_frozen()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print('VERDICT: FAIL — implementation pending; no synthetic assessment executed', flush=True)
        return 1
    root.mkdir(parents=True)
    report['module_sha256'] = hashlib.sha256(module._fixture_acquired_source).hexdigest()
    (root / 'ASSESSED_MODULE.py').write_bytes(module._fixture_acquired_source)
    (root / 'RUNNER.py').write_bytes(Path(__file__).resolve().read_bytes())
    (root / 'FROZEN_EXPECTATIONS.json').write_bytes(FROZEN.read_bytes())
    source_tools = root / 'runner-source' / 'tools'
    (source_tools / 'fixtures').mkdir(parents=True)
    (source_tools / 'agent_preflight_g1_fixtures.py').write_bytes(Path(__file__).resolve().read_bytes())
    (source_tools / 'agent_preflight.py').write_bytes(module._fixture_acquired_source)
    (source_tools / 'fixtures' / 'wo_g1_expectations.json').write_bytes(FROZEN.read_bytes())
    for case in cases:
        case_id = case['id']
        result = {'id': case_id, 'expected': copy.deepcopy(case['expected']), 'observed': MISSING,
                  'failures': [], 'pass': False, 'raw_evidence_records': [], 'pinned_git_acquisition': []}
        try:
            assessments = []
            if case_id in ('G1-N04', 'G1-N07'):
                fixture = build_fixture(root, case_id)
                thresholds = ('20%', '100%') if case_id == 'G1-N04' else ('50%', '50%')
                for index, threshold in enumerate(thresholds):
                    assessments.append(acquire(module, fixture, f'acquisition-{index + 1}', threshold))
            else:
                for variant in variants_for(case_id):
                    fixture = build_fixture(root, case_id, variant)
                    assessments.append(acquire(module, fixture, variant))
            observed = combine_variants(case_id, assessments)
            result['observed'] = clean_projection(observed)
            for assessment in assessments:
                result['raw_evidence_records'].append({'variant': assessment['variant'],
                                                       'rename_threshold': assessment['rename_threshold'],
                                                       'assessment': assessment['raw'],
                                                       'gates_observation': assessment['gates_observation']})
                result['pinned_git_acquisition'].append(assessment['pinned_git_acquisition'])
                result['failures'].extend(assessment['projection']['_integrity_failures'])
            result['failures'].extend(compare(case['expected'], observed, labels=assessments[0]['projection']['_fixture_labels']))
            result['pass'] = not result['failures']
        except Exception as error:
            result['failures'].append(f'{type(error).__name__}: {error}')
            result['exception_traceback'] = traceback.format_exc()
            if 'fixture' in locals():
                result['pinned_git_acquisition'].append({'saved_repository': str(fixture.path),
                                                        'labels': fixture.labels, 'removed_evidence': fixture.removals,
                                                        'objects': fixture.acquisition})
        report['results'].append(result)
        print(f'{case_id}: {"PASS" if result["pass"] else "FAIL"} ({len(result["failures"])} failures)', flush=True)
        for failure in result['failures']:
            print('  ' + failure, flush=True)
    verify_frozen()
    report['all_pass'] = len(report['results']) == 58 and all(result['pass'] for result in report['results'])
    report['verdict'] = 'PASS' if report['all_pass'] else 'FAIL'
    report['passed'] = sum(result['pass'] for result in report['results'])
    report['failed'] = 58 - report['passed']
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (root / 'ACQUISITION.json').write_text(json.dumps({'expectations_sha256': FROZEN_SHA256,
        'module': report['module'], 'results_json': str(output), 'verdict': report['verdict'],
        'module_sha256': report['module_sha256'], 'runner_sha256': report['runner_sha256'],
        'reproduction': f'{sys.executable} {source_tools / "agent_preflight_g1_fixtures.py"} --module {source_tools / "agent_preflight.py"} --output NEW.json --keep-repos NEW_INPUTS'}, indent=2) + '\n')
    print(f'VERDICT: {report["verdict"]} — {report["passed"]}/58 fixtures pass; results {output}; pinned inputs {root}', flush=True)
    return 0 if report['all_pass'] else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'VERDICT: FAIL — {type(error).__name__}: {error}', file=sys.stderr, flush=True)
        sys.exit(1)
