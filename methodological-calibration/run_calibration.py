"""CC0. Offline calibration harness; process status is not a scientific score."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
import time

from common.envelope import read_json, validate_result, write_json

ROOT = Path(__file__).resolve().parent
MODULES = {'SIM-MG-001': 'mg001.py', 'SIM-MG-002': 'mg002.py', 'SIM-MG-003': 'mg003.py'}
GUARD = """import sys, runpy
from pathlib import Path
def deny(event, args):
    if event in ('socket.connect', 'socket.connect_ex', 'socket.bind', 'socket.getaddrinfo'):
        raise RuntimeError('runtime network denied by calibration harness')
sys.addaudithook(deny)
module = sys.argv.pop(1)
sys.path.insert(0, str(Path(module).resolve().parent))
sys.argv[0] = module
runpy.run_path(module, run_name='__main__')
"""


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def value_at(value, path):
    for part in path.split('.'):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def compare(output, assertion):
    observed = None
    error = None
    try:
        observed = value_at(output, assertion['path'])
        expected = assertion['expected']
        if assertion['operator'] == 'equal':
            passed = observed == expected
            if isinstance(observed, bool) != isinstance(expected, bool):
                passed = False
        elif assertion['operator'] == 'approx':
            passed = (not isinstance(observed, bool) and isinstance(observed, (int, float))
                      and abs(observed-expected) <= assertion['tolerance'])
        else:
            raise ValueError('unsupported assertion operator')
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        passed = False
        error = type(exc).__name__+': '+str(exc)
    return {'assertion_identifier': assertion['assertion_identifier'],
            'channel_identifier': assertion['channel_identifier'],
            'path': assertion['path'], 'operator': assertion['operator'],
            'expected': assertion['expected'], 'observed': observed,
            'tolerance': assertion.get('tolerance'), 'passed': passed, 'error': error}


def invoke(identifier, data):
    module = ROOT/MODULES[identifier]
    with tempfile.TemporaryDirectory(prefix='mg-offline-') as temp:
        input_path = Path(temp)/'input.json'
        output_path = Path(temp)/'output.json'
        write_json(input_path, data)
        command = [sys.executable, '-B', '-c', GUARD, str(module),
                   '--input', str(input_path), '--output', str(output_path)]
        start = time.time()
        try:
            process = subprocess.run(command, text=True, capture_output=True, timeout=180)
            record = {'execution_command': command, 'stdout': process.stdout,
                      'stderr': process.stderr, 'exit_code': process.returncode,
                      'duration_seconds': time.time()-start}
        except subprocess.TimeoutExpired as exc:
            record = {'execution_command': command,
                      'stdout': (exc.stdout or b'').decode() if isinstance(exc.stdout, bytes) else (exc.stdout or ''),
                      'stderr': (exc.stderr or b'').decode() if isinstance(exc.stderr, bytes) else (exc.stderr or ''),
                      'exit_code': None, 'duration_seconds': time.time()-start,
                      'unexpected_behavior': ['TIMEOUT_180_SECONDS']}
        if output_path.exists():
            record['raw_output_text'] = output_path.read_text(encoding='utf-8', errors='replace')
            output = None
            try:
                output = read_json(output_path)
                validate_result(output)
                record['result_shape_valid'] = True
            except (ValueError, OSError, TypeError) as exc:
                record['result_shape_valid'] = False
                record.setdefault('unexpected_behavior', []).append(type(exc).__name__+': '+str(exc))
        else:
            output = None
            record['result_shape_valid'] = False
            record.setdefault('unexpected_behavior', []).append('NO_OUTPUT_FILE')
        record['raw_outputs'] = output
        record['raw_inputs'] = data
        record['implementation_source_digest'] = digest(module)
        return record


def transformed(item):
    data = copy.deepcopy(item['input'])
    op = item['transformation']
    if op == 'REVERSE_CANDIDATES':
        inventory = data['candidate_inventory']
        if isinstance(inventory.get('candidates'), list):
            inventory['candidates'].reverse()
        else:
            raise ValueError('candidate inventory must have candidate list')
    elif op == 'REVERSE_OBSERVATIONS':
        data['observations'].reverse()
    elif op == 'RENAME_CANDIDATES':
        for i, candidate in enumerate(data['candidate_inventory']['candidates']):
            key = 'candidate_identifier' if 'candidate_identifier' in candidate else 'identifier'
            candidate[key] = 'renamed-%03d' % i
    elif op == 'REVERSE_PROVENANCE_NODES':
        data['provenance']['nodes'].reverse()
    elif op == 'CHANGE_MEDIUM':
        for node in data['provenance']['nodes']:
            node['transmission_medium'] = 'oral'
            if 'medium' in node:
                node['medium'] = 'oral'
    elif op == 'RENAME_OBSERVERS':
        for i, node in enumerate(data['provenance']['nodes']):
            node['observer_or_process'] = 'renamed-observer-%03d' % i
            if 'observer_identifier' in node:
                node['observer_identifier'] = 'renamed-observer-%03d' % i
            if 'observer' in node:
                node['observer'] = 'renamed-observer-%03d' % i
    elif op == 'REVERSE_SYSTEM_STORAGE_ORDER':
        data['systems'].reverse()
    else:
        raise ValueError('unsupported frozen metamorphic transformation: '+op)
    return data


def run(args):
    output_root = Path(args.output)
    if output_root.exists():
        raise ValueError('output directory already exists; preserve earlier raw runs')
    manifest = read_json(ROOT/'FIXTURE_MANIFEST.json')
    expected = read_json(ROOT/'EXPECTED_RESULTS.json')
    for name, sha in manifest['pre_implementation_sha256'].items():
        if digest(ROOT/name) != sha:
            raise ValueError('frozen fixture hash mismatch: '+name)
    if digest(ROOT/'EXPECTED_RESULTS.json') != manifest['expected_results_sha256']:
        raise ValueError('frozen expectations hash mismatch')
    output_root.mkdir(parents=True)
    records = []
    failures = []
    expected_digest = digest(ROOT/'EXPECTED_RESULTS.json')
    env = {'python': sys.version, 'platform': platform.platform(),
           'dependency_policy': 'Python standard library only',
           'network_policy': 'audit hook denies socket connect/bind/name-resolution',
           'common_source_digest': digest(ROOT/'common'/'envelope.py')}

    def save(identifier, fixture_id, case_id, file_path, data, assertions, extra=None):
        call = invoke(identifier, data)
        comparisons = [compare(call['raw_outputs'], a) for a in assertions]
        result = call['raw_outputs'] if isinstance(call['raw_outputs'], dict) else {}
        raw = result.get('raw', {})
        raw = raw if isinstance(raw, dict) else {}
        channels = result.get('channels', {})
        channels = channels if isinstance(channels, dict) else {}
        record = {'fixture_identifier': fixture_id, 'case_identifier': case_id,
                  'instrument_identifier': identifier,
                  'fixture_revision': args.fixture_revision,
                  'fixture_digest': digest(file_path),
                  'expected_result_revision': args.fixture_revision,
                  'expected_result_digest': expected_digest,
                  'implementation_revision': args.implementation_revision,
                  'interpreter_version': platform.python_version(),
                  'environment_manifest': env,
                  'execution_status': result.get('execution_status', 'BLOCKED'),
                  'expected_outputs': assertions,
                  'channel_specific_comparison': comparisons,
                  'unexecuted_assertions': raw.get('unexecuted_assertions', []),
                  'unexpected_behavior': call.get('unexpected_behavior', []),
                  'unresolved_conditions': {k:v.get('unresolved_variables') if isinstance(v,dict) else None for k,v in channels.items()},
                  **call}
        if extra:
            record.update(extra)
        if not record['result_shape_valid']:
            failures.append(case_id+':RESULT_SHAPE_INVALID')
        for result in comparisons:
            if not result['passed']:
                failures.append(result['assertion_identifier'])
        status = record['execution_status']
        correct_exit = 0 if status == 'EXECUTED' else 3
        verdict = 'VERDICT: PASS' if status == 'EXECUTED' else 'VERDICT: SKIP'
        if call['exit_code'] != correct_exit or verdict not in call['stdout']:
            failures.append(case_id+':EXIT_VERDICT_MISMATCH')
        target = output_root/'raw'/(case_id+'-'+identifier+'.json')
        write_json(target, record)
        records.append({'fixture_identifier':fixture_id,'case_identifier':case_id,
                        'instrument_identifier':identifier,'path':str(target.relative_to(output_root)),
                        'execution_status':status,'assertion_count':len(comparisons),
                        'failed_assertions':sum(not a['passed'] for a in comparisons)})
        return call['raw_outputs']

    instruments = [args.instrument] if args.instrument else list(MODULES)
    for identifier in instruments:
        number = identifier[-3:]
        file_path = ROOT/'fixtures'/('mg'+number+'.json')
        fixtures = read_json(file_path)['fixtures']
        registered = expected['instruments'][number]['fixtures']
        for f in fixtures:
            ef = next(x for x in registered if x['fixture_identifier']==f['fixture_identifier'])
            for c in f['cases']:
                ec = next(x for x in ef['cases'] if x['case_identifier']==c['case_identifier'])
                save(identifier,f['fixture_identifier'],c['case_identifier'],file_path,c['input'],ec['assertions'])
        print('OBSERVED: completed independent fixture calls for '+identifier, flush=True)

    if args.isolation:
        for f in read_json(ROOT/'fixtures'/'cross.json')['fixtures']:
            ef = next(x for x in expected['isolation_fixtures'] if x['fixture_identifier']==f['fixture_identifier'])
            for c in f['cases']:
                ec = next(x for x in ef['cases'] if x['case_identifier']==c['case_identifier'])
                for identifier,data in c['inputs_by_instrument'].items():
                    prefix = 'instruments.'+identifier+'.'
                    assertions = []
                    for a in ec['assertions']:
                        if a['path'].startswith(prefix):
                            b=copy.deepcopy(a); b['path']=b['path'][len(prefix):]; assertions.append(b)
                    save(identifier,f['fixture_identifier'],c['case_identifier'],ROOT/'fixtures'/'cross.json',data,assertions,
                         {'shared_evidence':c['shared_evidence'],'outputs_combined':False})
        print('OBSERVED: completed isolation calls; outputs remain separate',flush=True)

    if args.metamorphic:
        for m in read_json(ROOT/'fixtures'/'metamorphic.json')['fixtures']:
            identifier=m['instrument_identifier']
            if identifier not in instruments:
                continue
            first=save(identifier,m['fixture_identifier'],m['fixture_identifier']+'-original',ROOT/'fixtures'/'metamorphic.json',m['input'],[])
            second=save(identifier,m['fixture_identifier'],m['fixture_identifier']+'-transformed',ROOT/'fixtures'/'metamorphic.json',transformed(m),[])
            comparisons=[]
            for path in m['comparison_paths']:
                try:
                    original=value_at(first,path)
                except (KeyError, IndexError, TypeError, ValueError) as exc:
                    comparison={'assertion_identifier':m['fixture_identifier']+':'+path,
                                'channel_identifier':path.split('.')[1], 'path':path,
                                'operator':'equal', 'expected':None, 'observed':None,
                                'expected_available':False, 'passed':False,
                                'error':'ORIGINAL_PATH_UNAVAILABLE: '+str(exc)}
                    comparisons.append(comparison)
                    failures.append(comparison['assertion_identifier'])
                    continue
                a={'assertion_identifier':m['fixture_identifier']+':'+path,'channel_identifier':path.split('.')[1],
                   'path':path,'operator':'equal','expected':original}
                if isinstance(a['expected'],(int,float)) and not isinstance(a['expected'],bool):
                    a.update(operator='approx',tolerance=m['floating_point_tolerance'])
                comparison=compare(second,a); comparisons.append(comparison)
                if not comparison['passed']:failures.append(comparison['assertion_identifier'])
            write_json(output_root/'metamorphic'/(m['fixture_identifier']+'.json'),{'fixture_identifier':m['fixture_identifier'],'transformation':m['transformation'],'comparison':comparisons})
        print('OBSERVED: completed prospectively frozen metamorphic checks',flush=True)

    summary={'evidence_classification':'OBSERVED','fixture_revision':args.fixture_revision,
             'implementation_revision':args.implementation_revision,'records':records,
             'record_count':len(records),'literal_assertion_count':sum(r['assertion_count'] for r in records),
             'failed_checks':failures,'execution_status_counts':{s:sum(r['execution_status']==s for r in records) for s in ('EXECUTED','BLOCKED','NOT_EXECUTED','PARTIALLY_EXECUTED')},
             'calibration_test_status':'FAIL' if failures else 'PASS',
             'independent_blind_review':'NOT_EXECUTED','environment_manifest':env}
    write_json(output_root/'EXECUTION_RECORD.json',summary)
    print('VERDICT: '+summary['calibration_test_status']+' checks='+str(summary['literal_assertion_count'])+' failed='+str(len(failures)))
    return 1 if failures else 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--instrument',choices=list(MODULES))
    parser.add_argument('--output',required=True)
    parser.add_argument('--fixture-revision',default='VOID')
    parser.add_argument('--implementation-revision',default='VOID')
    parser.add_argument('--isolation',action='store_true')
    parser.add_argument('--metamorphic',action='store_true')
    args=parser.parse_args()
    try:
        return run(args)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print('VERDICT: SKIP reason='+type(exc).__name__+': '+str(exc))
        return 3


if __name__=='__main__':
    sys.exit(main())
