#!/usr/bin/env python3
"""Independent stochastic two-epoch E3/G oracle-vs-SMC numerical diagnostic.

This generator reimplements the one-ordinal field/population/Beta/site/extent
law with independent random draws, without invoking FFBBP transition sampler.
The oracle-only state never enters the estimator. Deterministic quadrature
performs full two-epoch history sum; results are numerical in-model tests, not
real-world discrimination, confidence bounds, or rigorous quadrature intervals.
"""
from __future__ import annotations
import argparse,math,random,json,sys
from dataclasses import asdict
from pathlib import Path
from ffbbp.common import digest,write_json,Refusal
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_group_bridge_temporal_reference import two_epoch_one_ordinal_reference
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity,GaussianPhysicalEpoch


def draw(rng,probs):
    z=rng.random()*math.fsum(probs)
    for j,p in enumerate(probs):
        z-=p
        if z<0:return j
    return len(probs)-1


def poisson(rng,rate):
    # Knuth for independent synthetic record generation; rate under small model cap.
    if rate==0:return 0
    p=1.;threshold=math.exp(-rate);k=0
    while p>threshold:
        k+=1;p*=rng.random()
        if k>80:raise ValueError('simulated Poisson count budget')
    return k-1


def site_prob(m,field,weights,row):
    b=m.group.base
    r=math.fsum(a*w for a,w in zip(b.field_values[field],weights))
    vals=[p*math.exp(b.field_motion_gain*r*(2*s/max(1,b.site_count-1)-1)) for s,p in enumerate(row)]
    z=math.fsum(vals)
    return [v/z for v in vals]


def _latent(rng,m,field,old):
    """Returns (site,extent,W); site, extent and continuous weights all sampled."""
    b=m.group.base
    params=m.group.beta_initial if old is None else tuple(
       (a+m.group.persistence[j]*old[2][j], c+m.group.persistence[j]*(1-old[2][j]))
       for j,(a,c) in enumerate(m.group.beta_initial))
    w=tuple(rng.betavariate(a,c) for a,c in params)
    sites=b.birth_site if old is None else b.motion_transition[old[0]]
    site=draw(rng,site_prob(m,field,w,sites))
    extent=draw(rng,m.extent_initial_by_site[site] if old is None else m.extent_transition_by_site[site][old[1]])
    return site,extent,w


def synthetic_world(m,world_id,seed):
    rng=random.Random(seed+world_id*28657)
    b=m.group.base
    field=draw(rng,b.field_initial)
    old=None;birth_counter=0;opportunities=[];oracle=[]
    for t in range(2):
        if t:field=draw(rng,b.field_transition[field])
        if old is not None:
            live=rng.random()<b.survival_by_site[old[0]]
            state=_latent(rng,m,field,old) if live else None
        elif birth_counter==0 and rng.random()<b.birth_rate/(1+b.birth_rate):
            state=_latent(rng,m,field,None);birth_counter+=1
        else:state=None
        old=state;oracle.append({'field':field,'state':state})
        ops=[]
        for src in sorted(m.observation.sensors):
            c=m.observation.sensors[src]
            available=rng.random()>.17
            marks=[]
            if available:
                # A target generates *multiple* iid Gaussian marks under a
                # Poisson return process; clutter is independent Poisson.
                if state is not None:
                    s,e,w=state;z=s*m.observation.E+e
                    response=math.fsum(a*wj for a,wj in zip(b.field_values[field],w))
                    rate=float(c['rates'][z])*math.exp(m.field_return_gain*response)
                    mu=float(c['means'][z][0]);std=math.sqrt(float(c['covariances'][z][0,0]))
                    for _ in range(poisson(rng,rate)):
                        marks.append((rng.gauss(mu,std),))
                gamma=float(c['clutter_rate']);cmu=float(c['clutter_mean'][0]);cstd=math.sqrt(float(c['clutter_covariance'][0,0]))
                for _ in range(poisson(rng,gamma)):
                    marks.append((rng.gauss(cmu,cstd),))
            status='ACTIVE' if available else 'UNAVAILABLE'
            h=digest(['raw-synthetic',seed,world_id,t,src])
            ops.append(GaussianSensorOpportunity(t,src,f'event-{world_id}-{t}-{src}',
                     digest(['source',world_id,t,src]),t+.5,tuple(marks),status=status,
                     raw_origin_sha256=h))
        opportunities.append(GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(ops)))
    # oracle deliberately returned as distinct object and NEVER passed into solver.
    return opportunities,oracle


