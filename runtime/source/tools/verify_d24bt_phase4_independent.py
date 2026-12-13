"""Separate existing 144-bit interval construction reviews 160-bit Phase4 witnesses.

Source/observation identity is locked separately; this reviewer imports neither
Phase4 factor evaluator nor its arithmetic. Its earlier directed-int arithmetic
constructs spatial potentials and Gaussian Janossy independently.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
import json
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.d24bt_phase4_witnesses import cases,SCHEMA,TV,canonical
from ffbbp.b017_build3g2_spatial_emission import reference_emission,reference_spatial,S as REF_SCALE

class Refusal(ValueError):pass

def _bounds(evidence):
    if not isinstance(evidence,list) or len(evidence)!=2:raise Refusal('malformed exact-rational witness bounds')
    a,b=map(F,evidence)
    if not F(0)<=a<=b:raise Refusal('invalid nonnegative numerical interval')
    return a,b

def inspect(root,case,cert):
    model,profile,epochs=source_inputs(Path(root),case)
    if cert.get('schema')!=SCHEMA or cert.get('case')!=case or cert.get('claim')!='SOFT_ONLY':raise Refusal('wrong case/witness claim')
    if cert.get('original_native_history_numeric_gate')!='NUMERIC_INCONCLUSIVE':raise Refusal('original native proof forged')
    if cert.get('original_Wfree_count_TV_upper_unchanged')!=TV[case]:raise Refusal('source count TV altered')
    if cert.get('source_factors_uniformly_enclosed_over_all_W') is not False or cert.get('native_libm_error_bound_proved') is not False:
        raise Refusal('false native/global promotion')
    items=cert.get('witnesses')
    if type(items) is not list or len(items)!=10 or cert.get('Janossy_witnesses')!=10 or cert.get('joint_spatial_witnesses')!=8:
        raise Refusal('expected exact 10 original case worlds')
    max_J=F(0);max_S=F(0);reviewed=0;spatial=0
    for actual,(key,t,world,old) in zip(items,cases()):
        if (actual.get('key'),actual.get('epoch'),actual.get('target_count'),actual.get('field'))!=(key,t,len(world[0][2]),world[0][0]):
            raise Refusal('world identity mismatch')
        if actual.get('sites')!=[x[1] for x in world[0][2]] or actual.get('partition')!=[list(g) for g in world[0][3]]:
            raise Refusal('world group/site changed')
        expected={op.sensor_id:epochs[t].status(op.sensor_id) for op in epochs[t].epoch.opportunities}
        if actual.get('selected_source_statuses')!=expected:raise Refusal('original source opportunity semantics changed')
        jlo,jhi=_bounds(actual.get('co_timed_Janossy_exact_real_interval'))
        oldi=reference_emission(model,profile,epochs[t],world)
        rlo,rhi=F(oldi[0],REF_SCALE),F(oldi[1],REF_SCALE)
        if not (jlo<=rhi and rlo<=jhi):raise Refusal('independent co-timed Janossy failed interval intersection')
        max_J=max(max_J,jhi-jlo);reviewed+=1
        if world[0][2]:
            slo,shi=_bounds(actual.get('joint_spatial_exact_real_interval'))
            orig_ids=tuple(e[0] for e in world[0][2]);weights=tuple(e[2] for e in world[0][2])
            witness=reference_spatial(model,old[0] if old else None,orig_ids,world[0][3],world[0][0],weights)
            source=witness[tuple(e[1] for e in world[0][2])]
            if not (slo<=F(source[1],REF_SCALE) and F(source[0],REF_SCALE)<=shi):
                raise Refusal('independent spatial Gibbs ratio failed interval intersection')
            if actual.get('spatial_row_sum_encloses_1') is not True:raise Refusal('normalizer not audited')
            max_S=max(max_S,shi-slo);spatial+=1
        else:
            if actual.get('joint_spatial_exact_real_interval') is not None:raise Refusal('spurious zero-target spatial result')
    if reviewed!=10 or spatial!=8:raise Refusal('incomplete witness coverage')
    if str(max_J)!=cert.get('max_observed_pointwise_Janossy_interval_width_exact') or str(max_S)!=cert.get('max_observed_pointwise_spatial_interval_width_exact'):
        raise Refusal('claimed width not reproduced')
    return {'schema':'FFBBP_D24BT_PHASE4_INDEPENDENT_POINTWISE_REVIEW_V1',
       'case':case,'status':'PASS_SCOPED_ONLY','classification':'PRIVATE','claim':'SOFT_ONLY',
       'independent_source':'b017_build3g2_spatial_emission.py',
       'separate_144bit_directed_interval_engine':True,
       'witnesses_checked':reviewed,'spatial_witnesses_checked':spatial,
       'max_Janossy_interval_width_exact':str(max_J),'max_spatial_interval_width_exact':str(max_S),
       'case_B_second_opportunity':epochs[1].status('B'),
       'original_native_exp_log_gaussian_fsum_certified':False,
       'original_inverse_beta_child_weight_certified':False,
       'original_full_history_numeric_certified':False,
       'source_global_W_integral_certified':False,
       'original_native_history_gate':'NUMERIC_INCONCLUSIVE',
       'source_count_TV_unchanged':TV[case],
       'other_case_statistically_independent':False,
       'note':'An independently designed mathematical interval construction cross-encloses 160-bit pointwise values; not a substitute for native instruction-level numerical analysis.'}
