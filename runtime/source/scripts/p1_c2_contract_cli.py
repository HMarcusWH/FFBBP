#!/usr/bin/env python3
"""P1-C2 local contract/denial CLI; no network, ingestion or posterior authority."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from ffbbp import p1_c2_contracts as c2, p1_c2_migrations as mig


def _strict_json(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise c2.Refusal('C2_DUPLICATE_JSON_FIELD')
            d[k]=v
        return d
    def nonfinite(t):raise c2.Refusal('C2_NONFINITE_JSON_CONSTANT')
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise c2.Refusal('C2_INPUT_MISSING_OR_SYMLINK')
    if path.stat().st_size>1024*1024:raise c2.Refusal('C2_INPUT_TOO_LARGE')
    return json.loads(path.read_text('utf-8'),object_pairs_hook=pairs,parse_constant=nonfinite)


def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    sub=a.add_subparsers(dest='action',required=True)
    sub.add_parser('verify-bundle');sub.add_parser('list-targets')
    v=sub.add_parser('check-opportunity');v.add_argument('json_file')
    p=sub.add_parser('propose-reference-port');p.add_argument('source_profile');p.add_argument('target_profile');p.add_argument('card_sha256')
    q=sub.add_parser('check-qualification');q.add_argument('json_file')
    args=a.parse_args(argv)
    try:
        portfolio,accept,api,ps,ass,ais=c2.load_frozen_bundle()
        c2.verify_bundle(portfolio,accept,api,ps,ass,ais)
        registry_file=c2.SOURCE/'release/P1_C2_MIGRATION_REGISTRY.json'
        reg=_strict_json(registry_file)
        if reg!=mig.build_registry():raise c2.Refusal('C2_MIGRATION_FILE_MISMATCH')
        if args.action=='verify-bundle':out={'portfolio_sha256':ps,'acceptance_sha256':ass,'api_sha256':ais,
                                             'migration_sha256':c2.digest(reg),'decision':'VALID_CONTRACT_RELEASE_DENIED'}
        elif args.action=='list-targets':out={'targets':[{'id':p['profile_id'],'family':p['family'],
                                                         'inclusion':p['inclusion'],'accepted':False}
                                                        for p in portfolio['target_profiles']],
                                              'real_source_admissions':0}
        elif args.action=='check-opportunity':out=mig.validate_opportunity(_strict_json(args.json_file))
        elif args.action=='propose-reference-port':out=mig.propose_reference_port(args.source_profile,args.target_profile,args.card_sha256,reg)
        elif args.action=='check-qualification':out=c2.candidate_disposition(_strict_json(args.json_file))
        else:raise c2.Refusal('C2_OPERATION_NOT_IMPLEMENTED')
        print(json.dumps(out,sort_keys=True,indent=2));return 0
    except (c2.Refusal,ValueError,UnicodeError,OSError) as err:
        print(json.dumps({'decision':'REFUSED','reason':getattr(err,'code',str(err))},sort_keys=True));return 2

if __name__=='__main__':sys.exit(main())
