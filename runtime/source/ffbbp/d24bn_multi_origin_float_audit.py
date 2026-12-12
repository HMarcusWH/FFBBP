"""D24BN: source-scoped two-target native-call logarithm/gamma/Janossy audits.

Actual original C06/C08 observations: 2-target conditional epoch-1 densities.
Distinct SYNTHETIC 2-return B opportunity: numerical stress test, not evidence.
All original/native call outputs converted to exact dyadic rationals. Rigorous
log/log1p/lgamma/sqrt intervals use separate mathematical formulas, but are
local to sampled call inputs, NOT global IEEE/libm correct-rounding proofs.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
from dataclasses import replace
from contextlib import contextmanager
from unittest.mock import patch
from itertools import product
from functools import lru_cache
from math import factorial, isqrt
import json,math,sys

from ffbbp.d24bj_survivor_origin_audit import source_inputs,Refusal,W0,W1
from ffbbp.d24bh_zero_birth_factor_audit import I,frac,exp_positive,exp_neg,pi_machin,gauss_scalar
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood,SelectedGaussianEpoch
from ffbbp.gaussian_group_bridge import log_epoch_likelihood
from ffbbp.b017_build3_source_bounds import PROTOCOL_SHA,CASE_SHAS

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
CLAIM='PRIVATE_SOFT_ONLY_LOCAL_NATIVE_MULTI_ORIGIN_AND_CALL_INPUT_ERRORS'
SCHEMA='FFBBP_D24BN_MULTI_ORIGIN_NATIVE_CALL_AUDIT_V1'
C06='0.14345701279049708';C08='0.3066314220511233'
SOURCE_FILES=('ffbbp/continuous_influence.py','ffbbp/gaussian_group_bridge.py',
  'ffbbp/finite_extent_reference.py','ffbbp/e7_e3g_selected_gaussian.py',
  'ffbbp/d24bj_survivor_origin_audit.py','ffbbp/d24bm_executable_rounding_audit.py')

def q(x):
    if type(x) is bool:raise Refusal('boolean parameter')
    if isinstance(x,F):return x
    if type(x) is int:return F(x)
    if type(x) is float and math.isfinite(x):return F.from_float(x)
    try:
        import numpy as np
        if type(x) is np.float64:return F.from_float(float(x))
    except ImportError:pass
    raise Refusal('non-dyadic source coefficient')

def _pow2(k):return F(2**k) if k>=0 else F(1,2**(-k))

@lru_cache(1024)
def _ln_pos(x:F,n:int=72):
    """Proven monotone atanh remainder for log of an exact positive rational."""
    x=F(x)
    if not F(1,2**120)<x<F(2**120) or n not in (72,96):raise Refusal('unbounded rational log request')
    k=x.numerator.bit_length()-x.denominator.bit_length()
    while x<_pow2(k):k-=1
    while x>=_pow2(k+1):k+=1
    y=x/_pow2(k)
    assert 1<=y<2
    def atanh_2(z):
        total=F(0);power=z
        for j in range(n):
            total+=2*power/F(2*j+1);power*=z*z
        remainder=2*power/(F(2*n+1)*(1-z*z))
        return total,total+remainder
    lo,hi=atanh_2((y-1)/(y+1))
    log2l,log2u=atanh_2(F(1,3))
    return (lo+k*log2l,hi+k*log2u) if k>=0 else (lo+k*log2u,hi+k*log2l)

def log_call_enclosure(func,x,n=72):
    x=q(x)
    if func=='log':return _ln_pos(x,n)
    if func=='log1p':return _ln_pos(1+x,n)
    if func=='lgamma':
        if x.denominator==1 and 1<=x<=32:
            y=F(factorial(int(x)-1))
            return _ln_pos(y,n)
        if x.denominator==2 and F(1,2)<=x<=F(63,2):
            k=int(x-F(1,2))
            t=F(factorial(2*k),4**k*factorial(k))
            plo,phi=pi_machin(192).rational()
            s=I.from_endpoints(plo,phi,192)
            from ffbbp.d24bh_zero_birth_factor_audit import sqrt_positive
            a,b=sqrt_positive(s).rational()
            return _ln_pos(t*a,n)[0],_ln_pos(t*b,n)[1]
        raise Refusal('lgamma outside proved factorial/half-factorial inputs')
    raise Refusal('unrecognized native transcendental')

def dyadic_outer(ab,bits=192):
    lo,hi=ab;s=1<<bits
    return F(lo.numerator*s//lo.denominator,s),F(-((-hi.numerator*s)//hi.denominator),s)

def sqrt_enclosure(x,bits=192):
    x=q(x)
    if not 0<x<=F(2**32):raise Refusal('unsupported sqrt radicand')
    s=1<<bits
    floor=isqrt(x.numerator*s*s//x.denominator)
    return F(floor,s),F(floor+1,s)

def err(native,ab):
    if type(native) is not float or not math.isfinite(native):raise Refusal('invalid source binary64')
    lo,hi=ab
    if lo>hi:raise Refusal('invalid source log interval')
    v=q(native)
    return (str(max(abs(v-lo),abs(v-hi))),str(max(abs(v-lo),abs(v-hi))/q(math.ulp(native))))

@contextmanager
def capture_source_math():
    original={k:getattr(math,k) for k in ('log','log1p','lgamma')}
    seen={}
    wrappers={}
    for name,original_func in original.items():
        def wrap(x,_func=original_func,_name=name):
            value=_func(x)
            code=sys._getframe(1).f_code
            owner=Path(code.co_filename).name
            if owner in ('continuous_influence.py','gaussian_group_bridge.py','finite_extent_reference.py',
              'interacting_group.py','variable_group.py'):
                if type(x) is not float:x=float(x)
                if not (math.isfinite(x) and math.isfinite(value)):
                    raise Refusal('nonfinite source transcendental observed')
                key=(_name,x.hex(),value.hex())
                seen.setdefault(key,set()).add(f'{owner}:{code.co_name}')
            return value
        wrappers[name]=wrap
    with patch.object(math,'log',wrappers['log']),patch.object(math,'log1p',wrappers['log1p']),patch.object(math,'lgamma',wrappers['lgamma']):
        yield seen

def make_world(field,site_a,site_b,merged):
    entities=((0,site_a,(.25,.25)),(1,site_b,(.25,.25)))
    group=((0,1),) if merged else ((0,),(1,))
    return ((field,2,entities,group),((0,0),(1,1)))

def synthetic_epoch(epoch):
    ep=epoch.epoch
    out=[]
    for obs in ep.opportunities:
        out.append(replace(obs,status='ACTIVE',marks=((-0.25,),(0.25,))) if obs.sensor_id=='B' else obs)
    return SelectedGaussianEpoch(replace(ep,opportunities=tuple(out)),())

def signed_exp(x,bits):
    x=q(x)
    if x>=0:return exp_positive(x,bits)
    return exp_neg(-x,bits)

def obs_interval(model,pr,ep,field,site_a,site_b,synthetic,bits):
    """Exact-real selected 2-target conditional measurement integral only.

    No population/group transition factor or complete C06/C08 history integral.
    """
    pi=pi_machin(bits)
    rho=q(pr.shared_state_probability)
    ans=I.scalar(0,bits)
    obs=synthetic_epoch(ep) if synthetic else ep
    weights=(q(F(1,4)),q(F(1,4)))
    response=sum((q(v)*w for v,w in zip(model.group.base.field_values[field],weights)),F(0))
    for sign,prob in ((-1,rho/2),(0,1-rho),(1,rho/2)):
        row=I.scalar(prob,bits)
        for op in obs.epoch.opportunities:
            mode=obs.status(op.sensor_id)
            if mode=='UNAVAILABLE':
                if op.marks:raise Refusal('measured unavailable source')
                continue
            law=model.observation.sensors[op.sensor_id];p=pr.sensors[op.sensor_id]
            gain=1+sign*q(p.relative_count_gain)
            if gain<=0:raise Refusal('nonpositive observation gain')
            rates=[I.scalar(gain*q(law['clutter_rate']),bits)]
            for site,extent in ((site_a,0),(site_b,1)):
                rates.append(I.scalar(gain*q(law['rates'][site*2+extent]),bits)*signed_exp(q(model.field_return_gain)*response,bits))
            total=rates[0]+rates[1]+rates[2]
            void=I(exp_neg(F(total.h,total.scale),bits).l,exp_neg(F(total.l,total.scale),bits).h,bits)
            if mode=='SCHEDULED_MISSING':
                if op.marks:raise Refusal('missing with marks')
                contribution=I.scalar(1-q(p.report_nonempty),bits)+I.scalar(q(p.report_nonempty)-q(p.report_empty),bits)*void
            elif mode=='ACTIVE':
                if not op.marks:contribution=I.scalar(q(p.report_empty),bits)*void
                else:
                    if len(op.marks)>2 or any(len(m)!=1 for m in op.marks):raise Refusal('bounded scalar Janossy only')
                    orig_sum=I.scalar(1,bits)
                    for mark in op.marks:
                        terms=[]
                        for index,rate in enumerate(rates):
                            if index==0:
                                mean=law['clutter_mean'][0];var=law['clutter_covariance'][0][0]
                            else:
                                site,ex=((site_a,0),(site_b,1))[index-1]
                                mean=law['means'][2*site+ex][0];var=law['covariances'][2*site+ex][0][0]
                            terms.append(rate*gauss_scalar(q(mark[0]),q(mean)+sign*q(p.mark_bias[0]),var,pi))
                        orig_sum=orig_sum*(terms[0]+terms[1]+terms[2])
                    contribution=I.scalar(q(p.report_nonempty),bits)*void*orig_sum
            else:raise Refusal('unsupported source reporting mode')
            row=row*contribution
        ans=ans+row
    return ans.positive()

def source_pin(root):
    root=Path(root);pins={}
    for name in SOURCE_FILES:
        p=root/name
        if not p.is_file() or p.is_symlink():raise Refusal('source path missing/symlink')
        pins[name]=sha256(p.read_bytes()).hexdigest()
    return pins

def execute_case(root,case,bits=160):
    root=Path(root)
    if case not in CASES or bits!=160:raise Refusal('unsupported source case/precision')
    model,pr,epochs=source_inputs(root,case)
    if len(epochs)!=2 or model.observation.M!=1:raise Refusal('case geometry drift')
    ref_original=[];ref_synthetic=[];probes={};sqrt_probes={};group_trans=[]
    old=((0,1,((0,0,(float(W0[0]),float(W0[1]))),),((0,),)),((0,0),))
    for field,site_a,site_b,merged in product((0,1),repeat=4):
        world=make_world(field,site_a,site_b,merged);model.validate_world(world)
        synt=synthetic_epoch(epochs[1]);event='MERGE' if merged else 'STAY'
        with capture_source_math() as trace:
            transition=model.transition_density(old,world,event)
            observed_a=selected_epoch_likelihood(model,world,epochs[1],pr,'A')
            observed_b=selected_epoch_likelihood(model,world,epochs[1],pr,'B')
            brlog_a=log_epoch_likelihood(model,world,epochs[1].epoch,'A')
            brlog_b=log_epoch_likelihood(model,world,epochs[1].epoch,'B')
            synthetic_a=selected_epoch_likelihood(model,world,synt,pr,'A')
            synthetic_b=selected_epoch_likelihood(model,world,synt,pr,'B')
            synth_bridge=log_epoch_likelihood(model,world,synt.epoch,'A')
            synth_bridge_b=log_epoch_likelihood(model,world,synt.epoch,'B')
        if not (transition>0 and observed_a>0 and synthetic_a>0 and
                abs(observed_a-observed_b)<1e-13*observed_a and abs(synthetic_a-synthetic_b)<1e-13*synthetic_a and
                abs(brlog_a-brlog_b)<1e-13 and abs(synth_bridge-synth_bridge_b)<1e-13):
            raise Refusal('source two-target independent Janossy or transition failed')
        shape={'field':field,'site_a':site_a,'site_b':site_b,'merged':merged}
        group_trans.append({**shape,'transition_binary64_hex':transition.hex(),'event':event})
        for key,synth,native,target in (('original',False,observed_a,ref_original),('synthetic',True,synthetic_a,ref_synthetic)):
            it=obs_interval(model,pr,epochs[1],field,site_a,site_b,synth,bits)
            lo,hi=it.rational();val=q(native)
            upper=max(abs(val-lo),abs(val-hi))
            target.append({**shape,'source_native_binary64_hex':native.hex(),
                           'real_lower':str(lo),'real_upper':str(hi),
                           'combined_native_vs_exactreal_abs_error_upper':str(upper),
                           'combined_native_vs_exactreal_relative_error_upper':str(upper/lo),
                           'likelihood_type':key,'full_integrated_history':False})
        for k,labels in trace.items():probes.setdefault(k,set()).update(labels)
    # Source scalar NumPy.linalg 1x1 Cholesky roots: exact scalar covariance inputs.
    for sensor,law in sorted(model.observation.sensors.items()):
        roots=[(f'{sensor}:clutter',law['clutter_covariance'][0][0])]
        roots += [(f'{sensor}:target{j}',v[0][0]) for j,v in enumerate(law['covariances'])]
        for role,value in roots:
            from numpy.linalg import cholesky
            import numpy as np
            output=float(cholesky(np.asarray([[float(value)]],dtype=float))[0,0]); lo,hi=sqrt_enclosure(q(float(value)))
            el,eu=err(output,(lo,hi))
            sqrt_probes[role]={'argument_hex':float(value).hex(),'native_numpy_cholesky_hex':output.hex(),
                'exact_real_sqrt_lower':str(lo),'exact_real_sqrt_upper':str(hi),'abs_error_upper':el,'error_upper_ulps':eu,
                'numpy_cholesky_not_general_sqrt_correct_rounding_proof':True}
    native_probes=[]
    for (name,xhex,yhex),roles in sorted(probes.items()):
        x=float.fromhex(xhex);y=float.fromhex(yhex)
        lo,hi=dyadic_outer(log_call_enclosure(name,q(x)))
        e,ulps=err(y,(lo,hi))
        native_probes.append({'function':name,'argument_hex':xhex,'native_result_hex':yhex,'owner_roles':sorted(roles),
          'exact_real_lower':str(lo),'exact_real_upper':str(hi),'absolute_error_upper':e,
          'error_upper_ulps':ulps})
    # Native and exact-real inputs have different laws when conversion has occurred;
    # these are source-conditional a posteriori comparisons, not global proofs.
    if not any(p['function']=='log1p' for p in native_probes) or not any(p['function']=='lgamma' for p in native_probes) or not any(p['function']=='log' for p in native_probes):
        raise Refusal('missing source log/log1p/lgamma owner')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':CLAIM,'case':case,
      'original_source_protocol_sha256':PROTOCOL_SHA,'original_case_sha256':CASE_SHAS[case],
      'source_owner_sha256':source_pin(root),
      'frozen_count_TV_upper_unchanged':C06 if case==CASES[0] else C08,
      'original_two_target_one_mark_or_empty_conditional':ref_original,
      'separate_synthetic_two_mark_conditional':ref_synthetic,
      'synthetic_two_mark_not_original_observation':True,'native_population_group_transition_diagnostics':group_trans,
      'math_log_log1p_lgamma_native_argument_probes':native_probes,'scalar_numpy_cholesky_diagonal_probes':sqrt_probes,
      'case_fixed_worlds':16,'case_conditional_likelihood_audits':32,
      'actual_original_observation_records_unchanged':True,
      'whole_original_history_integral_certified':False,'general_python_scipy_libm_instruction_rounding_proved':False,
      'uniform_over_W_cells_certified':False,'new_count_TV_certificate':False,
      'one_percent_accuracy_certified':False,'full_continuous_vs_atomic_W_TV_small':False,
      'external_source_rights_or_operational_authority':False,'new_original_B001_B068_full_acceptances':0}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        obj=execute_case(args.source,case)
        path=args.output/f'{case}.D24BN_CERT.json';path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
        print(case,len(obj['original_two_target_one_mark_or_empty_conditional']),len(obj['math_log_log1p_lgamma_native_argument_probes']),len(obj['scalar_numpy_cholesky_diagonal_probes']))
