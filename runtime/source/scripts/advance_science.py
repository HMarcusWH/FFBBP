"""Recompute the local synthetic science controls."""
import argparse
import hashlib
import sys
from pathlib import Path

from ffbbp.advance_science_design import RECORDS, run, serialized


def main():
    parser = argparse.ArgumentParser(description='Synthetic science replay')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--verify', action='store_true', help='compare with packaged receipt')
    modes.add_argument('--output', type=Path, help='save a new receipt without overwriting')
    args = parser.parse_args()
    data = serialized(run())
    if args.verify:
        if data != (RECORDS / 'science_receipt.json').read_bytes():
            parser.error('science receipt mismatch')
        print('PASS synthetic science replay', hashlib.sha256(data).hexdigest())
    elif args.output:
        with args.output.open('xb') as f:
            f.write(data)
    else:
        sys.stdout.buffer.write(data)


if __name__ == '__main__':
    main()
