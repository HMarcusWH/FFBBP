"""Independent *restricted* three-entity, two-epoch E3/G Bayesian quadrature.

The reference independently derives the capped Gibbs-Poisson population law,
all legal one-event group partitions, Gaussian Poisson source-origin histories,
and the two-coordinate continuous Beta integral. NO production transition,
likelihood or particle filtering code is invoked. It intentionally supports one
site, one latent extent and one constant field state: this is a stringent
three-entity population/group/continuous-W temporal test, NOT a spatial-motion,
field-state, variable-extent or >2-epoch oracle. The result is numerical
Gauss-Jacobi quadrature, not an MPFR interval or mathematical proof of accuracy.
"""
from __future__ import annotations
from functools import lru_cache
from itertools import combinations,product
from collections import defaultdict
import math
from scipy.special import roots_jacobi
from .common import Refusal, BudgetExceeded, NumericInconclusive
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch

@lru_cache(maxsize=8192)
def _quadrature(alpha,beta,order):
    nodes,w=roots_jacobi(order,beta-1,alpha-1)
    z=math.fsum(float(v) for v in w)
    return tuple(((float(x)+1)*.5,float(p)/z) for x,p in zip(nodes,w))


def _partition(blocks):
    return tuple(sorted(tuple(sorted(block)) for block in blocks if block))


def _groups(previous,ids):
    available=set(ids)
    inherited=() if previous is None else previous[2]
    current=[tuple(i for i in block if i in available) for block in inherited]
    current=[block for block in current if block]
    known={i for block in current for i in block}
    current.extend((i,) for i in ids if i not in known)
    base=_partition(current)
    splits=set(); merges=set()
    for j,block in enumerate(base):
        if len(block)<2:continue
        anchor=block[0]
        for bits in product((0,1),repeat=len(block)-1):
            second=tuple(i for i,flag in zip(block[1:],bits) if flag==1)
            if not second:continue
            first=(anchor,)+tuple(i for i,flag in zip(block[1:],bits) if flag==0)
            splits.add(_partition(base[:j]+base[j+1:]+(first,second)))
    for i,j in combinations(range(len(base)),2):
        merges.add(_partition(tuple(block for k,block in enumerate(base) if k not in (i,j))+
                              (base[i]+base[j],)))
    return base,tuple(sorted(splits)),tuple(sorted(merges))


def _normal(x,mu,v):
    return math.exp(-.5*(x-mu)**2/v)/math.sqrt(2*math.pi*v)


