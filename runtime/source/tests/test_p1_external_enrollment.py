"""P1 authority-dry-run prototype. Fixture signer private keys ephemeral, never shipped."""
import copy
import hashlib
import io
import json
import sqlite3
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

from ffbbp import p1_external_enrollment_v1 as e
from ffbbp import p1_external_operator_v1 as op

NOW=1_800_000_000_000_000_000


def fixture():
    signers={role:Ed25519PrivateKey.generate() for role in e.ROLES}
    root={'schema':e.ROOT_SCHEMA,'authority_id':'SYNTHETIC_ENROLLMENT_DEMO',
          'keys':{role:{'key_id':'KEY_'+role,
                       'public_key_hex':k.public_key().public_bytes(
                           serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex(),
                       'not_before_ns':NOW-1_000_000_000_000,
                       'not_after_ns':NOW+1_000_000_000_000} for role,k in signers.items()},
          'credential_separation':True,'policy':'EXTERNAL_DRY_RUN_NEVER_AUTHORIZES_REAL',
          'active_profiles':['P1_REAL_SOURCE_DRY_RUN_ONLY']}
    sample=b'FFBBP SYNTHETIC DEMO BYTE STREAM - NEVER REAL SENSOR DATA\n'
    h=hashlib.sha256(sample).hexdigest()
    cert=e.sha({'synthetic_test_certificate':'not a measured calibration'})
    claims={
       'CUSTODY':{'schema':e.SCHEMA+'_CUSTODY','source_id':'SIMULATED_REAL_01',
                  'source_sha256':h,'byte_length':len(sample),'sensor_id':'SENSOR_01',
                  'instrument_id':'INSTRUMENT_01','collected_at_ns':NOW-100_000_000_000,
                  'partition':'RESEARCH_DRY_RUN','origin_reference':'FIXTURE_NOT_REAL_SOURCE'},
       'RIGHTS':{'schema':e.SCHEMA+'_RIGHTS','source_id':'SIMULATED_REAL_01',
                 'source_sha256':h,'grant_id':'SYNTHETIC_GRANT_01','rights_holder':'Fixture Only',
                 'legal_basis':'SIMULATED_LAWFUL_BASIS_NOT_REAL','license_reference':'SIMULATED_LICENSE',
                 'purpose':'FFBBP_RESEARCH_DRY_RUN','issued_at_ns':NOW-150_000_000_000,
                 'not_before_ns':NOW-200_000_000_000,'not_after_ns':NOW+200_000_000_000,
                 'retention_until_ns':NOW+250_000_000_000,'redistribution_allowed':False},
       'CALIBRATION':{'schema':e.SCHEMA+'_CALIBRATION','sensor_id':'SENSOR_01',
                      'instrument_id':'INSTRUMENT_01','certificate_sha256':cert,
                      'measured_at_ns':NOW-150_000_000_000,'valid_from_ns':NOW-200_000_000_000,
                      'valid_to_ns':NOW+200_000_000_000,'units':'ns','uncertainty_ns':10_000,
                      'reference_standard':'SIMULATED_STANDARD_NOT_TRACEABLE','method_id':'SIMULATED_METHOD'},
       'CLOCK':{'schema':e.SCHEMA+'_CLOCK','sensor_id':'SENSOR_01','clock_id':'CLOCK_01',
                'calibration_sha256':cert,'valid_from_ns':NOW-200_000_000_000,
                'valid_to_ns':NOW+200_000_000_000,'offset_ns':500,
                'uncertainty_ns':20_000,'time_standard':'UTC'},
    }
    def sign(role,claim):
        key_id=root['keys'][role]['key_id']
        sig=signers[role].sign(e.message_bytes(role,key_id,claim)).hex()
        return {'schema':e.ENVELOPE_SCHEMA,'role':role,'key_id':key_id,
                'claims':claim,'signature':sig}
    proofs={role:sign(role,c) for role,c in claims.items()}
    dossier={'schema':e.DOSSIER_SCHEMA,'source_class':'REAL','proofs':proofs}
    rev_claim={'schema':e.REVOCATION_SCHEMA,'sequence':1,'previous_head':e.GENESIS,
       'issued_at_ns':NOW-10_000_000_000,'effective_at_ns':NOW-10_000_000_000,
       'revoked_key_ids':[],'revoked_artifact_sha256':[]}
    chain=[sign('GOVERNANCE',rev_claim)]
    head=e.sha(chain[-1])
    def operation(nonce='NONCE_1'):
        return sign('OPERATOR',{'schema':op.REQUEST_SCHEMA,'operation':'DRY_RUN_REAL_SOURCE',
          'nonce':nonce,'dossier_sha256':e.sha(dossier),'revocation_head_sha256':head,
          'issued_at_ns':NOW-20_000_000_000,'expires_at_ns':NOW+40_000_000_000})
    return {'root':root,'root_sha':e.sha(root),'dossier':dossier,'chain':chain,'head':head,
            'source':sample,'operation':operation,'sign':sign}


def verify(f,**kwargs):
    fields={k:f[k] for k in ('dossier','root','head','chain')}
    return e.verify_dossier(fields['dossier'],fields['root'],f['root_sha'],fields['chain'],
                             fields['head'],kwargs.get('now',NOW),kwargs.get('source',f['source']))


def signed_replace(f,role,changed):
    g=copy.deepcopy(f)
    g['dossier']['proofs'][role]=f['sign'](role,changed)
    return g


def refused(code,fn):
    with pytest.raises(e.Refusal,match=code):fn()


def test_valid_fixture_still_denied():
    f=fixture(); result=verify(f)
    assert result['source_sha256']==hashlib.sha256(f['source']).hexdigest()
    d=e.decision(f['dossier'],f['root'],f['root_sha'],f['chain'],f['head'],NOW,f['source'])
    assert d['decision']=='DENY_REAL_SOURCE_DRY_RUN_ONLY'
    assert d['consistency'] is not None and d['posterior_allowed'] is False
    assert d['independent_authority_confirmed'] is False

@pytest.mark.parametrize('mutation,code',[
 ('root_swap','EXTERNAL_ROOT_PIN_MISMATCH'),
 ('root_role_reuse','SIGNING_KEY_REUSED_ACROSS_ROLES'),
 ('root_missing_role','ROOT_ROLES_MISSING'),
 ('source_bytes','SOURCE_BYTES_HASH_MISMATCH'),
 ('source_missing','SOURCE_BYTES_NOT_VERIFIED'),
 ('proof_signature','SIGNATURE_VERIFICATION_FAILED'),
 ('role_swap','SIGNED_ROLE_MISMATCH'),
 ('wrong_root_pin','EXTERNAL_ROOT_PIN_MISMATCH'),
 ('head_replaced','EXPECTED_EXTERNAL_HEAD_MISMATCH'),
 ('no_revocations','REVOCATION_CHAIN_ABSENT_OR_OVERSIZED'),
 ('revocation_signature','SIGNATURE_VERIFICATION_FAILED'),
 ('calibration_sensor','SENSOR_OR_INSTRUMENT_MISMATCH'),
 ('clock_certificate','CLOCK_CALIBRATION_BINDING_MISMATCH'),
 ('rights_sha','RIGHTS_SOURCE_BINDING_MISMATCH'),
 ('rights_expired','RIGHTS_EXPIRED_OR_NOT_APPLICABLE'),
 ('retention_expired','RIGHTS_EXPIRED_OR_NOT_APPLICABLE'),
 ('calibration_expired','CLOCK_OR_CALIBRATION_EXPIRED'),
 ('clock_expired','CLOCK_OR_CALIBRATION_EXPIRED'),
 ('time_standard','CLOCK_TIME_STANDARD_INVALID'),
 ('source_class','NOT_REAL_DOSSIER'),
 ('timestamp_float','NONCANONICAL_EVIDENCE_VALUE'),
 ('unknown_claim','CUSTODY_SCHEMA_INVALID'),
])
def test_fail_closed_mutations(mutation,code):
    f=fixture();opts={}
    if mutation=='root_swap':f['root']['authority_id']='ATTACKER'
    elif mutation=='root_role_reuse':f['root']['keys']['RIGHTS']['public_key_hex']=f['root']['keys']['CUSTODY']['public_key_hex'];f['root_sha']=e.sha(f['root'])
    elif mutation=='root_missing_role':del f['root']['keys']['CLOCK'];f['root_sha']=e.sha(f['root'])
    elif mutation=='source_bytes':opts['source']=f['source']+b'X'
    elif mutation=='source_missing':opts['source']=None
    elif mutation=='proof_signature':f['dossier']['proofs']['CUSTODY']['signature']='0'*128
    elif mutation=='role_swap':f['dossier']['proofs']['CUSTODY']['role']='RIGHTS'
    elif mutation=='wrong_root_pin':f['root_sha']='0'*64
    elif mutation=='head_replaced':f['head']='0'*64
    elif mutation=='no_revocations':f['chain']=[]
    elif mutation=='revocation_signature':f['chain'][0]['signature']='0'*128
    elif mutation in ('calibration_sensor','clock_certificate','rights_sha','rights_expired',
                     'retention_expired','calibration_expired','clock_expired','time_standard','timestamp_float','unknown_claim'):
        role={'calibration_sensor':'CALIBRATION','clock_certificate':'CLOCK','rights_sha':'RIGHTS',
              'rights_expired':'RIGHTS','retention_expired':'RIGHTS','calibration_expired':'CALIBRATION',
              'clock_expired':'CLOCK','time_standard':'CLOCK','timestamp_float':'CUSTODY',
              'unknown_claim':'CUSTODY'}[mutation]
        claims=copy.deepcopy(f['dossier']['proofs'][role]['claims'])
        if mutation=='calibration_sensor':claims['sensor_id']='OTHER'
        if mutation=='clock_certificate':claims['calibration_sha256']='a'*64
        if mutation=='rights_sha':claims['source_sha256']='b'*64
        if mutation=='rights_expired':claims['not_after_ns']=NOW-1
        if mutation=='retention_expired':claims['retention_until_ns']=NOW-1
        if mutation=='calibration_expired':claims['valid_to_ns']=NOW-1
        if mutation=='clock_expired':claims['valid_to_ns']=NOW-1
        if mutation=='time_standard':claims['time_standard']='LOCAL'
        if mutation=='timestamp_float':
            claims['collected_at_ns']=float(NOW)
            refused('NONCANONICAL_EVIDENCE_VALUE',lambda:f['sign'](role,claims))
            return
        if mutation=='unknown_claim':claims['secret_extra']='oops'
        f['dossier']['proofs'][role]=f['sign'](role,claims)
    elif mutation=='source_class':f['dossier']['source_class']='SYNTHETIC'
    refused(code,lambda:verify(f,**opts))


def test_revoked_custody_and_artifact():
    for revoke_key in (True,False):
        f=fixture();role='CUSTODY'
        rev=copy.deepcopy(f['chain'][0]['claims']);rev['sequence']=2
        rev['previous_head']=f['head'];rev['issued_at_ns']=NOW-5_000_000_000
        rev['effective_at_ns']=NOW-5_000_000_000
        if revoke_key:rev['revoked_key_ids']=[f['root']['keys'][role]['key_id']]
        else:rev['revoked_artifact_sha256']=[e.sha(f['dossier']['proofs'][role])]
        f['chain'].append(f['sign']('GOVERNANCE',rev));f['head']=e.sha(f['chain'][-1])
        refused('REVOKED_SIGNER_OR_EVIDENCE',lambda:verify(f))


def test_revocation_rollback():
    f=fixture();rev=copy.deepcopy(f['chain'][0]['claims'])
    rev['sequence']=2;rev['previous_head']=f['head'];rev['issued_at_ns']=NOW-5_000_000_000;rev['effective_at_ns']=NOW-5_000_000_000
    f['chain'].append(f['sign']('GOVERNANCE',rev));head=e.sha(f['chain'][-1])
    f['chain']=f['chain'][:1];f['head']=head
    refused('EXPECTED_EXTERNAL_HEAD_MISMATCH',lambda:verify(f))


def test_json_duplicate_float_and_invalid_utf8():
    refused('DUPLICATE_JSON_KEY',lambda:e.strict_loads('{"x":1,"x":2}'))
    refused('NONFINITE_JSON',lambda:e.strict_loads('{"x":NaN}'))
    refused('INVALID_JSON',lambda:e.strict_loads(b'\xff'))
    refused('OVERSIZED_OR_INVALID_JSON',lambda:e.strict_loads(b'x'*1_000_001))


def test_operator_service_and_nonce_replay(tmp_path):
    f=fixture();s=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'audit.sqlite')
    result=s.handle(f['operation'](),f['dossier'],now_ns=NOW,source_bytes=f['source'])
    assert result['result']['posterior_allowed'] is False
    assert result['audit_entry_sequence']==1
    assert s.audit_replay()['entries']==1
    refused('OPERATOR_NONCE_REPLAY',lambda:s.handle(f['operation'](),f['dossier'],now_ns=NOW,source_bytes=f['source']))
    other=s.handle(f['operation']('NONCE_2'),f['dossier'],now_ns=NOW,source_bytes=f['source'])
    assert other['audit_entry_sequence']==2
    reopened=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'audit.sqlite')
    assert reopened.audit_replay()['entries']==2
    with sqlite3.connect(tmp_path/'audit.sqlite') as db:
        db.execute("UPDATE operator_audit SET decision_json='{}' WHERE sequence=1");db.commit()
    refused('OPERATOR_AUDIT_DIGEST_MISMATCH',lambda:reopened.audit_replay())


