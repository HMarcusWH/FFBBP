"""D9: exhaustive q2 source *emitted-factor* multiplication/merge audit.

No change to the frozen B017/E3/G law or to source transition_row. The
mathematical comparison keeps field/population/group/spatial/extent source
probabilities as exact binary rational numbers. It is intentionally NOT an
interval certificate of their underlying exponential, Beta or Poisson laws.

For the pinned model we establish one unique group event per emitted final
partition, nonzero finite normal input factors, exactly binary q2 quadrature
weights, no omitted combinatorial state, and up to six rounded multiplications
per source arc (five product terms plus one extent-factor multiply). Under
IEEE-754 binary64 round-to-nearest and normal finite intermediates, the
relative error to the exact product of emitted scalars is <= gamma_6.

Science classification SOFT_ONLY / ABSTAIN, including after a successful audit.
"""
from __future__ import annotations
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache
import math
import sys
from .common import Refusal, digest
from .e7_e3g_population_quadrature import transition_row, unit_gauss, beta_quantiles
from .e7_e3g_d4_two_epoch_reference import _admit
from .continuous_influence import _base_stub
from .e7_e3g_d7_second_epoch_certificate import PINNED_MODEL_SHA256, PINNED_PROFILE_SHA256

SCHEMA = 'FFBBP_E7_E3G_D9_SOURCE_EMITTED_FACTOR_PRODUCT_SHARD_V1'
WORLD_COUNT = 1058
TOTAL_SECOND_ARCS = 1153156
U = F(1, 2**53)
GAMMA6 = 6*U/(1-6*U)
MIN_FACTOR = F(1, 2**100)
MIN_INTERMEDIATE = F(1, 2**700)

@lru_cache(maxsize=200000)
def frac(x:float)->F:
    if type(x) is not float or not math.isfinite(x) or x<=0:
        raise Refusal('D9 nonpositive/nonfinite/nonbinary64 source factor')
    return F.from_float(x)


def _platform():
    if not (sys.float_info.radix==2 and sys.float_info.mant_dig==53 and
        sys.float_info.rounds==1 and F.from_float(math.ulp(1.))==F(1,2**52) and
        F.from_float(math.nextafter(1.,2.))==1+F(1,2**52)):
        raise Refusal('D9 requires binary64 round-to-nearest runtime assumptions')


def _source_group_map(base, stub, ids):
    src=base.group_kernel(stub, ids)
    if not src:raise Refusal('D9 source group law unexpectedly empty')
    seen=set(); m={}
    for event,parts,gp in src:
        if parts in seen:
            raise Refusal('D9 source destination collision: group event is not injective')
        seen.add(parts);m[parts]=float(gp)
    return m


def _factor(model, prior, child, spatial, population, grp):
    oldcore=None if prior is None else prior[0]
    core=child[0]
    ids=tuple(x[0] for x in core[2])
    keep=tuple(i for i,site,w in (oldcore[2] if oldcore is not None else ()) if i in ids)
    previous_next=0 if oldcore is None else oldcore[1]
    births=core[1]-previous_next
    if births<0 or (keep,births) not in population or ids!=tuple(sorted(keep+tuple(range(previous_next,previous_next+births)))):
        raise Refusal('D9 unsupported population event or semantic origin')
    if (ids,core[3]) not in grp:
        raise Refusal('D9 unrecognized unique group event')
    field_probs=model.group.base.field_initial if prior is None else model.group.base.field_transition[oldcore[0]]
    fields=field_probs[core[0]]
    weights=tuple(x[2] for x in core[2]); sites=tuple(x[1] for x in core[2])
    sp=spatial[(ids,core[3],core[0],weights)][sites]
    ext_rows=model.extent_rows(prior,core)
    extent_factors=tuple(float(row[mode]) for (_,mode),row in zip(child[1],ext_rows))
    if len(extent_factors)!=len(ids):raise Refusal('D9 extent/source live count mismatch')
    factors=(float(fields),population[(keep,births)],grp[(ids,core[3])],float(F(1,4)**len(ids)),float(sp),*extent_factors)
    if any(frac(f)<MIN_FACTOR or frac(f)>2 for f in factors):
        raise Refusal('D9 normal-operation factor guard violated')
    exact=F(1)
    for p in factors:exact*=frac(p)
    if not MIN_INTERMEDIATE<exact<=F(2**10):
        raise Refusal('D9 normal-operation product floor/ceiling not proved')
    return exact,factors


