"""E3/G independent two-entity TWO-EPOCH complete-history quadrature reference.

Independent of G's population_kernel/group_kernel/spatial_kernel/transition_density,
and independent of the production Poisson-Gaussian likelihood. Reconstructs
capped Gibbs-Poisson survival/birth, canonical two-entity split/merge law,
normalized interacting spatial Gibbs, Gaussian/clutter origin partitions,
site/extent and full history of two independent continuous beta coordinates per
living entity. Future observations reweight the FIRST epoch posterior.

This is a narrow finite-horizon *numerical integration*, NOT an interval
certificate and not an oracle for 3+ entities, arbitrary epochs or all fields.
"""
from __future__ import annotations
import math
from functools import lru_cache
from itertools import product
from scipy.special import roots_jacobi
from .common import Refusal, BudgetExceeded, NumericInconclusive
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch


def _n2(n):
    return n * (n - 1) // 2


@lru_cache(maxsize=24000)
def _beta_quadrature(a, b, order):
    nodes, weights = roots_jacobi(order, b-1., a-1.)
    total = math.fsum(float(v) for v in weights)
    return tuple(((float(x)+1.)*.5, float(w)/total) for x, w in zip(nodes, weights))


def _gaussian_1d(x, mu, cov):
    v = float(cov[0, 0]); z = x - float(mu[0])
    return math.exp(-.5*z*z/v) / math.sqrt(2*math.pi*v)


