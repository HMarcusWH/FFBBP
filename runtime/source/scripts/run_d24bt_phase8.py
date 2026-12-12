"""Reproduce D24BT Phase8 exhaustive k2/s2 conditional Beta cell certificates."""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import json,argparse
from ffbbp.d24bt_phase8_parent_dependent_cells import CASES,canon,produce_full_4096
from tools.verify_d24bt_phase8_independent import review


def run(root,out):
    root,out=Path(root),Path(out)
    out.mkdir(parents=True,exist_ok=True)
    hashes={}
    for case in CASES:
        cert=out/f'{case}.D24BT_PHASE8_FULL_K2_CERT.json'
        cert.write_bytes(canon(produce_full_4096(root,case)))
        check=out/f'{case}.D24BT_PHASE8_INDEPENDENT_REVIEW.json'
        check.write_bytes(canon(review(root,case,cert)))
        hashes[case]={'certificate_sha256':sha256(cert.read_bytes()).hexdigest(),
                      'review_sha256':sha256(check.read_bytes()).hexdigest()}
    return hashes

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path('.'))
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(run(args.root,args.output),indent=2,sort_keys=True))
