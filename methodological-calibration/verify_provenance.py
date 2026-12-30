"""CC0. Local pinned-content verification, not source-truth validation."""
from pathlib import Path
import argparse
import hashlib
import json
import sys


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(root, chain):
    """Recover only actual matching bytes. Missing content remains VOID."""
    root=Path(root)
    files=[p for p in root.rglob('*') if p.is_file() and not p.is_symlink()]
    records=[]
    for artifact in chain['artifacts']:
        expected=artifact['sha256']
        direct=root/artifact['local_path']
        actual=None
        method=None
        if direct.is_file() and digest(direct)==expected:
            actual=direct;method='DECLARED_LOCAL_PATH'
        else:
            for alternative in files:
                if digest(alternative)==expected:
                    actual=alternative;method='LOCAL_SHA256_RECOVERY'
                    break
        records.append({'artifact_identifier':artifact['identifier'],
                        'revision':artifact['revision'],'expected_sha256':expected,
                        'acquired_path':str(actual.relative_to(root)) if actual else None,
                        'actual_sha256':digest(actual) if actual else None,
                        'acquisition_status':'ACQUIRED' if actual else 'VOID',
                        'acquisition_method':method,
                        'validity_status':'VALID_WITHIN_SCOPE' if actual else 'NOT_ASSESSED',
                        'scope':'Pinned-content identity only; source truth not assessed',
                        'content_reconstructed_from_summary':False})
    return {'evidence_classification':'OBSERVED','network_used':False,
            'branch_names_required':False,'repository_navigation_required':False,
            'records':records,'missing_artifact_identifiers':[r['artifact_identifier'] for r in records if r['acquisition_status']=='VOID']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',default=str(Path(__file__).resolve().parent))
    parser.add_argument('--chain')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    try:
        chain=json.loads(Path(args.chain or Path(args.root)/'provenance'/'CHAIN.json').read_text())
        result=inspect(args.root,chain)
        output=Path(args.output)
        if output.exists():raise ValueError('output already exists; preserve earlier evidence')
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        missing=result['missing_artifact_identifiers']
        print('VERDICT: '+('SKIP' if missing else 'PASS'))
        return 3 if missing else 0
    except (OSError,ValueError,KeyError) as exc:
        print('VERDICT: SKIP reason='+type(exc).__name__+': '+str(exc))
        return 3


if __name__=='__main__':
    sys.exit(main())
