"""D24BO: certified exact-real beta log-density *cell* envelopes.

These are mathematical enclosures of source formulas under pinned dyadic input
coefficients, not a global bound on native math.lgamma/log1p or any original
history/posterior error.  Input coordinates are parent sixteenths and the two
interior child quarter bins. Only C06/C08 source cases admitted.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from math import factorial, ulp, log1p, lgamma
import json, math
from ffbbp.d24bj_survivor_origin_audit import source_inputs, Refusal

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
TV={'C06_B1_unavailable_unscheduled':'0.14345701279049708',
    'C08_B1_shift_minus025':'0.3066314220511233'}
SOURCE_OWNER='ffbbp/continuous_influence.py'
SOURCE_OWNER_SHA='ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc'  # verified at execution
SCHEMA='FFBBP_D24BO_UNIFORM_EXACT_REAL_BETA_LOG_DENSITY_V1'
CLAIM='PRIVATE_SOFT_ONLY_UNIFORM_MATH_NATIVE_ENDPOINT_SAMPLES_ONLY'
POWER=10**16

@lru_cache(512)
def _positive_ln(x:Q,n=72):
    x=Q(x)
    if x<=0 or x>2**128 or x<Q(1,2**128) or n!=72:raise Refusal('unbounded positive log')
    k=x.numerator.bit_length()-x.denominator.bit_length()
    def p2(j):return Q(2**j) if j>=0 else Q(1,2**-j)
    while x<p2(k):k-=1
    while x>=p2(k+1):k+=1
    y=x/p2(k)
    def series(z):
        s=Q(0);p=z
        for j in range(n):s+=2*p/Q(2*j+1);p*=z*z
        return s,s+2*p/(Q(2*n+1)*(1-z*z))
    lo,hi=series((y-1)/(y+1));l2,h2=series(Q(1,3))
    return (lo+k*l2,hi+k*h2) if k>=0 else (lo+k*h2,hi+k*l2)

@lru_cache(1)
def _pi():
    def atan(q,N):
        acc=Q(0)
        for j in range(N):acc+=Q((-1)**j,(2*j+1)*q**(2*j+1))
        rem=Q(1,(2*N+1)*q**(2*N+1))
        return (acc,acc+rem) if N%2==0 else (acc-rem,acc)
    a,au=atan(5,40);b,bu=atan(239,40)
    return 16*a-4*bu,16*au-4*b

def _outward_dyadic(pair,bits=160):
    lo,hi=pair;scale=1<<bits
    return lo.numerator*scale//lo.denominator,-((-hi.numerator*scale)//hi.denominator)

@lru_cache(512)
def log_gamma(x:Q):
    """Rigorous shifted Stirling plus dyadic rounding after every operation.

    z=x+64; recurrence Γ(x+64)=Γ(x)∏(x+k).
    After -1/(1680*z**7) the Binet expansion remainder is in
    [0,1/(1188*z**9)]. All subtractions are outward integer intervals.
    """
    x=Q(x)
    if not Q(2)<=x<=Q(16):raise Refusal('gamma shape outside pinned >=2 range')
    z=x+64
    lz,hz=_positive_ln(z)
    pl,ph=_pi(); lpi,_=_positive_ln(2*pl);_,hpi=_positive_ln(2*ph)
    stir=Q(1,12*z)-Q(1,360*z**3)+Q(1,1260*z**5)-Q(1,1680*z**7)
    lo,hi=_outward_dyadic(((z-Q(1,2))*lz-z+lpi/2+stir,
                            (z-Q(1,2))*hz-z+hpi/2+stir+Q(1,1188*z**9)))
    for k in range(64):
        a,b=_outward_dyadic(_positive_ln(x+k))
        lo-=b;hi-=a
    if not lo<hi:raise Refusal('invalid shifted Stirling bounds')
    scale=1<<160
    return Q(lo,scale),Q(hi,scale)

def as_decimal_interval(q):
    lo,hi=q
    return [str(lo.numerator*POWER//lo.denominator),str(-((-hi.numerator*POWER)//hi.denominator))]

def dec_read(ab):
    if not isinstance(ab,list) or len(ab)!=2 or any(type(v) is not str or not v.lstrip('-').isdigit() for v in ab):
        raise Refusal('invalid outward integer interval')
    a,b=map(int,ab)
    if a>b:raise Refusal('reversed outward interval')
    return Q(a,POWER),Q(b,POWER)

def _normalizer(alpha,beta,kappa,l,r):
    # Positive digamma derivative for x>=2 and logΓ convex. Thus
    # N(u)=logΓ(S)-logΓ(a)-logΓ(b) is concave, with maximum at a=b.
    # Min is at one of the two endpoints, not at an arbitrary midpoint.
    s=alpha+beta+kappa
    def n_at(u):
        a=alpha+kappa*u;b=beta+kappa*(1-u)
        sl,su=log_gamma(s);al,au=log_gamma(a);bl,bu=log_gamma(b)
        return sl-au-bu,su-al-bl
    left=n_at(l);right=n_at(r)
    stat=(beta+kappa-alpha)/(2*kappa)
    arg=min(r,max(l,stat))
    interior=n_at(arg)
    return (min(left[0],right[0]),max(left[1],right[1],interior[1]))

def beta_log_cell(alpha,beta,kappa,l,r,c,d):
    alpha,beta,kappa,l,r,c,d=map(Q,(alpha,beta,kappa,l,r,c,d))
    if not (kappa>0 and 0<=l<r<=1 and Q(1,4)<=c<d<=Q(3,4)):
        raise Refusal('not a registered interior parent/child cell')
    if (r-l)!=Q(1,16) or l.denominator not in (1,2,4,8,16) or (c,d) not in ((Q(1,4),Q(1,2)),(Q(1,2),Q(3,4))):
        raise Refusal('not a frozen sixteenth x quarter grid')
    a_lo=alpha+kappa*l;a_hi=alpha+kappa*r
    b_lo=beta+kappa*(1-r);b_hi=beta+kappa*(1-l)
    if min(a_lo,b_lo)<2 or max(a_hi,b_hi)>16:raise Refusal('Gamma parameter range')
    norm_lo,norm_hi=_normalizer(alpha,beta,kappa,l,r)
    xl_lo,_=_positive_ln(c);_,xl_hi=_positive_ln(d)
    # log(1-x) decreasing in x
    one_lo,_=_positive_ln(1-d);_,one_hi=_positive_ln(1-c)
    lower=norm_lo+(a_hi-1)*xl_lo+(b_hi-1)*one_lo
    upper=norm_hi+(a_lo-1)*xl_hi+(b_lo-1)*one_hi
    if not lower<upper:raise Refusal('invalid Beta log-density interval')
    return lower,upper

def _pins(root):
    src=Path(root)/SOURCE_OWNER
    if not src.is_file() or src.is_symlink() or sha256(src.read_bytes()).hexdigest()!=SOURCE_OWNER_SHA:
        raise Refusal('source native Beta function changed')
    return {SOURCE_OWNER:SOURCE_OWNER_SHA}

def _sample_gamma(args):
    # ULP(0.0) is the smallest subnormal: not a useful *relative* error scale.
    # Record an absolute enclosure for exact-zero outputs instead.
    best=Q(0); rows=[];zero=0
    for q in sorted(set(args)):
        v=lgamma(float(q))
        lo,hi=log_gamma(q)
        gap=max(abs(Q.from_float(v)-lo),abs(Q.from_float(v)-hi))
        row={'shape':str(q),'input_hex':float(q).hex(),'native_hex':v.hex()}
        if v==0.:
            zero+=1
            row['ulp_eligible']=False
            row['local_absolute_upper_1e30']=str(-((-gap.numerator*10**30)//gap.denominator))
            row['reason']='ULP_AT_ZERO_SUBNORMAL_NOT_MEANINGFUL_FOR_RELATIVE_ERROR'
        else:
            err=gap/Q.from_float(ulp(v));best=max(best,err)
            row['ulp_eligible']=True
            row['local_ulps_upper_1e9']=str(-((-err.numerator*10**9)//err.denominator))
        rows.append(row)
    return rows,str(-((-best.numerator*10**9)//best.denominator)),zero

def execute_case(root,case):
    if case not in CASES:raise Refusal('not an original registered case')
    pins=_pins(root)
    model,pr,epochs=source_inputs(Path(root),case)
    if len(epochs)!=2:raise Refusal('original epoch mismatch')
    beta=tuple(tuple(Q.from_float(v) for v in p) for p in model.group.beta_initial)
    kappa=tuple(Q.from_float(v) for v in model.group.persistence)
    if beta!=((Q(2),Q(2)),(Q(5,2),Q(2))) or kappa!=(Q(9),Q(8)):
        raise Refusal('source Beta-Markov shape law altered')
    cells=[];gamma_args=[]
    for axis in range(2):
        alpha,b=beta[axis];k=kappa[axis]
        gamma_args.append(alpha+b+k)
        for i in range(17):
            u=Q(i,16)
            gamma_args.extend((alpha+k*u,b+k*(1-u)))
        for i in range(16):
            lo=Q(i,16);hi=Q(i+1,16)
            for c,d in ((Q(1,4),Q(1,2)),(Q(1,2),Q(3,4))):
                interval=beta_log_cell(alpha,b,k,lo,hi,c,d)
                cells.append({'axis':axis,'parent':[str(lo),str(hi)],'child':[str(c),str(d)],
                    'log_density_interval_1e16':as_decimal_interval(interval)})
    gamma_rows,max_ulps,zero_count=_sample_gamma(gamma_args)
    logs=[]
    for x in (Q(1,4),Q(1,2),Q(3,4)):
        v=log1p(-float(x));lo,hi=_positive_ln(1-x)
        e=max(abs(Q.from_float(v)-lo),abs(Q.from_float(v)-hi))/Q.from_float(ulp(v))
        logs.append({'source_argument':str(-x),'input_hex':float(-x).hex(),
          'native_hex':v.hex(),'local_ulps_upper_decimal':str(math.ceil(10**9*e)/10**9)})
    return {'schema':SCHEMA,'claim':CLAIM,'classification':'PRIVATE','case':case,
        'native_source_sha256':pins,'parent_grid':'SIXTEENTHS','child_interior_bins':['1/4..1/2','1/2..3/4'],
        'interval_denominator':str(POWER),'beta_axes':[[str(v) for v in row] for row in beta],
        'persistence':[str(x) for x in kappa],'cells':cells,'native_lgamma_anchor_samples':gamma_rows,
        'native_lgamma_max_nonzero_sample_ulps_upper_1e9':max_ulps,
        'native_lgamma_zero_outputs_absolute_only':zero_count,'native_log1p_samples':logs,
        'source_conditional_Wfree_count_TV_unchanged':TV[case],
        'uniform_exact_real_cell_enclosures_proved':True,'uniform_native_lgamma_or_log1p_error_proved':False,
        'whole_original_history_integrated_rounding_proved':False,'new_full_backlog_acceptances':0,
        'real_source_or_operational_authority':False}

def save(path,obj):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_bytes((json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