def test_operator_auth_failures(tmp_path):
    f=fixture();s=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'audit.sqlite')
    orig=f['operation']()
    evil=copy.deepcopy(orig);evil['signature']='0'*128
    refused('SIGNATURE_VERIFICATION_FAILED',lambda:s.handle(evil,f['dossier'],now_ns=NOW))
    evil=copy.deepcopy(orig);evil['claims']['operation']='IMPORT_REAL'
    refused('SIGNATURE_VERIFICATION_FAILED',lambda:s.handle(evil,f['dossier'],now_ns=NOW))
    evil=f['sign']('RIGHTS',orig['claims'])
    refused('SIGNED_ROLE_MISMATCH',lambda:s.handle(evil,f['dossier'],now_ns=NOW))
    evil=copy.deepcopy(orig);evil['claims']['dossier_sha256']='0'*64
    refused('SIGNATURE_VERIFICATION_FAILED',lambda:s.handle(evil,f['dossier'],now_ns=NOW))
    assert s.audit_replay()['entries']==0
    refused('OPERATOR_REQUEST_EXPIRED_OR_FUTURE',lambda:s.handle(orig,f['dossier'],now_ns=NOW+50_000_000_000))


def test_operator_revocation(tmp_path):
    f=fixture();rev=copy.deepcopy(f['chain'][0]['claims']);rev['sequence']=2
    rev['previous_head']=f['head'];rev['issued_at_ns']=NOW-5_000_000_000;rev['effective_at_ns']=NOW-5_000_000_000
    rev['revoked_key_ids']=[f['root']['keys']['OPERATOR']['key_id']]
    f['chain'].append(f['sign']('GOVERNANCE',rev));f['head']=e.sha(f['chain'][-1])
    s=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'audit.sqlite')
    refused('OPERATOR_REVOKED',lambda:s.handle(f['operation'](),f['dossier'],now_ns=NOW))


