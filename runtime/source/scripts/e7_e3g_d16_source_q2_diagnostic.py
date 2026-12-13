"""Unchanged B017 q2 source integration restricted to D16 disjoint histories.
Diagnostic only, never a proof of Beta quadrature or full-model posterior.
"""
import argparse,json,hashlib
from pathlib import Path
from math import fsum
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.common import digest


def compute(root):
 s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model'])
 p=SelectedGaussianProfile.from_dict(s['profile'])
 es=tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs'])
 old=[(w,pr) for w,pr in transition_row(m,None,2) if not w[0][2]]
 if len(old)!=2:raise RuntimeError('two fields of no initial birth expected')
 late=[];restricted=[];arcs=0
 for w,pr in old:
  a=pr*selected_epoch_likelihood(m,w,es[0],p,'A')
  row=transition_row(m,w,2);arcs+=len(row)
  for nw,tp in row:
   if len(nw[0][2])==1:
    late.append(a*tp*selected_epoch_likelihood(m,nw,es[1],p,'A'))
   if (w[0][0]==0 and nw[0][0]==0 and len(nw[0][2])==2
     and nw[0][3]==((0,),(1,))
     and tuple(v[1] for v in nw[0][2])==(0,0)
     and nw[1]==((0,0),(1,0))):
    restricted.append(a*tp*selected_epoch_likelihood(m,nw,es[1],p,'A'))
 if len(late)!=2*2*2*2*4 or len(restricted)!=4**2:
  raise RuntimeError(f'D16 unexpected legal finite q2 source counts: {len(late)} {len(restricted)}')
 return {'schema':'FFBBP_D16_UNMODIFIED_SOURCE_Q2_LATE_NEWBORN_DIAGNOSTIC_V1',
  'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERIC_DIAGNOSTIC_ONLY',
  'model_sha256':m.model_digest,'profile_sha256':digest(p.to_dict()),
  'observations_sha256':digest([x.to_dict() for x in es]),
  'q':2,'empty_first_epoch_worlds':len(old),'second_epoch_arcs_scanned':arcs,
  'single_newborn_q2_numeric':fsum(late),'restricted_two_newborn_q2_numeric':fsum(restricted),
  'single_eligible_paths':len(late),'two_restricted_eligible_paths':len(restricted),
  'no_quadrature_error_or_floating_point_certification':True,'no_complete_posterior_claim':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 x=a.parse_args();o=compute(Path(x.root));Path(x.out).write_text(json.dumps(o,indent=2,sort_keys=True)+'\n');print('PASS D16 source q2',o['single_newborn_q2_numeric'],o['restricted_two_newborn_q2_numeric'],o['single_eligible_paths'],o['two_restricted_eligible_paths'])
