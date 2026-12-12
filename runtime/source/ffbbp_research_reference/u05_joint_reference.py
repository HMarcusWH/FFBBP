"""U05 small-world independent checks for a NEW (non-R8.0) law.

The B016 exact full-history comparison enumerates world/event transitions and
uses H assignment algorithm A and a separately expressed C/O likelihood. The
B017 one-ordinal continuous reference independently integrates actual Markov
Beta W at each time via Gauss-Jacobi quadrature. Order agreement is empirical,
NOT a rigorous quadrature/numerical-error enclosure. Both inherit the B016/
B017 defined model law; they are not independent physical scientific models.
"""
from __future__ import annotations
from collections import defaultdict
from itertools import product
import math
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive
from ffbbp.u05_joint import JointPopulationModel,JointEpoch
from ffbbp.variable_group import epoch_likelihood as h_A
from ffbbp.continuous_influence_reference import _beta_rule,_obs_prob,_sites


def _co(model, field, num, together, amps, c, o):
    """Independently coded C probability and O Lebesgue density."""
    first=model.base.field_values[field][0]
    if c.status=='ACTIVE':
        log_rate=model.count_field_gain*first+model.count_population_gain*num+\
                 model.count_group_gain*together+model.count_influence_gain*amps
        rate=c.exposure*model.count_rate*math.exp(log_rate)
        if rate==0:pc=float(c.count==0)
        else:pc=math.exp(-rate+float(c.count)*math.log(rate)-math.lgamma(c.count+1))
    else:pc=1.
    if o.status=='ACTIVE':
        mean=model.operator_intercept+model.operator_field_gain*first+\
             model.operator_population_gain*num+model.operator_group_gain*together+\
             model.operator_influence_gain*amps
        po=math.exp(-.5*(o.reading-mean)**2/o.variance)/math.sqrt(2*math.pi*o.variance)
    else:po=1.
    return pc*po


def _discrete_likelihood(model,world,ep):
    f,_,ents,part=world
    options=model.base.influence_options
    amps=sum(sum(options[mode]) for _,_,mode in ents)
    together=sum(len(block)-1 for block in part)
    return h_A(model.group,world,ep.h,'A')*_co(model,f,len(ents),together,amps,ep.c,ep.o)


def discrete_full_history(model:JointPopulationModel,epochs,*,max_paths=250000,
                          max_transition_terms=90000):
    """B016 exact finite model posterior, including backward history marginals."""
    if model.continuous:raise Refusal('U05 discrete reference is B016 only')
    es=tuple(epochs)
    if not 1<=len(es)<=2 or model.base.max_live>2 or model.base.max_ever_born>2 or model.base.site_count>2:
        raise Refusal('U05 finite two-ordinal/two-epoch reference scope')
    for t,e in enumerate(es):
        model.validate_epoch(e)
        if e.epoch!=t or (t and e.event_time<=es[t-1].event_time):
            raise Refusal('U05 reference epoch chronology')
    history=[((),1.)];logz=0.;counts=[]
    for e in es:
        branch=[]
        for path,weight in history:
            before=None if not path else path[-1][0]
            for world,event,p in model.group.transition_events(before,max_terms=max_transition_terms):
                value=weight*p*_discrete_likelihood(model,world,e)
                if value>0:branch.append((path+((world,event),),value))
                if len(branch)>max_paths:raise BudgetExceeded('U05 finite full-history path cap')
        z=math.fsum(x[1] for x in branch)
        if z<=0 or not math.isfinite(z):raise NumericInconclusive('U05 zero exact finite evidence')
        history=[(path,v/z) for path,v in branch];logz+=math.log(z)
        counts.append(len(history))
    smoothed=[]
    for t in range(len(es)):
        cards=defaultdict(float);ev=defaultdict(float);fields=defaultdict(float);pairs=defaultdict(float)
        for path,p in history:
            state,event=path[t]
            cards[str(len(state[2]))]+=p;fields[str(state[0])]+=p;ev[event]+=p
            if any(0 in block and 1 in block for block in state[3]):pairs['cogroup']+=p
            if {0,1}.issubset({i for i,_,_ in state[2]}):pairs['both']+=p
        smoothed.append({'epoch':t,'cardinality':dict(cards),'group_events':dict(ev),
                         'field':dict(fields),'co_group_and_present':pairs['cogroup'],
                         'both_present':pairs['both'],
                         'expected_population':math.fsum(int(k)*p for k,p in cards.items())})
    return {'method':'EXHAUSTIVE_B016_FULL_JOINT_HISTORY',
            'law':'U05_NEW_SHARED_LATENT_HGCO_B016_NOT_R80',
            'history_paths':len(history),'path_counts':counts,
            'log_evidence':logz,'smoothed':smoothed,
            'assurance':{'exact_for_finite_discrete_law_up_to_binary64':True,
                         'continuous_Beta_W':False,'unbounded_populations':False,
                         'physical_validation':False}}


