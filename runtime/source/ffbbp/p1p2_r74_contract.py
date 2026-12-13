"""P1/P2 R7.4: separately identified continuous dynamic Gaussian field and correlated-residual H law.

Reference-only, synthetic-only. One physical state transition between epochs 0->1;
two simultaneous sensor opportunities per epoch (not extra transitions). An
unbounded PPP physical-path population and one Bernoulli life history generate
marked finite sets with independent point-detection events conditioned on the
complete Gaussian states, shared Gaussian nuisance and a continuous Gaussian Markov field.
No empirical, general TPMBM, clock, group, or operational qualification.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math

SCHEMA = 'FFBBP_P1P2_R74_CONTINUOUS_FIELD_CORRELATED_RESIDUAL_H_V1'
PROFILE_ID = 'P1P2_R74_TRAJECTORY_PPP_BERNOULLI_CONTINUOUS_GAUSSIAN_FIELD_CORRELATED_RESIDUAL_SYNTHETIC'
MODEL_ID = 'FFBBP_P1P2_R74_POSITIVE_HISTORY_JANOSSY_CONTINUOUS_FIELD_V1'
CLOCK_MODEL = 'EXACT_TWO_PHYSICAL_EPOCHS_SIMULTANEOUS_SENSOR_OPPORTUNITIES'
RELEASE = 'DENY_FULL_RELEASE'
COVARIANCE_SCOPE = 'TARGET_MARKS_SHARE_EPOCH_RESIDUAL_GAUSSIAN_NOT_CLUTTER'
NUMERIC_SCOPE = 'BINARY64_INDEPENDENT_CONSISTENCY_NOT_CERTIFIED_ENCLOSURE'
OPPORTUNITIES = ('E0_H0', 'E0_H1', 'E1_H0', 'E1_H1')
EPOCH = {name: int(name[1]) for name in OPPORTUNITIES}
PATH_EPOCHS = {'0': (0,), '01': (0, 1), '1': (1,)}
PPP_PATHS = ('0', '01', '1')
BERN_PATHS = ('NONE', '0', '01')
SENSOR_FIELDS = frozenset({
    'status', 'detection_prob', 'clutter_rate', 'clutter_mean',
    'clutter_sd', 'mark_sd', 'state_gain', 'field_gain', 'nuisance_gain', 'residual_gain'
})
PARAM_FIELDS = frozenset({
    'ppp_initial_rate', 'ppp_late_birth_rate', 'ppp_survival_prob',
    'bernoulli_existence', 'bernoulli_survival_prob',
    'ppp_birth_mean0', 'ppp_birth_sd0', 'ppp_late_mean1', 'ppp_late_sd1',
    'bernoulli_birth_mean0', 'bernoulli_birth_sd0',
    'process_a', 'process_sd', 'field_birth_gain',
    'field_transition_gain', 'shared_nuisance_sd'
})


class Refusal(ValueError):
    pass


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'),
                      allow_nan=False, ensure_ascii=False).encode('utf8')


def sha(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def num(value, name, lower=None, upper=None, positive=False):
    if type(value) not in (float, int) or not math.isfinite(value):
        raise Refusal('R74_BAD_NUMBER:' + name)
    x = float(value)
    if ((lower is not None and (x <= lower if positive else x < lower)) or
            (upper is not None and x > upper)):
        raise Refusal('R74_PARAMETER_OUT_OF_SUPPORT:' + name)
    return x


def validate(case):
    """Strict, source-identified, bounded observation and Gaussian-law admission."""
    expected = {'schema','profile_id','model_id','source_class',
                'physical_epochs','clock_model','field','sensor_residual',
                'parameters','opportunities','observations'}
    if type(case) is not dict or set(case) != expected:
        raise Refusal('R74_CASE_SCHEMA_FIELDS')
    if (case['schema'] != SCHEMA or case['profile_id'] != PROFILE_ID or
        case['model_id'] != MODEL_ID or case['source_class'] != 'SYNTHETIC_ONLY' or
        case['physical_epochs'] != [0,1] or case['clock_model'] != CLOCK_MODEL):
        raise Refusal('R74_UNSUPPORTED_PROFILE_SOURCE_OR_CLOCK')
    field=case['field']
    if type(field) is not dict or set(field) != {'initial_mean','initial_sd',
                'transition_a','transition_offset','transition_sd'}:
        raise Refusal('R74_FIELD_SCHEMA')
    num(field['initial_mean'],'field.initial_mean',-5,5)
    num(field['initial_sd'],'field.initial_sd',1e-3,3,positive=True)
    num(field['transition_a'],'field.transition_a',-2,2)
    num(field['transition_offset'],'field.transition_offset',-5,5)
    num(field['transition_sd'],'field.transition_sd',1e-3,3,positive=True)
    residual=case['sensor_residual']
    if type(residual) is not dict or set(residual) != {'sd_epoch0','sd_epoch1','cross_epoch_rho'}:
        raise Refusal('R74_SENSOR_RESIDUAL_SCHEMA')
    num(residual['sd_epoch0'],'sensor_residual.sd_epoch0',1e-3,3,positive=True)
    num(residual['sd_epoch1'],'sensor_residual.sd_epoch1',1e-3,3,positive=True)
    num(residual['cross_epoch_rho'],'sensor_residual.cross_epoch_rho',-0.95,0.95)
    pars=case['parameters']
    if type(pars) is not dict or set(pars) != PARAM_FIELDS:
        raise Refusal('R74_PARAMETER_SCHEMA')
    for k in ('ppp_initial_rate','ppp_late_birth_rate'):
        num(pars[k],k,0,2)
    for k in ('ppp_survival_prob','bernoulli_existence','bernoulli_survival_prob'):
        num(pars[k],k,0,1)
    for k in ('ppp_birth_sd0','ppp_late_sd1','bernoulli_birth_sd0',
              'process_sd','shared_nuisance_sd'):
        num(pars[k],k,1e-3,3,positive=True)
    for k in ('ppp_birth_mean0','ppp_late_mean1','bernoulli_birth_mean0',
              'field_birth_gain','field_transition_gain'):
        num(pars[k],k,-5,5)
    num(pars['process_a'],'process_a',-2,2)
    if (type(case['opportunities']) is not dict or set(case['opportunities']) != set(OPPORTUNITIES) or
            type(case['observations']) is not dict or set(case['observations']) != set(OPPORTUNITIES)):
        raise Refusal('R74_OPPORTUNITY_SET')
    count=0
    for op in OPPORTUNITIES:
        o=case['opportunities'][op]
        if type(o) is not dict or set(o) != SENSOR_FIELDS:
            raise Refusal('R74_OPPORTUNITY_SCHEMA:'+op)
        if o['status'] not in ('ACTIVE','UNAVAILABLE'):
            raise Refusal('R74_OPPORTUNITY_STATUS:'+op)
        num(o['detection_prob'],op+'.detection_prob',0,1)
        num(o['clutter_rate'],op+'.clutter_rate',0,2)
        for name in ('clutter_sd','mark_sd'):
            num(o[name],op+'.'+name,1e-3,3,positive=True)
        for name in ('clutter_mean','state_gain','field_gain','nuisance_gain','residual_gain'):
            num(o[name],op+'.'+name,-5,5)
        obs=case['observations'][op]
        if o['status']=='UNAVAILABLE':
            if obs is not None:
                raise Refusal('R74_UNAVAILABLE_NOT_EMPTY:'+op)
        else:
            if type(obs) is not list or len(obs)>2:
                raise Refusal('R74_ACTIVE_MARK_LIMIT:'+op)
            count+=len(obs)
            for mark in obs:
                num(mark,op+'.mark',-15,15)
    if count>4:
        raise Refusal('R74_TOTAL_OBSERVATION_BUDGET')
    return json.loads(canonical(case))


def model_identity(case):
    x = validate(case)
    return sha({k: v for k, v in x.items() if k != 'observations'})


def observation_identity(case):
    x = validate(case)
    return sha({'model_identity': model_identity(x), 'observations': x['observations']})


def active_prob(case, op):
    s = case['opportunities'][op]
    return float(s['detection_prob']) if s['status'] == 'ACTIVE' else 0.0


def rates(case):
    q = case['parameters']
    return {
        '0': q['ppp_initial_rate']*(1-q['ppp_survival_prob']),
        '01': q['ppp_initial_rate']*q['ppp_survival_prob'],
        '1': q['ppp_late_birth_rate']
    }


def bern_weights(case):
    q=case['parameters'];r=q['bernoulli_existence'];s=q['bernoulli_survival_prob']
    return {'NONE': 1-r, '0': r*(1-s), '01': r*s}


def compatible(path, records):
    if path == 'NONE':
        return len(records) == 0
    seen = set()
    for op, i in records:
        if op in seen or EPOCH[op] not in PATH_EPOCHS[path]:
            return False
        seen.add(op)
    return True


def pattern(case, path, records):
    if not compatible(path, records):
        return 0.
    if path == 'NONE':
        return 1.
    selected = {op for op, _ in records}
    factor=1.
    for op in OPPORTUNITIES:
        if EPOCH[op] in PATH_EPOCHS[path]:
            p=active_prob(case, op)
            factor *= p if op in selected else (1-p)
    return factor


def empty_pattern(case, path):
    return pattern(case, path, ())


def void_term(case):
    r=rates(case)
    effective = sum(rate*(1-empty_pattern(case,path)) for path,rate in r.items())
    clutter=sum(case['opportunities'][o]['clutter_rate'] for o in OPPORTUNITIES
                if case['opportunities'][o]['status']=='ACTIVE')
    return -effective-clutter


def undetected_rate_by_path(case):
    return {p: float(rate*empty_pattern(case,p)) for p,rate in rates(case).items()}


def records(case):
    return tuple((op, i) for op in OPPORTUNITIES
                 for i in range(len(case['observations'][op] or [])))


def group_key(group):
    origin, path, recs = group
    return (origin, path, tuple(recs))


def term_id(bpath, groups):
    payload=[[kind,path,[[op,i] for op,i in recs]]
             for kind,path,recs in sorted(groups,key=group_key)]
    return f'{bpath}|' + canonical(payload).decode('utf8')


def gaussian_log_density(y,mean,variance):
    return -0.5*(math.log(2*math.pi*variance)+(y-mean)**2/variance)


def class_masses(case, groups, bpath):
    """A law-only consistency primitive (no Gaussian integrals or source enumeration)."""
    if not any(b == bpath for b in BERN_PATHS):
        raise Refusal('R74_BERN_PATH_UNKNOWN')
    seen=set()
    for kind,path,recs in groups:
        for rec in recs:
            if rec in seen: raise Refusal('R74_OVERLAPPING_ORIGINS')
            seen.add(rec)
        if kind=='P' and path not in PPP_PATHS:
            raise Refusal('R74_PPP_PATH_UNKNOWN')
        if kind=='C' and (path!='-' or len(recs)!=1):
            raise Refusal('R74_CLUTTER_ORIGIN_INVALID')
    if seen != set(records(case)):
        raise Refusal('R74_ORIGIN_PARTITION_INCOMPLETE')
    bgrp=[g for g in groups if g[0]=='B']
    if (bpath=='NONE' and bgrp) or (bpath!='NONE' and (len(bgrp)!=1 or bgrp[0][1]!=bpath)):
        raise Refusal('R74_BERNOULLI_ORIGIN_INVALID')
    w=bern_weights(case)[bpath]*pattern(case,bpath,bgrp[0][2] if bgrp else ())
    for kind,path,recs in groups:
        if kind=='P':w*=rates(case)[path]*pattern(case,path,recs)
        elif kind=='C':
            op=recs[0][0]
            if case['opportunities'][op]['status']!='ACTIVE': return 0.
            w*=case['opportunities'][op]['clutter_rate']
    return w


def count_pgf_coefficient(case, counts):
    """Independent multivariate count PGF coefficient using Poisson cluster categories.

    For op-count vector n, this returns P(N=n), *not* the Janossy density
    integrated in ordered record coordinates (which equals n! times this).
    Truncation is exact for the queried coefficient; PPP counts are unbounded.
    """
    x=validate(case)
    if type(counts) not in (tuple,list) or len(counts)!=4 or any(type(v) is not int or v<0 or v>4 for v in counts):
        raise Refusal('R74_COUNT_QUERY_UNSUPPORTED')
    goal=tuple(counts)
    cats=[]
    for path,rate in rates(x).items():
        opps=[op for op in OPPORTUNITIES if EPOCH[op] in PATH_EPOCHS[path]]
        for mask in itertools.product((0,1),repeat=len(opps)):
            chosen=tuple((op,0) for op,b in zip(opps,mask) if b)
            if chosen:
                val=rate*pattern(x,path,chosen)
                if val:
                    vector=tuple(1 if (op,0) in chosen else 0 for op in OPPORTUNITIES)
                    cats.append((vector,val))
    for i,op in enumerate(OPPORTUNITIES):
        if x['opportunities'][op]['status']=='ACTIVE':
            amt=x['opportunities'][op]['clutter_rate']
            if amt:
                vec=tuple(int(j==i) for j in range(4))
                cats.append((vec,amt))
    base=math.exp(-sum(amt for _,amt in cats))
    polys={(0,0,0,0):1.}
    for vec,rate in cats:
        new={}
        for power,coef in polys.items():
            for k in range(1+min((goal[j]-power[j])//vec[j] for j in range(4) if vec[j])):
                dest=tuple(power[j]+k*vec[j] for j in range(4))
                new[dest]=new.get(dest,0.)+coef*rate**k/math.factorial(k)
        polys=new
    total=0.
    for bpath,pb in bern_weights(x).items():
        for mask in itertools.product((0,1),repeat=4):
            chosen=tuple((op,0) for op,b in zip(OPPORTUNITIES,mask) if b)
            weight=pb*pattern(x,bpath,chosen)
            if not weight:continue
            rem=tuple(goal[j]-mask[j] for j in range(4))
            if min(rem)>=0:total+=weight*polys.get(rem,0.)
    return base*total
