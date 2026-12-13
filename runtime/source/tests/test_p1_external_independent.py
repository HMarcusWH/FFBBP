"""Negative tests of the independently implemented readonly verifier."""
from __future__ import annotations
import copy
import sqlite3
import pytest
from tools.verify_p1_external_evidence_independent import independent_verify
import importlib.util
from pathlib import Path
_spec=importlib.util.spec_from_file_location('local_external_fixture',Path(__file__).with_name('test_p1_external_enrollment.py'))
_mod=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
fixture, NOW = _mod.fixture, _mod.NOW
from ffbbp import p1_external_enrollment_v1 as e
from ffbbp import p1_external_operator_v1 as op


def proof(f,**kwargs):
    return independent_verify(kwargs.get('root',f['root']),kwargs.get('dossier',f['dossier']),
           kwargs.get('chain',f['chain']),kwargs.get('root_sha',f['root_sha']),
           kwargs.get('head',f['head']),kwargs.get('source',f['source']),NOW,
           kwargs.get('operator',f['operation']()),kwargs.get('audit'))


def test_readonly_independent_positive_and_nonpromotion(tmp_path):
    f=fixture()
    svc=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],tmp_path/'a.sqlite')
    srv=svc.handle(f['operation'](),f['dossier'],now_ns=NOW,source_bytes=f['source'])
    report=proof(f,audit=tmp_path/'a.sqlite')
    assert report['operator_audit_entries']==1
    assert report['operator_audit_head_sha256']==srv['audit_head_sha256']
    assert report['operational_authority'] is False
    assert not report['source_is_actually_real']

@pytest.mark.parametrize('case,error',[
 ('root','UNPINNED_ROOT'),('head','WRONG_EXTERNAL_HEAD'),
 ('signature','BAD_SIGNATURE'),('wrong_source','RAW_BYTES_MISMATCH'),
 ('rights_link','SOURCE_RIGHTS_LINK'),('signer_role','BAD_ROLE'),
 ('no_chain','WRONG_EXTERNAL_HEAD')
])
def test_independent_refuses_tampering(case,error):
    f=fixture();k={}
    if case=='root':k['root_sha']='0'*64
    elif case=='head':k['head']='f'*64
    elif case=='signature':
        d=copy.deepcopy(f['dossier']);d['proofs']['CUSTODY']['signature']='0'*128;k['dossier']=d
    elif case=='wrong_source':k['source']=f['source']+b'X'
    elif case=='rights_link':
        d=copy.deepcopy(f['dossier']);c=copy.deepcopy(d['proofs']['RIGHTS']['claims'])
        c['source_id']='ATTACKER_SOURCE';d['proofs']['RIGHTS']=f['sign']('RIGHTS',c);k['dossier']=d
    elif case=='signer_role':
        d=copy.deepcopy(f['dossier']);d['proofs']['CUSTODY']['role']='RIGHTS';k['dossier']=d
    elif case=='no_chain':k['chain']=[]
    with pytest.raises(ValueError,match=error):proof(f,**k)


def test_independent_detects_audit_modification(tmp_path):
    f=fixture();path=tmp_path/'a.sqlite'
    svc=op.DryRunOperatorService(f['root'],f['root_sha'],f['chain'],f['head'],path)
    svc.handle(f['operation'](),f['dossier'],now_ns=NOW,source_bytes=f['source'])
    with sqlite3.connect(path) as db:
        db.execute("UPDATE operator_audit SET decision_json='{}' WHERE sequence=1")
        db.commit()
    with pytest.raises(ValueError,match='AUDIT_PROMOTION'):
        proof(f,audit=path)
