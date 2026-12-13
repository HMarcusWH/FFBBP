"""Independently structured D24BT phase2 arithmetic verifier.

No import from d24bt_phase2_beta_shape_transport (the producer).
This checks source/case locks and exact-rational composition, not a mechanized
formal proof of the Beta score/variance lemma or libm implementation accuracy.
"""
from __future__ import annotations
import argparse,hashlib,json,math,ast
from pathlib import Path
from fractions import Fraction
from decimal import Decimal,localcontext

CASE_IDS=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SRC_HASH='ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc'
PROTO_HASH='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'

class Reject(ValueError):pass

def rational(text):
    if isinstance(text,bool) or not isinstance(text,(str,int)):raise Reject('not an exact rational')
    return Fraction(text)

def verified_case_inputs(root,case):
    # Compare directly against originals, not the new producer.
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    owner=root/'ffbbp/continuous_influence.py'
    if hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTO_HASH or hashlib.sha256(owner.read_bytes()).hexdigest()!=SRC_HASH:
        raise Reject('original source or case changed')
    text=owner.read_text()
    if 'self.beta_initial[j][0]+self.persistence[j]*prior[identifier][j]' not in text or 'self.beta_initial[j][1]+self.persistence[j]*(1-prior[identifier][j])' not in text:
        raise Reject('original float arithmetic changed')
    data=json.loads(proto.read_bytes()); cases=[v for v in data['cases'] if v.get('id')==case]
    if len(cases)!=1:raise Reject('original case missing')
    body=cases[0]
    g=body['model']['group'];shape=g['beta_initial'];k=g['persistence']
    if [[Fraction.from_float(float(v)) for v in pair] for pair in shape]!=[[Fraction(2),Fraction(2)],[Fraction(5,2),Fraction(2)]] or [Fraction.from_float(float(z)) for z in k]!=[Fraction(9),Fraction(8)]:
        raise Reject('original Beta family changed')
    if body['model']['group']['base']['max_ever_born']!=2 or body['model']['group']['base']['max_live']!=2:
        raise Reject('not original two-survivor population')
    return {'model':body['model'],'owner_sha':SRC_HASH,'protocol_sha':PROTO_HASH}

