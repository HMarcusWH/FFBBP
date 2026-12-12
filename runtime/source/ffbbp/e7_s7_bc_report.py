"""Reproducible S7 B/C nonalias S5 real-formula identifiability report.

No trained model, generated confirmation cohort or independent calibration.
Every interval refers ONLY to a predeclared one-epoch fixed availability mask.
"""
from __future__ import annotations
import hashlib,json,math
from fractions import Fraction as Q
from itertools import combinations
from .e7_s7_real_interval import as_interval,IR,CertificateRefusal
from .e7_s7_observable_law import check_source_specific_alias_identity
from .e7_s7_s5_nonalias import (
 FAMILIES,MASKS,check_nominal_parameters,source_nonalias_witness,
 symbols_for_mask,ideal_real_one_epoch,total_variation_one_epoch,
)


def _source_one_epoch_record(symbol):
    return [{'epoch':0,'channels':[symbol[0],symbol[1]],
       'physical_probes':[symbol[2],symbol[3]],'environment_probe':symbol[4],
       'calibration_checks':{'physical_probe':[None,None],'environment_probe':[None,None]},
       'reference_audits':{'physical_probe':[None,None],'environment_probe':[None,None]}}]


def verify_against_source(*,terms=30):
    """Binary64 diagnostic ONLY; not interval certification of math.exp itself."""
    from .e7_s5_reference_integrity import likelihoods
    mask=MASKS['ALL_FIVE']
    mx=0.; checked=0; refusal_count=0
    for symbol in symbols_for_mask(mask):
        logs,*_=likelihoods(_source_one_epoch_record(symbol))
        for model,l in zip(FAMILIES,logs):
            numeric=math.exp(l)
            v=ideal_real_one_epoch(model,symbol,terms=terms)
            lo,hi=float(v.low),float(v.high)
            diff=max(lo-numeric,numeric-hi,0.)
            mx=max(mx,abs(numeric-(lo+hi)/2))
            if diff>2e-12:
                refusal_count+=1
            checked+=1
    if refusal_count:
        raise CertificateRefusal('binary64 source/model formula mismatch in first-epoch 5-mark profile')
    return {'status':'PASS_NUMERICAL_DIAGNOSTIC','comparisons':checked,
            'max_abs_difference_vs_enclosure_midpoint':mx,
            'numerical_tolerance':2e-12,
            'mathematical_interval_validity_does_not_follow_from_binary64_agreement':True,
            'source_mechanism_comparison_did_not_use_ORACLE_truth':True}


def check_normalization(*,terms=30):
    cases=[]
    bound=Q(1,10**10)
    for name,mask in MASKS.items():
        symbols=symbols_for_mask(mask)
        for model in FAMILIES:
            total=sum((ideal_real_one_epoch(model,s,terms=terms) for s in symbols),IR.exact(0))
            if not(total.low<=1<=total.high and total.width()<bound):
                raise CertificateRefusal('incomplete/non-normalized model '+model+' '+name)
            cases.append({'mask':name,'family':model,'symbols':len(symbols),
                          'one_in_exact_rational_enclosure':True})
    return {'status':'ALL_CHECKED','families':len(FAMILIES),
            'fixed_mask_types':len(MASKS),'checks':len(cases),'cases':cases,
            'each_mask_normalized_separately':True,
            'missingness_distribution_not_inferred':True}


def run_s7_bc(*, terms=30,digits=12):
    if type(terms) is not int or terms < 24 or terms>60:
        raise CertificateRefusal('only predeclared adequate enclosure Taylor depths admitted')
    pinned=check_nominal_parameters()
    alias=check_source_specific_alias_identity()
    witness=source_nonalias_witness(terms=terms,digits=digits)
    normal=check_normalization(terms=terms)
    source=verify_against_source(terms=terms)
    results={}
    for name,mask in MASKS.items():
        pairs=[]
        # Selected in advance, all with physical_field as one model, plus genuine
        # interaction/sensor and the duplicate source alias as a negative control.
        for a,b in (('physical_field','independent'),('physical_field','interaction_only'),
                    ('physical_field','sensor_nuisance'),('physical_field','field_plus_interaction'),
                    ('field_plus_interaction','independent'),('equiv_field','equiv_sensor')):
            r=total_variation_one_epoch(a,b,mask,terms=terms,digits=digits)
            pairs.append(r)
        results[name]=pairs
    zero_checks=[]
    for name,mask in MASKS.items():
        alias_zero=results[name][-1]
        if alias_zero.get('status')!='EXACT_EQUALITY':
            raise CertificateRefusal('declared source duplicate alias did not match')
        zero_checks.append(name)
    # TV data-processing inequality at fixed first epoch under the projection
    # onto the original Y channels. The full five-mark profile dominates it.
    from fractions import Fraction as Q
    tv_orig=results['ORIGINAL_CHANNELS'][0]['tv'];tv_full=results['ALL_FIVE'][0]['tv']
    if not (Q(tv_full['lower'])>Q(tv_orig['upper'])>0):
        raise CertificateRefusal('projected-to-enriched information inequality diagnostic failed')
    return {'schema':'FFBBP_E7_S7_BC_PINNED_S5_IDEAL_REAL_ONE_EPOCH_CERT_V1',
            'claim':'SOFT_ONLY', 'phase':'E7_S7_BC',
            'source_pinned':pinned,'source_duplicate_alias':alias['status'],
            'nonalias_exact_sign_witness':witness,
            'normalization':normal,
            'independent_binary64_source_parity_diagnostic':source,
            'tv_by_opportunity_mask':results,
            'more_five_mark_information_than_original_two_on_its_own':True,
            'no_long_horizon_tv_claim':True,
            'no_thirteen_mark_tv_claim':True,
            'ideal_real_formula_not_binary64_rounding_proof':True,
            'calibration_witness_marks_all_unavailable':True,
            'source_reference_and_witness_independence_not_certified':True,
            'no_new_CONFIRM_or_scientific_detection':True,
            'no_production_or_causal_real_world_authority':True,
            'new_E3_G_audit':False,
            'taylor_terms':terms,
            'encoded_json_deterministic':True}
