"""D19 frozen exact-Beta single-survivor proof stages and strict disjoint merge."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d19_initial_pair_single_survivor import certify_initial_pair_one_survivor,SCHEMA
from scripts.e7_e3g_d16_freeze import load

FOLDER='evidence/e7_e3g_d19_research'
STAGES=(('D19_INITIAL_PAIR_SINGLETON_G1.json',1,None),
        ('D19_INITIAL_PAIR_SINGLETON_G2.json',2,None),
        ('D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json',2,Q(2,5)))

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,d):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+'\n')

def merge(root):
 root=Path(root);folder=root/FOLDER
 stages=[read(folder/name) for name,_,_ in STAGES]
 ident={(s.get('model_sha256'),s.get('profile_sha256'),s.get('observations_sha256')) for s in stages}
 if len(ident)!=1:raise Refusal('D19 mismatched source among stages')
 for s,(name,grid,radius) in zip(stages,STAGES):
  if (s.get('schema')!=SCHEMA or s.get('claim')!='SOFT_ONLY'
   or s.get('decision')!='ABSTAIN_OTHER_INITIAL_PAIR_HISTORY_CLASSES_OPEN'
   or s.get('grid')!=grid or s.get('cell_count')!=grid**4
   or s.get('path_contribution_terms')!=grid**4*256
   or s.get('moment_radius_exact')!=(str(radius) if radius else None)
   or s.get('exact_birth_Beta_partition_mass')!='1'
   or s.get('all_first_field_group_site_extent_survivor_id_next_field_motion_and_transition_extent') is not True
   or s.get('two_survivor_or_mixed_newborn_histories_certified') is not False
   or s.get('full_continuous_W_posterior_or_q2_bias_certified') is not False
   or s.get('real_world_source_or_deployment_qualified') is not False
   or s.get('mandatory_abstention') is not True):
   raise Refusal('D19 unsupported stage or illicit scientific claim')
  if not 0<Q(s['continuous_density_lower_exact'])<=Q(s['continuous_density_upper_exact']):
   raise Refusal('D19 invalid proof bounds')
 lower=max(Q(s['continuous_density_lower_exact']) for s in stages)
 upper=min(Q(s['continuous_density_upper_exact']) for s in stages)
 if not 0<lower<upper:raise Refusal('D19 contradictory stage enclosure intersection')
 p=root/'evidence/e7_e3g_d18_research';old=p/'D18_FINAL_MATHEMATICAL_CERTIFICATE.json'
 locked=read(p/'D18_FROZEN_CONTENT_HASHES.json')
 if sha(old)!=locked['sha256_by_name'][old.name]:
  raise Refusal('D19 immutable D18 mathematical predecessor hash mismatch')
 prior=read(old);ids=next(iter(ident))
 if ((prior.get('model_sha256'),prior.get('profile_sha256'),prior.get('observations_sha256'))!=ids
   or prior.get('mandatory_abstention') is not True
   or prior.get('full_continuous_W_posterior_or_global_q2_bias_certified') is not False
   or prior.get('two_initial_birth_survivor_histories_certified') is not False
   or prior.get('full_two_initial_birth_then_both_extinct_group_field_site_extent_support') is not True):
   raise Refusal('D19 predecessor claim/identity violated')
 old_floor=Q(prior['new_full_observation_evidence_lower_exact'])
 source=read(folder/'D19_UNMODIFIED_SOURCE_Q2.json')
 qmc=read(folder/'D19_INDEPENDENT_SOBOL_DIAGNOSTIC.json')
 wit=read(folder/'D19_INDEPENDENT_105DIGIT_WITNESSES.json')
 if ((source.get('model_sha256'),source.get('profile_sha256'),source.get('observations_sha256'))!=ids
   or source.get('source_transition_kernel_and_selected_likelihood_unchanged') is not True
   or source.get('initial_two_birth_states')!=1024
   or source.get('second_epoch_complete_singleton_paths')!=65536
   or source.get('per_survivor_id_path_counts')!=[32768,32768]
   or source.get('no_floating_point_or_continuous_W_quadrature_certification') is not True
   or source.get('mandatory_abstention') is not True):
   raise Refusal('D19 unmodified q2 source diagnostic missing or changed')
 v=Q.from_float(source['numeric_q2_stratum_contribution'])
 if not lower<v<upper:raise Refusal('D19 q2 source diagnostic outside exact-real enclosure')
 if (qmc.get('independent_of_D19_interval_implementation') is not True
     or qmc.get('not_a_quadrature_error_certificate') is not True
     or set(qmc.get('results',{}))!={'5','7'}
     or any(not lower<Q.from_float(x['mean'])<upper for x in qmc['results'].values())):
   raise Refusal('D19 source-free 6D diagnostic missing or outside enclosure')
 if (wit.get('all_witnesses_contained') is not True or
    wit.get('not_an_end_to_end_posterior_or_quadrature_certificate') is not True or
    len(wit.get('cases',[]))!=4 or any(not all(c.get(k) is True for k in (
       'source_free_population_singleton_contained','source_free_marked_likelihood_contained',
       'source_free_conditional_Beta_moments_contained')) for c in wit['cases'])):
   raise Refusal('D19 source-free 105-digit audit missing')
 new=old_floor+lower
 return {'schema':'FFBBP_D19_COMPLETE_INITIAL_PAIR_SINGLETON_SURVIVOR_DISJOINT_EVIDENCE_V1',
   'claim':'SOFT_ONLY','decision':'ABSTAIN_INCOMPLETE_CONTINUOUS_W_HISTORY_BUDGET',
   'model_sha256':ids[0],'profile_sha256':ids[1],'observations_sha256':ids[2],
   'inherited_D18_mathematical_certificate_sha256':sha(old),
   'inherited_D18_full_observation_evidence_lower_exact':str(old_floor),
   'complete_initial_pair_exactly_one_survivor_density_lower_exact':str(lower),
   'complete_initial_pair_exactly_one_survivor_density_upper_exact':str(upper),
   'new_full_observation_evidence_lower_exact':str(new),
   'new_full_observation_evidence_lower_display':float(new),
   'improvement_over_D18_exact':str(new/old_floor),
   'disjoint_N0_two_N1_singleton_vs_D18_N1_zero_proved':True,
   'all_two_initial_birth_one_survivor_discrete_configs_integrated':True,
   'source_q2_contribution_DIAGNOSTIC_ONLY':source['numeric_q2_stratum_contribution'],
   'independent_Sobol_contributions_DIAGNOSTIC_ONLY':qmc['results'],
   'independent_105digit_witness_count':len(wit['cases']),
   'all_two_initial_birth_two_survivor_histories_certified':False,
   'all_mixed_survivor_newborn_histories_certified':False,
   'global_evidence_q2_error_or_continuous_W_posterior_certified':False,
   'source_qualified_for_physical_or_production_use':False,
   'mandatory_abstention':True,'frozen_stage_names':[s[0] for s in STAGES]}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
 p.add_argument('--mode',required=True,choices=('stage','merge'));p.add_argument('--grid',type=int)
 p.add_argument('--moments',action='store_true');a=p.parse_args();root=Path(a.root)
 if a.mode=='stage':
  if (a.grid,a.moments) not in ((1,False),(2,False),(2,True)):
   raise Refusal('D19 unsupported frozen proof stage')
  out=certify_initial_pair_one_survivor(*load(root),grid=a.grid,moment_radius=Q(2,5) if a.moments else None)
 else:out=merge(root)
 save(a.out,out)
 print('PASS D19',a.mode,out.get('continuous_density_lower_display',out.get('new_full_observation_evidence_lower_display')))