def test_ledger_root_pinned(tmp_path):
    f=fixture();p=tmp_path/'audit.sqlite'
    op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],p)
    refused('OPERATOR_AUDIT_ROOT_CHANGED',lambda:op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],'f'*64,p))


def test_wsgi_loopback_boundary(tmp_path):
    f=fixture();s=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'audit.sqlite')
    app=op.wsgi_app(s,lambda:NOW)
    def call(path,body,method='POST'):
        info={}
        def start(status,headers):info['status']=status;info['headers']=dict(headers)
        raw=e.canonical(body)
        out=b''.join(app({'REQUEST_METHOD':method,'PATH_INFO':path,'CONTENT_LENGTH':str(len(raw)),
                          'wsgi.input':io.BytesIO(raw)},start))
        return info['status'],e.strict_loads(out)
    status,result=call('/v1/dry-run',{'dossier':f['dossier'],'operator_request':f['operation']()})
    assert status=='200 OK' and result['result']['decision']=='DENY_REAL_SOURCE_DRY_RUN_ONLY'
    assert result['result']['reason']=='SOURCE_BYTES_NOT_VERIFIED'
    status,_=call('/v1/import',{'dossier':f['dossier'],'operator_request':f['operation']()})
    assert status=='404 Not Found'
    status,result=call('/v1/dry-run',{'dossier':f['dossier'],'operator_request':f['operation']()})
    assert status=='403 Forbidden' and result['reason']=='OPERATOR_NONCE_REPLAY'


