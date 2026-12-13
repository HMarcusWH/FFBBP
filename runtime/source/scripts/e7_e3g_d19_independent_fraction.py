"""Independent standard-library Fraction recomposition of D19 disjoint evidence.

Does not import D19 proof or merge implementation. Checks immutable D18 input.
"""
from __future__ import annotations
import argparse,json,hashlib
from fractions import Fraction as Q
from pathlib import Path

def check(root):
 root=Path(root);p=root/'evidence/e7_e3g_d19_research';parent=root/'evidence/e7_e3g_d18_research'
 def read(f):return json.loads(f.read_text())
 parent_doc=parent/'D18_FINAL_MATHEMATICAL_CERTIFICATE.json';old=read(parent_doc)
 hashes=read(parent/'D18_FROZEN_CONTENT_HASHES.json')['sha256_by_name']
 if hashlib.sha256(parent_doc.read_bytes()).hexdigest()!=hashes[parent_doc.name]:raise ValueError('D19 parent mismatch')
 stages=[read(p/k) for k in ('D19_INITIAL_PAIR_SINGLETON_G1.json','D19_INITIAL_PAIR_SINGLETON_G2.json','D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json')]
 if any(d.get('mandatory_abstention') is not True or d.get('full_continuous_W_posterior_or_q2_bias_certified') is not False for d in stages):
  raise ValueError('D19 independent claims not fail-closed')
 lower=max(Q(k['continuous_density_lower_exact']) for k in stages)
 upper=min(Q(k['continuous_density_upper_exact']) for k in stages)
 prior=Q(old['new_full_observation_evidence_lower_exact'])
 if not 0<lower<upper or prior<=0:raise ValueError('D19 invalid independent intersection')
 res={'schema':'FFBBP_D19_INDEPENDENT_FRACTION_DISJOINT_RECOMPOSITION_V1',
   'source_independent_of_D19_merge_code':True,
   'history_disjointness':'D18 N0=2,N1=0; D19 N0=2,N1=1; prior D17 N0 in (0,1)',
   'stage_intersection_lower_exact':str(lower),'stage_intersection_upper_exact':str(upper),
   'parent_D18_floor_exact':str(prior),'new_full_floor_exact':str(prior+lower),
   'new_full_floor_display':float(prior+lower),
   'continuous_posterior_certified':False,'mandatory_abstention':True}
 return res

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
 a=p.parse_args();r=check(Path(a.root));Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('PASS D19 independent Fraction',r['new_full_floor_display'])
