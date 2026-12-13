#!/usr/bin/env python3
"""Independent physical-population/sensor sampler and three-route E3 validation.

This deliberately does not call FFBBP's built-in simulator or any likelihood
construction to generate observations. The world is sampled from the declared
conditional Gaussian model with true oracle states kept separate from the
observation-only inference calls. Results are in-model and binary64 only.
"""
from __future__ import annotations
from dataclasses import asdict
import argparse, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Budget, Refusal, BudgetExceeded, digest, write_json
from ffbbp.gaussian_model import gaussian_example
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch as E,GaussianSensorOpportunity as O,likelihood_a,likelihood_b
from ffbbp.gaussian_multisensor_pmbm import GaussianMultiSensorPMBM


def independently_sample(model, seed, T):
    rng=np.random.default_rng(seed)
    fields=rng.normal(size=(T,model.K))*.7
    objects=[];epochs=[];truth=[]
    for t in range(T):
        par=model.parameters(t,fields[t])
        new=[]
        if t:
            for label,x in objects:
                if rng.random()<par['survival']:
                    new.append((label,par['A']@x+par['u']+rng.multivariate_normal(np.zeros(model.X),model.process_covariance)))
        objects=new
        for c,beta in enumerate(par['beta']):
            for j in range(int(rng.poisson(beta))):
                objects.append((f'e-{seed}-{t}-{c}-{j}',rng.multivariate_normal(par['birth_means'][c],model.birth_covariances[c])))
        truth.append({'epoch':t,'hidden_entities':[{'entity':v,'state':x.tolist()} for v,x in objects]})
        ops=[]
        for src in ('camera_A','camera_B'):
            # Per-opportunity conditional measurement noises are independent.
            # This excludes common camera jitter and other unsupported dependencies.
            raw_hash=digest([seed,t,src,'independent-original-image'])
            if rng.random()<.17:
                ops.append(O(t,src,f'{seed}/{t}/{src}',raw_hash,t+.5,(),status='UNAVAILABLE'))
                continue
            scale=float(rng.uniform(.5,1.))
            clutter_scale=float(rng.uniform(.25,1.25))
            H=model.observation_matrix.copy()
            if src=='camera_B':H=H+float(rng.uniform(-.15,.15))*np.ones_like(H)
            extra=np.eye(model.M)*float(rng.uniform(0.,.07))
            bias=rng.normal(size=model.M)*.04
            R=model.observation_covariance+extra
            marks=[]
            for label,x in objects:
                if rng.random()<par['detection']*scale:
                    y=H@x+par['observation_offset']+bias+rng.multivariate_normal(np.zeros(model.M),R)
                    marks.append(tuple(map(float,y)))
            for j in range(int(rng.poisson(par['clutter_rate']*clutter_scale))):
                component=rng.choice(len(model.clutter_weights),p=model.clutter_weights)
                y=rng.multivariate_normal(model.clutter_means[component]+bias,model.clutter_covariances[component]+extra)
                marks.append(tuple(map(float,y)))
            ops.append(O(t,src,f'{seed}/{t}/{src}',raw_hash,t+.5,tuple(marks),
                         detection_scale=scale,clutter_scale=clutter_scale,
                         measurement_matrix=tuple(map(tuple,H)),measurement_bias=tuple(bias),
                         extra_covariance=tuple(map(tuple,extra)),clock_lower=t+.48,clock_upper=t+.52))
        epochs.append(E(t,float(t),float(t+1),tuple(ops)))
    return tuple(epochs),fields,truth


def run(count=120, seed=20261012):
    if not 1<=count<=2000:raise Refusal('bounded requested verification size')
    records=[];max_ab=0.;max_ap=0.;total_marks=0;nulls=0;rejected=0
    for i in range(count):
        # Two tested mark-dimensionalities and varying temporal durations,
        # with one predeclared simulator seed per requested index.
        n=i+seed; M=1 if i%2==0 else 2
        model=gaussian_example(X=2,M=M,K=1)
        epochs,fields,oracle=independently_sample(model,n,1+i%3)
        marks=sum(len(op.marks) for ep in epochs for op in ep.opportunities)
        if marks>6:
            # Budget refusal is an actual recorded result, not a dropped
            # unfavorable experiment. The sampled input is still retained.
            try:
                likelihood_a(model,epochs,fields,Budget(max_hypotheses=None,history_lag=None))
            except BudgetExceeded:
                rejected+=1
            else:
                raise RuntimeError('over-cap reference failed to refuse')
            records.append({'case':i,'status':'BUDGET_REFUSED','marks':marks,
                            'observation_digest':digest([asdict(ep) for ep in epochs]),
                            'oracle_hidden_state_digest':digest(oracle)})
            continue
        budget=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=500000,timeout_seconds=12)
        a=likelihood_a(model,epochs,fields,budget)
        b=likelihood_b(model,epochs,fields,budget)
        solver=GaussianMultiSensorPMBM(model,budget)
        solver.run_epochs(epochs,fields)
        dab=abs(a['log_evidence']-b['log_evidence'])
        dap=abs(a['log_evidence']-solver.log_evidence)
        if max(dab,dap)>1e-9 or not all(math.isfinite(z) for z in (a['log_evidence'],b['log_evidence'],solver.log_evidence)):
            raise RuntimeError(f'E3 independent reference discrepancy case={i}: {dab}, {dap}')
        max_ab=max(max_ab,dab);max_ap=max(max_ap,dap);total_marks+=marks
        nulls+=sum(not o.marks for ep in epochs for o in ep.opportunities if o.status=='ACTIVE')
        records.append({'case':i,'status':'PASS','mark_dimension':M,'physical_epochs':len(epochs),'marks':marks,
                        'active_opportunities':sum(o.status=='ACTIVE' for ep in epochs for o in ep.opportunities),
                        'A':a['log_evidence'],'B':b['log_evidence'],'PMBM':solver.log_evidence,
                        'independent_A_B_disagreement':dab,'A_PMBM_disagreement':dap,
                        'observation_digest':digest([asdict(ep) for ep in epochs]),
                        'oracle_hidden_state_digest':digest(oracle),
                        'oracle_isolated_from_inference':True})
    passed=sum(x['status']=='PASS' for x in records)
    return {'schema':'FFBBP_E3_GAUSSIAN_MULTISENSOR_DIFFERENTIAL_SYNTH_1',
            'requested_cases':count,'passed_cases':passed,'budget_refusals':rejected,
            'max_A_B_log_evidence_disagreement':max_ab,'max_A_PMBM_log_evidence_disagreement':max_ap,
            'total_marks_in_passed_cases':total_marks,'empty_active_opportunities':nulls,
            'seed':seed,'qualified_scope':'BOUNDED_CONDITIONAL_INDEPENDENT_POINT_SENSOR_GAUSSIAN_ONLY',
            'data_origin':'SEPARATE_SAMPLED_POPULATION_MARKS_AND_CLUTTER',
            'oracle_hidden_state_used_during_inference':False,
            'scientific_detection_power_claim':False,
            'all_nonbudget_cases_passed':passed+rejected==count,
            'status':'PASS' if passed+rejected==count else 'FAIL',
            'records':records}


def main():
    a=argparse.ArgumentParser();a.add_argument('--cases',type=int,default=120);a.add_argument('--seed',type=int,default=20261012);a.add_argument('--out',required=True)
    args=a.parse_args();r=run(args.cases,args.seed);write_json(args.out,r)
    print(json.dumps({k:v for k,v in r.items() if k!='records'},indent=2))
if __name__=='__main__':main()
