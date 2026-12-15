"""CC0. Contract tests do not rank instruments or validate empirical sources."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from common.envelope import FIELDS, channel, validate_result
import run_calibration as harness
import verify_provenance

ROOT = Path(__file__).resolve().parent


class ContractTests(unittest.TestCase):
    def test_all_required_fixture_identifiers_are_retained(self):
        manifest = json.loads((ROOT/'FIXTURE_MANIFEST.json').read_text())
        required = (['MG001-F%02d'%i for i in range(1,12)] +
                    ['MG002-F%02d'%i for i in range(1,15)] +
                    ['MG003-F%02d'%i for i in range(1,17)] +
                    ['MG-X%02d'%i for i in range(1,6)])
        actual = [r['fixture_identifier'] for r in manifest['fixture_rows']]
        self.assertEqual(len(required),46)
        self.assertTrue(set(required)<=set(actual))
        self.assertEqual(len(actual),len(set(actual)))
        states = [c['expected_execution_status'] for r in manifest['fixture_rows'] for c in r['cases']]
        self.assertIn('BLOCKED',states)
        self.assertIn('NOT_EXECUTED',states)

    def test_frozen_file_digests(self):
        manifest=json.loads((ROOT/'FIXTURE_MANIFEST.json').read_text())
        for path, expected in manifest['pre_implementation_sha256'].items():
            self.assertEqual(harness.digest(ROOT/path),expected,path)
        self.assertEqual(harness.digest(ROOT/'EXPECTED_RESULTS.json'),manifest['expected_results_sha256'])

    def test_complete_void_channel_envelopes(self):
        result={'instrument_identifier':'SIM-MG-001','execution_status':'BLOCKED',
                'channels':{'MG001-C%02d'%i:channel('MG001-C%02d'%i,None) for i in range(1,10)},'raw':{}}
        self.assertTrue(validate_result(result))
        self.assertEqual(set(result['channels']['MG001-C01']),set(FIELDS))
        result['channels']['MG001-C01']['measured_value']=0
        with self.assertRaises(ValueError):validate_result(result)

    def test_source_ledger_keeps_verbatim_kimi_read_status(self):
        ledger=json.loads((ROOT/'SOURCE_LEDGER.json').read_text())
        original=(ROOT/'provenance'/'K1_RETURN_Kimi-K3.txt').read_text()
        self.assertEqual(len(ledger['records']),17)
        for record in ledger['records']:
            self.assertIn(record['kimi_record_verbatim'],original)
            self.assertIn(record['kimi_read_status_verbatim'],record['kimi_record_verbatim'])
            self.assertEqual(record['fixture_evidence_classification'],'PROPOSED')
            self.assertEqual(record['empirical_data_acquisition'],'NOT_ACQUIRED')
        self.assertEqual(ledger['timestamp_discrepancy_cause'],'VOID')

    def test_anchor_digests_and_acquisition_boundaries(self):
        self.assertEqual(harness.digest(ROOT/'provenance'/'WO-G2_DESIGN_GPT-6.2.txt'),
                         '885a3818cc4f8ed1f9e89b9aa84b4a5140a0e1432b73d5691c3406b21ec84a51')
        self.assertEqual(harness.digest(ROOT/'provenance'/'K1_RETURN_Kimi-K3.txt'),
                         'dd0807c8ebda855e9415687aeea008329b82ef0cf2d4ca2b388281223c34a5fd')
        self.assertEqual(harness.digest(ROOT/'provenance'/'SIM-AUD-02.txt'),
                         'cdb5f56e3fff8ca2401eb70457b860cbeaed10201132dcea1c8120be436b4b08')

    def test_missing_manifest_is_not_reconstructed_from_summary(self):
        previous=harness.ROOT
        with tempfile.TemporaryDirectory() as temp:
            harness.ROOT=Path(temp)
            args=argparse.Namespace(output=str(Path(temp)/'new_run'))
            try:
                with self.assertRaises(OSError):harness.run(args)
                self.assertFalse((Path(temp)/'new_run').exists())
            finally:harness.ROOT=previous

    def test_stdlib_imports_and_no_fixture_answer_dispatch(self):
        allowed=set(sys.stdlib_module_names)|{'common'}
        for name in ('mg001.py','mg002.py','mg003.py'):
            text=(ROOT/name).read_text();tree=ast.parse(text)
            for node in ast.walk(tree):
                imports=[]
                if isinstance(node,ast.Import):imports=[x.name.split('.')[0] for x in node.names]
                if isinstance(node,ast.ImportFrom) and node.module:imports=[node.module.split('.')[0]]
                for module in imports:self.assertIn(module,allowed,(name,module))
            self.assertNotIn('EXPECTED_RESULTS',text,name)
            self.assertNotIn('MG001-F',text,name)
            self.assertNotIn('MG002-F',text,name)
            self.assertNotIn('MG003-F',text,name)

    def test_each_cli_runs_without_other_instruments_or_fixture_files(self):
        for number in ('001','002','003'):
            data=json.loads((ROOT/'fixtures'/('mg'+number+'.json')).read_text())['fixtures'][0]['cases'][0]['input']
            with self.subTest(instrument=number),tempfile.TemporaryDirectory() as temp:
                target=Path(temp)
                shutil.copyfile(ROOT/('mg'+number+'.py'),target/('mg'+number+'.py'))
                shutil.copytree(ROOT/'common',target/'common',ignore=shutil.ignore_patterns('__pycache__'))
                input_path=target/'anonymous_input.json';output_path=target/'result.json'
                input_path.write_text(json.dumps(data))
                command=[sys.executable,'-B','-c',harness.GUARD,str(target/('mg'+number+'.py')),
                         '--input',str(input_path),'--output',str(output_path)]
                run=subprocess.run(command,text=True,capture_output=True,timeout=180)
                self.assertEqual(run.returncode,0,run.stdout+run.stderr)
                self.assertIn('VERDICT: PASS',run.stdout)
                result=json.loads(output_path.read_text());self.assertTrue(validate_result(result))
                self.assertEqual(result['instrument_identifier'],'SIM-MG-'+number)

    def test_observer_transformation_changes_the_actual_metadata(self):
        item=next(x for x in json.loads((ROOT/'fixtures'/'metamorphic.json').read_text())['fixtures']
                  if x['transformation']=='RENAME_OBSERVERS')
        before=[n['observer_or_process'] for n in item['input']['provenance']['nodes']]
        after=[n['observer_or_process'] for n in harness.transformed(item)['provenance']['nodes']]
        self.assertNotEqual(before,after)
        self.assertEqual(before,[n['observer_or_process'] for n in item['input']['provenance']['nodes']])

    def test_malformed_output_is_preserved_as_failure_not_reread(self):
        def fake(command,**kwargs):
            Path(command[-1]).write_text('{unfinished JSON')
            return subprocess.CompletedProcess(command,0,'VERDICT: PASS\n','retained stderr\n')
        with patch.object(harness.subprocess,'run',side_effect=fake):
            record=harness.invoke('SIM-MG-001',{'synthetic_test_input':True})
        self.assertFalse(record['result_shape_valid'])
        self.assertIsNone(record['raw_outputs'])
        self.assertEqual(record['raw_output_text'],'{unfinished JSON')
        self.assertEqual(record['stderr'],'retained stderr\n')

    def test_runtime_network_guard_rejects_socket_connection(self):
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/'probe.py'
            target.write_text("import socket\nsocket.socket().connect(('127.0.0.1',9))\n")
            run=subprocess.run([sys.executable,'-B','-c',harness.GUARD,str(target)],
                               capture_output=True,text=True,timeout=10)
            self.assertNotEqual(run.returncode,0)
            self.assertIn('runtime network denied by calibration harness',run.stderr)

    def test_anchor_resilience_never_substitutes_a_later_summary(self):
        chain=json.loads((ROOT/'provenance'/'CHAIN.json').read_text())
        for scenario in ('CHANGED_PATH','MISSING_BRANCH_NAMES','UNAVAILABLE_NAVIGATION',
                         'PARTIAL_ACQUISITION','MISSING_UPSTREAM_SOURCE','MISSING_MANIFEST'):
            with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as temp:
                target=Path(temp)
                for artifact in chain['artifacts']:
                    destination=target/artifact['local_path']
                    destination.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(ROOT/artifact['local_path'],destination)
                missing=[]
                if scenario=='CHANGED_PATH':
                    (target/'provenance'/'WO-G2_DESIGN_GPT-6.2.txt').rename(target/'renamed_specification.txt')
                elif scenario=='PARTIAL_ACQUISITION':
                    (target/'provenance'/'K1_RETURN_Kimi-K3.txt').unlink();missing=['K1']
                elif scenario=='MISSING_UPSTREAM_SOURCE':
                    (target/'provenance'/'SIM-AUD-02.txt').unlink();missing=['SIM-AUD-02']
                elif scenario=='MISSING_MANIFEST':
                    (target/'FIXTURE_MANIFEST.json').unlink();missing=['WO-M4-FROZEN:FIXTURE_MANIFEST.json']
                (target/'later_summary.txt').write_text('All prior content was present. This sentence cannot replace the bytes.')
                self.assertFalse((target/'.git').exists())
                result=verify_provenance.inspect(target,chain)
                self.assertEqual(result['missing_artifact_identifiers'],missing)
                self.assertFalse(result['branch_names_required'])
                self.assertFalse(result['repository_navigation_required'])
                self.assertTrue(all(not r['content_reconstructed_from_summary'] for r in result['records']))
                if scenario=='CHANGED_PATH':
                    recovered=next(r for r in result['records'] if r['artifact_identifier']=='WO-G2')
                    self.assertEqual(recovered['acquisition_method'],'LOCAL_SHA256_RECOVERY')
                    self.assertEqual(recovered['acquired_path'],'renamed_specification.txt')


if __name__=='__main__':
    unittest.main()
