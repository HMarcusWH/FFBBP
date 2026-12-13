"""D24BT Phase 5: controlled spatial/Janossy enclosures over entire W boxes.

Intervals enclose the exact-real evaluation of ORIGINAL binary64-literal source
coefficients for fixed original discrete structural worlds, uniformly over each
response coordinate W in the CLOSED unit interval. This contains every
admitted continuous W in (0,1). Uses D24BT Phase4 directed rational
machinery, not native libm. No claim of original native math.fsum/exp/Gaussian
or scipy.special.betaincinv numerical correctness.

The elementary RN64 operand-formation lemma applies to a separately defined
2-product/1-sum correctly-rounded SHADOW, not CPython math.fsum. Inputs W must
be already binary64. It does not bound inverse-Beta child-weight errors.
PRIVATE / SOFT_ONLY / NUMERIC_INCONCLUSIVE.
"""
from __future__ import annotations
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from itertools import product
from .d24bt_phase4_controlled_factors import (
 I,S,ZERO,ONE,q,isum,exp_interval,gaussian_scalar,
 CASES,SOURCE_SHA,Refusal,fixed_model,
)

PHASE4_OWNER='ffbbp/d24bt_phase4_controlled_factors.py'
PHASE4_SHA='252fd19c4b3abe6f7e5be0d72b39fa1a7c31478c349696849aad6df976a01cb4'
WBOX=((F(0),F(1)),(F(0),F(1)))
CLAIM='PRIVATE_SOFT_ONLY_CONTROLLED_ALL_W_BOXES_NOT_ORIGINAL_NATIVE_NUMERIC_ERROR'
SCHEMA='FFBBP_D24BT_PHASE5_FIXED_STRUCTURE_ALL_W_INTERVAL_V1'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}


def frozen(root,case):
    p=Path(root)/PHASE4_OWNER
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=PHASE4_SHA:
        raise Refusal('phase4 rational arithmetic owner not preserved')
    m,pr,epochs=fixed_model(root,case)
    if tuple(tuple(q(x) for x in row) for row in m.group.base.field_values)!=(
      (F(-1),F(1,2)),(F(3,4),F(-1,2))):
        raise Refusal('changed source field-response coefficients')
    if q(m.field_return_gain)!=F(1,4):raise Refusal('changed selected target-rate field gain')
    if tuple((epochs[t].status('A'),epochs[t].status('B')) for t in (0,1))!= (
       ('SCHEDULED_MISSING','ACTIVE'),('ACTIVE','UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')):
        raise Refusal('changed source opportunity semantics')
    return m,pr,epochs


def closed_response_box(model,field,box=WBOX):
    coeffs=model.group.base.field_values[field]
    if len(box)!=2 or any(len(r)!=2 or not F(0)<=q(r[0])<=q(r[1])<=F(1) for r in box):
        raise Refusal('response W rectangle must lie in [0,1]^2')
    lows=[];highs=[]
    for c,(a,b) in zip(coeffs,box):
        p=q(c)*q(a);r=q(c)*q(b)
        lows.append(min(p,r));highs.append(max(p,r))
    return I.bounds(sum(lows,F(0)),sum(highs,F(0)))


def allw_spatial(model,old,world,boxes=None):
    """All W in supplied boxes, fixed original IDs/sites/groups/field and old sites.

    All four joint site assignments are enumerated for two objects. Common
    W-dependence is conservatively relaxed between numerator and denominator.
    """
    model.validate_world(world)
    if old is not None:model.validate_world(old)
    core=world[0];field=core[0];current=core[2]
    n=len(current)
    if n not in (1,2):raise Refusal('spatial box only for 1 or 2 entities')
    boxes=tuple(WBOX for _ in current) if boxes is None else tuple(boxes)
    if len(boxes)!=n:raise Refusal('one W box per entity required')
    prev={} if old is None else {i:s for i,s,_ in old[0][2]}
    ids=tuple(e[0] for e in current);site=tuple(e[1] for e in current)
    base=model.group.base
    if base.site_count!=2:raise Refusal('only frozen two-site source')
    responses=[closed_response_box(model,field,bx) for bx in boxes]
    unnormalized={}
    for assigned in product(range(2),repeat=n):
        factor=F(1);exponent=ZERO
        for (ident,_,_),j,resp in zip(current,assigned,responses):
            row=base.motion_transition[prev[ident]] if ident in prev else base.birth_site
            prob=q(row[j])
            if prob<=0:raise Refusal('nonpositive original site assignment prior')
            factor*=prob
            exponent=exponent+I.exact(q(base.field_motion_gain)*(2*j-1))*resp
        if n==2 and assigned[0]==assigned[1]:
            joined=any(ids[0] in part and ids[1] in part for part in core[3])
            exponent=exponent+I.exact(q(base.group_motion_coupling if joined else base.nongroup_motion_coupling))
        unnormalized[assigned]=I.exact(factor)*exp_interval(exponent).positive()
    denominator=isum(unnormalized.values()).positive()
    rows={k:v.divide(denominator).positive() for k,v in unnormalized.items()}
    if sum(v.l for v in rows.values())>S or sum(v.h for v in rows.values())<S:
        raise Refusal('spatial normalization certificate excludes 1')
    return rows[site],rows


