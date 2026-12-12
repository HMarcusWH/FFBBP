"""U05 new coupled G-H/C/O model, exact finite and continuous quadrature checks."""
from dataclasses import asdict,replace
import hashlib,math
import pytest
from scipy.integrate import quad
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity
from ffbbp.u05_joint import (CountOpportunity,OperatorOpportunity,JointEpoch,
   JointPopulationModel,demo_model,joint_likelihood,count_likelihood,operator_likelihood)
from ffbbp.u05_joint_smc import CoupledGroupFilter
from ffbbp_research_reference.u05_joint_reference import (discrete_full_history,continuous_quadrature)
from ffbbp.continuous_influence_smc import ContinuousTransitionSampler
from ffbbp.variable_group_smc import VariableGTransitionSampler


def event(t=0,*,hmarks=(1,),count=1,reading=.4,cs='ACTIVE',os='ACTIVE',
          hstatus='ACTIVE',revision=0):
    h=ObservationOpportunity('A',f'raw-H-{t}',hstatus,hmarks if hstatus=='ACTIVE' else (),
                             revision=revision,source_sha256=digest(['H',t,hmarks,revision]))
    c=CountOpportunity('C',f'raw-C-{t}',cs,count if cs=='ACTIVE' else None,
                       .7 if cs=='ACTIVE' else 0.,digest(['C',t,count,revision]),revision)
    o=OperatorOpportunity('O',f'raw-O-{t}',os,reading if os=='ACTIVE' else None,
                          .5 if os=='ACTIVE' else None,digest(['O',t,reading,revision]),revision)
    return JointEpoch(PhysicalEpoch(t,float(t),(h,)),c,o)


def engine(con, *,n=1800,seed=11,pop=1,boost=2.):
    return CoupledGroupFilter(demo_model(continuous=con,max_live=pop,max_ever_born=pop),
                              particles=n,seed=seed,event_boost=boost)


@pytest.mark.parametrize('continuous',[False,True])
def test_common_latent_one_transition_and_normalized_output(continuous):
    solver=engine(continuous,pop=2,n=500)
    x=solver.run([event(),event(1,hmarks=(0,),count=0,reading=-.25)])
    assert x['profile_distinct_from_R80'] and x['claim']=='PRIVATE_SOFT_ONLY'
    assert x['representation']==('CONTINUOUS_BETA_TWO_NONEXCLUSIVE_W' if continuous else 'CATEGORICAL_TWO_FIELD_RESPONSE')
    assert sum(x['filtered']['cardinality'].values())==pytest.approx(1.,abs=1e-10)
    assert sum(x['filtered']['field'].values())==pytest.approx(1.,abs=1e-10)
    assert sum(x['filtered']['group_events'].values())==pytest.approx(1.,abs=1e-10)
    assert all(0<=v['ess']<=solver.particles_n+1e-8 for v in x['trace'])
    assert len(x['smoothing']['rows'])==2 and x['smoothing']['rows'][0]['support_ancestors']>0
    assert not x['smoothing']['assurance']['exact_analytic_backward_kernel']
    assert not x['assurance']['certified_total_numerical_error']


@pytest.mark.parametrize('con',[False,True])
def test_h_sensor_assignment_A_B_same_full_joint_likelihood(con):
    m=demo_model(continuous=con,max_live=2,max_ever_born=2)
    sampler=(ContinuousTransitionSampler if con else VariableGTransitionSampler)(m.group,seed=83)
    for _ in range(24):
        world,_,_=sampler.sample(None)
        for marks in ((),(0,),(1,),(0,1),(1,1)):
            ep=event(hmarks=marks)
            assert joint_likelihood(m,world,ep,h_algorithm='A')==pytest.approx(
                joint_likelihood(m,world,ep,h_algorithm='B'),abs=1e-12)


