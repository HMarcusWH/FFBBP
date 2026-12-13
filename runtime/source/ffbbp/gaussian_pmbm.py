"""Full Gaussian trajectory-PMBM conditional on a common field path.

Component densities retain joint trajectory covariances and uncertain physical
birth/death times. Gaussian updates condition the entire retained trajectory,
not just the current point estimate. Ranked global assignment preserves
correlations; any truncation records exact local removed posterior mass.
"""
from __future__ import annotations
from dataclasses import dataclass
import copy,math
import numpy as np
from scipy.special import logsumexp
from scipy.stats import poisson
from .common import Budget,WorkMeter,Refusal,BudgetExceeded,NumericInconclusive,ZeroLikelihood,plain
from .assignment import ranked_assignments

@dataclass
class Component:
    birth:int
    start:int
    end:int
    alive:bool
    weight:float
    mean:np.ndarray
    covariance:np.ndarray
@dataclass
class GaussianBernoulli:
    label:str
    existence:float
    components:list[Component]
    detections:tuple[str,...]
@dataclass
class GaussianHypothesis:
    weight:float
    tracks:tuple[GaussianBernoulli,...]


def predict_component(c,model,par,t,lag):
    X=model.X;A=par['A'];Q=model.process_covariance;m=c.mean;C=c.covariance
    newm=np.concatenate([m,A@m[-X:]+par['u']]);cross=C[:,-X:]@A.T
    newC=np.block([[C,cross],[cross.T,A@C[-X:,-X:]@A.T+Q]])
    start=c.start
    if lag is not None and len(newm)>lag*X:
        excess=len(newm)-lag*X;start+=excess//X;newm=newm[excess:];newC=newC[excess:,excess:]
    return Component(c.birth,start,t,True,c.weight,newm,newC)


def detected_component(c,y,model,par,extra):
    X=model.X;dim=len(c.mean);H=np.zeros((model.M,dim));H[:,-X:]=model.observation_matrix
    R=model.observation_covariance+extra;v=np.asarray(y)-H@c.mean-par['observation_offset'];S=H@c.covariance@H.T+R
    L=model.density(v,np.zeros(model.M),S);K=np.linalg.solve(S,H@c.covariance).T
    mean=c.mean+K@v;I=np.eye(dim);C=(I-K@H)@c.covariance@(I-K@H).T+K@R@K.T
    return L,Component(c.birth,c.start,c.end,c.alive,c.weight,mean,(C+C.T)/2)


def normalize_components(components):
    z=math.fsum(c.weight for c in components)
    if z<=0:return 0.,[]
    return z,[Component(c.birth,c.start,c.end,c.alive,c.weight/z,c.mean,c.covariance) for c in components if c.weight>0]