def run(*,cases=24,particles=2500,order=5,seed=20261013,out=None):
    m=demo_model(max_live=1,max_ever_born=1)
    if not 1<=cases<=256:raise Refusal('bounded temporal campaign requires 1..256 cases')
    rows=[];failures=[];counts={'multi_return_worlds':0,'unavailable_worlds':0,'birth_later_worlds':0,'survive_worlds':0}
    for index in range(cases):
        e,truth=synthetic_world(m,index,seed)
        hasmarks=any(len(op.marks)>1 for ep in e for op in ep.opportunities)
        counts['multi_return_worlds']+=int(hasmarks)
        counts['unavailable_worlds']+=int(any(op.status=='UNAVAILABLE' for ep in e for op in ep.opportunities))
        counts['birth_later_worlds']+=int(truth[0]['state'] is None and truth[1]['state'] is not None)
        counts['survive_worlds']+=int(all(x['state'] is not None for x in truth))
        ref=two_epoch_one_ordinal_reference(m,e,order=order)
        approx=GaussianGroupBridgeSMC(m,particles=particles,seed=seed+index*983).run(e)
        errors={'log_evidence':abs(approx['log_evidence_estimate']-ref['log_evidence']),
                'cardinality_end':abs(approx['cardinality_posterior']['1']-ref['p_present_epoch1']),
                'field_end':max(abs(approx['field_posterior'][str(j)]-v) for j,v in enumerate(ref['field_epoch1'].values())),
                'weight_mean_end':max(abs(x-y) for x,y in zip(
                    approx['continuous_influence_posteriors']['0']['mean_given_present'],
                    ref['w_epoch1_mean_given_present'])) if ref['w_epoch1_mean_given_present'] and '0' in approx['continuous_influence_posteriors'] else None}
        # Fixed engineering tolerances, not probabilistic/accuracy certificates.
        limits={'log_evidence':.33,'cardinality_end':.16,'field_end':.16,'weight_mean_end':.16}
        ok=all(v is None or v<=limits[k] for k,v in errors.items())
        if not ok:failures.append(index)
        rows.append({'case':index,'observation_digest':digest([ep.to_dict() for ep in e]),
                     'oracle_truth_sealed_separately':True,
                     'reference_order':order,'quadrature_certified':False,
                     'reference_terms':ref['evaluated_terms'],'errors':errors,
                     'ess_end':approx['trace'][-1]['ess'],'status':'PASS' if ok else 'FAIL'})
    summary={'schema':'FFBBP_E3_G_TWO_EPOCH_QUADRATURE_CAMPAIGN_V1',
             'claim':'SOFT_ONLY','seed':seed,'particles':particles,'worlds':cases,
             'reference':'independent two-epoch Gauss-Jacobi complete-history numeric quadrature',
             'test_limits':{'abs_log_evidence':.33,'abs_cardinality_end':.16,'abs_field_end':.16,'abs_weight_end':.16},
             'pass_count':cases-len(failures),'fail_count':len(failures),'fail_case_ids':failures,
             'generator_event_counts':counts,
             'max_log_evidence_error':max(r['errors']['log_evidence'] for r in rows),
             'max_cardinality_error':max(r['errors']['cardinality_end'] for r in rows),
             'mean_abs_log_evidence_error':sum(r['errors']['log_evidence'] for r in rows)/len(rows),
             'complete_cases':rows,
             'scientific_limitations':['in-model generator and estimator share specification but not sampling code',
                'quadrature is not rigorous interval bound',
                'one ordinal only; no 2+ entity multiepoch interaction oracle',
                'SMC error is empirical not certified; no real-world mechanism inference']}
    if out:write_json(out,summary)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cases',type=int,default=24)
    p.add_argument('--particles',type=int,default=2500)
    p.add_argument('--order',type=int,default=5);p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--out',required=True);a=p.parse_args()
    res=run(cases=a.cases,particles=a.particles,order=a.order,seed=a.seed,out=a.out)
    print(json.dumps({k:res[k] for k in ('pass_count','fail_count','worlds','max_log_evidence_error','max_cardinality_error','generator_event_counts')},indent=2))
    raise SystemExit(0 if res['fail_count']==0 else 2)
