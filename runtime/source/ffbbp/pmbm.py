"""Field-conditioned trajectory PMBM for finite Markov object states.

Undetected *live* objects are a PPP. Detected objects are an MBM of Bernoulli
trajectory distributions, including uncertain death and uncertain birth times.
Object paths are summed, never selected by nearest-neighbour assignment. A lag
marginalizes old states exactly for the retained trajectory window; it does not
claim a full-horizon smoothed distribution outside that window.

Global hypothesis truncation reports the exact mass discarded in *this update*
of the represented filter. It is not an end-to-end posterior error certificate.
"""
from __future__ import annotations
from dataclasses import dataclass
import copy,math
import numpy as np
from scipy.special import logsumexp
from scipy.stats import poisson
from .assignment import ranked_assignments
from .common import Budget,WorkMeter,BudgetExceeded,Refusal,NumericInconclusive,ZeroLikelihood

# (physical birth epoch, retained history start epoch, state sequence); -1 = dead.
PathKey=tuple[int,int,tuple[int,...]]

@dataclass
class Bernoulli:
    label:str
    existence:float
    paths:dict[PathKey,float]
    detections:tuple[str,...]

@dataclass
class Hypothesis:
    weight:float
    tracks:tuple[Bernoulli,...]


def _add(d,k,v):
    if v>0:d[k]=d.get(k,0.)+float(v)

def _advance(paths,t,survival,Q,lag,keep_dead):
    out={}
    def put(b,start,seq,w):
        if lag is not None and len(seq)>lag:start+=len(seq)-lag;seq=seq[-lag:]
        _add(out,(b,start,seq),w)
    for (b,start,seq),w in paths.items():
        x=seq[-1]
        if x==-1:
            if keep_dead:put(b,start,seq+(-1,),w)
            continue
        if keep_dead:put(b,start,seq+(-1,),w*(1-survival[x]))
        for y,q in enumerate(Q[x]):
            if q>0:put(b,start,seq+(y,),w*survival[x]*q)
    return out


def _weighted(paths,lik):
    d={k:p*(lik[k[2][-1]] if k[2][-1]>=0 else 0.) for k,p in paths.items()}
    z=math.fsum(d.values())
    return z,({k:p/z for k,p in d.items() if p>0} if z>0 else {})


