"""W0-W6 new source evidence and anti-promotion regression checks."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
import json,hashlib,math
from ffbbp.d24ad3_c08_marked_q2 import history,NAMES,OBS as C08_OBS
from ffbbp.d24ad2_c06_q2_emitted import C06,OBS as C06_OBS
from ffbbp.w5_d24r_mechanism_q2_bank import CASES,MODEL_LOCK

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidence/w0w6_research_delta'

def load(x):return json.loads((EVID/x).read_text())

def test_new_C06_ideal_q2_error_has_no_claim_promotion():
 r=load('D24AD2_C06_Q2_COMPLETE_EMITTED_FACTOR_REFERENCE.json')
 assert r['source_observation_sha256']==C06_OBS and r['complete_finite_q2_numerical_allowance_derived'] is False
 assert r['any_C05_C07_allowance_transferred'] is False
 assert sum(F(r['emitted_factor_ideal_categorical_exact'][str(i)]) for i in range(3))==1
 assert r['transition_arcs']==1153156

def test_C06_continuous_to_emitted_comparison_not_ideal_q2():
 r=load('D24AD2_C06_INDEPENDENT_FRACTION_AUDIT.json')
 assert r['independent_1024_history_interval_hyperrectangle_corners']==1024
 assert r['numeric_decision']=='NUMERIC_INCONCLUSIVE_FOR_IDEAL_q2'
 assert r['complete_continuous_vs_ideal_q2_TV'] is None
 assert F(r['max_TV_continuous_enclosure_vs_SOURCE_EMITTED_q2_factors_exact'])<F(24,100)

def test_C08_marked_full_history_and_nonalias():
 r=load('D24AD3_C08_FULL_TEN_HISTORY_MARKED_FINITE_Q2_EMITTED_FACTORS.json')
 assert r['observation_sha256']==C08_OBS and r['observation_sha256']!=C06_OBS
 assert r['history_positive_count']==10 and r['complete_legal_arcs']==1153156
 assert set(r['history_probability_emitted_dyadic'])==set(NAMES)
 assert sum(F(q) for q in r['history_probability_emitted_dyadic'].values())==1
 assert sum(F(q) for q in r['terminal_count_source_emitted_factor_exact'].values())==1
 assert not r['quantile_continuum_error_certified'] and not r['source_model_mechanism_identified']

def test_native_B017_joint_outputs_and_backward_shared_source_check():
 a=load('W3_B017_C06_FINITE_Q2_NATIVE_JOINT_PATH_POSTERIOR.json')
 b=load('W3_B017_C06_NATIVE_FORWARD_BACKWARD_ALGORITHM_AUDIT.json')
 assert a['physical_path_support']==b['arcs_full']==1153156
 assert b['forward_backward_conditional_parity_passed']
 assert sum(a['terminal_count'].values())==__import__('pytest').approx(1,abs=5e-12)
 assert sum(a['joint_posterior_group_field_t1'].values())==__import__('pytest').approx(1,abs=5e-12)
 assert sum(a['marginal_U0'].values())==__import__('pytest').approx(1,abs=5e-12)
 assert sum(a['marginal_U1'].values())==__import__('pytest').approx(1,abs=5e-12)
 assert a['max_absolute_difference_vs_independently_recomposed_q2_count']<3e-12
 assert a['complete_continuous_Beta_and_factor_generator_error_certified'] is False
 assert b['not_independent_mathematical_law'] is True

def test_model_bank_is_not_causal_power():
 r=load('W5_D24R_FIVE_MODEL_FINITE_Q2_COMPLETE_HISTORY_BANK.json')
 assert r['number_of_models']==5 and r['independent_mechanism_generator_or_blinded_evaluation'] is False
 assert set(x['case_id'] for x in r['model_evidences'])==set(CASES)
 assert all(x['model_sha256']==MODEL_LOCK[x['case_id']] for x in r['model_evidences'])
 assert all(x['full_transition_arcs']==1153156 for x in r['model_evidences'])
 assert sum(x['illustrative_equal_prior_model_id_posterior'] for x in r['model_evidences'])==__import__('pytest').approx(1,abs=5e-13)
 assert not r['general_calibration_power_false_alarm']

def test_prereg_protocol_exact_historical_digest():
 p=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
