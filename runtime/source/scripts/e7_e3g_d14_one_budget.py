"""One bounded D14 exact-Fraction integration stage; avoids shared caches."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.e7_e3g_d14_adaptive_stratum import source_pinned_adaptive_stratum,source_pinned_one_birth_extinct_interval

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--mode',choices=('adaptive','uniform'),required=True);p.add_argument('--budget',type=int,required=True);p.add_argument('--out',required=True);a=p.parse_args()
 s=json.loads((Path(a.root)/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model']); pr=SelectedGaussianProfile.from_dict(s['profile']); ep=tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs'])
 r=(source_pinned_adaptive_stratum if a.mode=='adaptive' else source_pinned_one_birth_extinct_interval)(m,pr,ep,a.budget)
 Path(a.out).write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n')
 print('PASS D14',a.mode,a.budget,'width',r['width_display'])
if __name__=='__main__':main()
