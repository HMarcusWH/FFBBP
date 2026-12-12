"""Source-pinned D17 exact rational stages and FAIL-CLOSED history-floor merge."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d17_complete_late_pair import certify_complete_late_pair,SCHEMA
from scripts.e7_e3g_d16_freeze import load

FOLDER='evidence/e7_e3g_d17_research'
STAGES=(('D17_FULL_TWO_NEWBORNS_GRID_1.json',1,True),
        ('D17_FULL_TWO_NEWBORNS_GRID_2.json',2,False),
        ('D17_FULL_TWO_NEWBORNS_GRID_3.json',3,False))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def read(path):return json.loads(Path(path).read_text())

def merge(root):
 root=Path(root)
 p=root/FOLDER
 stages=[read(p/name) for name,grid,q2 in STAGES]
 ident={(r.get('model_sha256'),r.get('profile_sha256'),r.get('observations_sha256')) for r in stages}
 if len(ident)!=1:raise Refusal('D17 mismatch between frozen input identities')
 for row,(name,grid,q2) in zip(stages,STAGES):
  if (row.get('schema')!=SCHEMA or row.get('claim')!='SOFT_ONLY'
    or row.get('decision')!='ABSTAIN_INCOMPLETE_HISTORY_BUDGET'
    or row.get('mandatory_abstention') is not True
    or row.get('complete_continuous_W_posterior_certified') is not False
    or row.get('complete_continuous_W_model_q2_bias_certified') is not False
    or row.get('two_survivors_or_mixed_survivor_newborn_histories_certified') is not False
    or row.get('all_two_late_newborn_field_group_site_extent_configs_certified') is not True
    or row.get('grid')!=grid or row.get('beta_cell_count')!=grid**4 or row.get('full_beta_mass_exact')!='1'
    or ('ideal_q2_density_lower_exact' in row)!=q2):
   raise Refusal('D17 incomplete stage or forged qualification')
 lo=max(Q(row['continuous_density_lower_exact']) for row in stages)
 hi=min(Q(row['continuous_density_upper_exact']) for row in stages)
 if not 0<lo<=hi:raise Refusal('D17 stage intervals inconsistent')
 exactq=(Q(stages[0]['ideal_q2_density_lower_exact']),Q(stages[0]['ideal_q2_density_upper_exact']))
 if not 0<exactq[0]<=exactq[1]:raise Refusal('D17 bad ideal q2 enclosure')
 diag=read(p/'D17_UNMODIFIED_SOURCE_Q2.json')
 numeric=read(p/'D17_INDEPENDENT_GAUSS_JACOBI.json')
 witnesses=read(p/'D17_INDEPENDENT_95DIGIT_WITNESSES.json')
 if (witnesses.get('all_witnesses_contained') is not True or len(witnesses.get('cases',[]))!=4 or
   any(not c.get('spatial_contained') or not c.get('marked_likelihood_contained') for c in witnesses['cases']) or
   witnesses.get('not_a_global_model_bias_or_source_certification') is not True):
  raise Refusal('D17 independent 95-digit witness check missing, negative or promoted')
 if not diag.get('source_inference_interface_unchanged') or diag.get('number_finite_grid_contributing_paths')!=2048 or diag.get('not_a_quadrature_error_certificate') is not True or numeric.get('not_a_proof_or_source_calibration') is not True:
  raise Refusal('D17 missing numerical independent/source diagnostics')
 if diag.get('model_sha256')!=next(iter(ident))[0]:raise Refusal('D17 source q2 model mismatch')
 x=Q.from_float(diag['total_two_newborn_source_q2'])
 if not exactq[0]-Q(1,10**14)<=x<=exactq[1]+Q(1,10**14):
  raise Refusal('D17 unmodified source q2 disagrees with exact-real enclosed q2')
 for order,est in numeric['quadrature_order_results'].items():
  if not lo<Q.from_float(est)<hi:raise Refusal('D17 independent integral diagnostic outside complete enclosure')
 parent=root/'evidence/e7_e3g_d16_research'
 parentcert=parent/'D16_FINAL_MATHEMATICAL_CERTIFICATE.json'
 lock=read(parent/'D16_FROZEN_CONTENT_HASHES.json')
 if sha(parentcert)!=lock['sha256_by_name'][parentcert.name]:
  raise Refusal('D17 parent D16 mathematical certificate does not match its immutable digest')
 old=read(parentcert)
 if (old.get('model_sha256'),old.get('profile_sha256'),old.get('observations_sha256'))!=next(iter(ident)) or old.get('mandatory_abstention') is not True or old.get('full_continuous_W_evidence_error_or_posterior_certified') is not False or old.get('second_epoch_two_births_ONLY_RESTRICTED_BRANCH') is not True:
  raise Refusal('D17 parent scientific claim/source/branch incompatible')
 ancestor=Q(old['inherited_D15_three_history_floor_exact'])
 late_one=Q(old['complete_zero_then_one_birth_stratum_density_lower_exact'])
 old_restricted=Q(old['restricted_zero_then_two_birth_branch_density_lower_exact'])
 if not 0<old_restricted<lo:
  raise Refusal('D17 complete two-newborn lower bound does not exceed restricted-branch lower')
 prior=Q(old['new_full_observation_evidence_lower_FIVE_disjoint_classes_exact'])
 if prior!=ancestor+late_one+old_restricted:
  raise Refusal('D17 prior full floor does not match exactly its history decomposition')
 new=ancestor+late_one+lo
 if not new>prior>0:raise Refusal('D17 replacement history lower bound not stronger')
 return {'schema':'FFBBP_D17_COMPLETE_LATE_PAIR_DISJOINT_HISTORY_EVIDENCE_FLOOR_V1',
  'claim':'SOFT_ONLY','decision':'ABSTAIN_INCOMPLETE_CONTINUOUS_W_GLOBAL_HISTORY_BUDGET',
  'model_sha256':next(iter(ident))[0],'profile_sha256':next(iter(ident))[1],
  'observations_sha256':next(iter(ident))[2],
  'inherited_D16_certificate_sha256':sha(parentcert),
  'inherited_D15_three_history_floor_exact':str(ancestor),
  'inherited_D16_complete_one_late_birth_lower_exact':str(late_one),
  'inherited_D16_REPLACED_restricted_two_late_birth_lower_exact':str(old_restricted),
  'full_two_late_newborn_density_lower_exact':str(lo),
  'full_two_late_newborn_density_upper_exact':str(hi),
  'ideal_q2_full_two_late_newborn_density_lower_exact':str(exactq[0]),
  'ideal_q2_full_two_late_newborn_density_upper_exact':str(exactq[1]),
  'full_two_late_newborn_continuous_vs_ideal_q2_error_upper_exact':str(max(exactq[1]-lo,hi-exactq[0])),
  'new_full_observation_evidence_lower_exact':str(new),
  'new_full_observation_evidence_lower_display':float(new),
  'old_D16_evidence_lower_display':float(prior),
  'improvement_factor_exact':str(new/prior),
  'improvement_factor_display':float(new/prior),
  'all_first_epoch_empty_then_two_newborn_field_group_site_extent_cases_included':True,
  'inherited_restricted_two_newborn_history_replaced_not_double_counted':True,
  'q2_source_diagnostic_only':diag['total_two_newborn_source_q2'],
  'q2_source_finite_grid_paths':2048,
  'independent_Gauss_Jacobi_diagnostic_only':numeric['quadrature_order_results'],
  'independent_95digit_witness_count':len(witnesses['cases']),
  'five_replacement_history_classes_disjoint':True,
  'all_two_survivor_or_mixed_birth_and_survival_histories_certified':False,
  'complete_continuous_W_model_posterior_or_q2_bias_certified':False,
  'physical_sensors_or_operational_qualified':False,
  'mandatory_abstention':True,
  'frozen_stage_files':[name for name,_,_ in STAGES]}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 a.add_argument('--mode',choices=['stage','merge'],required=True);a.add_argument('--grid',type=int)
 args=a.parse_args();root=Path(args.root)
 if args.mode=='stage':
  if args.grid not in (1,2,3):raise Refusal('D17 only 3 fixed frozen grid stages')
  value=certify_complete_late_pair(*load(root),grid=args.grid,include_ideal_q2=(args.grid==1))
 else:value=merge(root)
 save(args.out,value)
 print('PASS D17',args.mode,args.grid,value.get('continuous_density_lower_display',value.get('new_full_observation_evidence_lower_display')))
