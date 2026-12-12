"""Recompute synthetic tensor and frame-interface receipts."""
import argparse
import json
import sys
from ffbbp.advance_conformance import ROOT, run

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    data = (json.dumps(run(), sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    if args.verify:
        if data != (ROOT/'records/conformance.json').read_bytes():
            parser.error('contract receipt mismatch')
        print('PASS synthetic conformance checks, 0 native backends qualified')
    else:
        sys.stdout.buffer.write(data)
