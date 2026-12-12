"""E7 S8G bounded source-ideal-real interval and nonqualification guards."""
import copy,json
from fractions import Fraction
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_g_source_envelope import (
    _validated_records, _calibration_emission, _pair, _pinterval_mass,
    _box_fixed, certificate, check_pinned_code, PINNED_SOURCE_SHA256,
)
from ffbbp.e7_s7_d_temporal import SCALE, ONE, plus, q_interval, logistic, GRID, PG, EG
from ffbbp.e7_s8_f_parameter_envelope import parse_box
from ffbbp.e7_mechanism_reference import FAMILIES

DATA=Path(__file__).resolve().parents[1]/'evidence/e7_s8_g_source_envelopes'
def load(name):return json.loads((DATA/name).read_text())

def test_independently_pinned_source_code_present():assert check_pinned_code() is True

def test_detect_bad_pinned_hash(monkeypatch):
    monkeypatch.setitem(PINNED_SOURCE_SHA256,'e7_s8_e_joint_observation.py','0'*64)
    with pytest.raises(Refusal): check_pinned_code()

@pytest.mark.parametrize('scenario', ['NARROW','WIDE'])
def test_sha_locked_two_epoch_reproduction(scenario):
    src=load('SCENARIO_'+scenario+'.json')
    assert certificate(src)==load('CERTIFICATE_'+scenario+'.json')

@pytest.mark.parametrize('scenario', ['NARROW','WIDE'])
def test_valid_families_all_evidence_enclosed(scenario):
    c=load('CERTIFICATE_'+scenario+'.json')
    assert c['families']==list(FAMILIES)
    assert c['physical_hidden_states']=={'independent':4,'physical_field':8,'interaction_only':4,'sensor_nuisance':8,'field_plus_interaction':8,'equiv_field':2,'equiv_sensor':2}
    assert c['calibration_hidden_states']==18
    assert c['family_evidence_intervals']['equiv_field']==c['family_evidence_intervals']['equiv_sensor']
    assert c['decision'].startswith('ABSTAIN_')
    assert c['source_binary64_rounding_certified'] is False

@pytest.mark.parametrize('scenario',['NARROW','WIDE'])
def test_three_point_source_diagnostics(scenario):
    d=load('SOURCE_FLOAT_'+scenario+'.json')
    assert len(d['cases'])==3
    assert all(c['seven_families_within_certified_math_enclosures_to_float_tolerance'] for c in d['cases'])
    assert d['not_IEEE754_rounding_proof']

@pytest.mark.parametrize('scenario',['NARROW','WIDE'])
def test_independent_full_history_containments(scenario):
    d=load('INDEPENDENT_'+scenario+'.json')
    assert d['evidence_containments_checked']==21
    assert d['posterior_containments_checked']==3
    assert d['not_a_rigorous_binary64_or_continuum_certificate']

@pytest.mark.parametrize('scenario',['NARROW','WIDE'])
def test_interval_numerical_order(scenario):
    c=load('CERTIFICATE_'+scenario+'.json')
    p=c['field_class_posterior_enclosure']
    assert Fraction(0)<Fraction(p['low_fraction'])<=Fraction(p['high_fraction'])<Fraction(1)
    assert c['conditional_ordering_only']=='NOT_CERTIFIED'

@pytest.mark.parametrize('amount',[1,2,3,8])
def test_partition_refines_inclusion(amount):
    scenario=load('SCENARIO_NARROW.json');scenario['max_leaves']=amount
    v=certificate(scenario)
    assert v['box_partition_leaves']==amount
    original=load('CERTIFICATE_NARROW.json')['field_class_posterior_enclosure']
    lo=Fraction(v['field_class_posterior_enclosure']['low_fraction'])
    hi=Fraction(v['field_class_posterior_enclosure']['high_fraction'])
    assert lo<=Fraction(original['low_fraction'])+Fraction(1,10**12)
    assert hi>=Fraction(original['high_fraction'])-Fraction(1,10**12)

