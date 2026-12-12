"""E7-S1: finite mechanism-bank likelihood reference and soft claim calculator.

Independent of E3/G particle code and deliberately NOT a continuous E3/G
Gaussian Poisson-return scientific qualification. The same two observed binary
channels are compared under complete, normalized, *competing* process laws.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from itertools import product
from typing import Literal
import hashlib
import json
import math

from .common import Refusal

ModelName = Literal['independent','physical_field','interaction_only',
                    'sensor_nuisance','field_plus_interaction',
                    'equiv_field','equiv_sensor']
FAMILIES = ('independent','physical_field','interaction_only','sensor_nuisance',
            'field_plus_interaction','equiv_field','equiv_sensor')
MEASURE = 'TWO_SOURCE_BINARY_OPPORTUNITIES_FINITE_PRODUCT_COUNTING_V1'
CLAIM = 'SOFT_ONLY'


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def sha(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def sigmoid(z):
    return 1/(1+math.exp(-z)) if z >= 0 else math.exp(z)/(1+math.exp(z))


@dataclass(frozen=True)
class MechanismModel:
    mechanism: str
    physical_memory: float = 1.0
    field_strength: float = 2.3
    interaction_strength: float = 1.35
    nuisance_strength: float = 1.8
    observable_strength: float = 1.35
    latent_persistence: float = 0.84
    channels: int = 2
    model_id: str = 'E7_S1_FINITE_MECHANISM_V1'

    def __post_init__(self):
        if self.mechanism not in FAMILIES: raise Refusal('unregistered E7 mechanism')
        if self.channels != 2: raise Refusal('E7-S1 requires exactly two channels')
        if not self.model_id or len(self.model_id)>100: raise Refusal('unbounded model id')
        for key in ('physical_memory','field_strength','interaction_strength',
                    'nuisance_strength','observable_strength'):
            v=getattr(self,key)
            if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>6:
                raise Refusal('invalid E7 model parameter: '+key)
        if type(self.latent_persistence) not in (int,float) or not 0 < self.latent_persistence < 1:
            raise Refusal('invalid latent transition')

    def to_dict(self): return asdict(self)

    @classmethod
    def from_dict(cls, raw):
        if not isinstance(raw,dict) or set(raw)!=set(cls.__dataclass_fields__):
            raise Refusal('E7 model requires complete exact schema')
        try: return cls(**raw)
        except (ValueError,TypeError) as exc:raise Refusal('invalid E7 model') from exc

    @property
    def digest(self):return sha(self.to_dict())


def default_bank():
    return tuple(MechanismModel(mechanism=k,model_id='E7_S1_'+k.upper()) for k in FAMILIES)


def _uses_latent(m):
    return m.mechanism in ('physical_field','sensor_nuisance','field_plus_interaction',
                           'equiv_field','equiv_sensor')


def _uses_physical(m):
    return not m.mechanism.startswith('equiv_')


def hidden_states(m):
    us=(-1,1) if _uses_latent(m) else (0,)
    if not _uses_physical(m):return tuple((None,None,u) for u in us)
    return tuple((a,b,u) for a,b,u in product((0,1),(0,1),us))


def _field_gain(m):
    return m.field_strength if m.mechanism in ('physical_field','field_plus_interaction') else 0.


def _coupling(m):
    return m.interaction_strength if m.mechanism in ('interaction_only','field_plus_interaction') else 0.


def _nuisance(m):
    return m.nuisance_strength if m.mechanism=='sensor_nuisance' else 0.


def _state_conditional(m, prev, new, latent, initial=False):
    """Normalized simultaneous joint Gibbs motion conditioned on new u.

    The partition function is computed afresh for each previous physical pair.
    """
    if not _uses_physical(m):return 1.
    if initial: prev=(None,None)
    weights=[]
    for a,b in product((0,1),repeat=2):
        raw=1.
        for i,x in enumerate((a,b)):
            old=prev[i]
            z=(0 if old is None else m.physical_memory*(2*old-1)) + _field_gain(m)*latent
            p=sigmoid(z)
            raw*=p if x else (1-p)
        raw*=math.exp(_coupling(m)*(2*a-1)*(2*b-1))
        weights.append(raw)
    i=new[0]*2+new[1]
    return weights[i]/math.fsum(weights)


def initial_distribution(m):
    rows=[]
    for s in hidden_states(m):
        u=s[2]
        p=0.5 * _state_conditional(m,(None,None),(s[0],s[1]),u,initial=True)
        rows.append(p if _uses_latent(m) else 2*p)
    if abs(math.fsum(rows)-1)>1e-13:raise Refusal('initial E7 prior not normalized')
    return tuple(rows)


def transition_matrix(m):
    states=hidden_states(m)
    matrix=[]
    for a in states:
        row=[]
        for b in states:
            pu= (m.latent_persistence if a[2]==b[2] else (1-m.latent_persistence)) if _uses_latent(m) else 1.
            px=_state_conditional(m,a[:2],b[:2],b[2])
            row.append(pu*px)
        if abs(math.fsum(row)-1)>1e-13:raise Refusal('E7 transition not normalized')
        matrix.append(tuple(row))
    return tuple(matrix)


def emit_prob(m, hidden, observation):
    p=1.
    for i,v in enumerate(observation):
        if v is None:continue
        if v not in (0,1) or type(v) is not int:raise Refusal('E7 binary sensor datum required')
        if not _uses_physical(m):
            pe=sigmoid(m.nuisance_strength*hidden[2])
        else:
            pe=sigmoid(m.observable_strength*(2*hidden[i]-1)+_nuisance(m)*hidden[2])
        p*= pe if v==1 else (1-pe)
    return p


def validate_observations(obs):
    if not isinstance(obs,(list,tuple)) or not 1<=len(obs)<=12:
        raise Refusal('E7 requires 1..12 epochs')
    normalized=[]
    for t, record in enumerate(obs):
        if not isinstance(record,dict) or set(record)!={'epoch','channels'} or record['epoch']!=t:
            raise Refusal('unreconciled E7 physical epoch')
        y=record['channels']
        if not isinstance(y,(tuple,list)) or len(y)!=2:
            raise Refusal('E7 requires two explicit opportunities')
        if any((v is not None and (type(v) is not int or v not in (0,1))) for v in y):
            raise Refusal('unavailable must be null; active observed zero is integer 0')
        normalized.append((y[0],y[1]))
    return tuple(normalized)


def forward_log_evidence(m, observations):
    """Sum all latent histories via scaled forward recursion; no MAP identities."""
    obs=validate_observations(observations)
    states=hidden_states(m); prior=initial_distribution(m)
    matrix=transition_matrix(m)
    a=list(prior); logz=0.
    for t,y in enumerate(obs):
        if t:
            a=[math.fsum(a[i]*matrix[i][j] for i in range(len(states))) for j in range(len(states))]
        for j,s in enumerate(states):a[j]*=emit_prob(m,s,y)
        z=math.fsum(a)
        if not (z>0 and math.isfinite(z)):raise Refusal('nonpositive E7 normalization')
        a=[x/z for x in a]
        logz+=math.log(z)
    return logz


def compare_bank(observations,bank=None,priors=None,holdout_start=None):
    """No access to generator, model labels, oracle, or future model fitting.

    Exact probabilities refer to declared finite law; not to actual physical truth.
    """
    obs=validate_observations(observations)
    bank=tuple(bank or default_bank())
    if len(bank)!=len(FAMILIES) or tuple(m.mechanism for m in bank)!=FAMILIES:
        raise Refusal('changed or incomplete E7 hypothesis set')
    if priors is None:priors=(1/len(bank),)*len(bank)
    if len(priors)!=len(bank) or any(type(p) not in (int,float) or not math.isfinite(p) or p<=0 for p in priors) or abs(math.fsum(priors)-1)>1e-12:
        raise Refusal('E7 frozen model priors required')
    logs=[forward_log_evidence(m,observations) for m in bank]
    if abs(logs[5]-logs[6])>1e-12:raise Refusal('declared observational equivalence violated')
    maximum=max(math.log(p)+v for p,v in zip(priors,logs))
    weights=[math.exp(math.log(p)+v-maximum) for p,v in zip(priors,logs)]
    denom=math.fsum(weights)
    probs=[w/denom for w in weights]
    if not math.isfinite(denom) or abs(math.fsum(probs)-1)>1e-12:raise Refusal('E7 model bank normalization')
    values={m.mechanism:{'model_digest':m.digest,'log_evidence':logs[i],
        'posterior_model_probability':probs[i]} for i,m in enumerate(bank)}
    p_field=probs[1]+probs[4]
    aliased=probs[5]+probs[6]
    result={'status':'E7_S1_FINITE_EXACT_MODEL_BANK','claim':'SOFT_ONLY','reference_measure':MEASURE,
            'source_observation_digest':sha(observations),
            'bank_digest':sha([m.to_dict() for m in bank]),
            'model_probabilities':values,
            'structural_claims':{'physical_field_response_class':p_field,
                'field_only':probs[1],'physical_field_plus_interaction':probs[4],
                'interaction_only':probs[2],'common_sensor_nuisance':probs[3],
                'independent_physical_agents':probs[0],
                'observational_equivalence_union':aliased,
                'alias_label_if_equivalence_selected':'NOT_IDENTIFIABLE',
                'equivalent_alias_conditional_probability':[probs[5]/aliased,probs[6]/aliased]},
            'law_limits':{'two_frozen_channels':True,'binary_marks':True,'finite_hidden_states':True,
                'known_source_opportunities':True,'uncertain_source_association':False,
                'poisson_gaussian_multireturn':False,'group_partition_posterior':False,
                'externally_validated':False,'causal_truth':False}}
    if holdout_start is not None:
        if type(holdout_start) is not int or not 1<=holdout_start<len(obs):
            raise Refusal('E7 heldout starts inside chronological observation sequence')
        prefix=[{'epoch':t,'channels':list(y)} for t,y in enumerate(obs[:holdout_start])]
        logs_pre=[forward_log_evidence(m,prefix) for m in bank]
        a=max(math.log(p)+v for p,v in zip(priors,logs))
        b=max(math.log(p)+v for p,v in zip(priors,logs_pre))
        logfull=a+math.log(math.fsum(math.exp(math.log(p)+v-a) for p,v in zip(priors,logs)))
        logprefix=b+math.log(math.fsum(math.exp(math.log(p)+v-b) for p,v in zip(priors,logs_pre)))
        result['no_refit_heldout_log_predictive_density']=logfull-logprefix
        result['holdout_start']=holdout_start
        result['null_independent_heldout_log_predictive_density']=logs[0]-logs_pre[0]
    return result