def check(root,case,cert_path):
    if case not in CASE_IDS:raise Reject('unsupported case')
    inp=verified_case_inputs(root,case)
    rec=json.loads(Path(cert_path).read_bytes())
    if rec.get('case')!=case or rec.get('scope')!='SOURCE_CONDITIONAL_SHAPE_OPERAND_ONLY_REAL_PARENT_RN_EXTENSION_ALL_OTHER_FACTORS_EXACT':
        raise Reject('scope/case changed')
    if rec.get('claim')!='SOFT_ONLY' or rec.get('original_native_history_numeric_gate')!='NUMERIC_INCONCLUSIVE' or rec.get('original_B001_B068_new_full_acceptances')!=0:
        raise Reject('false science/status promotion')
    if any(rec.get(z) is not False for z in ('complete_original_native_executable_error_transport_proved',
        'source_native_Beta_logpdf_lgamma_log1p_rounding_qualified',
        'source_native_Beta_ppf_and_child_weight_rounding_qualified',
        'source_native_spatial_Janossy_and_fsum_rounding_qualified',
        'source_factor_global_exactreal_enclosures_reproved_instructionwise',
        'source_native_real_parent_rounding_endpoint_validation_qualified')):
        raise Reject('unsupported source/libm/continuous-coupling claim')
    # Independent integer-unit arithmetic, expressed with common denominator 2^55.
    # For each survivor and coordinate k: shape errors in 2^-55 units;
    # TV <= (64+3*k)/2^55 for the real-parent rounded hybrid.
    # The result is independently checked against direct
    # Fraction equations below; 2^-50+2^-50 = 2^-49 = 64/2^55.
    one_w=lambda k: Fraction(64+3*k,2**55)
    real_joint=2*(one_w(9)+one_w(8))
    dyadic_joint=2*(Fraction(64+9,2**55)+Fraction(64+8,2**55))
    if real_joint!=Fraction(358,2**55) or dyadic_joint!=Fraction(290,2**55):raise Reject('internal beta arithmetic error')
    if rational(rec['conditional_four_coordinate_TV_upper_real_parent_rounding_exact'])!=real_joint or rational(rec['conditional_four_coordinate_TV_upper_native_float_parent_only_exact'])!=dyadic_joint:
        raise Reject('four-coordinate TV bound changed')
    original=root/'evidence/d24bs_finite_transport'/f'{case}.D24BS_CERT.json'
    old=json.loads(original.read_bytes())
    p0=rational(old['source_all_raw_finite_prior_before_second_group_upper_exact'])
    g=rational(old['source_first_group_raw_row_mass_exact'])
    e0=rational(old['uniform_nonnegative_response_cap_exact'])
    zmin=rational(old['original_source_conditional_positive_evidence_floor_exact'])
    eps=real_joint*p0*g*e0
    # D24BS's source_all_raw... bound already includes k2 first-birth.
    tv=2*eps/zmin
    original_tv=rational(old['previous_original_exactreal_source_conditional_Wfree_count_TV_upper_exact'])
    exact_expected={
      'source_raw_prior_mass_upper_exact':p0*g/rational(old['source_first_birth_k2_probability_upper_exact']),
      'source_first_birth_k2_probability_upper_exact':rational(old['source_first_birth_k2_probability_upper_exact']),
      'source_exactreal_prior_birth2_mass_upper_exact':p0*g,
      'shape_only_hybrid_raw_joint_event_difference_upper_exact':eps,
      'shape_only_hybrid_normalized_posterior_TV_upper_exact':tv,
      'unchanged_original_exactreal_Wfree_count_TV_upper_exact':original_tv,
      'hypothetical_hybrid_vs_finite_q2_Wfree_count_TV_upper_exact':original_tv+tv,
      'original_exactreal_source_positive_evidence_floor_exact':zmin,
    }
    for key,val in exact_expected.items():
        if rational(rec[key])!=val:raise Reject('incorrect original source or posterior transport: '+key)
    if not 0<eps<zmin or not 0<tv<Fraction(1,1000000000):raise Reject('nonpositive or uninformative evidence bound')
    for k,entry_real,entry_float in zip((9,8),rec['four_survivor_coordinate_bounds_real_parent_hybrid'],rec['four_survivor_coordinate_bounds_native_float_parent']):
        if rational(entry_real['shape_a_abs_error_upper_exact'])!=Fraction(1,2**49)+Fraction(k,2**54):raise Reject('shape a input rounding')
        if rational(entry_real['shape_b_abs_error_upper_exact'])!=Fraction(1,2**49)+Fraction(2*k,2**54):raise Reject('shape b input rounding')
        if rational(entry_float['shape_a_abs_error_upper_exact'])!=Fraction(1,2**49):raise Reject('shape a float input rounding')
        if rational(entry_float['shape_b_abs_error_upper_exact'])!=Fraction(1,2**49)+Fraction(k,2**54):raise Reject('shape b float input rounding')
    # Trigamma(log-score) variance max <= 1/a^2 +1/a <=3/4 for a >=2,
    # hence TV <=(abs(da)+abs(db))/2 by the derivative/CS argument.
    if Fraction(1,2)**2+Fraction(1,2)!=Fraction(3,4):raise Reject('bad trigamma majorant')
    result={'schema':'D24BT_PHASE2_READ_ONLY_INDEPENDENT_ARITHMETIC_REVIEW_V1',
      'case':case,'status':'PASS_SCOPED_ONLY',
      'checked_source_sha256':SRC_HASH,'checked_protocol_sha256':PROTO_HASH,
      'conditional_beta_four_coordinate_TV_exact':str(real_joint),
      'unnormalized_shape_only_hybrid_error_exact':str(eps),
      'normalized_shape_only_hybrid_TV_exact':str(tv),
      'actual_native_beta_pdf_libm_rounding_proved':False,
      'real_parent_to_native_endpoint_validation_proved':False,
      'inherited_D24BS_observation_envelope_newly_reproved':False,
      'original_native_history_gate':'NUMERIC_INCONCLUSIVE'}
    return result

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--case',choices=CASE_IDS,required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 z=check(Path(a.source),a.case,a.certificate)
 Path(a.out).parent.mkdir(parents=True,exist_ok=True)
 Path(a.out).write_text(json.dumps(z,sort_keys=True,indent=2)+'\n')
 print(json.dumps({'case':a.case,'status':z['status'],'native_gate':z['original_native_history_gate']}))
if __name__=='__main__':main()
