"""B017 dynamic continuous overlapping influence posterior regression tests."""
from dataclasses import replace,asdict
from collections import Counter
from itertools import product
import math,random,json
from pathlib import Path
import pytest
from scipy.special import betainc

from ffbbp.common import Refusal,BudgetExceeded,digest
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity,SensorLaw
from ffbbp.continuous_influence import (demo_model,ContinuousInfluenceGroupModel,
    epoch_likelihood,_beta_logpdf)
from ffbbp.continuous_influence_smc import (ContinuousTransitionSampler,
    ContinuousInfluenceParticleFilter)
from ffbbp.continuous_influence_reference import quadrature_reference,_beta_rule


def epoch(t,marks=(),status='ACTIVE',revision=0):
    op=ObservationOpportunity('A',f'b017-{t}',status,tuple(marks),revision=revision,
              source_sha256=digest(['b017',t,marks,revision]))
    return PhysicalEpoch(t,float(t),(op,))

def one():return demo_model(max_live=1,max_ever_born=1)

def two():return demo_model(max_live=2,max_ever_born=2)


def test_strict_model_schema_and_roundtrip():
    m=one();assert ContinuousInfluenceGroupModel.from_dict(asdict(m))==m
    d=asdict(m);d['unapproved']=1
    with pytest.raises(Refusal):ContinuousInfluenceGroupModel.from_dict(d)
    with pytest.raises(Refusal):replace(m,beta_initial=((0.,1.),(1.,1.)))
    with pytest.raises(Refusal):replace(m,persistence=(float('nan'),2.))
    base=replace(m.base,influence_initial=(.4,.6))
    with pytest.raises(Refusal):replace(m,base=base)


def test_continuous_weights_are_two_nonexclusive_interior_real_numbers():
    m=two();s=ContinuousTransitionSampler(m,12)
    seen=[]
    for _ in range(150):
        w,e,ratio=s.sample(None)
        m.validate_world(w)
        seen.extend(ww for _,_,ww in w[2])
    assert seen and all(0<w0<1 and 0<w1<1 for w0,w1 in seen)
    assert any(w0+w1>1 for w0,w1 in seen) # not an exclusive group/simplex
    assert len(set(seen))>40 # not a finite categorical mode


def test_invalid_zero_nan_and_overfull_population_refused():
    m=one()
    for w in ((0.,.5),(.5,1.),(.5,float('nan')),(1.2,.3)):
        with pytest.raises(Refusal):m.validate_world((0,1,((0,0,w),),((0,),)))
    with pytest.raises(Refusal):m.validate_world((0,2,((0,0,(.5,.5)),(1,1,(.2,.2))),((0,),(1,))))


def test_beta_prior_and_persistent_beta_kernel_exact_moments():
    m=one()
    for j,(a,b) in enumerate(m.beta_initial):
        nodes=_beta_rule(a,b,14)
        assert sum(p for _,p in nodes)==pytest.approx(1.,abs=1e-14)
        assert sum(x*p for x,p in nodes)==pytest.approx(a/(a+b),abs=1e-13)
        assert sum(p for x,p in nodes if x>.5)==pytest.approx(1-betainc(a,b,.5),abs=.045)
    old=(0,1,((0,0,(.85,.15)),),((0,),))
    shapes=m.influence_shapes(old,0)
    assert shapes[0][0]==pytest.approx(m.beta_initial[0][0]+.85*m.persistence[0])
    assert shapes[1][1]==pytest.approx(m.beta_initial[1][1]+.85*m.persistence[1])
    for j,(a,b) in enumerate(shapes):
        assert sum(x*p for x,p in _beta_rule(a,b,10))==pytest.approx(a/(a+b),abs=1e-12)
    assert m.influence_shapes(None,0)==m.beta_initial
    assert m.influence_shapes(old,1)==m.beta_initial


def test_continuous_transition_density_has_normalized_initial_mass():
    m=one();total=0.;order=9
    for field,pf in enumerate(m.base.field_initial):
        world0=(field,0,(),())
        total+=m.transition_density(None,world0,'STAY')
        for (w0,p0) in _beta_rule(*m.beta_initial[0],order):
            for (w1,p1) in _beta_rule(*m.beta_initial[1],order):
                w=(w0,w1)
                density_norm=math.exp(_beta_logpdf(w0,*m.beta_initial[0])+
                                      _beta_logpdf(w1,*m.beta_initial[1]))
                for site in range(m.base.site_count):
                    state=(field,1,((0,site,w),),((0,),))
                    density=m.transition_density(None,state,'STAY')
                    total+=p0*p1*density/density_norm
    assert total==pytest.approx(1.,abs=1e-12)


