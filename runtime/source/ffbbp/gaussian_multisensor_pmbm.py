"""Conditional continuous-Gaussian PMBM, one prediction per physical epoch.

Separate independent, point-target sensor opportunities may be updated in a
fixed deterministic order without inserting extra target survival, births or
motion. With unlimited represented hypotheses, the likelihood is checked
against two independent multi-sensor Janossy references. Any truncation is
local and explicitly diagnostic, never a global posterior certificate.
"""
from __future__ import annotations
import math,copy
import numpy as np
from scipy.special import logsumexp
from .common import Budget, WorkMeter, Refusal, BudgetExceeded, ZeroLikelihood, NumericInconclusive
from .assignment import ranked_assignments
from .gaussian_pmbm import (GaussianPMBM, GaussianBernoulli, GaussianHypothesis,
                             Component, predict_component, normalize_components)
from .gaussian_multisensor_reference import validate_epochs


def conditioned_component(c, y, model, sensor):
    X = model.X; dim = len(c.mean)
    H = np.zeros((model.M,dim))
    H[:, -X:]=sensor['H']
    v = np.asarray(y)-H@c.mean-sensor['offset']
    R = sensor['R']
    S = H@c.covariance@H.T + R
    dens = model.density(v,np.zeros(model.M),S)
    K = np.linalg.solve(S,H@c.covariance).T
    mean=c.mean+K@v
    I=np.eye(dim)
    C=(I-K@H)@c.covariance@(I-K@H).T+K@R@K.T
    return dens,Component(c.birth,c.start,c.end,c.alive,c.weight,mean,(C+C.T)/2)


