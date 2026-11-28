"""Fail closed if a clothing candidate changes the locked rig or animation."""
import json, sys
from pathlib import Path

baseline, candidate = [json.loads(Path(p).read_text(encoding='utf-8')) for p in sys.argv[1:3]]
errors=[]
if baseline.get('schema')!=2 or candidate.get('schema')!=2:
    raise SystemExit('Both records must be generated with schema 2; older records lack protected mesh checks.')
for category in ('bones','actions','samples','scene','protected_meshes','rig_object'):
    left,right=baseline[category],candidate[category]
    for name in sorted(left.keys() | right.keys()):
        if left.get(name)!=right.get(name):
            errors.append(f'{category}: {name}')
result={'passed':not errors,'baseline':baseline['source'],'candidate':candidate['source'],'differences':errors,
        'actions':len(baseline['actions']),'frames':sum(x['frames'] for x in baseline['samples'].values())}
print(json.dumps(result,ensure_ascii=False,indent=2))
sys.exit(1 if errors else 0)