def audit_span(model,profile,epochs,start,stop,*,max_parents=128):
    _platform()
    _admit(model,profile,epochs,2)
    if model.model_digest!=PINNED_MODEL_SHA256 or digest(profile.to_dict())!=PINNED_PROFILE_SHA256:
        raise Refusal('D9 model/profile identity not source frozen')
    if type(start) is not int or type(stop) is not int or not 0<=start<stop<=WORLD_COUNT or stop-start>max_parents:
        raise Refusal('D9 bounded nonempty contiguous first-parent span required')
    nodes,weights=unit_gauss(2)
    if not (len(nodes)==2 and weights==(0.5,0.5) and nodes[0]<nodes[1]):
        raise Refusal('D9 requires exactly representable q2 quadrature weights')
    first=transition_row(model,None,2)
    if len(first)!=WORLD_COUNT:raise Refusal('D9 source q2 first-grid cardinality changed')
    max_rel=F(0);max_abs=F(0);max_row_L1=F(0);min_p=None;min_fac=F(2);max_fac=F(0)
    entries=expected_entries=0; spatial_unique=0; positive_worlds=0
    records=[];strata=set();witnesses=[]
    witness_parents={0,17,121,255,383,529,743,895,1001,1057}
    for index in range(start,stop):
        prior=first[index][0]
        stub=_base_stub(model.group,prior[0]);base=model.group.base
        pop={(tuple(keep),nb):float(p) for keep,nb,p in base.population_kernel(stub)}
        if not pop:raise Refusal('D9 missing population transitions')
        gmap={}; predicted=0
        frow=base.field_transition[prior[0][0]]
        nonzero_fields=sum(1 for p in frow if p>0)
        for (keep,births),pp in pop.items():
            nextid=prior[0][1]
            ids=tuple(sorted(keep+tuple(range(nextid,nextid+births))))
            groups=_source_group_map(base,stub,ids)
            for part,gp in groups.items():gmap[(ids,part)]=gp
            count=len(ids)
            # 4 source q2 W nodes per entity, two sites and two extents.
            predicted += nonzero_fields*len(groups)*(4*2*2)**count
        row=transition_row(model,prior,2)
        if len(row)!=predicted:
            raise Refusal(f'D9 missing/merged/zero source outputs: parent={index} expected={predicted} found={len(row)}')
        expected_entries+=predicted;entries+=len(row)
        spat={};saw=set();pr_quant={}
        local_max_rel=F(0);local_max_abs=F(0);local_L1=F(0)
        witness_positions={0,len(row)//3,(2*len(row))//3,len(row)-1} if index in witness_parents else set()
        for arc_index,(child,hat) in enumerate(row):
            core=child[0]
            ids=tuple(x[0] for x in core[2]);ws=tuple(x[2] for x in core[2]);grp=core[3]
            for (identifier,site,w) in core[2]:
                if identifier not in pr_quant:
                    pr_quant[identifier]={pair for pair,weight in beta_quantiles(model,prior,identifier,2) if weight==0.25}
                    if len(pr_quant[identifier])!=4:
                        raise Refusal('D9 q2 Beta nodes not unique with exact quarter mass')
                if w not in pr_quant[identifier]:
                    # The previous check is componentwise, not a false claim of independence of W choices.
                    raise Refusal('D9 source emitted W not a source Beta node')
            key=(ids,grp,core[0],ws)
            if key not in spat:
                srow=model.group.spatial_kernel(prior[0],ids,grp,core[0],ws)
                if len(srow)!=(base.site_count**len(ids)):
                    raise Refusal('D9 spatial support not complete')
                spat[key]=dict(srow); spatial_unique+=1
            exact,factors=_factor(model,prior,child,spat,pop,gmap)
            raw=frac(float(hat))
            err=abs(raw-exact)
            relative=err/exact
            if relative>GAMMA6:
                raise Refusal('D9 six-multiplication roundoff bound was violated')
            local_L1+=err
            if arc_index in witness_positions:
                witnesses.append({'parent_index':index,'child_index':arc_index,'source_binary64':float(hat),'emitted_factors_binary64':list(factors),'exact_factor_product':str(exact),'source_absolute_error':str(err)})
            local_max_rel=max(local_max_rel,relative);local_max_abs=max(local_max_abs,err)
            for f in factors:min_fac=min(min_fac,frac(f));max_fac=max(max_fac,frac(f))
            min_p=raw if min_p is None else min(min_p,raw)
            if len(ids)==2:positive_worlds+=1
            strata.add((core[0],len(ids),any(len(g)>1 for g in grp)))
        max_rel=max(max_rel,local_max_rel);max_abs=max(max_abs,local_max_abs);max_row_L1=max(max_row_L1,local_L1)
        records.append({'index':index,'arcs':len(row),'unique_spatial':len(spat),
                        'max_relative_error_display':float(local_max_rel),
                        'row_L1_emitted_factor_error_display':float(local_L1)})
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_MARKED_AND_CONTINUUM_CERTIFICATE_INCOMPLETE',
      'scope':'BINARY64_PRODUCTS_EXACT_EMITTED_FACTORS_Q2_T2','parent_begin':start,'parent_end_exclusive':stop,
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'parent_count':stop-start,'arcs_checked':entries,'expected_legal_arcs':expected_entries,
      'distinct_spatial_conditionals_reconstructed':spatial_unique,'two_entity_arcs_checked':positive_worlds,
      'max_relative_source_vs_exact_product':str(max_rel),'max_abs_source_vs_exact_product':str(max_abs),
      'max_conditional_row_L1_source_vs_exact_product':str(max_row_L1),
      'min_source_arc_exact':str(min_p),'min_source_factor_exact':str(min_fac),
      'max_source_factor_exact':str(max_fac),'max_relative_theorem_gamma6_exact':str(GAMMA6),
      'structural_categories':sorted([list(x) for x in strata]),'parents':records,
      'arithmetic_witnesses':witnesses,
      'all_arc_product_rounding_bound_at_emitted_factors':True,
      'group_event_collisions_in_frozen_model':0,
      'floating_w_quantile_perturbation_covered':False,
      'underlying_population_group_spatial_likelihood_transcendental_errors_covered':False,
      'marked_two_epoch_gaussian_poisson_likelihood_covered':False,
      'complete_evidence_and_posterior_accumulation_covered':False,
      'continuous_W_integration_bias_covered':False}


