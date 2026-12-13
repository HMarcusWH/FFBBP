"""E7-S8-G: scoped rigorous ideal-real *actual seven-family S5* envelope.

Not the rational gain miniature. Uses S7-D's proved outward-fixed-point Taylor
exp/sigmoid and actual frozen source physical and 18-state calibration HMM.
Adds only nonnegative interval propagation of the S8-E correlated/MNAR factor.

A box is an ASSUMPTION, not an inferred/calibrated physical parameter set.
No floating-point or original binary64 correctness certification. Max two epochs;
max eight subrectangles. Mandatory abstention; never promotes S5/S6 decisions.
"""
from __future__ import annotations
from functools import lru_cache
from fractions import Fraction as Q
from itertools import product
import hashlib, json
from pathlib import Path
from .common import Refusal
from .e7_s7_s5_nonalias import check_nominal_parameters
from .e7_s7_d_temporal import (
    SCALE, ZERO, ONE, FAMILIES, GRID, PG, EG, states, logistic, q_interval,
    plus, times, inverse01, outside, _physical_prior, _physical_transition,
    _cal_prior, _cal_transition, _emission, _forward, record,
)
from .e7_s8_f_parameter_envelope import parse_box, _split_box, PARAM_KEYS

SCHEMA='FFBBP_E7_S8_G_REAL_S5_SEVEN_FAMILY_GLOBAL_BOX_ENCLOSURE_V1'
# Immutable source-definition hashes from parent dev34, independently recorded.
PINNED_SOURCE_SHA256={
    'e7_mechanism_reference.py':'94419abc02680612d1e550b3b351c1da8f46a49f3c9a01ff246d6faddcdc27e2',
    'e7_s5_reference_integrity.py':'d8f832418cff614f0eaac851934e5a3e8db060666f53f525086a144f7d5107f4',
    'e7_s7_d_temporal.py':'56854659b5366b3a6523da247f4620a7dc44f9f26cd259779ca0def719a9dc87',
    'e7_s8_e_joint_observation.py':'10aed8bf7cdeed4d036256bf502bda205b76b4bd04a9cd4fb428d091484bf25f',
    'e7_s8_f_parameter_envelope.py':'ee8dbcc99f7a9dca814842725a36dd91a9ee49ea2d29202e9d2adeec194f4f64',
}

def check_pinned_code():
    home=Path(__file__).resolve().parent
    for filename,digest in PINNED_SOURCE_SHA256.items():
        if hashlib.sha256((home/filename).read_bytes()).hexdigest()!=digest:
            raise Refusal('S8G frozen source-formula hash mismatch: '+filename)
    return True

FIVE=('channels','physical_probes','environment_probe')
ROLES=('physical_probe','environment_probe')


def _validated_records(raw):
    """Exactly 1..2 original S5 epochs with M allowed only on 8 ref/audit marks."""
    if type(raw) is not list or not 1 <= len(raw) <= 2:
        raise Refusal('S8G finite source envelope supports 1 or 2 epochs only')
    all_marks=[]
    for t,item in enumerate(raw):
        if type(item) is not dict or set(item)!={'epoch','channels','physical_probes','environment_probe','calibration_checks','reference_audits'} or type(item['epoch']) is not int or item['epoch']!=t:
            raise Refusal('S8G exact original S5 record and physical epoch schema required')
        for name in ('channels','physical_probes'):
            if type(item[name]) is not list or len(item[name])!=2 or any(x is not None and (type(x) is not int or x not in (0,1)) for x in item[name]):
                raise Refusal('S8G physical marks limited to binary or unscheduled null')
        env=item['environment_probe']
        if env is not None and (type(env) is not int or env not in (0,1)):
            raise Refusal('S8G invalid environmental mark')
        parts=list(item['channels'])+list(item['physical_probes'])+[env]
        for role in ('calibration_checks','reference_audits'):
            marks=item[role]
            if type(marks) is not dict or set(marks)!=set(ROLES):
                raise Refusal('S8G missing original reference/witness roles')
            for sensor in ROLES:
                vals=marks[sensor]
                if type(vals) is not list or len(vals)!=2 or any(x is not None and x!='M' and (type(x) is not int or x not in (0,1)) for x in vals):
                    raise Refusal('S8G reference/witness values must be 0/1/M/null')
                parts.extend(vals)
        assert len(parts)==13
        all_marks.append(tuple(parts))
    return tuple(all_marks)


