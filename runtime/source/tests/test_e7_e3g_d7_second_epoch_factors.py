"""D7 exact-source scopes: tested selected T2 rows are never full posterior gates."""
from __future__ import annotations
import hashlib,json
from fractions import Fraction as F
from pathlib import Path
from unittest.mock import patch
import pytest
from ffbbp.common import Refusal,NumericInconclusive
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.continuous_influence import ContinuousInfluenceGroupModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_d7_second_epoch_certificate import (
 selected_first_parents,selected_second_worlds,certified_second_epoch_factors,
 _full_transition_interval_at_source_W,_source_spatial_row)

R=Path(__file__).resolve().parents[1]
E=R/'evidence/e7_e3g_d7_research'
ORIGINAL=R/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'

def loaded(label):
    s=json.loads((E/f'D7_SCENARIO_{label}.json').read_text())
    m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile'])
    ep=tuple(SelectedGaussianEpoch.from_dict(v) for v in s['epochs'])
    return m,p,ep

@pytest.fixture(scope='module')
def baseline():return loaded('T2_EMPTY')


def test_declared_eight_first_parent_strata_are_deterministic(baseline):
    m,p,ep=baseline
    first=transition_row(m,None,2)
    chosen=selected_first_parents(first)
    assert len(chosen)==8
    assert [i for i,w in chosen]==[0,1,17,21,529,530,546,550]
    for i,w in chosen:
        row=transition_row(m,w,2)
        selected=selected_second_worlds(row)
        assert len(selected)==14
        assert len({(x[0][0],len(x[0][2]),any(len(c)>1 for c in x[0][3]))
                     for j,x,q in selected})==8


@pytest.mark.parametrize('label',[ 'T2_EMPTY','T2_SECOND_MARK','T2_SECOND_MARK_MISSING_A'])
def test_scoped_second_epoch_source_numeric_enclosures(label):
    m,p,e=loaded(label)
    r=certified_second_epoch_factors(m,p,e)
    assert r['representative_parent_strata']==8
    assert r['all_conditional_spatial_rows_for_these_parents']==640
    assert r['second_spatial_probability_entries']==2288
    assert r['selected_q2_T2_transition_weights_certified']==112
    assert r['selected_q2_T2_source_janossy_values_certified']==112
    assert r['two_live_entity_second_spatial_rows']>0
    assert float(F(r['max_second_spatial_row_L1_upper_exact']))<2e-16
    assert float(F(r['max_selected_transition_abs_error_at_emitted_W_exact']))<1e-16
    assert float(F(r['max_selected_second_epoch_janossy_abs_error_exact']))<1e-16
    assert r['complete_q2_T2_evidence_or_posterior_error_bound'] is False
    assert r['all_T2_1153156_source_transition_arcs_audited'] is False
    assert r['source_survivor_quantile_error_propagated_through_all_selected_arcs'] is False
    assert r['decision'].startswith('ABSTAIN')


def test_selected_ensemble_has_real_survival_and_interaction(baseline):
    m,p,e=baseline
    source=json.loads((E/'D7_SOURCE_T2_EMPTY.json').read_text())
    assert [r['first_live_count'] for r in source['representative_parent_selection']] == [0,1,2,2,0,1,2,2]
    assert sum(r['first_grouped'] for r in source['representative_parent_selection'])==2
    assert source['nonempty_parent_worlds']==6
    assert source['two_live_entity_second_spatial_rows']>250


def test_second_epoch_mark_and_scheduled_missing_are_distinct():
    m,p,orig=loaded('T2_EMPTY')
    _,_,mark=loaded('T2_SECOND_MARK')
    _,_,missing=loaded('T2_SECOND_MARK_MISSING_A')
    assert mark[1].status('A')=='ACTIVE' and mark[1].status('B')=='ACTIVE'
    assert len(mark[1].epoch.opportunities[1].marks)==1
    assert missing[1].status('A')=='SCHEDULED_MISSING'
    assert missing[1].status('B')=='ACTIVE'
    assert orig[1].status('A')=='ACTIVE'
    assert mark[1].epoch.opportunities[1].marks!=orig[1].epoch.opportunities[1].marks


def test_original_source_scenario_was_not_mutated():
    raw=json.loads(ORIGINAL.read_text())
    assert raw['quadrature_order']==1 and raw['research_claim']=='SOFT_ONLY'
    old=json.loads((E/'D7_FROZEN_PROTOCOL.json').read_text())
    assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest()==old['source_fixture_sha256']
    assert old['continuous_W_posterior_error_certified'] is False


def test_frozen_independent_reference_contains_all_selected_witnesses():
    for label in ('T2_EMPTY','T2_SECOND_MARK','T2_SECOND_MARK_MISSING_A'):
        r=json.loads((E/f'D7_INDEPENDENT_{label}.json').read_text())
        assert r['independent_mathematical_routine_did_not_import_source']
        assert r['all_transition_spatial_janossy_inside_exact_real_intervals']
        assert r['witnesses_checked']==24
        assert r['no_full_trajectory_integration_or_operational_truth'] is True


def test_source_wrong_conditional_spatial_row_is_refused(baseline):
    m,p,e=baseline
    method=ContinuousInfluenceGroupModel.spatial_kernel
    def wrong(self,old,ids,groups,field,weights,**kwargs):
        good=method(self,old,ids,groups,field,weights,**kwargs)
        if old is None or not good:return good
        return tuple((site,prob+(.0001 if j==0 else 0)) for j,(site,prob) in enumerate(good))
    with patch.object(ContinuousInfluenceGroupModel,'spatial_kernel',wrong):
        with pytest.raises((Refusal,NumericInconclusive)):
            certified_second_epoch_factors(m,p,e)


def test_source_wrong_selected_janossy_is_refused(baseline):
    m,p,e=baseline
    from ffbbp import e7_e3g_d4_two_epoch_reference as d4
    f=d4.selected_epoch_likelihood
    def wrong(*args,**kwargs):return f(*args,**kwargs)+0.001
    with patch.object(d4,'selected_epoch_likelihood',wrong):
        with pytest.raises(Refusal):certified_second_epoch_factors(m,p,e)


def test_refuses_wrong_work_and_source_scope(baseline):
    m,p,e=baseline
    with pytest.raises(Refusal):certified_second_epoch_factors(m,p,e,selected_arcs_per_parent=16)
    with pytest.raises(Refusal):certified_second_epoch_factors(m,p,e,max_parents=16)
    first=transition_row(m,None,2)
    for bad in ((first[1][0],first[2][0],),):
        with pytest.raises(Refusal):selected_first_parents(tuple((w,1.) for w in bad))
