"""Frozen D24O staged solver; writes new files only."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24o_adaptive_mixed import certify_mixed_adaptive
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--base-grid',type=int,default=3)
    p.add_argument('--max-splits',type=int,default=96);p.add_argument('--curvature-slices',type=int,default=2)
    p.add_argument('--joint-newborn-taylor',action='store_true');p.add_argument('--local-newborn-curvature',action='store_true');p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('D24O refuses stage overwrite')
    m,profile,ep=load(Path(a.root))
    result=certify_mixed_adaptive(m,profile,ep,base_grid=a.base_grid,
        max_splits=a.max_splits,curvature_slices=a.curvature_slices,
        local_newborn_curvature=a.local_newborn_curvature,
        joint_newborn_taylor=a.joint_newborn_taylor,verbose=True)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24O SOURCE',result['continuous_density_lower_display'],result['continuous_density_upper_display'],
        hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
