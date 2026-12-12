"""Exact finite Markov *sensor-bias* marginal for the bounded Gaussian return law.

A shared hidden Markov state persists across physical epochs and shifts the
observation means of several sensor opportunities. Conditional on the *full*
nuisance path, return marks retain the declared Gaussian/Poisson laws. The
nuisance affects *both* target and clutter emissions, is not treated as extra
independent data, and has an exogenously fixed Markov prior.

This is not a continuous-valued drift Kalman/RBPF, nor a certified scalable
joint field/nuisance posterior. Both existing and multi-return bounded
reference laws can be used; the two are never conflated.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from itertools import product
import math
from types import MappingProxyType
from typing import Mapping, Any
import numpy as np
from scipy.special import logsumexp
from .common import Budget, Refusal, BudgetExceeded, NumericInconclusive, digest
from .gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from .gaussian_multireturn_reference import PoissonReturnProfile, likelihood_a, likelihood_b


@dataclass(frozen=True)
class FiniteMarkovSensorBias:
    initial: tuple[float,...]
    transition: tuple[tuple[float,...],...]
    sensor_bias_by_state: dict[str,tuple[tuple[float,...],...]]
    model_kind: str='SHARED_FINITE_MARKOV_ADDITIVE_SENSOR_BIAS_V1'

    def __post_init__(self):
        if self.model_kind!='SHARED_FINITE_MARKOV_ADDITIVE_SENSOR_BIAS_V1':
            raise Refusal('unsupported sensor nuisance family')
        def probability(v,where):
            if not isinstance(v,(list,tuple)) or not v:
                raise Refusal(where+' must be a normalized probability row')
            a=[]
            for value in v:
                if type(value) not in (float,int) or not math.isfinite(value) or value<0:
                    raise Refusal(where+' requires nonnegative finite values')
                a.append(float(value))
            if not math.isclose(math.fsum(a),1,rel_tol=0.,abs_tol=1e-12):
                raise Refusal(where+' probabilities must sum to 1')
            return tuple(a)
        pi=probability(self.initial,'sensor nuisance initial')
        S=len(pi)
        if S>4:raise Refusal('finite sensor nuisance limited to four states')
        if not isinstance(self.transition,(list,tuple)) or len(self.transition)!=S:
            raise Refusal('sensor nuisance Markov transition dimensions')
        trans=tuple(probability(row,'sensor nuisance transition') for row in self.transition)
        if any(len(row)!=S for row in trans):raise Refusal('sensor nuisance transition must be square')
        if not isinstance(self.sensor_bias_by_state,dict) or not self.sensor_bias_by_state:
            raise Refusal('sensor nuisance requires explicit sensor bias vectors')
        biases={}
        for name,values in self.sensor_bias_by_state.items():
            if not isinstance(name,str) or not name or len(name)>256:
                raise Refusal('invalid sensor nuisance sensor name')
            if not isinstance(values,(tuple,list)) or len(values)!=S:
                raise Refusal('sensor nuisance state/bias dimensions')
            rows=[]
            for row in values:
                if not isinstance(row,(tuple,list)) or not row:
                    raise Refusal('sensor nuisance bias vector required')
                vals=[]
                for v in row:
                    if type(v) not in (float,int) or not math.isfinite(v):
                        raise Refusal('nonfinite sensor bias')
                    vals.append(float(v))
                rows.append(tuple(vals))
            if any(len(row)!=len(rows[0]) for row in rows):
                raise Refusal('inconsistent nuisance bias dimensions')
            biases[name]=tuple(rows)
        object.__setattr__(self,'initial',pi)
        object.__setattr__(self,'transition',trans)
        object.__setattr__(self,'sensor_bias_by_state',MappingProxyType(biases))

    def to_dict(self):
        return {'model_kind':self.model_kind,'initial':list(self.initial),
                'transition':[list(row) for row in self.transition],
                'sensor_bias_by_state':{k:[list(row) for row in v] for k,v in sorted(self.sensor_bias_by_state.items())}}

    @classmethod
    def from_dict(cls,raw):
        if not isinstance(raw,dict) or set(raw)-set(cls.__dataclass_fields__):
            raise Refusal('unexpected sensor nuisance model fields')
        try:return cls(**raw)
        except TypeError as exc:raise Refusal('invalid sensor nuisance model') from exc

    @property
    def digest(self):return digest(self.to_dict())


def _apply_path(model,epochs,nuisance:FiniteMarkovSensorBias,path):
    active={o.sensor_id for ep in epochs for o in ep.opportunities if o.status=='ACTIVE'}
    if active != set(nuisance.sensor_bias_by_state):
        raise Refusal('nuisance bias registry must match active physical sensors exactly')
    transformed=[]
    for ep,state in zip(epochs,path):
        new=[]
        for op in ep.opportunities:
            if op.status=='UNAVAILABLE':
                new.append(op);continue
            if op.sensor_id not in nuisance.sensor_bias_by_state:
                raise Refusal('missing sensor nuisance bias')
            shift=np.asarray(nuisance.sensor_bias_by_state[op.sensor_id][state],float)
            if shift.shape !=(model.M,):
                raise Refusal('nuisance bias vector dimension != mark dimension')
            original=np.zeros(model.M) if op.measurement_bias is None else np.asarray(op.measurement_bias,float)
            new.append(replace(op,measurement_bias=tuple(map(float,original+shift))))
        transformed.append(replace(ep,opportunities=tuple(new)))
    return tuple(transformed)


def nuisance_marginal(model,epochs,fields,returns:PoissonReturnProfile,nuisance:FiniteMarkovSensorBias,
                      *,algorithm='A',budget=Budget()):
    """Marginalize the *entire finite Markov path*, not per-scan independent weights."""
    if algorithm not in ('A','B'):
        raise Refusal('nuisance likelihood construction must be A or B')
    if not isinstance(nuisance,FiniteMarkovSensorBias):
        raise Refusal('explicit finite sensor-nuisance model required')
    if not isinstance(epochs,(tuple,list)) or not 1<=len(epochs)<=4:
        raise Refusal('finite nuisance requires 1..4 physical epochs')
    if np.shape(fields)!=(len(epochs),model.K) or not np.all(np.isfinite(fields)):
        raise Refusal('finite nuisance field shape')
    n_states=len(nuisance.initial)
    if n_states**len(epochs)>budget.max_field_paths:
        raise BudgetExceeded('complete sensor-nuisance path enumeration cap')
    fn=likelihood_a if algorithm=='A' else likelihood_b
    evidence=[];paths=[]
    for path in product(range(n_states),repeat=len(epochs)):
        probability=nuisance.initial[path[0]]
        for t in range(1,len(path)):
            probability*=nuisance.transition[path[t-1]][path[t]]
        if probability==0:continue
        transformed=_apply_path(model,epochs,nuisance,path)
        z=fn(model,transformed,fields,returns,budget)['log_evidence']
        evidence.append(math.log(probability)+z)
        paths.append(path)
    if not evidence:raise NumericInconclusive('empty nuisance posterior support')
    logz=float(logsumexp(evidence))
    w=np.exp(np.asarray(evidence)-logz)
    state_marginals=np.zeros((len(epochs),n_states))
    for weight,path in zip(w,paths):
        for t,s in enumerate(path):state_marginals[t,s]+=weight
    if not np.allclose(np.sum(state_marginals,axis=1),1.,atol=2e-12):
        raise NumericInconclusive('finite nuisance posterior normalization failed')
    return {'log_evidence':logz,'nuisance_state_posterior':state_marginals.tolist(),
            'source_opportunity_digest':digest([ep.to_dict() for ep in epochs]),
            'conditional_field_path_digest':digest(np.asarray(fields).tolist()),
            'represented_nuisance_paths':len(paths),'nuisance_model_digest':nuisance.digest,
            'return_profile_digest':returns.digest,'physical_model_digest':model.digest,
            'algorithm':algorithm,'status':'EXHAUSTIVE_FINITE_MARKOV_SENSOR_NUISANCE_BINARY64',
            'nuisance_temporally_correlated':True,'scientific_claim':'SOFT_ONLY'}
