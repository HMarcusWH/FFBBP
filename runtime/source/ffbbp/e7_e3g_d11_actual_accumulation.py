"""D11 a-posteriori exact dyadic replay of the D4 two-epoch fsum numerics.

For a single frozen observation record, compute (a) actual nested Python
floating multiplication + math.fsum, and (b) exact integer/dyadic sums of
source-emitted p, K, Janossy scalars. Certifies only categorical coordinates
that the source D4 routine actually publishes, conditional on emission-cache
parity with source. Neither an independent model oracle nor a W-continuum
posterior bound.
"""
from __future__ import annotations
from fractions import Fraction as F
from math import fsum,isfinite
from .common import Refusal,digest
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_d4_two_epoch_reference import _admit
from .e7_e3g_d11_mark_catalog import (_validate_index,world_emission_signature,recursive_tuple,
    PARENT_STATES,ARCS,PINNED_OBSERVATIONS_SHA256)
from .e7_e3g_selected_gaussian import selected_epoch_likelihood

SCHEMA='FFBBP_D11_ACTUAL_TWO_EPOCH_NESTED_FSUM_DYADIC_AUDIT_V1'
K=1200

def _dyad(x):
    if not isfinite(x) or x<0:raise Refusal('D11 dyadic audit rejects invalid source float')
    if x==0:return (0,0)
    a,b=float(x).as_integer_ratio()
    e=b.bit_length()-1
    if b!=(1<<e) or e>K//3:raise Refusal('D11 dyadic exponent outside strict exact ledger')
    return a,e


def _float_cache(model,profile,epochs,index):
    c=[];counts=[]
    for epoch,entries in enumerate(index['entries']):
        d={}
        for rec in entries:
            for row in rec['source_order_representative_worlds']:
                w=recursive_tuple(row);sig=world_emission_signature(w,False)
                v=selected_epoch_likelihood(model,w,epochs[epoch],profile,'A')
                if sig in d and d[sig]!=v:raise Refusal('D11 same emission order emitted different source value')
                d[sig]=v
        c.append(d);counts.append(len(d))
    if counts!=index['source_order_counts']:raise Refusal('D11 source order cache incomplete')
    return c


def audit_nested_fsum(model,profile,epochs,index,mark):
    _admit(model,profile,epochs,2);_validate_index(index)
    if mark.get('all_source_emission_signatures_covered') is not True or mark.get('index_content_sha256')!=index['index_content_sha256'] or mark.get('observations_sha256')!=PINNED_OBSERVATIONS_SHA256:
        raise Refusal('D11 complete independent mark audit required')
    cache=_float_cache(model,profile,epochs,index)
    first=transition_row(model,None,2)
    if len(first)!=PARENT_STATES:raise Refusal('D11 first source state cardinality drift')
    sums={k:[] for k in ('evidence','alive','two','grouped','field1')}
    exact={k:0 for k in sums}
    dyad_cache={}
    def coeff(f):
        k=float(f)
        if k not in dyad_cache:dyad_cache[k]=_dyad(k)
        return dyad_cache[k]
    arcs=0
    for old,p in first:
        l0=cache[0][world_emission_signature(old,False)]
        (an,ae),(bn,be)=coeff(p),coeff(l0)
        source_p0=p*l0
        row=transition_row(model,old,2);arcs+=len(row)
        if arcs>ARCS:raise Refusal('D11 excess transition arcs')
        rowvals={k:[] for k in sums}
        for new,tr in row:
            l1=cache[1][world_emission_signature(new,False)]
            (cn,ce),(dn,de)=coeff(tr),coeff(l1)
            shift=K-(ae+be+ce+de)
            if shift<0:raise Refusal('D11 exact dyadic denominator exceeds declared bit budget')
            term=(an*bn*cn*dn)<<shift
            n=len(new[0][2]);grouped=any(len(g)==2 for g in new[0][3]);field1=(new[0][0]==1)
            tags={'evidence':True,'alive':n>0,'two':n==2,'grouped':grouped,'field1':field1}
            z=tr*l1
            for k,include in tags.items():
                if include:
                    exact[k]+=term;rowvals[k].append(z)
                else:rowvals[k].append(0.0)
        for k in sums:
            sums[k].append(source_p0*fsum(rowvals[k]))
    if arcs!=ARCS:raise Refusal('D11 incomplete dyadic transition arcs')
    actual={k:fsum(v) for k,v in sums.items()}
    if not isfinite(actual['evidence']) or actual['evidence']<=0 or exact['evidence']<=0:
        raise Refusal('D11 nonpositive evidence denominator')
    results={}
    for k in ('alive','two','grouped','field1'):
        emitted=actual[k]/actual['evidence']
        ideal=F(exact[k],exact['evidence'])
        error=abs(F.from_float(emitted)-ideal)
        if not isfinite(emitted) or not 0<=emitted<=1 or error>F(1,10**9):
            raise Refusal('D11 actual source posterior coordinate not auditable')
        results[k]={'source_binary64_posterior':emitted,
            'source_binary64_exact_dyadic_factor_posterior_error_upper_exact':str(error),
            'source_binary64_exact_dyadic_factor_posterior_error_upper_display':float(error),
            'unrounded_exact_dyadic_posterior_value_display':float(ideal)}
    evidence_error=abs(F.from_float(actual['evidence'])-F(exact['evidence'],2**K))
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_W_AND_CONTINUOUS_FIELD_BIAS_NOT_CERTIFIED',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([e.to_dict() for e in epochs]),
       'first_states':len(first),'second_epoch_arcs':arcs,
       'all_ordered_emission_signature_cache_lengths':[len(c) for c in cache],
       'fixed_exact_dyadic_denominator_bit_count':K,
       'source_numeric_evidence':actual['evidence'],
       'exact_dyadic_source_factor_evidence_display':float(F(exact['evidence'],2**K)),
       'source_binary64_nested_fsum_evidence_absolute_error_upper_exact':str(evidence_error),
       'source_binary64_nested_fsum_evidence_absolute_error_upper_display':float(evidence_error),
       'source_posterior_coordinate_errors':results,
       'source_likelihood_marked_float_rounding_included_in_separate_D11_mark_bound':True,
       'source_full_trajectory_event_posterior_reported':False,
       'continuous_W_integration_error_included':False,
       'inverse_beta_node_perturbation_included':False,
       'real_sensor_calibration':False}
