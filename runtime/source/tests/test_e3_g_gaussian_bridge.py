"""B017/E3 measurement bridge: normalized, provenance-safe, bounded G profile."""
from dataclasses import replace
from itertools import product
from collections import Counter
import json,math,random
from pathlib import Path
import pytest
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest
from ffbbp.gaussian_group_bridge import (GaussianGroupBridgeModel,demo_model,validate_epoch,
                      log_epoch_likelihood,epoch_likelihood,count_pmf_reference)
from ffbbp.gaussian_group_bridge_smc import (GaussianGroupBridgeSMC,cached_log_likelihood,_cache)
from ffbbp.gaussian_group_bridge_reference import one_epoch_quadrature
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity,GaussianPhysicalEpoch
from ffbbp.continuous_influence_smc import ContinuousTransitionSampler


def sample_epoch(t=0,marks_a=(),marks_b=(),status_a='ACTIVE',status_b='ACTIVE',
                 revision=0,start=None):
    lo=float(t) if start is None else start
    args=[]
    for sensor,marks,status in [('A',marks_a,status_a),('B',marks_b,status_b)]:
        origin=digest(['e3g-synthetic-raw',t,sensor])
        args.append(GaussianSensorOpportunity(t,sensor,f'e3g-event-{t}-{sensor}',
                 origin,lo+.5,tuple((float(m),) for m in marks),status,
                 revision=revision,raw_origin_sha256=origin))
    return GaussianPhysicalEpoch(t,lo,lo+1.,tuple(args))


def small():return demo_model(max_live=1,max_ever_born=1)
def multi():return demo_model(max_live=3,max_ever_born=4)


def test_schema_roundtrip_and_source_identity():
    m=small()
    assert GaussianGroupBridgeModel.from_dict(m.to_dict()).model_digest==m.model_digest
    changed=m.to_dict();changed['bogus']='x'
    with pytest.raises(Refusal):GaussianGroupBridgeModel.from_dict(changed)
    with pytest.raises(Refusal):replace(m,extent_initial_by_site=((.3,.9),(.5,.5)))
    with pytest.raises(Refusal):replace(m,extent_transition_by_site=m.extent_transition_by_site[:1])
    with pytest.raises(Refusal):replace(m,field_return_gain=float('nan'))
    without_sensor=m.group.base.sensors[:1]
    with pytest.raises(Refusal):replace(m,group=replace(m.group,base=replace(m.group.base,sensors=without_sensor)))


def test_latent_extent_normalization_and_transition_density_product():
    m=small();s=GaussianGroupBridgeSMC(m,particles=2,seed=92)
    old=None
    for _ in range(90):
        state,event,corr=s.sample_transition(old)
        m.validate_world(state)
        assert all(0<=z<m.observation.E for i,z in state[1])
    core=(0,1,((0,0,(.41,.63)),),((0,),))
    for e in range(m.observation.E):
        st=(core,((0,e),))
        assert m.transition_density(None,st,'STAY')>=0
    from ffbbp.continuous_influence import _beta_logpdf
    p=sum(m.transition_density(None,(core,((0,e),)),'STAY') for e in range(m.observation.E))
    x=m.group.transition_density(None,core,'STAY')
    assert p==pytest.approx(x,rel=1e-13)
    old=(core,((0,1),))
    for site in range(2):
        revised=(core[0],core[1],((0,site,(.23,.64)),),core[3])
        row=m.extent_rows(old,revised)[0]
        assert sum(row)==pytest.approx(1.,abs=1e-14)


def test_true_poisson_multi_returns_and_gaussian_extent_spreads():
    m=small();core=(0,1,((0,0,(.4,.6)),),((0,),))
    narrow=(core,((0,0),));wide=(core,((0,1),))
    a=m.target_rates(narrow,'A')[0][2];b=m.target_rates(wide,'A')[0][2]
    assert b>a and a>0
    cov=m.observation.sensors['A']['covariances']
    assert cov[1][0,0]>cov[0][0,0]
    e=sample_epoch(0,[.1,.13,.19,.35],[],status_b='UNAVAILABLE')
    assert epoch_likelihood(m,narrow,e,'A')>0
    assert epoch_likelihood(m,wide,e,'A')>0
    assert log_epoch_likelihood(m,wide,e,'A')==pytest.approx(log_epoch_likelihood(m,wide,e,'B'),abs=1e-12)


