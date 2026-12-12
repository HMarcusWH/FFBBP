"""FFBBP Build3D: source-pinned *local* binary64 versus exact-real witness.

PRIVATE / SOFT_ONLY. Evaluates the frozen C06/C08 B017 source for a deterministic
set of five prior worlds. For those outputs only it constructs exact-rational
outward intervals using Taylor bounds for exp, Machin-series pi bounds, and
integer square-root intervals. The comparison covers spatial normalized rows
and each source selected-sensor likelihood, including C08 marked Janossy.

These are a-posteriori bounds for the ACTUALLY EXECUTED float outputs on THESE
STATES, not uniform float/libm bounds for the entire 1,153,156-arc posterior,
not continuous Beta quadrature, and not a source-level proof of all NumPy steps.
"""
from __future__ import annotations

from fractions import Fraction as F
from functools import lru_cache
from itertools import product
from numbers import Real
from math import isfinite, isqrt
from pathlib import Path
from hashlib import sha256
import math
import json

from .b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, MODEL, PROFILE, CASE_SHAS
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_selected_gaussian import selected_epoch_likelihood
from .common import Refusal

SCHEMA='FFBBP_DEV44_BUILD3D_LOCAL_BINARY64_WITNESS_V1'
PARENT_SHA='6231ff78d9afa85beaddc550dea7c8b5ec89325f3c25ea75b0c6587b8b3d2060'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
S=10**32
ANALYTIC_LIMIT=F(1,10**42)


def q(x):
    if isinstance(x,bool) or not isinstance(x,Real) or not math.isfinite(float(x)):
        raise Refusal('non-finite frozen numeric coefficient')
    return F.from_float(float(x))


