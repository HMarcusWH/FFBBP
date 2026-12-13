"""E7-S8-H real-source T<=4 shared/epochwise outward intervals, never real qualification."""
from __future__ import annotations
import copy,hashlib,json
from fractions import Fraction as Q
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_h_temporal_envelope import (
    certificate,check_pinned_code,_parse_uncertainty,_split,_records,CAP_EPOCHS,CAP_LEAVES,
)
from ffbbp.e7_s8_f_parameter_envelope import parse_box

DATA=Path(__file__).resolve().parents[1]/'evidence/e7_s8_h_temporal'
NAMES=('SHARED_T2','SHARED_T4','EPOCHWISE_T4','CALONLY_T4')
def load(name):return json.loads((DATA/name).read_text())


def test_pin_matches_verified_dev35():assert check_pinned_code() is True

@pytest.mark.parametrize('name',NAMES)
def test_frozen_certificate_regenerates_exactly(name):
    assert certificate(load('SCENARIO_'+name+'.json'))==load('CERTIFICATE_'+name+'.json')

@pytest.mark.parametrize('name',NAMES)
def test_likelihood_evidence_and_physical_refusal(name):
    cert=load('CERTIFICATE_'+name+'.json')
    assert len(cert['families'])==7 and cert['calibration_hidden_states']==18
    assert cert['family_evidence_intervals']['equiv_field']==cert['family_evidence_intervals']['equiv_sensor']
    assert cert['decision'].startswith('ABSTAIN_')
    assert cert['source_ideal_real_only'] and not cert['source_float_rounding_certified']
    assert not cert['nuisance_ranges_externally_measured'] and not cert['source_physical_authenticity_certified']
    assert not cert['no_E3G_or_production_qualification'] is False
    q=cert['field_class_posterior_enclosure'];assert Q(0)<Q(q['low_fraction'])<=Q(q['high_fraction'])<Q(1)

@pytest.mark.parametrize('name',NAMES)
def test_65_digit_independent_reference_and_original_float_points(name):
    a=load('INDEPENDENT_'+name+'.json');b=load('SOURCE_FLOAT_'+name+'.json')
    assert a['no_FFBBP_package_imports'] is True and a['precision_digits']==65
    assert a['source_family_interval_containments']==21
    assert a['source_posterior_interval_containments']==3
    assert b['sample_count']==3 and b['not_a_continuum_or_IEEE_754_rounding_proof']

@pytest.mark.parametrize('name',NAMES)
def test_refinement_nested_enclosures(name):
    sc=load('SCENARIO_'+name+'.json')
    prev=None
    for n in (1,2,4,8,16,32):
        sc['max_leaves']=n
        v=certificate(sc);box=v['field_class_posterior_enclosure'];lo=Q(box['low_fraction']);hi=Q(box['high_fraction'])
        if prev is not None:
            assert lo>=prev[0]-Q(1,10**12)
            assert hi<=prev[1]+Q(1,10**12)
        prev=(lo,hi)


def test_two_epoch_thirty_two_leaves_strictly_tighter_than_frozen_dev35_eight_leaves():
    g=load('CERTIFICATE_SHARED_T2.json')['field_class_posterior_enclosure']
    parent=json.loads((DATA.parent/'e7_s8_g_source_envelopes'/'CERTIFICATE_NARROW.json').read_text())['field_class_posterior_enclosure']
    assert Q(g['low_fraction'])>Q(parent['low_fraction'])
    assert Q(g['high_fraction'])<Q(parent['high_fraction'])


def test_four_epoch_shared_and_epochwise_assumptions_differ():
    shared=load('CERTIFICATE_SHARED_T4.json');vary=load('CERTIFICATE_EPOCHWISE_T4.json')
    assert shared['nuisance_mode']=='SHARED' and vary['nuisance_mode']=='EPOCHWISE'
    assert shared['field_class_posterior_enclosure']!=vary['field_class_posterior_enclosure']
    assert shared['epochs']==vary['epochs']==4


def test_calibration_only_structural_factorization_exact_prior():
    v=load('CERTIFICATE_CALONLY_T4.json')
    assert v['structural_no_physical_observation_identity']=='EXACT_FIELD_PRIOR_2_OVER_7'
    assert v['status']=='EXACT_CALIBRATION_ONLY_PRIOR_ODDS_2_OF_7'
    ev=v['family_evidence_intervals']
    assert len({(x['low'],x['high']) for x in ev.values()})==1
    assert Q(v['field_class_posterior_enclosure']['low_fraction'])<=Q(2,7)<=Q(v['field_class_posterior_enclosure']['high_fraction'])


@pytest.mark.parametrize('i',range(12))
def test_bad_temporal_or_scheduled_marks_refused(i):
    s=load('SCENARIO_SHARED_T4.json')
    if i==0:s['records']=[]
    elif i==1:s['records'].append(copy.deepcopy(s['records'][0]))
    elif i==2:s['records'][2]['epoch']=3
    elif i==3:s['records'][0]['epoch']=False
    elif i==4:s['records'][0]['channels'][0]='M'
    elif i==5:s['records'][1]['physical_probes']=[0]
    elif i==6:s['records'][0]['reference_audits']['physical_probe']=[0,3]
    elif i==7:s['records'][0]['oracle_label']='physical_field'
    elif i==8:s['records'][2]['environment_probe']='M'
    elif i==9:s['records'][3]['calibration_checks']['environment_probe'][0]=True
    elif i==10:s['records']=None
    elif i==11:s['records'][3]['epoch']=0
    with pytest.raises(Refusal):certificate(s)

@pytest.mark.parametrize('i',range(13))
def test_invalid_uncertainty_and_partition_refused(i):
    s=load('SCENARIO_EPOCHWISE_T4.json')
    if i==0:s['uncertainty']['mode']='JUNK'
    elif i==1:s['uncertainty']['parameter_boxes']=s['uncertainty']['parameter_boxes'][:3]
    elif i==2:s['uncertainty']['parameter_boxes'][0]['rho']=['1/2','1/3']
    elif i==3:s['uncertainty']['parameter_boxes'][1]['rho']=[0.5,0.6]
    elif i==4:s['uncertainty']['parameter_boxes'][0]['reference_report_if_correct']=['0','1/2']
    elif i==5:s['uncertainty']['parameter_boxes'][2]['witness_report_if_wrong']=['1/2','1']
    elif i==6:s['uncertainty']['parameter_boxes'][0].pop('rho')
    elif i==7:s['uncertainty']['oracle_true_box']={}
    elif i==8:s['max_leaves']=33
    elif i==9:s['max_leaves']=0
    elif i==10:s['max_leaves']=True
    elif i==11:s['uncertainty']['parameter_boxes']=True
    elif i==12:s['oracle_mechanism']='physical_field'
    with pytest.raises(Refusal):certificate(s)


def test_shared_box_schema_wont_accept_epochwise_fields():
    s=load('SCENARIO_SHARED_T2.json')
    s['uncertainty']['parameter_boxes']=[s['uncertainty']['parameter_box']]
    with pytest.raises(Refusal):certificate(s)


def test_forbidden_retuning_or_promotion():
    c=load('CERTIFICATE_EPOCHWISE_T4.json')
    assert c['no_prior_S5_S6_or_S8_gate_mutation'] is True
    assert c['no_E3G_or_production_qualification'] is True
    assert c['no_unbounded_temporal_or_within_epoch_stochastic_drift_certificate'] is True
    assert c['not_sharp_identified_set_or_population_confidence_interval'] is True
