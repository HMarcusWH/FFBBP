"""Run frozen Phase 14 parent-octant analysis in a read-only source tree."""
import argparse,json,sys
from pathlib import Path
from ffbbp.d24bt_phase14_octant import certify

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--root',required=True)
 p.add_argument('--case',required=True)
 p.add_argument('--out',required=True)
 a=p.parse_args()
 result=certify(Path(a.root),a.case,status=lambda *x:print('field pair complete:',*x,flush=True))
 dest=Path(a.out)
 if dest.exists():raise SystemExit('refuse overwrite existing certificate: '+str(dest))
 dest.parent.mkdir(parents=True,exist_ok=True)
 dest.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
 print(json.dumps({k:result[k] for k in ('case','new_count_TV_upper_exact','strict_outward_17dp_count_TV_upper','active_count','active_endpoint','improved_count_TV_strict','strictly_better_history_enclosure')}),flush=True)
if __name__=='__main__':main()