def three_entity_two_epoch_reference(model,epochs,*,order=2,max_terms=3_000_000):
    if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('E3/G model required')
    b=model.group.base;o=model.observation
    if not (b.max_live==3 and b.max_ever_born==3 and b.max_births_per_epoch==2
            and b.site_count==1 and o.S==1 and o.E==1 and o.M==1 and
            len(b.field_values)==1 and 1<=len(o.sensors)<=2):
        raise Refusal('restricted 3-entity 2-epoch reference requires 3 ordinals, one site/extent/field, one-dimensional Gaussian')
    if type(order) is not int or order not in (1,2):raise Refusal('Gauss-Jacobi order 1 or 2 required')
    if type(max_terms) is not int or not 1<=max_terms<=10_000_000:
        raise Refusal('bounded three-entity full-history work budget')
    if not isinstance(epochs,(tuple,list)) or len(epochs)!=2:
        raise Refusal('three-entity reference requires two epochs')
    roots=set();events=set();emissions={}
    for t,ep in enumerate(epochs):
        if not isinstance(ep,GaussianPhysicalEpoch) or ep.epoch!=t:
            raise Refusal('nonconsecutive reference epoch')
        if t and ep.time_start<epochs[0].time_end:raise Refusal('overlapping epochs')
        if len(ep.opportunities)!=len(o.sensors) or set(x.sensor_id for x in ep.opportunities)!=set(o.sensors):
            raise Refusal('all sensor opportunities required')
        for op in ep.opportunities:
            if not(ep.time_start<=op.clock_lower<=op.event_time<=op.clock_upper<ep.time_end):
                raise Refusal('unsupported sensor-time interval')
            if op.status not in ('ACTIVE','UNAVAILABLE'):
                raise Refusal('sensor availability UNKNOWN unsupported')
            if op.status=='UNAVAILABLE' and op.marks:
                raise Refusal('unavailable sensor emitted measurements')
            if len(op.marks)>4 or any(len(z)!=1 for z in op.marks):
                raise BudgetExceeded('3-entity reference max four one-dimensional marks per opportunity')
            if (op.detection_scale!=1 or op.clutter_scale!=1 or
                any(getattr(op,k) is not None for k in ('measurement_matrix','measurement_bias','extra_covariance'))):
                raise Refusal('unsupported calibration modifier')
            root=op.raw_origin_sha256 or op.source_sha256
            if root in roots or op.event_id in events:
                raise Refusal('duplicate sensor origin across epochs')
            roots.add(root);events.add(op.event_id)
            if op.status=='UNAVAILABLE':continue
            catalog=o.sensors[op.sensor_id]
            v=float(catalog['covariances'][0][0,0]);u=float(catalog['means'][0][0])
            vc=float(catalog['clutter_covariance'][0,0]);uc=float(catalog['clutter_mean'][0])
            emissions[(t,op.sensor_id)]=(tuple((float(y[0]),_normal(float(y[0]),uc,vc),
                                    _normal(float(y[0]),u,v)) for y in op.marks),
                               float(catalog['clutter_rate']),float(catalog['rates'][0]))

    # state=(next_birth_id, ((birth_id, w0,w1),...), grouping), field/site/extent singleton.
    # Numbers are local birth ordinals, not real-world identities.
    def populations(previous):
        old=() if previous is None else previous[1]
        nxt=0 if previous is None else previous[0]
        pop=[];bern=float(b.survival_by_site[0])
        for flags in product((0,1),repeat=len(old)):
            ids=tuple(row[0] for row,live in zip(old,flags) if live)
            ps=math.prod(bern if flag else 1-bern for flag in flags)
            if not ps:continue
            old_partition=() if previous is None else previous[2]
            old_grouped_pairs=sum(len(tuple(i for i in block if i in ids))*(len(tuple(i for i in block if i in ids))-1)//2
                                  for block in old_partition)
            for births in range(min(2,3-len(ids),3-nxt)+1):
                n=len(ids)+births
                # Exp(-lambda) is common to every allowed capped birth outcome.
                mass=ps*b.birth_rate**births/math.factorial(births)*math.exp(
                    b.population_coupling*(n*(n-1)//2+old_grouped_pairs))
                if mass:pop.append((ids,births,mass))
        normal=math.fsum(x[2] for x in pop)
        if not normal>0:raise NumericInconclusive('3-entity population normalizer')
        return tuple((ids,k,p/normal) for ids,k,p in pop)

    def events_for(previous,live_ids):
        base,splits,merges=_groups(previous,live_ids)
        a,b1,c=b.group_event_weights
        if splits:
            choices=[('SPLIT',p,b1/len(splits)) for p in splits]
        else:choices=[];a+=b1
        if merges:
            choices.extend(('MERGE',p,c/len(merges)) for p in merges)
        else:a+=c
        choices.append(('STAY',base,a))
        return tuple((ev,grp,p) for ev,grp,p in choices if p>0)

    def weights(previous,identifier):
        if previous is None:prior={}
        else:prior={i:(x,y) for i,x,y in previous[1]}
        a0,b0=model.group.beta_initial[0]
        a1,b1=model.group.beta_initial[1]
        if identifier in prior:
            x,y=prior[identifier]
            r,s=model.group.persistence
            a0+=r*x;b0+=r*(1-x)
            a1+=s*y;b1+=s*(1-y)
        return tuple(((x,y),px*py) for x,px in _quadrature(float(a0),float(b0),order)
                     for y,py in _quadrature(float(a1),float(b1),order))

    def expand(previous):
        nxt=0 if previous is None else previous[0]
        for survived,k,pop in populations(previous):
            ids=tuple(sorted(survived+tuple(range(nxt,nxt+k))))
            for event,group,pg in events_for(previous,ids):
                sources=[weights(previous,i) for i in ids]
                for combo in product(*sources):
                    w=tuple((i,q[0][0],q[0][1]) for i,q in zip(ids,combo))
                    pw=math.prod(q[1] for q in combo)
                    if pw>0:yield (nxt+k,w,group),event,pop*pg*pw

    @lru_cache(maxsize=160000)
    def observe(t,state):
        weight=1.
        for op in epochs[t].opportunities:
            if op.status!='ACTIVE':continue
            marks,clutter,rate0=emissions[(t,op.sensor_id)]
            rates=tuple(rate0*math.exp(model.field_return_gain*(
                        b.field_values[0][0]*w0+b.field_values[0][1]*w1))
                        for _,w0,w1 in state[1])
            if any(not math.isfinite(r) for r in rates):raise NumericInconclusive('nonfinite rate')
            # Independently enumerate all clutter/target origin assignments, allowing
            # multiple returns from a single physical target.
            origin=0.
            for choices in product(range(1+len(rates)),repeat=len(marks)):
                p=1.
                for label,(_,gc,gt) in zip(choices,marks):
                    p*=clutter*gc if label==0 else rates[label-1]*gt
                origin+=p
            weight*=math.exp(-clutter-math.fsum(rates))*origin
        return weight

    denom=0.;counter=0
    card0=[0.]*4;card1=[0.]*4
    split=[0.,0.];merge=[0.,0.]
    co01=[0.,0.];co12=[0.,0.];all3=[0.,0.]
    surv0=0.
    presence=[ [0.]*3 for _ in (0,1)]
    wmean=[[[0.,0.] for _ in range(3)] for _ in (0,1)]
    for first,ev0,p0 in expand(None):
        q0=p0*observe(0,first)
        if q0==0:continue
        for second,ev1,p1 in expand(first):
            counter+=1
            if counter>max_terms:raise BudgetExceeded('three-entity two-epoch full-history term limit')
            val=q0*p1*observe(1,second)
            if not math.isfinite(val):raise NumericInconclusive('nonfinite reference mass')
            if val==0:continue
            denom+=val
            card0[len(first[1])]+=val;card1[len(second[1])]+=val
            if ev0=='MERGE':merge[0]+=val
            if ev0=='SPLIT':split[0]+=val
            if ev1=='MERGE':merge[1]+=val
            if ev1=='SPLIT':split[1]+=val
            for t,w in enumerate((first,second)):
                group=w[2]
                if any({0,1}.issubset(set(block)) for block in group):co01[t]+=val
                if any({1,2}.issubset(set(block)) for block in group):co12[t]+=val
                if len(w[1])==3 and len(group)==1:all3[t]+=val
                for ident,x,y in w[1]:
                    presence[t][ident]+=val
                    wmean[t][ident][0]+=val*x;wmean[t][ident][1]+=val*y
            if any(x[0]==0 for x in first[1]) and any(x[0]==0 for x in second[1]):surv0+=val
    if not denom>0 or not math.isfinite(denom):raise NumericInconclusive('zero/nonfinite 3-entity evidence')
    return {'method':'INDEPENDENT_THREE_ENTITY_TWO_EPOCH_COMPLETE_HISTORY_BETA_GAUSS_JACOBI_ORIGINS',
      'scope':'ONE_SITE_ONE_EXTENT_ONE_FIELD_1D_GAUSSIAN_MAX_3_ORDINALS_2_EPOCHS',
      'quadrature_order':order,'complete_history_terms':counter,
      'log_evidence':math.log(denom),
      'cardinality_epoch0':{str(i):v/denom for i,v in enumerate(card0)},
      'cardinality_epoch1':{str(i):v/denom for i,v in enumerate(card1)},
      'event_merge_epoch0':merge[0]/denom,'event_merge_epoch1':merge[1]/denom,
      'event_split_epoch0':split[0]/denom,'event_split_epoch1':split[1]/denom,
      'p_cogroup_0_1_epoch0':co01[0]/denom,'p_cogroup_0_1_epoch1':co01[1]/denom,
      'p_cogroup_1_2_epoch1':co12[1]/denom,
      'p_three_all_cogroup_epoch1':all3[1]/denom,
      'p_ordinal0_survives':surv0/denom,
      'ordinal_present':[{str(i):v/denom for i,v in enumerate(arr)} for arr in presence],
      'ordinal_W_mean_given_present':[
        {str(i):([z/presence[t][i] for z in row] if presence[t][i]>0 else None)
         for i,row in enumerate(wmean[t])} for t in range(2)],
      'numerical_interval_certified':False,'claim':'SOFT_ONLY',
      'independent_from_production_transition_and_likelihood_code':True,
      'limits':['one site means spatial Gibbs interaction cancels in motion probability',
                'one extent, one constant field state, no field or extent recovery test',
                'Beta-Gauss-Jacobi quadrature not certified interval',
                'at most 3 birth ordinals and two physical epochs']}
