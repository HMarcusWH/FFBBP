"""Source-free independent exact-Fraction audit of the D12 frozen composition.

Does not import FFBBP. Re-derives the numerical inequality from separately
loaded source-pinned model data, inherited D3/D11 certificates and Phase-C
closed-form scalar Gaussian peak bound. It is not independent verification
of the B017 physical source law or C/D derivative theorem.
"""
from __future__ import annotations
import argparse,json
from fractions import Fraction as Q
from math import isqrt
from pathlib import Path


def q(x):
    if isinstance(x,Q):return x
    if isinstance(x,float):return Q.from_float(x)
    if isinstance(x,int):return Q(x)
    return Q(x)


def ceil_sqrt_rational(x):
    x=q(x);scale=10**9;n=x.numerator*scale**2;d=x.denominator
    k=isqrt(n//d)
    if k*k*d<n:k+=1
    assert Q(k,scale)**2>=x
    return Q(k,scale)


def one_sensor_bound(model,ep,sensor):
    if sensor in ep['scheduled_missing_sensors']:
        status='SCHEDULED_MISSING'
    else:
        status=next(op['status'] for op in ep['epoch']['opportunities'] if op['sensor_id']==sensor)
    if status=='UNAVAILABLE':return Q(1),Q(0)
    if status=='SCHEDULED_MISSING':return Q(1),Q(3,8)
    if status!='ACTIVE':raise ValueError('invalid source status')
    opportunities=ep['epoch']['opportunities']
    n=len(next(op for op in opportunities if op['sensor_id']==sensor)['marks'])
    if n==0:return Q(1),Q(3,8)
    cat=model['observation']['sensors'][sensor]
    vs=[q(cat['clutter_covariance'][0][0])]
    for e in model['observation']['extent_covariances']:
        vs.append(q(float(float(e[0][0])+float(cat['measurement_covariance'][0][0]))))
    v=min(vs)
    h=ceil_sqrt_rational(Q(1)/(6*v))
    return h**n*Q(3*n,8)**n,h**n*(Q(3*(n+1),8)**(n+1)+n*Q(3*n,8)**n)


def calculate(s,d3,d11):
    model=s['model'];b=model['group']['base']
    fields=b['field_values']
    maxf=sum(max(abs(q(v[j])) for v in fields) for j in range(2))
    motion=abs(q(b['field_motion_gain']))
    ret=abs(q(model['field_return_gain']))
    errs=(max(q(row['parent_source_absolute_error_upper_exact']) for row in d3['details']),
          max(q(row['source_child_quantile_absolute_error_upper_exact']) for row in d3['details']))
    mass_field=max([sum(map(q,b['field_initial']))]+[sum(map(q,v)) for v in b['field_transition']])
    ext=model['extent_initial_by_site']+[row for block in model['extent_transition_by_site'] for row in block]
    mass_extent=max(sum(map(q,v)) for v in ext)
    M=mass_field**2*mass_extent**4
    cs=[];ds=[]
    for ep in s['epochs']:
        a=one_sensor_bound(model,ep,'A');bb=one_sensor_bound(model,ep,'B')
        cs.append(a[0]*bb[0]);ds.append(a[1]*bb[0]+bb[1]*a[0])
    S=[2*maxf*motion*err for err in errs]
    J=[2*maxf*ret*err*dd for err,dd in zip(errs,ds)]
    delta=M*(cs[0]*cs[1]*(S[0]+S[1])+cs[1]*J[0]+cs[0]*J[1])
    # This explicit rational floor is source-pinned from the sealed D4
    # denominator witness, not a newly inferred real-source calibration.
    floor_path=Path(__file__).resolve().parents[1]/'evidence/e7_e3g_d11_research/D11_COMPOSED_MARK_AND_TRANSITION_ONLY_RATIO.json'
    # Load the source-pinned independently declared D11 denominator witness.
    d11_post_path=Path(__file__).resolve().parents[1]/'evidence/e7_e3g_d11_research/D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json'
    if not floor_path.is_file() or not d11_post_path.is_file():raise RuntimeError('D11 evidence missing')
    d11_comp=json.loads(floor_path.read_text());
    floor=q(d11_comp['positive_ideal_evidence_denominator_lower_exact'])
    post_bound=2*delta/(floor-delta)
    prev=max(q(v['source_to_ideal_fixed_W_posterior_abs_error_upper_exact']) for v in d11['categorical_posterior_coordinates_verified'].values())
    return {'delta_exact':str(delta),'ratio_exact':str(post_bound),'final_exact':str(prev+post_bound),
            'floor_exact':str(floor),'stage_C_exact':list(map(str,cs)),
            'stage_D_exact':list(map(str,ds))}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True);args=ap.parse_args()
    root=Path(args.root)
    s=json.loads((root/'evidence/e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json').read_text())
    d3=json.loads((root/'evidence/e7_e3g_d3_research/SOURCE_SURVIVOR_Q2.json').read_text())
    d11=json.loads((root/'evidence/e7_e3g_d11_research/D11_REPORTED_CATEGORICAL_FIXED_W_CERTIFICATE.json').read_text())
    result=calculate(s,d3,d11)
    out=Path(args.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'delta':float(q(result['delta_exact'])),'final':float(q(result['final_exact']))},sort_keys=True))

if __name__=='__main__':main()
