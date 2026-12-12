"""Independent bounded three-entity, two-epoch multi-axis E3/G numerical reference.

Separately rebuilds field transitions, Gibbs-normalized survival and capped
Poisson births, valid group STAY/SPLIT/MERGE, Beta-quadrature W, the FULL joint
spatial interaction normalizer, extent Markov transitions, and Gaussian Poisson
measurement-origin enumeration. Only the immutable model parameter objects,
SciPy quadrature routine and source record types are shared with production.

Every positive history is enumerated until a declared work budget is reached.
A budget exhaustion is REFUSED; no partial posterior is returned. Gauss-Jacobi
quadrature is *not* an interval-certificate. This is not a general 3D Gaussian,
uncapped population or production-science reference.
"""
from __future__ import annotations
from functools import lru_cache
from itertools import combinations,product
import math
from scipy.special import roots_jacobi
from .common import Refusal, BudgetExceeded, NumericInconclusive
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch

@lru_cache(maxsize=24000)
def _nodes(a,b,order):
    nodes,weights=roots_jacobi(order,b-1,a-1)
    z=math.fsum(map(float,weights))
    if not z>0 or not math.isfinite(z):raise NumericInconclusive('invalid Beta quadrature row')
    return tuple(((float(x)+1)*.5,float(w)/z) for x,w in zip(nodes,weights))


def _groups(old,ids):
    allowed=set(ids)
    parts=[] if old is None else [tuple(i for i in block if i in allowed) for block in old[3]]
    parts=[p for p in parts if p]
    assigned={i for p in parts for i in p}
    parts.extend((i,) for i in ids if i not in assigned)
    canon=lambda blocks:tuple(sorted(tuple(sorted(p)) for p in blocks if p))
    base=canon(parts)
    splits=set();merges=set()
    for j,p in enumerate(base):
        if len(p)<2:continue
        for bits in product((0,1),repeat=len(p)-1):
            right=tuple(i for i,m in zip(p[1:],bits) if m)
            if not right:continue
            left=(p[0],)+tuple(i for i,m in zip(p[1:],bits) if not m)
            splits.add(canon(base[:j]+base[j+1:]+(left,right)))
    for i,j in combinations(range(len(base)),2):
        merges.add(canon(tuple(block for k,block in enumerate(base) if k not in (i,j))+(base[i]+base[j],)))
    return base,tuple(sorted(splits)),tuple(sorted(merges))


def _gaussian(y,mu,var):
    return math.exp(-.5*(y-mu)**2/var)/math.sqrt(2*math.pi*var)


