"""Externally coded, deterministic independent ARRIVAL order/correction campaign.

The generator does not invoke FFBBP simulation. It synthesizes bounded mark
arrays/statuses via NumPy RNG and tests two differently ordered transactions
against one common final posterior target, including optional finite nuisance.
This is in-model engineering parity, NOT a population performance experiment.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import tempfile
import time
import math

import numpy as np
from ffbbp.common import Budget, BudgetExceeded, Refusal, digest, write_json
from ffbbp.gaussian_model import gaussian_example
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile
from ffbbp.gaussian_cluster_durable import DurableGaussianClusterSession
from ffbbp.temporal_sensor_nuisance import FiniteMarkovSensorBias


def build(seed):
    rng=np.random.default_rng(seed)
    t_count=int(rng.integers(1,4))
    model=gaussian_example(X=int(rng.integers(1,3)), M=1,K=1)
    windows=[(float(t),float(t+1)) for t in range(t_count)]
    fields=[[float(rng.normal(0,.35))] for _ in range(t_count)]
    regs={};obs=[]
    for t in range(t_count):
        for sensor in ('A','B'):
            event=f'{t}/{sensor}'
            rate=float(rng.uniform(.2,1.5))
            regs[event]=rate
            if rng.random()<.28: status='UNAVAILABLE';marks=()
            else:
                status='ACTIVE'
                n=int(rng.poisson(.55))
                marks=tuple((float(z),) for z in rng.normal(.1,1.1,n))
            obs.append(GaussianSensorOpportunity(epoch=t,sensor_id=sensor,event_id=event,
                       source_sha256=digest(('independent-observation-bytes',seed,event,marks,status)),
                       event_time=float(t)+.5,marks=marks,status=status))
    nuisance=None
    if seed%7==0:
        nuisance=FiniteMarkovSensorBias((.6,.4),((.8,.2),(.25,.75)),
                {'A':((0.,),(.22,)),'B':((0.,),(-.18,))})
    return model,PoissonReturnProfile(regs),fields,windows,obs,nuisance


def execute(path,scenario,order,corrected=None):
    model,returns,fields,windows,records,nuisance=scenario
    with DurableGaussianClusterSession(path,model,returns,fields,windows,nuisance=nuisance) as s:
        for op in order:
            g=s.verify(deep=False)['generation']
            old_rev=None
            if op.revision>0:old_rev=op.revision-1
            s.upsert(op,expected_generation=g,expected_revision=old_rev)
        if corrected is not None:
            g=s.verify(deep=False)['generation']
            s.upsert(corrected,expected_generation=g,expected_revision=0)
        final=s.result(deep=True)
        verify=s.verify(deep=True)
    with DurableGaussianClusterSession(path,model,returns,fields,windows,nuisance=nuisance) as s:
        reopened=s.result(deep=True)
    if final!=reopened or verify['status']!='PASS':
        raise RuntimeError('reopened durability verification did not reproduce posterior')
    return final['posterior'],verify


def run(cases,seed):
    began=time.monotonic();results=[];max_disagreement=0.;budget_refusals=0
    for i in range(cases):
        model,returns,fields,windows,records,nuisance=build(seed+i)
        shuffled=list(records)
        rng=np.random.default_rng(seed+i+900000)
        rng.shuffle(shuffled)
        # Some records exceed the exact six-mark budget by design.
        try:
            with tempfile.TemporaryDirectory(prefix='ffbbp-e1e3-a-') as aa, tempfile.TemporaryDirectory(prefix='ffbbp-e1e3-b-') as bb:
                scenario=(model,returns,fields,windows,records,nuisance)
                # Exact same final data and last correction, different arrival order.
                corrected=None
                if i%5==0:
                    target=records[0]
                    new_marks=((float(rng.normal(.4,.2)),),) if target.status=='ACTIVE' else ()
                    corrected=replace(target,revision=1,marks=new_marks,
                           source_sha256=digest(('revision',seed+i,target.event_id,new_marks)))
                first,check_a=execute(Path(aa)/'db.sqlite',scenario,records,corrected)
                second,check_b=execute(Path(bb)/'db.sqlite',scenario,shuffled,corrected)
                if first!=second:
                    raise RuntimeError('late arrival changed final normalized posterior state')
                disagreement=max(first['independent_evidence'].values())-min(first['independent_evidence'].values())
                max_disagreement=max(max_disagreement,disagreement)
                if disagreement>1e-9:
                    raise RuntimeError('independent Janossy A/B/PMBM disagreement')
                results.append({'case':i,'seed':seed+i,'outcome':'PASS',
                                'source_count':len(records),'total_marks':sum(len(v.marks) for v in records),
                                'epoch_count':len(windows),'uses_finite_nuisance':nuisance is not None,
                                'has_revision':corrected is not None,
                                'posterior_digest':digest(first),
                                'evidence_disagreement':disagreement,
                                'operations':check_a['operations']})
        except BudgetExceeded as exc:
            budget_refusals+=1
            results.append({'case':i,'seed':seed+i,'outcome':'BUDGET_REFUSAL',
                            'source_count':len(records),'total_marks':sum(len(v.marks) for v in records),
                            'reason':str(exc)})
    return {'schema':'FFBBP_E1_E3_GAUSSIAN_DURABLE_INDEPENDENT_CAMPAIGN_V1',
            'status':'PASS','requested':cases,'passed':cases-budget_refusals,
            'budget_refusals':budget_refusals,'unaccounted':cases-len(results),
            'max_three_way_log_evidence_disagreement':max_disagreement,
            'seed_start':seed,'elapsed_s':time.monotonic()-began,
            'scientific_claim':'SOFT_ONLY','source':'separate deterministic NumPy scenario sampler',
            'external_validation':False,'records':results}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--cases',type=int,default=64)
    ap.add_argument('--seed',type=int,default=20261015)
    ap.add_argument('--out',required=True)
    args=ap.parse_args()
    if not 1<=args.cases<=1000:raise SystemExit('cases outside 1..1000')
    result=run(args.cases,args.seed)
    write_json(args.out,result)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))

if __name__=='__main__': main()
