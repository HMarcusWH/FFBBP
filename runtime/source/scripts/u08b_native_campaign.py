#!/usr/bin/env python3
"""Actual native PyG parity, multi-epoch replay, and fixed-particle study.

No training, checkpoint quality, real observations or overall error certificate.
Run in its own process; dependencies are pinned and loaded only after checking.
"""
from dataclasses import replace, asdict
from pathlib import Path
import argparse, json, math, time
from statistics import mean
from ffbbp.common import Refusal, canonical, digest, write_json
from ffbbp.u08b_native_graph import admit_native, dense_parity
from ffbbp.u05_joint import demo_model, JointEpoch, CountOpportunity, OperatorOpportunity, joint_likelihood
from ffbbp.multisensor_group import PhysicalEpoch, ObservationOpportunity
from ffbbp.u06c_filter import CorrectedCoupledGroupFilter
from ffbbp.u06c_proposals import ProposalSpec, FiniteProposalSampler
from ffbbp_research_reference.u05_joint_reference import discrete_full_history

SEEDS = (101,211,307,401)
PARTICLES = (100,400,1200)
MODES = ('PRIOR','LIKELIHOOD_GUIDED','NATIVE_PYG_RESEARCH')


def event(t):
    h=ObservationOpportunity('A',f'u08b-H-{t}','ACTIVE',(1,) if t==0 else (0,),source_sha256=digest(['u08b-H',t]))
    c=CountOpportunity('C',f'u08b-C-{t}','ACTIVE',1 if t==0 else 0,.7,digest(['u08b-C',t]))
    o=OperatorOpportunity('O',f'u08b-O-{t}','ACTIVE',.4 if t==0 else -.25,.5,digest(['u08b-O',t]))
    return JointEpoch(PhysicalEpoch(t,float(t),(h,)),c,o)


