"""Bounded S7 B/C ideal-real source-formula certificates; not field detection science."""
from fractions import Fraction as Q
import json
import math
import subprocess
import sys
from pathlib import Path
import pytest

from ffbbp.e7_s7_real_interval import (
 IR,CertificateRefusal,rational_decimal,exp_enclosure,sigmoid_enclosure,
 abs_enclosure,outward_decimal,
)
from ffbbp.e7_s7_s5_nonalias import (
 FAMILIES,MASKS,ideal_real_one_epoch,source_nonalias_witness,
 symbols_for_mask,total_variation_one_epoch,check_nominal_parameters,
)
from ffbbp.e7_s7_bc_report import run_s7_bc,_source_one_epoch_record

@pytest.fixture(scope='module')
def result():
    return run_s7_bc(terms=30)

def test_no_float_declaration_or_unbounded_exponential():
    with pytest.raises(CertificateRefusal,match='decimal-string'):
        rational_decimal(.15)
    with pytest.raises(CertificateRefusal,match='outside certified'):
        exp_enclosure('6.01')
    with pytest.raises(CertificateRefusal,match='finite Taylor'):
        exp_enclosure(2,terms=4)

def test_taylor_interval_supports_zero_and_sign():
    assert exp_enclosure(0).low==exp_enclosure(0).high==1
    for q in (Q('0.15'),Q('2.3'),Q('3.15')):
        pos=exp_enclosure(q);neg=exp_enclosure(-q)
        assert pos.low>1 and neg.high<1
        assert (pos*neg).low<=1<=(pos*neg).high

def test_exp_taylor_derived_geometric_rem_expansion():
    for x in ('0.15','0.65','2.3','3.15'):
        coarse=exp_enclosure(x,terms=24)
        fine=exp_enclosure(x,terms=36)
        assert coarse.low<=fine.low<=fine.high<=coarse.high
        assert fine.width()<coarse.width()

def test_sigmoid_complement():
    for v in ('0.15','1.8','2.3'):
        s=sigmoid_enclosure(v)
        n=sigmoid_enclosure(-Q(v))
        assert s.low>Q(1,2)>n.high
        assert (s+n).low<=1<=(s+n).high

def test_outward_rounding_includes_input():
    a=IR(Q(1,3),Q(2,3))
    rounded=outward_decimal(a,6)
    assert Q(rounded['lower'])<=a.low and Q(rounded['upper'])>=a.high

def test_reject_denominator_crossing_zero():
    with pytest.raises(CertificateRefusal):
        IR(Q(-1),Q(1)).inverse()

def test_source_params_and_hash_pinned():
    r=check_nominal_parameters()
    assert r['status']=='SOURCE_PINNED_FORMULA_PARAMETER_MATCH'
    assert r['source_identity']['n_files']==5

def test_five_mark_alphabet_has_explicit_missingness():
    assert len(symbols_for_mask(MASKS['ALL_FIVE']))==32
    assert len(symbols_for_mask(MASKS['ORIGINAL_CHANNELS']))==4
    assert len(symbols_for_mask(MASKS['PHYSICAL_AND_ENV']))==8
    with pytest.raises(CertificateRefusal):
        symbols_for_mask((True,True))

def test_abs_interval_zero_crossing():
    assert abs_enclosure(IR(Q(-2),Q(3)))==IR(Q(0),Q(3))
    assert abs_enclosure(IR(Q(-3),Q(-2)))==IR(Q(2),Q(3))

def test_normalization_all_families_all_masks(result):
    assert result['normalization']['checks']==21
    assert all(c['one_in_exact_rational_enclosure'] for c in result['normalization']['cases'])

def test_one_epoch_marginal_refuses_unmodeled_thirteen_marks():
    with pytest.raises(CertificateRefusal):
        ideal_real_one_epoch('physical_field',tuple([None]*13))
    with pytest.raises(CertificateRefusal):
        ideal_real_one_epoch('physical_field',(1,0,1,0,False))

def test_all_missing_has_exact_probability_one():
    for m in FAMILIES:
        v=ideal_real_one_epoch(m,(None,None,None,None,None))
        assert v.low<=1<=v.high and v.width()<Q(1,10**11)

