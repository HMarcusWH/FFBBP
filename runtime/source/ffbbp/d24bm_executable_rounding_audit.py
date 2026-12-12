"""D24BM PRIVATE/SOFT_ONLY: a posteriori original-source binary64 output discrepancy.

For 32 *fixed* D24BJ survivor paths, compare the exact dyadic native
binary64 return value with original-source exact-real rational interval
certificates.  This bounds the TOTAL pointwise discrepancy (including W0=1/3
input quantization); it is NOT an IEEE/libm instruction-level proof, and
neither changes nor integrates original ten-history C06/C08 probabilities.
Separate dyadic-input math.exp probes exercise the original source argument
values.  No claim about general libm correct rounding is made.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json, math, platform, sys, statistics

from ffbbp.d24bj_survivor_origin_audit import source_inputs,W0,W1,Refusal
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.b017_build3d_binary64_witness import exp_interval

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PINS={
'C06_B1_unavailable_unscheduled':{
 'bj_cert':'12f56d86540e8d90d4390eac7de6e6e8827c263eed4cfc892d68b229b29d61d2',
 'bj_review':'e7c56936b27ff98a80863ace4adf1a14e8c10bf45d68e7156f735bc6562e1172',
 'bl_cert':'7fc67a1ed7153fae64844fdf0980aa4c0ba86af09b10a07f09d479cfca7d1ca5',
 'bound':'0.14345701279049708'},
'C08_B1_shift_minus025':{
 'bj_cert':'5cbcb37fa82b6ebc35c68e16c2e75df3d697ac9606c75347464672e6c82e70a8',
 'bj_review':'ba6cb4a1f33b05e5332f20d5e75eff1753e41d59802173f21819cf1ce1ee5f10',
 'bl_cert':'bef276faec294ada1d497d752b789c9a9648e7941972afcbd5ea2297636553d8',
 'bound':'0.3066314220511233'} }
SCHEMA='FFBBP_D24BM_APOSTERIORI_BINARY64_V1'
CLAIM='PRIVATE_SOFT_ONLY_LOCAL_COMBINED_DISCREPANCY_NO_GLOBAL_ROUNDING_CERTIFICATE'

def source_evidence(root:Path,case:str):
    if case not in CASES: raise Refusal('case not admitted')
    data=[]; cfg=PINS[case]
    for suffix,path in (
        ('bj_cert',root/f'evidence/d24bj_survivor_origin/{case}.D24BJ_CERT.json'),
        ('bj_review',root/f'evidence/d24bj_survivor_origin/{case}.INDEPENDENT_REVIEW.json'),
        ('bl_cert',root/f'evidence/d24bl_full_history/{case}.D24BL_CERT.json')):
        if not path.is_file() or path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=cfg[suffix]:
            raise Refusal('unfrozen ancestor source/certificate')
        data.append(json.loads(path.read_bytes()))
    prod,review,history=data
    if prod['case']!=case or review['case']!=case or history.get('case_id')!=case:
        raise Refusal('mismatched original case')
    if (prod['full_source_float_rounding_certified'] is not False or
        review['source_floating_arithmetic_certified'] is not False or
        history['original_binary64_instruction_rounding_proved'] is not False):
        raise Refusal('ancestor falsely claims rounding proof')
    if len(prod['survivor_point_paths'])!=16 or len(review['survivor_paths'])!=16:
        raise Refusal('incomplete source paths')
    return prod,review,history

def frac(v):
    if type(v) is bool:raise Refusal('boolean not numeric')
    if isinstance(v,Q):return v
    if type(v) is int:return Q(v)
    if type(v) is float and math.isfinite(v):return Q.from_float(v)
    if type(v) is str:return Q(v)
    raise Refusal('malformed rational/float')

def interval_error(native:float,lo:Q,hi:Q):
    if type(native) is not float or not math.isfinite(native) or not 0<lo<=hi:
        raise Refusal('positive finite point density and valid interval required')
    q=Q.from_float(native)
    lower=lo-q if q<lo else q-hi if q>hi else Q(0)
    upper=max(abs(q-lo),abs(q-hi))
    assert 0<=lower<=upper
    return lower,upper,upper/lo

def native_path(model,pr,epochs,f0,f1,site0,site1):
    old=((f0,1,((0,site0,tuple(map(float,W0))),),((0,),)),((0,0),))
    new=((f1,1,((0,site1,tuple(map(float,W1))),),((0,),)),((0,1),))
    components=(
       model.transition_density(None,old,'STAY'),
       selected_epoch_likelihood(model,old,epochs[0],pr,'A'),
       model.transition_density(old,new,'STAY'),
       selected_epoch_likelihood(model,new,epochs[1],pr,'A'))
    result=components[0]*components[1]*components[2]*components[3]
    if not all(type(v) is float and math.isfinite(v) and v>0 for v in (*components,result)):
        raise Refusal('original source output invalid')
    return result,components

def exp_args(model):
    # Original-source native math.exp call inputs on fixed W / source sites.
    b=model.group.base
    inp=[('population_gamma',float(b.population_coupling))]
    for field,w,t in product((0,1),(tuple(map(float,W0)),tuple(map(float,W1))),('spatial','target')):
        response=model.group.response(field,w)
        if t=='target':
            inp.append((f'target_{field}_{w}',model.field_return_gain*response))
        else:
            for old_site in (None,0,1):
                if old_site is None and w!=tuple(map(float,W0)):continue
                if old_site is not None and w!=tuple(map(float,W1)):continue
                prev=None if old_site is None else (0,1,((0,old_site,tuple(map(float,W0))),),((0,),))
                vals=[model.group.spatial_log_score(prev,(0,),(s,),((0,),),field,(w,)) for s in range(2)]
                top=max(vals)
                for s,val in enumerate(vals):
                    inp.append((f'spatial_{field}_{old_site}_{w}_{s}',val-top))
    # Deduplicate identical numeric arguments while keeping provenance labels.
    found={}
    for label,x in inp:
        if type(x) is not float or not math.isfinite(x) or abs(x)>20:raise Refusal('exponent outside pinned support')
        found.setdefault(x.hex(),(x,[]))[1].append(label)
    return [(x,labels) for x,labels in found.values()]

def audit(root:Path,case:str):
    root=Path(root);prod,ref,history=source_evidence(root,case)
    model,pr,epochs=source_inputs(root,case)
    rr={(r['f0'],r['f1'],r['site0'],r['site1']):r for r in ref['survivor_paths']}
    pp={(r['f0'],r['f1'],r['site0'],r['site1']):r for r in prod['survivor_point_paths']}
    paths=[];maxrel=Q(0)
    for f0,f1,s0,s1 in product((0,1),repeat=4):
        key=(f0,f1,s0,s1);a=pp[key];b=rr[key]
        lo,hi=map(frac,a['positive_survivor_density'])
        independently_lo=frac(b['independent_lower']);independently_hi=frac(b['independent_upper'])
        if not 0<lo<=independently_lo<=independently_hi<=hi:raise Refusal('inherited independent math not contained')
        native,parts=native_path(model,pr,epochs,*key)
        if native.hex()!=float(a['native_float_check_nonrigorous']).hex():raise Refusal('source executable native output drift')
        lower,upper,relative=interval_error(native,lo,hi)
        independently_lower,independently_upper,_=interval_error(native,independently_lo,independently_hi)
        if independently_upper>upper:raise Refusal('independent error exceeds producer error bound')
        maxrel=max(maxrel,relative)
        paths.append({'f0':f0,'f1':f1,'site0':s0,'site1':s1,
              'native_float_hex':native.hex(),'native_four_factor_hex':[x.hex() for x in parts],
              'real_lower_exact':str(lo),'real_upper_exact':str(hi),
              'original_source_binary64_minus_exact_target_abs_min':str(lower),
              'original_source_binary64_minus_exact_target_abs_max':str(upper),
              'independent_reference_abs_max':str(independently_upper),
              'relative_abs_max_exact':str(relative)})
    probes=[]
    for x,labels in exp_args(model):
        lo,hi=exp_interval(frac(x));val=math.exp(x)
        low,up,relative=interval_error(float(val),lo,hi)
        probes.append({'argument_hex':x.hex(),'native_exp_hex':val.hex(),
                      'source_roles':labels,'exact_real_exp_lower':str(lo),'exact_real_exp_upper':str(hi),
                      'absolute_error_upper':str(up),'relative_error_upper':str(relative),
                      'error_upper_ulps':str(up/frac(math.ulp(val)))})
    parent_quant_error=frac(float(W0[0]))-W0[0]
    if parent_quant_error!=Q(-1,54043195528445952):raise Refusal('native parent weight conversion drift')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':CLAIM,'case':case,
      'prior_D24BL_Wfree_count_TV_bound_unchanged':PINS[case]['bound'],
      'source_provenance_sha256':{k:PINS[case][k] for k in ('bj_cert','bj_review','bl_cert')},
      'native_parent_weight_axis0_binary64_hex':float(W0[0]).hex(),
      'input_binary64_minus_target_one_third_exact':str(parent_quant_error),
      'local_original_survivor_paths':paths,'local_math_exp_probes':probes,
      'paths_count':len(paths),'exp_probes_count':len(probes),
      'max_combined_relative_discrepancy_upper_exact':str(maxrel),
      'pointwise_a_posteriori_error_not_uniform_libm_or_SciPy_rounding_proof':True,
      'full_executable_instruction_DAG_certified':False,
      'full_survivor_or_multi_origin_complete_history_error_transport_certified':False,
      'new_Wfree_count_TV_certificate':False,
      'full_original_dev50_regression_rerun':False,
      'original_B001_B068_new_full_acceptances':0,
      'real_source_authority_or_operational_claim':False}

if __name__=='__main__':
    import argparse
    q=argparse.ArgumentParser();q.add_argument('--source',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    args=q.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        d=audit(args.source,case)
        path=args.output/f'{case}.D24BM_CERT.json'
        path.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
        print(case,'paths',d['paths_count'],'exp',d['exp_probes_count'],'max_relative',float(frac(d['max_combined_relative_discrepancy_upper_exact'])))
