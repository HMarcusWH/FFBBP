#!/usr/bin/env python3
"""Source-separate finite state/extent synthetic worlds against Janossy A/B/PMBM.

Oracle states and object-origin labels are generated in THIS script using NumPy,
not FFBBP's simulator, and never passed to an inference routine. Independence
is algorithmic/source-level, not an externally blind study.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Budget,BudgetExceeded,digest,write_json
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from ffbbp.finite_extent_reference import FiniteExtentModel,likelihood_a,likelihood_b
from ffbbp.finite_extent_pmbm import FiniteExtentClusterPMBM


def world(seed):
    rng=np.random.default_rng(seed)
    T=1+(seed%3);S=1+(seed%2);E=1+((seed//2)%2);M=1+((seed//3)%2);L=S*E
    sites=(rng.normal(0,.9,size=(S,M))).tolist()
    ext=[(np.eye(M)*r).tolist() for r in rng.uniform(.05,.55,size=E)]
    beta=rng.uniform(.02,.19,size=L)
    if seed%17==0:beta[:]=0.
    survival=rng.uniform(.25,.95,size=L)
    if seed%19==0:survival[0]=0.
    trans=rng.dirichlet(np.ones(L)*(.9 if L>1 else 2.),size=L)
    if L>1 and seed%13==0:trans[0]=np.eye(L)[0]
    sensors={}
    for k in ('A','B'):
        rates=rng.uniform(.08,.85,size=(S,E))
        if seed%11==0 and k=='A':rates[:]=0.
        noise=(np.eye(M)*rng.uniform(.04,.18)).tolist()
        clutter_rate=float(rng.uniform(.025,.23))
        if seed%23==0 and k=='B':clutter_rate=0.
        sensors[k]={'return_rates':rates.tolist(),
                    'mark_offsets':rng.normal(0,.13,size=(S,E,M)).tolist(),
                    'measurement_covariance':noise,'clutter_rate':clutter_rate,
                    'clutter_mean':rng.normal(0,.8,size=M).tolist(),
                    'clutter_covariance':(np.eye(M)*rng.uniform(.9,3.5)).tolist()}
    spec={'model_kind':'FINITE_EXTENT_POISSON_GAUSSIAN_JANOSSY_V1','id':'generated-'+str(seed),
          'site_centers':sites,'extent_covariances':ext,'birth_intensity':beta.tolist(),
          'survival':survival.tolist(),'transition':trans.tolist(),'sensors':sensors}
    # Generator uses its OWN physical-history simulator and raw NumPy Gaussian,
    # and does not import any FFBBP likelihood, forward or PMBM primitives here.
    population=[];truth=[];epochs=[]
    for t in range(T):
        next_population=[]
        for z in population:
            if rng.random()<survival[z]:
                next_population.append(int(rng.choice(L,p=trans[z])))
        for z in range(L):
            n=int(rng.poisson(beta[z]));next_population.extend([z]*n)
        population=next_population
        items=[]
        for k in ('A','B'):
            available=not (seed%7==0 and k=='A' and t==0)
            if not available:
                marks=[];origins=[]
            else:
                marks=[];origins=[];config=sensors[k]
                for obj,z in enumerate(population):
                    site,extent=divmod(z,E);intensity=config['return_rates'][site][extent]
                    n=int(rng.poisson(intensity))
                    covariance=np.asarray(ext[extent])+np.asarray(config['measurement_covariance'])
                    mean=np.asarray(sites[site])+np.asarray(config['mark_offsets'][site][extent])
                    for _ in range(n):
                        marks.append(tuple(float(y) for y in rng.multivariate_normal(mean,covariance)))
                        origins.append(('target',obj,site,extent))
                for _ in range(int(rng.poisson(config['clutter_rate']))):
                    marks.append(tuple(float(y) for y in rng.multivariate_normal(config['clutter_mean'],config['clutter_covariance'])))
                    origins.append(('clutter',))
                shuffled=rng.permutation(len(marks))
                marks=[marks[j] for j in shuffled]
                origins=[origins[j] for j in shuffled]
            raw=f'{seed}/{t}/{k}/{marks}/{available}'.encode()
            items.append(GaussianSensorOpportunity(epoch=t,sensor_id=k,event_id=f'{seed}-{t}-{k}',
                         source_sha256=hashlib.sha256(raw).hexdigest(),event_time=t+.3,
                         status='ACTIVE' if available else 'UNAVAILABLE',marks=tuple(marks)))
            truth.append({'t':t,'sensor':k,'origins':origins})
        epochs.append(GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(items)))
    return spec,epochs,truth


def run(count=120,seed=20261212):
    records=[];mx_ab=0.;mx_p=0.;multireturn=0;extent_mixture=0
    budget=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=250000,max_associations=250000,timeout_seconds=10.)
    started=time.monotonic()
    for i in range(count):
        s=seed+i
        spec,epochs,truth=world(s)
        m=FiniteExtentModel(spec)
        marks=sum(len(op.marks) for ep in epochs for op in ep.opportunities)
        multireturn+=int(any(len(op.marks)>1 for ep in epochs for op in ep.opportunities))
        extent_mixture+=int(m.E>1)
        row={'index':i,'seed':s,'site_count':m.S,'extent_modes':m.E,'mark_dimension':m.M,
             'epochs':len(epochs),'marks':marks,'model_digest':m.digest,
             'observation_digest':digest([ep.to_dict() for ep in epochs]),
             'sealed_oracle_digest':digest(truth)}
        if marks>6:
            for fn in [lambda:likelihood_a(m,epochs,budget),
                       lambda:FiniteExtentClusterPMBM(m,budget).run_epochs(epochs)]:
                try:fn()
                except BudgetExceeded:pass
                else:raise AssertionError('budget violation passed in seed '+str(s))
            row.update(status='BUDGET_REFUSED',reason='more than six marks')
            records.append(row);continue
        try:
            a=likelihood_a(m,epochs,budget);b=likelihood_b(m,epochs,budget)
            filt=FiniteExtentClusterPMBM(m,budget);p=filt.run_epochs(epochs)
        except BudgetExceeded as exc:
            row.update(status='BUDGET_REFUSED',reason=str(exc));records.append(row);continue
        ab=abs(a['log_evidence']-b['log_evidence']);ap=abs(a['log_evidence']-p['log_evidence'])
        mx_ab=max(mx_ab,ab);mx_p=max(mx_p,ap)
        if max(ab,ap)>1e-8:
            raise AssertionError(f'extent-state Janossy A/B/PMBM mismatch seed {s}: {ab} {ap}')
        for key,weight in a['target_block_weights'].items():
            if abs(weight-b['target_block_weights'][key])>1e-9*max(1.,abs(weight)):
                raise AssertionError(f'origin-block mismatch seed {s}, mask={key}')
        if i%25==0:
            replay=FiniteExtentClusterPMBM.verify_checkpoint(m,filt.checkpoint(),budget)
            if replay.state_dict()!=filt.state_dict():
                raise AssertionError('finite extent checkpoint not reconstructible')
        row.update(status='PASS',A=a['log_evidence'],B=b['log_evidence'],PMBM=p['log_evidence'],
                   A_B_difference=ab,A_PMBM_difference=ap,
                   hypotheses=p['represented_hypotheses'],
                   extent_state_posterior=[float(x) for x in p['joint_site_extent_state_intensity']])
        records.append(row)
    return {'schema':'FFBBP_E3_FINITE_EXTENT_INDEPENDENT_GENERATOR_V1',
            'generator_source':'scripts/verify_e3_finite_extent.py',
            'seed_start':seed,'cases':count,'passed':sum(x['status']=='PASS' for x in records),
            'budget_refused':sum(x['status']=='BUDGET_REFUSED' for x in records),
            'multi_return_worlds':multireturn,'extent_multiple_mode_worlds':extent_mixture,
            'max_A_B_log_difference':mx_ab,'max_A_PMBM_log_difference':mx_p,
            'seconds':time.monotonic()-started,
            'all_cases_accounted':len(records)==count,
            'external_validation':False,'numeric_interval_certified':False,
            'claim':'BOUNDED_FINITE_STATE_EXTENT_IN_MODEL_BINARY64_ONLY',
            'status':'PASS', 'records':records}


def main():
    p=argparse.ArgumentParser();p.add_argument('--cases',type=int,default=120);p.add_argument('--seed',type=int,default=20261212);p.add_argument('--out',required=True)
    args=p.parse_args()
    if not 1<=args.cases<=1000:raise SystemExit('cases must be 1..1000')
    out=run(args.cases,args.seed);write_json(args.out,out)
    print(json.dumps({k:v for k,v in out.items() if k!='records'},indent=2))
if __name__=='__main__':main()
