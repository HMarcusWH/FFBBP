"""P1 externally-issued source-evidence verification prototype (DRY RUN ONLY).

This module can authenticate statements signed by role-pinned Ed25519 keys,
verify byte identity and certificate validity, apply monotone revocations, and
check an independently supplied checkpoint. It CANNOT determine legal rights,
real physical accuracy, or independence of the people controlling the keys.
There is no method returning permission to feed a real source to a posterior.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

SCHEMA = 'FFBBP_P1_EXTERNAL_ENROLLMENT_V1'
ROOT_SCHEMA = SCHEMA + '_ROOT'
ENVELOPE_SCHEMA = SCHEMA + '_SIGNED'
REVOCATION_SCHEMA = SCHEMA + '_REVOCATION'
OPERATOR_SCHEMA = SCHEMA + '_OPERATOR'
DOSSIER_SCHEMA = SCHEMA + '_DOSSIER'
ROLES = ('CUSTODY', 'RIGHTS', 'CALIBRATION', 'CLOCK', 'GOVERNANCE', 'OPERATOR')
EVIDENCE_ROLES = ('CUSTODY','RIGHTS','CALIBRATION','CLOCK')
HEX64 = re.compile(r'^[0-9a-f]{64}$')
ID = re.compile(r'^[A-Za-z][A-Za-z0-9_.:-]{0,127}$')
GENESIS = '0' * 64
MAX_SOURCE_BYTES = 50_000_000  # bounded prototype only; no automatic fetching.

class Refusal(ValueError):
    def __init__(self, code: str):
        self.code=code
        super().__init__(code)


def fail(code: str):
    raise Refusal(code)


def canonical(value: Any) -> bytes:
    # Require strict JSON-compatible types; floats disallowed in authority records.
    def check(v):
        if v is None or type(v) in (str,int,bool): return
        if type(v) is list:
            for w in v: check(w)
            return
        if type(v) is dict and all(type(k) is str for k in v):
            for w in v.values(): check(w)
            return
        fail('NONCANONICAL_EVIDENCE_VALUE')
    check(value)
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def sha(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_loads(raw: bytes|str, max_bytes:int=1_000_000):
    if isinstance(raw,str):raw=raw.encode('utf8')
    if type(raw) is not bytes or len(raw)>max_bytes:fail('OVERSIZED_OR_INVALID_JSON')
    def pairs(kv):
        d={}
        for k,v in kv:
            if k in d:fail('DUPLICATE_JSON_KEY')
            d[k]=v
        return d
    try:
        return json.loads(raw.decode('utf8'),object_pairs_hook=pairs,
                          parse_constant=lambda _:fail('NONFINITE_JSON'))
    except (UnicodeDecodeError,json.JSONDecodeError):fail('INVALID_JSON')


def obj(o,keys,code):
    if type(o) is not dict or set(o)!=set(keys):fail(code)
    return o


def ident(s,code='INVALID_ID'):
    if type(s) is not str or ID.fullmatch(s) is None:fail(code)
    return s


def hex64(s,code='INVALID_SHA256'):
    if type(s) is not str or HEX64.fullmatch(s) is None:fail(code)
    return s


def nonempty(s,code='INVALID_TEXT'):
    if type(s) is not str or not (1 <= len(s) <= 256) or s!=s.strip() or '\x00' in s:
        fail(code)
    return s


def integer(i,minval=0,code='INVALID_INTEGER'):
    if type(i) is not int or i<minval:fail(code)
    return i


def interval(beg,end,code):
    integer(beg,0,code);integer(end,1,code)
    if end<=beg:fail(code)


def validate_root(root:dict,expected_digest:str)->dict:
    hex64(expected_digest,'ROOT_DIGEST_REQUIRED')
    obj(root,('schema','authority_id','keys','credential_separation','policy','active_profiles'),'ROOT_SCHEMA_INVALID')
    if root['schema']!=ROOT_SCHEMA or root['policy']!='EXTERNAL_DRY_RUN_NEVER_AUTHORIZES_REAL' or root['credential_separation'] is not True:
        fail('ROOT_CLAIM_MISMATCH')
    ident(root['authority_id'])
    if root['active_profiles']!=['P1_REAL_SOURCE_DRY_RUN_ONLY']:fail('ROOT_PROFILE_INVALID')
    keys=obj(root['keys'],ROLES,'ROOT_ROLES_MISSING')
    seen=set(); ids=set()
    for role in ROLES:
        item=obj(keys[role],('key_id','public_key_hex','not_before_ns','not_after_ns'),'ROOT_KEY_SCHEMA_INVALID')
        ident(item['key_id'])
        if item['key_id'] in ids:fail('KEY_ID_REUSED')
        ids.add(item['key_id'])
        pub=item['public_key_hex']
        if type(pub) is not str or re.fullmatch('[0-9a-f]{64}',pub) is None:fail('BAD_PUBLIC_KEY')
        if pub in seen:fail('SIGNING_KEY_REUSED_ACROSS_ROLES')
        seen.add(pub)
        interval(item['not_before_ns'],item['not_after_ns'],'KEY_VALIDITY_INVALID')
        try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub))
        except ValueError:fail('INVALID_PUBLIC_KEY')
    if sha(root)!=expected_digest:fail('EXTERNAL_ROOT_PIN_MISMATCH')
    return root


def message_bytes(role,key_id,claims):
    return (SCHEMA+':ROLE_SIGNED_V1:\n').encode('ascii')+canonical({
       'schema':ENVELOPE_SCHEMA,'role':role,'key_id':key_id,'claims':claims})


def verify_signed(envelope:dict,role:str,root:dict,now_ns:int):
    obj(envelope,('schema','role','key_id','claims','signature'),'SIGNED_ENVELOPE_SCHEMA_INVALID')
    if role not in ROLES or envelope['schema']!=ENVELOPE_SCHEMA or envelope['role']!=role:
        fail('SIGNED_ROLE_MISMATCH')
    k=root['keys'][role]
    if envelope['key_id']!=k['key_id']:fail('SIGNER_NOT_ENROLLED_FOR_ROLE')
    if not k['not_before_ns']<=integer(now_ns)<k['not_after_ns']:fail('SIGNING_KEY_OUTSIDE_VALIDITY')
    sig=envelope['signature']
    if type(sig) is not str or re.fullmatch('[0-9a-f]{128}',sig) is None:fail('BAD_SIGNATURE_ENCODING')
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(k['public_key_hex'])).verify(
           bytes.fromhex(sig),message_bytes(role,k['key_id'],envelope['claims']))
    except (InvalidSignature,ValueError,TypeError):fail('SIGNATURE_VERIFICATION_FAILED')
    return envelope['claims']


def verify_revocation_chain(chain:list,root:dict,expected_head:str,now_ns:int):
    hex64(expected_head,'EXPECTED_EXTERNAL_HEAD_REQUIRED')
    if type(chain) is not list or not chain or len(chain)>10000:
        fail('REVOCATION_CHAIN_ABSENT_OR_OVERSIZED')
    last=GENESIS; rev_ids=set(); art_ids=set(); current=0
    for seq,env in enumerate(chain,1):
        c=verify_signed(env,'GOVERNANCE',root,now_ns)
        obj(c,('schema','sequence','previous_head','issued_at_ns','effective_at_ns','revoked_key_ids','revoked_artifact_sha256'),'REVOCATION_RECORD_SCHEMA_INVALID')
        if (c['schema']!=REVOCATION_SCHEMA or integer(c['sequence'],1)!=seq or
            c['previous_head']!=last or integer(c['issued_at_ns'])>now_ns or
            integer(c['effective_at_ns'])>now_ns):
            fail('REVOCATION_CHAIN_BROKEN_OR_FUTURE')
        if c['issued_at_ns']<current:fail('REVOCATION_NONMONOTONE_TIME')
        if type(c['revoked_key_ids']) is not list or type(c['revoked_artifact_sha256']) is not list:
            fail('REVOCATION_LIST_SCHEMA_INVALID')
        if len(set(map(str,c['revoked_key_ids'])))!=len(c['revoked_key_ids']) or len(set(map(str,c['revoked_artifact_sha256'])))!=len(c['revoked_artifact_sha256']):
            fail('REVOCATION_DUPLICATE_ENTRY')
        current=c['issued_at_ns']
        for kid in c['revoked_key_ids']:
            ident(kid,'INVALID_REVOKED_KEY_ID');rev_ids.add(kid)
        for h in c['revoked_artifact_sha256']:
            art_ids.add(hex64(h,'INVALID_REVOKED_ARTIFACT'))
        last=sha(env)
    if last!=expected_head:fail('EXPECTED_EXTERNAL_HEAD_MISMATCH')
    if root['keys']['GOVERNANCE']['key_id'] in rev_ids:
        fail('REVOKED_GOVERNANCE_ROOT_NO_ROTATION_PROTOCOL')
    return rev_ids,art_ids,last


def validate_claim(role,c,now_ns:int):
    if role=='CUSTODY':
        obj(c,('schema','source_id','source_sha256','byte_length','sensor_id','instrument_id',
               'collected_at_ns','partition','origin_reference'),'CUSTODY_SCHEMA_INVALID')
        if c['schema']!=SCHEMA+'_CUSTODY' or c['partition']!='RESEARCH_DRY_RUN':fail('CUSTODY_SCOPE_INVALID')
        ident(c['source_id']);hex64(c['source_sha256']);integer(c['byte_length'],1);
        ident(c['sensor_id']);ident(c['instrument_id']);integer(c['collected_at_ns'])
        nonempty(c['origin_reference'])
    elif role=='RIGHTS':
        obj(c,('schema','source_id','source_sha256','grant_id','rights_holder','legal_basis',
              'license_reference','purpose','issued_at_ns','not_before_ns','not_after_ns','retention_until_ns',
              'redistribution_allowed'),'RIGHTS_SCHEMA_INVALID')
        if c['schema']!=SCHEMA+'_RIGHTS' or c['purpose']!='FFBBP_RESEARCH_DRY_RUN' or c['redistribution_allowed'] is not False:fail('RIGHTS_SCOPE_INVALID')
        ident(c['source_id']);hex64(c['source_sha256']);ident(c['grant_id'])
        nonempty(c['rights_holder']);nonempty(c['legal_basis']);nonempty(c['license_reference'])
        interval(c['not_before_ns'],c['not_after_ns'],'RIGHTS_VALIDITY_INVALID')
        integer(c['issued_at_ns']);integer(c['retention_until_ns'])
        if c['issued_at_ns']>now_ns:fail('RIGHTS_ISSUED_IN_FUTURE')
    elif role=='CALIBRATION':
        obj(c,('schema','sensor_id','instrument_id','certificate_sha256','measured_at_ns',
              'valid_from_ns','valid_to_ns','units','uncertainty_ns','reference_standard','method_id'),'CALIBRATION_SCHEMA_INVALID')
        if c['schema']!=SCHEMA+'_CALIBRATION' or c['units']!='ns':fail('CALIBRATION_UNITS_INVALID')
        ident(c['sensor_id']);ident(c['instrument_id']);hex64(c['certificate_sha256'])
        interval(c['valid_from_ns'],c['valid_to_ns'],'CALIBRATION_VALIDITY_INVALID')
        integer(c['measured_at_ns']);integer(c['uncertainty_ns'],1)
        nonempty(c['reference_standard']);ident(c['method_id'])
    elif role=='CLOCK':
        obj(c,('schema','sensor_id','clock_id','calibration_sha256','valid_from_ns','valid_to_ns',
               'offset_ns','uncertainty_ns','time_standard'),'CLOCK_SCHEMA_INVALID')
        if c['schema']!=SCHEMA+'_CLOCK' or c['time_standard'] not in ('UTC','TAI'):
            fail('CLOCK_TIME_STANDARD_INVALID')
        ident(c['sensor_id']);ident(c['clock_id']);hex64(c['calibration_sha256'])
        interval(c['valid_from_ns'],c['valid_to_ns'],'CLOCK_VALIDITY_INVALID')
        if type(c['offset_ns']) is not int:fail('CLOCK_OFFSET_INVALID')
        integer(c['uncertainty_ns'],1)


def verify_dossier(dossier:dict, root:dict, root_digest:str, chain:list,expected_head:str,
                   now_ns:int,source_bytes:bytes|None):
    """Verify mathematical/cryptographic consistency ONLY; never return authorization."""
    validate_root(root,root_digest)
    revoked_keys,revoked_artifacts,head=verify_revocation_chain(chain,root,expected_head,now_ns)
    obj(dossier,('schema','source_class','proofs'),'DOSSIER_SCHEMA_INVALID')
    if dossier['schema']!=DOSSIER_SCHEMA or dossier['source_class']!='REAL':fail('NOT_REAL_DOSSIER')
    proofs=obj(dossier['proofs'],EVIDENCE_ROLES,'DOSSIER_PROOFS_INCOMPLETE')
    claims={}
    for role in EVIDENCE_ROLES:
        env=proofs[role]
        obj(env,('schema','role','key_id','claims','signature'),'SIGNED_ENVELOPE_SCHEMA_INVALID')
        if env.get('key_id') in revoked_keys or sha(env) in revoked_artifacts:
            fail('REVOKED_SIGNER_OR_EVIDENCE')
        claims[role]=verify_signed(env,role,root,now_ns)
        validate_claim(role,claims[role],now_ns)
    custody=claims['CUSTODY'];rights=claims['RIGHTS'];cal=claims['CALIBRATION'];clk=claims['CLOCK']
    if custody['source_id']!=rights['source_id'] or custody['source_sha256']!=rights['source_sha256']:
        fail('RIGHTS_SOURCE_BINDING_MISMATCH')
    if (custody['sensor_id']!=cal['sensor_id'] or custody['sensor_id']!=clk['sensor_id'] or
        custody['instrument_id']!=cal['instrument_id']):fail('SENSOR_OR_INSTRUMENT_MISMATCH')
    if clk['calibration_sha256']!=cal['certificate_sha256']:
        fail('CLOCK_CALIBRATION_BINDING_MISMATCH')
    at=custody['collected_at_ns']
    if not (rights['not_before_ns']<=at<rights['not_after_ns'] and
            rights['not_before_ns']<=now_ns<rights['not_after_ns'] and
            now_ns<rights['retention_until_ns']):fail('RIGHTS_EXPIRED_OR_NOT_APPLICABLE')
    if not (cal['measured_at_ns']<=at and cal['valid_from_ns']<=at<cal['valid_to_ns'] and
            clk['valid_from_ns']<=at<clk['valid_to_ns'] and
            cal['valid_from_ns']<=now_ns<cal['valid_to_ns'] and
            clk['valid_from_ns']<=now_ns<clk['valid_to_ns']):fail('CLOCK_OR_CALIBRATION_EXPIRED')
    if source_bytes is None:fail('SOURCE_BYTES_NOT_VERIFIED')
    if type(source_bytes)!=bytes or len(source_bytes)>MAX_SOURCE_BYTES:
        fail('SOURCE_BYTES_UNSUPPORTED_OR_OVERSIZED')
    if len(source_bytes)!=custody['byte_length'] or hashlib.sha256(source_bytes).hexdigest()!=custody['source_sha256']:
        fail('SOURCE_BYTES_HASH_MISMATCH')
    return {
        'evidence_consistency':'SYNTHETIC_FIXTURE_VALIDATED_ONLY',
        'source_sha256':custody['source_sha256'],
        'source_id':custody['source_id'],
        'root_sha256':root_digest,
        'revocation_head_sha256':head,
        'dossier_sha256':sha(dossier),
        'clock_uncertainty_ns_declared':clk['uncertainty_ns'],
        'calibration_uncertainty_ns_declared':cal['uncertainty_ns'],
        'external_authority_independence_proven':False,
        'physical_calibration_proven':False,
        'legal_rights_substantively_verified':False,
    }


def decision(dossier,root,root_digest,chain,expected_head,now_ns,source_bytes):
    """Even a self-consistent cryptographic chain yields NO real inference permission."""
    reason='SIMULATED_CONSISTENT_EVIDENCE_NOT_INDEPENDENTLY_ENROLLED'
    consistency=None
    try:consistency=verify_dossier(dossier,root,root_digest,chain,expected_head,now_ns,source_bytes)
    except (Refusal,KeyError,TypeError,ValueError) as e:reason=getattr(e,'code','EVIDENCE_INVALID')
    return {'schema':SCHEMA+'_DECISION','decision':'DENY_REAL_SOURCE_DRY_RUN_ONLY',
            'reason':reason,'consistency':consistency,'posterior_allowed':False,
            'real_source_admitted':False,'legal_rights_confirmed':False,
            'independent_authority_confirmed':False,'trusted_clock_confirmed':False,
            'operational_calibration_confirmed':False,
            'claim':'PRIVATE_SOFT_ONLY_ABSTAIN'}
