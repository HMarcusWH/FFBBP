#!/usr/bin/env python3
"""B019 independent small-world, scaling and refusal campaign.

External scientific identification is NOT being tested. Data generator comes
from separately-authored E4 complete-transition reference and NumPy sampler.
Acceptance thresholds are deliberately fixed here prior to execution.
"""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import sys
import time
import hashlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import BudgetExceeded, Refusal, write_json,digest
from ffbbp.interacting_group import demo_model
from ffbbp.interacting_group_reference import independent_forward,independent_transition_events
from ffbbp.interacting_group_smc import JointGParticleFilter,ScalableInteractingGroupModel,JointGTransitionSampler
from verify_e4_interacting import draw
from ffbbp.multisensor_group import PhysicalEpoch

# Frozen and public to this verification runner; not post-hoc empirical power criteria.
TV_MAX=.32
TV_MEAN_MAX=.17
ABS_LOG_EVIDENCE_MAX=.38
ABS_LOG_EVIDENCE_MEAN_MAX=.13


def particle_error(model,epochs,count,seed,boost):
    ref=independent_forward(model,epochs,max_terms=300000,max_worlds=800)
    smc=JointGParticleFilter(model,particles=count,seed=seed,event_boost=boost,
                             max_total_draws=500000)
    output=smc.run(epochs)
    mass={}
    for part in smc.particle_state:mass[part.state]=mass.get(part.state,0.)+part.weight
    exact=ref['posterior']
    tv=.5*math.fsum(abs(mass.get(s,0.)-exact.get(s,0.)) for s in set(mass)|set(exact))
    le=abs(output['log_evidence_estimate']-ref['log_evidence'])
    return {'n':model.n,'epochs':len(epochs),'particles':count,'boost':boost,
            'tv':tv,'abs_log_evidence_error':le,'SMC_evidence':output['log_evidence_estimate'],
            'independent_evidence':ref['log_evidence'],
            'minimum_ESS':min(x['ess'] for x in output['trace']),
            'total_rejection_proposals':smc.sampler.draws,
            'split_marginal_final':output['group_event_posterior'][-1]['SPLIT'],
            'merge_marginal_final':output['group_event_posterior'][-1]['MERGE']}


def extended_model(n):
    x=asdict(demo_model())
    x['entity_ids']=tuple('slot-%02d'%i for i in range(n))
    x['birth_probability']=(.47,)*n
    x['survival_probability']=(.79,)*n
    x.update(population_coupling=.02,group_motion_coupling=.025,
             nongroup_motion_coupling=-.035)
    return ScalableInteractingGroupModel.from_dict(x)


def group_control():
    m=extended_model(3)
    old=(0,(0,1,0),((0,1,2),),(2,2,2))
    reference=independent_transition_events(m,old)
    event_prob={k:math.fsum(v for (state,event),v in reference.items() if event==k)
                for k in ('STAY','SPLIT','MERGE')}
    s=JointGTransitionSampler(m,seed=32109,event_boost=6.)
    N=50000
    estimates={k:0. for k in event_prob}
    for _ in range(N):
        d=s.sample(old)
        estimates[d.group_event]+=math.exp(d.log_p_over_q)/N
    err=max(abs(estimates[k]-event_prob[k]) for k in event_prob)
    return {'events_reference':event_prob,'importance_corrected':estimates,
            'max_event_probability_error':err,'sample_count':N,
            'split_present':event_prob['SPLIT']>0,'boost':6.,'pass':err<.025}


