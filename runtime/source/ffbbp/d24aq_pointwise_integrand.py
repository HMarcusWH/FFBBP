"""D24AQ: independent *pointwise* original B017 two-epoch likelihood expression.

PRIVATE / SOFT_ONLY. This deliberately DOES NOT integrate over continuous Beta W
or prove global interval inclusions. Reads the source model parameter values,
not its transition/likelihood implementation. A separate source caller compares
this evaluator to the frozen original transition_density and Janossy A/B.
"""
from __future__ import annotations
from itertools import combinations, product
from mpmath import mp
import numpy as np

class Refusal(ValueError):
    pass


def exact(x):
    """Take IEEE-754 input as the *exact* dyadic number it represents."""
    if isinstance(x,type(mp.one)):
        return x
    if isinstance(x,np.floating):
        x=float(x)  # actual source np.float64, interpreted as exact binary64
    if type(x) is bool or type(x) not in (int, float):
        raise Refusal('only frozen source integers/binary64 admitted')
    if type(x) is float:
        if not mp.isfinite(x): raise Refusal('nonfinite source value')
        n, d = x.as_integer_ratio()
        return mp.mpf(n)/d
    return mp.mpf(x)


def _canon(blocks):
    groups=tuple(sorted((tuple(sorted(b)) for b in blocks if b),key=lambda x:x))
    if len(set(i for g in groups for i in g)) != sum(len(g) for g in groups):
        raise Refusal('overlapping exclusive groups')
    return groups


def _effective(old_groups, ids):
    live=set(ids)
    blocks=[tuple(i for i in b if i in live) for b in old_groups]
    used={i for b in blocks for i in b}
    return _canon(blocks+[(i,) for i in sorted(live-used)])


def _split(parts):
    possibilities=set()
    for j,b in enumerate(parts):
        if len(b)<2:continue
        for mask in product((0,1),repeat=len(b)-1):
            left=(b[0],)+tuple(i for i,bit in zip(b[1:],mask) if bit==0)
            right=tuple(i for i,bit in zip(b[1:],mask) if bit==1)
            if right:
                possibilities.add(_canon(parts[:j]+parts[j+1:]+(left,right)))
    return tuple(sorted(possibilities))


def _merge(parts):
    return tuple(sorted({_canon([b for j,b in enumerate(parts) if j not in (i,k)]+[parts[i]+parts[k]])
           for i,k in combinations(range(len(parts)),2)}))


def independent_group_prob(base,old,ids,event,parts):
    # Group birth membership is exclusive; overlapping response W is separate.
    g0=_effective(() if old is None else old[0][3],ids)
    s=_split(g0);m=_merge(g0)
    a,b,c=(exact(q) for q in base.group_event_weights)
    rows={('STAY',g0):a+(b if not s else 0)+(c if not m else 0)}
    for p in s: rows[('SPLIT',p)]=rows.get(('SPLIT',p),mp.zero)+b/len(s)
    for p in m: rows[('MERGE',p)]=rows.get(('MERGE',p),mp.zero)+c/len(m)
    if abs(mp.fsum(rows.values())-1)>mp.mpf('1e-14'):raise Refusal('independent group probabilities nonstochastic')
    return rows.get((event,parts),mp.zero),rows


