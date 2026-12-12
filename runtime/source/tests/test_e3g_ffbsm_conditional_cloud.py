"""Bounded exact-transition FFBSm on the retained E3/G particle clouds."""
import json,math,random,subprocess,sys
from pathlib import Path
from dataclasses import replace
import pytest
from ffbbp.common import BudgetExceeded,Refusal,NumericInconclusive
from ffbbp.gaussian_group_bridge_marginal_smoothing import (
    GaussianGroupBridgeMarginalSmoother,conditional_ffbsi_hoeffding_radius)
from ffbbp.gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from ffbbp.common import digest
from scripts.verify_e3g_three_multiaxis import model_for_case
from scripts.verify_e3_g_bridge import world_step,gen_epoch


def _scene(index=0,steps=2):
    model=model_for_case(index,20261013)
    rng=random.Random(30000+index)
    previous=None;episodes=[]
    for t in range(steps):
        previous,event=world_step(model,previous,rng)
        episodes.append(gen_epoch(model,previous,rng,index,t))
    return model,tuple(episodes)


def _filter(index=0,steps=2,particles=18):
    model,epochs=_scene(index,steps)
    m=GaussianGroupBridgeMarginalSmoother(model,particles=particles,seed=918)
    m.run(epochs)
    return m


def test_terminal_marginal_is_exactly_forward_cloud():
    s=_filter()
    r=s.smooth_marginal(max_backward_terms=324,return_weights=True)
    assert r['smoothed_cloud_weights'][-1]==r['forward_cloud_weights'][-1]
    assert r['diagnostics']['per_epoch'][-1]['filter_to_smoother_cloud_TV']==0
    assert r['assurance']['global_posterior_error_certificate'] is False
    for rec in r['smoothed_epochs']:
        assert abs(sum(rec['cardinality_posterior'].values())-1)<1e-10
        assert abs(sum(rec['field_posterior'].values())-1)<1e-10
        assert abs(sum(rec['event_posterior'].values())-1)<1e-10


def test_all_cloud_masses_are_normalized_and_positive():
    s=_filter(index=2,steps=3,particles=15)
    r=s.smooth_marginal(max_backward_terms=500,return_weights=True)
    assert len(r['smoothed_epochs'])==3
    for row in r['smoothed_cloud_weights']:
        assert min(row)>=0
        assert math.isclose(math.fsum(row),1,rel_tol=0,abs_tol=1e-12)
    assert r['diagnostics']['planned_pair_slots']==450


def test_zero_and_oversized_work_budgets_refuse_without_state_mutation():
    s=_filter()
    before=(s.log_evidence,list(s.particles),list(s.trace))
    for kwargs in ({'max_backward_terms':0}, {'max_backward_terms':323},
                   {'max_spatial_assignments':0}):
        with pytest.raises((Refusal,BudgetExceeded)):s.smooth_marginal(**kwargs)
    assert before==(s.log_evidence,list(s.particles),list(s.trace))
    assert s.smooth_marginal(max_backward_terms=324)['status'].endswith('CLOUD_MARGINALS')


def test_observation_change_alters_previous_smoothed_beliefs():
    model,epochs=_scene(3,2)
    s=GaussianGroupBridgeMarginalSmoother(model,particles=26,seed=810)
    s.run(epochs)
    original=s.smooth_marginal(max_backward_terms=676)
    ep=epochs[1];opp=ep.opportunities[0]
    replacement=replace(opp,marks=((1.7,),),revision=opp.revision+1,
                        source_sha256=opp.source_sha256)
    assert s.correct(opp.event_id,replacement)
    altered=s.smooth_marginal(max_backward_terms=676)
    assert original['source_digest']!=altered['source_digest']
    assert original['smoothed_epochs'][0]!=altered['smoothed_epochs'][0]


def test_hoeffding_radius_math_and_refusals():
    a=conditional_ffbsi_hoeffding_radius(100,15)
    b=conditional_ffbsi_hoeffding_radius(400,15)
    assert a==2*b
    with pytest.raises(Refusal):conditional_ffbsi_hoeffding_radius(0,15)
    with pytest.raises(Refusal):conditional_ffbsi_hoeffding_radius(100,0)
    with pytest.raises(Refusal):conditional_ffbsi_hoeffding_radius(100,15,delta=1.)


