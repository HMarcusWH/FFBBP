"""P1-C3 bounded, local-only durable job-and-audit journal.

Not a distributed queue, a trusted clock, an off-host checkpoint or a security
certification. The journal cannot atomically commit with an external native
posterior database; PENDING states must be independently reconciled before reuse.
"""
from __future__ import annotations
import hashlib, json, secrets, sqlite3, time, os
from contextlib import closing
from pathlib import Path

SCHEMA='FFBBP_P1_C3_JOB_STORE_V1'
CLAIM='PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'
STEPS=('HG_INIT','C_INIT','O_INIT','CC_INIT','CORRECT_CC','WITHDRAW_C','RETURN_C')

class Refusal(ValueError):
    pass


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)


def sha(obj):
    if isinstance(obj,bytes): b=obj
    elif isinstance(obj,str): b=obj.encode('utf8')
    else: b=canonical(obj).encode('utf8')
    return hashlib.sha256(b).hexdigest()


def require_private_dir(path):
    p=Path(path)
    if not p.is_dir() or p.is_symlink() or p.resolve()!=p.absolute():
        raise Refusal('C3_PRIVATE_DIRECTORY_REQUIRED')
    if p.stat().st_mode & 0o077:
        raise Refusal('C3_DIRECTORY_NOT_PRIVATE')
    return p


