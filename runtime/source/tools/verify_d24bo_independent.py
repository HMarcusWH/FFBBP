"""Independent D24BO exact-real reviewer; never imports D24BO producer.

Positive atanh log Horner, 128-step shifted Stirling, 224-bit fixed outward
arithmetic. A separate numerical method with the SAME classical Binet-sign
remainder theorem; not independent proof of the full original source code DAG.
"""
from __future__ import annotations
import json,math
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as F
from functools import lru_cache
from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PINS={'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc'}
TV={'C06_B1_unavailable_unscheduled':'0.14345701279049708','C08_B1_shift_minus025':'0.3066314220511233'}
DEN=10**16
class Refusal(ValueError):pass

def p2(j):return F(2**j) if j>=0 else F(1,2**-j)

def dyad(lo,hi):
    p=1<<224
    return lo.numerator*p//lo.denominator,-((-hi.numerator*p)//hi.denominator)

@lru_cache(1024)
def logpos(x):
    x=F(x)
    if not F(1,2**128)<x<F(2**128):raise Refusal('bad independent log domain')
    k=x.numerator.bit_length()-x.denominator.bit_length()
    while x<p2(k):k-=1
    while x>=p2(k+1):k+=1
    t=x/p2(k)
    def horner(z):
        z2=z*z;acc=F(0)
        for j in range(95,-1,-1):acc=acc*z2+F(1,2*j+1)
        val=2*z*acc
        tail=F(2)*z**193/(193*(1-z2))
        return val,val+tail
    lo,hi=horner((t-1)/(t+1));ll,uu=horner(F(1,3))
    return (lo+k*ll,hi+k*uu) if k>=0 else (lo+k*uu,hi+k*ll)

@lru_cache(1)
def pi():
    def atan(q,n=46):
        v=F(0)
        for j in range(n):v+=F((-1)**j,(2*j+1)*q**(2*j+1))
        tail=F(1,(2*n+1)*q**(2*n+1))
        return v,v+tail
    a,b=atan(5);c,d=atan(239)
    return 16*a-4*d,16*b-4*c

@lru_cache(512)
def gamma(x):
    x=F(x)
    if not 2<=x<=16:raise Refusal('not a certified shape')
    shift=128;z=x+shift
    a,b=logpos(z);pl,pu=pi();lp,_=logpos(2*pl);_,up=logpos(2*pu)
    # The 4-term alternating Bernoulli lower expression, next term upper.
    t=F(1,12*z)-F(1,360*z**3)+F(1,1260*z**5)-F(1,1680*z**7)
    l,h=dyad((z-F(1,2))*a-z+lp/2+t,
             (z-F(1,2))*b-z+up/2+t+F(1,1188*z**9))
    for j in range(shift-1,-1,-1):
        u,v=dyad(*logpos(x+j));l-=v;h-=u
    scale=1<<224
    return F(l,scale),F(h,scale)

def normalizer(alpha,beta,kappa,lo,hi):
    s=alpha+beta+kappa
    def n(u):
        a=alpha+kappa*u;b=beta+kappa*(1-u)
        t0,t1=gamma(s);a0,a1=gamma(a);b0,b1=gamma(b)
        return t0-a1-b1,t1-a0-b0
    left=n(lo);right=n(hi)
    stat=(beta+kappa-alpha)/(2*kappa)
    s=n(max(lo,min(hi,stat)))
    return min(left[0],right[0]),max(left[1],right[1],s[1])

def interval(alpha,beta,k,lo,hi,c,d):
    a0=alpha+k*lo;a1=alpha+k*hi
    b0=beta+k*(1-hi);b1=beta+k*(1-lo)
    n0,n1=normalizer(alpha,beta,k,lo,hi)
    l0,_=logpos(c);_,l1=logpos(d)
    r0,_=logpos(1-d);_,r1=logpos(1-c)
    return n0+(a1-1)*l0+(b1-1)*r0,n1+(a0-1)*l1+(b0-1)*r1

def frac_json(s):
    if type(s) is not str:raise Refusal('non-string rational source')
    try:return F(s)
    except Exception as ex:raise Refusal('invalid rational representation') from ex

