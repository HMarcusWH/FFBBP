"""D24I add-only: actual source replay of finer parent Beta partitions.

All probabilities are exact-rational outward enclosures from inherited source
D21/D23 functions. No softmax, dependence, conditional survivor, nuisance, group,
site, extent, or marked Janossy term is omitted.
"""
from __future__ import annotations
import argparse,json,hashlib
from fractions import Fraction as Q
from pathlib import Path
from ffbbp.common import Refusal
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d24i_pair_grid_refinement import certify_pair_refined_grid
from ffbbp.e7_e3g_d24i_mixed_births import certify_mixed_births

def run(root,stage):
 m,p,eps=load(root)
 if stage=='PAIR_G4_R2_5':
  z=certify_pair_refined_grid(m,p,eps,grid=4,moment_radius=Q(2,5),exact_second_mixture=True)
  assert z['cell_count']==256 and z['evaluated_first_discrete_field_group_site_extent_next_field_terms']==32768
  return z
 if stage=='MIXED_P5_N5_R2_5':
  z=certify_mixed_births(m,p,eps,parent_grid=5,newborn_grid=5,moment_radius=Q(2,5))
  assert z['initial_parent_Beta_cells']==25 and z['initial_newborn_Beta_cells']==25
  return z
 raise Refusal('D24I unknown stage')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--stage',required=True,choices=['PAIR_G4_R2_5','MIXED_P5_N5_R2_5']);a.add_argument('--out',required=True);z=a.parse_args()
 o=Path(z.out)
 if o.exists():raise Refusal('D24I stage refuses overwrites')
 ans=run(Path(z.root),z.stage)
 o.parent.mkdir(parents=True,exist_ok=True)
 o.write_text(json.dumps(ans,sort_keys=True,indent=2,allow_nan=False)+'\n')
 print('PASS',z.stage,hashlib.sha256(o.read_bytes()).hexdigest(),ans.get('continuous_density_lower_display',ans.get('survive_plus_newborn_density_lower_display')),ans.get('continuous_density_upper_display',ans.get('survive_plus_newborn_density_upper_display')))
