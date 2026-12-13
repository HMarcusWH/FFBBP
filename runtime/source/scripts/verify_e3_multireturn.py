#!/usr/bin/env python3
"""Separate seeded Gaussian-population/Poisson-cluster simulator for E3.

Does not call the FFBBP likelihood, sampler, GaussianModel.parameters,
or the multi-return profile's intensity method while constructing worlds.
Every generated case is retained, including explicit budget refusals.
"""
from __future__ import annotations
import argparse, math, json, sys
from pathlib import Path
import numpy as np
from scipy.special import expit, logit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Budget, Refusal, BudgetExceeded, digest, write_json
from ffbbp.gaussian_model import gaussian_example
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch as E,GaussianSensorOpportunity as O
from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile,likelihood_a,likelihood_b
from ffbbp.temporal_sensor_nuisance import FiniteMarkovSensorBias,nuisance_marginal


def world(seed,T,M,with_nuisance=False):
    rng=np.random.default_rng(seed)
    model=gaussian_example(X=2,M=M,K=1)
    spec=model.to_dict()
    f=rng.normal(size=(T,1))*.65
    initial=(.55,.45)
    transition=((.9,.1),(.2,.8))
    bias_registry={s:((-0.16,)*M,(0.22,)*M) for s in ('A','B')}
    nuisance_state=int(rng.choice(2,p=initial)) if with_nuisance else None
    physical=[];episodes=[];rates={};slopes={};oracle=[]
    for t in range(T):
        if t>0 and with_nuisance:
            nuisance_state=int(rng.choice(2,p=transition[nuisance_state]))
        h=spec['clip_scale']*np.tanh(f[t]/spec['clip_scale'])
        beta=np.asarray(spec['birth'][0])*np.exp(np.asarray(spec['birth_response'])@h)
        p0=spec['survival']
        survival=0 if p0==0 else (1 if p0==1 else float(expit(logit(p0)+np.asarray(spec['survival_response'])@h)))
        A=np.asarray(spec['transition'])+np.einsum('ijk,k->ij',np.asarray(spec['motion_response']),h)
        forcing=np.asarray(spec['motion_field_forcing'])@f[t]
        birth_means=np.asarray(spec['birth_means'])+np.einsum('bxk,k->bx',np.asarray(spec['birth_mean_response']),f[t])
        new=[]
        if t>0:
            for uid,x in physical:
                if rng.random()<survival:
                    new.append((uid,A@x+forcing+rng.multivariate_normal(np.zeros(2),np.asarray(spec['process_covariance']))))
        physical=new
        for c,mean_birth in enumerate(beta):
            for j in range(int(rng.poisson(mean_birth))):
                x=rng.multivariate_normal(birth_means[c],np.asarray(spec['birth_covariances'][c]))
                physical.append((f'entity/{seed}/{t}/{c}/{j}',x))
        frame=[]
        for name in ('A','B'):
            # Skip roughly one sensor in seven; source A retained for nuisance campaign.
            if rng.random()<(.10 if name=='B' else .04) and not (with_nuisance and name=='A'):
                frame.append(O(t,name,f'{seed}/{t}/{name}',digest(['raw',seed,t,name]),t+.5,(),status='UNAVAILABLE'))
                continue
            event=f'{seed}/{t}/{name}'
            lam0=float(rng.uniform(.2,1.5))
            slope=float(rng.uniform(-.3,.3))
            rates[event]=lam0;slopes[event]=(slope,)
            lam=lam0*math.exp(slope*f[t,0])
            H=np.asarray(spec['observation_matrix'],float).copy()
            if name=='B':H=H+float(rng.uniform(-.15,.15))*np.ones_like(H)
            extra=np.eye(M)*float(rng.uniform(0.,.09))
            sensor_bias=rng.normal(size=M)*.03
            raw_shift=np.zeros(M) if nuisance_state is None else np.asarray(bias_registry[name][nuisance_state])
            obs_offset=np.asarray(spec['field_response'])@f[t]
            R=np.asarray(spec['observation_covariance'])+extra
            marks=[]
            for uid,x in physical:
                for k in range(int(rng.poisson(lam))):
                    y=H@x+obs_offset+sensor_bias+raw_shift+rng.multivariate_normal(np.zeros(M),R)
                    marks.append(tuple(map(float,y)))
            cscale=float(rng.uniform(.5,1.3))
            for _ in range(int(rng.poisson(spec['clutter_rate']*cscale))):
                c=int(rng.choice(len(spec['clutter_weights']),p=np.asarray(spec['clutter_weights'])))
                y=rng.multivariate_normal(np.asarray(spec['clutter_means'][c])+sensor_bias+raw_shift,
                    np.asarray(spec['clutter_covariances'][c])+extra)
                marks.append(tuple(map(float,y)))
            frame.append(O(t,name,event,digest(['raw',seed,t,name]),t+.5,tuple(marks),
                measurement_matrix=tuple(map(tuple,H)),measurement_bias=tuple(map(float,sensor_bias)),
                extra_covariance=tuple(map(tuple,extra)),clutter_scale=cscale,
                clock_lower=t+.48,clock_upper=t+.52))
        oracle.append({'epoch':t,'object_states':[(uid,x.tolist()) for uid,x in physical],
                       'sensor_nuisance_state':nuisance_state})
        episodes.append(E(t,float(t),float(t+1),tuple(frame)))
    used_sensors={o.sensor_id for e in episodes for o in e.opportunities if o.status=='ACTIVE'}
    nuisance=(FiniteMarkovSensorBias(initial,transition,{s:bias_registry[s] for s in used_sensors})
              if with_nuisance else None)
    return model,tuple(episodes),f,PoissonReturnProfile(rates,slopes),nuisance,oracle


