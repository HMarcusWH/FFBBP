"""Independent read-only D24BD reviewer.

Does NOT import the producer's attestation/admission code or journal replay
routine. Authenticates exact fixture signatures against externally pinned
public keys, checks the event chain, reconstructs source/model claims, and
uses the pre-existing independent mpmath D24BC reviewer on the LAST full joint
checkpoint. This remains conditional on inherited W3/W4 primitives.
"""
from __future__ import annotations
import hashlib,json,sqlite3,urllib.parse,math
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from ffbbp import d24bc_signed_journal as bc
from ffbbp import d24bc_source_authority as auth
from ffbbp import d24bc_continuous_clock as clock
from ffbbp import d24ba_native_joint as base
from tools.verify_d24bc_independent import review as independent_math

class Refusal(ValueError):pass
SCHEMA='FFBBP_D24BD_DUAL_REVIEWED_SOURCE_POSTERIOR_OWNER_V1'
RIGHTS='RIGHTS_SOURCE_SCOPE_REVIEW';CLOCK='CLOCK_MODEL_SCOPE_REVIEW'
RIGHTS_ID='D24BD_PUBLIC_FIXTURE_RIGHTS_REVIEWER'
CLOCK_ID='D24BD_PUBLIC_FIXTURE_CLOCK_REVIEWER'
CLAIM='PRIVATE_SOFT_ONLY_D24BD_SYNTHETIC_ATTESTED_NO_REAL_ADMISSION'
PREFIX=b'FFBBP:D24BD:ATTESTATION:V1\n'

def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(stable(x).encode())
def _refuse(m):raise Refusal(m)

def review_attestation(signed,payload,*,role,policy):
    key=RIGHTS_ID if role==RIGHTS else CLOCK_ID
    if (type(signed)!=dict or set(signed)!={'schema','key_id','payload','signature_hex'} or
       signed['schema']!='FFBBP_D24BD_ROLE_REVIEW_ATTESTATION_V1' or
       signed['key_id']!=key or signed['payload']!=payload):
        _refuse('unsigned or mismatched source review')
    try:
        signature=bytes.fromhex(signed['signature_hex'])
        pub=bytes.fromhex(policy['reviewers'][key]['public_key'])
        Ed25519PublicKey.from_public_bytes(pub).verify(signature,PREFIX+stable(payload).encode())
    except (InvalidSignature,ValueError,KeyError,TypeError) as e:
        raise Refusal('source review signature invalid') from e

def independent_rights(r,policy,rec):
    if type(rec)!=dict or set(rec)!={'rights','clock'}:_refuse('missing reviews')
    if r.family=='CC':
        assert 'unsigned_source' in r.case
        origins=sorted(s['raw_origin_id'] for s in r.case['unsigned_source']['opportunities'] if s['raw_origin_id'] is not None)
    else:origins=[f'PINNED_NATIVE_{r.family}_REV_{r.revision}']
    payload={'schema':'FFBBP_D24BD_ROLE_REVIEW_ATTESTATION_V1_PAYLOAD','review_role':RIGHTS,
             'source_family':r.family,'source_revision':r.revision,'source_case_sha256':digest(r.case),
             'raw_origins':origins,'rights_class':'GENERATED_SYNTHETIC_TEST_FIXTURE_ONLY',
             'source_partition':'DEVELOPMENT_SYNTHETIC',
             'base_measure':base.MEASURES.get(r.family,auth.BASE_MEASURE),
             'real_world_rights_approved':False,'claim':CLAIM}
    review_attestation(rec['rights'],payload,role=RIGHTS,policy=policy)
    if r.family=='CC':
        calibration=r.case['unsigned_source']['calibration']
        cp={'schema':'FFBBP_D24BD_ROLE_REVIEW_ATTESTATION_V1_PAYLOAD','review_role':CLOCK,
            'source_family':'CC','source_revision':r.revision,'source_case_sha256':digest(r.case),
            'calibration_sha256':digest(calibration),
            'clock_measure':'OBSERVED_TIME_LEBESGUE_GAUSSIAN_DECLARED_ONLY',
            'clock_basis':calibration['basis'],'sigma_A':calibration['sigma_A'],
            'sigma_B':calibration['sigma_B'],'empirically_calibrated':False,'claim':CLAIM}
        review_attestation(rec['clock'],cp,role=CLOCK,policy=policy)
    elif rec['clock'] is not None:_refuse('invalid clock review for other family')