def test_Gibbs_spatial_pair_interaction_analytic_odds():
    m=two();old=None;ids=(0,1);w=((.2,.9),(.9,.6));groups=((0,1),)
    row=dict(m.spatial_kernel(old,ids,groups,field=0,weights=w))
    odds=row[(0,0)]*row[(1,1)]/(row[(0,1)]*row[(1,0)])
    assert odds==pytest.approx(math.exp(2*m.base.group_motion_coupling),rel=1e-12)
    alt=dict(m.spatial_kernel(old,ids,((0,),(1,)),field=0,weights=w))
    odds2=alt[(0,0)]*alt[(1,1)]/(alt[(0,1)]*alt[(1,0)])
    assert odds2==pytest.approx(math.exp(2*m.base.nongroup_motion_coupling),rel=1e-12)


def test_SMC_transition_sampling_tracks_integrated_categorical_law():
    m=one();sampler=ContinuousTransitionSampler(m,seed=12345)
    result=Counter()
    n=5500
    for _ in range(n):
        world,event,logp=sampler.sample(None)
        result[(len(world[2]),world[0])]+=1
        assert event=='STAY' and logp==pytest.approx(0.,abs=1e-15)
    lam=m.base.birth_rate
    for f,pf in enumerate(m.base.field_initial):
        assert result[(0,f)]/n==pytest.approx(pf/(1+lam),abs=.025)
        assert result[(1,f)]/n==pytest.approx(pf*lam/(1+lam),abs=.025)


def test_A_B_independent_likelihoods_match_many_real_weights():
    m=two();sampler=ContinuousTransitionSampler(m,201)
    for k in range(60):
        state,event,correction=sampler.sample(None)
        for obs in ((),(1,),(0,1),(0,0,1),(1,1)):
            ep=epoch(0,obs)
            assert epoch_likelihood(m,state,ep,'A')==pytest.approx(epoch_likelihood(m,state,ep,'B'),abs=2e-14)
    state,event,_=sampler.sample(None)
    assert epoch_likelihood(m,state,epoch(0,(),'INACTIVE'))==1.
    with pytest.raises(Refusal):epoch_likelihood(m,state,epoch(0,(),'UNKNOWN'))


def test_one_epoch_reference_quadrature_order_convergence():
    m=one()
    for ep in (epoch(0,()),epoch(0,(1,)),epoch(0,(0,1))):
        a=quadrature_reference(m,(ep,),order=6)
        b=quadrature_reference(m,(ep,),order=13)
        assert a['log_evidence']==pytest.approx(b['log_evidence'],abs=1e-10)
        assert a['p_present']==pytest.approx(b['p_present'],abs=1e-10)
        assert a['influence_posterior_given_present']['mean_given_present']==pytest.approx(
            b['influence_posterior_given_present']['mean_given_present'],abs=1e-10)


def test_two_epoch_true_W_Markov_quadrature_convergence():
    m=one()
    eps=(epoch(0,(1,)),epoch(1,(0,1)))
    q6=quadrature_reference(m,eps,order=6)
    q10=quadrature_reference(m,eps,order=10)
    assert q6['log_evidence']==pytest.approx(q10['log_evidence'],abs=2e-7)
    assert q6['p_present']==pytest.approx(q10['p_present'],abs=2e-7)
    assert q6['influence_posterior_given_present']['mean_given_present']==pytest.approx(
        q10['influence_posterior_given_present']['mean_given_present'],abs=2e-7)
    assert q10['evaluated_terms']>q6['evaluated_terms']


def test_SMC_one_epoch_matches_independent_numerical_reference():
    m=one();ep=epoch(0,(1,))
    q=quadrature_reference(m,(ep,),order=12)
    r=ContinuousInfluenceParticleFilter(m,particles=5500,seed=220).run([ep])
    assert abs(r['log_evidence_estimate']-q['log_evidence'])<.08
    assert abs(r['cardinality_posterior']['1']-q['p_present'])<.04
    assert r['continuous_influence_posteriors']['0']['mean_given_present']==pytest.approx(
        q['influence_posterior_given_present']['mean_given_present'],abs=.04)
    assert r['trace'][0]['ess']>100


def test_SMC_two_epochs_matches_independent_markov_reference():
    m=one();eps=(epoch(0,(1,)),epoch(1,(1,)))
    q=quadrature_reference(m,eps,order=10)
    r=ContinuousInfluenceParticleFilter(m,particles=5000,seed=515).run(eps)
    assert abs(r['log_evidence_estimate']-q['log_evidence'])<.12
    assert abs(r['cardinality_posterior']['1']-q['p_present'])<.05
    assert r['continuous_influence_posteriors']['0']['mean_given_present']==pytest.approx(
        q['influence_posterior_given_present']['mean_given_present'],abs=.05)