def test_unconditional_C_is_normalized_over_ALL_integer_counts_and_O_over_R():
    m=demo_model(continuous=True,max_live=2,max_ever_born=2)
    world,_ev,_ratio=ContinuousTransitionSampler(m.group,seed=71).sample(None)
    e=event()
    lam=m.count_lambda(world,e.c.exposure)
    assert lam>0 and math.isfinite(lam)
    probs=[math.exp(-lam+i*math.log(lam)-math.lgamma(i+1)) for i in range(70)]
    assert sum(probs)==pytest.approx(1.,abs=5e-12)
    assert all(count_likelihood(m,world,replace(e.c,count=i))==pytest.approx(probs[i],abs=1e-14) for i in range(9))
    normal,err=quad(lambda x:operator_likelihood(m,world,replace(e.o,reading=x)),
                    -20,20,epsabs=1e-11)
    assert normal==pytest.approx(1.,abs=2e-11)
    assert err<1e-8


def test_shared_G_latent_changes_both_C_and_O_likelihoods():
    m=demo_model(continuous=True,max_live=2,max_ever_born=2)
    w1=(0,2,((0,0,(.3,.7)),(1,1,(.8,.4))),((0,),(1,)))
    w2=(0,2,((0,0,(.3,.7)),(1,1,(.8,.4))),((0,1),))
    c,o=event().c,event().o
    assert count_likelihood(m,w1,c)!=count_likelihood(m,w2,c)
    assert operator_likelihood(m,w1,o)!=operator_likelihood(m,w2,o)
    a=(0,1,((0,0,(.3,.7)),),((0,),))
    b=(0,1,((0,0,(.8,.9)),),((0,),))
    assert count_likelihood(m,a,c)!=count_likelihood(m,b,c)
    assert operator_likelihood(m,a,o)!=operator_likelihood(m,b,o)


@pytest.mark.parametrize('continuous',[False,True])
def test_inactive_C_O_is_mathematical_factor_one(continuous):
    m=demo_model(continuous=continuous,max_live=1,max_ever_born=1)
    ep=event(cs='SCHEDULED_MISSING',os='UNAVAILABLE')
    sampler=(ContinuousTransitionSampler if continuous else VariableGTransitionSampler)(m.group,seed=91)
    for _ in range(15):
        world,*_=sampler.sample(None)
        assert count_likelihood(m,world,ep.c)==1.
        assert operator_likelihood(m,world,ep.o)==1.


@pytest.mark.parametrize('continuous',[False,True])
def test_C_and_O_evidence_changes_one_joint_posterior(continuous):
    m=demo_model(continuous=continuous,max_live=1,max_ever_born=1)
    ep0=event(cs='SCHEDULED_MISSING',os='SCHEDULED_MISSING',hmarks=(),hstatus='INACTIVE')
    ep1=event(hmarks=(),hstatus='INACTIVE',count=3,reading=2.2)
    a=CoupledGroupFilter(m,particles=5000,seed=36).run([ep0])['filtered']
    b=CoupledGroupFilter(m,particles=5000,seed=36).run([ep1])['filtered']
    assert abs(a['mean_population']-b['mean_population'])>.1
    assert abs(a['field']['1']-b['field']['1'])>.01


@pytest.mark.parametrize('continuous',[False,True])
def test_two_ordinal_prior_genuine_merges_and_splits(continuous):
    m=demo_model(continuous=continuous,max_live=2,max_ever_born=2)
    solver=CoupledGroupFilter(m,particles=6000,seed=7,event_boost=3.)
    result=solver.run([event(),event(1,hmarks=(0,),count=0,reading=-.25)])
    ev=result['filtered']['group_events']
    assert ev['SPLIT']>0 and ev['MERGE']>0
    pair=result['filtered']['group_pairs'][0]
    assert pair['p_present_and_cogroup']<=pair['p_both_present']
    assert pair['p_cogroup_given_both']==pytest.approx(pair['p_present_and_cogroup']/pair['p_both_present'])
    if continuous:
        w=result['filtered']['continuous_W']
        assert w and all(0<v['p_overlap_given_present']<1 for v in w.values())


