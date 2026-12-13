"""Recompute the original three-scan conditional numerical certificate."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ffbbp.advance_precision import audit, replay_decimal, replay_mpfr

RECORDS = Path(__file__).resolve().parents[2]/'records'


def run(*, fresh=False, output_dir=None):
    if fresh:
        mpfr = replay_mpfr()
        decimal = replay_decimal()
    else:
        mpfr = json.loads((RECORDS/'precision_mpfr.json').read_bytes())
        decimal = json.loads((RECORDS/'precision_decimal.json').read_bytes())
    summary = audit(RECORDS,decimal,mpfr,fresh=fresh)
    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(exist_ok=True, parents=True)
        for k,r in [('precision',summary),('precision_mpfr',mpfr),('precision_decimal',decimal)]:
            (out/(k+'.json')).write_text(json.dumps(r, sort_keys=True, indent=2, allow_nan=False)+'\n')
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fresh',action='store_true',help='Compile MPFR and rerun both 5,832-cell integrations')
    parser.add_argument('--output-dir',type=Path)
    opt = parser.parse_args()
    print(json.dumps(run(fresh=opt.fresh,output_dir=opt.output_dir), indent=2))
