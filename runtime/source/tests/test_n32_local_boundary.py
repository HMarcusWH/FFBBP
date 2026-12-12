"""N32 Linux-only local security boundary; no real sensor/system qualification."""
from __future__ import annotations
import copy,json,os,stat,sys,time,hashlib,subprocess
from pathlib import Path
import pytest
from ffbbp.n32_trust_boundary import KeyStore,TrustRegistry,ExternalHeadStore,Refusal,sign,digest,sha
from ffbbp.n32_os_worker import launch,Refusal as WorkerRefusal
from ffbbp_research_reference.n32_independent_security_review import review

BASE=Path(__file__).resolve().parent.parent/'evidence/n32'
@pytest.fixture
def provisioned(tmp_path):
    d=tmp_path/'hidden'; k=KeyStore(d)
    for n in ('root','sourcea','sourcea2'):k.new(n)
    r=TrustRegistry(k.pub('root'),{'sourcea':{'pub':k.pub('sourcea'),'slots':['H:0:A']}})
    return k,r

def message(r,epoch=1,now=None):
    t=time.time_ns() if now is None else now
    return {'schema':'N32_SIGNED_SOURCE_INGRESS_V1','source_id':'sourcea','epoch':epoch,'registry_head':r.head,
       'n31_source':{'schema':'N31_SOURCE_EVENT_V1','source_id':'sourcea','slot':'H:0:A'},
       'origin':'signed-test-origin','rights':'SYNTHETIC_ONLY','issued_ns':t,'expires_ns':t+30_000_000_000,'claim':'SOFT_ONLY'}

def test_actual_random_nonpublic_key_material_is_0600(provisioned):
    k,_=provisioned
    assert stat.S_IMODE(k.root.stat().st_mode)==0o700
    assert len({k.pub('root'),k.pub('sourcea'),k.pub('sourcea2')})==3
    for n in ('root','sourcea','sourcea2'):
        s=k._path(n).stat()
        assert s.st_size==32 and stat.S_IMODE(s.st_mode)==0o600

def test_non_public_signing_key_not_deterministic(tmp_path):
    a=KeyStore(tmp_path/'one');b=KeyStore(tmp_path/'two')
    assert a.new('sourcea')!=b.new('sourcea')

def test_key_reprovision_duplicate_refused(provisioned):
    k,_=provisioned
    with pytest.raises(FileExistsError):k.new('root')

@pytest.mark.parametrize('name',('../a','A','x/abc','..','x','/etc/passwd','a b'))
def test_key_path_refusals(provisioned,name):
    k,_=provisioned
    with pytest.raises(Refusal):k.load(name)

def test_symlink_private_dir_and_key_refused(tmp_path):
    outside=tmp_path/'real';KeyStore(outside)
    (tmp_path/'link').symlink_to(outside)
    with pytest.raises(Refusal):KeyStore(tmp_path/'link')
    ks=KeyStore(outside);ks.new('sourcea');(outside/'fake.key').symlink_to(outside/'sourcea.key')
    with pytest.raises(OSError):ks.load('fake')

def test_tampered_owner_permissions_refused(provisioned):
    k,_=provisioned;p=k._path('sourcea')
    os.chmod(p,0o644)
    with pytest.raises(Refusal):k.load('sourcea')

def test_authorized_source_signer(provisioned):
    k,r=provisioned;m=message(r)
    x=r.authorize(m,sign(k.load('sourcea'),m))
    assert x['trust_scope']=='SYNTHETIC_ONLY'

@pytest.mark.parametrize('changed,value',[
  ('source_id','other'),('epoch',99),('registry_head','f'*64),('rights','REAL_WORLD'),('claim','OPERATIONAL'),
  ('origin',''),('issued_ns',1),('expires_ns',2)])
def test_unsafe_source_claims_refused(provisioned,changed,value):
    k,r=provisioned;m=message(r);m[changed]=value
    with pytest.raises(Refusal):r.authorize(m,sign(k.load('sourcea'),m))

def test_attacker_with_wrong_private_key_refused(provisioned):
    k,r=provisioned;m=message(r)
    with pytest.raises(Refusal):r.authorize(m,sign(k.load('sourcea2'),m))

def test_source_out_of_scope_slot_refused(provisioned):
    k,r=provisioned;m=message(r);m['n31_source']['slot']='C:1:A'
    with pytest.raises(Refusal):r.authorize(m,sign(k.load('sourcea'),m))

