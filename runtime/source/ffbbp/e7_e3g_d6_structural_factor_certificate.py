"""D6: a-posteriori rational enclosures for B016 discrete kernels and an empty-path Janossy.

The certificate rederives population probabilities without the source log/softmax,
using exact binary-rational model coefficients and proved rational exp intervals.
The source emitted binary64 outputs are evaluated as exact binary rationals and
compared to the enclosure. All q=2 T1-reachable structural parents are covered.
Group-event probabilities are independently constructed for <=2 live identifiers.
The T2 empty-population witness is enclosed through the original selected,
correlated Gaussian/Poisson count model. This is NOT the entire 1,153,156-arc
T2 posterior numeric error or a true continuous-W posterior certificate.
"""
from __future__ import annotations
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from math import factorial, fsum, isfinite

from .common import Refusal, NumericInconclusive, digest
from .continuous_influence import _base_stub
from .e7_e3g_d_gaussian_interval import _rat, _exp_real_bounds, gaussian_density, val, mul, add
from .e7_e3g_d4_two_epoch_reference import _admit
from .e7_e3g_population_quadrature import transition_row
from .e7_e3g_selected_gaussian import selected_epoch_likelihood

SCHEMA='FFBBP_E7_E3G_D6_DISCRETE_SOURCE_ARITHMETIC_AUDIT_V1'
CERTIFIED_A_POSTERIORI_TOLERANCE=F(1,10**12)


def _choose_two(n:int):
    return n*(n-1)//2


def _shape(old):
    """Structural projection; field, W, extents irrelevant to population and group."""
    if old is None:return None
    core=old[0]
    return (core[1],tuple((i,site) for i,site,_ in core[2]),core[3])


def _population_reference(base, old):
    """Independent source-formula Gibbs/Poisson row: common exp(-birth rate) cancels."""
    if old is not None:base.validate_world(old)
    live=() if old is None else old[2]
    groups=() if old is None else old[3]
    next_id=0 if old is None else old[1]
    raw={}
    for mask in product((0,1),repeat=len(live)):
        keep=tuple(r[0] for r,m in zip(live,mask) if m)
        bern=F(1)
        for r,m in zip(live,mask):
            surv=_rat(base.survival_by_site[r[1]])
            bern*=surv if m else (1-surv)
        if not bern:continue
        births_max=min(base.max_births_per_epoch,base.max_live-len(keep),base.max_ever_born-next_id)
        for births in range(births_max+1):
            prior=bern*_rat(base.birth_rate)**births/F(factorial(births))
            surviving_pairs=sum(_choose_two(sum(i in keep for i in group)) for group in groups)
            potential=_rat(base.population_coupling)*(_choose_two(len(keep)+births)+surviving_pairs)
            elo,ehi=_exp_real_bounds(potential)
            raw[(keep,births)]=(prior*elo,prior*ehi)
    if not raw:raise Refusal('D6 structural row without legal positive support')
    zl=sum((a for a,b in raw.values()),F(0));zh=sum((b for a,b in raw.values()),F(0))
    if not 0<zl<=zh:raise Refusal('D6 invalid rational population normalizer')
    # Each component's fraction in a positive total normalizer.
    return {k:(v[0]/zh,v[1]/zl) for k,v in raw.items()}


def _group_reference(base,old,ids):
    """Independently enumerate the <=2-entity group STAY/SPLIT/MERGE law."""
    if tuple(sorted(ids))!=tuple(ids) or len(ids)>2 or len(set(ids))!=len(ids):
        raise Refusal('D6 distinct sorted <=2 live birth ordinals required')
    prev=() if old is None else old[3]
    blocks=[tuple(i for i in block if i in ids) for block in prev]
    blocks=[b for b in blocks if b]
    covered={i for block in blocks for i in block}
    blocks.extend((i,) for i in ids if i not in covered)
    base_part=tuple(sorted(blocks))
    a,b,c=(_rat(v) for v in base.group_event_weights)
    norm=a+b+c
    if norm<=0:raise Refusal('D6 invalid group-event normalizer')
    if len(ids)<2:
        return {('STAY',base_part):F(1)}
    linked=len(base_part)==1
    if linked:
        split=((ids[0],),(ids[1],))
        return {('STAY',base_part):(a+c)/norm,('SPLIT',split):b/norm}
    merged=(ids,)
    return {('STAY',base_part):(a+b)/norm,('MERGE',merged):c/norm}


