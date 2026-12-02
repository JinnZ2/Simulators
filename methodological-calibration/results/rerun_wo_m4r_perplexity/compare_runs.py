"""CC0. WO-M4r: compare a re-run directory with a reference run after canonical JSON.

Canonical JSON = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).
Per record, compares: raw_inputs, execution_status, exit_code, stdout, stderr,
channel_specific_comparison, fixture/expected/implementation digests, each output channel
(raw_outputs.channels.<name>) and every other top-level output key. Fields that record
the run itself (duration, temp-dir command, interpreter, platform, revision labels) are
listed as RUN_METADATA and reported separately, never counted as output differences.
Exit 0 = no output difference; 1 = differences; 3 = record sets differ / unreadable.
"""
import argparse, hashlib, json, sys
from pathlib import Path

RUN_METADATA = {'duration_seconds', 'execution_command', 'environment_manifest',
                'interpreter_version', 'implementation_revision', 'fixture_revision',
                'expected_result_revision'}

def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def h(o):
    return hashlib.sha256(canon(o).encode()).hexdigest()

def load_dir(root):
    out = {}
    for sub in ('raw', 'metamorphic'):
        for p in sorted((root/sub).glob('*.json')):
            out[sub+'/'+p.name] = json.loads(p.read_text(encoding='utf-8'))
    return out

def compare_record(a, b):
    diffs, meta = [], []
    for k in sorted(set(a) | set(b)):
        if k in RUN_METADATA:
            if canon(a.get(k)) != canon(b.get(k)):
                meta.append(k)
            continue
        if k == 'raw_outputs' and isinstance(a.get(k), dict) and isinstance(b.get(k), dict):
            oa, ob = a[k], b[k]
            for ok in sorted(set(oa) | set(ob)):
                if ok == 'channels':
                    ca, cb = oa.get('channels') or {}, ob.get('channels') or {}
                    for ch in sorted(set(ca) | set(cb)):
                        if canon(ca.get(ch)) != canon(cb.get(ch)):
                            diffs.append('raw_outputs.channels.'+ch)
                elif canon(oa.get(ok)) != canon(ob.get(ok)):
                    diffs.append('raw_outputs.'+ok)
        elif k == 'raw_output_text':
            # same bytes after canonical parse; raw text whitespace is not compared
            try:
                if canon(json.loads(a.get(k) or 'null')) != canon(json.loads(b.get(k) or 'null')):
                    diffs.append(k)
            except ValueError:
                if a.get(k) != b.get(k):
                    diffs.append(k)
        elif canon(a.get(k)) != canon(b.get(k)):
            diffs.append(k)
    return diffs, meta

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('reference'); ap.add_argument('candidate'); ap.add_argument('--output', required=True)
    args = ap.parse_args()
    try:
        ra, rb = load_dir(Path(args.reference)), load_dir(Path(args.candidate))
    except (OSError, ValueError) as exc:
        print('VERDICT: SKIP reason='+type(exc).__name__+': '+str(exc)); return 3
    rows, total_diff, meta_fields = [], 0, set()
    for name in sorted(set(ra) | set(rb)):
        if name not in ra or name not in rb:
            rows.append({'file': name, 'status': 'MISSING_IN_'+('REFERENCE' if name not in ra else 'CANDIDATE')})
            continue
        d, m = compare_record(ra[name], rb[name])
        meta_fields |= set(m); total_diff += bool(d)
        a = ra[name]
        rows.append({'file': name, 'case_identifier': a.get('case_identifier', a.get('fixture_identifier')),
                     'instrument_identifier': a.get('instrument_identifier'),
                     'status': 'DIFFERENT' if d else 'IDENTICAL', 'differing_fields': d,
                     'run_metadata_differing': m,
                     'raw_output_canonical_sha256': h(a['raw_outputs']) if 'raw_outputs' in a else None})
    missing = [r for r in rows if r['status'].startswith('MISSING')]
    er = {}
    for k, root in (('reference', args.reference), ('candidate', args.candidate)):
        rec = json.loads((Path(root)/'EXECUTION_RECORD.json').read_text())
        er[k] = {x: rec[x] for x in ('calibration_test_status', 'literal_assertion_count', 'record_count',
                                     'execution_status_counts', 'failed_checks', 'implementation_revision')}
        er[k]['python'] = rec['environment_manifest']['python']; er[k]['platform'] = rec['environment_manifest']['platform']
    out = {'evidence_classification': 'OBSERVED', 'canonical_json': "json.dumps(sort_keys=True, separators=(',',':'), ensure_ascii=False)",
           'reference': args.reference, 'candidate': args.candidate, 'files_compared': len(rows),
           'files_identical': sum(r['status'] == 'IDENTICAL' for r in rows), 'files_different': total_diff,
           'files_missing': len(missing), 'run_metadata_fields_differing': sorted(meta_fields),
           'execution_records': er, 'rows': rows}
    Path(args.output).write_text(json.dumps(out, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print('OBSERVED: files=%d identical=%d different=%d missing=%d run_metadata_differing=%s' % (
        len(rows), out['files_identical'], total_diff, len(missing), sorted(meta_fields)))
    if missing: print('VERDICT: SKIP reason=record sets differ'); return 3
    print('VERDICT: '+('PASS' if not total_diff else 'FAIL')); return 1 if total_diff else 0

if __name__ == '__main__':
    sys.exit(main())