class GaussianPMBM:
    def __init__(self,model,budget=Budget()):
        self.model=model;self.budget=budget;self.ppp=[];self.hypotheses=[GaussianHypothesis(1.,())];self.epoch=-1;self.log_evidence=0.;self.ledger=[]
    def clone(self):return copy.deepcopy(self)
    def update(self,scan,field):
        if scan.epoch!=self.epoch+1:raise Refusal('Gaussian PMBM scan order')
        if any(len(h.tracks)+len(scan.marks)>self.budget.max_tracks for h in self.hypotheses):raise BudgetExceeded('represented Gaussian trajectory count budget')
        t=scan.epoch;model=self.model;par=model.parameters(t,field,scan.active,scan.detection_scale,scan.clutter_scale);ps=par['survival'];pd=par['detection']
        extra=np.zeros((model.M,model.M)) if scan.extra_covariance is None else np.asarray(scan.extra_covariance,float)
        meter=WorkMeter(self.budget.max_associations,self.budget.timeout_seconds)
        predicted=[]
        for c in self.ppp:
            d=predict_component(c,model,par,t,self.budget.history_lag);d.weight*=ps
            if d.weight>0:predicted.append(d)
        for i,b in enumerate(par['beta']):
            if b>0:predicted.append(Component(t,t,t,True,float(b),par['birth_means'][i].copy(),model.birth_covariances[i].copy()))
        if len(predicted)>self.budget.max_paths:raise BudgetExceeded('Gaussian PPP component budget')
        detected_mass=pd*math.fsum(c.weight for c in predicted)
        newppp=[Component(c.birth,c.start,c.end,c.alive,c.weight*(1-pd),c.mean,c.covariance) for c in predicted if c.weight*(1-pd)>0]
        newcomers=[]
        for j,y in enumerate(scan.marks):
            components=[]
            for c in predicted:
                L,d=detected_component(c,y,model,par,extra);d.weight*=pd*L
                if d.weight>0:components.append(d)
            e,components=normalize_components(components);cl=model.clutter_density(y,par['clutter_rate'],extra);total=e+cl
            newcomers.append((total,GaussianBernoulli(f'{scan.event_id}:{j}',e/total if total>0 else 0.,components,(f'{scan.event_id}:{j}',))))
        candidates=[];partitions=[]
        for hyp in self.hypotheses:
            options=[]
            for tr in hyp.tracks:
                predicted_components=[]
                for c in tr.components:
                    if c.alive:
                        if ps<1:predicted_components.append(Component(c.birth,c.start,c.end,False,c.weight*(1-ps),c.mean,c.covariance))
                        if ps>0:
                            d=predict_component(c,model,par,t,self.budget.history_lag);d.weight*=ps;predicted_components.append(d)
                    else:predicted_components.append(c)
                if len(predicted_components)>self.budget.max_paths:raise BudgetExceeded('Gaussian trajectory mixture budget')
                missed=[Component(c.birth,c.start,c.end,c.alive,c.weight*(1-pd if c.alive else 1.),c.mean,c.covariance) for c in predicted_components]
                q,missed=normalize_components(missed);L0=1-tr.existence+tr.existence*q;opts=[]
                if L0>0:opts.append((-1,L0,GaussianBernoulli(tr.label,tr.existence*q/L0,missed,tr.detections)))
                for j,y in enumerate(scan.marks):
                    ds=[]
                    for c in predicted_components:
                        if c.alive:
                            L,d=detected_component(c,y,model,par,extra);d.weight*=pd*L
                            if d.weight>0:ds.append(d)
                    e,ds=normalize_components(ds)
                    if e*tr.existence>0:opts.append((j,e*tr.existence,GaussianBernoulli(tr.label,1.,ds,tr.detections+(f'{scan.event_id}:{j}',))))
                options.append(opts)
            lp,ranked=ranked_assignments(options,[z for z,_ in newcomers],self.budget.max_hypotheses,meter);partitions.append(math.log(hyp.weight)+lp)
            for logw,choices,unused in ranked:
                final=[options[i][choice][2] for i,choice in enumerate(choices) if options[i][choice][2].existence>0]
                final.extend(tr for j,(_,tr) in enumerate(newcomers) if unused>>j&1 and tr.existence>0)
                candidates.append((math.log(hyp.weight)+logw,tuple(final)))
        if not candidates:raise ZeroLikelihood('zero Gaussian observation support')
        z=float(logsumexp(partitions));inc=-par['clutter_rate']-detected_mass+z;candidates.sort(key=lambda a:-a[0])
        if not math.isfinite(inc):raise NumericInconclusive('nonfinite Gaussian evidence')
        kept=candidates if self.budget.max_hypotheses is None else candidates[:self.budget.max_hypotheses]
        zk=float(logsumexp([a for a,_ in kept]));discard=max(0.,-math.expm1(zk-z))
        if any(math.exp(a-zk)==0 for a,_ in kept):raise NumericInconclusive('Gaussian hypothesis weight underflow')
        self.hypotheses=[GaussianHypothesis(math.exp(a-zk),tr) for a,tr in kept];self.ppp=newppp;self.epoch=t;self.log_evidence+=inc
        self.ledger.append({'epoch':t,'log_predictive_density':inc,'ranked_candidates_generated':len(candidates),'retained':len(kept),'discarded_mass_this_update':discard,'association_work':meter.used,'normalizer':'EXACT_SUBSET_DYNAMIC_PROGRAMME'})
        return inc
    def summary(self,cardinality_tail=1e-10):
        lam=math.fsum(c.weight for c in self.ppp);pn=int(poisson.ppf(1-cardinality_tail,max(lam,1e-300))) if lam else 0
        maxn=max(len(h.tracks) for h in self.hypotheses);card=np.zeros(pn+maxn+1);tracks={};expected=lam
        for hyp in self.hypotheses:
            poly=np.array([1.])
            for tr in hyp.tracks:
                alive=math.fsum(c.weight for c in tr.components if c.alive)*tr.existence;expected+=hyp.weight*alive;poly=np.convolve(poly,[1-alive,alive])
                rec=tracks.setdefault(tr.label,{'label':tr.label,'existence_probability':0.,'alive_probability':0.,'trajectory_components':[],'association_histories':{}})
                rec['existence_probability']+=hyp.weight*tr.existence;rec['alive_probability']+=hyp.weight*alive
                det='|'.join(tr.detections);rec['association_histories'][det]=rec['association_histories'].get(det,0.)+hyp.weight*tr.existence
                for c in tr.components:rec['trajectory_components'].append({'birth':c.birth,'start':c.start,'end':c.end,'alive':c.alive,'probability_mass':hyp.weight*tr.existence*c.weight,'mean':c.mean.tolist(),'covariance':c.covariance.tolist()})
            conv=np.convolve(poly,poisson.pmf(np.arange(pn+1),lam) if lam else [1.]);card[:len(conv)]+=hyp.weight*conv
        return {'kind':'continuous_gaussian','epoch':self.epoch,'log_evidence':self.log_evidence,'live_ppp_intensity':lam,'expected_live_count':expected,
          'cardinality_pmf':card.tolist(),'cardinality_unrepresented_tail':max(0.,1-float(card.sum())),
          'undetected_live_components':[{'intensity':c.weight,'mean':c.mean[-self.model.X:].tolist(),'covariance':c.covariance[-self.model.X:,-self.model.X:].tolist()} for c in self.ppp],
          'tracks':list(tracks.values()),'global_hypotheses':len(self.hypotheses),'history_lag':self.budget.history_lag,'approximation_ledger':copy.deepcopy(self.ledger)}
    def state_dict(self):
        def cp(c):return {'birth':c.birth,'start':c.start,'end':c.end,'alive':c.alive,'weight':c.weight,'mean':c.mean.tolist(),'covariance':c.covariance.tolist()}
        return {'schema':1,'kind':'continuous_gaussian','model_digest':self.model.digest,'epoch':self.epoch,'log_evidence':self.log_evidence,'ppp':[cp(c) for c in self.ppp],
          'hypotheses':[{'weight':h.weight,'tracks':[{'label':tr.label,'r':tr.existence,'detections':list(tr.detections),'components':[cp(c) for c in tr.components]} for tr in h.tracks]} for h in self.hypotheses],'ledger':copy.deepcopy(self.ledger)}
    @classmethod
    def from_state(cls,model,state,budget=Budget()):
        if state.get('model_digest')!=model.digest or state.get('kind')!='continuous_gaussian':raise Refusal('Gaussian checkpoint identity')
        def cp(d):return Component(d['birth'],d['start'],d['end'],d['alive'],d['weight'],np.asarray(d['mean']),np.asarray(d['covariance']))
        o=cls(model,budget);o.epoch=state['epoch'];o.log_evidence=state['log_evidence'];o.ledger=copy.deepcopy(state['ledger']);o.ppp=[cp(c) for c in state['ppp']]
        o.hypotheses=[GaussianHypothesis(h['weight'],tuple(GaussianBernoulli(tr['label'],tr['r'],[cp(c) for c in tr['components']],tuple(tr['detections'])) for tr in h['tracks'])) for h in state['hypotheses']]
        return o
