"""Reproducible D24M frozen-source stage, no source mutation, no output overwrite."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24m_mixed_taylor import certify_survivor_newborn_d24m

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',required=True)
    ap.add_argument('--parent-grid',type=int,default=5)
    ap.add_argument('--newborn-grid',type=int,default=5)
    ap.add_argument('--curvature-slices',type=int,default=2)
    ap.add_argument('--local-newborn-curvature',action='store_true')
    ap.add_argument('--out',required=True)
    a=ap.parse_args();path=Path(a.out)
    if path.exists():raise ValueError('D24M frozen numeric stage refuses overwrite')
    m,p,ep=load(Path(a.root))
    result=certify_survivor_newborn_d24m(m,p,ep,parent_grid=a.parent_grid,
        newborn_grid=a.newborn_grid,curvature_slices=a.curvature_slices,
        local_newborn_curvature=a.local_newborn_curvature)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24M MIXED HISTORY',result['continuous_density_lower_display'],
          result['continuous_density_upper_display'],
          'SHA256',hashlib.sha256(path.read_bytes()).hexdigest())
