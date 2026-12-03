#!/usr/bin/env python3
"""Check this conflict review's preservation only; no scientific verdict.

Run from any directory: python3 conflict-review/simulators-pr-249-20261202/check_preservation.py
Requires the frozen Git objects locally. No network, writes, or rule changes.
"""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent

def git(*args):
    return subprocess.check_output(['git', '-C', str(REPO), *args])

def check():
    manifest = json.loads((HERE / 'MANIFEST.json').read_text())
    main = manifest['main_sha']
    original = manifest['original_head_sha']
    base = manifest['merge_base_sha']
    checks = 0
    for row in manifest['snapshots']:
        data = (HERE / row['preserved_path']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == row['sha256'], row['preserved_path']
        assert data == git('show', row['source_sha'] + ':' + row['source_path']), row['preserved_path']
        checks += 1
    for row in manifest['integrated_files']:
        path = row['source_path']
        data = (REPO / path).read_bytes()
        assert hashlib.sha256(data).hexdigest() == row['sha256'], path
        if 'source_sha' in row:
            assert data == git('show', original + ':' + path), path
            assert subprocess.run(['git', '-C', str(REPO), 'cat-file', '-e', main + ':' + path],
                                  capture_output=True).returncode != 0, path
        else:
            main_lines = git('show', main + ':' + path).splitlines()
            merged_lines = data.splitlines()
            assert all(tag in ('equal', 'insert') for tag, *_ in
                       difflib.SequenceMatcher(a=main_lines, b=merged_lines, autojunk=False).get_opcodes()), path
            base_lines = git('show', base + ':' + path).splitlines()
            original_lines = git('show', original + ':' + path).splitlines()
            for tag, _, _, start, end in difflib.SequenceMatcher(a=base_lines, b=original_lines,
                                                               autojunk=False).get_opcodes():
                if tag != 'equal':
                    assert tag == 'insert', (path, tag)
                    assert b'\n'.join(original_lines[start:end]) in data, (path, start, end)
        checks += 1
    assert (REPO / 'CLAUDE.md').read_bytes() == git('show', main + ':CLAUDE.md')
    checks += 1
    assert git('diff', '--diff-filter=D', '--name-only', main, 'HEAD').strip() == b''
    checks += 1
    py_paths = [row['source_path'] for row in manifest['integrated_files'] if row['source_path'].endswith('.py')]
    py_paths.append(str(Path(__file__).resolve().relative_to(REPO)))
    for path in py_paths:
        source = (REPO / path).read_text()
        assert not any(line.startswith(('<<<<<<< ', '=======', '>>>>>>> ')) for line in source.splitlines()), path
        compile(source, path, 'exec')
        checks += 1
    print(f'VERDICT: PASS   checks={checks} failed=0')
    print('Scope: byte preservation, additive integration, unchanged canonical CLAUDE.md, no deletions, scoped Python compilation.')
    print('Not checked: independent review, external citations, physical measurements, full repository correctness.')

if __name__ == '__main__':
    try:
        check()
    except (AssertionError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'VERDICT: FAIL   reason={exc}')
        sys.exit(1)
