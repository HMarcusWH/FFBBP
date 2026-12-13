"""D10 exact-rational, complete FIRST epoch q2 source-arithmetic certificate.

Compares all 1,058 emitted binary64 B017 initial-world weights against
outward rational enclosures of the same ideal-real *finite-grid* physical
model at the SOURCE-EMITTED influence coordinates W. The underlying Beta CDF
error, continuous-W quadrature bias, marked likelihood and posterior floating
arithmetic are deliberately not certified here.
"""
from __future__ import annotations
from fractions import Fraction as F
from functools import lru_cache
import math
from .common import Refusal, digest
from .continuous_influence import _base_stub
from .e7_e3g_population_quadrature import transition_row,beta_quantiles
from .e7_e3g_d4_two_epoch_reference import _admit
from .e7_e3g_d6_structural_factor_certificate import _population_reference,_group_reference,_spatial_reference
from .e7_e3g_d_gaussian_interval import outward
from .e7_e3g_d7_second_epoch_certificate import PINNED_MODEL_SHA256,PINNED_PROFILE_SHA256
from .e7_e3g_d9_product_ledger import _platform,frac,_factor,_source_group_map,GAMMA6

SCHEMA='FFBBP_E7_E3G_D10_COMPLETE_FIRST_EPOCH_SOURCE_ARITHMETIC_V1'
WORLD_COUNT=1058
FROZEN_Q=2
BOUND_CAP=F(1,10**10)