class _Accum:
    def __init__(self,fields):
        self.z=0.;self.card=[0.,0.];self.f=[0.]*fields
        self.w=[0.,0.];self.ww=[0.,0.];self.cross=0.;self.overlap=0.
    def add(self,mass,field,weights,threshold):
        if mass<0 or not math.isfinite(mass):raise NumericInconclusive('U05 quadrature contribution')
        self.z+=mass;self.f[field]+=mass;self.card[weights is not None]+=mass
        if weights is not None:
            for j in (0,1):
                self.w[j]+=mass*weights[j];self.ww[j]+=mass*weights[j]*weights[j]
            self.cross+=mass*weights[0]*weights[1]
            if weights[0]>threshold and weights[1]>threshold:self.overlap+=mass
    def result(self):
        if self.z<=0:raise NumericInconclusive('U05 zero quadrature evidence')
        z=self.z;present=self.card[1]
        means=[w/present for w in self.w] if present else [None,None]
        var=[self.ww[j]/present-means[j]**2 for j in (0,1)] if present else [None,None]
        return {'p_present':present/z,'cardinality':{'0':self.card[0]/z,'1':present/z},
                'field':{str(j):p/z for j,p in enumerate(self.f)},
                'continuous_W':{'mean_given_present':means,'variance_given_present':var,
                   'covariance_given_present':self.cross/present-means[0]*means[1] if present else None,
                   'p_overlap_given_present':self.overlap/present if present else None}}


def continuous_quadrature(model:JointPopulationModel,epochs,*,order=8,
                          overlap_threshold=.5,max_terms=1800000):
    """Independent one-ordinal H/C/O posterior and *two-time* smoother.

    Direct enumeration of absence/birth/survival/death and field transitions,
    with conditional Markov Beta quadrature at both epochs. The Gibbs site law
    is normalized independently from the production rejection sampler.
    """
    if not model.continuous:raise Refusal('U05 quadrature requires B017 target')
    eps=tuple(epochs);b=model.base;m=model.group
    if b.max_live!=1 or b.max_ever_born!=1 or b.site_count>2 or not 1<=len(eps)<=2:
        raise Refusal('U05 one-ordinal one/two epoch quadrature only')
    if type(order) is not int or not 3<=order<=16:raise Refusal('U05 quadrature order')
    for t,e in enumerate(eps):
        model.validate_epoch(e)
        if e.epoch!=t or (t and e.event_time<=eps[t-1].event_time):
            raise Refusal('U05 quadrature physical chronology')
    totals=[_Accum(len(b.field_values)) for e in eps];work=0;total=0.
    def add(mass,seq):
        nonlocal total,work
        work+=1
        if work>max_terms:raise BudgetExceeded('U05 quadrature work cap')
        total+=mass
        for t,(f,w) in enumerate(seq):totals[t].add(mass,f,w,overlap_threshold)
    def ws(previous=None):
        shapes=m.beta_initial if previous is None else tuple(
            (m.beta_initial[j][0]+m.persistence[j]*previous[j],
             m.beta_initial[j][1]+m.persistence[j]*(1-previous[j])) for j in (0,1))
        for (x,px),(y,py) in product(_beta_rule(*shapes[0],order),_beta_rule(*shapes[1],order)):
            yield (x,y),px*py
    def emit(f,site,w,e):
        h=_obs_prob(m,f,site,w,e.h)
        return h*_co(model,f,site is not None,0.,sum(w) if w else 0.,e.c,e.o)
    p_birth=b.birth_rate/(1+b.birth_rate);p_absent=1/(1+b.birth_rate)
    for f0,pf0 in enumerate(b.field_initial):
        if pf0==0:continue
        z0=pf0*p_absent*emit(f0,None,None,eps[0])
        if len(eps)==1:add(z0,[(f0,None)])
        else:
            for f1,pf1 in enumerate(b.field_transition[f0]):
                if pf1==0:continue
                add(z0*pf1*p_absent*emit(f1,None,None,eps[1]),[(f0,None),(f1,None)])
                for w1,pw1 in ws():
                    for s1,ps1 in enumerate(_sites(m,f1,w1)):
                        add(z0*pf1*p_birth*pw1*ps1*emit(f1,s1,w1,eps[1]),
                            [(f0,None),(f1,w1)])
        for w0,pw0 in ws():
            for s0,ps0 in enumerate(_sites(m,f0,w0)):
                left=pf0*p_birth*pw0*ps0*emit(f0,s0,w0,eps[0])
                if len(eps)==1:add(left,[(f0,w0)]);continue
                for f1,pf1 in enumerate(b.field_transition[f0]):
                    if pf1==0:continue
                    survive=b.survival_by_site[s0]
                    add(left*pf1*(1-survive)*emit(f1,None,None,eps[1]),[(f0,w0),(f1,None)])
                    if survive==0:continue
                    for w1,pw1 in ws(w0):
                        for s1,ps1 in enumerate(_sites(m,f1,w1,s0)):
                            add(left*pf1*survive*pw1*ps1*emit(f1,s1,w1,eps[1]),
                                [(f0,w0),(f1,w1)])
    return {'method':'INDEPENDENT_U05_GAUSS_JACOBI_ONE_ORDINAL',
            'law':'U05_NEW_SHARED_LATENT_HGCO_B017_NOT_R80',
            'quadrature_order':order,'evaluated_terms':work,
            'log_evidence':math.log(total),
            'smoothed':[row.result() for row in totals],
            'assurance':{'independent_B017_transition_sampling':True,
                         'quadrature_convergence_not_rigorous_bound':True,
                         'two_nonexclusive_continuous_response_coordinates':True,
                         'independent_physical_science_validation':False}}
