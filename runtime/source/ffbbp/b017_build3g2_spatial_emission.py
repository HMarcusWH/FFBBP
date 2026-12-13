"""Private B017 Build 3G-2: C06/C08 source-emission signature interval audit.

All intervals are INTEGER fixed point outward enclosures of the *exact-real*
formula defined by the frozen dyadic B017 model parameters and emitted W nodes.
The comparison captures the original Python source's observed binary64 result.
This is an enumerated conditional audit, not a portable libm theorem, field
inference result, or a continuous-Beta quadrature certificate.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import isqrt, isfinite
from numbers import Real
from pathlib import Path
import json

from .common import Refusal, digest
from .b017_build3_source_bounds import admitted_case, MODEL, PROFILE, PROTOCOL_SHA, CASE_SHAS
from .e7_e3g_d11_mark_catalog import recursive_tuple, world_emission_signature
from .e7_e3g_selected_gaussian import selected_epoch_likelihood
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d11_mark_catalog import world_emission_signature

SCHEMA = 'FFBBP_B017_BUILD3G2_SOURCE_SPATIAL_SENSOR_AUDIT_V1'
PARENT_DEV47_SHA = 'c3fc146014de7da7c9ad16831b4f1b6485e2ef950d582eac38e7a571e1e7d201'
S = 1 << 144
EPOCH_COUNTS = (546, 10914)
CASES = ('C06_B1_unavailable_unscheduled', 'C08_B1_shift_minus025')
INDEX_RELATIVE = 'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json'
PROTOCOL_RELATIVE = 'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'


def ceildiv(a:int,b:int)->int:
    if b <= 0:raise Refusal('nonpositive ceildiv denominator')
    return -((-a)//b)


def Q0(value):
    if isinstance(value,bool) or not isinstance(value,Real) or not isfinite(float(value)):
        raise Refusal('invalid source coefficient')
    return Q.from_float(float(value))


def interval_fraction(x:Q)->tuple[int,int]:
    if not isinstance(x,Q):raise Refusal('expected rational quantity')
    return (x.numerator*S//x.denominator,ceildiv(x.numerator*S,x.denominator))


def iv(x):
    return interval_fraction(Q0(x)) if not isinstance(x,Q) else interval_fraction(x)


def add(x,y):return (x[0]+y[0],x[1]+y[1])
def neg(x):return (-x[1],-x[0])
def sub(x,y):return add(x,neg(y))
def mul(x,y):
    choices=(a*b for a in x for b in y)
    ab=tuple(choices)
    return min(ab)//S,ceildiv(max(ab),S)
def reciprocal(x):
    if x[0]<=0:raise Refusal('interval denominator nonpositive')
    return S*S//x[1],ceildiv(S*S,x[0])
def divide(x,y):return mul(x,reciprocal(y))
def square(x):
    lo = 0 if x[0]<=0<=x[1] else min(x[0]*x[0],x[1]*x[1])
    hi = max(x[0]*x[0],x[1]*x[1])
    return lo//S,ceildiv(hi,S)
def sqrt(x):
    if x[0]<0:raise Refusal('negative interval square root')
    lo=isqrt(x[0]*S); hi=isqrt(x[1]*S)
    return (lo,hi if hi*hi==x[1]*S else hi+1)

@lru_cache(maxsize=250000)
def _exp_rational_cached(num:int,den:int):
    """Proof: e^t Taylor positive terms, ratio-bounded tail; dyadic outward ops.

    Reduce |t| to <=1/2 by dividing by powers of two; then square back.
    For each positive term t^n/n!, round down/up to fixed grid; the
    remainder after N terms is bounded by next_term/(1-t/(N+2)).
    """
    x=Q(num,den)
    if abs(x)>24:raise Refusal('exp exponent outside proven budget')
    if x==0:return S,S
    t=abs(x);k=0
    while t>Q(1,2):t/=2;k+=1
    lo,hi=interval_fraction(t)
    if not 0<=lo<=hi<=S//2:raise Refusal('exp range reduction failed')
    low_term=high_term=S
    low_sum=high_sum=S
    for n in range(1,60):
        low_term=(low_term*lo)//(S*n)
        high_term=ceildiv(high_term*hi,S*n)
        low_sum+=low_term;high_sum+=high_term
    # Bound the entire tail from n=60 onward via positive-ratio majorant.
    nxt=ceildiv(high_term*hi,S*60)
    # geometric ratio max <= (1/2)/61, hence 122/121 is a strict bound.
    high_sum+=ceildiv(nxt*122,121)
    for _ in range(k):
        low_sum=(low_sum*low_sum)//S
        high_sum=ceildiv(high_sum*high_sum,S)
    if x<0:
        low_sum,high_sum=S*S//high_sum,ceildiv(S*S,low_sum)
    if not 0<low_sum<=high_sum:raise Refusal('exp enclosure failed')
    return low_sum,high_sum


def exp(x):
    return _exp_rational_cached(x.numerator,x.denominator)


def expe(x):
    return exp(Q(x[0],S))[0],exp(Q(x[1],S))[1]

@lru_cache(maxsize=1)
def pi():
    def atan_bounds(x:Q,n=58):
        p=Q(0)
        for j in range(n):
            d=x**(2*j+1)/(2*j+1)
            p = p+d if j%2==0 else p-d
        # n even means the excluded term is positive
        e=x**(2*n+1)/(2*n+1)
        return (p,p+e) if n%2==0 else (p-e,p)
    a=atan_bounds(Q(1,5));b=atan_bounds(Q(1,239))
    return interval_fraction(16*a[0]-4*b[1])[0],interval_fraction(16*a[1]-4*b[0])[1]

@lru_cache(maxsize=128)
def gaussian(mark:Q,mean:Q,variance:Q):
    if not 0<variance<100:raise Refusal('nonpositive source Gaussian variance')
    mm=sub(iv(mark),iv(mean))
    exponent=neg(divide(square(mm),mul(iv(2),iv(variance))))
    normalizer=sqrt(mul(mul(iv(2),pi()),iv(variance)))
    return divide(expe(exponent),normalizer)


def response(model,field,weights):
    result=iv(0)
    for a,b in zip(model.group.base.field_values[field],weights):
        result=add(result,mul(iv(a),iv(b)))
    return result


def reference_emission(model,profile,epoch,world):
    """Exact-real analogue of selected_epoch_likelihood, with directed intervals.

    C06 B1 UNAVAILABLE supplies 1; C08 B1 contributes a marked Janossy
    density. A/B nuisance sign is common *within* each physical epoch.
    """
    e=epoch.epoch
    source={op.sensor_id:op for op in e.opportunities}
    r=iv(profile.shared_state_probability)
    mixed=iv(0)
    for sign,prob in ((0,sub(iv(1),r)),(-1,divide(r,iv(2))),(1,divide(r,iv(2)))):
        term=prob
        for sid in ('A','B'):
            mode=epoch.status(sid)
            if mode=='UNAVAILABLE':continue
            if mode not in ('ACTIVE','SCHEDULED_MISSING'):raise Refusal('unqualified selection law')
            op=source[sid];sensor=model.observation.sensors[sid];sprof=profile.sensors[sid]
            gain=add(iv(1),mul(iv(sign),iv(sprof.relative_count_gain)))
            rates=[mul(iv(sensor['clutter_rate']),gain)]
            components=[(rates[0],iv(sensor['clutter_mean'][0]),iv(sensor['clutter_covariance'][0][0]))]
            ext=dict(world[1]);field=world[0][0]
            for ident,site,w in world[0][2]:
                z=site*model.observation.E+ext[ident]
                lam=mul(mul(iv(sensor['rates'][z]),gain),
                        expe(mul(iv(model.field_return_gain),response(model,field,w))))
                rates.append(lam)
                components.append((lam,iv(sensor['means'][z][0]),iv(sensor['covariances'][z][0][0])))
            total=iv(0)
            for rate in rates:total=add(total,rate)
            zero=expe(neg(total))
            if mode=='SCHEDULED_MISSING':
                if op.marks:raise Refusal('missing report with marks')
                fac=add(mul(sub(iv(1),iv(sprof.report_nonempty)),sub(iv(1),zero)),
                        mul(sub(iv(1),iv(sprof.report_empty)),zero))
            elif not op.marks:
                fac=mul(iv(sprof.report_empty),zero)
            else:
                if len(op.marks)!=1 or len(op.marks[0])!=1:
                    raise Refusal('frozen marked Janossy must be one scalar')
                mark=iv(op.marks[0][0]); weighted=iv(0)
                for rate,mu,var in components:
                    bias=iv(sign*sprof.mark_bias[0])
                    # Avoid passing interval-rounded means to Gaussian cache:
                    # original source's mathematical mean+bias is rational.
                    muq=Q(mu[0],S) if mu[0]==mu[1] else None
                    varq=Q(var[0],S) if var[0]==var[1] else None
                    if muq is None or varq is None:
                        # Exact float catalog means and variances fit 144 bits.
                        raise Refusal('Gaussian input source dyadic outside grid')
                    gr=gaussian(Q0(op.marks[0][0]),muq+Q0(sign*sprof.mark_bias[0]),varq)
                    weighted=add(weighted,mul(rate,gr))
                fac=mul(mul(iv(sprof.report_nonempty),zero),weighted)
            term=mul(term,fac)
        mixed=add(mixed,term)
    if mixed[0]<=0 or mixed[1]<mixed[0]:raise Refusal('invalid exact-real emission interval')
    return mixed


def reference_spatial(model,old,ids,groups,field,weights):
    base=model.group.base
    old_sites={} if old is None else {i:site for i,site,w in old[2]}
    rows=[]
    for sites in product(range(base.site_count), repeat=len(ids)):
        amplitude=iv(1); exponent=iv(0)
        for identifier,site,w in zip(ids,sites,weights):
            p=base.motion_transition[old_sites[identifier]][site] if identifier in old_sites else base.birth_site[site]
            amplitude=mul(amplitude,iv(p))
            direction=Q(2*site,max(1,base.site_count-1))-1
            exponent=add(exponent,mul(mul(iv(base.field_motion_gain),response(model,field,w)),iv(direction)))
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if sites[j]==sites[k]:
                    grouped=any(ids[j] in part and ids[k] in part for part in groups)
                    exponent=add(exponent,iv(base.group_motion_coupling if grouped else base.nongroup_motion_coupling))
        rows.append((sites,mul(amplitude,expe(exponent))))
    denom=iv(0)
    for sites,r in rows:denom=add(denom,r)
    return {sites:divide(x,denom) for sites,x in rows}


def outward_error(x:float,lohi):
    xx=Q0(x);low=Q(lohi[0],S);high=Q(lohi[1],S)
    return max(abs(xx-low),abs(xx-high))

def display_up(x:Q,digits=24):
    c=ceildiv(x.numerator*(10**digits),x.denominator)
    return f'{c//10**digits}.{c%10**digits:0{digits}d}'


def canonical(data)->bytes:
    return (json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()


def emission_signature_audit(root:Path, limit_per_epoch=None):
    root=Path(root)
    index_bytes=(root/INDEX_RELATIVE).read_bytes()
    index=json.loads(index_bytes)
    stored=index.pop('index_content_sha256',None)
    if stored!=sha256(json.dumps(index,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()).hexdigest():
        raise Refusal('D11 signature index content digest mismatch')
    if (index['source_order_counts']!=list(EPOCH_COUNTS) or index['signature_counts']!=[306,6642]
        or index['parents']!=1058 or index['arcs']!=1153156
        or index['observations_sha256']!='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'
        or index['model_sha256']!=MODEL or index['profile_sha256']!=PROFILE):
        raise Refusal('source signature index wrong model/profile/cardinality')
    if not isinstance(index['entries'],list) or len(index['entries'])!=2:raise Refusal('two-epoch signature reference missing')
    cases={case:admitted_case(root/PROTOCOL_RELATIVE,case) for case in CASES}
    if cases[CASES[0]][1].model_digest!=cases[CASES[1]][1].model_digest or cases[CASES[0]][2].to_dict()!=cases[CASES[1]][2].to_dict():
        raise Refusal('C06/C08 model or nuisance changed')
    if cases[CASES[0]][3][0].to_dict()!=cases[CASES[1]][3][0].to_dict():
        raise Refusal('C06/C08 first physical epoch is not shared')
    result=[]
    for epoch in range(2):
        for case in (CASES[:1] if epoch==0 else CASES):
            _,model,profile,epochs=cases[case]
            total=0;mx=Q(0);digest_source=sha256();digest_reference=sha256();lo_min=Q(1);max_prob=Q(0);src_max=Q(0)
            for rec_i,rec in enumerate(index['entries'][epoch]):
                if json.loads(rec['signature']) is None:raise Refusal('invalid source signature')
                for raw in rec['source_order_representative_worlds']:
                    w=recursive_tuple(raw)
                    # Every record is pinned to the actual emission signature.
                    if json.dumps(world_emission_signature(w,True),separators=(',',':'))!=rec['signature']:
                        raise Refusal('D11 emission signature/representative mismatch')
                    issued=selected_epoch_likelihood(model,w,epochs[epoch],profile,'A')
                    bounds=reference_emission(model,profile,epochs[epoch],w)
                    err=outward_error(issued,bounds)
                    mx=max(mx,err);total+=1;src_max=max(src_max,Q0(issued))
                    lo_min=min(lo_min,Q(bounds[0],S));max_prob=max(max_prob,Q(bounds[1],S))
                    digest_source.update(canonical([rec_i,w,issued.hex()]))
                    digest_reference.update(canonical([rec_i,str(Q(bounds[0],S)),str(Q(bounds[1],S))]))
                    if limit_per_epoch is not None and total>=limit_per_epoch:break
                if limit_per_epoch is not None and total>=limit_per_epoch:break
            if limit_per_epoch is None and total!=EPOCH_COUNTS[epoch]:
                raise Refusal('wrong number of source-order emission inputs')
            result.append({'case_id':case,'epoch':epoch,'issued_source_signatures':total,
                           'max_issued_vs_ideal_real_abs_error_up_24dp':display_up(mx),
                           'max_issued_vs_ideal_real_abs_error_exact':str(mx),
                           'max_issued_source_emission_exact':str(src_max),
                           'min_ideal_emission_lower_up_to_grid':str(lo_min),
                           'max_ideal_emission_upper_up_to_grid':str(max_prob),
                           'source_hex_digest':digest_source.hexdigest(),
                           'ideal_interval_digest':digest_reference.hexdigest(),
                           'entire_epoch_source_order_covered':limit_per_epoch is None,
                           'includes_marks':epoch==1 and case==CASES[1]})
    return result


def chosen_spatial(root:Path):
    _,model,profile,epochs=admitted_case(Path(root)/PROTOCOL_RELATIVE,CASES[0])
    initial=transition_row(model,None,2)
    # Deterministic representatives covering 0/1/2 targets and two field states.
    criteria=[lambda core:len(core[2])==0,
              lambda core:len(core[2])==1 and core[0]==0,
              lambda core:len(core[2])==1 and core[0]==1,
              lambda core:len(core[2])==2 and any(len(x)==2 for x in core[3]),
              lambda core:len(core[2])==2 and all(len(x)==1 for x in core[3])]
    seeds=[]
    for pred in criteria:
        found=next(((k,w) for k,(w,p) in enumerate(initial) if pred(w[0])),None)
        if found is None:raise Refusal('missing deterministic spatial category')
        seeds.append(found)
    audited=0;max_error=Q(0);h=sha256()
    for index,parent in seeds:
        core=parent[0]
        ids=tuple(i for i,s,w in core[2]); wts=tuple(w for i,s,w in core[2])
        for field in (0,1):
            reference=reference_spatial(model,None,ids,core[3],field,wts)
            issued=dict(model.group.spatial_kernel(None,ids,core[3],field,wts))
            if set(issued)!=set(reference):raise Refusal('spatial support mismatch')
            for sites,output in reference.items():
                e=outward_error(issued[sites],output);max_error=max(e,max_error);audited+=1
                h.update(canonical([index,field,sites,issued[sites].hex(),str(Q(output[0],S)),str(Q(output[1],S))]))
    return {'spatial_source_components_checked':audited,
            'maximum_absolute_spatial_ideal_real_error_up_24dp':display_up(max_error),
            'spatial_component_digest':h.hexdigest(),
            'all_spatial_source_rows_covered':False}


def run(root,*,limit_per_epoch=None):
    cases=emission_signature_audit(root,limit_per_epoch)
    spatial=chosen_spatial(root)
    # A common source-issued p0/K intermediate law gives a valid one-sided
    # unnormalized L1 comparison after replacing ONLY emitted sensor values.
    # dev45 holds the exact-dyadic positive source-factor evidence; dev46
    # provides exact binary-rational mass caps on source-issued p0/K rows.
    # No replacement of population, group, spatial, or W is made here.
    full=limit_per_epoch is None
    posterior=[]
    if full:
        path=root/'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json'
        rows=root/'evidence/b017_build3f_stage/BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json'
        a=json.loads(path.read_bytes());b=json.loads(rows.read_bytes())
        if a.get('path_count')!=1153156 or b.get('indexed_path_arcs')!=1153156:
            raise Refusal('inherited source-issued path certificate incompatible')
        row_cap=Q(b['emitted_initial_row_mass_as_exact_dyadic'])*Q(b['emitted_conditional_row_mass_max_exact'])
        s0=cases[0]
        for cid in CASES:
            e1=next(x for x in cases if x['case_id']==cid and x['epoch']==1)
            parent=next(x for x in a['cases'] if x['case_id']==cid)
            z=Q(parent['exact_source_factor_product_evidence'])
            eps0=Q(s0['max_issued_vs_ideal_real_abs_error_exact'])
            eps1=Q(e1['max_issued_vs_ideal_real_abs_error_exact'])
            maxsrc1=Q(e1['max_issued_source_emission_exact'])
            maxideal0=Q(s0['max_ideal_emission_upper_up_to_grid'])
            delta=row_cap*(eps0*maxsrc1+eps1*maxideal0)
            if not (0<delta<z):raise Refusal('posterior emission transport lacks positive source denominator')
            posterior.append({'case_id':cid,
                              'source_issued_factor_evidence_exact':str(z),
                              'path_prior_kernel_total_mass_cap_exact':str(row_cap),
                              'path_unnormalized_L1_emission_error_exact':str(delta),
                              'emission_only_indexed_source_vs_exact_real_posterior_TV_upper_24dp':display_up(delta/z),
                              'held_fixed':'EXACT_SOURCE_ISSUED_P0_AND_K_AND_EMITTED_W',
                              'same_common_path_support':True})
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
            'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
            'parent_dev47_archive_sha256':PARENT_DEV47_SHA,
            'source_signature_index_file_sha256':sha256((Path(root)/INDEX_RELATIVE).read_bytes()).hexdigest(),
            'inherited_emitted_path_certificate_file_sha256':sha256((Path(root)/'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json').read_bytes()).hexdigest(),
            'inherited_source_row_certificate_file_sha256':sha256((Path(root)/'evidence/b017_build3f_stage/BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json').read_bytes()).hexdigest(),
            'case_observations_sha256':CASE_SHAS,
            'emission_rows':cases,'spatial_probe':spatial,
            'emission_only_indexed_posterior_transport':posterior,
            'complete_emission_signature_support_checked':full,
            'continuous_beta_quadrature_accuracy_established':False,
            'source_transition_assembly_completely_certified':False,
            'all_spatial_source_rows_certified_by_this_build':False,
            'complete_global_posterior_accuracy_established':False,
            'independent_real_domain_field_detection_established':False,
            'github_or_lean_used':False,
            'note':'enumerated source-emitted likelihoods vs exactly interpreted frozen dyadic model and source W; not a global row or posterior TV certificate'}


def generate(root,output_dir,*,limit_per_epoch=None):
    result=run(root,limit_per_epoch=limit_per_epoch)
    dest=Path(output_dir);dest.mkdir(parents=True,exist_ok=True)
    payload=canonical(result)
    (dest/'BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json').write_bytes(payload)
    idx={'schema':'FFBBP_B017_BUILD3G2_EVIDENCE_INDEX_V1',
         'source_cert_sha256':sha256(payload).hexdigest(),
         'claim':'SOFT_ONLY','complete_global_posterior_accuracy_established':False,
         'continuous_beta_quadrature_accuracy_established':False,
         'github_or_lean_used':False}
    (dest/'BUILD3G2_EVIDENCE_INDEX.json').write_bytes(canonical(idx))
    return result
