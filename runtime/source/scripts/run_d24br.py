"""Rebuild frozen D24BR finite source population/group certificates."""
from pathlib import Path
import argparse,json
from ffbbp.d24br_finite_k2_gate import produce, TV

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
 a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 for case in TV:
  x=produce(Path(a.source),case)
  (out/(case+'.D24BR_CERT.json')).write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
  print('CERTIFIED_FINITE_SOURCE',case,flush=True)