def campaign(cases=48,particles=2500,seed=20261013):
    start=time.monotonic()
    rows=[];refused=[]
    for j in range(cases):
        source_seed=seed+j
        m,epochs,truth=draw(source_seed)
        # E4 sampler emits its own oracle which never enters the inference function.
        boost=1. if j%2==0 else 3.0
        try:
            v=particle_error(m,epochs,particles,source_seed*3+11,boost)
        except BudgetExceeded as e:
            refused.append({'seed':source_seed,'reason':str(e)});continue
        v.update(seed=source_seed,truth_hash_sealed_not_input=digest(truth),
                 observation_hash=digest([asdict(x) for x in epochs]))
        rows.append(v)
    if not rows:raise AssertionError('no admitted exact-overlap worlds')
    tvmax=max(x['tv'] for x in rows);tvmean=math.fsum(x['tv'] for x in rows)/len(rows)
    lemax=max(x['abs_log_evidence_error'] for x in rows)
    lemean=math.fsum(x['abs_log_evidence_error'] for x in rows)/len(rows)
    stats={'admitted':len(rows),'budget_refusals':len(refused),
           'TV_max':tvmax,'TV_mean':tvmean,'log_evidence_abs_max':lemax,'log_evidence_abs_mean':lemean,
           'max_threshold':TV_MAX,'mean_threshold':TV_MEAN_MAX,
           'log_evidence_abs_max_threshold':ABS_LOG_EVIDENCE_MAX,
           'log_evidence_abs_mean_threshold':ABS_LOG_EVIDENCE_MEAN_MAX,
           'pass':tvmax<TV_MAX and tvmean<TV_MEAN_MAX and
                  lemax<ABS_LOG_EVIDENCE_MAX and lemean<ABS_LOG_EVIDENCE_MEAN_MAX}
    es=[]
    demo=Path(__file__).resolve().parents[1]/'examples/e4_interacting_groups/epochs.json'
    raw=json.loads(demo.read_text())
    for k in raw:es.append(PhysicalEpoch.from_dict(k))
    extended=[]
    for n in (4,6,8,12):
        m=extended_model(n)
        t=time.monotonic()
        f=JointGParticleFilter(m,particles=1500,seed=seed+n,max_total_draws=500000)
        x=f.run(es)
        extended.append({'slots':n,'particles':1500,'epochs':len(es),'seconds':time.monotonic()-t,
                         'log_evidence_estimate':x['log_evidence_estimate'],
                         'ESS_min':min(e['ess'] for e in x['trace']),
                         'worlds':x['posterior_worlds'],'rejection_draws':f.sampler.draws,
                         'population_acceptance':x['trace'][-1]['population_acceptance'],
                         'site_acceptance':x['trace'][-1]['motion_acceptance'],
                         'scope':'finite conditional G Monte Carlo, no exact n>3 reference'})
    control=group_control()
    refusal=False
    m=extended_model(12)
    try:JointGParticleFilter(m,particles=64,seed=8,max_total_draws=5).update(es[0])
    except BudgetExceeded:refusal=True
    if not refusal:raise AssertionError('B019 expected work budget refusal failed')
    overall=stats['pass'] and control['pass'] and refusal
    return {'schema':'FFBBP_B019_SMC_INDEPENDENT_SMALL_WORLD_CAMPAIGN_V1',
            'model_version':'2.0.0.post2.dev8','seed':seed,'requested_cases':cases,
            'particles_per_exact_case':particles,'small_world':stats,
            'rows':rows,'budget_refusals':refused,'extended':extended,
            'weighted_split_control':control,'failure_budget_refusal':refusal,
            'wall_seconds':time.monotonic()-start,'pass':overall,
            'evidence_scope':'FINITE_IN_MODEL_EXACT_OVERLAP_PLUS_BOUNDED_SCALING',
            'global_finite_sample_posterior_error_guarantee':False,
            'external_real_domain_validation':False,'claim':'SOFT_ONLY'}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=48)
    p.add_argument('--particles',type=int,default=2500)
    p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--out',required=True)
    a=p.parse_args()
    if not 1<=a.cases<=1000 or not 128<=a.particles<=50000:raise SystemExit('budget outside campaign limits')
    res=campaign(a.cases,a.particles,a.seed)
    write_json(a.out,res)
    print(json.dumps({k:v for k,v in res.items() if k not in ('rows','budget_refusals')},indent=2))
    if not res['pass']:raise SystemExit(2)

if __name__=='__main__':main()