def test_same_time_sensor_and_unavailable_vs_active_empty():
    m=small();f=GaussianGroupBridgeSMC(m,particles=30,seed=1)
    state,_,_=f.sample_transition(None)
    active=sample_epoch();unavail=sample_epoch(status_a='UNAVAILABLE',status_b='UNAVAILABLE')
    assert log_epoch_likelihood(m,state,unavail)==pytest.approx(0.,abs=1e-14)
    assert log_epoch_likelihood(m,state,active)<0
    assert active.opportunities[0].event_time==active.opportunities[1].event_time
    assert validate_epoch(m,active)[0]=={'e3g-event-0-A','e3g-event-0-B'}
    r=f.run([active])
    assert r['physical_epochs']==1 and r['trace'][0]['active_sensors']==2


def test_A_B_independent_origin_likelihood_parity_random_worlds():
    m=multi();sampler=GaussianGroupBridgeSMC(m,particles=1,seed=221)
    for i in range(45):
        world,event,correction=sampler.sample_transition(None)
        e=sample_epoch(0,[.1,.3] if i%2 else [],[.25,-.2,.44] if i%3==0 else [])
        a=log_epoch_likelihood(m,world,e,'A')
        b=log_epoch_likelihood(m,world,e,'B')
        assert a==pytest.approx(b,abs=2e-12)
        assert a==pytest.approx(cached_log_likelihood(m,world,_cache(m,e)),abs=2e-12)
    with pytest.raises(BudgetExceeded):log_epoch_likelihood(m,
        ((0,1,((0,0,(.3,.4)),),((0,),)),((0,0),)),
        sample_epoch(0,[.1]*8),algorithm='B',max_assignments=10)


def test_count_probability_convolution_matches_analytic_ppp():
    from ffbbp.interacting_group import _poisson
    m=multi();s=GaussianGroupBridgeSMC(m,particles=2,seed=45)
    w,_,_=s.sample_transition(None)
    for sensor in ('A','B'):
        intensity=float(m.observation.sensors[sensor]['clutter_rate'])+sum(rate for i,z,rate in m.target_rates(w,sensor))
        for n in range(7):
            assert count_pmf_reference(m,w,sensor,n)==pytest.approx(_poisson(n,intensity),rel=1e-12,abs=1e-15)


def test_empty_clutter_and_zero_population_structural_zero():
    m=small();e=sample_epoch(0,[.2],[],status_b='UNAVAILABLE')
    no=( (0,0,(),()),() )
    sensor=m.observation.to_dict()['sensors']['A'];sensor['clutter_rate']=0.
    e3=__import__('ffbbp.finite_extent_reference',fromlist=['FiniteExtentModel']).FiniteExtentModel(
              dict(m.observation.to_dict(),sensors=dict(m.observation.to_dict()['sensors'],A=sensor)))
    m=replace(m,observation=e3)
    assert log_epoch_likelihood(m,no,e,'A')==-math.inf
    assert log_epoch_likelihood(m,no,e,'B')==-math.inf
    z=sample_epoch(0,[],[],status_b='UNAVAILABLE')
    assert log_epoch_likelihood(m,no,z,'A')==pytest.approx(0.,abs=1e-15)


def test_clock_raw_origin_and_source_coverage_fail_closed():
    m=small();e=sample_epoch()
    op=e.opportunities[0]
    bad=replace(op,clock_lower=-.2)
    with pytest.raises(Refusal):validate_epoch(m,GaussianPhysicalEpoch(0,0.,1.,(bad,e.opportunities[1])))
    bad=replace(e.opportunities[1],raw_origin_sha256=op.raw_origin_sha256)
    with pytest.raises(Refusal):validate_epoch(m,GaussianPhysicalEpoch(0,0.,1.,(op,bad)))
    with pytest.raises(Refusal):validate_epoch(m,GaussianPhysicalEpoch(0,0.,1.,(op,)))
    with pytest.raises(Refusal):validate_epoch(m,sample_epoch(status_b='UNKNOWN'))
    with pytest.raises(Refusal):validate_epoch(m,GaussianPhysicalEpoch(0,0.,1.,
       (replace(op,measurement_bias=(1.,)),e.opportunities[1])))
    with pytest.raises(Refusal):validate_epoch(m,GaussianPhysicalEpoch(0,0.,1.,
       (replace(op,detection_scale=.7),e.opportunities[1])))


