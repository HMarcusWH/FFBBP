"""Bounded exact-represented finite site/extent Poisson-cluster PPP + MBM.

Unlike a Gaussian-mixture 'extent' label, the joint site/extent distribution is
itself explicitly represented and preserved across survival, splitting of
uncertain return-origin assignments and smoothing. Conditional independence is
between physical PPP objects; no interacting G-family closure is claimed.
"""
from __future__ import annotations
from dataclasses import asdict
import copy
import math
from typing import Any
from .common import Budget, BudgetExceeded, Refusal, NumericInconclusive, ZeroLikelihood, WorkMeter, digest
from .pmbm import Bernoulli, Hypothesis, _add
from .finite_extent_reference import FiniteExtentModel, _admit
from .gaussian_multisensor_reference import GaussianPhysicalEpoch


def _weighted(paths, multiplier):
    rows={key:float(w)*multiplier(key[2][-1]) for key,w in paths.items()}
    mass=math.fsum(rows.values())
    return mass,({k:v/mass for k,v in rows.items() if v>0} if mass>0 else {})


class FiniteExtentClusterPMBM:
    def __init__(self,model:FiniteExtentModel,budget=Budget()):
        if not isinstance(model,FiniteExtentModel):raise Refusal('finite-extent PMBM requires explicit model')
        self.model=model;self.budget=budget
        self.ppp={};self.hypotheses=[Hypothesis(1.,())]
        self.epoch=-1;self.log_evidence=0.;self.ledger=[];self._epochs=()

    def clone(self):
        clone=type(self)(self.model,self.budget)
        clone.ppp=copy.deepcopy(self.ppp)
        clone.hypotheses=copy.deepcopy(self.hypotheses)
        clone.epoch=self.epoch
        clone.log_evidence=self.log_evidence
        clone.ledger=copy.deepcopy(self.ledger)
        clone._epochs=self._epochs
        return clone

    def _advance(self,paths,*,keep_dead):
        result={}
        for (b,start,seq),weight in paths.items():
            z=seq[-1]
            if z==-1:
                if keep_dead:self._put(result,b,start,seq+(-1,),weight)
                continue
            surv=self.model.survival[z]
            if keep_dead and surv<1:self._put(result,b,start,seq+(-1,),weight*(1.-surv))
            for nz,p in enumerate(self.model.transition[z]):
                if p>0 and surv>0:
                    self._put(result,b,start,seq+(nz,),weight*surv*p)
        if len(result)>self.budget.max_paths:raise BudgetExceeded('joint-state trajectory prediction budget exceeded')
        return result

    def _put(self,d,b,start,seq,weight):
        lag=self.budget.history_lag
        if lag is not None and len(seq)>lag:
            start+=len(seq)-lag;seq=seq[-lag:]
        _add(d,(b,start,seq),weight)

    def _predict(self,t):
        ppp=self._advance(self.ppp,keep_dead=False) if t else {}
        for z,w in enumerate(self.model.birth):
            if w>0:_add(ppp,(t,t,(z,)),w)
        if len(ppp)>self.budget.max_paths:raise BudgetExceeded('undetected PPP path budget exceeded')
        hyps=[]
        for hyp in self.hypotheses:
            tracks=[]
            for tr in hyp.tracks:
                paths=self._advance(tr.paths,keep_dead=True)
                total=math.fsum(paths.values())
                if not total>0:raise NumericInconclusive('predicted track path mass is zero')
                tracks.append(Bernoulli(tr.label,tr.existence,{k:v/total for k,v in paths.items()},tr.detections))
            hyps.append(Hypothesis(hyp.weight,tuple(tracks)))
        return ppp,hyps

    def _measure(self,ppp,hyps,parts,t):
        q=parts['q'][t]
        offset_marks=[(j,k,row,label) for j,(k,row,label) in enumerate(parts['marks']) if parts['records'][k]['t']==t]
        count=len(offset_marks);full=(1<<count)-1
        if any(len(h.tracks)+count>self.budget.max_tracks for h in hyps):
            raise BudgetExceeded('represented finite-extent track count budget exceeded')
        clutter=[parts['clutter'][j] for j,_,_,_ in offset_marks]
        factors=[parts['g'][j] for j,_,_,_ in offset_marks]
        labels=[label for _,_,_,label in offset_marks]
        active=[parts['records'][k]['op'].event_id for k in parts['by_epoch'][t]]
        mass_positive=math.fsum(w*(1-float(q[key[2][-1]])) for key,w in ppp.items())
        retained_ppp={key:w*float(q[key[2][-1]]) for key,w in ppp.items() if w*q[key[2][-1]]>0}
        meter=WorkMeter(self.budget.max_associations,self.budget.timeout_seconds)
        masks=range(1,full+1)
        def target_multiplier(mask):
            def fn(z):
                if z<0:return 0.
                value=float(q[z])
                for i in range(count):
                    if mask>>i&1:value*=float(factors[i][z])
                return value
            return fn
        target_by_mask={}
        for mask in masks:
            meter.tick()
            mass,post=_weighted(ppp,target_multiplier(mask))
            if mass>0:
                hits=tuple(labels[i] for i in range(count) if mask>>i&1)
                target_by_mask[mask]=(mass,Bernoulli('extent-cluster/'+ '|'.join(hits),1.,post,hits))
        candidate=[]
        def partition_unclaimed(rem,w,tracks):
            meter.tick()
            if not rem:
                candidate.append((w,tracks));return
            least=rem&-rem;index=least.bit_length()-1
            if clutter[index]>0:partition_unclaimed(rem^least,w*clutter[index],tracks)
            sub=rem
            while sub:
                if sub&least and sub in target_by_mask:
                    like,new=target_by_mask[sub]
                    partition_unclaimed(rem^sub,w*like,tracks+(new,))
                sub=(sub-1)&rem
        def old_assign(opts,i,remaining,w,tracks):
            meter.tick()
            if i==len(opts):partition_unclaimed(remaining,w,tracks);return
            for mask,like,tr in opts[i]:
                if mask&~remaining:continue
                old_assign(opts,i+1,remaining^mask,w*like,
                           tracks+((tr,) if tr.existence>0 else ()))
        for hyp in hyps:
            options=[]
            for track in hyp.tracks:
                opts=[]
                qmiss,post=_weighted(track.paths,lambda z:(float(q[z]) if z>=0 else 1.))
                like=1.-track.existence+track.existence*qmiss
                if like>0:
                    opts.append((0,like,Bernoulli(track.label,track.existence*qmiss/like,post,track.detections)))
                for mask in masks:
                    meter.tick()
                    mass,post=_weighted(track.paths,target_multiplier(mask))
                    if track.existence*mass>0:
                        hits=tuple(labels[i] for i in range(count) if mask>>i&1)
                        opts.append((mask,track.existence*mass,Bernoulli(track.label,1.,post,track.detections+hits)))
                options.append(opts)
            if hyp.weight>0:old_assign(options,0,full,hyp.weight,())
        if not candidate:raise ZeroLikelihood('no legal finite extent target/clutter partition')
        total=math.fsum(w for w,_ in candidate)
        if total<=0 or not math.isfinite(total):raise NumericInconclusive('finite-extent partition evidence underflow')
        local_clutter=math.fsum(parts['records'][k]['sensor']['clutter_rate'] for k in parts['by_epoch'][t])
        inc= -local_clutter-mass_positive+math.log(total)
        if not math.isfinite(inc):raise NumericInconclusive('finite-extent evidence nonfinite')
        candidate.sort(key=lambda x:-x[0]);keep=candidate[:self.budget.max_hypotheses] if self.budget.max_hypotheses is not None else candidate
        kept_total=math.fsum(w for w,_ in keep)
        if not kept_total>0:raise NumericInconclusive('all retained hypotheses zero')
        post_h=[]
        for w,tracks in keep:
            prob=w/kept_total
            if prob==0 or not math.isfinite(prob):raise NumericInconclusive('underflow in retained hypothesis')
            post_h.append(Hypothesis(prob,tracks))
        led={'epoch':t,'profile':'FINITE_STATE_EXTENT_POISSON_GAUSSIAN',
             'active_opportunity_ids':active,'observed_marks':count,
             'candidate_count':len(candidate),'hypotheses_retained':len(post_h),
             'discarded_mass_this_update':max(0.,1.-kept_total/total),
             'undetected_positive_intensity':mass_positive,'local_clutter_rate':local_clutter,
             'log_predictive_density':inc,'association_work':meter.used,
             'claim':'SOFT_ONLY'}
        return retained_ppp,post_h,inc,led

    def update_batch(self,epoch:GaussianPhysicalEpoch):
        if not isinstance(epoch,GaussianPhysicalEpoch) or epoch.epoch!=self.epoch+1:
            raise Refusal('finite-extent PMBM requires next contiguous physical epoch')
        all_epochs=self._epochs+(epoch,)
        parts=_admit(self.model,all_epochs,self.budget)
        trial=self.clone()
        ppp,hyps=trial._predict(epoch.epoch)
        new_ppp,new_hyps,inc,ledger=trial._measure(ppp,hyps,parts,epoch.epoch)
        trial.ppp=new_ppp;trial.hypotheses=new_hyps
        trial.epoch=epoch.epoch;trial.log_evidence+=inc;trial.ledger.append(ledger)
        trial._epochs=all_epochs
        # Only commit after ALL calculations and validations succeed.
        self.__dict__.update(trial.__dict__)
        return inc

    def run_epochs(self,epochs):
        if self.epoch!=-1:raise Refusal('fresh filter required for run_epochs')
        trial=self.clone()
        for ep in epochs:trial.update_batch(ep)
        if trial.epoch<0:raise Refusal('no observed physical epoch')
        self.__dict__.update(trial.__dict__)
        return self.summary()

    def state_dict(self):
        def paths(x):return [[b,start,list(seq),v] for (b,start,seq),v in sorted(x.items())]
        return {'schema':'FINITE_EXTENT_PMBM_STATE_V1','model_digest':self.model.digest,
                'epoch':self.epoch,'log_evidence':self.log_evidence,
                'ppp':paths(self.ppp),
                'hypotheses':[{'weight':h.weight,'tracks':[{'label':t.label,'existence':t.existence,
                    'paths':paths(t.paths),'detections':list(t.detections)} for t in h.tracks]} for h in self.hypotheses],
                'ledger':copy.deepcopy(self.ledger)}

    def summary(self):
        live=[0.]*self.model.L;ppp_mass=math.fsum(self.ppp.values())
        for key,w in self.ppp.items():live[key[2][-1]]+=w
        expected_detected=0.
        for hyp in self.hypotheses:
            for tr in hyp.tracks:
                expected_detected+=hyp.weight*tr.existence
                for key,p in tr.paths.items():
                    if key[2][-1]>=0:live[key[2][-1]]+=hyp.weight*tr.existence*p
        if not math.isclose(math.fsum(h.weight for h in self.hypotheses),1,abs_tol=1e-12,rel_tol=0):
            raise NumericInconclusive('hypothesis probabilities do not normalize')
        return {'family':'FINITE_EXTENT_POISSON_CLUSTER_PMBM','model_digest':self.model.digest,
                'status':'EXACT_REPRESENTED_FINITE_BINARY64' if all(x['discarded_mass_this_update']<1e-14 for x in self.ledger) else 'HYPOTHESIS_TRUNCATED_DIAGNOSTIC',
                'epoch':self.epoch,'log_evidence':self.log_evidence,
                'joint_site_extent_state_intensity':live,
                'ppp_live_mass':ppp_mass,
                'represented_hypotheses':len(self.hypotheses),
                'expected_detected_history_count':expected_detected,
                'per_epoch_approximation_ledger':copy.deepcopy(self.ledger),
                'source_epochs_digest':digest([ep.to_dict() for ep in self._epochs]),
                'scientific_claim':'SOFT_ONLY'}

    def checkpoint(self):
        if self.epoch<0:raise Refusal('empty finite extent posterior cannot be checkpointed')
        return {'schema':'FINITE_EXTENT_PMBM_CHECKPOINT_V1',
                'model_digest':self.model.digest,
                'budget':asdict(self.budget),
                'epochs':[ep.to_dict() for ep in self._epochs],
                'state_digest':digest(self.state_dict()),'scientific_claim':'SOFT_ONLY'}

    @classmethod
    def verify_checkpoint(cls,model,checkpoint,budget=Budget()):
        if not isinstance(checkpoint,dict) or set(checkpoint)!={'schema','model_digest','budget','epochs','state_digest','scientific_claim'} or checkpoint['schema']!='FINITE_EXTENT_PMBM_CHECKPOINT_V1':
            raise Refusal('invalid finite extent checkpoint schema')
        if checkpoint['model_digest']!=model.digest or checkpoint['budget']!=asdict(budget) or checkpoint['scientific_claim']!='SOFT_ONLY':
            raise Refusal('finite extent checkpoint model, budget or claim mismatch')
        try:epochs=[GaussianPhysicalEpoch.from_dict(ep) for ep in checkpoint['epochs']]
        except (KeyError,TypeError,ValueError) as exc:raise Refusal('invalid checkpoint epochs') from exc
        instance=cls(model,budget);instance.run_epochs(epochs)
        if digest(instance.state_dict())!=checkpoint['state_digest']:
            raise Refusal('checkpoint state does not match independent recomputation')
        return instance
