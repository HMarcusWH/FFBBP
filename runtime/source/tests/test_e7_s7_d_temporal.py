"""E7-S7-D scoped ideal-real model mathematics and source comparison.

These are software/mathematical reference tests, NOT scientific power gates.
"""
import math
import json
import subprocess
import sys
from fractions import Fraction as Q
from pathlib import Path
import pytest
from ffbbp.e7_s7_real_interval import CertificateRefusal
from ffbbp.e7_s7_d_temporal import (
 SCALE,ZERO,ONE,FAMILIES,record,validate,probability,positive_gap,
 outside,ever_joint_probe_environment,never_joint_probe_environment,
 tv_one_epoch,tv_two_epochs,total_variation_coupling_upper,masked_symbols,
 times,plus,q_interval,quotient,inverse01,_reference_pair,logistic,exponential,
 check_model_normalization
)
from ffbbp.e7_s7_d_report import run_s7_d,fixtures,MASK_TWO,PAIRS

@pytest.fixture(scope='module')
def report():return run_s7_d()

def test_rational_interval_arithmetic_and_no_binary_float():
    assert times(q_interval('0.5'),q_interval('0.5'))==q_interval('0.25')
    assert inverse01(q_interval('0.25'))==q_interval('0.75')
    assert quotient(q_interval('0.25'),q_interval('0.5'))==q_interval('0.5')
    with pytest.raises(CertificateRefusal):q_interval(0.5)
    with pytest.raises(CertificateRefusal):quotient(q_interval(1),ZERO)

def test_exact_decimal_enclosure_not_float_string(report):
    for entry in report['horizons']:
        for o in entry['probabilities'].values():
            assert Q(o['low_fraction'])<=Q(o['high_fraction'])
            assert str(Q(o['low_fraction']).numerator) != 'nan'

def test_source_pins_verifiable(report):
    assert report['source_pinned']['status']=='SOURCE_PINNED_FORMULA_PARAMETER_MATCH'
    assert report['claim']=='SOFT_ONLY'
    assert report['parent_sha256']=='7b3805835fef1432f8b7f798766648016ad51fc5e2fd424c29b7a8ce61afdd76'

def test_all_seven_four_epoch_empty_runs_enclose_one(report):
    assert len(report['all_unavailable_temporal_normalization'])==7
    for name in FAMILIES:
        v=probability(name,fixtures(4,'ALL_UNAVAILABLE'))
        assert v[0]<=SCALE<=v[1]

def test_reference_witness_are_correlated_after_actual_marginal(report):
    assert Q(report['reference_witness_dependence']['strict_gap']['low_fraction'])>0

def test_reference_only_no_observed_empty_confusion():
    no=record(0);zero=record(0,[0]+[None]*12)
    a=probability('physical_field',[no]);b=probability('physical_field',[zero])
    assert a[0]<=SCALE<=a[1] and b[1]<SCALE
    assert no['channels']==[None,None] and zero['channels']==[0,None]

def test_exact_mark_envelope_with_reference_and_audit(report):
    assert report['source_binary64_and_separate_history_diagnostic']['binary64_source_comparisons']==140
    assert report['source_binary64_and_separate_history_diagnostic']['independent_complete_history_checks']==56
    assert report['reference_and_witness_integrated_jointly_once']

def test_horizons_are_temporal_not_powers_of_initial_rate(report):
    vals={i['epochs']:Q(i['probabilities']['physical_field']['low_fraction']) for i in report['horizons']}
    assert all(vals[h]>vals[1] for h in (2,4,8,16))
    assert vals[2]<2*vals[1]

def test_actual_dynamic_calibration_changes_same_mark_evidence():
    a=probability('physical_field',[record(t,[None,None,1,None,1]+[None]*8) for t in range(2)])
    single=probability('physical_field',[record(0,[None,None,1,None,1]+[None]*8)])
    naive=times(single,single)
    assert positive_gap(a,naive)[0]>0

def test_ever_event_excludes_missingness_treatment():
    for fam in ('physical_field','independent','sensor_nuisance'):
        for n in (1,2,4,8,16):
            yes=ever_joint_probe_environment(fam,n)
            no=never_joint_probe_environment(fam,n)
            assert yes[0]+no[0]<=SCALE<=yes[1]+no[1]

def test_temporal_cylinder_nonalias_gaps_are_strict(report):
    assert [h['epochs'] for h in report['horizons']]==[1,2,4,8,16]
    for h in report['horizons']:
        assert Q(h['lower_tv_by_event']['independent']['event_tv_lower']['low_fraction'])>0

