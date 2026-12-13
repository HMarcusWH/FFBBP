"""E7/E3G-B bounded endogenous interacting G selected-return quadrature tests."""
from __future__ import annotations
from dataclasses import replace
import json,math,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.common import Refusal,BudgetExceeded
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel,demo_model
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile
from ffbbp.e7_e3g_population_quadrature import (unit_gauss,beta_quantiles,
    transition_row,filter_population,from_scenario)
ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/e7_e3g_b_population'
sys.path.insert(0,str(ROOT/'scripts'))
from verify_e7_e3g_b_history import evaluate as independent_history

def load(name):return json.loads((EVIDENCE/name).read_text())

def extract(data):
    return (GaussianGroupBridgeModel.from_dict(data['model']),
      tuple(SelectedGaussianEpoch.from_dict(x) for x in data['epochs']),
      SelectedGaussianProfile.from_dict(data['profile']))

@pytest.mark.parametrize('order',[1,2,3])
def test_true_g_initial_rows_normalized(order):
    m=demo_model(max_live=1,max_ever_born=1)
    row=transition_row(m,None,order)
    assert sum(p for w,p in row)==pytest.approx(1.,abs=2e-14)
    assert len(row)==2+8*order**2
    for w,p in row:m.validate_world(w);assert p>0

@pytest.mark.parametrize('order',[1,2,3])
def test_quantile_rows_normalized_and_all_w_interior(order):
    m=demo_model(max_live=1,max_ever_born=1)
    nodes=beta_quantiles(m,None,0,order)
    assert len(nodes)==order**2
    assert sum(p for w,p in nodes)==pytest.approx(1.,abs=1e-14)
    assert all(0<a<1 and 0<b<1 for (a,b),p in nodes)
    assert sum(unit_gauss(order)[1])==pytest.approx(1.,abs=1e-14)

@pytest.mark.parametrize('order',[1,2,3])
def test_two_epoch_one_entity_integrated_evidence_stable(order):
    s=load('SCENARIO_SINGLE_T2.json');s['quadrature_order']=order
    x=from_scenario(s)
    assert x['epochs']==2 and len(x['epoch_summaries'])==2
    assert 0<x['evidence_density']<1
    assert 0<x['epoch_summaries'][-1]['posterior_live_entity']<1
    assert x['decision'].startswith('ABSTAIN')
    assert not x['numerically_certified_quadrature_error']

@pytest.mark.parametrize('order',[1,2])
def test_source_density_history_agrees_for_single_entity(order):
    s=load('SCENARIO_SINGLE_T2.json');s['quadrature_order']=order
    x=from_scenario(s);v=independent_history(s)
    assert x['evidence_density']==pytest.approx(float(v['evidence_mp65']),rel=2e-12)
    q=x['epoch_summaries'][-1]
    assert q['posterior_live_entity']==pytest.approx(float(v['posterior_live_mp65']),rel=2e-12)
    assert q['posterior_field_index_one']==pytest.approx(float(v['posterior_field_one_mp65']),rel=2e-12)


def test_two_entity_G_prior_and_nontrivial_partition():
    m=demo_model(max_live=2,max_ever_born=2)
    row=transition_row(m,None,1)
    assert len(row)==74
    assert sum(p for w,p in row)==pytest.approx(1.,abs=1e-13)
    assert sum(p for w,p in row if len(w[0][2])==2)>0.2
    assert sum(p for w,p in row if any(len(g)==2 for g in w[0][3]))>0.01
    for world,p in row:m.validate_world(world)


def test_two_entity_integrated_history_with_grouped_pair():
    s=load('SCENARIO_INTERACTING_T2.json');x=from_scenario(s)
    v=independent_history(s)
    q=x['epoch_summaries'][-1]
    assert x['transition_arcs']==[74,6052]
    assert q['state_count']==238
    assert q['posterior_two_entities']>0.05
    assert q['posterior_grouped_pair']>0.01
    assert q['posterior_two_entities']>=q['posterior_grouped_pair']
    assert x['evidence_density']==pytest.approx(float(v['evidence_mp65']),rel=1e-12)
    assert q['posterior_live_entity']==pytest.approx(float(v['posterior_live_mp65']),rel=1e-12)
    assert q['posterior_grouped_pair']==pytest.approx(float(v['posterior_grouped_mp65']),rel=1e-12)