@pytest.mark.parametrize('seed',[13,17,29])
def test_two_epoch_B016_smc_and_ancestry_against_exhaustive_full_history(seed):
    m=demo_model(continuous=False,max_live=2,max_ever_born=2)
    eps=(event(),event(1,hmarks=(0,),count=0,reading=-.25))
    ref=discrete_full_history(m,eps)
    out=CoupledGroupFilter(m,particles=4500,seed=seed,event_boost=2.).run(eps)
    assert ref['history_paths']>500 and ref['history_paths']<20000
    assert abs(ref['log_evidence']-out['log_evidence_estimate'])<.13
    for t in range(2):
        sm=out['smoothing']['rows'][t]
        exact=ref['smoothed'][t]
        for card in ('0','1','2'):
            assert abs(sm['cardinality'][card]-exact['cardinality'].get(card,0.))<.09
        assert abs(sm['mean_population']-exact['expected_population'])<.16
        for event_name in ('STAY','MERGE','SPLIT'):
            assert abs(sm['group_events'][event_name]-exact['group_events'].get(event_name,0.))<.08
        if t==0:assert abs(sm['group_pairs'][0]['p_present_and_cogroup']-exact['co_group_and_present'])<.07


@pytest.mark.parametrize('seed',[19,23])
def test_two_epoch_B017_smc_and_ancestry_against_independent_markov_beta_quadrature(seed):
    m=demo_model(continuous=True,max_live=1,max_ever_born=1)
    eps=(event(),event(1,hmarks=(0,),count=0,reading=-.25))
    ref=continuous_quadrature(m,eps,order=9)
    ref_hi=continuous_quadrature(m,eps,order=12)
    assert abs(ref_hi['log_evidence']-ref['log_evidence'])<2e-7
    out=CoupledGroupFilter(m,particles=6000,seed=seed,event_boost=2.).run(eps)
    assert abs(out['log_evidence_estimate']-ref['log_evidence'])<.11
    for t in range(2):
        sm=out['smoothing']['rows'][t]
        exact=ref['smoothed'][t]
        assert abs(sm['cardinality']['1']-exact['p_present'])<.075
        if sm['continuous_W'].get('0'):
            for j in (0,1):
                assert abs(sm['continuous_W']['0']['mean_given_present'][j]-exact['continuous_W']['mean_given_present'][j])<.075


def test_B017_quadrature_refuses_two_ordinals_but_continuous_SMC_keeps_them():
    m=demo_model(continuous=True,max_live=2,max_ever_born=2)
    with pytest.raises(Refusal,match='one-ordinal'):
        continuous_quadrature(m,[event()])
    r=CoupledGroupFilter(m,particles=1000,seed=42).run([event()])
    assert r['filtered']['cardinality']['2']>0


def test_correction_C_equal_to_clean_replay_and_ancestry_updated():
    s=engine(True,pop=2,n=300,seed=19)
    e0,e1=event(),event(1)
    s.run([e0,e1]);old=s.result()
    revised=replace(e0.c,count=2,revision=1,source_sha256=digest('correct-C'))
    assert s.correct('C','raw-C-0',revised)
    manual=engine(True,pop=2,n=300,seed=19)
    manual.run([replace(e0,c=revised),e1])
    assert s.posterior_samples()==manual.posterior_samples()
    assert s.smoothing()==manual.smoothing()
    assert s.log_evidence==manual.log_evidence
    assert old['input_digest']!=s.result()['input_digest']
    assert not s.correct('C','raw-C-0',revised)


def test_correction_O_and_H_sources_replay_without_forging_a_second_epoch():
    s=engine(False,pop=1,n=400,seed=51);eps=[event(),event(1)]
    s.run(eps)
    new_o=replace(eps[0].o,revision=2,reading=-.5,source_sha256=digest('new-O'))
    assert s.correct('O','raw-O-0',new_o)
    new_h=replace(eps[1].h.opportunities[0],revision=1,marks=(0,),source_sha256=digest('new-H'))
    assert s.correct('A','raw-H-1',new_h)
    manual=engine(False,pop=1,n=400,seed=51)
    new_e1=replace(eps[1],h=PhysicalEpoch(1,1.,(new_h,)))
    manual.run([replace(eps[0],o=new_o),new_e1])
    assert manual.posterior_samples()==s.posterior_samples()


