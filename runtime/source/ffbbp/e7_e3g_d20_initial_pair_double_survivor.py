"""D20 exact-rational, full N0=2,N1=2,no-additional-birth evidence enclosure.

Four parent Beta coordinates and four *non-polynomial* conditional survivor
Beta coordinates are integrated by Beta cell masses, conditional moments,
and rigorous bounds on the normalized group/site/extent-mixture likelihood.
This enclosure may be loose. No global quadrature/posterior claim is permitted.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from .common import Refusal, digest
from .continuous_influence import _base_stub
from .e7_e3g_d16_late_birth import _admit_late,_shapes,_joint_cell
from .e7_e3g_d17_complete_late_pair import (_group_mass,_spatial_both,_mark_constants,
    _double_mark,_snap_outward,_exp_certified)
from .e7_e3g_d18_initial_pair_extinct import _pinned_constants,_t0_pair_selected_likelihood
from .e7_e3g_d15_survivor_bernstein import _conditional_moment_box
from .e7_e3g_d14_adaptive_stratum import _w_response
from .e7_e3g_d_gaussian_interval import val,add,mul,div,_rat

SCHEMA='FFBBP_D20_COMPLETE_INITIAL_PAIR_TWO_SURVIVORS_CONDITIONAL_BETA_V1'

@lru_cache(maxsize=64)
def _both_survive(p0:Q,p1:Q,together:bool,eta:Q):
    if not (0<p0<1 and 0<p1<1 and eta>=0):
        raise Refusal('D20 survivor support/normalization contract')
    pair=mul(val(p0*p1),_exp_certified((2 if together else 1)*eta,
                                           (2 if together else 1)*eta))
    denom=add(val(1-p0*p1),pair)
    ans=div(pair,denom)
    if not 0<ans[0]<=ans[1]<1:raise Refusal('D20 normalized pair survival invalid')
    return ans


def _group_row(model,together):
    b=model.group.base
    part=((0,1),) if together else ((0,),(1,))
    stub=_base_stub(model.group,(0,2,((0,0,(.3,.7)),(1,1,(.5,.6))),part))
    row=b.group_kernel(stub,(0,1))
    a,bb,c=map(_rat,b.group_event_weights)
    den=a+bb+c
    predicted={('STAY',part):((a+c) if together else (a+bb))/den,
               (('SPLIT',((0,),(1,))) if together else ('MERGE',((0,1),))):
                    (bb if together else c)/den}
    if len(row)!=2 or { (ev,p) for ev,p,v in row }!=set(predicted):
        raise Refusal('D20 group STAY/SPLIT/MERGE support altered')
    for ev,p,v in row:
        if abs(_rat(v)-predicted[ev,p])>Q(1,10**12):
            raise Refusal('D20 source group transition law changed')
    if sum(predicted.values(),Q(0))!=1:
        raise Refusal('D20 exact-real group row not normalized')
    return predicted


def _extent_row_mass(model):
    # Source B017 bridge: each continuing entity uses site- and old-mode-
    # dependent extent transition rows. Preserve their binary-rational mass.
    vals=[]
    for site in (0,1):
        for olde in (0,1):
            row=model.extent_transition_by_site[site][olde]
            if len(row)!=2 or any(v<=0 for v in row):raise Refusal('D20 extent row support changed')
            vals.append(sum(map(_rat,row),Q(0)))
    return min(vals)**2,max(vals)**2


def _two_mark_range(model,profile,field,box,gauss,extent_mass):
    """Exact-real range for ALL possible second sites/extents/group events.

    The spatial and group kernels normalize to one. Extent transition row
    masses are retained explicitly, so no silent normalization of binary64
    coefficients occurs. Bounds may safely forget the unknown old site/group.
    """
    r0=_w_response(model,field,*box[:4])
    r1=_w_response(model,field,*box[4:])
    gain=_rat(model.field_return_gain)
    e0=_exp_certified(gain*r0[0],gain*r0[1])
    e1=_exp_certified(gain*r1[0],gain*r1[1])
    low=None;high=None
    for sites in product((0,1),repeat=2):
        for exts in product((0,1),repeat=2):
            iv=_double_mark(model,profile,(r0,r1),sites,exts,(e0,e1),gauss)
            low=iv[0] if low is None else min(low,iv[0])
            high=iv[1] if high is None else max(high,iv[1])
    if not 0<low<=high:raise Refusal('D20 marked observation range invalid')
    return _snap_outward(low*extent_mass[0],den=10**24),_snap_outward(high*extent_mass[1],True,10**24)


def _child_boxes(model,parent_box,radius):
    boxes=[];tails=[]
    for j in range(4):
        box,tail,_=_conditional_moment_box(model,j%2,parent_box[2*j],parent_box[2*j+1],radius)
        boxes.extend(box);tails.append(tail)
    return tuple(boxes),max(Q(0),Q(1)-sum(tails,Q(0))),tuple(tails)


def _second_pair_spatial(model,oldsites,together,field,r0,r1):
    """Exact-real conditional Gibbs spatial kernel with old-site motion rows."""
    b=model.group.base
    h=_rat(b.field_motion_gain)
    coupling=_rat(b.group_motion_coupling if together else b.nongroup_motion_coupling)
    raw=[]
    for s0,s1 in product((0,1),repeat=2):
        p0=_rat(b.motion_transition[oldsites[0]][s0])
        p1=_rat(b.motion_transition[oldsites[1]][s1])
        if not (p0>0 and p1>0):raise Refusal('D20 second spatial motion support changed')
        c0=h*(2*s0-1);c1=h*(2*s1-1)
        lo=(c0*(r0[0] if c0>=0 else r0[1])+
            c1*(r1[0] if c1>=0 else r1[1])+(coupling if s0==s1 else 0))
        hi=(c0*(r0[1] if c0>=0 else r0[0])+
            c1*(r1[1] if c1>=0 else r1[0])+(coupling if s0==s1 else 0))
        raw.append(mul(val(p0*p1),_exp_certified(lo,hi)))
    den=val(0)
    for x in raw:den=add(den,x)
    if den[0]<=0:raise Refusal('D20 spatial normalizer nonpositive')
    row=[(max(Q(0),y[0]),min(Q(1),y[1])) for y in (div(x,den) for x in raw)]
    if any(p[0]>p[1] for p in row) or not sum((p[0] for p in row),Q(0))<=1<=sum((p[1] for p in row),Q(0)):
        raise Refusal('D20 exact second spatial row not normalized')
    return row


def _second_pair_full_mixture(model,profile,field,oldsites,oldext,together,box,gauss):
    """Fully preserve second group, conditional motion, and extent transitions.

    The child Beta density is handled *outside* this function; the returned
    interval encloses the exact conditional likelihood for every child W in box.
    """
    r0=_w_response(model,field,*box[:4]);r1=_w_response(model,field,*box[4:])
    gain=_rat(model.field_return_gain)
    exps=(_exp_certified(gain*r0[0],gain*r0[1]),
          _exp_certified(gain*r1[0],gain*r1[1]))
    observation={}
    for sites in product((0,1),repeat=2):
        mix=val(0)
        for modes in product((0,1),repeat=2):
            mass=(_rat(model.extent_transition_by_site[sites[0]][oldext[0]][modes[0]])*
                  _rat(model.extent_transition_by_site[sites[1]][oldext[1]][modes[1]]))
            obs=_double_mark(model,profile,(r0,r1),sites,modes,exps,gauss)
            mix=add(mix,mul(val(mass),obs))
        observation[sites]=(_snap_outward(mix[0],den=10**24),_snap_outward(mix[1],True,10**24))
    ans=val(0)
    for (event,groups),gprob in _group_row(model,together).items():
        new_together=groups==((0,1),)
        rows=_second_pair_spatial(model,oldsites,new_together,field,r0,r1)
        block=val(0)
        for sites,sp in zip(product((0,1),repeat=2),rows):
            block=add(block,mul(sp,observation[sites]))
        ans=add(ans,mul(val(gprob),block))
    if not 0<ans[0]<=ans[1]:raise Refusal('D20 complete second mixture invalid')
    return _snap_outward(ans[0],den=10**24),_snap_outward(ans[1],True,10**24)


def certify_initial_pair_both_survive(model,profile,epochs,*,grid=1,moment_radius=None,exact_second_mixture=False):
    """Complete initial-two-birth / both-survive / zero-late-birth class.

    Pair probability keeps B016 Gibbs normalization. All first sites, extents,
    initial and next fields, both old and next groups, next sites and next
    extents covered. The last three conditional laws are eliminated ONLY by
    positivity, complete support, and normalizer bounds; NOT replaced by
    uniform, independent, or invented physical transition distributions.
    """
    if type(grid) is not int or grid not in (1,2):
        raise Refusal('D20 bounded initial 4D Beta grid must be 1 or 2')
    if type(exact_second_mixture) is not bool:raise Refusal('D20 Boolean exact second mixture switch required')
    if moment_radius not in (None,Q(2,5),Q(1,2)):
        raise Refusal('D20 fixed rational Chebyshev radii only')
    _admit_late(model,profile,epochs)
    pre,group,field0,fieldrow,extent,survival,eta,_mark=_pinned_constants(model,profile,epochs)
    b=model.group.base
    for together in (False,True):_group_row(model,together)
    extmass=_extent_row_mass(model)
    # Check complete site support and source normalization; exact-real Gibbs
    # probabilities are defined as softmax of all four positive row terms.
    for s0,s1 in product((0,1),repeat=2):
        old=(0,2,((0,s0,(.3,.7)),(1,s1,(.5,.6))),((0,),(1,)))
        for groups in (((0,),(1,)),((0,1),)):
            for f in (0,1):
                src=model.group.spatial_kernel(old,(0,1),groups,f,((.4,.6),(.6,.4)))
                if len(src)!=4 or {sites for sites,_ in src}!=set(product((0,1),repeat=2)) or abs(sum(p for _,p in src)-1)>1e-12:
                    raise Refusal('D20 second-epoch spatial support or normalization changed')
    sh=_shapes(model);gauss=_mark_constants(model,profile)
    full={f:_two_mark_range(model,profile,f,(Q(0),Q(1))*4,gauss,extmass) for f in (0,1)}
    flo=fhi=mass=Q(0);work=0;smallest_child_mass=Q(1)
    second_cache={}
    def cached_second(field,sites,oldext,together,child_box):
        key=(field,sites,oldext,together,child_box)
        if key not in second_cache:
            second_cache[key]=_second_pair_full_mixture(model,profile,field,sites,oldext,together,child_box,gauss)
        return second_cache[key]
    for keys in product(range(grid),repeat=4):
        weight,box=_joint_cell(sh,keys,grid)
        mass+=weight
        box0,box1=box[:4],box[4:]
        inner=None;pmin=Q(0)
        if moment_radius is not None:
            child,pmin,tails=_child_boxes(model,box,moment_radius)
            inner={f:_two_mark_range(model,profile,f,child,gauss,extmass) for f in (0,1)}
            smallest_child_mass=min(smallest_child_mass,pmin)
        childbounds={}
        for f1 in (0,1):
            a,z=full[f1]
            if inner is not None:
                c,d=inner[f1]
                a+=pmin*max(Q(0),c-a)
                z-=pmin*max(Q(0),z-d)
                if a>z:raise Refusal('D20 conditional Beta mixture enclosure empty')
            childbounds[f1]=(_snap_outward(a,den=10**24),
                              _snap_outward(z,True,10**24))
        for f0 in (0,1):
            r0,r1=(_w_response(model,f0,*box0),_w_response(model,f0,*box1))
            for together,gprob in ((False,group[0]),(True,group[1])):
                spatial=_spatial_both(model,r0,r1,together)
                for idx,sites in enumerate(product((0,1),repeat=2)):
                    pp=_both_survive(survival[sites[0]],survival[sites[1]],together,eta)
                    for ext0 in product((0,1),repeat=2):
                        t0obs=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,ext0)
                        emass=extent[sites[0]][ext0[0]]*extent[sites[1]][ext0[1]]
                        prefix=mul(val(weight*field0[f0]*gprob*emass),
                                   mul(spatial[idx],mul(pp,t0obs)))
                        for f1 in (0,1):
                            ft=_rat(b.field_transition[f0][f1])
                            cinterval=childbounds[f1]
                            if exact_second_mixture:
                                fullmix=cached_second(f1,sites,ext0,together,(Q(0),Q(1))*4)
                                cinterval=fullmix
                                if inner is not None:
                                    inner_mix=cached_second(f1,sites,ext0,together,child)
                                    cinterval=(fullmix[0]+pmin*max(Q(0),inner_mix[0]-fullmix[0]),
                                               fullmix[1]-pmin*max(Q(0),fullmix[1]-inner_mix[1]))
                            term=mul(prefix,mul(val(ft),cinterval))
                            flo+=_snap_outward(term[0],den=10**24)
                            fhi+=_snap_outward(term[1],True,10**24)
                            work+=1
    if mass!=1 or not 0<flo<=fhi:
        raise Refusal('D20 initial Beta partition, likelihood or class support invalid')
    lo=_snap_outward(flo*pre['ptwo'][0],den=10**24)
    hi=_snap_outward(fhi*pre['ptwo'][1],True,10**24)
    return {'schema':SCHEMA,'claim':'SOFT_ONLY',
      'decision':'ABSTAIN_OTHER_MIXED_BIRTH_HISTORIES_OPEN',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'history':'two initial births, BOTH survive into epoch 2, zero new births (ever-born cap)',
      'complete_two_initial_birth_both_survive_event_covered':True,
      'second_group_site_extent_exact_mixture_enclosed':exact_second_mixture,
      'all_first_field_group_site_extent_configs_integrated':True,
      'all_second_field_group_site_extent_configs_bounded_by_normalized_mixture':True,
      'initial_Beta_coordinates':4,'survivor_nonpolynomial_Beta_coordinates':4,
      'exact_Beta_initial_cell_mass':str(mass),'grid':grid,'cell_count':grid**4,
      'moment_radius_exact':str(moment_radius) if moment_radius else None,
      'smallest_child_inner_probability_exact':str(smallest_child_mass),
      'conditional_second_epoch_extents_row_mass_lower_exact':str(extmass[0]),
      'conditional_second_epoch_extents_row_mass_upper_exact':str(extmass[1]),
      'evaluated_first_discrete_field_group_site_extent_next_field_terms':work,
      'distinct_second_epoch_mixtures_evaluated':len(second_cache),
      'continuous_density_lower_exact':str(lo),'continuous_density_upper_exact':str(hi),
      'continuous_density_lower_display':float(lo),'continuous_density_upper_display':float(hi),
      'full_two_survivor_history_certified':True,
      'all_mixed_one_survivor_plus_newborn_histories_certified':False,
      'full_continuous_W_quadrature_bias_or_posterior_certified':False,
      'physical_source_or_deployment_qualified':False,'mandatory_abstention':True}
