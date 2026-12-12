"""D24BM deterministic source-pinned producer, read-only scope only."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bm_executable_rounding_audit import CASES,audit,frac,CLAIM

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    summary={'schema':'FFBBP_D24BM_SCOPED_SUMMARY_V1','classification':'PRIVATE','claim':'SOFT_ONLY',
       'scope':'A_POSTERIORI_EXACT_RATIONAL_NATIVE_FLOAT_FIXED_SURVIVOR_PATHS',
       'cases':{},'total_original_survivor_paths':0,'distinct_libm_exp_arguments_per_case':12,
       'full_executable_float_instruction_DAG_proved':False,
       'full_original_continuous_Beta_TV_or_count_error_transport_proved':False,
       'source_float_input_quantization_separate_from_later_rounding_proved':False,
       'original_B001_B068_new_full_acceptances':0,'historical_negative_results_preserved':True,
       'real_external_operational_authority':False}
    for c in CASES:
        v=audit(a.source,c)
        (a.output/f'{c}.D24BM_CERT.json').write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
        summary['cases'][c]={'max_combined_local_relative_error_bound_exact':v['max_combined_relative_discrepancy_upper_exact'],
             'previous_count_TV_bound_unchanged':v['prior_D24BL_Wfree_count_TV_bound_unchanged'],
             'fixed_survivor_paths':v['paths_count'],'exp_probes':v['exp_probes_count']}
        summary['total_original_survivor_paths']+=v['paths_count']
    (a.output/'D24BM_SCOPED_SUMMARY.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    print('D24BM 32 fixed native source paths, 24 repeated case-specific exp probes; all a posteriori/conditional')
if __name__=='__main__':main()