def _max_probability_error(source,interval):
    x=F.from_float(float(source));l,h=interval
    if not (F(0)<=l<=h<=F(1)+F(1,10**30)):
        raise Refusal('D6 invalid source probability enclosure')
    if not 0<=x<=1 or not isfinite(float(source)):
        raise Refusal('D6 source emitted non-probability')
    delta=max(abs(x-l),abs(x-h))
    if delta>CERTIFIED_A_POSTERIORI_TOLERANCE:
        raise Refusal('D6 emitted source probability exceeds maximum admitted error envelope')
    return delta



def _spatial_reference(base,old,ids,groups,field,weights):
    """Independent finite Gibbs numerator: base motion probability * exp(tilt).

    Defined at the exact binary rational W values passed to the source, not
    at the ideal real inverse-Beta quantiles. Factorized expression eliminates
    log/exp cancellation in the source softmax and permits rigorous bounds.
    """
    if len(ids)>2 or len(ids)!=len(weights):
        raise Refusal('D6 spatial max two entities')
    prev={} if old is None else {i:site for i,site,_ in old[2]}
    raw={}
    for sites in product(range(base.site_count),repeat=len(ids)):
        bp=F(1);tilt=F(0)
        for i,s,w in zip(ids,sites,weights):
            motion=_rat(base.motion_transition[prev[i]][s] if i in prev else base.birth_site[s])
            bp*=motion
            response=sum((_rat(x)*_rat(y) for x,y in zip(base.field_values[field],w)),F(0))
            signed_site=F(2*s,max(1,base.site_count-1))-1
            tilt+=_rat(base.field_motion_gain)*response*signed_site
        if bp==0:continue
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if sites[j]==sites[k]:
                    linked=any(ids[j] in block and ids[k] in block for block in groups)
                    tilt+=_rat(base.group_motion_coupling if linked else base.nongroup_motion_coupling)
        elo,ehi=_exp_real_bounds(tilt)
        raw[sites]=(bp*elo,bp*ehi)
    if not raw:raise Refusal('D6 no spatial support')
    zlo=sum((x[0] for x in raw.values()),F(0))
    zhi=sum((x[1] for x in raw.values()),F(0))
    if zlo<=0:raise Refusal('D6 spatial partition function has no positive lower')
    return {k:(a/zhi,b/zlo) for k,(a,b) in raw.items()}


def initial_spatial_grid_audit(model,first):
    """All distinct *initial* q2 spatial conditionals, not T2 survivor rows."""
    keys={}
    for new,p in first:
        core=new[0]
        # Ids are original initial birth ordinals; grouped state is canonical.
        ids=tuple(x[0] for x in core[2]);ws=tuple(x[2] for x in core[2])
        ident=(core[0],ids,core[3],ws)
        keys.setdefault(ident,(ids,core[3],core[0],ws))
    mx=F(0);row_l1=F(0);mass_dev=F(0);entries=0
    for ids,groups,field,ws in keys.values():
        source={sites:p for sites,p in model.group.spatial_kernel(None,ids,groups,field,ws)}
        reference=_spatial_reference(model.group.base,None,ids,groups,field,ws)
        if set(source)!=set(reference):raise Refusal('D6 initial spatial support mismatch')
        dev=abs(sum((F.from_float(v) for v in source.values()),F(0))-1)
        mass_dev=max(mass_dev,dev)
        l1=F(0)
        for sites,prob in source.items():
            delta=_max_probability_error(prob,reference[sites])
            mx=max(mx,delta);l1+=delta
        row_l1=max(row_l1,l1);entries+=len(source)
    return {'conditional_rows':len(keys),'site_probabilities':entries,
            'maximum_scalar_abs_error_exact':str(mx),
            'maximum_scalar_abs_error_display':float(mx),
            'maximum_row_L1_error_exact':str(row_l1),
            'maximum_row_L1_error_display':float(row_l1),
            'maximum_row_mass_discrepancy_exact':str(mass_dev)}


