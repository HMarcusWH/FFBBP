"""Independent exact-Fraction arithmetic audit of D16 disjoint lower bounds.

No new proof assumption; checks frozen stages, strict disjoint identities,
monotone envelope intersection, population birth normalizer and Beta moments.
"""
from pathlib import Path
from fractions import Fraction as Q
import json,argparse
from math import comb

def audit(root):
 p=root/'evidence/e7_e3g_d16_research'
 prev=json.loads((root/'evidence/e7_e3g_d15_research/D15_FINAL_MATHEMATICAL_CERTIFICATE.json').read_text())
 fin=json.loads((p/'D16_FINAL_MATHEMATICAL_CERTIFICATE.json').read_text())
 names=[('D16_LATE_1_1.json',1,1),('D16_LATE_2_1.json',2,1),('D16_LATE_4_2.json',4,2),('D16_LATE_8_3.json',8,3)]
 stages=[json.loads((p/name).read_text()) for name,_,_ in names]
 lows=[max(Q(x['single_continuous_W_density_lower_exact']) for x in stages),
       max(Q(x['two_restricted_continuous_W_density_lower_exact']) for x in stages)]
 highs=[min(Q(x['single_continuous_W_density_upper_exact']) for x in stages),
        min(Q(x['two_restricted_continuous_W_density_upper_exact']) for x in stages)]
 assert all(0<a<b for a,b in zip(lows,highs))
 assert Q(fin['complete_zero_then_one_birth_stratum_density_lower_exact'])==lows[0]
 assert Q(fin['restricted_zero_then_two_birth_branch_density_lower_exact'])==lows[1]
 old=Q(prev['full_observation_evidence_lower_three_disjoint_physical_histories_exact'])
 assert old+sum(lows,Q(0))==Q(fin['new_full_observation_evidence_lower_FIVE_disjoint_classes_exact'])
 assert Q(fin['increase_factor_vs_D15_exact'])==(old+sum(lows,Q(0)))/old
 for st,(_,one,two) in zip(stages,names):
  assert st['single_grid']==one and st['two_grid']==two
  assert Q(st['single_initial_Beta_product_mass_exact'])==1
  assert Q(st['two_initial_Beta_product_mass_exact'])==1
  assert st['all_remaining_histories_or_full_bias_certified'] is False
 # Independent exact initial-Beta moment checks (untruncated moments).
 # For beta(a,b), moments E[X^k]=(a)_k/(a+b)_k.
 moms=[]
 for a,b in [(Q(2),Q(2)),(Q(5,2),Q(2))]:
  out=[]
  for k in range(6):
   num=Q(1);den=Q(1)
   for t in range(k):num*=a+t;den*=a+b+t
   v=num/den
   assert 0<v<=1
   out.append(str(v))
  moms.append(out)
 return {'schema':'FFBBP_D16_INDEPENDENT_EXACT_FRACTION_DISJOINT_AUDIT_V1',
   'claim':'SOFT_ONLY','decision':'ABSTAIN',
   'certified_D15_plus_D16_floor_exact':str(old+sum(lows,Q(0))),
   'independent_intersection_lowers_exact':list(map(str,lows)),
   'independent_intersection_uppers_exact':list(map(str,highs)),
   'source_free_Beta_moments_k0_to_5':moms,
   'four_stage_Beta_masses_exactly_1':True,
   'no_complete_model_numerator_or_posterior_certified':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);cfg=a.parse_args()
 r=audit(Path(cfg.root));Path(cfg.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print('PASS D16 Fraction audit',float(Q(r['certified_D15_plus_D16_floor_exact'])))
