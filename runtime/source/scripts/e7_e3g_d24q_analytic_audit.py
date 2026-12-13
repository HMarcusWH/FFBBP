"""Independent D24Q analytic witness audit, not a formal interval proof.

Sympy derivatives are derived from source generative formulas rather than
calling the FFBBP forward-jets. High-precision point probes check the entire
site/extent/shared-nuisance Janossy mixture against certified rational
curvature suprema. Source models are ONLY loaded for pinned coefficients.
"""
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
import mpmath as mp
import sympy as sp
import json,hashlib
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24k_survivor_taylor import _curvature_cert

SCHEMA='FFBBP_D24Q_INDEPENDENT_SECOND_DERIVATIVE_AND_BETA_PROOF_AUDIT_V1'

def symbolic():
    # Nonlinear one-sign marked Poisson-Gaussian Janossy.
    g,r,k,c,d=sp.symbols('g r k c d',positive=True)
    z=sp.exp(g*r)
    v=sp.exp(-k*z)*(c+d*z)
    expected=g*g*sp.exp(-k*z)*(z*(d-k*(c+d*z))+z*z*(k*k*(c+d*z)-2*k*d))
    assert sp.simplify(sp.diff(v,r,2)-expected)==0
    # Binary-site positive Gibbs softmax; four-site extension has slopes ±h.
    h,pr0,pr1=sp.symbols('h pr0 pr1',positive=True)
    p=pr1*sp.exp(h*r)/(pr0*sp.exp(-h*r)+pr1*sp.exp(h*r))
    assert sp.simplify(sp.diff(p,r)-2*h*p*(1-p))==0
    assert sp.simplify(sp.diff(p,r,2)-4*h*h*p*(1-p)*(1-2*p))==0
    # Exact Beta(alpha,2) sqrt-transform CDFs for frozen half-integer shapes.
    y=sp.symbols('y',positive=True)
    assert sp.simplify(sp.diff(3*y**4-2*y**6,y)-12*y**3*(1-y*y))==0
    assert sp.simplify(sp.diff((7*y**5-5*y**7)/2,y)-sp.Rational(35,2)*y**4*(1-y*y))==0
    # Mean and maximum Beta variance over a parent W interval.
    a,S=sp.symbols('a S',positive=True)
    vv=a*(S-a)/(S*S*(S+1))
    assert sp.simplify(sp.diff(vv,a)-(S-2*a)/(S*S*(S+1)))==0
    return 6

def m(x):
    v=Q.from_float(float(x)) if isinstance(x,float) else (x if isinstance(x,Q) else Q(x))
    return mp.mpf(v.numerator)/v.denominator

def mp_full(model,profile,field,oldsite,oldext,response):
    b=model.group.base
    h=m(b.field_motion_gain); g=m(model.field_return_gain)
    srow=[m(b.motion_transition[oldsite][s])*mp.exp((2*s-1)*h*response) for s in (0,1)]
    sden=sum(srow)
    rho=m(profile.shared_state_probability)
    value=mp.mpf(0)
    for site in (0,1):
        siteweight=srow[site]/sden
        for extent in (0,1):
            ew=m(model.extent_transition_by_site[site][oldext][extent])
            idx=site*model.observation.E+extent
            nuisance=mp.mpf(0)
            for sign,weight in ((0,1-rho),(-1,rho/2),(1,rho/2)):
                if weight==0:continue
                a={};c={};G={}
                for sensor in ('A','B'):
                    prm=profile.sensors[sensor];law=model.observation.sensors[sensor]
                    gain=1+sign*m(prm.relative_count_gain)
                    a[sensor]=gain*m(law['rates'][idx])
                    c[sensor]=gain*m(law['clutter_rate'])
                law=model.observation.sensors['B'];prm=profile.sensors['B']
                mark=mp.mpf(1)/4
                bias=sign*m(prm.mark_bias[0])
                mu0=m(law['clutter_mean'][0])+bias
                v0=m(law['clutter_covariance'][0][0])
                mu1=m(law['means'][idx][0])+bias
                v1=m(law['covariances'][idx][0][0])
                g0=mp.exp(-(mark-mu0)**2/(2*v0))/mp.sqrt(2*mp.pi*v0)
                g1=mp.exp(-(mark-mu1)**2/(2*v1))/mp.sqrt(2*mp.pi*v1)
                K=a['A']+a['B']; C=c['B']*g0; D=a['B']*g1
                z=mp.exp(g*response)
                report=m(profile.sensors['A'].report_empty)*m(prm.report_nonempty)
                nuisance += weight*report*mp.exp(-c['A']-c['B']-K*z)*(C+D*z)
            value += siteweight*ew*nuisance
    return value

def run(root):
    mp.mp.dps=80
    identities=symbolic()
    model,profile,epochs=load(root)
    probes=[];lower_margin=None
    for f,s,e in product((0,1),repeat=3):
        cap=_curvature_cert(model,profile,s,e,f,4)
        coeff=[m(c) for c in model.group.base.field_values[f]]
        lower=sum(min(mp.mpf(0),c) for c in coeff)
        upper=sum(max(mp.mpf(0),c) for c in coeff)
        for frac in (Q(0),Q(1,8),Q(1,3),Q(1,2),Q(2,3),Q(7,8),Q(1)):
            r=lower+(upper-lower)*m(frac)
            d2=mp.diff(lambda x:mp_full(model,profile,f,s,e,x),r,2)
            cap_mp=m(cap)
            if not mp.isfinite(d2) or abs(d2)>cap_mp:
                raise AssertionError('D24Q inherited D24K curvature bound violated at independent point')
            margin=cap_mp-abs(d2)
            lower_margin=margin if lower_margin is None else min(margin,lower_margin)
            probes.append({'field':f,'oldsite':s,'oldextent':e,'relative_point':str(frac),
                'second_derivative_mp80':mp.nstr(d2,35),'source_interval_curvature_upper':str(cap)})
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'identities_symbolically_proved':identities,'derivative_numeric_probes':len(probes),
        'all_probes_within_rational_cap':True,
        'minimum_nonnegative_cap_headroom_mp80':mp.nstr(lower_margin,35),
        'mpmath_decimal_precision':mp.mp.dps,
        'proof_limit':'Point probes do not replace global interval induction over all source paths; no formal end-to-end proof',
        'no_new_observation_or_real_world_claim':True,'samples':probes}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True)
    p.add_argument('--out',required=True)
    a=p.parse_args()
    dest=Path(a.out)
    if dest.exists():raise ValueError('D24Q audit refuses overwrite')
    print('D24Q independent symbolic and 80-digit audit',flush=True)
    r=run(Path(a.root))
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24Q AUDIT',r['identities_symbolically_proved'],'symbolic identities',r['derivative_numeric_probes'],'probes, headroom',r['minimum_nonnegative_cap_headroom_mp80'],flush=True)
    print('D24Q AUDIT SHA',hashlib.sha256(dest.read_bytes()).hexdigest(),flush=True)
