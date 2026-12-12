"""Freeze D4 exact-rational denominator proof inputs/results, no model changes."""
import json
from pathlib import Path
from fractions import Fraction as F
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from ffbbp.e7_e3g_d4_two_epoch_reference import (
 exact_real_evidence_density_floor,empty_population_path_evidence_floor)

r=Path(__file__).resolve().parents[1]
out={}
for label,filename in [
 ('ORIGINAL_ZERO_RETURN',r/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'),
 ('ONE_GAUSSIAN_MARK',r/'evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json')]:
 s=json.loads(filename.read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model'])
 p=SelectedGaussianProfile.from_dict(s['profile'])
 ep=tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs'])
 u=exact_real_evidence_density_floor(m,ep,p)
 witness=empty_population_path_evidence_floor(m,ep,p)
 chosen=max(F(u['lower_exact']),F(witness['joint_evidence_density_lower_exact']))
 q2=json.loads((r/f'evidence/e7_e3g_d4_research/SOURCE_T2_Q2{"_MARKED" if label=="ONE_GAUSSIAN_MARK" else ""}.json').read_text())
 computed=q2['numeric_T2']['joint_T2_event_density_binary64']
 if computed < float(chosen):raise RuntimeError('Source q2 value below rigorous ideal-real floor: investigate')
 out[label]={
  'uniform_floor':u,
  'source_empty_birth_history_floor':witness,
  'stronger_lower_exact':str(chosen),'stronger_lower_display':float(chosen),
  'observed_numeric_q2_evidence_not_certified':computed,
  'numeric_comparison_not_proof':True,
  'source_binary64_ratio_error_certified':False,
 }
d={'schema':'FFBBP_E7_E3G_D4_TWO_EPOCH_GAUSSIAN_DENOMINATOR_FLOORS_V1',
 'claim':'SOFT_ONLY','decision':'ABSTAIN','records':out,
 'certifies_continuous_W_ideal_real_source_normalized_evidence_density_positive':True,
 'certifies_actual_python_binary64_rounded_integral':False,
 'certifies_posterior_numerator_or_conditional_ratio':False}
path=r/'evidence/e7_e3g_d4_research/TWO_EPOCH_RATIONAL_DENOMINATOR_FLOORS.json'
path.write_text(json.dumps(d,sort_keys=True,indent=2)+'\n')
print('D4 exact-real denominator witness:',[(k,v['stronger_lower_display']) for k,v in out.items()])