def three_entity_multiaxis_two_epoch_reference(model,epochs,*,order=1,max_terms=800000,max_states=120000):
    """Full joint numerical posterior over 3 birth ordinals, two time steps.

    `order` Gauss-Jacobi nodes PER continuous weight axis PER living entity
    PER epoch. The returned posterior is quadrature-approximated, not certified.
    """
    if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('E3/G model required')
    b=model.group.base;o=model.observation
    if not(b.max_live==3 and b.max_ever_born==3 and b.max_births_per_epoch==2 and
           1<=b.site_count<=2 and o.S==b.site_count and 1<=o.E<=2 and o.M==1 and
           1<=len(b.field_values)<=2 and 1<=len(o.sensors)<=2):
        raise Refusal('three-entity multi-axis reference needs 3 ordinals, <=2 sites, 2 extents, 2 fields, 1D sensor marks')
    if type(order) is not int or order not in (1,2):raise Refusal('bounded Gauss-Jacobi order must be 1 or 2')
    if type(max_terms) is not int or not 1<=max_terms<=5_000_000:raise Refusal('bounded history term budget')
    if type(max_states) is not int or not 1<=max_states<=1_000_000:raise Refusal('bounded reference state budget')
    if not isinstance(epochs,(list,tuple)) or len(epochs)!=2:raise Refusal('two physical epochs required')
    source_ids=set();roots=set();sensor_data={}
    for t,ep in enumerate(epochs):
        if not isinstance(ep,GaussianPhysicalEpoch) or ep.epoch!=t or (t and ep.time_start<epochs[t-1].time_end):
            raise Refusal('two ordered Gaussian physical epochs required')
        if len(ep.opportunities)!=len(o.sensors) or {p.sensor_id for p in ep.opportunities}!=set(o.sensors):
            raise Refusal('exactly one opportunity per declared sensor per epoch')
        for op in ep.opportunities:
            if op.status not in ('ACTIVE','UNAVAILABLE') or not(ep.time_start<=op.clock_lower<=op.event_time<=op.clock_upper<ep.time_end):
                raise Refusal('unsupported availability or ambiguous physical clock')
            if op.status=='UNAVAILABLE' and op.marks:raise Refusal('unavailable opportunity with marks')
            if op.detection_scale!=1 or op.clutter_scale!=1 or any(getattr(op,k) is not None for k in ('measurement_matrix','measurement_bias','extra_covariance')):
                raise Refusal('unsupported source-specific calibration modifier')
            if len(op.marks)>3 or any(len(x)!=1 for x in op.marks):
                raise BudgetExceeded('maximum 3 Gaussian scalar returns per opportunity')
            origin=op.raw_origin_sha256 or op.source_sha256
            if op.event_id in source_ids or origin in roots:raise Refusal('duplicate physical evidence origin')
            source_ids.add(op.event_id);roots.add(origin)
            if op.status=='UNAVAILABLE':continue
            c=o.sensors[op.sensor_id]
            sensor_data[(t,op.sensor_id)]=(
                tuple((float(v[0]),_gaussian(float(v[0]),float(c['clutter_mean'][0]),float(c['clutter_covariance'][0,0])),
                      tuple(_gaussian(float(v[0]),float(c['means'][z][0]),float(c['covariances'][z][0,0])) for z in range(o.L))) for v in op.marks),
                float(c['clutter_rate']),tuple(float(x) for x in c['rates']))

    # world=(field, next_birth_ordinal, ((ordinal,site,extent,(w0,w1)),...), valid exclusive partition)
    def pop_row(old):
        members=() if old is None else old[2]
        nxt=0 if old is None else old[1]
        parts=() if old is None else old[3]
        out=[]
        for mask in product((0,1),repeat=len(members)):
            survived=tuple(row[0] for row,alive in zip(members,mask) if alive)
            bern=math.prod((b.survival_by_site[m[1]] if alive else 1-b.survival_by_site[m[1]])
                           for m,alive in zip(members,mask))
            if not bern:continue
            pair_survived=sum(sum(i in survived for i in block)*(sum(i in survived for i in block)-1)//2 for block in parts)
            for k in range(min(2,3-len(survived),3-nxt)+1):
                n=len(survived)+k
                p=bern*b.birth_rate**k/math.factorial(k)*math.exp(
                    b.population_coupling*(n*(n-1)//2+pair_survived))
                if p>0:out.append((survived,k,p))
        z=math.fsum(x[2] for x in out)
        if not 0<z<math.inf:raise NumericInconclusive('invalid independent population normalizer')
        return tuple((surv,k,p/z) for surv,k,p in out)

    def events(old,ids):
        base,splits,merges=_groups(old,ids)
        stay,split,merge=b.group_event_weights
        rows=[('STAY',base,stay)]
        if splits:rows.extend(('SPLIT',part,split/len(splits)) for part in splits)
        else:rows[0]=('STAY',base,rows[0][2]+split)
        if merges:rows.extend(('MERGE',part,merge/len(merges)) for part in merges)
        else:rows[0]=('STAY',base,rows[0][2]+merge)
        return tuple((kind,part,pr) for kind,part,pr in rows if pr>0)

    def w_nodes(old,identifier):
        oldw={} if old is None else {i:w for i,s,e,w in old[2]}
        axes=[]
        for j in range(2):
            a,c=model.group.beta_initial[j]
            if identifier in oldw:
                rho=model.group.persistence[j];p=oldw[identifier][j]
                a+=rho*p;c+=rho*(1-p)
            axes.append(_nodes(float(a),float(c),order))
        return tuple(((u,v),pu*pv) for (u,pu),(v,pv) in product(*axes))

    def spatial(old,ids,field,ws,groups):
        prev={} if old is None else {i:site for i,site,e,w in old[2]}
        scores=[]
        for sites in product(range(b.site_count),repeat=len(ids)):
            value=1.
            for i,site,w in zip(ids,sites,ws):
                p=b.motion_transition[prev[i]][site] if i in prev else b.birth_site[site]
                if p<=0:value=0.;break
                dot=b.field_values[field][0]*w[0]+b.field_values[field][1]*w[1]
                value*=p*math.exp(b.field_motion_gain*dot*(2*site/max(1,b.site_count-1)-1))
            if not value:continue
            for j in range(len(ids)):
                for k in range(j+1,len(ids)):
                    if sites[j]==sites[k]:
                        grouped=any(ids[j] in part and ids[k] in part for part in groups)
                        value*=math.exp(b.group_motion_coupling if grouped else b.nongroup_motion_coupling)
            scores.append((sites,value))
        z=math.fsum(v for _,v in scores)
        if not 0<z<math.inf:raise NumericInconclusive('invalid Gibbs spatial normalizer')
        return tuple((s,v/z) for s,v in scores)

    def expand(old):
        frow=b.field_initial if old is None else b.field_transition[old[0]]
        nextid=0 if old is None else old[1]
        oldmembers={} if old is None else {i:(s,e,w) for i,s,e,w in old[2]}
        for f,pf in enumerate(frow):
            if not pf:continue
            for survived,births,pp in pop_row(old):
                ids=tuple(sorted(survived+tuple(range(nextid,nextid+births))))
                for event,groups,pg in events(old,ids):
                    nodes=[w_nodes(old,i) for i in ids]
                    for sample in product(*nodes):
                        ws=tuple(x[0] for x in sample)
                        pw=math.prod(x[1] for x in sample)
                        if not pw:continue
                        for sites,ps in spatial(old,ids,f,ws,groups):
                            extrows=[(model.extent_transition_by_site[s][oldmembers[i][1]] if i in oldmembers
                                       else model.extent_initial_by_site[s]) for i,s in zip(ids,sites)]
                            for ext in product(range(o.E),repeat=len(ids)):
                                pe=math.prod(row[e] for row,e in zip(extrows,ext))
                                if pe<=0:continue
                                members=tuple((i,s,e,w) for i,s,e,w in zip(ids,sites,ext,ws))
                                yield (f,nextid+births,members,groups),event,pf*pp*pg*pw*ps*pe

    @lru_cache(maxsize=120000)
    def observation(t,state):
        f,_,members,_=state
        likelihood=1.
        for op in epochs[t].opportunities:
            if op.status=='UNAVAILABLE':continue
            marks,clutter,allrates=sensor_data[(t,op.sensor_id)]
            rates=[];zlist=[]
            for _,s,e,w in members:
                z=s*o.E+e
                dot=b.field_values[f][0]*w[0]+b.field_values[f][1]*w[1]
                rate=allrates[z]*math.exp(model.field_return_gain*dot)
                if not math.isfinite(rate) or rate>120:raise NumericInconclusive('invalid field-dependent return rate')
                rates.append(rate);zlist.append(z)
            # Explicit independent enumeration of all target/clutter origin assignments.
            part=0.
            for assignments in product(range(len(rates)+1),repeat=len(marks)):
                v=1.
                for (_,gc,gt),idx in zip(marks,assignments):
                    v*=clutter*gc if idx==0 else rates[idx-1]*gt[zlist[idx-1]]
                part+=v
            likelihood*=math.exp(-clutter-math.fsum(rates))*part
        return likelihood

    # Work accounting includes attempted complete-history transitions. A budget
    # failure returns no posterior at all; no favorable case dropping is allowed.
    counter=0;states=0;total=0.
    cardinality=[[0.]*4 for _ in (0,1)]
    fields=[[0.]*len(b.field_values) for _ in (0,1)]
    extent=[[[0.]*o.E for _ in range(3)] for _ in (0,1)]
    present=[[0.]*3 for _ in (0,1)]
    wmean=[[[0.,0.] for _ in range(3)] for _ in (0,1)]
    by_site=[[[0.]*b.site_count for _ in range(3)] for _ in (0,1)]
    co01=[0.,0.];co12=[0.,0.];same_site=[0.,0.]
    merge=[0.,0.];split=[0.,0.];merge_split=0.
    for s0,ev0,p0 in expand(None):
        states+=1
        if states>max_states:raise BudgetExceeded('three-entity multiaxis first-state cap')
        q0=p0*observation(0,s0)
        if q0==0:continue
        for s1,ev1,p1 in expand(s0):
            counter+=1
            if counter>max_terms:raise BudgetExceeded('three-entity multiaxis complete-history work budget exceeded')
            val=q0*p1*observation(1,s1)
            if not math.isfinite(val):raise NumericInconclusive('nonfinite independent history weight')
            if not val:continue
            total+=val
            if ev0=='MERGE' and ev1=='SPLIT':merge_split+=val
            for t,world,event in ((0,s0,ev0),(1,s1,ev1)):
                f,_,members,parts=world
                cardinality[t][len(members)]+=val;fields[t][f]+=val
                if event=='MERGE':merge[t]+=val
                if event=='SPLIT':split[t]+=val
                if any({0,1}.issubset(set(block)) for block in parts):co01[t]+=val
                if any({1,2}.issubset(set(block)) for block in parts):co12[t]+=val
                if len(members)>=2 and members[0][1]==members[1][1]:same_site[t]+=val
                for i,s,e,w in members:
                    present[t][i]+=val
                    extent[t][i][e]+=val
                    by_site[t][i][s]+=val
                    wmean[t][i][0]+=val*w[0];wmean[t][i][1]+=val*w[1]
    if not 0<total<math.inf:raise NumericInconclusive('zero/nonfinite reference evidence')
    return {
        'method':'INDEPENDENT_3_ORDINAL_2_EPOCH_SITE_EXTENT_FIELD_GIBBS_BETA_GAUSSIAN_ORIGINS',
        'scope':'THREE_BIRTH_ORDINALS_TWO_EPOCHS_MAX_2_SITES_2_EXTENTS_2_FIELD_STATES_1D_MARK',
        'model_digest':model.model_digest,'quadrature_order':order,
        'evaluated_complete_histories':counter,'first_epoch_states':states,
        'log_evidence':math.log(total),
        'cardinality_epoch0':{str(i):v/total for i,v in enumerate(cardinality[0])},
        'cardinality_epoch1':{str(i):v/total for i,v in enumerate(cardinality[1])},
        'field_epoch0':{str(i):v/total for i,v in enumerate(fields[0])},
        'field_epoch1':{str(i):v/total for i,v in enumerate(fields[1])},
        'p_cogroup_0_1_epoch0':co01[0]/total,'p_cogroup_0_1_epoch1':co01[1]/total,
        'p_cogroup_1_2_epoch1':co12[1]/total,
        'p_same_site_of_first_two_live_epoch0':same_site[0]/total,
        'p_same_site_of_first_two_live_epoch1':same_site[1]/total,
        'p_merge_epoch0':merge[0]/total,'p_merge_epoch1':merge[1]/total,
        'p_split_epoch0':split[0]/total,'p_split_epoch1':split[1]/total,
        'p_merge_then_split':merge_split/total,
        'ordinal_present':[{str(i):v/total for i,v in enumerate(row)} for row in present],
        'ordinal_extent_given_present':[
            {str(i):({str(j):v/present[t][i] for j,v in enumerate(extent[t][i])} if present[t][i]>0 else None)
              for i in range(3)} for t in range(2)],
        'ordinal_site_given_present':[
            {str(i):({str(j):v/present[t][i] for j,v in enumerate(by_site[t][i])} if present[t][i]>0 else None)
              for i in range(3)} for t in range(2)],
        'ordinal_W_mean_given_present':[
            {str(i):([v/present[t][i] for v in wmean[t][i]] if present[t][i]>0 else None)
             for i in range(3)} for t in range(2)],
        'numerical_interval_certified':False,'claim':'SOFT_ONLY',
        'independent_from_production_transition_and_likelihood':True,
        'nonclaims':['numerical Beta quadrature, not a posterior error enclosure',
            'fixed maximum three monotonic birth ordinals, not unbounded RFS',
            'two physical epochs only; no independent long-horizon smoothing validation',
            'shared typed model parameters and SciPy quadrature implementation',
            'Gaussian measurement dimension restricted to one']
    }