def verify(path,policy,expected_policy_sha256,kind):
    if digest(policy)!=expected_policy_sha256:_refuse('policy SHA not pinned')
    if policy.get('real_world_admission') is not False or policy.get('claim')!=CLAIM or \
       policy.get('admission_class')!='DEVELOPMENT_SYNTHETIC_ONLY':
        _refuse('admission policy outside source scope')
    if kind not in clock.KINDS:_refuse('unknown model')
    if policy.get('source_key_id')!=auth.TEST_KEY_ID or \
       policy.get('source_public_key')!=auth.public_key_hex(auth.test_signer_only()):
        _refuse('wrong original source public key')
    if set(policy['reviewers'])!={RIGHTS_ID,CLOCK_ID} or \
       {v['role'] for v in policy['reviewers'].values()}!={RIGHTS,CLOCK} or \
       len({policy['source_public_key'],*[v['public_key'] for v in policy['reviewers'].values()]})!=3:
        _refuse('reviewer roles not distinct')
    file=Path(path)
    if not file.is_file() or file.is_symlink():_refuse('not a safe journal file')
    url='file:'+urllib.parse.quote(str(file.resolve()))+'?mode=ro&immutable=1'
    with sqlite3.connect(url,uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        meta=dict(db.execute('SELECT k,v FROM meta'))
        events=db.execute('SELECT i,event,event_sha,prev,tip FROM events ORDER BY i').fetchall()
        cps=db.execute('SELECT i,snapshot,snapshot_sha FROM snapshots ORDER BY i').fetchall()
    exp={'schema':SCHEMA,'policy_sha256':expected_policy_sha256,'kind':kind,
         'model_sha256':clock.MODEL_SHA[kind],
         'max_lag_epochs':meta.get('max_lag_epochs'),'claim':CLAIM}
    if exp!=meta:_refuse('metadata changed')
    if len(cps)!=len(events)+1:_refuse('checkpoint count')
    if any(sha(c.encode())!=d for _,c,d in cps):_refuse('checkpoint hash failure')
    if cps[0][0]!=0 or json.loads(cps[0][1])['posterior']['status']!='PARTIAL_SOFT_ONLY':
        _refuse('no empty genesis')
    previous='GENESIS';active={};full_reviews=0
    trust={auth.TEST_KEY_ID:policy['source_public_key']}
    for index,(gen,raw,eh,prev,tip) in enumerate(events,1):
        if gen!=index or sha(raw.encode())!=eh or prev!=previous:
            _refuse('source event chain broken')
        if tip!=digest({'schema':SCHEMA,'sequence':gen,'prev':prev,'event_sha256':eh}):
            _refuse('event tip does not match')
        obj=json.loads(raw)
        if type(obj)!=dict or set(obj)!={'schema','revision','reviews','claim'} or obj['schema']!=SCHEMA+'_EVENT' or obj['claim']!=CLAIM:
            _refuse('event schema')
        try:r=bc.Revision.parse(obj['revision'],trust)
        except Exception as e:raise Refusal('unadmitted native source') from e
        if r.kind!=kind:_refuse('wrong generative law')
        independent_rights(r,policy,obj['reviews'])
        old=active.get(r.family)
        if r.revision!=(old.revision+1 if old else 1) or r.supersedes!=(old.revision if old else None):
            _refuse('source correction chain incorrect')
        active[r.family]=r
        if cps[index][0]!=index:_refuse('snapshot index mismatch')
        state=json.loads(cps[index][1])
        if state.get('authority_profile_sha256')!=expected_policy_sha256 or \
           state.get('claim')!=CLAIM or state.get('real_world_admitted') is not False or \
           state.get('operational_permission') is not False:
            _refuse('posterior promotion attempt')
        expect_revision={f:x.revision for f,x in sorted(active.items())}
        if state['posterior'].get('source_revisions')!=expect_revision:
            _refuse('checkpoint revision binding mismatch')
        if len(active)==4:
            if state['posterior'].get('status')!='JOINT_SYNTHETIC_SOFT_ONLY':_refuse('incomplete full state')
            # Do not trust checkpoint mathematical summary without independent calculation.
            if index==len(events):
                independent_math({f:active[f].case for f in base.FAMILIES},active['CC'].case,
                                 kind,state['posterior']['result'],trust)
                full_reviews+=1
        elif state['posterior'].get('status')!='PARTIAL_SOFT_ONLY':_refuse('partial state promoted')
        previous=tip
    return {'schema':'FFBBP_D24BD_INDEPENDENT_READONLY_REVIEW_V1',
            'status':'PASS_SYNTHETIC_DUAL_ATTESTED_CHAIN_AND_FINAL_MATH_ONLY',
            'generation_count':len(events),'full_final_math_reviews':full_reviews,
            'source_review_signatures_checked':len(events)+sum('CC'==json.loads(raw)['revision']['family'] for _,raw,*_ in events),
            'tip_sha256':previous,'claim':CLAIM,
            'complete_W3_W4_source_integrand_proof':False,
            'real_external_rights_or_clock_authority':False}