def test_posterior_learns_continuous_W_from_signal_not_oracle():
    m=one()
    from ffbbp.multisensor_group import SensorLaw
    sensor=SensorLaw('A',(1.,1.),(.20,.20),0.,(.5,.5),2.6)
    b=replace(m.base,field_values=((1.,1.),),field_initial=(1.,),
              field_transition=((1.,),),field_motion_gain=0.,birth_rate=4.,sensors=(sensor,))
    m=replace(m,base=b,beta_initial=((2.,2.),(2.,2.)),persistence=(0.,0.))
    ep=epoch(0,(1,))
    quad=quadrature_reference(m,(ep,),order=13)
    assert quad['p_present']==pytest.approx(1.,abs=1e-14)
    assert min(quad['influence_posterior_given_present']['mean_given_present'])>.52
    filtered=ContinuousInfluenceParticleFilter(m,particles=5000,seed=100).run([ep])
    assert min(filtered['continuous_influence_posteriors']['0']['mean_given_present'])>.52


def test_group_event_boost_importance_ratio_and_split_sampling():
    m=two();m=replace(m,base=replace(m.base,birth_rate=0.,survival_by_site=(1.,1.),
        group_event_weights=(.2,.5,.3)))
    old=(0,2,((0,0,(.3,.6)),(1,1,(.7,.4))),((0,1),))
    events=m.base.group_kernel((0,2,((0,0,0),(1,1,0)),old[3]),(0,1))
    candidates={e:sum(p for ev,part,p in events if ev==e) for e in ('STAY','SPLIT','MERGE')}
    assert candidates['SPLIT']>.0
    draw=ContinuousTransitionSampler(m,321,event_boost=3.)
    p_split=0.;q_split=0.;n=4000
    for _ in range(n):
        state,event,log_ratio=draw.sample(old)
        q_split+=event=='SPLIT'
        p_split+=(event=='SPLIT')*math.exp(log_ratio)
    assert q_split/n>candidates['SPLIT']
    assert p_split/n==pytest.approx(candidates['SPLIT'],abs=.025)


def test_marginal_co_group_query_conditioned_on_existence():
    m=two();ep=epoch(0,(1,))
    output=ContinuousInfluenceParticleFilter(m,particles=700,seed=86).run([ep])
    assert output['group_pairs']
    for p in output['group_pairs']:
        assert p['p_exist_and_cogroup']<=p['p_both_exist']+1e-12
        assert p['p_cogroup_given_both']==pytest.approx(p['p_exist_and_cogroup']/p['p_both_exist'])


def test_corrected_observation_replays_full_W_posterior():
    m=one();eps=(epoch(0,(1,)),epoch(1,()))
    pf=ContinuousInfluenceParticleFilter(m,particles=300,seed=17);pf.run(eps)
    revised=epoch(0,(0,),revision=1).opportunities[0]
    assert pf.correct('A','b017-0',revised)
    assert pf.generation==1
    assert not pf.correct('A','b017-0',revised)
    manual=ContinuousInfluenceParticleFilter(m,particles=300,seed=17).run((
        epoch(0,(0,),revision=1),eps[1]))
    out=pf.result()
    assert out['log_evidence_estimate']==manual['log_evidence_estimate']
    assert out['continuous_influence_posteriors']==manual['continuous_influence_posteriors']
    assert out['factor_graph_digest']==manual['factor_graph_digest']


def test_correction_stale_and_unknown_refusal():
    m=one();pf=ContinuousInfluenceParticleFilter(m,particles=40);pf.run((epoch(0,()),))
    with pytest.raises(Refusal):pf.correct('A','none',epoch(0,(1,),revision=1).opportunities[0])
    with pytest.raises(Refusal):pf.correct('A','b017-0',epoch(0,(1,),revision=0).opportunities[0])


def test_rollback_after_budget_and_numeric_failure():
    m=two();pf=ContinuousInfluenceParticleFilter(m,particles=60,seed=19,max_total_draws=1)
    before=(pf.log_evidence,pf.sampler.rng.getstate(),pf.sampler.spatial_draws)
    with pytest.raises(BudgetExceeded):pf.update(epoch(0,(1,)))
    assert (pf.log_evidence,pf.sampler.rng.getstate(),pf.sampler.spatial_draws)==before
    assert not pf.epochs and not pf.particles


