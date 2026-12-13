"""D15 single pinned source-survivor stratum freeze and scoped mathematics merge."""
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d15_survivor_bernstein import certified_one_survivor,SCHEMA
from ffbbp.common import Refusal,digest

FOLDER='evidence/e7_e3g_d15_research'

def load(root):
 s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 return (GaussianGroupBridgeModel.from_dict(s['model']),SelectedGaussianProfile.from_dict(s['profile']),
    tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs']))

def save(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')

def merge(root):
 p=root/FOLDER
 cases=[json.loads((p/name).read_text()) for name in (
  'D15_BASE_1_1.json','D15_BERNSTEIN_2_2.json','D15_CHEB_4_1_RADIUS_1_3.json','D15_SUPPORT_8_1.json')]
 ids={(r['model_sha256'],r['profile_sha256'],r['observations_sha256']) for r in cases}
 if len(ids)!=1 or any(r.get('schema')!=SCHEMA or not r.get('mandatory_abstention') or r.get('full_continuous_W_posterior_or_full_quadrature_bias_certified') is not False for r in cases):
  raise Refusal('D15 attempted cross-model combination or scientific promotion')
 lo=max(Q(r['continuous_W_survivor_stratum_density_lower_exact']) for r in cases)
 hi=min(Q(r['continuous_W_survivor_stratum_density_upper_exact']) for r in cases)
 if not Q(0)<lo<hi:raise Refusal('D15 incompatible separate certified survivor enclosures')
 # Previous D14 64-leaf exact history result is inherited unchanged, with its
 # own source-level frozen-content SHA. No D15 rerun can retroactively alter it.
 d14folder=root/'evidence/e7_e3g_d14_research'
 d14path=d14folder/'D14_ADAPTIVE_LEAVES_64.json'
 d14bytes=d14path.read_bytes()
 d14hash=json.loads((d14folder/'D14_FROZEN_CONTENT_HASHES.json').read_text())
 if hashlib.sha256(d14bytes).hexdigest()!=d14hash['sha256_by_name']['D14_ADAPTIVE_LEAVES_64.json']:
  raise Refusal('D15 refuses unverified D14 frozen parent certificate')
 prior=json.loads(d14bytes)
 ident=next(iter(ids))
 if (prior['model_sha256'],prior['profile_sha256'],prior['observations_sha256'])!=ident or prior.get('full_continuous_W_vs_q2_bias_certified') is not False:
  raise Refusal('D15 prior exact history is not the same frozen Gaussian record')
 d14floor=Q(prior['improved_global_evidence_lower_from_TWO_DISJOINT_HISTORIES_exact'])
 if d14floor<=0:raise Refusal('D15 previous disjoint-history evidence floor invalid')
 independent=json.loads((p/'D15_INDEPENDENT_SOURCE_Q2.json').read_text())
 if independent['model_sha256']!=ident[0] or independent['diagnostic_only_not_an_interval_certificate'] is not True:
  raise Refusal('D15 source numeric witness not a proof')
 q2=independent['unmodified_source_q2_survivor_history_density_binary64']
 if not (float(lo)<q2<float(hi)):raise Refusal('D15 independent source witness falls outside enclosure; investigate')
 return {'schema':'FFBBP_D15_FINAL_DISJOINT_SURVIVOR_BETA_MOMENT_CERTIFICATE_V1',
    'claim':'SOFT_ONLY','decision':'ABSTAIN_PARTIAL_HISTORIES_ONLY',
    'model_sha256':ident[0],'profile_sha256':ident[1],
    'observations_sha256':ident[2],
    'certified_survivor_history_lower_exact':str(lo),'certified_survivor_history_upper_exact':str(hi),
    'certified_survivor_lower_display':float(lo),'certified_survivor_upper_display':float(hi),
    'survivor_width_display':float(hi-lo),
    'inherited_D14_64leaf_two_disjoint_histories_evidence_floor_exact':str(d14floor),
    'full_observation_evidence_lower_three_disjoint_physical_histories_exact':str(d14floor+lo),
    'full_observation_evidence_lower_three_disjoint_physical_histories_display':float(d14floor+lo),
    'evidence_floor_increase_factor_over_D14_64leaf_exact':str((d14floor+lo)/d14floor),
    'evidence_floor_increase_factor_display':float((d14floor+lo)/d14floor),
    'historical_D14_64leaf_content_sha256':hashlib.sha256(d14bytes).hexdigest(),
    'frozen_mathematical_enclosures_combined':4,
    'exact_joint_parent_Beta_and_child_Beta_binomial_moments':True,
    'nonpolynomial_conditional_Beta_mean_variance_Chebyshev_bound':True,
    'positive_lower_computed_from_child_full_support_and_conditional_moment_tails':True,
    'Bernstein_surrogate_approximation_budget_included_but_currently_not_tightening':True,
    'source_q2_survivor_history_binary64_numeric_DIAGNOSTIC_ONLY':q2,
    'independent_continuous_Gauss_Jacobi_DIAGNOSTIC_ONLY':independent['independent_numerical_continuous_Beta_Markov_Gauss_Jacobi'],
    'source_q2_vs_exact_real_continuous_W_survivor_bias_certified':False,
    'all_history_evidence_upper_or_exact_full_evidence_certified':False,
    'continuous_W_conditional_posterior_error_certified':False,
    'real_world_sensors_entities_military_security_production_qualified':False,
    'mandatory_abstention':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True)
 a.add_argument('--mode',choices=('stage','merge'),required=True)
 a.add_argument('--grid',type=int);a.add_argument('--degree',type=int)
 a.add_argument('--radius',choices=('none','1/3'),default='none');a.add_argument('--out',required=True)
 cfg=a.parse_args();root=Path(cfg.root)
 if cfg.mode=='stage':
  m,p,ep=load(root)
  r=certified_one_survivor(m,p,ep,parent_grid=cfg.grid,bernstein_degree=cfg.degree,
                           moment_radius=None if cfg.radius=='none' else Q(1,3))
 else:r=merge(root)
 save(Path(cfg.out),r)
 print('PASS D15',cfg.mode,'lower',r.get('survivor_lower_display',r.get('certified_survivor_lower_display')))
