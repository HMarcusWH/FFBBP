#!/usr/bin/env python3
"""Independent Build3D review: exact exp arithmetic + separate Decimal factor replay.

Does not import the Build3D certificate builder. Reconstructs the frozen source
outputs; validates direct libm exp via a DIFFERENT rational Taylor construction,
and independently differentiates spatial and selected Gaussian/Poisson factors
with 78-digit Decimal arithmetic. Decimal is a differential check, NOT a formal
outward-rounded proof of the entire composed source calculation.
"""
from __future__ import annotations
import sys,math,json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from decimal import Decimal as D, localcontext
from itertools import product
from math import factorial

SRC=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SRC))
from ffbbp.b017_build3_source_bounds import admitted_case, PROTOCOL_SHA,MODEL,PROFILE,CASE_SHAS
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

CASE_IDS=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
EV=SRC/'evidence/b017_build3d_stage'
PROTO=SRC/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
PARENT='6231ff78d9afa85beaddc550dea7c8b5ec89325f3c25ea75b0c6587b8b3d2060'
S=10**32

class Rejected(Exception):pass

def reject(x):raise Rejected(x)

def strict_load(raw):
    def unique(pairs):
        z={}
        for k,v in pairs:
            if k in z:reject('duplicate JSON property')
            z[k]=v
        return z
    def bad(x):reject('nonfinite JSON number')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)


def keys(obj,allowed):
    if not isinstance(obj,dict) or set(obj)!=set(allowed):reject('unexpected schema keys')

def frac(x):
    if type(x) is not str:reject('rational must be source text')
    try:return Q(x)
    except Exception:reject('invalid rational string')

def dec(x):
    if isinstance(x,Q):return D(x.numerator)/D(x.denominator)
    z=float(x)
    if not math.isfinite(z):reject('nonfinite exact dyadic Decimal input')
    a,b=z.as_integer_ratio();return D(a)/D(b)


def independent_exp_enclosure(hexarg):
    """Use exp(x)=[sum(t^k/k!), tail], t=|x|/4, then fourth power.

    Different rational recurrence from the Build3D direct-|x| Taylor series.
    """
    try:x=float.fromhex(hexarg)
    except Exception:reject('bad hexadecimal float')
    if not math.isfinite(x) or abs(x)>24:reject('argument beyond frozen proof scope')
    t=Q(*abs(x).as_integer_ratio())/4
    val=Q(1);term=Q(1)
    for k in range(1,150):
        term=term*t/k;val+=term
        nxt=term*t/(k+1)
        ratio=t/(k+2)
        if ratio<1 and nxt/(1-ratio)<Q(1,10**45):
            tail=nxt/(1-ratio)
            lo=val**4;hi=(val+tail)**4
            if x<0:lo,hi=1/hi,1/lo
            return lo,hi
    reject('independent Taylor upper missing')


def decimal_pi():
    # A differential approximation, not the rational pi witness.
    def atan(z):
        out=D(0);term=z
        for k in range(140):
            out+=term/(2*k+1) * (-1 if k%2 else 1)
            term*=z*z
        return out
    return 16*atan(D(1)/5)-4*atan(D(1)/239)


def decimal_spatial(model,old,ids,groups,field,weights):
    base=model.group.base
    old_sites={} if old is None else {i:s for i,s,_ in old[2]}
    raws={}
    for sites in product((0,1),repeat=len(ids)):
        r=D(1);expo=D(0)
        for ident,site,w in zip(ids,sites,weights):
            r*=dec(base.motion_transition[old_sites[ident]][site] if ident in old_sites else base.birth_site[site])
            response=sum((dec(f)*dec(x) for f,x in zip(base.field_values[field],w)),D(0))
            expo+=dec(base.field_motion_gain)*response*(-1 if site==0 else 1)
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if sites[j]==sites[k]:
                    paired=any(ids[j] in g and ids[k] in g for g in groups)
                    expo+=dec(base.group_motion_coupling if paired else base.nongroup_motion_coupling)
        raws[sites]=r*expo.exp()
    z=sum(raws.values())
    return {k:r/z for k,r in raws.items()}


