"""E3 cluster-PMBM tests: independent Janossy and analytic laws, failure paths."""
import copy
import math
from dataclasses import replace
import numpy as np
import pytest

from ffbbp.common import Budget, BudgetExceeded, Refusal, digest
from ffbbp.gaussian_model import GaussianModel, gaussian_example
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity as O, GaussianPhysicalEpoch as E
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile as P, likelihood_a, likelihood_b
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM, marginalize_markov_nuisance_pmbm
from ffbbp.temporal_sensor_nuisance import FiniteMarkovSensorBias as N, nuisance_marginal
from ffbbp.multireturn_count_pgf import count_pmf_prefix

B = Budget(max_hypotheses=None,history_lag=None,max_associations=300000,
           max_reference_terms=300000,timeout_seconds=20)

def op(t, sensor, marks=(), **kwargs):
    d=dict(epoch=t,sensor_id=sensor,event_id=f'{t}/{sensor}',source_sha256=digest(['raw',t,sensor]),
           event_time=t+.5,marks=tuple(tuple(float(q) for q in row) for row in marks))
    d.update(kwargs)
    return O(**d)

def epochs(*rows):
    return tuple(E(t,float(t),float(t+1),tuple(r)) for t,r in enumerate(rows))

def check(m,e,f,p,b=B):
    a=likelihood_a(m,e,f,p,b);r=likelihood_b(m,e,f,p,b)
    instance=GaussianClusterPMBM(m,p,b)
    result=instance.run_epochs(e,f)
    assert result['log_evidence']==pytest.approx(a['log_evidence'],abs=1e-9)
    assert result['log_evidence']==pytest.approx(r['log_evidence'],abs=1e-9)
    assert result['numerical_scope']=='BOUNDED_CONDITIONAL_GAUSSIAN_PPP_MBM_BINARY64'
    assert result['scientific_claim']=='SOFT_ONLY'
    assert len(instance.ledger)==len(e)
    return instance,a,r


def test_two_same_sensor_returns_may_share_one_target():
    m=gaussian_example();e=epochs([op(0,'A',[(.2,),(-.1,)])]);f=np.zeros((1,1));p=P({'0/A':1.1})
    inst,a,_=check(m,e,f,p)
    assert any(len(tr.detections)==2 for hyp in inst.hypotheses for tr in hyp.tracks)
    assert a['target_block_weights']['3']>0


def test_empty_scan_poisson_compound_normalizer_and_undetected_PPP():
    m=gaussian_example();e=epochs([op(0,'A')]);f=np.zeros((1,1));p=P({'0/A':.8})
    inst,a,_=check(m,e,f,p)
    beta=float(np.sum(m.parameters(0,f[0])['beta']))
    expected=-beta*(-math.expm1(-.8))-m.clutter_rate
    assert inst.log_evidence==pytest.approx(expected,abs=1e-13)
    assert inst.summary()['live_ppp_intensity']==pytest.approx(beta*math.exp(-.8),abs=1e-13)
    assert count_pmf_prefix(beta,.8,m.clutter_rate,0)[0]==pytest.approx(math.exp(expected),abs=1e-13)


def test_unavailable_no_observation_void_and_active_empty_penalizes():
    m=gaussian_example();f=np.zeros((1,1));off=op(0,'A',status='UNAVAILABLE')
    inst,_,_=check(m,epochs([off]),f,P({}))
    assert inst.log_evidence==pytest.approx(0.,abs=1e-12)
    active,_,_=check(m,epochs([op(0,'A')]),f,P({'0/A':1.2}))
    assert active.log_evidence<0


def test_zero_return_rate_means_clutter_only_with_one_mark():
    m=gaussian_example();e=epochs([op(0,'A',[(.2,)])]);f=np.zeros((1,1));p=P({'0/A':0.})
    inst,a,_=check(m,e,f,p)
    assert all(not hyp.tracks for hyp in inst.hypotheses)
    assert a['target_block_weights']['1']==0.


