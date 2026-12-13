#!/usr/bin/env python3
"""Adversarial order/correction/restart audit for E3/G SQLite group journal.

These cases check deterministic replay, atomic factor custody, and source
correctness under a fixed SMC random seed; they are NOT independent Bayesian
posterior tests or scientific field-mechanism validation.
"""
from __future__ import annotations
from pathlib import Path
from dataclasses import replace
from tempfile import TemporaryDirectory
import argparse,json,random,hashlib,math
from ffbbp.common import digest,write_json,Refusal
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_group_bridge_durable import DurableGaussianGroupSession
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity


def make_ops(case_id,seed):
    rng=random.Random(seed+int(case_id)*9551);op=[]
    for t in range(2):
        for src in ('A','B'):
            status='UNAVAILABLE' if rng.random()<.23 else 'ACTIVE'
            marks=tuple((rng.gauss(t*.3,.8),) for _ in range(rng.randrange(3) if status=='ACTIVE' else 0))
            op.append(GaussianSensorOpportunity(t,src,f'journal-source-{case_id}-{t}-{src}',
                      digest(['bytes',case_id,t,src,0]),t+.5,marks,status,
                      raw_origin_sha256=digest(['raw',case_id,t,src])))
    return op


def run_case(case_id,model,seed,particle_count,root):
    originals=make_ops(case_id,seed)
    corrected=replace(originals[0],marks=((.07*case_id,),(.8,)),status='ACTIVE',revision=1,
                      source_sha256=digest(['bytes',case_id,0,'A',1]))
    results=[];heads=[]
    for variant,order in enumerate(((0,1,2,3),(3,1,0,2))):
        path=root/f'{case_id}_{variant}.sqlite'
        with DurableGaussianGroupSession(path,model,[(0,1),(1,2)],particles=particle_count,
                        seed=seed+case_id,max_marks=15,max_operations=8) as session:
            for k,which in enumerate(order):
                session.apply(originals[which],expected_generation=k)
            session.apply(corrected,expected_generation=4,expected_revision=0)
            verdict=session.verify(deep=True)
            snap=session.latest()
            assert verdict['generation']==5 and snap['observed_source_factors']==4
            results.append(snap);heads.append(verdict['journal_head'])
        # Independently reopen as a separate session object: the full SQLite
        # committed journal reanalyses every prefix and recomputes full cloud.
        with DurableGaussianGroupSession(path,model,[(0,1),(1,2)],particles=particle_count,
                        seed=seed+case_id,max_marks=15,max_operations=8) as restarted:
            assert restarted.latest()==snap
            assert restarted.verify(deep=True)['generation']==5
    assert results[0]['posterior']==results[1]['posterior']
    assert results[0]['particle_cloud']==results[1]['particle_cloud']
    assert results[0]['source_ledger_digest']==results[1]['source_ledger_digest']
    assert heads[0]!=heads[1]
    return {'case_id':case_id,'status':'PASS','final_posterior_digest':digest(results[0]['posterior']),
            'final_particle_cloud_digest':digest(results[0]['particle_cloud']),
            'final_source_factor_count':4,'journal_gen':5,'distinct_audit_heads':True}


def run(*,cases=12,particles=48,seed=20261013,out=None):
    if type(cases) is not int or not 1<=cases<=100 or type(particles) is not int or not 1<=particles<=1000:
        raise Refusal('durable campaign bounds')
    model=demo_model(max_live=2,max_ever_born=3)
    rows=[];fail=[]
    with TemporaryDirectory(prefix='ffbbp_e3g_durable_') as tmp:
        root=Path(tmp)
        for i in range(cases):
            try:rows.append(run_case(i,model,seed,particles,root))
            except Exception as exc:
                fail.append({'case':i,'error_type':type(exc).__name__,'reason':str(exc)})
                rows.append({'case_id':i,'status':'FAIL'})
    report={'schema':'FFBBP_E3_G_DURABLE_SOURCE_REPLAY_CAMPAIGN_V1','claim':'SOFT_ONLY',
        'cases':cases,'passed':cases-len(fail),'failed':len(fail),'failures':fail,
        'particle_count':particles,'seed':seed,'comparison':'chronological-vs-permuted-arrival + correction + cold SQLite reopen',
        'scope':'bounded fixed-horizon deterministic particle journal, not exact posterior or remote source authentication',
        'records':rows,'limitations':['not externally trusted source custody','single-host unencrypted SQLite',
              'uses same G filter code on both sides of replay verification','not unbounded-cardinality inference']}
    if out:write_json(out,report)
    return report

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--cases',type=int,default=12)
    ap.add_argument('--particles',type=int,default=48);ap.add_argument('--seed',type=int,default=20261013)
    ap.add_argument('--out',required=True);a=ap.parse_args()
    result=run(cases=a.cases,particles=a.particles,seed=a.seed,out=a.out)
    print(json.dumps({k:result[k] for k in ('cases','passed','failed','particle_count')},indent=2))
    raise SystemExit(0 if not result['failed'] else 2)
