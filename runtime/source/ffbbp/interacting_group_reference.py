"""Independent E4 small-world reference: alternate transition derivation and PGF.

This file intentionally does not use the implementation's existence, group
kernel, spatial kernel, transition_events, or point-origin likelihood function.
It shares only the declared model schema / observation type and mathematical law.
"""
from __future__ import annotations
from collections import defaultdict, Counter
from functools import lru_cache
from itertools import product
import math

from .common import Refusal, BudgetExceeded, NumericInconclusive
from .multisensor_group import all_partitions, PhysicalEpoch
from .interacting_group import InteractingGroupModel


def _part(blocks):return tuple(sorted(tuple(sorted(g)) for g in blocks))


def _reconcile(old,live):
    remain=set(live)
    groups=[tuple(x for x in b if x in remain) for b in old]
    groups=[b for b in groups if b]
    for i in live:
        if not any(i in g for g in groups):groups.append((i,))
    return _part(groups)


def _changes_one_group(base,candidate):
    if len(candidate)!=len(base)+1:return False
    for g in base:
        retained=[b for b in base if b!=g]
        if all(b in candidate for b in retained):
            remaining=[b for b in candidate if b not in retained]
            if len(remaining)==2 and set(remaining[0]+remaining[1])==set(g):return True
    return False


def _merges_two_groups(base,candidate):
    if len(candidate)!=len(base)-1:return False
    for i in range(len(base)):
        for j in range(i+1,len(base)):
            expected=_part([x for k,x in enumerate(base) if k not in (i,j)]+[base[i]+base[j]])
            if expected==candidate:return True
    return False


def _event_table(model,old,live):
    """Classify every possible partition rather than constructing split/merge."""
    base=_reconcile(old,live)
    parts=all_partitions(tuple(live))
    splits=tuple(q for q in parts if _changes_one_group(base,q))
    merges=tuple(q for q in parts if _merges_two_groups(base,q))
    ps,pt,pm=model.group_event_weights
    out=defaultdict(float);out[('STAY',base)]+=ps
    if splits:
        for q in splits:out[('SPLIT',q)]+=pt/len(splits)
    else:out[('STAY',base)]+=pt
    if merges:
        for q in merges:out[('MERGE',q)]+=pm/len(merges)
    else:out[('STAY',base)]+=pm
    assert abs(math.fsum(out.values())-1)<1e-12
    return out


def _all_masks(model,old):
    previous=(-1,)*model.n if old is None else old[1]
    old_group=() if old is None else old[2]
    table={}
    for bits in product((0,1),repeat=model.n):
        likelihood=1.
        for i,exists in enumerate(bits):
            p=model.birth_probability[i] if previous[i]<0 else model.survival_probability[i]
            likelihood*=p if exists else 1-p
        k=sum(bits[i]*bits[j] for i in range(model.n) for j in range(i+1,model.n))
        k+=sum(bits[i]*bits[j] for i in range(model.n) for j in range(i+1,model.n)
               if any(i in b and j in b for b in old_group))
        table[bits]=likelihood*math.exp(model.population_coupling*k)
    z=math.fsum(table.values())
    if z==0:raise NumericInconclusive('independent E4 existence zero mass')
    return {mask:w/z for mask,w in table.items() if w>0}


def _influence_options(model,old,mask):
    opts=[]
    for i,active in enumerate(mask):
        if not active:opts.append(((-1,1.),));continue
        prior=model.influence_initial if old is None or old[3][i]<0 else model.influence_transition[old[3][i]]
        opts.append(tuple((v,p) for v,p in enumerate(prior) if p>0))
    for rows in product(*opts):
        yield tuple(v for v,p in rows), math.prod(p for v,p in rows)


def _joint_sites(model,old,mask,group,field,influence):
    prev_sites=(-1,)*model.n if old is None else old[1]
    indices=[i for i in range(model.n) if mask[i]]
    possibilities={}
    for sites in product(range(model.site_count),repeat=len(indices)):
        full=[-1]*model.n
        for i,y in zip(indices,sites):full[i]=y
        w=1.
        for i in indices:
            base=(model.birth_site[full[i]] if prev_sites[i]==-1 else model.motion_transition[prev_sites[i]][full[i]])
            influence_strength=sum(a*b for a,b in zip(model.influence_options[influence[i]],model.field_values[field]))
            signed_site=(2*full[i]/max(1,model.site_count-1))-1
            w*=base*math.exp(model.field_motion_gain*influence_strength*signed_site)
        for i in indices:
            for j in indices:
                if i<j and full[i]==full[j]:
                    same=any(i in g and j in g for g in group)
                    w*=math.exp(model.group_motion_coupling if same else model.nongroup_motion_coupling)
        possibilities[tuple(full)]=w
    if not possibilities:possibilities[(-1,)*model.n]=1.
    z=math.fsum(possibilities.values())
    if z<=0:raise NumericInconclusive('independent E4 motion zero')
    return {s:w/z for s,w in possibilities.items() if w>0}