@pytest.mark.parametrize('letter',[0,1,2,3])
def test_one_pair_scheduled_outcome_normalization(letter):
    marks=load('SCENARIO_NARROW.json')['records'][0]
    q=_box_fixed(parse_box(load('SCENARIO_NARROW.json')['parameter_box']))
    w=q_interval(Fraction(94,100));gain=(PG[0] if letter%2==0 else EG[0]);p=logistic(str(Fraction(gain)))
    # Full pair symbol alphabet 0,1,M at fixed hidden gain and source trust.
    mass=plus(*(_pair(letter%2,r,s,p,w,letter//2,q) for r in (0,1,'M') for s in (0,1,'M')))
    assert mass[0]<=SCALE<=mass[1]

@pytest.mark.parametrize('value',[0,1])
def test_source_correlation_rho_marginal_normalization(value):
    box=_box_fixed(parse_box(load('SCENARIO_NARROW.json')['parameter_box']))
    box['rho']=q_interval(value)
    p=logistic('1.10');w=q_interval(Fraction(94,100))
    mass=plus(*(_pinterval_mass(cr,cw,p,w,box['rho']) for cr in (False,True) for cw in (False,True)))
    assert mass[0]<=SCALE<=mass[1]

@pytest.mark.parametrize('kind',[0,1,2,3,4,5,6,7,8])
def test_invalid_records_refuse(kind):
    scenario=load('SCENARIO_NARROW.json')
    if kind==0:scenario['records']=[]
    elif kind==1:scenario['records']*=2
    elif kind==2:scenario['records'][0]['epoch']=9
    elif kind==3:scenario['records'][0]['channels'][0]='M'
    elif kind==4:scenario['records'][0]['physical_probes']=[0]
    elif kind==5:scenario['records'][0]['calibration_checks']['physical_probe'][0]=2
    elif kind==6:scenario['records'][0]['reference_audits']={}
    elif kind==7:scenario['records'][0]['oracle_truth']=1
    elif kind==8:scenario['records'][0]['calibration_checks']['physical_probe'][0]=False
    with pytest.raises(Refusal):certificate(scenario)

@pytest.mark.parametrize('kind',[0,1,2,3,4,5,6])
def test_invalid_boxes_refuse(kind):
    scenario=load('SCENARIO_NARROW.json')
    if kind==0:scenario['parameter_box']['rho']=['2/3','1/3']
    elif kind==1:scenario['parameter_box']['rho']=[.2,.3]
    elif kind==2:scenario['parameter_box']['reference_report_if_correct']=['0','1']
    elif kind==3:scenario['parameter_box'].pop('witness_report_if_wrong')
    elif kind==4:scenario['parameter_box']['rho']=['0','11/10']
    elif kind==5:scenario['max_leaves']=9
    elif kind==6:scenario['max_leaves']=True
    with pytest.raises(Refusal):certificate(scenario)


def test_calibration_only_no_physical_evidence_prior_identity():
    sc=load('SCENARIO_NARROW.json')
    for row in sc['records']:
        row['channels']=[None,None];row['physical_probes']=[None,None];row['environment_probe']=None
    sc['max_leaves']=2
    c=certificate(sc)
    assert c['calibration_only_prior_identity']=='EXACT_PHYSICAL_FIELD_CLASS_2_OVER_7_FOR_ANY_BOX'
    f=c['field_class_posterior_enclosure']
    assert Fraction(f['low_fraction'])<=Fraction(2,7)<=Fraction(f['high_fraction'])


def test_missing_not_equal_unscheduled():
    sc=load('SCENARIO_NARROW.json');p=parse_box(sc['parameter_box'])
    q=_box_fixed(p);w=q_interval(Fraction(94,100));r=logistic('1.10')
    vnone=_pair(0,None,None,r,w,0,q)
    vmissing=_pair(0,'M','M',r,w,0,q)
    assert vnone==ONE
    assert vmissing[1]<SCALE


def test_decision_is_never_promoted():
    c=load('CERTIFICATE_NARROW.json')
    assert c['nuisance_box_externally_authenticated'] is False
    assert c['physical_sensor_accuracy_or_independence_established'] is False
    assert c['S5_S6_S8_source_thresholds_and_custody_unchanged'] is True
    assert c['real_world_field_detection_or_E3G_transfer'] is False