def test_policy_rejects_temporary_root_reuse(tmp_path):
    f=fixture();path=tmp_path/'audit.sqlite'
    op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],path)
    bad=copy.deepcopy(f['root']);bad['authority_id']='BOGUS';bad_sha=e.sha(bad)
    refused('OPERATOR_AUDIT_ROOT_CHANGED',lambda:op.DryRunOperatorService(bad,bad_sha,f['chain'],f['head'],path))


def test_dry_run_no_real_admission_even_no_bytes():
    f=fixture();res=e.decision(f['dossier'],f['root'],f['root_sha'],f['chain'],f['head'],NOW,None)
    assert res['decision']=='DENY_REAL_SOURCE_DRY_RUN_ONLY'
    assert res['reason']=='SOURCE_BYTES_NOT_VERIFIED'
    assert not res['real_source_admitted']


def test_revocation_malformed_list_and_governance_lock():
    f=fixture()
    claim=copy.deepcopy(f['chain'][0]['claims']);claim['revoked_key_ids']=''
    f['chain'][0]=f['sign']('GOVERNANCE',claim);f['head']=e.sha(f['chain'][-1])
    refused('REVOCATION_LIST_SCHEMA_INVALID',lambda:verify(f))
    f=fixture();claim=copy.deepcopy(f['chain'][0]['claims'])
    claim['revoked_key_ids']=[f['root']['keys']['GOVERNANCE']['key_id']]
    f['chain'][0]=f['sign']('GOVERNANCE',claim);f['head']=e.sha(f['chain'][-1])
    refused('REVOKED_GOVERNANCE_ROOT_NO_ROTATION_PROTOCOL',lambda:verify(f))


