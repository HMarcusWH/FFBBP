"""D24BI private pointwise exact-real positive-source witness generator."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp.d24bi_positive_path_audit import CASES,run

p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
a=p.parse_args();o=Path(a.output);o.mkdir(parents=True,exist_ok=True)
for case in CASES:
    doc=run(Path(a.source),case)
    (o/(case+'.D24BI_CERT.json')).write_text(json.dumps(doc,indent=2,sort_keys=True)+'\n')
    print(case,'certified pointwise paths',doc['path_count'])
