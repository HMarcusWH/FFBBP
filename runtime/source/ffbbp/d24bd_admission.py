"""D24BD independent *synthetic* source/rights/clock review attestations.

Closed source-admission gate. Distinct signature roles are checked against a caller-
pinned policy digest, NOT a source-supplied list. Shipped keys are PUBLIC TEST
FIXTURES; this is *not* authentication of an outside issuer, empirical clock
calibration, or genuine source-use rights. Real sources are always refused.
"""
from __future__ import annotations
import copy, hashlib
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.exceptions import InvalidSignature
from . import d24bc_source_authority as auth
from . import d24bc_signed_journal as journal
from . import d24ba_native_joint as base

POLICY='FFBBP_D24BD_CLOSED_TEST_AUTHORITY_POLICY_V1'
ATTEST='FFBBP_D24BD_ROLE_REVIEW_ATTESTATION_V1'
CLAIM='PRIVATE_SOFT_ONLY_D24BD_SYNTHETIC_ATTESTED_NO_REAL_ADMISSION'
ROLE_RIGHTS='RIGHTS_SOURCE_SCOPE_REVIEW'
ROLE_CLOCK='CLOCK_MODEL_SCOPE_REVIEW'
TEST_RIGHTS_ID='D24BD_PUBLIC_FIXTURE_RIGHTS_REVIEWER'
TEST_CLOCK_ID='D24BD_PUBLIC_FIXTURE_CLOCK_REVIEWER'
PREFIX=b'FFBBP:D24BD:ATTESTATION:V1\n'
Refusal=auth.Refusal

def _reject(message):raise Refusal(message)
def stable(x):return auth.stable(x)
def digest(x):return auth.digest(x)

def fixture_key(role):
    if role not in (ROLE_RIGHTS,ROLE_CLOCK):_reject('unknown reviewer role')
    seed=hashlib.sha256(('PUBLIC D24BD FIXTURE KEY DO NOT TRUST '+role).encode()).digest()
    return Ed25519PrivateKey.from_private_bytes(seed)

def _pk(key):return key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()

def fixture_policy():
    return {'schema':POLICY,'admission_class':'DEVELOPMENT_SYNTHETIC_ONLY',
            'authorization_scope':'NO_EXTERNAL_DATA_NO_OPERATIONAL_CLAIMS',
            'source_key_id':auth.TEST_KEY_ID,
            'source_public_key':auth.public_key_hex(auth.test_signer_only()),
            'reviewers':{
                 TEST_RIGHTS_ID:{'role':ROLE_RIGHTS,'public_key':_pk(fixture_key(ROLE_RIGHTS))},
                 TEST_CLOCK_ID:{'role':ROLE_CLOCK,'public_key':_pk(fixture_key(ROLE_CLOCK))}},
            'permitted_families':list(journal.FAMILIES),
            'permitted_base_measures':{**base.MEASURES,'CC':auth.BASE_MEASURE},
            'calibration_authority':'SYNTHETIC_MODEL_DECLARATION_ONLY',
            'real_world_admission':False,'claim':CLAIM}

def validate_policy(p,*,expected_sha256):
    if type(p)!=dict or set(p)!={'schema','admission_class','authorization_scope',
        'source_key_id','source_public_key','reviewers','permitted_families',
        'permitted_base_measures','calibration_authority','real_world_admission','claim'}:
        _reject('authority policy schema mismatch')
    if type(expected_sha256)!=str or len(expected_sha256)!=64 or digest(p)!=expected_sha256:
        _reject('authority policy not pinned by independent caller')
    if p['schema']!=POLICY or p['admission_class']!='DEVELOPMENT_SYNTHETIC_ONLY' or \
       p['authorization_scope']!='NO_EXTERNAL_DATA_NO_OPERATIONAL_CLAIMS' or \
       p['source_key_id']!=auth.TEST_KEY_ID or \
       p['source_public_key']!=auth.public_key_hex(auth.test_signer_only()) or \
       p['calibration_authority']!='SYNTHETIC_MODEL_DECLARATION_ONLY' or \
       p['real_world_admission'] is not False or p['claim']!=CLAIM or \
       p['permitted_families']!=list(journal.FAMILIES) or \
       p['permitted_base_measures']!={**base.MEASURES,'CC':auth.BASE_MEASURE}:
        _reject('real or unqualified authority not admitted')
    rev=p['reviewers']
    if type(rev)!=dict or set(rev)!={TEST_RIGHTS_ID,TEST_CLOCK_ID}:_reject('separate reviewers mandatory')
    for key_id,role in [(TEST_RIGHTS_ID,ROLE_RIGHTS),(TEST_CLOCK_ID,ROLE_CLOCK)]:
        spec=rev[key_id]
        if type(spec)!=dict or set(spec)!={'role','public_key'} or spec['role']!=role:
            _reject('reviewer privilege substitution')
        pub=spec['public_key']
        if type(pub)!=str or pub!=_pk(fixture_key(role)):_reject('untrusted reviewer key')
    if len({p['source_public_key'],rev[TEST_RIGHTS_ID]['public_key'],rev[TEST_CLOCK_ID]['public_key']})!=3:
        _reject('source key cannot self-certify review')
    return True

