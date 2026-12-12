"""FFBBP private source-scoped native exponential RATE audit.

Proof target: ALL actual q2 W coordinates reachable at epochs 0/1 in the
frozen C06/C08 B017 source, and the rate = base * exp(gain * response)
primitive in GaussianGroupBridgeModel.target_rates, *interpreting original
source-issued W and coefficients as exact dyadics*. NO quantile/lngamma/
Gaussian/Gibbs/Janossy/softmax/whole-filter accuracy is inferred.
"""
from __future__ import annotations
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from itertools import product
import math, json
from .common import Refusal, digest
from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, CASE_SHAS, PROTOCOL_SHA
from .e7_e3g_population_quadrature import transition_row, beta_quantiles

SCHEMA='FFBBP_B017_NATIVE_RATE_EXP_FINITE_Q2_V1'
SOURCE_SHA={
 'ffbbp/gaussian_group_bridge.py':'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed',
 'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
 'ffbbp/e7_e3g_population_quadrature.py':'39ccdb374bf9c4fbbd8168ecdcb11b80dc09e851f0b84a60bdfe294b78c6c61e',
 'ffbbp/b017_build3_source_bounds.py':'3a2985f8713edb2c35b45a019cc0192cb0ee3eca47b9f9cccb15560965a4858e',
 'ffbbp/variable_group.py':'b003008853b53dd39849732debdd823a9558d09a53f855ed2a0e93d88d5ef46c',
 'ffbbp/interacting_group.py':'7bed1b8f14691b26a703143fb548aa2c08b7228d8f6cf4b3c3de54955819c91a',
 'ffbbp/finite_extent_reference.py':'6f45516d00ced5ef90f7563eb9b61db83ef66d92578f4904d633bb61d7439fb2',
 'ffbbp/e7_e3g_selected_gaussian.py':'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601',
 'ffbbp/common.py':'743bb3c251324041042b3d057fade5d1685fd98066322a988e3b8401829fda84',
 'ffbbp/multisensor_group.py':'93579d844f5e0f7ccc250ea33c1fb31db1cf3a0b1e8e6592c9880a93af47fa31',
 'ffbbp/gaussian_multisensor_reference.py':'43fffbe6b7f5a39b70881143add4455ab8f5c5d65ec5ebba7fc8b2febfa9f0ae',
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':PROTOCOL_SHA,
}

# All rounding here is on rational endpoints, never a floating-point enclosure.
GRID=10**48
REMAINDER_TARGET=Q(1,10**65)

def exact(x):
    if type(x) not in (int,float) or not math.isfinite(float(x)):
        raise Refusal('nonfinite source dyadic operand')
    return Q.from_float(float(x))

