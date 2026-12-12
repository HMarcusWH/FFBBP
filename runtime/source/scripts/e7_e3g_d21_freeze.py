"""Frozen D21 stages, exact Fraction partition merger and nonpromotion locks."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
import json,hashlib,argparse
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d21_mixed_births import certify_mixed_births,SCHEMA
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d21_partition import compute as partition
from scripts.e7_e3g_d21_independent_fraction import compute as independent
from scripts.e7_e3g_d21_source_q2 import compute as sourceq2
from scripts.e7_e3g_d21_independent_witnesses import compute as witnesses
from scripts.e7_e3g_d21_independent_q2_partition import compute as q2sum

FOLDER='evidence/e7_e3g_d21_research'
STAGES=(('D21_MIXED_G1.json',1,None),('D21_MIXED_G2.json',2,None),
        ('D21_MIXED_G2_MOMENTS.json',2,Q(2,5)))
PROOF=('D21_MIXED_G1.json','D21_MIXED_G2.json','D21_MIXED_G2_MOMENTS.json',
       'D21_SOURCE_Q2.json','D21_INDEPENDENT_110DIGIT_WITNESSES.json',
       'D21_COMPLETE_PARTITION.json','D21_INDEPENDENT_FRACTION.json',
       'D21_SOURCE_Q2_STRUCTURAL_SUM.json','D21_FINAL_MATHEMATICAL_CERTIFICATE.json','D21_SCIENTIFIC_STATUS.json')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,x):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')

def merged(root):
 root=Path(root);p=root/FOLDER
 arr=[];ids=None
 for filename,grid,radius in STAGES:
  d=read(p/filename)
  if (d.get('schema')!=SCHEMA or d.get('claim')!='SOFT_ONLY' or d.get('mandatory_abstention') is not True
       or d.get('replacement_complete') is not True or d.get('survive_plus_newborn_complete') is not True
       or d.get('initial_parent_Beta_cells')!=grid*grid or d.get('initial_newborn_Beta_cells')!=grid*grid
       or d.get('conditional_moment_radius_exact')!=(str(radius) if radius is not None else None)
       or d.get('global_continuous_W_vs_finite_q2_error_certified') is not False
       or d.get('full_continuous_W_posterior_error_certified') is not False):
   raise Refusal('D21 frozen stage invalid or unauthorized promotion')
  idtuple=tuple(d[k] for k in ('model_sha256','profile_sha256','observations_sha256'))
  if ids is None:ids=idtuple
  elif ids!=idtuple:raise Refusal('D21 inconsistent frozen stages')
  arr.append(d)
 lo_r=max(Q(d['replacement_density_lower_exact']) for d in arr)
 hi_r=min(Q(d['replacement_density_upper_exact']) for d in arr)
 lo_s=max(Q(d['survive_plus_newborn_density_lower_exact']) for d in arr)
 hi_s=min(Q(d['survive_plus_newborn_density_upper_exact']) for d in arr)
 if not (0<lo_r<=hi_r and 0<lo_s<=hi_s):raise Refusal('D21 incompatible mixed history enclosures')
 q2=read(p/'D21_SOURCE_Q2.json')
 if (tuple(q2[k] for k in ('model_sha256','profile_sha256','observations_sha256'))!=ids or
     q2.get('complete_mixed_source_paths')!={'survive_newborn':32768,'replacement':1024}
     or q2.get('mandatory_abstention') is not True or
     q2.get('not_a_continuous_W_quadrature_or_posterior_certificate') is not True):
  raise Refusal('D21 unchanged-source q2 witness altered')
 if not (lo_r<Q.from_float(q2['replacement_q2_source_binary64'])<hi_r
       and lo_s<Q.from_float(q2['survive_newborn_q2_source_binary64'])<hi_s):
  raise Refusal('D21 source q2 diagnostic not enclosed (not a proof of q2 bias)')
 zq=q2sum(root)
 if zq!=read(p/'D21_SOURCE_Q2_STRUCTURAL_SUM.json') or zq['absolute_binary64_sum_difference']>1e-14:
  raise Refusal('D21 independent complete-q2 structural ledger fails source parity')
 w=read(p/'D21_INDEPENDENT_110DIGIT_WITNESSES.json')
 if (w.get('all_contained') is not True or len(w.get('witnesses',[]))!=4 or
       len(w.get('population_witnesses',[]))!=4 or
       not all(z.get('contained') for z in w['witnesses']+w['population_witnesses'])):
  raise Refusal('D21 high precision witnesses missing')
 cont=partition(root);src=read(p/'D21_COMPLETE_PARTITION.json')
 if cont!=src:raise Refusal('D21 frozen complete physical history partition changed')
 if (src.get('complete_structural_history_partition_proven') is not True or
       src.get('full_posterior_distribution_or_q2_bias_certified') is not False or
       src.get('mandatory_abstention') is not True):
  raise Refusal('D21 complete partition proof or refusal changed')
 independent_val=independent(root)
 if independent_val!=read(p/'D21_INDEPENDENT_FRACTION.json'):
  raise Refusal('D21 independent Fraction recomposition differs')
 ancestor_file=root/'evidence/e7_e3g_d20_research/D20_FINAL_MATHEMATICAL_CERTIFICATE.json'
 d20=read(ancestor_file)
 d20lock=read(root/'evidence/e7_e3g_d20_research/D20_FROZEN_CONTENT_HASHES.json')
 if sha(ancestor_file)!=d20lock['sha256_by_name'][ancestor_file.name]:
  raise Refusal('D21 immutable D20 mathematical certificate changed')
 if Q(src['full_evidence_density_lower_exact'])<=Q(d20['new_full_observation_evidence_lower_exact']):
  raise Refusal('D21 no strict evidence floor improvement')
 return {'schema':'FFBBP_D21_FULL_STRUCTURAL_HISTORY_CARDINALITY_CERTIFICATE_V1',
  'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_Q2_BIAS_NUMERIC_ERROR_AND_PHYSICAL_POSTERIOR_OPEN',
  'model_sha256':ids[0],'profile_sha256':ids[1],'observations_sha256':ids[2],
  'immutable_D20_math_sha256':sha(ancestor_file),
  'mixed_history_replacement_lower_exact':str(lo_r),'mixed_history_replacement_upper_exact':str(hi_r),
  'mixed_history_survive_newborn_lower_exact':str(lo_s),'mixed_history_survive_newborn_upper_exact':str(hi_s),
  'all_ten_structural_histories_disjoint_and_covered':True,
  'full_continuous_W_evidence_lower_exact':src['full_evidence_density_lower_exact'],
  'full_continuous_W_evidence_upper_exact':src['full_evidence_density_upper_exact'],
  'full_continuous_W_evidence_lower_display':src['full_evidence_density_lower_display'],
  'full_continuous_W_evidence_upper_display':src['full_evidence_density_upper_display'],
  'historical_D20_evidence_lower_exact':src['historical_D20_lower_exact'],
  'continuous_W_terminal_cardinality_probability_intervals':src['event_posteriors_conditional_on_exact_continuous_W_model'],
  'P_at_least_one_alive_lower_exact':src['P_at_least_one_alive_lower_exact'],
  'P_at_least_one_alive_upper_exact':src['P_at_least_one_alive_upper_exact'],
  'P_at_least_one_alive_lower_display':src['P_at_least_one_alive_lower_display'],
  'P_at_least_one_alive_upper_display':src['P_at_least_one_alive_upper_display'],
  'unmodified_q2_source_mixed_path_counts':q2['complete_mixed_source_paths'],
  'finite_q2_source_numeric_only_mixed_contributions':{
     'replacement':q2['replacement_q2_source_binary64'],
     'survive_newborn':q2['survive_newborn_q2_source_binary64']},
  'recomputed_high_precision_witness_count':8,
  'independent_fraction_budget_matches':True,
  'frozen_source_q2_full_ten_class_evidence_identity':zq['whole_frozen_q2_source_inference_structural_paths_accounted_for'],
  'original_D11_source_q2_density_binary64':zq['original_d11_full_second_mark_q2_density_binary64'],
  'global_continuous_W_vs_finite_q2_error_certified':False,
  'full_continuous_W_posterior_distribution_certified':False,
  'fine_field_group_or_physical_source_qualification':False,
  'dev39_modified':False,'dev40_promoted':False,
  'mandatory_abstention':True}

def frozen_hashes(root):
 root=Path(root);p=root/FOLDER
 return {'schema':'FFBBP_D21_FROZEN_MIXED_BIRTH_AND_TERMINAL_CARDINALITY_HASHES_V1',
  'claim':'SOFT_ONLY','decision':'ABSTAIN',
  'sha256_by_name':{name:sha(p/name) for name in PROOF},
  'full_q2_bias_or_full_numeric_posterior_certified':False,
  'mandatory_abstention':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 a.add_argument('--mode',choices=['stage','q2','witness','partition','fraction','q2sum','merge','hashes'],required=True)
 a.add_argument('--grid',type=int);a.add_argument('--moments',action='store_true')
 z=a.parse_args();root=Path(z.root)
 if z.mode=='stage':
  radius=Q(2,5) if z.moments else None
  if (z.grid,radius) not in {(g,r) for _,g,r in STAGES}:raise Refusal('D21 unsupported freeze stage')
  result=certify_mixed_births(*load(root),parent_grid=z.grid,newborn_grid=z.grid,moment_radius=radius)
 elif z.mode=='q2':result=sourceq2(root)
 elif z.mode=='witness':result=witnesses(root)
 elif z.mode=='partition':result=partition(root)
 elif z.mode=='fraction':result=independent(root)
 elif z.mode=='q2sum':result=q2sum(root)
 elif z.mode=='merge':result=merged(root)
 else:result=frozen_hashes(root)
 write(z.out,result);print('D21',z.mode,'PASS')
