"""Build 3G-3: full-support B017 q2 spatial and K-assembly, PRIVATE/SOFT_ONLY.

The comparison holds issued Bernoulli/Gibbs/population, field, beta q2 node,
quadrature and extent factors fixed as *exact dyadic input data*.  It separately
replaces the source two-site spatial softmax with the exact-real spatial law
under the same dyadic coefficients, checking every possible spatial context.

This is NOT a proof of the other primitive generation, real-world inference,
continuous beta integration, or Lean verification.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from itertools import product
from math import isfinite, prod
from pathlib import Path
import json

from .common import Refusal
from .continuous_influence import _base_stub
from .e7_e3g_population_quadrature import transition_row, beta_quantiles
from .b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, MODEL, PROFILE, CASE_SHAS
from .b017_build3g2_spatial_emission import reference_spatial, S

SCHEMA='FFBBP_B017_BUILD3G3_FULL_SUPPORT_SPATIAL_ASSEMBLY_V1'
PARENT_SHA='43c5dd4d692d76bc11da53a41a3fea85710debe96c76d9a269dc68703eb19c43'
CASE_C06='C06_B1_unavailable_unscheduled'
CASE_C08='C08_B1_shift_minus025'
PROTOCOL_RELATIVE='evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
N_PARENTS=1058
N_ARCS=1153156
MAX_PARENT_ROWS=1100
DYADIC_BITS=2048
EXPECTED_SPATIAL_CONTEXTS=4818

@lru_cache(maxsize=100000)
def q(x:float)->Q:
    if type(x) not in (float,int) or not isfinite(x):
        raise Refusal('finite issued binary64 coefficient required')
    return Q.from_float(float(x))


def canonical(obj)->bytes:
    return (json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')


def up(x:Q,digits=18)->str:
    if x<0:raise Refusal('negative bound')
    k=-(-(x.numerator*10**digits)//x.denominator)
    return f'{k//10**digits}.{k%10**digits:0{digits}d}'


def key_for(old_core,ids,groups,field,weights):
    oldsites={} if old_core is None else {i:site for i,site,w in old_core[2]}
    return (tuple((i,oldsites[i]) for i in ids if i in oldsites),
            ids,groups,field,weights)


def spatial_kernel_data(model,old_core,ids,groups,field,weights):
    """Source float outputs against outward rational intervals of exact-real law."""
    issued=tuple(model.group.spatial_kernel(old_core,ids,groups,field,weights))
    ideal=reference_spatial(model,old_core,ids,groups,field,weights)
    if set(s for s,v in issued)!=set(ideal) or len(issued)!=len(ideal):
        raise Refusal('source spatial support differs from mathematical support')
    ratios=[];errors=[]
    for sites,src in issued:
        if not 0<src<=1:raise Refusal('source spatial probability not positive')
        lo,hi=ideal[sites]
        if not 0<lo<=hi<=S:raise Refusal('invalid spatial outward interval')
        value=q(src); left=Q(lo,S);right=Q(hi,S)
        ratios.append((left/value,right/value))
        errors.append(max(abs(value-left),abs(value-right)))
    return issued, min(x[0] for x in ratios), max(x[1] for x in ratios), max(errors)


@lru_cache(maxsize=100000)
def dyad(x:float)->tuple[int,int]:
    if type(x) not in (float,int) or not isfinite(x) or x<0:
        raise Refusal('nonnegative source float required')
    n,d=float(x).as_integer_ratio()
    if d & (d-1):raise Refusal('non-dyadic source float')
    return n,d.bit_length()-1


def dprod(*factors:float)->tuple[int,int]:
    n=1;e=0
    for f in factors:
        a,b=dyad(f);n*=a;e+=b
    return n,e


def to_scaled(n:int, e:int)->int:
    if e>DYADIC_BITS:raise Refusal('source factors exceed exact dyadic audit budget')
    return n << (DYADIC_BITS-e)


def _iterate_rows(model,old,spatial_cache,stats):
    """Independently assemble an exact-dyadic row of source-issued primitives.

    Every source-issued factor is interpreted as its exact IEEE-754 dyadic.
    Integer products and sums are exact; no Fraction gcd or float arithmetic.
    """
    oldcore=None if old is None else old[0]
    stub=_base_stub(model.group,oldcore)
    base=model.group.base
    frow=base.field_initial if old is None else base.field_transition[oldcore[0]]
    next_id=0 if old is None else oldcore[1]
    by_child=defaultdict(int)
    draw_by_id={i:beta_quantiles(model,old,i,2) for i in range(2)}
    logical_paths=0
    for field,fp in enumerate(frow):
        if fp<=0:continue
        for survivors,births,pp in base.population_kernel(stub):
            if pp<=0:continue
            ids=tuple(sorted((*survivors,*range(next_id,next_id+births))))
            for event,groups,gp in base.group_kernel(stub,ids):
                if gp<=0:continue
                for drawn in product(*(draw_by_id[i] for i in ids)):
                    ws=tuple(item[0] for item in drawn)
                    wprob=prod(x[1] for x in drawn)  # issued primitive
                    prefix_n,prefix_e=dprod(fp,pp,gp,wprob)
                    key=key_for(oldcore,ids,groups,field,ws)
                    if key not in spatial_cache:
                        spatial_cache[key]=spatial_kernel_data(model,oldcore,ids,groups,field,ws)
                    sites_source=spatial_cache[key][0]
                    for sites,sp in sites_source:
                        core=(field,next_id+births,tuple((i,s,w) for i,s,w in zip(ids,sites,ws)),groups)
                        rows=model.extent_rows(old,core)
                        sp_n,sp_e=dyad(sp)
                        for ext in product(*(tuple(enumerate(row)) for row in rows)):
                            modes=tuple(z for z,p in ext)
                            exprob=prod(p for z,p in ext)
                            if exprob<=0:continue
                            child=(core,tuple(zip(ids,modes)))
                            ex_n,ex_e=dyad(exprob)
                            by_child[child]+=to_scaled(prefix_n*sp_n*ex_n,prefix_e+sp_e+ex_e)
                            logical_paths+=1
    if not by_child or len(by_child)>MAX_PARENT_ROWS:
        raise Refusal('source transition row cardinality outside frozen caps')
    stats['logical_branch_terms']+=logical_paths
    return by_child


def _frozen_source_identity(root):
    p=Path(root)/PROTOCOL_RELATIVE
    if sha256(p.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('original protocol bytes changed')
    cases=[admitted_case(p,CASE_C06),admitted_case(p,CASE_C08)]
    if cases[0][1].model_digest!=MODEL or cases[1][1].model_digest!=MODEL:
        raise Refusal('model identity drift')
    if cases[0][2].to_dict()!=cases[1][2].to_dict():
        raise Refusal('nuisance profile disagreement')
    if cases[0][3][0].to_dict()!=cases[1][3][0].to_dict():
        raise Refusal('first epoch source disagreement')
    return cases[0][1],p


def run(root:Path,*,start_parent=0,stop_parent=None, progress=False):
    model,protocol=_frozen_source_identity(root)
    first=transition_row(model,None,2)
    if len(first)!=N_PARENTS:raise Refusal('wrong initial support size')
    stop_parent=N_PARENTS if stop_parent is None else stop_parent
    if (type(start_parent)is not int or type(stop_parent)is not int
            or not 0<=start_parent<stop_parent<=N_PARENTS):
        raise Refusal('invalid shard boundaries')
    parents=first[start_parent:stop_parent]
    spatial_cache={}; stats={'logical_branch_terms':0}
    r_lo_num=r_lo_den=r_hi_num=r_hi_den=1
    s_lo=s_hi=Q(1)
    max_assembly_int=0;max_spatial=Q(); source_digest=sha256(); assembly_digest=sha256()
    arc_count=0;rows_count=0;worst_row_mass_int=0
    byte_width=(DYADIC_BITS+7)//8
    for row_ix,(old,_) in enumerate(((None,0.),*parents) if start_parent==0 else parents):
        exact=_iterate_rows(model,old,spatial_cache,stats)
        issued=tuple(transition_row(model,old,2))
        if len(issued)!=len(exact) or {s for s,v in issued}!=set(exact):
            raise Refusal('source transition has missing or extra issued path')
        if old is not None:arc_count+=len(issued)
        rows_count+=1
        src_total=0;ideal_total=0
        for state,p in issued:
            if type(p) is not float or not 0<p<=1:raise Refusal('source issued K invalid')
            a,b=dyad(p);issued_int=to_scaled(a,b)
            ref=exact[state]
            if ref<=0 or issued_int<=0:raise Refusal('assembled child probability nonpositive')
            if ref*r_lo_den<r_lo_num*issued_int:
                r_lo_num,r_lo_den=ref,issued_int
            if ref*r_hi_den>r_hi_num*issued_int:
                r_hi_num,r_hi_den=ref,issued_int
            max_assembly_int=max(max_assembly_int,abs(issued_int-ref))
            src_total+=issued_int;ideal_total+=ref
            state_key=sha256(repr(state).encode()).digest()
            source_digest.update(state_key+p.hex().encode()+b'\n')
            assembly_digest.update(state_key+ref.to_bytes(byte_width+1,'big')+b'\n')
        worst_row_mass_int=max(worst_row_mass_int,abs(src_total-ideal_total))
        if progress and row_ix%50==0:print('range',start_parent,stop_parent,'row',row_ix,'arcs',arc_count,'contexts',len(spatial_cache),flush=True)
    r_lo=Q(r_lo_num,r_lo_den);r_hi=Q(r_hi_num,r_hi_den)
    max_assembly=Q(max_assembly_int,2**DYADIC_BITS)

    spatial_digest=sha256();cells=0
    for key,value in sorted(spatial_cache.items(),key=lambda x:repr(x[0])):
        kernel,lo,hi,err=value
        cells+=len(kernel);s_lo=min(s_lo,lo);s_hi=max(s_hi,hi)
        max_spatial=max(max_spatial,err)
        spatial_digest.update(canonical([repr(key),[list(s)+[p.hex()] for s,p in kernel]]))
    if s_lo<=0 or r_lo<=0 or r_hi<r_lo or s_hi<s_lo:
        raise Refusal('nonpositive multiplicative witness')
    lower=upper=tv=None
    return {
        'schema':SCHEMA,'claim':'SOFT_ONLY','classification':'PRIVATE',
        'frozen_parent_dev48_archive_sha256':PARENT_SHA,
        'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
        'cases_sha256':{c:CASE_SHAS[c] for c in (CASE_C06,CASE_C08)},
        'initial_states':len(first),'shard_start_parent':start_parent,'shard_stop_parent':stop_parent,
        'includes_initial_row':start_parent==0,
        'audited_conditional_parent_rows':len(parents),
        'initial_and_conditional_rows_checked':rows_count,
        'conditional_transition_arcs_checked':arc_count,
        'logical_branch_terms':stats['logical_branch_terms'],
        'distinct_spatial_contexts':len(spatial_cache),
        'context_key_hashes':sorted(sha256(repr(k).encode()).hexdigest() for k in spatial_cache),
        'distinct_spatial_probabilities':cells,
        'spatial_source_probability_hex_ledger_sha256':spatial_digest.hexdigest(),
        'issued_transition_hex_ledger_sha256':source_digest.hexdigest(),
        'assembled_dyadic_ledger_sha256':assembly_digest.hexdigest(),
        'assembly_source_vs_exact_issued_primitive_max_abs_error_upper_18dp':up(max_assembly),
        'spatial_source_vs_exact_real_max_abs_error_upper_18dp':up(max_spatial),
        'source_transition_vs_exact_assembly_min_ratio':str(r_lo),
        'source_transition_vs_exact_assembly_max_ratio':str(r_hi),
        'exact_real_spatial_vs_issued_min_ratio':str(s_lo),
        'exact_real_spatial_vs_issued_max_ratio':str(s_hi),
        'two_epoch_common_issued_primitive_hybrid_lower_ratio':str(lower) if lower is not None else None,
        'two_epoch_common_issued_primitive_hybrid_upper_ratio':str(upper) if upper is not None else None,
        'two_epoch_normalized_indexed_path_TV_upper_18dp':up(tv) if tv is not None else None,
        'full_support_checked':False,
        'source_issued_beta_nodes_held_fixed':True,
        'source_issued_population_group_extent_field_factors_held_fixed':True,
        'source_issued_sensor_likelihoods_held_fixed':True,
        'upstream_factor_generation_certified':False,
        'continuous_beta_quadrature_certified':False,
        'real_world_calibration_or_action_authorized':False,
        'github_or_lean_used':False
    }


def merge_shards(shards:list[dict]):
    """Exact-rational interval composition of disjoint, exhaustively checked shards."""
    if not isinstance(shards,list) or not shards:raise Refusal('no shard evidence')
    ordered=sorted(shards,key=lambda s:s.get('shard_start_parent',-1))
    cursor=0;arcs=0;branches=0;rows=0;calls=0
    spatial_hashes=set();all_sha=sha256();max_assembly=Q();max_spatial=Q()
    assembly_lo=assembly_hi=spatial_lo=spatial_hi=Q(1)
    for sh in ordered:
        if (sh.get('schema')!=SCHEMA or sh.get('claim')!='SOFT_ONLY'
            or sh.get('frozen_parent_dev48_archive_sha256')!=PARENT_SHA
            or sh.get('protocol_sha256')!=PROTOCOL_SHA or sh.get('model_sha256')!=MODEL
            or sh.get('profile_sha256')!=PROFILE or sh.get('cases_sha256')!={c:CASE_SHAS[c] for c in (CASE_C06,CASE_C08)}):
            raise Refusal('mixed source identity or scientific claim')
        start=sh.get('shard_start_parent');stop=sh.get('shard_stop_parent')
        if (start!=cursor or type(stop) is not int or stop<=start or stop>N_PARENTS
            or sh.get('includes_initial_row') is not (start==0)
            or sh.get('audited_conditional_parent_rows')!=stop-start
            or sh.get('initial_and_conditional_rows_checked')!=stop-start+int(start==0)
            or sh.get('full_support_checked') is not False):
            raise Refusal('missing, overlapping or fabricated shard range')
        for f in ('upstream_factor_generation_certified','continuous_beta_quadrature_certified',
                  'real_world_calibration_or_action_authorized','github_or_lean_used'):
            if sh.get(f) is not False:raise Refusal('forged scope promotion')
        ctx=sh.get('context_key_hashes')
        if not isinstance(ctx,list) or len(ctx)!=sh.get('distinct_spatial_contexts') or len(set(ctx))!=len(ctx) or any(not isinstance(v,str) or len(v)!=64 for v in ctx):
            raise Refusal('invalid spatial context coverage ledger')
        spatial_hashes.update(ctx)
        a,b=Q(sh['source_transition_vs_exact_assembly_min_ratio']),Q(sh['source_transition_vs_exact_assembly_max_ratio'])
        c,d=Q(sh['exact_real_spatial_vs_issued_min_ratio']),Q(sh['exact_real_spatial_vs_issued_max_ratio'])
        if not (0<a<=1<=b and 0<c<=1<=d):raise Refusal('invalid interval witness')
        assembly_lo=min(assembly_lo,a);assembly_hi=max(assembly_hi,b)
        spatial_lo=min(spatial_lo,c);spatial_hi=max(spatial_hi,d)
        max_assembly=max(max_assembly,Q(sh['assembly_source_vs_exact_issued_primitive_max_abs_error_upper_18dp']))
        max_spatial=max(max_spatial,Q(sh['spatial_source_vs_exact_real_max_abs_error_upper_18dp']))
        for f in ('issued_transition_hex_ledger_sha256','assembled_dyadic_ledger_sha256','spatial_source_probability_hex_ledger_sha256'):
            if not isinstance(sh.get(f),str) or len(sh[f])!=64:raise Refusal('missing shard replay digest')
        all_sha.update(canonical([start,stop,sh['issued_transition_hex_ledger_sha256'],sh['assembled_dyadic_ledger_sha256']]))
        cursor=stop;arcs+=sh['conditional_transition_arcs_checked'];branches+=sh['logical_branch_terms'];rows+=sh['initial_and_conditional_rows_checked'];calls+=sh['distinct_spatial_probabilities']
    if cursor!=N_PARENTS or arcs!=N_ARCS or rows!=N_PARENTS+1:
        raise Refusal('incomplete original finite-q2 support')
    if len(spatial_hashes)!=EXPECTED_SPATIAL_CONTEXTS:
        raise Refusal('not all spatial contexts accounted for')
    lower=(assembly_lo*spatial_lo)**2;upper=(assembly_hi*spatial_hi)**2
    if lower<=0 or upper<lower:raise Refusal('invalid posterior comparison envelope')
    # If unnormalized mass ratio lies in [lower,upper], E|r/E(r)-1|/2 <= (upper-lower)/(2*lower).
    tv=(upper-lower)/(2*lower)
    return {'schema':'FFBBP_B017_BUILD3G3_FULL_SUPPORT_MERGED_V1',
      'claim':'SOFT_ONLY','classification':'PRIVATE','frozen_dev48_sha256':PARENT_SHA,
      'protocol_sha256':PROTOCOL_SHA,'model_sha256':MODEL,'profile_sha256':PROFILE,
      'cases_sha256':{c:CASE_SHAS[c] for c in (CASE_C06,CASE_C08)},
      'source_conditional_parent_rows_covered':N_PARENTS,
      'source_initial_and_conditional_rows_covered':rows,
      'source_conditional_arcs_covered':arcs,
      'source_logical_branch_terms_checked':branches,
      'distinct_spatial_contexts_all_support':len(spatial_hashes),
      'spatial_context_key_hash_union_sha256':sha256(canonical(sorted(spatial_hashes))).hexdigest(),
      'spatial_probability_checks_across_shards_including_repeats':calls,
      'shard_count':len(ordered), 'shard_ranges':[[x['shard_start_parent'],x['shard_stop_parent']] for x in ordered],
      'shard_receipt_sha256s':[sha256(canonical(x)).hexdigest() for x in ordered],
      'source_transition_hex_digest_chain':all_sha.hexdigest(),
      'exact_assembly_ratio_min':str(assembly_lo),'exact_assembly_ratio_max':str(assembly_hi),
      'spatial_exact_real_ratio_min':str(spatial_lo),'spatial_exact_real_ratio_max':str(spatial_hi),
      'max_source_transition_assembly_abs_error_upper_18dp':up(max_assembly),
      'max_source_spatial_abs_error_upper_18dp':up(max_spatial),
      'two_epoch_hybrid_unnormalized_mass_ratio_lower_exact':str(lower),
      'two_epoch_hybrid_unnormalized_mass_ratio_upper_exact':str(upper),
      'two_epoch_hybrid_normalized_path_TV_upper_18dp':up(tv),
      'common_law':'SOURCE_ISSUED_FIELD_POPULATION_GROUP_BETA_Q2_EXTENT_AND_EMISSIONS_WITH_EXACT_DYADIC_ASSEMBLY_AND_EXACT_REAL_SPATIAL',
      'continuous_beta_quadrature_certified':False,
      'upstream_population_group_beta_extent_factor_generation_certified':False,
      'emission_source_factor_error_included':False,
      'real_world_calibration_or_action_authorized':False,
      'github_or_lean_used':False,
      'full_support_covered':True}


def generate_from_shards(paths,out):
    shards=[json.loads(Path(f).read_text()) for f in paths]
    result=merge_shards(shards)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    payload=canonical(result)
    (out/'BUILD3G3_FULL_SPATIAL_AND_ASSEMBLY.json').write_bytes(payload)
    (out/'BUILD3G3_CUSTODY_INDEX.json').write_bytes(canonical({
       'schema':'FFBBP_BUILD3G3_CUSTODY_INDEX_V1','evidence_sha256':sha256(payload).hexdigest(),
       'parent_sha256':PARENT_SHA,'claim':'SOFT_ONLY',
       'continuous_beta_quadrature_certified':False,'full_runtime_posterior_accuracy_established':False,
       'operational_authorization':False}))
    return result


def generate(root,out):
    raise Refusal('full-support proof must use disjoint shard receipts and merge_shards')
