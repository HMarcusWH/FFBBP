"""E7-S8-D: exact finite missingness identification + observational nonidentifiability.

READ-ONLY / SOFT_ONLY. This module CANNOT rehabilitate incomplete S8-B
calibration, determine true physical stimulus labels, authenticate source
operators, or identify a real-world field. Bounds on *realized fractions* of
signed purported correctness are not confidence bounds for a population.
"""
from __future__ import annotations
from fractions import Fraction
from typing import Any
from .common import Refusal
from .e7_s8_b_source_admission import audit_s8b, _bitmap, SENSORS

SCHEMA = 'FFBBP_E7_S8_D_PARTIAL_IDENTIFICATION_V1'


def rational_string(x: Fraction) -> str:
    if not isinstance(x, Fraction):
        raise Refusal('S8D expected an exact rational value')
    return str(x)


def finite_roster_bounds(n: int, observed: int, correct_observed: int) -> dict:
    """Sharp deterministic feasible realized-success fractions with missing data.

    Exactly (n-observed) unobserved binary outcomes can freely be success or
    failure. This says nothing about the iid population parameter or actual
    stimulus authenticity. Covers n>=1 and fully missing / fully observed.
    """
    if any(type(v) is not int for v in (n, observed, correct_observed)) or n < 1 or not (0 <= correct_observed <= observed <= n):
        raise Refusal('S8D invalid finite roster counts')
    missing=n-observed
    return {
        'scheduled': n, 'observed': observed, 'reported_correct_observed': correct_observed,
        'reported_incorrect_observed': observed-correct_observed, 'missing': missing,
        'sharp_realized_lower': rational_string(Fraction(correct_observed,n)),
        'sharp_realized_upper': rational_string(Fraction(correct_observed+missing,n)),
        'observed_correct_fraction_if_observed': rational_string(Fraction(correct_observed,observed)) if observed else None,
        'not_population_confidence_interval': True,
        'not_verified_physical_truth': True,
        'not_conditionally_accepted_by_s8b_if_missing': bool(missing)
    }


def observed_categorical_law(p: Fraction, a: Fraction, b: Fraction) -> dict:
    """Normalized 3-outcome exact law for correctness C and selection R.

    Y~Bernoulli(p), P(R=1|Y=1)=a, P(R=1|Y=0)=b.
    Only C if reported, I if reported, or M if absent is observable.
    Not the physical S5/S8 instrument model, but a distinct exact submodel.
    """
    if any(type(v) is not Fraction or v < 0 or v > 1 for v in (p,a,b)):
        raise Refusal('S8D categorical probabilities require Fraction in [0,1]')
    correct=p*a
    incorrect=(1-p)*b
    missing=p*(1-a)+(1-p)*(1-b)
    if correct+incorrect+missing!=1:
        raise Refusal('S8D selection law normalization failed')
    return {'C':correct,'I':incorrect,'M':missing}


def population_identified_interval(correct_reported: Fraction,
                                   incorrect_reported: Fraction, *,
                                   propensity_a: tuple[Fraction,Fraction] | None = None,
                                   propensity_b: tuple[Fraction,Fraction] | None = None) -> dict:
    """Sharp population p identification in exact iid 3-category selection law.

    For 0<C,I,C+I<1: p in [C, 1-I] when a,b unrestricted in [0,1].
    If externally *assumed* 0<aL<=aU<=1 and 0<bL<=bU<=1, intersect
    p>=C/aU, p<=C/aL, p>=1-I/bL, p<=1-I/bU. This is purely
    mathematical sensitivity analysis; no credibility of assumed envelopes.
    """
    c,i=correct_reported,incorrect_reported
    if any(type(v) is not Fraction for v in (c,i)) or not (0<c<1 and 0<i<1 and c+i<1):
        raise Refusal('S8D positive-cell population profile only; boundary excluded')
    lo,hi=c,1-i
    if (propensity_a is None)!=(propensity_b is None):
        raise Refusal('S8D both propensity envelopes are required together')
    if propensity_a is not None:
        for v in (propensity_a, propensity_b):
            if (type(v) is not tuple or len(v)!=2 or
                any(type(x) is not Fraction for x in v) or
                not (0<v[0]<=v[1]<=1)):
                raise Refusal('S8D invalid externally assumed propensity envelope')
        (a_l,a_u),(b_l,b_u)=propensity_a,propensity_b
        lo=max(lo,c/a_u,1-i/b_l)
        hi=min(hi,c/a_l,1-i/b_u)
    if lo>hi:
        raise Refusal('S8D selection assumptions inconsistent with observable law')
    return {'lower':rational_string(lo),'upper':rational_string(hi),
            'sharp_conditional_on_declared_model':True,
            'external_propensity_envelope_verified':False,
            'physical_source_truth_established':False,
            'population_confidence_interval':False}