def run(count=120,seed=20261012):
    if type(count) is not int or not 1<=count<=1000:raise Refusal('synthetic campaign case count')
    records=[];ab=0.;max_bias=0.;cap=0;direct=0;nuisance_pass=0;multi_marks=0
    for i in range(count):
        use_nuisance=(i%4==0)
        # Keep some one-epoch cases for independent count formulas and vary 1D/2D.
        T=1+i%3;M=1+i%2
        model,episodes,fields,profile,nuisance,truth=world(seed+i,T,M,use_nuisance)
        nmarks=sum(len(o.marks) for e in episodes for o in e.opportunities)
        if any(len(o.marks)>1 for e in episodes for o in e.opportunities if o.status=='ACTIVE'):
            multi_marks+=1
        budget=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=300000,timeout_seconds=15)
        if nmarks>6:
            try:likelihood_a(model,episodes,fields,profile,budget)
            except BudgetExceeded:cap+=1
            else:raise RuntimeError(f'case {i} should have refused overcap')
            records.append({'index':i,'status':'BUDGET_REFUSED','marks':nmarks,
                            'raw_law_digest':digest([e.to_dict() for e in episodes]),
                            'oracle_hidden_truth_digest':digest(truth)})
            continue
        if nuisance is None:
            a=likelihood_a(model,episodes,fields,profile,budget)
            b=likelihood_b(model,episodes,fields,profile,budget)
            direct+=1
            diff=abs(a['log_evidence']-b['log_evidence'])
            ab=max(ab,diff)
            discrepancy_count=max((abs(v-b['target_block_weights'][k]) for k,v in a['target_block_weights'].items()),default=0)
            if discrepancy_count>1e-8:
                raise RuntimeError(f'case {i} positive-block mismatch: {discrepancy_count}')
        else:
            a=nuisance_marginal(model,episodes,fields,profile,nuisance,algorithm='A',budget=budget)
            b=nuisance_marginal(model,episodes,fields,profile,nuisance,algorithm='B',budget=budget)
            nuisance_pass+=1
            diff=abs(a['log_evidence']-b['log_evidence'])
            max_bias=max(max_bias,diff)
            if np.max(np.abs(np.asarray(a['nuisance_state_posterior'])-np.asarray(b['nuisance_state_posterior'])))>1e-8:
                raise RuntimeError(f'case {i} nuisance-posterior mismatch')
        if not math.isfinite(a['log_evidence']) or diff>1e-8:
            raise RuntimeError(f'case {i} mismatched log evidence {diff}')
        records.append({'index':i,'status':'PASS','conditional_nuisance':use_nuisance,
                        'epochs':T,'mark_dimension':M,'marks':nmarks,
                        'log_evidence_A':a['log_evidence'],'log_evidence_B':b['log_evidence'],
                        'log_evidence_difference':diff,'raw_law_digest':digest([e.to_dict() for e in episodes]),
                        'oracle_hidden_truth_digest':digest(truth),'oracle_not_supplied_to_likelihood':True})
    return {'schema':'FFBBP_E3_MULTIRETURN_NUISANCE_INDEPENDENT_SIMULATION_V1',
            'date':'2026-10-12','cases':count,'passed':sum(v['status']=='PASS' for v in records),
            'budget_refused':cap,'direct_cases_passed':direct,'nuisance_cases_passed':nuisance_pass,
            'cases_with_same_sensor_multiple_marks':multi_marks,
            'max_log_evidence_A_B_disagreement':ab,
            'max_log_evidence_nuisance_A_B_disagreement':max_bias,
            'all_cases_accounted_for':len(records)==count,
            'seed':seed,'model_scope':'BOUNDED_POISSON_GAUSSIAN_CLUSTER_AND_FINITE_MARKOV_NUISANCE',
            'world_generator_separate_from_ffbbp_likelihood':True,
            'empirical_field_detection_qualification':False,
            'status':'PASS','records':records}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cases',type=int,default=120)
    parser.add_argument('--seed',type=int,default=20261012);parser.add_argument('--out',required=True)
    args=parser.parse_args();result=run(args.cases,args.seed);write_json(args.out,result)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))
if __name__=='__main__':main()
