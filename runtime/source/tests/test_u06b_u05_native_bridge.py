"""U06-B B016-source-law proposal parity and explicit native refusal suite."""
import math, pytest, sys
from dataclasses import replace
from ffbbp.common import Refusal, BudgetExceeded,digest
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity
from ffbbp.u05_joint import demo_model,JointEpoch,CountOpportunity,OperatorOpportunity,joint_likelihood
from ffbbp.u06b_u05_bridge import finite_b016_joint_proposal,normalized_proposal_from_logits
from ffbbp.u06b_native_adapters import environment_report,native_gpytorch_exact_regression,native_pyg_logits,_graph_spec


def epoch(t=0,*,count=1,reading=.4,hs='ACTIVE',cs='ACTIVE',os='ACTIVE'):
    h=ObservationOpportunity('A',f'raw-h{t}',hs,(1,) if hs=='ACTIVE' else (),
                             source_sha256=digest(['H',t]))
    c=CountOpportunity('C',f'raw-c{t}',cs,count if cs=='ACTIVE' else None,
                       .7 if cs=='ACTIVE' else 0.,digest(['C',t]))
    o=OperatorOpportunity('O',f'raw-o{t}',os,reading if os=='ACTIVE' else None,
                          .5 if os=='ACTIVE' else None,digest(['O',t]))
    return JointEpoch(PhysicalEpoch(t,float(t),(h,)),c,o)


def run(model=None,ep=None,**kw):
    return finite_b016_joint_proposal(model or demo_model(continuous=False,max_live=1,max_ever_born=1),
                                     ep or epoch(),**kw)


def test_native_environment_is_reported_not_self_qualified():
    x=environment_report()
    assert x['modules_available'].keys()=={'GPYTORCH','LINEAR_OPERATOR','PYG'}
    assert not x['real_native_parity_executed_by_preflight']
    assert not x['native_source_pin_accepted']


def test_finite_b016_transition_reference_integrates_exact_u05_law():
    m=demo_model(continuous=False,max_live=1,max_ever_born=1);e=epoch()
    candidates=list(m.group.transition_events(None))
    independent=math.fsum(p*joint_likelihood(m,world,e) for world,ev,p in candidates)
    x=run(m,e,particles=8000,seed=12)
    assert x['transition_support']==len(candidates)>2
    assert x['b016_prior_sum']==pytest.approx(1.,abs=1e-12)
    assert x['joint_exact_single_transition_evidence_binary64']==pytest.approx(independent,abs=1e-14)
    assert x['q_weighted_evidence_identity_binary64']==pytest.approx(independent,abs=1e-14)
    assert x['exact_expected_population']==pytest.approx(
        math.fsum(p*joint_likelihood(m,w,e)*len(w[2]) for w,ev,p in candidates)/independent,abs=1e-14)
    assert not x['full_U05_filter_replaced'] and not x['error_envelope_certified']


def test_uniform_vs_nonuniform_q_preserves_evidence_and_target():
    m=demo_model(continuous=False,max_live=1,max_ever_born=1)
    n=len(list(m.group.transition_events(None)))
    x=run(m,proposal_logits=[0]*n)
    y=run(m,proposal_logits=[(i%3-1)*4. for i in range(n)],particles=10000)
    assert x['joint_exact_single_transition_evidence_binary64']==pytest.approx(
        y['joint_exact_single_transition_evidence_binary64'],abs=1e-14)
    assert x['exact_field_marginals']==pytest.approx(y['exact_field_marginals'],abs=1e-14)
    assert x['exact_expected_population']==pytest.approx(y['exact_expected_population'],abs=1e-14)
    assert all(q>0 for q in y['proposal_q'])
    assert x['proposal_q']!=y['proposal_q']


@pytest.mark.parametrize('count,reading',[(0,-.5),(1,.4),(3,2.0)])
def test_c_o_likelihood_changes_target_but_not_proposal_algebra(count,reading):
    x=run(ep=epoch(count=count,reading=reading))
    assert x['q_weighted_evidence_identity_binary64']==pytest.approx(
        x['joint_exact_single_transition_evidence_binary64'],abs=1e-14)


def test_missing_c_o_have_exact_factor_one_without_extra_evidence():
    a=run(ep=epoch(cs='SCHEDULED_MISSING',os='UNAVAILABLE'))
    b=run(ep=epoch(cs='UNAVAILABLE',os='SCHEDULED_MISSING'))
    assert a['joint_exact_single_transition_evidence_binary64']==pytest.approx(
        b['joint_exact_single_transition_evidence_binary64'],abs=1e-15)


def test_sampling_replay_same_seed_is_exact_reproducible():
    a=run(seed=4,particles=800)
    b=run(seed=4,particles=800)
    assert a==b
    assert 0<a['finite_sample_ess']<=800