def test_rotation_old_revoked_new_and_explicit_n31_root_handoff(provisioned):
    k,r=provisioned;m=message(r);sig=sign(k.load('sourcea'),m)
    r.new_policy(k.load('root'),'sourcea','ROTATE',k.pub('sourcea2'))
    with pytest.raises(Refusal):r.authorize(m,sig)
    newer=message(r,epoch=2)
    assert r.authorize(newer,sign(k.load('sourcea2'),newer))['epoch']==2
    old_native={'source_keys':{'sourcea':{'pub':k.pub('sourcea'),'slots':['H:0:A']}}}
    with pytest.raises(Refusal,match='static root'):
        r.authorize(newer,sign(k.load('sourcea2'),newer),n31_root=old_native)

def test_revocation_and_registry_audit_tamper(provisioned):
    k,r=provisioned
    r.new_policy(k.load('root'),'sourcea','ROTATE',k.pub('sourcea2'))
    r.new_policy(k.load('root'),'sourcea','REVOKE')
    m=message(r,epoch=2)
    with pytest.raises(Refusal):r.authorize(m,sign(k.load('sourcea2'),m))
    public=r.public_ledger(); bad=copy.deepcopy(public['events']);bad[1]['message']['action']='ROTATE'
    with pytest.raises((Refusal,KeyError)):TrustRegistry(public['root_pub'],public['initial'],bad)

def test_root_not_source_cannot_sign_ingress(provisioned):
    k,r=provisioned;m=message(r)
    with pytest.raises(Refusal):r.authorize(m,sign(k.load('root'),m))

def test_wrong_root_cannot_rotate_key(provisioned):
    k,r=provisioned
    with pytest.raises(Refusal):r.new_policy(k.load('sourcea'),'sourcea','ROTATE',k.pub('sourcea2'))
    assert r.seq==0

def test_separate_signed_checkpoint_and_pinned_digest(provisioned,tmp_path):
    k,r=provisioned;store=ExternalHeadStore(tmp_path/'anchor_store')
    a={'root_sha256':'a'*64,'governance_head':'b'*64,'source_head':'c'*64,'source_generation':1}
    first=store.pin(k.load('root'),k.pub('root'),r.head,a)
    assert store.check(first['sha256'],k.pub('root'),r.head,a)
    with pytest.raises(Refusal):store.check('0'*64,k.pub('root'),r.head,a)
    with pytest.raises(Refusal):store.check(first['sha256'],k.pub('root'),r.head,{**a,'source_generation':0})
    with pytest.raises(Refusal):store.pin(k.load('root'),k.pub('root'),r.head,a)
    second=store.pin(k.load('root'),k.pub('root'),r.head,a,first['sha256'])
    assert second['seq']==1 and store.check(second['sha256'],k.pub('root'),r.head,a)

def test_protected_checkpoint_directory_has_no_world_access(provisioned,tmp_path):
    k,r=provisioned;store=ExternalHeadStore(tmp_path/'head');a={'root_sha256':'a'*64,'governance_head':'b'*64,'source_head':'c'*64,'source_generation':1}
    store.pin(k.load('root'),k.pub('root'),r.head,a)
    assert stat.S_IMODE(store.dir.stat().st_mode)==0o700
    assert all(stat.S_IMODE(p.stat().st_mode)==0o600 for p in store.dir.iterdir())

@pytest.mark.skipif(os.geteuid()!=0 or sys.platform!='linux',reason='root Linux local sandbox test only')
def test_real_unprivileged_uid_and_no_new_privileges(tmp_path):
    x=launch([sys.executable,'-c',"import os;print(os.getuid());print([x for x in open('/proc/self/status') if x.startswith('NoNewPrivs')][0].strip())"],cwd=tmp_path,memory_bytes=192<<20,wall_seconds=8)
    assert x['returncode']==0 and '65534' in x['stdout'] and 'NoNewPrivs:\t1' in x['stdout']
    assert x['measurement_source']=='PARENT_WAIT4_KERNEL_NOT_WORKER_SELF_REPORT'