def allw_epoch(model,profile,epoch,world,boxes=None):
    """Exact-real all-W interval for selected zero/one-mark shared-sign Janossy.

    The nuisance sign is marginalized OUTSIDE the product of A/B factors.
    This is not a direct evaluation of native Python fsum/exp/gaussian.
    """
    model.validate_world(world)
    entries=world[0][2];n=len(entries)
    if n>2:raise Refusal('only original at-most-two entity source')
    boxes=tuple(WBOX for _ in entries) if boxes is None else tuple(boxes)
    if len(boxes)!=n:raise Refusal('W box count mismatch')
    if model.observation.M!=1 or model.observation.E!=2 or len(epoch.epoch.opportunities)!=2:
        raise Refusal('source scalar-mark two-sensor contract changed')
    f=world[0][0];ex=dict(world[1]);rho=q(profile.shared_state_probability)
    if not 0<rho<1:raise Refusal('shared-nuisance prior outside admissible support')
    rho_weights=((0,F(1)-rho),(-1,rho/2),(1,rho/2))
    responses=[closed_response_box(model,f,bx) for bx in boxes]
    sign_terms=[]
    for sign,mass in rho_weights:
        factor=I.exact(mass)
        for opportunity in epoch.epoch.opportunities:
            mode=epoch.status(opportunity.sensor_id)
            if mode=='UNAVAILABLE':
                if opportunity.marks:raise Refusal('unavailable opportunity has marks')
                continue
            if mode not in ('ACTIVE','SCHEDULED_MISSING'):
                raise Refusal('invalid original opportunity mode')
            p=profile.sensors[opportunity.sensor_id]
            spec=model.observation.sensors[opportunity.sensor_id]
            gain=F(1)+sign*q(p.relative_count_gain)
            if gain<=0:raise Refusal('nonpositive nuisance rate multiplier')
            rates=[I.exact(gain*q(spec['clutter_rate']))]
            origins=[(q(spec['clutter_mean'][0]),q(spec['clutter_covariance'][0][0]))]
            for (ident,site,_),resp in zip(entries,responses):
                z=site*model.observation.E+ex[ident]
                rate=I.exact(gain*q(spec['rates'][z]))*exp_interval(I.exact(q(model.field_return_gain))*resp)
                rates.append(rate.positive())
                origins.append((q(spec['means'][z][0]),q(spec['covariances'][z][0][0])))
            total=isum(rates).positive()
            void=exp_interval(I(-total.h,-total.l)).positive()
            if mode=='SCHEDULED_MISSING':
                if opportunity.marks:raise Refusal('scheduled missing return must be integrated out')
                part=I.exact(F(1)-q(p.report_nonempty))*(ONE-void)+I.exact(F(1)-q(p.report_empty))*void
            elif not opportunity.marks:
                part=I.exact(q(p.report_empty))*void
            else:
                if len(opportunity.marks)!=1 or len(opportunity.marks[0])!=1:
                    raise Refusal('outside original at-most-one scalar-mark support')
                y=q(opportunity.marks[0][0]);bias=sign*q(p.mark_bias[0])
                intensities=isum([r*gaussian_scalar(y,mu+bias,var) for r,(mu,var) in zip(rates,origins)])
                part=I.exact(q(p.report_nonempty))*void*intensities
            factor=factor*part.positive()
        sign_terms.append(factor)
    return isum(sign_terms).positive()


def elementary_rn64_shadow_caps(model,profile):
    """Exact rational global sup bounds under IEEE RN for a 2-product+sum SHADOW.

    Not proof of CPython math.fsum, libm exp/log, SciPy inverse Beta or of
    native W values being close to ideal Beta-quantile real numbers.
    """
    for field in (0,1):
        if any(abs(q(c))>1 for c in model.group.base.field_values[field]):
            raise Refusal('field coeff outside RN64 product lemma')
    for pr in profile.sensors.values():
        if not 0<=q(pr.relative_count_gain)<=F(7,20):raise Refusal('gain outside RN proof')
        if abs(q(pr.mark_bias[0]))>F(1,4):raise Refusal('mark bias outside RN proof')
    if q(model.field_return_gain)!=F(1,4) or not 0<=q(model.group.base.field_motion_gain)<=F(1,4):
        raise Refusal('field exponent coefficient outside RN proof')
    # For |c*w|<=1, one rounded multiplication contributes <=2^-53.
    # For exact sum magnitude <=2, rounded addition contributes <=2^-52.
    # Thus controlled 2-multiplication + RN addition error <=2^-51.
    per_product=F(1,2**53);per_sum=F(1,2**52)
    resp=2*per_product+per_sum
    # Subsequent single multiplication |gain*r| <= 1/2 + tiny:
    # use a deliberately looser source-independent absolute 2^-53 bound.
    epoch_field=q(model.field_return_gain)*resp+F(1,2**53)
    motion_field=q(model.group.base.field_motion_gain)*resp+F(1,2**53)
    if not resp<=F(1,2**51) or not epoch_field<=F(1,2**52) or not motion_field<=F(1,2**52):
        raise Refusal('RN shadow operand cap not established')
    return {'field_response_two_product_one_sum_shadow_absolute_error_upper_exact':str(resp),
       'target_return_exponent_shadow_absolute_error_upper_exact':str(epoch_field),
       'spatial_field_exponent_shadow_absolute_error_upper_exact':str(motion_field),
       'source_nuisance_gain_one_addition_absolute_error_upper_exact':str(F(1,2**53)),
       'source_mark_bias_one_addition_absolute_error_upper_exact':str(F(1,2**53)),
       'response_input':'already_binary64_W_values_only',
       'arithmetic':'two_IEEE_RN64_products_plus_one_IEEE_RN64_addition_SHADOW',
       'native_math_fsum_certified':False,
       'native_math_exp_log_gaussian_certified':False,
       'native_inverse_beta_quantile_or_continuous_parent_certified':False}
