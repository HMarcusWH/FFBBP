"""D23: source-pinned, exact-fraction refinement of the D22 q=2 terminal-count bound.

Intersects *rigorously certified* D20/D21 intervals with new complete-history
Beta partition enclosures. The ten-class partition is unchanged; q=2 numeric
agreement is only a diagnostic and never used to shrink an exact-real bound.
No full field/group/trajectory posterior or operational inference is licensed.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import json
from .common import Refusal
from .e7_e3g_d22_global_cardinality_bias import certify as parent_certify, PINNED

SCHEMA='FFBBP_D23_REFINED_CONTINUOUS_BETA_TERMINAL_CARDINALITY_Q2_BIAS_V1'
BASE='evidence/e7_e3g_d23_research'
# Additional calculations constitute separate full-history coverage proofs.
MIXED=(('MIXED_P2_N3_R2_5.json',2,3),('MIXED_P3_N3_R2_5.json',3,3),('MIXED_P4_N4_R2_5.json',4,4))
PAIR=('PAIR_G3_R2_5.json',3)
HISTORY_N={
 '0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_no_late':0,'1_births_survive_no_late':1,
 '1_births_extinct_1_late':1,'1_births_survive_1_late':2,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2}

def _check(flag,why):
 if not flag:raise Refusal('D23 '+why)

def _read(path):return json.loads(Path(path).read_text())

def _identity(doc):return tuple(doc.get(key) for key in ('model_sha256','profile_sha256','observations_sha256'))

def _bounds(doc,prefix):
 a=F(doc[prefix+'_density_lower_exact']);b=F(doc[prefix+'_density_upper_exact'])
 _check(0<a<=b, 'nonpositive or reversed interval '+prefix)
 return a,b

def _intersect(boxes):
 lo=max(x[0] for x in boxes);hi=min(x[1] for x in boxes)
 _check(0<lo<=hi,'inconsistent independent exact-real enclosures')
 return lo,hi

def certify(root):
 root=Path(root);older=parent_certify(root)
 _check(older['schema']=='FFBBP_D22_GLOBAL_EXACT_CONTINUOUS_BETA_VS_IDEAL_Q2_TERMINAL_CARDINALITY_V1'
    and older['continuous_W_to_finite_ideal_q2_terminal_cardinality_error_certified'] is True
    and older['mandatory_abstention'] is True,
    'immutable D22 mathematical premise refused')
 evidence=root/'evidence';base=evidence/'e7_e3g_d23_research'
 d21=_read(evidence/'e7_e3g_d21_research/D21_COMPLETE_PARTITION.json')
 hist=d21['ten_exhaustive_disjoint_structural_classes']
 _check(set(hist)==set(HISTORY_N) and _identity(d21)==PINNED,'unmatched D21 ten history classes')
 fixed={key:(F(row['lower_exact']),F(row['upper_exact'])) for key,row in hist.items()}
 snapshots={name:[str(v) for v in fixed[name]] for name in fixed}
 updated=dict(fixed)
 stages=[]
 repl=[fixed['1_births_extinct_1_late']]
 surv=[fixed['1_births_survive_1_late']]
 for name,np,nn in MIXED:
  doc=_read(base/name)
  _check(_identity(doc)==PINNED and doc.get('schema')=='FFBBP_D21_COMPLETE_ONE_INITIAL_ONE_LATE_MIXED_BIRTH_CLASSES_V1'
     and doc.get('initial_parent_Beta_cells')==np**2
     and doc.get('initial_newborn_Beta_cells')==nn**2
     and doc.get('conditional_moment_radius_exact')=='2/5'
     and doc.get('exact_Beta_parent_mass')=='1' and doc.get('exact_Beta_newborn_mass')=='1'
     and doc.get('replacement_complete') is True and doc.get('survive_plus_newborn_complete') is True
     and doc.get('correct_gibbs_normalized_joint_population') is True
     and doc.get('source_group_motion_birth_extent_and_shared_nuisance_preserved') is True
     and doc.get('mandatory_abstention') is True
     and doc.get('global_continuous_W_vs_finite_q2_error_certified') is False
     and doc.get('full_continuous_W_posterior_error_certified') is False,
     'mixed refined Beta stage not admissible: '+name)
  repl.append(_bounds(doc,'replacement'))
  surv.append(_bounds(doc,'survive_plus_newborn'))
  stages.append(name)
 updated['1_births_extinct_1_late']=_intersect(repl)
 updated['1_births_survive_1_late']=_intersect(surv)
 name,pgrid=PAIR
 pairdoc=_read(base/name)
 _check(_identity(pairdoc)==PINNED and pairdoc.get('schema')=='FFBBP_D23_COMPLETE_TWO_SURVIVOR_THREE_WAY_PARENT_BETA_REFINEMENT_V1'
   and pairdoc.get('grid')==pgrid and pairdoc.get('cell_count')==pgrid**4
   and pairdoc.get('moment_radius_exact')=='2/5'
   and pairdoc.get('exact_Beta_initial_cell_mass')=='1'
   and pairdoc.get('second_group_site_extent_exact_mixture_enclosed') is True
   and pairdoc.get('evaluated_first_discrete_field_group_site_extent_next_field_terms')==pgrid**4*128
   and pairdoc.get('full_two_survivor_history_certified') is True
   and pairdoc.get('all_first_field_group_site_extent_configs_integrated') is True
   and pairdoc.get('mandatory_abstention') is True
   and pairdoc.get('full_continuous_W_quadrature_bias_or_posterior_certified') is False,
   'three-way full two-survivor Beta partition invalid')
 updated['2_births_two_survive_no_late']=_intersect((fixed['2_births_two_survive_no_late'],_bounds(pairdoc,'continuous')))
 stages.append(name)
 _check(all(updated[k][0]>=fixed[k][0] and updated[k][1]<=fixed[k][1] for k in HISTORY_N),
    'refinement widened an ancestor mathematical interval')
 _check(any(updated[k]!=fixed[k] for k in HISTORY_N),'no material interval refinement')
 by={n:(sum((updated[k][0] for k in HISTORY_N if HISTORY_N[k]==n),F()),
        sum((updated[k][1] for k in HISTORY_N if HISTORY_N[k]==n),F())) for n in range(3)}
 zlo=sum((v[0] for v in by.values()),F());zhi=sum((v[1] for v in by.values()),F())
 _check(0<zlo<=zhi, 'global evidence not positive')
 q={int(key.rsplit('_',1)[-1]):F(val['source_q2_exact']) for key,val in older['three_terminal_cardinality_events'].items()}
 _check(set(q)=={0,1,2} and sum(q.values(),F())==1,'inherited q2 cardinality not normalized')
 eps=F(older['D12_source_to_ideal_q2_reported_coordinate_error_exact'])
 prob={};signed={};abs_error={}
 for i in range(3):
  lo,up=by[i];otherlo=sum((by[j][0] for j in range(3) if j!=i),F())
  otherhi=sum((by[j][1] for j in range(3) if j!=i),F())
  plo=lo/(lo+otherhi);phi=up/(up+otherlo)
  parent=older['three_terminal_cardinality_events']['N2_live_'+str(i)]
  _check(F(parent['exact_continuous_W_probability_lower_exact'])<=plo<=phi<=F(parent['exact_continuous_W_probability_upper_exact']),
     'new exact posterior containment does not improve old one')
  budget=eps*(2 if i==1 else 1)
  sl=plo-q[i]-budget;su=phi-q[i]+budget;er=max(abs(sl),abs(su))
  _check(er<=F(parent['continuous_vs_ideal_q2_absolute_error_upper_exact']),
      'D23 q2 error would worsen D22 bound')
  prob[i]=(plo,phi);signed[i]=(sl,su);abs_error[i]=er
  _check(0<=plo<=phi<=1,'posterior outside [0,1]')
 tv=max(abs_error.values());oldtv=F(older['three_category_total_variation_error_upper_exact'])
 _check(tv<oldtv,'D23 did not improve ternary q2 TV upper bound')
 alo=1-prob[0][1];ahi=1-prob[0][0];a_err=abs_error[0]
 zsrc=F(older['source_q2_evidence_density_binary_rational_exact'])
 zez=F(older['source_to_ideal_q2_evidence_error_budget_exact'])
 zerror=max(abs(zlo-zsrc-zez),abs(zhi-zsrc+zez))
 q2src={
  'replacement':F.from_float(_read(evidence/'e7_e3g_d21_research/D21_SOURCE_Q2.json')['replacement_q2_source_binary64']),
  'survive_newborn':F.from_float(_read(evidence/'e7_e3g_d21_research/D21_SOURCE_Q2.json')['survive_newborn_q2_source_binary64']),
  'pair':F.from_float(_read(evidence/'e7_e3g_d20_research/D20_SOURCE_Q2.json')['source_q2_likelihood_contribution_binary64'])}
 for key,z in (('replacement','1_births_extinct_1_late'),('survive_newborn','1_births_survive_1_late'),('pair','2_births_two_survive_no_late')):
  _check(updated[z][0]<q2src[key]<updated[z][1], 'q2 diagnostic outside newly tightened interval')
 return {
  'schema':SCHEMA,'claim':'SOFT_ONLY',
  'decision':'ABSTAIN_FULL_JOINT_POSTERIOR_GENERAL_SENSOR_OR_PHYSICAL_USE',
  'model_sha256':PINNED[0],'profile_sha256':PINNED[1],'observations_sha256':PINNED[2],
  'D22_original_three_category_TV_upper_exact':str(oldtv),
  'D23_refined_three_category_TV_upper_exact':str(tv),
  'D23_refined_three_category_TV_upper_display':float(tv),
  'D23_absolute_improvement_three_category_TV_exact':str(oldtv-tv),
  'D22_at_least_one_alive_error_upper_exact':older['at_least_one_alive']['continuous_minus_ideal_q2_error_upper_exact'],
  'D23_at_least_one_alive_error_upper_exact':str(a_err),
  'D23_at_least_one_alive_error_upper_display':float(a_err),
  'refined_full_evidence_density_lower_exact':str(zlo),
  'refined_full_evidence_density_upper_exact':str(zhi),
  'refined_full_evidence_density_lower_display':float(zlo),
  'refined_full_evidence_density_upper_display':float(zhi),
  'D22_source_to_ideal_q2_reported_coordinate_error_exact':str(eps),
  'source_q2_evidence_density_exact':str(zsrc),
  'source_to_ideal_q2_evidence_budget_exact':str(zez),
  'refined_evidence_absolute_error_upper_exact':str(zerror),
  'refined_evidence_absolute_error_upper_display':float(zerror),
  'refined_continuous_W_posterior_at_least_one_alive_lower_exact':str(alo),
  'refined_continuous_W_posterior_at_least_one_alive_upper_exact':str(ahi),
  'original_D21_ten_disjoint_histories_preserved':True,
  'inherited_D22_exact_cardinality_theorem_preserved':True,
  'source_q2_diagnostics_were_not_used_to_shrink_math_interval':True,
  'new_stages_required':stages,
  'refined_strata':{
   k:{'live':HISTORY_N[k],'lower_exact':str(updated[k][0]),'upper_exact':str(updated[k][1]),
       'original_lower_exact':str(fixed[k][0]),'original_upper_exact':str(fixed[k][1])}
   for k in HISTORY_N},
  'refined_cardinality':{
   'N2_live_'+str(i):{
    'unnormalized_lower_exact':str(by[i][0]),'unnormalized_upper_exact':str(by[i][1]),
    'continuous_posterior_lower_exact':str(prob[i][0]),
    'continuous_posterior_upper_exact':str(prob[i][1]),
    'continuous_minus_ideal_q2_signed_lower_exact':str(signed[i][0]),
    'continuous_minus_ideal_q2_signed_upper_exact':str(signed[i][1]),
    'continuous_vs_ideal_q2_absolute_error_upper_exact':str(abs_error[i]),
    'continuous_vs_ideal_q2_absolute_error_upper_display':float(abs_error[i]),
   } for i in range(3)},
  'terminal_cardinality_subcertificate':True,
  'full_joint_field_group_trajectory_posterior_certified':False,
  'arbitrary_observations_quadrature_orders_or_longer_trajectories_certified':False,
  'external_sensor_calibration_actor_attribution_or_deployment_qualified':False,
  'dev39_modified':False,'dev40_promoted':False,
  'mandatory_abstention':True,
 }
