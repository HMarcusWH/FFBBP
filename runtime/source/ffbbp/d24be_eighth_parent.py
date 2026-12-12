"""D24BE: source-conditional eighth-parent Beta refinement for one k=1 history.

PRIVATE/SOFT_ONLY. This module does not prove inherited full Python real arithmetic
DAG. It reuses source-anchored interval emission/site/Janossy primitives from D24AV.
No relaxation of frozen C06/C08 source, W-free count estimand, or data roles.
"""
from __future__ import annotations
from functools import lru_cache
from fractions import Fraction as F
from itertools import product
from math import isqrt
from pathlib import Path
import hashlib,json
from ffbbp.d24av_survivor_parent_quarter import (
    survivor_axis0_half_cdf_at_parent_quarter,
    birth_cell_mass, SURVIVOR_CLASSES, D24AU_DIGESTS,
    exp_bounds, Refusal, ordered, f, mixed_site_intervals,
    _source_pop_first_bounds, admitted_case, cell_epoch_emission,
    extent_weight, bounded_expectation_by_site,checked_json,
    CASES, PROTOCOL_SHA, CASE_SHAS,
)
from ffbbp.d24at_birth_cell_envelopes import cell_sites
from ffbbp.d24au_survivor_beta_cells import conditional_survivor_cell_mass,cell_box
from ffbbp.d24ay_error_budget import (
    HISTORY_COUNTS, frac, analyze_doc, load_parent,
)

BETA_GRID=2048
FIX_SCALE=1<<80
TARGET='1_births_survive_no_late'
PARENT_SHA={
 'C06_B1_unavailable_unscheduled':'9f8ccc1d5d2f5a7b4ff8d3e5ef35859b1f7a77210bbc413d7c46cec356ea21d6',
 'C08_B1_shift_minus025':'b2264184c99f19b3496afcc7188a63a11f3ad2b2883fd7df2a8fa3c6cbc569d5',
}

def root8(z:int)->int:
    if type(z)!=int or z<0:raise Refusal('root domain')
    return isqrt(isqrt(isqrt(z)))

def power_fixed(x:F,e:F):
    x,e=F(x),F(e)
    if not (0<=x<=1) or not e>0 or e.denominator not in (1,2,4,8):
        raise Refusal('outside fixed rational root domain')
    if not x:return 0,0
    if x==1:return FIX_SCALE,FIX_SCALE
    numer=x.numerator**e.numerator*FIX_SCALE**e.denominator
    denom=x.denominator**e.numerator
    a=numer//denom
    q=e.denominator
    lower={1:lambda t:t,2:isqrt,4:lambda t:isqrt(isqrt(t)),8:root8}[q](a)
    upper=lower if lower**q*denom==numer else lower+1
    return lower,upper

@lru_cache(maxsize=16000)
def density_fixed(t:F,a:F,b:F):
    t,a,b=F(t),F(a),F(b)
    if not 0<=t<=1 or min(a,b)<=1:raise Refusal('density domain')
    if t in (0,1):return (0,0)
    x=power_fixed(t,a-1);y=power_fixed(1-t,b-1)
    return x[0]*y[0]//FIX_SCALE, (x[1]*y[1]+FIX_SCALE-1)//FIX_SCALE

@lru_cache(maxsize=16)
def cdf_half_rigorous(a:F,b:F,n:int=BETA_GRID):
    a,b=F(a),F(b)
    if n not in (512,1024,2048,4096) or (min(a,b)<=1) or (a+b!=13):
        raise Refusal('unapproved source conditional Beta')
    mode=(a-1)/(a+b-2)
    ml,mh=density_fixed(mode,a,b)
    Nl=Nu=Dl=Du=0
    for i in range(n):
        left=F(i,n);right=F(i+1,n)
        gl=density_fixed(left,a,b);gr=density_fixed(right,a,b)
        lo=min(gl[0],gr[0]);hi=max(gl[1],gr[1])
        if left<=mode<=right:hi=max(hi,mh)
        Dl+=lo;Du+=hi
        if i<n//2:Nl+=lo;Nu+=hi
    if not 0<Nl<=Nu or not 0<Dl<=Du:raise Refusal('nonpositive ratio denominator')
    val=F(Nl,Du),F(Nu,Dl)
    if not 0<val[0]<=val[1]<1:raise Refusal('invalid beta ratio')
    return val

