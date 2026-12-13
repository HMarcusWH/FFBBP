"""Independent reviewer for frozen q2 Gaussian return-rate exponent audit.

Does NOT import the new producer. Reconstructs original source W/support and native
call results; uses a distinct fixed-N exact-rational Taylor/reciprocal enclosure,
with an additional 256-bit directed-rounding MPFR cross-check. MPFR arithmetic
is exact on the verified finite dyadic exponent operands (<256 significant bits).
"""
from __future__ import annotations
import ctypes, json, math, sys
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from itertools import product

from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.e7_e3g_population_quadrature import transition_row,beta_quantiles
from ffbbp.common import Refusal

EXPECTED={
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
 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json':'fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0',
}

def fr(x):return F.from_float(float(x))

def exp_independent(x):
    """Independent fixed degree N=84 enclosure, no decimal-grid rounding."""
    if not isinstance(x,F) or abs(x)>F(3):raise Refusal('review exponent domain')
    if x==0:return (F(1),F(1))
    t=abs(x);s=F(0)
    for k in range(85):s+=t**k/math.factorial(k)
    nextterm=t**85/math.factorial(85)
    q=t/F(86)
    if q>=1:raise Refusal('independent majorant invalid')
    high=s+nextterm/(1-q)
    return (s,high) if x>0 else (1/high,1/s)

class MP:
    class _T(ctypes.Structure):
        _fields_=[('prec',ctypes.c_long),('sign',ctypes.c_int),('exp',ctypes.c_long),('limb',ctypes.POINTER(ctypes.c_ulong))]
    def __init__(self):
        self.lib=ctypes.CDLL('libmpfr.so.6')
        p=ctypes.POINTER(self._T)
        l=self.lib
        l.mpfr_init2.argtypes=[p,ctypes.c_long]
        l.mpfr_set_d.argtypes=[p,ctypes.c_double,ctypes.c_int]
        l.mpfr_mul.argtypes=[p,p,p,ctypes.c_int]
        l.mpfr_add.argtypes=[p,p,p,ctypes.c_int]
        l.mpfr_exp.argtypes=[p,p,ctypes.c_int]
        l.mpfr_get_d.argtypes=[p,ctypes.c_int];l.mpfr_get_d.restype=ctypes.c_double
        l.mpfr_get_version.restype=ctypes.c_char_p
        l.mpfr_clear.argtypes=[p]
        self.version=l.mpfr_get_version().decode('ascii')
    def validate_exp(self,c0,c1,w0,w1,gain,x_exact):
        vals=[self._T() for _ in range(11)]
        l=self.lib
        for v in vals:l.mpfr_init2(ctypes.byref(v),256)
        try:
            def ptr(i):return ctypes.byref(vals[i])
            for idx,val in enumerate((c0,c1,w0,w1,gain)):l.mpfr_set_d(ptr(idx),val,0)
            l.mpfr_mul(ptr(5),ptr(0),ptr(2),0)
            l.mpfr_mul(ptr(6),ptr(1),ptr(3),0)
            l.mpfr_add(ptr(7),ptr(5),ptr(6),0)
            l.mpfr_mul(ptr(8),ptr(7),ptr(4),0)
            # Since exact x is dyadic and its numerator has fewer than 256
            # bits, each of the above finite products/sum is representable.
            if x_exact.numerator.bit_length()>=240:
                raise Refusal('MPFR precision insufficient to guarantee exact argument')
            l.mpfr_exp(ptr(9),ptr(8),3) # RNDD
            l.mpfr_exp(ptr(10),ptr(8),2) # RNDU
            a=fr(l.mpfr_get_d(ptr(9),3));b=fr(l.mpfr_get_d(ptr(10),2))
            if a<=0 or a>b:raise Refusal('invalid directed MPFR exp enclosure')
            return a,b
        finally:
            for v in vals:l.mpfr_clear(ctypes.byref(v))

