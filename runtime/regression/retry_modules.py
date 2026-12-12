"""Retry unobserved, complete modules from a primary + missing-only receipts (no failed IDs)."""
import argparse, sys, json
from pathlib import Path
from collections import defaultdict
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('bundle',type=Path)
p.add_argument('primary',type=Path)
p.add_argument('--previous',nargs='*',type=Path,default=[])
p.add_argument('--batch',nargs='+',required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.bundle.resolve()/'regression'))
import run
run.check()
run.verify()
before=run.source_id()
reports=[json.loads((d/'results.json').read_bytes()) for d in [a.primary,*a.previous]]
if any(r['source_sha256']!=before or r['release_authorized'] is not False for r in reports):
 raise ValueError('incompatible sweep')
batches={tag:(name,ids) for name,tags in run.selections().items() for tag,ids in tags.items()}
todo=defaultdict(dict)
for tag in a.batch:
 name,ids=batches[tag]
 r=reports[0]['runs'][tag]
 if r['unexpected'] or r['observed'] or set(r['missing'])!=ids:raise ValueError('batch already has observations')
 modules={k.split('::',1)[0] for k in ids}
 for m in sorted(modules):
    key=tag+'--'+m
    required={i for i in ids if i.split('::',1)[0]==m}
    prior=[t['runs'][key] for t in reports[1:] if key in t['runs']]
    if any(v['unexpected'] or v['expected']!=len(required) for v in prior):
        raise ValueError('unexpected module')
    if any(v['observed'] for v in prior):continue
    todo[name][key]=required
out=a.out.resolve()
if out.is_relative_to(a.bundle.resolve()) or not todo:raise ValueError('no eligible modules or invalid destination')
out.mkdir(mode=0o700,parents=True,exist_ok=False)
r=run.sweep(todo,out,1)
run.check()
raise SystemExit(0 if all(row['all_passed'] for row in r['runs'].values()) else 1)
