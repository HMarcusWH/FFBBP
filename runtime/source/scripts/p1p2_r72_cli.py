#!/usr/bin/env python3
"""Private synthetic R7.2 three-profile CLI. No real-source or release claims."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from ffbbp import p1p2_r72_dispatch as D


def print_json(x):print(json.dumps(x,sort_keys=True,indent=2,allow_nan=False))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['capabilities','init','token','status','run','inspect','correct','verify'])
    p.add_argument('--db');p.add_argument('--case');p.add_argument('--profile')
    p.add_argument('--token');p.add_argument('--event-id');p.add_argument('--family',default='H')
    p.add_argument('--epoch',type=int);p.add_argument('--sensor');p.add_argument('--action')
    p.add_argument('--payload');p.add_argument('--generation',type=int);p.add_argument('--anchor')
    p.add_argument('--out')
    a=p.parse_args()
    if a.command=='capabilities':out=D.capabilities()
    else:
        if not a.db:p.error('--db required')
        if a.command=='init':
            if not a.case or not a.profile:p.error('--case and --profile required')
            broker=D.Broker.initialize(a.db,json.loads(Path(a.case).read_text()),a.profile)
        else:broker=D.Broker.open(a.db,a.profile)
        try:
            if a.command in ('init','token'):out=broker.token()
            elif a.command=='status':out=broker.status()
            elif a.command=='inspect':out=broker.inspect(a.generation)
            elif a.command=='run':
                if not a.token:p.error('--token required')
                out=broker.run(json.loads(Path(a.token).read_text()))
            elif a.command=='correct':
                if not (a.token and a.event_id and a.action and a.sensor and a.epoch is not None):
                    p.error('--token --event-id --action --sensor --epoch required')
                payload=json.loads(Path(a.payload).read_text()) if a.payload else None
                out=broker.correct(json.loads(Path(a.token).read_text()),a.event_id,a.family,a.epoch,
                                   a.sensor,a.action,payload)
            elif a.command=='verify':
                if not a.anchor:p.error('--anchor required')
                out=broker.verify(json.loads(Path(a.anchor).read_text()))
        finally:broker.close()
    if a.out:
        dst=Path(a.out)
        if dst.exists():raise D.Refusal('R72_REFUSE_OUTPUT_OVERWRITE')
        dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_text(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print_json(out)

if __name__=='__main__':main()
