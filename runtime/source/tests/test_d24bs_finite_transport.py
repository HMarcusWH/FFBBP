"""D24BS finite-only hybrid transport mathematical and refusal regression."""
from __future__ import annotations
import json,shutil
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import pytest
from ffbbp.d24bs_finite_hybrid_transport import certify,pinned,Refusal,SCHEMA,TV
from tools.verify_d24bs_independent import independent,Refused,EXPECTED_SOURCE_DIGESTS

ROOT=Path(__file__).resolve().parents[1]
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
CERTS=ROOT/'evidence/d24bs_finite_transport'

def load(case):return json.loads((CERTS/f'{case}.D24BS_CERT.json').read_bytes())

@pytest.mark.parametrize('case',CASES)
def test_exact_reproduction(case):
    assert certify(ROOT,case)==load(case)

@pytest.mark.parametrize('case',CASES)
def test_independent_review_reproduction(case):
    want=json.loads((CERTS/f'{case}.D24BS_INDEPENDENT_REVIEW.json').read_bytes())
    assert independent(ROOT,case,CERTS/f'{case}.D24BS_CERT.json')==want

@pytest.mark.parametrize('case',CASES)
def test_positive_floors_and_posterior_transport(case):
    x=load(case);e=F(x['native_finite_mask_group_sup_subset_error_upper_exact']);d=F(x['absolute_unnormalized_two_epoch_k2_finite_only_hybrid_error_upper_exact']);z=F(x['original_source_conditional_positive_evidence_floor_exact'])
    assert 0<e<F(1,10**12) and 0<d<z
    assert d==e*F(x['source_all_raw_finite_prior_before_second_group_upper_exact'])*F(x['uniform_nonnegative_response_cap_exact'])
    assert F(x['hybrid_count_posterior_TV_from_math_upper_exact'])==2*d/z

@pytest.mark.parametrize('case',CASES)
def test_historical_bound_unchanged(case):
    x=load(case)
    assert x['original_C06_C08_conditional_count_TV_ceilings_NOT_changed'] is True
    assert 0<F(x['previous_original_exactreal_source_conditional_Wfree_count_TV_upper_exact'])<1
    assert (x['native_numeric_gate'] if 'native_numeric_gate' in x else x['original_native_history_numeric_gate'])=='NUMERIC_INCONCLUSIVE'
    assert x['original_B001_B068_new_full_acceptances']==0

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('ctx',range(16))
def test_all_finite_five_outcome_contexts_pinned(case,ctx):
    br=pinned(ROOT,case)['BR'];row=br['rows'][ctx]
    assert len(row['physical_masks'])==4 and len(row['joint_outcomes'])==5
    assert 0<F(row['native_mask_group_sup_subset_error_upper_exact'])<=F(load(case)['native_finite_mask_group_sup_subset_error_upper_exact'])
    assert {tuple(r['mask']) for r in row['physical_masks']}=={(),(0,),(1,),(0,1)}
    assert {tuple(r['mask']) for r in row['joint_outcomes']}=={(),(0,),(1,),(0,1)}

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('pattern',range(6))
def test_layer_cake_finite_unormalized_measure(case,pattern):
    # Any response in [0,1], and any group mass sum (including non-unit),
    # is bounded by the SUP-subset discrepancy, without a half-L1 shortcut.
    row=pinned(ROOT,case)['BR']['rows'][pattern]
    states=row['joint_outcomes']
    native=[F(float.fromhex(z['native_joint_hex'])) for z in states]
    ideal=[sum(map(F,z['joint_exactreal_interval']))/2 for z in states]
    error=[x-y for x,y in zip(native,ideal)]
    epsilon=max(abs(sum(error[j] for j,b in enumerate(flags) if b)) for flags in product((False,True),repeat=5))
    response=[F(((i+pattern)*3+2)%9,8) for i in range(5)]
    actual=abs(sum((r*v for r,v in zip(error,response)),F(0)))
    assert 0<=actual<=epsilon
    assert epsilon <= F(load(case)['native_finite_mask_group_sup_subset_error_upper_exact'])

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('stage',('AR','BR','BQ'))
def test_all_three_parent_digest_mutations_refused(tmp_path,case,stage):
    origin={'AR':'d24ar_global_envelope','BR':'d24br_finite_gate','BQ':'d24bq_sixteenth_history'}
    suffix={'AR':'D24AR_GLOBAL','BR':'D24BR_CERT','BQ':'D24BQ_CERT'}
    for st in origin:
        old=ROOT/'evidence'/origin[st]/f'{case}.{suffix[st]}.json'
        new=tmp_path/'evidence'/origin[st]/old.name;new.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(old,new)
    toedit=tmp_path/'evidence'/origin[stage]/f'{case}.{suffix[stage]}.json'
    obj=json.loads(toedit.read_text());obj['_tamper']='FORGED';toedit.write_text(json.dumps(obj))
    with pytest.raises(Refusal):pinned(tmp_path,case)

SCIENTIFIC_FORBIDDEN=['source_global_epoch_envelope_primitives_reproved_instructionwise',
 'full_source_native_IEEElibm_SciPy_weight_factor_rounding_proved',
 'full_two_survivor_original_physical_history_integrated_and_reproved',
 'full_continuous_to_atomic_W_TV_small_proved','one_percent_accuracy_proved']
@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('flag',SCIENTIFIC_FORBIDDEN)
def test_false_scientific_claim_refused(tmp_path,case,flag):
    x=load(case);x[flag]=True
    f=tmp_path/'bad.json';f.write_text(json.dumps(x))
    with pytest.raises(Refused):independent(ROOT,case,f)

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('field,value',(('classification','PUBLIC'),('claim','HARD_ONLY'),
    ('original_native_history_numeric_gate','PASS'),('original_B001_B068_new_full_acceptances',1),
    ('complete_original_continuous_weight_support_covered_for_this_finite_factor',False),
    ('unchanged_other_factors_must_be_mathematically_exact_in_hybrid',False)))
def test_forged_authority_or_qualification_refused(tmp_path,case,field,value):
    x=load(case);x[field]=value;f=tmp_path/'bad.json';f.write_text(json.dumps(x))
    with pytest.raises(Refused):independent(ROOT,case,f)

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('key',('absolute_unnormalized_two_epoch_k2_finite_only_hybrid_error_upper_exact',
                                  'hybrid_count_posterior_TV_from_math_upper_exact',
                                  'conditional_hybrid_only_count_TV_vs_finite_q2_upper_exact',
                                  'original_source_conditional_positive_evidence_floor_exact'))
def test_forged_exact_rational_bound_refused(tmp_path,case,key):
    x=load(case);x[key]=str(F(x[key])+F(1,10**20));p=tmp_path/'bad.json';p.write_text(json.dumps(x))
    with pytest.raises(Refused):independent(ROOT,case,p)

@pytest.mark.parametrize('case',CASES)
def test_original_group_raw_defect_preserved(case):
    assert F(load(case)['source_first_group_raw_row_mass_exact'])==1+F(1,2**54)

@pytest.mark.parametrize('case',CASES)
def test_both_distinct_cases_not_statistical_replications(case):
    x=load(case);assert x['case']==case and x['original_2_birth_cap_exhausted_at_second_epoch'] is True
    assert len(x['frozen_source_certificate_SHA256'])==3

@pytest.mark.parametrize('case',('NOT_A_CASE','C08_B1_unavailable_unscheduled'))
def test_unregistered_case_refused(case):
    with pytest.raises(Refusal):certify(ROOT,case)
