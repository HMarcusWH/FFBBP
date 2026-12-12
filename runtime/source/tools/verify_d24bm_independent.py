"""Independent D24BM reviewer: exact-Fraction float output audit.

Does not import D24BM producer. Recomputes native fixed paths and checks against
frozen D24BJ 192-bit *independent* source-mathematical intervals. Independently
recomputes exponent enclosures with D24BH's rational positive-Taylor/reciprocal
scheme, different from producer's Build3D direct 10^32-grid Taylor evaluator.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import math,json

from ffbbp.d24bj_survivor_origin_audit import source_inputs,W0,W1,Refusal
from ffbbp.d24bh_zero_birth_factor_audit import exp_positive,exp_neg
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
PREV_SHAS={
'C06_B1_unavailable_unscheduled':('12f56d86540e8d90d4390eac7de6e6e8827c263eed4cfc892d68b229b29d61d2','e7c56936b27ff98a80863ace4adf1a14e8c10bf45d68e7156f735bc6562e1172','7fc67a1ed7153fae64844fdf0980aa4c0ba86af09b10a07f09d479cfca7d1ca5','0.14345701279049708'),
'C08_B1_shift_minus025':('5cbcb37fa82b6ebc35c68e16c2e75df3d697ac9606c75347464672e6c82e70a8','ba6cb4a1f33b05e5332f20d5e75eff1753e41d59802173f21819cf1ce1ee5f10','bef276faec294ada1d497d752b789c9a9648e7941972afcbd5ea2297636553d8','0.3066314220511233') }


def q(s):return F(s)

def _ancestry(root,case):
    shas=PREV_SHAS[case]
    paths=(root/f'evidence/d24bj_survivor_origin/{case}.D24BJ_CERT.json',
       root/f'evidence/d24bj_survivor_origin/{case}.INDEPENDENT_REVIEW.json',
       root/f'evidence/d24bl_full_history/{case}.D24BL_CERT.json')
    for p,h in zip(paths,shas):
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=h:
            raise Refusal('independent inherited certificate identity changed')
    a,b,c=[json.loads(p.read_bytes()) for p in paths]
    if not (a['case']==b['case']==c['case_id']==case):raise Refusal('independent case mismatch')
    return a,b,c


def _native_recompute(model,pr,ep,f0,f1,s0,s1):
    oldcore=(f0,1,((0,s0,tuple(float(x) for x in W0)),),((0,),))
    newcore=(f1,1,((0,s1,tuple(float(x) for x in W1)),),((0,),))
    a=(oldcore,((0,0),));b=(newcore,((0,1),))
    x=model.transition_density(None,a,'STAY')
    y=selected_epoch_likelihood(model,a,ep[0],pr)
    z=model.transition_density(a,b,'STAY')
    t=selected_epoch_likelihood(model,b,ep[1],pr)
    if any(type(v) is not float or not math.isfinite(v) or v<=0 for v in (x,y,z,t)):
        raise Refusal('independent source-native path invalid')
    return (x*y)*(z*t)   # Alternate multiplication association deliberately changes rounding


def _real_exp_bounds(x):
    if x>=0:return exp_positive(F.from_float(x),192).rational()
    return exp_neg(-F.from_float(x),192).rational()


def review(root:Path,case:str,cert_dir:Path):
    root=Path(root);cert_dir=Path(cert_dir)
    if case not in CASES:raise Refusal('unadmitted case')
    pp,rr,history=_ancestry(root,case)
    model,pr,ep=source_inputs(root,case)
    certpath=cert_dir/f'{case}.D24BM_CERT.json'
    if not certpath.is_file() or certpath.is_symlink():raise Refusal('missing candidate')
    cert=json.loads(certpath.read_bytes())
    if cert.get('schema')!='FFBBP_D24BM_APOSTERIORI_BINARY64_V1' or cert.get('case')!=case or cert.get('claim')!='PRIVATE_SOFT_ONLY_LOCAL_COMBINED_DISCREPANCY_NO_GLOBAL_ROUNDING_CERTIFICATE':
        raise Refusal('candidate scope mismatch')
    if cert['prior_D24BL_Wfree_count_TV_bound_unchanged']!=PREV_SHAS[case][3]:raise Refusal('altered historical bound')
    for key in ('full_executable_instruction_DAG_certified','full_survivor_or_multi_origin_complete_history_error_transport_certified','new_Wfree_count_TV_certificate','real_source_authority_or_operational_claim'):
        if cert[key] is not False:raise Refusal('forged promotion')
    if cert['original_B001_B068_new_full_acceptances']!=0:raise Refusal('forged original task exit')
    if cert['source_provenance_sha256']!={k:h for k,h in zip(('bj_cert','bj_review','bl_cert'),PREV_SHAS[case][:3])}:
        raise Refusal('mismatched parent proof')
    drift=F.from_float(float(W0[0]))-W0[0]
    if q(cert['input_binary64_minus_target_one_third_exact'])!=drift or drift!=F(-1,54043195528445952):
        raise Refusal('unreported input quantization')
    prev_r={(x['f0'],x['f1'],x['site0'],x['site1']):x for x in rr['survivor_paths']}
    prev_p={(x['f0'],x['f1'],x['site0'],x['site1']):x for x in pp['survivor_point_paths']}
    entries=cert['local_original_survivor_paths']
    if len(entries)!=16:raise Refusal('invalid path count')
    ratios=[];checked=[];maxratio=F(0)
    for e,idx in zip(entries,product((0,1),repeat=4)):
        key=tuple(e[k] for k in ('f0','f1','site0','site1'))
        if key!=idx:raise Refusal('incorrect full source path enumeration')
        # The native product's association is different; compare within a tight
        # source-native ulp budget, not as an exact same-bit assertion.
        native=F.from_float(_native_recompute(model,pr,ep,*key))
        issued=F.from_float(float.fromhex(e['native_float_hex']))
        max_u=max(math.ulp(float.fromhex(e['native_float_hex'])),math.ulp(float(native)))
        if abs(native-issued)>8*F.from_float(max_u):raise Refusal('source native identity drift beyond scope')
        p=prev_p[key];r=prev_r[key]
        plo,phi=(q(x) for x in p['positive_survivor_density'])
        lo,hi=q(r['independent_lower']),q(r['independent_upper'])
        if not 0<plo<=lo<=hi<=phi:raise Refusal('earlier independent source proof outside producer')
        absup=max(abs(issued-plo),abs(issued-phi))
        independent_upper=max(abs(issued-lo),abs(issued-hi))
        rel=absup/plo
        if independent_upper>absup:raise Refusal('inconsistent inherited intervals')
        if (q(e['real_lower_exact'])!=plo or q(e['real_upper_exact'])!=phi
           or q(e['original_source_binary64_minus_exact_target_abs_max'])!=absup
           or q(e['independent_reference_abs_max'])!=independent_upper
           or q(e['relative_abs_max_exact'])!=rel):raise Refusal('altered rational arithmetic or native output')
        maxratio=max(maxratio,rel)
        ratios.append(float(rel));checked.append({'key':list(idx),'relative_upper_exact':str(rel),'independent_reference_enclosed':True})
    if q(cert['max_combined_relative_discrepancy_upper_exact'])!=maxratio:raise Refusal('forged combined error bound')
    exps=cert['local_math_exp_probes'];seen=set();maxexp=F(0)
    for x in exps:
        arg=float.fromhex(x['argument_hex'])
        if not math.isfinite(arg) or not -16<=arg<=16 or x['argument_hex'] in seen:raise Refusal('duplicate/unsupported libm exponent')
        seen.add(x['argument_hex']);source=float.fromhex(x['native_exp_hex'])
        if math.exp(arg).hex()!=x['native_exp_hex']:raise Refusal('executable libm changed')
        l,h=_real_exp_bounds(arg);pl,ph=q(x['exact_real_exp_lower']),q(x['exact_real_exp_upper'])
        if not 0<pl<=l<=h<=ph:raise Refusal('independent exponent enclosure outside producer')
        e=max(abs(F.from_float(source)-pl),abs(F.from_float(source)-ph))
        if q(x['absolute_error_upper'])!=e:raise Refusal('exponent error arithmetic tamper')
        if q(x['relative_error_upper'])!=e/pl:raise Refusal('exponent relative error tamper')
        if q(x['error_upper_ulps'])!=e/F.from_float(math.ulp(source)):raise Refusal('exponent ULP metric tamper')
        maxexp=max(maxexp,e/F.from_float(math.ulp(source)))
    if len(seen)!=12 or not seen:raise Refusal('missing source math.exp arguments')
    return {'schema':'FFBBP_D24BM_READ_ONLY_INDEPENDENT_REVIEW_V1','case':case,
      'classification':'PRIVATE','claim':'SOFT_ONLY','status':'PASS_SCOPED_APOSTERIORI_FIXED_POINTS_ONLY',
      'reviewed_paths':len(checked),'independent_dyadic_exp_probes':len(seen),
      'max_combined_relative_error_upper_exact':str(maxratio),
      'max_math_exp_error_upper_ulps_exact':str(maxexp),
      'source_native_recomputed_reverse_association':True,
      'independent_192bit_exp_intervals_nested_inside_producer':True,
      'inherited_independent_source_real_enclosures_reused_not_full_DAG_proof':True,
      'actual_source_binary64_input_minus_1_3_exact':str(drift),
      'global_IEEE_libm_SciPy_correct_rounding_or_full_source_DAG_proved':False,
      'new_posterior_count_TV_error_transport_proved':False,
      'original_observations_unchanged':True,
      'selected_source_paths':checked}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--cert-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 for c in CASES:
  r=review(args.source,c,args.cert_dir)
  (args.output/f'{c}.INDEPENDENT_REVIEW.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
  print(c,r['reviewed_paths'],r['independent_dyadic_exp_probes'],float(F(r['max_combined_relative_error_upper_exact'])))
