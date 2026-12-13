"""Independent read-only D24BN verifier, no D24BN/D24BH producer imports.

192-bit R interval and separate 96-term rational atanh/log-gamma construction;
reversed sensor/order and explicit nine-origin assignments.  Same original
source inputs and native code are invoked for reproducibility, not to license
correct-rounding or complete-history claims.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from itertools import product
from dataclasses import replace
from math import factorial,isqrt
from contextlib import contextmanager
from unittest.mock import patch
import json,math,sys

from tools.verify_d24bi_independent import R,q,pi_r,neg_exp,exp_r,norm_mark,source_profile,Reject,S,Z,O
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood,SelectedGaussianEpoch
from ffbbp.gaussian_group_bridge import log_epoch_likelihood

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
CLAIM='PRIVATE_SOFT_ONLY_LOCAL_NATIVE_MULTI_ORIGIN_AND_CALL_INPUT_ERRORS'
SCHEMA='FFBBP_D24BN_INDEPENDENT_NATIVE_CALL_AND_JANOSSY_REVIEW_V1'
BOUNDS={'C06_B1_unavailable_unscheduled':'0.14345701279049708',
        'C08_B1_shift_minus025':'0.3066314220511233'}
# Frozen source byte digests intentionally independent of the presented certificate.
SOURCE_SHA={'ffbbp/continuous_influence.py': 'ebfb7c2b1e5447b883cf9d3e5cb11f5969a2b212d5a6401f5dbbeac17c6b6adc', 'ffbbp/gaussian_group_bridge.py': 'da894dda0c2f1f2cf6b0ca53c52442730f4500aa17cf82b502a28899325166ed', 'ffbbp/finite_extent_reference.py': '6f45516d00ced5ef90f7563eb9b61db83ef66d92578f4904d633bb61d7439fb2', 'ffbbp/e7_e3g_selected_gaussian.py': 'e384bd8924e31b5ff20a7c875a6b573588359996d40706ce746b523467d5d601', 'ffbbp/d24bj_survivor_origin_audit.py': 'c312069e087d3d62fcac83549f2393e29efc47e5e33235aa972bd6496811f751', 'ffbbp/d24bm_executable_rounding_audit.py': 'c621b07049c10092e50cb6291cdfb02988f5e6bbec30bd55f62452104a7e38bd'}

def ref_world(field,a,b,merged):
    group=((0,1),) if merged else ((0,),(1,))
    return ((field,2,((0,a,(.25,.25)),(1,b,(.25,.25))),group),((0,0),(1,1)))

def fake_two_marks(epoch):
    ep=epoch.epoch
    return SelectedGaussianEpoch(replace(ep,opportunities=tuple(
      replace(op,status='ACTIVE',marks=((-0.25,),(0.25,))) if op.sensor_id=='B' else op
      for op in ep.opportunities)),())

@contextmanager
def source_trace():
    originals={s:getattr(math,s) for s in ('log','log1p','lgamma')}
    trace={}
    wrappers={}
    for name,func in originals.items():
        def wrap(x,_func=func,_name=name):
            v=_func(x)
            frame=sys._getframe(1).f_code
            owner=Path(frame.co_filename).name
            if owner in ('continuous_influence.py','gaussian_group_bridge.py','finite_extent_reference.py','interacting_group.py','variable_group.py'):
                key=(_name,float(x).hex(),float(v).hex())
                trace.setdefault(key,set()).add(owner+':'+frame.co_name)
            return v
        wrappers[name]=wrap
    with patch.object(math,'log',wrappers['log']),patch.object(math,'log1p',wrappers['log1p']),patch.object(math,'lgamma',wrappers['lgamma']):
        yield trace

def independent_log(x,n=96):
    """Separate rational log formulation using power-of-two scaled sums."""
    x=F(x)
    if not x>0:raise Reject('log domain')
    k=0;t=x
    while t<1:t*=2;k-=1
    while t>=2:t/=2;k+=1
    def atanh_series(z):
        x0=F(0)
        for j in range(n-1,-1,-1):
            # equivalent polynomial Horner, not the producer's forward power recursion
            x0=F(2,2*j+1)+z*z*x0
        lower=z*x0
        hi=lower+2*z**(2*n+1)/((2*n+1)*(1-z*z))
        return lower,hi
    low,hi=atanh_series((t-1)/(t+1));p,q2=atanh_series(F(1,3))
    return (low+k*p,hi+k*q2) if k>=0 else (low+k*q2,hi+k*p)

def independent_loggamma(x):
    x=F(x)
    if x.denominator==1 and 1<=x<=32:
        # additive gamma identity versus producer's one large factorial logarithm
        ll=F(0);hh=F(0)
        for j in range(1,int(x)):
            a,b=independent_log(F(j));ll+=a;hh+=b
        return ll,hh
    if x.denominator==2 and F(1,2)<=x<=F(63,2):
        k=int(x-F(1,2))
        l=h=F(0)
        for j in range(1,2*k+1):
            a,b=independent_log(F(j));l+=a;h+=b
        for j in range(1,k+1):
            a,b=independent_log(F(j));l-=b;h-=a
        la,ha=independent_log(F(4));l-=k*ha;h-=k*la
        pi_lo,pi_hi=pi_r().bounds_q()
        la,ha=independent_log(pi_lo);lb,hb=independent_log(pi_hi)
        return l+la/2,h+hb/2
    raise Reject('out of gamma support')

def log_reference(name,x):
    x=F(x)
    if name=='log':return independent_log(x)
    if name=='log1p':return independent_log(1+x)
    if name=='lgamma':return independent_loggamma(x)
    raise Reject('unsupported log primitive')

def sqrt_ref(x):
    x=F(x)
    if x<=0:raise Reject('sqrt input')
    bits=208;scale=1<<bits
    low=isqrt(x.numerator*scale*scale//x.denominator)
    return F(low,scale),F(low+1,scale)

def independent_measure(model,pr,ep,field,site_a,site_b,synthetic):
    obj=fake_two_marks(ep) if synthetic else ep
    rho=q(pr.shared_state_probability)
    response=sum((q(z)*F(1,4) for z in model.group.base.field_values[field]),F(0))
    out=Z
    for sign,weight in ((1,rho/2),(-1,rho/2),(0,1-rho)):
        pairs=[]
        for op in reversed(obj.epoch.opportunities):
            state=obj.status(op.sensor_id)
            if state=='UNAVAILABLE':
                if op.marks:raise Reject('unavailable with mark')
                pairs.append(O);continue
            sensor=model.observation.sensors[op.sensor_id];ps=pr.sensors[op.sensor_id]
            gain=1+sign*q(ps.relative_count_gain)
            if gain<=0:raise Reject('nonpositive sensor gain')
            vals=[R.point(q(sensor['clutter_rate'])*gain)]
            for site,e in ((site_a,0),(site_b,1)):
                vals.append(R.point(q(sensor['rates'][2*site+e])*gain)*exp_r(q(model.field_return_gain)*response))
            total=vals[0]+vals[1]+vals[2]
            void=R(neg_exp(F(total.high,S)).low,neg_exp(F(total.low,S)).high)
            if state=='SCHEDULED_MISSING':
                if op.marks:raise Reject('missing with marks')
                factor=R.point(1-q(ps.report_nonempty))+R.point(q(ps.report_nonempty)-q(ps.report_empty))*void
            elif state=='ACTIVE':
                if not op.marks:factor=R.point(q(ps.report_empty))*void
                else:
                    origin=[]
                    for mark in reversed(op.marks):
                        terms=[]
                        for k in range(3):
                            if k==0:
                                mu=sensor['clutter_mean'][0];cov=sensor['clutter_covariance'][0][0]
                            else:
                                site,e=((site_a,0),(site_b,1))[k-1];idx=2*site+e
                                mu=sensor['means'][idx][0];cov=sensor['covariances'][idx][0][0]
                            terms.append(vals[k]*norm_mark(q(mark[0]),q(mu)+sign*q(ps.mark_bias[0]),cov))
                        origin.append(terms)
                    # Explicit 3x3 assignment rather than factorized product used by producer
                    if len(origin)==1:factor=origin[0][0]+origin[0][1]+origin[0][2]
                    elif len(origin)==2:
                        factor=Z
                        for j,k in product(range(3),repeat=2):factor=factor+origin[0][j]*origin[1][k]
                    else:raise Reject('unsupported marks')
                    factor=R.point(q(ps.report_nonempty))*void*factor
            else:raise Reject('unknown opportunity')
            pairs.append(factor.positive())
        out=out+(pairs[-1]*pairs[0])*R.point(weight)
    return out.positive()

def check_one(root,cert_dir,case):
    root=Path(root)
    if case not in CASES:raise Reject('unknown original case')
    model,profile,epochs,protocol,casehash=source_profile(root,case)
    path=Path(cert_dir)/f'{case}.D24BN_CERT.json'
    cert=json.loads(path.read_bytes())
    if cert.get('schema')!='FFBBP_D24BN_MULTI_ORIGIN_NATIVE_CALL_AUDIT_V1' or cert.get('claim')!=CLAIM or cert.get('case')!=case:
        raise Reject('wrong source case/claim')
    if cert.get('original_source_protocol_sha256')!=protocol or cert.get('original_case_sha256')!=casehash:
        raise Reject('original source scope changed')
    sha=cert.get('source_owner_sha256',{})
    if set(sha)!=set(SOURCE_SHA) or any(sha[k]!=SOURCE_SHA[k] or
         (root/k).is_symlink() or sha256((root/k).read_bytes()).hexdigest()!=SOURCE_SHA[k] for k in SOURCE_SHA):
        raise Reject('source instruction owner bytes replaced or claim forged')
    for key in ('whole_original_history_integral_certified','general_python_scipy_libm_instruction_rounding_proved',
                'uniform_over_W_cells_certified','new_count_TV_certificate','one_percent_accuracy_certified',
                'full_continuous_vs_atomic_W_TV_small','external_source_rights_or_operational_authority'):
        if cert.get(key) is not False:raise Reject('unauthorized upgraded claim')
    if cert.get('new_original_B001_B068_full_acceptances')!=0 or cert.get('frozen_count_TV_upper_unchanged')!=BOUNDS[case]:
        raise Reject('unauthorized backlog/count certificate upgrade')
    if cert.get('actual_original_observation_records_unchanged') is not True or cert.get('synthetic_two_mark_not_original_observation') is not True:
        raise Reject('original/synthetic observations conflated')
    original=cert.get('original_two_target_one_mark_or_empty_conditional',[])
    synthetic=cert.get('separate_synthetic_two_mark_conditional',[])
    group=cert.get('native_population_group_transition_diagnostics',[])
    if any(len(x)!=16 for x in (original,synthetic,group)):
        raise Reject('not all 16 native physical worlds reviewed')
    def key(row):return tuple(row[x] for x in ('field','site_a','site_b','merged'))
    keyset=set(product((0,1),repeat=4))
    if any({key(x) for x in rows}!=keyset or len(rows)!=16 for rows in (original,synthetic,group)):
        raise Reject('changed original physical world coverage')
    opmap={key(x):x for x in original};symap={key(x):x for x in synthetic};groups={key(x):x for x in group}
    ref_obs=[];ref_syn=[];log_seen={}
    old=((0,1,((0,0,(float(F(1,3)),.25)),),((0,),)),((0,0),))
    for f,sa,sb,merged in product((1,0),(1,0),(1,0),(1,0)):
        k=(f,sa,sb,merged);world=ref_world(*k);fake=fake_two_marks(epochs[1]);event='MERGE' if merged else 'STAY'
        with source_trace() as calls:
            transition=model.transition_density(old,world,event)
            na=selected_epoch_likelihood(model,world,epochs[1],profile,'A')
            nb=selected_epoch_likelihood(model,world,epochs[1],profile,'B')
            ga=log_epoch_likelihood(model,world,epochs[1].epoch,'A')
            gb=log_epoch_likelihood(model,world,epochs[1].epoch,'B')
            aa=selected_epoch_likelihood(model,world,fake,profile,'A')
            ab=selected_epoch_likelihood(model,world,fake,profile,'B')
            slog_a=log_epoch_likelihood(model,world,fake.epoch,'A')
            slog_b=log_epoch_likelihood(model,world,fake.epoch,'B')
        if any(abs(x-y)>1e-13*max(1,abs(x)) for x,y in ((na,nb),(ga,gb),(aa,ab),(slog_a,slog_b))):
            raise Reject('original bridge independent algorithms disagree')
        if groups[k]['transition_binary64_hex']!=transition.hex() or groups[k]['event']!=event:
            raise Reject('changed original transition source output')
        for rows,synt,native,dst in ((opmap,False,na,ref_obs),(symap,True,aa,ref_syn)):
            c=rows[k]
            if c.get('likelihood_type')!=('synthetic' if synt else 'original') or c.get('full_integrated_history') is not False:
                raise Reject('history authority forged')
            if c['source_native_binary64_hex']!=native.hex():raise Reject('native output changed')
            real=independent_measure(model,profile,epochs[1],f,sa,sb,synt)
            a,b=real.bounds_q();lo,hi=F(c['real_lower']),F(c['real_upper'])
            if not 0<lo<=a<=b<=hi:raise Reject('independent reference not enclosed')
            error=max(abs(F.from_float(native)-lo),abs(F.from_float(native)-hi))
            if c['combined_native_vs_exactreal_abs_error_upper']!=str(error) or c['combined_native_vs_exactreal_relative_error_upper']!=str(error/lo):
                raise Reject('altered original binary64 error transport')
            dst.append({'field':f,'site_a':sa,'site_b':sb,'merged':merged,'lower':str(a),'upper':str(b)})
        for name,labels in calls.items():log_seen.setdefault(name,set()).update(labels)
    logs=cert.get('math_log_log1p_lgamma_native_argument_probes',[])
    if not logs or len(logs)!=len(log_seen):raise Reject('missing source math probes')
    observed={(x['function'],x['argument_hex'],x['native_result_hex']):x for x in logs}
    if len(observed)!=len(log_seen) or set(observed)!=set(log_seen):raise Reject('source primitive calls incomplete/duplicated')
    reviewed_log=[]
    for k,row in observed.items():
        name,xhex,yhex=k;x=float.fromhex(xhex);y=float.fromhex(yhex)
        if row.get('owner_roles')!=sorted(log_seen[k]) or getattr(math,name)(x).hex()!=yhex:
            raise Reject('forged call origin or native libm bytes')
        if not set(row)=={'function','argument_hex','native_result_hex','owner_roles','exact_real_lower','exact_real_upper','absolute_error_upper','error_upper_ulps'}:
            raise Reject('probe schema changed')
        lo,hi=F(row['exact_real_lower']),F(row['exact_real_upper'])
        a,b=log_reference(name,F.from_float(x))
        if not lo<=a<=b<=hi:raise Reject('gamma/log error bounds do not contain separate proof')
        err=max(abs(F.from_float(y)-lo),abs(F.from_float(y)-hi))
        if str(err)!=row['absolute_error_upper'] or str(err/F.from_float(math.ulp(y)))!=row['error_upper_ulps']:
            raise Reject('log error transport wrong')
        reviewed_log.append({'function':name,'x_hex':xhex,'independent_lower_inside':True,'independent_upper_inside':True})
    sq=cert.get('scalar_numpy_cholesky_diagonal_probes',{})
    roots={}
    for sensor,s in sorted(model.observation.sensors.items()):
        roots[f'{sensor}:clutter']=s['clutter_covariance'][0][0]
        for j,cov in enumerate(s['covariances']):roots[f'{sensor}:target{j}']=cov[0][0]
    if set(sq)!=set(roots):raise Reject('incomplete covariance Cholesky audit')
    for label,cov in roots.items():
        import numpy as np
        native=float(np.linalg.cholesky(np.asarray([[float(cov)]]))[0,0]);rec=sq[label]
        if rec['argument_hex']!=float(cov).hex() or rec['native_numpy_cholesky_hex']!=native.hex():
            raise Reject('native Cholesky scalar output changed')
        lo,hi=F(rec['exact_real_sqrt_lower']),F(rec['exact_real_sqrt_upper'])
        a,b=sqrt_ref(F.from_float(float(cov)))
        if not lo<=a<=b<=hi:raise Reject('independent root escapes enclosure')
        err=max(abs(F.from_float(native)-lo),abs(F.from_float(native)-hi))
        if rec['abs_error_upper']!=str(err) or rec['error_upper_ulps']!=str(err/F.from_float(math.ulp(native))):
            raise Reject('sqrt error transport changed')
        if rec.get('numpy_cholesky_not_general_sqrt_correct_rounding_proof') is not True:
            raise Reject('unsupported general sqrt certification')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case':case,
      'independent_original_observation_intervals':ref_obs,'independent_synthetic_intervals':ref_syn,
      'log_transcendental_probes_verified':reviewed_log,'sqrt_diagonal_probes':len(sq),
      'native_source_calls_reproduced':True,'independent_two_target_original_cases':len(ref_obs),
      'independent_synthetic_two_return_cases':len(ref_syn),'whole_history_rounding_or_TV_certified':False,
      'unqualified_libm_or_SciPy_correct_rounding_certified':False,
      'new_B001_B068_full_acceptances':0}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--cert-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        result=check_one(args.source,args.cert_dir,case)
        path=args.output/f'{case}.D24BN_INDEPENDENT_REVIEW.json';path.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
        print(case,'original',result['independent_two_target_original_cases'],'synthetic',result['independent_synthetic_two_return_cases'],
              'logs',len(result['log_transcendental_probes_verified']))