def trust_registry(policy,*,expected_sha256):
    validate_policy(policy,expected_sha256=expected_sha256)
    return {policy['source_key_id']:policy['source_public_key']}

def source_roots(r:journal.Revision):
    if r.family=='CC':
        ops=r.case['unsigned_source']['opportunities']
        return sorted(o['raw_origin_id'] for o in ops if o['raw_origin_id'] is not None)
    # These are pinned independently validated native synthetic sources.
    # No external source role, named person, or genuine observational authority is inferred.
    return [f'PINNED_NATIVE_{r.family}_REV_{r.revision}']

def rights_statement(r):
    return {'schema':ATTEST+'_PAYLOAD','review_role':ROLE_RIGHTS,
            'source_family':r.family,'source_revision':r.revision,
            'source_case_sha256':digest(r.case),'raw_origins':source_roots(r),
            'rights_class':'GENERATED_SYNTHETIC_TEST_FIXTURE_ONLY',
            'source_partition':'DEVELOPMENT_SYNTHETIC',
            'base_measure':base.MEASURES.get(r.family,auth.BASE_MEASURE),
            'real_world_rights_approved':False,'claim':CLAIM}

def clock_statement(r):
    if r.family!='CC':_reject('clock review restricted to continuous timestamp source')
    c=r.case['unsigned_source']['calibration']
    return {'schema':ATTEST+'_PAYLOAD','review_role':ROLE_CLOCK,
            'source_family':'CC','source_revision':r.revision,
            'source_case_sha256':digest(r.case),'calibration_sha256':digest(c),
            'clock_measure':'OBSERVED_TIME_LEBESGUE_GAUSSIAN_DECLARED_ONLY',
            'clock_basis':c['basis'],'sigma_A':c['sigma_A'],'sigma_B':c['sigma_B'],
            'empirically_calibrated':False,'claim':CLAIM}

def signed_review(statement,*,key_id,signer):
    if not isinstance(signer,Ed25519PrivateKey):_reject('explicit Ed25519 fixture review key required')
    return {'schema':ATTEST,'key_id':key_id,'payload':copy.deepcopy(statement),
            'signature_hex':signer.sign(PREFIX+stable(statement).encode()).hex()}

def fixture_reviews(r):
    return {'rights':signed_review(rights_statement(r),key_id=TEST_RIGHTS_ID,signer=fixture_key(ROLE_RIGHTS)),
            'clock':signed_review(clock_statement(r),key_id=TEST_CLOCK_ID,signer=fixture_key(ROLE_CLOCK)) if r.family=='CC' else None}

def verify_review(obj,expected_payload,*,role,policy):
    if role not in (ROLE_RIGHTS,ROLE_CLOCK):_reject('unregistered reviewer role')
    key_id=TEST_RIGHTS_ID if role==ROLE_RIGHTS else TEST_CLOCK_ID
    if type(obj)!=dict or set(obj)!={'schema','key_id','payload','signature_hex'} or \
       obj['schema']!=ATTEST or obj['key_id']!=key_id or obj['payload']!=expected_payload:
        _reject('review content/authority mismatch')
    sig=obj['signature_hex']
    try:
        if type(sig)!=str or len(sig)!=128:_reject('review signature shape mismatch')
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(policy['reviewers'][key_id]['public_key'])).verify(
           bytes.fromhex(sig),PREFIX+stable(expected_payload).encode())
    except (ValueError,InvalidSignature,TypeError) as exc:
        raise Refusal('invalid reviewer signature') from exc
    return True

def admit(r:journal.Revision,reviews,policy,*,expected_policy_sha256):
    validate_policy(policy,expected_sha256=expected_policy_sha256)
    if not isinstance(r,journal.Revision):_reject('untyped source revision')
    trust=trust_registry(policy,expected_sha256=expected_policy_sha256)
    r.validate(trust)
    if type(reviews)!=dict or set(reviews)!={'rights','clock'}:_reject('review set incomplete')
    verify_review(reviews['rights'],rights_statement(r),role=ROLE_RIGHTS,policy=policy)
    if r.family=='CC':
        verify_review(reviews['clock'],clock_statement(r),role=ROLE_CLOCK,policy=policy)
    elif reviews['clock'] is not None:
        _reject('invalid clock review on nonclock source')
    return {'admission':'SYNTHETIC_SIGNED_AND_DUAL_ROLE_REVIEWED' if r.family=='CC' else
                'SYNTHETIC_SIGNED_RIGHTS_SCOPE_REVIEWED',
            'real_rights_verified':False,'real_clock_calibrated':False,
            'independent_operational_authentication':False,
            'source_case_sha256':digest(r.case),'rights_review_sha256':digest(reviews['rights']),
            'clock_review_sha256':digest(reviews['clock']) if reviews['clock'] else None,
            'claim':CLAIM}
