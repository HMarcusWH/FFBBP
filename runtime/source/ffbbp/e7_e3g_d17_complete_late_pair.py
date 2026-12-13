"""D17 complete late TWO-newborn physical history, all discrete configurations.

Pinned E7/E3/G: zero entities first epoch, exactly 2 births second epoch.
Exact-rational outward enclosures: t1 field mixture, both B016 groups,
4 site pairs, 4 extent pairs, TWO 2D initial independent Beta weights,
Gaussian/Poisson shared nuisance. Not surviving pairs or a full posterior.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from .common import Refusal,digest
from .e7_e3g_d16_late_birth import _admit_late,_pre,_shapes,_joint_cell
from .e7_e3g_d14_adaptive_stratum import _w_response,_rate
from .e7_e3g_d_gaussian_interval import val,add,sub,mul,div,exp_interval,_rat,gaussian_density
from .e7_e3g_d_quantile_temporal import ideal_gauss_node_interval,exact_inverse_beta_bracket
from .continuous_influence import _base_stub

SCHEMA='FFBBP_D17_COMPLETE_LATE_TWO_NEWBORNS_EXACT_BETA_CELLS_V1'


@lru_cache(maxsize=16384)
def _exp_certified(lo,hi):
    # Exponent endpoints rounded OUTWARD before exact-rational exp enclosures.
    # This both remains mathematically valid and makes expensive Taylor bounds
    # reusable across cells (coarsening affects precision, never inclusion).
    return exp_interval((_snap_outward(lo,den=10**12),
                         _snap_outward(hi,True,den=10**12)))


def _snap_outward(x,upper=False,den=10**30):
    if upper:return Q(-((-x.numerator*den)//x.denominator),den)
    return Q((x.numerator*den)//x.denominator,den)


def _group_mass(model,pre):
    b=model.group.base
    src=b.group_kernel(_base_stub(model.group,None),(0,1))
    if len(src)!=2 or {(e,part) for e,part,_ in src}!={
      ('STAY',((0,),(1,))),('MERGE',((0,1),))}:
        raise Refusal('D17 group support must be exactly separate STAY and merged pair')
    a,beta,c=(_rat(v) for v in b.group_event_weights)
    total=a+beta+c
    separate=(a+beta)/total
    merged=c/total
    if not (0<separate<1 and 0<merged<1 and separate+merged==1):
        raise Refusal('D17 invalid ideal-real group masses')
    for event,group,p in src:
        expected=separate if event=='STAY' else merged
        if abs(_rat(p)-expected)>Q(1,10**12):
            raise Refusal('D17 source group kernel parity failure')
    if separate!=pre['stay_group']:
        raise Refusal('D17 differs from D16 frozen group probability')
    return separate,merged


def _spatial_both(model, r0, r1, together):
    b=model.group.base
    h=_rat(b.field_motion_gain)
    couple=_rat(b.group_motion_coupling if together else b.nongroup_motion_coupling)
    raw=[]
    for s0,s1 in product((0,1),repeat=2):
        a0=h*(2*s0-1);a1=h*(2*s1-1)
        lo=a0*(r0[0] if a0>=0 else r0[1])+a1*(r1[0] if a1>=0 else r1[1])
        hi=a0*(r0[1] if a0>=0 else r0[0])+a1*(r1[1] if a1>=0 else r1[0])
        if s0==s1:
            lo+=couple;hi+=couple
        raw.append(mul(val(_rat(b.birth_site[s0])*_rat(b.birth_site[s1])),
                   _exp_certified(lo,hi)))
    total=val(0)
    for v in raw:total=add(total,v)
    if total[0]<=0:raise Refusal('D17 site normalizer not positive')
    result=[]
    for z in raw:
        p=div(z,total)
        result.append((max(Q(0),p[0]),min(Q(1),p[1])))
    if any(x[0]>x[1] for x in result) or not sum((p[0] for p in result),Q(0))<=1<=sum((p[1] for p in result),Q(0)):
        raise Refusal('D17 conditional spatial probabilities not normalized/enclosed')
    return tuple(result)


def _mark_constants(model,profile):
    c={}
    for sign in (0,-1,1):
        bp=profile.sensors['B'];blaw=model.observation.sensors['B']
        bias=sign*_rat(bp.mark_bias[0]); mark=Q(1,4)
        c[(sign,'clutter')]=gaussian_density(mark,_rat(blaw['clutter_mean'][0])+bias,
                                             _rat(blaw['clutter_covariance'][0][0]))
        for site,ext in product((0,1),repeat=2):
            idx=site*model.observation.E+ext
            c[(sign,site,ext)]=gaussian_density(mark,_rat(blaw['means'][idx][0])+bias,
                                                 _rat(blaw['covariances'][idx][0][0]))
    return c


def _double_mark(model,profile,rs,sites,exts,exps,gaussian):
    rho=_rat(profile.shared_state_probability)
    out=val(0)
    for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if prob==0:continue
        factors=[]
        for src in ('A','B'):
            prm=profile.sensors[src];law=model.observation.sensors[src]
            gain=1+sign*_rat(prm.relative_count_gain)
            if gain<=0:raise Refusal('D17 shared nuisance intensity must be positive')
            clutter=gain*_rat(law['clutter_rate'])
            targets=tuple(mul(val(gain*_rate(model,src,site,ext)),exps[j])
                         for j,(site,ext) in enumerate(zip(sites,exts)))
            intensity=add(val(clutter),add(targets[0],targets[1]))
            void=_exp_certified(-intensity[1],-intensity[0])
            if src=='A':
                factors.append(mul(val(_rat(prm.report_empty)),void))
            else:
                mark=add(mul(val(clutter),gaussian[(sign,'clutter')]),
                         add(mul(targets[0],gaussian[(sign,sites[0],exts[0])]),
                             mul(targets[1],gaussian[(sign,sites[1],exts[1])])))
                factors.append(mul(val(_rat(prm.report_nonempty)),mul(void,mark)))
        out=add(out,mul(val(prob),mul(*factors)))
    if out[0]<=0:raise Refusal('D17 positive two-target Janossy required')
    return out


def _full_integrand(model,profile,pre,group,gaussian,box0,box1):
    total=val(0)
    extent=pre['extent']
    for field in (0,1):
        r0=_w_response(model,field,*box0)
        r1=_w_response(model,field,*box1)
        gain=_rat(model.field_return_gain)
        exps=(_exp_certified(gain*r0[0],gain*r0[1]),
              _exp_certified(gain*r1[0],gain*r1[1]))
        # Conditional observations do not depend on group membership once
        # field/physical site/extent/individual W are held fixed.
        site_obs=[]
        for sites in product((0,1),repeat=2):
            mix=val(0)
            for exts in product((0,1),repeat=2):
                mass=extent[sites[0]][exts[0]]*extent[sites[1]][exts[1]]
                L=_double_mark(model,profile,(r0,r1),sites,exts,exps,gaussian)
                mix=add(mix,mul(val(mass),L))
            site_obs.append(mix)
        field_sum=val(0)
        for together,gmass in ((False,group[0]),(True,group[1])):
            sitesprob=_spatial_both(model,r0,r1,together)
            group_sum=val(0)
            for p,o in zip(sitesprob,site_obs):
                group_sum=add(group_sum,mul(p,o))
            field_sum=add(field_sum,mul(val(gmass),group_sum))
        total=add(total,mul(val(pre['field'][field]),field_sum))
    return mul(mul(pre['pnone'],pre['ptwo']),mul(pre['empty'],total))


def _q2_nodes(model):
    rows=[]
    for a,b in model.group.beta_initial:
        row=[]
        for i in (0,1):
            u=ideal_gauss_node_interval(2,i)
            raw=exact_inverse_beta_bracket(a,b,u[0],u[1],steps=80)
            # Round OUTWARD to rational decimal endpoints: interval remains
            # rigorous and avoids huge rational growth in exp enclosures.
            den=10**18
            L=(raw[0].numerator*den//raw[0].denominator)
            H=-((-raw[1].numerator*den)//raw[1].denominator)
            lo,hi=Q(L,den),Q(H,den)
            if not Q(0)<lo<=hi<Q(1):raise Refusal('D17 snapped Beta bracket invalid')
            row.append((lo,hi))
        rows.append(row)
    return rows


def certify_complete_late_pair(model,profile,epochs,*,grid=1,include_ideal_q2=False):
    if type(grid) is not int or grid not in (1,2,3,4):
        raise Refusal('D17 bounded 4D rational sqrt-W grids 1..4 only')
    if type(include_ideal_q2) is not bool:
        raise Refusal('D17 q2 control must be bool')
    _admit_late(model,profile,epochs)
    pre=_pre(model,profile,epochs)
    group=_group_mass(model,pre)
    gaussian=_mark_constants(model,profile)
    shapes=_shapes(model)
    low=high=mass=Q(0)
    for indices in product(range(grid),repeat=4):
        weight,box=_joint_cell(shapes,indices,grid)
        bound=_full_integrand(model,profile,pre,group,gaussian,box[:4],box[4:])
        mass+=weight
        low+=_snap_outward(weight*bound[0]);high+=_snap_outward(weight*bound[1],True)
    if mass!=1 or not Q(0)<low<=high:raise Refusal('D17 exact Beta cells/likelihood invalid')
    ans={'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_INCOMPLETE_HISTORY_BUDGET',
      'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
      'observations_sha256':digest([e.to_dict() for e in epochs]),
      'physical_history':'zero first-epoch births, exactly TWO second-epoch births, no survivors',
      'group_events':['STAY separate pair','MERGE pair'],
      'f1_field_support':2,'site_pair_support':4,'extent_pair_support':4,
      'four_beta_coordinates_initial_exact_cell_law':True,'grid':grid,
      'beta_cell_count':grid**4,'full_beta_mass_exact':str(mass),
      'continuous_density_lower_exact':str(low),'continuous_density_upper_exact':str(high),
      'continuous_density_lower_display':float(low),'continuous_density_upper_display':float(high),
      'all_two_late_newborn_field_group_site_extent_configs_certified':True,
      'two_survivors_or_mixed_survivor_newborn_histories_certified':False,
      'complete_continuous_W_model_q2_bias_certified':False,
      'complete_continuous_W_posterior_certified':False,
      'physical_sensors_or_operational_qualified':False,'mandatory_abstention':True}
    if include_ideal_q2:
        nodes=_q2_nodes(model)
        qlo=qhi=Q(0)
        for choices in product((0,1),repeat=4):
            box=tuple(v for j,c in enumerate(choices) for v in nodes[j%2][c])
            iv=_full_integrand(model,profile,pre,group,gaussian,box[:4],box[4:])
            qlo+=iv[0]/16;qhi+=iv[1]/16
        if not 0<qlo<=qhi:raise Refusal('D17 ideal finite q2 invalid')
        err=max(qhi-low,high-qlo)
        ans.update(ideal_q2_density_lower_exact=str(qlo),ideal_q2_density_upper_exact=str(qhi),
            complete_late_pair_continuous_vs_ideal_q2_error_upper_exact=str(err))
    return ans
