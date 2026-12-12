#!/usr/bin/env python3
"""R7.1 bounded two-epoch Gaussian H reference comparison (not a runtime transaction)."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
from ffbbp import p1p2_r71_contract as C
from ffbbp import p1p2_r71_ref_a as A
from ffbbp_research_reference import p1p2_r71_oracle_b as B


def summary(posterior, case):
    field=np.zeros((2,2)); origin={f'{o}:{i}':{'B':0.,'P':0.,'C':0.}
                                for o in C.OPPORTUNITIES for i in range(len(case['observations'][o] or []))}
    linked={}
    r0=0.;r1=0.;ppp=0.;z_mean=0.;z_second=0.
    for comp in posterior['components']:
        w=comp['probability'];f0,f1=comp['field_path']
        field[f0,f1]+=w
        r0+=w*comp['bernoulli_exists'];r1+=w*comp['bernoulli_alive_epoch1']
        ppp+=w*comp['detected_ppp_objects'];z_mean+=w*comp['mean'][0]
        z_second+=w*(comp['covariance'][0][0]+comp['mean'][0]**2)
        for kind,path,recs in comp['groups']:
            for op,i in recs:
                origin[f'{op}:{i}'][kind]+=w
            if kind in ('B','P'):
                for j in range(len(recs)):
                    for k in range(j+1,len(recs)):
                        x,y=recs[j],recs[k]
                        if C.EPOCH[x[0]]==C.EPOCH[y[0]]:continue
                        key=f'{x[0]}:{x[1]}|{y[0]}:{y[1]}'
                        linked[key]=linked.get(key,0.)+w
    return {'field_path_probabilities':field.tolist(),
            'field_epoch0_probabilities':field.sum(axis=1).tolist(),
            'field_epoch1_probabilities':field.sum(axis=0).tolist(),
            'bernoulli_existence_epoch0':float(r0),
            'bernoulli_alive_epoch1':float(r1),
            'expected_detected_ppp_objects':float(ppp),
            'undetected_ppp_path_rates':posterior['undetected_ppp_path_rates'],
            'shared_nuisance_mean':float(z_mean),
            'shared_nuisance_variance':float(max(0,z_second-z_mean*z_mean)),
            'record_origin_probabilities':origin,
            'cross_epoch_same_object_probabilities':linked}


def compare(raw, tol=2e-11):
    case=C.validate(raw)
    a=A.solve(case);b=B.solve(case)
    aa=a['components'];bb=b['components']
    if len(aa)!=len(bb) or [t['id'] for t in aa]!=[t['id'] for t in bb]:
        raise C.Refusal('R71_INDEPENDENT_POSTERIOR_SUPPORT_MISMATCH')
    maxima={'component_logmass':0.,'component_probability':0.,'gaussian_mean':0.,
            'gaussian_covariance':0.}
    for x,y in zip(aa,bb):
        if (x['groups']!=y['groups'] or x['coordinates']!=y['coordinates'] or
            x['field_path']!=y['field_path'] or x['bernoulli_path']!=y['bernoulli_path'] or
            x['detected_ppp_objects']!=y['detected_ppp_objects'] or
            x['bernoulli_exists']!=y['bernoulli_exists'] or
            x['bernoulli_alive_epoch1']!=y['bernoulli_alive_epoch1']):
            raise C.Refusal('R71_COMPONENT_SEMANTIC_MISMATCH')
        maxima['component_logmass']=max(maxima['component_logmass'],abs(x['log_mass']-y['log_mass']))
        maxima['component_probability']=max(maxima['component_probability'],abs(x['probability']-y['probability']))
        maxima['gaussian_mean']=max(maxima['gaussian_mean'],float(np.max(np.abs(np.asarray(x['mean'])-np.asarray(y['mean'])))))
        maxima['gaussian_covariance']=max(maxima['gaussian_covariance'],float(np.max(np.abs(np.asarray(x['covariance'])-np.asarray(y['covariance'])))))
    sumA=math.fsum(x['probability'] for x in aa)
    sumB=math.fsum(x['probability'] for x in bb)
    if abs(sumA-1)>tol or abs(sumB-1)>tol:
        raise C.Refusal('R71_POSTERIOR_NOT_NORMALIZED')
    if (max(maxima.values())>tol or abs(a['log_evidence_density']-b['log_evidence_density'])>tol or
            abs(a['evidence_density']-b['evidence_density'])>tol*max(1,a['evidence_density'])):
        raise C.Refusal('R71_REFERENCE_NUMERIC_MISMATCH')
    s=summary(a,case)
    for by_record in s['record_origin_probabilities'].values():
        if abs(sum(by_record.values())-1)>tol:
            raise C.Refusal('R71_RECORD_ORIGIN_MASS_INVALID')
    if abs(sum(sum(row) for row in s['field_path_probabilities'])-1)>tol:
        raise C.Refusal('R71_FIELD_PATH_MASS_INVALID')
    return {
        'status':'PASS_SCOPED_R71_REFERENCE_A_B',
        'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,
        'model_identity':a['model_identity'],'observation_identity':a['observation_identity'],
        'full_component_count':len(aa),
        'log_evidence_density_A':a['log_evidence_density'],
        'log_evidence_density_B':b['log_evidence_density'],
        'absolute_log_evidence_difference':abs(a['log_evidence_density']-b['log_evidence_density']),
        'full_component_errors':maxima,
        'posterior_summary':s,
        'normalization_A':sumA,'normalization_B':sumB,
        'one_physical_prediction_between_two_epochs':True,
        'runtime_registered':False,'scientific_qualification':False,
        'original_R15_qualified':False,'historical_5850_reexecuted_on_changed_source':False,
        'programme_release':C.RELEASE
    }


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('command',choices=['capabilities','compare'])
    ap.add_argument('--case')
    ap.add_argument('--out')
    args=ap.parse_args()
    if args.command=='capabilities':
        result={'profile_id':C.PROFILE_ID,'two_physical_epochs':True,
                'simultaneous_sensor_opportunities_per_epoch':2,
                'unbounded_PPP_prior':True,
                'continuous_Gaussian_object_and_shared_nuisance':True,
                'dynamic_two_state_Markov_field':True,
                'general_state_dependent_detection':False,
                'general_correlated_sensor_residuals':False,
                'general_continuous_field_posterior':False,
                'general_trajectory_PMBM':False,
                'correction_journal_admitted':False,
                'runtime_registered':False,'programme_release':C.RELEASE}
    else:
        if not args.case:ap.error('--case required for compare')
        result=compare(json.loads(Path(args.case).read_text()))
    encoded=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n'
    if args.out:
        path=Path(args.out)
        if path.exists():raise C.Refusal('R71_REFUSE_OUTPUT_OVERWRITE')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(encoded)
    print(encoded)

if __name__=='__main__':main()
