"""Bounded continuous-field H A/B comparison; strictly nonoperational."""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
import numpy as np
from ffbbp import p1p2_r74_contract as C
from ffbbp import p1p2_r74_ref_a as A
from ffbbp_research_reference import p1p2_r74_oracle_b as B

TOL=2e-11


def compare(case):
    case=C.validate(case)
    a=A.solve(case);b=B.solve(case)
    ids_a=[x['id'] for x in a['components']];ids_b=[x['id'] for x in b['components']]
    if ids_a!=ids_b:raise C.Refusal('R74_FULL_ORIGIN_SUPPORT_MISMATCH')
    delta={'log_mass':0.,'probability':0.,'mean':0.,'covariance':0.}
    for x,y in zip(a['components'],b['components']):
        if x['coordinates']!=y['coordinates'] or x['groups']!=y['groups']:
            raise C.Refusal('R74_COMPONENT_SCHEMA_MISMATCH')
        for k in ('log_mass','probability'):
            delta[k]=max(delta[k],abs(x[k]-y[k]))
        for k in ('mean','covariance'):
            delta[k]=max(delta[k],float(np.max(np.abs(np.asarray(x[k])-np.asarray(y[k])))))
    other={k:float(np.max(np.abs(np.asarray(a[k])-np.asarray(b[k]))))
           for k in ('common_posterior_mean','common_posterior_covariance')}
    evidence=abs(a['log_evidence_density']-b['log_evidence_density'])
    pa=math.fsum(x['probability'] for x in a['components'])
    pb=math.fsum(x['probability'] for x in b['components'])
    if max(*delta.values(),*other.values(),evidence,abs(pa-1),abs(pb-1)) > TOL:
        raise C.Refusal('R74_A_B_NUMERIC_MISMATCH_OR_BAD_NORMALIZATION')
    return {'schema':'FFBBP_R74_FULL_ORIGIN_AND_GAUSSIAN_OVERLAP_RECEIPT_V1',
            'profile_id':C.PROFILE_ID,'model_identity':a['model_identity'],
            'observation_identity':a['observation_identity'],
            'status':'PASS_SCOPED_R74_A_B_FULL_JOINT_REPRESENTED_POSTERIOR',
            'components':len(ids_a),'max_differences':delta,
            'common_posterior_differences':other,
            'absolute_log_evidence_difference':evidence,
            'evidence_density_a':a['evidence_density'],
            'evidence_density_b':b['evidence_density'],
            'sum_probabilities_a':pa,'sum_probabilities_b':pb,
            'field_representation':a['field_representation'],
            'sensor_residual_representation':a['sensor_residual_representation'],
            'runtime_registered':False,'science_qualified':False,
            'numeric_scope':C.NUMERIC_SCOPE,'programme_release':'DENY_FULL_RELEASE'}


def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['compare','capabilities'])
    p.add_argument('--case',default=None)
    a=p.parse_args()
    if a.command=='capabilities':
        print(json.dumps({'model_id':C.MODEL_ID,'profile_id':C.PROFILE_ID,'physical_epochs':2,
                          'active_sensor_opportunities':4,'max_marks':4,'dynamic_field':'CONTINUOUS_GAUSSIAN',
                          'sensor_residual':'CORRELATED_GAUSSIAN_TARGET_MARKS_ONLY',
                          'persistent_journal':False,'release':C.RELEASE},sort_keys=True));return
    if not a.case:raise SystemExit('R74_CASE_REQUIRED')
    print(json.dumps(compare(json.loads(Path(a.case).read_text())),sort_keys=True,indent=2))

if __name__=='__main__':main()