def execute(out, *, study=True):
    out.mkdir(parents=True,exist_ok=False)
    contract={'schema':'U08B_NATIVE_EXECUTION_CONTRACT_V1','seeds':SEEDS,'particle_budgets':PARTICLES,
              'modes':MODES,'graph_seed':17,'dense_logit_tolerance':2e-6,
              'reference':'EXHAUSTIVE_B016_BINARY64_TWO_EPOCH',
              'strictly_equal_compute':False,'performance_superiority_gate':False,
              'production_authorized':False}
    write_json(out/'FROZEN_CONTRACT.json',contract)
    env=admit_native(allow_master_ci=True)
    import torch
    from ffbbp.u06b_native_adapters import native_pyg_logits
    model=demo_model(continuous=False,max_live=2,max_ever_born=2)
    epochs=(event(0),event(1))
    original=tuple(model.group.transition_events(None,max_terms=2000))
    worlds=[s for s,e,p in original if p>0]
    parities=[dense_parity(model,worlds,seed=seed) for seed in (0,17,99)]
    with torch.random.fork_rng(devices=[]):
        forward=native_pyg_logits(model,worlds,seed=17,allow_untrained_research=True)['graph_logits']
        reverse=native_pyg_logits(model,list(reversed(worlds)),seed=17,allow_untrained_research=True)['graph_logits']
        singleton=native_pyg_logits(model,[worlds[0]],seed=17,allow_untrained_research=True)['graph_logits'][0]
    permutation_error=max(abs(a-b) for a,b in zip(forward,reversed(reverse)))
    singleton_error=abs(singleton-forward[0])
    assert permutation_error<2e-6 and singleton_error<2e-6
    spec=ProposalSpec(finite_kind='NATIVE_PYG_RESEARCH')
    sampler=FiniteProposalSampler(model,spec=spec,seed=19)
    sampler.set_epoch(epochs[0])
    before=torch.random.get_rng_state().clone()
    states,q=sampler.support(None)
    assert torch.equal(before,torch.random.get_rng_state())
    original_z=math.fsum(p*joint_likelihood(model,s,epochs[0]) for s,e,p in original)
    corrected_z=math.fsum(qi*(p*joint_likelihood(model,s,epochs[0])/qi) for (s,e,p),qi in zip(states,q))
    assert abs(original_z-corrected_z)<1e-14 and all(x>0 for x in q)
    assert len(states)==len(original) and abs(math.fsum(q)-1)<1e-12
    f=CorrectedCoupledGroupFilter(model,particles=400,seed=11,proposal=spec)
    initial=f.run(epochs)
    repeated=CorrectedCoupledGroupFilter(model,particles=400,seed=11,proposal=spec).run(epochs)
    assert canonical(initial)==canonical(repeated)
    changed=replace(epochs[0].c,count=2,revision=1,source_sha256=digest('u08b-count-correction'))
    f.correct(changed.source_id,changed.event_id,changed)
    clean=CorrectedCoupledGroupFilter(model,particles=400,seed=11,proposal=spec).run((replace(epochs[0],c=changed),epochs[1]))
    assert f.result()['posterior_sample_digest']==clean['posterior_sample_digest']
    assert f.result()['log_evidence_estimate']==clean['log_evidence_estimate']
    revision_digests=[initial['posterior_sample_digest'],f.result()['posterior_sample_digest']]
    for status,count,revision in [('UNAVAILABLE',None,2),('ACTIVE',2,3)]:
        changed=replace(changed,status=status,count=count,exposure=0. if status=='UNAVAILABLE' else .7,revision=revision,source_sha256=digest(['u08b',status,revision]))
        f.correct(changed.source_id,changed.event_id,changed)
        fresh=CorrectedCoupledGroupFilter(model,particles=400,seed=11,proposal=spec).run((replace(epochs[0],c=changed),epochs[1]))
        assert f.result()['posterior_sample_digest']==fresh['posterior_sample_digest']
        revision_digests.append(f.result()['posterior_sample_digest'])
    long=CorrectedCoupledGroupFilter(model,particles=100,seed=29,proposal=spec,max_epochs=4)
    longer=long.run(tuple(event(t) for t in range(4)))
    for t,layer in enumerate(long.layers):
        assert all((p.ancestor is None if t==0 else 0<=p.ancestor<100) for p in layer)
    protected=digest(long.result())
    try:long.update(event(4))
    except Refusal:pass
    else:raise AssertionError('horizon not refused')
    assert digest(long.result())==protected
    try:CorrectedCoupledGroupFilter(demo_model(continuous=True,max_live=1,max_ever_born=1),particles=40,proposal=spec)
    except Refusal:pass
    else:raise AssertionError('native graph accepted as continuous density')
    runtime={'schema':'U08B_ACTUAL_NATIVE_GRAPH_ACCEPTANCE_V1','environment':env,
             'support_terms':len(states),'parities':parities,'permutation_error':permutation_error,
             'singleton_error':singleton_error,'original_evidence':original_z,'importance_corrected_evidence':corrected_z,
             'minimum_proposal_probability':min(q),'proposal_probability_sum':math.fsum(q),
             'torch_rng_restored':True,'initial_result':initial,'replay_identical':True,
             'corrected_source_replay_identical':True,'revision_posterior_digests':revision_digests,
             'four_epoch_result':longer,'four_epoch_ancestor_links_checked':True,
             'failed_horizon_update_restored':True,'continuous_native_graph_refused':True,
             'native_executed_here':True,'inherited_scope_flags_preserved':True,
             'trained_checkpoint':False,'overall_u06_complete':False,'programme_release':'DENY_FULL_RELEASE'}
    write_json(out/'NATIVE_ACCEPTANCE.json',runtime)
    if study:
        reference=discrete_full_history(model,epochs)
        write_json(out/'FINITE_REFERENCE.json',reference)
        runs=[]
        for n in PARTICLES:
            for mode in MODES:
                for seed in SEEDS:
                    cpu=time.process_time();wall=time.perf_counter()
                    result=CorrectedCoupledGroupFilter(model,particles=n,seed=seed,
                         proposal=ProposalSpec(finite_kind=mode)).run(epochs)
                    row={'particles':n,'method':mode,'seed':seed,'cpu_seconds':time.process_time()-cpu,
                         'wall_seconds':time.perf_counter()-wall,
                         'absolute_log_evidence_error':abs(result['log_evidence_estimate']-reference['log_evidence']),
                         'max_smoothed_population_mean_error':max(abs(a['mean_population']-b['expected_population'])
                            for a,b in zip(result['smoothing']['rows'],reference['smoothed'])),
                         'work':result['proposal_work'],'result_digest':digest(result)}
                    runs.append(row)
        summaries=[{'particles':n,'method':method,'seeds':len(SEEDS),
                     **{k:mean(row[k] for row in runs if row['particles']==n and row['method']==method)
                        for k in ('cpu_seconds','wall_seconds','absolute_log_evidence_error','max_smoothed_population_mean_error')}}
                    for n in PARTICLES for method in MODES]
        write_json(out/'ACCURACY_COST.json',{'schema':'U08B_NATIVE_GRAPH_FIXED_PARTICLE_STUDY_V1','runs':runs,
                    'summary':summaries,'contract':contract,'reference':reference,
                    'strictly_matched_resource':False,'trained_graph_advantage':False,
                    'scientific_validation':False,'global_error_certificate':False})
    return runtime

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);parser.add_argument('--no-study',action='store_true')
    args=parser.parse_args();result=execute(Path(args.out),study=not args.no_study)
    print(json.dumps({'accepted_native_execution':True,'pyg':result['environment']['pyg'],
                      'support_terms':result['support_terms'],'max_dense_error':max(x['max_abs_logit_error'] for x in result['parities'])}))
