"""Independent tiny-world quadrature reference for G/E3 Gaussian return bridge.

One physical epoch; at most one birth ordinal; categorical field, site,
latent extent EXACTLY enumerated. Two continuous Beta influence coordinates
integrated numerically by Gauss-Jacobi.  Likelihood independently derived as
an enumeration of per-return clutter/target origins and Gaussian normal PDF.
The B017 transition sampler and the bridge's E3 likelihood implementation
are NOT called. Higher-order convergence is not a certified interval.
"""
from __future__ import annotations
import math
from scipy.special import roots_jacobi
from scipy.stats import multivariate_normal
from .common import Refusal,BudgetExceeded,NumericInconclusive
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch


def independent_beta_nodes(alpha,beta,order):
    nodes,quadrature=roots_jacobi(order,beta-1,alpha-1)
    return tuple(((float(x)+1)/2,float(q)/math.fsum(float(v) for v in quadrature))
                 for x,q in zip(nodes,quadrature))


def independent_normal_density(y,mu,cov):
    return float(multivariate_normal.pdf(y,mean=mu,cov=cov,allow_singular=False))


def _prepared_gaussian_terms(model,epoch):
    """Independent SciPy Gaussian mark terms, frozen per epoch."""
    output={}
    for op in epoch.opportunities:
        if op.status!='ACTIVE':continue
        c=model.observation.sensors[op.sensor_id]
        output[op.sensor_id]=tuple((
            independent_normal_density(y,c['clutter_mean'],c['clutter_covariance']),
            tuple(independent_normal_density(y,c['means'][z],c['covariances'][z])
                 for z in range(model.observation.L))) for y in op.marks)
    return output


def independent_origin_likelihood(model,epoch,field,site=None,extent=None,weights=None,prepared=None):
    """One target or none, all marks assigned target OR clutter one at a time."""
    ans=1.
    for op in epoch.opportunities:
        if op.status=='UNKNOWN':raise Refusal('UNKNOWN cannot enter independent reference')
        if op.status=='UNAVAILABLE':continue
        c=model.observation.sensors[op.sensor_id]
        rate=0.
        if site is not None:
            z=site*model.observation.E+extent
            response=sum(model.group.base.field_values[field][j]*weights[j] for j in range(2))
            rate=float(c['rates'][z])*math.exp(model.field_return_gain*response)
        gamma=float(c['clutter_rate'])
        if len(op.marks)>8:raise BudgetExceeded('independent mark origin budget')
        # For a Poisson point process on an unordered set, no extra factorial
        # appears relative to sorted-simplex Lebesgue measure.
        origin_total=0.
        cached=prepared[op.sensor_id] if prepared is not None else None
        for mask in range(1<<len(op.marks)):
            term=1.
            for k,y in enumerate(op.marks):
                if mask & (1<<k):
                    if site is None:term=0.;break
                    term*=rate*(cached[k][1][z] if cached is not None else independent_normal_density(y,c['means'][z],c['covariances'][z]))
                else:
                    term*=gamma*(cached[k][0] if cached is not None else independent_normal_density(y,c['clutter_mean'],c['clutter_covariance']))
            origin_total+=term
        ans*=math.exp(-gamma-rate)*origin_total
    return ans


