"""D24BT Phase4 two-case cold generation; the reviewer is a separate engine."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from ffbbp.d24bt_phase4_witnesses import CASES,generate,canonical
from tools.verify_d24bt_phase4_independent import inspect

def run(root,out):
    root,out=Path(root),Path(out)
    out.mkdir(parents=True,exist_ok=True)
    all_results=[]
    for case in CASES:
        cert=generate(root,case)
        review=inspect(root,case,cert)
        (out/(case+'.D24BT_PHASE4_CERT.json')).write_bytes(canonical(cert))
        (out/(case+'.D24BT_PHASE4_INDEPENDENT_REVIEW.json')).write_bytes(canonical(review))
        all_results.append((case,review['status'],review['witnesses_checked'],review['spatial_witnesses_checked']))
    return all_results

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    print(json.dumps(run(a.source,a.out)))
