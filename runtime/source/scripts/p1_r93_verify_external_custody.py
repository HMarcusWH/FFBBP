#!/usr/bin/env python3
"""Offline verification; never sign, create keys, or promote a source or claim."""
import argparse,json,sys
from ffbbp.r93_external_custody_v1 import verify_chain,Refusal

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('policy','roster','roster-sha256','previous','expected-previous-sha256','current','journal','source-protocol'):
        parser.add_argument('--'+name,required=True)
    a=vars(parser.parse_args(argv))
    try:
        result=verify_chain(policy_path=a['policy'],roster_path=a['roster'],
            roster_sha256=a['roster_sha256'],previous_path=a['previous'],
            expected_previous_sha256=a['expected_previous_sha256'],
            current_path=a['current'],journal_path=a['journal'],
            source_protocol_path=a['source_protocol'])
        print(json.dumps(result,sort_keys=True));return 0
    except (Refusal,ValueError,OSError,KeyError,TypeError) as exc:
        print(json.dumps({'status':'REFUSED','reason':str(exc),
                          'full_release_authorized':False},sort_keys=True));return 2
if __name__=='__main__':sys.exit(main())