def test_inactive_is_not_observed_empty_and_unknown_is_refused():
    m=two()
    a=ContinuousInfluenceParticleFilter(m,particles=500,seed=40).run((epoch(0,(),'INACTIVE'),))
    b=ContinuousInfluenceParticleFilter(m,particles=500,seed=40).run((epoch(0,(),'ACTIVE'),))
    assert a['log_evidence_estimate']==pytest.approx(0.,abs=1e-14)
    assert b['log_evidence_estimate']<0
    with pytest.raises(Refusal):ContinuousInfluenceParticleFilter(m,particles=4).update(epoch(0,(),'UNKNOWN'))


def test_output_claim_ceiling_and_no_false_discrete_posterior():
    m=two();r=ContinuousInfluenceParticleFilter(m,particles=120,seed=55).run((epoch(0,()),))
    assert r['claim']=='SOFT_ONLY'
    assert r['assurance']['continuous_influence_membership_inferred'] is True
    assert r['assurance']['exact_joint_W_posterior'] is False
    assert r['assurance']['global_particle_error_certificate'] is False
    assert r['assurance']['E3_E4_measurement_bridge'] is False
    assert 'posterior_rows' not in r # no spurious exact finite-state W posterior
    assert sum(r['cardinality_posterior'].values())==pytest.approx(1.,abs=1e-12)


def test_deterministic_seed_is_reproducible_in_complete_smc():
    m=two();eps=(epoch(0,(1,)),epoch(1,(1,)))
    r1=ContinuousInfluenceParticleFilter(m,particles=250,seed=900).run(eps)
    r2=ContinuousInfluenceParticleFilter(m,particles=250,seed=900).run(eps)
    assert r1==r2


def test_exact_reference_refuses_unsupported_cardinality_and_budget():
    with pytest.raises(Refusal):quadrature_reference(two(),(epoch(0,()),),order=8)
    with pytest.raises(Refusal):quadrature_reference(one(),(epoch(0,()),),order=99)
    with pytest.raises(BudgetExceeded):quadrature_reference(one(),(epoch(0,()),),order=6,max_terms=20)


def test_reject_bad_reference_outcomes():
    m=one()
    with pytest.raises(Refusal):quadrature_reference(m,(epoch(0,(),'UNKNOWN'),))
    with pytest.raises(Refusal):quadrature_reference(m,(epoch(1,()),))


def test_two_simultaneous_sensors_share_one_physical_transition_and_factor_graph():
    m=one()
    source2=SensorLaw('B',(.55,.75),(.35,.65),.03,(.5,.5),-.4)
    m=replace(m,base=replace(m.base,sensors=m.base.sensors+(source2,)))
    ops=(ObservationOpportunity('A','same-epoch-A','ACTIVE',(1,),source_sha256=digest('rawA')),
         ObservationOpportunity('B','same-epoch-B','ACTIVE',(0,),source_sha256=digest('rawB')))
    ep=PhysicalEpoch(0,0.,ops)
    w,event,_=ContinuousTransitionSampler(m,seed=55).sample(None)
    assert epoch_likelihood(m,w,ep,'A')==pytest.approx(epoch_likelihood(m,w,ep,'B'),abs=1e-13)
    out=ContinuousInfluenceParticleFilter(m,particles=350,seed=44).run((ep,))
    assert out['epochs']==1 and math.isfinite(out['log_evidence_estimate'])
    assert math.fsum(out['cardinality_posterior'].values())==pytest.approx(1.)
    repeated=PhysicalEpoch(1,1.,ops)
    engine=ContinuousInfluenceParticleFilter(m,particles=40)
    engine.update(ep)
    with pytest.raises(Refusal):engine.update(repeated)


def test_observationally_uninformative_W_is_not_declared_identified():
    m=one()
    sensor=SensorLaw('A',(.8,.8),(.4,.4),.04,(.6,.4),0.)
    b=replace(m.base,field_values=((0.,0.),),field_initial=(1.,),field_transition=((1.,),),
              field_motion_gain=0.,sensors=(sensor,))
    m=replace(m,base=b,beta_initial=((1.5,3.),(3.,2.)))
    obs=epoch(0,(1,))
    q=quadrature_reference(m,(obs,),order=10)
    assert q['influence_posterior_given_present']['mean_given_present']==pytest.approx(
           [1.5/4.5,3./5.],abs=1e-12)
    got=ContinuousInfluenceParticleFilter(m,particles=5000,seed=166).run((obs,))
    assert got['continuous_influence_posteriors']['0']['mean_given_present']==pytest.approx(
           [1.5/4.5,3./5.],abs=.025)
    assert got['assurance']['fixed_basis_and_scale_required'] is True
