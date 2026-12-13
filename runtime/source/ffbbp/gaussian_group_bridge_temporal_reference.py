"""Independent two-epoch E3/G reference: full finite histories and Beta quadrature.

Scope deliberately limited to ONE ever-born ordinal, two physical epochs,
max two categorical sites and two latent extents. Prior/Markov population,
field, location, extent and W densities are reconstructed explicitly rather
than calling E3/G bridge transition_density, the B016 population_kernel,
or the particle sampler. Sensor likelihood independently enumerates per-mark
clutter/target origins using SciPy multivariate Gaussian densities.

This is a deterministic convergent quadrature *reference*, NOT interval or
rigorously certified numeric integration; two-entity interaction histories
are NOT established here (the one-epoch two-entity reference is separate).
"""
from __future__ import annotations
from math import exp, fsum, log, isfinite
from .common import Refusal, BudgetExceeded, NumericInconclusive
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch
from .gaussian_group_bridge_reference import (
    independent_beta_nodes, _prepared_gaussian_terms, independent_origin_likelihood)


def two_epoch_one_ordinal_reference(model: GaussianGroupBridgeModel, epochs, *, order=5,
                                     max_terms=4_000_000):
    if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('E3/G model required')
    b=model.group.base
    if b.max_live!=1 or b.max_ever_born!=1:raise Refusal('two-epoch reference permits one birth ordinal')
    if not isinstance(epochs,(tuple,list)) or len(epochs)!=2 or any(not isinstance(ep,GaussianPhysicalEpoch) for ep in epochs):
        raise Refusal('temporal reference requires exactly two physical epochs')
    if type(order) is not int or not 2<=order<=12:raise Refusal('Gauss-Jacobi order outside 2..12')
    if type(max_terms) is not int or not 1<=max_terms<=30_000_000:raise Refusal('reference term budget')
    for t,ep in enumerate(epochs):
        if ep.epoch!=t or (t and ep.time_start<epochs[t-1].time_end) or {o.sensor_id for o in ep.opportunities}!=set(model.observation.sensors):
            raise Refusal('reference opportunity clock/coverage')
        for op in ep.opportunities:
            if op.status not in ('ACTIVE','UNAVAILABLE') or not(ep.time_start<=op.clock_lower<=op.event_time<=op.clock_upper<ep.time_end):
                raise Refusal('unsupported clock/status')
            if any(len(y)!=model.observation.M for y in op.marks) or len(op.marks)>5:
                raise Refusal('reference mark dimension/budget')
    if len({op.event_id for ep in epochs for op in ep.opportunities}) != sum(len(ep.opportunities) for ep in epochs):
        raise Refusal('reused physical observation event')
    if len({op.raw_origin_sha256 or op.source_sha256 for ep in epochs for op in ep.opportunities}) != sum(len(ep.opportunities) for ep in epochs):
        raise Refusal('duplicate raw source origin')
    prep=tuple(_prepared_gaussian_terms(model,ep) for ep in epochs)
    field=b.field_values
    priors=tuple(independent_beta_nodes(a,c,order) for a,c in model.group.beta_initial)
    weights=[((x,y),p*q) for x,p in priors[0] for y,q in priors[1]]
    # Exactly capped {0,1} initial birth count: Pois(0),Pois(1) renormalized.
    # No unbounded Poisson or ancestor approximation is inserted.
    lam=b.birth_rate
    p_birth=lam/(1+lam)
    p_none=1/(1+lam)
    mass=0.;p0=0.;p1=0.;p_surv=0.
    field0=[0.]*len(field);field1=[0.]*len(field)
    ext1=[0.]*model.observation.E;w1=[0.,0.]
    work=0
    ll_empty=[independent_origin_likelihood(model,epochs[t],0,prepared=prep[t]) for t in (0,1)]
    if any(not isfinite(v) for v in ll_empty):raise NumericInconclusive('invalid empty-world likelihood')
    # Cache only observation integrands: transition kernel always independently recomputed.
    observation={}
    def observation_value(t,f,s,e,w):
        key=(t,f,s,e,w)
        if key not in observation:
            observation[key]=independent_origin_likelihood(model,epochs[t],f,s,e,w,prepared=prep[t])
        return observation[key]
    def score(v,f0,f1,at0=False,at1=False,survive=False,e1=None,w=None):
        nonlocal work,mass,p0,p1,p_surv
        work+=1
        if work>max_terms:raise BudgetExceeded('temporal independent quadrature term budget')
        if not isfinite(v) or v<0:raise NumericInconclusive('reference nonfinite signed mass')
        mass+=v;field0[f0]+=v;field1[f1]+=v
        if at0:p0+=v
        if at1:
            p1+=v
            ext1[e1]+=v
            w1[0]+=v*w[0];w1[1]+=v*w[1]
        if survive:p_surv+=v
    def location_probs(f,w,row):
        r=sum(a*x for a,x in zip(field[f],w))
        raw=[row[s]*exp(b.field_motion_gain*r*(2*s/max(1,b.site_count-1)-1)) for s in range(b.site_count)]
        z=fsum(raw)
        if not z>0:raise NumericInconclusive('conditional spatial normalizer')
        return tuple(v/z for v in raw)
    # f0 and f1 are *jointly* summed: the first likelihood must not be treated
    # as independent of later observations when smoothing the first field.
    for f0,prob_f0 in enumerate(b.field_initial):
        if not prob_f0:continue
        for f1,prob_f1 in enumerate(b.field_transition[f0]):
            common=prob_f0*prob_f1
            if not common:continue
            # No t0 entity. A new first birth may happen at t1 (ordinal 0),
            # but two separate unborn physical objects cannot share that ID.
            score(common*p_none*p_none*ll_empty[0]*ll_empty[1],f0,f1)
            for w,q in weights:
                for s,ps in enumerate(location_probs(f1,w,b.birth_site)):
                    for e,pe in enumerate(model.extent_initial_by_site[s]):
                        if not pe:continue
                        qv=common*p_none*p_birth*q*ps*pe*ll_empty[0]*observation_value(1,f1,s,e,w)
                        score(qv,f0,f1,at1=True,e1=e,w=w)
            # t0 entity: alive once, either dead at t1 or *same ordinal*
            # survives with W~Beta(a+k W0,b+k(1-W0)); old-site survival
            # probability is the uncoupled k=0 capped-population row.
            for old_w,old_q in weights:
                for old_s,old_ps in enumerate(location_probs(f0,old_w,b.birth_site)):
                    for old_e,old_pe in enumerate(model.extent_initial_by_site[old_s]):
                        if not old_pe:continue
                        old=common*p_birth*old_q*old_ps*old_pe*observation_value(0,f0,old_s,old_e,old_w)
                        survive_prob=b.survival_by_site[old_s]
                        score(old*(1-survive_prob)*ll_empty[1],f0,f1,at0=True)
                        # This conditional quadrature is independently built
                        # from SciPy roots_jacobi for each previous weight.
                        params=[(model.group.beta_initial[j][0]+model.group.persistence[j]*old_w[j],
                                 model.group.beta_initial[j][1]+model.group.persistence[j]*(1-old_w[j])) for j in (0,1)]
                        nodes0=independent_beta_nodes(*params[0],order)
                        nodes1=independent_beta_nodes(*params[1],order)
                        for w0,q0 in nodes0:
                            for w1v,q1 in nodes1:
                                new_w=(w0,w1v)
                                for new_s,new_ps in enumerate(location_probs(f1,new_w,b.motion_transition[old_s])):
                                    for new_e,new_pe in enumerate(model.extent_transition_by_site[new_s][old_e]):
                                        if not new_pe:continue
                                        score(old*survive_prob*q0*q1*new_ps*new_pe*
                                              observation_value(1,f1,new_s,new_e,new_w),
                                              f0,f1,at0=True,at1=True,survive=True,e1=new_e,w=new_w)
    if not mass>0:raise NumericInconclusive('no represented evidence in temporal reference')
    return {
       'method':'INDEPENDENT_TWO_EPOCH_COMPLETE_PHYSICAL_HISTORIES_BETA_MARKOV_GAUSS_JACOBI',
       'scope':'TWO_EPOCH_MAX_ONE_BIRTH_ORDINAL_CONTINUOUS_TWO_FIELD_W_LATENT_EXTENT',
       'certified_interval':False,'quadrature_order':order,'evaluated_terms':work,
       'log_evidence':log(mass),
       'p_present_epoch0':p0/mass,'p_present_epoch1':p1/mass,
       'p_survived_epoch0_to_epoch1':p_surv/mass,
       'field_epoch0':{str(i):x/mass for i,x in enumerate(field0)},
       'field_epoch1':{str(i):x/mass for i,x in enumerate(field1)},
       'extent_epoch1_given_present':{str(i):(x/p1 if p1 else None) for i,x in enumerate(ext1)},
       'w_epoch1_mean_given_present':[x/p1 for x in w1] if p1 else None,
       'requires_source_origin_truth':False,
       'limitations':['quadrature is not interval certified','one ordinal only','does not independently certify multiagent interacting transition']}