def test_zero_clutter_forces_one_or_more_objects():
    m0=gaussian_example();s=m0.to_dict();s['id']='zero-clutter-multi-return';s['clutter_rate']=0.
    m=GaussianModel(s);e=epochs([op(0,'A',[(.1,),(.3,)])]);p=P({'0/A':1.})
    inst,_,_=check(m,e,np.zeros((1,1)),p)
    assert all(len(h.tracks)>=1 for h in inst.hypotheses)
    assert all(all(abs(tr.existence-1.)<1e-14 for tr in h.tracks) for h in inst.hypotheses)


def test_two_same_time_sensors_no_extra_physical_prediction():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)]),op(0,'B',[(.2,)])],
                                 [op(1,'A',[(-.1,)]),op(1,'B')]);p=P({f'{t}/{sensor}':.8 for t in (0,1) for sensor in ('A','B')})
    inst,_,_=check(m,e,np.zeros((2,1)),p)
    assert [v['epoch'] for v in inst.ledger]==[0,1]
    assert all(v['active_opportunities']==2 for v in inst.ledger)
    assert all(c.end<=1 for c in inst.ppp)


def test_field_dependent_return_rate_references_and_pmbm():
    m=gaussian_example();e=epochs([op(0,'A',[(.4,),(.2,)]),op(0,'B',[(-.2,)])],
                                  [op(1,'A',[(.1,)]),op(1,'B')])
    p=P({'0/A':1.,'0/B':.5,'1/A':.8,'1/B':.3},{'0/A':(.3,),'1/B':(-.2,)})
    inst,_,_=check(m,e,np.asarray([[-.4],[.6]]),p)
    assert inst.summary()['global_hypotheses']>0


def test_mark_and_opportunity_order_canonical():
    m=gaussian_example();a=op(0,'A',[(.2,),(-.3,)]);b=op(0,'B',[(.4,)])
    p=P({'0/A':.5,'0/B':1.2});f=np.zeros((1,1))
    l=check(m,epochs([a,b]),f,p)[0]
    r=check(m,epochs([b,replace(a,marks=((- .3,),(.2,)))]),f,p)[0]
    assert l.log_evidence==pytest.approx(r.log_evidence,abs=1e-13)


def test_exact_posterior_detected_track_count_no_clutter():
    from ffbbp.gaussian_multireturn_reference import detected_target_count_posterior
    m0=gaussian_example();s=m0.to_dict();s['id']='count-marginal';s['clutter_rate']=0.
    m=GaussianModel(s);e=epochs([op(0,'A',[(.1,),(.4,)])]);p=P({'0/A':1.1});f=np.zeros((1,1))
    inst,a,_=check(m,e,f,p)
    r=detected_target_count_posterior(a)['probability_detected_target_count']
    posterior=np.zeros(len(r))
    for hyp in inst.hypotheses:
        posterior[len(hyp.tracks)]+=hyp.weight
    assert np.allclose(posterior,r,rtol=0,atol=1e-12)


def test_birth_component_covariance_retained_and_smoothing_horizon():
    m=gaussian_example();e=epochs([op(0,'A',[(.2,)])],[op(1,'A',[(.3,)])]);p=P({'0/A':.9,'1/A':.7})
    inst,_,_=check(m,e,np.zeros((2,1)),p)
    assert any(c.covariance.shape[0]>m.X for h in inst.hypotheses for t in h.tracks for c in t.components if c.end==1 and c.birth==0)
    assert inst.summary()['history_lag'] is None


def test_old_tracks_can_emit_multiple_marks_in_next_epoch():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)])],[op(1,'A',[(.2,),(.3,)])]);p=P({'0/A':1.,'1/A':1.})
    inst,_,_=check(m,e,np.zeros((2,1)),p)
    assert any(len(tr.detections)==3 for h in inst.hypotheses for tr in h.tracks)


