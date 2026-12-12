"""Bounded exact-hypothesis Gaussian trajectory PMBM for Poisson sensor clusters.

This implements the *conditional* H-family: a PPP of still-undetected living
trajectories plus a weighted multi-Bernoulli-mixture of detected trajectories.
Each live trajectory makes an independent Poisson set of Gaussian returns for
every active opportunity of a physical epoch. A block of multiple same-sensor
returns may have one target origin. Miss probability is exp(-sum lambda), NOT
1-p_D. The Poisson first-positive-history and clutter void terms are included.

All legal old-track / newly detected target cluster / clutter partitions are
explicitly enumerated. The exact represented evidence is accumulated before
optional global-hypothesis pruning, whose discarded fraction is only local.
No general extended-target conjugacy, interacting-group closure, continuous
latent sensor covariance or rigorous numerical enclosure is claimed.
"""
from __future__ import annotations

import copy
import math
from itertools import product
import numpy as np
from scipy.special import logsumexp

from .common import Budget, BudgetExceeded, NumericInconclusive, Refusal, WorkMeter, ZeroLikelihood, digest
from .gaussian_pmbm import (
    Component, GaussianBernoulli, GaussianHypothesis, GaussianPMBM,
    normalize_components, predict_component,
)
from .gaussian_multisensor_pmbm import conditioned_component
from .gaussian_multisensor_reference import GaussianPhysicalEpoch
from .gaussian_multireturn_reference import PoissonReturnProfile, _prep


def _weights_for_block(components, observations, q0, model):
    """Unnormalized Gaussian-component law for a particular target cluster.

    The *same* physical state/trajectory posterior is successively conditioned
    on returns; lambda and exp(-lambda) factors are part of the set density.
    Components retain whole represented trajectory covariance.
    """
    out = []
    for c in components:
        if not c.alive or c.weight <= 0:
            continue
        weight = c.weight * q0
        updated = c
        for item, y in observations:
            lam = item['return_lambda']
            if lam <= 0:
                weight = 0.
                break
            like, updated = conditioned_component(updated, y, model, item)
            weight *= lam * like
            if weight == 0.:
                break
        if weight > 0.:
            if not math.isfinite(weight):
                raise NumericInconclusive('nonfinite Gaussian cluster component weight')
            out.append(Component(updated.birth, updated.start, updated.end,
                                 updated.alive, weight, updated.mean, updated.covariance))
    return normalize_components(out)


