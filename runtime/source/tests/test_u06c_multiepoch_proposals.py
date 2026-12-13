"""U06-C actual target-law, continuous-density and replay acceptance tests."""
from dataclasses import replace
import copy,importlib.util,math
import pytest
from scipy.special import betaln
from scipy.integrate import quad
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity
from ffbbp.u05_joint import demo_model,JointEpoch,CountOpportunity,OperatorOpportunity,joint_likelihood
from ffbbp.u05_joint_smc import CoupledGroupFilter
from ffbbp.u06c_filter import CorrectedCoupledGroupFilter
from ffbbp.u06c_proposals import ProposalSpec,FiniteProposalSampler,beta_vector_log_densities
from ffbbp_research_reference.u05_joint_reference import discrete_full_history,continuous_quadrature


def event(t=0,count=1,reading=.4):
    h=ObservationOpportunity('A',f'uc-H-{t}','ACTIVE',(1,) if t==0 else (0,),source_sha256=digest(['uc-H',t]))
    c=CountOpportunity('C',f'uc-C-{t}','ACTIVE',count,.7,digest(['uc-C',t,count]))
    o=OperatorOpportunity('O',f'uc-O-{t}','ACTIVE',reading,.5,digest(['uc-O',t,reading]))
    return JointEpoch(PhysicalEpoch(t,float(t),(h,)),c,o)


def model(con=False,pop=2):return demo_model(continuous=con,max_live=pop,max_ever_born=pop)
def epochs():return (event(),event(1,count=0,reading=-.25))
def solver(con=False,n=400,seed=17,spec=None,**kw):
    return CorrectedCoupledGroupFilter(model(con),particles=n,seed=seed,proposal=spec or ProposalSpec(),**kw)


@pytest.mark.parametrize('args',[
 {'finite_kind':'PSEUDO_NATIVE'},{'guide_strength':float('nan')},{'guide_strength':3.},
 {'uniform_floor':0.},{'uniform_floor':True},{'continuous_strength':-1.},
 {'continuous_mean':(.5,)},{'continuous_mean':(0.,.5)},{'continuous_mean':(.5,float('inf'))},
 {'defensive_mass':0.},{'defensive_mass':1.},{'graph_seed':True},
 {'max_transition_terms':2001},{'max_enumerated_terms':0},{'max_cached_parents':-1}])
def test_invalid_proposals_refused(args):
    with pytest.raises(Refusal):ProposalSpec(**args)


def test_proposal_frozen_and_not_model_evidence():
    a=solver(spec=ProposalSpec(guide_strength=.1));b=solver(spec=ProposalSpec(guide_strength=1.5))
    assert a.proposal.proposal_digest!=b.proposal.proposal_digest
    a.run(epochs());b.run(epochs())
    assert a.model.model_digest==b.model.model_digest
    assert a.result()['input_digest']==b.result()['input_digest']
    assert a.result()['source_factors']==b.result()['source_factors']
    assert not a.result()['assurance']['proposal_scores_are_evidence']
    with pytest.raises(Exception):a.proposal.guide_strength=2.


