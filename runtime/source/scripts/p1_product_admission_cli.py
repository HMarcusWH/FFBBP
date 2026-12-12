#!/usr/bin/env python3
"""Operator CLI for the scoped P1 admission contract (never authorizes real data)."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from ffbbp import p1_product_admission_v1 as product
from ffbbp import p1_product_gateway_v4 as gateway
from ffbbp import d24bd_admission as review
from tools.verify_p1_product_admission_independent import verify


def _json(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)
def _distinct_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key: '+k)
        d[k]=v
    return d


def main(argv=None):
    p=argparse.ArgumentParser(description='FFBBP P1 synthetic-only source admission and clock contract')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('profiles',help='list profiles with explicit admissibility and claim boundaries')
    sub.add_parser('policy',help='print frozen synthetic-only policy and digest')
    real=sub.add_parser('check-real',help='parse an input JSON contract and FAIL CLOSED')
    real.add_argument('request_json',type=Path)
    audit=sub.add_parser('verify-journal',help='independently verify scoped synthetic posterior journal')
    audit.add_argument('sqlite_path',type=Path)
    audit.add_argument('--shallow',action='store_true',help='verify source/admission/role contracts without full posterior recompute')
    args=p.parse_args(argv)
    try:
        if args.command=='profiles':
            result={'profile_registry':gateway.register(),
                    'real_source_admission':'DENY_BY_DEFAULT',
                    'requesting_more_metadata_is_not_a_grant':True}
        elif args.command=='policy':
            pol=product.policy_fixture()
            result={'policy':pol,'sha256':product.policy_digest(pol),
                    'disposition':'SYNTHETIC_ONLY_NOT_INDEPENDENT_AUTHORITY'}
        elif args.command=='check-real':
            request=json.loads(args.request_json.read_text(encoding='utf8'),object_pairs_hook=_distinct_pairs,
                               parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON constant')))
            result=product.evaluate_real_source_request(request)
            print(_json(result));return 2
        else:
            rp=review.fixture_policy();pol=product.policy_fixture()
            result=verify(args.sqlite_path,rp,review.digest(rp),pol,product.policy_digest(pol),full=not args.shallow)
        print(_json(result));return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(_json({'decision':'REFUSED','reason':str(exc),'claim':'PRIVATE_SOFT_ONLY_ABSTAIN'}))
        return 2

if __name__=='__main__':sys.exit(main())
