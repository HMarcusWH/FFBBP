"""D24N output must be a fresh path and source digest matched; never overwrite."""
from __future__ import annotations
from pathlib import Path
import argparse,json,hashlib
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24n_adaptive_pair import certify_pair_adaptive
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True)
    p.add_argument('--base-grid',type=int,default=3)
    p.add_argument('--max-splits',type=int,default=48)
    p.add_argument('--curvature-slices',type=int,default=2)
    p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('D24N frozen output refuses overwrite')
    model,profile,epochs=load(Path(a.root))
    r=certify_pair_adaptive(model,profile,epochs,base_grid=a.base_grid,max_splits=a.max_splits,curvature_slices=a.curvature_slices)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24N',r['continuous_density_lower_display'],r['continuous_density_upper_display'], 'sha256',hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
