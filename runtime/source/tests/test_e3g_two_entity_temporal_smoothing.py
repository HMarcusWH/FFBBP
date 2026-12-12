"""E3/G genuinely interacting TWO-entity/TWO-epoch quadrature and FFBSi tests."""
import math
from dataclasses import replace
import pytest
from ffbbp.common import digest, Refusal, BudgetExceeded
from ffbbp.finite_extent_reference import FiniteExtentModel
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_group_bridge_reference import two_entity_one_epoch_quadrature
from ffbbp.gaussian_group_bridge_two_entity_temporal_reference import two_entity_two_epoch_reference
from ffbbp.gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity


def tiny_model(*,sites=2,extents=1):
    m=demo_model(max_live=2,max_ever_born=2)
    d=m.observation.to_dict()
    d['site_centers']=d['site_centers'][:sites]
    d['extent_covariances']=d['extent_covariances'][:extents]
    d['birth_intensity']=[0.]*(sites*extents)
    d['survival']=[.8]*(sites*extents)
    d['transition']=[[float(i==j) for j in range(sites*extents)] for i in range(sites*extents)]
    for s in d['sensors'].values():
        s['return_rates']=[row[:extents] for row in s['return_rates'][:sites]]
        s['mark_offsets']=[row[:extents] for row in s['mark_offsets'][:sites]]
    obs=FiniteExtentModel(d)
    base=m.group.base
    if sites==1:
        reduced_sensors=tuple(replace(sensor,
                detection_by_state=sensor.detection_by_state[:1],
                mark_one_by_state=sensor.mark_one_by_state[:1]) for sensor in base.sensors)
        base=replace(base,site_count=1,survival_by_site=(base.survival_by_site[0],),
                     birth_site=(1.,),motion_transition=((1.,),),sensors=reduced_sensors)
        group=replace(m.group,base=base)
    init=tuple(tuple(1./extents for _ in range(extents)) for _ in range(sites))
    tr=tuple(tuple(tuple(.8 if a==j else .2/(extents-1) for j in range(extents))
            if extents>1 else (1.,) for a in range(extents)) for _ in range(sites))
    return replace(m,group=group if sites==1 else m.group,observation=obs,extent_initial_by_site=init,extent_transition_by_site=tr)


def epochs(a=(.15,),b=(),c=(.7,),d=(),status0='ACTIVE',status1='ACTIVE'):
    def opportunity(t,s,vals,status='ACTIVE',revision=0):
        return GaussianSensorOpportunity(t,s,f'e3g16-event-{t}-{s}',digest(['byte',t,s,revision]),t+.5,
                tuple((float(x),) for x in vals),status,
                revision=revision,raw_origin_sha256=digest(['one physical root',t,s]))
    return [GaussianPhysicalEpoch(0,0.,1.,(opportunity(0,'A',a,status0),opportunity(0,'B',b))),
            GaussianPhysicalEpoch(1,1.,2.,(opportunity(1,'A',c,status1),opportunity(1,'B',d)))]


def test_independent_two_entity_two_epoch_interaction_and_history():
    m=tiny_model();e=epochs()
    p=two_entity_two_epoch_reference(m,e,order=2)
    assert p['certified_interval'] is False
    assert p['independence_scope']['transition_structure']=='independently reconstructed'
    assert p['evaluated_complete_histories']>10000
    for k in ('cardinality_epoch0','cardinality_epoch1','field_epoch0','field_epoch1','events_epoch0','events_epoch1'):
        assert math.fsum(p[k].values())==pytest.approx(1.,abs=3e-11)
    assert 0<p['p_cogroup_epoch0']<p['p_both_epoch0']
    assert 0<p['p_cogroup_epoch1']<p['p_both_epoch1']
    assert p['events_epoch0']['MERGE']>0 and p['events_epoch1']['SPLIT']>0
    assert p['p_merge_epoch0_split_epoch1']>0
    assert p['p_ordinal0_survives_to_epoch1']>0
    assert p['ordinal_epoch0']['0']['w_mean_given_present'][0]>0
    assert p['p_same_site_epoch1_given_both'] is not None


def test_all_unavailable_normalizes_and_one_epoch_reduction():
    m=tiny_model();ep=epochs(a=(),b=(),c=(),d=())
    un=[replace(e,opportunities=tuple(replace(o,status='UNAVAILABLE',marks=()) for o in e.opportunities)) for e in ep]
    q=two_entity_two_epoch_reference(m,un,order=2)
    assert q['log_evidence']==pytest.approx(0.,abs=2e-11)
    e=[ep[0],un[1]]
    r=two_entity_two_epoch_reference(m,e,order=2)
    one=two_entity_one_epoch_quadrature(m,[ep[0]],order=2)
    assert r['log_evidence']==pytest.approx(one['log_evidence'],abs=2e-10)
    assert r['cardinality_epoch0']==pytest.approx(one['cardinality_posterior'],abs=2e-10)
    assert r['p_cogroup_epoch0']==pytest.approx(one['p_both_exist_and_cogroup'],abs=2e-10)