def one_epoch_quadrature(model:GaussianGroupBridgeModel,epochs,*,order=12,max_terms=250000):
    if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('bridge reference model')
    b=model.group.base
    if b.max_live!=1 or b.max_ever_born!=1:raise Refusal('reference requires 1 max ever-born entity')
    if not isinstance(epochs,(tuple,list)) or len(epochs)!=1 or not isinstance(epochs[0],GaussianPhysicalEpoch):
        raise Refusal('reference has exactly one physical epoch')
    if type(order) is not int or not 2<=order<=32:raise Refusal('quadrature order 2..32')
    if type(max_terms) is not int or not 1<=max_terms<=30000000:raise Refusal('quadrature budget')
    ep=epochs[0]
    if ep.epoch!=0 or {op.sensor_id for op in ep.opportunities}!=set(model.observation.sensors):
        raise Refusal('reference opportunity mismatch')
    for op in ep.opportunities:
        if op.status=='UNKNOWN' or not(ep.time_start<=op.clock_lower<=op.event_time<=op.clock_upper<ep.time_end):
            raise Refusal('reference source availability/time unsupported')
        if len(op.marks)>8:raise BudgetExceeded('reference origin cap')
    prepared=_prepared_gaussian_terms(model,ep)
    a0,b0=model.group.beta_initial[0];a1,b1=model.group.beta_initial[1]
    nodes0=independent_beta_nodes(a0,b0,order)
    nodes1=independent_beta_nodes(a1,b1,order)
    lam=b.birth_rate
    p0=1/(1+lam);p1=lam/(1+lam)
    mass=0.;presence=0.;w_mass=[0.,0.];fields=[0.]*len(b.field_values)
    extent=[0.]*model.observation.E
    terms=0
    def add(p,f,w=None,z=None):
        nonlocal mass,presence,terms
        terms+=1
        if terms>max_terms:raise BudgetExceeded('independent quadrature work')
        if not math.isfinite(p) or p<0:raise NumericInconclusive('invalid independent integration term')
        mass+=p;fields[f]+=p
        if w is not None:
            presence+=p
            for j in (0,1):w_mass[j]+=p*w[j]
            extent[z]+=p
    for f,pf in enumerate(b.field_initial):
        if pf==0:continue
        add(pf*p0*independent_origin_likelihood(model,ep,f,prepared=prepared),f)
        for v0,q0 in nodes0:
            for v1,q1 in nodes1:
                w=(v0,v1)
                r=b.field_values[f][0]*v0+b.field_values[f][1]*v1
                position=[b.birth_site[s]*math.exp(b.field_motion_gain*r*(2*s/max(1,b.site_count-1)-1))
                          for s in range(b.site_count)]
                total=math.fsum(position)
                if not total>0:raise NumericInconclusive('independent spatial Gibbs normalizer')
                for site,ps in enumerate(position):
                    for z,pz in enumerate(model.extent_initial_by_site[site]):
                        if pz==0:continue
                        score=pf*p1*q0*q1*(ps/total)*pz*independent_origin_likelihood(model,ep,f,site,z,w,prepared=prepared)
                        add(score,f,w,z)
    if not mass>0:raise NumericInconclusive('independent quadrature evidence zero')
    return {'method':'INDEPENDENT_GAUSS_JACOBI_PLUS_EXPLICIT_MARK_ORIGINS',
            'scope':'ONE_EPOCH_ONE_POTENTIAL_BIRTH_SITE_EXTENT_TWO_CONTINUOUS_WEIGHTS',
            'quadrature_order':order,'evaluated_terms':terms,
            'certified_interval':False,'log_evidence':math.log(mass),
            'cardinality_posterior':{'0':1-presence/mass,'1':presence/mass},
            'field_posterior':{str(i):v/mass for i,v in enumerate(fields)},
            'extent_given_present':{str(i):(v/presence if presence else None) for i,v in enumerate(extent)},
            'weight_means_given_present':([v/presence for v in w_mass] if presence else None)}


def _independent_multi_origins(model,epoch,field,members,prepared):
    """Standalone exhaustive colored-Poisson origin law for up to two entities.

    members holds (site,extent,(w0,w1)); the fresh E3 sensor/mark records
    are integrated by enumerating the clutter plus EVERY living entity for
    every return. No call into the SMC or the primary likelihood.
    """
    total=1.
    if len(members)>2:raise Refusal('two-target origins only')
    for op in epoch.opportunities:
        if op.status=='UNAVAILABLE':continue
        if op.status!='ACTIVE':raise Refusal('independent reference requires ACTIVE or UNAVAILABLE')
        c=model.observation.sensors[op.sensor_id]
        rates=[];zs=[]
        for site,z,w in members:
            k=site*model.observation.E+z
            field_dot=sum(a*b for a,b in zip(model.group.base.field_values[field],w))
            rates.append(float(c['rates'][k])*math.exp(model.field_return_gain*field_dot))
            zs.append(k)
        void=float(c['clutter_rate'])+math.fsum(rates)
        origin_sum=0.
        marks=prepared[op.sensor_id]
        if len(marks)>4:raise BudgetExceeded('two-entity numerical origin reference max 4 marks per source')
        for origins in __import__('itertools').product(range(len(members)+1),repeat=len(marks)):
            likelihood=1.
            for (clutter,targets),origin in zip(marks,origins):
                if origin==0:likelihood*=float(c['clutter_rate'])*clutter
                else:likelihood*=rates[origin-1]*targets[zs[origin-1]]
            origin_sum+=likelihood
        total*=math.exp(-void)*origin_sum
    return total


