"""Bounded IID-Poisson multi-return Gaussian sensor Janossy reference.

Each alive physical target emits a *Poisson finite point process* of returns per
active sensor opportunity, with expected count lambda_o and iid Gaussian marks
conditional on its common latent Gaussian trajectory and a fixed field/nuisance
path. The target may return multiple marks to the *same* opportunity. This is a
cluster point-process model, not the old Bernoulli point-sensor model. The law
includes all target- and clutter-origin partitions and the detected-path PPP
thinning normalizer. Exact up to finite combinatorics; binary64 numerics.

A: First-positive-history recursion and sequential conditional Gaussian updates.
B: Complete physical birth/death enumeration and dense joint Gaussian blocks.
Both share the scientific model and data-admission conventions, but not the
positive-history/void construction.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass, replace
from itertools import product
import math
from types import MappingProxyType
from typing import Any, Mapping
import numpy as np
from scipy.linalg import block_diag
from scipy.special import logsumexp
from .common import Budget, BudgetExceeded, Refusal, NumericInconclusive, WorkMeter, digest
from .reference import assemble
from .gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity, prepared


def _finite(x: Any, name: str, *, nonnegative: bool = False) -> float:
    if type(x) not in (float, int) or not math.isfinite(x) or (nonnegative and x < 0):
        raise Refusal(f'{name}: finite {"nonnegative" if nonnegative else "numeric"} value required')
    return float(x)


def _matrix_dict(values: Mapping[str, Any], name: str) -> dict[str, tuple[float, ...]]:
    if not isinstance(values, dict):
        raise Refusal(name + ' must be a mapping')
    out = {}
    for key, raw in values.items():
        if not isinstance(key, str) or not key or len(key)>256:
            raise Refusal(name + ': invalid source key')
        if not isinstance(raw, (tuple, list)):
            raise Refusal(name + ': vectors required')
        out[key] = tuple(_finite(v,name) for v in raw)
    return out


@dataclass(frozen=True)
class PoissonReturnProfile:
    """Frozen per-event mean return rates (optionally field-log-modulated).

    The source GaussianModel's *Bernoulli* detection parameter is NOT used:
    a Poisson return process instead has P(no return) = exp(-lambda). The
    source GaussianModel supplies physical dynamics, emission mean/covariance,
    and independent Poisson clutter only.
    """
    mean_returns_by_event: dict[str, float]
    field_log_slopes_by_event: dict[str, tuple[float, ...]] | None = None
    profile_kind: str = 'POISSON_IID_GAUSSIAN_RETURNS_V1'

    def __post_init__(self):
        if self.profile_kind != 'POISSON_IID_GAUSSIAN_RETURNS_V1':
            raise Refusal('only scoped IID-Poisson Gaussian return profile supported')
        if not isinstance(self.mean_returns_by_event, dict):
            raise Refusal('return intensity registry must be a mapping')
        rates={}
        for event, rate in self.mean_returns_by_event.items():
            if not isinstance(event,str) or not event or len(event)>256:
                raise Refusal('invalid return intensity event key')
            rates[event] = _finite(rate,'mean return count',nonnegative=True)
            if rates[event] > 100:
                raise Refusal('mean return count outside bounded numerical profile')
        object.__setattr__(self,'mean_returns_by_event',MappingProxyType(rates))
        slopes={} if self.field_log_slopes_by_event is None else _matrix_dict(self.field_log_slopes_by_event,'field log slopes')
        if set(slopes)-set(rates):
            raise Refusal('field slope for unregistered opportunity')
        object.__setattr__(self,'field_log_slopes_by_event',MappingProxyType(slopes))

    def intensity(self, event: str, field: np.ndarray) -> float:
        if event not in self.mean_returns_by_event:
            raise Refusal('opportunity missing frozen Poisson return intensity')
        r=self.mean_returns_by_event[event]
        slopes=self.field_log_slopes_by_event.get(event, ())
        if slopes and len(slopes) != len(field):
            raise Refusal('field-dependent return-rate dimension mismatch')
        if r == 0.:
            return 0.
        if slopes:
            log_lambda=math.log(r)+float(np.dot(np.asarray(slopes),field))
            if not math.isfinite(log_lambda) or not -35. <= log_lambda <= 4.6:
                raise Refusal('field-dependent Poisson return rate outside declared range')
            return math.exp(log_lambda)
        return r

    def to_dict(self):
        return {'profile_kind':self.profile_kind,
                'mean_returns_by_event':dict(sorted(self.mean_returns_by_event.items())),
                'field_log_slopes_by_event':{k:list(v) for k,v in sorted(self.field_log_slopes_by_event.items())}}

    @classmethod
    def from_dict(cls, raw):
        if not isinstance(raw,dict) or set(raw)-set(cls.__dataclass_fields__):
            raise Refusal('unknown multi-return profile fields')
        try:return cls(**raw)
        except TypeError as exc:raise Refusal('invalid multi-return profile') from exc

    @property
    def digest(self):return digest(self.to_dict())


def _prep(model, epochs, fields, profile:PoissonReturnProfile, budget, *, clock_mode='FIXED'):
    if not isinstance(profile,PoissonReturnProfile):
        raise Refusal('explicit PoissonReturnProfile is required')
    p,opps,by_time,marks,clutter,meter=prepared(model,epochs,fields,budget,clock_mode=clock_mode)
    seen=set()
    for item in opps:
        op=item['op']
        if op.detection_scale != 1.:
            raise Refusal('point-sensor detection_scale cannot be used as multi-return mean')
        lam=profile.intensity(op.event_id,np.asarray(fields[item['t']],float))
        item['return_lambda']=lam
        seen.add(op.event_id)
    if set(profile.mean_returns_by_event)!=seen:
        raise Refusal('Poisson-return registry must match exactly the active opportunities')
    if sum(item['return_lambda'] for item in opps)>100.:
        raise Refusal('total Poisson-return rate beyond bounded profile')
    return p,opps,by_time,marks,clutter,meter


def _any_masks(marks,meter):
    for mask in range(1,1<<len(marks)):
        meter.tick()
        yield mask,[j for j in range(len(marks)) if mask>>j&1]


def _result(label,model,epochs,profile,prepared_components,weights,positive):
    p,opps,by_t,marks,clutter,meter=prepared_components
    total=positive+math.fsum(item['clutter'] for item in opps)
    answer=assemble(weights,clutter,total,meter)
    answer.update({'family':'GAUSSIAN_IID_POISSON_CLUSTER_MULTIRETURN','construction':label,
                   'physical_epochs':len(epochs),'active_opportunities':len(opps),
                   'observed_returns':len(marks),'model_digest':model.digest,
                   'return_profile_digest':profile.digest,
                   'clutter_singleton_intensities':[float(v) for v in clutter],
                   'opportunity_law_digest':digest([ep.to_dict() for ep in epochs]),
                   'scope':'BOUNDED_GAUSSIAN_POISSON_MULTI_RETURN_BINARY64',
                   'scientific_claim':'SOFT_ONLY'})
    return answer


def likelihood_a(model, epochs, fields, profile, budget=Budget(), *, clock_mode='FIXED'):
    """First-return PPP thinning + sequential conditional Gaussian measurement."""
    parts=_prep(model,epochs,fields,profile,budget,clock_mode=clock_mode)
    p,opps,by_t,marks,clutter,meter=parts
    T=len(epochs)
    q0=[math.exp(-math.fsum(opps[k]['return_lambda'] for k in indices)) for indices in by_t]
    undiscovered=0.;positive=0.
    for t in range(T):
        undiscovered=(undiscovered*p[t]['survival'] if t else 0.)+math.fsum(p[t]['beta'])
        positive+=undiscovered*(-math.expm1(-math.fsum(opps[k]['return_lambda'] for k in by_t[t])))
        undiscovered*=q0[t]
    tail=[1.]*T
    for t in range(T-2,-1,-1):
        tail[t]=1-p[t+1]['survival']+p[t+1]['survival']*q0[t+1]*tail[t+1]
    weights={}
    for mask,idx in _any_masks(marks,meter):
        first=min(opps[marks[j][0]]['t'] for j in idx)
        last=max(opps[marks[j][0]]['t'] for j in idx)
        selected_by_time={t:[] for t in range(first,last+1)}
        for j in idx:
            k,row=marks[j]
            selected_by_time[opps[k]['t']].append((k,np.asarray(row,float)))
        wsum=0.
        for born in range(first+1):
            for c,beta in enumerate(p[born]['beta']):
                if beta==0:continue
                meter.tick()
                mean=p[born]['birth_means'][c].copy()
                cov=model.birth_covariances[c].copy()
                weight=float(beta)
                for t in range(born,last+1):
                    meter.tick()
                    if t>born:
                        A=p[t]['A']; mean=A@mean+p[t]['u']
                        cov=A@cov@A.T+model.process_covariance
                        weight*=p[t]['survival']
                    weight*=q0[t]
                    for k,row in selected_by_time.get(t,()):
                        item=opps[k]
                        lam=item['return_lambda']
                        if lam == 0.:
                            weight=0.; break
                        H=item['H']; R=item['R']; innovation=row-H@mean-item['offset']
                        S=H@cov@H.T+R
                        dens=model.density(innovation,np.zeros(model.M),S)
                        weight*=lam*dens
                        gain=np.linalg.solve(S,H@cov).T
                        mean=mean+gain@innovation
                        IK=np.eye(len(mean))-gain@H
                        cov=IK@cov@IK.T+gain@R@gain.T
                        cov=(cov+cov.T)/2
                    if weight==0:break
                wsum+=weight*tail[last]
        weights[mask]=float(wsum)
    return _result('FIRST_RETURN_KALMAN_A',model,epochs,profile,parts,weights,positive)


def likelihood_b(model, epochs, fields, profile, budget=Budget(), *, clock_mode='FIXED'):
    """Complete physical history sum with joint dense Gaussian return vectors."""
    parts=_prep(model,epochs,fields,profile,budget,clock_mode=clock_mode)
    p,opps,by_t,marks,clutter,meter=parts
    T=len(epochs);X=model.X
    masks=list(_any_masks(marks,meter))
    weights={mask:0. for mask,_ in masks}
    positive=0.
    for b in range(T):
        for c,beta in enumerate(p[b]['beta']):
            if beta==0:continue
            mean=p[b]['birth_means'][c].copy()
            covariance=model.birth_covariances[c].copy()
            living_intensity=float(beta)
            for end in range(b,T):
                meter.tick()
                if end>b:
                    A=p[end]['A']
                    cross=covariance[:,-X:]@A.T
                    covariance=np.block([[covariance,cross],[cross.T,A@covariance[-X:,-X:]@A.T+model.process_covariance]])
                    mean=np.concatenate([mean,A@mean[-X:]+p[end]['u']])
                    living_intensity*=p[end]['survival']
                physical= living_intensity*(1-p[end+1]['survival'] if end<T-1 else 1.)
                q0=math.exp(-math.fsum(opps[k]['return_lambda'] for t in range(b,end+1) for k in by_t[t]))
                positive+=physical*(1-q0)
                for mask,idx in masks:
                    meter.tick()
                    if any(opps[marks[j][0]]['t']<b or opps[marks[j][0]]['t']>end for j in idx):
                        continue
                    count_weight=physical*q0
                    for j in idx:
                        count_weight*=opps[marks[j][0]]['return_lambda']
                    if count_weight==0:continue
                    Hjoint=np.zeros((len(idx)*model.M,len(mean)))
                    ys=[];offset=[];rs=[]
                    for v,j in enumerate(idx):
                        k,y=marks[j]
                        item=opps[k];t=item['t']
                        Hjoint[v*model.M:(v+1)*model.M,(t-b)*X:(t-b+1)*X]=item['H']
                        ys.extend(y);offset.extend(item['offset']);rs.append(item['R'])
                    mu=Hjoint@mean+np.asarray(offset)
                    S=Hjoint@covariance@Hjoint.T+block_diag(*rs)
                    weights[mask]+=count_weight*model.density(np.asarray(ys),mu,S)
    return _result('COMPLETE_HISTORY_DENSE_B',model,epochs,profile,parts,weights,positive)


def detected_target_count_posterior(result):
    """Exact conditional finite posterior for #detected physical PPP clusters.

    Non-detected target PPP is integrated out; this is NOT total live cardinality.
    This derivative-of-partition-polynomial diagnostic uses only the returned
    positive block weights and clutter singleton intensities.
    """
    if result.get('family')!='GAUSSIAN_IID_POISSON_CLUSTER_MULTIRETURN':
        raise Refusal('count posterior requires multi-return Janossy result')
    # To obtain count probabilities without reconstructing the original per-mark
    # clutter rates, the reference needs separate clutter weights. See the
    # result schema: no inference is attempted if these are absent.
    values=result.get('clutter_singleton_intensities')
    if values is None:raise Refusal('count-posterior input lacks clutter singleton coefficients')
    n=len(values); pos={int(k):float(v) for k,v in result['target_block_weights'].items()}
    from functools import lru_cache
    @lru_cache(None)
    def poly(mask):
        if mask==0:return (1.,)
        bit=mask&-mask;terms=[0.]*(n+1)
        i=bit.bit_length()-1
        rem=mask^bit
        for count,mass in enumerate(poly(rem)):
            terms[count]+=values[i]*mass
        sub=mask
        while sub:
            if sub&bit and pos.get(sub,0.)>0:
                for count,mass in enumerate(poly(mask^sub)):
                    if count < n and mass:
                        terms[count+1]+=pos[sub]*mass
            sub=(sub-1)&mask
        return tuple(terms)
    a=np.asarray(poly((1<<n)-1),float)
    total=math.fsum(a)
    if total<=0 or not math.isfinite(total):raise NumericInconclusive('count posterior normalizer')
    return {'probability_detected_target_count':(a/total).tolist(),'mean_detected_target_count':float(np.dot(a/total,np.arange(n+1))),
            'conditional_on_observed_marks':True,'includes_undetected_targets':False}
