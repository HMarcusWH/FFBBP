"""D24U C07: exact-rational a posteriori q2 source/ideal and continuum bounds.

The new q2 output is an executed binary64 *diagnostic*. Its two reported
coordinates are treated as exact binary rationals, not falsely idealized.
Ideal q2 is enclosed by transporting D24Q's original ideal-q2 posterior
(with D12 allowances) through the same frozen positive likelihood ratios.
No source-operation-level roundoff analysis for the new case is claimed.
"""
from pathlib import Path
from fractions import Fraction as Q
import json,hashlib, argparse, math
ROOT=Path(__file__).resolve().parents[1]
SCHEMA='FFBBP_D24U_C07_A_POSTERIORI_FROZEN_Q2_COMPARISON_V1'

def compose(old,new,q2):
    if old.get('schema')!='FFBBP_D24Q_SINGLE_SURVIVOR_TERMINAL_CARDINALITY_V1':raise ValueError('source predecessor not D24Q')
    if new.get('schema')!='FFBBP_D24U_C07_EXACT_REAL_MARK_TO_EMPTY_LIKELIHOOD_TRANSPORT_V1':raise ValueError('source likelihood transfer absent')
    if q2.get('schema')!='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q1_Q2_RESEARCH_V1':raise ValueError('source q2 output must be complete D4')
    if q2.get('q')!=2 or q2.get('full_transition_arcs')!=1153156 or q2.get('first_world_count')!=1058 or q2.get('no_path_pruning_or_partial_result') is not True:
        raise ValueError('source q2 completeness not established')
    if q2.get('diagnostic_case_id')!='C07_B1_empty' or new.get('primary_case_id')!='C07_B1_empty':raise ValueError('altered case identity mismatch')
    if any(q2.get(k)!=new.get(n) for k,n in (('model_sha256','source_model_sha256'),('profile_sha256','source_profile_sha256'),('observations_sha256','new_observation_sha256'))):
        raise ValueError('model/profile/observation SHA-256 changed')
    if any(old.get(k)!=new.get(n) for k,n in (('model_sha256','source_model_sha256'),('profile_sha256','source_profile_sha256'),('observations_sha256','old_observation_sha256'))):
        raise ValueError('D24Q original authority mismatch')
    if any(v.get('claim')!='SOFT_ONLY' or v.get('mandatory_abstention') is not True for v in (old,new)) or q2.get('claim')!='SOFT_ONLY':
        raise ValueError('claim promotion refused')
    if q2.get('source_float_error_enclosure') is not False or q2.get('continuous_W_quadrature_error_conditional_posterior') is not False:
        raise ValueError('D4 source numeric falsely promoted')
    av=q2['posterior_live_binary64'];tw=q2['posterior_two_binary64']
    if not all(type(v) is float and math.isfinite(v) for v in (av,tw)) or not 0<=tw<=av<=1:
        raise ValueError('invalid binary64 q2 report')
    # Exactly valid three-way distribution reconstructed from the two emitted floats.
    A=Q.from_float(av);B=Q.from_float(tw)
    source={'0':1-A,'1':A-B,'2':B}
    assert sum(source.values(),Q())==1 and all(0<=v<=1 for v in source.values())
    oldq={};rr={};ideal_masses={}
    for k in ('0','1','2'):
        val=old['terminal_probabilities'][k]
        center=Q(val['q2_exact']);allowance=Q(val['D12_allowance_exact'])
        assert allowance>=0 and 0<center<1
        oldq[k]=(max(Q(0),center-allowance),min(Q(1),center+allowance))
        rb=new['history_count_to_ratio_intervals'][k]
        rr[k]=(Q(rb['lower_exact']),Q(rb['upper_exact']))
        ideal_masses[k]=(oldq[k][0]*rr[k][0],oldq[k][1]*rr[k][1])
    ideal_new={};pointwise={};ideal_bias={};source_ideal={}
    for k in ('0','1','2'):
        others=[j for j in ('0','1','2') if j!=k]
        a,b=ideal_masses[k]
        if not 0<a<=b:raise ValueError('nonpositive new ideal q2 mass')
        lo=a/(a+sum((ideal_masses[j][1] for j in others),Q()))
        hi=b/(b+sum((ideal_masses[j][0] for j in others),Q()))
        if not 0<lo<=hi<1:raise ValueError('new ideal q2 posterior invalid')
        ideal_new[k]=(lo,hi)
        tru=new['terminal_posterior_count_enclosures'][k]
        tlo,thi=Q(tru['lower_exact']),Q(tru['upper_exact'])
        pointwise[k]=max(abs(source[k]-tlo),abs(source[k]-thi))
        ideal_bias[k]=max(abs(tlo-hi),abs(thi-lo))
        source_ideal[k]=max(abs(source[k]-lo),abs(source[k]-hi))
    source_true_tv=max(pointwise.values());source_ideal_tv=max(source_ideal.values());ideal_true_tv=max(ideal_bias.values())
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_JOINT_OPERATIONAL_AND_NEW_GENERAL_OBSERVATIONS',
      'mandatory_abstention':True,'case_id':'C07_B1_empty','old_D24Q_observation_sha256':old['observations_sha256'],
      'new_observation_sha256':new['new_observation_sha256'],'model_sha256':new['source_model_sha256'],
      'source_q2_full_transition_arcs':q2['full_transition_arcs'],'source_q2_first_worlds':q2['first_world_count'],
      'reported_binary64_categorical_rationals':{k:str(v) for k,v in source.items()},
      'reported_binary64_categorical_display':{k:float(v) for k,v in source.items()},
      'old_D12_allowances_used_only_to_enclose_old_ideal_q2':True,
      'new_ideal_q2_count_bounds':{k:{'lower_exact':str(v[0]),'upper_exact':str(v[1]),'display':[float(v[0]),float(v[1])]} for k,v in ideal_new.items()},
      'new_case_source_binary64_to_ideal_q2_a_posteriori_coordinate_error_upper_exact':{k:str(v) for k,v in source_ideal.items()},
      'new_case_source_binary64_to_ideal_q2_a_posteriori_TV_upper_exact':str(source_ideal_tv),
      'new_case_source_binary64_to_ideal_q2_a_posteriori_TV_upper_display':float(source_ideal_tv),
      'new_case_continuous_vs_reported_source_q2_TV_upper_exact':str(source_true_tv),
      'new_case_continuous_vs_reported_source_q2_TV_upper_display':float(source_true_tv),
      'new_case_continuous_vs_ideal_q2_TV_upper_exact':str(ideal_true_tv),
      'new_case_continuous_vs_ideal_q2_TV_upper_display':float(ideal_true_tv),
      'new_case_direct_source_operation_roundoff_budget_derived':False,
      'new_case_exact_numerical_history_quadrature_rerun':False,
      'a_posteriori_rigorous_but_wide':True,
      'D24Q_original_TV_bound_not_transferred':True,'real_world_detection_or_actor_id':False}

if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('--out',type=Path,default=ROOT/'evidence/e7_e3g_d24u_research/D24U_C07_Q2_A_POSTERIORI_ERROR_CERTIFICATE.json');a=arg.parse_args()
    if a.out.exists():raise ValueError('D24U refuses to overwrite q2 error certificate')
    e=ROOT/'evidence'
    items=[e/'e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json',e/'e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json',e/'e7_e3g_d24u_research/D24U_C07_Q2_NUMERIC_DIAGNOSTIC.json']
    out=compose(*(json.loads(p.read_text()) for p in items))
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24U C07 A POSTERIORI new source TV upper',out['new_case_continuous_vs_reported_source_q2_TV_upper_display'])
    print('source q2 -> ideal q2 upper',out['new_case_source_binary64_to_ideal_q2_a_posteriori_TV_upper_display'])
    print('SHA',hashlib.sha256(a.out.read_bytes()).hexdigest())