def two_entity_one_epoch_quadrature(model:GaussianGroupBridgeModel,epochs,*,order=5,max_terms=1000000):
    """Independent population/group/site/extent/origin sum with continuous W quadrature.

    B016's *initial* capped Poisson-Gibbs law is derived directly here for
    K=0,1,2; the group events start from singleton births, and any MERGE at
    the first epoch has known mass. Exact finite groups and spatial Gibbs
    normalizers; numerical Gauss-Jacobi on four W coordinates (two agents).
    Not a general multi-epoch/multicardinality exact solver or MPFR bound.
    """
    if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('bridge numerical reference model')
    b=model.group.base
    if b.max_live!=2 or b.max_ever_born!=2 or b.max_births_per_epoch<2:
        raise Refusal('2-entity reference requires exactly two total birth slots')
    if not isinstance(epochs,(list,tuple)) or len(epochs)!=1:raise Refusal('2-entity reference one epoch')
    ep=epochs[0]
    if not isinstance(ep,GaussianPhysicalEpoch) or ep.epoch!=0 or {o.sensor_id for o in ep.opportunities}!=set(model.observation.sensors):
        raise Refusal('invalid 2-entity reference opportunity')
    if type(order) is not int or not 2<=order<=12:raise Refusal('2-entity quadrature order 2..12')
    if type(max_terms) is not int or max_terms<1:raise Refusal('2-entity quadrature work budget')
    prepared=_prepared_gaussian_terms(model,ep)
    beta0=independent_beta_nodes(*model.group.beta_initial[0],order)
    beta1=independent_beta_nodes(*model.group.beta_initial[1],order)
    weights=[((v0,v1),p0*p1) for (v0,p0) in beta0 for (v1,p1) in beta1]
    lam=b.birth_rate
    def poisson_raw(k):return lam**k/math.factorial(k)  # exp(-lambda) cancels in truncated conditional law
    raw=[poisson_raw(k)*math.exp(b.population_coupling*(k*(k-1)//2)) for k in (0,1,2)]
    pop=[v/math.fsum(raw) for v in raw]
    c=b.group_event_weights
    group_types=(('STAY',c[0]+c[1],False),('MERGE',c[2],True))
    ztotal=0.;card=[0.,0.,0.];field=[0.]*len(b.field_values)
    w_mass=[0.,0.];present=0.;extent0=[0.]*model.observation.E
    both=0.;comerged=0.;work=0
    def add(v,f,k,w0=None,z0=None,cogroup=False):
        nonlocal ztotal,present,both,comerged,work
        work+=1
        if work>max_terms:raise BudgetExceeded('2-entity independent quadrature budget')
        if not math.isfinite(v) or v<0:raise NumericInconclusive('2-entity quadrature invalid mass')
        ztotal+=v;card[k]+=v;field[f]+=v
        if k>=1:
            present+=v
            for j in (0,1):w_mass[j]+=v*w0[j]
            extent0[z0]+=v
        if k==2:
            both+=v
            if cogroup:comerged+=v
    for f,pf in enumerate(b.field_initial):
        if pf==0:continue
        add(pf*pop[0]*_independent_multi_origins(model,ep,f,(),prepared),f,0)
        for w0,pw0 in weights:
            dot0=sum(a*x for a,x in zip(b.field_values[f],w0))
            single=[b.birth_site[s]*math.exp(b.field_motion_gain*dot0*(2*s/max(1,b.site_count-1)-1))
                    for s in range(b.site_count)]
            singletotal=math.fsum(single)
            for site,p_site in enumerate(single):
                for z,p_ext in enumerate(model.extent_initial_by_site[site]):
                    prob=pf*pop[1]*pw0*p_site/singletotal*p_ext
                    add(prob*_independent_multi_origins(model,ep,f,((site,z,w0),),prepared),
                        f,1,w0,z)
            if pop[2]<=0:continue
            for w1,pw1 in weights:
                dot1=sum(a*x for a,x in zip(b.field_values[f],w1))
                for event,pgroup,cogroup in group_types:
                    if pgroup<=0:continue
                    coupling=b.group_motion_coupling if cogroup else b.nongroup_motion_coupling
                    combos=[];normalizer=0.
                    for s0 in range(b.site_count):
                        for s1 in range(b.site_count):
                            v=b.birth_site[s0]*b.birth_site[s1]*math.exp(
                                  b.field_motion_gain*(dot0*(2*s0/max(1,b.site_count-1)-1)+
                                                       dot1*(2*s1/max(1,b.site_count-1)-1))+
                                  (coupling if s0==s1 else 0.))
                            combos.append((s0,s1,v));normalizer+=v
                    if not normalizer>0:raise NumericInconclusive('invalid 2-entity Gibbs normalization')
                    for s0,s1,v in combos:
                        for z0,e0 in enumerate(model.extent_initial_by_site[s0]):
                            for z1,e1 in enumerate(model.extent_initial_by_site[s1]):
                                p=pf*pop[2]*pw0*pw1*pgroup*v/normalizer*e0*e1
                                if p==0:continue
                                likelihood=_independent_multi_origins(model,ep,f,((s0,z0,w0),(s1,z1,w1)),prepared)
                                add(p*likelihood,f,2,w0,z0,cogroup)
    if not ztotal>0:raise NumericInconclusive('2-entity quadrature zero evidence')
    return {'method':'INDEPENDENT_TWO_ENTITY_GIBBS_GROUP_POISSON_GAUSSIAN_QUADRATURE',
            'scope':'ONE_EPOCH_MAX_TWO_BIRTHS_TWO_CONTINUOUS_WEIGHTS_PER_ENTITY',
            'quadrature_order':order,'certified_interval':False,'evaluated_terms':work,
            'log_evidence':math.log(ztotal),
            'cardinality_posterior':{str(k):v/ztotal for k,v in enumerate(card)},
            'field_posterior':{str(i):v/ztotal for i,v in enumerate(field)},
            'p_both_exist':both/ztotal,
            'p_both_exist_and_cogroup':comerged/ztotal,
            'p_cogroup_given_both':(comerged/both if both else None),
            'weight0_means_given_present':([v/present for v in w_mass] if present else None),
            'extent0_given_present':{str(i):(v/present if present else None) for i,v in enumerate(extent0)}}
