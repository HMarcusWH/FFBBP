"""D24BP reference numerical path: source-float-operand exact-real enclosures.

For a FINITE frozen set of legal C06/C08 survivor weight inputs, reconstruct
native source shape/operand *bits* and replace log, lgamma, exp numerics by
outward rational bounds. This is a controlled alternative evaluator, not a
uniform proof about the original libm or an observed history integral.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from math import isfinite,nextafter,inf,exp
from functools import lru_cache
import json,math
from ffbbp.d24bj_survivor_origin_audit import source_inputs,Refusal
from ffbbp.d24bo_uniform_beta_gamma import log_gamma,_positive_ln
from ffbbp.b017_build3d_binary64_witness import exp_interval

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
TV={'C06_B1_unavailable_unscheduled':'0.14345701279049708',
    'C08_B1_shift_minus025':'0.3066314220511233'}
SCHEMA='FFBBP_D24BP_CONTROLLED_SOURCE_BETA_OPERAND_ENCLOSURE_V1'
CLAIM='PRIVATE_SOFT_ONLY_POINTWISE_CONTROLLED_REFERENCE_NOT_NATIVE_UNIFORM'
SOURCE_PINS={
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/d24bo_uniform_beta_gamma.py':'ae3bee37af39881a868e9ad11bad70b512cc6a5613c4d56273d3195e244487dc',
 'ffbbp/b017_build3d_binary64_witness.py':'409b6b3d7fdaee5f8aab1f4cf8fed51d045444a10e3c715cb72ba11a8146609a',
}
# Fixed source-legal weights; the second profile exercises 1/3 quantization.
WEIGHT_PAIRS=((1/16,1/16),(float(F(1,3)),1/4),(1/2,1/2),(15/16,15/16),(0.1,0.9))
CHILD_PAIRS=((1/4,1/4),(3/4,3/4))

@lru_cache(512)
def gamma_log(q):return log_gamma(q)

@lru_cache(512)
def log_pos(q):return _positive_ln(q)

def frac(x):
    if type(x) is not float or not isfinite(x):raise Refusal('unregistered finite source binary64 operand')
    return F.from_float(x)

def ordered_pair(lo,hi):
    if lo>hi:raise Refusal('reversed interval')
    return (lo,hi)

def binary64_outward_bounds(lo:F,hi:F):
    if lo>hi:raise Refusal('invalid controlled interval')
    try:a=float(lo);b=float(hi)
    except OverflowError as exc:raise Refusal('controlled binary64 overflow') from exc
    if not isfinite(a) or not isfinite(b):raise Refusal('controlled binary64 overflow')
    while F.from_float(a)>lo:a=nextafter(a,-inf)
    while F.from_float(b)<hi:b=nextafter(b,inf)
    if not(F.from_float(a)<=lo<=hi<=F.from_float(b)):
        raise Refusal('uncertified binary64 outward endpoints')
    return [a.hex(),b.hex()]

def _log_beta_binary64_operands(x:float,a:float,b:float):
    # Python source evaluates a-1 and b-1, and a+b, with native binary64.
    if not (0<x<1 and 2<=a<=16 and 2<=b<=16 and 2<=a+b<=16):
        raise Refusal('source operands outside proven beta/Gamma domain')
    pa=frac(a-1.);pb=frac(b-1.);q=frac(x)
    aa,bb,ss=frac(a),frac(b),frac(a+b)
    a0,a1=gamma_log(aa);b0,b1=gamma_log(bb);s0,s1=gamma_log(ss)
    lx0,lx1=log_pos(q);ly0,ly1=log_pos(1-q)
    # Source exp sign is handled separately; these are real evaluations of
    # the *already rounded* source operands, not native instruction error.
    lower=pa*lx0+pb*ly0+s0-a1-b1
    upper=pa*lx1+pb*ly1+s1-a0-b0
    if lower>=upper:raise Refusal('invalid controlled log-beta interval')
    return (lower,upper),{
        'source_native_shapes_hex':[a.hex(),b.hex(),(a+b).hex()],
        'source_native_coefficients_hex':[(a-1.).hex(),(b-1.).hex()],
        'ideal_unrounded_shape_sum_minus_native_sum_exact':str((aa+bb)-ss),
        'source_native_x_hex':x.hex()}

def source_check(root:Path,case:str):
    root=Path(root)
    if case not in CASES:raise Refusal('not a frozen C06/C08 case')
    pinned={}
    for p,want in SOURCE_PINS.items():
        f=root/p
        if not f.is_file() or f.is_symlink():raise Refusal('missing original source owner')
        got=sha256(f.read_bytes()).hexdigest()
        if want is not None and got!=want:raise Refusal('original source owner mutated')
        pinned[p]=got
    model,_,epochs=source_inputs(root,case)
    if len(epochs)!=2 or tuple(model.group.persistence)!=(9.,8.):raise Refusal('altered original Beta-Markov law')
    return model,pinned

def controlled_case(root,case):
    model,pinned=source_check(Path(root),case)
    rows=[]
    from ffbbp.continuous_influence import _beta_logpdf
    for (u0,u1) in WEIGHT_PAIRS:
        old=(0,1,((0,0,(u0,u1)),),((0,),))
        shapes=model.group.influence_shapes(old,0)
        for (v0,v1) in CHILD_PAIRS:
            axes=[];log_l=F(0);log_h=F(0)
            for axis,(v,(a,b)) in enumerate(zip((v0,v1),shapes)):
                interval,metadata=_log_beta_binary64_operands(v,a,b)
                native=_beta_logpdf(v,a,b)
                err=max(abs(frac(native)-interval[0]),abs(frac(native)-interval[1]))
                parentq=F.from_float((u0,u1)[axis])
                alpha,beta=model.group.beta_initial[axis];kappa=model.group.persistence[axis]
                desired_a=F.from_float(alpha)+F.from_float(kappa)*parentq
                desired_b=F.from_float(beta)+F.from_float(kappa)*(1-parentq)
                metadata['source_native_a_minus_unrounded_formula_exact']=str(F.from_float(a)-desired_a)
                metadata['source_native_b_minus_unrounded_formula_exact']=str(F.from_float(b)-desired_b)
                axes.append({'axis':axis,'input_parent_hex':(u0,u1)[axis].hex(),
                     'source_native_logpdf_hex':native.hex(),
                     'source_math_log_interval':[str(z) for z in interval],
                     'source_native_math_absolute_error_upper':str(err),**metadata})
                log_l+=interval[0];log_h+=interval[1]
            log_l,log_h=ordered_pair(log_l,log_h)
            # Positive exponent real law controlled by mathematical rational Taylor.
            d0=exp_interval(log_l);d1=exp_interval(log_h)
            dens=d0[0],d1[1]
            lower_upper=binary64_outward_bounds(*dens)
            native_joint=model.group.influence_transition_logpdf(old,0,(v0,v1))
            native_density=exp(native_joint)
            err=max(abs(frac(native_density)-dens[0]),abs(frac(native_density)-dens[1]))
            if dens[0]<=0:raise Refusal('nonpositive controlled density lower bound')
            rows.append({'old_weights_hex':[u0.hex(),u1.hex()],
              'child_weights_hex':[v0.hex(),v1.hex()],
              'native_joint_logpdf_hex':native_joint.hex(),
              'native_joint_density_hex':native_density.hex(),
              'axes':axes,'controlled_joint_log_interval':[str(log_l),str(log_h)],
              'controlled_joint_density_interval':[str(z) for z in dens],
              'controlled_directed_binary64_density_bounds_hex':lower_upper,
              'native_joint_density_absolute_error_upper':str(err),
              'native_rounding_global_qualified':False})
    return {'schema':SCHEMA,'claim':CLAIM,'classification':'PRIVATE',
      'case':case,'frozen_source_hashes':pinned,
      'controlled_evaluation_specification':'EXACT_REAL_RATIONAL_INTERVAL_FOR_NATIVE_BINARY64_OPERANDS_WITH_DIRECTED_BINARY64_OUTPUT_BOUNDS',
      'source_pointwise_survivor_samples':len(rows),'rows':rows,
      'source_conditional_Wfree_count_TV_unchanged':TV[case],
      'fixed_original_source_law':True,
      'controlled_replacement_math_intervals':True,
      'uniform_original_python_libm_rounding_certified':False,
      'integrated_observed_history_rounding_certified':False,
      'original_history_error_budget_improved':False,
      'all_B001_B068_fully_accepted':False,
      'real_source_or_operational_authority':False}

def write(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes((json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
