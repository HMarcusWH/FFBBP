"""Source-pinned structural factor inventory for D24I terminal histories."""
import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as F
from scripts.e7_e3g_d16_freeze import load
from ffbbp.common import digest

def rational(x):
 if hasattr(x,"tolist") and not isinstance(x,(float,int)):return rational(x.tolist())
 if isinstance(x,float):return {'float_hex':x.hex(),'exact':str(F.from_float(x))}
 if isinstance(x,int):return {'exact':str(F(x))}
 if isinstance(x,(list,tuple)):return [rational(y) for y in x]
 raise TypeError(type(x))

def run(root):
 m,p,epochs=load(root);b=m.group.base
 obs=[[{'sensor_id':y.sensor_id,'status':e.status(y.sensor_id),'marks':[list(v) for v in y.marks]} for y in e.epoch.opportunities] for e in epochs]
 return {'schema':'FFBBP_D24I_SOURCE_FACTOR_AUDIT_V1','identity':{'model':m.model_digest,'profile':digest(p.to_dict()),'observation':digest([e.to_dict() for e in epochs])},
  'scientific_scope':'one frozen synthetic two-epoch capped two-ever-born E3G/B017 history law',
  'source_paths':{
   'source_load':'research_runtime/scripts/e7_e3g_d16_freeze.py:load',
   'parent_beta_cells':'research_runtime/ffbbp/e7_e3g_d16_late_birth.py:_shapes,_joint_cell',
   'source_w_mapping':'research_runtime/ffbbp/e7_e3g_d14_adaptive_stratum.py:_w_response',
   'survivor_parent_beta':'research_runtime/ffbbp/e7_e3g_d15_survivor_bernstein.py:_conditional_moment_box',
   'both_survive_joint_population':'research_runtime/ffbbp/e7_e3g_d20_initial_pair_double_survivor.py:_both_survive',
   'mixed_gibbs_four_outcome_population':'research_runtime/ffbbp/e7_e3g_d21_mixed_births.py:_mixed_population',
   'initial_pair_full_mixture':'research_runtime/ffbbp/e7_e3g_d20_initial_pair_double_survivor.py:_second_pair_full_mixture,_second_pair_spatial,_group_row',
   'mixed_full_mixture':'research_runtime/ffbbp/e7_e3g_d21_mixed_births.py:_mixed_pair_spatial,_mixed_group_row,_survive_newborn_second_mixture',
   'epoch0_selection_and_nuisance':'research_runtime/ffbbp/e7_e3g_d18_initial_pair_extinct.py:_t0_pair_selected_likelihood',
   'epoch1_complete_marked_likelihood':'research_runtime/ffbbp/e7_e3g_d17_complete_late_pair.py:_double_mark,_mark_constants',
   'outward_bounds':'research_runtime/ffbbp/e7_e3g_d_gaussian_interval.py:val,mul,div,_rat',
  },
  'source_coefficients_binary64_exact':{
   'field_values':rational(b.field_values),
   'field_initial':rational(b.field_initial),
   'field_transition':rational(b.field_transition),
   'birth_rate':rational(b.birth_rate),
   'survival_by_site':rational(b.survival_by_site),
   'beta_initial':rational(m.group.beta_initial),
   'beta_parent_persistence':rational(m.group.persistence),
   'group_event_weights':rational(b.group_event_weights),
   'population_coupling':rational(b.population_coupling),
   'birth_site':rational(b.birth_site),
   'motion_transition':rational(b.motion_transition),
   'group_motion_coupling':rational(b.group_motion_coupling),
   'nongroup_motion_coupling':rational(b.nongroup_motion_coupling),
   'field_motion_gain':rational(b.field_motion_gain),
   'field_return_gain':rational(m.field_return_gain),
   'extent_initial_by_site':rational(m.extent_initial_by_site),
   'extent_transition_by_site':rational(m.extent_transition_by_site),
   'nuisance_shared_state_probability':rational(p.shared_state_probability),
   'sensor_A':{'relative_count_gain':rational(p.sensors['A'].relative_count_gain),'report_empty':rational(p.sensors['A'].report_empty),'report_nonempty':rational(p.sensors['A'].report_nonempty),'mark_bias':rational(p.sensors['A'].mark_bias)},
   'sensor_B':{'relative_count_gain':rational(p.sensors['B'].relative_count_gain),'report_empty':rational(p.sensors['B'].report_empty),'report_nonempty':rational(p.sensors['B'].report_nonempty),'mark_bias':rational(p.sensors['B'].mark_bias)},
   'mark_value':rational(0.25),
   'Gaussian_sensor_A':{k:rational(v) for k,v in m.observation.sensors['A'].items()},
   'Gaussian_sensor_B':{k:rational(v) for k,v in m.observation.sensors['B'].items()},
  },
  'opportunity_mask_exact':obs,
  'shared_nuisance_rule':'one shared 3-point nuisance within EACH epoch, marginalized once across both sensor opportunities',
  'two_survivors_history':{'name':'2_births_two_survive_no_late','initial_births':2,'initial_parent_beta_coordinates':4,'conditional_survivor_beta_coordinates':4,'initial_group':'STAY_SEPARATE_or_MERGE','next_group':'STAY_SPLIT_MERGE_source_supported','initial_sites':2,'next_sites':2,'initial_extents':2,'next_extents':2,'field_paths':4,'population':'Gibbs-normalized joint both-survive and no new birth','likelihood':'initial selection plus observed epoch0 B empty; epoch1 A empty B one marked Gaussian','certifier':'e7_e3g_d24i_pair_grid_refinement.py:certify_pair_refined_grid'},
  'survivor_newborn_history':{'name':'1_births_survive_1_late','initial_births':1,'initial_parent_beta_coordinates':2,'one_newborn_beta_coordinates':2,'conditional_survivor_beta_coordinates':2,'group_events':'STAY_SEPARATE_or_MERGE','population':'Gibbs 4-outcome shared normalizer, survival + exactly one birth','likelihood':'selection and shared nuisance retained at both epochs','certifier':'e7_e3g_d24i_mixed_births.py:certify_mixed_births'},
  'D24E_F_G_applicability':'D24G source-neutral polynomial/reciprocal operator cannot replace latent-dependent exponential spatial Gibbs or full Gaussian marked source without additional source-wise polynomial witnesses. D24I uses inherited rigorous source-aware interval enclosure and finer exact Beta cell masses instead. No surrogates or fitted midpoints.',
  'claim':'SOFT_ONLY','mandatory_ABSTAIN':True}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',type=Path,required=True);a.add_argument('--out',type=Path,required=True);z=a.parse_args()
 if z.out.exists():raise ValueError('overwrite refusal')
 z.out.write_text(json.dumps(run(z.root),sort_keys=True,indent=2,allow_nan=False)+'\n')
 print('factor audit',hashlib.sha256(z.out.read_bytes()).hexdigest())
