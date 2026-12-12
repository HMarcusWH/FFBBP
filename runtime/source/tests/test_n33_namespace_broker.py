"""N33 local-only security/reference tests: explicit no-production gates."""
import copy,hashlib,json,os,stat,sys,time
from pathlib import Path
import pytest
from ffbbp.n32_trust_boundary import KeyStore,Refusal as KeyRefusal,ExternalHeadStore,sha
from ffbbp.n32_os_worker import launch
from ffbbp.n33_broker_boundary import (provision_keys,trust_root,sandbox_compute,
    broker_commit,Refusal,create_grant,source_correct)
from ffbbp import n29_variable_hgco as n29
from ffbbp import n31_governed_worker as n31
from scripts.run_n31_governance_campaign import baseline
from ffbbp_research_reference.n33_independent_broker_review import review

BASE=Path(__file__).resolve().parent.parent/'evidence/n33'
SOURCE=Path(__file__).resolve().parent.parent

def evidence():
    root=json.loads((BASE/'N33_PUBLIC_TRUST_AND_ANCHORS.json').read_text())
    checkpoints=[(BASE/f'N33_CHECKPOINT_{i}.json').read_bytes() for i in (1,2)]
    c=json.loads((BASE/'N33_BOUNDARY_CAMPAIGN.json').read_text())
    policy=json.loads((BASE/'N33_SCOPE_GATE.json').read_text())
    # The public campaign has digests and summary but not worker records;
    # independent witness lives in the source-locked accepted record.
    worker=json.loads((BASE/'N33_WORKER_AND_BROKER_WITNESS.json').read_text())
    return root,checkpoints,c,policy,worker

def test_independent_full_signed_journal_oracle_again():
    a,b,c,p,w=evidence()
    r=review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)
    assert r==json.loads((BASE/'N33_INDEPENDENT_BROKER_REVIEW.json').read_text())
    assert r['full_joint_coordinates_recomputed']==53600

def test_source_scope_and_prohibition():
    _,_,c,p,_=evidence()
    assert c['independent_review_result']=='PASS_SCOPED_ONLY'
    assert c['offhost_independently_administered_custody'] is False
    assert p['worker_kernel']['linux_cgroup_enforced'] is False
    assert p['worker_kernel']['trusted_clock'] is False
    assert p['broker']['privileged_n31_commit_executes_outside_sandbox'] is True
    assert c['unrestricted_b017_or_real_source_qualified'] is False

@pytest.mark.parametrize('change',[
 ('classification','PUBLIC'),('claim','HARD_ACTION'),('source_key_provenance','AUTHORIZED_REAL_SOURCE'),
 ('broker_attestation_key_role','WORKER_OWNS_PRIVATE_KEY')])
def test_forged_public_root_refused(change):
    a,b,c,p,w=evidence();a[change[0]]=change[1]
    with pytest.raises((AssertionError,KeyError,ValueError)):
        review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)

@pytest.mark.parametrize('slot', [0,1])
def test_tampered_signed_checkpoint_refused(slot):
    a,b,c,p,w=evidence();b[slot]=b[slot].replace(b'PRIVATE',b'PUBLIC')
    with pytest.raises((AssertionError,ValueError)):
        review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)

def test_reverse_checkpoint_order_refused():
    a,b,c,p,w=evidence()
    with pytest.raises(AssertionError):
        review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b[::-1],w['runs'],w['negative'],p)

@pytest.mark.parametrize('flag',[ 'trusted_clock','offhost_independent_operator', 'linux_cgroup_enforced', 'source_license_authenticated', 'enforced_host_mount_file_isolation'])
def test_false_isolation_promotion_refused(flag):
    a,b,c,p,w=evidence();p['worker_kernel'][flag]=True
    with pytest.raises(AssertionError):review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)

@pytest.mark.parametrize('key,val', [('socket_result','ALLOWED'),('seccomp_mode',0),('protected_path','UNSAFE_ACCESS_GRANTED'),('claim','OPERATIONAL')])
def test_changed_worker_security_witness_refused(key,val):
    a,b,c,p,w=evidence();w['runs'][0]['worker_contract'][key]=val
    with pytest.raises(AssertionError):review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)

@pytest.mark.parametrize('key,val', [('uid',0),('measurement_source','WORKER_SELF_REPORT'),('returncode',1),('timed_out',True)])
def test_changed_kernel_measurement_refused(key,val):
    a,b,c,p,w=evidence();w['runs'][0]['kernel_receipt'][key]=val
    with pytest.raises(AssertionError):review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)

