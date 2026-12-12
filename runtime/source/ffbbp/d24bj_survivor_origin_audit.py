"""D24BJ: source-pinned exact-real survivor-path and two-return origin audits.

One survivor path density is pointwise under dW0 dW1; the separate two-target
2-mark conditional Janossy witness is synthetic, not a frozen observation.
Neither is a complete-history mass or a Python/libm floating-error certificate.
PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from math import comb, factorial, isqrt
import math
from .d24bh_zero_birth_factor_audit import I, Refusal, frac, exp_positive, exp_neg, pi_machin, gauss_scalar, CASES
from .d24bi_positive_path_audit import SOURCE_HASHES as PREV_HASHES, SOURCE_PATHS as PREV_PATHS
from .b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, CASE_SHAS

SCHEMA='FFBBP_D24BJ_SURVIVOR_EXACT_REAL_SOURCE_V1'
JAN_SCHEMA='FFBBP_D24BJ_SYNTHETIC_TWO_TARGET_TWO_MARK_JANOSSY_V1'
CLAIM='PRIVATE_SOFT_ONLY_POINTWISE_AND_SYNTHETIC_CONDITIONAL_ONLY'
W0=(F(1,3),F(1,4)); W1=(F(1,4),F(1,4))
SOURCE_PATHS=tuple(dict.fromkeys((*PREV_PATHS,'ffbbp/d24bi_positive_path_audit.py','ffbbp/e7_e3g_selected_gaussian.py')))
SOURCE_HASHES={**PREV_HASHES,
 'ffbbp/d24bi_positive_path_audit.py':'a116457828ece5686e9971c2b9cc5ad6de80dea31c389d5e06ff507ec8952004',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601'}


def _pow_rational(x:F,p:F)->F:
    x,p=frac(x),frac(p)
    if x<=0 or p.denominator not in (1,2):raise Refusal('unproved rational Beta power')
    if p.denominator==1:return x**p.numerator
    nr,dr=isqrt(x.numerator),isqrt(x.denominator)
    if nr*nr!=x.numerator or dr*dr!=x.denominator:
        raise Refusal('nonrational Beta half-power needs interval proof')
    return F(nr,dr)**p.numerator


def beta_density(a:F,b:F,x:F)->F:
    a,b,x=frac(a),frac(b),frac(x)
    if b.denominator!=1 or not 1<=b<=20 or a<=0 or not 0<x<1:
        raise Refusal('outside frozen integer-b rational Beta density')
    # Gamma(a+b)/(Gamma(a)Gamma(b)), exact for any rational a and integer b.
    norm=math.prod(a+k for k in range(int(b)))/factorial(int(b)-1)
    return norm*_pow_rational(x,a-1)*(1-x)**(b-1)


def beta_cdf(a:F,b:F,x:F)->F:
    a,b,x=frac(a),frac(b),frac(x)
    if b.denominator!=1 or not 1<=b<=20 or a<=0 or not 0<=x<=1:
        raise Refusal('outside frozen Beta CDF support')
    if x==0:return F(0)
    if x==1:return F(1)
    norm=math.prod(a+k for k in range(int(b)))/factorial(int(b)-1)
    return norm*sum(((-1)**k*comb(int(b)-1,k)*_pow_rational(x,a+k)/(a+k)
                     for k in range(int(b))),F(0))


def survival_shapes(model):
    b=model.group
    if tuple(tuple(map(frac,r)) for r in b.beta_initial)!=((F(2),F(2)),(F(5,2),F(2))) or tuple(map(frac,b.persistence))!=(F(9),F(8)):
        raise Refusal('unfrozen survivor Beta law')
    return tuple((frac(a)+frac(k)*w,frac(v)+frac(k)*(1-w)) for (a,v),k,w in zip(b.beta_initial,b.persistence,W0))


def beta_components(model):
    sh=survival_shapes(model)
    if sh!=((F(5),F(8)),(F(9,2),F(8))):raise Refusal('source survivor shape mismatch')
    born=beta_density(F(2),F(2),W0[0])*beta_density(F(5,2),F(2),W0[1])
    survived=math.prod((beta_density(a,b,x) for (a,b),x in zip(sh,W1)),start=F(1))
    endpoints=(F(1,16),F(1,9),F(1,4))
    cdf=[[str(beta_cdf(a,b,x)) for x in endpoints] for a,b in sh]
    if any(not 0<F(v)<=1 for row in cdf for v in row):raise Refusal('Beta CDF range')
    return born,survived,cdf


def source_inputs(root:Path,case:str):
    root=Path(root)
    if case not in CASES:raise Refusal('unregistered original case')
    path=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('original D24R identity changed')
    for k in SOURCE_PATHS:
        z=root/k
        if not z.is_file() or z.is_symlink():raise Refusal('missing or symlinked source function')
        h=SOURCE_HASHES[k]
        if h is not None and sha256(z.read_bytes()).hexdigest()!=h:raise Refusal('source function mutated')
    raw,model,pr,epochs=admitted_case(path,case)
    if len(epochs)!=2 or model.observation.E!=2 or model.observation.M!=1:
        raise Refusal('not frozen two-epoch scalar Gaussian law')
    beta_components(model)
    return model,pr,epochs


@lru_cache(512)
def se(x:F,bits:int):
    x=frac(x)
    return exp_positive(x,bits) if x>=0 else exp_neg(-x,bits)


def spatial(model,field,old_site,new_site,w,bits,mode):
    b=model.group.base
    r=sum((frac(v)*c for v,c in zip(b.field_values[field],w)),F(0))
    t=frac(b.field_motion_gain)*r
    base=tuple(map(frac,b.birth_site)) if mode=='birth' else tuple(map(frac,b.motion_transition[old_site]))
    rows=[I.scalar(base[s],bits)*se((2*s-1)*t,bits) for s in range(2)]
    return rows[new_site].div(rows[0]+rows[1]).positive(),r


def _sensor(model,pr,ep,op,sg,site,extent,response,pi:I,bits):
    mode=ep.status(op.sensor_id)
    if mode=='UNAVAILABLE':
        if op.marks:raise Refusal('unavailable source with measured mark')
        return I.scalar(1,bits)
    p=pr.sensors[op.sensor_id];s=model.observation.sensors[op.sensor_id]
    gain=F(1)+sg*frac(p.relative_count_gain)
    if gain<=0:raise Refusal('negative conditional calibration intensity')
    target=I.scalar(gain*frac(s['rates'][site*2+extent]),bits)*se(frac(model.field_return_gain)*response,bits)
    clutter=I.scalar(gain*frac(s['clutter_rate']),bits)
    rate=(target+clutter).positive()
    lower=exp_neg(F(rate.h,rate.scale),bits).l
    upper=exp_neg(F(rate.l,rate.scale),bits).h
    void=I(lower,upper,bits)
    re,rn=frac(p.report_empty),frac(p.report_nonempty)
    if mode=='SCHEDULED_MISSING':
        if op.marks:raise Refusal('missing source with marks')
        return (I.scalar(1-rn,bits)+I.scalar(rn-re,bits)*void).positive()
    if mode!='ACTIVE':raise Refusal('illegal reported sensor state')
    if not op.marks:return (I.scalar(re,bits)*void).positive()
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Refusal('original marked source supports one mark in this audit')
    y=frac(op.marks[0][0]);bias=sg*frac(p.mark_bias[0]);z=site*2+extent
    clutter_origin=clutter*gauss_scalar(y,frac(s['clutter_mean'][0])+bias,s['clutter_covariance'][0][0],pi)
    target_origin=target*gauss_scalar(y,frac(s['means'][z][0])+bias,s['covariances'][z][0][0],pi)
    return (I.scalar(rn,bits)*void*(clutter_origin+target_origin)).positive()


def epoch_likelihood(model,pr,ep,site,extent,field,w,pi,bits):
    response=sum((frac(v)*a for v,a in zip(model.group.base.field_values[field],w)),F(0))
    rho=frac(pr.shared_state_probability)
    result=I.scalar(0,bits)
    for u,weight in ((-1,rho/2),(0,1-rho),(1,rho/2)):
        joint=I.scalar(weight,bits)
        for op in ep.epoch.opportunities:
            joint=joint*_sensor(model,pr,ep,op,u,site,extent,response,pi,bits)
        result=result+joint
    return result.positive()


def survivor_path(root:Path,case:str,f0:int,f1:int,site0:int,site1:int,bits:int=160):
    if bits not in (160,192) or any(type(k)!=int or k not in (0,1) for k in (f0,f1,site0,site1)):
        raise Refusal('not an admitted fixed survivor path')
    model,pr,epochs=source_inputs(root,case);b=model.group.base
    lam,gamma=frac(b.birth_rate),frac(b.population_coupling)
    p=frac(b.survival_by_site[site0]);one=I.scalar(1,bits)
    if not(0<p<1 and 0<lam<4 and 0<gamma<16):raise Refusal('unproved population configuration')
    D=one+I.scalar(lam,bits)+I.scalar(lam*lam/2,bits)*exp_positive(gamma,bits)
    # Old live=(id 0). Admissible survival/k pairs: (dead,0),(dead,1),(live,0),(live,1).
    Z=I.scalar((1-p)*(1+lam)+p,bits)+I.scalar(p*lam,bits)*exp_positive(gamma,bits)
    birthprob=I.scalar(lam,bits).div(D.positive()).positive()
    survivalprob=I.scalar(p,bits).div(Z.positive()).positive()
    group=I.scalar(sum((frac(k) for k in b.group_event_weights),F(0)),bits).positive()
    bornbeta,survbeta,cdfs=beta_components(model)
    space0,r0=spatial(model,f0,0,site0,W0,bits,'birth')
    space1,r1=spatial(model,f1,site0,site1,W1,bits,'survival')
    initialext=I.scalar(frac(model.extent_initial_by_site[site0][0]),bits)
    followext=I.scalar(frac(model.extent_transition_by_site[site1][0][1]),bits)
    prior=I.scalar(frac(b.field_initial[f0]),bits)*birthprob*group*I.scalar(bornbeta,bits)*space0*initialext
    trans=I.scalar(frac(b.field_transition[f0][f1]),bits)*survivalprob*group*I.scalar(survbeta,bits)*space1*followext
    pi=pi_machin(bits)
    y0=epoch_likelihood(model,pr,epochs[0],site0,0,f0,W0,pi,bits)
    y1=epoch_likelihood(model,pr,epochs[1],site1,1,f1,W1,pi,bits)
    result=(prior*y0*trans*y1).positive()
    # Original native source evaluation only a nonrigorous parity check.
    old=((f0,1,((0,site0,tuple(map(float,W0))),),((0,),)),((0,0),))
    new=((f1,1,((0,site1,tuple(map(float,W1))),),((0,),)),((0,1),))
    from .e7_e3g_selected_gaussian import selected_epoch_likelihood
    native=(model.transition_density(None,old,'STAY')*selected_epoch_likelihood(model,old,epochs[0],pr)
            *model.transition_density(old,new,'STAY')*selected_epoch_likelihood(model,new,epochs[1],pr))
    a,h=result.rational()
    if not native>0 or abs(native-float((a+h)/2))>max(1e-22,1e-9*native):
        raise Refusal('source binary64 diagnostic diverged; no certified rounding claim')
    return {'f0':f0,'f1':f1,'site0':site0,'site1':site1,
        'initial_weight':['1/3','1/4'],'survivor_weight':['1/4','1/4'],
        'survivor_shapes':[[str(a),str(b)] for a,b in survival_shapes(model)],
        'prior_beta_density_exact':str(bornbeta),'conditional_beta_density_exact':str(survbeta),
        'conditional_beta_CDF_at_1_16_1_9_1_4':cdfs,
        'population_initial_denominator':D.string(),'population_one_parent_denominator':Z.string(),
        'population_survive_no_birth':survivalprob.string(),'positive_survivor_density':result.string(),
        'native_float_check_nonrigorous':native}


def two_target_two_mark(root:Path,case:str,field:int,site_a:int,site_b:int,bits:int=160):
    """A synthetic two-return conditional experiment, *not* the historical source observations."""
    if bits not in (160,192) or any(type(x)!=int or x not in (0,1) for x in (field,site_a,site_b)):
        raise Refusal('unregistered synthetic conditional origin profile')
    model,pr,epochs=source_inputs(root,case)
    ep=epochs[1]
    if ep.status('A')!='ACTIVE' or next(o for o in ep.epoch.opportunities if o.sensor_id=='A').marks:
        raise Refusal('original A empty state required for conditional control')
    marks=(F(-1,4),F(1,4))
    w=W1;resp=sum((frac(v)*a for v,a in zip(model.group.base.field_values[field],w)),F(0))
    pi=pi_machin(bits);rho=frac(pr.shared_state_probability)
    full=I.scalar(0,bits);cases=[]
    for sign,prior in ((-1,rho/2),(0,1-rho),(1,rho/2)):
        rows=[]
        for src in ('A','B'):
            spec=pr.sensors[src];s=model.observation.sensors[src]
            gain=F(1)+sign*frac(spec.relative_count_gain)
            if gain<=0:raise Refusal('nonpositive synthetic intensity')
            rates=[I.scalar(gain*frac(s['clutter_rate']),bits)]
            rates += [I.scalar(gain*frac(s['rates'][z*2+ex]),bits)*se(frac(model.field_return_gain)*resp,bits)
                      for z,ex in ((site_a,0),(site_b,1))]
            total=rates[0]+rates[1]+rates[2]
            void=I(exp_neg(F(total.h,total.scale),bits).l,exp_neg(F(total.l,total.scale),bits).h,bits)
            if src=='A':
                val=(I.scalar(frac(spec.report_empty),bits)*void).positive();rows.append(val);continue
            origin_values=[]
            for y in marks:
                one=[]
                for k,rate in enumerate(rates):
                    if k==0:mu=s['clutter_mean'][0];var=s['clutter_covariance'][0][0]
                    else:
                        site,ex=((site_a,0),(site_b,1))[k-1]
                        index=site*2+ex;mu=s['means'][index][0];var=s['covariances'][index][0][0]
                    one.append(rate*gauss_scalar(y,frac(mu)+sign*frac(spec.mark_bias[0]),var,pi))
                origin_values.append(one)
            assignments=[(i,j) for i in range(3) for j in range(3)]
            origin_sum=I.scalar(0,bits)
            for i,j in assignments:origin_sum=origin_sum+origin_values[0][i]*origin_values[1][j]
            val=(I.scalar(frac(spec.report_nonempty),bits)*void*origin_sum).positive()
            cases.append({'u':sign,'origin_count':len(assignments),'sum_nine':origin_sum.string(),
                          'factorized_three_by_three':((sum((v for v in origin_values[0][1:]),origin_values[0][0]))
                                                      *(sum((v for v in origin_values[1][1:]),origin_values[1][0]))).string()})
            rows.append(val)
        full=full+I.scalar(prior,bits)*rows[0]*rows[1]
    # Nonrigorous source-code parity: a new synthetic B opportunity with two
    # sorted marks (never written to the original protocol/source record).
    from dataclasses import replace
    from .e7_e3g_selected_gaussian import _sensor_density
    original_a=next(op for op in ep.epoch.opportunities if op.sensor_id=='A')
    original_b=next(op for op in ep.epoch.opportunities if op.sensor_id=='B')
    artificial_b=replace(original_b,status='ACTIVE',marks=((-0.25,),(0.25,)))
    world=((field,2,((0,site_a,tuple(map(float,W1))),(1,site_b,tuple(map(float,W1)))),
              ((0,),(1,))),((0,0),(1,1)))
    model.validate_world(world)
    native=0.0
    for u,pu in ((-1,rho/2),(0,1-rho),(1,rho/2)):
        av=_sensor_density(model,world,original_a,'ACTIVE',pr.sensors['A'],u,'A')
        bv=_sensor_density(model,world,artificial_b,'ACTIVE',pr.sensors['B'],u,'B')
        native+=float(pu)*av*bv
    lo,hi=full.rational()
    if not native>0 or abs(native-float((lo+hi)/2))>max(1e-22,1e-9*native):
        raise Refusal('synthetic source Janossy nonrigorous native parity mismatch')
    return {'field':field,'site_a':site_a,'site_b':site_b,'synthetic_two_marks':['-1/4','1/4'],
            'synthetic_not_original_case_data':True,'distinct_source_origins':3,
            'assignments_per_shared_nuisance':9,'joint_two_sensor_density':full.positive().string(),
            'native_source_binary64_check_not_certified':native,
            'conditional_origin_enumerations':cases}


def run(root:Path,case:str,bits=160):
    model,_,_=source_inputs(root,case)
    z={'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':CLAIM,
        'source_protocol_sha256':PROTOCOL_SHA,'source_case_sha256':CASE_SHAS[case],
        'source_file_sha256':{p:sha256((Path(root)/p).read_bytes()).hexdigest() for p in SOURCE_PATHS},
        'survivor_point_paths':[survivor_path(root,case,*z,bits) for z in
          ((a,b,c,d) for a in (0,1) for b in (0,1) for c in (0,1) for d in (0,1))],
        'synthetic_two_target_two_return':[two_target_two_mark(root,case,f,s0,s1,bits)
              for f in (0,1) for s0 in (0,1) for s1 in (0,1)],
        'pointwise_not_integrated_history':True,'synthetic_two_marks_not_observations':True,
        'full_survivor_Beta_Markov_grid_certified':False,'full_source_float_rounding_certified':False,
        'full_original_source_instruction_DAG_proved':False,'full_multi_origin_HGCO_runtime_qualified':False,
        'count_TV_bound_upgraded':False,'full_continuous_W_TV_certified':False,
        'real_source_rights_or_operational_authority':False,
        'new_original_B001_B068_full_acceptances':0}
    if len(z['survivor_point_paths'])!=16 or len(z['synthetic_two_target_two_return'])!=8:
        raise Refusal('incomplete bounded audit')
    return z