def test_latent_extent_uncertainty_and_two_epoch_posterior():
    m=tiny_model(sites=1,extents=2)
    q=two_entity_two_epoch_reference(m,epochs(),order=2)
    for t in ('ordinal_epoch0','ordinal_epoch1'):
        for i in ('0','1'):
            assert math.fsum(q[t][i]['extent_given_present'].values())==pytest.approx(1.,abs=2e-10)
            assert 0<q[t][i]['p_present']<1
    assert q['events_epoch1']['SPLIT']>0


def test_later_returns_change_smoothed_first_epoch():
    m=tiny_model()
    lo=two_entity_two_epoch_reference(m,epochs(c=(),d=()),order=2)
    hi=two_entity_two_epoch_reference(m,epochs(c=(1.7,1.6),d=(1.4,)),order=2)
    assert abs(lo['cardinality_epoch0']['2']-hi['cardinality_epoch0']['2'])>.0005


def test_true_interaction_changes_reference_law():
    m=tiny_model();e=epochs(c=(.15, .35))
    a=two_entity_two_epoch_reference(m,e,order=2)
    base=replace(m.group.base,group_motion_coupling=0.,nongroup_motion_coupling=0.,population_coupling=0.)
    no_interaction=replace(m,group=replace(m.group,base=base))
    b=two_entity_two_epoch_reference(no_interaction,e,order=2)
    assert abs(a['log_evidence']-b['log_evidence'])>.0001


def test_rejects_wrong_scope_budget_duplicate_and_inactive_mark():
    m=tiny_model();e=epochs()
    with pytest.raises(Refusal):two_entity_two_epoch_reference(demo_model(max_live=1,max_ever_born=1),e)
    with pytest.raises(Refusal):two_entity_two_epoch_reference(m,e[:1])
    with pytest.raises(Refusal):two_entity_two_epoch_reference(m,e,order=1)
    with pytest.raises(BudgetExceeded):two_entity_two_epoch_reference(m,e,max_terms=100)
    duplicate=replace(e[1].opportunities[0],raw_origin_sha256=e[0].opportunities[0].raw_origin_sha256)
    with pytest.raises(Refusal):two_entity_two_epoch_reference(m,(e[0],replace(e[1],opportunities=(duplicate,e[1].opportunities[1]))))
    with pytest.raises(Refusal):replace(e[1].opportunities[0],status='UNAVAILABLE')
    with pytest.raises(Refusal):two_entity_two_epoch_reference(m,(e[0],replace(e[1],opportunities=(replace(e[1].opportunities[0],detection_scale=.5),e[1].opportunities[1]))))


def test_smoothed_joint_posterior_normalized_future_epoch_and_events():
    m=tiny_model();e=epochs()
    s=GaussianGroupBridgeHistorySmoother(m,particles=500,seed=112,max_total_draws=200000)
    filtered=s.run(e)
    out=s.smooth(paths=200,max_backward_terms=120000)
    assert out['physical_epochs']==2 and out['sampled_paths']==200
    assert out['claim']=='SOFT_ONLY'
    for t in out['smoothed_epochs']:
        assert math.fsum(t['cardinality_posterior'].values())==pytest.approx(1.,abs=1e-11)
        assert math.fsum(t['field_posterior'].values())==pytest.approx(1.,abs=1e-11)
        assert math.fsum(t['event_posterior'].values())==pytest.approx(1.,abs=1e-11)
        assert 0<=t['p_both_present_and_cogroup']<=t['p_both_present']<=1
    assert out['log_evidence_estimate']==filtered['log_evidence_estimate']
    assert out['diagnostics']['backward_density_evaluations']<=100000
    assert out['assurance']['uniform_posterior_error_bound'] is False
    with pytest.raises(BudgetExceeded):s.smooth(paths=200,max_backward_terms=1200)


def test_smoothing_corrected_source_replay_atomic():
    m=tiny_model();e=epochs()
    a=GaussianGroupBridgeHistorySmoother(m,particles=65,seed=18,max_total_draws=200000)
    a.run(e)
    old=a.smooth(paths=8,max_backward_terms=600)
    bad=replace(e[0].opportunities[0],source_sha256=digest(['revision bad']),revision=1,raw_origin_sha256=digest(['wrong']))
    with pytest.raises(Refusal):a.correct(bad.event_id,bad)
    assert a.smooth(paths=8,max_backward_terms=600)==old
    revised=replace(e[0].opportunities[0],source_sha256=digest(['revision true']),marks=((1.3,),),revision=1)
    assert a.correct(revised.event_id,revised)
    assert a.generation==1
    new=a.smooth(paths=8,max_backward_terms=600)
    assert new['source_digest']!=old['source_digest']
    fresh=GaussianGroupBridgeHistorySmoother(m,particles=65,seed=18,max_total_draws=200000)
    fresh.run([replace(e[0],opportunities=(revised,e[0].opportunities[1])),e[1]])
    assert new['smoothed_epochs']==fresh.smooth(paths=8,max_backward_terms=600)['smoothed_epochs']