def enumerate_reachable_structural_audit(model,profile,epochs,q=2,*,max_parents=2000):
    """Cover all distinct structural kernels reachable from q2 initial-world support.

    Does not compute T2 spatial/Gaussian transition arcs. This is a coverage
    claim over *structural parent states*, not all per-arc conditional kernels.
    """
    _admit(model,profile,epochs,q)
    if q!=2 or type(max_parents)!=int or max_parents>2000 or max_parents<10:
        raise Refusal('D6 frozen q2 structural scope only')
    first=transition_row(model,None,q)
    if not first or len(first)>max_parents:raise Refusal('D6 q2 root world-budget refusal')
    reps={None:None}
    for world,_ in first:reps.setdefault(_shape(world),world)
    max_pop_error=F(0);max_group_error=F(0)
    max_pop_l1=F(0);max_group_l1=F(0)
    max_row_mass_dev=F(0)
    group_cases=pop_cases=0
    total_modelled_group_support=0
    pop_by_parent={}
    for key,world in sorted(reps.items(),key=lambda a:repr(a[0])):
        stub=_base_stub(model.group,None if world is None else world[0])
        pop_s=model.group.base.population_kernel(stub)
        pop_i=_population_reference(model.group.base,stub)
        src_pop={(keep,births):p for keep,births,p in pop_s}
        if set(src_pop)!=set(pop_i):raise Refusal('D6 population support disagreement')
        max_row_mass_dev=max(max_row_mass_dev,abs(sum((F.from_float(p) for p in src_pop.values()),F(0))-1))
        l1=F(0)
        for key2,p in src_pop.items():
            err=_max_probability_error(p,pop_i[key2]);l1+=err
            max_pop_error=max(max_pop_error,err)
        max_pop_l1=max(max_pop_l1,l1);pop_cases+=1
        pop_by_parent[str(key)]=len(pop_s)
        for survivors,births,_ in pop_s:
            new_ids=tuple(sorted(survivors+tuple(range(0 if world is None else world[0][1],
                                                            (0 if world is None else world[0][1])+births))))
            grp_s={(event,parts):p for event,parts,p in model.group.base.group_kernel(stub,new_ids)}
            grp_i=_group_reference(model.group.base,stub,new_ids)
            if set(grp_s)!=set(grp_i):raise Refusal('D6 group-event support disagreement')
            max_row_mass_dev=max(max_row_mass_dev,abs(sum((F.from_float(p) for p in grp_s.values()),F(0))-1))
            gl1=F(0)
            for event,p in grp_s.items():
                target=grp_i[event]
                err=abs(F.from_float(p)-target)
                if err>CERTIFIED_A_POSTERIORI_TOLERANCE:
                    raise Refusal('D6 source group event differs beyond certificate cap')
                gl1+=err;max_group_error=max(max_group_error,err)
            max_group_l1=max(max_group_l1,gl1)
            group_cases+=1;total_modelled_group_support+=len(grp_s)
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_ARC_ERROR_UNCERTIFIED',
        'source_model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'q':q,'T2_epoch_count':len(epochs),'first_epoch_world_count':len(first),
        'distinct_structural_parents_including_initial':len(reps),
        'source_population_rows_certified':pop_cases,
        'source_group_event_rows_certified':group_cases,
        'source_group_event_branches_checked':total_modelled_group_support,
        'max_population_single_probability_abs_error_upper_exact':str(max_pop_error),
        'max_population_single_probability_abs_error_upper_display':float(max_pop_error),
        'max_population_row_L1_upper_exact':str(max_pop_l1),
        'max_population_row_L1_upper_display':float(max_pop_l1),
        'max_group_single_probability_abs_error_upper_exact':str(max_group_error),
        'max_group_single_probability_abs_error_upper_display':float(max_group_error),
        'max_group_row_L1_upper_exact':str(max_group_l1),
        'max_group_row_L1_upper_display':float(max_group_l1),
        'max_source_row_mass_deviation_from_exact_one':str(max_row_mass_dev),
        'first_epoch_source_spatial_grid_certificate':initial_spatial_grid_audit(model,first),
        'certified_conditional_on_source_interpreted_as_exact_binary_rational_inputs':True,
        'full_source_spatial_kernel_and_mark_density_arcs_enclosed':False,
        'all_q2_two_epoch_transition_arcs_reexecuted':False,
        'continuous_W_integration_or_posterior_error_bound':False}


def _empty_sensor_interval(model,epoch,op,pr,sign):
    """Selected source law with no target: exact count/missingness and Gaussian clutter."""
    status=epoch.status(op.sensor_id)
    if status=='UNAVAILABLE':return val(F(1))
    cat=model.observation.sensors[op.sensor_id]
    rate=(F(1)+sign*_rat(pr.relative_count_gain))*_rat(cat['clutter_rate'])
    if not 0<=rate<=24:raise Refusal('D6 clutter count-rate outside rational exp domain')
    q0=_exp_real_bounds(-rate)
    r0,rp=_rat(pr.report_empty),_rat(pr.report_nonempty)
    if status=='SCHEDULED_MISSING':
        return add(val(F(1)-rp),mul(val(rp-r0),q0))
    if status!='ACTIVE':raise Refusal('D6 unsupported source opportunity')
    n=len(op.marks)
    if n>2 or any(len(mark)!=1 for mark in op.marks):
        raise Refusal('D6 scalar Gaussian clutter supports 0..2 marks')
    out=mul(val(r0 if n==0 else rp),q0)
    for mark in op.marks:
        center=_rat(cat['clutter_mean'][0])+sign*_rat(pr.mark_bias[0])
        intensity=mul(val(rate),gaussian_density(mark[0],center,cat['clutter_covariance'][0][0]))
        out=mul(out,intensity)
    return out


