"""Independent D24BI rational reviewer: no import of D24BI or D24BH producers.

Uses 192-bit outward intervals, alternating e^{-t}, reversed factor assembly,
and a direct Janossy origin sum. Shared frozen source *inputs* only.
Not a proof of Python binary64 evaluation. PRIVATE/SOFT_ONLY.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
from math import factorial, isqrt
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import json,sys

BITS=192
S=1<<BITS
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SCHEMA='FFBBP_D24BI_INDEPENDENT_POSITIVE_PATH_REVIEW_V1'
PROTOCOL_SHA=''

class Reject(ValueError):pass

def q(x):
    if isinstance(x,F):return x
    if type(x) is bool:raise Reject('bool not probability')
    if type(x) is int:return F(x)
    if type(x) is float:return F.from_float(x)
    import numpy as np
    if isinstance(x,np.float64):return F.from_float(float(x))
    raise Reject('not source-native dyadic')

def down(f):return f.numerator*S//f.denominator
def up(f):return -((-f.numerator*S)//f.denominator)

@dataclass(frozen=True)
class R:
    low:int
    high:int
    def __post_init__(self):
        if self.low>self.high:raise Reject('negative enclosure')
    @staticmethod
    def point(v):
        z=q(v);return R(down(z),up(z))
    @staticmethod
    def bounds(a,b):
        a,b=q(a),q(b)
        if a>b:raise Reject('inverted rational source interval')
        return R(down(a),up(b))
    def bounds_q(self):return F(self.low,S),F(self.high,S)
    def __add__(self,b):return R(self.low+b.low,self.high+b.high)
    def __mul__(self,b):
        v=[self.low*b.low,self.low*b.high,self.high*b.low,self.high*b.high]
        return R(min(v)//S,-(-max(v)//S))
    def divide(self,b):
        if b.low<=0:raise Reject('unproved denominator')
        qq=[F(self.low*S,b.low),F(self.low*S,b.high),F(self.high*S,b.low),F(self.high*S,b.high)]
        return R(min(v.numerator//v.denominator for v in qq),max(-((-v.numerator)//v.denominator) for v in qq))
    def positive(self):
        if self.low<=0:raise Reject('no positive source evidence lower')
        return self
    def as_json(self):return [str(z) for z in self.bounds_q()]

O=R.point(1)
Z=R.point(0)

def atan_prefix(x,n):
    x=q(x)
    return sum((F(-1 if k%2 else 1,2*k+1)*x**(2*k+1) for k in range(n)),F(0))

@lru_cache(3)
def pi_r():
    a0,a1=atan_prefix(F(1,5),26),atan_prefix(F(1,5),27)
    b0,b1=atan_prefix(F(1,239),26),atan_prefix(F(1,239),27)
    v=R.bounds(16*a0-4*b1,16*a1-4*b0)
    if not (F(3)<v.bounds_q()[0]<v.bounds_q()[1]<F(22,7)):
        raise Reject('pi interval check')
    return v

@lru_cache(4096)
def neg_exp(t):
    """Alternating 39/40 truncations for z=t/n<=1/2, raised to n."""
    t=q(t)
    if t<0 or t>16:raise Reject('exp outside proven domain')
    n=max(1,(2*t.numerator+t.denominator-1)//t.denominator)
    z=t/n
    seq=[F((-1)**k)*z**k/factorial(k) for k in range(41)]
    low=sum(seq[:40],F(0)) # k=0..39, odd last => lower
    high=low+seq[40]       # k=40, even => upper
    if not 0<low<=high<=1:raise Reject('alternating remainder not signed')
    r=R.bounds(low,high)
    out=O
    for _ in range(n):out=out*r
    return out

@lru_cache(4096)
def exp_r(t):
    t=q(t)
    return O.divide(neg_exp(t)) if t>=0 else neg_exp(-t)

def sqrt_r(v):
    v.positive()
    low=isqrt(v.low*S)
    high=isqrt(v.high*S)+1
    if low*low>v.low*S or high*high<v.high*S:raise Reject('bad integer root')
    return R(low,high)

def norm_mark(y,mean,var):
    y,mean,var=q(y),q(mean),q(var)
    if var<=0:raise Reject('nonpositive source variance')
    return neg_exp((y-mean)**2/(2*var)).divide(sqrt_r(R.point(2*var)*pi_r()))

def source_profile(root,case):
    from ffbbp.b017_build3_source_bounds import admitted_case, PROTOCOL_SHA as SH, CASE_SHAS
    from hashlib import sha256
    p=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if sha256(p.read_bytes()).hexdigest()!=SH:raise Reject('original source protocol hash incorrect')
    if case not in CASES:raise Reject('unadmitted source case')
    raw,model,profile,epochs=admitted_case(p,case)
    return model,profile,epochs,SH,CASE_SHAS[case]

def sensor_factor(model,profile,ep,op,sign,site,extent,field,response,occupied):
    mode=ep.status(op.sensor_id)
    if mode=='UNAVAILABLE':
        if op.marks:raise Reject('unavailable with raw marks')
        return O,None
    m=model.observation.sensors[op.sensor_id]
    sp=profile.sensors[op.sensor_id]
    gain=1+sign*q(sp.relative_count_gain)
    if gain<=0:raise Reject('sign-dependent intensity not positive')
    clutter=R.point(q(m['clutter_rate'])*gain)
    target=R.point(0)
    z=site*2+extent
    if occupied:
        target=R.point(q(m['rates'][z])*gain)*exp_r(q(model.field_return_gain)*response)
    intensity=(clutter+target).positive()
    # In the source, the one physical frame creates one Poisson point process.
    void=R(neg_exp(F(intensity.high,S)).low,neg_exp(F(intensity.low,S)).high)
    re,rn=q(sp.report_empty),q(sp.report_nonempty)
    if mode=='SCHEDULED_MISSING':
        if op.marks:raise Reject('reported missing with raw marks')
        return (R.point(1-rn)+R.point(rn-re)*void).positive(),None
    if mode!='ACTIVE':raise Reject('unsupported reporting law')
    if not op.marks:return (R.point(re)*void).positive(),None
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Reject('scope is exactly one scalar mark')
    y=q(op.marks[0][0]);bias=sign*q(sp.mark_bias[0])
    gcl=norm_mark(y,q(m['clutter_mean'][0])+bias,m['clutter_covariance'][0][0])
    term_c=clutter*gcl
    term_t=R.point(0)
    if occupied:
        term_t=target*norm_mark(y,q(m['means'][z][0])+bias,m['covariances'][z][0][0])
    # Original source: Janossy same-scan mutually exclusive origin sum.
    return (R.point(rn)*void*(term_t+term_c)).positive(),dict(target=term_t.as_json(),clutter=term_c.as_json())

def epoch_measure(model,profile,ep,field,site,extent,response,occupied):
    rho=q(profile.shared_state_probability)
    if not 0<=rho<=1:raise Reject('nuisance law')
    result=Z;details=[]
    for u,pu in ((-1,rho/2),(0,1-rho),(1,rho/2)):
        rows=[]
        for op in ep.epoch.opportunities:
            fact,orig=sensor_factor(model,profile,ep,op,u,site,extent,field,response,occupied)
            rows.append((op.sensor_id,fact,orig))
        if len(rows)!=2:raise Reject('two registered sensors expected')
        # Reverse sensor factor order deliberately differs from producer.
        val=rows[-1][1]*rows[0][1]*R.point(pu)
        result=result+val
        details.append(dict(sign=u,conditional_a_b=[a[1].as_json() for a in rows],origin_terms=[a[2] for a in rows]))
    return result.positive(),details

def review_one(model,profile,epochs,choice):
    f0,f1,site,extent=(choice[k] for k in ('f0','f1','site','extent'))
    w=(F(1,4),F(1,4))
    b=model.group.base
    lam=q(b.birth_rate);gam=q(b.population_coupling)
    normalizer=(O+R.point(lam)+R.point(lam*lam/2)*exp_r(gam)).positive()
    pop0=O.divide(normalizer)
    pop1=R.point(lam).divide(normalizer)
    group=R.point(sum((q(a) for a in b.group_event_weights),F(0)))
    response=sum((q(a)*x for a,x in zip(b.field_values[f1],w)),F(0))
    shift=q(b.field_motion_gain)*response
    # Direct two-site logistic ratio; no source spatial_kernel import.
    if tuple(q(a) for a in b.birth_site)!=(F(1,2),F(1,2)):
        raise Reject('different birth-site prior')
    ws0=R.point(q(b.birth_site[0]))*exp_r(-shift)
    ws1=R.point(q(b.birth_site[1]))*exp_r(shift)
    spatial=(ws0 if site==0 else ws1).divide(ws0+ws1).positive()
    ext=R.point(q(model.extent_initial_by_site[site][extent]))
    # Independently evaluate normalized exact Beta PDFs at w=1/4.
    bd=R.point(F(6)*w[0]*(1-w[0])*F(35,4)*F(1,8)*(1-w[1]))
    prior=R.point(q(b.field_initial[f0]))*pop0*group
    posterior_step=R.point(q(b.field_transition[f0][f1]))*pop1*group*ext*spatial*bd
    e0,_=epoch_measure(model,profile,epochs[0],f0,0,0,F(0),False)
    e1,_=epoch_measure(model,profile,epochs[1],f1,site,extent,response,True)
    # Reverse factor assembly vs producer, using same source law.
    return (e1*posterior_step*e0*prior).positive()

def review(root,producer_dir,case):
    root=Path(root);producer_dir=Path(producer_dir)
    model,profile,epochs,source_sha,case_sha=source_profile(root,case)
    doc=producer_dir/(case+'.D24BI_CERT.json')
    data=json.loads(doc.read_text())
    if data.get('schema')!='FFBBP_D24BI_FIXED_ONE_LATE_BIRTH_POSITIVE_SOURCE_PATH_V1' or data.get('claim')!='PRIVATE_SOFT_ONLY_POINTWISE_SOURCE_EXACT_REAL_ONLY':
        raise Reject('producer scope forged')
    if data.get('case_id')!=case or data.get('path_count')!=16 or data.get('count_TV_upgraded') is not False or data.get('global_posterior_normalizer_proved') is not False:
        raise Reject('unjustified posterior authorization')
    if len(data.get('paths',[]))!=16:raise Reject('incomplete path support grid')
    summary=[]
    for p in data['paths']:
        if p.get('source_protocol_sha256')!=source_sha or p.get('source_case_sha256')!=case_sha:
            raise Reject('source identity mismatch')
        for rel,h in p['source_file_sha256'].items():
            if sha256((root/rel).read_bytes()).hexdigest()!=h:raise Reject('source file commitment mismatch')
        for key in ('full_history_probability_certificate','full_original_source_instruction_DAG_proved',
                    'original_binary64_execution_rounding_certified','source_W_free_count_TV_updated',
                    'full_continuous_W_total_variation_certified','real_source_calibration_or_operational_authority'):
            if p.get(key) is not False:raise Reject('forged positive path scientific claim')
        if p['original_B001_B068_tasks_new_full_acceptances']!=0:raise Reject('task promotion')
        phys=p['fixed_physical_path']
        if phys.get('w')!=['1/4','1/4'] or phys.get('initial_world_empty') is not True or phys.get('late_birth')!=1 or phys.get('survivor_count')!=0:
            raise Reject('physical path changed')
        x=review_one(model,profile,epochs,phys)
        low,high=(F(z) for z in p['total_path_pointwise_density'])
        a,b=x.bounds_q()
        if not (low<=a<=b<=high):
            raise Reject('independent pointwise result outside producer enclosure')
        if not (a>0 and high-low<F(1,10**25)):
            raise Reject('source factor interval unexpectedly uninformative')
        summary.append({'f0':phys['f0'],'f1':phys['f1'],'site':phys['site'],'extent':phys['extent'],
            'reviewer_exact_lower':str(a),'reviewer_exact_upper':str(b),
            'inside_producer':True,'source_binary64_diagnostic_is_not_certified':True})
    if len({(a['f0'],a['f1'],a['site'],a['extent']) for a in summary})!=16:
        raise Reject('duplicate/missing physical states')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case':case,
        'independent_paths_reviewed':len(summary),'all_inside_producer':True,
        'positive_exact_real_source_path_lower':True,
        'full_source_instruction_DAG_proved':False,
        'binary64_source_rounding_proved':False,
        'count_TV_error_certificate_improved':False,
        'real_world_source_admission':False,'path_results':summary}

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--source',required=True);ap.add_argument('--cert-dir',required=True);ap.add_argument('--output',required=True)
    args=ap.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    for name in CASES:
        d=review(Path(args.source),Path(args.cert_dir),name)
        (out/(name+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
        print(name,d['independent_paths_reviewed'],'PASS')