def test_cross_epoch_duplicate_origin_and_no_fictitious_second_transition():
    m=small();f=GaussianGroupBridgeSMC(m,particles=45,seed=80)
    f.update(sample_epoch())
    e=sample_epoch(1,[],[])
    change=replace(e.opportunities[1],raw_origin_sha256=sample_epoch(0).opportunities[0].raw_origin_sha256)
    with pytest.raises(Refusal):f.update(GaussianPhysicalEpoch(1,1.,2.,(e.opportunities[0],change)))
    assert len(f.epochs)==1
    f.update(e)
    assert len(f.epochs)==2


def test_quadrature_independent_convergence_1_epoch():
    m=small()
    for e in (sample_epoch(),sample_epoch(0,[.2,.3],[-.1]),sample_epoch(0,[],[.21])):
        q8=one_epoch_quadrature(m,[e],order=8)
        q14=one_epoch_quadrature(m,[e],order=14)
        assert q8['log_evidence']==pytest.approx(q14['log_evidence'],abs=1e-10)
        assert q8['cardinality_posterior']['1']==pytest.approx(q14['cardinality_posterior']['1'],abs=1e-10)
        assert q8['weight_means_given_present']==pytest.approx(q14['weight_means_given_present'],abs=1e-10)
        assert q8['extent_given_present']==pytest.approx(q14['extent_given_present'],abs=1e-10)


def test_SMC_matches_independent_quadrature_evidence_W_and_extent():
    m=small();ep=sample_epoch(0,[.14,.22],[.31])
    ref=one_epoch_quadrature(m,[ep],order=16)
    r=GaussianGroupBridgeSMC(m,particles=7500,seed=31).run([ep])
    assert abs(r['log_evidence_estimate']-ref['log_evidence'])<.09
    assert abs(r['cardinality_posterior']['1']-ref['cardinality_posterior']['1'])<.035
    assert abs(r['extent_posteriors']['0']['extent_mode_given_present']['0']-ref['extent_given_present']['0'])<.05
    assert max(abs(x-y) for x,y in zip(r['continuous_influence_posteriors']['0']['mean_given_present'],
                                        ref['weight_means_given_present']))<.04


def test_source_revision_correction_replays_exactly_without_double_count():
    m=small();eps=[sample_epoch(0,[.1]),sample_epoch(1,[.2])]
    f=GaussianGroupBridgeSMC(m,particles=180,seed=12);f.run(eps)
    original=f.log_evidence
    op=eps[0].opportunities[0]
    replacement=replace(op,marks=((.4,),(.7,)),revision=1)
    assert f.correct(op.event_id,replacement)
    changed=GaussianPhysicalEpoch(0,0.,1.,(replacement,eps[0].opportunities[1]))
    fresh=GaussianGroupBridgeSMC(m,particles=180,seed=12);fresh.run([changed,eps[1]])
    assert f.log_evidence==fresh.log_evidence
    assert f.particles==fresh.particles
    assert f.log_evidence!=original
    assert f.generation==1
    with pytest.raises(Refusal):f.correct(op.event_id,op)
    with pytest.raises(Refusal):f.correct(op.event_id,replace(replacement,
                                   raw_origin_sha256=digest(['changed physical origin']),revision=2))


def test_resource_refusal_transactional_rng_and_epoch_atomicity():
    m=multi();ep=sample_epoch(0,[.1,.2])
    f=GaussianGroupBridgeSMC(m,particles=30,seed=32,max_total_draws=1)
    rng=f.sampler.rng.getstate()
    with pytest.raises(BudgetExceeded):f.update(ep)
    assert f.sampler.rng.getstate()==rng
    assert not f.epochs and not f.particles and not f.factors
    assert f.sampler.spatial_draws==0
    with pytest.raises(BudgetExceeded):GaussianGroupBridgeSMC(m,particles=20,max_marks=1).update(ep)


