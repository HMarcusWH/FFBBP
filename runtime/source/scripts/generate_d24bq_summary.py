"""Generate claim-scoped, derived summary and fail-closed native evaluation gate."""
import argparse,json
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
from ffbbp.d24bj_survivor_origin_audit import CASES
from ffbbp.d24bq_controlled_whole_history import PINS,dump,TV

def main():
 p=argparse.ArgumentParser();p.add_argument('--cert-dir',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 d=Path(a.cert_dir);o=Path(a.output);o.mkdir(parents=True,exist_ok=True)
 cases={}
 for case in CASES:
  x=json.loads((d/(case+'.D24BQ_CERT.json')).read_bytes());r=json.loads((d/(case+'.D24BQ_INDEPENDENT_REVIEW.json')).read_bytes())
  if r['new_source_conditional_count_TV_upper_exact']!=x['new_count_TV_upper_exact']:raise ValueError('independent source TV disagrees')
  if x['numerical_native_observed_history_gate']!='NUMERIC_INCONCLUSIVE':raise ValueError('unsupported native rounding')
  cases[case]={'old_count_TV_upper_exact':x['old_count_TV_upper_exact'],'new_count_TV_upper_exact':x['new_count_TV_upper_exact'],
   'old_count_TV_upper_decimal':float(Q(x['old_count_TV_upper_exact'])),'new_count_TV_upper_decimal':float(Q(x['new_count_TV_upper_exact'])),
   'source_history_new_interval':x['intersection'],'strict_positive_common_evidence_lower_exact':x['common_evidence_floor_exact'],
   'source_parent_eighth_certificate_sha256':PINS[case]['BL'],
   'producer_certificate_sha256':sha256((d/(case+'.D24BQ_CERT.json')).read_bytes()).hexdigest(),
   'reviewer_sha256':sha256((d/(case+'.D24BQ_INDEPENDENT_REVIEW.json')).read_bytes()).hexdigest(),
   'count_history_vertices_reviewed':r['independent_all_1024_posterior_vertices_checked']}
 dump(o/'D24BQ_SCOPED_SUMMARY.json',{'schema':'FFBBP_D24BQ_ORIGINAL_OBSERVED_SIXTEENTH_COMPLETE_HISTORY_SUMMARY_V1',
  'claim':'SOFT_ONLY','classification':'PRIVATE','case_count':len(cases),'cases':cases,
  'changed_history':'1_births_survive_no_late',
  'original_observations_unchanged':True,'source_conditional_primitives_inherited':True,
  'complete_original_native_IEEE_SciPy_libm_rounding_proved':False,
  'native_observed_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
  'new_unconditional_original_posterior_accuracy_claim':False,
  'new_full_B001_B068_acceptances':0,'real_world_source_rights_or_actor_authority':False})
 dump(o/'D24BQ_NATIVE_NUMERIC_GATE.json',{'schema':'FFBBP_D24BQ_CONTROLLED_POINTWISE_TO_COMPLETE_HISTORY_FAIL_CLOSED_V1',
  'claim':'SOFT_ONLY','classification':'PRIVATE',
  'pointwise_controlled_source_parent':'D24BP',
  'controlled_source_parent_point_densities_per_case':10,
  'pointwise_envelope_is_not_a_probability_cell_mass':True,
  'source_factor_envelopes_cover_full_continuous_grid_by_inherited_analytic_premises':True,
  'native_exp_log_lgamma_log1p_gaussian_spatial_Janossy_rounding_uniformly_bounded':False,
  'native_shape_formation_full_cell_error_transported':False,
  'source_original_native_histories_uniformly_enclosed':False,
  'original_observed_2epoch_native_integral_certified':False,
  'historical_count_certification_under_inherited_exact_real_source_premises_only':True,
  'native_numeric_acceptance':'NUMERIC_INCONCLUSIVE',
  'cases':{c:{'source_conditional_count_TV_upper_exact':x['new_count_TV_upper_exact'],
         'controlled_reference_samples_not_extrapolated':10,'native_numeric_gate':'NUMERIC_INCONCLUSIVE'} for c,x in cases.items()},
  'original_B001_B068_new_full_acceptances':0,'real_world_or_operational_permission':False})
if __name__=='__main__':main()
