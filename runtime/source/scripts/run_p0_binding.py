"""Create and read back retrospective full-coordinate witness for archived N33.

Usage:
PYTHONPATH=<selected-source>:<patch-source> python scripts/run_p0_binding.py \
   --db <N33_original_sqlite> --out <empty_directory>
"""
from __future__ import annotations
import argparse,json,os
from pathlib import Path
from ffbbp_research_reference import p0_posterior_witness_builder as b
from ffbbp_research_reference import p0_independent_binding as v

def run(db,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    results=[]
    for gen in (1,2):
        witness=b.build(db,gen)
        file=out/f'P0_N33_GENERATION_{gen}_FULL_COORDINATE_WITNESS.json'
        file.write_text(b.canon(witness)+'\n')
        readback=json.loads(file.read_text())
        results.append(v.audit(readback,db))
    receipt={'schema':'FFBBP_P0_RETROSPECTIVE_AUDIT_RECEIPT_V1','classification':'PRIVATE',
             'claim':'SOFT_ONLY','retrospective_not_live_commit':True,
             'generations':results,
             'full_coordinates_verified':sum(x['historical_coordinates_verified'] for x in results),
             'n33_producer_archive_unchanged':True,
             'independent_off_host_authority':False}
    (out/'P0_N33_FULL_COORDINATE_RECEIPT.json').write_text(b.canon(receipt)+'\n')
    return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    print(json.dumps(run(a.db,a.out),indent=2))
