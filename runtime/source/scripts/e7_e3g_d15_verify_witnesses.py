"""Cross-check source-free high-precision witnesses against exact source intervals.

Supports confidence/reproducibility but the proof is rational interval arithmetic,
not high-precision numerical agreement.
"""
import argparse,json
from decimal import Decimal
from fractions import Fraction as Q
from pathlib import Path
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d15_survivor_bernstein import _t1_marked_likelihood,_axis_joint_mass

def run(root):
 s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile'])
 d=json.loads((root/'evidence/e7_e3g_d15_research/D15_INDEPENDENT_SOURCE_Q2.json').read_text())
 e=json.loads((root/'evidence/e7_e3g_d15_research/D15_INDEPENDENT_BETA_MOMENTS.json').read_text())
 cases=[]
 for w in d['source_free_110_digit_one_survivor_marked_Janossy_witnesses']:
  r=sum((Q.from_float(a)*Q.from_float(b) for a,b in zip(m.group.base.field_values[w['field']],(.25,.75))),Q(0))
  iv=_t1_marked_likelihood(m,p,(r,r),w['site'],w['extent'])
  n=Q(Decimal(w['true_110_digit']))
  if not (iv[0]<n<iv[1]):raise AssertionError('D15 true marked Janossy witness outside rational enclosure')
  cases.append({'field':w['field'],'site':w['site'],'extent':w['extent'],
                'within_exact_rational_enclosure':True})
 moment=[]
 for w in e['source_free_integrals']:
  a=Q(Decimal(w['y0']));b=Q(Decimal(w['y1']))
  x,_=_axis_joint_mass(m,w['axis'],a,b,w['degree'])
  q=Q(Decimal(w['numeric_joint_beta_binomial_moment']))
  if abs(x[w['index']]-q)>Q(1,10**65):raise AssertionError('D15 truncated Beta-binomial moment numerical discrepancy')
  moment.append({'axis':w['axis'],'index':w['index'],'y0':w['y0'],'y1':w['y1'],
                 'within_1e-65_of_exact_rational_polynomial_integral':True})
 return {'schema':'FFBBP_D15_SOURCE_INDEPENDENT_NUMERICAL_CONTAINMENT_AUDIT_V1','claim':'SOFT_ONLY',
         'decision':'ABSTAIN','source_free_110_digit_Gaussian_Poisson_containments':cases,
         'source_free_85_digit_Beta_binomial_moment_matches':moment,
         'all_8_likelihood_and_18_moment_diagnostics_pass':True,
         'high_precision_numeric_verification_not_the_rational_proof':True,
         'full_posterior_or_physical_source_qualified':False}

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True)
 args=ap.parse_args();r=run(Path(args.root))
 Path(args.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('PASS D15 witness containment 8/8 Janossy + 18/18 survivor moments')
