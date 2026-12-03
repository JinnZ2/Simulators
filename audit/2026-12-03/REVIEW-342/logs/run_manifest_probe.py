import sys, warnings; warnings.simplefilter('ignore'); sys.path.insert(0,'tools')
import run_manifest as rm
out=rm.build(); recs=out[0] if isinstance(out,tuple) else out
if isinstance(recs,dict): recs=recs.get('records',recs)
for r in recs:
    if r.get('class')=='REDIRECT' and r.get('target_state') not in ('RESOLVES',None):
        print(r['target_state'], r['path'], '->', r.get('target_path') or r.get('redirect_target'))
print('violations:', sorted(r['path'] for r in rm.violations(recs)))
