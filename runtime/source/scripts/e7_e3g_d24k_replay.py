"""D24K original-source-clamped, no-overwrite full survivor grid replay CLI."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
import argparse,json,hashlib
from ffbbp.common import Refusal,digest
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24k_survivor_taylor import certify_one_survivor_d24k
MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
OBS='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'
STAGES={'SURVIVOR_G8_C8_JOINT':8,'SURVIVOR_G16_C8_JOINT':16}

def run(root,stage):
    m,p,e=load(root)
    if (m.model_digest,digest(p.to_dict()),digest([x.to_dict() for x in e]))!=(MODEL,PROFILE,OBS):
        raise Refusal('D24K pinned frozen scientific source/observation refuses change')
    if stage not in STAGES:raise Refusal('D24K stage not in source-bound research contract')
    grid=STAGES[stage]
    res=certify_one_survivor_d24k(m,p,e,parent_grid=grid,curvature_slices=8,use_joint_mark=True)
    if (res['parent_grid']!=grid or res['evaluated_discrete_field_site_extent_next_field_terms']!=grid*grid*16):
        raise Refusal('D24K incomplete source grid coverage')
    return res

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--stage',choices=tuple(STAGES),required=True);a.add_argument('--out',required=True)
    x=a.parse_args();out=Path(x.out)
    if out.exists():raise Refusal('D24K frozen output overwrite refused')
    res=run(Path(x.root),x.stage)
    out.write_text(json.dumps(res,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('PASS',x.stage,res['continuous_density_lower_display'],res['continuous_density_upper_display'],hashlib.sha256(out.read_bytes()).hexdigest())
