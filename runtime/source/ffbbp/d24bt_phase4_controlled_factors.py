"""D24BT Phase4: controlled exact-real *replacement* spatial / Janossy evaluator.

The inputs are the original case's binary64 source coefficients interpreted as
exact dyadic rationals, and explicitly selected binary64 W coordinates.
All transcendental steps use rational intervals with outward integer rounding.
The proof of the interval operations is elementary integer arithmetic;
exp uses positive Taylor + geometric remainder, pi Machin, sqrt integer isqrt.
No native exp/log/gaussian/libm call contributes to a certified endpoint.

Not a floating-instruction-level audit of the original Python implementation,
not a full original-history integral, and not a quantified W-grid/coupling proof.
PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import factorial, isfinite, isqrt
from pathlib import Path

BITS = 160
S = 1 << BITS
TAYLOR_TERMS = 48
PI_TERMS = 54
CASES = ('C06_B1_unavailable_unscheduled', 'C08_B1_shift_minus025')
SOURCE_SHA = {
    'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
    'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
    'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
    'ffbbp/b017_build3g2_spatial_emission.py':'67839cbfccdcd69d2d7efba14610d8de2b81030e442e3de928d3e5aa0e3efefa',
}
CLAIM='PRIVATE_SOFT_ONLY_CONTROLLED_POINTWISE_SPATIAL_JANOSSY_NOT_ORIGINAL_NATIVE_EXP'

class Refusal(ValueError):
    pass

def q(x):
    if type(x) is F:return x
    if type(x) is float:
        if not isfinite(x):raise Refusal('nonfinite binary64 source input')
        return F.from_float(x)
    if type(x) is int:return F(x)
    # numpy scalar arrays are read from frozen source catalogs as binary64
    import numpy as np
    if type(x) is np.float64:
        if not isfinite(float(x)):raise Refusal('nonfinite numpy source value')
        return F.from_float(float(x))
    raise Refusal('source operand not a rational or binary64 scalar')

def floor(qv):return qv.numerator//qv.denominator
def ceil(qv):return -((-qv.numerator)//qv.denominator)

@dataclass(frozen=True)
class I:
    l:int
    h:int
    def __post_init__(self):
        if type(self.l) is not int or type(self.h) is not int or self.l>self.h:
            raise Refusal('invalid signed directed interval')
    @classmethod
    def exact(cls,val):
        val=q(val)*S
        return cls(floor(val),ceil(val))
    @classmethod
    def bounds(cls,lo,hi):
        lo,hi=q(lo),q(hi)
        if lo>hi:raise Refusal('invalid exact interval endpoints')
        return cls(floor(lo*S),ceil(hi*S))
    def __add__(self,other):
        if type(other) is not I:raise Refusal('incompatible interval addition')
        return I(self.l+other.l,self.h+other.h)
    def __sub__(self,other):
        if type(other) is not I:raise Refusal('incompatible interval subtraction')
        return I(self.l-other.h,self.h-other.l)
    def __mul__(self,other):
        if type(other) is not I:raise Refusal('incompatible interval product')
        p=(self.l*other.l,self.l*other.h,self.h*other.l,self.h*other.h)
        return I(min(p)//S,-((-max(p))//S))
    def divide(self,other):
        if type(other) is not I or other.l<=0:raise Refusal('unproved positive interval denominator')
        endpoints=(F(a*S,b) for a in (self.l,self.h) for b in (other.l,other.h))
        row=tuple(endpoints)
        return I(min(floor(x) for x in row),max(ceil(x) for x in row))
    def nonnegative(self):
        if self.l<0:raise Refusal('negative lower bound in nonnegative quantity')
        return self
    def positive(self):
        if self.l<=0:raise Refusal('nonpositive lower bound where required')
        return self
    def rational(self):return F(self.l,S),F(self.h,S)
    def compact(self):return [str(F(self.l,S)),str(F(self.h,S))]
    def width(self):return F(self.h-self.l,S)

ZERO=I.exact(0)
ONE=I.exact(1)

def isum(values):
    res=ZERO
    for v in values:res=res+v
    return res

def iprod(values):
    res=ONE
    for v in values:res=res*v
    return res

def mach_arctan_inv(k):
    if k not in (5,239):raise Refusal('not a Machin arctan coefficient')
    row=sum((F((-1)**n,(2*n+1)*k**(2*n+1)) for n in range(PI_TERMS)),F(0))
    tail=F(1,(2*PI_TERMS+1)*k**(2*PI_TERMS+1))
    return row,row+tail  # PI_TERMS even: positive first omitted term

@lru_cache(maxsize=1)
def pi_interval():
    l5,h5=mach_arctan_inv(5)
    l239,h239=mach_arctan_inv(239)
    lo,hi=16*l5-4*h239,16*h5-4*l239
    if not (F(3)<lo<hi<F(22,7)):raise Refusal('Machin pi proof failed')
    return I.bounds(lo,hi)

@lru_cache(maxsize=16384)
def exp_rational(x):
    x=q(x)
    if abs(x)>32:raise Refusal('exp argument exceeds controlled absolute bound 32')
    if x==0:return ONE
    a=abs(x)
    # Strict rational range reduction to 0<=t<=1/2.
    pieces=max(1,ceil(2*a))
    t=a/pieces
    if not F(0)<t<=F(1,2):raise Refusal('invalid exponential range reduction')
    term=F(1);partial=F(1)
    for j in range(1,TAYLOR_TERMS+1):
        term=term*t/j;partial+=term
    next_term=term*t/(TAYLOR_TERMS+1)
    # For all later j the term ratio <=t/(N+2), hence a geometric upper tail.
    tail=next_term/(1-t/F(TAYLOR_TERMS+2))
    e=I.bounds(partial,partial+tail)
    result=ONE
    for _ in range(pieces):result=result*e
    return result if x>0 else ONE.divide(result)

def exp_interval(v):
    if type(v) is not I:raise Refusal('noninterval exponential input')
    return I.bounds(exp_rational(F(v.l,S)).rational()[0],exp_rational(F(v.h,S)).rational()[1])

def square(v):
    if type(v) is not I:raise Refusal('noninterval square input')
    if v.l<=0<=v.h:return I(0,max(v.l*v.l,v.h*v.h).__floordiv__(S)+int(max(v.l*v.l,v.h*v.h)%S!=0))
    a=min(v.l*v.l,v.h*v.h);b=max(v.l*v.l,v.h*v.h)
    return I(a//S,ceil(F(b,S)))

def sqrt_interval(v):
    if type(v) is not I or v.l<=0:raise Refusal('sqrt needs a positive input interval')
    a=isqrt(v.l*S)
    b=isqrt(v.h*S)
    if b*b<v.h*S:b+=1
    return I(a,b)

def gaussian_scalar(y,mu,var):
    y,mu,var=q(y),q(mu),q(var)
    if not F(0)<var<F(10):raise Refusal('Gaussian variance not admitted')
    exponent=-(y-mu)**2/(2*var)
    e=exp_rational(exponent)
    den=sqrt_interval(I.exact(2*var)*pi_interval())
    return e.divide(den).positive()

def fixed_model(root,case):
    root=Path(root)
    if case not in CASES:raise Refusal('only source-frozen C06/C08 case IDs')
    for rel,sha in SOURCE_SHA.items():
        p=root/rel
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=sha:
            raise Refusal('frozen numerical source owner changed: '+rel)
    from .d24bj_survivor_origin_audit import source_inputs
    return source_inputs(root,case)

def world_response(model,field,weights):
    return sum((q(x)*q(w) for x,w in zip(model.group.base.field_values[field],weights)),F(0))

def controlled_spatial(model,old,world):
    """Original B017 normalized joint spatial law at exact binary64 literals.

    Uses positive unnormalized potentials p(site)*exp(field*response + pair
    coupling); no math.log, max subtraction or native math.exp. All joint sites
    are enumerated and normalized together. Only <=2 living target worlds.
    """
    model.validate_world(world)
    core=world[0]
    ids=tuple(e[0] for e in core[2])
    sites=tuple(e[1] for e in core[2]);weights=tuple(e[2] for e in core[2]);groups=core[3]
    b=model.group.base;field=core[0]
    if not 1<=len(ids)<=2 or b.site_count!=2:raise Refusal('spatial scope: one or two targets, two sites')
    if old is not None:model.validate_world(old)
    previous={} if old is None else {i:s for i,s,_ in old[0][2]}
    rows={}
    for proposed in product(range(b.site_count),repeat=len(ids)):
        base=F(1);exponent=F(0)
        for ident,site,w in zip(ids,proposed,weights):
            prob=q(b.motion_transition[previous[ident]][site]) if ident in previous else q(b.birth_site[site])
            if prob<=0:raise Refusal('zero spatial mass not admitted in frozen model')
            base*=prob
            exponent+=q(b.field_motion_gain)*world_response(model,field,w)*F(2*site-1)
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if proposed[j]==proposed[k]:
                    together=any(ids[j] in part and ids[k] in part for part in groups)
                    exponent+=q(b.group_motion_coupling if together else b.nongroup_motion_coupling)
        rows[proposed]=I.exact(base)*exp_rational(exponent)
    denom=isum(rows.values()).positive()
    ret={k:v.divide(denom).positive() for k,v in rows.items()}
    if sites not in ret:raise Refusal('requested spatial configuration absent')
    return ret[sites],ret

def controlled_epoch(model,profile,epoch,world):
    """Two-sensor, shared-sign, single-mark original selected Gaussian Janossy.

    ACTIVE-empty, ACTIVE-one-mark, SCHEDULED_MISSING and UNAVAILABLE remain
    distinct. No 1/n! factor for the source's sorted-simplex mark convention.
    This gives pointwise exact-real envelopes at source dyadic operands.
    """
    model.validate_world(world)
    if len(world[0][2])>2:raise Refusal('original bounded <=2 target source')
    if len(epoch.epoch.opportunities)!=2 or model.observation.M!=1 or model.observation.E!=2:
        raise Refusal('not the frozen two-sensor scalar-mark model')
    if set(profile.sensors)!=set(model.observation.sensors):raise Refusal('source profile mismatch')
    rho=q(profile.shared_state_probability)
    weights=((0,F(1)-rho),(-1,rho/2),(1,rho/2))
    if rho<=0 or rho>=1 or sum((m for _,m in weights),F(0))!=1:
        raise Refusal('incorrect shared-sign prior')
    ex=dict(world[1]);field=world[0][0];parts=[]
    for sign,pmass in weights:
        joint=I.exact(pmass)
        for op in epoch.epoch.opportunities:
            status=epoch.status(op.sensor_id)
            if status=='UNAVAILABLE':
                if op.marks:raise Refusal('unscheduled source cannot contain marks')
                continue
            if status not in ('SCHEDULED_MISSING','ACTIVE'):
                raise Refusal('unsupported source availability')
            sens=model.observation.sensors[op.sensor_id]
            p=profile.sensors[op.sensor_id]
            gain=F(1)+sign*q(p.relative_count_gain)
            if gain<=0:raise Refusal('invalid nuisance gain')
            rates=[I.exact(gain*q(sens['clutter_rate']))]
            origins=[(q(sens['clutter_mean'][0]),q(sens['clutter_covariance'][0][0]))]
            for ident,site,w in world[0][2]:
                z=site*model.observation.E+ex[ident]
                lam=I.exact(gain*q(sens['rates'][z]))*exp_rational(q(model.field_return_gain)*world_response(model,field,w))
                rates.append(lam.positive())
                origins.append((q(sens['means'][z][0]),q(sens['covariances'][z][0][0])))
            lam=isum(rates).positive()
            # Monotonic exp enclosure for interval-valued Lambda.
            void=I.bounds(exp_rational(-F(lam.h,S)).rational()[0],exp_rational(-F(lam.l,S)).rational()[1]).positive()
            if status=='SCHEDULED_MISSING':
                if op.marks:raise Refusal('scheduled missing has no marked return')
                # (1-rn)*(1-void)+(1-re)*void, with nonnegative components.
                part=I.exact(1-q(p.report_nonempty))*(ONE-void)+I.exact(1-q(p.report_empty))*void
            elif not op.marks:
                part=I.exact(q(p.report_empty))*void
            else:
                if len(op.marks)!=1 or len(op.marks[0])!=1:
                    raise Refusal('original case supports at most one scalar mark per opportunity')
                y=q(op.marks[0][0]);bias=sign*q(p.mark_bias[0])
                markterms=(r*gaussian_scalar(y,mu+bias,var) for r,(mu,var) in zip(rates,origins))
                part=I.exact(q(p.report_nonempty))*void*isum(markterms)
            joint=joint*part.positive()
        parts.append(joint)
    return isum(parts).positive()