def _pinterval_mass(correct_r,correct_w,p,w,rho):
    """Rigorous bounds for (1-rho) independent + rho shared-U correctness.

    min/max cell construction preserves exact marginals in the mathematical law.
    S7-D fixed-point endpoints enclose the source-real sigmoid coefficients.
    """
    pref=p if correct_r else inverse01(p)
    pwit=w if correct_w else inverse01(w)
    independent=times(pref,pwit)
    if correct_r and correct_w:
        common=(min(p[0],w[0]),min(p[1],w[1]))
    elif correct_r and not correct_w:
        common=(max(0,p[0]-w[1]),max(0,p[1]-w[0]))
    elif not correct_r and correct_w:
        common=(max(0,w[0]-p[1]),max(0,w[1]-p[0]))
    else:
        common=(SCALE-max(p[1],w[1]),SCALE-max(p[0],w[0]))
    if common[0]<0 or common[1]>SCALE or common[0]>common[1]:
        raise Refusal('S8G source joint correctness enclosure failed')
    return plus(times(inverse01(rho),independent),times(rho,common))


def _report_factor(mark,actual,correct,rate):
    if mark is None:return ONE
    if mark=='M':return inverse01(rate)
    return rate if mark==(actual if correct else 1-actual) else ZERO


def _pair(nominal,ref,wit,p,w,trust,box):
    if ref is None and wit is None:return ONE
    flip=Q(0) if trust==0 else Q('0.40')
    out=ZERO
    for actual in (0,1):
        pa=q_interval(flip if actual!=nominal else 1-flip)
        for cr,cw in product((False,True),repeat=2):
            weight=_pinterval_mass(cr,cw,p,w,box['rho'])
            r=box['reference_report_if_correct'] if cr else box['reference_report_if_wrong']
            wt=box['witness_report_if_correct'] if cw else box['witness_report_if_wrong']
            out=plus(out,times(pa,times(weight,times(_report_factor(ref,actual,cr,r),_report_factor(wit,actual,cw,wt)))))
    if out[0]<0 or out[1]<out[0]:raise Refusal('S8G invalid joint emission enclosure')
    return out


def _calibration_emission(marks,box):
    """One common calibration vector across all source mechanism families."""
    rw=q_interval(Q('0.94'))
    out=[]
    for pg,eg,trust in GRID:
        value=ONE
        for role,gain,rstart,wstart in (('physical_probe',PG[pg],5,9),('environment_probe',EG[eg],7,11)):
            p=logistic(str(Q(gain)))
            for nominal in (0,1):
                value=times(value,_pair(nominal,marks[rstart+nominal],marks[wstart+nominal],p,rw,trust,box))
        out.append(value)
    return tuple(out)


def _physical_signal_emission(family,state,cal,marks):
    """S7-D source-ideal-real physical emission with 8 ref marks unscheduled."""
    return _emission(family,state,cal,marks[:5]+(None,)*8)


def _source_box_enclosures(marks,box):
    profiles=tuple(_calibration_emission(row,box) for row in marks)
    result={}
    for family in FAMILIES:
        emission_profiles=[]
        for t,row in enumerate(marks):
            emission_profiles.append(tuple(tuple(times(_physical_signal_emission(family,s,g,row),profiles[t][g])
                                                  for g in range(18)) for s in states(family)))
        evidence=_forward(family,tuple(emission_profiles))
        if evidence[0]<0 or evidence[1]<evidence[0]:raise Refusal('S8G inconsistent source evidence interval')
        result[family]=evidence
    return result


