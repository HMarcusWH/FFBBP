"""D24Q targeted bounded synthetic history and analytic-enclosure audit."""
from pathlib import Path
from fractions import Fraction as Q
from copy import deepcopy
import json
import pytest
from scripts.e7_e3g_d15_freeze import load
from scripts.e7_e3g_d24q_compose import compose,COUNT
from scripts.e7_e3g_d24q_independent import audit
from scripts.e7_e3g_d24q_analytic_audit import symbolic
from ffbbp.e7_e3g_d24q_single_survivor_taylor import certify_pair_one_survivor_d24q,SCHEMA
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]; E=ROOT/'evidence/e7_e3g_d24q_research'
OLD=ROOT/'evidence/e7_e3g_d24p_research/D24P_TERMINAL_CERTIFICATE.json'
def docs():return (json.loads(OLD.read_text()), json.loads((E/'D24Q_PAIR_ONE_SURVIVOR_G4_C4.json').read_text()),json.loads((E/'D24Q_TERMINAL_CERTIFICATE.json').read_text()))

def test_add_only_stage_source_and_10_history_fraction_recomposition():
    parent,stage,cert=docs()
    assert stage['schema']==SCHEMA and stage['parent_cell_count']==256
    assert stage['parent_beta_probability_mass_exact']=='1'
    assert stage['first_epoch_terms']==65536
    assert compose(parent,stage)==cert
    assert audit(parent,stage,cert)['total_history_vertices_checked']==4096

def test_no_unsupported_promotion_even_after_positive_result():
    *_,cert=docs()
    assert cert['D24Q_tv_upper_display']<0.10
    assert cert['mandatory_abstention'] and cert['claim']=='SOFT_ONLY'
    assert cert['full_joint_posterior_or_real_world_detection_qualified'] is False
    assert cert['historical_original_D9_archive_recovered'] is False

def test_exact_analytic_derivative_and_beta_identities():
    assert symbolic()==6

def test_frozen_independent_highprecision_derivative_witnesses():
    r=json.loads((E/'D24Q_INDEPENDENT_ANALYTIC_AUDIT.json').read_text())
    assert r['derivative_numeric_probes']==56
    assert r['all_probes_within_rational_cap'] is True
    assert r['identities_symbolically_proved']==6
    assert len(r['samples'])==56
    assert Q(r['minimum_nonnegative_cap_headroom_mp80'])>0
    assert 'do not replace' in r['proof_limit']

@pytest.mark.parametrize('bad',[-1,0,5,1.5,True,'4'])
def test_unadmitted_beta_grid_fails_closed(bad):
    m,p,e=load(ROOT)
    with pytest.raises(Refusal):certify_pair_one_survivor_d24q(m,p,e,grid=bad)

@pytest.mark.parametrize('bad',[0,1,3,5,9,4.0,True])
def test_unadmitted_curvature_grid_fails_closed(bad):
    m,p,e=load(ROOT)
    with pytest.raises(Refusal):certify_pair_one_survivor_d24q(m,p,e,curvature_slices=bad)

@pytest.mark.parametrize('name',sorted(COUNT))
def test_ten_history_source_truth_remains_disjoint(name):
    parent,stage,cert=docs()
    a=parent['all_histories'][name];c=cert['all_histories'][name]
    assert c['count']==COUNT[name]
    assert Q(a['lower_exact'])<=Q(c['lower_exact'])<=Q(c['upper_exact'])<=Q(a['upper_exact'])
    if name!='2_births_one_survive_no_late':
        assert (a['lower_exact'],a['upper_exact'])==(c['lower_exact'],c['upper_exact'])

@pytest.mark.parametrize('key,bad',[('claim','OPERATIONAL'),('mandatory_abstention',False),
    ('full_joint_posterior_certified',True),('real_world_detection_qualified',True),
    ('model_sha256','00'*32),('observations_sha256','f'*64),
    ('profile_sha256','0'*64),('grid',5),('curvature_slices',1),
    ('parent_cell_count',257),('first_epoch_terms',1),
    ('parent_beta_probability_mass_exact','99/100'),('history_key','0_births_0_late'),
    ('source_integrand_not_replaced',False),('conditional_beta_moments_and_variance',False),
    ('sensor_A_t0_scheduled_missing_t1_empty_B_t0_empty_t1_mark025',False)])
def test_stage_tamper_refused(key,bad):
    parent,stage,_=docs();stage[key]=bad
    with pytest.raises((ValueError,TypeError,KeyError)):compose(parent,stage)

@pytest.mark.parametrize('key,bad',[('claim','REAL_WORLD_DETECTOR'),('mandatory_abstention',False),
    ('historical_original_D9_archive_recovered',True),('full_joint_posterior_or_real_world_detection_qualified',True),
    ('D24Q_tv_upper_exact','1/1000')])
def test_independent_certificate_tamper_refused(key,bad):
    parent,stage,cert=docs();cert[key]=bad
    with pytest.raises((ValueError,TypeError,KeyError)):audit(parent,stage,cert)

@pytest.mark.parametrize('count',range(3))
def test_all_three_numeric_q2_allowances_inherited_unchanged(count):
    parent,stage,cert=docs()
    a=parent['terminal_probabilities'][str(count)]
    b=cert['terminal_probabilities'][str(count)]
    assert a['q2_exact']==b['q2_exact']
    assert a['D12_allowance_exact']==b['D12_allowance_exact']

def test_fast_independent_replay_of_coarse_source_operator():
    m,p,e=load(ROOT)
    r=certify_pair_one_survivor_d24q(m,p,e,grid=1,curvature_slices=2)
    assert r['claim']=='SOFT_ONLY'
    stage=docs()[1]
    assert Q(stage['continuous_density_lower_exact'])>=Q(r['continuous_density_lower_exact'])
    assert Q(stage['continuous_density_upper_exact'])<=Q(r['continuous_density_upper_exact'])