def merge(parts,model,profile,epochs):
    if not isinstance(parts,list) or not parts:raise Refusal('D9 no component shards')
    ordered=sorted(parts,key=lambda p:p.get('parent_begin',-1))
    nxt=0; total=0; parent_num=0
    maxkeys=('max_relative_source_vs_exact_product','max_abs_source_vs_exact_product','max_conditional_row_L1_source_vs_exact_product')
    maxv={k:F(0) for k in maxkeys};mins={'min_source_arc_exact':None,'min_source_factor_exact':None};maxfactor=F(0)
    spatial=two=0;strata=set()
    for p in ordered:
        if p.get('schema')!=SCHEMA or p.get('scope')!='BINARY64_PRODUCTS_EXACT_EMITTED_FACTORS_Q2_T2' or p.get('claim')!='SOFT_ONLY':
            raise Refusal('D9 foreign or unbounded input shard')
        if p.get('model_sha256')!=model.model_digest or p.get('profile_sha256')!=digest(profile.to_dict()) or p.get('observations_sha256')!=digest([x.to_dict() for x in epochs]):
            raise Refusal('D9 incompatible source/model/observations shard')
        if p['parent_begin']!=nxt or not 0<p['parent_end_exclusive']-nxt<=128 or p['parent_end_exclusive']>WORLD_COUNT:
            raise Refusal('D9 shards gap, overlap or oversized')
        if p['parent_count']!=p['parent_end_exclusive']-nxt or len(p['parents'])!=p['parent_count'] or any(d['index']!=j for j,d in enumerate(p['parents'],nxt)):
            raise Refusal('D9 missing parent ledger')
        if not p.get('all_arc_product_rounding_bound_at_emitted_factors') or p.get('complete_evidence_and_posterior_accumulation_covered') is not False:
            raise Refusal('D9 prohibited promotion from product certificate')
        if F(p['max_relative_source_vs_exact_product'])>GAMMA6:
            raise Refusal('D9 shard outside six-op bound')
        if p['arcs_checked']!=p['expected_legal_arcs'] or p['arcs_checked']!=sum(d['arcs'] for d in p['parents']):
            raise Refusal('D9 incomplete arc coverage')
        for k in maxv:maxv[k]=max(maxv[k],F(p[k]))
        for k in mins:
            v=F(p[k]);mins[k]=v if mins[k] is None else min(v,mins[k])
        maxfactor=max(maxfactor,F(p['max_source_factor_exact']))
        total+=p['arcs_checked'];parent_num+=p['parent_count']
        spatial+=p['distinct_spatial_conditionals_reconstructed'];two+=p['two_entity_arcs_checked']
        for x in p['structural_categories']:strata.add(tuple(x))
        nxt=p['parent_end_exclusive']
    if nxt!=WORLD_COUNT or parent_num!=WORLD_COUNT or total!=TOTAL_SECOND_ARCS:
        raise Refusal('D9 incomplete 1,058-parent/1,153,156-arc bank')
    if mins['min_source_factor_exact']<MIN_FACTOR or mins['min_source_arc_exact']<MIN_INTERMEDIATE or maxfactor>2:
        raise Refusal('D9 normal finite path guard failed')
    return {'schema':'FFBBP_E7_E3G_D9_COMPLETE_T2_EMITTED_FACTOR_PRODUCT_LEDGER_V1',
     'claim':'SOFT_ONLY','decision':'ABSTAIN_NO_GAUSSIAN_OR_POSTERIOR_FULL_CERTIFICATE',
     'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
     'observations_sha256':digest([x.to_dict() for x in epochs]),
     'all_T2_first_parents':parent_num,'all_T2_source_arcs_verified':total,
     'all_source_emitted_factors_compared_as_exact_binary_rationals':True,
     'source_group_event_final_partition_collision_count':0,
     'max_relative_source_product_error':str(maxv['max_relative_source_vs_exact_product']),
     'max_absolute_source_product_error':str(maxv['max_abs_source_vs_exact_product']),
     'max_row_L1_source_product_error':str(maxv['max_conditional_row_L1_source_vs_exact_product']),
     'source_unrounded_exact_emitted_factor_product_roundoff_gamma6':str(GAMMA6),
     'minimum_emitted_source_arc':str(mins['min_source_arc_exact']),
     'minimum_emitted_source_factor':str(mins['min_source_factor_exact']),
     'maximum_emitted_source_factor':str(maxfactor),
     'spatial_conditional_rebuilds':spatial,'two_live_entity_arcs':two,
     'structural_categories':[list(x) for x in sorted(strata)],
     'shard_coverage':[(p['parent_begin'],p['parent_end_exclusive']) for p in ordered],
     'source_rounding_to_exact_emitted_factors_only':True,
     'source_transcendental_error_included':False,
     'inverse_beta_quantile_error_included':False,
     'all_gaussian_poisson_mark_likelihood_error_included':False,
     'two_epoch_posterior_accumulation_error_included':False,
     'continuous_W_model_error_included':False,
     'physical_or_operational_qualification':False}
