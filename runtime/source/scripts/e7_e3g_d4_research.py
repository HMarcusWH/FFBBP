"""Run B017/E7-E3G D4 research without altering frozen older modules."""
from __future__ import annotations
import argparse, hashlib, json, sys, time
from pathlib import Path
from ffbbp.common import Refusal, BudgetExceeded, NumericInconclusive
from ffbbp.e7_e3g_d4_two_epoch_reference import (from_scenario,
  exact_real_evidence_density_floor, fixed_world_any_epoch_binary64_subcertificate)
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from ffbbp.e7_e3g_population_quadrature import transition_row

ap=argparse.ArgumentParser()
ap.add_argument('--scenario',required=True)
ap.add_argument('--out',required=True)
ap.add_argument('--q',type=int,default=2)
ap.add_argument('--arcs',type=int,default=1500000)
args=ap.parse_args()
s=json.loads(Path(args.scenario).read_text());s['quadrature_order']=args.q
m=GaussianGroupBridgeModel.from_dict(s['model'])
p=SelectedGaussianProfile.from_dict(s['profile'])
ep=tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs'])
t=time.monotonic()
try:
 floor=exact_real_evidence_density_floor(m,ep,p)
 numeric=from_scenario(s,max_total_arcs=args.arcs)
 first=transition_row(m,None,args.q)
 examples=[]
 for epoch,world in [(ep[0],first[0][0]),(ep[1],first[-1][0])]:
  examples.append(fixed_world_any_epoch_binary64_subcertificate(m,epoch,p,world))
 output={'schema':'FFBBP_E7_E3G_D4_RESEARCH_RESULT_V1','claim':'SOFT_ONLY',
  'decision':'ABSTAIN','numeric_T2':numeric,'ideal_denominator_floor':floor,
  'fixed_world_gaussian_numeric_subcertificates':examples,
  'research_runtime_seconds':time.monotonic()-t}
except (BudgetExceeded,Refusal,NumericInconclusive) as exc:
 output={'schema':'FFBBP_E7_E3G_D4_RESEARCH_RESULT_V1','claim':'SOFT_ONLY',
  'decision':'ABSTAIN','status':'BUDGET_REFUSAL' if isinstance(exc,BudgetExceeded) else 'REFUSED',
  'refusal_reason':str(exc),'research_runtime_seconds':time.monotonic()-t}
pth=Path(args.out);pth.parent.mkdir(parents=True,exist_ok=True)
pth.write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in output.items() if k not in ('numeric_T2','ideal_denominator_floor','fixed_world_gaussian_numeric_subcertificates')},indent=2),flush=True)
if output.get('status'):sys.exit(2)
