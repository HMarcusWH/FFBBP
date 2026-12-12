"""E7-S2: finite four-opportunity physical-probe observation model.

A *new* synthetic study law, disjoint from S1 and all E3/G Gaussian multi-return
scientific claims. The two physical probes are noisy measurements, NOT true x.
Source and truth are strictly separate throughout the study runner.
"""
from __future__ import annotations
import math
from itertools import product
from .common import Refusal
from .e7_mechanism_reference import (
    FAMILIES, MechanismModel, default_bank, hidden_states, initial_distribution,
    transition_matrix, emit_prob, sigmoid, sha,
)

MEASURE_S2 = 'TWO_BINARY_SENSORS_PLUS_TWO_NOISY_PHYSICAL_PROBES_COUNTING_V1'
PROBE_GAIN = 2.65
ENV_GAIN = 1.8
MAX_EPOCHS = 32


def validate_s2(observations):
    if not isinstance(observations, (list, tuple)) or not (1 <= len(observations) <= MAX_EPOCHS):
        raise Refusal('E7-S2 length outside 1..32')
    rows=[]
    for t,r in enumerate(observations):
        if not isinstance(r,dict) or set(r) != {'epoch','channels','physical_probes','environment_probe'} or type(r['epoch']) is not int or r['epoch'] != t:
            raise Refusal('E7-S2 requires canonical physical epochs and explicit source roles')
        values=[]
        for key in ('channels','physical_probes'):
            v=r[key]
            if not isinstance(v, (list,tuple)) or len(v)!=2 or any(x is not None and (type(x) is not int or x not in (0,1)) for x in v):
                raise Refusal('E7-S2 sensor/probe requires binary or unavailable null')
            values.append(tuple(v))
        monitor=r['environment_probe']
        if monitor is not None and (type(monitor) is not int or monitor not in (0,1)):
            raise Refusal('environment probe must be binary or unavailable null')
        rows.append((values[0],values[1],monitor))
    return tuple(rows)


def emission(m:MechanismModel,s,row,probe_gain=PROBE_GAIN,env_gain=ENV_GAIN):
    if type(probe_gain) not in (float,int) or not math.isfinite(probe_gain) or probe_gain<0 or probe_gain>6:
        raise Refusal('invalid predeclared physical-probe gain')
    if type(env_gain) not in (float,int) or not math.isfinite(env_gain) or env_gain<0 or env_gain>6:
        raise Refusal('invalid predeclared environment-probe gain')
    channels,probes,env=row
    p=emit_prob(m,s,channels)
    for k,y in enumerate(probes):
        if y is None:continue
        success=.5 if s[k] is None else sigmoid(probe_gain*(2*s[k]-1))
        p*= success if y==1 else 1-success
    if env is not None:
        latent = m.mechanism in ('physical_field','sensor_nuisance','field_plus_interaction','equiv_field','equiv_sensor')
        success = sigmoid(env_gain*s[2]) if latent else 0.5
        p *= success if env==1 else (1-success)
    return p


def model_log_evidence(m, observations,probe_gain=PROBE_GAIN,env_gain=ENV_GAIN):
    rows=validate_s2(observations)
    states=hidden_states(m)
    a=list(initial_distribution(m))
    transition=transition_matrix(m)
    logz=0.
    for t,row in enumerate(rows):
        if t:
            a=[math.fsum(a[i]*transition[i][j] for i in range(len(states))) for j in range(len(states))]
        a=[a[i]*emission(m,states[i],row,probe_gain,env_gain) for i in range(len(states))]
        z=math.fsum(a)
        if not z>0 or not math.isfinite(z):raise Refusal('E7-S2 nonpositive normalizer')
        a=[x/z for x in a]
        logz+=math.log(z)
    return logz


def compare_s2(observations,bank=None,priors=None,holdout_start=None,probe_gain=PROBE_GAIN,env_gain=ENV_GAIN):
    rows=validate_s2(observations)
    bank=tuple(bank if bank is not None else default_bank())
    if tuple(m.mechanism for m in bank)!=FAMILIES:raise Refusal('S2 model-bank identity mismatch')
    if priors is None:priors=[1/len(FAMILIES)]*len(FAMILIES)
    if len(priors)!=len(bank) or any(type(v) not in (float,int) or not math.isfinite(v) or v<=0 for v in priors) or abs(math.fsum(priors)-1)>1e-12:
        raise Refusal('invalid model priors')
    logs=[model_log_evidence(m,observations,probe_gain,env_gain) for m in bank]
    if abs(logs[5]-logs[6])>1e-12:raise Refusal('S2 alias observational equivalence violation')
    raw=[math.log(p)+v for p,v in zip(priors,logs)]
    z=max(raw)+math.log(math.fsum(math.exp(v-max(raw)) for v in raw))
    posterior=[math.exp(v-z) for v in raw]
    pfield=posterior[1]+posterior[4]
    palias=posterior[5]+posterior[6]
    out={
        'status':'E7_S2_FINITE_PHYSICAL_PROBE_MODEL_BANK',
        'claim':'SOFT_ONLY','reference_measure':MEASURE_S2,
        'observation_digest':sha(observations),
        'bank_digest':sha([m.to_dict() for m in bank]),
        'probe_gain':probe_gain, 'environment_gain':env_gain,
        'model_log_evidence':dict(zip(FAMILIES,logs)),
        'posterior_model_probability':dict(zip(FAMILIES,posterior)),
        'physical_field_class_probability':pfield,
        'equivalent_alias_union_probability':palias,
        'alias_conditional_probabilities':[posterior[5]/palias,posterior[6]/palias],
        'causal_label_for_equivalent_pair':'NOT_IDENTIFIABLE',
        'probes_are_noisy_measurements_not_oracle_truth':True,
        'unqualified_E3G_and_real_domain':True,
    }
    if holdout_start is not None:
        if type(holdout_start) is not int or not 1<=holdout_start<len(rows):raise Refusal('bad holdout point')
        prefix=observations[:holdout_start]
        prev=[math.log(p)+model_log_evidence(m,prefix,probe_gain,env_gain) for p,m in zip(priors,bank)]
        b=max(prev)+math.log(math.fsum(math.exp(v-max(prev)) for v in prev))
        out['heldout_mixture_log_score']=z-b
        out['heldout_independent_null_log_score']=logs[0]-model_log_evidence(bank[0],prefix,probe_gain,env_gain)
        out['holdout_start']=holdout_start
    return out


def check_normalization(m,probe_gain=PROBE_GAIN,env_gain=ENV_GAIN):
    for state in hidden_states(m):
        mass=math.fsum(emission(m,state,(pair,probe,env),probe_gain,env_gain) for pair in product((0,1),repeat=2) for probe in product((0,1),repeat=2) for env in (0,1))
        if abs(mass-1)>1e-12:raise Refusal('S2 conditional emission not normalized')
    return True