class GaussianMultiSensorPMBM(GaussianPMBM):
    """A separate extension class; original GaussianPMBM.update remains unchanged."""
    def update_batch(self, batch, field, budget=None):
        from .gaussian_multisensor_reference import GaussianPhysicalEpoch
        if not isinstance(batch,GaussianPhysicalEpoch) or batch.epoch!=self.epoch+1:
            raise Refusal('Gaussian multi-sensor physical epoch order')
        if budget is not None:raise Refusal('set the budget on construction; cannot mutate during inference')
        if batch.epoch>=4 or len(batch.opportunities)>6:
            raise BudgetExceeded('bounded continuous Gaussian epoch/opportunity cap')
        already=sum(r['mark_count'] for r in self.ledger if r.get('stage')=='POINT_SENSOR_UPDATE_NO_PREDICTION')
        if already+sum(len(o.marks) for o in batch.opportunities)>6:
            raise BudgetExceeded('bounded continuous Gaussian total mark cap')
        field=np.asarray(field,float)
        if field.shape!=(self.model.K,) or not np.all(np.isfinite(field)):
            raise Refusal('invalid physical field')
        # Check all sensors before mutating the hypothesis state, so failures do
        # not partially update it. Public update_batch is transactional.
        if len({o.sensor_id for o in batch.opportunities})!=len(batch.opportunities):
            raise Refusal('duplicate physical sensor in one epoch')
        if len({o.source_sha256 if o.raw_origin_sha256 is None else o.raw_origin_sha256 for o in batch.opportunities})!=len(batch.opportunities):
            raise Refusal('duplicate raw observation source in one epoch')
        seen_ids={r['event_id'] for r in self.ledger if r.get('stage')=='POINT_SENSOR_UPDATE_NO_PREDICTION'}
        seen_digests={r['raw_origin_sha256'] for r in self.ledger if r.get('stage')=='POINT_SENSOR_UPDATE_NO_PREDICTION'}
        for o in batch.opportunities:
            if o.event_id in seen_ids or (o.source_sha256 if o.raw_origin_sha256 is None else o.raw_origin_sha256) in seen_digests:
                raise Refusal('duplicate cross-epoch sensor evidence')
        prior_epochs=[r for r in self.ledger if r.get('stage')=='PHYSICAL_PREDICTION_ONCE']
        if prior_epochs and batch.time_start < prior_epochs[-1]['time_end']:
            raise Refusal('physical event time reversal in incremental filter')
        candidate=self.clone()
        candidate._current_batch_time_start=batch.time_start
        candidate._current_batch_time_end=batch.time_end
        candidate._predict_one_physical_epoch(batch.epoch,field)
        base=candidate.model.parameters(batch.epoch,field,True,1.,1.)
        for op in batch.opportunities:
            if op.status=='UNKNOWN':raise Refusal('unknown sensor availability requires likelihood model')
            if not(batch.time_start<=op.clock_lower<=op.clock_upper<batch.time_end):
                raise Refusal('physical epoch/clock mismatch')
            if op.status=='UNAVAILABLE':continue
            if any(len(row)!=candidate.model.M for row in op.marks):raise Refusal('mark dimension')
            if op.measurement_matrix is not None and np.shape(op.measurement_matrix)!=(candidate.model.M,candidate.model.X):raise Refusal('H dimension')
            if op.measurement_bias is not None and np.shape(op.measurement_bias)!=(candidate.model.M,):raise Refusal('bias dimension')
            if op.extra_covariance is not None and np.shape(op.extra_covariance)!=(candidate.model.M,candidate.model.M):raise Refusal('covariance dimension')
            X=candidate.model
            extra=np.zeros((X.M,X.M)) if op.extra_covariance is None else np.asarray(op.extra_covariance,float)
            H=X.observation_matrix if op.measurement_matrix is None else np.asarray(op.measurement_matrix,float)
            bias=np.zeros(X.M) if op.measurement_bias is None else np.asarray(op.measurement_bias,float)
            sensor={'H':H,'R':X.observation_covariance+extra,'offset':base['observation_offset']+bias,
                    'bias':bias,'extra':extra,'pd':base['detection']*op.detection_scale,
                    'clutter':base['clutter_rate']*op.clutter_scale}
            candidate._measure_one_opportunity(op,sensor)
        self.ppp=candidate.ppp
        self.hypotheses=candidate.hypotheses
        self.epoch=candidate.epoch
        self.log_evidence=candidate.log_evidence
        self.ledger=candidate.ledger
        return self.log_evidence

    def _predict_one_physical_epoch(self,t,field):
        model=self.model
        par=model.parameters(t,field,True,1.,1.)
        ps=par['survival']
        new_ppp=[]
        for c in self.ppp:
            x=predict_component(c,model,par,t,self.budget.history_lag)
            x.weight*=ps
            if x.weight>0:new_ppp.append(x)
        for i,b in enumerate(par['beta']):
            if b>0:new_ppp.append(Component(t,t,t,True,float(b),par['birth_means'][i].copy(),model.birth_covariances[i].copy()))
        if len(new_ppp)>self.budget.max_paths:raise BudgetExceeded('Gaussian PPP components after prediction')
        new_h=[]
        for hyp in self.hypotheses:
            tracks=[]
            for tr in hyp.tracks:
                comps=[]
                for c in tr.components:
                    if c.alive:
                        if ps<1:comps.append(Component(c.birth,c.start,c.end,False,c.weight*(1-ps),c.mean,c.covariance))
                        if ps>0:
                            d=predict_component(c,model,par,t,self.budget.history_lag)
                            d.weight*=ps
                            comps.append(d)
                    else:comps.append(c)
                if len(comps)>self.budget.max_paths:raise BudgetExceeded('Gaussian predicted Bernoulli component budget')
                _,comps=normalize_components(comps)
                tracks.append(GaussianBernoulli(tr.label,tr.existence,comps,tr.detections))
            new_h.append(GaussianHypothesis(hyp.weight,tuple(tracks)))
        self.ppp=new_ppp
        self.hypotheses=new_h
        self.epoch=t
        self.ledger.append({'epoch':t,'stage':'PHYSICAL_PREDICTION_ONCE','field':field.tolist(),
                            'source_observation_count':0,'time_start':self._current_batch_time_start, 'time_end':self._current_batch_time_end, 'scope':'CONDITIONAL_GAUSSIAN'})

    def _measure_one_opportunity(self,op,sensor):
        model=self.model
        pd=sensor['pd']
        meter=WorkMeter(self.budget.max_associations,self.budget.timeout_seconds)
        raw_ppp=self.ppp
        detected_mass=pd*math.fsum(c.weight for c in raw_ppp)
        after_ppp=[Component(c.birth,c.start,c.end,c.alive,c.weight*(1-pd),c.mean,c.covariance)
                   for c in raw_ppp if c.weight*(1-pd)>0]
        newcomer=[]
        for j,y in enumerate(op.marks):
            components=[]
            for c in raw_ppp:
                L,d=conditioned_component(c,y,model,sensor)
                d.weight*=pd*L
                if d.weight>0:components.append(d)
            e,components=normalize_components(components)
            cl=model.clutter_density(np.asarray(y)-sensor['bias'],sensor['clutter'],sensor['extra'])
            total=e+cl
            newcomer.append((total,GaussianBernoulli(f'{op.event_id}:{j}',e/total if total>0 else 0.,components,(f'{op.event_id}:{j}',))))
        candidate=[];totals=[]
        for hyp in self.hypotheses:
            options=[]
            for tr in hyp.tracks:
                # This sensor is at exactly the *same physical epoch* as other
                # sensors; no transition, survival/death or birth is applied.
                missed=[Component(c.birth,c.start,c.end,c.alive,c.weight*(1-pd if c.alive else 1),c.mean,c.covariance)
                        for c in tr.components]
                q,missed=normalize_components(missed)
                L0=1-tr.existence+tr.existence*q
                opts=[]
                if L0>0:opts.append((-1,L0,GaussianBernoulli(tr.label,tr.existence*q/L0,missed,tr.detections)))
                for j,y in enumerate(op.marks):
                    detections=[]
                    for c in tr.components:
                        if c.alive:
                            L,d=conditioned_component(c,y,model,sensor)
                            d.weight*=pd*L
                            if d.weight>0:detections.append(d)
                    e,detections=normalize_components(detections)
                    if e*tr.existence>0:
                        opts.append((j,e*tr.existence,GaussianBernoulli(tr.label,1.,detections,tr.detections+(f'{op.event_id}:{j}',))))
                options.append(opts)
            lp,ranked=ranked_assignments(options,[q for q,_ in newcomer],self.budget.max_hypotheses,meter)
            totals.append(math.log(hyp.weight)+lp)
            for v,choices,unused in ranked:
                final=[options[i][choice][2] for i,choice in enumerate(choices) if options[i][choice][2].existence>0]
                final.extend(tr for j,(_,tr) in enumerate(newcomer) if unused>>j&1 and tr.existence>0)
                candidate.append((math.log(hyp.weight)+v,tuple(final)))
        if not candidate:raise ZeroLikelihood('no Gaussian multisensor associations')
        z=float(logsumexp(totals))
        inc=-sensor['clutter']-detected_mass+z
        if not math.isfinite(inc):raise NumericInconclusive('nonfinite Gaussian multisensor evidence')
        candidate.sort(key=lambda x:-x[0])
        kept=candidate if self.budget.max_hypotheses is None else candidate[:self.budget.max_hypotheses]
        zk=float(logsumexp([v for v,_ in kept]))
        if any(math.exp(v-zk)==0 for v,_ in kept):raise NumericInconclusive('Gaussian multisensor hypothesis weight underflow')
        self.hypotheses=[GaussianHypothesis(math.exp(v-zk),tr) for v,tr in kept]
        self.ppp=after_ppp
        self.log_evidence+=inc
        self.ledger.append({'epoch':op.epoch,'stage':'POINT_SENSOR_UPDATE_NO_PREDICTION','sensor_id':op.sensor_id,
                            'event_id':op.event_id,'source_sha256':op.source_sha256, 'raw_origin_sha256':op.source_sha256 if op.raw_origin_sha256 is None else op.raw_origin_sha256, 'event_digest':op.digest,'mark_count':len(op.marks),
                            'log_increment':inc,'hypothesis_local_discarded_mass':max(0.,-math.expm1(zk-z)),
                            'association_work':meter.used,
                            'conditional_sensor_independence':True})

    def run_epochs(self,epochs,fields):
        validate_epochs(self.model,epochs,fields)
        for ep,f in zip(epochs,fields):
            self.update_batch(ep,f)
        return self.summary()
