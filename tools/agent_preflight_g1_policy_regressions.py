#!/usr/bin/env python3
"""Postimplementation policy regressions; supplements, never edits, frozen G1 data.

These synthetic checks were added after initial implementation review. They are
not preregistered expectations and are reported separately from the 58-case suite.
Only standard library and local Git are used; no real repo declaration is created.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import agent_preflight as preflight
import agent_preflight_g1_fixtures as fixtures


def check_state(root, name, records, merge=False, partial=False):
    repo = fixtures.GitFixture(root / name, name)
    authority = '{"authority_id":"fixture-owner","authorized":true}\n'
    config = {'declaration': {}}
    declaration = fixtures.fixture_declaration(config, authority)
    if partial:
        missing = json.loads(json.dumps(declaration['namespaces'][0]))
        missing['namespace'] = 'UNCONFIGURED'
        missing.pop('assignment', None)
        declaration['namespaces'].append(missing)
    repo.write('ASSIGNMENT_DECLARATIONS.json', json.dumps(declaration, indent=2) + '\n')
    repo.write('authority/owner.json', authority)
    fixtures.write_state(repo, records)
    base = repo.commit('C0')
    if merge:
        p1 = repo.commit('P1')
        repo.checkout('C0')
        p2 = repo.commit('P2')
        head = repo.commit('M', parents=[p1, p2])
    else:
        head = repo.commit('C1')
    result = preflight.assess_assignments(str(repo.path), base, head=head, repository='fixture/repo')
    return repo, base, head, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    results = []
    with tempfile.TemporaryDirectory(prefix='wo-m3-policy-') as path:
        root = Path(path)
        duplicate = [fixtures.binding(), fixtures.binding(path='active/b.txt')]
        for name, records, merge, code in [
                ('unchanged-cardinality', duplicate, False, 'CARDINALITY_VIOLATION'),
                ('inherited-cardinality', duplicate, True, 'CARDINALITY_VIOLATION'),
                ('unchanged-near-duplicate', [fixtures.binding(), fixtures.binding('R-B', 'active/b.txt', identifier='x-001')], False, 'NEAR_DUPLICATE')]:
            repo, base, head, observed = check_state(root, name, records, merge=merge)
            codes = fixtures.codes([finding for record in observed['records'] for finding in record['findings']])
            ok = observed['blocking'] and observed['gate_disposition'] == 'HOLD' and code in codes
            results.append({'id': name, 'expected': {'gate_disposition': 'HOLD', 'finding': code}, 'observed': observed, 'pass': bool(ok)})
        repo, base, head, observed = check_state(root, 'partial-configuration-visible', [fixtures.binding()], partial=True)
        holds, notes = preflight.check(str(repo.path), base=base, fetch=False, branch='fixture/policy/partial')
        visible = any(note.startswith('gates:') and 'G4=PARTIAL(NOT_CONFIGURED)' in note for note in notes)
        ok = observed['configuration_status'] == 'PARTIAL' and not observed['blocking'] and visible and not any(hold.startswith('G4') for hold in holds)
        results.append({'id': 'partial-configuration-visible', 'expected': {'configuration_status': 'PARTIAL', 'blocking': False, 'gates_G4': 'PARTIAL(NOT_CONFIGURED)'}, 'observed': observed, 'notes': notes, 'pass': bool(ok)})
    report = {'scope': 'Four postimplementation regressions, not preregistered frozen cases', 'module_sha256': hashlib.sha256(Path(preflight.__file__).read_bytes()).hexdigest(), 'results': results, 'passed': sum(item['pass'] for item in results), 'failed': sum(not item['pass'] for item in results)}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
    for item in results:
        print(item['id'] + ': ' + ('PASS' if item['pass'] else 'FAIL'))
    print('VERDICT: ' + ('PASS' if not report['failed'] else 'FAIL') + ' checks=4 failed=' + str(report['failed']))
    return 1 if report['failed'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
