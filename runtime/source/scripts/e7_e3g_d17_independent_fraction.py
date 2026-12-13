"""Source-independent rational recomposition of D17 disjoint-history floor.
Only interprets frozen Fraction strings and D16 ancestry, never calls solver.
"""
from __future__ import annotations
import argparse,json,hashlib
from fractions import Fraction as F
from pathlib import Path

def independent(root):
 p=root/'evidence/e7_e3g_d17_research'
 lines=[json.loads((p/f'D17_FULL_TWO_NEWBORNS_GRID_{i}.json').read_text()) for i in (1,2,3)]
 low=max(F(x['continuous_density_lower_exact']) for x in lines)
 high=min(F(x['continuous_density_upper_exact']) for x in lines)
 if not 0<low<high or any(F(x['full_beta_mass_exact'])!=1 for x in lines):
  raise ValueError('D17 incompatible intervals or Beta-mass total')
 ancestor=json.loads((root/'evidence/e7_e3g_d16_research/D16_FINAL_MATHEMATICAL_CERTIFICATE.json').read_text())
 a=F(ancestor['inherited_D15_three_history_floor_exact'])
 b=F(ancestor['complete_zero_then_one_birth_stratum_density_lower_exact'])
 c=F(ancestor['restricted_zero_then_two_birth_branch_density_lower_exact'])
 old=F(ancestor['new_full_observation_evidence_lower_FIVE_disjoint_classes_exact'])
 if old!=a+b+c or low<=c:raise ValueError('D17 illegal overlap or no improvement')
 new=a+b+low
 q2lo=F(lines[0]['ideal_q2_density_lower_exact'])
 q2hi=F(lines[0]['ideal_q2_density_upper_exact'])
 error=max(q2hi-low,high-q2lo)
 return {'schema':'FFBBP_D17_INDEPENDENT_STANDARD_LIBRARY_FRACTION_AUDIT_V1',
    'claim':'SOFT_ONLY','decision':'ABSTAIN',
    'old_floor_exact':str(old),'replacement_full_two_lower_exact':str(low),
    'replacement_full_two_upper_exact':str(high),
    'new_floor_exact':str(new),'new_floor_display':float(new),
    'q2_bias_for_this_history_only_upper_exact':str(error),
    'no_double_counting':True,'not_global_q2_posterior_or_bias':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 args=a.parse_args();result=independent(Path(args.root))
 Path(args.out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print('PASS D17 independent Fraction',result['new_floor_display'])
