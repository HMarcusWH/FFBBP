"""Frozen D3 source research outputs, never an operational field classifier."""
import argparse,json,sys
from pathlib import Path
from fractions import Fraction as F
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d3_survivor_beta_certificate import survivor_source_quantile_audit

ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--order',type=int,required=True)
    p.add_argument('--out',required=True)
    p.add_argument('--scenario',default=str(ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'))
    x=p.parse_args()
    inp=json.loads(Path(x.scenario).read_text())
    if set(inp)!={'schema','research_claim','model','profile','epochs','quadrature_order'} or inp['research_claim']!='SOFT_ONLY':
        raise ValueError('Source-locked scenario input and SOFT_ONLY required')
    m=GaussianGroupBridgeModel.from_dict(inp['model'])
    prof=SelectedGaussianProfile.from_dict(inp['profile'])
    r=survivor_source_quantile_audit(m,prof,x.order,tolerance=F(1,10**15))
    Path(x.out).write_text(json.dumps(r,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in r.items() if k!='details'},sort_keys=True))
if __name__=='__main__':main()
