"""Independent C3 audit checks, including destructive mutations and rollback head."""
from __future__ import annotations
import copy,shutil,sqlite3
import pytest
from ffbbp.p1_c3_service import SyntheticService
from tools.verify_p1_c3_independent import verify,Refusal

@pytest.fixture(scope='module')
def sealed(tmp_path_factory):
 p=tmp_path_factory.mktemp('c3independent');p.chmod(0o700)
 service=SyntheticService(p)
 job=service.submit(service.make_request('ind-first','ind-create'))['job_id']
 service.step(job,service.mutation_request(job,'HG_INIT',0,'i0','i0-key'),'HG_INIT')
 head=service.status(job)['audit_head']
 return p,job,head


def check_clone(sealed,tmp_path):
 src,_,_=sealed
 dest=tmp_path/'copy'
 shutil.copytree(src,dest)
 return dest


def test_independent_positive_and_head(sealed):
 p,job,head=sealed
 result=verify(p,expected_head=head)
 assert result['out_of_band_head_checked'] is True
 assert result['committed_native_steps']==1
 assert result['full_release_allowed'] is False


def test_without_external_head_cannot_attest_external_rollback(sealed):
 p,_,_=sealed
 v=verify(p)
 assert v['out_of_band_head_checked'] is False
 assert v['status']=='PASS_LOCAL_SYNTHETIC_CHAIN_ONLY'


def test_wrong_out_of_band_head_refused(sealed):
 p,_,_=sealed
 with pytest.raises(Refusal,match='EXPECTED_HEAD'):
  verify(p,expected_head='0'*64)


def test_mutated_event_digest_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:db.execute("UPDATE audit SET event_sha=? WHERE seq=1",('0'*64,))
 with pytest.raises(Refusal,match='AUDIT_CHAIN'):verify(p)


def test_mutated_audit_previous_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:db.execute("UPDATE audit SET previous_sha=? WHERE seq=2",('0'*64,))
 with pytest.raises(Refusal,match='AUDIT_CHAIN'):verify(p)


def test_invented_finished_generation_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:
  db.execute("UPDATE jobs SET generation=7,spent_native_steps=7,status='COMPLETED'")
 with pytest.raises(Refusal):verify(p)


def test_false_release_reply_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:
  row=db.execute('SELECT request_key,response FROM requests LIMIT 1').fetchone()
  if row:
   import json
   obj=json.loads(row[1]);obj['claim_ceiling']='FULL_RELEASE_ALLOWED'
   db.execute('UPDATE requests SET response=? WHERE request_key=?',
             (json.dumps(obj,sort_keys=True,separators=(',',':')),row[0]))
  else:pytest.skip('no requests')
 with pytest.raises(Refusal,match='MUTATED_REQUEST_REPLY'):verify(p)


def test_pending_unsettled_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:
  db.execute("UPDATE jobs SET status='PENDING_NATIVE',pending_step='C_INIT',pending_key='x',pending_sha=?",('0'*64,))
 with pytest.raises(Refusal,match='PENDING_UNSETTLED'):verify(p)


def test_tampered_native_posterior_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 native=next((p/'jobs').glob('job-*/model.sqlite'))
 with sqlite3.connect(native) as db:
  db.execute("UPDATE checkpoints SET snapshot_sha=? WHERE generation=1",('0'*64,))
 with pytest.raises(Exception):verify(p)


def test_native_job_path_substitution_refused(sealed,tmp_path):
 p=check_clone(sealed,tmp_path)
 with sqlite3.connect(p/'jobs.sqlite') as db:
  db.execute("UPDATE jobs SET native_path='../../etc/passwd'")
 with pytest.raises(Refusal,match='NATIVE_PATH_CHANGED'):verify(p)