def test_missed_track_existence_and_undetected_physical_survival():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)])],[op(1,'A')]);p=P({'0/A':.7,'1/A':.4})
    inst,_,_=check(m,e,np.zeros((2,1)),p)
    assert any(len(h.tracks) for h in inst.hypotheses)
    assert all(0<=tr.existence<=1 for h in inst.hypotheses for tr in h.tracks)


def test_checkpoint_replays_exact_and_cannot_claim_external_authenticity():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,),(.2,)])]);p=P({'0/A':.9});f=np.zeros((1,1))
    inst,_,_=check(m,e,f,p)
    ckpt=inst.checkpoint()
    resumed=GaussianClusterPMBM.verify_checkpoint(m,p,ckpt,B)
    assert resumed.state_dict()==inst.state_dict()
    mutated=copy.deepcopy(ckpt);mutated['state_digest']='a'*64
    with pytest.raises(Refusal,match='replay'):
        GaussianClusterPMBM.verify_checkpoint(m,p,mutated,B)
    mutated=copy.deepcopy(ckpt);mutated['return_profile_digest']='b'*64
    with pytest.raises(Refusal,match='identity'):
        GaussianClusterPMBM.verify_checkpoint(m,p,mutated,B)


def test_incremental_prefix_accepts_predeclared_future_sensor_laws():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)])],[op(1,'A',[(.3,)])]);p=P({'0/A':.9,'1/A':.6})
    f=np.zeros((2,1));inst=GaussianClusterPMBM(m,p,B)
    inst.update_batch(e[0],f[0]);assert inst.epoch==0
    inst.update_batch(e[1],f[1]);assert inst.epoch==1
    assert inst.log_evidence==pytest.approx(likelihood_a(m,e,f,p,B)['log_evidence'],abs=1e-12)


def test_budget_exhaustion_is_atomic_for_an_epoch():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,),(.2,)])]);p=P({'0/A':.8})
    b=Budget(max_hypotheses=None,history_lag=None,max_associations=1,timeout_seconds=15)
    inst=GaussianClusterPMBM(m,p,b)
    before=copy.deepcopy(inst.state_dict())
    with pytest.raises(BudgetExceeded):inst.update_batch(e[0],np.zeros(1))
    assert inst.state_dict()==before


def test_whole_run_failure_is_atomic_even_after_earlier_epoch():
    m=gaussian_example();raw=digest('shared-origin')
    e=epochs([op(0,'A',[(.1,)],raw_origin_sha256=raw)],
             [op(1,'A',[(.2,)],raw_origin_sha256=raw)])
    p=P({'0/A':.8,'1/A':.9});inst=GaussianClusterPMBM(m,p,B)
    with pytest.raises(Refusal,match='duplicate'):
        inst.run_epochs(e,np.zeros((2,1)))
    assert inst.epoch==-1 and not inst.ledger and not inst.ppp


def test_empty_model_registry_or_bad_source_refused():
    m=gaussian_example();f=np.zeros((1,1));e=epochs([op(0,'A',[(.1,)])])
    with pytest.raises(Refusal): GaussianClusterPMBM(m,P({}),B).run_epochs(e,f)
    with pytest.raises(Refusal): GaussianClusterPMBM(m,P({'0/A':.1,'1/B':.1}),B).run_epochs(e,f)
    with pytest.raises(Refusal): GaussianClusterPMBM(m,P({'0/A':.9}),B).update_batch(e[0],np.zeros(2))


def test_duplicate_raw_sources_cross_sensor_refused():
    shared=digest('one-physical-image')
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)],raw_origin_sha256=shared),
                                  op(0,'B',[(.2,)],raw_origin_sha256=shared)])
    with pytest.raises(Refusal,match='duplicate'):
        GaussianClusterPMBM(m,P({'0/A':1.,'0/B':.8}),B).run_epochs(e,np.zeros((1,1)))