def decimal_sensor(model,profile,epoch,state,sign,sid,pi):
    op=next(x for x in epoch.epoch.opportunities if x.sensor_id==sid)
    mode=epoch.status(sid)
    if mode=='UNAVAILABLE':return D(1)
    cat=model.observation.sensors[sid];pr=profile.sensors[sid]
    g=D(1)+sign*dec(pr.relative_count_gain)
    rates=[g*dec(cat['clutter_rate'])]
    comps=[(rates[0],dec(cat['clutter_mean'][0]),dec(cat['clutter_covariance'][0][0]))]
    extent=dict(state[1]);field=state[0][0]
    for ident,site,w in state[0][2]:
        z=site*model.observation.E+extent[ident]
        resp=sum((dec(x)*dec(y) for x,y in zip(model.group.base.field_values[field],w)),D(0))
        lam=g*dec(cat['rates'][z])*(dec(model.field_return_gain)*resp).exp()
        rates.append(lam)
        comps.append((lam,dec(cat['means'][z][0]),dec(cat['covariances'][z][0][0])))
    void=(-sum(rates)).exp()
    if mode=='SCHEDULED_MISSING':return (1-dec(pr.report_nonempty))*(1-void)+(1-dec(pr.report_empty))*void
    if not op.marks:return dec(pr.report_empty)*void
    if len(op.marks)!=1 or len(op.marks[0])!=1:reject('unsupported marks')
    mark=dec(op.marks[0][0]); s=D(0)
    for rate,mean,var in comps:
        if var<=0:reject('invalid Gaussian covariance')
        bias=sign*dec(pr.mark_bias[0]);v=mark-mean-bias
        s+=rate * (-(v*v)/(2*var)).exp()/(2*pi*var).sqrt()
    return dec(pr.report_nonempty)*void*s


def decimal_emission(model,profile,epoch,state,pi):
    rho=dec(profile.shared_state_probability);res=D(0)
    for sign,weight in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if weight:
            res+=weight*decimal_sensor(model,profile,epoch,state,sign,'A',pi)*decimal_sensor(model,profile,epoch,state,sign,'B',pi)
    return res


def source_worlds(initial):
    predicates=[
      ('empty_field0',lambda st:not st[0][2] and st[0][0]==0),
      ('single_field0',lambda st:len(st[0][2])==1 and st[0][0]==0),
      ('single_field1',lambda st:len(st[0][2])==1 and st[0][0]==1),
      ('pair_separate_field0',lambda st:len(st[0][2])==2 and st[0][0]==0 and not any(len(x)==2 for x in st[0][3])),
      ('pair_grouped_field1',lambda st:len(st[0][2])==2 and st[0][0]==1 and any(len(x)==2 for x in st[0][3]))]
    out=[]
    for name,p in predicates:
        found=next(((i,st) for i,(st,prob) in enumerate(initial) if p(st)),None)
        if found is None:reject('selected state not in source support')
        out.append((name,*found))
    return out


def chosen_conditional(model,initial,selected):
    by={name:(i,w) for name,i,w in selected}
    desired=[('survivor_plus_newborn',by['single_field0']),
             ('one_survivor_from_pair',by['pair_grouped_field1']),
             ('two_survivors_grouped',by['pair_grouped_field1'])]
    out=[]
    for name,(parent_idx,parent) in desired:
        children=transition_row(model,parent,2)
        existing={i for i,site,w in parent[0][2]}
        def good(s):
            ids={i for i,site,w in s[0][2]}
            if name=='survivor_plus_newborn':return len(ids)==2 and s[0][0]==1 and len(ids-existing)==1
            if name=='one_survivor_from_pair':return len(ids)==1 and s[0][0]==0
            return len(ids)==2 and s[0][0]==1 and any(len(g)==2 for g in s[0][3])
        selected_child=next(((j,st) for j,(st,p) in enumerate(children) if good(st)),None)
        if selected_child is None:reject('conditional source child missing')
        out.append((name,parent_idx,parent,*selected_child))
    return out


def check_record(r,observed,precise,kind):
    try:
        v=float.fromhex(r['float_hex'])
        if v.hex()!=r['float_hex']:reject('noncanonical float hex')
        if v.hex()!=observed.hex():reject('source value forged or stale')
        a,b=map(frac,r['exact_real_interval_outward'])
        if not 0<=a<=b or b-a>Q(1,10**22):reject('interval missing or overly permissive')
        # Decimal is a separate high-precision differential check: acceptance
        # does NOT reclassify Decimal as an exact directed proof.
        if not dec(a)<=precise<=dec(b):reject(kind+' exact-real expression does not match reference interval')
        err=max(abs(Q.from_float(v)-a),abs(Q.from_float(v)-b))
        score=r['binary64_absolute_error_upper_1e30_ceiling']
        if type(score) is not int or score<0 or score>10**20:reject('invalid error ceiling')
        if err*10**30>score:reject('claimed absolute error ceiling too small')
    except KeyError:reject('missing numeric record fields')


