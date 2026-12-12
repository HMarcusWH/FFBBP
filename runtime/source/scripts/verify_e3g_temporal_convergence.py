#!/usr/bin/env python3
"""Gauss-Jacobi order sensitivity test, NOT interval certification."""
import argparse,json
from ffbbp.common import write_json,digest
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_group_bridge_temporal_reference import two_epoch_one_ordinal_reference
from verify_e3g_temporal import synthetic_world

def run(cases=24,seed=20261013,lo=5,hi=7,out=None):
    m=demo_model(max_live=1,max_ever_born=1)
    records=[];failures=[]
    for i in range(cases):
        epochs,_=synthetic_world(m,i,seed)
        a=two_epoch_one_ordinal_reference(m,epochs,order=lo)
        b=two_epoch_one_ordinal_reference(m,epochs,order=hi)
        differences={key:abs(a[key]-b[key]) for key in
              ('log_evidence','p_present_epoch0','p_present_epoch1','p_survived_epoch0_to_epoch1')}
        worst=max(differences.values())
        okay=worst<=1e-7
        if not okay:failures.append(i)
        records.append({'case':i,'source_digest':digest([ep.to_dict() for ep in epochs]),
                   'worst_abs_difference':worst,'differences':differences,
                   'status':'PASS' if okay else 'FAIL'})
    data={'schema':'FFBBP_E3_G_TWO_EPOCH_NUMERIC_QUADRATURE_CONVERGENCE_V1',
          'claim':'SOFT_ONLY','low_order':lo,'high_order':hi,'cases':cases,'seed':seed,
          'passed':cases-len(failures),'failed':len(failures),'failed_cases':failures,
          'max_absolute_difference':max(r['worst_abs_difference'] for r in records),
          'numerical_convergence_not_certified_interval':True,'records':records}
    if out:write_json(out,data)
    return data
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--cases',type=int,default=24)
    a.add_argument('--seed',type=int,default=20261013)
    a.add_argument('--low-order',type=int,default=5)
    a.add_argument('--high-order',type=int,default=7)
    a.add_argument('--out',required=True);args=a.parse_args()
    result=run(args.cases,args.seed,args.low_order,args.high_order,args.out)
    print(json.dumps({'passed':result['passed'],'failed':result['failed'],'max_absolute_difference':result['max_absolute_difference']},indent=2))
    raise SystemExit(0 if not result['failed'] else 2)
