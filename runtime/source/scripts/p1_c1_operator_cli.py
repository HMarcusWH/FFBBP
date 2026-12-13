#!/usr/bin/env python3
"""Offline synthetic FFBBP P1-C1 contract/fixture CLI; never starts a service."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from ffbbp import p1_c1_contracts as contract
from ffbbp import p1_c1_operator as operator
from tools.verify_p1_c1_journey import verify as independent_verify


def pairs_no_duplicates(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d


def main(argv=None):
    p=argparse.ArgumentParser(description='PRIVATE / SOFT_ONLY synthetic-only offline P1 C1 operations')
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('matrix')
    sub.add_parser('api-spec')
    run=sub.add_parser('run-public-fixture')
    run.add_argument('--outdir',type=Path,required=True)
    run.add_argument('--explicit-public-test-fixture',action='store_true',required=True)
    inspect=sub.add_parser('inspect-journal')
    inspect.add_argument('sqlite_path',type=Path)
    audit=sub.add_parser('verify-journey')
    audit.add_argument('journey_directory',type=Path)
    check=sub.add_parser('check-request')
    check.add_argument('request_json',type=Path)
    args=p.parse_args(argv)
    try:
        if args.action=='matrix':out=contract.build_matrix()
        elif args.action=='api-spec':out=contract.api_specification()
        elif args.action=='run-public-fixture':
            out=operator.run_public_test_fixture(args.outdir,
                    explicit_public_fixture=args.explicit_public_test_fixture)
        elif args.action=='inspect-journal':out=operator.inspect(args.sqlite_path,full=True)
        elif args.action=='verify-journey':out=independent_verify(args.journey_directory,full=True)
        else:
            if args.request_json.is_symlink() or args.request_json.stat().st_size>8192:
                raise ValueError('unsafe request file')
            raw=args.request_json.read_text('utf8')
            req=json.loads(raw,object_pairs_hook=pairs_no_duplicates,
                           parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
            matrix=contract.build_matrix()
            out=contract.validate_request(req,matrix,contract.digest(matrix))
        print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
        return 0
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as ex:
        print(json.dumps({'status':'REFUSED','reason':str(ex),
            'claim':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'},sort_keys=True))
        return 2

if __name__=='__main__':sys.exit(main())