def test_tampered_worker_joint_digest_refused():
    a,b,c,p,w=evidence();w['runs'][0]['joint_sha256']='f'*64
    with pytest.raises(AssertionError):review(BASE/'N33_GOVERNED_JOURNAL.sqlite',a,b,w['runs'],w['negative'],p)

def test_tampered_sqlite_record_refused(tmp_path):
    a,b,c,p,w=evidence();file=tmp_path/'forged.sqlite'
    data=(BASE/'N33_GOVERNED_JOURNAL.sqlite').read_bytes();file.write_bytes(data.replace(b'SOFT_ONLY',b'HARD_ONLY',1))
    with pytest.raises((AssertionError,Exception)):
        review(file,a,b,w['runs'],w['negative'],p)

def test_private_keys_not_shipped():
    assert not any(p.name.endswith(('.key','.pem')) for p in BASE.rglob('*') if p.is_file())
    assert not any('BEGIN PRIVATE KEY' in p.read_text(errors='ignore') for p in BASE.glob('*.json'))

def test_provisioned_keys_persist_and_keep_permissions(tmp_path):
    a=provision_keys(tmp_path/'secrets');before=a.pub('sourcea')
    b=provision_keys(tmp_path/'secrets')
    assert b.pub('sourcea')==before
    for p in (tmp_path/'secrets').glob('*.key'):
        assert stat.S_IMODE(p.stat().st_mode)==0o600
    assert stat.S_IMODE((tmp_path/'secrets').stat().st_mode)==0o700

def test_bad_permissions_block_reopened_signer(tmp_path):
    a=provision_keys(tmp_path/'secrets');p=a._path('sourcea');p.chmod(0o644)
    with pytest.raises(KeyRefusal):a.load('sourcea')

@pytest.mark.skipif(sys.platform!='linux' or os.geteuid()!=0,reason='Linux privileged test environment required')
def test_actual_network_namespace_seccomp_and_protected_key(tmp_path):
    store=provision_keys(tmp_path/'private');case=baseline()
    result,kernel=sandbox_compute(case,SOURCE,store._path('sourcea'))
    assert kernel['uid']==65534 and result['socket_result']=='DENIED_BY_SECCOMP'
    assert result['network_namespace']!=os.readlink('/proc/self/ns/net')
    assert result['protected_path']=='ACCESS_DENIED' and result['seccomp_mode']==2
    assert result['posterior_entries']>0

@pytest.mark.skipif(sys.platform!='linux' or os.geteuid()!=0,reason='Linux privileged test environment required')
def test_fail_closed_unavailable_namespace_launcher(tmp_path,monkeypatch):
    import ffbbp.n33_broker_boundary as n33
    store=provision_keys(tmp_path/'private')
    def deny(*args,**kwargs):raise RuntimeError('namespace denied by kernel')
    monkeypatch.setattr(n33,'launch',deny)
    with pytest.raises(RuntimeError,match='namespace denied'):
        n33.sandbox_compute(baseline(),SOURCE,store._path('sourcea'))

def test_broker_refuses_no_parent_kernel_receipt(tmp_path):
    store=provision_keys(tmp_path/'private');j=n31.GovernedJournal.initialize(tmp_path/'journal.sqlite',baseline(),trust_root(store))
    try:
        create_grant(j,store,'n33_receipt_guard')
        with pytest.raises(Refusal,match='kernel measurement'):
            broker_commit(j,store,'n33_receipt_guard',{}, {'uid':0})
    finally:j.close()

def test_broker_refuses_false_worker_seccomp(tmp_path):
    store=provision_keys(tmp_path/'private');j=n31.GovernedJournal.initialize(tmp_path/'journal.sqlite',baseline(),trust_root(store))
    try:
        create_grant(j,store,'n33_worker_guard')
        k={'measurement_source':'PARENT_WAIT4_KERNEL_NOT_WORKER_SELF_REPORT','uid':65534,'gid':65534,
           'returncode':0,'timed_out':False,'wall_ns':1,'cpu_user_ns':0,'cpu_system_ns':1,'max_rss_kib':1}
        with pytest.raises(Refusal,match='control receipt'):broker_commit(j,store,'n33_worker_guard',{'socket_result':'ALLOWED'},k)
    finally:j.close()

def test_cgroup_nonqualification():
    _,_,c,p,_=evidence()
    assert not c['host_cgroup_v2_writeable']
    assert not p['worker_kernel']['linux_cgroup_enforced']
