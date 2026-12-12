"""No-go contract: pointwise controlled evaluator cannot certify history rounding."""
from pathlib import Path
from ffbbp.d24bp_controlled_beta import CASES,TV,write
import argparse

def gate():
    return {'schema':'FFBBP_D24BP_SOURCE_INTEGRATION_NO_GO_GATE_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY',
        'source_cases':list(CASES),
        'controlled_survivor_log_beta_input_samples_per_case':10,
        'case_status':{case:'NUMERIC_INCONCLUSIVE' for case in CASES},
        'previous_count_TV_upper_unchanged':TV,
        'full_original_2epoch_history_integral_with_source_executable_rounding_certified':False,
        'missing_source_prerequisites':['UNIFORM_NATIVE_LIBM_GAMMA_LOG_AND_EXP_ERROR_OVER_ORIGINAL_WEIGHT_DOMAIN',
           'NATIVE_SPATIAL_SOFTMAX_GROUP_AND_JANOSSY_UNIFORM_ERROR',
           'COMPLETE_OBSERVED_HISTORY_INTERVAL_AND_BINARY64_ERROR_TRANSPORT',
           'POSITIVE_EVIDENCE_LOWER_FOR_SAME_NUMERICAL_TARGET'],
        'not_equivalent_to_1_percent_accuracy':True,
        'full_continuous_W_vs_atomic_W_TV_small_proved':False,
        'full_B001_B068_acceptances':0,
        'real_source_or_operational_authority':False}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
    write(Path(a.output)/'D24BP_INTEGRATION_GATE.json',gate())