def independent_population_prob(base,old,survivors,births):
    # Directly reconstruct the normalized capped Gibbs--Bernoulli--Poisson law.
    live=() if old is None else old[0][2]
    prev_groups=() if old is None else old[0][3]
    nxt=0 if old is None else old[0][1]
    rows={}
    for mask in product((0,1),repeat=len(live)):
        kept=tuple(v[0] for v,keep in zip(live,mask) if keep)
        bern=mp.one
        for (_,site,_), keep in zip(live,mask):
            v=exact(base.survival_by_site[site]);bern*=v if keep else 1-v
        cap=min(base.max_births_per_epoch,base.max_live-len(kept),base.max_ever_born-nxt)
        oldpair=sum(sum(i in kept for i in part)*(sum(i in kept for i in part)-1)//2 for part in prev_groups)
        for k in range(cap+1):
            rate=exact(base.birth_rate)
            pois=(rate**k)/mp.factorial(k)  # e^-rate cancels in common normalization
            pair=(len(kept)+k)*(len(kept)+k-1)//2
            wt=bern*pois*mp.exp(exact(base.population_coupling)*(pair+oldpair))
            if wt>0: rows[(kept,k)]=wt
    norm=mp.fsum(rows.values())
    if norm<=0: raise Refusal('empty source population support')
    return rows.get((survivors,births),mp.zero)/norm, {k:v/norm for k,v in rows.items()}


def independent_beta_pdf(model,old,ids,ww):
    g=model.group
    oldw={} if old is None else {i:w for i,s,w in old[0][2]}
    out=mp.one; shapes=[]
    for i,weights in zip(ids,ww):
        for k in range(2):
            a=exact(g.beta_initial[k][0]);b=exact(g.beta_initial[k][1])
            if i in oldw:
                u=exact(oldw[i][k]);r=exact(g.persistence[k]);a+=r*u;b+=r*(1-u)
            w=exact(weights[k])
            if not (0<w<1 and a>0 and b>0): raise Refusal('Beta pointwise support violation')
            out*=w**(a-1)*(1-w)**(b-1)/mp.beta(a,b)
            shapes.append((i,k,mp.nstr(a,22),mp.nstr(b,22),'SURVIVOR' if i in oldw else 'BIRTH'))
    return out,shapes


def independent_spatial_prob(model,old,ids,groups,field,ww,sites):
    base=model.group.base
    prev={} if old is None else {i:site for i,site,_ in old[0][2]}
    if not ids:return mp.one,{():mp.one}
    result={}
    for candidate in product(range(base.site_count),repeat=len(ids)):
        terms=[]
        for i,site,w in zip(ids,candidate,ww):
            src=base.motion_transition[prev[i]][site] if i in prev else base.birth_site[site]
            if src==0:
                terms=None;break
            response=mp.fsum(exact(a)*exact(x) for a,x in zip(base.field_values[field],w))
            terms.append(mp.log(exact(src)) + exact(base.field_motion_gain)*response*(2*exact(site)/max(1,base.site_count-1)-1))
        if terms is None:continue
        for j,k in combinations(range(len(ids)),2):
            if candidate[j]==candidate[k]:
                together=any(ids[j] in part and ids[k] in part for part in groups)
                terms.append(exact(base.group_motion_coupling if together else base.nongroup_motion_coupling))
        result[candidate]=mp.exp(mp.fsum(terms))
    denom=mp.fsum(result.values())
    if denom<=0:raise Refusal('zero spatial Gibbs partition function')
    probs={p:q/denom for p,q in result.items()}
    return probs.get(sites,mp.zero),probs


def independent_transition(model,old,new,event):
    """Exact-real evaluation at binary64 inputs, NOT a global integration."""
    b=model.group.base
    core,ext=new;field,nxt,entities,groups=core
    if old is not None:model.validate_world(old)
    model.validate_world(new)
    oldids=set() if old is None else {i for i,site,w in old[0][2]}
    ids=tuple(i for i,site,w in entities)
    survivors=tuple(i for i in ids if i in oldids)
    previous_next=0 if old is None else old[0][1]
    born=nxt-previous_next
    if born<0 or ids!=tuple(sorted(survivors+tuple(range(previous_next,nxt)))):
        return mp.zero,{}
    field_prob=exact(b.field_initial[field] if old is None else b.field_transition[old[0][0]][field])
    population,rowp=independent_population_prob(b,old,survivors,born)
    group,rowg=independent_group_prob(b,old,ids,event,groups)
    ww=tuple(w for i,site,w in entities)
    beta,shapes=independent_beta_pdf(model,old,ids,ww)
    sites=tuple(site for i,site,w in entities)
    spatial,rows=independent_spatial_prob(model,old,ids,groups,field,ww,sites)
    oldextent={} if old is None else dict(old[1]); extent=mp.one
    for i,site,w in entities:
        state=dict(ext)[i]
        row=(model.extent_initial_by_site[site] if i not in oldextent else
             model.extent_transition_by_site[site][oldextent[i]])
        extent*=exact(row[state])
    vals={'field':field_prob,'population':population,'group':group,'beta':beta,
          'spatial':spatial,'extent':extent}
    val=mp.fprod(vals.values())
    if val<0 or not mp.isfinite(val):raise Refusal('invalid high precision transition')
    return val,{'factors':{k:mp.nstr(v,65) for k,v in vals.items()},'beta_shapes':shapes,
                'pop_row_sum':mp.nstr(mp.fsum(rowp.values()),30),'group_row_sum':mp.nstr(mp.fsum(rowg.values()),30),
                'spatial_row_sum':mp.nstr(mp.fsum(rows.values()),30)}


def _gauss1(mark,mean,var):
    var=exact(var)
    if var<=0:raise Refusal('nonpositive Gaussian covariance')
    d=exact(mark)-exact(mean)
    return mp.exp(-d*d/(2*var))/mp.sqrt(2*mp.pi*var)


def independent_epoch_likelihood(model,world,epoch,profile):
    """Selected Poisson--Gaussian mark Janossy with common nuisance ONCE."""
    model.validate_world(world)
    g=model.group;base=g.base;rates=model.observation.sensors
    r=exact(profile.shared_state_probability)
    mixture=[(0,1-r),(-1,r/2),(1,r/2)]
    pieces=[]; statuses=[]; sources=[]
    for sign,pmass in mixture:
        joint=mp.one; sign_sensors={}
        for op in epoch.epoch.opportunities:
            mode=epoch.status(op.sensor_id)
            pr=profile.sensors[op.sensor_id];src=rates[op.sensor_id]
            statuses.append(mode)
            if mode=='UNAVAILABLE':
                sign_sensors[op.sensor_id]=mp.one
                continue
            gain=1+exact(sign)*exact(pr.relative_count_gain)
            cl=exact(src['clutter_rate'])*gain
            target=[]
            for i,site,w in world[0][2]:
                z=site*model.observation.E+dict(world[1])[i]
                response=mp.fsum(exact(a)*exact(x) for a,x in zip(base.field_values[world[0][0]],w))
                lam=exact(src['rates'][z])*mp.exp(exact(model.field_return_gain)*response)*gain
                target.append((z,lam))
            total=cl+mp.fsum(l for z,l in target)
            void=mp.exp(-total)
            if mode=='SCHEDULED_MISSING':
                factor=(1-exact(pr.report_nonempty))*(1-void)+(1-exact(pr.report_empty))*void
            elif mode=='ACTIVE':
                markn=len(op.marks);report=pr.report_empty if markn==0 else pr.report_nonempty
                factor=exact(report)*void
                for mark in op.marks:
                    if len(mark)!=1:raise Refusal('scalar source mark only')
                    bias=exact(sign)*exact(pr.mark_bias[0])
                    # Source nuisance shifts both clutter/target mean per physical epoch.
                    intensity=cl*_gauss1(mark[0],exact(src['clutter_mean'][0])+bias,src['clutter_covariance'][0][0])
                    for z,lam in target:
                        intensity+=lam*_gauss1(mark[0],exact(src['means'][z][0])+bias,src['covariances'][z][0][0])
                    factor*=intensity
            else: raise Refusal('unknown selected source status')
            joint*=factor
            sign_sensors[op.sensor_id]=factor
        pieces.append(pmass*joint)
        sources.append((sign,mp.nstr(joint,70),{k:mp.nstr(v,70) for k,v in sorted(sign_sensors.items())}))
    val=mp.fsum(pieces)
    if not val>=0 or not mp.isfinite(val):raise Refusal('invalid independent source observation')
    return val,{'per_sign_joint':[{'sign':z,'likelihood_given_sign':v,'sensor_likelihoods':sen} for z,v,sen in sources],
                'source_statuses':tuple(epoch.status(op.sensor_id) for op in epoch.epoch.opportunities)}


def independent_path(model,epochs,profile,old,next0,next1,event0,event1):
    if old is not None:raise Refusal('only two-epoch frozen law')
    t0,d0=independent_transition(model,None,next0,event0)
    y0,o0=independent_epoch_likelihood(model,next0,epochs[0],profile)
    t1,d1=independent_transition(model,next0,next1,event1)
    y1,o1=independent_epoch_likelihood(model,next1,epochs[1],profile)
    return t0*y0*t1*y1,{'epoch0':d0,'epoch1':d1,'selected0':o0,'selected1':o1,
            'source_factors':{k:mp.nstr(v,65) for k,v in [('T0',t0),('Y0',y0),('T1',t1),('Y1',y1)]}}