@pytest.mark.parametrize('continuous',[False,True])
def test_source_edits_are_not_silent_and_failed_update_is_transactional(continuous):
    s=engine(continuous,n=150,pop=1); e=event()
    s.update(e);old=s.result();rng=s.sampler.rng.getstate()
    changed=replace(e.c,revision=1,count=2,source_sha256=digest('c-rev'))
    with pytest.raises(Refusal,match='correct'):
        s.update(replace(e,c=changed))
    assert s.sampler.rng.getstate()==rng
    assert not s.correct('C','raw-C-0',e.c)  # same committed factor is idempotent
    with pytest.raises(Refusal,match='stale'):
        s.correct('C','raw-C-0',replace(changed,revision=0))
    with pytest.raises(Refusal,match='role'):
        s.correct('C','raw-C-0',replace(e.o,source_id='C',event_id='raw-C-0',revision=1))
    bad=replace(changed,count=8,exposure=0.)  # impossible under Poisson law
    with pytest.raises(NumericInconclusive):
        s.correct('C','raw-C-0',bad)
    assert s.result()['posterior_sample_digest']==old['posterior_sample_digest']
    assert s.sampler.rng.getstate()==rng


def test_duplicate_raw_origin_H_C_O_refused_at_admission():
    e=event()
    same='same-raw-image'
    h=replace(e.h.opportunities[0],raw_evidence_id=same)
    c=replace(e.c,raw_evidence_id=same)
    with pytest.raises(Refusal,match='shared raw-origin'):
        JointEpoch(PhysicalEpoch(0,0.,(h,)),c,e.o)
    s=engine(False,n=100,pop=1)
    e0=replace(e,c=replace(e.c,raw_evidence_id='cross-epoch'))
    s.update(e0)
    later=replace(event(1),o=replace(event(1).o,raw_evidence_id='cross-epoch'))
    with pytest.raises(Refusal,match='duplicate raw origin'):
        s.update(later)


def test_refuses_clocks_bad_status_wrong_measures_and_unadmitted_data():
    e=event()
    with pytest.raises(Refusal):replace(e.c,reference_measure='R80_COUNT')
    with pytest.raises(Refusal):replace(e.o,reference_measure='R80_O')
    with pytest.raises(Refusal):replace(e.c,status='UNKNOWN')
    with pytest.raises(Refusal):replace(e.o,status='UNKNOWN')
    with pytest.raises(Refusal):replace(e.c,clock_uncertainty=.1)
    with pytest.raises(Refusal):replace(e.o,clock_uncertainty=.1)
    with pytest.raises(Refusal):replace(e.c,exposure=-1.)
    with pytest.raises(Refusal):replace(e.c,count=9)
    with pytest.raises(Refusal):replace(e.c,count=True)
    with pytest.raises(Refusal):replace(e.o,variance=0.)
    with pytest.raises(Refusal):replace(e.o,reading=float('nan'))
    with pytest.raises(Refusal):replace(e.c,status='SCHEDULED_MISSING',count=2)
    with pytest.raises(Refusal):replace(e.o,status='UNAVAILABLE',reading=.5)
    with pytest.raises(Refusal):replace(e.c,source_sha256='0'*64)
    with pytest.raises(Refusal):replace(e.o,source_sha256='bogus')


def test_wrong_model_and_duplicate_H_CO_source_ID_refused():
    e=event();m=demo_model()
    with pytest.raises(Refusal,match='model source'):
        CoupledGroupFilter(replace(m,count_source='X'),particles=100).update(e)
    with pytest.raises(Refusal):replace(m,group={'r80':'not-B017'})
    with pytest.raises(Refusal):replace(m,count_source='A')
    with pytest.raises(Refusal):replace(m,count_source='O')
    with pytest.raises(Refusal):JointEpoch(e.h,replace(e.c,source_id='A'),e.o)