class Store:
    def __init__(self,root,*,profile_id,model_sha,contract_sha):
        self.root=require_private_dir(root)
        self.path=self.root/'jobs.sqlite'
        if self.path.is_symlink(): raise Refusal('C3_STORE_SYMLINK')
        if not self.path.exists():
            flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY
            if hasattr(os,'O_NOFOLLOW'):flags|=os.O_NOFOLLOW
            fd=os.open(self.path,flags,0o600);os.close(fd)
        elif not self.path.is_file() or self.path.stat().st_mode & 0o077:
            raise Refusal('C3_STORE_FILE_NOT_PRIVATE')
        self.model_sha=model_sha
        self.profile_id=profile_id
        self.contract_sha=contract_sha
        (self.root/'jobs').mkdir(mode=0o700,exist_ok=True)
        require_private_dir(self.root/'jobs')
        self._setup()

    def db(self):
        conn=sqlite3.connect(self.path,isolation_level=None,timeout=10)
        conn.row_factory=sqlite3.Row
        conn.execute('PRAGMA journal_mode=DELETE')
        conn.execute('PRAGMA synchronous=FULL')
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('PRAGMA trusted_schema=OFF')
        conn.execute('PRAGMA busy_timeout=10000')
        return conn

    def _setup(self):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                db.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
                db.execute('''CREATE TABLE IF NOT EXISTS jobs(
                    job_id TEXT PRIMARY KEY, request_sha TEXT NOT NULL,
                    create_key TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL, generation INTEGER NOT NULL,
                    pending_step TEXT, pending_key TEXT, pending_sha TEXT, cancel_requested INTEGER NOT NULL,
                    created_ns INTEGER NOT NULL, deadline_ns INTEGER NOT NULL,
                    spent_native_steps INTEGER NOT NULL,
                    last_native_wall_ns INTEGER NOT NULL,
                    native_path TEXT NOT NULL UNIQUE,
                    last_joint_sha TEXT,
                    CHECK(generation BETWEEN 0 AND 7),
                    CHECK(spent_native_steps BETWEEN 0 AND 7),
                    CHECK(cancel_requested IN (0,1)))''')
                db.execute('''CREATE TABLE IF NOT EXISTS requests(
                    request_key TEXT PRIMARY KEY, job_id TEXT NOT NULL,
                    action TEXT NOT NULL, input_sha TEXT NOT NULL,
                    response TEXT NOT NULL,
                    FOREIGN KEY(job_id) REFERENCES jobs(job_id))''')
                db.execute('''CREATE TABLE IF NOT EXISTS audit(
                    seq INTEGER PRIMARY KEY, job_id TEXT NOT NULL,
                    previous_sha TEXT NOT NULL, event_json TEXT NOT NULL,
                    event_sha TEXT NOT NULL, head_sha TEXT NOT NULL,
                    FOREIGN KEY(job_id) REFERENCES jobs(job_id))''')
                expected={'schema':SCHEMA,'profile_id':self.profile_id,
                          'model_sha':self.model_sha,'contract_sha':self.contract_sha,
                          'release':CLAIM}
                if not db.execute('SELECT COUNT(*) FROM meta').fetchone()[0]:
                    for k,v in expected.items():db.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                elif dict(db.execute('SELECT key,value FROM meta'))!=expected:
                    raise Refusal('C3_STORE_MODEL_OR_CONTRACT_CHANGED')
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
        if self.path.stat().st_mode & 0o077:
            raise Refusal('C3_STORE_FILE_NOT_PRIVATE')

    @staticmethod
    def audit(db,job_id,event):
        prev=db.execute('SELECT seq,head_sha FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        seq=(prev['seq']+1 if prev else 1)
        previous=prev['head_sha'] if prev else 'GENESIS'
        msg=canonical(event);event_hash=sha(msg)
        head=sha({'schema':'FFBBP_P1_C3_AUDIT_HEAD_V1','seq':seq,'job_id':job_id,
                  'previous_sha':previous,'event_sha':event_hash})
        db.execute('INSERT INTO audit VALUES (?,?,?,?,?,?)',
                   (seq,job_id,previous,msg,event_hash,head))
        return head

    @staticmethod
    def head(db):
        row=db.execute('SELECT head_sha FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        return row['head_sha'] if row else 'GENESIS'

    @staticmethod
    def row(db,job_id):
        row=db.execute('SELECT * FROM jobs WHERE job_id=?',(job_id,)).fetchone()
        if row is None:raise Refusal('C3_UNKNOWN_JOB')
        return dict(row)

    @staticmethod
    def recorded(db,key,action,input_sha,job_id=None):
        got=db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
        if got is None:return None
        if got['action']!=action or got['input_sha']!=input_sha or (job_id and got['job_id']!=job_id):
            raise Refusal('C3_IDEMPOTENCY_KEY_SUBSTITUTION')
        return json.loads(got['response'])

    @staticmethod
    def record(db,key,job_id,action,input_sha,response):
        db.execute('INSERT INTO requests VALUES (?,?,?,?,?)',
                   (key,job_id,action,input_sha,canonical(response)))

    def get(self,job_id):
        with closing(self.db()) as db:
            return self.row(db,job_id)

    def status(self,job_id):
        j=self.get(job_id)
        with closing(self.db()) as db:head=self.head(db)
        return {**j,'audit_head':head}

    def create(self,request,request_sha,*,create_key,deadline_ns):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                previous=db.execute('SELECT job_id,request_sha FROM jobs WHERE create_key=?',(create_key,)).fetchone()
                if previous:
                    if previous['request_sha']!=request_sha:raise Refusal('C3_CREATE_IDEMPOTENCY_MISMATCH')
                    db.execute('COMMIT');return previous['job_id'],False
                job_id='job-'+secrets.token_hex(16)
                dirpath=self.root/'jobs'/job_id
                dirpath.mkdir(mode=0o700)
                rel='jobs/'+job_id+'/model.sqlite'
                db.execute('''INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                    (job_id,request_sha,create_key,'QUEUED',0,None,None,None,0,time.time_ns(),
                     deadline_ns,0,0,rel,None))
                self.audit(db,job_id,{'action':'CREATE','request_sha':request_sha,
                         'profile_id':self.profile_id,'model_sha':self.model_sha,
                         'source_class':'SYNTHETIC','partition':'RESEARCH','event_budget':7})
                db.execute('COMMIT')
                return job_id,True
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                if 'dirpath' in locals() and dirpath.exists() and not any(dirpath.iterdir()):dirpath.rmdir()
                raise

    def reserve(self,job_id,*,step,request_key,input_sha,expected_generation):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                remembered=self.recorded(db,request_key,'STEP:'+step,input_sha,job_id)
                if remembered is not None:
                    db.execute('COMMIT');return remembered
                j=self.row(db,job_id)
                if j['status'] not in ('QUEUED','ACTIVE') or j['pending_step'] is not None:
                    raise Refusal('C3_JOB_NOT_READY_OR_PENDING_RECONCILIATION')
                if j['cancel_requested'] or j['generation']>=len(STEPS):
                    raise Refusal('C3_CANCELLED_OR_FINISHED')
                if j['generation']!=expected_generation:
                    raise Refusal('C3_STALE_EXPECTED_GENERATION')
                if STEPS[j['generation']]!=step:raise Refusal('C3_STEP_SEQUENCE_VIOLATION')
                if time.time_ns()>j['deadline_ns']:
                    db.execute('UPDATE jobs SET status=? WHERE job_id=?',('EXPIRED',job_id))
                    self.audit(db,job_id,{'action':'DEADLINE_EXPIRED','generation':j['generation']})
                    db.execute('COMMIT');raise Refusal('C3_JOB_DEADLINE_EXPIRED')
                db.execute('UPDATE jobs SET status=?,pending_step=?,pending_key=?,pending_sha=? WHERE job_id=?',
                           ('PENDING_NATIVE',step,request_key,input_sha,job_id))
                self.audit(db,job_id,{'action':'PREPARE','step':step,
                           'generation':j['generation'],'request_sha':input_sha})
                db.execute('COMMIT')
                return None
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def finish(self,job_id,*,step,request_key,input_sha,native_generation,
               native_joint_sha,wall_ns,recovered=False):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                cached=self.recorded(db,request_key,'STEP:'+step,input_sha,job_id)
                if cached is not None:
                    db.execute('COMMIT');return cached
                j=self.row(db,job_id)
                if j['status']!='PENDING_NATIVE' or j['pending_step']!=step or j['pending_key']!=request_key:
                    raise Refusal('C3_PENDING_STEP_FENCE_MISMATCH')
                new_count=j['generation']+1
                if native_generation!=new_count or new_count>7:
                    raise Refusal('C3_NATIVE_GENERATION_INCONSISTENT')
                status='CANCELLED' if j['cancel_requested'] else ('COMPLETED' if new_count==7 else 'ACTIVE')
                db.execute('''UPDATE jobs SET status=?,generation=?,spent_native_steps=?,
                    pending_step=NULL,pending_key=NULL,pending_sha=NULL,last_native_wall_ns=?,last_joint_sha=? WHERE job_id=?''',
                    (status,new_count,new_count,wall_ns,native_joint_sha,job_id))
                head=self.audit(db,job_id,{'action':'STEP_RECONCILED' if recovered else 'STEP_VERIFIED',
                    'step':step,'generation':new_count,'native_joint_sha':native_joint_sha,
                    'cancel_requested':bool(j['cancel_requested']),'wall_ns':wall_ns})
                source_revs={}
                for family,rev in (('HG',1),('C',1),('O',1),('CC',1),
                                   ('CC',2),('C',2),('C',3))[:new_count]:
                    source_revs[family]=rev
                response={'schema':'FFBBP_P1_C3_STEP_RESULT_V1','job_id':job_id,
                    'generation':new_count,'state':status,'step':step,'native_joint_sha256':native_joint_sha,
                    'profile_id':self.profile_id,'model_digest':self.model_sha,
                    'source_revision_ids':dict(sorted(source_revs.items())),
                    'posterior_scope':'SYNTHETIC_SOFT_ONLY',
                    'numerical_status':'SCOPED_INDEPENDENT_REPLAY_ONLY',
                    'refusal_reason':None,'superseded_by':None,
                    'independently_checked':True,'audit_head':head,'real_source_permissions':0,
                    'claim_ceiling':CLAIM}
                self.record(db,request_key,job_id,'STEP:'+step,input_sha,response)
                db.execute('COMMIT')
                return response
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def mark_retry(self,job_id,step):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                j=self.row(db,job_id)
                if j['status']!='PENDING_NATIVE' or j['pending_step']!=step:
                    raise Refusal('C3_RECOVERY_NOT_PENDING')
                status='CANCELLED' if j['cancel_requested'] else ('ACTIVE' if j['generation'] else 'QUEUED')
                db.execute('UPDATE jobs SET status=?,pending_step=NULL,pending_key=NULL,pending_sha=NULL WHERE job_id=?',
                           (status,job_id))
                self.audit(db,job_id,{'action':'RECOVERY_NO_NATIVE_COMMIT',
                    'step':step,'generation':j['generation'],'state':status})
                db.execute('COMMIT')
                return status
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def quarantine(self,job_id,reason):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                self.row(db,job_id)
                db.execute('UPDATE jobs SET status=? WHERE job_id=?',('QUARANTINED',job_id))
                self.audit(db,job_id,{'action':'QUARANTINE','reason':reason})
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def cancel(self,job_id,request_key,input_sha,expected_generation):
        with closing(self.db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                cached=self.recorded(db,request_key,'CANCEL',input_sha,job_id)
                if cached is not None:
                    db.execute('COMMIT');return cached
                j=self.row(db,job_id)
                if expected_generation!=j['generation']:
                    raise Refusal('C3_STALE_EXPECTED_GENERATION')
                if j['status'] not in ('QUEUED','ACTIVE','PENDING_NATIVE'):
                    raise Refusal('C3_CANNOT_CANCEL_TERMINAL_JOB')
                if j['status']=='PENDING_NATIVE':
                    db.execute('UPDATE jobs SET cancel_requested=1 WHERE job_id=?',(job_id,))
                    status='CANCEL_REQUESTED_AT_SAFE_BOUNDARY'
                else:
                    db.execute('UPDATE jobs SET cancel_requested=1,status=? WHERE job_id=?',
                               ('CANCELLED',job_id))
                    status='CANCELLED'
                head=self.audit(db,job_id,{'action':'CANCEL_REQUESTED',
                    'generation':j['generation'],'state':status})
                reply={'job_id':job_id,'state':status,'generation':j['generation'],
                       'audit_head':head,'preemptive_kill_guaranteed':False,
                       'real_source_permissions':0,'claim_ceiling':CLAIM}
                self.record(db,request_key,job_id,'CANCEL',input_sha,reply)
                db.execute('COMMIT')
                return reply
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
