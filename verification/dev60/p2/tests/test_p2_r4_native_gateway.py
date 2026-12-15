"""Bounded reference gateway tests. These are not scientific validation trials."""
from __future__ import annotations
import copy, json
from dataclasses import replace
from fractions import Fraction as Q
from pathlib import Path
from unittest.mock import patch
import pytest
from ffbbp.p2_r4_finite_h_gateway import (
    PROFILE, P2_R3_PROFILE, CLAIM_CEILING, SOURCE_ROLE, ScopeRefusal,
    registered_reference_profiles, solve_reference,
)
from ffbbp.p2_r3_h_two_epoch_reference import two_epoch_reference
from ffbbp_r4.fixtures import build_world, sample_episodes
from ffbbp_r4.model import ModelError, Opportunity


@pytest.mark.parametrize('episode_name',list(sample_episodes()))
def test_reference_dispatch_preserves_full_joint_and_original_marginal(episode_name):
    epochs=sample_episodes()[episode_name]
    r=solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=build_world(),epochs=epochs)
    assert r['profile_id']==PROFILE
    assert r['claim_ceiling']==CLAIM_CEILING
    assert r['no_cross_law_inference'] is True
    assert r['source_bytes_or_real_world_rights_verified'] is False
    assert r['full_pmbm_closure_claimed'] is False
    assert r['hard_identity_authorized'] is False
    assert r['joint_full_history'] is None
    assert sum(r['physical_path_posterior'].values(),Q(0))==1
    assert all(sum(post.values(),Q(0))==1 for post in r['joint_epoch_posteriors'])


@pytest.mark.parametrize('name',list(sample_episodes()))
def test_sensor_and_epoch_permutation_invariance_with_fixed_physical_times(name):
    w=build_world(); es=sample_episodes()[name]
    swapped=tuple(tuple(reversed(e)) for e in es)
    a=solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=w,epochs=es)
    b=solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=w,epochs=swapped)
    assert a['physical_path_posterior']==b['physical_path_posterior']
    assert a['smoothed_state_posteriors']==b['smoothed_state_posteriors']
    assert a['evidence_polynomial']==b['evidence_polynomial']
    assert a['joint_epoch_posteriors']==b['joint_epoch_posteriors']


def test_minimal_full_history_exact_and_normalized():
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    es=((Opportunity('s1','observed',('x',)),),(Opportunity('s1','scheduled_missing'),))
    r=solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=w,epochs=es,
                      include_full_joint_history=True,max_full_atoms=1_000)
    joint=r['joint_full_history']
    assert joint and sum(joint.values(),Q(0))==1
    for path in r['physical_path_posterior']:
        assert sum(v for (h,origin),v in joint.items() if h==path)==r['physical_path_posterior'][path]


def test_full_history_budget_exhaustion_refuses_partial():
    w=build_world(labels=('A',),sensors=('s1',),fields=('quiet',),nuisances=('low',))
    es=((Opportunity('s1','observed',('x',)),),(Opportunity('s1','observed',('x',)),))
    with pytest.raises(ModelError,match='JOINT_HISTORY_BUDGET_EXCEEDED'):
        solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=w,epochs=es,
                        include_full_joint_history=True,max_full_atoms=1)


@pytest.mark.parametrize('bad',('REAL','ACTUAL','EXTERNAL','SYNTHETIC','DERIVED',''))
def test_real_or_unknown_source_role_fails_closed(bad):
    with pytest.raises(ScopeRefusal,match='IN_MEMORY_SYNTHETIC'):
        solve_reference(profile_id=PROFILE,source_role=bad,world=build_world(),epochs=sample_episodes()['empty'])


@pytest.mark.parametrize('bad',('P2_R4','P2_R3','PMBM','P1_PRODUCT_ADMITTED','',None))
def test_unknown_model_fails_closed(bad):
    with pytest.raises(ScopeRefusal):
        solve_reference(profile_id=bad,source_role=SOURCE_ROLE,world=build_world(),epochs=sample_episodes()['empty'])


def test_cross_law_mixed_parameters_fail_closed():
    case=json.loads((Path(__file__).resolve().parents[1]/'release/P2_R3_H_FROZEN_CASES.json').read_text())['cases'][0]['case']
    with pytest.raises(ScopeRefusal):
        solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=build_world(),epochs=sample_episodes()['empty'],case=case)
    with pytest.raises(ScopeRefusal):
        solve_reference(profile_id=P2_R3_PROFILE,source_role='SYNTHETIC',case=case,
                        world=build_world(),epochs=sample_episodes()['empty'])


def test_original_continuous_gaussian_reference_unmodified_and_dispatchable():
    case=json.loads((Path(__file__).resolve().parents[1]/'release/P2_R3_H_FROZEN_CASES.json').read_text())['cases'][0]['case']
    original=two_epoch_reference(case)
    routed=solve_reference(profile_id=P2_R3_PROFILE,source_role='SYNTHETIC',case=case)
    assert routed['reference']==original
    assert routed['cross_law_inference'] is False
    assert routed['profile_id'] != PROFILE


@pytest.mark.parametrize('max_atoms',[0,-1,2.1,True,20001])
def test_budget_contract_refuses_invalid_values(max_atoms):
    with pytest.raises(ScopeRefusal):
        solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=build_world(),epochs=sample_episodes()['empty'],max_full_atoms=max_atoms)


def test_profile_registration_is_separate_and_synthetic_only():
    cards=registered_reference_profiles()
    assert set(cards)=={PROFILE,P2_R3_PROFILE}
    assert cards[PROFILE]['target_count_cap']==2
    assert cards[P2_R3_PROFILE]['shared_bias_across_epochs'] is True
    assert all(v['real_source_admitted'] is False and v['may_mix_likelihoods_with_other_profile'] is False for v in cards.values())
    assert cards[PROFILE]['posterior_target'] != cards[P2_R3_PROFILE]['posterior_target']


def test_floating_point_probability_refused_in_exact_rational_reference():
    w=build_world()
    pri=dict(w.field_prior);pri['quiet']=.5
    with pytest.raises(ModelError,match='Probability must be exact rational'):
        solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=replace(w,field_prior=pri),epochs=sample_episodes()['empty'])


def test_independent_reference_disagreement_is_not_hidden():
    from ffbbp import p2_r4_finite_h_gateway as gate
    old=gate.solve_b
    def bad(world, epochs):
        data=old(world,epochs)
        data['evidence_poly'] += Q(1,17)
        return data
    with patch.object(gate,'solve_b',bad):
        with pytest.raises(ScopeRefusal,match='INDEPENDENT_REFERENCE_DISAGREEMENT_EVIDENCE_POLY'):
            solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=build_world(),epochs=sample_episodes()['empty'])


def test_origin_parity_mismatch_refused():
    from ffbbp import p2_r4_finite_h_gateway as gate
    orig=gate.epoch_joint_posterior_b
    def bad(world,epochs):
        data=list(orig(world,epochs));data[0]=dict(data[0]); data[0].clear()
        return tuple(data)
    with patch.object(gate,'epoch_joint_posterior_b',bad):
        with pytest.raises(ScopeRefusal,match='JOINT_ORIGIN_DISAGREEMENT'):
            solve_reference(profile_id=PROFILE,source_role=SOURCE_ROLE,world=build_world(),epochs=sample_episodes()['empty'])
