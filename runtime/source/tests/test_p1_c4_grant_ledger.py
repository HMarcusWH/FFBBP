"""Grant metadata never elevates scientific/source authority."""
from __future__ import annotations
import os,sqlite3,json
from pathlib import Path
import pytest
from ffbbp.p1_c4_ledger import GrantLedger,Refusal

@pytest.fixture
def ledger(tmp_path):
 p=tmp_path/'run';p.mkdir(mode=0o700);p.chmod(0o700)
 return GrantLedger(p,'a'*64)

def test_create_and_seal_meta(ledger):
 g=ledger.create('job-'+'1'*32,'HG_INIT',0,'c'*64)
 assert g.startswith('grant-')
 assert len(ledger.rows())==1
 assert len(ledger.head())==64
 assert GrantLedger(ledger.root,'a'*64).head()==ledger.head()

def test_profile_substitution_denied(ledger):
 with pytest.raises(Refusal,match='PROFILE_SUBSTITUTION'):
  GrantLedger(ledger.root,'b'*64)

def test_state_machine(ledger):
 g=ledger.create('job-'+'1'*32,'HG_INIT',0,'c'*64)
 ledger.update(g,'RUNNING',fields={'worker_pid':3344,'worker_start':'10','boot_id':'boot'})
 ledger.update(g,'STOPPED',fields={'exit_code':0,'wall_ns':100,'cpu_user_ns':7,'max_rss_kib':200,'reason':'EXIT_ZERO'})
 ledger.update(g,'SETTLED',fields={'native_sha':'f'*64})
 assert ledger.rows()[0]['state']=='SETTLED'
 with pytest.raises(Refusal,match='ILLEGAL_GRANT_STATE'):ledger.update(g,'RUNNING')
 assert ledger.head()!= 'GENESIS'

def test_no_second_active_grant_for_same_job(ledger):
 id='job-'+'1'*32
 ledger.create(id,'HG_INIT',0,'a'*64)
 with pytest.raises(Refusal,match='UNRESOLVED_PRIOR_GRANT'):
  ledger.create(id,'HG_INIT',0,'a'*64)

def test_other_jobs_have_separate_ids(ledger):
 a=ledger.create('job-'+'1'*32,'HG_INIT',0,'a'*64)
 b=ledger.create('job-'+'2'*32,'HG_INIT',0,'b'*64)
 assert a!=b

def test_unknown_grant_denied(ledger):
 with pytest.raises(Refusal,match='UNKNOWN_GRANT'):ledger.update('grant-'+'0'*32,'RUNNING')

def test_illegal_transition_denied(ledger):
 g=ledger.create('job-'+'1'*32,'HG_INIT',0,'a'*64)
 for state in ('STOPPED','SETTLED','INVALID'):
  with pytest.raises(Refusal):ledger.update(g,state)

def test_unknown_update_field_denied(ledger):
 g=ledger.create('job-'+'1'*32,'HG_INIT',0,'a'*64)
 with pytest.raises(Refusal,match='UNSUPPORTED_GRANT_UPDATE'):
  ledger.update(g,'RUNNING',fields={'claim_permission':'REAL'})

def test_directory_must_be_private(tmp_path):
 p=tmp_path/'public';p.mkdir(mode=0o755)
 with pytest.raises(Refusal):GrantLedger(p,'a'*64)

def test_symlink_database_denied(tmp_path):
 p=tmp_path/'pr';p.mkdir(mode=0o700);p.chmod(0o700)
 (p/'c4_grants.sqlite').symlink_to(tmp_path/'elsewhere')
 with pytest.raises(Refusal,match='SYMLINK'):GrantLedger(p,'a'*64)

def test_immutable_source_claim(ledger):
 g=ledger.create('job-'+'3'*32,'HG_INIT',0,'a'*64)
 with sqlite3.connect(ledger.path) as db:
  meta=dict(db.execute('SELECT key,value FROM meta'))
 assert meta['permission']=='PRIVATE_SOFT_ONLY_NO_REAL_SOURCE'
