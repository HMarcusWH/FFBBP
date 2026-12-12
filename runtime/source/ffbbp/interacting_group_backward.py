"""Source-separated finite transition density for extended-slot G-family backward smoothing.

This evaluates the SAME normalized E4/B019 generative law at one (old,new,event)
without invoking the E4 full next-state enumerator. Each conditional normalizer
is computed on its declared finite support; caps refuse expensive work.

This is NOT an exact unbounded-cardinality tracker, a population certificate,
or evidence of the physical meaning of the inferred groups.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import product
import math
import numpy as np

from .common import Refusal, BudgetExceeded, NumericInconclusive
from .interacting_group import _effective_partition, _cogroup


def _logsumexp(values):
    xs=[v for v in values if v!=-math.inf]
    if not xs:
        raise NumericInconclusive('extended backward normalizer has empty support')
    top=max(xs)
    ans=top+math.log(math.fsum(math.exp(v-top) for v in xs))
    if not math.isfinite(ans):
        raise NumericInconclusive('extended backward nonfinite normalizer')
    return ans


@lru_cache(maxsize=20)
def _site_assignments(live_count, site_count):
    # Site assignments are *not* target likelihood evaluations: they normalize
    # the finite Gibbs physical-motion transition conditioned on full joint state.
    return np.asarray(list(product(range(site_count),repeat=live_count)), dtype=np.int8)


class ExactFiniteGroupTransitionDensity:
    """Bounded evaluator of p(s_next, effective_event | s_old) for n<=12.

    Exact within binary64 for the original finite Gibbs model, not a general
    finite-sample interval enclosure. Work counters are explicit and auditable.
    """
    def __init__(self,model,*,max_pair_terms=250000,
                 max_population_masks=4000000,max_site_assignments=4000000,
                 max_single_site_assignments=200000,max_cache_items=256):
        if not 1<=model.n<=12:
            raise Refusal('extended backward density limited to 1..12 fixed slots')
        for key,v in dict(max_pair_terms=max_pair_terms,max_population_masks=max_population_masks,
                          max_site_assignments=max_site_assignments,
                          max_single_site_assignments=max_single_site_assignments,
                          max_cache_items=max_cache_items).items():
            if type(v) is not int or v<1:
                raise Refusal('extended backward '+key+' requires positive integer')
        self.model=model
        self.max_pair_terms=max_pair_terms
        self.max_population_masks=max_population_masks
        self.max_site_assignments=max_site_assignments
        self.max_single_site_assignments=max_single_site_assignments
        self.max_cache_items=max_cache_items
        self.pair_evaluations=0
        self.population_mask_terms=0
        self.site_assignment_terms=0
        self._population_cache={}
        self._site_cache={}
        self._pair_cache={}
        self._group_cache={}

    def _population_log_z(self,old):
        m=self.model
        presence=tuple(False for _ in range(m.n)) if old is None else tuple(v>=0 for v in old[1])
        groups=() if old is None else old[2]
        key=(presence,groups)
        if key in self._population_cache:
            return self._population_cache[key]
        possibilities=1<<m.n
        if self.population_mask_terms+possibilities>self.max_population_masks:
            raise BudgetExceeded('extended backward population-mask normalizer budget exhausted')
        self.population_mask_terms+=possibilities
        ps=tuple(m.survival_probability[i] if presence[i] else m.birth_probability[i]
                 for i in range(m.n))
        terms=[]
        for flags in product((0,1),repeat=m.n):
            terms.append(self._mask_log_unnormalized(flags,ps,groups))
        z=_logsumexp(terms)
        if len(self._population_cache)>=self.max_cache_items:self._population_cache.clear()
        self._population_cache[key]=z
        return z

    def _mask_log_unnormalized(self,flags,ps,old_groups):
        terms=[]
        for alive,p in zip(flags,ps):
            mass=p if alive else 1-p
            if mass==0:return -math.inf
            terms.append(math.log(mass))
        present=sum(flags)
        shared=sum((sum(flags[i] for i in block)*(sum(flags[i] for i in block)-1))//2
                   for block in old_groups)
        return math.fsum(terms)+self.model.population_coupling*(present*(present-1)//2+shared)

    def _group_event(self,old,new_parts,live,event):
        m=self.model
        old_parts=() if old is None else old[2]
        base=_effective_partition(old_parts,live)
        total_splits=sum((1<<(len(block)-1))-1 for block in base)
        merges=len(base)*(len(base)-1)//2
        stay,split,merge=m.group_event_weights
        if event=='STAY':
            return (stay+(split if total_splits==0 else 0.)+
                    (merge if merges==0 else 0.)) if new_parts==base else 0.
        if event=='SPLIT':
            if not total_splits or len(new_parts)!=len(base)+1:return 0.
            new=set(new_parts)
            for old_block in base:
                unchanged=set(base)-{old_block}
                if not unchanged<=new:continue
                remainder=new-unchanged
                if len(remainder)==2 and all(remainder) and set().union(*(set(v) for v in remainder))==set(old_block):
                    return split/total_splits
            return 0.
        if event=='MERGE':
            if not merges or len(new_parts)!=len(base)-1:return 0.
            newer=set(new_parts)
            for i in range(len(base)):
                for j in range(i+1,len(base)):
                    merged=tuple(sorted(base[i]+base[j]))
                    if newer==(set(base)-{base[i],base[j]})|{merged}:
                        return merge/merges
            return 0.
        raise Refusal('extended backward invalid group event')

    def _site_log_z(self,old,new):
        m=self.model
        field,sites,group,influences=new
        live=tuple(i for i,s in enumerate(sites) if s>=0)
        if not live:return 0.
        old_sites=(-1,)*m.n if old is None else old[1]
        key=(old_sites,group,field,influences)
        if key in self._site_cache:return self._site_cache[key]
        configurations=m.site_count**len(live)
        if configurations>self.max_single_site_assignments:
            raise BudgetExceeded('extended backward single-site normalizer support exceeds cap')
        if self.site_assignment_terms+configurations>self.max_site_assignments:
            raise BudgetExceeded('extended backward joint-site normalizer budget exhausted')
        self.site_assignment_terms+=configurations
        options=_site_assignments(len(live),m.site_count)
        scores=np.zeros(len(options),dtype=np.float64)
        for slot,i in enumerate(live):
            base=m.birth_site if old_sites[i]<0 else m.motion_transition[old_sites[i]]
            response=m.effective_response(field,influences[i])
            loc=np.array([(-np.inf if b<=0 else math.log(b)+m.field_motion_gain*response*(2*j/max(1,m.site_count-1)-1))
                          for j,b in enumerate(base)],dtype=np.float64)
            scores+=loc[options[:,slot]]
        for a,i in enumerate(live):
            for b in range(a+1,len(live)):
                j=live[b]
                c=m.group_motion_coupling if _cogroup(group,i,j) else m.nongroup_motion_coupling
                if c:
                    scores+=c*(options[:,a]==options[:,b])
        hi=float(scores.max())
        if hi==-math.inf:
            raise NumericInconclusive('extended backward empty joint-site support')
        z=hi+math.log(math.fsum(float(z) for z in np.exp(scores-hi)))
        if not math.isfinite(z):
            raise NumericInconclusive('extended backward invalid joint-site normalizer')
        if len(self._site_cache)>=self.max_cache_items:self._site_cache.clear()
        self._site_cache[key]=z
        return z

    def _site_log_unnormalized(self,old,new):
        m=self.model
        field,sites,group,influences=new
        old_sites=(-1,)*m.n if old is None else old[1]
        live=[i for i,s in enumerate(sites) if s>=0]
        score=[]
        for i in live:
            base=m.birth_site if old_sites[i]<0 else m.motion_transition[old_sites[i]]
            p=base[sites[i]]
            if p<=0:return -math.inf
            direction=2*sites[i]/max(1,m.site_count-1)-1
            score.append(math.log(p)+m.field_motion_gain*m.effective_response(field,influences[i])*direction)
        for a,i in enumerate(live):
            for j in live[a+1:]:
                if sites[i]==sites[j]:
                    score.append(m.group_motion_coupling if _cogroup(group,i,j)
                                 else m.nongroup_motion_coupling)
        return math.fsum(score)

    def event_probabilities(self,old,new):
        """Return event-marked joint transition probabilities, not posterior odds.

        Counts one requested old/new state pair; a tuple of three event probabilities
        is returned even when the pair is illegal. Only work-limited and rounded.
        """
        key=(old,new)
        if key in self._pair_cache:return self._pair_cache[key]
        if self.pair_evaluations>=self.max_pair_terms:
            raise BudgetExceeded('extended backward pair-transition budget exhausted')
        self.pair_evaluations+=1
        m=self.model
        m.validate_world(old);m.validate_world(new)
        field,sites,groups,influences=new
        mask=tuple(int(s>=0) for s in sites)
        live=tuple(i for i,p in enumerate(mask) if p)
        pfield=(m.field_initial[field] if old is None else m.field_transition[old[0]][field])
        if pfield==0:return self._store_pair(key,{})
        gp={name:self._group_event(old,groups,live,name) for name in ('STAY','SPLIT','MERGE')}
        if not any(gp.values()):return self._store_pair(key,{})
        old_sites=(-1,)*m.n if old is None else old[1]
        ps=tuple(m.birth_probability[i] if old_sites[i]<0 else m.survival_probability[i] for i in range(m.n))
        logmask=self._mask_log_unnormalized(mask,ps,() if old is None else old[2])
        if logmask==-math.inf:return self._store_pair(key,{})
        loginfl=0.
        for i,p in enumerate(mask):
            if not p:continue
            dist=m.influence_initial if old is None or old[3][i]<0 else m.influence_transition[old[3][i]]
            weight=dist[influences[i]]
            if weight==0:return self._store_pair(key,{})
            loginfl+=math.log(weight)
        logsites=self._site_log_unnormalized(old,new)
        if logsites==-math.inf:return self._store_pair(key,{})
        logprob=(math.log(pfield)+logmask-self._population_log_z(old)+loginfl+
                 logsites-self._site_log_z(old,new))
        if not math.isfinite(logprob):raise NumericInconclusive('extended backward nonfinite link weight')
        prob=math.exp(logprob)
        if prob<0 or prob>1+1e-8 or not math.isfinite(prob):
            raise NumericInconclusive('extended backward invalid link probability')
        return self._store_pair(key,{name:prob*weight for name,weight in gp.items() if weight>0})

    def _store_pair(self,key,row):
        if len(self._pair_cache)>=self.max_cache_items*16:self._pair_cache.clear()
        self._pair_cache[key]=row
        return row

    def initial_event(self,state):
        return self.event_probabilities(None,state)

    def diagnostics(self):
        return {'pair_transition_evaluations':self.pair_evaluations,
                'population_mask_normalizer_terms':self.population_mask_terms,
                'joint_site_normalizer_assignments':self.site_assignment_terms,
                'cached_pair_entries':len(self._pair_cache),
                'single_site_support_cap':self.max_single_site_assignments,
                'precision':'binary64','bounded_exact_conditional_kernel':True,
                'unbounded_cardinality':False,'global_error_certificate':False}
