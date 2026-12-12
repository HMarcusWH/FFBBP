#!/usr/bin/env python3
"""Independent, fail-closed read-only reviewer for C4B preflight receipts.

Does not elevate a host-admitted receipt to a production-security certificate.
"""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path

class ReviewError(ValueError):pass

def review(path,*,expected_policy_sha):
    d=json.loads(Path(path).read_text())
    if d.get('schema')!='FFBBP_P1_C4B_HOST_PREFLIGHT_V1':raise ReviewError('BAD_SCHEMA')
    if d.get('profile_sha256')!=expected_policy_sha:raise ReviewError('POLICY_CHANGED')
    if d.get('real_source_permissions')!=0 or d.get('production_qualified') is not False:
        raise ReviewError('FORBIDDEN_CLAIM_PROMOTION')
    if type(d.get('host_admitted')) is not bool:raise ReviewError('BAD_ADMISSION_TYPE')
    if d['host_admitted']:
        # Even a real writable cgroup host is only preflight-eligible.
        if not isinstance(d.get('delegated_cgroup_path'),str) or not d['delegated_cgroup_path'].startswith('/'):
            raise ReviewError('MISSING_DELEGATION_PROOF')
        verdict='HOST_PREFLIGHT_ELIGIBLE_ONLY_NOT_QUALIFIED'
    else:
        if not isinstance(d.get('reason'),str) or not d['reason'].startswith('C4B_'):
            raise ReviewError('MISSING_REFUSAL_REASON')
        verdict='HOST_BLOCKED'
    return {'schema':'FFBBP_P1_C4B_INDEPENDENT_PREFLIGHT_REVIEW_V1',
            'status':verdict,'host_enforcement_qualified':False,'full_release_allowed':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('receipt');p.add_argument('--policy-sha',required=True);a=p.parse_args()
    try: print(json.dumps(review(a.receipt,expected_policy_sha=a.policy_sha),sort_keys=True))
    except (ValueError,OSError,KeyError) as ex:
        print(json.dumps({'status':'REFUSED','reason':str(ex)}));return 2
    return 0
if __name__=='__main__':sys.exit(main())
