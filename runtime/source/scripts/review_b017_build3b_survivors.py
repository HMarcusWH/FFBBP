"""Independent Build3B reviewer: no imports from ffbbp; separate rational engine.

Proves stored survivor Beta brackets via fresh series and integer fixed-point
intervals at a *higher precision* than the constructor. It recomputes frozen
source SciPy q2 values but does not trust them as mathematical CDF evidence.
This is a source-model audit, not a Lean proof or a source floating-op theorem.
"""
from __future__ import annotations
import hashlib, json, sys
from fractions import Fraction as Q
from itertools import product
from math import isqrt
from pathlib import Path
import numpy as np
from scipy.special import betaincinv

PROTOCOL='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
MODEL='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
PROFILE='4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32'
OBS={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a',
     'C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'}
SCHEMA='FFBBP_B017_BUILD3B_SURVIVOR_PARENT_PROPAGATED_Q2_CERTIFICATE_V1'
R=Q(1,10**14)
S=10**89
BITS=60
TRUNC=110


def refuse(msg):raise ValueError('BUILD3B_INDEPENDENT_REFUSAL: '+msg)

def ceil(n,d):return (n+d-1)//d

def pow_interval(x:Q,a:Q):
    if not 0<x<=1 or not 0<a<20:refuse('power out of range')
    lower=x.numerator*S//x.denominator
    upper=ceil(x.numerator*S,x.denominator)
    roots=[(lower,upper)]
    for _ in range(BITS):
        lower=isqrt(lower*S)
        upper=math_ceil_sqrt(upper*S)
        roots.append((lower,upper))
    def pwr(exp):
        nint,nrest=divmod(exp,1<<BITS)
        a,b=S,S
        xxlo,xxhi=roots[0]
        def mlo(v,w):return v*w//S
        def mhi(v,w):return ceil(v*w,S)
        while nint:
            if nint%2:a=mlo(a,xxlo);b=mhi(b,xxhi)
            xxlo=mlo(xxlo,xxlo);xxhi=mhi(xxhi,xxhi)
            nint//=2
        for k in range(BITS):
            if nrest & (1<<(BITS-k-1)):
                v,w=roots[k+1]
                a=mlo(a,v);b=mhi(b,w)
        return Q(a,S),Q(b,S)
    klo=a.numerator*(1<<BITS)//a.denominator
    kup=klo+int(a!=Q(klo,1<<BITS))
    return pwr(kup)[0],pwr(klo)[1]


def math_ceil_sqrt(v):
    k=isqrt(v)
    return k if k*k==v else k+1


def j_bound(a:Q,b:Q,x:Q):
    if not 1<a<20 or not 1<b<20 or not 0<x<=Q(1,2):refuse('Beta domain')
    # Independently sum via coefficient list and Horner, unlike forward series.
    coeffs=[Q(1)]
    for k in range(TRUNC):
        coeffs.append(coeffs[-1]*(Q(k+1)-b)/(k+1))
    poly=Q(0)
    for k in range(TRUNC-1,-1,-1):
        poly=poly*x + coeffs[k]/(a+k)
    rem=abs(coeffs[TRUNC])*x**TRUNC/((a+TRUNC)*(1-x))
    if poly<=rem:refuse('no positive beta integral lower')
    pl,pu=pow_interval(x,a)
    return pl*(poly-rem),pu*(poly+rem)


def cdf_bound(a:Q,b:Q,x:Q):
    mid=j_bound(a,b,Q(1,2));comp=j_bound(b,a,Q(1,2))
    denom_lo=mid[0]+comp[0];denom_hi=mid[1]+comp[1]
    if denom_lo<=0:refuse('no positive normalizer')
    if x<=Q(1,2):
        nlo,nhi=j_bound(a,b,x)
        return max(Q(0),nlo/denom_hi),min(Q(1),nhi/denom_lo)
    nlo,nhi=j_bound(b,a,1-x)
    return max(Q(0),1-nhi/denom_lo),min(Q(1),1-nlo/denom_hi)