def test_coupled_filter_is_reproducible_without_changing_parent_laws():
    m=demo_model(continuous=True,max_live=2,max_ever_born=2)
    md=m.group.model_digest;ep=event()
    a=CoupledGroupFilter(m,particles=800,seed=737).run([ep]);b=CoupledGroupFilter(m,particles=800,seed=737).run([ep])
    assert a['posterior_sample_digest']==b['posterior_sample_digest']
    assert m.group.model_digest==md
    assert a['assurance']['R8_posterior_owner_integration'] is False


def test_budget_limits_fail_closed():
    m=demo_model()
    with pytest.raises(Refusal):CoupledGroupFilter(m,particles=1)
    with pytest.raises(Refusal):CoupledGroupFilter(m,particles=12001)
    with pytest.raises(Refusal):CoupledGroupFilter(m,max_epochs=5)
    with pytest.raises(Refusal):CoupledGroupFilter(m,overlap_threshold=1.)
    with pytest.raises(Refusal):CoupledGroupFilter(m,seed=-1)
    with pytest.raises(Refusal):CoupledGroupFilter(m,event_boost=0.)
    s=CoupledGroupFilter(m,particles=100,max_epochs=1)
    s.update(event())
    with pytest.raises(BudgetExceeded,match='horizon'):
        s.update(event(1))
    with pytest.raises(Refusal,match='unordered'):
        CoupledGroupFilter(m,particles=100).update(event(1))


def test_refusal_not_confused_with_success_when_all_particles_zero():
    m=demo_model(continuous=True,max_live=1,max_ever_born=1)
    s=CoupledGroupFilter(m,particles=100,seed=7)
    e=event()
    zero=replace(e,c=replace(e.c,count=1,exposure=0.))
    before=s.sampler.rng.getstate()
    with pytest.raises(NumericInconclusive,match='zero particle'):
        s.update(zero)
    assert s.sampler.rng.getstate()==before and s.layers==[] and s.epochs==[]


def test_smoother_conditional_on_later_evidence_changes_past_marginal():
    m=demo_model(continuous=False,max_live=1,max_ever_born=1)
    e0,e1=event(),event(1,hmarks=(0,),count=0,reading=-.25)
    first=CoupledGroupFilter(m,particles=5000,seed=83,event_boost=2.).run([e0])
    full=CoupledGroupFilter(m,particles=5000,seed=83,event_boost=2.).run([e0,e1])
    a=first['filtered']['cardinality']['1'];b=full['smoothing']['rows'][0]['cardinality']['1']
    assert abs(a-b)>.001
    assert full['smoothing']['rows'][0]['support_ancestors']<=5000


def test_source_factor_identity_and_declared_no_R8_equivalence():
    a=event();b=event(1)
    assert a.factor_digest!=b.factor_digest
    m=demo_model()
    assert 'B017' in m.model_id
    assert m.count_source not in m.group.sensor_map
    assert m.operator_source not in m.group.sensor_map
    assert m.model_digest==digest(asdict(m))


def test_one_entity_discrete_reference_and_one_epoch_B017_quadrature():
    for continuous in (False,True):
        m=demo_model(continuous=continuous,max_live=1,max_ever_born=1)
        ep=event()
        if continuous:
            ref=continuous_quadrature(m,[ep],order=10)
            exact=ref['smoothed'][0]['p_present']
        else:
            ref=discrete_full_history(m,[ep]);exact=ref['smoothed'][0]['cardinality'].get('1',0.)
        output=CoupledGroupFilter(m,particles=7000,seed=42,event_boost=1.).run([ep])
        assert abs(output['log_evidence_estimate']-ref['log_evidence'])<.09
        assert abs(output['filtered']['cardinality']['1']-exact)<.05
