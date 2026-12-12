#!/usr/bin/env python3
"""Frozen U07 model/reference cases; no outcome-tuned numerical tolerances."""
from __future__ import annotations
from dataclasses import replace,asdict
from pathlib import Path
import argparse,json,time,math
import numpy as np
from ffbbp.common import write_json,digest,Refusal,NumericInconclusive,BudgetExceeded
from ffbbp.u07_count_laws import CountFactor,cox_count_moments,logpmf,log_count_interval
from ffbbp.u07_operator_laws import OperatorFactor
from ffbbp.u07_joint_reference import COModel,QuadraturePolicy,solve,RevisionedCOReference
from ffbbp_research_reference.u07_independent_oracle import adaptive_reference,legendre_reference,gamma_poisson_mixture


def cases():
    c=CountFactor('C-A',0,0,'A',lower=2,upper=2,dispersion=2.,exposure=1.3)
    o=OperatorFactor('O-A',0,(.6,),((.15,),),reading=.7,scale=1.2)
    def one(name,fs,policy=None):return name,COModel((.1,),((.45,),),('log_rate_A',),tuple(fs)),policy or QuadraturePolicy(48,72,1000,2e-5)
    rows=[one('NB_EXACT',(c,)),one('NB_CENSORED_REPORTING',(replace(c,lower=3,upper=None,report_zero=.3,report_positive=.85),)),
      one('NB_MARKED',(replace(c,lower=3,upper=3,mark_probabilities=(.3,.7),mark_counts=(1,2)),)),
      one('NB_SELECTED',(replace(c,selected_lower=1,selected_upper=5),)),
      one('NB_MISSING',(replace(c,status='SCHEDULED_MISSING',lower=None,upper=None,report_zero=.3,report_positive=.85),)),
      one('NONLINEAR_STUDENT_T',(o,)),one('SHARED_NB_NONLINEAR_O',(c,o)),
      one('CENSORED_O',(replace(o,event='INTERVAL',reading=None,lower=-.5,upper=1.5,reporting_probability=.9),))]
    alias=replace(o,linear=(0.,),quadratic=((1.,),),reading=1.,scale=.8)
    rows.append(('NONIDENTIFIED_SIGN',COModel((0.,),((.5,),),('latent',),(alias,)),QuadraturePolicy(80,120,1000,2e-5)))
    c1=replace(c,law='CELL_POISSON',dispersion=None,lower=3,upper=3)
    c2=CountFactor('C-B',0,1,'B',law='CELL_POISSON',dispersion=None,lower=0,upper=0,exposure=.7,cell_measure=1.2)
    m=COModel((0.,0.),((.3,.15),(.15,.4)),('log_rate_A','log_rate_B'),(c1,c2))
    rows.append(('CORRELATED_CELL_LGCP',m,QuadraturePolicy(24,36,4000,2e-5)))
    op=OperatorFactor('O-AB',0,(.2,.8),((.05,0.),(0.,.1)),reading=-.4,scale=1.5)
    rows.append(('SHARED_LGCP_NONLINEAR_O',replace(m,factors=(c1,c2,op)),QuadraturePolicy(24,36,4000,2e-5)))
    return rows


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    frozen={'schema':'U07_FROZEN_REFERENCE_CAMPAIGN_V1','source_class':'SYNTHETIC_REFERENCE_ONLY',
      'case_count':len(cases()),'absolute_log_evidence_mean_covariance_comparison_gate':2e-5,
      'independent_oracle':'adaptive 1D; Legendre eigen-coordinates 2D','oracle_dimension_2_orders':[100,160],
      'case_specs':[{'name':n,'model':m.spec(),'policy':asdict(p)} for n,m,p in cases()],
      'not_scientific_qualification':True,'refinement_is_not_error_certificate':True}
    write_json(out/'FROZEN_CONTRACT.json',frozen)
    results=[]
    for name,m,p in cases():
        t=time.perf_counter();q=solve(m,p);elapsed=time.perf_counter()-t
        t=time.perf_counter()
        if len(m.mean)==1:ref=adaptive_reference(m,epsabs=2e-9);reference_diagnostic=None
        else:
            a=legendre_reference(m,100);ref=legendre_reference(m,160)
            reference_diagnostic=max(abs(a['log_evidence_estimate']-ref['log_evidence_estimate']),
                float(np.max(np.abs(np.asarray(a['mean_estimate'])-ref['mean_estimate']))),
                float(np.max(np.abs(np.asarray(a['covariance_estimate'])-ref['covariance_estimate']))))
        reference_elapsed=time.perf_counter()-t;s=q['numerical_summary']
        diffs={'log_evidence':abs(s['log_evidence_estimate']-ref['log_evidence_estimate']),
          'mean':float(np.max(np.abs(np.asarray(s['posterior_mean_estimate'])-ref['mean_estimate']))),
          'covariance':float(np.max(np.abs(np.asarray(s['posterior_covariance_estimate'])-ref['covariance_estimate'])))}
        row={'case':name,'result':q,'independent_reference':ref,'absolute_differences':diffs,
             'oracle_two_order_diagnostic':reference_diagnostic,'elapsed_seconds':elapsed,
             'reference_elapsed_seconds':reference_elapsed,'passed':max(diffs.values())<=2e-5 and (reference_diagnostic is None or reference_diagnostic<=2e-5)}
        results.append(row);write_json(out/(name+'.json'),row)
        print(json.dumps({'case':name,'differences':diffs,'passed':row['passed']}),flush=True)
    m=cases()[6][1];owner=RevisionedCOReference(m,QuadraturePolicy(48,72,1000,2e-5));journey=[owner.export()]
    old=owner.model.factors[0]
    for new in (replace(old,revision=1,lower=5,upper=5),replace(old,revision=2,status='WITHDRAWN',lower=None,upper=None),replace(old,revision=3)):
        journey.append(owner.replace(old.source_id,new,expected_source_digest=owner.model.source_digest))
    o=owner.model.factors[1]
    journey.append(owner.replace(o.source_id,replace(o,revision=1,reading=-.4),expected_source_digest=owner.model.source_digest))
    replays=[solve(COModel.from_spec(s['result']['functional_target']),owner.policy)==s['result'] for s in journey]
    write_json(out/'OPERATOR_JOURNEY.json',{'snapshots':journey,'recomputed_identically':replays,'durable_product_claim':False})
    refusals=[]
    try:solve(m,QuadraturePolicy(max_nodes=10))
    except BudgetExceeded:refusals.append('PRE_EXECUTION_WORK_BUDGET')
    try:solve(replace(m,factors=(replace(old,exposure=0),)))
    except NumericInconclusive:refusals.append('ZERO_LIKELIHOOD_NOT_RENORMALIZED')
    try:COModel.from_spec(m.spec()|{'source_class':'REAL_WORLD_AUTHORIZED'})
    except Refusal:refusals.append('UNADMITTED_REAL_SOURCE')
    summary={'schema':'U07_MODEL_REFERENCE_ACCEPTANCE_V1','cases':len(results),'passed':all(r['passed'] for r in results) and all(replays) and len(refusals)==3,
      'passed_cases':sum(r['passed'] for r in results),'largest_absolute_difference':max(v for r in results for v in r['absolute_differences'].values()),
      'repeated_source_generations':len(journey),'offline_recomputations':sum(replays),'refusals':refusals,
      'full_joint_c_o_target_retained':True,'independent_implementation_same_owner':True,
      'rigorous_total_error_certificate':False,'real_data_qualified':False,'continuum_lgcp_mesh_qualified':False,'programme_release':'DENY_FULL_RELEASE'}
    write_json(out/'ACCEPTANCE.json',summary);print(json.dumps(summary),flush=True)
    return 0 if summary['passed'] else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);args=p.parse_args();raise SystemExit(main(args.out))
