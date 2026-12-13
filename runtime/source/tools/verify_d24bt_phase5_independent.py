"""Separately assembled Phase5 structural-W box and source-op reviewer.

Uses frozen Phase4 elementary integer interval primitives but NOT Phase5
producer interval expressions. This is a second factor decomposition, not an
independent machine-level proof of native fsum/libm/SciPy.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from ffbbp.d24bt_phase4_controlled_factors import (
 I,S,ONE,ZERO,isum,exp_rational,exp_interval,gaussian_scalar,
 Refusal as ParentRefusal,q,fixed_model,
)
from ffbbp.d24bt_phase4_witnesses import cases

class Refusal(ValueError):pass
PROTO_SHA='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'
CODE_SHA='252fd19c4b3abe6f7e5be0d72b39fa1a7c31478c349696849aad6df976a01cb4'
TV={'C06_B1_unavailable_unscheduled':'0.14050131440316804',
    'C08_B1_shift_minus025':'0.2997277341396577'}
NAMES=('T0_NULL','T1_NULL','T0_SINGLE_LEFT','T1_SINGLE_RIGHT','T0_TWO_JOINED',
'T1_TWO_JOINED','T0_TWO_SPLIT','T1_TWO_SPLIT','T0_TWO_SHARED_SITE','T1_TWO_SHARED_SITE')


def _response_extrema(model,field):
    coeff=[q(x) for x in model.group.base.field_values[field]]
    return (sum((x for x in coeff if x<0),F(0)),sum((x for x in coeff if x>0),F(0)))


def _rategate(e):
    """Entire W unit-box rate multiplier from independent rational exponent endpoints."""
    a,b=e
    return I.bounds(exp_rational(a).rational()[0],exp_rational(b).rational()[1])


def _ref_epoch(model,profile,epoch,world):
    """Independent factorization: build per-sensor zero/one-mark PGF components."""
    ex=dict(world[1]);field=world[0][0];members=world[0][2]
    rlo,rhi=_response_extrema(model,field)
    v=q(model.field_return_gain)
    lo,hi=min(v*rlo,v*rhi),max(v*rlo,v*rhi)
    multiplier=_rategate((lo,hi))
    rho=q(profile.shared_state_probability)
    rows=[]
    for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        factors=[]
        for op in epoch.epoch.opportunities:
            mode=epoch.status(op.sensor_id)
            if mode=='UNAVAILABLE':
                if op.marks:raise Refusal('unavailable B source marked')
                continue
            p=profile.sensors[op.sensor_id];s=model.observation.sensors[op.sensor_id]
            gain=1+sign*q(p.relative_count_gain)
            origin=[(I.exact(gain*q(s['clutter_rate'])),q(s['clutter_mean'][0]),q(s['clutter_covariance'][0][0]))]
            for ident,site,_ in members:
                z=site*model.observation.E+ex[ident]
                rate=I.exact(gain*q(s['rates'][z]))*multiplier
                origin.append((rate,q(s['means'][z][0]),q(s['covariances'][z][0][0])))
            total=isum([r for r,_,_ in origin]).positive()
            void=exp_interval(I(-total.h,-total.l))
            if mode=='SCHEDULED_MISSING':
                if op.marks:raise Refusal('scheduled missing with mark')
                v=I.exact(1-q(p.report_nonempty))*(ONE-void)+I.exact(1-q(p.report_empty))*void
            elif mode=='ACTIVE':
                if not op.marks:v=void*I.exact(q(p.report_empty))
                else:
                    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Refusal('wrong original mark dimensionality')
                    y=q(op.marks[0][0]);bias=sign*q(p.mark_bias[0])
                    summed=isum([rate*gaussian_scalar(y,mu+bias,var) for rate,mu,var in origin])
                    v=void*I.exact(q(p.report_nonempty))*summed
            else:raise Refusal('unfrozen sensor status')
            factors.append(v.positive())
        # Keep shared sign until BOTH sensor factors have been multiplied.
        term=I.exact(prior)
        for fac in factors:term=term*fac
        rows.append(term)
    return isum(rows)


def _ref_spatial(model,old,world):
    m=model.group.base
    entities=world[0][2];groups=world[0][3];ids=tuple(e[0] for e in entities)
    site=tuple(e[1] for e in entities);field=world[0][0]
    n=len(entities);prev={} if old is None else {i:s for i,s,_ in old[0][2]}
    rlo,rhi=_response_extrema(model,field)
    raw={}
    for assigned in product((0,1),repeat=n):
        scalar=F(1);elo=ehi=F(0)
        for entity,new_site in zip(entities,assigned):
            ident=entity[0];src=(m.motion_transition[prev[ident]] if ident in prev else m.birth_site)
            scalar*=q(src[new_site])
            k=q(m.field_motion_gain)*(2*new_site-1)
            elo+=min(k*rlo,k*rhi);ehi+=max(k*rlo,k*rhi)
        if n==2 and assigned[0]==assigned[1]:
            joined=any(ids[0] in p and ids[1] in p for p in groups)
            z=q(m.group_motion_coupling if joined else m.nongroup_motion_coupling)
            elo+=z;ehi+=z
        mul=_rategate((elo,ehi))
        raw[assigned]=I.exact(scalar)*mul
    total=isum(raw.values()).positive()
    return raw[site].divide(total)


def inspect(root,case,cert):
    root=Path(root)
    src=root/'ffbbp/d24bt_phase4_controlled_factors.py'
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if (src.is_symlink() or not src.is_file() or sha256(src.read_bytes()).hexdigest()!=CODE_SHA or
        protocol.is_symlink() or not protocol.is_file() or sha256(protocol.read_bytes()).hexdigest()!=PROTO_SHA):
        raise Refusal('phase4 source or original protocol changed')
    if case not in TV:raise Refusal('unknown original C06/C08 case')
    model,p,epochs=fixed_model(root,case)
    for k,v in [('case',case),('schema','FFBBP_D24BT_PHASE5_FIXED_STRUCTURE_ALL_W_INTERVAL_V1'),
                ('claim','SOFT_ONLY'),('classification','PRIVATE'),('original_source_native_gate','NUMERIC_INCONCLUSIVE'),
                ('TV_original_Wfree_upper_unchanged',TV[case]),('witness_structural_worlds',10),
                ('witness_Janossy_W_box_enclosures',10),('witness_spatial_W_box_enclosures',8),
                ('all_possible_frozen_structural_worlds_covered',False),
                ('source_native_math_fsum_or_exp_rounding_certified',False),
                ('source_native_beta_ppf_or_child_W_formation_certified',False),
                ('original_full_native_history_numeric_certified',False),
                ('new_original_B001_B068_full_acceptances',0),
                ('complete_ten_original_history_factors_integrated',False)]:
        if cert.get(k)!=v:raise Refusal('scope/case/claim field changed: '+k)
    originals=cases();rows=cert.get('selected_structural_witnesses')
    if type(rows)!=list or len(rows)!=10:raise Refusal('missing ten full-W structural records')
    worst_diff=F(0)
    for j,((name,t,world,old),record) in enumerate(zip(originals,rows)):
        if record.get('key')!=NAMES[j] or record['key']!=name or record['epoch']!=t:
            raise Refusal('structural record order changed')
        if (record.get('target_count')!=len(world[0][2]) or
            record.get('field')!=world[0][0] or
            record.get('sites')!=[e[1] for e in world[0][2]] or
            record.get('extents')!=[e[1] for e in world[1]] or
            record.get('group_partition')!=[list(g) for g in world[0][3]] or
            record.get('phase4_pointwise_witness_contained') is not True or
            record.get('all_W_response_domain')!='[0,1]^(2*target_count) closed source envelope'):
            raise Refusal('forged source structural world descriptor')
        statuses={op.sensor_id:epochs[t].status(op.sensor_id) for op in epochs[t].epoch.opportunities}
        if record.get('original_case_sensor_statuses')!=statuses:raise Refusal('changed original schedule/mask')
        i=_ref_epoch(model,p,epochs[t],world)
        lower=F(record['controlled_all_W_Janossy_lower_exact'])
        upper=F(record['controlled_all_W_Janossy_upper_exact'])
        if not 0<lower<upper or lower>F(i.l,S)+F(1,2**145) or upper<F(i.h,S)-F(1,2**145):
            raise Refusal('independently assembled Janossy interval not enclosed')
        worst_diff=max(worst_diff,abs(lower-F(i.l,S)),abs(upper-F(i.h,S)))
        if world[0][2]:
            z=_ref_spatial(model,old,world)
            lo=F(record['controlled_all_W_spatial_lower_exact']);hi=F(record['controlled_all_W_spatial_upper_exact'])
            if not 0<lo<hi or lo>F(z.l,S)+F(1,2**145) or hi<F(z.h,S)-F(1,2**145):
                raise Refusal('independently assembled spatial interval not enclosed')
            worst_diff=max(worst_diff,abs(lo-F(z.l,S)),abs(hi-F(z.h,S)))
        elif (record['controlled_all_W_spatial_lower_exact'] is not None or
              record['controlled_all_W_spatial_upper_exact'] is not None):
            raise Refusal('null world cannot have spatial transition')
    if (cert.get('W_domain')!='CLOSED_[0,1]_BOX_CONTAINING_EVERY_ORIGINAL_CONTINUOUS_(0,1)_COORDINATE' or
        cert.get('W_boxes_all_fields_covered_for_these_ten_structural_worlds') is not True or
        cert.get('real_world_sensor_or_rights_or_operational_admission') is not False or
        cert.get('original_protocol_sha256')!=PROTO_SHA):
        raise Refusal('unsupported domain or source identity')
    caps=cert['RN64_elementary_two_product_one_sum_SHADOW_caps']
    for k,v in {'field_response_two_product_one_sum_shadow_absolute_error_upper_exact':F(1,2**51),
                'source_nuisance_gain_one_addition_absolute_error_upper_exact':F(1,2**53),
                'source_mark_bias_one_addition_absolute_error_upper_exact':F(1,2**53)}.items():
        if F(caps[k])!=v:raise Refusal('RN shadow operand cap changed')
    if caps.get('native_math_fsum_certified') is not False or caps.get('native_inverse_beta_quantile_or_continuous_parent_certified') is not False:
        raise Refusal('unsupported native or quantile promotion')
    return {'schema':'FFBBP_D24BT_PHASE5_SEPARATE_FORMULA_REVIEW_V1','classification':'PRIVATE',
      'claim':'SOFT_ONLY','case':case,'status':'PASS_SCOPED_ONLY',
      'fixed_structure_all_W_Janossy_formula_boxes_checked':10,
      'fixed_structure_all_W_spatial_formula_boxes_checked':8,
      'source_model_protocol_SHA256':PROTO_SHA,'source_phase4_interval_SHA256':CODE_SHA,
      'maximum_independent_interval_endpoint_gap_absolute_exact':str(worst_diff),
      'source_native_libm_fsum_scipy_quantile_guarantee':False,
      'full_original_history_normalized_numeric_gate':'NUMERIC_INCONCLUSIVE',
      'original_Wfree_count_TV_unchanged':TV[case],
      'independent_mathematical_expression_review_not_native_machine_proof':True}