def _probability_bounds(evidences):
    f=plus(evidences['physical_field'],evidences['field_plus_interaction'])
    non=plus(*(x for k,x in evidences.items() if k not in ('physical_field','field_plus_interaction')))
    if f[0]+non[0]<=0:
        # The source strict inner probability range must make each observed
        # finite S5 record possible under every family. Any failure REFUSES.
        raise Refusal('S8G could not prove total evidence strictly positive')
    lower=f[0]*SCALE//(f[0]+non[1])
    upper=-((-f[1]*SCALE)//(f[1]+non[0]))
    return max(0,lower),min(SCALE,upper)


def _parse_envelope(payload):
    if type(payload) is not dict or set(payload)!={'records','parameter_box','max_leaves'}:
        raise Refusal('S8G exact schema required, hidden truth fields rejected')
    marks=_validated_records(payload['records'])
    rational=parse_box(payload['parameter_box'])
    if type(payload['max_leaves']) is not int or not 1 <= payload['max_leaves'] <= 8:
        raise Refusal('S8G certified source box limited to at most 8 subrectangles')
    # Strict interior reporting support proves each scheduled mark has positive
    # conditional mass and allows a valid equal-prior ratio bound.
    for key in PARAM_KEYS[1:]:
        if not 0<rational[key].lo<=rational[key].hi<1:
            raise Refusal('S8G strict interior physical reporting support required')
    return marks,rational,payload['max_leaves']


def _box_fixed(rational):
    return {k:(q_interval(x.lo)[0],q_interval(x.hi)[1]) for k,x in rational.items()}


def certificate(payload):
    marks,box,max_leaves=_parse_envelope(payload)
    check_pinned_code()
    check_nominal_parameters()  # Explicit source-frozen default match and S5 SHA authority.
    leaves=[box]
    while len(leaves)<max_leaves:
        widths=[max(x.hi-x.lo for x in leaf.values()) for leaf in leaves]
        idx=max(range(len(leaves)),key=lambda n:widths[n])
        if widths[idx]==0:break
        halves=_split_box(leaves.pop(idx));assert halves is not None
        leaves.extend(halves)
    family_bounds=[];field_bounds=[]
    for leaf in leaves:
        ev=_source_box_enclosures(marks,_box_fixed(leaf))
        family_bounds.append(ev)
        field_bounds.append(_probability_bounds(ev))
    families={k:(min(row[k][0] for row in family_bounds),max(row[k][1] for row in family_bounds)) for k in FAMILIES}
    field=(min(x[0] for x in field_bounds),max(x[1] for x in field_bounds))
    robust=('FIELD_CLASS_ABOVE_0_85_IN_ASSUMED_MODEL_BOX' if field[0]>q_interval(Q('0.85'))[1]
            else 'FIELD_CLASS_BELOW_0_15_IN_ASSUMED_MODEL_BOX' if field[1]<q_interval(Q('0.15'))[0]
            else 'NOT_CERTIFIED')
    # Alias mechanisms intentionally have identical source laws.
    if families['equiv_field'] != families['equiv_sensor']:
        raise Refusal('S8G source mechanism alias identity unexpectedly violated')
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    return {
      'schema':SCHEMA,'claim':'SOFT_ONLY',
      'status':'RIGOROUS_FIXED_POINT_IDEAL_REAL_SEVEN_FAMILY_S5_BOX_ENCLOSURE',
      'observation_digest':digest,'source_reference':'FROZEN_S5_SEVEN_FAMILY_18_GAIN_INTEGRITY_S8E_ALTERNATIVE',
      'epochs':len(marks),'calibration_hidden_states':18,'families':list(FAMILIES),
      'physical_hidden_states':{k:len(states(k)) for k in FAMILIES},
      'box_partition_leaves':len(leaves),
      'family_evidence_intervals':{k:outside(v) for k,v in families.items()},
      'field_class_posterior_enclosure':outside(field),
      'conditional_ordering_only':robust,
      'decision':'ABSTAIN_UNQUALIFIED_SOURCE_BOX_PROVENANCE_AND_REAL_SENSOR_TRUTH',
      'proof_method':'SOURCE_FROZEN_IDEAL_REAL_TAYLOR_SIGMOID_PLUS_OUTWARD_FIXED_POINT_NONNEGATIVE_TENSOR_HMM',
      'S5_S6_S8_source_thresholds_and_custody_unchanged':True,
      'nuisance_box_externally_authenticated':False,'source_binary64_rounding_certified':False,
      'actual_S5_18_state_and_seven_mechanism_law_certified_under_ASSUMED_box':True,
      'physical_sensor_accuracy_or_independence_established':False,
      'calibration_only_prior_identity':('EXACT_PHYSICAL_FIELD_CLASS_2_OVER_7_FOR_ANY_BOX' if all(all(v is None for v in row[:5]) for row in marks) else 'NOT_APPLICABLE_PHYSICAL_MARKS_AVAILABLE'),
      'general_16_epoch_or_unbounded_certification':False,
      'real_world_field_detection_or_E3G_transfer':False,
    }
