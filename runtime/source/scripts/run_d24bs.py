"""Generate deterministic D24BS proof-scoped source certificates."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bs_finite_hybrid_transport import certify
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True);args=p.parse_args()
    root=Path(args.source);out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    if any((out/f'{c}.D24BS_CERT.json').is_symlink() for c in CASES):raise ValueError('refuse symlink output')
    docs=[]
    for case in CASES:
        obj=certify(root,case)
        (out/f'{case}.D24BS_CERT.json').write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n')
        docs.append(obj)
        print('CERTIFIED_FINITE_HYBRID',case,obj['hybrid_count_posterior_TV_from_math_upper_decimal'],flush=True)
    summary={'schema':'FFBBP_D24BS_FINITE_HYBRID_SCOPED_SUMMARY_V1',
      'classification':'PRIVATE','claim':'SOFT_ONLY','case_count':2,
      'shared_finite_population_kernel_not_independent_case_worlds':True,
      'finite_contexts_per_case':16,'finite_outcomes_per_context':5,
      'finite_only_normalized_posterior_error_budget_exact':{r['case']:r['hybrid_count_posterior_TV_from_math_upper_exact'] for r in docs},
      'source_conditional_prior_original_count_tv_ceilings_unchanged':{
        r['case']:r['previous_original_exactreal_source_conditional_Wfree_count_TV_upper_exact'] for r in docs},
      'all_other_source_factors_mathematically_exact_in_hybrid':True,
      'original_native_full_ieee_history_rounding_certified':False,
      'original_complete_k2_two_survivor_history_newly_integrated':False,
      'native_history_gate':'NUMERIC_INCONCLUSIVE',
      'original_B001_B068_new_full_acceptances':0,
      'real_source_rights_calibration_actor_or_operational_qualification':False,
      'github_lean_or_publication':False}
    (out/'D24BS_SCOPED_SUMMARY.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
