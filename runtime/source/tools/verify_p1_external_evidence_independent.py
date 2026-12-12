#!/usr/bin/env python3
"""Structurally independent read-only P1 external-evidence prototype verifier.

DOES NOT import product enrollment or operator modules, DOES NOT infer real
rights, custody independence or sensor calibration. Authenticates only the
supplied signed test records and canonical local audit chain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

PREFIX='FFBBP_P1_EXTERNAL_ENROLLMENT_V1'
DOMAIN=(PREFIX+':ROLE_SIGNED_V1:\n').encode('ascii')
ROLES=('CUSTODY','RIGHTS','CALIBRATION','CLOCK','GOVERNANCE','OPERATOR')


def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def err(msg):raise ValueError(msg)
def read(path):
    def pairs(ps):
        x={}
        for k,v in ps:
            if k in x:err('DUPLICATE_JSON')
            x[k]=v
        return x
    return json.loads(Path(path).read_text('utf8'),object_pairs_hook=pairs,
                      parse_constant=lambda _:err('NONFINITE_JSON'))


def assert_shape(v,keys):
    if type(v) is not dict or set(v)!=set(keys):err('SHAPE_MISMATCH')


def signed(env,role,keys):
    assert_shape(env,('schema','role','key_id','claims','signature'))
    if env['schema']!=PREFIX+'_SIGNED' or env['role']!=role:err('BAD_ROLE')
    record=keys[role]
    if record['key_id']!=env['key_id']:err('BAD_SIGNER')
    data=DOMAIN+canon({n:env[n] for n in ('schema','role','key_id','claims')})
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(record['public_key_hex'])).verify(
             bytes.fromhex(env['signature']),data)
    except (InvalidSignature,ValueError,TypeError):err('BAD_SIGNATURE')
    return env['claims']


def independent_verify(root,dossier,chain,expected_root,expected_head,source,now_ns,operator_envelope=None,audit_path=None):
    assert_shape(root,('schema','authority_id','keys','credential_separation','policy','active_profiles'))
    if root['schema']!=PREFIX+'_ROOT' or digest(root)!=expected_root:err('UNPINNED_ROOT')
    keys=root['keys']; assert_shape(keys,ROLES)
    if len({keys[r]['public_key_hex'] for r in ROLES})!=len(ROLES):err('ROLE_COLLISION')
    if len({keys[r]['key_id'] for r in ROLES})!=len(ROLES):err('KEY_ID_COLLISION')
    if root['policy']!='EXTERNAL_DRY_RUN_NEVER_AUTHORIZES_REAL':err('AUTHORITY_POLICY_INVALID')
    prev='0'*64; revoked=set(); revoked_proofs=set()
    for i,record in enumerate(chain,1):
        c=signed(record,'GOVERNANCE',keys)
        assert_shape(c,('schema','sequence','previous_head','issued_at_ns','effective_at_ns','revoked_key_ids','revoked_artifact_sha256'))
        if c['schema']!=PREFIX+'_REVOCATION' or c['sequence']!=i or c['previous_head']!=prev:
            err('REVOCATION_CHAIN_BROKEN')
        if c['issued_at_ns']>now_ns or c['effective_at_ns']>now_ns:err('FUTURE_REVOCATION')
        if type(c['revoked_key_ids']) is not list or type(c['revoked_artifact_sha256']) is not list:err('MALFORMED_REVOKED_LIST')
        revoked.update(c['revoked_key_ids']);revoked_proofs.update(c['revoked_artifact_sha256'])
        prev=digest(record)
    if not chain or prev!=expected_head:err('WRONG_EXTERNAL_HEAD')
    if keys['GOVERNANCE']['key_id'] in revoked:err('ROOT_ROTATION_NOT_IMPLEMENTED')
    assert_shape(dossier,('schema','source_class','proofs'))
    if dossier['schema']!=PREFIX+'_DOSSIER' or dossier['source_class']!='REAL':err('DOSSIER_CLASS')
    proofs=dossier['proofs'];assert_shape(proofs,ROLES[:4])
    claims={}
    for role in ROLES[:4]:
        if proofs[role]['key_id'] in revoked or digest(proofs[role]) in revoked_proofs:
            err('REVOKED_PROOF')
        claims[role]=signed(proofs[role],role,keys)
    a,b,c,d=(claims[r] for r in ROLES[:4])
    assert_shape(a,('schema','source_id','source_sha256','byte_length','sensor_id','instrument_id','collected_at_ns','partition','origin_reference'))
    assert_shape(b,('schema','source_id','source_sha256','grant_id','rights_holder','legal_basis','license_reference','purpose','issued_at_ns','not_before_ns','not_after_ns','retention_until_ns','redistribution_allowed'))
    assert_shape(c,('schema','sensor_id','instrument_id','certificate_sha256','measured_at_ns','valid_from_ns','valid_to_ns','units','uncertainty_ns','reference_standard','method_id'))
    assert_shape(d,('schema','sensor_id','clock_id','calibration_sha256','valid_from_ns','valid_to_ns','offset_ns','uncertainty_ns','time_standard'))
    if a['source_sha256']!=b['source_sha256'] or a['source_id']!=b['source_id']:err('SOURCE_RIGHTS_LINK')
    if a['sensor_id']!=c['sensor_id'] or a['sensor_id']!=d['sensor_id'] or a['instrument_id']!=c['instrument_id']:err('SENSOR_LINK')
    if c['certificate_sha256']!=d['calibration_sha256']:err('CLOCK_CALIBRATION_LINK')
    if not (b['not_before_ns']<=a['collected_at_ns']<b['not_after_ns'] and
            b['not_before_ns']<=now_ns<b['not_after_ns'] and now_ns<b['retention_until_ns'] and
            c['measured_at_ns']<=a['collected_at_ns'] and
            c['valid_from_ns']<=a['collected_at_ns']<c['valid_to_ns'] and
            d['valid_from_ns']<=a['collected_at_ns']<d['valid_to_ns'] and
            c['valid_from_ns']<=now_ns<c['valid_to_ns'] and
            d['valid_from_ns']<=now_ns<d['valid_to_ns']):err('SOURCE_CERT_TIME_INVALID')
    if b['purpose']!='FFBBP_RESEARCH_DRY_RUN' or b['redistribution_allowed'] is not False:err('RIGHTS_SCOPE')
    if c['units']!='ns' or d['time_standard'] not in ('UTC','TAI'):err('CLOCK_UNITS')
    if source is None or len(source)!=a['byte_length'] or hashlib.sha256(source).hexdigest()!=a['source_sha256']:
        err('RAW_BYTES_MISMATCH')
    if operator_envelope is not None:
        o=signed(operator_envelope,'OPERATOR',keys)
        assert_shape(o,('schema','operation','nonce','dossier_sha256','revocation_head_sha256','issued_at_ns','expires_at_ns'))
        if operator_envelope['key_id'] in revoked or digest(operator_envelope) in revoked_proofs:err('REVOKED_OPERATOR')
        if (o['operation']!='DRY_RUN_REAL_SOURCE' or o['dossier_sha256']!=digest(dossier) or
            o['revocation_head_sha256']!=expected_head or not o['issued_at_ns']<=now_ns<o['expires_at_ns']):
            err('BAD_OPERATOR_REQUEST')
    audit_count=0;tip='0'*64
    if audit_path is not None:
        db=sqlite3.connect(f'file:{Path(audit_path).resolve()}?mode=ro',uri=True)
        try:
            lock=db.execute('SELECT root_sha,revocation_head,schema FROM authority_lock WHERE id=1').fetchone()
            if lock!=(expected_root,expected_head,PREFIX+'_OPERATOR_AUDIT'):err('AUDIT_LOCK_MISMATCH')
            for i,(idx,nonce,req,serialized,parent,hsh) in enumerate(db.execute(
                    'SELECT sequence,nonce,request_digest,decision_json,previous_head,entry_hash FROM operator_audit ORDER BY sequence'),1):
                v=json.loads(serialized)
                if i!=idx or tip!=parent or serialized!=canon(v).decode():err('AUDIT_CHAIN_INVALID')
                if v.get('posterior_allowed') is not False or v.get('decision')!='DENY_REAL_SOURCE_DRY_RUN_ONLY':err('AUDIT_PROMOTION')
                want=digest({'sequence':idx,'nonce':nonce,'request_digest':req,'decision':v,'previous_head':parent})
                if want!=hsh:err('AUDIT_HASH_MISMATCH')
                tip=want;audit_count+=1
        finally:db.close()
    return {'schema':PREFIX+'_INDEPENDENT_READBACK','result':'PASS_SCOPED_SYNTHETIC_CRYPTOGRAPHIC_CONSISTENCY',
            'source_sha256':a['source_sha256'],'dossier_sha256':digest(dossier),
            'root_sha256':expected_root,'revocation_head_sha256':expected_head,
            'signatures_checked':len(chain)+4+(1 if operator_envelope is not None else 0),
            'operator_audit_entries':audit_count,'operator_audit_head_sha256':tip,
            'credential_private_keys_included':False,
            'source_is_actually_real':False,'operational_authority':False,
            'independent_principal_custody_established':False,
            'empirical_calibration_established':False}


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('--root',required=True)
    p.add_argument('--dossier',required=True);p.add_argument('--chain',required=True)
    p.add_argument('--root-sha256',required=True);p.add_argument('--expected-head',required=True)
    p.add_argument('--source',required=True);p.add_argument('--now-ns',required=True,type=int)
    p.add_argument('--operator');p.add_argument('--audit-db')
    args=p.parse_args(argv)
    try:
        res=independent_verify(read(args.root),read(args.dossier),read(args.chain),
          args.root_sha256,args.expected_head,Path(args.source).read_bytes(),args.now_ns,
          read(args.operator) if args.operator else None,args.audit_db)
        print(json.dumps(res,sort_keys=True,indent=2));return 0
    except Exception as exc:
        print(json.dumps({'result':'REFUSED','reason':str(exc),'operational_authority':False}));return 2
if __name__=='__main__':sys.exit(main())
