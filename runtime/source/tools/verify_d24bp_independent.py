"""Independent D24BP controlled reference reviewer, source-conditional.

Does NOT import D24BP producer. Recomputes source float operands from the
original source code and encloses their exact-real log/gamma via the separate
D24BO reviewer and exponent via the distinct D24BH rational method.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
import json,math
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.d24bh_zero_birth_factor_audit import exp_positive,exp_neg
from tools.verify_d24bo_independent import gamma,logpos
from ffbbp.continuous_influence import _beta_logpdf

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
TV=('0.14345701279049708','0.3066314220511233')
PARENT=((1/16,1/16),(float(F(1,3)),1/4),(1/2,1/2),(15/16,15/16),(0.1,0.9))
CHILD=((1/4,1/4),(3/4,3/4))
PINS={'ffbbp/continuous_influence.py':'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc',
      'ffbbp/d24bo_uniform_beta_gamma.py':'ae3bee37af39881a868e9ad11bad70b512cc6a5613c4d56273d3195e244487dc',
      'ffbbp/b017_build3d_binary64_witness.py':'409b6b3d7fdaee5f8aab1f4cf8fed51d045444a10e3c715cb72ba11a8146609a'}
SCHEMA='FFBBP_D24BP_CONTROLLED_SOURCE_BETA_OPERAND_ENCLOSURE_V1'
CLAIM='PRIVATE_SOFT_ONLY_POINTWISE_CONTROLLED_REFERENCE_NOT_NATIVE_UNIFORM'
class Refusal(ValueError):pass

def req(ok,msg):
    if not ok:raise Refusal(msg)

def read_frac(x):
    req(type(x) is str,'rational must be explicit string')
    try:return F(x)
    except Exception as exc:raise Refusal('malformed controlled rational') from exc

def exact_binary64(hexval):
    req(type(hexval) is str,'binary64 witness hex missing')
    try:
        v=float.fromhex(hexval)
        req(math.isfinite(v) and v.hex()==hexval,'noncanonical original binary64 operand')
        return v
    except Exception as exc:raise Refusal('invalid binary64 witness') from exc

def independent_log(x,a,b):
    qx=F.from_float(x);qa=F.from_float(a);qb=F.from_float(b);qt=F.from_float(a+b)
    l0,l1=logpos(qx);r0,r1=logpos(1-qx)
    a0,a1=gamma(qa);b0,b1=gamma(qb);t0,t1=gamma(qt)
    pa=F.from_float(a-1.);pb=F.from_float(b-1.)
    return (pa*l0+pb*r0+t0-a1-b1,pa*l1+pb*r1+t1-a0-b0)

def independent_exp_endpoints(lower,upper):
    req(lower<=upper and -16<=lower<=16 and -16<=upper<=16,'unqualified exponent range')
    a=exp_positive(lower,192) if lower>=0 else exp_neg(-lower,192)
    b=exp_positive(upper,192) if upper>=0 else exp_neg(-upper,192)
    return a.rational()[0],b.rational()[1]

def review(root,cert_file):
    root=Path(root);raw=Path(cert_file).read_bytes();obj=json.loads(raw)
    case=obj.get('case')
    req(case in CASES and obj.get('schema')==SCHEMA and obj.get('claim')==CLAIM,'case or claim mismatch')
    req(obj.get('classification')=='PRIVATE' and obj.get('source_conditional_Wfree_count_TV_unchanged')==TV[CASES.index(case)],'forged count bound')
    for key in ('uniform_original_python_libm_rounding_certified','integrated_observed_history_rounding_certified',
         'original_history_error_budget_improved','all_B001_B068_fully_accepted','real_source_or_operational_authority'):
        req(obj.get(key) is False,'forged scientific claim: '+key)
    req(obj.get('controlled_replacement_math_intervals') is True and obj.get('fixed_original_source_law') is True,'invalid reference scope')
    for p,want in PINS.items():
        f=root/p;req(f.is_file() and not f.is_symlink() and sha256(f.read_bytes()).hexdigest()==want,'original source owner differs')
        req(obj['frozen_source_hashes'].get(p)==want,'forged source digest')
    model,_,ep=source_inputs(root,case)
    req(len(ep)==2 and tuple(model.group.persistence)==(9.,8.),'source model no longer frozen')
    rows=obj.get('rows')
    req(type(rows) is list and len(rows)==10 and obj.get('source_pointwise_survivor_samples')==10,'incomplete pointwise audit')
    maxerror=F(0);minmargin=None;outside=0;max_ulp_outside=F(0)
    for index,(u,v) in enumerate((u,v) for u in PARENT for v in CHILD):
        row=rows[index]
        req(row.get('old_weights_hex')==[w.hex() for w in u] and row.get('child_weights_hex')==[w.hex() for w in v], 'source weight input altered')
        old=(0,1,((0,0,tuple(u)),),((0,),))
        shapes=model.group.influence_shapes(old,0)
        log_low,log_high=F(0),F(0)
        axes=row.get('axes');req(type(axes) is list and len(axes)==2,'wrong conditional Beta axis count')
        for axis,(x,(a,b)) in enumerate(zip(v,shapes)):
            ax=axes[axis]
            req(ax.get('axis')==axis and ax.get('source_native_x_hex')==x.hex() and ax.get('input_parent_hex')==u[axis].hex(),'source coordinate mismatch')
            req(ax.get('source_native_shapes_hex')==[a.hex(),b.hex(),(a+b).hex()],'source native shape changed')
            req(ax.get('source_native_coefficients_hex')==[(a-1.).hex(),(b-1.).hex()],'source shape arithmetic changed')
            qa,qb=F.from_float(a),F.from_float(b)
            parentq=F.from_float(u[axis]);alpha,beta=model.group.beta_initial[axis];kappa=model.group.persistence[axis]
            desired_a=F.from_float(alpha)+F.from_float(kappa)*parentq
            desired_b=F.from_float(beta)+F.from_float(kappa)*(1-parentq)
            req(read_frac(ax.get('source_native_a_minus_unrounded_formula_exact'))==qa-desired_a,'a shape input rounding incorrectly reported')
            req(read_frac(ax.get('source_native_b_minus_unrounded_formula_exact'))==qb-desired_b,'b shape input rounding incorrectly reported')
            req(read_frac(ax.get('ideal_unrounded_shape_sum_minus_native_sum_exact'))==qa+qb-F.from_float(a+b),'source shape-sum rounding not faithfully reported')
            nat=_beta_logpdf(x,a,b)
            req(exact_binary64(ax.get('source_native_logpdf_hex'))==nat,'source native beta library output differs')
            ll,hh=independent_log(x,a,b)
            pl,ph=[read_frac(z) for z in ax['source_math_log_interval']]
            req(pl<=ll<=hh<=ph,'independent log Gamma / log1p not contained in controlled witness')
            err=max(abs(F.from_float(nat)-ll),abs(F.from_float(nat)-hh))
            req(read_frac(ax.get('source_native_math_absolute_error_upper'))>=err,'a posteriori native math error understated')
            log_low+=ll;log_high+=hh
        recorded_low,recorded_high=map(read_frac,row['controlled_joint_log_interval'])
        req(recorded_low<=log_low<=log_high<=recorded_high,'controlled joint log interval incorrect')
        dl,dh=independent_exp_endpoints(log_low,log_high)
        cert_dl,cert_dh=map(read_frac,row['controlled_joint_density_interval'])
        req(0<cert_dl<=dl<=dh<=cert_dh,'independent positive density not contained')
        bounds=list(map(exact_binary64,row['controlled_directed_binary64_density_bounds_hex']))
        req(F.from_float(bounds[0])<=cert_dl and F.from_float(bounds[1])>=cert_dh,'binary64 controlled output is not directed')
        native_log=model.group.influence_transition_logpdf(old,0,tuple(v))
        native_density=math.exp(native_log)
        req(row['native_joint_logpdf_hex']==native_log.hex() and row['native_joint_density_hex']==native_density.hex(),'original native factor differs')
        qnative=F.from_float(native_density)
        low_float,high_float=map(F.from_float,bounds)
        gap=max(low_float-qnative,qnative-high_float,F(0))
        if gap>0:outside+=1
        max_ulp_outside=max(max_ulp_outside,gap/F.from_float(math.ulp(native_density)))
        err=max(abs(qnative-dl),abs(qnative-dh))
        req(read_frac(row.get('native_joint_density_absolute_error_upper'))>=err,'underreported native density error')
        maxerror=max(maxerror,err)
        margin=min(dl-cert_dl,cert_dh-dh)
        minmargin=margin if minmargin is None else min(minmargin,margin)
    return {'schema':'FFBBP_D24BP_INDEPENDENT_CONTROLLED_OPERAND_REVIEW_V1',
        'case':case,'certificate_sha256':sha256(raw).hexdigest(),'status':'PASS_POINTWISE_DIRECTED_SURVIVOR_BETA_REFERENCE_ONLY',
        'independently_enclosed_survivor_joint_points':len(rows),
        'controlled_binary64_bounds_checked':len(rows),'independent_lower_margin_nonnegative':minmargin>=0,
        'native_results_outside_controlled_bounds':outside,
        'native_max_distance_from_controlled_bounds_ulps_exact':str(max_ulp_outside),
        'native_density_local_max_absolute_error_upper_independent':str(maxerror),
        'general_source_native_libm_rounding_proved':False,'integrated_history_numerical_error_proved':False,
        'source_Wfree_count_TV_unchanged':TV[CASES.index(case)],'new_full_backlog_acceptances':0}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--cert-dir',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        result=review(a.source,Path(a.cert_dir)/(case+'.D24BP_CERT.json'))
        (out/(case+'.D24BP_INDEPENDENT_REVIEW.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        print(case,result['status'])