def test_unknown_or_misclocked_sensor_refused():
    m=gaussian_example();p=P({'0/A':.5})
    with pytest.raises(Refusal): GaussianClusterPMBM(m,p,B).run_epochs(epochs([op(0,'A',status='UNKNOWN')]),np.zeros((1,1)))
    with pytest.raises(Refusal): GaussianClusterPMBM(m,p,B).run_epochs(epochs([op(0,'A',clock_lower=-.1)]),np.zeros((1,1)))


def test_poisson_vs_bernoulli_profile_not_silently_interchangeable():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)])]);p=P({'0/A':.4})
    with pytest.raises(Refusal,match='detection_scale'):
        GaussianClusterPMBM(m,p,B).run_epochs(epochs([op(0,'A',[(.1,)],detection_scale=.5)]),np.zeros((1,1)))
    m_spec=m.to_dict();m_spec['id']='unused-bernoulli-det';m_spec['detection']=0.;m_spec['detection_response']=[0.]
    alternative=GaussianModel(m_spec)
    inst,_,_=check(alternative,e,np.zeros((1,1)),p)
    assert any(h.tracks for h in inst.hypotheses)


def test_unsupported_direct_state_import_refused():
    with pytest.raises(Refusal,match='unsupported'):
        GaussianClusterPMBM.from_state(None,{})


def test_truncation_reports_not_global_error_certificate():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,),(.2,),(.3,)])]);p=P({'0/A':.8})
    b=Budget(max_hypotheses=2,history_lag=None,max_associations=500000,timeout_seconds=20)
    inst=GaussianClusterPMBM(m,p,b);out=inst.run_epochs(e,np.zeros((1,1)))
    assert len(inst.hypotheses)==2
    assert out['represented_hypotheses_untruncated'] is False
    assert inst.ledger[0]['discarded_mass_this_update']>0
    # Locally exact predictive evidence at this epoch, despite stored posterior truncation.
    assert inst.log_evidence==pytest.approx(likelihood_a(m,e,np.zeros((1,1)),p,B)['log_evidence'],abs=1e-12)


@pytest.mark.parametrize('seed',range(12))
def test_independent_continuous_world_generator_three_way(seed):
    from scripts.verify_e3_multireturn import world
    m,e,f,p,_,truth=world(840133+seed,1+seed%3,1+seed%2,False)
    if sum(len(o.marks) for t in e for o in t.opportunities)>6:
        with pytest.raises(BudgetExceeded):GaussianClusterPMBM(m,p,B).run_epochs(e,f)
    else:
        inst,a,b=check(m,e,f,p)
        assert abs(inst.log_evidence-a['log_evidence'])<1e-8


def test_markov_nuisance_path_mixture_preserves_correlated_temporal_uncertainty():
    m=gaussian_example();e=epochs([op(0,'A',[(.1,)]),op(0,'B',[(.2,)])],
                                 [op(1,'A',[(.3,)]),op(1,'B',[(.4,)])]);f=np.zeros((2,1))
    p=P({'0/A':.8,'0/B':.6,'1/A':.9,'1/B':.7})
    n=N((.5,.5),((.95,.05),(.05,.95)),{'A':((-.2,),(.3,)),'B':((-.2,),(.3,))})
    a=nuisance_marginal(m,e,f,p,n,budget=B)
    c=marginalize_markov_nuisance_pmbm(m,e,f,p,n,budget=B)
    assert c['log_evidence']==pytest.approx(a['log_evidence'],abs=1e-10)
    assert np.allclose(c['nuisance_state_posterior'],a['nuisance_state_posterior'],atol=1e-10,rtol=0)
    assert sum(item['posterior_weight'] for item in c['path_evidence'])==pytest.approx(1.)
    assert c['single_collapsed_pmbm'] is False


