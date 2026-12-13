#!/usr/bin/env python3
"""Read-only independent P1-C3 job-chain and native posterior reviewer.

Does not import the P1-C3 store, service or HTTP implementation. If an
out-of-band retained audit head is not supplied, a same-owner rewrite of both
the database and its current head remains undetectable by this checker.
"""
from __future__ import annotations
import argparse,hashlib,json,re,sqlite3,urllib.parse
from contextlib import closing
from pathlib import Path

SCHEMA='FFBBP_P1_C3_JOB_STORE_V1'
CLAIM='PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'
STEPS=('HG_INIT','C_INIT','O_INIT','CC_INIT','CORRECT_CC','WITHDRAW_C','RETURN_C')
MODEL_SHA='390f1afb39c8148e3951660585e6beaf09bc860bae378791768f5650c0385d95'
PROFILE='P1_D24BD_PRODUCT_ADMISSION_SYNTHETIC_V1'

class Refusal(ValueError):pass


def _json(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def _sha(x):return hashlib.sha256((x if isinstance(x,bytes) else x.encode('utf8'))).hexdigest()
def _read_db(path):
 if not path.is_file() or path.is_symlink():raise Refusal('C3_REVIEW_STORE_MISSING_OR_SYMLINK')
 uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro&immutable=1'
 c=sqlite3.connect(uri,uri=True);c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON');return c


def verify(root,*,expected_head=None,full_native=True):
 root=Path(root)
 if root.is_symlink() or not root.is_dir():raise Refusal('C3_REVIEW_BAD_ROOT')
 with closing(_read_db(root/'jobs.sqlite')) as db:
  meta=dict(db.execute('SELECT key,value FROM meta'))
  if meta.get('schema')!=SCHEMA or meta.get('profile_id')!=PROFILE or meta.get('model_sha')!=MODEL_SHA or meta.get('release')!=CLAIM:
   raise Refusal('C3_REVIEW_MODEL_OR_CLAIM_CHANGED')
  all_jobs=[dict(r) for r in db.execute('SELECT * FROM jobs ORDER BY job_id')]
  if not all_jobs:raise Refusal('C3_REVIEW_NO_JOBS')
  jobs={j['job_id']:j for j in all_jobs}
  audit=list(db.execute('SELECT * FROM audit ORDER BY seq'))
  head='GENESIS';completed={k:[] for k in jobs};prepared={k:[] for k in jobs};cancellations={k:0 for k in jobs}
  if not audit:raise Refusal('C3_REVIEW_AUDIT_MISSING')
  for i,r in enumerate(audit,1):
   if r['seq']!=i or r['job_id'] not in jobs or r['previous_sha']!=head or _sha(r['event_json'])!=r['event_sha']:
    raise Refusal('C3_REVIEW_AUDIT_CHAIN_CHANGED')
   eh=_sha(_json({'schema':'FFBBP_P1_C3_AUDIT_HEAD_V1','seq':i,
       'job_id':r['job_id'],'previous_sha':head,'event_sha':r['event_sha']}))
   if r['head_sha']!=eh:raise Refusal('C3_REVIEW_AUDIT_HEAD_CHANGED')
   try: event=json.loads(r['event_json'])
   except ValueError:raise Refusal('C3_REVIEW_INVALID_AUDIT_JSON')
   if _json(event)!=r['event_json'] or type(event) is not dict:raise Refusal('C3_REVIEW_NONCANONICAL_AUDIT')
   k=r['job_id'];act=event.get('action')
   if act=='CREATE':
    if event.get('model_sha')!=MODEL_SHA or event.get('source_class')!='SYNTHETIC' or event.get('partition')!='RESEARCH':
     raise Refusal('C3_REVIEW_INVALID_CREATE_AUTHORITY')
   elif act=='PREPARE':
    if event.get('step') not in STEPS or type(event.get('generation')) is not int:
     raise Refusal('C3_REVIEW_PREPARE_INVALID')
    prepared[k].append((event['generation'],event['step']))
   elif act in ('STEP_VERIFIED','STEP_RECONCILED'):
    if event.get('step') not in STEPS or type(event.get('generation')) is not int:
     raise Refusal('C3_REVIEW_STEP_INVALID')
    gen=event['generation']
    if gen!=len(completed[k])+1 or STEPS[gen-1]!=event['step']:
     raise Refusal('C3_REVIEW_ILLEGAL_STEP_ORDER')
    if (gen-1,event['step']) not in prepared[k]:raise Refusal('C3_REVIEW_UNPREPARED_NATIVE_STEP')
    completed[k].append(event)
   elif act=='CANCEL_REQUESTED':cancellations[k]+=1
   elif act in ('RECOVERY_NO_NATIVE_COMMIT','DEADLINE_EXPIRED','QUARANTINE'):pass
   else:raise Refusal('C3_REVIEW_UNKNOWN_AUDIT_ACTION')
   head=eh
  if expected_head is not None:
   if not re.fullmatch('[0-9a-f]{64}',expected_head) or expected_head!=head:
    raise Refusal('C3_REVIEW_EXTERNALLY_EXPECTED_HEAD_MISMATCH')
  requests=list(db.execute('SELECT * FROM requests'))
  for r in requests:
   if r['job_id'] not in jobs or r['action'] not in ('CANCEL',*(('STEP:'+s) for s in STEPS)):
    raise Refusal('C3_REVIEW_UNKNOWN_REQUEST_ROLE')
   try: reply=json.loads(r['response'])
   except ValueError:raise Refusal('C3_REVIEW_BAD_RECORDED_REPLY')
   if _json(reply)!=r['response'] or reply.get('job_id')!=r['job_id'] or reply.get('claim_ceiling')!=CLAIM:
    raise Refusal('C3_REVIEW_MUTATED_REQUEST_REPLY')
  for j in all_jobs:
   k=j['job_id'];n=j['generation'];events=completed[k]
   if not re.fullmatch(r'job-[0-9a-f]{32}',k):raise Refusal('C3_REVIEW_INVALID_JOB_ID')
   if type(n) is not int or len(events)!=n or j['spent_native_steps']!=n:
    raise Refusal('C3_REVIEW_NATIVE_STEP_COUNT_CONFLICT')
   if j['status']=='COMPLETED' and n!=7:raise Refusal('C3_REVIEW_FALSE_COMPLETION')
   if j['status']=='CANCELLED' and not cancellations[k]:raise Refusal('C3_REVIEW_UNAUTHORIZED_CANCELLATION')
   if j['status']=='PENDING_NATIVE' or j['pending_step'] is not None:
    raise Refusal('C3_REVIEW_PENDING_UNSETTLED')
   if j['status']=='ACTIVE' and (n==0 or n>=7):raise Refusal('C3_REVIEW_ACTIVE_COUNT_BAD')
   if j['status']=='QUEUED' and n!=0:raise Refusal('C3_REVIEW_QUEUED_COUNT_BAD')
   if j['status'] not in ('COMPLETED','CANCELLED','ACTIVE','QUEUED','EXPIRED','QUARANTINED'):
    raise Refusal('C3_REVIEW_UNKNOWN_JOB_STATE')
   if j['native_path']!='jobs/'+k+'/model.sqlite':raise Refusal('C3_REVIEW_NATIVE_PATH_CHANGED')
   p=root/j['native_path']
   if p.is_symlink() or p.parent.is_symlink():raise Refusal('C3_REVIEW_NATIVE_JOURNAL_SYMLINK')
   if n:
    with closing(_read_db(p)) as native:
     rows=[dict(r) for r in native.execute('SELECT generation,body FROM events ORDER BY generation')]
     if len(rows)!=n:raise Refusal('C3_REVIEW_NATIVE_GENERATION_MISMATCH')
     for ix,row in enumerate(rows):
      if row['generation']!=ix+1:raise Refusal('C3_REVIEW_NATIVE_SEQUENCE_GAP')
      event=json.loads(row['body']);expected_family,rev,expected_b={
        'HG_INIT':('HG',1,'ACTIVE'), 'C_INIT':('C',1,'ACTIVE'),
        'O_INIT':('O',1,'ACTIVE'),'CC_INIT':('CC',1,'ACTIVE'),
        'CORRECT_CC':('CC',2,'SCHEDULED_MISSING'),
        'WITHDRAW_C':('C',2,'UNAVAILABLE'),'RETURN_C':('C',3,'ACTIVE')
      }[STEPS[ix]]
      if event['family']!=expected_family or event['revision']!=rev:
       raise Refusal('C3_REVIEW_NATIVE_SOURCE_STEP_MISMATCH')
      if expected_family=='CC':
       b=next((x['status'] for x in event['case']['unsigned_source']['opportunities'] if x['sensor']=='B'),None)
       if b!=expected_b:raise Refusal('C3_REVIEW_CLOCK_SOURCE_STATUS_CHANGED')
      else:
       if expected_family=='C':
        b=next((x['status'] for x in event['case']['epochs'][1]['opportunities'] if x['sensor']=='B'),None)
        if b!=expected_b:raise Refusal('C3_REVIEW_COUNT_SOURCE_STATUS_CHANGED')
    if full_native:
     from ffbbp import p1_product_admission_v1 as product
     from ffbbp import d24bd_admission as review
     from tools.verify_p1_product_admission_independent import verify as independent_native
     rp=review.fixture_policy();pp=product.policy_fixture()
     result=independent_native(p,rp,review.digest(rp),pp,product.policy_digest(pp),full=True)
     if result['generations']!=n or result['real_sources_admitted']!=0 or result['full_release_allowed'] is not False:
      raise Refusal('C3_REVIEW_NATIVE_AUTHORITY_OR_REPLAY_CHANGED')
     with closing(_read_db(p)) as native:
      r=native.execute('SELECT full_joint_sha FROM p1_d24bc_binding WHERE generation=?',(n,)).fetchone()
      last_sha=r[0] if r is not None else None
      if last_sha!=j['last_joint_sha']:raise Refusal('C3_REVIEW_POSTERIOR_COMMIT_CHANGED')
      if n>=4 and (last_sha is None or not re.fullmatch('[0-9a-f]{64}',last_sha)):
       raise Refusal('C3_REVIEW_COMPLETE_POSTERIOR_NOT_RETAINED')
   elif p.exists():
    with closing(_read_db(p)) as native:
     if native.execute('SELECT COUNT(*) FROM events').fetchone()[0]!=0:
      raise Refusal('C3_REVIEW_UNREGISTERED_NATIVE_WORK')
 return {'schema':'FFBBP_P1_C3_INDEPENDENT_JOB_REVIEW_V1',
   'status':'PASS_LOCAL_SYNTHETIC_CHAIN_ONLY','job_count':len(all_jobs),
   'committed_native_steps':sum(j['generation'] for j in all_jobs),
   'audit_events':len(audit),'audit_head':head,
   'out_of_band_head_checked':expected_head is not None,
   'native_full_independent_review':full_native,
   'real_source_permissions':0,'full_release_allowed':False,
   'claim_ceiling':CLAIM}


def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path)
 p.add_argument('--expected-head');p.add_argument('--no-native-check',action='store_true')
 a=p.parse_args()
 try:
  print(json.dumps(verify(a.root,expected_head=a.expected_head,
            full_native=not a.no_native_check),sort_keys=True,indent=2))
 except Exception as ex:
  print(json.dumps({'status':'REFUSED','reason':str(ex),'claim_ceiling':CLAIM}))
  return 2
 return 0
if __name__=='__main__':raise SystemExit(main())