def audit_first_epoch(model,profile,epochs):
    _platform()
    _admit(model,profile,epochs,FROZEN_Q)
    if model.model_digest!=PINNED_MODEL_SHA256 or digest(profile.to_dict())!=PINNED_PROFILE_SHA256:
        raise Refusal('D10 source profile/model not the frozen B017 E3G fixture')
    first=transition_row(model,None,FROZEN_Q)
    if len(first)!=WORLD_COUNT:raise Refusal('D10 initial source grid changed or truncated')
    base=model.group.base
    stub=_base_stub(model.group,None)
    pop_source={(tuple(k),int(n)):float(p) for k,n,p in base.population_kernel(stub)}
    pop_ideal=_population_reference(base,stub)
    if set(pop_source)!=set(pop_ideal):raise Refusal('D10 initial population support differs')
    groups_source={};groups_ideal={}
    for (keep,births) in pop_source:
        ids=tuple(range(births))
        gm=_source_group_map(base,stub,ids)
        reference=_group_reference(base,stub,ids)
        by_dest={}
        for (event,parts),value in reference.items():
            if parts in by_dest:raise Refusal('D10 ideal group event destination collision')
            by_dest[parts]=value
        if set(gm)!=set(by_dest):raise Refusal('D10 group source/ideal support differs')
        groups_source.update({(ids,part):prob for part,prob in gm.items()})
        groups_ideal.update({(ids,part):prob for part,prob in by_dest.items()})
    spatial={}; spatial_ideal={}; beta_cache={}
    abs_total=F(0); error_product=F(0); lowmass=F(0);himass=F(0);hatmass=F(0)
    maximum=F(0); max_product=F(0);seen=set();witness=[];categories=set()
    witness_set={0,1,17,121,255,383,529,743,895,1057}
    for idx,(child,source_p) in enumerate(first):
        core=child[0]
        field,nextid,entities,parts=core
        ids=tuple(v[0] for v in entities)
        sites=tuple(v[1] for v in entities)
        ws=tuple(v[2] for v in entities)
        if ids!=tuple(range(nextid)) or len(ids)!=nextid or len(ids)>2:
            raise Refusal('D10 unexpected initial-birth ordinal semantics')
        if any(type(z)!=float or not math.isfinite(z) for w in ws for z in w):
            raise Refusal('D10 nonbinary-finite quantile')
        for ident,w in zip(ids,ws):
            if ident not in beta_cache:
                choices=beta_quantiles(model,None,ident,2)
                if len(choices)!=4 or any(F.from_float(q)!=F(1,4) for _,q in choices):
                    raise Refusal('D10 q2 first Beta quadrature not 4 exact quarters')
                beta_cache[ident]={tuple(q) for q,p in choices}
            if w not in beta_cache[ident]:raise Refusal('D10 W is not a source q2 birth quantile')
        if (ids,parts) not in groups_ideal:raise Refusal('D10 missing group support')
        if ((),nextid) not in pop_source:raise Refusal('D10 missing capped Poisson birth count')
        k=(ids,parts,field,ws)
        if k not in spatial:
            spatial[k]=dict(model.group.spatial_kernel(None,ids,parts,field,ws))
            spatial_ideal[k]=_spatial_reference(base,None,ids,parts,field,ws)
            if set(spatial[k])!=set(spatial_ideal[k]):raise Refusal('D10 initial spatial support disagreement')
        if sites not in spatial[k]:raise Refusal('D10 missing sites')
        if any(len(v[2])!=2 for v in entities):raise Refusal('D10 influence dimension mismatch')
        extent=F(1)
        rows=model.extent_rows(None,core)
        if len(rows)!=len(ids) or len(child[1])!=len(ids):raise Refusal('D10 extent cardinality mismatch')
        for (ident,mode),r in zip(child[1],rows):
            if ident not in ids or type(mode)!=int or not 0<=mode<len(r):raise Refusal('D10 extent assignment invalid')
            extent*=frac(float(r[mode]))
        factor=frac(float(base.field_initial[field]))*groups_ideal[(ids,parts)]*F(1,4)**len(ids)*extent
        plo,phi=pop_ideal[((),nextid)]
        slo,shi=spatial_ideal[k][sites]
        lo,hi=outward((factor*plo*slo,factor*phi*shi))
        if not 0<=lo<=hi<=1:raise Refusal('D10 ideal initial probability enclosure invalid')
        emitted=frac(float(source_p))
        err=max(abs(emitted-lo),abs(emitted-hi))
        if err>BOUND_CAP:raise Refusal('D10 initial source probability error too large')
        exactprod,_=_factor(model,None,child,spatial,pop_source,groups_source)
        producterr=abs(emitted-exactprod)
        if producterr/exactprod>GAMMA6:
            raise Refusal('D10 source first-epoch multiply violates gamma6')
        if child in seen:raise Refusal('D10 duplicated q2 initial world')
        seen.add(child)
        abs_total+=err;error_product+=producterr;hatmass+=emitted
        lowmass+=lo;himass+=hi
        maximum=max(maximum,err);max_product=max(max_product,producterr)
        categories.add((field,len(ids),any(len(g)==2 for g in parts)))
        if idx in witness_set:
            witness.append({'index':idx,'state':child,'emitted':float(source_p),
                   'ideal_interval_exact':[str(lo),str(hi)],'abs_error_upper_exact':str(err)})
    # Source literal binary field/extent coefficients sum slightly above one
    # as exact rationals; DO NOT silently normalize or claim exact unit mass.
    if len(seen)!=WORLD_COUNT or abs_total>BOUND_CAP or max(abs(lowmass-1),abs(himass-1))>BOUND_CAP:
        raise Refusal('D10 first epoch coverage, mass, or precision failure')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_NOT_FULL_POSTERIOR_CERTIFICATE',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'source_first_epoch_states':len(first),'first_epoch_unique_worlds':len(seen),
       'initial_distinct_spatial_rows':len(spatial),
       'source_support_complete_for_q2':True,'exact_q2_beta_grid_mass_per_entity':str(F(1,4)),
       'first_epoch_initial_probability_L1_error_upper_exact':str(abs_total),
       'first_epoch_initial_probability_L1_error_upper_display':float(abs_total),
       'max_one_initial_probability_absolute_error_upper_exact':str(maximum),
       'first_epoch_source_multiply_L1_error_exact':str(error_product),
       'max_one_initial_multiply_absolute_error_exact':str(max_product),
       'source_first_epoch_binary_rational_mass_exact':str(hatmass),
       'ideal_first_epoch_total_mass_lower_exact':str(lowmass),
       'ideal_first_epoch_total_mass_upper_exact':str(himass),
       'literal_source_binary_coefficient_mass_exactly_one':lowmass==himass==1,
       'original_model_categorical_strata':[list(x) for x in sorted(categories)],
       'witnesses':witness,
       'all_real_probability_endpoints_are_outward_Fraction_enclosures':True,
       'source_emitted_W_fixed_to_binary_rational':True,
       'beta_quantile_rounding_or_continuous_W_bias_bounded':False,
       'marked_likelihood_rounding_bounded':False,
       'posterior_source_accumulation_rounding_bounded':False,
       'physical_or_operational_claim_allowed':False}