def test_invalid_nuisance_path_budget_refuses():
    m=gaussian_example();e=epochs([op(0,'A')],[op(1,'A')],[op(2,'A')],[op(3,'A')]);f=np.zeros((4,1))
    p=P({f'{i}/A':.1 for i in range(4)})
    n=N((.25,)*4,((.25,)*4,)*4,{'A':((0.,),(.1,),(.2,),(.3,))})
    with pytest.raises(BudgetExceeded):marginalize_markov_nuisance_pmbm(m,e,f,p,n,budget=B)


def test_detected_count_posterior_matches_reference_with_clutter():
    from ffbbp.gaussian_multireturn_reference import detected_target_count_posterior
    m=gaussian_example();e=epochs([op(0,'A',[(.1,),(.4,)])]);f=np.zeros((1,1));p=P({'0/A':.8})
    inst,a,_=check(m,e,f,p)
    r=detected_target_count_posterior(a)['probability_detected_target_count']
    out=np.zeros(len(r))
    for hyp in inst.hypotheses:
        assert all(tr.existence==pytest.approx(1.) for tr in hyp.tracks)
        out[len(hyp.tracks)]+=hyp.weight
    assert np.allclose(out,r,atol=1e-12,rtol=0)


def test_final_profile_unknown_active_future_cannot_be_silently_omitted():
    m=gaussian_example();e=epochs([op(0,'A')]);f=np.zeros((1,1))
    # A complete run must refuse surplus declared model opportunities, not
    # silently drop their intensity identity at the output boundary.
    instance=GaussianClusterPMBM(m,P({'0/A':.8,'1/B':.3}),B)
    before=instance.state_dict()
    with pytest.raises(Refusal,match='registry'):
        instance.run_epochs(e,f)
    assert instance.state_dict()==before

@pytest.mark.parametrize('sensor_nuisance',[False,True])
def test_cli_three_way_real_example_and_no_hard_claim(tmp_path,sensor_nuisance):
    from ffbbp.cli import main
    from pathlib import Path
    import json
    base=Path(__file__).resolve().parents[1]/'examples/e3_cluster_pmbm'
    out=tmp_path/'result.json'
    args=['gaussian-multireturn-pmbm',
          '--model',str(base/'model.json'),
          '--epochs-json',str(base/'epochs.json'),
          '--field-path',str(base/'field_path.json'),
          '--return-profile',str(base/'return_profile.json'),
          '--verify-three-way','--out',str(out)]
    if sensor_nuisance:
        args.extend(['--sensor-nuisance',str(base/'sensor_nuisance.json')])
    else:
        args.extend(['--checkpoint-out',str(tmp_path/'checkpoint.json')])
    assert main(args)==0
    result=json.loads(out.read_text())
    assert max(result['independent_likelihood_references'].values())-min(result['independent_likelihood_references'].values())<1e-10
    assert result['scientific_claim']=='SOFT_ONLY'
    if not sensor_nuisance:
        assert (tmp_path/'checkpoint.json').is_file()


def test_checkpoint_json_schema_and_negative_tamper():
    import json
    from jsonschema import Draft202012Validator,ValidationError
    from pathlib import Path
    schema=json.loads((Path(__file__).resolve().parents[1]/'schemas/e3_cluster_pmbm/checkpoint.schema.json').read_text())
    Draft202012Validator.check_schema(schema)
    m=gaussian_example(); e=epochs([op(0,'A',[(.1,)])]);p=P({'0/A':.5});inst=GaussianClusterPMBM(m,p,B)
    inst.run_epochs(e,np.zeros((1,1)))
    ckpt=inst.checkpoint();Draft202012Validator(schema).validate(ckpt)
    mutant={**ckpt,'scientific_claim':'FULL_APPROVED'}
    with pytest.raises(ValidationError):Draft202012Validator(schema).validate(mutant)


def test_empty_epoch_sequence_refuses_instead_of_reporting_prior_as_data():
    with pytest.raises(Refusal,match='one to four'):
        GaussianClusterPMBM(gaussian_example(),P({}),B).run_epochs([],[])