def indistinguishable_selection_pair() -> dict:
    """Two different latent correctness and selection laws, identical all horizons.

    The laws are i.i.d. per trial; equality of their normalized observable
    one-trial measures implies equality of every finite observation product.
    The proof is exact rationals, not a numerical finite-horizon test.
    """
    v1={'p':Fraction(1,2),'a':Fraction(4,5),'b':Fraction(1,5)}
    v2={'p':Fraction(4,5),'a':Fraction(1,2),'b':Fraction(1,2)}
    l1=observed_categorical_law(**v1)
    l2=observed_categorical_law(**v2)
    if l1!=l2 or v1['p']==v2['p']:
        raise Refusal('S8D exact nonidentifiability witness failed')
    out=population_identified_interval(l1['C'],l1['I'])
    if out['lower']!='2/5' or out['upper']!='9/10':
        raise Refusal('S8D sharp identification reference mismatch')
    return {
        'schema':'FFBBP_E7_S8_D_EXACT_SELECTION_NONIDENTIFIABILITY_V1',
        'claim':'SOFT_ONLY',
        'physical_law_A':{k:rational_string(v) for k,v in v1.items()},
        'physical_law_B':{k:rational_string(v) for k,v in v2.items()},
        'identical_observable_CIM':{k:rational_string(v) for k,v in l1.items()},
        'real_correctness_prevalence_gap':rational_string(abs(v1['p']-v2['p'])),
        'all_finite_iid_trial_horizons_same_observation_law':True,
        'reason':'equal one-trial categorical measure; independent product at each horizon',
        'population_identified_interval':out,
        'not_a_general_temporal_S5_equivalence_proof':True,
        'not_external_source_authentication':True}


def audit_s8d(records: Any, dossier: Any, trust: Any) -> dict:
    """Signed-roster mathematical diagnostic, NEVER modifies S8-B admission.

    Only call inspection after the S8-B signature/hash and roster validator.
    S8-B's original abstention policy stays binding for any missing trial.
    There is no oracle gain, truth or mechanism read by this function.
    """
    source=audit_s8b(records,dossier,trust)
    result={'schema':SCHEMA,'claim':'SOFT_ONLY','source_s8b_status':source['status'],
            'source_signature_verified':source.get('source_signature_verified',False),
            'physical_truth_certified':False,'real_source_independence_certified':False,
            'real_sensor_calibration_certified':False,'population_iid_claim':False,
            'field_probability':None,'E3G_mechanism_qualified':False,
            'original_s8b_decision_unchanged':True,
            'decision':'ABSTAIN_S8D_MISSING_OR_UNVERIFIED_SOURCE',
            'blocks':[],'mathematical_status':'NO_SIGNED_AUDITABLE_TRIAL_STREAM'}
    if not result['source_signature_verified']:
        return result
    if dossier is None:
        return result
    planned={(b['epoch'],b['sensor']):b for b in dossier['schedule']['blocks']}
    stimuli={(b['epoch'],b['sensor']):b for b in dossier['stimuli']['blocks']}
    captures={(b['epoch'],b['sensor']):b for b in dossier['measurements']['blocks']}
    rows=[]
    for (epoch,sensor),block in sorted(planned.items()):
        if sensor not in SENSORS:
            raise Refusal('S8D unexpected signed sensor block')
        n=block['trials']
        truth=_bitmap(stimuli[(epoch,sensor)]['stimulus_b64'],n,'signed stimulus')
        mask=_bitmap(captures[(epoch,sensor)]['observed_b64'],n,'signed observed')
        ret=_bitmap(captures[(epoch,sensor)]['response_b64'],n,'signed response')
        if ret & ~mask:
            raise Refusal('S8D response inconsistent with signed observation mask')
        k=(mask & ~(truth ^ ret)).bit_count()
        row=finite_roster_bounds(n,mask.bit_count(),k)
        row.update({'epoch':epoch,'sensor':sensor,'trust_status':'SIGNED_BYTES_ONLY',
                    'missingness_mechanism':'UNKNOWN_NOT_INFERRED'})
        rows.append(row)
    result['blocks']=rows
    result['mathematical_status']='SHARP_REALIZED_FRACTION_BOUNDS_FROM_SIGNED_ROSTER_ONLY'
    result['has_missing']=any(x['missing'] for x in rows)
    # Never turn partial identification or no rejection into permission.
    if source['status']=='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER':
        if result['has_missing']:
            raise Refusal('S8D source admission illegally bypassed missing trials')
        result['decision']='REFER_TO_UNCHANGED_S8B_AND_S8C_GATES'
    elif source['status']=='ABSTAIN_MISSING_OR_SELECTED_CALIBRATION_TRIALS':
        if not result['has_missing']:
            raise Refusal('S8D source missingness status conflicts with signed bitmaps')
        result['decision']='ABSTAIN_S8B_MISSING_OR_SELECTED_CALIBRATION_TRIALS'
    else:
        # Preserve all other S8-B refusals and unsupported assumptions, even
        # on nominally complete signed rosters. Partial bounds are not gates.
        result['decision']=source['status']
    return result
