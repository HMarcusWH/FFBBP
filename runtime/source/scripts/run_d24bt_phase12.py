"""Generate private D24BT Phase12 original C06/C08 source-conditional evidence."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bt_phase12_k2_one_survivor import certify, SCHEMA
from tools.verify_d24bt_phase12_independent import verify
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
def canonical(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()
def build(root:Path,out:Path,selected=None):
 out.mkdir(parents=True,exist_ok=True)
 cases={}
 for c in (CASES if selected is None else (selected,)):
  cert=certify(root,c)
  review=verify(root,c,cert)
  if review['review_status']!='PASS_SCOPED_ONLY':raise RuntimeError('independent source-conditional mathematical review failed')
  (out/(c+'.D24BT_PHASE12_CERT.json')).write_bytes(canonical(cert))
  (out/(c+'.D24BT_PHASE12_INDEPENDENT_REVIEW.json')).write_bytes(canonical(review))
  cases[c]={'strict_outward_17dp_TV_upper':cert['corrected_outward_17dp_TV_upper'],
   'refined_mass_interval':cert['intersected_history_interval_exact'],
   'active_relaxed_count_and_endpoint':[cert['active_count'],cert['active_endpoint']],
   '144bit_independent_case_review':'PASS_SCOPED_ONLY'}
 if selected is not None:return cases
 summary={'schema':'FFBBP_D24BT_PHASE12_SCOPED_SUMMARY_V1','classification':'PRIVATE',
  'claim':'SOFT_ONLY','original_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
  'target_history':'2_births_one_survive_no_late','parent_joint_weight_cells':64,
  'survivor_masks_retained_per_source_path':2,'shared_child_Beta_coordinate_count':2,
  'independent_cases_reviewed':2,'case_outcomes':cases,'all_B001_B068_new_full_exits':0,
  'original_native_SciPy_libm_fsum_betaincinv_rounding_proved':False,
  'source_factor_lemmas_not_reproved':True,'original_10_history_extremal_box_joint_realisability_proved':False,
  'full_dev50_expensive_D24AX_BE_BF_regressions_freshly_completed':False,
  'github_lean_or_publication':False,'real_world_source_causal_actor_security_or_operational_authority':False}
 (out/'D24BT_PHASE12_SCOPED_SUMMARY.json').write_bytes(canonical(summary))
 return cases
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--out',default='evidence/d24bt_phase12');p.add_argument('--case',choices=CASES,default=None)
 a=p.parse_args();print(json.dumps(build(Path(a.root),Path(a.out),a.case),indent=2))
