"""Produce public observation-only local fixed-world numerics for independent audit.

These worlds are mathematical source states, not trusted physical oracle labels.
"""
import copy,hashlib,json
from pathlib import Path
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate

root=Path(__file__).resolve().parents[1]
raw=json.loads((root/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json').read_text())
mark=copy.deepcopy(raw)
mark['epochs'][0]['epoch']['opportunities'][1]['marks']=[[0.25]]
mark['epochs'][0]['epoch']['opportunities'][1]['raw_origin_sha256']=hashlib.sha256(b'D4:synthetic:source-B:t0:one_mark:0.25').hexdigest()
mark['epochs'][0]['epoch']['opportunities'][1]['source_sha256']=hashlib.sha256(b'D4:synthetic:source-B:t0:one_mark:source').hexdigest()
mark['epochs'][0]['epoch']['opportunities'][1]['calibration_id']='D4-local-synthetic-not-authenticated'
mark['quadrature_order']=2
(root/'evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json').write_text(json.dumps(mark,sort_keys=True,indent=2)+'\n')
model=GaussianGroupBridgeModel.from_dict(raw['model'])
profile=SelectedGaussianProfile.from_dict(raw['profile'])
a=transition_row(model,None,2)
witnesses=[]
for scenario_label,sc in [('EMPTY_MARK_RECORD',raw),('ONE_MARK_RECORD',mark)]:
 epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in sc['epochs'])
 for index in [0,34,1057]:
  old=a[index][0]
  new=transition_row(model,old,2)[-1][0]
  for t,w in [(0,old),(1,new)]:
   cert=fixed_world_any_epoch_binary64_subcertificate(model,epochs[t],profile,w)
   witnesses.append({'scenario_label':scenario_label,'first_world_index':index,
     'epoch':t,'world':w,'selected_epoch':sc['epochs'][t],
     'source_numeric_janossy':cert['source_binary64_float'],
     'source_error_upper_exact':cert['source_absolute_error_upper_exact'],
     'exact_real_interval':[cert['true_fixed_binary_W_density_lower_exact'],
                            cert['true_fixed_binary_W_density_upper_exact']]})
out={'schema':'FFBBP_E7_E3G_D4_FIXED_WORLD_NO_PHYSICAL_TRUTH_V1',
 'research_claim':'SOFT_ONLY','model':raw['model'],'profile':raw['profile'],
 'witnesses':witnesses,'physical_truth_not_established':True}
(root/'evidence/e7_e3g_d4_research/FIXED_WORLD_SOURCE_WITNESSES.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print(len(witnesses),'source Janossy fixed-world interval examples created')
