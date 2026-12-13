"""E7-S8-H: scoped actual-S5 source-real uncertainty across up to four epochs.

Additive to immutable post2.dev35. Nonnegative outward fixed-point inclusion
plus nested deterministic rectangle refinement. Handles either ONE nuisance vector
shared across all epochs, or separately bounded, exogenously supplied epochwise
vectors. No stochastic/drifting nuisance-parameter law is asserted, nor physical
calibration, nor binary64 rounding certification. Always ABSTAIN.

A structural exact prior-odds reduction is used ONLY when all five physical
opportunities are unscheduled at every epoch: the physical HMM sums to 1 under
all seven families and the common nuisance HMM factor cancels in class odds.
"""
from __future__ import annotations
from fractions import Fraction as Q
from dataclasses import dataclass
import hashlib,json
from pathlib import Path
from .common import Refusal
from .e7_s7_s5_nonalias import check_nominal_parameters
from .e7_s7_d_temporal import (
    FAMILIES, SCALE, ZERO, ONE, states, plus, times, q_interval, outside,
    _cal_prior, _cal_transition, _forward,
)
from .e7_s8_f_parameter_envelope import PARAM_KEYS, parse_box, Interval
from .e7_s8_g_source_envelope import (
    _validated_records, _calibration_emission, _physical_signal_emission,
    _box_fixed, check_pinned_code as check_legacy_pinned_code,
)

SCHEMA='FFBBP_E7_S8_H_SOURCE_REAL_TEMPORAL_NUISANCE_ENVELOPE_V1'
SOURCE_G_SHA256='4cd937ae1fec8dc6ff3529cdf461e6718d0e3a439b10ead9f133831a88e0baed'
CAP_EPOCHS=4
CAP_LEAVES=32
FIELD=('physical_field','field_plus_interaction')


def check_pinned_code():
    check_legacy_pinned_code()
    from . import e7_s8_g_source_envelope as ancestor
    got=hashlib.sha256(Path(ancestor.__file__).read_bytes()).hexdigest()
    if got != SOURCE_G_SHA256:raise Refusal('S8H frozen dev35 source code identity changed')
    check_nominal_parameters()
    return True


def _records(raw):
    if type(raw) is not list or not (1 <= len(raw) <= CAP_EPOCHS):
        raise Refusal('S8H supported physical epoch horizon is 1..4')
    marks=[]
    for t,item in enumerate(raw):
        if type(item) is not dict or type(item.get('epoch')) is not int or item['epoch']!=t:
            raise Refusal('S8H epochs must be consecutive exact source records')
        # The original S8-G source validation is preserved rather than edited.
        clone=dict(item);clone['epoch']=0
        marks.extend(_validated_records([clone]))
    return tuple(marks)


def _positive_box(raw):
    box=parse_box(raw)
    for name in PARAM_KEYS[1:]:
        b=box[name]
        if not Q(0)<b.lo<=b.hi<Q(1):
            raise Refusal('S8H strict interior declared reporting support needed')
    return box


def _parse_uncertainty(source, epochs):
    if type(source) is not dict or type(source.get('mode')) is not str:
        raise Refusal('S8H explicit shared/epochwise uncertainty mode required')
    if source['mode']=='SHARED':
        if set(source)!={'mode','parameter_box'}:
            raise Refusal('S8H unknown shared nuisance fields')
        return 'SHARED',(_positive_box(source['parameter_box']),)
    if source['mode']=='EPOCHWISE':
        if set(source)!={'mode','parameter_boxes'} or type(source['parameter_boxes']) is not list or len(source['parameter_boxes'])!=epochs:
            raise Refusal('S8H one pinned five-parameter box per physical epoch required')
        return 'EPOCHWISE',tuple(_positive_box(b) for b in source['parameter_boxes'])
    raise Refusal('S8H unsupported nuisance temporal mode')


def _calibration_only_forward(profiles):
    """Exact structural source simplification: normalized physical law integrates 1."""
    cal0=_cal_prior();tc=_cal_transition()
    alpha=[times(cal0[g],profiles[0][g]) for g in range(18)]
    for profile in profiles[1:]:
        alpha=[times(plus(*(times(alpha[gg],tc[gg][g]) for gg in range(18))),profile[g]) for g in range(18)]
    return plus(*alpha)


def _evidence(marks, fixed_profiles):
    if len(marks)!=len(fixed_profiles):raise Refusal('S8H missing temporal nuisance box')
    calibration=tuple(_calibration_emission(row,b) for row,b in zip(marks,fixed_profiles))
    if all(all(x is None for x in row[:5]) for row in marks):
        # True law common to every family, not merely similar float values.
        value=_calibration_only_forward(calibration)
        return {k:value for k in FAMILIES},True
    result={}
    for family in FAMILIES:
        state_list=states(family)
        emit=[]
        for t,row in enumerate(marks):
            physical=tuple(tuple(_physical_signal_emission(family,s,g,row) for g in range(18)) for s in state_list)
            emit.append(tuple(tuple(times(physical[s][g],calibration[t][g]) for g in range(18)) for s in range(len(state_list))))
        result[family]=_forward(family,tuple(emit))
    return result,False


