"""D24BH: source-conditional zero-birth exact-real *subgraph* audit.

Proves directed enclosures under source model mathematical semantics and
binary64 *input literals* interpreted as exact rationals. This is not an
instruction-level audit of every original source operation and is not a
certification of the source binary64 execution trace. PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as Q
from math import isqrt, factorial
from pathlib import Path
from hashlib import sha256
import ast
import json

SCHEMA='FFBBP_D24BH_ZERO_BIRTH_SOURCE_FACTOR_SUBDAG_V1'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SOURCE_PATHS=('ffbbp/e7_e3g_selected_gaussian.py','ffbbp/gaussian_group_bridge.py',
 'ffbbp/variable_group.py','ffbbp/d24ar_global_envelope.py',
 'ffbbp/d24at_birth_cell_envelopes.py','ffbbp/d24au_survivor_beta_cells.py',
 'ffbbp/d24bg_joint_child_simplex.py')
SOURCE_HASHES={
'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
'ffbbp/d24ar_global_envelope.py':'5c37784c120957093c87943da74359adb77857247b9410ba58d8c7d247061314',
'ffbbp/d24at_birth_cell_envelopes.py':'0b239a79dd15ad5965ab2a2f5309d7098e3983db51a96dac0b60166804f89e2c',
'ffbbp/d24au_survivor_beta_cells.py':'5c7576aa169f6ad958055d6a0289ed0604658873fc750ca4fd9bcb48c9997bce',
'ffbbp/d24bg_joint_child_simplex.py':'5ce1c48e5481f76b19a387d09d1ef15dbd11af73e23cec30faf155564f67cb07'
}
PARENT_CERT_HASHES={
'C06_B1_unavailable_unscheduled':'7c36a67fdf6c42b0cd6f00bd0858e7fa5aafafbe1e008aea87f4a1257580d918',
'C08_B1_shift_minus025':'e779767737f7943c727a1ff0940608cc257210cdc125275dfa6b8117e87c50bc'
}

class Refusal(ValueError):pass

def frac(x):
    if isinstance(x,Q):return x
    if type(x) is bool:raise Refusal('boolean source parameter')
    if type(x) is int:return Q(x)
    if type(x) is float:
        return Q.from_float(x)
    # Explicit floating scalar arrays are converted through an actual binary64.
    import numpy as np
    if type(x) is np.float64:return Q.from_float(float(x))
    raise Refusal('unadmitted source coefficient')

def fl(q,s):return q.numerator*s//q.denominator
def ce(q,s):return -((-q.numerator*s)//q.denominator)

@dataclass(frozen=True)
class I:
    l:int
    h:int
    bits:int
    def __post_init__(self):
        if self.bits not in (128,160,192,208) or self.l>self.h:raise Refusal('invalid directed interval')
    @property
    def scale(self):return 1<<self.bits
    @classmethod
    def scalar(cls,v,bits):
        v=frac(v);s=1<<bits;return cls(fl(v,s),ce(v,s),bits)
    @classmethod
    def from_endpoints(cls,lo,hi,bits):
        lo,hi=frac(lo),frac(hi)
        if lo>hi:raise Refusal('inverted source interval')
        s=1<<bits;return cls(fl(lo,s),ce(hi,s),bits)
    def _check(self,x):
        if type(x) is not I or x.bits!=self.bits:raise Refusal('mixed interval scales')
    def __add__(self,x):self._check(x);return I(self.l+x.l,self.h+x.h,self.bits)
    def __sub__(self,x):self._check(x);return I(self.l-x.h,self.h-x.l,self.bits)
    def __mul__(self,x):
        self._check(x);s=self.scale
        prod=(self.l*x.l,self.l*x.h,self.h*x.l,self.h*x.h)
        return I(min(prod)//s,-(-max(prod)//s),self.bits)
    def div(self,x):
        self._check(x)
        if x.l<=0:raise Refusal('unproved strictly positive denominator')
        s=self.scale
        vals=(Q(self.l*s,x.l),Q(self.l*s,x.h),Q(self.h*s,x.l),Q(self.h*s,x.h))
        return I(min(fl(z,1) for z in vals),max(ce(z,1) for z in vals),self.bits)
    def rational(self):return Q(self.l,self.scale),Q(self.h,self.scale)
    def intersect(self,x):
        self._check(x)
        if max(self.l,x.l)>min(self.h,x.h):raise Refusal('source bounds incompatible')
        return I(max(self.l,x.l),min(self.h,x.h),self.bits)
    def positive(self):
        if self.l<=0:raise Refusal('source evidence denominator not strictly positive')
        return self
    def string(self):return [str(z) for z in self.rational()]


def atan_q(x,n):
    x=Q(x)
    if not 0<x<1 or n<=0:raise Refusal('atan series outside proven scope')
    return sum(((-1)**k*x**(2*k+1)/Q(2*k+1) for k in range(n)),Q(0))

def pi_machin(bits):
    """Machin identity + alternating arctan: even partial under, odd over."""
    a_lo,a_hi=atan_q(Q(1,5),24),atan_q(Q(1,5),25)
    b_lo,b_hi=atan_q(Q(1,239),24),atan_q(Q(1,239),25)
    out=I.from_endpoints(16*a_lo-4*b_hi,16*a_hi-4*b_lo,bits)
    if not Q(3)<out.rational()[0]<out.rational()[1]<Q(22,7):
        raise Refusal('Machin pi certificate outside known 3<pi<22/7')
    return out

def exp_positive(x,bits):
    """Rational Taylor range reduction with rigorous positive geometric tail."""
    x=frac(x)
    if not 0<=x<=16:raise Refusal('exponent outside source audit range')
    n=max(1,(x.numerator*2+x.denominator-1)//x.denominator)
    t=x/n  # t <= 1/2
    N=42
    S=sum((t**k/factorial(k) for k in range(N+1)),Q(0))
    tail=t**(N+1)/factorial(N+1)/(1-t/Q(N+2))
    ans=I.from_endpoints(S,S+tail,bits)
    out=I.scalar(1,bits)
    for _ in range(n):out=out*ans
    return out

def exp_neg(x,bits):
    x=frac(x)
    if not 0<=x<=16:raise Refusal('negative exponent magnitude out of scope')
    return I.scalar(1,bits).div(exp_positive(x,bits))

def sqrt_positive(x:I):
    x.positive();s=x.scale
    a=isqrt(x.l*s)
    b=isqrt(x.h*s)+1
    if a*a>x.l*s or b*b<x.h*s:raise Refusal('integer sqrt bracket invalid')
    return I(a,b,x.bits)

def gauss_scalar(mark,mean,var,pi:I):
    var=frac(var);mark=frac(mark);mean=frac(mean)
    if var<=0:raise Refusal('nonpositive Gaussian variance')
    e=exp_neg((mark-mean)**2/(2*var),pi.bits)
    den=sqrt_positive(I.scalar(2*var,pi.bits)*pi)
    return e.div(den)

def cl_empty_sensor(sensor,pr,op,status,sign,pi:I):
    bits=pi.bits;one=I.scalar(1,bits)
    if status=='UNAVAILABLE':
        if op.marks:raise Refusal('unavailable source with returns')
        return one
    gain=Q(1)+sign*frac(pr.relative_count_gain)
    cl=frac(sensor['clutter_rate'])*gain
    if gain<=0 or cl<=0:raise Refusal('nonpositive clutter intensity')
    void=exp_neg(cl,bits)
    re,rn=frac(pr.report_empty),frac(pr.report_nonempty)
    if not 0<=re<=1 or not 0<=rn<=1:raise Refusal('invalid reporting probability')
    if status=='SCHEDULED_MISSING':
        if op.marks:raise Refusal('scheduled missing source with returns')
        return I.scalar(1-rn,bits)+I.scalar(rn-re,bits)*void
    if status!='ACTIVE':raise Refusal('unadmitted reporting status')
    if len(op.marks)==0:return I.scalar(re,bits)*void
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Refusal('only frozen scalar mark')
    mu=frac(sensor['clutter_mean'][0])+sign*frac(pr.mark_bias[0])
    return I.scalar(rn*cl,bits)*void*gauss_scalar(op.marks[0][0],mu,sensor['clutter_covariance'][0][0],pi)

def epoch_null(model,profile,epoch,pi):
    bits=pi.bits;rho=frac(profile.shared_state_probability)
    if not 0<=rho<=1:raise Refusal('unadmitted nuisance weights')
    rows=((0,1-rho),(-1,rho/2),(1,rho/2))
    if sum((p for _,p in rows),Q(0))!=1:raise Refusal('non-unit shared nuisance prior')
    out=I.scalar(0,bits)
    for sign,p in rows:
        prod=I.scalar(1,bits)
        for op in epoch.epoch.opportunities:
            prod=prod*cl_empty_sensor(model.observation.sensors[op.sensor_id],profile.sensors[op.sensor_id],op,epoch.status(op.sensor_id),sign,pi)
        out=out+prod*I.scalar(p,bits)
    return out.positive()

def zero_history(model,profile,epochs,bits):
    """Exact-real source coefficient subgraph; all four F paths summed."""
    if len(epochs)!=2 or model.group.base.max_live!=2 or model.group.base.max_ever_born!=2:raise Refusal('nonfrozen population family')
    base=model.group.base
    lam=frac(base.birth_rate);gamma=frac(base.population_coupling)
    if not 0<lam<4 or not 0<gamma<16:raise Refusal('source Gibbs range')
    g=I.scalar(sum((frac(v) for v in base.group_event_weights),Q(0)),bits)
    fg=sum((frac(base.field_initial[i])*sum((frac(v) for v in base.field_transition[i]),Q(0)) for i in range(2)),Q(0))
    if g.l<=0 or fg<=0:raise Refusal('nonpositive field/group source weight')
    # source capped normalized P(k=0|zero old) = 1/(1+lam+lam²/2*exp(gamma))
    pop=I.scalar(1,bits).div(I.scalar(1+lam,bits)+I.scalar(lam*lam/2,bits)*exp_positive(gamma,bits)).positive()
    pi=pi_machin(bits)
    y0=epoch_null(model,profile,epochs[0],pi)
    y1=epoch_null(model,profile,epochs[1],pi)
    mass=(I.scalar(fg,bits)*g*g*pop*pop*y0*y1).positive()
    return mass,{'pi_bounds':pi.string(),'zero_birth_probability':pop.string(),
        'field_two_epoch_raw_row_sum':str(fg),'empty_group_raw_event_sum':str(sum((frac(v) for v in base.group_event_weights),Q(0))),
        'epoch0_null_selected_likelihood':y0.string(),'epoch1_null_selected_likelihood':y1.string(),
        'raw_zero_birth_history':mass.string(),
        'mathematical_source_semantics':'SOURCE_BINARY64_PARAMETERS_AS_EXACT_DYADICS_NOT_FLOAT_EXECUTION_ROUNDING'}

def audit_case(source_root:Path,case:str,bits:int=160):
    from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA,CASE_SHAS
    source_root=Path(source_root)
    proto=source_root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if not proto.is_file() or proto.is_symlink() or sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('original D24R protocol bytes changed')
    if case not in CASES:raise Refusal('unregistered case')
    for p in SOURCE_PATHS:
        f=source_root/p
        if not f.is_file() or f.is_symlink() or sha256(f.read_bytes()).hexdigest()!=SOURCE_HASHES[p]:
            raise Refusal('frozen source instruction owner mismatched')
    _,model,profile,epochs=admitted_case(proto,case)
    old=source_root/'evidence/d24bg_joint_child_simplex'/f'{case}.D24BG_CERT.json'
    if not old.is_file() or old.is_symlink():raise Refusal('missing immutable D24BG certificate')
    oldraw=old.read_bytes()
    if sha256(oldraw).hexdigest()!=PARENT_CERT_HASHES[case]:raise Refusal('untrusted D24BG parent certificate identity')
    original=json.loads(oldraw)
    if original['case_id']!=case or original['classification']!='PRIVATE' or original['claim']!='SOFT_ONLY':raise Refusal('parent scientific scope mismatch')
    for flag in ('full_source_exact_real_instruction_DAG_proved','one_percent_or_high_fidelity_accuracy_proved','continuous_atomic_W_full_TV_small_proved','real_world_identity_causality_or_operational_actions_allowed'):
        if original[flag] is not False:raise Refusal('forged parent claim')
    new,details=zero_history(model,profile,epochs,bits)
    hist=[];adjusted=[]
    for oldh in original['history_intervals']:
        if oldh['history']=='0_births_0_late':
            start=I.from_endpoints(Q(oldh['lower_exact']),Q(oldh['upper_exact']),bits)
            inter=start.intersect(new)
            adjusted.append({'old':start.string(),'new':new.string(),'intersection':inter.string(),
                'strictly_tighter': inter.l>start.l or inter.h<start.h})
            # C06's existing interval already has a negligible-width enclosure;
            # conservatively leave its published count bound unchanged.
            bounds=inter.rational() if case.startswith('C08') else (Q(oldh['lower_exact']),Q(oldh['upper_exact']))
        else:bounds=Q(oldh['lower_exact']),Q(oldh['upper_exact'])
        hist.append(dict(history=oldh['history'],terminal_count=oldh['terminal_count'],lower_exact=str(bounds[0]),upper_exact=str(bounds[1])))
    if len(hist)!=10 or len(adjusted)!=1:raise Refusal('history partition changed')
    countlo=[sum((Q(h['lower_exact']) for h in hist if h['terminal_count']==k),Q(0)) for k in range(3)]
    counthi=[sum((Q(h['upper_exact']) for h in hist if h['terminal_count']==k),Q(0)) for k in range(3)]
    if sum(countlo)<=0 or any(v<0 for v in countlo) or any(a>b for a,b in zip(countlo,counthi)):
        raise Refusal('nonpositive evidence or invalid history bounds')
    q=tuple(Q(x) for x in original['finite_q2_count_posterior_exact'])
    if len(q)!=3 or sum(q)!=1:raise Refusal('changed q2 reference')
    extremes=[]
    for k in range(3):
        a=countlo[k]/(countlo[k]+sum((counthi[j] for j in range(3) if j!=k),Q(0)))
        b=counthi[k]/(counthi[k]+sum((countlo[j] for j in range(3) if j!=k),Q(0)))
        extremes.extend(({'count':k,'endpoint':'LOWER','tv':abs(q[k]-a)}, {'count':k,'endpoint':'UPPER','tv':abs(q[k]-b)}))
    maximum=max(extremes,key=lambda x:x['tv'])
    prior=Q(original['count_TV_new_upper_exact'])
    source_file_hashes={p:sha256((source_root/p).read_bytes()).hexdigest() for p in SOURCE_PATHS}
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case,
        'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case],
        'source_instruction_file_hashes':source_file_hashes,
        'parent_D24BG_certificate_sha256':sha256(oldraw).hexdigest(),
        'target':'EXACT_SOURCE_LAW_EMPTY_POPULATION_TWO_EPOCH_HISTORY_SUBGRAPH_ONLY',
        'primitive_contracts':['BIRTH_POISSON_GIBBS_K0','FIELD_INITIAL_AND_TRANSITION','EMPTY_GROUP_STAY',
            'SHARED_SIGN_REPORTING_STATUS','POISSON_CLUTTER_VOID','SCALAR_GAUSSIAN_CLUTTER_MARK','MACHIN_PI','DIRECTED_TAYLOR_EXP'],
        'bits':bits,'subgraph':details,'original_source_history_intersection':dict(adjusted[0],applied_to_posterior_count_bound=case.startswith('C08')),
        'ten_history_intervals':hist,'evidence_lower_exact':str(sum(countlo)),
        'evidence_upper_exact':str(sum(counthi)),'evidence_floor_positive_proved_under_primitives':True,
        'q2_posterior_exact':[str(v) for v in q],
        'count_TV_previous_upper_exact':str(prior),
        'count_TV_new_upper_exact':str(maximum['tv']),
        'count_TV_improved':maximum['tv']<prior,
        'extremal_count':maximum['count'],'extremal_endpoint':maximum['endpoint'],
        'complete_original_source_instruction_DAG_proved':False,
        'source_binary64_execution_rounding_certified':False,
        'source_pi_gaussian_beta_mark_source_complete':False,
        'source_Beta_CDF_full_grid_certified':False,
        'continuous_atomic_W_full_TV_small_proved':False,
        'high_fidelity_one_percent_accuracy_proved':False,
        'real_world_identity_causality_or_operational_actions_allowed':False,
        'external_rights_and_clock_calibration_approved':False,
        'original_B001_B068_new_full_acceptances':0,
        'github_or_lean_used':False}
