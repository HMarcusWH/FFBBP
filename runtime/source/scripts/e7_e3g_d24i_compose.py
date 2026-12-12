"""D24I independent-history exact-rational terminal-cardinality recomposition.

Uses D23 ten exhaustive structural histories and inherited D12 q2 numeric
allowance. New source-bound interval estimates enter only after intersection,
never from q2 fit/midpoints, and only for their exact respective history.
"""
from __future__ import annotations
import json,hashlib,argparse
from pathlib import Path
from fractions import Fraction as F

EXPECT=(
 'cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6',
 '4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32',
 '23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6',
)
KEYS={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
 '1_births_survive_1_late':2,'1_births_survive_no_late':1,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2}

def load_json(p):return json.loads(Path(p).read_text())
def bounds(x,a,b):
 v=(F(x[a]),F(x[b]))
 if not 0<v[0]<=v[1]: raise ValueError('invalid evidence bounds '+a)
 return v

def compose(base,new_pair,new_mixed,d22):
 ident=lambda x:tuple(x[k] for k in ('model_sha256','profile_sha256','observations_sha256'))
 if any(ident(x)!=EXPECT for x in (base,new_pair,new_mixed)):raise ValueError('D24I source identity refusal')
 if base['D23_refined_three_category_TV_upper_display']!=0.31113406817107353 or set(base['refined_strata'])!=set(KEYS):raise ValueError('D23 baseline refusal')
 if not (base['mandatory_abstention'] and new_pair['mandatory_abstention'] and new_mixed['mandatory_abstention']):raise ValueError('claim boundary refusal')
 if not (new_pair['grid']==4 and new_pair['cell_count']==256 and new_pair['moment_radius_exact']=='2/5' and new_pair['second_group_site_extent_exact_mixture_enclosed'] is True and new_pair['full_two_survivor_history_certified'] is True and new_pair['exact_Beta_initial_cell_mass']=='1'):
  raise ValueError('invalid D24I pair stage')
 if not (new_mixed['initial_parent_Beta_cells']==25 and new_mixed['initial_newborn_Beta_cells']==25 and new_mixed['conditional_moment_radius_exact']=='2/5' and new_mixed['correct_gibbs_normalized_joint_population'] is True and new_mixed['source_group_motion_birth_extent_and_shared_nuisance_preserved'] is True and new_mixed['replacement_complete'] is True and new_mixed['survive_plus_newborn_complete'] is True and new_mixed['exact_Beta_parent_mass']=='1' and new_mixed['exact_Beta_newborn_mass']=='1'):
  raise ValueError('invalid D24I mixed stage')
 old={k:bounds(row,'lower_exact','upper_exact') for k,row in base['refined_strata'].items()}
 stage={
 '2_births_two_survive_no_late':bounds(new_pair,'continuous_density_lower_exact','continuous_density_upper_exact'),
 '1_births_survive_1_late':bounds(new_mixed,'survive_plus_newborn_density_lower_exact','survive_plus_newborn_density_upper_exact'),
 '1_births_extinct_1_late':bounds(new_mixed,'replacement_density_lower_exact','replacement_density_upper_exact')}
 refined=dict(old)
 for k,v in stage.items():
  intersection=(max(old[k][0],v[0]),min(old[k][1],v[1]))
  if not 0<intersection[0]<=intersection[1]:raise ValueError('incompatible source-certified histories')
  refined[k]=intersection
 if any(not(old[k][0]<=refined[k][0]<=refined[k][1]<=old[k][1]) for k in KEYS):raise ValueError('widening')
 by={i:(sum((lo for k,(lo,hi) in refined.items() if KEYS[k]==i),F()),sum((hi for k,(lo,hi) in refined.items() if KEYS[k]==i),F())) for i in range(3)}
 if any(x<=0 or x>y for x,y in by.values()):raise ValueError('invalid terminal evidence')
 q={i:F(d22['three_terminal_cardinality_events']['N2_live_'+str(i)]['source_q2_exact']) for i in range(3)}
 if sum(q.values(),F())!=1:raise ValueError('q2 not normalized')
 eps=F(base['D22_source_to_ideal_q2_reported_coordinate_error_exact'])
 out={}; errs=[]
 for i in range(3):
  lo,hi=by[i]; otherslo=sum((by[j][0] for j in range(3) if j!=i),F());othershi=sum((by[j][1] for j in range(3) if j!=i),F())
  a=lo/(lo+othershi);b=hi/(hi+otherslo)
  budget=eps*(2 if i==1 else 1)
  err=max(abs(a-q[i]-budget),abs(b-q[i]+budget))
  oldrow=base['refined_cardinality']['N2_live_'+str(i)]
  if a<F(oldrow['continuous_posterior_lower_exact']) or b>F(oldrow['continuous_posterior_upper_exact']) or err>F(oldrow['continuous_vs_ideal_q2_absolute_error_upper_exact']):raise ValueError('D23 bound not nested')
  errs.append(err);out[str(i)]={'evidence_lower_exact':str(lo),'evidence_upper_exact':str(hi),'posterior_lower_exact':str(a),'posterior_upper_exact':str(b),'q2_exact':str(q[i]),'D12_allowance_exact':str(budget),'absolute_error_upper_exact':str(err),'posterior_display':[float(a),float(b)],'error_display':float(err)}
 tv=max(errs);oldtv=F(base['D23_refined_three_category_TV_upper_exact'])
 if tv>oldtv:raise ValueError('TV nonmonotone')
 return {'schema':'FFBBP_D24I_SOURCE_BOUND_CONTINUOUS_BETA_TERMINAL_CARDINALITY_V1',
  'claim':'SOFT_ONLY','mandatory_abstention':True,'decision':'ABSTAIN_OUTSIDE_FROZEN_TERMINAL_CARDINALITY_SUBCERTIFICATE',
  'model_sha256':EXPECT[0],'profile_sha256':EXPECT[1],'observations_sha256':EXPECT[2],
  'ten_history_partition_exactly_preserved':True,'all_D12_q2_numeric_allowances_inherited':True,
  'parent_D23_tv_upper_exact':str(oldtv),'D24I_tv_upper_exact':str(tv),'D24I_tv_upper_display':float(tv),
  'certified_strict_improvement':tv<oldtv,'improvement_exact':str(oldtv-tv),
  'all_histories':{k:{'count':KEYS[k],'lower_exact':str(refined[k][0]),'upper_exact':str(refined[k][1]),'inherited_D23_lower_exact':str(old[k][0]),'inherited_D23_upper_exact':str(old[k][1]),'improved':refined[k]!=old[k]} for k in sorted(KEYS)},
  'terminal_probabilities':out,
  'total_evidence_lower_exact':str(sum((x[0] for x in by.values()),F())),
  'total_evidence_upper_exact':str(sum((x[1] for x in by.values()),F())),
  'at_least_one_alive_lower_exact':str(1-F(out['0']['posterior_upper_exact'])),
  'at_least_one_alive_upper_exact':str(1-F(out['0']['posterior_lower_exact'])),
  'no_full_field_group_site_extent_trajectory_posterior_certificate':True,
  'no_operational_authority':True,'original_dev39_unchanged':True,'dev40_not_promoted':True}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--evidence',required=True);p.add_argument('--stage-dir',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 evidence=Path(a.evidence);stages=Path(a.stage_dir)
 out=compose(load_json(evidence/'e7_e3g_d23_research/D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json'),
 load_json(stages/'PAIR_G4_R2_5.json'),load_json(stages/'MIXED_P5_N5_R2_5.json'),
 load_json(evidence/'e7_e3g_d22_research/D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json'))
 p=Path(a.out)
 if p.exists():raise ValueError('D24I output overwrite refusal')
 p.write_text(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+'\n')
 print('D24I TV',out['D24I_tv_upper_display'],'strict=',out['certified_strict_improvement'])