def test_split_merge_and_dynamic_population_changes_are_modelled():
    m=multi();f=GaussianGroupBridgeSMC(m,particles=1,seed=45)
    # Confirm split and merge are genuine events in the immutable B016 kernel.
    old_core=(0,2,((0,0,(.3,.7)),(1,1,(.6,.4))),((0,1),))
    old=(old_core,((0,0),(1,1)))
    row=m.group.base.group_kernel((0,2,((0,0,0),(1,1,0)),((0,1),)),(0,1))
    assert any(ev=='SPLIT' and p>0 for ev,part,p in row)
    old_core2=(0,2,old_core[2],((0,),(1,)))
    row2=m.group.base.group_kernel((0,2,((0,0,0),(1,1,0)),((0,),(1,))),(0,1))
    assert any(ev=='MERGE' and p>0 for ev,part,p in row2)
    observed=set()
    for _ in range(250):
        nxt,event,c=f.sample_transition(old)
        observed.add(event)
        m.validate_world(nxt)
    assert 'SPLIT' in observed


def test_large_variable_population_example_and_assurance_ceiling():
    m=multi();r=GaussianGroupBridgeSMC(m,particles=100,seed=123).run([sample_epoch(0,[.1],[.3])])
    assert r['claim']=='SOFT_ONLY'
    assert r['assurance']['E3_conditional_PMBM_closure'] is False
    assert r['assurance']['E3_general_continuous_Gaussian_trajectory'] is False
    assert r['assurance']['G_population_and_dynamic_continuous_influence'] is True
    assert sum(r['cardinality_posterior'].values())==pytest.approx(1.,abs=1e-12)
    assert sum(r['field_posterior'].values())==pytest.approx(1.,abs=1e-12)


def test_cli_source_outputs_are_reproducible(tmp_path):
    from ffbbp.cli import main
    root=Path(__file__).parents[1]/'examples'/'e3_g_gaussian_bridge'
    p=tmp_path/'a.json';q=tmp_path/'b.json'
    flags=['e3-g-gaussian-bridge','--model',str(root/'model.json'),'--epochs-json',str(root/'epochs_tiny.json'),
           '--particles','100','--seed','17','--compare-tiny-quadrature']
    assert main(flags+['--out',str(p)])==0
    assert main(flags+['--out',str(q)])==0
    assert p.read_bytes()==q.read_bytes()
    d=json.loads(p.read_text())
    assert 'tiny_quadrature_diagnostic' in d



def test_two_dimensional_correlated_extent_covariance_and_multisensor_parity():
    """E3 catalog permits two-component Gaussian marks with off-diagonal covariance."""
    from ffbbp.finite_extent_reference import FiniteExtentModel
    m=small();cat=m.observation.to_dict()
    cat['site_centers']=[[0.,.1],[1.,.6]]
    cat['extent_covariances']=[[[.08,.025],[.025,.07]],[[.32,.09],[.09,.35]]]
    for k,s in cat['sensors'].items():
        s['mark_offsets']=[[[0.,0.],[.2,-.1]],[[.0,.05],[-.1,.1]]]
        s['measurement_covariance']=[[.06,.007],[.007,.05]]
        s['clutter_mean']=[.2,.3]
        s['clutter_covariance']=[[2.,.2],[.2,2.]]
    m=replace(m,observation=FiniteExtentModel(cat))
    core=(0,1,((0,1,(.4,.8)),),((0,),));w=(core,((0,1),))
    eps=[]
    for source in ('A','B'):
        eps.append(GaussianSensorOpportunity(0,source,f'2d-{source}',digest(['2d',source]),.4,
                                             ((.9,.7),(.8,.72)) if source=='A' else ((.1,.1),)))
    ep=GaussianPhysicalEpoch(0,0.,1.,tuple(eps))
    validate_epoch(m,ep)
    a=log_epoch_likelihood(m,w,ep,'A');b=log_epoch_likelihood(m,w,ep,'B')
    assert a==pytest.approx(b,abs=1e-12)
    assert a==pytest.approx(cached_log_likelihood(m,w,_cache(m,ep)),abs=1e-12)
    assert math.isfinite(GaussianGroupBridgeSMC(m,particles=40,seed=8).run([ep])['log_evidence_estimate'])