def review(root,cert_path):
    root=Path(root);cert_path=Path(cert_path)
    bs=cert_path.read_bytes();cert=json.loads(bs)
    case=cert.get('case')
    if case not in CASES or cert.get('schema')!='FFBBP_D24BO_UNIFORM_EXACT_REAL_BETA_LOG_DENSITY_V1' or cert.get('claim')!='PRIVATE_SOFT_ONLY_UNIFORM_MATH_NATIVE_ENDPOINT_SAMPLES_ONLY':raise Refusal('unrecognized scientific claim')
    if cert.get('source_conditional_Wfree_count_TV_unchanged')!=TV[case]:raise Refusal('forged count-TV claim')
    if cert.get('uniform_native_lgamma_or_log1p_error_proved') is not False or cert.get('whole_original_history_integrated_rounding_proved') is not False or cert.get('real_source_or_operational_authority') is not False or cert.get('new_full_backlog_acceptances')!=0:raise Refusal('forged global authority')
    for p,digest in PINS.items():
        path=root/p
        if not path.is_file() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=digest:raise Refusal('source native function identity')
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('case source identity')
    _,model,_,epoch=admitted_case(proto,case)
    shapes=tuple(tuple(F.from_float(v) for v in ab) for ab in model.group.beta_initial)
    kap=tuple(F.from_float(v) for v in model.group.persistence)
    if shapes!=((F(2),F(2)),(F(5,2),F(2))) or kap!=(F(9),F(8)) or len(epoch)!=2:
        raise Refusal('unregistered survivor transition law')
    if cert.get('beta_axes')!=[[str(v) for v in ab] for ab in shapes] or cert.get('persistence')!=[str(v) for v in kap]:raise Refusal('certificate shape mismatch')
    rows=cert.get('cells')
    if not isinstance(rows,list) or len(rows)!=64 or cert.get('interval_denominator')!=str(DEN):raise Refusal('incomplete interval grid')
    indices=set();margin=None
    for row in rows:
        axis=row['axis']
        if type(axis) is not int or axis not in (0,1):raise Refusal('invalid axis')
        lo,hi=map(frac_json,row['parent']);c,d=map(frac_json,row['child'])
        if not (0<=lo<hi<=1 and hi-lo==F(1,16) and lo*16==int(lo*16) and (c,d) in ((F(1,4),F(1,2)),(F(1,2),F(3,4)))):raise Refusal('unregistered grid geometry')
        index=(axis,int(lo*16),0 if c==F(1,4) else 1)
        if index in indices:raise Refusal('duplicated source cell')
        indices.add(index)
        l,h=interval(*shapes[axis],kap[axis],lo,hi,c,d)
        lo_num,hi_num=map(int,row['log_density_interval_1e16'])
        if not F(lo_num,DEN)<=l<h<=F(hi_num,DEN):raise Refusal('independent exact-real cell outside producer')
        # Lower and upper margins are weakly nonnegative; diagnostics only.
        m=min(l-F(lo_num,DEN),F(hi_num,DEN)-h)
        margin=m if margin is None else min(margin,m)
    if len(indices)!=64:raise Refusal('missing beta grid event')
    samples=cert.get('native_lgamma_anchor_samples')
    if not isinstance(samples,list) or len(samples)!=35:raise Refusal('incomplete gamma anchor sampling')
    true_shapes=set()
    for j,(a,b) in enumerate(shapes):
        k=kap[j]
        true_shapes.add(a+b+k)
        for i in range(17):
            u=F(i,16);true_shapes.add(a+k*u);true_shapes.add(b+k*(1-u))
    if len(true_shapes)!=35:raise Refusal('incorrect unique gamma-shape inventory')
    if set(frac_json(x['shape']) for x in samples)!=true_shapes:raise Refusal('sample shape substitution')
    zero=0;largest=F(0)
    for item in samples:
        x=frac_json(item['shape']);native=math.lgamma(float(x))
        if float(x).hex()!=item['input_hex'] or native.hex()!=item['native_hex']:raise Refusal('wrong source runtime / native lgamma bits')
        l,h=gamma(x);gap=max(abs(F.from_float(native)-l),abs(F.from_float(native)-h))
        if native==0.:
            zero+=1
            if item.get('ulp_eligible') is not False or int(item['local_absolute_upper_1e30'])<gap*10**30:raise Refusal('near-zero ULP misrepresented')
        else:
            largest=max(largest,gap/F.from_float(math.ulp(native)))
            if item.get('ulp_eligible') is not True or int(item['local_ulps_upper_1e9'])<gap*10**9:raise Refusal('underreported local gamma sample error')
    if cert.get('native_lgamma_zero_outputs_absolute_only')!=zero or int(cert.get('native_lgamma_max_nonzero_sample_ulps_upper_1e9','0'))<largest*10**9:raise Refusal('sampled native error altered')
    logs=cert.get('native_log1p_samples')
    if not isinstance(logs,list) or len(logs)!=3:raise Refusal('log1p sample count')
    for item,x in zip(logs,(F(1,4),F(1,2),F(3,4))):
        native=math.log1p(-float(x))
        if item['native_hex']!=native.hex() or item['input_hex']!=float(-x).hex():raise Refusal('source native log1p changed')
        l,h=logpos(1-x)
        gap=max(abs(F.from_float(native)-l),abs(F.from_float(native)-h))/F.from_float(math.ulp(native))
        if F(item['local_ulps_upper_decimal'])<gap:raise Refusal('underreported source log1p error')
    return {'schema':'FFBBP_D24BO_INDEPENDENT_UNIFORM_GAMMA_REVIEW_V1',
        'case':case,'certificate_sha256':sha256(bs).hexdigest(),
        'status':'PASS_SCOPED_UNIFORM_EXACT_REAL_BETA_CELL_AND_SAMPLED_NATIVE_ONLY',
        'cell_intervals_independently_contained':64,'native_gamma_anchor_shapes_reviewed':len(samples),
        'native_log1p_inputs_reviewed':len(logs),'source_owner_sha256':PINS['ffbbp/continuous_influence.py'],
        'uniform_source_native_libm_accuracy_certified':False,
        'full_observed_history_and_posterior_error_certified':False,
        'C06_C08_error_unchanged':TV[case],'new_original_backlog_full_acceptances':0,
        'certified_native_gamma_max_sample_ulps_upper_1e9':str(-((-largest.numerator*10**9)//largest.denominator))}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--cert-dir',required=True);p.add_argument('--output',required=True)
    args=p.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        row=review(args.source,Path(args.cert_dir)/(case+'.D24BO_CERT.json'))
        (out/(case+'.D24BO_INDEPENDENT_REVIEW.json')).write_text(json.dumps(row,sort_keys=True,indent=2)+'\n')
        print(case, row['status'],row['native_gamma_anchor_shapes_reviewed'])