def test_ffbsi_replay_deterministic_and_independent_seed():
    m=tiny_model();e=epochs();a=GaussianGroupBridgeHistorySmoother(m,particles=80,seed=120)
    a.run(e)
    assert a.smooth(paths=11,max_backward_terms=1500)==a.smooth(paths=11,max_backward_terms=1500)
    assert a.smooth(paths=11,seed=120,max_backward_terms=1500)['model_digest']==m.model_digest
    assert len(a.clouds)==2


def test_terminal_filtering_vs_smoothing_and_future_dependence():
    m=tiny_model();e=epochs(a=(.1,),c=(1.4,1.3))
    sm=GaussianGroupBridgeHistorySmoother(m,particles=1000,seed=30,max_total_draws=500000)
    sm.run(e)
    q=two_entity_two_epoch_reference(m,e,order=2)
    out=sm.smooth(paths=300,max_backward_terms=350000)
    s0=out['smoothed_epochs'][0];s1=out['smoothed_epochs'][1]
    assert abs(s0['field_posterior']['0']-q['field_epoch0']['0'])<.2
    assert abs(s0['cardinality_posterior']['2']-q['cardinality_epoch0']['2'])<.2
    assert abs(s1['cardinality_posterior']['2']-q['cardinality_epoch1']['2'])<.18
    assert abs(s0['p_both_present_and_cogroup']-q['p_cogroup_epoch0'])<.13
    assert abs(s1['p_both_present_and_cogroup']-q['p_cogroup_epoch1'])<.13


def test_event_targeted_simulated_merge_then_split_is_admissible():
    """Targeted rare-event fixture, NOT a random population power estimate."""
    import random
    from scripts.verify_e3g_two_entity_temporal import model_for_case
    from scripts.verify_e3_g_bridge import world_step, gen_epoch
    m=model_for_case(2,20261013);rng=random.Random(2)
    w0,event0=world_step(m,None,rng)
    w1,event1=world_step(m,w0,rng)
    ep0=gen_epoch(m,w0,rng,77,0)
    ep1=gen_epoch(m,w1,rng,77,1)
    # Under the frozen generator seed the intervening Poisson marks may change
    # later rng state; the intended fixture is *explicitly conditioned* on a
    # merge-to-split event drawn from the generative law, not a hidden label.
    assert event0=='MERGE'
    assert event1=='SPLIT'
    q=two_entity_two_epoch_reference(m,[ep0,ep1],order=2)
    assert q['events_epoch0']['MERGE']>0
    assert q['events_epoch1']['SPLIT']>0
    assert q['p_merge_epoch0_split_epoch1']>0


def test_cli_two_entity_two_epoch_reference_and_smoothed_joint_output(tmp_path):
    import json, subprocess, sys
    from ffbbp.common import write_json
    m=tiny_model();e=epochs()
    model=tmp_path/'model.json';scans=tmp_path/'epochs.json';out=tmp_path/'joint.json'
    write_json(model,m.to_dict())
    write_json(scans,[x.to_dict() for x in e])
    subprocess.run([sys.executable,'-m','ffbbp','e3-g-joint-history',
        '--model',str(model),'--epochs-json',str(scans),'--particles','120',
        '--path-draws','25','--max-backward-terms','3500',
        '--compare-two-entity-two-epoch','--quadrature-order','2',
        '--out',str(out)],check=True,capture_output=True,text=True)
    data=json.loads(out.read_text())
    assert data['status']=='E3_G_GAUSSIAN_JOINT_HISTORY_BOUNDED'
    assert data['smoothing']['physical_epochs']==2
    assert data['two_entity_two_epoch_numerical_reference']['certified_interval'] is False
    assert data['filtering']['claim']=='SOFT_ONLY'


def test_three_epoch_joint_history_backward_recursion_and_normalization():
    m=tiny_model();e=epochs()
    extra=tuple(GaussianSensorOpportunity(2,s,f'e3g16-event-2-{s}',digest(['byte',2,s]),2.5,
       tuple(((.2,),) if s=='A' else ()),raw_origin_sha256=digest(['one physical root',2,s]))
       for s in ('A','B'))
    e.append(GaussianPhysicalEpoch(2,2.,3.,extra))
    sm=GaussianGroupBridgeHistorySmoother(m,particles=130,seed=42,max_epochs=3)
    sm.run(e)
    r=sm.smooth(paths=25,max_backward_terms=7000)
    assert r['physical_epochs']==3
    assert r['diagnostics']['backward_density_evaluations']<=6500
    assert len(r['smoothed_epochs'])==3
    for x in r['smoothed_epochs']:
        assert math.fsum(x['cardinality_posterior'].values())==pytest.approx(1.,abs=1e-11)
        assert math.fsum(x['event_posterior'].values())==pytest.approx(1.,abs=1e-11)