class GaussianClusterPMBM(GaussianPMBM):
    """Scoped full-partition conditional multi-return trajectory PPP+MBM.

    Models have at most four epochs, six marks total, six opportunities per
    epoch. Incremental update is atomic; it rejects duplicates and invalid
    source chronology BEFORE changing state. Existing point-PMBM is unchanged.
    """
    def __init__(self, model, returns: PoissonReturnProfile, budget=Budget()):
        if not isinstance(returns, PoissonReturnProfile):
            raise Refusal('GaussianClusterPMBM requires PoissonReturnProfile')
        super().__init__(model, budget)
        self.returns = returns
        self._epochs: tuple[GaussianPhysicalEpoch, ...] = ()
        self._fields: tuple[tuple[float, ...], ...] = ()

    def clone(self):
        candidate = type(self)(self.model, self.returns, self.budget)
        candidate.ppp = copy.deepcopy(self.ppp)
        candidate.hypotheses = copy.deepcopy(self.hypotheses)
        candidate.epoch = self.epoch
        candidate.log_evidence = self.log_evidence
        candidate.ledger = copy.deepcopy(self.ledger)
        candidate._epochs = self._epochs
        candidate._fields = self._fields
        return candidate

    @classmethod
    def from_state(cls, *args, **kwargs):
        raise Refusal('direct untrusted serialized state import is unsupported; use verified replay')

    def _predict(self, t: int, par: dict):
        model = self.model
        ps = par['survival']
        pp = []
        for c in self.ppp:
            if not c.alive:
                raise Refusal('undetected PPP cannot contain dead physical history')
            nc = predict_component(c, model, par, t, self.budget.history_lag)
            nc.weight *= ps
            if nc.weight > 0:
                pp.append(nc)
        for i, beta in enumerate(par['beta']):
            if beta > 0:
                pp.append(Component(t, t, t, True, float(beta),
                                    par['birth_means'][i].copy(),
                                    model.birth_covariances[i].copy()))
        if len(pp) > self.budget.max_paths:
            raise BudgetExceeded('multi-return PPP component budget')
        hypotheses=[]
        for hyp in self.hypotheses:
            tracks=[]
            for tr in hyp.tracks:
                comps=[]
                for c in tr.components:
                    if c.alive:
                        if ps < 1.:
                            comps.append(Component(c.birth,c.start,c.end,False,
                                                   c.weight*(1.-ps),c.mean,c.covariance))
                        if ps > 0.:
                            nc=predict_component(c,model,par,t,self.budget.history_lag)
                            nc.weight*=ps
                            comps.append(nc)
                    else:
                        comps.append(c)
                if len(comps)>self.budget.max_paths:
                    raise BudgetExceeded('multi-return predicted trajectory mixture budget')
                norm,components=normalize_components(comps)
                if norm <= 0.:
                    raise NumericInconclusive('lost all track component mass')
                tracks.append(GaussianBernoulli(tr.label,tr.existence,
                                                components,tr.detections))
            hypotheses.append(GaussianHypothesis(hyp.weight,tuple(tracks)))
        return pp,hypotheses

    def _measure(self, pp, hypotheses, items, epoch):
        marks=[]
        for item in items:
            for j, row in enumerate(item['op'].marks):
                marks.append((item, np.asarray(row,float), f"{item['op'].event_id}:{j}"))
        n=len(marks)
        if any(len(h.tracks)+n>self.budget.max_tracks for h in hypotheses):
            raise BudgetExceeded('multi-return represented track budget')
        full=(1<<n)-1
        q0 = math.exp(-math.fsum(v['return_lambda'] for v in items))
        positive = (1.-q0)*math.fsum(c.weight for c in pp)
        post_ppp = [Component(c.birth,c.start,c.end,c.alive,c.weight*q0,c.mean,c.covariance)
                    for c in pp if c.weight*q0>0]
        clutter = []
        for item,y,_ in marks:
            c=self.model.clutter_density(y-item['bias'],item['clutter'],item['extra'])
            if c<0 or not math.isfinite(c):
                raise NumericInconclusive('invalid clutter mark density')
            clutter.append(c)
        void = -math.fsum(v['clutter'] for v in items)-positive
        observations = {}
        for mask in range(1,full+1):
            observations[mask]=[(marks[i][0],marks[i][1]) for i in range(n) if mask&(1<<i)]
        meter=WorkMeter(self.budget.max_associations,self.budget.timeout_seconds)
        new_by_mask={}
        for mask,obs in observations.items():
            meter.tick()
            mass, comps=_weights_for_block(pp,obs,q0,self.model)
            if mass>0.:
                ids=tuple(marks[i][2] for i in range(n) if mask&(1<<i))
                key='cluster/'+ '|'.join(ids)
                new_by_mask[mask]=(mass,GaussianBernoulli(key,1.,comps,ids))

        options_by_hyp=[]
        for hyp in hypotheses:
            options=[]
            for tr in hyp.tracks:
                no_return=[]
                for c in tr.components:
                    factor=q0 if c.alive else 1.
                    if factor*c.weight>0:
                        no_return.append(Component(c.birth,c.start,c.end,c.alive,
                                                   c.weight*factor,c.mean,c.covariance))
                q, no_return=normalize_components(no_return)
                l0=1.-tr.existence+tr.existence*q
                pertrack=[]
                if l0>0:
                    pertrack.append((0,l0,GaussianBernoulli(tr.label,
                                    tr.existence*q/l0,no_return,tr.detections)))
                for mask,obs in observations.items():
                    meter.tick()
                    mass,comps=_weights_for_block(tr.components,obs,q0,self.model)
                    like=tr.existence*mass
                    if like>0:
                        ids=tuple(marks[i][2] for i in range(n) if mask&(1<<i))
                        pertrack.append((mask,like,GaussianBernoulli(tr.label,1.,comps,
                                                                     tr.detections+ids)))
                options.append(pertrack)
            options_by_hyp.append(options)

        all_candidates=[]
        def partition_rest(rem, weight, tracks):
            meter.tick()
            if not rem:
                all_candidates.append((weight,tuple(tracks)))
                return
            first=rem & -rem
            index=first.bit_length()-1
            # First unassigned mark is independent clutter.
            if clutter[index]>0:
                partition_rest(rem^first,weight*clutter[index],tracks)
            # Or it participates in exactly one newly detected PPP cluster.
            sub=rem
            while sub:
                if (sub&first) and sub in new_by_mask:
                    mass,tr=new_by_mask[sub]
                    partition_rest(rem^sub,weight*mass,tracks+(tr,))
                sub=(sub-1)&rem

        def old_assign(options, i, remaining, weight, tracks):
            meter.tick()
            if i==len(options):
                partition_rest(remaining,weight,tracks)
                return
            for mask,like,tr in options[i]:
                if mask & ~remaining:
                    continue
                old_assign(options,i+1,remaining^mask,weight*like,
                           tracks+((tr,) if tr.existence>0 else ()))

        for hyp, opts in zip(hypotheses,options_by_hyp):
            if hyp.weight>0:
                old_assign(opts,0,full,hyp.weight,())
        if not all_candidates:
            raise ZeroLikelihood('no positive multi-return association under model')
        weights=[w for w,_ in all_candidates]
        if any(w<0 or not math.isfinite(w) for w in weights):
            raise NumericInconclusive('invalid multi-return candidate mass')
        z=math.fsum(weights)
        if z<=0:
            raise NumericInconclusive('underflow in multi-return candidate normalizer')
        inc=void+math.log(z)
        if not math.isfinite(inc):
            raise NumericInconclusive('nonfinite multi-return predictive log-evidence')
        candidates=sorted(all_candidates,key=lambda x:-x[0])
        keep=candidates[:self.budget.max_hypotheses] if self.budget.max_hypotheses is not None else candidates
        kept_mass=math.fsum(w for w,_ in keep)
        if kept_mass<=0:
            raise NumericInconclusive('no positive retained multi-return hypothesis mass')
        normalized=[]
        for w,tracks in keep:
            prob=w/kept_mass
            if prob<=0 or not math.isfinite(prob):
                raise NumericInconclusive('multi-return posterior hypothesis underflow')
            normalized.append(GaussianHypothesis(prob,tracks))
        ledger={
            'epoch':epoch.epoch,'stage':'POISSON_CLUSTER_MULTI_RETURN_UPDATE',
            'model_family':'CONDITIONAL_GAUSSIAN_EXTENDED_TARGET_POISSON_IID_V1',
            'active_opportunities':len(items),'observed_marks':n,
            'opportunity_event_ids':[v['op'].event_id for v in items],
            'factor_source_roots':[v['op'].raw_origin_sha256 or v['op'].source_sha256 for v in items],
            'independent_conditional_sensors':True,
            'source_opportunity_digest':digest(epoch.to_dict()),
            'return_profile_digest':self.returns.digest,
            'target_void_mass':positive,'clutter_void_mass':math.fsum(v['clutter'] for v in items),
            'log_predictive_density':inc,
            'hypothesis_candidates':len(candidates),
            'hypotheses_retained':len(keep),
            'discarded_mass_this_update':max(0.,1.-kept_mass/z),
            'association_work':meter.used,
            'numerical_semantics':'BINARY64_EXACT_REPRESENTED_ASSOCIATIONS',
            'scientific_claim':'SOFT_ONLY',
        }
        return post_ppp, normalized, inc, ledger

    def update_batch(self, batch: GaussianPhysicalEpoch, field) -> float:
        if not isinstance(batch,GaussianPhysicalEpoch) or batch.epoch != self.epoch+1:
            raise Refusal('continuous multi-return physical epoch must follow prior epoch')
        path=np.asarray(field,float)
        if path.shape!=(self.model.K,) or not np.all(np.isfinite(path)):
            raise Refusal('conditional field dimensions/nonfinite')
        trial_epochs=self._epochs+(batch,)
        trial_fields=self._fields+(tuple(map(float,path)),)
        # Full-prefix input validation enforces unique raw evidence across time.
        prefix_keys={o.event_id for ep in trial_epochs for o in ep.opportunities if o.status=='ACTIVE'}
        prefix_rates={k:self.returns.mean_returns_by_event[k] for k in prefix_keys
                      if k in self.returns.mean_returns_by_event}
        if len(prefix_rates)!=len(prefix_keys):
            raise Refusal('multi-return active opportunity missing frozen return rate')
        prefix_slopes={k:values for k,values in self.returns.field_log_slopes_by_event.items()
                       if k in prefix_keys}
        local_profile=PoissonReturnProfile(prefix_rates,prefix_slopes)
        prepared=_prep(self.model,trial_epochs,np.asarray(trial_fields),local_profile,self.budget)
        p,opps,by_time,allmarks,_,_=prepared
        if len(allmarks)>6:
            raise BudgetExceeded('multi-return horizon mark cap')
        candidate=self.clone()
        predicted_ppp,predicted_h=candidate._predict(batch.epoch,p[-1])
        this_epoch=[opps[k] for k in by_time[-1]]
        pp,hyps,increment,ledger=candidate._measure(predicted_ppp,predicted_h,this_epoch,batch)
        candidate.ppp=pp
        candidate.hypotheses=hyps
        candidate.epoch=batch.epoch
        candidate.log_evidence+=increment
        candidate.ledger.append(ledger)
        candidate._epochs=trial_epochs
        candidate._fields=trial_fields
        self.ppp=candidate.ppp
        self.hypotheses=candidate.hypotheses
        self.epoch=candidate.epoch
        self.log_evidence=candidate.log_evidence
        self.ledger=candidate.ledger
        self._epochs=candidate._epochs
        self._fields=candidate._fields
        return self.log_evidence

    def run_epochs(self,epochs,fields):
        if self.epoch!=-1:
            raise Refusal('run_epochs requires fresh filter; use update_batch for continuation')
        if not isinstance(epochs,(tuple,list)) or not 1<=len(epochs)<=4:
            raise Refusal('bounded Poisson-cluster PMBM requires one to four physical epochs')
        if len(epochs)!=len(fields):
            raise Refusal('field path and physical epoch length mismatch')
        keys={o.event_id for ep in epochs for o in ep.opportunities if o.status=='ACTIVE'}
        if set(self.returns.mean_returns_by_event)!=keys:
            raise Refusal('multi-return full-profile registry must equal admitted active events')
        trial=self.clone()
        for epoch,field in zip(epochs,fields):
            trial.update_batch(epoch,field)
        self.ppp=trial.ppp
        self.hypotheses=trial.hypotheses
        self.epoch=trial.epoch
        self.log_evidence=trial.log_evidence
        self.ledger=trial.ledger
        self._epochs=trial._epochs
        self._fields=trial._fields
        return self.summary()

    def summary(self,cardinality_tail=1e-10):
        out=super().summary(cardinality_tail)
        out.update({'kind':'gaussian_poisson_cluster_pmbm',
                    'return_profile_digest':self.returns.digest,
                    'source_epochs_digest':digest([e.to_dict() for e in self._epochs]),
                    'numerical_scope':'BOUNDED_CONDITIONAL_GAUSSIAN_PPP_MBM_BINARY64',
                    'represented_hypotheses_untruncated':self.budget.max_hypotheses is None or
                                             all(v['discarded_mass_this_update']==0 for v in self.ledger),
                    'scientific_claim':'SOFT_ONLY'})
        return out

    def checkpoint(self):
        if self.epoch<0:
            raise Refusal('cannot snapshot an empty multi-return computation')
        state=self.state_dict()
        return {'schema':'FFBBP_CLUSTER_PMBM_REPLAY_CHECKPOINT_V1',
                'model_digest':self.model.digest,'return_profile_digest':self.returns.digest,
                'budget':{'max_hypotheses':self.budget.max_hypotheses,
                          'history_lag':self.budget.history_lag},
                'epochs':[ep.to_dict() for ep in self._epochs],
                'fields':[list(f) for f in self._fields],
                'state_digest':digest(state),
                'scientific_claim':'SOFT_ONLY'}

    @classmethod
    def verify_checkpoint(cls,model,returns,checkpoint,budget=Budget()):
        if checkpoint.get('schema')!='FFBBP_CLUSTER_PMBM_REPLAY_CHECKPOINT_V1' or checkpoint.get('model_digest')!=model.digest or checkpoint.get('return_profile_digest')!=returns.digest:
            raise Refusal('multi-return checkpoint model/profile identity')
        if checkpoint.get('budget')!={'max_hypotheses':budget.max_hypotheses,'history_lag':budget.history_lag}:
            raise Refusal('multi-return checkpoint budget identity')
        try:
            epochs=tuple(GaussianPhysicalEpoch.from_dict(x) for x in checkpoint['epochs'])
            fields=checkpoint['fields']
        except (KeyError,TypeError,ValueError) as exc:
            raise Refusal('malformed multi-return checkpoint') from exc
        instance=cls(model,returns,budget)
        instance.run_epochs(epochs,fields)
        if digest(instance.state_dict())!=checkpoint.get('state_digest'):
            raise Refusal('multi-return checkpoint state inconsistent with replay')
        return instance