def exact_empty_selected_interval(model,epoch,profile):
    rho=_rat(profile.shared_state_probability)
    if not 0<=rho<=1:raise Refusal('D6 invalid nuisance mixture')
    output=val(F(0))
    for sign,weight in ((0,F(1)-rho),(-1,rho/2),(1,rho/2)):
        if weight==0:continue
        term=val(F(1))
        for op in epoch.epoch.opportunities:
            term=mul(term,_empty_sensor_interval(model,epoch,op,profile.sensors[op.sensor_id],sign))
        output=add(output,mul(val(weight),term))
    if output[0]<=0:raise Refusal('D6 empty-population evidence not strictly positive')
    return output


def certified_no_birth_T2_source_float(model,profile,epochs,q=2):
    """Certify source float output vs ideal exact-real no-birth T2 joint numerator.

    No-birth event is W-independent (zero live coordinates); source's source
    transition_row still uses structural population and field transitions.
    """
    _admit(model,profile,epochs,q)
    if q!=2:raise Refusal('D6 requires frozen q2 two-entity source profile')
    b=model.group.base
    p0=_population_reference(b,None)[((),0)]
    l0=exact_empty_selected_interval(model,epochs[0],profile)
    l1=exact_empty_selected_interval(model,epochs[1],profile)
    # Since there are no living entities, the field chain sums to one for an
    # exactly normalized initial/transition distribution; but preserve the
    # original exact binary field weights and their normalization explicitly.
    f0=[_rat(v) for v in b.field_initial]
    p_field=F(0)
    for f,fi in enumerate(f0):
        row=[_rat(x) for x in b.field_transition[f]]
        if sum(row)<=0:raise Refusal('D6 nonpositive field transition normalizer')
        p_field+=(fi/sum(f0))*sum((x/sum(row) for x in row),F(0))
    lower=p0[0]*p0[0]*l0[0]*l1[0]*p_field
    upper=p0[1]*p0[1]*l0[1]*l1[1]*p_field
    if not 0<lower<=upper:raise Refusal('D6 invalid no-birth T2 interval')
    first=transition_row(model,None,q)
    terms=[];visited=0
    for w,p in first:
        if w[0][2]:continue
        a=selected_epoch_likelihood(model,w,epochs[0],profile,'A')
        for new,tr in transition_row(model,w,q):
            if new[0][2]:continue
            y=selected_epoch_likelihood(model,new,epochs[1],profile,'A')
            terms.append(p*a*tr*y);visited+=1
    if visited!=4:raise Refusal('D6 expected exact four no-birth field histories')
    reported=fsum(terms)
    if not reported>0 or not isfinite(reported):raise NumericInconclusive('D6 nonfinite no-birth source sum')
    exact=F.from_float(reported)
    abs_error=max(abs(exact-lower),abs(exact-upper))
    if abs_error>CERTIFIED_A_POSTERIORI_TOLERANCE:
        raise Refusal('D6 emitted no-birth floating source exceeds certificate cap')
    return {'schema':'FFBBP_E7_E3G_D6_T2_NO_BIRTH_EMITTED_SOURCE_NUMERIC_SUBCERTIFICATE_V1',
        'claim':'SOFT_ONLY','decision':'ABSTAIN_ALL_PATHS_UNCERTIFIED',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([ep.to_dict() for ep in epochs]),
        'source_float_zero_birth_T2_joint_numerator':reported,
        'source_float_is_within_ideal_exact_real_interval':lower<=exact<=upper,
        'source_to_ideal_absolute_error_upper_exact':str(abs_error),
        'source_to_ideal_absolute_error_upper_display':float(abs_error),
        'ideal_normalized_two_epoch_no_birth_joint_lower_exact':str(lower),
        'ideal_normalized_two_epoch_no_birth_joint_upper_exact':str(upper),
        'ideal_lower_display':float(lower),'ideal_upper_display':float(upper),
        'source_zero_birth_complete_field_paths':visited,
        'uses_rational_taylor_pi_and_gaussian_enclosures':True,
        'full_T2_binary64_numerator_denominator_enclosed':False,
        'fully_conditional_posterior_error_bound':False,
        'continuous_W_quadrature_error_bound':False}
