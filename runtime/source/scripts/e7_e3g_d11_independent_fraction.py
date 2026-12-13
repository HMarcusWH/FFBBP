"""No-FFBBP exact-Fraction verification of D11 error ledgers and ratio algebra."""
import argparse,json
from fractions import Fraction as F
from pathlib import Path

def independent(r,reported=None):
    a,b=map(F,r['first_and_second_epoch_mark_numeric_error_upper_exact'])
    u,v=map(F,r['ideal_exact_real_likelihood_envelopes'])
    p=F(r['source_emitted_prior_mass_exact']);k=F(r['source_second_epoch_row_mass_upper_exact'])
    tr=F(r['inherited_transition_only_evidence_difference_upper_exact'])
    floor=F(r['positive_ideal_evidence_denominator_lower_exact'])
    eps=p*k*(a*(v+b)+u*b)
    d=tr+eps
    ratio=min(F(1),2*d/(floor-d))
    if eps!=F(r['additional_all_worlds_mark_likelihood_numeric_difference_upper_exact']) or d!=F(r['combined_unrounded_exact_sum_evidence_difference_upper_exact']) or ratio!=F(r['combined_terminal_event_posterior_difference_upper_exact']):
        raise ValueError('D11 exact conditional posterior algebra mismatch')
    if not 0<d<floor or any(r.get(z)is not False for z in ('actual_source_math_fsum_and_multiply_accumulation_certified','survivor_inverse_beta_node_perturbation_included','finite_quadrature_vs_continuous_W_error_included','full_source_numeric_posterior_certified')):
        raise ValueError('D11 invalid assumption/claim')
    out={'schema':'FFBBP_D11_INDEPENDENT_FRACTION_ALGEBRA_V1', 'claim':'SOFT_ONLY',
         'unrounded_source_emitted_float_transition_and_mark_error_evidence_exact':str(d),
         'bounded_terminal_event_probability_ratio_exact':str(ratio),
         'all_rounded_source_outputs_certified':False,'complete_fixed_W_ratio_algebra_reproduced':True}
    if reported is not None:
        if reported['schema']!='FFBBP_D11_FOUR_REPORTED_SOURCE_CATEGORICAL_POSTERIOR_FIXED_W_SCOPE_V1':raise ValueError('wrong reported source schema')
        worst=F(0)
        for k,row in reported['categorical_posterior_coordinates_verified'].items():
            e=F(row['posterior_source_rounding_abs_error_upper_exact']);allerr=F(row['source_to_ideal_fixed_W_posterior_abs_error_upper_exact'])
            if allerr!=ratio+e:raise ValueError('D11 actual-source categorical bound mismatch')
            worst=max(worst,allerr)
        if worst!=F(reported['maximum_certified_source_to_ideal_fixed_W_categorical_posterior_abs_error_upper_exact']):raise ValueError('D11 source maximum mismatch')
        if reported['certificate_is_over_entire_terminal_event_posterior'] is not False:raise ValueError('overclaim')
        out['four_reported_coordinates_algebra_reproduced']=True
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--composition',required=True);p.add_argument('--reported');p.add_argument('--out',required=True);a=p.parse_args()
    r=json.loads(Path(a.composition).read_text());z=json.loads(Path(a.reported).read_text()) if a.reported else None
    o=independent(r,z)
    Path(a.out).write_text(json.dumps(o,indent=2,sort_keys=True)+'\n');print('PASS independent fraction algebra')
if __name__=='__main__':main()