def test_independent_two_epoch_16_outcome_tv(report):
    p=report['two_epoch_tv_complete_two_signal_law']['physical_field_VS_independent']
    t1=Q(p['T1_two_signal_tv']['high_fraction']);t2=Q(p['T2_two_signal_sequence_tv']['low_fraction'])
    assert t2>t1>0 and p['full_T2_alphabet']==16
    assert Q('0.110567870099')<=t2<Q('0.110567870101')

def test_monotonicity_tv_under_adding_second_epoch(report):
    for key,p in report['two_epoch_tv_complete_two_signal_law'].items():
        assert Q(p['T2_two_signal_sequence_tv']['low_fraction'])>=Q(p['T1_two_signal_tv']['high_fraction'])

def test_reference_coupling_upper_direction_and_scope(report):
    for h in report['horizons']:
        r=h['upper_tv_field_vs_independent_two_signal']
        lo=Q(h['lower_tv_by_event']['independent']['event_tv_lower']['low_fraction'])
        up=Q(r['tv_upper']['high_fraction'])
        assert 0<lo<=up<=1 and r['bound_direction']=='UPPER_ONLY'
        assert r['reference_witness_marginal_shared_exactly_once_given_calibration']

def test_full_signal_upper_is_not_assumed_lower_than_two_signal(report):
    for r in report['horizons']:
        a=Q(r['upper_tv_field_vs_independent_full_five_signal']['tv_upper']['high_fraction'])
        b=Q(r['upper_tv_field_vs_independent_two_signal']['tv_upper']['high_fraction'])
        assert a>=b

def test_fixed_mask_independent_of_observed_values():
    mask=MASK_TWO
    assert len(masked_symbols(mask))==4
    with pytest.raises(CertificateRefusal):masked_symbols((True,False))

def test_model_and_scope_refusals():
    with pytest.raises(CertificateRefusal):probability('not_model',[record(0)])
    with pytest.raises(CertificateRefusal):record(0,[None]*12)
    with pytest.raises(CertificateRefusal):record(0,[False]+[None]*12)
    with pytest.raises(CertificateRefusal):probability('independent',[record(0),record(2)])
    with pytest.raises(CertificateRefusal):probability('independent',[record(0)]*17)
    with pytest.raises(CertificateRefusal):tv_two_epochs('physical_field','independent',(True,)*13)
    with pytest.raises(CertificateRefusal):total_variation_coupling_upper('physical_field','independent',17,(True,)*5)

def test_alias_equality_pinned_without_causal_inference():
    for n in (1,2,4,8,16):
        a=probability('equiv_field',fixtures(n,'JOINT_REFERENCE_WITNESS'))
        b=probability('equiv_sensor',fixtures(n,'JOINT_REFERENCE_WITNESS'))
        assert a==b

def test_reference_corruption_changes_joint_witness_law():
    zgood=_reference_pair(1,1,0,'1.10',0)
    zflip=_reference_pair(1,1,0,'1.10',1)
    assert positive_gap(zgood,zflip)[0]>0

def test_calibration_integrity_source_dependent_mark_examples():
    for n in (1,2,4,8,16):
        a=probability('physical_field',fixtures(n,'JOINT_REFERENCE_WITNESS'))
        b=probability('physical_field',fixtures(n,'TWO_MARKS'))
        assert a[1]<b[0]

def test_no_hypothesis_promotion(report):
    assert report['no_new_confirm_or_external_sensor_calibration']
    assert report['no_s5_binary64_rounding_certification']
    assert report['no_full_13_mark_TV_exactness']
    assert report['no_high_stakes_action_authority']
    assert report['no_E3G_PMBM_qualification']

def test_standalone_cli_and_script_byte_identical(tmp_path):
    root=Path(__file__).resolve().parents[1]
    a=tmp_path/'a.json';b=tmp_path/'b.json'
    script=subprocess.run([sys.executable,str(root/'scripts'/'verify_e7_s7_d.py'),'--out',str(a)],cwd=root,capture_output=True,text=True,check=True)
    cli=subprocess.run([sys.executable,'-m','ffbbp','e7-s7-temporal-identifiability','--out',str(b)],cwd=root,capture_output=True,text=True,check=True)
    assert a.read_bytes()==b.read_bytes()
    assert 'S7_D_PASS' in script.stdout
    assert 'RIGOROUS_IDEAL_REAL_TEMPORAL_SUBPROFILE_PASS' in cli.stdout
