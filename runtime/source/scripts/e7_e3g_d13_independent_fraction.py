"""D13 separate, NO ffbbp import: recompute two-epoch marked-error algebra.

Imports frozen D2 population moments, frozen D12 source Janossy envelopes,
and the frozen D11 synthetic model coefficients. It does not prove that those
separate earlier source-law certificates apply to physical sensors.
"""
from __future__ import annotations
import argparse,hashlib,json
from decimal import Decimal,localcontext
from fractions import Fraction as F
from math import isqrt
from pathlib import Path


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def b(x):return F.from_float(x) if type(x)is float else F(x)
def sqrt3_48_up():
    d=10**48
    n=isqrt(3*d*d)
    if n*n<3*d*d:n+=1
    assert (n-1)**2<3*d*d<=n*n
    return F(n,d)

def execute(root):
    root=Path(root)
    ev=root/'evidence'
    sp=ev/'e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json'
    dp=ev/'e7_e3g_d2_research/MOMENTS_B016_B017_TWO_EPOCH.json'
    cp=ev/'e7_e3g_d12_research/D12_NODE_AND_REPORTED_POSTERIOR_CERTIFICATE.json'
    spec=read(sp);d2=read(dp);d12=read(cp)
    if d2['claim']!='SOFT_ONLY' or d12['claim']!='SOFT_ONLY':raise ValueError('frozen source claims mismatch')
    group=spec['model']['group'];base=group['base'];m=spec['model']
    R={1:F(1,2),2:sqrt3_48_up()/6,3:F(2,9)}
    n0=F(d2['E_N1_upper_exact']);n1=F(d2['E_N2_upper_exact'])
    fmax=[max(abs(b(v[j])) for v in base['field_values']) for j in range(2)]
    r=[b(k)/(b(pair[0])+b(pair[1])+b(k)) for pair,k in zip(group['beta_initial'],group['persistence'])]
    fr=max(sum(map(b,row),F(0)) for row in [base['field_initial'],*base['field_transition']])
    er=max(sum(map(b,row),F(0)) for row in [*m['extent_initial_by_site'],*(u for site in m['extent_transition_by_site'] for u in site)])
    cap=fr**2*er**4
    cd=[[F(u) for u in record] for record in ((x['C_exact'],x['D_exact']) for x in d12['per_epoch_Janossy_C_D'])]
    C0,D0=cd[0];C1,D1=cd[1]
    gm=abs(b(base['field_motion_gain']));gr=abs(b(m['field_return_gain']))
    z=F(d12['unchanged_exact_real_zero_birth_evidence_lower_exact'])
    out={}
    for order,radius in R.items():
        x0=radius*n0*sum(fmax,F(0))
        x1=radius*sum((a*(n1+k*n0) for a,k in zip(fmax,r)),F(0))
        spatial=gm*(x0+x1)
        jan=gr*(C1*D0*x0+C0*D1*x1)
        raw=cap*(C0*C1*spatial+jan)
        trivial=cap*C0*C1
        use=min(raw,trivial)
        out[str(order)]={'transport_R_exact':str(radius),'raw_exact':str(raw),'best_exact':str(use),
            'posterior_margin':bool(use<z),'nontrivial_density':bool(raw<trivial)}
    return {'schema':'FFBBP_D13_INDEPENDENT_STANDARD_LIBRARY_FRACTION_COMPOSITION_V1',
       'claim':'SOFT_ONLY','decision':'ABSTAIN','parent_references':{
           'D11_scenario':sha(sp),'D2_moments':sha(dp),'D12_envelope':sha(cp)},
       'frozen_D2_population_moments_assumed_as_prior_lemma':True,
       'frozen_D12_Gaussian_Janossy_envelopes_assumed_as_prior_lemma':True,
       'independent_D13_module_imported':False,
       'orders':out,'positive_exact_real_evidence_floor_exact':str(z),
       'continuous_W_posterior_error_certified':False,'real_sensor_claim':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
    v=a.parse_args();out=execute(v.root)
    Path(v.out).parent.mkdir(parents=True,exist_ok=True)
    Path(v.out).write_text(json.dumps(out,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print('independent Fraction comparison generated, orders 1/2/3, no posterior certificate')
