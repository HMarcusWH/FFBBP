"""Assemble deterministic, preselected support-index high-precision witness pack."""
import json
from pathlib import Path
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile
from ffbbp.e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate
from ffbbp.e7_e3g_d11_mark_catalog import recursive_tuple
root=Path(__file__).resolve().parents[1]
s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
idx=json.loads((root/'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json').read_text())
m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile']);e=tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs'])
refs=[]
for epoch,chosen in ((0,[0,48,105,211,305]),(1,[0,60,666,1500,2222,3333,4444,5555,6641])):
 for i in chosen:
  w=recursive_tuple(idx['entries'][epoch][i]['source_order_representative_worlds'][0])
  c=fixed_world_any_epoch_binary64_subcertificate(m,e[epoch],p,w)
  refs.append({'epoch':epoch,'support_index':i,'world':w,
      'certified_ideal_interval':[c['true_fixed_binary_W_density_lower_exact'],c['true_fixed_binary_W_density_upper_exact']],
      'source_binary64':c['source_binary64_float'],
      'certified_source_abs_error_upper_exact':c['source_absolute_error_upper_exact']})
out={'schema':'FFBBP_D11_SOURCE_SEPARATED_MARK_WITNESSES_V1','claim':'SOFT_ONLY',
 'selection_method':'fixed support indices committed in D11_make_witnesses.py',
 'model':s['model'],'profile':s['profile'],'epochs':s['epochs'],'witnesses':refs,
 'simulated_observations_only':True}
f=root/'evidence/e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json'
f.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print('witnesses',len(refs),'bytes',f.stat().st_size)