def _class_bounds(family):
    f=plus(*(family[k] for k in FIELD))
    non=plus(*(family[k] for k in FAMILIES if k not in FIELD))
    if f[0]+non[0]<=0:
        raise Refusal('S8H cannot prove common ideal-real evidence strictly positive')
    lower=f[0]*SCALE//(f[0]+non[1])
    upper=-((-f[1]*SCALE)//(f[1]+non[0]))
    return (max(0,lower),min(SCALE,upper))


def _split(boxes):
    """Split a single widest coordinate, preserving EXACT union of current cell."""
    candidates=[(box[name].hi-box[name].lo,-i,-j,i,name)
                for i,box in enumerate(boxes) for j,name in enumerate(PARAM_KEYS)]
    width,_,_,i,name=max(candidates)
    if width==0:return None
    half=(boxes[i][name].lo+boxes[i][name].hi)/2
    left=[dict(b) for b in boxes];right=[dict(b) for b in boxes]
    left[i][name]=Interval(boxes[i][name].lo,half)
    right[i][name]=Interval(half,boxes[i][name].hi)
    return tuple(left),tuple(right)


def _score(marks,mode,boxes):
    fixed=tuple(_box_fixed(boxes[0] if mode=='SHARED' else boxes[t]) for t in range(len(marks)))
    family,calonly=_evidence(marks,fixed)
    if family['equiv_field']!=family['equiv_sensor']:
        raise Refusal('S8H original mechanism alias equality violated')
    if calonly:
        classprob=q_interval(Q(2,7))
    else:
        classprob=_class_bounds(family)
    return family,classprob,calonly


def _rollup(scored):
    families={k:(min(s[0][k][0] for s in scored),max(s[0][k][1] for s in scored)) for k in FAMILIES}
    field=(min(s[1][0] for s in scored),max(s[1][1] for s in scored))
    return families,field


def certificate(payload):
    if type(payload) is not dict or set(payload)!={'records','uncertainty','max_leaves'}:
        raise Refusal('S8H exact top-level schema required; oracle fields forbidden')
    marks=_records(payload['records'])
    mode,initial=_parse_uncertainty(payload['uncertainty'],len(marks))
    max_leaves=payload['max_leaves']
    if type(max_leaves) is not int or not 1<=max_leaves<=CAP_LEAVES:
        raise Refusal('S8H certified leaf budget is 1..32')
    check_pinned_code()
    leaves=[initial]
    scores=[_score(marks,mode,initial)]
    while len(leaves)<max_leaves:
        # A deterministic nested refinement: each step replaces ONE cell by
        # two subcells. Its interval image cannot widen the previous union.
        choices=[]
        for idx,leaf in enumerate(leaves):
            width=max(b[n].hi-b[n].lo for b in leaf for n in PARAM_KEYS)
            posterior_gap=scores[idx][1][1]-scores[idx][1][0]
            if width>0:choices.append((posterior_gap,width,-idx,idx))
        if not choices:break
        idx=max(choices)[-1]
        halves=_split(leaves[idx]);assert halves is not None
        leaves[idx:idx+1]=[halves[0],halves[1]]
        scores[idx:idx+1]=[_score(marks,mode,halves[0]),_score(marks,mode,halves[1])]
    family,posterior=_rollup(scores)
    empty_phys=all(all(x is None for x in row[:5]) for row in marks)
    status='EXACT_CALIBRATION_ONLY_PRIOR_ODDS_2_OF_7' if empty_phys else 'RIGOROUS_SOURCE_REAL_TEMPORAL_ASSUMED_BOX_ENCLOSURE'
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    return {
       'schema':SCHEMA,'claim':'SOFT_ONLY','status':status,
       'observation_and_profile_digest':digest,'epochs':len(marks),'nuisance_mode':mode,
       'epoch_specific_boxes':mode=='EPOCHWISE','shared_box_exactly_across_epochs':mode=='SHARED',
       'calibration_hidden_states':18,'families':list(FAMILIES),
       'physical_hidden_states':{k:len(states(k)) for k in FAMILIES},
       'box_partition_leaves':len(leaves),'family_evidence_intervals':{k:outside(v) for k,v in family.items()},
       'field_class_posterior_enclosure':outside(posterior),
       'conditional_ordering_only':('FIELD_ABOVE_0_85_IN_ASSUMED_MODEL_BOX' if posterior[0]>q_interval(Q(85,100))[1] else
                                    'FIELD_BELOW_0_15_IN_ASSUMED_MODEL_BOX' if posterior[1]<q_interval(Q(15,100))[0] else
                                    'NOT_CERTIFIED'),
       'structural_no_physical_observation_identity':'EXACT_FIELD_PRIOR_2_OVER_7' if empty_phys else 'NOT_APPLICABLE',
       'decision':'ABSTAIN_UNQUALIFIED_SOURCE_BOX_PROVENANCE_AND_REAL_SENSOR_TRUTH',
       'proof_method':'NESTED_RATIONAL_PARAMETER_BOXES_NONNEGATIVE_OUTWARD_FIXED_POINT_REAL_S5_TENSOR_HMM',
       'source_ideal_real_only':True,'source_float_rounding_certified':False,
       'nuisance_ranges_externally_measured':False,'source_physical_authenticity_certified':False,
       'no_prior_S5_S6_or_S8_gate_mutation':True,'no_E3G_or_production_qualification':True,
       'not_sharp_identified_set_or_population_confidence_interval':True,
       'no_unbounded_temporal_or_within_epoch_stochastic_drift_certificate':True,
    }
