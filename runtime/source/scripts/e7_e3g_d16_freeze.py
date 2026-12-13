"""Frozen D16 late-newborn partial-history enclosures and fail-closed merge."""
from pathlib import Path
import argparse,json,hashlib
from fractions import Fraction as Q
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d16_late_birth import certify_late_birth_histories,SCHEMA

FOLDER='evidence/e7_e3g_d16_research'
CASES=[('D16_LATE_1_1.json',1,1),('D16_LATE_2_1.json',2,1),
       ('D16_LATE_4_2.json',4,2),('D16_LATE_8_3.json',8,3)]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
def save(path,value):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')

def load(root):
 s=read(root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json')
 return (GaussianGroupBridgeModel.from_dict(s['model']),
   SelectedGaussianProfile.from_dict(s['profile']),
   tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs']))

def merge(root):
 p=root/FOLDER
 stages=[read(p/name) for name,_,_ in CASES]
 idents={(s.get('model_sha256'),s.get('profile_sha256'),s.get('observations_sha256')) for s in stages}
 if len(idents)!=1 or any(s.get('schema')!=SCHEMA or s.get('claim')!='SOFT_ONLY' or s.get('decision')!='ABSTAIN_PARTIAL_HISTORY_ONLY'
   or not s.get('mandatory_abstention') or s.get('all_remaining_histories_or_full_bias_certified') is not False
   or s.get('full_source_posterior_certified') is not False or s.get('surviving_pair_or_all_two_newborn_states_certified') is not False
   or (s['single_grid'],s['two_grid'])!=(i,j) or s['single_initial_Beta_product_mass_exact']!='1'
   or s['two_initial_Beta_product_mass_exact']!='1'
   for s,(name,i,j) in zip(stages,CASES)):
  raise Refusal('D16 incomplete or promoted stage, source mix, or Beta mass mismatch')
 ident=next(iter(idents));single_lower=max(Q(x['single_continuous_W_density_lower_exact']) for x in stages)
 single_upper=min(Q(x['single_continuous_W_density_upper_exact']) for x in stages)
 two_lower=max(Q(x['two_restricted_continuous_W_density_lower_exact']) for x in stages)
 two_upper=min(Q(x['two_restricted_continuous_W_density_upper_exact']) for x in stages)
 if not 0<single_lower<single_upper or not 0<two_lower<two_upper:
  raise Refusal('D16 incompatible independently valid cell integral enclosures')
 parent=root/'evidence/e7_e3g_d15_research'
 parentpath=parent/'D15_FINAL_MATHEMATICAL_CERTIFICATE.json'
 hashes=read(parent/'D15_FROZEN_CONTENT_HASHES.json')
 if sha(parentpath)!=hashes['sha256_by_name'][parentpath.name]:
  raise Refusal('D16 parent D15 certificate hash does not match frozen predecessor')
 prior=read(parentpath)
 if (prior.get('model_sha256'),prior.get('profile_sha256'),prior.get('observations_sha256'))!=ident or prior.get('mandatory_abstention') is not True or prior.get('continuous_W_conditional_posterior_error_certified') is not False:
  raise Refusal('D16 cannot combine different scientific source or non-abstaining parent')
 old=Q(prior['full_observation_evidence_lower_three_disjoint_physical_histories_exact'])
 q2=read(p/'D16_UNMODIFIED_SOURCE_Q2.json')
 indep=read(p/'D16_INDEPENDENT_GAUSS_JACOBI.json')
 witnesses=read(p/'D16_INDEPENDENT_95DIGIT_WITNESSES.json')
 if not witnesses.get('all_four_marked_and_spatial_witnesses_contained') or any(x.get('full_error_certified') is True for x in (indep,witnesses)):
  raise Refusal('D16 high-precision witness missing or incorrectly promoted')
 if (q2['model_sha256'],q2['profile_sha256'],q2['observations_sha256'])!=ident or (indep['model_sha256'],indep['profile_sha256'],indep['observations_sha256'])!=ident or q2['no_quadrature_error_or_floating_point_certification'] is not True:
  raise Refusal('D16 source-free/source-q2 diagnostic identity mismatch')
 q2_single=q2['single_newborn_q2_numeric'];q2_two=q2['restricted_two_newborn_q2_numeric']
 for s in stages:
  a,b=Q(s['ideal_q2_single_lower_exact']),Q(s['ideal_q2_single_upper_exact'])
  c,d=Q(s['ideal_q2_two_restricted_lower_exact']),Q(s['ideal_q2_two_restricted_upper_exact'])
  if (Q.from_float(q2_single)<a-Q(1,10**14) or Q.from_float(q2_single)>b+Q(1,10**14)
   or Q.from_float(q2_two)<c-Q(1,10**14) or Q.from_float(q2_two)>d+Q(1,10**14)):
   raise Refusal('D16 source-q2 output far from independent ideal-q2 enclosure')
 for order,numbers in indep['orders'].items():
  if not(single_lower<float(numbers['single'])<single_upper and two_lower<float(numbers['restricted_two'])<two_upper):
   raise Refusal('D16 source-free numeric estimate outside mathematical enclosure')
 new=old+single_lower+two_lower
 return {'schema':'FFBBP_D16_DISJOINT_NEWBORN_CONTINUOUS_BETA_EVIDENCE_FLOOR_V1',
  'claim':'SOFT_ONLY','decision':'ABSTAIN_PARTIAL_NEWBORN_HISTORY_CLASSES_ONLY',
  'model_sha256':ident[0],'profile_sha256':ident[1],'observations_sha256':ident[2],
  'inherited_D15_three_history_floor_exact':str(old),
  'inherited_D15_certificate_sha256':sha(parentpath),
  'complete_zero_then_one_birth_stratum_density_lower_exact':str(single_lower),
  'complete_zero_then_one_birth_stratum_density_upper_exact':str(single_upper),
  'restricted_zero_then_two_birth_branch_density_lower_exact':str(two_lower),
  'restricted_zero_then_two_birth_branch_density_upper_exact':str(two_upper),
  'new_full_observation_evidence_lower_FIVE_disjoint_classes_exact':str(new),
  'new_full_observation_evidence_lower_display':float(new),
  'increase_factor_vs_D15_exact':str(new/old),
  'increase_factor_vs_D15_display':float(new/old),
  'one_newborn_lower_display':float(single_lower),'one_newborn_upper_display':float(single_upper),
  'two_restricted_lower_display':float(two_lower),'two_restricted_upper_display':float(two_upper),
  'independent_95digit_two_target_witnesses':len(witnesses['cases']),
  'independent_q2_unmodified_one_newborn_source_diagnostic_only':q2_single,
  'independent_q2_unmodified_two_newborn_source_diagnostic_only':q2_two,
  'five_disjoint_physical_classes_no_double_counting':True,
  'second_epoch_two_births_ONLY_RESTRICTED_BRANCH':True,
  'both_survivors_full_group_population_histories_certified':False,
  'full_continuous_W_evidence_error_or_posterior_certified':False,
  'complete_continuous_W_q2_bias_certified':False,
  'physical_sensors_or_deployment_qualified':False,'mandatory_abstention':True,
  'frozen_stage_files':[x[0] for x in CASES]}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);
 a.add_argument('--mode',choices=['stage','merge'],required=True);a.add_argument('--single-grid',type=int);a.add_argument('--two-grid',type=int)
 cfg=a.parse_args();root=Path(cfg.root)
 r=certify_late_birth_histories(*load(root),single_grid=cfg.single_grid,two_grid=cfg.two_grid) if cfg.mode=='stage' else merge(root)
 save(Path(cfg.out),r)
 print('PASS D16',cfg.mode,'low',r.get('single_lower_display',r.get('new_full_observation_evidence_lower_display')))
