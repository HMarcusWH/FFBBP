#!/usr/bin/env python3
"""Small bounded R8.1 five-profile CLI. No production source admission."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from ffbbp import p1p2_r81_dispatch as D

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('capabilities');d=sub.add_parser('demo');d.add_argument('--out',required=True)
    a=p.parse_args()
    if a.command=='capabilities':print(json.dumps(D.capabilities(),indent=2,sort_keys=True));return
    from scripts.p1p2_r81_demo import run
    print(json.dumps(run(Path(a.out)),indent=2,sort_keys=True))

if __name__=='__main__':main()
