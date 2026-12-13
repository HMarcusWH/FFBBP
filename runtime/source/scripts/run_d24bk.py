"""Generate source-pinned D24BK integrated Beta-only parent-grid certificates."""
import argparse,json
from pathlib import Path
from ffbbp.d24bk_parent_grid import produce,CASES
p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
for case in CASES:
    cert=produce(Path(a.source),case)
    (out/(case+'.D24BK_CERT.json')).write_text(json.dumps(cert,sort_keys=True,indent=2)+'\n')
    print(case,cert['joint_two_axis_matrices']['16']['cells'])