def test_ffbsm_agrees_with_large_monte_carlo_on_same_cloud():
    s=_filter(index=4,particles=14)
    marg=s.smooth_marginal(max_backward_terms=196)
    draws=s.smooth(paths=500,seed=883,max_backward_terms=7000)
    for t in range(2):
        sm=marg['smoothed_epochs'][t];mc=draws['smoothed_epochs'][t]
        assert max(abs(sm['cardinality_posterior'][k]-mc['cardinality_posterior'][k]) for k in sm['cardinality_posterior'])<.13
        assert max(abs(sm['field_posterior'][k]-mc['field_posterior'][k]) for k in sm['field_posterior'])<.13
    assert marg['assurance']['Monte_Carlo_backward_path_draw_noise'] is False


def test_source_and_wheel_cli_flag_returns_marginal_posterior(tmp_path):
    model,epochs=_scene(0)
    mp=tmp_path/'m.json';ep=tmp_path/'e.json';out=tmp_path/'o.json'
    mp.write_text(json.dumps(model.to_dict()));ep.write_text(json.dumps([e.to_dict() for e in epochs]))
    root=Path(__file__).resolve().parents[1]
    cmd=[sys.executable,'-m','ffbbp','e3-g-joint-history','--model',str(mp),
         '--epochs-json',str(ep),'--particles','12','--path-draws','7',
         '--max-backward-terms','200','--ffbsm-marginals','--max-ffbsm-terms','144','--out',str(out)]
    p=subprocess.run(cmd,cwd=root,capture_output=True,text=True,timeout=50)
    assert p.returncode==0,p.stderr
    q=json.loads(out.read_text())
    assert q['marginal_smoothing']['status']=='E3_G_GAUSSIAN_FFBSM_CLOUD_MARGINALS'
    assert q['marginal_smoothing']['assurance']['true_continuous_model_posterior_exact'] is False


def test_invalid_posterior_density_detected_on_positive_child():
    s=_filter(index=5,particles=9)
    def impossible(o,n,e,*,max_spatial_assignments=200000):return 0.
    # test through an intentionally invalid proxy model without modifying real state
    import types
    proxy=types.SimpleNamespace(transition_density=impossible)
    s.model=proxy
    with pytest.raises(NumericInconclusive,match='zero represented predecessor'):
        s.smooth_marginal(max_backward_terms=81)


def test_three_epoch_brute_index_path_distribution_matches_ffbsm():
    """Independent path-list product over cloud indices, not the FFBSm recursion."""
    import itertools
    s=_filter(index=1,steps=3,particles=7)
    result=s.smooth_marginal(max_backward_terms=100,return_weights=True)
    clouds=s.clouds
    forward=[[p.weight for p in cl] for cl in clouds]
    # Enumerate every finite-cloud index trajectory and explicitly calculate its
    # reversed-joint probability; validate all three marginal distributions.
    transitions=[]
    for t in range(2):
        K=[[s.model.transition_density(pa.state,ch.state,ch.event)
            for ch in clouds[t+1]] for pa in clouds[t]]
        den=[sum(forward[t][i]*K[i][j] for i in range(7)) for j in range(7)]
        transitions.append((K,den))
    brute=[[0.]*7 for _ in range(3)]
    for indices in itertools.product(range(7),repeat=3):
        weight=forward[2][indices[2]]
        for t in range(2):
            ki=transitions[t][0][indices[t]][indices[t+1]]
            dj=transitions[t][1][indices[t+1]]
            weight*=forward[t][indices[t]]*ki/dj if dj>0 else 0.
        for t,i in enumerate(indices):brute[t][i]+=weight
    for t in range(3):
        assert sum(brute[t])==pytest.approx(1,abs=1e-12)
        assert max(abs(brute[t][i]-result['smoothed_cloud_weights'][t][i]) for i in range(7))<1e-12


def test_single_epoch_marginal_identity():
    model,epochs=_scene(7,1)
    s=GaussianGroupBridgeMarginalSmoother(model,particles=14,seed=718)
    s.run(epochs)
    out=s.smooth_marginal(max_backward_terms=1,return_weights=True)
    assert out['smoothed_cloud_weights']==out['forward_cloud_weights']
    assert out['diagnostics']['planned_pair_slots']==0
    assert out['diagnostics']['min_backward_conditional_ess'] is None
