# D24AD-2 C06 NEW SOURCE NOTE
# Derived as an add-only implementation from the frozen D24Y C05 direct-history
# code; source/prior field/transition/site/Beta/extent math unchanged. The *new*
# likelihood is explicitly A observed empty times B unscheduled (=1), with the
# epoch-shared nuisance marginalized once. Parent D24Y remains immutable.
"""D24AD-2: New source-bound ten-history C06 unscheduled-B reference.

Research-only; exact-rational Beta y-cell masses, rigorous positive interval
bounds on source Gibbs/Janossy factors, and conditional Beta survivor-support
moment enclosures. No new floating-point/q2 per-operation error proof.

The C06 second-epoch A is ACTIVE observed-empty, B is UNSCHEDULED/UNAVAILABLE. One
nuisance sign per epoch is marginalized once jointly across both sensors.
Unscheduled B is absent and contributes exactly one, not a reporting or Poisson-void factor.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from .common import Refusal, digest
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch
from .e7_e3g_d24u_likelihood_transport import (_check_case_locked,COUNT)
from .e7_e3g_d_gaussian_interval import val,add,mul,_rat,outward
from .e7_e3g_d14_adaptive_stratum import _w_response,_spatial,_t0_likelihood,_rate
from .e7_e3g_d15_survivor_bernstein import _moving_spatial,_conditional_moment_box
from .e7_e3g_d16_late_birth import _pre,_shapes,_joint_cell
from .e7_e3g_d17_complete_late_pair import _group_mass,_spatial_both,_exp_certified
from .e7_e3g_d18_initial_pair_extinct import _t0_pair_selected_likelihood,_p_zero_given_pair
from .e7_e3g_d19_initial_pair_single_survivor import _one_survivor_probability
from .e7_e3g_d20_initial_pair_double_survivor import (_both_survive,_group_row,_second_pair_spatial)
from .e7_e3g_d21_mixed_births import _mixed_population,_mixed_group_row,_mixed_pair_spatial

SCHEMA='FFBBP_D24AD2_C06_DIRECT_TEN_HISTORY_CONTINUOUS_BETA_V1'
C06='C06_B1_unavailable_unscheduled'
OBS='af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a'
ZERO=Q(0);ONE=Q(1)


def interval_sum(xs):
    lo=hi=ZERO
    for l,u in xs:lo+=l;hi+=u
    return outward((lo,hi))


def _positive(iv,label):
    if not (ZERO<iv[0]<=iv[1]):raise Refusal('D24AD2 nonpositive '+label)
    return iv


def _c06_epoch1(model,profile,objects):
    """Exactly one co-timed A/B epoch factor for C06.

    B was not scheduled: its observation kernel contributes ONE, neither a
    zero-return Janossy nor a reporting-propensity factor. Conditional on
    the same U_t sign, A reports the *observed empty set*. The nuisance is
    marginalized ONCE across the physical epoch after evaluating A.
    Exact-real source interval math is inherited from the immutable D23
    finite-model source. These are source-conditional, not physical-truth bounds.
    """
    rho=_rat(profile.shared_state_probability)
    objects=tuple(objects)
    if len(objects)>2:raise Refusal('D24AD2 source live count exceeds cap')
    ret=_rat(model.field_return_gain)
    exps=[_exp_certified(ret*r[0],ret*r[1]) for r,s,e in objects]
    total=val(0)
    for sign,weight in ((0,ONE-rho),(-1,rho/2),(1,rho/2)):
        if not weight:continue
        src=model.observation.sensors['A']
        prm=profile.sensors['A']
        gain=ONE+sign*_rat(prm.relative_count_gain)
        if gain<=ZERO:raise Refusal('D24AD2 nonpositive A nuisance modulation')
        lam=val(gain*_rat(src['clutter_rate']))
        for j,(_,site,extent) in enumerate(objects):
            lam=add(lam,mul(val(gain*_rate(model,'A',site,extent)),exps[j]))
        a_empty=_exp_certified(-lam[1],-lam[0])
        report=_rat(prm.report_empty)
        # Sensor B genuinely absent; its normalized likelihood is exactly 1.
        total=add(total,mul(val(weight*report),a_empty))
    return _positive(total,'shared-nuisance C06 A-empty/B-UNAVAILABLE Janossy')


def _newborn(model,profile,f,w):
    r=_w_response(model,f,*w)
    out=val(0)
    for site in (0,1):
        sites=_spatial(model,r,site)
        for ext in (0,1):
            ex=_rat(model.extent_initial_by_site[site][ext])
            obs=_c06_epoch1(model,profile,((r,site,ext),))
            out=add(out,mul(sites,mul(val(ex),obs)))
    return _positive(out,'newborn source mixture')


def _survivor(model,profile,f,oldsite,oldext,w):
    r=_w_response(model,f,*w)
    out=val(0)
    for site in (0,1):
        sites=_moving_spatial(model,r,oldsite,site)
        for ext in (0,1):
            ex=_rat(model.extent_transition_by_site[site][oldext][ext])
            out=add(out,mul(sites,mul(val(ex),_c06_epoch1(model,profile,((r,site,ext),)))))
    return _positive(out,'surviving singleton source mixture')


def _pair_newborn(model,profile,f,w0,w1,group):
    r0=_w_response(model,f,*w0);r1=_w_response(model,f,*w1)
    obs={}
    for sites in product((0,1),repeat=2):
        row=val(0)
        for exts in product((0,1),repeat=2):
            mass=(_rat(model.extent_initial_by_site[sites[0]][exts[0]])*
                  _rat(model.extent_initial_by_site[sites[1]][exts[1]]))
            row=add(row,mul(val(mass),_c06_epoch1(model,profile,((r0,sites[0],exts[0]),(r1,sites[1],exts[1])))))
        obs[sites]=row
    ans=val(0)
    for together,p in ((False,group[0]),(True,group[1])):
        sp=_spatial_both(model,r0,r1,together)
        block=interval_sum(mul(spi,obs[si]) for spi,si in zip(sp,product((0,1),repeat=2)))
        ans=add(ans,mul(val(p),block))
    return _positive(ans,'pair newborn source mixture')


def _mixed(model,profile,f,oldsite,oldext,child,newborn,groups):
    r0=_w_response(model,f,*child);r1=_w_response(model,f,*newborn)
    siteobs={}
    for sites in product((0,1),repeat=2):
        block=val(0)
        for exts in product((0,1),repeat=2):
            mass=(_rat(model.extent_transition_by_site[sites[0]][oldext][exts[0]])*
                  _rat(model.extent_initial_by_site[sites[1]][exts[1]]))
            block=add(block,mul(val(mass),_c06_epoch1(model,profile,((r0,sites[0],exts[0]),(r1,sites[1],exts[1])))))
        siteobs[sites]=block
    total=val(0)
    for (event,part),mass in groups.items():
        together=part==((0,1),)
        sp=_mixed_pair_spatial(model,oldsite,f,together,r0,r1)
        block=interval_sum(mul(q,siteobs[sites]) for q,sites in zip(sp,product((0,1),repeat=2)))
        total=add(total,mul(val(mass),block))
    return _positive(total,'survivor/newborn source mixture')


def _pair_survivors(model,profile,f,oldsites,oldext,together,w0,w1):
    r0=_w_response(model,f,*w0);r1=_w_response(model,f,*w1)
    siteobs={}
    for sites in product((0,1),repeat=2):
        block=val(0)
        for exts in product((0,1),repeat=2):
            mass=(_rat(model.extent_transition_by_site[sites[0]][oldext[0]][exts[0]])*
                  _rat(model.extent_transition_by_site[sites[1]][oldext[1]][exts[1]]))
            block=add(block,mul(val(mass),_c06_epoch1(model,profile,((r0,sites[0],exts[0]),(r1,sites[1],exts[1])))))
        siteobs[sites]=block
    total=val(0)
    for (event,part),mass in _group_row(model,together).items():
        new_together=part==((0,1),)
        sp=_second_pair_spatial(model,oldsites,new_together,f,r0,r1)
        block=interval_sum(mul(q,siteobs[sites]) for q,sites in zip(sp,product((0,1),repeat=2)))
        total=add(total,mul(val(mass),block))
    return _positive(total,'pair survivor source mixture')


def _child_rectangle(model,parent_boxes,radius=Q(1,2)):
    """Parent-dependent 2D/4D Beta child rectangle with union/Chebyshev mass."""
    if radius not in (Q(1,2),Q(2,5)) or len(parent_boxes) not in (2,4):
        raise Refusal('D24AD2 unaudited conditional child rectangle')
    child=[];tails=[]
    for ax,(lo,hi) in enumerate(parent_boxes):
        row,tail,_=_conditional_moment_box(model,ax%2,lo,hi,radius)
        child.append(row);tails.append(tail)
    pmin=max(ZERO,ONE-sum(tails,ZERO))
    return tuple(x for box in child for x in box),pmin


def _conditional(full,inside,pmin):
    if not (ZERO<=pmin<=ONE and ZERO<full[0]<=full[1] and ZERO<inside[0]<=inside[1]):
        raise Refusal('D24AD2 invalid positive conditional Beta enclosure')
    lower=full[0]+pmin*max(ZERO,inside[0]-full[0])
    upper=full[1]-pmin*max(ZERO,full[1]-inside[1])
    if not ZERO<lower<=upper:raise Refusal('D24AD2 conditional rectangle contradiction')
    return outward((lower,upper))


def _cells(model,grid,entity_count):
    if grid not in (1,2,3,4,6,8) or not 0<entity_count<=2:
        raise Refusal('D24AD2 unsupported exact Beta grid')
    shapes=_shapes(model)
    mass=ZERO;out=[]
    for indices in product(range(grid),repeat=2*entity_count):
        cell,box=_joint_cell(shapes,indices,grid)
        mass+=cell;out.append((cell,tuple(box[4*i:4*i+4] for i in range(entity_count))))
    if mass!=ONE:raise Refusal('D24AD2 exact source Beta product mass != 1')
    return out


def certify_direct_c06(protocol,parent,*,initial_grid=1,late_grid=1,radius=Q(1,2)):
    """Integrate all ten source physical-history classes with exact Beta masses.

    All ten source histories are directly integrated with C06's own A-empty,
    B-unavailable positive interval likelihood. This case has no D24U
    C07 transport intersection; C06 has its own evidence normalization.
    """
    if not(type(initial_grid) is int and initial_grid in (1,2,3) and
           type(late_grid) is int and late_grid in (1,2,3)):
        raise Refusal('D24AD2 unsupported grid specification')
    model,profile,control,c07=_check_case_locked(protocol,parent)
    case=next((c for c in protocol['cases'] if c['id']==C06),None)
    if not case or case['observation_digest']!=OBS or case['change']!='mask' or case['change_value']!=[1,'B','unscheduled']:
        raise Refusal('D24AD2 C06 preregistration identity changed')
    if case['model_digest']!=c07['model_digest'] or case['profile_digest']!=c07['profile_digest'] or case['model']!=c07['model'] or case['profile']!=c07['profile']:
        raise Refusal('D24AD2 source model/profile changed')
    if case['epochs'][0]!=c07['epochs'][0]:
        raise Refusal('D24AD2 C06 source t0 changed')
    if digest(case['epochs'])!=OBS:raise Refusal('D24AD2 case observations changed')
    epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in case['epochs'])
    if len(epochs)!=2 or [x.status('A') for x in epochs]!=['SCHEDULED_MISSING','ACTIVE'] or [x.status('B') for x in epochs]!=['ACTIVE','UNAVAILABLE']:
        raise Refusal('D24AD2 source observation mask unavailable')
    if any(op.marks for op in epochs[1].epoch.opportunities):
        raise Refusal('D24AD2 source t1 must have no observed marks')
    if 'B' in epochs[1].scheduled_missing_sensors:
        raise Refusal('D24AD2 C06 B must not be scheduled-missing')
    original=tuple(SelectedGaussianEpoch.from_dict(x) for x in control['epochs'])
    pre=_pre(model,profile,original)  # Only t0 empty and immutable population coefficients reused.
    group=_group_mass(model,pre)
    b=model.group.base
    initial_field=tuple(map(_rat,b.field_initial));trans=tuple(tuple(map(_rat,r)) for r in b.field_transition)
    if any(v<=ZERO for v in initial_field) or any(v<=ZERO for row in trans for v in row):
        raise Refusal('D24AD2 source field-transition support changed')
    mixed_pop=tuple(_mixed_population(_rat(p),_rat(b.birth_rate),_rat(b.population_coupling)) for p in b.survival_by_site)
    surv=tuple(map(_rat,b.survival_by_site));eta=_rat(b.population_coupling)
    newgroup=_mixed_group_row(model)
    t1zero=_c06_epoch1(model,profile,())
    t0empty=pre['empty']
    sums={name:[ZERO,ZERO] for name in COUNT};terms={name:0 for name in COUNT}
    def collect(name,part):
        if not ZERO<=part[0]<=part[1]:raise Refusal('D24AD2 negative direct history term')
        sums[name][0]+=part[0];sums[name][1]+=part[1];terms[name]+=1

    # n0=0, k1=0,1,2. Full source field transitions, group/site/extent mixtures.
    field1=pre['field']
    for f1 in (0,1):
        collect('0_births_0_late',mul(mul(pre['pnone'],pre['pnone']),
            mul(t0empty,mul(val(field1[f1]),t1zero))))
    born_cells=_cells(model,late_grid,1)
    for mass,(w,) in born_cells:
        for f1 in (0,1):
            coeff=mul(mul(pre['pnone'],pre['pone']),mul(t0empty,val(field1[f1]*mass)))
            collect('0_births_1_late',mul(coeff,_newborn(model,profile,f1,w)))
    for mass,(w0,w1) in _cells(model,late_grid,2):
        for f1 in (0,1):
            coeff=mul(mul(pre['pnone'],pre['ptwo']),mul(t0empty,val(field1[f1]*mass)))
            collect('0_births_2_late',mul(coeff,_pair_newborn(model,profile,f1,w0,w1,group)))

    # n0=1: four mutually exclusive physical history classes; old singleton
    # inherits exactly one t0 site/extent, separate independent newborn Beta.
    @lru_cache(maxsize=16384)
    def singleton_child(f1,oldsite,oldext,parent):
        child,pmin=_child_rectangle(model,((parent[0],parent[1]),(parent[2],parent[3])),radius)
        full=_survivor(model,profile,f1,oldsite,oldext,(ZERO,ONE,ZERO,ONE))
        inner=_survivor(model,profile,f1,oldsite,oldext,child)
        return _conditional(full,inner,pmin)
    @lru_cache(maxsize=32768)
    def mixed_child(f1,oldsite,oldext,parent,newborn):
        child,pmin=_child_rectangle(model,((parent[0],parent[1]),(parent[2],parent[3])),radius)
        full=_mixed(model,profile,f1,oldsite,oldext,(ZERO,ONE,ZERO,ONE),newborn,newgroup)
        inner=_mixed(model,profile,f1,oldsite,oldext,child,newborn,newgroup)
        return _conditional(full,inner,pmin)
    for mass,(parent,) in _cells(model,initial_grid,1):
        for f0 in (0,1):
            r0=_w_response(model,f0,*parent)
            for oldsite in (0,1):
                sp=_spatial(model,r0,oldsite)
                pop=mixed_pop[oldsite]
                for oldext in (0,1):
                    pref=mul(val(mass*initial_field[f0]*_rat(model.extent_initial_by_site[oldsite][oldext])),
                             mul(sp,_t0_likelihood(model,profile,r0,oldsite,oldext)))
                    for f1 in (0,1):
                        coeff=mul(mul(pre['pone'],pref),val(trans[f0][f1]))
                        collect('1_births_extinct_no_late',mul(mul(coeff,pop['die_no_birth']),t1zero))
                        collect('1_births_survive_no_late',mul(mul(coeff,pop['survive_no_birth']),
                                                           singleton_child(f1,oldsite,oldext,parent)))
                        # Nested initial/newborn Beta product is exact conditional
                        # mass: parent and late newborn are independent at birth.
                        for bm,(newborn,) in born_cells:
                            extcoeff=mul(coeff,val(bm))
                            collect('1_births_extinct_1_late',mul(mul(extcoeff,pop['die_newborn']),
                                _newborn(model,profile,f1,newborn)))
                            collect('1_births_survive_1_late',mul(mul(extcoeff,pop['survive_newborn']),
                                mixed_child(f1,oldsite,oldext,parent,newborn)))

    # n0=2: t1 birth blocked by exact MAX_EVER_BORN=2. Both initial group
    # modes, all first sites/extents, both possible one-survivor identities,
    # field transition, second spatial and extent laws.
    @lru_cache(maxsize=16384)
    def pair_child(f1,sites,exts,together,p0,p1):
        boxes=((p0[0],p0[1]),(p0[2],p0[3]),(p1[0],p1[1]),(p1[2],p1[3]))
        ch,pmin=_child_rectangle(model,boxes,radius)
        full=_pair_survivors(model,profile,f1,sites,exts,together,(ZERO,ONE,ZERO,ONE),(ZERO,ONE,ZERO,ONE))
        inside=_pair_survivors(model,profile,f1,sites,exts,together,ch[:4],ch[4:])
        return _conditional(full,inside,pmin)
    for mass,(w0,w1) in _cells(model,initial_grid,2):
        for f0 in (0,1):
            r0=_w_response(model,f0,*w0);r1=_w_response(model,f0,*w1)
            for together,grp in ((False,group[0]),(True,group[1])):
                sp=_spatial_both(model,r0,r1,together)
                for si,sites in enumerate(product((0,1),repeat=2)):
                    popzero=_p_zero_given_pair(sites[0],sites[1],together,surv[sites[0]],surv[sites[1]],eta)
                    popone=tuple(_one_survivor_probability(surv[sites[0]],surv[sites[1]],together,eta,j) for j in (0,1))
                    poptwo=_both_survive(surv[sites[0]],surv[sites[1]],together,eta)
                    for exts in product((0,1),repeat=2):
                        ex=_rat(model.extent_initial_by_site[sites[0]][exts[0]])*_rat(model.extent_initial_by_site[sites[1]][exts[1]])
                        t0=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,exts)
                        prefix=mul(val(mass*initial_field[f0]*grp*ex),mul(sp[si],t0))
                        for f1 in (0,1):
                            coeff=mul(mul(pre['ptwo'],prefix),val(trans[f0][f1]))
                            collect('2_births_extinct_no_late',mul(mul(coeff,popzero),t1zero))
                            for survivor in (0,1):
                                parent=(w0,w1)[survivor]
                                child=singleton_child(f1,sites[survivor],exts[survivor],parent)
                                collect('2_births_one_survive_no_late',mul(mul(coeff,popone[survivor]),child))
                            collect('2_births_two_survive_no_late',mul(mul(coeff,poptwo),
                                pair_child(f1,sites,exts,together,w0,w1)))
    direct={}
    for name in COUNT:
        pair=outward(tuple(sums[name]));_positive(pair,name)
        direct[name]={'count':COUNT[name],
            'direct_lower_exact':str(pair[0]),'direct_upper_exact':str(pair[1]),
            'lower_exact':str(pair[0]),'upper_exact':str(pair[1]),
            'integration_type':'DIRECT_SOURCE_BETA_C06_A_EMPTY_B_UNSCHEDULED',
            'terms':terms[name]}
    bycount={k:[ZERO,ZERO] for k in (0,1,2)}
    for name,p in direct.items():
        k=p['count'];bycount[k][0]+=Q(p['lower_exact']);bycount[k][1]+=Q(p['upper_exact'])
    eL=sum((v[0] for v in bycount.values()),ZERO);eU=sum((v[1] for v in bycount.values()),ZERO)
    if not ZERO<eL<=eU:raise Refusal('D24AD2 exact positive evidence denominator failed')
    post={}
    for k in (0,1,2):
        L,U=bycount[k]
        low=L/(L+sum((v[1] for j,v in bycount.items() if j!=k),ZERO))
        up=U/(U+sum((v[0] for j,v in bycount.items() if j!=k),ZERO))
        post[str(k)]={'lower_exact':str(low),'upper_exact':str(up),'display':[float(low),float(up)]}
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',
        'mandatory_abstention':True,'source_case_id':C06,
        'source_model_sha256':case['model_digest'],'source_profile_sha256':case['profile_digest'],
        'source_observation_sha256':case['observation_digest'],
        'inherited_original_and_C06_TV_not_transferred':True,
        'source_full_history_partition':len(COUNT),'all_ten_histories_directly_integrated':True,
        'source_child_Beta_conditional_on_parent_rectangles':True,
        'source_second_epoch_A_observed_empty_B_UNSCHEDULED':True,
        'single_common_nuisance_per_epoch':True,
        'population_group_site_extent_field_dependencies_preserved':True,
        'initial_Beta_grid':initial_grid,'late_Beta_grid':late_grid,
        'conditional_child_Chebyshev_radius':str(radius),
        'history_intervals':direct,'count_evidence':{str(k):{'lower_exact':str(v[0]),'upper_exact':str(v[1])} for k,v in bycount.items()},
        'total_evidence_lower_exact':str(eL),'total_evidence_upper_exact':str(eU),
        'total_evidence_display':[float(eL),float(eU)],'terminal_count_posteriors':post,
        'new_case_q2_binary64_operation_allowance_derived':False,
        'new_joint_field_or_operational_claim':False,
        'historical_D9_archive_recovered':False}