@pytest.mark.skipif(os.geteuid()!=0 or sys.platform!='linux',reason='root Linux local sandbox test only')
def test_kernel_rejects_access_to_root_secret_and_journal(tmp_path):
    hidden=tmp_path/'secret';k=KeyStore(hidden);k.new('sourcea')
    db=hidden/'fake.sqlite';db.write_bytes(b'not-real-db');os.chmod(db,0o600)
    scratch=tmp_path/'scratch';scratch.mkdir(mode=0o755)
    x=launch([sys.executable,'-c',f'import os\nfor p in {repr([str(k._path("sourcea")),str(db)])}:\n try:open(p,"rb");print("WRONG")\n except PermissionError:print("DENIED")'],cwd=scratch,memory_bytes=192<<20,wall_seconds=8)
    assert x['returncode']==0 and x['stdout'].splitlines()==['DENIED','DENIED']

@pytest.mark.skipif(os.geteuid()!=0 or sys.platform!='linux',reason='root Linux local sandbox test only')
def test_killed_worker_wall_budget(tmp_path):
    x=launch([sys.executable,'-c','import time;time.sleep(10)'],cwd=tmp_path,wall_seconds=.2,memory_bytes=192<<20)
    assert x['timed_out'] and x['returncode']<0

@pytest.mark.skipif(os.geteuid()!=0 or sys.platform!='linux',reason='root Linux local sandbox test only')
def test_kernel_address_space_enforcement(tmp_path):
    x=launch([sys.executable,'-c','try:\n b=bytearray(300_000_000);print("BAD")\nexcept MemoryError:print("LIMIT")'],cwd=tmp_path,wall_seconds=8,memory_bytes=96<<20)
    assert x['returncode']==0 and 'LIMIT' in x['stdout'] and 'BAD' not in x['stdout']

@pytest.mark.skipif(os.geteuid()!=0 or sys.platform!='linux',reason='root Linux local sandbox test only')
def test_kernel_cpu_limit_enforcement(tmp_path):
    x=launch([sys.executable,'-c','while True: pass'],cwd=tmp_path,wall_seconds=6,cpu_seconds=2,memory_bytes=192<<20)
    assert x['returncode']<0 and not x['timed_out']

@pytest.mark.skipif(os.geteuid()!=0 or sys.platform!='linux',reason='root Linux local sandbox test only')
def test_kernel_fsize_limit_enforcement(tmp_path):
    scratch=tmp_path/'scr';scratch.mkdir(mode=0o777);os.chmod(scratch,0o777)
    x=launch([sys.executable,'-c','with open("large.bin","wb") as f: f.write(b"a"*100000)'],cwd=scratch,wall_seconds=8,memory_bytes=192<<20,file_bytes=4096)
    assert x['returncode']!=0 and (scratch/'large.bin').stat().st_size<=4096

def test_refuse_coordinator_uid_zero_and_bad_budgets(tmp_path):
    with pytest.raises(WorkerRefusal):launch([sys.executable],cwd=tmp_path,uid=0)
    with pytest.raises(WorkerRefusal):launch([sys.executable],cwd=tmp_path,cpu_seconds=0)


def test_sealed_campaign_public_rival_oracle_review():
    a=json.loads((BASE/'N32_PUBLIC_AUTHORITY_LEDGER.json').read_text())
    admissions=json.loads((BASE/'N32_SOURCE_ADMISSIONS.json').read_text())
    roots=json.loads((BASE/'N32_PUBLIC_JOURNAL_ROOTS_AND_ANCHORS.json').read_text())
    handoff=json.loads((BASE/'N32_EXPLICIT_EPOCH_HANDOFF.json').read_text())
    c=json.loads((BASE/'N32_BOUNDARY_CAMPAIGN.json').read_text())
    j=[{**item,'path':str(BASE/f'N32_SIGNED_EPOCH_{i}.sqlite')} for i,item in enumerate(roots,1)]
    checks=[(BASE/f'N32_CHECKPOINT_{i}.json').read_bytes() for i in (1,2)]
    worker=c['unprivileged_worker_os_receipt']
    result=review(a,admissions,j,checks,sha(checks[-1]),worker,handoff)
    assert result==json.loads((BASE/'N32_INDEPENDENT_SECURITY_REVIEW.json').read_text())
    assert sum(r['reviewed_joint_entries'] for r in result['journal_reviews'])==53600

def test_campaign_does_not_export_private_key_bytes():
    for path in BASE.iterdir():
        assert not path.name.endswith('.key') and not path.name.endswith('.pem')
    blob=(BASE/'N32_BOUNDARY_CAMPAIGN.json').read_text()
    assert 'PRIVATE KEY' not in blob and 'NO_EXPORT' not in blob
    assert json.loads(blob)['real_source_authenticated'] is False
