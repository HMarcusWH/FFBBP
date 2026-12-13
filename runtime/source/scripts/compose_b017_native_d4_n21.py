"""N21 mathematical composition CLI, never edits frozen source."""
import argparse,json
from pathlib import Path
from ffbbp.b017_native_d4_n21 import make,canonical
from ffbbp.common import Refusal
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--indexed-archive',required=True);ap.add_argument('--native',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
 p=Path(a.out)
 if p.exists():raise Refusal('N21 no overwrite of existing evidence')
 out=make(a.root,a.indexed_archive,a.native)
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(canonical(out))
 print(json.dumps({'status':out['status'],'cases':{k:v['worst_reported_4_marginal_error_bound_display'] for k,v in out['cases'].items()}}))