def floor_grid(t,scale=S):
    return F((t.numerator*scale)//t.denominator,scale)


def ceil_grid(t,scale=S):
    return -floor_grid(-t,scale)


def enc(lo,hi):
    if not isinstance(lo,F) or not isinstance(hi,F) or lo>hi:
        raise Refusal('mathematically invalid rational enclosure')
    return (floor_grid(lo),ceil_grid(hi))


def plus(a,b):return enc(a[0]+b[0],a[1]+b[1])
def sub(a,b):return enc(a[0]-b[1],a[1]-b[0])
def times(a,b):
    allv=[x*y for x in a for y in b]
    return enc(min(allv),max(allv))
def inv(a):
    if a[0]<=0:raise Refusal('nonpositive interval denominator')
    return enc(1/a[1],1/a[0])
def div(a,b):return times(a,inv(b))
def exact(v):
    if not isinstance(v,F):raise Refusal('expected rational input')
    return (v,v)


@lru_cache(maxsize=4096)
def exp_interval(x:F):
    """Proved rational interval for e^x, |x| <= 24, with exact Taylor tail.

    For t>=0 and N with t/(N+2)<1, sum_{n=0}^N t^n/n!
    is lower; remaining positive tail <= T_{N+1}/(1-t/(N+2)).
    For x<0 invert the e^{-x} interval. Round OUTWARD on a fixed grid.
    """
    if not isinstance(x,F) or abs(x)>24:raise Refusal('exp witness argument budget exceeded')
    t=abs(x)
    val=F(1);term=F(1)
    for n in range(0,180):
        nex=term*t/(n+1)
        denom=1-t/F(n+2)
        if denom>0 and nex/denom<ANALYTIC_LIMIT:
            low,hi=val,val+nex/denom
            if x<0:low,hi=1/hi,1/low
            return enc(low,hi)
        val+=nex
        term=nex
    raise Refusal('Taylor exp proof did not converge to declared tolerance')


def sqrt_interval(x:F):
    if not isinstance(x,F) or x<0:raise Refusal('negative square root')
    k=isqrt((x.numerator*S*S)//x.denominator)
    lo,hi=F(k,S),F(k+1,S)
    if not lo*lo<=x<hi*hi:raise Refusal('sqrt integer bracket invalid')
    return lo,hi


def _atan_interval(x:F,n=45):
    if not 0<x<1:raise Refusal('Machin atan input outside support')
    val=F(0)
    for k in range(n):
        term=x**(2*k+1)/(2*k+1)
        val=val-term if k%2 else val+term
    tail=x**(2*n+1)/(2*n+1)
    # Alternating series remainder has sign of first excluded term.
    return (val,val+tail) if n%2==0 else (val-tail,val)


@lru_cache(maxsize=1)
def pi_interval():
    a=_atan_interval(F(1,5)); b=_atan_interval(F(1,239))
    out=enc(16*a[0]-4*b[1],16*a[1]-4*b[0])
    if not F(3)<out[0]<out[1]<F(4):raise Refusal('pi witness failed')
    return out


def gaussian_interval(mark:F, mean:F,variance:F):
    if not 0<variance<100:raise Refusal('Gaussian variance not admitted')
    ee=exp_interval(-((mark-mean)**2)/(2*variance))
    pp=pi_interval()
    dlo=2*pp[0]*variance;dhi=2*pp[1]*variance
    den=enc(sqrt_interval(dlo)[0],sqrt_interval(dhi)[1])
    return div(ee,den)


def absolute_error_up(val:float, bounds):
    actual=q(val)
    return max(abs(actual-bounds[0]),abs(actual-bounds[1]))


def ceil_error_scaled(err,scale=10**30):
    return (err.numerator*scale + err.denominator-1)//err.denominator


def response(base,field,weights):
    return sum((q(a)*q(w) for a,w in zip(base.field_values[field],weights)),F(0))


def spatial_real_row(model,old,ids,groups,field,weights):
    base=model.group.base
    if len(ids)>2 or base.site_count!=2:raise Refusal('spatial world beyond frozen cap')
    old_sites={} if old is None else {ident:site for ident,site,_ in old[2]}
    parts=[]
    for sites in product(range(2), repeat=len(ids)):
        pr=exact(F(1))
        exponent=F(0)
        for ident,site,w in zip(ids,sites,weights):
            base_p=base.motion_transition[old_sites[ident]][site] if ident in old_sites else base.birth_site[site]
            if base_p<=0:raise Refusal('source zero site weight not admitted')
            pr=times(pr,exact(q(base_p)))
            exponent+=q(base.field_motion_gain)*response(base,field,w)*(-1 if site==0 else 1)
        for a in range(len(ids)):
            for b in range(a+1,len(ids)):
                if sites[a]==sites[b]:
                    paired=any(ids[a] in grp and ids[b] in grp for grp in groups)
                    exponent+=q(base.group_motion_coupling if paired else base.nongroup_motion_coupling)
        raw=times(pr,exp_interval(exponent))
        parts.append((sites,raw))
    norm=exact(F(0))
    for _,r in parts:norm=plus(norm,r)
    return {k:div(r,norm) for k,r in parts}


def _sensor_likelihood_interval(model,profile,epoch,state,sign,sid):
    op=next((x for x in epoch.epoch.opportunities if x.sensor_id==sid),None)
    if op is None:raise Refusal('missing declared sensor')
    status=epoch.status(sid)
    if status=='UNAVAILABLE':
        if op.marks:raise Refusal('unavailable source has marks')
        return exact(F(1))
    if status not in ('ACTIVE','SCHEDULED_MISSING'):raise Refusal('unsupported status')
    cat=model.observation.sensors[sid]
    prof=profile.sensors[sid]
    g=F(1)+sign*q(prof.relative_count_gain)
    if g<=0:raise Refusal('invalid nuisance gain')
    # Components: clutter + every legal target; sum rates before the Poisson void.
    rates=[times(exact(q(cat['clutter_rate'])*g),exact(F(1)))]
    comps=[(rates[0],q(cat['clutter_mean'][0]),q(cat['clutter_covariance'][0][0]))]
    ex=dict(state[1]);field=state[0][0]
    for ident,site,w in state[0][2]:
        z=site*model.observation.E+ex[ident]
        log_gain=q(model.field_return_gain)*response(model.group.base,field,w)
        lam=times(exact(q(cat['rates'][z])*g),exp_interval(log_gain))
        rates.append(lam)
        comps.append((lam,q(cat['means'][z][0]),q(cat['covariances'][z][0][0])))
    total=exact(F(0))
    for rate in rates:total=plus(total,rate)
    void=exp_interval(-total[0]) if total[0]==total[1] else enc(exp_interval(-total[1])[0],exp_interval(-total[0])[1])
    if status=='SCHEDULED_MISSING':
        if op.marks:raise Refusal('scheduled missing has marks')
        # (1-rN)*(1-void)+(1-rE)*void
        return plus(times(exact(F(1)-q(prof.report_nonempty)),sub(exact(F(1)),void)),
                    times(exact(F(1)-q(prof.report_empty)),void))
    n=len(op.marks)
    if n==0:return times(exact(q(prof.report_empty)),void)
    if n!=1 or len(op.marks[0])!=1:raise Refusal('only one scalar marked observation supported')
    mark=q(op.marks[0][0]);weighted=exact(F(0))
    for lam,mu,var in comps:
        # Bias is in the analytic source law; computation of derived source
        # catalog means/covariances is not independently certified here.
        bias=F(sign)*q(prof.mark_bias[0]);gd=gaussian_interval(mark,mu+bias,var)
        weighted=plus(weighted,times(lam,gd))
    return times(times(exact(q(prof.report_nonempty)),void),weighted)


def source_real_emission(model,profile,epoch,state):
    rho=q(profile.shared_state_probability)
    mixture=exact(F(0))
    for sign,prob in ((0,F(1)-rho),(-1,rho/2),(1,rho/2)):
        if prob==0:continue
        part=exact(prob)
        for sid in ('A','B'):
            part=times(part,_sensor_likelihood_interval(model,profile,epoch,state,sign,sid))
        mixture=plus(mixture,part)
    return mixture


def _selected(initial):
    # Deterministic rows, not favorable selection by numerical error.
    conditions={
      'empty_field0':lambda st:not st[0][2] and st[0][0]==0,
      'single_field0':lambda st:len(st[0][2])==1 and st[0][0]==0,
      'single_field1':lambda st:len(st[0][2])==1 and st[0][0]==1,
      'pair_separate_field0':lambda st:len(st[0][2])==2 and st[0][0]==0 and not any(len(g)==2 for g in st[0][3]),
      'pair_grouped_field1':lambda st:len(st[0][2])==2 and st[0][0]==1 and any(len(g)==2 for g in st[0][3]),
    }
    result=[]
    for name,pred in conditions.items():
        match=next(((i,st) for i,(st,_) in enumerate(initial) if pred(st)),None)
        if match is None:raise Refusal('frozen initial support lacks required source category '+name)
        result.append((name,*match))
    return result


def _conditional_selected(model,initial,selected):
    by={name:(i,w) for name,i,w in selected}
    parents=(('survivor_plus_newborn',by['single_field0']),
             ('one_survivor_from_pair',by['pair_grouped_field1']),
             ('two_survivors_grouped',by['pair_grouped_field1']))
    out=[]
    for name,(parent_index,parent) in parents:
        children=transition_row(model,parent,2)
        oldids={i for i,site,w in parent[0][2]}
        if name=='survivor_plus_newborn':
            valid=lambda x:len(x[0][2])==2 and x[0][0]==1 and len({i for i,site,w in x[0][2]}-oldids)==1
        elif name=='one_survivor_from_pair':
            valid=lambda x:len(x[0][2])==1 and x[0][0]==0
        else:
            valid=lambda x:len(x[0][2])==2 and x[0][0]==1 and any(len(g)==2 for g in x[0][3])
        chosen=next(((j,child) for j,(child,p) in enumerate(children) if valid(child)),None)
        if chosen is None:raise Refusal('no frozen conditional survivor/newborn path '+name)
        out.append((name,parent_index,parent,*chosen))
    return out


def _probe_source(model,profile,epochs,selected,conditional):
    # The wrapper calls original math.exp and records exact binary64 inputs
    # and outputs; no numerical method is replaced. Patch is always restored.
    observed={}
    original=math.exp
    def tracer(x):
        y=original(x)
        observed[(float(x).hex(),float(y).hex())]=True
        return y
    initial_obs=[]; conditional_obs=[]
    math.exp=tracer
    try:
        def calculate(name,state,old,epoch_seq):
            core=state[0]
            ids=tuple(item[0] for item in core[2]);weights=tuple(item[2] for item in core[2])
            sites_ref=spatial_real_row(model,None if old is None else old[0],ids,core[3],core[0],weights)
            source_row=dict(model.group.spatial_kernel(None if old is None else old[0],ids,core[3],core[0],weights))
            if set(source_row)!=set(sites_ref):raise Refusal('spatial row support disagreement')
            spat=[]
            for site in sorted(source_row):
                actual=source_row[site]
                err=absolute_error_up(actual,sites_ref[site]);err_ceil=ceil_error_scaled(err)
                spat.append({'sites':list(site),'float_hex':actual.hex(),
                             'exact_real_interval_outward':[str(x) for x in sites_ref[site]],
                             'binary64_absolute_error_upper_1e30_ceiling':err_ceil})
            emissions=[]
            for e in epoch_seq:
                for algo in ('A','B'):
                    val=selected_epoch_likelihood(model,state,e,profile,algo)
                    bounds=source_real_emission(model,profile,e,state)
                    err=absolute_error_up(val,bounds)
                    emissions.append({'epoch':e.epoch.epoch,'algorithm':algo,
                       'sensor_B_status':e.status('B'),
                       'float_hex':val.hex(),'exact_real_interval_outward':[str(x) for x in bounds],
                       'binary64_absolute_error_upper_1e30_ceiling':ceil_error_scaled(err)})
            return {'category':name,'state_sha256':sha256(repr(state).encode('utf-8')).hexdigest(),
              'spatial':spat,'emissions':emissions}
        for name,i,world in selected:
            o=calculate(name,world,None,epochs)
            o['initial_prior_source_row_index']=i
            initial_obs.append(o)
        for name,parent_index,parent,child_index,child in conditional:
            o=calculate(name,child,parent,(epochs[1],))
            o.update({'parent_initial_prior_row_index':parent_index,
                      'parent_state_sha256':sha256(repr(parent).encode('utf-8')).hexdigest(),
                      'child_transition_source_row_index':child_index})
            conditional_obs.append(o)
    finally:
        math.exp=original
    return initial_obs,conditional_obs,observed


def produce(protocol,case_id):
    if case_id not in CASES:raise Refusal('unsupported case')
    _,model,profile,epochs=admitted_case(protocol,case_id)
    initial=transition_row(model,None,2)
    if len(initial)!=1058:raise Refusal('frozen initial support cardinality drift')
    selected=_selected(initial)
    conditional=_conditional_selected(model,initial,selected)
    observations,conditional_obs,observed=_probe_source(model,profile,epochs,selected,conditional)
    probes=[]
    for hx,hy in sorted(observed):
        x=float.fromhex(hx);y=float.fromhex(hy)
        bounds=exp_interval(q(x));err=absolute_error_up(y,bounds)
        probes.append({'argument_hex':hx,'source_math_exp_result_hex':hy,
          'exact_real_exp_enclosure_outward':[str(t) for t in bounds],
          'binary64_absolute_error_upper_1e30_ceiling':ceil_error_scaled(err)})
    if not probes:raise Refusal('no source exp paths instrumented')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
            'parent_dev43_archive_sha256':PARENT_SHA,
            'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,
            'profile_sha256':PROFILE,'observation_sha256':CASE_SHAS[case_id],
            'case_id':case_id,'source_initial_state_count':len(initial),
            'deterministic_state_selection_no_error_peeking':True,
            'sampled_state_count':len(observations),
            'conditional_survivor_newborn_path_count':len(conditional_obs),
            'source_binary64_primitive_exp_probe_count':len(probes),
            'exact_rational_exp_and_pi_sqrt_enclosures':True,
            'source_effective_covariance_catalog_taken_as_dyadic_inputs':True,
            'source_float_exp_probes':probes,
            'selected_source_worlds':observations,
            'conditional_source_worlds':conditional_obs,
            'scope':'FINITE_SELECTED_C06_C08_STATE_OUTPUTS_ONLY_NOT_GLOBAL',
            'universal_libm_accuracy_claim':False,
            'all_1153156_transition_arcs_binary64_certified':False,
            'model_parameter_preprocessing_float_arithmetic_certified':False,
            'continuous_beta_quadrature_error_certified':False,
            'complete_original_source_binary64_posterior_error_certified':False,
            'general_joint_accuracy_established':False,
            'real_source_or_field_validation':False,
            'operational_claim_authorized':False,'github_or_lean_used':False}


def canonical(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()


def generate(protocol,root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    records=[]
    for case in CASES:
        d=produce(protocol,case)
        name=f'{case}_build3d_binary64_local_witness.json'
        raw=canonical(d);(root/name).write_bytes(raw)
        records.append({'case':case,'filename':name,'sha256':sha256(raw).hexdigest(),
                       'state_count':d['sampled_state_count'],
                       'conditional_path_count':d['conditional_survivor_newborn_path_count'],
                       'exp_probes':d['source_binary64_primitive_exp_probe_count'],
                       'max_source_exp_error_upper_1e30':max(p['binary64_absolute_error_upper_1e30_ceiling'] for p in d['source_float_exp_probes']),
                       'max_emission_error_upper_1e30':max(p['binary64_absolute_error_upper_1e30_ceiling'] for w in d['selected_source_worlds']+d['conditional_source_worlds'] for p in w['emissions'])})
    index={'schema':'FFBBP_DEV44_BUILD3D_INDEX_V1','classification':'PRIVATE_SOFT_ONLY',
           'parent_dev43_archive_sha256':PARENT_SHA,'cases':records,
           'claim_ceiling':'LOCAL_ACTUAL_SOURCE_BINARY64_VERSUS_EXACT_REAL_SELECTED_WORLD_ERROR',
           'whole_binary64_posterior_accuracy_established':False,
           'continuous_beta_accuracy_established':False,
           'github_or_lean_used':False}
    (root/'BUILD3D_EVIDENCE_INDEX.json').write_bytes(canonical(index))
    return index