def test_operator_invalid_envelope_type(tmp_path):
    f=fixture();s=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'audit.sqlite')
    refused('SIGNED_ENVELOPE_SCHEMA_INVALID',lambda:s.handle([],f['dossier'],now_ns=NOW))


def test_external_audit_tip_detects_rollback(tmp_path):
    f=fixture();path=tmp_path/'audit.sqlite'
    s=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],path)
    r=s.handle(f['operation']('NONCE_FIRST'),f['dossier'],now_ns=NOW,source_bytes=f['source'])
    first=r['audit_head_sha256']
    r=s.handle(f['operation']('NONCE_SECOND'),f['dossier'],now_ns=NOW,source_bytes=f['source'])
    latest=r['audit_head_sha256']
    assert latest!=first and s.audit_replay(latest)['entries']==2
    with sqlite3.connect(path) as db:
        db.execute('DELETE FROM operator_audit WHERE sequence=2');db.commit()
    assert s.audit_replay()['audit_head_sha256']==first  # local chain alone cannot detect truncation
    refused('EXPECTED_OPERATOR_AUDIT_HEAD_MISMATCH',lambda:s.audit_replay(latest))


def test_source_bytes_large_and_empty():
    f=fixture()
    refused('SOURCE_BYTES_UNSUPPORTED_OR_OVERSIZED',lambda:verify(f,source=b'X'*(e.MAX_SOURCE_BYTES+1)))
    f['dossier']['proofs']['CUSTODY']['claims']['byte_length']=0
    # An unsigned edit is detected as a bad signature, not an empty allowed source.
    refused('SIGNATURE_VERIFICATION_FAILED',lambda:verify(f))