def down(q:Q,scale=GRID)->Q:return Q((q.numerator*scale)//q.denominator,scale)
def up(q:Q,scale=GRID)->Q:return -down(-q,scale)

def rational_exp(x:Q):
    """Proof via rational Taylor series and positive geometric majorant.

    For t=abs(x), S_N <= exp(t) <= S_N+T_(N+1)/(1-t/(N+2)),
    valid if t/(N+2)<1. For x<0, reciprocals reverse endpoints.
    """
    if not isinstance(x,Q) or abs(x)>Q(3):raise Refusal('unsupported rate exponential argument domain')
    if x==0:return (Q(1),Q(1))
    t=abs(x);term=Q(1);s=Q(1)
    for n in range(1,240):
        term=term*t/n
        s+=term
        nxt=term*t/(n+1)
        q=t/(n+2)
        if q<1:
            tail=nxt/(1-q)
            if tail<REMAINDER_TARGET:
                low,high=s,s+tail
                if x<0:low,high=1/high,1/low
                return down(low),up(high)
    raise Refusal('certified Taylor remainder not attained')

def preflight(root:Path):
    root=Path(root)
    for path,want in SOURCE_SHA.items():
        p=root/path
        if not p.is_file() or sha256(p.read_bytes()).hexdigest()!=want:
            raise Refusal('original frozen source drift '+path)
    p=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    _,m06,pr06,ep06=admitted_case(p,'C06_B1_unavailable_unscheduled')
    _,m08,pr08,ep08=admitted_case(p,'C08_B1_shift_minus025')
    if m06.model_digest!=MODEL or m08.model_digest!=MODEL or digest(pr06.to_dict())!=PROFILE or digest(pr08.to_dict())!=PROFILE:
        raise Refusal('common source model/profile identity mismatch')
    if m06.to_dict()!=m08.to_dict():raise Refusal('case source model drift')
    return m06

def w_closure(model):
    """Prove finite q2 support by constructing every first world and every
    conditional survivor Beta product. Newborns at either epoch use identical
    initial quantile source law; survivors depend only on their previous W.
    """
    first=transition_row(model,None,2)
    if len(first)!=1058:raise Refusal('first-world support count drift')
    initial={tuple(ent[2]) for state,p in first for ent in state[0][2]}
    birth={tuple(w) for w,p in beta_quantiles(model,None,0,2)}
    if initial!=birth or len(birth)!=4:raise Refusal('initial W universe incorrect')
    survivor=set();used_shapes=set()
    for state,p in first:
        for identifier,site,w in state[0][2]:
            for v,wt in beta_quantiles(model,state,identifier,2):survivor.add(tuple(v))
            used_shapes.add(tuple(tuple(z) for z in model.group.influence_shapes(state[0],identifier)))
    if len(survivor)!=16 or len(initial|survivor)!=20:
        raise Refusal('frozen two-epoch conditional Beta support changed')
    if any(not 0<v<1 for row in initial|survivor for v in row):raise Refusal('W out of support')
    return first,birth,survivor,used_shapes

def produce(root):
    root=Path(root);model=preflight(root)
    first,birth,survivor,shapes=w_closure(model)
    nsite=model.group.base.site_count
    if nsite!=2 or model.observation.E!=2 or len(model.group.base.field_values)!=2 or set(model.observation.sensors)!={'A','B'}:
        raise Refusal('original extent/site/field/sensor support changed')
    rows=[];max_arg=Q(0);max_exp_error=Q(0);max_rate_error=Q(0);max_rate_relative=Q(0)
    nzero=0
    for w,field,site,extent,sensor in product(sorted(birth|survivor),range(2),range(2),range(2),('A','B')):
        core=(field,1,((0,site,w),),((0,),))
        world=(core,((0,extent),))
        _,z,issued=model.target_rates(world,sensor)[0]
        assert z==site*2+extent
        base=float(model.observation.sensors[sensor]['rates'][z])
        resp=Q(0)
        for a,b in zip(model.group.base.field_values[field],w):resp+=exact(a)*exact(b)
        xstar=exact(model.field_return_gain)*resp
        if abs(xstar)>max_arg:max_arg=abs(xstar)
        argument_native=model.field_return_gain*model.group.response(field,w)
        if base:
            expnative=math.exp(argument_native)
            if issued.hex()!=(base*expnative).hex():raise Refusal('source rate native execution changed')
            e_lo,e_hi=rational_exp(xstar)
            v_lo,v_hi=exact(base)*e_lo,exact(base)*e_hi
            err=max(abs(exact(issued)-v_lo),abs(exact(issued)-v_hi))
            ex_same=rational_exp(exact(argument_native))
            exp_err=max(abs(exact(expnative)-v) for v in ex_same)
            max_exp_error=max(max_exp_error,exp_err)
            max_rate_error=max(max_rate_error,err)
            max_rate_relative=max(max_rate_relative,err/v_lo)
            native_exp_hex=expnative.hex()
        else:
            nzero+=1
            if issued!=0:raise Refusal('structural zero source return changed')
            e_lo=e_hi=Q(1);v_lo=v_hi=Q(0);err=Q(0);exp_err=Q(0)
            native_exp_hex=None
        rows.append({
          'w_hex':[v.hex() for v in w], 'epoch_support':'T0_BIRTH_OR_T1_SURVIVE_OR_LATE_BIRTH',
          'field':field,'site':site,'extent':extent,'sensor':sensor,
          'source_base_rate_hex':base.hex(),
          'source_issued_exponent_arg_hex':argument_native.hex(),
          'source_issued_exp_hex':native_exp_hex,
          'source_issued_target_rate_hex':issued.hex(),
          'exact_real_exponent_argument':str(xstar),
          'exact_real_return_rate_lower':str(v_lo),
          'exact_real_return_rate_upper':str(v_hi),
          'source_rate_absolute_error_upper':str(err),
          'source_math_exp_at_issued_argument_absolute_error_upper':str(exp_err),
        })
    if len(rows)!=320:raise Refusal('expected complete field/weights/site/extent/sensor cross product')
    return {
     'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
     'result':'SOURCE_CONDITIONAL_RATE_EXP_CERTIFIED_FINITE_Q2_NODES_ONLY',
     'source_digests':SOURCE_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
     'observation_sha256':CASE_SHAS,
     'finite_q2_first_world_count':len(first),
     'distinct_q2_initial_weight_pairs':len(birth),
     'distinct_q2_survivor_weight_pairs':len(survivor),
     'distinct_q2_combined_weight_pairs':len(birth|survivor),
     'distinct_source_conditional_survivor_beta_shape_pairs':len(shapes),
     'field_site_extent_sensor_w_crossproduct_count':len(rows),
     'structurally_zero_rate_paths':nzero,
     'max_exact_real_exponent_argument_abs':str(max_arg),
     'max_source_math_exp_same_issued_argument_abs_error_upper':str(max_exp_error),
     'max_complete_gaussian_field_rate_abs_error_upper':str(max_rate_error),
     'max_complete_gaussian_field_rate_relative_error_upper':str(max_rate_relative),
     'base_measure':'FINITE_Q2_SOURCE_ISSUED_BINARY64_W_NODES_EXACT_DYADIC_REAL_FUNCTION_REFERENCE',
     'unqualified':['BETAINCINV_NODE_INPUT_ERROR','LGAMMA_LOG1P_BETA_DENSITY','GIBBS_SPATIAL_LOG_EXP_SOFTMAX','GAUSSIAN_MARK_DENSITY','SHARED_NUISANCE_JANOSSY','ALL_PATH_FLOAT_REDUCTIONS_FROM_OTHER_CONDITIONALS','CONTINUOUS_BETA_POSTERIOR','REAL_WORLD_SCIENCE_OR_ACTION'],
     'original_d4_runtime_unchanged':True,
     'full_original_native_runtime_error_certified':False,
     'terminal_count_tv_phase14_unmodified':True,
     'rows':rows,
    }

def serialize(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
