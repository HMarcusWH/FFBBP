"""D23 frozen replay, independent proof, status and immutable evidence hashes."""
from pathlib import Path
import argparse,json,hashlib
from fractions import Fraction as F
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d23_refined_cardinality import certify
from scripts.e7_e3g_d23_independent_fraction import check
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d21_mixed_births import certify_mixed_births
from ffbbp.e7_e3g_d23_pair_grid_refinement import certify_pair_refined_grid
from ffbbp.e7_e3g_d20_initial_pair_double_survivor import certify_initial_pair_both_survive

FOLDER='evidence/e7_e3g_d23_research'
STAGES={'MIXED_P2_N3_R2_5.json':('mixed',2,3),
        'MIXED_P3_N3_R2_5.json':('mixed',3,3),
        'MIXED_P4_N4_R2_5.json':('mixed',4,4),
        'PAIR_G3_R2_5.json':('pair',3,None)}
PROOF=(*STAGES, 'D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json',
       'D23_INDEPENDENT_FRACTION_32_VERTICES.json',
       'D23_PAIR_G2_PARITY.json',
       'PAIR_G2_R1_2.json',
       'D23_NEGATIVE_CANDIDATE_PAIR_RADIUS_1_2.json',
       'D23_SCIENTIFIC_STATUS.json')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')
def jsonread(p):return json.loads(Path(p).read_text())

def freeze_stage(root,name):
 if name not in STAGES:raise Refusal('D23 unaudited source stage')
 typ,np,nn=STAGES[name]
 model,profile,epochs=load(root)
 if typ=='mixed':return certify_mixed_births(model,profile,epochs,parent_grid=np,newborn_grid=nn,moment_radius=F(2,5))
 return certify_pair_refined_grid(model,profile,epochs,grid=np,moment_radius=F(2,5),exact_second_mixture=True)

def pair_parity(root):
 model,profile,epochs=load(root)
 inherited=jsonread(Path(root)/'evidence/e7_e3g_d20_research/D20_PAIR_G2_FULL_MIX_MOMENTS.json')
 new=certify_pair_refined_grid(model,profile,epochs,grid=2,moment_radius=F(2,5),exact_second_mixture=True)
 if any(inherited[key]!=new[key] for key in
   ('continuous_density_lower_exact','continuous_density_upper_exact','evaluated_first_discrete_field_group_site_extent_next_field_terms',
    'distinct_second_epoch_mixtures_evaluated','model_sha256','profile_sha256','observations_sha256')):
  raise Refusal('D23 grid-two generalized code does not reproduce frozen D20 source')
 return {'schema':'FFBBP_D23_GENERALIZED_PAIR_GRID_2_EXACT_SOURCE_PARITY_V1',
  'claim':'SOFT_ONLY','mandatory_abstention':True,
  'original_D20_refined_source_parity_exact':True,
  'continuous_density_lower_exact':new['continuous_density_lower_exact'],
  'continuous_density_upper_exact':new['continuous_density_upper_exact'],
  'same_discrete_support_count':True,'independent_model_not_validated':True}

def status():return {'schema':'FFBBP_D23_SCIENTIFIC_STATUS_V1',
 'claim':'SOFT_ONLY','mandatory_abstention':True,
 'all_ten_disjoint_continuous_W_history_classes_preserved':True,
 'global_q2_terminal_cardinality_bound_improved':True,
 'full_field_group_trajectory_posterior_certified':False,
 'sensor_calibration_actor_attribution_or_deployment_authorized':False,
 'canonical_dev39_1216_suite_rerun':False,
 'dev39_modified':False,'dev40_promoted':False,'Google_Drive_master_index_updated':False}

def hashes(root):
 p=Path(root)/FOLDER
 return {'schema':'FFBBP_D23_FROZEN_CONTENT_HASHES_V1','claim':'SOFT_ONLY',
  'mandatory_abstention':True,'sha256_by_name':{name:sha(p/name) for name in PROOF},
  'full_joint_posterior_or_operational_claims_certified':False}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--mode',required=True,
 choices=['stage','proof','independent','status','hashes','parity','negative']);a.add_argument('--stage');a.add_argument('--out',required=True)
 z=a.parse_args();r=Path(z.root)
 if z.mode=='stage':ans=freeze_stage(r,z.stage)
 elif z.mode=='proof':ans=certify(r)
 elif z.mode=='independent':ans=check(r,r/FOLDER/'D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json')
 elif z.mode=='status':ans=status()
 elif z.mode=='hashes':ans=hashes(r)
 elif z.mode=='parity':ans=pair_parity(r)
 else:
  p=jsonread(r/FOLDER/'PAIR_G2_R1_2.json')
  old=jsonread(r/'evidence/e7_e3g_d20_research/D20_PAIR_G2_FULL_MIX_MOMENTS.json')
  if not (p.get('schema')=='FFBBP_D20_COMPLETE_INITIAL_PAIR_TWO_SURVIVORS_CONDITIONAL_BETA_V1'
    and p.get('grid')==2 and p.get('moment_radius_exact')=='1/2'
    and p.get('second_group_site_extent_exact_mixture_enclosed') is True
    and p.get('model_sha256')==old.get('model_sha256')
    and p.get('mandatory_abstention') is True):
   raise Refusal('D23 negative control source/model invalid')
  ans={'schema':'FFBBP_D23_NEGATIVE_RADIUS_REFINEMENT_V1','claim':'SOFT_ONLY',
   'candidate_lower_exact':p['continuous_density_lower_exact'],'candidate_upper_exact':p['continuous_density_upper_exact'],
   'original_lower_exact':old['continuous_density_lower_exact'],
   'original_upper_exact':old['continuous_density_upper_exact'],
   'candidate_tightens_both_bounds':F(p['continuous_density_lower_exact'])>F(old['continuous_density_lower_exact']) and F(p['continuous_density_upper_exact'])<F(old['continuous_density_upper_exact']),
   'decision':'REJECT_CANDIDATE_DO_NOT_USE_IN_PROOF','mandatory_abstention':True}
 save(z.out,ans)
 print('PASS D23',z.mode,z.stage or '',z.out)
