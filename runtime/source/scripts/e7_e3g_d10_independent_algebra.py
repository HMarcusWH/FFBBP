"""A source-free Fraction re-derivation of the D10 posterior ratio and evidence lemma.
Reads only sealed theorem operands, never production model functions.
"""
import argparse,json
from fractions import Fraction as F
from pathlib import Path


def independently_rederive(z):
    e0=F(z['first_epoch_L1_error_exact']);e1=F(z['second_epoch_uniform_row_L1_error_exact'])
    C=F(z['source_second_epoch_row_mass_upper_exact'])
    mass=F(z['first_source_to_ideal_mass_upper_exact'])
    U0=F(z['first_exact_real_likelihood_maximum_exact'])
    U1=F(z['second_exact_real_likelihood_maximum_exact'])
    d=(e0*C+mass*e1)*U0*U1
    floor=F(z['ideal_zero_birth_evidence_denominator_lower_exact'])
    if not 0<=e0<F(1,10**10) or not 0<=e1<F(1,10**10):raise ValueError('incompatible declared errors')
    if not 0<d<floor:raise ValueError('denominator not certified positive')
    P=min(F(1),2*d/(floor-d))
    if d!=F(z['joint_two_epoch_unnormalized_evidence_error_upper_exact']) or P!=F(z['terminal_event_posterior_transition_only_error_upper_exact']):
        raise ValueError('independent proof operands do not agree')
    if any(z[k] is not False for k in ('source_actual_float_Janossy_error_included',
       'source_actual_float_evidence_fsum_error_included','inverse_Beta_node_perturbations_included',
       'finite_quadrature_vs_continuous_W_bias_included','full_source_numeric_posterior_certified')):
        raise ValueError('forbidden certificate promotion')
    return {'schema':'FFBBP_E7_E3G_D10_INDEPENDENT_TRANSITION_ONLY_RATIO_CHECK_V1',
            'claim':'SOFT_ONLY','independent_exact_fraction_algebra':True,
            'evidence_difference_upper_exact':str(d),
            'terminal_event_posterior_difference_upper_exact':str(P),
            'conditional_transition_only':True,'full_numeric_posterior_certified':False}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();z=json.loads(Path(a.input).read_text());v=independently_rederive(z)
    Path(a.out).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
    print('INDEPENDENT ALGEBRA PASS')
