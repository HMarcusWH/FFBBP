"""D21: mathematically certified complete MIXED-BIRTH physical history classes.

Frozen two-epoch E3/G B017 source: exactly one original birth (ID0), exactly
one second-epoch birth (ID1). Class R: old entity dies (replacement); class S:
old entity survives (two live entities). Exact Gibbs-normalized joint
population kernel; source group, conditional spatial and extent laws; shared
nuisance within each epoch; initial Beta y-polynomial cell masses; genuine
parent-dependent nonpolynomial Beta child covered by full support and exact
conditional moments. All enclosures exact fractions and rigorously enclosed
exponential/Gaussian subfactors. NO full-q2 bias or posterior authorization.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .common import Refusal, digest
from .continuous_influence import _base_stub
from .e7_e3g_d16_late_birth import _admit_late, _pre, _shapes, _joint_cell
from .e7_e3g_d14_adaptive_stratum import _w_response, _spatial, _t0_likelihood
from .e7_e3g_d15_survivor_bernstein import (_t1_marked_likelihood,
                                              _conditional_moment_box)
from .e7_e3g_d17_complete_late_pair import (_mark_constants, _double_mark,
                                             _snap_outward, _exp_certified)
from .e7_e3g_d_gaussian_interval import val, add, mul, div, _rat

SCHEMA='FFBBP_D24I_COMPLETE_ONE_INITIAL_ONE_LATE_MIXED_BIRTH_CLASSES_V1'

@lru_cache(maxsize=32)
def _mixed_population(p:Q, lam:Q, eta:Q):
    """Exact-real normalized B016 row for old live ID0, next_id=1.

    Four outcomes (dies/survives) x (k=0,1), with Gibbs pair coupling when
    the original entity survives AND a second is born. This is NOT an
    independent Bernoulli survival plus independent Poisson birth model.
    """
    if not (0<p<1 and 0<lam and eta>=0):raise Refusal('D21 invalid population parameters')
    pair=_exp_certified(eta,eta)
    d=add(val((1-p)*(1+lam)+p),mul(val(p*lam),pair))
    terms={
      'die_no_birth':div(val(1-p),d),
      'die_newborn':div(val((1-p)*lam),d),
      'survive_no_birth':div(val(p),d),
      'survive_newborn':div(mul(val(p*lam),pair),d),
    }
    if not sum(x[0] for x in terms.values())<=1<=sum(x[1] for x in terms.values()):
        raise Refusal('D21 joint Gibbs population row does not enclose one')
    return terms


def _mixed_group_row(model):
    """Source singleton old + new ID1 admits STAY separate or MERGE."""
    b=model.group.base
    old=(0,1,((0,0,(.3,.4)),),((0,),))
    src=b.group_kernel(_base_stub(model.group,old),(0,1))
    a,z,c=map(_rat,b.group_event_weights);den=a+z+c
    pred={('STAY',((0,),(1,))):(a+z)/den,
          ('MERGE',((0,1),)):c/den}
    if len(src)!=2 or {(event,grp) for event,grp,_ in src}!=set(pred):
        raise Refusal('D21 source survivor+newborn group support changed')
    if sum(pred.values(),Q(0))!=1 or any(abs(_rat(v)-pred[event,grp])>Q(1,10**12)
                                             for event,grp,v in src):
        raise Refusal('D21 source group normalization or mass changed')
    replacement=b.group_kernel(_base_stub(model.group,old),(1,))
    if len(replacement)!=1 or replacement[0][:2]!=('STAY',((1,),)) or abs(replacement[0][2]-1)>1e-12:
        raise Refusal('D21 replacement singleton group law changed')
    return pred


def _mixed_pair_spatial(model,old_site:int,field:int,together:bool,r0,r1):
    """Source 4-site softmax: survivor motion, newborn birth, pair coupling."""
    b=model.group.base;h=_rat(b.field_motion_gain)
    couple=_rat(b.group_motion_coupling if together else b.nongroup_motion_coupling)
    raw=[]
    for s0,s1 in product((0,1),repeat=2):
        prior=_rat(b.motion_transition[old_site][s0])*_rat(b.birth_site[s1])
        if prior<=0:raise Refusal('D21 mixed motion/birth support lost')
        c0=h*(2*s0-1);c1=h*(2*s1-1)
        lo=c0*(r0[0] if c0>=0 else r0[1])+c1*(r1[0] if c1>=0 else r1[1])+(couple if s0==s1 else 0)
        hi=c0*(r0[1] if c0>=0 else r0[0])+c1*(r1[1] if c1>=0 else r1[0])+(couple if s0==s1 else 0)
        raw.append(mul(val(prior),_exp_certified(lo,hi)))
    den=val(0)
    for x in raw:den=add(den,x)
    if den[0]<=0:raise Refusal('D21 mixed Gibbs site normalizer nonpositive')
    row=tuple((max(Q(0),v[0]),min(Q(1),v[1])) for v in (div(x,den) for x in raw))
    if (any(lo>hi for lo,hi in row) or not sum((v[0] for v in row),Q(0))<=1<=sum((v[1] for v in row),Q(0))):
        raise Refusal('D21 mixed Gibbs site normalization failed')
    return row


def _replacement_second_mixture(model,profile,f1:int,newborn):
    r=_w_response(model,f1,*newborn)
    out=val(0)
    for s in (0,1):
        sp=_spatial(model,r,s)
        byext=val(0)
        for e in (0,1):
            mass=_rat(model.extent_initial_by_site[s][e])
            byext=add(byext,mul(val(mass),_t1_marked_likelihood(model,profile,r,s,e)))
        out=add(out,mul(sp,byext))
    if not 0<out[0]<=out[1]:raise Refusal('D21 replacement second likelihood invalid')
    return out


def _survive_newborn_second_mixture(model,profile,groups,f1,oldsite,oldext,child,newborn,gauss):
    r0=_w_response(model,f1,*child);r1=_w_response(model,f1,*newborn)
    gain=_rat(model.field_return_gain)
    exps=(_exp_certified(gain*r0[0],gain*r0[1]),_exp_certified(gain*r1[0],gain*r1[1]))
    siteobs={}
    for sites in product((0,1),repeat=2):
        byext=val(0)
        for modes in product((0,1),repeat=2):
            ep=(_rat(model.extent_transition_by_site[sites[0]][oldext][modes[0]])*
                _rat(model.extent_initial_by_site[sites[1]][modes[1]]))
            byext=add(byext,mul(val(ep),_double_mark(model,profile,(r0,r1),sites,modes,exps,gauss)))
        siteobs[sites]=byext
    ans=val(0)
    for (event,part),groupmass in groups.items():
        together=part==((0,1),)
        row=_mixed_pair_spatial(model,oldsite,f1,together,r0,r1)
        inner=val(0)
        for sp,sites in zip(row,product((0,1),repeat=2)):
            inner=add(inner,mul(sp,siteobs[sites]))
        ans=add(ans,mul(val(groupmass),inner))
    if not 0<ans[0]<=ans[1]:raise Refusal('D21 survive+newborn second mixture invalid')
    return (_snap_outward(ans[0],den=10**24),_snap_outward(ans[1],True,den=10**24))


def _survivor_box(model,parent,radius):
    if radius is None:return (Q(0),Q(1))*2,Q(0)
    ch=[];t=[]
    for j in (0,1):
        box,tail,_=_conditional_moment_box(model,j,parent[2*j],parent[2*j+1],radius)
        ch.extend(box);t.append(tail)
    return tuple(ch),max(Q(0),Q(1)-sum(t,Q(0)))


def certify_mixed_births(model,profile,epochs,*,parent_grid=1,newborn_grid=1,
                         moment_radius=None,certify_replacement=True,
                         certify_survive_newborn=True):
    """Rigorous full structural history enclosure (two disjoint branches).

    R: Nbirth(t0)=1, old ID0 dies, Nbirth(t1)=1 => ID1 newborn alone.
    S: Nbirth(t0)=1, ID0 survives, Nbirth(t1)=1 => ID0+ID1 live.
    Initial parent and newborn Betas integrated with exact rational cell mass;
    child survivor Beta integrated via full support and optional conditional
    Chebyshev sub-box. Every discrete site, field, extent and group law covered.
    """
    if type(parent_grid) is not int or parent_grid not in (1,2,3,4,5):
        raise Refusal('D24I parent grid 1..5 only')
    if type(newborn_grid) is not int or newborn_grid not in (1,2,3,4,5):
        raise Refusal('D24I newborn grid 1..5 only')
    if moment_radius not in (None,Q(2,5),Q(1,2)):
        raise Refusal('D21 unaudited conditional Beta radius')
    if type(certify_replacement) is not bool or type(certify_survive_newborn) is not bool or not (certify_replacement or certify_survive_newborn):
        raise Refusal('D21 invalid coverage flags')
    _admit_late(model,profile,epochs)
    pre=_pre(model,profile,epochs); b=model.group.base
    sh=_shapes(model);group=_mixed_group_row(model)
    initfield=tuple(map(_rat,b.field_initial));trans=tuple(tuple(map(_rat,row)) for row in b.field_transition)
    extent=tuple(tuple(map(_rat,row)) for row in model.extent_initial_by_site)
    pop=tuple(_mixed_population(_rat(p),_rat(b.birth_rate),_rat(b.population_coupling)) for p in b.survival_by_site)
    gauss=_mark_constants(model,profile) if certify_survive_newborn else None
    prior_cells=[];new_cells=[]
    for k in product(range(parent_grid),repeat=2):prior_cells.append(_joint_cell(sh,k,parent_grid))
    for k in product(range(newborn_grid),repeat=2):new_cells.append(_joint_cell(sh,k,newborn_grid))
    if sum((x[0] for x in prior_cells),Q(0))!=1 or sum((x[0] for x in new_cells),Q(0))!=1:
        raise Refusal('D21 independent birth Beta probability mass not normalized')
    repl=val(0);survive=val(0)
    cache={};total_paths=0;min_condmass=Q(1);popchecks=0
    for prior_mass,parent in prior_cells:
        child,pmin=_survivor_box(model,parent,moment_radius)
        min_condmass=min(min_condmass,pmin)
        for born_mass,newborn in new_cells:
            base_mass=prior_mass*born_mass
            for f0 in (0,1):
                initial_response=_w_response(model,f0,*parent)
                for s0 in (0,1):
                    sp=_spatial(model,initial_response,s0)
                    for e0 in (0,1):
                        initial_likelihood=_t0_likelihood(model,profile,initial_response,s0,e0)
                        prior=mul(val(base_mass*initfield[f0]*extent[s0][e0]),mul(sp,initial_likelihood))
                        for f1 in (0,1):
                            fp=trans[f0][f1]
                            if certify_replacement:
                                key=('r',f1,newborn)
                                if key not in cache:cache[key]=_replacement_second_mixture(model,profile,f1,newborn)
                                term=mul(prior,mul(pop[s0]['die_newborn'],mul(val(fp),cache[key])))
                                repl=add(repl,term);total_paths+=1
                            if certify_survive_newborn:
                                key=('s',f1,s0,e0,newborn,(Q(0),Q(1))*2)
                                if key not in cache:
                                    cache[key]=_survive_newborn_second_mixture(model,profile,group,f1,s0,e0,(Q(0),Q(1))*2,newborn,gauss)
                                full=cache[key];mixed=full
                                if moment_radius is not None:
                                    k2=('s',f1,s0,e0,newborn,child)
                                    if k2 not in cache:
                                        cache[k2]=_survive_newborn_second_mixture(model,profile,group,f1,s0,e0,child,newborn,gauss)
                                    inside=cache[k2]
                                    mixed=(full[0]+pmin*max(Q(0),inside[0]-full[0]),
                                           full[1]-pmin*max(Q(0),full[1]-inside[1]))
                                    if not Q(0)<mixed[0]<=mixed[1]:raise Refusal('D21 survivor Chebyshev enclosure invalid')
                                term=mul(prior,mul(pop[s0]['survive_newborn'],mul(val(fp),mixed)))
                                survive=add(survive,term);total_paths+=1
    def encl(x):
        return (_snap_outward(x[0]*pre['pone'][0],den=10**30),
                _snap_outward(x[1]*pre['pone'][1],True,10**30))
    repl=encl(repl) if certify_replacement else None
    survive=encl(survive) if certify_survive_newborn else None
    if any(not (Q(0)<r[0]<=r[1]) for r in (repl,survive) if r is not None):
        raise Refusal('D21 invalid whole-history contribution')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_GLOBAL_QUADRATURE_AND_POSTERIOR_ERROR_OPEN',
       'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
       'observations_sha256':digest([x.to_dict() for x in epochs]),
       'replacement_complete':certify_replacement,'survive_plus_newborn_complete':certify_survive_newborn,
       'history_classes_disjoint':True,'correct_gibbs_normalized_joint_population':True,
       'source_group_motion_birth_extent_and_shared_nuisance_preserved':True,
       'initial_parent_Beta_cells':parent_grid**2,'initial_newborn_Beta_cells':newborn_grid**2,
       'exact_Beta_parent_mass':'1','exact_Beta_newborn_mass':'1',
       'conditional_moment_radius_exact':str(moment_radius) if moment_radius is not None else None,
       'smallest_conditional_survivor_child_rectangle_probability_exact':str(min_condmass),
       'discrete_prefix_terms':total_paths,'distinct_second_mixture_intervals':len(cache),
       'replacement_density_lower_exact':str(repl[0]) if repl is not None else None,
       'replacement_density_upper_exact':str(repl[1]) if repl is not None else None,
       'survive_plus_newborn_density_lower_exact':str(survive[0]) if survive is not None else None,
       'survive_plus_newborn_density_upper_exact':str(survive[1]) if survive is not None else None,
       'replacement_density_lower_display':float(repl[0]) if repl is not None else None,
       'replacement_density_upper_display':float(repl[1]) if repl is not None else None,
       'survive_plus_newborn_density_lower_display':float(survive[0]) if survive is not None else None,
       'survive_plus_newborn_density_upper_display':float(survive[1]) if survive is not None else None,
       'complete_structural_two_epoch_history_partition_proven_from_all_D_series':False,
       'global_continuous_W_vs_finite_q2_error_certified':False,
       'full_continuous_W_posterior_error_certified':False,
       'physical_source_or_deployment_qualified':False,
       'mandatory_abstention':True}
