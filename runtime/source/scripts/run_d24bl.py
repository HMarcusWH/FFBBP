"""Deterministic D24BL original complete survivor-history producer."""
from pathlib import Path
import argparse,json
from ffbbp.d24bl_complete_survivor import certify
from ffbbp.d24bj_survivor_origin_audit import CASES
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 root=Path(a.source);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 for case in CASES:
  v=certify(root,case,8)
  (out/(case+'.D24BL_CERT.json')).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
  print(case, v['active_count'], v['active_endpoint'],float(__import__('fractions').Fraction(v['count_TV_upper_exact'])))
