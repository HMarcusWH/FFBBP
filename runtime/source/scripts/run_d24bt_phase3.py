"""Generate one original source-locked controlled log-Beta Phase3 certificate."""
import argparse
from pathlib import Path
from ffbbp.d24bt_phase3_case_witnesses import CASES,certificate,serialize
p=argparse.ArgumentParser()
p.add_argument('--source',required=True)
p.add_argument('--case',choices=CASES,required=True)
p.add_argument('--out',required=True)
a=p.parse_args()
blob=serialize(certificate(Path(a.source),a.case))
p=Path(a.out);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(blob)
print(f'{a.case}: {len(blob)} bytes; controlled-only; original NUMERIC_INCONCLUSIVE')