def run():
    with localcontext() as ctx:
        ctx.prec=86
        pi=decimal_pi()
        if not D('3.14159265358979')<pi<D('3.14159265358980'):reject('pi calculation failed')
        index=strict_load((EV/'BUILD3D_EVIDENCE_INDEX.json').read_bytes())
        keys(index,['schema','classification','parent_dev43_archive_sha256','cases','claim_ceiling','whole_binary64_posterior_accuracy_established','continuous_beta_accuracy_established','github_or_lean_used'])
        if index['schema']!='FFBBP_DEV44_BUILD3D_INDEX_V1' or index['classification']!='PRIVATE_SOFT_ONLY' or index['parent_dev43_archive_sha256']!=PARENT or index['whole_binary64_posterior_accuracy_established'] is not False or index['continuous_beta_accuracy_established'] is not False or index['github_or_lean_used'] is not False or index['claim_ceiling']!='LOCAL_ACTUAL_SOURCE_BINARY64_VERSUS_EXACT_REAL_SELECTED_WORLD_ERROR':reject('index claim promotion')
        if [r['case'] for r in index['cases']]!=list(CASE_IDS):reject('index case identity mismatch')
        output=[]
        for rec in index['cases']:
            case=rec['case'];p=EV/rec['filename'];raw=p.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=rec['sha256']:reject('hash mismatch')
            doc=strict_load(raw)
            fixed={'schema': 'FFBBP_DEV44_BUILD3D_LOCAL_BINARY64_WITNESS_V1',
              'classification':'PRIVATE','claim':'SOFT_ONLY','parent_dev43_archive_sha256':PARENT,
              'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
              'observation_sha256':CASE_SHAS[case], 'case_id':case,
              'scope':'FINITE_SELECTED_C06_C08_STATE_OUTPUTS_ONLY_NOT_GLOBAL',
              'deterministic_state_selection_no_error_peeking':True,
              'exact_rational_exp_and_pi_sqrt_enclosures':True,
              'source_effective_covariance_catalog_taken_as_dyadic_inputs':True,
              'universal_libm_accuracy_claim':False,'all_1153156_transition_arcs_binary64_certified':False,
              'model_parameter_preprocessing_float_arithmetic_certified':False,
              'continuous_beta_quadrature_error_certified':False,
              'complete_original_source_binary64_posterior_error_certified':False,
              'general_joint_accuracy_established':False,'real_source_or_field_validation':False,
              'operational_claim_authorized':False,'github_or_lean_used':False}
            for key,val in fixed.items():
                if doc.get(key)!=val:reject('record scientific identity or status changed: '+key)
            if set(doc)!=set(fixed)|{'source_initial_state_count','sampled_state_count','conditional_survivor_newborn_path_count','source_binary64_primitive_exp_probe_count','source_float_exp_probes','selected_source_worlds','conditional_source_worlds'}:reject('unknown evidence keys')
            _,model,profile,epochs=admitted_case(PROTO,case)
            initial=transition_row(model,None,2);worlds=source_worlds(initial)
            if doc['source_initial_state_count']!=1058 or len(worlds)!=5 or doc['sampled_state_count']!=5 or len(doc['selected_source_worlds'])!=5:reject('source support changed')
            cond=chosen_conditional(model,initial,worlds)
            if doc['conditional_survivor_newborn_path_count']!=3 or len(doc['conditional_source_worlds'])!=3:reject('conditional witness coverage missing')
            observed_probes={};orig=math.exp
            def trace(x):
                y=orig(x); observed_probes[(float(x).hex(),y.hex())]=True;return y
            math.exp=trace
            try:
                for (label,i,state),item in zip(worlds,doc['selected_source_worlds']):
                    if item['category']!=label or item['initial_prior_source_row_index']!=i or item['state_sha256']!=hashlib.sha256(repr(state).encode()).hexdigest():reject('source state index drift')
                    core=state[0];ids=tuple(z[0] for z in core[2]);w=tuple(z[2] for z in core[2]);group=core[3];field=core[0]
                    src_spatial=dict(model.group.spatial_kernel(None,ids,group,field,w))
                    high_spatial=decimal_spatial(model,None,ids,group,field,w)
                    if len(item['spatial'])!=len(src_spatial):reject('spatial site support mismatch')
                    for v in item['spatial']:
                        key=tuple(v['sites'])
                        if key not in src_spatial:reject('unknown spatial event')
                        check_record(v,src_spatial[key],high_spatial[key],'spatial')
                    if len(item['emissions'])!=4:reject('emission sample count mismatch')
                    for obs in item['emissions']:
                        t=obs['epoch'];algo=obs['algorithm']
                        if t not in (0,1) or algo not in ('A','B') or obs['sensor_B_status']!=epochs[t].status('B'):reject('observation mask changed')
                        floatval=selected_epoch_likelihood(model,state,epochs[t],profile,algo)
                        numeric=decimal_emission(model,profile,epochs[t],state,pi)
                        check_record(obs,floatval,numeric,'emission')
                for (label,parent_idx,parent,child_idx,state),item in zip(cond,doc['conditional_source_worlds']):
                    if (item['category']!=label or item['parent_initial_prior_row_index']!=parent_idx
                         or item['parent_state_sha256']!=hashlib.sha256(repr(parent).encode()).hexdigest()
                         or item['child_transition_source_row_index']!=child_idx
                         or item['state_sha256']!=hashlib.sha256(repr(state).encode()).hexdigest()):reject('conditional source identity drift')
                    core=state[0];ids=tuple(z[0] for z in core[2]);w=tuple(z[2] for z in core[2]);group=core[3];field=core[0]
                    src_spatial=dict(model.group.spatial_kernel(parent[0],ids,group,field,w))
                    high_spatial=decimal_spatial(model,parent[0],ids,group,field,w)
                    if len(item['spatial'])!=len(src_spatial):reject('conditional spatial site coverage mismatch')
                    for v in item['spatial']:
                        key=tuple(v['sites'])
                        if key not in src_spatial:reject('conditional spatial event out of support')
                        check_record(v,src_spatial[key],high_spatial[key],'conditional_spatial')
                    if len(item['emissions'])!=2:reject('conditional emission check missing')
                    for obs in item['emissions']:
                        if obs['epoch']!=1 or obs['algorithm'] not in ('A','B') or obs['sensor_B_status']!=epochs[1].status('B'):reject('conditional observation status mismatch')
                        measured=selected_epoch_likelihood(model,state,epochs[1],profile,obs['algorithm'])
                        ideal=decimal_emission(model,profile,epochs[1],state,pi)
                        check_record(obs,measured,ideal,'conditional_emission')
            finally:math.exp=orig
            if len(doc['source_float_exp_probes'])!=len(observed_probes) or doc['source_binary64_primitive_exp_probe_count']!=len(observed_probes):reject('source exp capture cardinality mismatch')
            total_max=0
            for item in doc['source_float_exp_probes']:
                hexarg=item['argument_hex'];hexy=item['source_math_exp_result_hex']
                if (hexarg,hexy) not in observed_probes:reject('not actually invoked source exp')
                a,b=independent_exp_enclosure(hexarg)
                sl,su=map(frac,item['exact_real_exp_enclosure_outward'])
                if sl>min(a,b) or su<max(a,b) or su-sl>Q(1,10**25):reject('stored exp interval fails tight independent rational bracketing')
                value=float.fromhex(hexy)
                err=max(abs(Q.from_float(value)-a),abs(Q.from_float(value)-b))
                score=item['binary64_absolute_error_upper_1e30_ceiling']
                if type(score) is not int or score<0 or score>10**20 or err*10**30>score:reject('exp primitive error ceiling unsupported')
                total_max=max(total_max,score)
            if total_max!=rec['max_source_exp_error_upper_1e30'] or len(observed_probes)!=rec['exp_probes']:reject('index exp evidence mismatch')
            if rec['state_count']!=5 or rec['conditional_path_count']!=3 or rec['max_emission_error_upper_1e30']!=max(s['binary64_absolute_error_upper_1e30_ceiling'] for w in doc['selected_source_worlds']+doc['conditional_source_worlds'] for s in w['emissions']):reject('index emission mismatch')
            output.append({'case':case,'sampled_states':5,'conditional_paths':3,'exp_calls':len(observed_probes),'max_exp_error_1e30':total_max})
        return {'result':'PASS','scope':'LOCAL_BINARY64_EXACT_REAL_WITNESS_NOT_GLOBAL','cases':output,'claim':'SOFT_ONLY'}

if __name__=='__main__':
    try:print(json.dumps(run(),sort_keys=True))
    except (Rejected,ValueError,TypeError,KeyError,ZeroDivisionError,OverflowError,FileNotFoundError) as exc:
        print('BUILD3D_INDEPENDENT_REFUSAL: '+str(exc),file=sys.stderr);sys.exit(2)
