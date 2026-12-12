"""Independent read-only P1/D24BD review of signed synthetic provenance.

Separate from the new P1/D24BD writer and inherited D24BD admission code.
Reuses frozen, independently written D24BD signature checking and P1/D24BC
high precision direct-clock posterior reviewer; source W3/W4 laws remain pinned.
"""
from __future__ import annotations
import hashlib,json,sqlite3,urllib.parse
from pathlib import Path
from ffbbp import d24bc_signed_journal as bc,d24bc_source_authority as source
from ffbbp import d24bd_worker_guard as guard,d24ba_isolated_ports as ports
from tools.verify_d24bd_independent import independent_rights
from tools.verify_p1_d24bc_independent import verify as full_posterior

class Refusal(ValueError):pass
SCHEMA='FFBBP_P1_D24BD_ATOMIC_DUAL_REVIEW_GUARDED_PROFILE_V1'
PROFILE_ID='D24BD_DUAL_REVIEWED_SHARED_CONTINUOUS_HGCO_SYNTHETIC_V1'
CLAIM='PRIVATE_SOFT_ONLY_TEST_FIXTURE_KEYS_LIMITED_SYSCALL_GUARD'

def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(stable(x).encode()).hexdigest()
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def deny(msg):raise Refusal(msg)

def verify(path,policy,expected_policy_sha256,*,full=True):
    if type(expected_policy_sha256)!=str or len(expected_policy_sha256)!=64 or digest(policy)!=expected_policy_sha256:
        deny('independent policy hash mismatch')
    if (policy.get('admission_class')!='DEVELOPMENT_SYNTHETIC_ONLY' or
        policy.get('real_world_admission') is not False or
        policy.get('source_key_id')!=source.TEST_KEY_ID or
        policy.get('source_public_key')!=source.public_key_hex(source.test_signer_only())):
        deny('synthetic-only source authority mismatch')
    if set(policy.get('reviewers',{}))!={'D24BD_PUBLIC_FIXTURE_RIGHTS_REVIEWER','D24BD_PUBLIC_FIXTURE_CLOCK_REVIEWER'}:
        deny('independent review roles missing')
    if len({policy['source_public_key'],*(x['public_key'] for x in policy['reviewers'].values())})!=3:
        deny('review keys not distinct')
    path=Path(path)
    if not path.is_file() or path.is_symlink():deny('unsafe or missing journal')
    uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro&immutable=1'
    try:
        with sqlite3.connect(uri,uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            a=db.execute('SELECT policy_json,policy_sha,profile_json,profile_sha,guard_probe_json FROM p1_d24bd_authority WHERE id=1').fetchone()
            size=db.execute('SELECT COUNT(*) FROM p1_d24bd_authority').fetchone()[0]
            events=db.execute('SELECT generation,body,body_sha,prev_sha,tip_sha FROM events ORDER BY generation').fetchall()
            rows=db.execute('''SELECT generation,event_body_sha,review_json,review_sha,policy_sha,worker_json,worker_sha
                               FROM p1_d24bd_reviews ORDER BY generation''').fetchall()
            checkpoints=db.execute('SELECT generation FROM checkpoints ORDER BY generation').fetchall()
            triggers={x[0] for x in db.execute('SELECT name FROM sqlite_master WHERE type=\'trigger\'')}
    except (sqlite3.Error,ValueError) as exc:raise Refusal('cannot read complete source/attestation schema') from exc
    if size!=1 or a is None or a[0]!=stable(policy) or a[1]!=sha(a[0]) or a[1]!=expected_policy_sha256:
        deny('review authority policy not retained or changed')
    if a[3]!=sha(a[2]):deny('profile card hash invalid')
    try:prof=json.loads(a[2]);probe=json.loads(a[4])
    except (ValueError,TypeError) as exc:raise Refusal('invalid profile/probe record') from exc
    if (prof.get('schema')!=SCHEMA or prof.get('profile_id')!=PROFILE_ID or
        prof.get('policy_digest')!=expected_policy_sha256 or
        prof.get('underlying_math_profile_id')!='D24BC_SHARED_CONTINUOUS_GAUSSIAN_TIME_HGCO_V1' or
        prof.get('admission')!='SYNTHETIC_TEST_FIXTURE_ONLY' or
        prof.get('real_rights_admitted') is not False or
        prof.get('empirically_calibrated_clock') is not False or
        prof.get('not_a_new_likelihood') is not True):deny('wrong mathematical or rights model profile')
    psha=hashlib.sha256(','.join(guard.DENY).encode()).hexdigest()
    if probe.get('probes')!={k:'EPERM' for k in ('read','stat','socket','spawn','write')} or \
       probe.get('guard',{}).get('policy_id')!=psha:
        deny('stored syscall witness unrecognized (not remote attestation)')
    if not {'p1_bd_review_required','p1_d24bc_required'}<=triggers:
        deny('required commit triggers absent')
    if len(rows)!=len(events) or len(checkpoints)!=len(events)+1:
        deny('missing signed review or checkpoint generation')
    trust={policy['source_key_id']:policy['source_public_key']}
    tip='GENESIS';active={};reviewed=0;guarded=0
    for index,(event,row) in enumerate(zip(events,rows),1):
        g,body,bsha,prev,newtip=event
        rg,ebsha,rtext,rsha,pin,wtext,wsha=row
        if (g!=index or rg!=index or ebsha!=bsha or bsha!=sha(body) or
            prev!=tip or newtip!=bc.tip_hash(g,prev,body) or
            pin!=expected_policy_sha256 or sha(rtext)!=rsha or
            (sha(wtext) if wtext is not None else None)!=wsha):
            deny('joint chain/review/case binding corrupted')
        try:
            rev=bc.Revision.parse(json.loads(body),trust)
            review=json.loads(rtext)
            independent_rights(rev,policy,review)
        except (ValueError,KeyError,TypeError,AssertionError) as exc:
            raise Refusal('independent signed reviewer refused source') from exc
        old=active.get(rev.family)
        if (rev.revision!=(old.revision+1 if old else 1) or
            rev.supersedes!=(old.revision if old else None)):
            deny('source revision rewind or missing supersedes')
        active[rev.family]=rev
        reviewed+=1+(rev.family=='CC')
        if rev.family in ('C','O'):
            if wtext is None:deny('missing bounded worker result')
            try:w=json.loads(wtext)
            except ValueError as exc:raise Refusal('invalid worker JSON') from exc
            if (set(w)!={'schema','source_case_sha256','family','proposal','guard',
                         'parent_native_factor_checked','proposals_are_not_likelihood_factors','not_a_full_sandbox'} or
                w['schema']!=SCHEMA+'_WORKER_RECEIPT' or
                w['source_case_sha256']!=digest(rev.case) or w['family']!=rev.family or
                w['parent_native_factor_checked'] is not True or
                w['proposals_are_not_likelihood_factors'] is not True or
                w['not_a_full_sandbox'] is not True or
                w['guard'].get('schema')!=guard.SCHEMA or
                w['guard'].get('policy_id')!=psha or
                w['guard'].get('loaded') is not True or
                w['guard'].get('deny_count',0)<25 or
                w['guard'].get('claim')!=guard.CLAIM):deny('guarded worker metadata invalid')
            try:ports.verify_proposal(w['proposal'],rev.family,rev.case)
            except (ValueError,KeyError,TypeError) as exc:
                raise Refusal('source-conditioned worker factor parity failed') from exc
            guarded+=1
        elif wtext is not None:deny('unearned worker receipt')
        tip=newtip
    math_review=full_posterior(path,'SHARED_CONTINUOUS_TIME',trust) if full else None
    if math_review and (math_review['generations']!=len(events) or math_review['tip_sha256']!=tip):
        deny('independent full posterior mismatched signed review chain')
    return {'status':'PASS_P1_D24BD_SCOPED_SYNTHETIC_DUAL_REVIEW_AND_FULL_POSTERIOR' if full else
            'PASS_P1_D24BD_SCOPED_SYNTHETIC_REVIEW_ONLY',
            'generations':len(events),'source_review_signatures_checked':reviewed,
            'guarded_native_proposals_recomputed':guarded,
            'full_joint_coordinates_recomputed':math_review['full_joint_coordinates_recomputed'] if math_review else 0,
            'max_abs_coordinate_difference':math_review['max_abs_coordinate_difference'] if math_review else None,
            'tip_sha256':tip,'real_world_authority':False,'sandbox_isolation_complete':False,
            'not_cryptographic_remote_kernel_attestation':True,
            'mathematical_target':'D24BC_SHARED_CONTINUOUS_TIME_W3_W4',
            'private_soft_only':True}