@lru_cache(maxsize=512)
def independent_transition_events(model:InteractingGroupModel,old):
    """Direct normalized probability products in a different decomposition."""
    model.validate_world(old)
    weights=defaultdict(float)
    field_row=model.field_initial if old is None else model.field_transition[old[0]]
    prior_groups=() if old is None else old[2]
    for mask,p_exist in _all_masks(model,old).items():
        live=tuple(i for i,x in enumerate(mask) if x)
        for (label,grp),p_group in _event_table(model,prior_groups,live).items():
            for influences,p_inf in _influence_options(model,old,mask):
                for field,p_field in enumerate(field_row):
                    for sites,p_sites in _joint_sites(model,old,mask,grp,field,influences).items():
                        weights[((field,sites,grp,influences),label)]+=p_field*p_exist*p_group*p_inf*p_sites
    if abs(math.fsum(weights.values())-1)>1e-10:raise NumericInconclusive('independent E4 row sum')
    return dict(weights)


def _category_poisson(k,rate):
    if k<0:return 0.
    if rate==0:return float(k==0)
    return math.exp(-rate)*(rate**k)/math.factorial(k)


def independent_sensor_pgf(model,state,law,marks):
    """Explicit coefficient of product of categorical emission polynomials."""
    counts=Counter(marks)
    n0,n1=counts[0],counts[1]
    coeff={(0,0):1.}
    for i,loc in enumerate(state[1]):
        if loc<0:continue
        p=law.detection_by_state[loc]
        base=law.mark_one_by_state[loc]
        weights=model.influence_options[state[3][i]]
        field=model.field_values[state[0]]
        response=weights[0]*field[0]+weights[1]*field[1]
        if base in (0,1):one=base
        else:
            k=math.log(base/(1-base))+law.field_gain*response
            one=1/(1+math.exp(-k)) if k>=0 else math.exp(k)/(1+math.exp(k))
        next_coeff=defaultdict(float)
        for (a,b),w in coeff.items():
            next_coeff[a,b]+=w*(1-p)
            if a<n0:next_coeff[a+1,b]+=w*p*(1-one)
            if b<n1:next_coeff[a,b+1]+=w*p*one
        coeff=next_coeff
    return math.fsum(w*_category_poisson(n0-a,law.clutter_rate*law.clutter_mix[0])*
                     _category_poisson(n1-b,law.clutter_rate*law.clutter_mix[1])
                     for (a,b),w in coeff.items())


def independent_epoch_likelihood(model,state,epoch:PhysicalEpoch):
    if len(epoch.opportunities)!=len(model.sensors) or {o.source_id for o in epoch.opportunities}!=set(model.sensor_map):
        raise Refusal('missing declared sensor opportunity')
    w=1.
    for opportunity in epoch.opportunities:
        if opportunity.status=='UNKNOWN':raise Refusal('missingness model required')
        if opportunity.status=='ACTIVE':
            w*=independent_sensor_pgf(model,state,model.sensor_map[opportunity.source_id],opportunity.marks)
    return w


def independent_forward(model:InteractingGroupModel,epochs,*,max_terms=250000,max_worlds=1000):
    """Alternate forward algorithm using independent full transition/PGF source."""
    belief={None:1.};log_evidence=0.;used=0
    for index,epoch in enumerate(epochs):
        if epoch.epoch!=index:raise Refusal('nonconsecutive epochs')
        predicted=defaultdict(float)
        for old,p_old in belief.items():
            for (state,event),p in independent_transition_events(model,old).items():
                used+=1
                if used>max_terms:raise BudgetExceeded('independent E4 reference work budget')
                predicted[state]+=p_old*p
                if len(predicted)>max_worlds:raise BudgetExceeded('independent E4 world budget')
        weighted={state:p*independent_epoch_likelihood(model,state,epoch)
                  for state,p in predicted.items()}
        z=math.fsum(weighted.values())
        if z<=0:raise NumericInconclusive('reference evidence zero')
        belief={state:p/z for state,p in weighted.items() if p>0}
        log_evidence+=math.log(z)
    return {'log_evidence':log_evidence,'posterior':belief,'worlds':len(belief),'transition_terms':used}


def independent_full_paths(model,epochs,*,max_paths=200000):
    """Brute full path/history summation, not a forward normalization recursion."""
    if not epochs:raise Refusal('no epochs')
    paths=[(None,1.)]
    for index,epoch in enumerate(epochs):
        if epoch.epoch!=index:raise Refusal('nonconsecutive epochs')
        new=[]
        for old,prefix_weight in paths:
            for (state,event),transition_mass in independent_transition_events(model,old).items():
                w=prefix_weight*transition_mass*independent_epoch_likelihood(model,state,epoch)
                if w>0:new.append((state,w))
                if len(new)>max_paths:raise BudgetExceeded('full-history path count')
        paths=new
    evidence=math.fsum(p for s,p in paths)
    if evidence<=0:raise NumericInconclusive('full-history zero')
    posterior=defaultdict(float)
    for s,p in paths:posterior[s]+=p/evidence
    return {'log_evidence':math.log(evidence),'posterior':dict(posterior),'history_paths':len(paths)}