def marginalize_markov_nuisance_pmbm(model,epochs,fields,returns,nuisance,*,budget=Budget()):
    """Exact finite Markov nuisance-path mixture of conditional PMBM filters.

    Output is explicitly a *mixture* over distinct path-conditioned trackers.
    It is NOT one Gaussian/PMBM obtained by plugging in a mean nuisance path.
    """
    from .temporal_sensor_nuisance import FiniteMarkovSensorBias, _apply_path
    if not isinstance(nuisance,FiniteMarkovSensorBias):
        raise Refusal('explicit finite Markov nuisance law required')
    if not isinstance(epochs,(list,tuple)) or not 1<=len(epochs)<=4 or len(epochs)!=len(fields):
        raise Refusal('finite Markov nuisance time horizon 1..4 required')
    n=len(nuisance.initial)
    if n**len(epochs)>min(budget.max_field_paths,64):
        raise BudgetExceeded('finite nuisance PMBM mixture limited to 64 complete paths')
    raw=[]
    for path in product(range(n),repeat=len(epochs)):
        p=nuisance.initial[path[0]]
        for t in range(1,len(epochs)):
            p*=nuisance.transition[path[t-1]][path[t]]
        if p<=0:
            continue
        trans=_apply_path(model,epochs,nuisance,path)
        state=GaussianClusterPMBM(model,returns,budget)
        state.run_epochs(trans,fields)
        raw.append((path,p, state))
    if not raw:
        raise NumericInconclusive('all nuisance paths have zero prior')
    logw=np.array([math.log(p)+st.log_evidence for _,p,st in raw],float)
    z=float(logsumexp(logw))
    if not math.isfinite(z):
        raise NumericInconclusive('finite nuisance PMBM evidence nonfinite')
    weights=np.exp(logw-z)
    posterior=np.zeros((len(epochs),n),float)
    for w,(path,_,state) in zip(weights,raw):
        for t,value in enumerate(path):
            posterior[t,value]+=w
    if any(abs(math.fsum(row)-1)>1e-10 for row in posterior):
        raise NumericInconclusive('nuisance posterior normalization')
    return {'status':'BOUNDED_FINITE_NUISANCE_MIXTURE_OF_CONDITIONAL_POISSON_CLUSTER_PMBM',
            'log_evidence':z,'nuisance_state_posterior':posterior.tolist(),
            'represented_nuisance_paths':len(raw),
            'path_evidence':[{'path':list(path),'posterior_weight':float(w),
                              'conditional_log_evidence':state.log_evidence,
                              'conditional_posterior_state_digest':digest(state.state_dict()),
                              'conditional_expected_live_count':state.summary()['expected_live_count']}
                             for w,(path,_,state) in zip(weights,raw)],
            'posterior_expected_live_count':float(math.fsum(w*state.summary()['expected_live_count']
                                                         for w,(_,_,state) in zip(weights,raw))),
            'source_opportunity_digest':digest([ep.to_dict() for ep in epochs]),
            'model_digest':model.digest,'return_profile_digest':returns.digest,
            'nuisance_model_digest':nuisance.digest,'scientific_claim':'SOFT_ONLY',
            'single_collapsed_pmbm':False}