class PMBM:
    def __init__(self,model,budget=Budget()):
        self.model=model;self.budget=budget;self.ppp={};self.hypotheses=[Hypothesis(1.,())]
        self.epoch=-1;self.log_evidence=0.;self.ledger=[]
    def clone(self):return copy.deepcopy(self)

    def update(self,scan,field):
        if scan.epoch!=self.epoch+1:raise Refusal('PMBM requires contiguous epochs; replay late data')
        if any(len(y)!=self.model.M for y in scan.marks):raise Refusal('mark dimension')
        if any(len(h.tracks)+len(scan.marks)>self.budget.max_tracks for h in self.hypotheses):raise BudgetExceeded('represented trajectory count budget')
        t=scan.epoch;beta,surv,Q,det,means,kappa=self.model.parameters(t,field,scan.active,scan.detection_scale,scan.clutter_scale)
        meter=WorkMeter(self.budget.max_associations,self.budget.timeout_seconds)
        predicted=_advance(self.ppp,t,surv,Q,self.budget.history_lag,False) if t else {}
        for x,b in enumerate(beta):_add(predicted,(t,t,(x,)),b)
        if len(predicted)>self.budget.max_paths:raise BudgetExceeded('PPP trajectory path budget')
        detected_mass=math.fsum(w*det[k[2][-1]] for k,w in predicted.items())
        new_ppp={k:w*(1-det[k[2][-1]]) for k,w in predicted.items() if w*(1-det[k[2][-1]])>0}
        gl=[det*self.model.emission(y,means,scan.extra_covariance) for y in scan.marks]
        new=[]
        for j,y in enumerate(scan.marks):
            e,paths=_weighted(predicted,gl[j]);c=self.model.clutter_density(y,kappa,scan.extra_covariance)
            L=e+c;r=e/L if L>0 else 0.
            new.append((L,Bernoulli(f'{scan.event_id}:{j}',r,paths,(f'{scan.event_id}:{j}',))))
        candidates=[];partitions=[];m=len(scan.marks)
        for hyp in self.hypotheses:
            predicted_tracks=[];options=[]
            for tr in hyp.tracks:
                paths=_advance(tr.paths,t,surv,Q,self.budget.history_lag,True)
                if len(paths)>self.budget.max_paths:raise BudgetExceeded('Bernoulli trajectory path budget')
                # Miss includes a dead object, which cannot emit any later mark.
                miss={k:p*(1-det[k[2][-1]] if k[2][-1]>=0 else 1.) for k,p in paths.items()}
                q=math.fsum(miss.values());L0=1-tr.existence+tr.existence*q
                opts=[]
                if L0>0:
                    r0=tr.existence*q/L0
                    opts.append((-1,L0,Bernoulli(tr.label,r0,{k:v/q for k,v in miss.items() if v>0} if q>0 else {},tr.detections)))
                for j in range(m):
                    z,post=_weighted(paths,gl[j]);L=tr.existence*z
                    if L>0:opts.append((j,L,Bernoulli(tr.label,1.,post,tr.detections+(f'{scan.event_id}:{j}',))))
                options.append(opts)
            local_partition, ranked=ranked_assignments(options,[x[0] for x in new],self.budget.max_hypotheses,meter)
            partitions.append(math.log(hyp.weight)+local_partition)
            for logw,choices,unused in ranked:
                final=[options[i][choice][2] for i,choice in enumerate(choices) if options[i][choice][2].existence>0]
                final.extend(nt for j,(_,nt) in enumerate(new) if unused>>j&1 and nt.existence>0)
                candidates.append((math.log(hyp.weight)+logw,tuple(final)))
        if not candidates:raise ZeroLikelihood('observations have zero represented model density')
        logsum=float(logsumexp(partitions));increment=-kappa-detected_mass+logsum
        if not math.isfinite(increment):raise NumericInconclusive('nonfinite evidence')
        candidates.sort(key=lambda a:a[0],reverse=True)
        limit=self.budget.max_hypotheses
        kept=candidates if limit is None else candidates[:limit]
        log_kept=float(logsumexp([z for z,_ in kept]))
        discarded=max(0.,min(1.,-math.expm1(log_kept-logsum)))
        if any(math.exp(z-log_kept)==0 for z,_ in kept):raise NumericInconclusive('hypothesis weight underflow')
        self.ppp=new_ppp;self.hypotheses=[Hypothesis(math.exp(z-log_kept),trs) for z,trs in kept]
        self.epoch=t;self.log_evidence+=increment
        self.ledger.append({'epoch':t,'ranked_candidates_generated':len(candidates),'normalizer':'EXACT_SUBSET_DYNAMIC_PROGRAMME','retained':len(kept),'discarded_mass_this_update':discarded,
          'association_work':meter.used,'log_predictive_density':increment,'ppp_live_mass':math.fsum(new_ppp.values()),
          'retained_path_entries':len(new_ppp)+sum(len(tr.paths) for h in self.hypotheses for tr in h.tracks),
          'exact_conditional_history':not any(e['discarded_mass_this_update']>1e-14 for e in self.ledger) and discarded<=1e-14})
        return increment

    def summary(self,cardinality_tail=1e-10):
        if not 0<cardinality_tail<1:raise Refusal('cardinality tail tolerance')
        lam=math.fsum(self.ppp.values());maxn=max(len(h.tracks) for h in self.hypotheses)
        pn=int(poisson.ppf(1-cardinality_tail,max(lam,1e-300))) if lam>0 else 0
        n=maxn+pn;pmf=np.zeros(n+1);tracks={};live_phd=np.zeros(self.model.D)
        for k,v in self.ppp.items():live_phd[k[2][-1]]+=v
        for hyp in self.hypotheses:
            poly=np.array([1.])
            for tr in hyp.tracks:
                live=math.fsum(p for k,p in tr.paths.items() if k[2][-1]>=0);r=tr.existence*live
                poly=np.convolve(poly,[1-r,r])
                rec=tracks.setdefault(tr.label,{'label':tr.label,'existence_probability':0.,'alive_probability':0.,'state_probability_mass':[0.]*self.model.D,'birth_probability_mass':{},'association_histories':{},'smoothed_state_probability_mass':{}})
                rec['existence_probability']+=hyp.weight*tr.existence;rec['alive_probability']+=hyp.weight*r
                key='|'.join(tr.detections);rec['association_histories'][key]=rec['association_histories'].get(key,0.)+hyp.weight*tr.existence
                for (b,start,seq),p in tr.paths.items():
                    mass=hyp.weight*tr.existence*p
                    rec['birth_probability_mass'][str(b)]=rec['birth_probability_mass'].get(str(b),0.)+mass
                    if seq[-1]>=0:
                        rec['state_probability_mass'][seq[-1]]+=mass;live_phd[seq[-1]]+=mass
                    for i,x in enumerate(seq):
                        vec=rec['smoothed_state_probability_mass'].setdefault(str(start+i),[0.]*(self.model.D+1));vec[x if x>=0 else self.model.D]+=mass
            conv=np.convolve(poly,poisson.pmf(np.arange(pn+1),lam) if lam>0 else [1.]);pmf[:len(conv)]+=hyp.weight*conv
        return {'epoch':self.epoch,'log_evidence':self.log_evidence,'live_ppp_intensity':lam,'live_state_intensity':live_phd.tolist(),
          'expected_live_count':float(live_phd.sum()),'cardinality_pmf':pmf.tolist(),'cardinality_unrepresented_tail':max(0.,1-float(pmf.sum())),
          'tracks':sorted(tracks.values(),key=lambda r:r['label']),'association_entropy':-math.fsum(h.weight*math.log(h.weight) for h in self.hypotheses if h.weight>0),
          'global_hypotheses':len(self.hypotheses),'history_lag':self.budget.history_lag,'approximation_ledger':copy.deepcopy(self.ledger),
          'status':'CONDITIONAL_ENUMERATED_BINARY64' if all(e['discarded_mass_this_update']<=1e-14 for e in self.ledger) else 'HYPOTHESIS_TRUNCATED_DIAGNOSTIC'}

    def state_dict(self):
        def paths(d):return [[b,s,list(x),p] for (b,s,x),p in sorted(d.items())]
        return {'schema':1,'model_digest':self.model.digest,'epoch':self.epoch,'log_evidence':self.log_evidence,'ppp':paths(self.ppp),
          'hypotheses':[{'weight':h.weight,'tracks':[{'label':t.label,'r':t.existence,'paths':paths(t.paths),'detections':list(t.detections)} for t in h.tracks]} for h in self.hypotheses],'ledger':self.ledger}

    @classmethod
    def from_state(cls,model,state,budget=Budget()):
        if state.get('schema')!=1 or state.get('model_digest')!=model.digest:raise Refusal('checkpoint model/schema mismatch')
        obj=cls(model,budget)
        def paths(a):return {(int(b),int(s),tuple(x)):float(p) for b,s,x,p in a}
        obj.ppp=paths(state['ppp']);obj.epoch=state['epoch'];obj.log_evidence=state['log_evidence'];obj.ledger=copy.deepcopy(state['ledger'])
        obj.hypotheses=[Hypothesis(h['weight'],tuple(Bernoulli(t['label'],t['r'],paths(t['paths']),tuple(t['detections'])) for t in h['tracks'])) for h in state['hypotheses']]
        if not math.isclose(sum(h.weight for h in obj.hypotheses),1,abs_tol=1e-10) or any(h.weight<0 for h in obj.hypotheses):raise Refusal('checkpoint weights')
        return obj
