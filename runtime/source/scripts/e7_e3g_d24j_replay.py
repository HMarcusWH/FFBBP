"""D24J source-specific continuous Beta replay, D24I model unchanged."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction as F
from scripts.e7_e3g_d16_freeze import load
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_d24j_pair_refinement import certify_pair_refined_grid_d24j
from ffbbp.e7_e3g_d24j_mixed_births import certify_mixed_births_d24j

MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
OBS='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'

def run(root,stage):
    model,profile,epochs=load(root)
    if (model.model_digest,digest(profile.to_dict()),digest([ep.to_dict() for ep in epochs]))!=(MODEL,PROFILE,OBS):
        raise Refusal('D24J frozen model/profile/observation identity failure')
    if stage=='PAIR_G4_NORM':
        result=certify_pair_refined_grid_d24j(model,profile,epochs,grid=4,moment_radius=F(2,5),exact_second_mixture=True)
        assert result['cell_count']==256 and result['evaluated_first_discrete_field_group_site_extent_next_field_terms']==32768
    elif stage=='MIXED_P5_N5_NORM':
        result=certify_mixed_births_d24j(model,profile,epochs,parent_grid=5,newborn_grid=5,moment_radius=F(2,5))
        assert result['initial_parent_Beta_cells']==25 and result['initial_newborn_Beta_cells']==25
    else:raise Refusal('unknown D24J source-specific stage')
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',required=True)
    ap.add_argument('--stage',required=True,choices=['PAIR_G4_NORM','MIXED_P5_N5_NORM'])
    ap.add_argument('--out',required=True)
    args=ap.parse_args()
    p=Path(args.out)
    if p.exists():raise Refusal('D24J stage refuses output overwrite')
    obj=run(Path(args.root),args.stage)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('PASS',args.stage,'SHA',hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
    for k in ('continuous_density_lower_exact','continuous_density_upper_exact','survive_plus_newborn_density_lower_exact','survive_plus_newborn_density_upper_exact','replacement_density_lower_exact','replacement_density_upper_exact'):
        if obj.get(k):print(k,float(F(obj[k])),flush=True)
