"""R7.0: frozen, H-only, single-physical-epoch conditional continuous-Gaussian law.

Exact two-sensor point detection with one prior Bernoulli, unbounded PPP prior,
Gaussian continuous object states and one shared Gaussian nuisance.  No claim of
full trajectory-PMBM, G/C/O coupling, continuous-time clocks or real data.
"""
from __future__ import annotations
import hashlib
import json
import math
from typing import Any

SCHEMA = 'FFBBP_P1P2_R7H_SINGLE_EPOCH_CONDITIONAL_GAUSSIAN_V1'
PROFILE_ID = 'P1P2_R7H_POINT_PPP_BERNOULLI_SHARED_GAUSSIAN_ONE_EPOCH_SYNTHETIC'
MODEL_ID = 'FFBBP_P1P2_R7_H_POINT_GAUSSIAN_MARKED_SET_V1'
DECISION = 'PRIVATE_SOFT_ONLY_REFERENCE_NOT_REGISTERED_FOR_RUNTIME'
RELEASE = 'DENY_FULL_RELEASE'
SENSORS = ('H0', 'H1')
SENSOR_KEYS = {'status', 'detection_prob', 'clutter_rate', 'clutter_mean',
               'clutter_sd', 'mark_sd', 'state_gain', 'field_gain',
               'nuisance_gain'}
PARAM_KEYS = {'ppp_rate', 'bernoulli_existence', 'ppp_state_mean',
              'ppp_state_sd', 'bernoulli_state_mean', 'bernoulli_state_sd',
              'shared_nuisance_sd'}


class Refusal(ValueError):
    pass


