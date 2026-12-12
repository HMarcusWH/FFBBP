"""D24BT Phase13 deterministic original C06/C08 evidence generation."""
from pathlib import Path
from hashlib import sha256
import json,sys
from ffbbp.d24bt_phase13_two_late_births import certify
from tools.verify_d24bt_phase13_independent import review

def canonical(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+'\n').encode()

def generate(root,out,cases):
 root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 report={}
 for case in cases:
  producer=certify(root,case)
  reviewer=review(root,case,producer)
  for label,v in [('CERT',producer),('INDEPENDENT_REVIEW',reviewer)]:
   p=out/f'{case}.D24BT_PHASE13_{label}.json';p.write_bytes(canonical(v))
  report[case]={'new_outward_17dp_TV':producer['strict_outward_17dp_count_TV_upper'],
   'old_outward_17dp_TV':json.loads(root.joinpath('evidence/d24bt_phase12',case+'.D24BT_PHASE12_CERT.json').read_bytes())['corrected_outward_17dp_TV_upper'],
   'independent_review_status':reviewer['review_status'],
   'new_history_mass_lower_exact':producer['intersected_target_interval_exact'][0],
   'new_history_mass_upper_exact':producer['intersected_target_interval_exact'][1]}
  print(case,report[case]['new_outward_17dp_TV'],flush=True)
 return report

def summary(out):
 out=Path(out)
 cases=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
 results={}
 for case in cases:
  p=out/f'{case}.D24BT_PHASE13_CERT.json'
  q=out/f'{case}.D24BT_PHASE13_INDEPENDENT_REVIEW.json'
  if not p.is_file() or not q.is_file():raise ValueError('independent case evidence missing')
  a=json.loads(p.read_bytes());b=json.loads(q.read_bytes())
  if a['case']!=case or b['case']!=case or b['review_status']!='PASS_SCOPED_ONLY':raise ValueError('unqualified case')
  results[case]={'new_outward_17dp_TV':a['strict_outward_17dp_count_TV_upper'],
    'old_outward_17dp_TV':None,'independent_review_status':b['review_status'],
    'new_history_mass_lower_exact':a['intersected_target_interval_exact'][0],
    'new_history_mass_upper_exact':a['intersected_target_interval_exact'][1]}
 obj={'schema':'FFBBP_D24BT_PHASE13_SCOPED_TWO_LATE_HISTORY_SUMMARY_V1',
  'claim':'SOFT_ONLY','classification':'PRIVATE',
  'original_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
  'two_original_cases_reviewed':2,'refined_original_history':'0_births_2_late',
  'source_only_exact_real_claim':True,'parent_beta_partition_cells_per_case':64,
  'original_B001_B068_new_full_exits':0,
  'original_native_SciPy_libm_fsum_betaincinv_rounding_proved':False,
  'whole_continuous_W_posterior_accuracy_proved':False,
  'real_world_scientific_actor_or_operational_authority':False,
  'cases':results}
 (out/'D24BT_PHASE13_SCOPED_SUMMARY.json').write_bytes(canonical(obj))
 return obj

if __name__=='__main__':
 if len(sys.argv)!=4:raise SystemExit('usage: python -B scripts/run_d24bt_phase13.py SOURCE_ROOT EVIDENCE_OUT CASE|summary')
 if sys.argv[3]=='summary':summary(sys.argv[2])
 else:
  if sys.argv[3] not in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):raise ValueError('unsupported source case')
  generate(sys.argv[1],sys.argv[2],(sys.argv[3],))