def test_model_preserves_true_joint_gibbs_motion_interaction():
    m=multi();g=m.group
    w=((.2,.7),(.8,.3));ids=(0,1);groups=((0,1),)
    site_probs=dict(g.spatial_kernel(None,ids,groups,0,w))
    odds=site_probs[(0,0)]*site_probs[(1,1)]/(site_probs[(0,1)]*site_probs[(1,0)])
    assert odds==pytest.approx(math.exp(2*m.group.base.group_motion_coupling),rel=1e-12)
    # Every site-extents law is separately normalized on the valid birth IDs.
    for site in (0,1):
        assert sum(m.extent_initial_by_site[site])==pytest.approx(1.,abs=1e-15)


def test_all_unavailable_gaussian_measurement_is_unit_likelihood():
    m=small();ep=sample_epoch(status_a='UNAVAILABLE',status_b='UNAVAILABLE')
    out=GaussianGroupBridgeSMC(m,particles=200,seed=15).run([ep])
    assert out['log_evidence_estimate']==pytest.approx(0.,abs=1e-12)
    assert out['trace'][0]['ess']==pytest.approx(200.,abs=1e-9)
    assert sum(out['cardinality_posterior'].values())==pytest.approx(1.,abs=1e-12)


def test_unknown_opportunity_refusal_does_not_mutate_sampler_state():
    m=small();f=GaussianGroupBridgeSMC(m,particles=60,seed=14)
    rng=f.sampler.rng.getstate()
    with pytest.raises(Refusal):f.update(sample_epoch(status_a='UNKNOWN'))
    assert f.sampler.rng.getstate()==rng
    assert f.particles==[] and f.epochs==[]


def test_two_entity_independent_gibbs_group_w_extent_quadrature_convergence():
    from ffbbp.gaussian_group_bridge_reference import two_entity_one_epoch_quadrature
    m=demo_model(max_live=2,max_ever_born=2)
    ep=sample_epoch(0,[.2],[])
    x=two_entity_one_epoch_quadrature(m,[ep],order=4)
    y=two_entity_one_epoch_quadrature(m,[ep],order=6)
    assert x['log_evidence']==pytest.approx(y['log_evidence'],abs=2e-9)
    assert x['cardinality_posterior']==pytest.approx(y['cardinality_posterior'],abs=2e-9)
    assert x['p_cogroup_given_both']==pytest.approx(y['p_cogroup_given_both'],abs=2e-9)
    assert x['weight0_means_given_present']==pytest.approx(y['weight0_means_given_present'],abs=2e-9)
    assert x['p_both_exist_and_cogroup']>0


def test_two_entity_exact_group_and_continuous_weights_overlap():
    from ffbbp.gaussian_group_bridge_reference import two_entity_one_epoch_quadrature
    m=demo_model(max_live=2,max_ever_born=2)
    ep=sample_epoch(0,[.2],[])
    ref=two_entity_one_epoch_quadrature(m,[ep],order=6)
    r=GaussianGroupBridgeSMC(m,particles=5000,seed=83).run([ep])
    assert abs(r['log_evidence_estimate']-ref['log_evidence'])<.10
    for count,p in ref['cardinality_posterior'].items():
        assert abs(r['cardinality_posterior'][count]-p)<.05
    pair=r['group_pairs'][0]
    assert abs(pair['p_both_exist_and_cogroup']-ref['p_both_exist_and_cogroup'])<.04
    assert abs(pair['p_cogroup_given_both']-ref['p_cogroup_given_both'])<.08
    assert max(abs(x-y) for x,y in zip(r['continuous_influence_posteriors']['0']['mean_given_present'],
                                       ref['weight0_means_given_present']))<.06
    assert max(abs(r['extent_posteriors']['0']['extent_mode_given_present'][k]-v)
               for k,v in ref['extent0_given_present'].items())<.07