def check(root,certificate):
    root=Path(root);p=Path(certificate)
    for path,want in EXPECTED.items():
        item=root/path
        if not item.is_file() or sha256(item.read_bytes()).hexdigest()!=want:raise Refusal('pinned source hash mismatch '+path)
    raw=p.read_bytes()
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:raise Refusal('duplicate certificate JSON key')
            obj[k]=v
        return obj
    try:doc=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(Refusal('NaN')))
    except (UnicodeDecodeError,json.JSONDecodeError) as e:raise Refusal('bad evidence JSON') from e
    if raw!=(json.dumps(doc,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii'):
        raise Refusal('noncanonical certificate JSON')
    if doc.get('schema')!='FFBBP_B017_NATIVE_RATE_EXP_FINITE_Q2_V1' or doc.get('source_digests')!=EXPECTED:
        raise Refusal('schema or source signature mismatch')
    if doc.get('observation_sha256')!={'C06_B1_unavailable_unscheduled':'af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a','C08_B1_shift_minus025':'52d5c8cc30555ab3a5e1be41addf0a923c848a7f224f1b5eec2045b65ca35161'} or doc.get('field_site_extent_sensor_w_crossproduct_count')!=320 or doc.get('finite_q2_first_world_count')!=1058 or doc.get('distinct_q2_combined_weight_pairs')!=20:
        raise Refusal('frozen source case/finite coverage declaration mismatch')
    if doc.get('unqualified')!=['BETAINCINV_NODE_INPUT_ERROR','LGAMMA_LOG1P_BETA_DENSITY','GIBBS_SPATIAL_LOG_EXP_SOFTMAX','GAUSSIAN_MARK_DENSITY','SHARED_NUISANCE_JANOSSY','ALL_PATH_FLOAT_REDUCTIONS_FROM_OTHER_CONDITIONALS','CONTINUOUS_BETA_POSTERIOR','REAL_WORLD_SCIENCE_OR_ACTION']:
        raise Refusal('mandatory residual numerical obligations suppressed')
    if doc.get('claim')!='SOFT_ONLY' or doc.get('full_original_native_runtime_error_certified') is not False or doc.get('terminal_count_tv_phase14_unmodified') is not True:
        raise Refusal('unsupported claim promotion')
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    model06=admitted_case(protocol,'C06_B1_unavailable_unscheduled')[1]
    model08=admitted_case(protocol,'C08_B1_shift_minus025')[1]
    if model06.to_dict()!=model08.to_dict():raise Refusal('C06/C08 model not shared')
    model=model06
    first=transition_row(model,None,2)
    initial={tuple(ent[2]) for old,p in first for ent in old[0][2]}
    child={tuple(v) for old,p in first for ident,site,w in old[0][2] for v,wt in beta_quantiles(model,old,ident,2)}
    if not (len(first)==1058 and len(initial)==4 and len(child)==16 and len(initial|child)==20):
        raise Refusal('q2 closure not independently reproduced')
    rows=doc.get('rows')
    if not isinstance(rows,list) or len(rows)!=320:raise Refusal('full rate grid is missing')
    mp=MP();max_rate=F(0);max_exp=F(0);max_relative=F(0);max_arg=F(0);zero=0
    seen=set();mp_checks=0
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'w_hex','epoch_support','field','site','extent','sensor','source_base_rate_hex','source_issued_exponent_arg_hex','source_issued_exp_hex','source_issued_target_rate_hex','exact_real_exponent_argument','exact_real_return_rate_lower','exact_real_return_rate_upper','source_rate_absolute_error_upper','source_math_exp_at_issued_argument_absolute_error_upper'}:
            raise Refusal('row missing or extra fields')
        w=tuple(float.fromhex(x) for x in r['w_hex'])
        f,s,e,sen=r['field'],r['site'],r['extent'],r['sensor']
        if type(f)!=int or type(s)!=int or type(e)!=int or f not in (0,1) or s not in (0,1) or e not in (0,1) or sen not in ('A','B') or w not in initial|child:
            raise Refusal('unexpected rate combination')
        key=(w,f,s,e,sen)
        if key in seen:raise Refusal('duplicated source rate combination')
        seen.add(key)
        if r['epoch_support']!='T0_BIRTH_OR_T1_SURVIVE_OR_LATE_BIRTH':raise Refusal('proven q2 support mislabelled')
        base=float(model.observation.sensors[sen]['rates'][2*s+e])
        if r['source_base_rate_hex']!=base.hex():raise Refusal('source base rate changed')
        target=model.target_rates(((f,1,((0,s,w),),((0,),)),((0,e),)),sen)[0][2]
        issued=float.fromhex(r['source_issued_target_rate_hex'])
        if issued.hex()!=target.hex():raise Refusal('native rate and submitted evidence differ')
        exact_x=fr(model.field_return_gain)*sum((fr(a)*fr(b) for a,b in zip(model.group.base.field_values[f],w)),F(0))
        if r['exact_real_exponent_argument']!=str(exact_x):raise Refusal('exact response or multiplication argument wrong')
        if abs(exact_x)>max_arg:max_arg=abs(exact_x)
        arg=model.field_return_gain*model.group.response(f,w)
        if r['source_issued_exponent_arg_hex']!=arg.hex():raise Refusal('issued exp argument mismatch')
        if base:
            expn=math.exp(arg)
            if r['source_issued_exp_hex']!=expn.hex():raise Refusal('issued exp result mismatch')
            independent=exp_independent(exact_x)
            mlo,mhi=mp.validate_exp(*model.group.base.field_values[f],*w,model.field_return_gain,exact_x)
            if independent[1]<mlo or mhi<independent[0]:raise Refusal('independent Taylor and MPFR disagree')
            a,b=F(r['exact_real_return_rate_lower']),F(r['exact_real_return_rate_upper'])
            if not (0<a<=fr(base)*independent[0]<=fr(base)*independent[1]<=b):
                raise Refusal('claimed rational enclosure is too narrow')
            if not (fr(base)*mlo<=b and a<=fr(base)*mhi):
                raise Refusal('MPFR and rate interval have no intersection')
            error=max(abs(fr(issued)-a),abs(fr(issued)-b))
            if F(r['source_rate_absolute_error_upper'])!=error:raise Refusal('native rate error arithmetic mismatch')
            rel=error/a
            max_rate=max(max_rate,error);max_relative=max(max_relative,rel)
            li,ui=exp_independent(fr(arg))
            nativeerr=max(abs(fr(expn)-li),abs(fr(expn)-ui))
            bound=F(r['source_math_exp_at_issued_argument_absolute_error_upper'])
            if nativeerr>bound:raise Refusal('exp argument-native error not enclosed')
            max_exp=max(max_exp,bound)
            mp_checks+=1
        else:
            zero+=1
            if r['source_issued_exp_hex'] is not None or target!=0 or any(F(r[z])!=0 for z in ('exact_real_return_rate_lower','exact_real_return_rate_upper','source_rate_absolute_error_upper','source_math_exp_at_issued_argument_absolute_error_upper')):
                raise Refusal('structural zero interpretation incorrect')
    if len(seen)!=320 or zero!=doc.get('structurally_zero_rate_paths'):raise Refusal('incomplete or duplicated universe')
    if (str(max_rate)!=doc.get('max_complete_gaussian_field_rate_abs_error_upper')
        or str(max_exp)!=doc.get('max_source_math_exp_same_issued_argument_abs_error_upper')
        or str(max_relative)!=doc.get('max_complete_gaussian_field_rate_relative_error_upper')
        or str(max_arg)!=doc.get('max_exact_real_exponent_argument_abs')):
        raise Refusal('summary bound not independently matched')
    return {'schema':'FFBBP_B017_NATIVE_RATE_EXP15_INDEPENDENT_REVIEW_V1','result':'PASS_SCOPED_ONLY',
     'source_referenced_issued_W_nodes':20,'q2_first_worlds':1058,'all_rate_rows_verified':320,
     'directed_MPFR_exp_crosschecks':mp_checks,'MPFR_version':mp.version,
     'max_rate_absolute_error_upper':str(max_rate),
     'max_rate_relative_error_upper':str(max_relative),
     'numerical_certification_applies_only_to':'G_GAUSSIAN_TARGET_RETURN_RATE_EXP_PRIMITIVE_ON_FROZEN_FINITE_Q2_INPUTS',
     'full_native_error_certified':False,'claim':'SOFT_ONLY'}

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: ... SOURCE_ROOT CERTIFICATE')
    result=check(sys.argv[1],sys.argv[2]);print(json.dumps(result,sort_keys=True,separators=(',',':')))