def sqrt_box(x,scale=10**70):
    k=isqrt(x.numerator*scale**2//x.denominator)
    lo=Q(k,scale);hi=Q(k+1,scale)
    if not lo*lo<=x<hi*hi:refuse('sqrt enclosure error')
    return lo,hi


def uniforms():
    sl,sh=sqrt_box(Q(3))
    return ((Q(1,2)-1/(2*sl),Q(1,2)-1/(2*sh)),
            (Q(1,2)+1/(2*sh),Q(1,2)+1/(2*sl)))


def birth_cdf(a,x):
    if a==Q(2):return x*x*(3-2*x),x*x*(3-2*x)
    if a==Q(5,2):
        sl,sh=sqrt_box(x)
        v=x*x*(7-5*x)/2
        return v*sl,v*sh
    refuse('unsupported exact birth law')


def review(root:Path,evidence:Path):
    path=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PROTOCOL:refuse('wrong source protocol SHA')
    original=json.loads(raw)
    idx=json.loads((evidence/'BUILD3B_EVIDENCE_INDEX.json').read_bytes())
    if idx.get('claim')!='SOFT_ONLY' or idx.get('classification')!='PRIVATE' or idx.get('ancestor_archive_sha256')!='7b02817890640332e2f9aab0370424b7c0fd80eb62f7023df5ec1071884ec668':refuse('invalid lineage/status')
    for k in ('source_integrands_complete','continuous_beta_error_certified','full_joint_posterior_TV_certified','operational_claim_authorized'):
        if idx.get(k) is not False:refuse('promoted index science')
    if len(idx.get('cases',[]))!=2 or {x['case_id'] for x in idx['cases']}!=set(OBS):refuse('case coverage')
    U=uniforms()
    for item in idx['cases']:
        cid=item['case_id'];filename=item['filename']
        if filename!=cid+'_build3b_survivor_beta_certificate.json':refuse('wrong evidence filename')
        by=(evidence/filename).read_bytes()
        if hashlib.sha256(by).hexdigest()!=item['sha256']:refuse('SHA of payload changed')
        c=json.loads(by)
        if c.get('schema')!=SCHEMA or c.get('case_id')!=cid or c.get('protocol_sha256')!=PROTOCOL or c.get('model_sha256')!=MODEL or c.get('profile_sha256')!=PROFILE or c.get('observation_sha256')!=OBS[cid]:refuse('source scope changed')
        if c.get('handling')!='PRIVATE' or c.get('claim')!='SOFT_ONLY':refuse('claim status changed')
        for key in ('complete_C06_C08_source_integrands_certified','source_entire_binary64_operations_certified',
                    'continuous_beta_quadrature_error_certified','continuous_to_finite_q2_joint_posterior_error_certified',
                    'source_sensor_authenticity_established','operational_claim_authorized'):
            if c.get(key) is not False:refuse('false scientific promotion')
        if c.get('initial_beta_node_abs_error_upper')!=str(R) or c.get('parent_propagated_survivor_beta_abs_error_upper')!=str(R):refuse('wrong bounds')
        if c.get('q2_parent_combinations')!=4 or c.get('q2_survivor_coordinate_checks')!=16 or c.get('source_gauss_legendre_order')!=2:refuse('incomplete enumeration')
        orig=[x for x in original['cases'] if x['id']==cid]
        if len(orig)!=1:refuse('ambiguous source')
        data=orig[0];group=data['model']['group'];initial=group['beta_initial'];persistence=group['persistence']
        if initial!=[[2.0,2.0],[2.5,2.0]] or persistence!=[9.0,8.0]:refuse('source model shape')
        if data['epochs'][1]['epoch']['opportunities'][1]['status'] != ('UNAVAILABLE' if cid.startswith('C06') else 'ACTIVE'):
            refuse('changed C06/C08 sensor distinction')
        roots=np.polynomial.legendre.leggauss(2)[0]
        us=tuple(float((t+1)/2) for t in roots)
        init_weights=[[float(betaincinv(*initial[j],u)) for u in us] for j in range(2)]
        parents=list(product(init_weights[0],init_weights[1]))
        certs=c['initial_node_certificates']
        if len(certs)!=4 or {(e['axis'],e['node']) for e in certs}!={(i,j) for i in range(2) for j in range(2)}:refuse('initial nodes absent')
        for rec in certs:
            j,i=rec['axis'],rec['node'];v=init_weights[j][i]
            if rec['source_value']!=v:refuse('initial source float mismatch')
            q=Q.from_float(v)
            if Q(rec['bracket_lower'])!=q-R or Q(rec['bracket_upper'])!=q+R:refuse('initial bracket forgery')
            lmax=birth_cdf(Q.from_float(float(initial[j][0])),q-R)[1]
            hmin=birth_cdf(Q.from_float(float(initial[j][0])),q+R)[0]
            if not (lmax<U[i][0] and hmin>U[i][1]):refuse('initial q2 bracket failed')
        rows=c['survivor_node_certificates']
        if len(rows)!=16 or {(e['parent_index'],e['axis'],e['child_node']) for e in rows} != {(p,j,u) for p in range(4) for j in range(2) for u in range(2)}:refuse('missing survivor index')
        minmargin=None
        for rec in rows:
            pi,j,ci=rec['parent_index'],rec['axis'],rec['child_node']
            pw=parents[pi]
            if rec['source_parent_pair']!=list(pw):refuse('mutated source parent')
            a0,b0=initial[j];k=persistence[j]
            aa=a0+k*pw[j];bb=b0+k*(1-pw[j])
            sf=float(betaincinv(aa,bb,us[ci]))
            if rec['source_survivor_value']!=sf:refuse('mutated source child quantile')
            q=Q.from_float(sf);w=Q.from_float(pw[j]);aa=Q.from_float(a0);bb=Q.from_float(b0);k=Q.from_float(k)
            al=aa+k*(w-R);ah=aa+k*(w+R)
            bh=bb+k*(1-w+R);bl=bb+k*(1-w-R)
            if (Q(rec['parent_lower']),Q(rec['parent_upper']))!=(w-R,w+R):refuse('parent bracket changed')
            if (Q(rec['alpha_lower']),Q(rec['alpha_upper']),Q(rec['beta_lower']),Q(rec['beta_upper']))!=(al,ah,bl,bh):refuse('shape enclosure changed')
            if (Q(rec['survivor_lower']),Q(rec['survivor_upper']))!=(q-R,q+R):refuse('child bracket changed')
            if (Q(rec['uniform_node_lower']),Q(rec['uniform_node_upper']))!=U[ci]:refuse('Gauss exact node changed')
            aupper=cdf_bound(al,bh,q-R)[1]
            alower=cdf_bound(ah,bl,q+R)[0]
            reported_hi=Q(rec['CDF_at_lower_upper_outward'])
            reported_lo=Q(rec['CDF_at_upper_lower_outward'])
            if not (aupper<=reported_hi<U[ci][0]<=U[ci][1]<reported_lo<=alower):
                refuse('rational CDF re-enclosure or monotonicity failed')
            margin=min(U[ci][0]-reported_hi,reported_lo-U[ci][1])
            if Q(rec['minimum_strict_rational_margin'])!=margin:refuse('margin forged')
            minmargin=margin if minmargin is None else min(minmargin,margin)
        if Q(c['minimum_strict_rational_margin'])!=minmargin or minmargin<=0:refuse('global margin')
        if item['verified_coordinate_nodes']!=16 or item['minimum_strict_margin_exact']!=c['minimum_strict_rational_margin']:refuse('index result mismatch')
    return {'status':'PASS','scope':'EXACT_RATIONAL_FROZEN_INITIAL_AND_SURVIVOR_Q2_BRACKETS','cases':len(OBS),
            'survivor_scalar_checks':32,'complete_integrands':False,'continuous_beta_TV':False}

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python scripts/review_b017_build3b_survivors.py SOURCE_ROOT EVIDENCE_ROOT')
    print(json.dumps(review(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True))