@pytest.mark.parametrize('kind',['PRIOR','LIKELIHOOD_GUIDED'])
def test_finite_per_ancestor_unnormalized_weight_identity(kind):
    m=model();s=FiniteProposalSampler(m,spec=ProposalSpec(finite_kind=kind,guide_strength=1.5),seed=71,event_boost=3.)
    s.set_epoch(epochs()[0]);states,_=s.support(None)
    oldstates=[None]+[states[i][0] for i in range(0,len(states),max(1,len(states)//7))]
    for old in oldstates:
        s.set_epoch(epochs()[1]);support,q=s.support(old)
        target=[p*joint_likelihood(m,w,epochs()[1]) for w,e,p in support]
        imp=[t/r for t,r in zip(target,q)]
        assert math.fsum(q)==pytest.approx(1.,abs=1e-14) and min(q)>0.
        assert math.fsum(qi*wi for qi,wi in zip(q,imp))==pytest.approx(math.fsum(target),rel=2e-14)
        assert math.fsum(qi*wi*len(w[2]) for qi,wi,(w,e,p) in zip(q,imp,support))==pytest.approx(
            math.fsum(t*len(w[2]) for t,(w,e,p) in zip(target,support)),rel=2e-14)


@pytest.mark.parametrize('strength',[0.,2.,12.])
def test_vector_mixture_density_against_scipy(strength):
    w=((.12,.83),(.67,.44));shapes=(((2.,3.),(2.5,1.8)),((7.,4.),(3.2,5.1)))
    means=(.7,.3);alpha=.25
    lp,lq=beta_vector_log_densities(w,shapes,strength=strength,means=means,defensive_mass=alpha)
    p=0.;q=0.
    for xs,row in zip(w,shapes):
        for j,(x,(a,b)) in enumerate(zip(xs,row)):
            p+=(a-1)*math.log(x)+(b-1)*math.log1p(-x)-float(betaln(a,b))
            aa=a+strength*means[j];bb=b+strength*(1-means[j])
            q+=(aa-1)*math.log(x)+(bb-1)*math.log1p(-x)-float(betaln(aa,bb))
    assert lp==pytest.approx(p,abs=3e-13)
    assert math.exp(lq)==pytest.approx(alpha*math.exp(p)+(1-alpha)*math.exp(q),rel=2e-12)
    assert math.exp(lp-lq)<=1/alpha+1e-12


def test_beta_mixture_normalization_and_corrected_moment_integral():
    shapes=(((2.,3.),(2.5,2.)),);means=(.7,.3)
    def f(x,y,which):
        lp,lq=beta_vector_log_densities(((x,y),),shapes,strength=3.,means=means,defensive_mass=.25)
        return math.exp(lq) if which=='q' else math.exp(lq)*math.exp(lp-lq)*x*y
    def integrate(which):return quad(lambda y:quad(lambda x:f(x,y,which),0.,1.,epsabs=1e-10)[0],0.,1.,epsabs=1e-9)[0]
    assert integrate('q')==pytest.approx(1.,abs=2e-8)
    assert integrate('moment')==pytest.approx((2./5.)*(2.5/4.5),abs=2e-8)


@pytest.mark.parametrize('w,shapes',[
 (((0.,.5),),(((2.,2.),(2.,2.)),)),(((.2,1.),),(((2.,2.),(2.,2.)),)),
 (((.2,.3),),()),(((.2,.3),),(((0.,2.),(2.,2.)),))])
def test_continuous_invalid_support_refused(w,shapes):
    with pytest.raises(Refusal):beta_vector_log_densities(w,shapes,strength=2.,means=(.6,.5),defensive_mass=.25)


def test_empty_population_density_unit_mass():
    assert beta_vector_log_densities((),(),strength=2.,means=(.6,.5),defensive_mass=.25)==(0.,0.)


@pytest.mark.parametrize('seed',[3,17,73])
def test_zero_tilt_preserves_entire_original_trajectory(seed):
    m=model(True)
    a=CorrectedCoupledGroupFilter(m,particles=250,seed=seed,event_boost=2.,proposal=ProposalSpec(continuous_strength=0.))
    b=CoupledGroupFilter(m,particles=250,seed=seed,event_boost=2.)
    a.run(epochs());b.run(epochs())
    assert a.posterior_samples()==b.posterior_samples() and a.smoothing()==b.smoothing()
    assert a.log_evidence==b.log_evidence and a.sampler.rng.getstate()==b.sampler.rng.getstate()


@pytest.mark.parametrize('seed',[11,23,37])
def test_finite_multiepoch_against_complete_joint_history(seed):
    m=model();ref=discrete_full_history(m,epochs())
    out=CorrectedCoupledGroupFilter(m,particles=4000,seed=seed,proposal=ProposalSpec()).run(epochs())
    assert abs(out['log_evidence_estimate']-ref['log_evidence'])<.15
    for got,want in zip(out['smoothing']['rows'],ref['smoothed']):
        assert abs(got['mean_population']-want['expected_population'])<.15
        for c in ('0','1','2'):assert abs(got['cardinality'][c]-want['cardinality'].get(c,0.))<.10
        assert abs(got['group_pairs'][0]['p_present_and_cogroup']-want['co_group_and_present'])<.10
    assert out['assurance']['importance_correction_inside_multiepoch_owner']
    assert not out['assurance']['certified_total_numerical_error']


@pytest.mark.parametrize('seed',[13,29,43])
def test_continuous_multiepoch_against_independent_quadrature(seed):
    m=model(True,1);ref=continuous_quadrature(m,epochs(),order=12)
    out=CorrectedCoupledGroupFilter(m,particles=6000,seed=seed,proposal=ProposalSpec()).run(epochs())
    assert abs(out['log_evidence_estimate']-ref['log_evidence'])<.15
    for got,want in zip(out['smoothing']['rows'],ref['smoothed']):
        assert abs(got['cardinality']['1']-want['p_present'])<.09
        for j in (0,1):assert abs(got['continuous_W']['0']['mean_given_present'][j]-want['continuous_W']['mean_given_present'][j])<.09
    assert out['assurance']['continuous_density_not_categorical']


@pytest.mark.parametrize('con',[False,True])
def test_four_epochs_keep_groups_survival_and_ancestry(con):
    s=solver(con,n=900,event_boost=2.,max_epochs=4)
    o=s.run(tuple(event(i,count=i%2,reading=.2-i*.2) for i in range(4)))
    assert len(o['smoothing']['rows'])==len(s.layers)==4
    assert o['filtered']['group_events']['SPLIT']>0. and o['filtered']['group_events']['MERGE']>0.
    for t,layer in enumerate(s.layers):
        assert math.fsum(p.weight for p in layer)==pytest.approx(1.,abs=1e-12)
        for p in layer:assert p.ancestor is None if t==0 else 0<=p.ancestor<s.particles_n
    assert o['assurance']['H_origin_marginalized_not_named']


@pytest.mark.parametrize('con',[False,True])
@pytest.mark.parametrize('role',['H','C','O'])
def test_correction_preserves_nondefault_proposal_and_clean_replay(con,role):
    spec=ProposalSpec(guide_strength=1.2,continuous_strength=3.5,continuous_mean=(.7,.3))
    s=solver(con,n=350,seed=83,spec=spec);eps=list(epochs());s.run(eps)
    if role=='C':
        r=replace(eps[0].c,count=3,revision=2,source_sha256=digest('uc-correct-c'));new=replace(eps[0],c=r)
    elif role=='O':
        r=replace(eps[0].o,reading=1.2,revision=2,source_sha256=digest('uc-correct-o'));new=replace(eps[0],o=r)
    else:
        r=replace(eps[0].h.opportunities[0],marks=(0,),revision=2,source_sha256=digest('uc-correct-h'))
        new=replace(eps[0],h=PhysicalEpoch(0,0.,(r,)))
    assert s.correct(r.source_id,r.event_id,r)
    clean=solver(con,n=350,seed=83,spec=spec);clean.run([new,eps[1]])
    assert s.posterior_samples()==clean.posterior_samples() and s.smoothing()==clean.smoothing()
    assert s.log_evidence==clean.log_evidence and s.sampler.work()==clean.sampler.work()
    assert s.proposal==spec and not s.correct(r.source_id,r.event_id,r) and s.generation==1


@pytest.mark.parametrize('con',[False,True])
def test_withdrawal_return_rebuilds_source_bound_guide(con):
    s=solver(con,n=300);eps=epochs();s.run(eps)
    r=replace(eps[0].c,status='UNAVAILABLE',count=None,exposure=0.,revision=1,source_sha256=digest('withdraw'))
    assert s.correct('C','uc-C-0',r)
    r=replace(eps[0].c,revision=2,source_sha256=digest('return'));assert s.correct('C','uc-C-0',r)
    clean=solver(con,n=300);clean.run([replace(eps[0],c=r),eps[1]])
    assert s.posterior_samples()==clean.posterior_samples() and s.sampler.work()==clean.sampler.work()


@pytest.mark.parametrize('con',[False,True])
def test_failed_correction_update_restore_posterior_rng_work(con):
    s=solver(con,n=200);e=event();s.update(e)
    before=copy.deepcopy(s.result());rng=s.sampler.rng.getstate();work=s.sampler.work()
    bad=replace(e.c,count=8,exposure=0.,revision=1,source_sha256=digest('impossible'))
    with pytest.raises(NumericInconclusive):s.correct('C','uc-C-0',bad)
    assert s.result()==before and s.sampler.rng.getstate()==rng and s.sampler.work()==work
    badnext=replace(event(1).c,count=8,exposure=0.)
    with pytest.raises(NumericInconclusive):s.update(replace(event(1),c=badnext))
    assert s.result()==before and s.sampler.rng.getstate()==rng and s.sampler.work()==work
    assert s.update(e)==1. and s.result()==before and s.sampler.rng.getstate()==rng


def test_enumeration_work_cap_transactional_not_truncated_support():
    s=solver(n=100,spec=ProposalSpec(max_enumerated_terms=1));rng=s.sampler.rng.getstate()
    with pytest.raises(BudgetExceeded):s.update(event())
    assert not s.epochs and not s.layers and s.sampler.rng.getstate()==rng
    assert s.sampler.work()['transition_terms_enumerated']==0 and not s.sampler.cache


def test_original_spatial_refusal_does_not_replace_transition():
    s=solver(True,n=100,max_total_draws=1);rng=s.sampler.rng.getstate()
    with pytest.raises(BudgetExceeded):s.update(event())
    assert s.sampler.spatial_draws==0 and s.sampler.rng.getstate()==rng and not s.layers


def test_finite_native_scores_are_not_continuous_density():
    with pytest.raises(Refusal,match='not a B017 density'):solver(True,spec=ProposalSpec(finite_kind='NATIVE_PYG_RESEARCH'))


def test_genuine_native_or_transactional_refusal():
    s=solver(n=50,spec=ProposalSpec(finite_kind='NATIVE_PYG_RESEARCH'));rng=s.sampler.rng.getstate()
    if importlib.util.find_spec('torch_geometric') is None:
        with pytest.raises(Refusal,match='native PyG environment missing'):s.update(event())
        assert not s.layers and s.sampler.rng.getstate()==rng and not s.sampler.cache
    else:
        s.update(event());assert s.sampler.native_calls>0
        assert not s.result()['assurance']['trained_graph_advantage_demonstrated']


def test_stale_inputs_cannot_become_new_steps():
    s=solver(n=100);s.update(event())
    with pytest.raises(Refusal):s.update(replace(event(),c=replace(event().c,count=2)))
    with pytest.raises(Refusal):s.correct('C','uc-C-0',replace(event().c,count=2))
    with pytest.raises(Refusal):s.correct('C','uc-C-0',{},lag=1)
    with pytest.raises(Refusal):s.correct('C','uc-C-0',event().c,lag=-1)
    assert len(s.epochs)==1
