from pathlib import Path
from fractions import Fraction as F
import json,argparse
from ffbbp.d24bp_controlled_beta import CASES,TV,write

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 base=Path(a.source);out=Path(a.output)
 data=[]
 for case in CASES:
  cert=json.loads((base/(case+'.D24BP_CERT.json')).read_text())
  rev=json.loads((base/(case+'.D24BP_INDEPENDENT_REVIEW.json')).read_text())
  data.append({'case':case,'source_points':len(cert['rows']),
       'outside_native_count':rev['native_results_outside_controlled_bounds'],
       'max_distance_from_directed_interval_ulps_exact':rev['native_max_distance_from_controlled_bounds_ulps_exact'],
       'source_float_shape_rounding_nonzero_axes':sum(1 for row in cert['rows'] for ax in row['axes'] if
        F(ax['source_native_a_minus_unrounded_formula_exact'])!=0 or
        F(ax['source_native_b_minus_unrounded_formula_exact'])!=0 or
        F(ax['ideal_unrounded_shape_sum_minus_native_sum_exact'])!=0)})
 summary={'schema':'FFBBP_D24BP_SCOPED_CONTROLLED_EVALUATOR_SUMMARY_V1',
       'claim':'SOFT_ONLY','classification':'PRIVATE','cases':data,
       'original_count_TV_ceilings_unchanged':TV,
       'controlled_exact_real_to_float_interval_certified_for_selected_points':True,
       'native_source_full_instruction_uniform_error_certified':False,
       'observed_history_executable_error_transport_certified':False,
       'numeric_history_status':'NUMERIC_INCONCLUSIVE',
       'original_B001_B068_new_full_acceptances':0,
       'real_source_or_operational_authority':False}
 write(out/'D24BP_SCOPED_SUMMARY.json',summary)
if __name__=='__main__':main()
