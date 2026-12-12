#!/usr/bin/env python3
"""Versioned private two-profile synthetic FFBBP operator CLI (no network service)."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from ffbbp import p1p2_r5_dispatch as r5
from ffbbp_research_reference import p1p2_r5_offline_router as read_only


def read_json(path):return json.loads(Path(path).read_text(encoding='utf-8'))

def execute(args):
    if args.operation=='capabilities':return r5.capabilities()
    if args.operation=='init':
        t=r5.Broker.initialize(args.db,read_json(args.case),args.profile)
        try:return {'schema':r5.SCHEMA,'profile_id':t.spec.profile_id,'anchor':t.anchor(),'source':t.token(),
                    'claim':t.status()['claim'],'programme_release':r5.DENIAL}
        finally:t.close()
    if args.operation=='verify':
        expected=read_json(args.anchor)
        return read_only.verify_database(args.db,expected,args.profile)
    t=r5.Broker.open(args.db,args.profile)
    try:
        if args.operation=='status':return t.status()
        if args.operation=='inspect':return t.inspect(args.generation)
        if args.operation=='anchor':return t.anchor()
        if args.operation=='run':return t.run(read_json(args.token))
        if args.operation=='correct':
            return {'schema':r5.SCHEMA,'profile_id':t.spec.profile_id,'source':t.correct(
                read_json(args.token),args.event_id,args.family,args.epoch,args.sensor,
                args.action,read_json(args.payload) if args.payload else None),
                'status':'SOURCE_REVISION_UNVERIFIED','claim':'ABSTAIN',
                'programme_release':r5.DENIAL}
        raise r5.Refusal('R5_UNKNOWN_OPERATOR_ACTION')
    finally:t.close()


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    sub.add_parser('capabilities')
    for action in ('init','status','inspect','anchor','run','correct','verify'):
        x=sub.add_parser(action)
        x.add_argument('--db',required=True)
        x.add_argument('--profile',required=True)
        if action=='init':x.add_argument('--case',required=True)
        if action=='inspect':x.add_argument('--generation',type=int)
        if action in ('run','correct'):x.add_argument('--token',required=True)
        if action=='correct':
            x.add_argument('--event-id',required=True)
            x.add_argument('--family',required=True,choices=['H','C','O'])
            x.add_argument('--epoch',required=True,type=int)
            x.add_argument('--sensor',required=True,choices=['A','B'])
            x.add_argument('--action',required=True,choices=['CORRECT','WITHDRAW','RETURN'])
            x.add_argument('--payload')
        if action=='verify':x.add_argument('--anchor',required=True)
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    try:
        print(json.dumps(execute(args),sort_keys=True,indent=2,allow_nan=False))
        return 0
    except Exception as exc:
        print('REFUSED:',type(exc).__name__+': '+str(exc),file=sys.stderr)
        return 2

if __name__=='__main__':sys.exit(main())