@lru_cache(maxsize=9)
def child_cdf_eighth_endpoint(i:int):
    if type(i)!=int or not 0<=i<=8:raise Refusal('parent endpoint')
    if i%2==0:return survivor_axis0_half_cdf_at_parent_quarter(i//2)
    if i>4:
        a,b=child_cdf_eighth_endpoint(8-i)
        return (1-b,1-a)
    u=F(i,8)
    return cdf_half_rigorous(2+9*u,11-9*u)

@lru_cache(maxsize=16)
def conditional_axis0_eighth(parent_cell:int,child_half:int):
    if type(parent_cell)!=int or parent_cell not in range(8) or child_half not in (0,1):
        raise Refusal('invalid eighth/child cell')
    left=child_cdf_eighth_endpoint(parent_cell)
    right=child_cdf_eighth_endpoint(parent_cell+1)
    if left[0]<right[1]:raise Refusal('Beta MLR ordering contradicted by enclosure')
    return (right[0],left[1]) if child_half==0 else (1-left[1],1-right[0])

@lru_cache(maxsize=16)
def birth_eighth_mass(cell:int):
    if type(cell)!=int or cell not in range(8):raise Refusal('birth cell')
    F0=lambda x:3*x*x-2*x*x*x
    p=F0(F(cell+1,8))-F0(F(cell,8))
    return p,p

def parent_box(c0:int,c1:int):
    return (( (F(c0,8),F(c0+1,8)), (F(c1,2),F(c1+1,2)) ),)

def conditional_child_mass(c0:int,c1:int,child0:int,child1:int):
    u=conditional_axis0_eighth(c0,child0)
    v=conditional_survivor_cell_mass(1,c1,child1)
    return u[0]*v[0],u[1]*v[1]

def source_history_eighth(protocol:Path,case:str):
    """Source-conditional interval for k1/survive/no late birth ONLY."""
    protocol=Path(protocol)
    if hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('protocol changed')
    if case not in CASES:raise Refusal('case changed')
    _,m,p,epochs=admitted_case(protocol,case)
    base=m.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):
        raise Refusal('unsupported source model')
    population=_source_pop_first_bounds(base)[1]
    gsum=sum((f(x) for x in base.group_event_weights),F(0))
    if gsum<=0:raise Refusal('nonpositive group total')
    cache_site={};cache_old={};cache_new={}
    def site(fi,co):
        key=(fi,co)
        if key not in cache_site:cache_site[key]=cell_sites(base,fi,parent_box(*co),False)
        return cache_site[key]
    def earlier(fi,co,where,ext):
        key=(fi,co,where,ext)
        if key not in cache_old:
            _,gain=site(fi,co)
            cache_old[key]=cell_epoch_emission(m,p,epochs[0],gain,(where,),(ext,))
        return cache_old[key]
    def later(fi,child,where,ext):
        key=(fi,child,where,ext)
        if key not in cache_new:
            boxes=cell_box(child)
            sites,response=mixed_site_intervals(base,fi,boxes,1,(where,),False)
            emissions={}
            for coords in sites:
                l=u=F(0)
                for exts in product((0,1),repeat=1):
                    wt=extent_weight(m,coords,exts,1,(ext,))
                    val=cell_epoch_emission(m,p,epochs[1],response,coords,exts)
                    l+=wt*val[0];u+=wt*val[1]
                emissions[coords]=(l,u)
            cache_new[key]=bounded_expectation_by_site(sites,emissions)
        return cache_new[key]
    def event(where):
        s=f(base.survival_by_site[where]);lam=f(base.birth_rate);gamma=f(base.population_coupling)
        egl,egh=exp_bounds(gamma)
        dl=1+lam+s*lam*(egl-1);du=1+lam+s*lam*(egh-1)
        if not (0<dl<=du):raise Refusal('event denominator')
        return s/du,s/dl
    totalL=totalU=F(0);field_pairs={}
    for f0,f1 in product((0,1),repeat=2):
        fieldweight=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gsum**2
        L=U=F(0)
        for c0,c1 in product(range(8),range(2)):
            b0=birth_eighth_mass(c0)
            b1=birth_cell_mass(1,c1)
            birth_lo,birth_hi=b0[0]*b1[0],b0[1]*b1[1]
            sites,_=site(f0,(c0,c1))
            for site0 in (0,1):
                ps=sites[(site0,)];ev=event(site0)
                for ext in (0,1):
                    pe=f(m.extent_initial_by_site[site0][ext]);old_em=earlier(f0,(c0,c1),site0,ext)
                    commonlo=birth_lo*ps[0]*pe*old_em[0]*ev[0]
                    commonhi=birth_hi*ps[1]*pe*old_em[1]*ev[1]
                    for child0,child1 in product((0,1),repeat=2):
                        cc=conditional_child_mass(c0,c1,child0,child1)
                        nn=later(f1,(child0,child1),site0,ext)
                        L+=commonlo*cc[0]*nn[0]
                        U+=commonhi*cc[1]*nn[1]
        lo=fieldweight*population[0]*L;hi=fieldweight*population[1]*U
        field_pairs[f'{f0},{f1}']={'lower_exact':str(lo),'upper_exact':str(hi)}
        totalL+=lo;totalU+=hi
    if not 0<totalL<=totalU:raise Refusal('bad source mass')
    return {'lower_exact':str(totalL),'upper_exact':str(totalU),'field_pair_terms':field_pairs,
            'source_reuses_D24AR_AS_AT_AU_AV_primitives':True}


