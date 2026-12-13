"""Source-frozen q2 independent ten-class evidence accounting diagnostic.

Only recorded preexisting unmodified source finite-grid computations are read.
No new inference, rigorous floating error, or continuum-q2 error is inferred.
"""
from pathlib import Path
import json,hashlib
from fractions import Fraction as Q
SCHEMA='FFBBP_D21_SOURCE_FROZEN_Q2_TEN_CLASS_EXHAUSTIVE_ACCOUNTING_V1'


def compute(root):
 root=Path(root);r=root/'evidence'
 def read(n,name):return json.loads((r/f'e7_e3g_d{n}_research'/name).read_text())
 d14=read(14,'D14_ADAPTIVE_LEAVES_64.json')
 d16=read(16,'D16_UNMODIFIED_SOURCE_Q2.json')
 d17=read(17,'D17_UNMODIFIED_SOURCE_Q2.json')
 d18=read(18,'D18_SOURCE_Q2_DIAGNOSTIC.json')
 d19=read(19,'D19_UNMODIFIED_SOURCE_Q2.json')
 d20=read(20,'D20_SOURCE_Q2.json')
 d21=read(21,'D21_SOURCE_Q2.json')
 partition=read(21,'D21_COMPLETE_PARTITION.json')
 full=read(11,'D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json')
 ids={k:full[k] for k in ('model_sha256','profile_sha256','observations_sha256')}
 # Some historical diagnostic schemas store only the model digest. The
 # corresponding independently SHA-locked integral stage carries all three.
 d17_frozen=read(17,'D17_FULL_TWO_NEWBORNS_GRID_3.json')
 for z in (d14,d16,d17,d17_frozen,d18,d19,d20,d21):
  if any(z[k]!=v for k,v in ids.items() if k in z):
   raise ValueError('D21 source-q2 decomposition scenario mismatch')
 for n,name in ((14,'D14_ADAPTIVE_LEAVES_64.json'),(15,'D15_INDEPENDENT_SOURCE_Q2.json'),
                (16,'D16_UNMODIFIED_SOURCE_Q2.json'),(17,'D17_UNMODIFIED_SOURCE_Q2.json'),
                (18,'D18_SOURCE_Q2_DIAGNOSTIC.json'),(19,'D19_UNMODIFIED_SOURCE_Q2.json'),
                (20,'D20_SOURCE_Q2.json')):
  lock=read(n,f'D{n}_FROZEN_CONTENT_HASHES.json')
  p=r/f'e7_e3g_d{n}_research'/name
  if lock['sha256_by_name'].get(name)!=hashlib.sha256(p.read_bytes()).hexdigest():
   raise ValueError('D21 source-q2 historical diagnostic digest mismatch')
 if (d21['first_singleton_q2_states']!=32 or
     d21['complete_mixed_source_paths']!={'replacement':1024,'survive_newborn':32768} or
     full['full_transition_arcs']!=1153156):
  raise ValueError('D21 source-q2 finite-grid workload changed')
 # D14's ideal q2 interval is much narrower than binary64 rounding. Its
 # midpoint is explicitly only a NUMERICAL comparison diagnostic.
 d14q2=float((Q(d14['ideal_finite_q2_same_history_density_lower_exact'])+
              Q(d14['ideal_finite_q2_same_history_density_upper_exact']))/2)
 vals={
  '0_births_0_late':partition['ten_exhaustive_disjoint_structural_classes']['0_births_0_late']['lower_display'],
  '0_births_1_late':d16['single_newborn_q2_numeric'],
  '0_births_2_late':d17['total_two_newborn_source_q2'],
  '1_births_extinct_no_late':d14q2,
  '1_births_survive_no_late':read(15,'D15_INDEPENDENT_SOURCE_Q2.json')['unmodified_source_q2_survivor_history_density_binary64'],
  '1_births_extinct_1_late':d21['replacement_q2_source_binary64'],
  '1_births_survive_1_late':d21['survive_newborn_q2_source_binary64'],
  '2_births_extinct_no_late':d18['two_epoch_initial_two_both_extinct_source_q2_numeric'],
  '2_births_one_survive_no_late':d19['numeric_q2_stratum_contribution'],
  '2_births_two_survive_no_late':d20['source_q2_likelihood_contribution_binary64']}
 if set(vals)!=set(partition['ten_exhaustive_disjoint_structural_classes']):
  raise ValueError('D21 source-q2 partition incomplete')
 source_sum=sum(vals.values());overall=full['joint_T2_event_density_binary64']
 if abs(source_sum-overall)>1e-14:raise ValueError('D21 source-q2 structural sum mismatches original full solver')
 return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERIC_STRUCTURAL_PARITY_ONLY',
   'model_sha256':full['model_sha256'],'profile_sha256':full['profile_sha256'],
   'observations_sha256':full['observations_sha256'],
   'original_d11_full_second_mark_q2_density_binary64':overall,
   'independent_ten_class_q2_density_binary64':source_sum,
   'absolute_binary64_sum_difference':abs(source_sum-overall),
   'ten_class_source_q2_diagnostic_contributions':vals,
   'original_q2_transition_arcs':full['full_transition_arcs'],
   'new_mixed_birth_path_counts':d21['complete_mixed_source_paths'],
   'whole_frozen_q2_source_inference_structural_paths_accounted_for':True,
   'does_not_certify_continuous_W_vs_q2_error':True,
   'does_not_certify_physical_source_or_deployment':True,
   'mandatory_abstention':True}

if __name__=='__main__':
 import argparse
 from pathlib import Path
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 args=a.parse_args();d=compute(args.root);p=Path(args.out);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
 print('D21 ten-class source q2',d['independent_ten_class_q2_density_binary64'],d['absolute_binary64_sum_difference'])