def two_entity_two_epoch_reference(model, epochs, *, order=2, max_terms=2_500_000):
    """Complete Bayesian 2-epoch history sum, integrating continuous W by quadrature.

    Returns retrospective marginals for both epochs, co-group and split/merge
    event probabilities, ordinal existence/extent/weight marginals, joint
    survival and evidence. The field/population/group/motion/origin formulas
    are coded independently of the production E3/G kernels.
    """
    if not isinstance(model, GaussianGroupBridgeModel):
        raise Refusal('E3/G Gaussian bridge model required')
    b = model.group.base; obs = model.observation
    if (b.max_live != 2 or b.max_ever_born != 2 or b.max_births_per_epoch < 2
            or b.site_count not in (1,2) or obs.E not in (1,2) or obs.M != 1
            or b.site_count * obs.E > 2 or len(b.field_values) > 2):
        raise Refusal('two-entity two-epoch quadrature: <=2 sites*extents, 2 field states, 2 births')
    if type(order) is not int or not 2 <= order <= 4:
        raise Refusal('two-entity multi-epoch quadrature order 2..4')
    if type(max_terms) is not int or not 1 <= max_terms <= 50_000_000:
        raise Refusal('two-entity multi-epoch term cap')
    if not isinstance(epochs, (tuple, list)) or len(epochs) != 2:
        raise Refusal('exactly two Gaussian physical epochs required')
    event_ids=set(); source_roots=set()
    for t, ep in enumerate(epochs):
        if not isinstance(ep, GaussianPhysicalEpoch) or ep.epoch != t:
            raise Refusal('noncontiguous two-epoch Gaussian physical clocks')
        if t and ep.time_start < epochs[0].time_end:
            raise Refusal('overlapping physical epoch time bounds')
        if {o.sensor_id for o in ep.opportunities} != set(obs.sensors) or len(ep.opportunities) != len(obs.sensors):
            raise Refusal('every Gaussian sensor needs one opportunity per epoch')
        for op in ep.opportunities:
            if op.status not in ('ACTIVE','UNAVAILABLE'):
                raise Refusal('UNKNOWN Gaussian opportunity cannot be treated as empty')
            if not (ep.time_start <= op.clock_lower <= op.event_time <= op.clock_upper < ep.time_end):
                raise Refusal('unsupported Gaussian sensor clock')
            if (op.detection_scale != 1 or op.clutter_scale != 1 or
                    any(getattr(op, key) is not None for key in
                        ('measurement_matrix', 'measurement_bias', 'extra_covariance'))):
                raise Refusal('unsupported Gaussian observation calibration or covariance override')
            if op.status=='UNAVAILABLE' and op.marks:
                raise Refusal('unavailable Gaussian sensor cannot emit measured returns')
            if len(op.marks)>3 or any(len(x)!=1 for x in op.marks):
                raise BudgetExceeded('two-entity explicit-origin cap 3 one-dimensional marks/source')
            root=op.raw_origin_sha256 or op.source_sha256
            if op.event_id in event_ids or root in source_roots:
                raise Refusal('duplicate raw source origin or event ID')
            event_ids.add(op.event_id);source_roots.add(root)
    # Cache ONLY independently calculated observation densities, never production likelihoods.
    marks={}
    for t,ep in enumerate(epochs):
        for op in ep.opportunities:
            if op.status!='ACTIVE':continue
            c=obs.sensors[op.sensor_id]
            marks[(t,op.sensor_id)]=tuple((float(y[0]), _gaussian_1d(y[0],c['clutter_mean'],c['clutter_covariance']),
                     tuple(_gaussian_1d(y[0],c['means'][z],c['covariances'][z]) for z in range(obs.L)))
                     for y in op.marks)

    # World: (field, next-unused ordinal, ((id, site, extent, (w0,w1)),...), canonical partition).
    # IDs are birth ordinals, never reused; grouped birth ordinals are not names.
    def partition(ids, grouped):
        if len(ids)==2 and grouped:return (tuple(ids),)
        return tuple((i,) for i in ids)

    def is_grouped(world):
        return len(world[2])==2 and len(world[3])==1

    def pop_options(old):
        """Independent capped, *jointly normalized* survival/birth Gibbs law."""
        members=() if old is None else old[2]
        nextid=0 if old is None else old[1]
        choices=[]
        for mask in product((False,True),repeat=len(members)):
            survivors=tuple(m[0] for m,alive in zip(members,mask) if alive)
            bern=1.
            for member,alive in zip(members,mask):
                p=b.survival_by_site[member[1]]
                bern*=p if alive else 1-p
            maximum=min(b.max_births_per_epoch,b.max_live-len(survivors),b.max_ever_born-nextid)
            old_pair=int(old is not None and is_grouped(old) and len(survivors)==2)
            for born in range(maximum+1):
                # exp(-lambda) cancels against the normalization over capped events.
                q=bern*b.birth_rate**born/math.factorial(born)
                if q==0:continue
                q*=math.exp(b.population_coupling*(_n2(len(survivors)+born)+old_pair))
                choices.append((survivors,born,q))
        total=math.fsum(p for _,_,p in choices)
        if total<=0:raise NumericInconclusive('independent survivor/birth normalizer nonpositive')
        return tuple((s,k,p/total) for s,k,p in choices)

    def event_options(old, ids):
        if len(ids)<2:return (('STAY',partition(ids,False),1.),)
        grouped=old is not None and is_grouped(old) and all(m[0] in ids for m in old[2])
        a,split,merge=b.group_event_weights
        if grouped:
            return (('STAY',partition(ids,True),a+merge),('SPLIT',partition(ids,False),split))
        return (('STAY',partition(ids,False),a+split),('MERGE',partition(ids,True),merge))

    def spatial_options(old,ids,field,weights,groups):
        oldsites={} if old is None else {i:site for i,site,_,_ in old[2]}
        grouped=(len(ids)==2 and len(groups)==1)
        options=[]
        for positions in product(range(b.site_count),repeat=len(ids)):
            score=0.;good=True
            for i,site,w in zip(ids,positions,weights):
                prior=(b.motion_transition[oldsites[i]][site] if i in oldsites else b.birth_site[site])
                if prior<=0:good=False;break
                dot=b.field_values[field][0]*w[0]+b.field_values[field][1]*w[1]
                score+=math.log(prior)+b.field_motion_gain*dot*(2*site/max(1,b.site_count-1)-1)
            if not good:continue
            if len(positions)==2 and positions[0]==positions[1]:
                score+=b.group_motion_coupling if grouped else b.nongroup_motion_coupling
            options.append((positions,math.exp(score)))
        normalizer=math.fsum(p for _,p in options)
        if not normalizer>0:raise NumericInconclusive('independent spatial interaction normalizer')
        return tuple((sites,p/normalizer) for sites,p in options)

    def expand(old):
        oldmembers={} if old is None else {i:(site,extent,w) for i,site,extent,w in old[2]}
        nextid=0 if old is None else old[1]
        frow=b.field_initial if old is None else b.field_transition[old[0]]
        for f,pf in enumerate(frow):
            if pf<=0:continue
            for survivors,k,pop in pop_options(old):
                ids=tuple(sorted(survivors+tuple(range(nextid,nextid+k))))
                for ev,groups,pg in event_options(old,ids):
                    if pg<=0:continue
                    node_sets=[]
                    for i in ids:
                        qsets=[]
                        for axis in (0,1):
                            a,c=model.group.beta_initial[axis]
                            if i in oldmembers:
                                oldw=oldmembers[i][2][axis];r=model.group.persistence[axis]
                                a+=r*oldw;c+=r*(1-oldw)
                            qsets.append(_beta_quadrature(float(a),float(c),order))
                        node_sets.append(tuple(((u,v),pu*pv) for (u,pu),(v,pv) in product(*qsets)))
                    for combo in product(*node_sets):
                        weights=tuple(x[0] for x in combo)
                        pw=math.prod(x[1] for x in combo)
                        if pw<=0:continue
                        for sites,ps in spatial_options(old,ids,f,weights,groups):
                            extent_rows=tuple(
                               (model.extent_transition_by_site[sites[j]][oldmembers[i][1]] if i in oldmembers
                               else model.extent_initial_by_site[sites[j]]) for j,i in enumerate(ids))
                            for extents in product(range(obs.E),repeat=len(ids)):
                                pe=math.prod(row[e] for row,e in zip(extent_rows,extents))
                                if pe<=0:continue
                                members=tuple((i,s,e,w) for i,s,e,w in zip(ids,sites,extents,weights))
                                yield (f,nextid+k,members,groups),ev,pf*pop*pg*pw*ps*pe

    @lru_cache(maxsize=200000)
    def observation(t, world):
        f,_,members,_=world
        value=1.
        for op in epochs[t].opportunities:
            if op.status=='UNAVAILABLE':continue
            c=obs.sensors[op.sensor_id]
            gamma=float(c['clutter_rate'])
            rates=[];zlist=[]
            for i,site,e,w in members:
                z=site*obs.E+e
                dot=b.field_values[f][0]*w[0]+b.field_values[f][1]*w[1]
                rates.append(float(c['rates'][z])*math.exp(model.field_return_gain*dot))
                zlist.append(z)
            origin_terms=[]
            for mark in marks[(t,op.sensor_id)]:
                _,clutter,gaussians=mark
                origin_terms.append((gamma*clutter,)+tuple(rate*gaussians[z] for z,rate in zip(zlist,rates)))
            origin_sum=0.
            for selection in product(range(len(members)+1),repeat=len(origin_terms)):
                q=1.
                for row,j in zip(origin_terms,selection):q*=row[j]
                origin_sum+=q
            value*=math.exp(-gamma-math.fsum(rates))*origin_sum
        return value

    total=0.;work=0
    prior0=0.;prior1=0.;both0=0.;both1=0.;joined0=0.;joined1=0.;surv0=0.;merge_split=0.
    card0=[0.,0.,0.];card1=[0.,0.,0.]
    field0=[0.]*len(b.field_values);field1=[0.]*len(b.field_values)
    event0={'STAY':0.,'SPLIT':0.,'MERGE':0.};event1=dict(event0)
    ext0={str(i):[0.]*obs.E for i in (0,1)}
    ext1={str(i):[0.]*obs.E for i in (0,1)}
    wm0={str(i):[0.,0.] for i in (0,1)};wm1={str(i):[0.,0.] for i in (0,1)}
    id0={str(i):0. for i in (0,1)};id1=dict(id0)
    same_site1=0.
    for s0,ev0,p0 in expand(None):
        q0=p0*observation(0,s0)
        if q0<=0:continue
        for s1,ev1,p1 in expand(s0):
            work+=1
            if work>max_terms:raise BudgetExceeded('two-entity two-epoch complete history term budget')
            q=q0*p1*observation(1,s1)
            if q<=0:continue
            if not math.isfinite(q):raise NumericInconclusive('nonfinite complete-history contribution')
            total+=q
            n0=len(s0[2]);n1=len(s1[2]);card0[n0]+=q;card1[n1]+=q
            field0[s0[0]]+=q;field1[s1[0]]+=q
            event0[ev0]+=q;event1[ev1]+=q
            if n0==2:both0+=q
            if n1==2:both1+=q
            if is_grouped(s0):joined0+=q
            if is_grouped(s1):joined1+=q
            if n0>0:prior0+=q
            if n1>0:prior1+=q
            if ev0=='MERGE' and ev1=='SPLIT':merge_split+=q
            if any(x[0]==0 for x in s0[2]) and any(x[0]==0 for x in s1[2]):surv0+=q
            if n1==2 and s1[2][0][1]==s1[2][1][1]:same_site1+=q
            for t,world,ids,ext,wm in ((0,s0,id0,ext0,wm0),(1,s1,id1,ext1,wm1)):
                for identifier,site,extent,w in world[2]:
                    key=str(identifier);ids[key]+=q;ext[key][extent]+=q
                    for j in (0,1):wm[key][j]+=q*w[j]
    if not total>0 or not math.isfinite(total):raise NumericInconclusive('two-entity temporal evidence zero/nonfinite')
    return {
      'method':'INDEPENDENT_TWO_ENTITY_TWO_EPOCH_COMPLETE_HISTORIES_GIBBS_BETA_GAUSSIAN_ORIGINS',
      'scope':'MAX_2_BIRTH_ORDINALS_TWO_EPOCHS_1D_GAUSSIAN_SITE_EXTENT_PRODUCT_CAP_2',
      'quadrature_order':order,'evaluated_complete_histories':work,'certified_interval':False,
      'log_evidence':math.log(total),
      'cardinality_epoch0':{str(i):x/total for i,x in enumerate(card0)},
      'cardinality_epoch1':{str(i):x/total for i,x in enumerate(card1)},
      'field_epoch0':{str(i):x/total for i,x in enumerate(field0)},
      'field_epoch1':{str(i):x/total for i,x in enumerate(field1)},
      'p_both_epoch0':both0/total,'p_both_epoch1':both1/total,
      'p_cogroup_epoch0':joined0/total,'p_cogroup_epoch1':joined1/total,
      'p_cogroup_epoch0_given_both':joined0/both0 if both0 else None,
      'p_cogroup_epoch1_given_both':joined1/both1 if both1 else None,
      'p_ordinal0_survives_to_epoch1':surv0/total,
      'p_merge_epoch0_split_epoch1':merge_split/total,
      'p_same_site_epoch1_given_both':same_site1/both1 if both1 else None,
      'events_epoch0':{k:v/total for k,v in event0.items()},
      'events_epoch1':{k:v/total for k,v in event1.items()},
      'ordinal_epoch0':{i:{'p_present':id0[i]/total,'w_mean_given_present':(
          [v/id0[i] for v in wm0[i]] if id0[i] else None),
          'extent_given_present':{str(j):(v/id0[i] if id0[i] else None) for j,v in enumerate(ext0[i])}}
          for i in id0},
      'ordinal_epoch1':{i:{'p_present':id1[i]/total,'w_mean_given_present':(
          [v/id1[i] for v in wm1[i]] if id1[i] else None),
          'extent_given_present':{str(j):(v/id1[i] if id1[i] else None) for j,v in enumerate(ext1[i])}}
          for i in id1},
      'independence_scope':{'transition_structure':'independently reconstructed',
          'observation_origin_law':'independently enumerated 1D Gaussian density',
          'beta_quadrature':'independently computed SciPy Gauss-Jacobi',
          'common_model_parameters':True},
      'limitations':['continuous quadrature not rigorous intervals','max 2 ordinal births and two epochs',
          'site_count*extent_count<=2','measurement dimension 1','no >2 entity or unbounded claim']
    }