def new_certificate(root:Path,case:str):
    if case not in PARENT_SHA:raise Refusal('unadmitted frozen C06/C08 case')
    root=Path(root)
    old=load_parent(root,case)
    source=source_history_eighth(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',case)
    inputh={h['history']:h for h in old['history_intervals']}
    target=inputh[TARGET];l0=frac(target['lower_exact']);u0=frac(target['upper_exact'])
    l=max(l0,frac(source['lower_exact']));u=min(u0,frac(source['upper_exact']))
    if l<=0 or l>u:raise Refusal('inconsistent inherited/new source intervals')
    unchanged={k:v for k,v in inputh.items() if k!=TARGET}
    updated=[]
    for name,rec in inputh.items():
        updated.append({'history':name,'terminal_count':rec['terminal_count'],
                        'lower_exact':str(l if name==TARGET else frac(rec['lower_exact'])),
                        'upper_exact':str(u if name==TARGET else frac(rec['upper_exact']))})
    # derive exact event upper/TV over all 1024 vertices given the new box
    # using a second composition independent of the D24AY helper implementation.
    lower=[sum((frac(v['lower_exact']) for v in updated if v['terminal_count']==j),F(0)) for j in range(3)]
    upper=[sum((frac(v['upper_exact']) for v in updated if v['terminal_count']==j),F(0)) for j in range(3)]
    zlo=sum(lower);zhi=sum(upper)
    if zlo<=0 or zhi<zlo:raise Refusal('nonpositive evidence lower bound')
    q=tuple(frac(s) for s in old['finite_q2_count_posterior_exact'])
    assert sum(q)==1
    extrema=[]
    for j in range(3):
        a=lower[j]/(lower[j]+sum(upper[k] for k in range(3) if k!=j))
        b=upper[j]/(upper[j]+sum(lower[k] for k in range(3) if k!=j))
        extrema.extend([(abs(a-q[j]),j,'LOWER'),(abs(b-q[j]),j,'UPPER')])
    top=max(extrema,key=lambda x:x[0])
    orig=frac(old['D24AX_count_TV_upper_exact'])
    if top[0]>orig:raise Refusal('new bound incorrectly weakens original')
    return {'schema':'FFBBP_D24BE_SOURCE_CONDITIONAL_K1_EIGHTH_REFINEMENT_V1',
      'case_id':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'parent_D24AX_cert_sha256':PARENT_SHA[case],
      'parent_D24AX_TV_upper_exact':str(orig),
      'new_TV_upper_exact':str(top[0]),
      'count_TV_improved':top[0]<orig,
      'active_extremum':{'count':top[1],'endpoint':top[2]},
      'source_history_raw':source,
      'source_history_intersection':{'history':TARGET,'lower_exact':str(l),'upper_exact':str(u),
                'lower_strictly_improved':l>l0,'upper_strictly_improved':u<u0},
      'history_intervals':updated,
      'evidence_lower_exact':str(zlo),'evidence_upper_exact':str(zhi),
      'finite_q2_count_posterior_exact':[str(x) for x in q],
      'beta_grid':BETA_GRID,'root_precision_bits':80,
      'parent_CDF_enclosures':{str(i):[str(x) for x in child_cdf_eighth_endpoint(i)] for i in range(9)},
      'source_instruction_DAG_fully_proved':False,
      'continuous_vs_q2_count_TV_one_percent_certified':False,
      'continuous_atomic_full_W_TV_small':False,
      'no_genuine_source_or_clock_calibration':True,
      'full_B001_B068_new_acceptances':0,
      'github_or_lean_used':False,
      'operational_actor_or_causal_claim_allowed':False}
