"""D24BT phase 9: exact three-count normalization of the ten ORIGINAL history boxes.

PRIVATE/SOFT_ONLY. This recomposes inherited source-conditional exact-real
history mass bounds under the same immutable C06 or C08 observation law.
It does NOT reprove their likelihood/integration factor premises, verify the
original native Python/SciPy/libm rounding, or assert realizability of
independent history-box corners by a common physical source parameter.

Novel additional assurance: for a three-count target the relaxed count-TV
supremum over the entire ten-dimensional independent history-box product is
ATTAINED at a box corner; exhaustive 2^10 enumeration checks the closed-form
ratio-extrema solution. Thus existing upper bounds cannot be decreased using
only these independent box constraints and the fixed q2 comparator.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from ffbbp.b017_build3_source_bounds import admitted_case, PROTOCOL_SHA

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
HISTORY=(
 ('0_births_0_late',0), ('0_births_1_late',1), ('0_births_2_late',2),
 ('1_births_extinct_1_late',1), ('1_births_extinct_no_late',0),
 ('1_births_survive_1_late',2), ('1_births_survive_no_late',1),
 ('2_births_extinct_no_late',0), ('2_births_one_survive_no_late',1),
 ('2_births_two_survive_no_late',2),
)
CERTS={
 'C06_B1_unavailable_unscheduled':{
 'BQ':'117e3b616eb78630d151dfc6ccd2114a1ed2e8519960fac634dc60806dc74175',
 'P1':'460307b6ebbfb3acd4b83c31e611955c5b91f50c056b8e6a15befdd24eb010d2',
 'P8':'8b803465763aca1d3dde2d9cb334df56c423650332307f019b27c4ad3bcd0976'},
 'C08_B1_shift_minus025':{
 'BQ':'d5bd800d262ae39a806a4769d15a73ed03cac6c0dc8bd7ca35cfd1c61247bda0',
 'P1':'fac03509c81065c0e558ca98971d8ceedad79d773446035e055046823fb708cf',
 'P8':'8d31e0cf3b2f92d537d66ba2c2da521c1b0ce82f52f318fb6add9a438c520789'},
}
REL={
 'BQ':'evidence/d24bq_sixteenth_history/{case}.D24BQ_CERT.json',
 'P1':'evidence/d24bt_vertex/{case}.D24BT_PHASE1_CERT.json',
 'P8':'evidence/d24bt_phase8/{case}.D24BT_PHASE8_FULL_K2_CERT.json',
}
CODE_GUARDS={
 'ffbbp/d24bq_controlled_whole_history.py': 'fa9c015a44fb8b3a226d0f41394b68b7e5a081b3b0f1b851bcaa551178b977ec',
 'ffbbp/d24bt_shared_parameter_vertex.py': '887042edb791d8c55959a1739cf0e517714ed61c41351c67265264642d43f9c6',
 'ffbbp/d24bt_phase8_parent_dependent_cells.py': '4a7ffa3e8491e2a2ed0fea25d9574d5f1f8f08bb5fd0a0175ab0a009a4233e16',
}
SCHEMA='FFBBP_D24BT_PHASE9_TEN_ORIGINAL_HISTORY_BOX_RECOMPOSITION_V1'
class Refusal(ValueError):pass

def canonical(o):return (json.dumps(o,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n').encode()
def _f(value):
    try:return F(value)
    except (ValueError,TypeError,ZeroDivisionError,OverflowError) as ex:raise Refusal('invalid exact fraction') from ex

def original(root:Path,case:str):
    """Read only SHA-pinned, observation-law-aligned mathematical inputs."""
    root=Path(root)
    if case not in CASES:raise Refusal('unregistered original case')
    for rel,digest in CODE_GUARDS.items():
        p=root/rel
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=digest:
            raise Refusal('frozen source owner changed: '+rel)
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if protocol.is_symlink() or not protocol.is_file() or sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('original source observation protocol changed')
    _,model,pr,epochs=admitted_case(protocol,case) # validates original model, case and schedule/marks
    if len(epochs)!=2:raise Refusal('wrong source epoch count')
    row=sum((F.from_float(float(w)) for w in model.group.base.group_event_weights),F(0))
    if row!=F(2**54+1,2**54):raise Refusal('raw group event row changed or normalized')
    parents={}
    for stage,fmt in REL.items():
        p=root/fmt.format(case=case)
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=CERTS[case][stage]:
            raise Refusal('frozen '+stage+' source certificate changed')
        parents[stage]=json.loads(p.read_bytes())
    b,p1,p8=parents['BQ'],parents['P1'],parents['P8']
    if any(p.get('case')!=case or p.get('classification')!='PRIVATE' or p.get('claim')!='SOFT_ONLY' for p in parents.values()):
        raise Refusal('cross-case or unqualified claim metadata')
    if b.get('numerical_native_observed_history_gate')!='NUMERIC_INCONCLUSIVE' or p1.get('original_native_history_numerical_status')!='NUMERIC_INCONCLUSIVE' or p8.get('source_native_numeric_gate')!='NUMERIC_INCONCLUSIVE':
        raise Refusal('native numerical status promoted or changed')
    if any(v is not False for v in (b.get('source_native_IEEE_libm_SciPy_uniform_rounding_certified'),p1.get('uniform_IEEE_libm_SciPy_arithmetic_certified'),p8.get('native_math_fsum_libm_lgamma_betaincinv_numeric_error_proved'),p8.get('full_original_ten_history_joint_posterior_certified'))):
        raise Refusal('unsupported full native mathematical claim')
    if b['ten_history_intervals']!=p1['ten_history_intervals'] or b['q2_count_comparator_exact']!=p1['q2_count_comparator_exact']:
        raise Refusal('different source model/history mass or q2 comparator')
    records=b['ten_history_intervals']
    if len(records)!=10 or tuple((x['history'],x['terminal_count']) for x in records)!=HISTORY:
        raise Refusal('ten distinct original disjoint histories required')
    old=[(_f(x['lower_exact']),_f(x['upper_exact'])) for x in records]
    if any(a<=0 or a>b for a,b in old):raise Refusal('invalid source history mass enclosure')
    if (p8.get('history')!='2_births_two_survive_no_late' or p8.get('new_full_parent_CDF_grid_integrated_paths')!=4096 or p8.get('source_Beta_probability_simplex_solutions')!=32768):
        raise Refusal('Phase8 source-conditional original k2 integration absent')
    idx=9
    prior=(_f(p1['intersected_history_lower_exact']),_f(p1['intersected_history_upper_exact']))
    current=(_f(p8['Phase8_full_path_cell_integrated_mass']['lower_exact']),_f(p8['Phase8_full_path_cell_integrated_mass']['upper_exact']))
    p8intersection=(_f(p8['Phase8_intersection_with_inherited_Phase1']['lower_exact']),_f(p8['Phase8_intersection_with_inherited_Phase1']['upper_exact']))
    if old[idx]!=prior or not(current[0]<=prior[0]<=prior[1]<=current[1]) or p8intersection!=prior:
        raise Refusal('Phase8 invalidly replaced tighter original Phase1 k2 history')
    q=tuple(map(_f,b['q2_count_comparator_exact']))
    if len(q)!=3 or min(q)<=0 or sum(q)!=1:raise Refusal('original ideal finite-q2 comparator changed')
    return parents,tuple(old),q

def count_mass(history):
    return tuple((sum((history[i][0] for i,(label,k) in enumerate(HISTORY) if k==n),F(0)),
                  sum((history[i][1] for i,(label,k) in enumerate(HISTORY) if k==n),F(0)))
                 for n in range(3))

def ratio_envelopes(counts):
    """Exact sharp ratio bounds on the rectangle of three count masses."""
    if len(counts)!=3 or any(not(0<a<=b) for a,b in counts):raise Refusal('invalid three-count bounds')
    low=[];high=[]
    for k,(l,u) in enumerate(counts):
        l_other=sum((counts[j][0] for j in range(3) if j!=k),F(0))
        u_other=sum((counts[j][1] for j in range(3) if j!=k),F(0))
        low.append(l/(l+u_other))
        high.append(u/(u+l_other))
    return tuple(zip(low,high))

def tight_box_tv(counts,q):
    if len(q)!=3 or sum(q)!=1:raise Refusal('invalid comparator')
    ratios=ratio_envelopes(counts)
    options=[]
    for k in range(3):
        options.append((abs(ratios[k][0]-q[k]),k,'LOWER'))
        options.append((abs(ratios[k][1]-q[k]),k,'UPPER'))
    return max(options)

def outward_decimal_upper(value, places=17):
    """Pure integer ceil: never report a truncated/nearest TV upper as proven."""
    value=_f(value)
    if value<0 or type(places) is not int or not 1<=places<=30:
        raise Refusal('invalid outward decimal precision')
    scale=10**places
    ceil=(value.numerator*scale+value.denominator-1)//value.denominator
    return str(ceil//scale)+'.'+str(ceil%scale).zfill(places)

def certify(root:Path,case:str):
    parents,masses,q=original(root,case)
    b=parents['BQ']
    counts=count_mass(masses)
    denom_lo=sum((v[0] for v in masses),F(0))
    denom_hi=sum((v[1] for v in masses),F(0))
    if not 0<denom_lo<=denom_hi:raise Refusal('no source-compatible positive evidence floor')
    if (denom_lo!=_f(b['common_evidence_floor_exact']) or
        denom_hi!=_f(b['common_evidence_upper_exact']) or
        denom_lo!=_f(parents['P1']['positive_common_evidence_lower_exact']) or
        denom_hi!=_f(parents['P1']['positive_common_evidence_upper_exact'])):
        raise Refusal('inherited whole observation evidence denominator mismatch')
    score,active,end=tight_box_tv(counts,q)
    prior_score=_f(b['new_count_TV_upper_exact'])
    if score!=prior_score or score!=_f(parents['P1']['D24BT_source_conditional_count_TV_upper_exact']):
        raise Refusal('computed count-TV ceiling differs from frozen source math')
    if (active,end)!=(2,'UPPER'):raise Refusal('active original worst-case TV target changed')
    if _f(format(float(score),'.17g'))>=score:
        raise Refusal('historic nearest decimal no longer requires outward correction')
    corners=('UPPER' if k==active else 'LOWER' for h,k in HISTORY)
    corners=tuple(corners)
    cand=tuple(masses[i][1 if e=='UPPER' else 0] for i,e in enumerate(corners))
    mass=tuple(sum((cand[i] for i,(_,k) in enumerate(HISTORY) if k==j),F(0)) for j in range(3))
    if mass[active]/sum(mass)-q[active]!=score:raise Refusal('sharp box-corner witness failed')
    return {
      'schema':SCHEMA,'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'original_full_native_history_numeric_gate':'NUMERIC_INCONCLUSIVE',
      'original_D24R_protocol_sha256':PROTOCOL_SHA,
      'original_frozen_BQ_Phase1_Phase8_case_cert_SHA256':CERTS[case],
      'original_group_row_sum_exact':str(F(2**54+1,2**54)),
      'original_ten_disjoint_complete_history_labels':[h for h,k in HISTORY],
      'original_history_terminal_counts':[k for h,k in HISTORY],
      'original_source_history_mass_intervals':[{'history':h,'terminal_count':k,'lower_exact':str(masses[i][0]),'upper_exact':str(masses[i][1])} for i,(h,k) in enumerate(HISTORY)],
      'source_conditional_history_interval_premises_inherited_not_newly_reproved':True,
      'Phase8_k2_mass_wider_than_inherited_Phase1':True,
      'newly_integrated_all_ten_history_source_factors':False,
      'common_evidence_lower_exact':str(denom_lo),'common_evidence_upper_exact':str(denom_hi),
      'common_evidence_lower_decimal':format(float(denom_lo),'.17g'),
      'common_evidence_upper_decimal':format(float(denom_hi),'.17g'),
      'source_derived_three_count_mass_intervals':[{'count':j,'lower_exact':str(a),'upper_exact':str(b)} for j,(a,b) in enumerate(counts)],
      'source_derived_three_count_posterior_intervals':[{'count':j,'lower_exact':str(a),'upper_exact':str(b)} for j,(a,b) in enumerate(ratio_envelopes(counts))],
      'original_ideal_q2_count_comparator_exact':[str(x) for x in q],
      'exact_box_relaxation_count_TV_supremum':str(score),
      'historical_nominal_TV_decimal_display':format(float(score),'.17g'),
      'historical_nominal_decimal_not_a_rigorous_upper':True,
      'corrected_outward_17dp_TV_decimal_upper':outward_decimal_upper(score),
      'sharp_box_corner_active_count':active,'sharp_box_corner_active_endpoint':end,
      'sharp_box_corner_history_endpoint_choices':list(corners),
      'box_relaxation_proves_no_improvement_from_only_independent_history_intervals':True,
      'source_realizability_of_extremal_box_corner_proved':False,
      'improvement_over_inherited_BQ_count_TV':False,
      'fully_original_native_IEEE_libm_SciPy_rounding_proved':False,
      'full_continuous_W_vs_atomic_W_TV_small_proved':False,
      'full_dev50_2423_regression_freshly_rerun':False,
      'original_B001_B068_new_full_acceptances':0,
      'real_world_source_causal_actor_security_or_operational_authority':False,
      'github_lean_or_publication':False,
    }
