"""Typed S7 claim/bound admission; every numerical-only result is nonpromoting."""
from __future__ import annotations
from fractions import Fraction as F
from .e7_s7_automaton import probability_forward, rational_string, ScopeRefusal

VALID_STATUSES={
 'EXACT_EQUALITY','PROVED_DISTINCT_BY_OBSERVABLE_WITNESS',
 'SOURCE_CONDITIONAL_ALL_HORIZON_ALIAS_IDENTITY','RIGOROUS_BOUND',
 'NUMERIC_DIAGNOSTIC_ONLY','NOT_PROVED','BOUND_UNAVAILABLE',
 'OUT_OF_SCOPE','RESOURCE_EXHAUSTED',
}


def finite_event_tv_lower(a,b,observations):
    """Event difference lower-bounds total variation; NEVER upper-bounds it."""
    if a.measure!=b.measure or a.symbols!=b.symbols:
        return {'status':'OUT_OF_SCOPE','reason':'MEASURE_MISMATCH'}
    pa=probability_forward(a,observations)
    pb=probability_forward(b,observations)
    return {'status':'RIGOROUS_BOUND','direction':'LOWER',
            'horizon':len(observations),'witness':[list(y) for y in observations],
            'probability_a':rational_string(pa),'probability_b':rational_string(pb),
            'TV_lower':rational_string(abs(pa-pb)),
            'scope':'THIS_FIXED_EVENT_ON_ITS_DECLARED_OBSERVATION_INTERFACE',
            'is_a_full_law_TV_upper_bound':False}


def assert_bound_direction(result, requested):
    if requested not in ('LOWER','UPPER'):
        raise ScopeRefusal('invalid bound direction')
    if result.get('status')!='RIGOROUS_BOUND' or result.get('direction')!=requested:
        raise ScopeRefusal('WITNESS_LOWER_BOUND_CANNOT_BE_UPPER_OR_GENERAL_IMPOSSIBILITY')
    return True


def no_detector_advantage_claim(tv_upper, sensitivity, false_positive_rate):
    """Enforce P(A)<=Q(A)+TV; only with already valid comparable upper bound."""
    if tv_upper.get('status')!='RIGOROUS_BOUND' or tv_upper.get('direction')!='UPPER':
        return {'status':'BOUND_UNAVAILABLE','reason':'NO_VALID_TV_UPPER'}
    upper_str=tv_upper['total_variation_upper']
    upper=F(upper_str)
    sens,fp=F(sensitivity),F(false_positive_rate)
    if not (0 <= sens <=1 and 0 <= fp <=1 and 0 <= upper <=1):
        raise ScopeRefusal('invalid rates')
    return {'status':'RIGOROUS_BOUND','direction':'UPPER',
            'max_sensitivity_given_false_positive_bound':rational_string(min(F(1),fp+upper)),
            'inequality_P_field_event_le_Q_null_event_plus_TV':True,
            'observed_input_sensitivity':rational_string(sens),
            'exceeds_bound':bool(sens>fp+upper),
            'not_a_real_world_rate_guarantee':True}