def test_nonalias_witness_is_strict_and_elementary(result):
    w=result['nonalias_exact_sign_witness']
    assert w['status']=='PROVED_DISTINCT_NONALIAS_ON_FROZEN_IDEAL_REAL_SUBMEASURE'
    lower=Q(w['elementary_lower_exact'])
    field=ideal_real_one_epoch('physical_field',(None,None,1,None,1))
    assert field.low>Q(1,4)+lower and lower>Q(1,100)
    for null in ('independent','interaction_only','sensor_nuisance','equiv_field','equiv_sensor'):
        v=ideal_real_one_epoch(null,(None,None,1,None,1))
        assert v.low<=Q(1,4)<=v.high

def test_hybrid_distinct_witness(result):
    w=result['nonalias_exact_sign_witness']
    v=ideal_real_one_epoch('field_plus_interaction',(None,None,1,None,1))
    assert v.low>Q(1,4)
    assert Q(w['field_plus_interaction_probability']['lower'])>Q(1,4)

def test_tv_bounds_full_and_original(result):
    full=result['tv_by_opportunity_mask']['ALL_FIVE'][0]['tv']
    orig=result['tv_by_opportunity_mask']['ORIGINAL_CHANNELS'][0]['tv']
    assert Q(full['lower'])>Q(orig['upper'])>0
    assert Q(full['upper'])<1
    assert Q(full['upper'])-Q(full['lower'])<=Q(1,10**12)

def test_source_sensor_nuisance_separation_enhanced(result):
    orig=result['tv_by_opportunity_mask']['ORIGINAL_CHANNELS'][2]['tv']
    full=result['tv_by_opportunity_mask']['ALL_FIVE'][2]['tv']
    assert Q(orig['upper'])<Q(1,20)
    assert Q(full['lower'])>Q(19,100)

def test_monotonicity_of_tv_under_erasure(result):
    full=result['tv_by_opportunity_mask']['ALL_FIVE']
    projected=result['tv_by_opportunity_mask']['ORIGINAL_CHANNELS']
    for row,base in zip(full,projected):
        if row['status']=='EXACT_EQUALITY':
            assert base['status']=='EXACT_EQUALITY'
        else:
            assert Q(row['tv']['upper'])>=Q(base['tv']['lower'])

def test_tv_alias_duplicate_claim_status(result):
    for rows in result['tv_by_opportunity_mask'].values():
        r=rows[-1]
        assert r['status']=='EXACT_EQUALITY'
        assert r['tv']=={'lower':'0/1','upper':'0/1'}

def test_no_fractional_shortcut_to_binary64_proof(result):
    assert result['ideal_real_formula_not_binary64_rounding_proof']
    assert result['no_thirteen_mark_tv_claim']
    assert result['no_long_horizon_tv_claim']
    assert result['no_new_CONFIRM_or_scientific_detection']
    assert result['claim']=='SOFT_ONLY'

def test_all_224_source_likelihood_comparisons(result):
    ref=result['independent_binary64_source_parity_diagnostic']
    assert ref['comparisons']==224
    assert ref['max_abs_difference_vs_enclosure_midpoint']<2e-12
    assert ref['mathematical_interval_validity_does_not_follow_from_binary64_agreement']

def test_source_real_mark_encoding():
    r=_source_one_epoch_record((None,0,1,None,1))
    assert r[0]['channels']==[None,0]
    assert r[0]['physical_probes']==[1,None]
    assert r[0]['environment_probe']==1
    assert r[0]['reference_audits']['physical_probe']==[None,None]

def test_no_wrong_measure_claim_in_different_availability():
    m=MASKS['ORIGINAL_CHANNELS']; n=MASKS['ALL_FIVE']
    assert m!=n
    for k in ('ORIGINAL_CHANNELS','ALL_FIVE'):
        r=total_variation_one_epoch('physical_field','independent',MASKS[k])
        assert r['mask']==list(MASKS[k])
        assert r['scope'].startswith('ONE_EPOCH_FIXED')

def test_taylor_precision_not_insufficient_for_witness():
    for terms in (24,36,48):
        w=source_nonalias_witness(terms=terms)
        assert w['status']=='PROVED_DISTINCT_NONALIAS_ON_FROZEN_IDEAL_REAL_SUBMEASURE'

def test_unsupported_model_refuses():
    with pytest.raises(CertificateRefusal,match='unsupported mechanism'):
        ideal_real_one_epoch('any_realworld_person',(None,)*5)


def test_single_file_reference_readout_is_not_confirm(result):
    assert 'field_accuracy' not in result
    assert result['no_new_CONFIRM_or_scientific_detection'] is True
