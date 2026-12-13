"""Read-only C4 grant/journal chain reviewer, independent of C4 implementation.

The optional inherited C3 reviewer separately checks native posterior contents.
Expected heads must come from outside the same-owner database to detect rollback.
"""
from __future__ import annotations
import argparse,hashlib,json,re,sqlite3,urllib.parse
from contextlib import closing
from pathlib import Path

CLAIM='PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'
STEPS=('HG_INIT','C_INIT','O_INIT','CC_INIT','CORRECT_CC','WITHDRAW_C','RETURN_C')
class ReviewError(ValueError):pass

def digest(data):
 if isinstance(data,str):data=data.encode('utf8')
 return hashlib.sha256(data).hexdigest()

def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)

def readonly(p):
 if p.is_symlink() or not p.is_file():raise ReviewError('C4_VERIFY_FILE_MISSING_OR_SYMLINK')
 url='file:'+urllib.parse.quote(str(p.resolve()))+'?mode=ro&immutable=1'
 c=sqlite3.connect(url,uri=True);c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON')
 return c

def verify(root,source,*,expected_c4_head=None,expected_c3_head=None,native=True):
 root=Path(root);source=Path(source)
 host=source/'release/P1_C4_LOCAL_HOST_PROFILE.json'
 if host.is_symlink() or not host.is_file():raise ReviewError('C4_VERIFY_PROFILE_MISSING')
 hb=host.read_bytes();profile=json.loads(hb)
 if profile.get('schema')!='FFBBP_P1_C4_LOCAL_HOST_PROFILE_V1' or profile.get('max_concurrency')!=1 or profile.get('real_source_permissions')!=0 or profile.get('claim_ceiling')!=CLAIM or profile.get('source_class')!='SYNTHETIC':
  raise ReviewError('C4_VERIFY_PROFILE_PROMOTION')
 with closing(readonly(root/'c4_grants.sqlite')) as db:
  meta=dict(db.execute('SELECT key,value FROM meta'))
  if meta!={'schema':'FFBBP_P1_C4_LOCAL_PROCESS_GRANTS_V1','host_profile_sha256':digest(hb),
             'permission':'PRIVATE_SOFT_ONLY_NO_REAL_SOURCE'}:
   raise ReviewError('C4_VERIFY_PROFILE_OR_LEDGER_CHANGED')
  grants=[dict(r) for r in db.execute('SELECT * FROM grants ORDER BY created_ns,grant_id')]
  audit=[dict(r) for r in db.execute('SELECT * FROM audit ORDER BY seq')]
  if len(grants)==0 or len(audit)==0:raise ReviewError('C4_VERIFY_EMPTY_LEDGER')
  entries={g['grant_id']:g for g in grants}
  if len(entries)!=len(grants):raise ReviewError('C4_VERIFY_DUPLICATE_GRANTS')
  for g in grants:
   if not re.fullmatch(r'grant-[0-9a-f]{32}',g['grant_id']) or not re.fullmatch(r'job-[0-9a-f]{32}',g['job_id']):
    raise ReviewError('C4_VERIFY_ID_INVALID')
   if type(g['generation']) is not int or not 0<=g['generation']<=6 or g['step']!=STEPS[g['generation']]:
    raise ReviewError('C4_VERIFY_GRANT_STEP_OR_GEN_INVALID')
   if not re.fullmatch(r'[0-9a-f]{64}',g['request_sha']):raise ReviewError('C4_VERIFY_GRANT_REQUEST_INVALID')
  head='GENESIS';events={k:[] for k in entries}
  for i,row in enumerate(audit,1):
   gid=row['grant_id']
   if row['seq']!=i or gid not in entries or row['previous_sha']!=head:
    raise ReviewError('C4_VERIFY_AUDIT_SEQUENCE_OR_PREDECESSOR')
   if digest(row['body'])!=row['body_sha']:
    raise ReviewError('C4_VERIFY_AUDIT_BODY_HASH')
   try:event=json.loads(row['body'])
   except Exception as ex:raise ReviewError('C4_VERIFY_INVALID_JSON') from ex
   if canonical(event)!=row['body'] or type(event) is not dict:
    raise ReviewError('C4_VERIFY_NONCANONICAL_AUDIT')
   expected=digest(canonical({'schema':'FFBBP_P1_C4_GRANT_AUDIT_HEAD_V1',
                'seq':i,'grant_id':gid,'previous_sha':head,'body_sha':row['body_sha']}))
   if expected!=row['head_sha']:raise ReviewError('C4_VERIFY_AUDIT_CHAIN_REHASH')
   events[gid].append(event)
   head=expected
  if expected_c4_head is not None and head!=expected_c4_head:
   raise ReviewError('C4_VERIFY_EXPECTED_OUT_OF_BAND_HEAD_MISMATCH')
  completed=0
  with closing(readonly(root/'jobs.sqlite')) as c3:
   c3jobs={r['job_id']:dict(r) for r in c3.execute('SELECT * FROM jobs')}
   c3_meta=dict(c3.execute('SELECT key,value FROM meta'))
   if c3_meta.get('release')!=CLAIM:raise ReviewError('C4_VERIFY_C3_RELEASE_PROMOTED')
   for g in grants:
    if g['job_id'] not in c3jobs:raise ReviewError('C4_VERIFY_GRANT_UNKNOWN_JOB')
    history=events[g['grant_id']]
    if not history or history[0].get('event')!='PREPARED':
     raise ReviewError('C4_VERIFY_MISSING_PREPARE')
    orig=history[0]
    if (orig.get('job_id'),orig.get('step'),orig.get('generation'),orig.get('request_sha'))!=(g['job_id'],g['step'],g['generation'],g['request_sha']):
     raise ReviewError('C4_VERIFY_PREPARE_BODY_MISMATCH')
    seq=[x.get('event') for x in history]
    if seq[-1]!=g['state']:raise ReviewError('C4_VERIFY_FINAL_LEDGER_STATE_MISMATCH')
    legal={'PREPARED':['RUNNING','FAILED_NO_COMMIT','RECONCILED','QUARANTINED'],
           'RUNNING':['STOPPED','QUARANTINED'],
           'STOPPED':['SETTLED','RECONCILED','FAILED_NO_COMMIT','QUARANTINED']}
    for a,b in zip(seq,seq[1:]):
     if b not in legal.get(a,[]):raise ReviewError('C4_VERIFY_ILLEGAL_STATE_EVENT_CHAIN')
    if g['state']=='SETTLED':
     completed+=1
     if not (seq==['PREPARED','RUNNING','STOPPED','SETTLED']):
      raise ReviewError('C4_VERIFY_SETTLED_MISSING_PROCESS_LIFECYCLE')
     if g['exit_code']!=0 or g['reason']!='EXIT_ZERO' or not isinstance(g['wall_ns'],int) or g['wall_ns']<=0:
      raise ReviewError('C4_VERIFY_BAD_WORKER_SETTLEMENT')
     if c3jobs[g['job_id']]['generation']<g['generation']+1:
      raise ReviewError('C4_VERIFY_NO_NATIVE_GENERATION_FOR_SETTLEMENT')
     with closing(readonly(root/'jobs'/g['job_id']/'model.sqlite')) as native_db:
      count=native_db.execute('SELECT COUNT(*) FROM events').fetchone()[0]
      if count<g['generation']+1:raise ReviewError('C4_VERIFY_NATIVE_EVENTS_MISSING')
    if g['state'] not in ('SETTLED','FAILED_NO_COMMIT','RECONCILED','QUARANTINED'):
     raise ReviewError('C4_VERIFY_UNRESOLVED_GRANT_NOT_ACCEPTED')
  c3_record=None
  if native:
   # Additional independent native/C3 review; never import C4 store/supervisor.
   from tools.verify_p1_c3_independent import verify as verify_c3
   c3_record=verify_c3(root,expected_head=expected_c3_head,full_native=True)
   if c3_record['full_release_allowed'] is not False or c3_record['real_source_permissions']!=0:
    raise ReviewError('C4_VERIFY_NATIVE_RELEASE_PROMOTED')
  return {'schema':'FFBBP_P1_C4_READONLY_INDEPENDENT_VERIFICATION_V1',
    'status':'PASS_LOCAL_TRUSTED_SYNTHETIC_PROFILE_ONLY',
    'grants':len(grants),'settled_grants':completed,
    'grant_audit_events':len(audit),'grant_audit_head':head,
    'out_of_band_grant_head_supplied':expected_c4_head is not None,
    'out_of_band_c3_head_supplied':expected_c3_head is not None,
    'c3_independent_review':c3_record,
    'real_source_permissions':0,'full_release_allowed':False,'claim_ceiling':CLAIM}

if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--root',required=True)
 p.add_argument('--source',required=True)
 p.add_argument('--expected-c4-head')
 p.add_argument('--expected-c3-head')
 p.add_argument('--no-native',action='store_true')
 a=p.parse_args()
 try:
  print(json.dumps(verify(a.root,a.source,expected_c4_head=a.expected_c4_head,
                          expected_c3_head=a.expected_c3_head,native=not a.no_native),indent=2,sort_keys=True))
 except Exception as ex:
  print(json.dumps({'status':'REFUSED','reason':str(ex),'claim_ceiling':CLAIM}))
  raise SystemExit(2)
