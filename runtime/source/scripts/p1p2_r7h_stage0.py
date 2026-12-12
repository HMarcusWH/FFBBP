#!/usr/bin/env python3
"""Private R7.0 H-only tiny-world mathematical acceptance; NOT the R5 dispatcher."""
from __future__ import annotations
import argparse, json, math, pathlib, sys
import numpy as np
from ffbbp import p1p2_r7h_contract as C
from ffbbp import p1p2_r7h_ref_a as A
from ffbbp_research_reference import p1p2_r7h_oracle_b as B


ACCEPT = {'abs_component_probability':2e-11,'abs_component_mean_cov':2e-11,
          'abs_log_evidence':2e-11,'rel_evidence':1e-9}


def _summary(r, raw):
    s={k:0.0 for k in ('field0','field1','z_mean','z_second','fz','f_mean','f_second','bernoulli_exists','detected_ppp')}
    n=[len(raw['observations'][k] or []) for k in C.SENSORS]
    origins={C.SENSORS[j]+':'+str(i):{k:0. for k in ('C','P','B')}
             for j in (0,1) for i in range(n[j])}
    for t in r['components']:
        w=t['probability'];f=raw['field_prior'][t['field_index']]['value'];z=t['mean'][0]
        s['field'+str(t['field_index'])]+=w
        s['z_mean']+=w*z
        s['z_second']+=w*(z*z+t['covariance'][0][0])
        s['f_mean']+=w*f;s['f_second']+=w*f*f;s['fz']+=w*f*z
        s['bernoulli_exists']+=w*t['bernoulli_existence_conditional']
        s['detected_ppp']+=w*t['detected_ppp_count']
        for kind,pts in t['groups']:
            for sensor,i in pts: origins[C.SENSORS[sensor]+':'+str(i)][kind]+=w
    return {'field_probs':[s['field0'],s['field1']],
            'field_mean':s['f_mean'],'field_var':max(0,s['f_second']-s['f_mean']**2),
            'shared_nuisance_mean':s['z_mean'],
            'shared_nuisance_var':max(0,s['z_second']-s['z_mean']**2),
            'field_nuisance_covariance':s['fz']-s['f_mean']*s['z_mean'],
            'bernoulli_existence_posterior':s['bernoulli_exists'],
            'expected_detected_ppp_objects':s['detected_ppp'],
            'expected_undetected_ppp_objects':r['undetected_ppp_mean_count'],
            'record_origins':origins}


def compare(case):
    v=C.validate(case)
    a=A.solve(v); b=B.solve(v)
    aa={x['id']:x for x in a['components']}; bb={x['id']:x for x in b['components']}
    if aa.keys()!=bb.keys():raise AssertionError('R7_A_B_ORIGIN_SUPPORT_MISMATCH')
    errors={'component_probability':0.,'log_mass':0.,'mean':0.,'covariance':0.}
    for key in aa:
        x=aa[key];y=bb[key]
        if x['groups']!=y['groups'] or x['field_index']!=y['field_index']:
            raise AssertionError('R7_COMPONENT_IDENTITY_MISMATCH')
        for col in ['component_probability','log_mass']:
            prop='probability' if col=='component_probability' else col
            errors[col]=max(errors[col],abs(x[prop]-y[prop]))
        errors['mean']=max(errors['mean'],float(np.max(abs(np.array(x['mean'])-np.array(y['mean'])))))
        errors['covariance']=max(errors['covariance'],float(np.max(abs(np.array(x['covariance'])-np.array(y['covariance'])))))
    for s in (a,b):
        if abs(sum(x['probability'] for x in s['components'])-1)>2e-12:
            raise AssertionError('R7_POSTERIOR_NOT_NORMALIZED')
    delta=abs(a['log_evidence_density']-b['log_evidence_density'])
    rel=abs(a['evidence_density']-b['evidence_density'])/min(a['evidence_density'],b['evidence_density'])
    ma=_summary(a,v);mb=_summary(b,v)
    e2=max(abs(ma['shared_nuisance_mean']-mb['shared_nuisance_mean']),
           abs(ma['shared_nuisance_var']-mb['shared_nuisance_var']),
           abs(ma['field_nuisance_covariance']-mb['field_nuisance_covariance']))
    passed=(max(errors['component_probability'],errors['mean'],errors['covariance'],delta,e2)<=ACCEPT['abs_component_mean_cov']
            and errors['log_mass']<=ACCEPT['abs_log_evidence'] and rel<=ACCEPT['rel_evidence'])
    return {'schema':'FFBBP_R7H_STAGE0_A_B_COMPARISON_V1','status':'PASS_SCOPED_REFERENCE_A_B' if passed else 'FAIL',
            'model_identity':C.model_identity(v), 'observation_identity':C.observation_identity(v),
            'profile_id':C.PROFILE_ID,'physical_epochs':[0],
            'ref_a':a['algorithm'],'ref_b':b['algorithm'],
            'discrete_component_count':len(aa),'evidence_density':a['evidence_density'],
            'log_evidence_density':a['log_evidence_density'],'errors':errors,
            'abs_log_evidence_difference':delta,'rel_evidence_difference':rel,
            'posterior_summary':ma,'agreement_summary_max_abs_error':e2,
            'acceptance_tolerances':ACCEPT,'scientific_qualification':False,
            'full_trajectory_pmbm':False,'runtime_registered':False,
            'programme_release':C.RELEASE}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('operation',choices=['capabilities','compare'])
    ap.add_argument('--case',type=pathlib.Path)
    ap.add_argument('--out',type=pathlib.Path)
    opts=ap.parse_args()
    if opts.operation=='capabilities':
        result={'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,'model_id':C.MODEL_ID,
                'support':'ONE_EPOCH_TWO_SENSOR_SYNTHETIC_ONLY',
                'source_class':'SYNTHETIC_ONLY',
                'supported':['H_JANOSSY_ORIGINS','ONE_PRIOR_BERNOULLI','UNBOUNDED_PPP_PRIOR',
                             'GAUSSIAN_STATES','FINITE_FIELD_HYPOTHESES','SHARED_GAUSSIAN_NUISANCE',
                             'ACTIVE_EMPTY_VS_UNAVAILABLE','INDEPENDENT_A_B'],
                'unsupported':['MULTI_EPOCH','FULL_TRAJECTORY_PMBM','H_G_C_O_JOINT',
                               'GENERAL_RESIDUAL_SENSOR_CORRELATION','NONLINEAR_MARKS',
                               'REAL_SOURCE','CORRECTION_JOURNAL','R5_R6A_REGISTRATION',
                               'CLOCK_UNCERTAINTY','EXTENDED_TARGET','TOPK'],
                'runtime_registered':False,'programme_release':C.RELEASE}
    else:
        if opts.case is None:ap.error('--case is required')
        result=compare(json.loads(opts.case.read_text()))
        if result['status']!='PASS_SCOPED_REFERENCE_A_B':
            print(json.dumps(result,indent=2),file=sys.stderr);sys.exit(2)
    data=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n'
    if opts.out:
        if opts.out.exists():raise C.Refusal('R7_REFUSE_OVERWRITE_RESULT')
        opts.out.write_text(data)
    print(data)

if __name__=='__main__':main()