def test_all_unavailable_integrated_evidence_is_one_and_field_prior_unchanged():
    s=load('SCENARIO_NOOP_T2.json');m,eps,p=extract(s)
    result=from_scenario(s)
    assert result['evidence_density']==pytest.approx(1.,abs=2e-13)
    b=m.group.base
    expected=sum(v*b.field_transition[f][1] for f,v in enumerate(b.field_initial))
    assert result['epoch_summaries'][-1]['posterior_field_index_one']==pytest.approx(expected,rel=2e-13)
    # No data cannot identify a field mechanism; do not substitute 2/7 E7 prior.
    assert result['decision'].startswith('ABSTAIN')


def test_reported_zero_scheduled_missing_and_never_scheduled_distinct():
    orig=load('SCENARIO_INTERACTING_T2.json')
    zero=load('SCENARIO_NOOP_T2.json')
    miss=load('SCENARIO_NOOP_T2.json')
    for ep in miss['epochs']:
        ep['scheduled_missing_sensors']=['A','B']
    # Conditional Janossy mass vs missingness vs unavailable must not alias.
    x=from_scenario(zero)['evidence_density']
    y=from_scenario(miss)['evidence_density']
    z=from_scenario(orig)['evidence_density']
    assert x==pytest.approx(1.,abs=2e-13)
    assert 0<y<1 and 0<z<1
    assert x!=pytest.approx(y,abs=1e-4)
    assert y!=pytest.approx(z,abs=1e-4)

@pytest.mark.parametrize('badkey',["world_paths","true_world","oracle","mechanism_label"])
def test_oracle_or_scenario_contract_extensions_refused(badkey):
    s=load('SCENARIO_SINGLE_T2.json');s[badkey]=[]
    with pytest.raises(Refusal):from_scenario(s)

@pytest.mark.parametrize('bad',[0,4,2.0,-1,True])
def test_bad_quadrature_order_refused(bad):
    s=load('SCENARIO_SINGLE_T2.json');s['quadrature_order']=bad
    with pytest.raises(Refusal):from_scenario(s)


def test_two_entity_above_first_order_refused():
    s=load('SCENARIO_INTERACTING_T2.json');s['quadrature_order']=2
    with pytest.raises(Refusal):from_scenario(s)


def test_unbounded_model_refused():
    s=load('SCENARIO_SINGLE_T2.json');s['model']=demo_model(max_live=3,max_ever_born=3).to_dict()
    with pytest.raises(Refusal):from_scenario(s)


def test_unrecognized_epoch_labels_and_missingness_refused():
    s=load('SCENARIO_SINGLE_T2.json');s['epochs'][1]['epoch']['epoch']=4
    with pytest.raises(Refusal):from_scenario(s)
    s=load('SCENARIO_SINGLE_T2.json');s['epochs'][1]['scheduled_missing_sensors']=['UNKNOWN_SOURCE']
    with pytest.raises(Refusal):from_scenario(s)


def test_source_profile_gains_still_not_calibrated():
    s=load('SCENARIO_SINGLE_T2.json');q=from_scenario(s)
    assert q['source_B017_prior_exact_continuous_W_integral'] is False
    assert q['G_birth_death_motion_field_group_W_extent_integrated']=='FINITE_QUADRATURE_APPROXIMATION'
    assert q['field_or_group_real_world_qualification'] is False


def test_standalone_history_does_not_import_new_integrator():
    text=(ROOT/'scripts/verify_e7_e3g_b_history.py').read_text()
    assert 'from ffbbp.e7_e3g_population_quadrature import' not in text
    assert 'from verify_e7_e3g_a_independent import source_density' in text


def test_source_cli_and_python_output_agree(tmp_path):
    s=EVIDENCE/'SCENARIO_SINGLE_T2.json';out=tmp_path/'out.json'
    r=subprocess.run([sys.executable,'-m','ffbbp','e7-e3g-population-quadrature',
        '--scenario-json',str(s),'--out',str(out)],capture_output=True,text=True,check=True)
    assert 'ABSTAIN' in r.stdout
    assert json.loads(out.read_text())==from_scenario(json.loads(s.read_text()))


def test_locally_frozen_source_separated_study_replays():
    from e7_e3g_b_study import OUT,FILES,replay
    assert len(FILES)==9
    assert (OUT/'FROZEN_PROTOCOL.json').is_file()
    assert json.loads((OUT/'FROZEN_DESCRIPTIVE_SCORE.json').read_text())['cases']==32
    replay(OUT)


def test_source_mathematical_failures_not_inherited_as_guarantees():
    q=from_scenario(load('SCENARIO_INTERACTING_T2.json'))
    assert 'field_class_posterior' not in q
    assert 'sensor_authenticity_certificate' not in q
    assert not q['numerically_certified_quadrature_error']
    assert q['decision']=='ABSTAIN_UNQUALIFIED_CONTINUOUS_G_QUADRATURE_AND_SOURCE_PROVENANCE'
