"""Joint field-path / trajectory-PMBM Bayesian filtering and smoothing.

Finite mode sums every admitted finite field path. RBPF uses bootstrap proposals,
conditional PMBM observation likelihoods, systematic resampling and optional
prior-reversible full-path MH rejuvenation. No factorization of unconditional
object/field dependence is assumed. Particle intervals are descriptive, NOT
certified credible-interval coverage or deterministic arithmetic enclosures.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
import copy,math
import numpy as np
from scipy.special import logsumexp
from .common import Budget,Refusal,BudgetExceeded,NumericInconclusive,ZeroLikelihood,plain,digest
from .pmbm import PMBM
from .observations import Scan,validate_sequence


def make_filter(model,budget):
    if getattr(model,'object_space','finite')=='continuous_gaussian':
        from .gaussian_pmbm import GaussianPMBM
        return GaussianPMBM(model,budget)
    return PMBM(model,budget)

def restore_filter(model,state,budget):
    if getattr(model,'object_space','finite')=='continuous_gaussian':
        from .gaussian_pmbm import GaussianPMBM
        return GaussianPMBM.from_state(model,state,budget)
    return PMBM.from_state(model,state,budget)

def gaussian_tracking_summary(weights,summaries):
    length=max(len(s['cardinality_pmf']) for s in summaries);card=np.zeros(length);tracks={};undetected=[];expected=0.
    for wt,s in zip(weights,summaries):
        card[:len(s['cardinality_pmf'])]+=wt*np.asarray(s['cardinality_pmf']);expected+=wt*s['expected_live_count']
        for c in s['undetected_live_components']:
            d=copy.deepcopy(c);d['intensity']*=float(wt);undetected.append(d)
        for tr in s['tracks']:
            r=tracks.setdefault(tr['label'],{'label':tr['label'],'existence_probability':0.,'alive_probability':0.,'trajectory_components':[],'association_histories':{}})
            for key in ('existence_probability','alive_probability'):r[key]+=wt*tr[key]
            for key,value in tr['association_histories'].items():r['association_histories'][key]=r['association_histories'].get(key,0.)+wt*value
            for c in tr['trajectory_components']:
                d=copy.deepcopy(c);d['probability_mass']*=float(wt);r['trajectory_components'].append(d)
    return {'kind':'continuous_gaussian','expected_live_count':expected,'cardinality_pmf':card,'cardinality_tail':max(0.,1-float(card.sum())),
      'undetected_live_components':undetected,'tracks':sorted(tracks.values(),key=lambda r:r['label']),'history_lag':summaries[0]['history_lag']}

@dataclass(frozen=True)
class InferenceConfig:
    engine:str='rbpf'
    particles:int=64
    seed:int=0
    ess_fraction:float=.5
    rejuvenation_steps:int=0
    pcn_scale:float=.35
    def __post_init__(self):
        if self.engine not in ('rbpf','finite'):raise Refusal('inference engine')
        if type(self.particles) is not int or self.particles<2:raise Refusal('particles must be >=2')
        if type(self.seed) is not int or self.seed<0:raise Refusal('seed')
        if not 0<self.ess_fraction<=1 or not 0<self.pcn_scale<=1:raise Refusal('ESS/pCN')
        if type(self.rejuvenation_steps) is not int or self.rejuvenation_steps<0:raise Refusal('rejuvenation steps')

@dataclass
class Particle:
    path:list[list[float]]
    filter:PMBM
    weight:float


def systematic(weights,rng):
    n=len(weights);u=(rng.random()+np.arange(n))/n
    cumulative=np.cumsum(weights);cumulative[-1]=1.
    return np.searchsorted(cumulative,u,side='right')


def weighted_quantile(samples,weights,quantile):
    order=np.argsort(samples,kind='stable');v=np.asarray(samples)[order];w=np.asarray(weights)[order]
    return float(v[min(len(v)-1,int(np.searchsorted(np.cumsum(w),quantile,side='left')))])


class JointFilter:
    def __init__(self,model,config=InferenceConfig(),budget=Budget()):
        self.model=model;self.config=config;self.budget=budget
        if config.engine=='finite' and model.field_prior['kind']!='finite_markov':raise Refusal('finite engine needs finite field prior')
        self.rng=np.random.default_rng(config.seed)
        n=1 if config.engine=='finite' else config.particles
        self.particles=[Particle([],make_filter(model,budget),1./n) for _ in range(n)]
        self.scans=[];self.log_evidence=0.;self.trace=[]

    def _rejuvenate(self):
        accepted=0;attempted=0
        for part in self.particles:
            for _ in range(self.config.rejuvenation_steps):
                attempted+=1;fresh=[];last=None
                for s in self.scans:
                    last=self.model.sample_field(self.rng,last);fresh.append(last.copy())
                fresh=np.asarray(fresh)
                if self.model.field_prior['kind']=='gaussian_ar':
                    p=self.model.field_prior;means=[];mu=np.asarray(p['mean'],float)
                    for s in self.scans:
                        means.append(mu.copy());mu=np.asarray(p['transition'])@mu+np.asarray(p['drift'])
                    means=np.asarray(means);r=self.config.pcn_scale
                    proposal=means+math.sqrt(1-r*r)*(np.asarray(part.path)-means)+r*(fresh-means)
                else:proposal=fresh
                candidate=make_filter(self.model,self.budget)
                try:
                    for s,f in zip(self.scans,proposal):candidate.update(s,f)
                except ZeroLikelihood:continue
                loga=candidate.log_evidence-part.filter.log_evidence
                if math.log(max(self.rng.random(),np.finfo(float).tiny))<min(0.,loga):
                    part.path=proposal.tolist();part.filter=candidate;accepted+=1
        return accepted,attempted

    def update(self,scan):
        # Transactional across proposal, resampling AND rejuvenation. A numeric
        # failure is not silently converted to a zero-weight model particle.
        previous=(self.particles,list(self.scans),self.log_evidence,list(self.trace),copy.deepcopy(self.rng.bit_generator.state))
        try:return self._update(scan)
        except Exception:
            self.particles,self.scans,self.log_evidence,self.trace,rng=previous
            self.rng.bit_generator.state=rng
            raise

    def _update(self,scan):
        if scan.epoch!=len(self.scans):raise Refusal('late/out-of-order scan requires replay')
        if self.scans and scan.event_time<self.scans[-1].event_time:raise Refusal('event order')
        if self.scans and scan.event_time==self.scans[-1].event_time:raise Refusal('same-time sensors require an explicit PhysicalEpoch likelihood')
        if self.scans and scan.source_id!=self.scans[-1].source_id:
            last=self.scans[-1]
            if scan.event_time-scan.clock_uncertainty<=last.event_time+last.clock_uncertainty:
                raise Refusal('overlapping cross-source clock uncertainty requires qualified time alignment')
        if any(scan.event_id==s.event_id for s in self.scans):raise Refusal('event id collision')
        if any(len(y)!=self.model.M for y in scan.marks):raise Refusal('mark dimension')
        previous_rng=copy.deepcopy(self.rng.bit_generator.state)
        candidates=[];logs=[]
        try:
            for part in self.particles:
                if self.config.engine=='finite':
                    p=self.model.field_prior;v=np.asarray(p['values'])
                    if not part.path:weights=p['initial']
                    else:
                        idx=np.where(np.all(v==part.path[-1],axis=1))[0]
                        if len(idx)!=1:raise Refusal('finite field values must be unique')
                        weights=p['transition'][int(idx[0])]
                    proposals=[(row,float(w)) for row,w in zip(v,weights) if w>0]
                else:proposals=[(self.model.sample_field(self.rng,part.path[-1] if part.path else None),1.)]
                for f,prior_weight in proposals:
                    if len(candidates)>=self.budget.max_field_paths:raise BudgetExceeded('field path population budget')
                    filt=part.filter.clone()
                    try:ll=filt.update(scan,f)
                    except ZeroLikelihood:
                        # A zero-likelihood particle is not a zero-likelihood model.
                        continue
                    candidates.append(Particle(part.path+[np.asarray(f).tolist()],filt,0.))
                    logs.append(math.log(part.weight)+math.log(prior_weight)+ll)
            if not candidates:raise NumericInconclusive('all field particles have zero likelihood')
            inc=float(logsumexp(logs));w=np.exp(np.asarray(logs)-inc)
            if not math.isfinite(inc) or np.any(w==0) or not np.all(np.isfinite(w)):raise NumericInconclusive('field evidence/weight numeric range')
            for part,weight in zip(candidates,w):part.weight=float(weight)
        except Exception:
            self.rng.bit_generator.state=previous_rng
            raise
        ess=float(1/(w@w));self.log_evidence+=inc;self.scans.append(scan);self.particles=candidates
        resampled=False;accepted=attempted=0
        if self.config.engine=='rbpf' and (ess<self.config.ess_fraction*self.config.particles or len(candidates)!=self.config.particles):
            # Zero-support particles may disappear; restore target N with inverse CDF.
            N=self.config.particles;u=(self.rng.random()+np.arange(N))/N;cum=np.cumsum(w);cum[-1]=1.
            ids=np.searchsorted(cum,u,side='right')
            self.particles=[Particle(copy.deepcopy(candidates[i].path),candidates[i].filter.clone(),1./N) for i in ids]
            resampled=True
            accepted,attempted=self._rejuvenate()
        distinct=len({digest(p.path) for p in self.particles})
        self.trace.append({'epoch':scan.epoch,'log_predictive_density':inc,'ess_before_resampling':ess,'population':len(self.particles),
          'resampled':resampled,'distinct_paths':distinct,'mh_accepted':accepted,'mh_attempted':attempted,
          'max_local_hypothesis_discard':max(p.filter.ledger[-1]['discarded_mass_this_update'] for p in self.particles)})
        return inc

    def run(self,scans):
        validate_sequence(scans,self.model)
        for s in scans:self.update(s)
        return self.result()

    def result(self):
        if not self.scans:raise Refusal('filter has no observations')
        w=np.array([p.weight for p in self.particles]);F=np.asarray([p.path for p in self.particles]);mu=np.einsum('n,ntk->tk',w,F)
        cov=np.einsum('n,ntk,ntl->tkl',w,F-mu,F-mu)
        qlow=[];qhigh=[]
        for t in range(len(self.scans)):
            qlow.append([weighted_quantile(F[:,t,k],w,.025) for k in range(self.model.K)])
            qhigh.append([weighted_quantile(F[:,t,k],w,.975) for k in range(self.model.K)])
        summaries=[p.filter.summary() for p in self.particles]
        if getattr(self.model,'object_space','finite')=='continuous_gaussian':
            tracking=gaussian_tracking_summary(w,summaries)
        else:
            n=max(len(s['cardinality_pmf']) for s in summaries)
            card=np.zeros(n);phd=np.zeros(self.model.D);tracks={}
            for wt,s in zip(w,summaries):
                card[:len(s['cardinality_pmf'])]+=wt*np.asarray(s['cardinality_pmf']);phd+=wt*np.asarray(s['live_state_intensity'])
                for tr in s['tracks']:
                    r=tracks.setdefault(tr['label'],{'label':tr['label'],'existence_probability':0.,'alive_probability':0.,'state_probability_mass':np.zeros(self.model.D),
                      'birth_probability_mass':{},'association_histories':{},'smoothed_state_probability_mass':{}})
                    for key in ('existence_probability','alive_probability'):r[key]+=wt*tr[key]
                    r['state_probability_mass']+=wt*np.asarray(tr['state_probability_mass'])
                    for key in ('birth_probability_mass','association_histories'):
                        for k,v in tr[key].items():r[key][k]=r[key].get(k,0.)+wt*v
                    for t,vec in tr['smoothed_state_probability_mass'].items():
                        r['smoothed_state_probability_mass'].setdefault(t,np.zeros(self.model.D+1));r['smoothed_state_probability_mass'][t]+=wt*np.asarray(vec)
            tracking={'kind':'finite_state','live_state_intensity':phd,'expected_live_count':float(phd.sum()),'cardinality_pmf':card,
              'cardinality_tail':max(0.,1-float(card.sum())),'tracks':sorted(tracks.values(),key=lambda r:r['label']),'history_lag':self.budget.history_lag}
        discarded=max((x['max_local_hypothesis_discard'] for x in self.trace),default=0.)
        exact=self.config.engine=='finite' and discarded<1e-14
        return plain({'schema_version':'2.0-runtime.1','model_id':self.model.id,'model_digest':self.model.digest,'input_digest':digest([s.to_dict() for s in self.scans]),
          'status':'ENUMERATED_FINITE_BINARY64' if exact else 'APPROXIMATE_DIAGNOSTIC',
          'observation_measure':self.model.to_dict()['observation_measure'],'log_evidence':self.log_evidence,
          'evidence_uncertainty':'NO_INTERVAL_BOUND; stochastic Monte Carlo estimate' if self.config.engine=='rbpf' else 'BINARY64_ROUNDING_NOT_ENCLOSED',
          'field':{'mean':mu,'covariance':cov,'quantile_025':qlow,'quantile_975':qhigh,'quantile_type':'posterior finite/particle quantiles, not coverage certification'},
          'tracking':tracking,
          'inference_config':asdict(self.config),'budget':asdict(self.budget),'trace':self.trace,
          'assurance':{'causal_identification':False,'operational_authorization':False,'global_posterior_error_bound':None,
                       'max_local_discarded_mass':discarded,'b16_certification_transferred':False}})

    def state_dict(self):
        return plain({'schema':1,'model_digest':self.model.digest,'config':asdict(self.config),'budget':asdict(self.budget),
          'log_evidence':self.log_evidence,'scans':[s.to_dict() for s in self.scans],'trace':self.trace,'rng':self.rng.bit_generator.state,
          'particles':[{'path':p.path,'weight':p.weight,'filter':p.filter.state_dict()} for p in self.particles]})

    @classmethod
    def from_state(cls,model,state):
        if state.get('schema')!=1 or state.get('model_digest')!=model.digest:raise Refusal('joint checkpoint identity')
        obj=cls(model,InferenceConfig(**state['config']),Budget(**state['budget']))
        obj.scans=[Scan.from_dict(d) for d in state['scans']];obj.trace=copy.deepcopy(state['trace']);obj.log_evidence=state['log_evidence']
        obj.rng.bit_generator.state=state['rng'];obj.particles=[Particle(copy.deepcopy(p['path']),restore_filter(model,p['filter'],obj.budget),p['weight']) for p in state['particles']]
        if not obj.particles or not math.isclose(sum(p.weight for p in obj.particles),1.,abs_tol=1e-10):raise Refusal('checkpoint weights')
        if any(len(p.path)!=len(obj.scans) for p in obj.particles):raise Refusal('checkpoint horizon')
        return obj