def test_full_birth_split_merge_model_still_normalized():
    m=demo_model(continuous=False,max_live=2,max_ever_born=2)
    x=run(m,particles=1000,max_terms=2000)
    assert x['transition_support']>10
    assert x['b016_prior_sum']==pytest.approx(1.,abs=2e-10)
    assert 0<=x['exact_expected_population']<=2
    assert len(x['exact_field_marginals'])==len(m.base.field_values)


def test_posterior_source_revision_changes_receipt_identity():
    m=demo_model(continuous=False,max_live=1,max_ever_born=1)
    a=run(m,epoch());base=epoch()
    revise=replace(base.c,revision=1,count=3,source_sha256=digest(['c','revised']))
    b=run(m,replace(base,c=revise))
    assert a['source_factor_digest']!=b['source_factor_digest']
    assert a['joint_exact_single_transition_evidence_binary64']!=b['joint_exact_single_transition_evidence_binary64']


@pytest.mark.parametrize('bad',[
    {'proposal_logits':[0,0]},
    {'proposal_logits':[float('inf')]*10},
    {'proposal_logits':[0.]*10,'uniform_floor':0.},
    {'proposal_logits':[0.]*10,'uniform_floor':1.},
    {'particles':0},
    {'particles':200001},
    {'seed':-1},
    {'max_terms':0}
])
def test_invalid_proposal_and_budgets_refused(bad):
    with pytest.raises(Refusal):run(**bad)


def test_continuous_B017_must_not_be_discretized_and_rebranded():
    m=demo_model(continuous=True,max_live=1,max_ever_born=1)
    with pytest.raises(Refusal,match='continuous'):run(m)


def test_native_gpytorch_absence_refuses_real_run_without_fallback():
    if environment_report()['modules_available']['GPYTORCH']:
        pytest.skip('This host now has GPyTorch: native parity requires separately locked worker campaign')
    with pytest.raises(Refusal,match='GPyTorch'):
        native_gpytorch_exact_regression(train_points=((0,0,0),(1,0,0),(2,1,0)),
           train_values=(.1,.8,-.1),query_points=((.5,.1,0),(1.5,.1,0)),
           noise_variances=(.05,.08,.1),time_lengthscale_seconds=.8,
           spatial_lengthscale_meters=1.1,kernel_variance=1.3)


def test_native_pyg_absence_refuses_real_graph_without_fallback():
    m=demo_model(continuous=False,max_live=1,max_ever_born=1)
    world=list(m.group.transition_events(None))[0][0]
    with pytest.raises(Refusal,match='research'):
        native_pyg_logits(m,[world])
    nodes,edges=_graph_spec(m,world)
    assert len(nodes)>=1 and edges
    if environment_report()['modules_available']['PYG']:
        pytest.skip('This host now has PyG: native parity requires separately locked worker campaign')
    with pytest.raises(Refusal,match='native PyG'):
        native_pyg_logits(m,[world],allow_untrained_research=True)


@pytest.mark.parametrize('logits,expected_len',[
    ((10000.,-10000.,-10000.),3),
    ((-1000.,-1000.),2),
    ((0.,0.,0.),3)
])
def test_proposal_support_floor_under_extreme_scores(logits,expected_len):
    q=normalized_proposal_from_logits(logits)
    assert len(q)==expected_len and all(v>0 for v in q)
    assert math.fsum(q)==pytest.approx(1.,abs=1e-14)


def test_unauthorized_training_role_is_rejected_before_native():
    with pytest.raises(Refusal,match='training'):
        native_gpytorch_exact_regression(train_points=((0,0,0),(1,0,0),(2,1,0)),
           train_values=(.1,.8,-.1),query_points=((.5,.1,0),),
           noise_variances=(.05,.08,.1),time_lengthscale_seconds=.8,
           spatial_lengthscale_meters=1.1,kernel_variance=1.3,data_role='EVALUATOR')


def test_conditional_transition_given_previous_world_preserves_joint_target():
    m=demo_model(continuous=False,max_live=1,max_ever_born=1)
    s=next(w for w,ev,p in m.group.transition_events(None) if w[2])
    e=epoch(1)
    out=run(m,e,previous=s,particles=3000,seed=19)
    ref=math.fsum(p*joint_likelihood(m,w,e) for w,ev,p in m.group.transition_events(s))
    assert out['joint_exact_single_transition_evidence_binary64']==pytest.approx(ref,abs=1e-14)
    assert out['b016_prior_sum']==pytest.approx(1.,abs=2e-10)


def test_empty_proposal_logits_are_refused_not_uncaught_error():
    with pytest.raises(Refusal):normalized_proposal_from_logits(())
