"""CC0. WO-M4b runner for the MG-001 empirical arm (fixtures/mg001_empirical.json).

Reuses run_calibration.invoke (guarded subprocess, network denied) and
run_calibration.compare unchanged. It checks the two frozen WO-M4b files against
the hashes pinned here and in the expectation file before any call.
Process status is not a scientific score: exit 0 means every frozen assertion
matched, 1 means at least one did not (reported, not repaired), 3 means not run.
"""
from pathlib import Path
import argparse
import platform
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from common.envelope import read_json, write_json  # noqa: E402
import run_calibration as rc  # noqa: E402

FIXTURE = ROOT/'fixtures'/'mg001_empirical.json'
EXPECTED = ROOT/'EXPECTED_RESULTS_MG001_EMPIRICAL.json'
# Pinned at freeze commit 46db5e339bf73c31131c51c8cef5c1aa142f6166.
EXPECTED_SHA256 = 'c124a5950c3132023e9885063406f3df619993a41660b51a7f2bdf629852280c'
FIXTURE_SHA256 = 'b206185f1933a121f073c87ac9e2e0081846b64cd5fdaea44184ccf582afa098'


def run(args):
    out = Path(args.output)
    if out.exists():
        raise ValueError('output directory already exists; preserve earlier raw runs')
    if rc.digest(EXPECTED) != EXPECTED_SHA256:
        raise ValueError('frozen empirical expectations hash mismatch')
    expected = read_json(EXPECTED)
    if rc.digest(FIXTURE) != FIXTURE_SHA256 or expected['fixture_sha256'] != FIXTURE_SHA256:
        raise ValueError('frozen empirical fixture hash mismatch')
    out.mkdir(parents=True)
    pack = read_json(FIXTURE)
    records, per_case, failures = [], [], []
    for f in pack['fixtures']:
        ef = next(x for x in expected['fixtures'] if x['fixture_identifier'] == f['fixture_identifier'])
        for c in f['cases']:
            ec = next(x for x in ef['cases'] if x['case_identifier'] == c['case_identifier'])
            call = rc.invoke('SIM-MG-001', c['input'])
            comparisons = [rc.compare(call['raw_outputs'], a) for a in ec['assertions']]
            failed = [x for x in comparisons if not x['passed']]
            failures += [x['assertion_identifier'] for x in failed]
            status = (call['raw_outputs'] or {}).get('execution_status', 'BLOCKED')
            record = {'fixture_identifier': f['fixture_identifier'], 'case_identifier': c['case_identifier'],
                      'instrument_identifier': 'SIM-MG-001', 'fixture_digest': FIXTURE_SHA256,
                      'expected_result_digest': EXPECTED_SHA256,
                      'implementation_revision': args.implementation_revision,
                      'interpreter_version': platform.python_version(), 'execution_status': status,
                      'channel_specific_comparison': comparisons, **call}
            target = out/'raw'/(c['case_identifier']+'.json')
            write_json(target, record)
            by_channel = {}
            for x in comparisons:
                ch = by_channel.setdefault(x['channel_identifier'], {'passed': 0, 'failed': []})
                if x['passed']:
                    ch['passed'] += 1
                else:
                    ch['failed'].append({'assertion_identifier': x['assertion_identifier'], 'path': x['path'],
                                         'expected': x['expected'], 'observed': x['observed'], 'error': x['error']})
            per_case.append({'fixture_identifier': f['fixture_identifier'], 'case_identifier': c['case_identifier'],
                             'execution_status': status, 'exit_code': call['exit_code'],
                             'assertions': len(comparisons), 'failed': len(failed), 'by_channel': by_channel})
            records.append(str(target.relative_to(out)))
    not_represented = [dict(fixture_identifier=f['fixture_identifier'], **r)
                       for f in pack['fixtures'] for r in f.get('not_represented_rows', [])]
    summary = {'evidence_classification': 'OBSERVED', 'source': pack['source'],
               'implementation_revision': args.implementation_revision,
               'fixture_sha256': FIXTURE_SHA256, 'expected_results_sha256': EXPECTED_SHA256,
               'case_count': len(per_case), 'assertion_count': sum(c['assertions'] for c in per_case),
               'failed_assertions': failures, 'per_case': per_case, 'records': records,
               'not_represented_rows': not_represented,
               'calibration_test_status': 'FAIL' if failures else 'PASS',
               'environment': {'python': sys.version, 'platform': platform.platform()}}
    write_json(out/'EXECUTION_RECORD.json', summary)
    print('VERDICT: %s cases=%d checks=%d failed=%d' % (summary['calibration_test_status'], len(per_case),
                                                         summary['assertion_count'], len(failures)))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--implementation-revision', default='VOID')
    args = parser.parse_args()
    try:
        return run(args)
    except (ValueError, OSError, KeyError, TypeError, StopIteration) as exc:
        print('VERDICT: SKIP reason='+type(exc).__name__+': '+str(exc))
        return 3


if __name__ == '__main__':
    sys.exit(main())