def canonical(x: Any) -> bytes:
    return json.dumps(x, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode('utf-8')


def digest(x: Any) -> str:
    return hashlib.sha256(canonical(x)).hexdigest()


def _number(v: Any, name: str, low: float | None = None,
            high: float | None = None, strict_low: bool = False) -> float:
    if type(v) not in (int, float) or not math.isfinite(v):
        raise Refusal('R7_NONFINITE_OR_NONNUMERIC:' + name)
    x = float(v)
    if low is not None and ((x <= low) if strict_low else (x < low)):
        raise Refusal('R7_OUT_OF_SUPPORT:' + name)
    if high is not None and x > high:
        raise Refusal('R7_OUT_OF_SUPPORT:' + name)
    return x


def validate(raw: Any) -> dict:
    if type(raw) is not dict or set(raw) != {'schema', 'profile_id', 'model_id',
                                             'source_class', 'physical_epochs',
                                             'clock_model', 'field_prior',
                                             'parameters', 'sensors', 'observations'}:
        raise Refusal('R7_CASE_SCHEMA_FIELDS')
    if (raw['schema'] != SCHEMA or raw['profile_id'] != PROFILE_ID or
        raw['model_id'] != MODEL_ID or raw['source_class'] != 'SYNTHETIC_ONLY' or
        raw['physical_epochs'] != [0] or raw['clock_model'] != 'EXACT_EPOCH_0'):
        raise Refusal('R7_UNSUPPORTED_MODEL_OR_TIME_PROFILE')
    if type(raw['parameters']) is not dict or set(raw['parameters']) != PARAM_KEYS:
        raise Refusal('R7_PARAMETER_SCHEMA')
    q = raw['parameters']
    for name in ('ppp_rate', 'bernoulli_existence'):
        _number(q[name], name, 0.0, 1.0 if name == 'bernoulli_existence' else 2.0)
    for name in ('ppp_state_sd', 'bernoulli_state_sd', 'shared_nuisance_sd'):
        _number(q[name], name, 1e-3, 3.0)
    for name in ('ppp_state_mean', 'bernoulli_state_mean'):
        _number(q[name], name, -10.0, 10.0)
    fields = raw['field_prior']
    if (type(fields) is not list or len(fields) != 2 or
        any(type(f) is not dict or set(f) != {'value', 'prob'} for f in fields)):
        raise Refusal('R7_FIELD_PRIOR_SCHEMA')
    for f in fields:
        _number(f['value'], 'field.value', -10.0, 10.0)
        _number(f['prob'], 'field.prob', 0.0, 1.0, strict_low=True)
    if abs(sum(f['prob'] for f in fields) - 1) > 1e-12:
        raise Refusal('R7_FIELD_PRIOR_NOT_NORMALIZED')
    if (type(raw['sensors']) is not dict or set(raw['sensors']) != set(SENSORS) or
        type(raw['observations']) is not dict or set(raw['observations']) != set(SENSORS)):
        raise Refusal('R7_OPPORTUNITY_SCHEMA')
    for sensor in SENSORS:
        s = raw['sensors'][sensor]
        if type(s) is not dict or set(s) != SENSOR_KEYS:
            raise Refusal('R7_SENSOR_SCHEMA:' + sensor)
        if s['status'] not in ('ACTIVE', 'UNAVAILABLE'):
            raise Refusal('R7_INVALID_OPPORTUNITY_STATUS:' + sensor)
        for k in ('detection_prob', 'clutter_rate'):
            _number(s[k], sensor+'.'+k, 0., 1. if k == 'detection_prob' else 2.)
        for k in ('clutter_sd', 'mark_sd'):
            _number(s[k], sensor+'.'+k, 1e-3, 3.)
        for k in ('clutter_mean', 'state_gain', 'field_gain', 'nuisance_gain'):
            _number(s[k], sensor+'.'+k, -10., 10.)
        o = raw['observations'][sensor]
        if s['status'] == 'UNAVAILABLE':
            if o is not None:
                raise Refusal('R7_UNAVAILABLE_IS_NOT_ACTIVE_EMPTY:' + sensor)
        else:
            if type(o) is not list or len(o) > 2:
                raise Refusal('R7_ACTIVE_MARKS_NOT_BOUNDED:' + sensor)
            for y in o: _number(y, sensor+'.mark', -15., 15.)
    # A copy parsed through canonical JSON; no caller-side mutation of the contract.
    return json.loads(canonical(raw))


def model_identity(c: dict) -> str:
    v = validate(c)
    return digest({k: v[k] for k in v if k != 'observations'})


def observation_identity(c: dict) -> str:
    v = validate(c)
    return digest({'model_identity': model_identity(v), 'observations': v['observations']})


def opportunity_rates(c: dict) -> dict:
    """Rates for 10, 01 and 11 Poisson object categories under thinning."""
    v = validate(c)
    ss = [v['sensors'][s] for s in SENSORS]
    p = [float(s['detection_prob']) if s['status'] == 'ACTIVE' else 0. for s in ss]
    kappa = [float(s['clutter_rate']) if s['status'] == 'ACTIVE' else 0. for s in ss]
    lam = v['parameters']['ppp_rate']; r=v['parameters']['bernoulli_existence']
    q00=(1-p[0])*(1-p[1]);q10=p[0]*(1-p[1]);q01=(1-p[0])*p[1];q11=p[0]*p[1]
    return {'p':p,'kappa':kappa, 'lambda':lam,'r':r,
            'q00':q00,'q10':q10,'q01':q01,'q11':q11,
            'detected_ppp_rate':lam*(1-q00),
            'undetected_ppp_rate':lam*q00,
            'void_exponent':-lam*(1-q00)-sum(kappa),
            'bernoulli_no_report_mass':1-r+r*q00}


def count_probability(c: dict, n0: int, n1: int) -> float:
    """Independent count PGF coefficient, without mark densities or origin solver.

    The law is a product of three Poisson categories (sensor0 singleton,
    sensor1 singleton, paired) plus two clutter Poisson sources and one
    four-outcome Bernoulli polynomial.
    """
    if type(n0) is not int or type(n1) is not int or n0<0 or n1<0 or max(n0,n1)>20:
        raise Refusal('R7_COUNT_QUERY_SUPPORT')
    d=opportunity_rates(c); q10=d['q10'];q01=d['q01'];q11=d['q11']
    a=d['kappa'][0]+d['lambda']*q10
    b=d['kappa'][1]+d['lambda']*q01
    pair=d['lambda']*q11
    e=math.exp(-a-b-pair)
    r=d['r']
    bern=((1-r+r*d['q00'],0,0),(r*q10,1,0),
          (r*q01,0,1),(r*q11,1,1))
    total=0.
    for bw,di,dj in bern:
        u,v=n0-di,n1-dj
        if u<0 or v<0:continue
        for m in range(min(u,v)+1):
            total+=bw*math.pow(a,u-m)/math.factorial(u-m)*math.pow(b,v-m)/math.factorial(v-m)*math.pow(pair,m)/math.factorial(m)
    return e*total
