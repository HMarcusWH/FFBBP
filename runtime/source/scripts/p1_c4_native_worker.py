#!/usr/bin/env python3
"""Fixed-purpose trusted synthetic native child: no C3 job-ledger access by code.

Run only from the pinned C4 supervisor. This is *not* a confinement barrier
against malicious same-UID Python or malicious third-party packages.
"""
from __future__ import annotations
import ctypes,hashlib,json,os,resource,sys
from pathlib import Path
SRC=Path(__file__).resolve().parents[1]
PROFILE_PATH=SRC/'release'/'P1_C4_LOCAL_HOST_PROFILE.json'
profile_bytes=PROFILE_PATH.read_bytes()
if hashlib.sha256(profile_bytes).hexdigest()!=os.environ.get('FFBBP_C4_PROFILE_SHA256'):
    sys.exit(28)
limits=json.loads(profile_bytes)
if os.name!='posix' or sys.platform!='linux' or limits['platform']!='linux':sys.exit(29)
resource.setrlimit(resource.RLIMIT_AS,(limits['rlimit_address_space_bytes_per_process'],limits['rlimit_address_space_bytes_per_process']))
resource.setrlimit(resource.RLIMIT_CPU,(limits['rlimit_cpu_seconds_per_process'],limits['rlimit_cpu_seconds_per_process']))
resource.setrlimit(resource.RLIMIT_NOFILE,(limits['rlimit_open_files_per_process'],limits['rlimit_open_files_per_process']))
# PR_SET_NO_NEW_PRIVS; no privilege elevation through exec. Not a namespace sandbox.
if limits['require_no_new_privs'] and ctypes.CDLL(None,use_errno=True).prctl(38,1,0,0,0)!=0:
    sys.exit(30)
os.umask(0o077)
sys.path.insert(0,str(SRC))
from ffbbp.p1_c3_service import SyntheticService, PROFILE, STEPS, Refusal
from ffbbp import p1_c1_operator as op, p1_product_gateway_v4 as gateway
from ffbbp import p1_product_admission_v1 as product
from ffbbp import d24bd_admission as review


def parse_grant():
    raw=sys.stdin.buffer.readline(8193)
    if len(raw)>8192 or not raw.endswith(b'\n'):raise Refusal('C4_BAD_WORKER_GRANT')
    def strict_pairs(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise Refusal('C4_DUPLICATE_WORKER_GRANT_KEY')
            d[k]=v
        return d
    g=json.loads(raw,object_pairs_hook=strict_pairs)
    if type(g) is not dict or set(g)!={'schema','grant_id','job_id','expected_generation','step','native_path','model_digest'}:
        raise Refusal('C4_WORKER_GRANT_SCHEMA')
    if g['schema']!='FFBBP_P1_C4_NATIVE_GRANT_V1' or g['step'] not in STEPS:
        raise Refusal('C4_WORKER_STEP_REFUSED')
    if type(g['expected_generation']) is not int or not 0<=g['expected_generation']<7:
        raise Refusal('C4_WORKER_GENERATION_INVALID')
    if STEPS[g['expected_generation']]!=g['step']:raise Refusal('C4_WORKER_STEP_SEQUENCE')
    if not isinstance(g['grant_id'],str) or len(g['grant_id'])!=38 or not g['grant_id'].startswith('grant-'):
        raise Refusal('C4_WORKER_GRANT_ID_INVALID')
    if not isinstance(g['job_id'],str) or len(g['job_id'])!=36 or not g['job_id'].startswith('job-'):
        raise Refusal('C4_WORKER_JOB_ID_INVALID')
    p=Path(g['native_path'])
    if not p.is_absolute() or p.name!='model.sqlite' or p.parent.name!=g['job_id'] or p.parent.parent.name!='jobs':
        raise Refusal('C4_WORKER_NATIVE_PATH_INVALID')
    if p.is_symlink() or p.parent.is_symlink() or p.parent.stat().st_mode&0o077:
        raise Refusal('C4_WORKER_NATIVE_PATH_NOT_PRIVATE')
    if g['model_digest']!=next(x for x in __import__('ffbbp.p1_c2_contracts',fromlist=['']).read_c1()['registered_profiles'] if x['profile_id']==PROFILE)['registered_card_sha256']:
        raise Refusal('C4_WORKER_MODEL_SUBSTITUTION')
    return g,p


def main():
    grant,path=parse_grant()
    rp,rh,policy,ph=op._policies()
    owner=gateway.open_owner(PROFILE,path,create=not path.exists(),
                  review_policy=rp,review_sha=rh,product_policy=policy,product_sha=ph)
    item=SyntheticService.issue(grant['step'])
    admission=product.make_receipt(item,policy,ph)
    result=owner.commit(item,review.fixture_reviews(item),
                        admission_receipt=admission,expected_generation=grant['expected_generation'])
    if result['generation']!=grant['expected_generation']+1 or result.get('reviewed') is not True:
        raise Refusal('C4_NATIVE_OWNER_MUST_INDEPENDENTLY_REVIEW')
    # This is a raw child claim; the parent checks the journal independently.
    sys.stdout.write(json.dumps({'schema':'FFBBP_P1_C4_CHILD_HINT_V1','grant_id':grant['grant_id'],
           'generation':result['generation'],'native_only':True},sort_keys=True)+'\n')
    sys.stdout.flush()

if __name__=='__main__':
    try:main()
    except Exception as exc:
        sys.stderr.write('C4_NATIVE_CHILD_REFUSED '+type(exc).__name__+'\n')
        sys.exit(23)
