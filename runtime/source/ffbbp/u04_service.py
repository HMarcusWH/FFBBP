"""Separate, bounded local product workflow for the existing R8.1 owner.

Legacy C1-C4B schemas and entry points are unchanged. This is a single-local-
coordinator research service, not a multi-tenant, malicious-worker or cgroup
security boundary. Durable intent is reconciled with the native source journal;
no claim of atomic commit across two SQLite databases is made.
"""
from __future__ import annotations
from contextlib import contextmanager, closing
import base64, fcntl, json, os, re, secrets, signal, sqlite3, subprocess, sys, time
from pathlib import Path
from . import p1p2_r80_contract as C, p1p2_r81_transaction as J
from .p1_c3_store import require_private_dir
from .p1_c4_supervisor import proc_start, boot_id, still_live, stop_group

SCHEMA='FFBBP_U04_CURRENT_FUNCTIONAL_JOB_SERVICE_V1'
RELEASE='DENY_FULL_RELEASE'
IDENT=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')
JOB=re.compile(r'job-[0-9a-f]{32}\Z')
ACTIONS={'RUN','CORRECT','WITHDRAW','RETURN','MARK_MISSING','REPORT'}
MAX_GENERATIONS=8
WORKER_SECONDS=30

class Refusal(ValueError):pass
class InjectedCrash(RuntimeError):pass

def ident(key):
    if type(key) is not str or not IDENT.fullmatch(key):raise Refusal('U04_BAD_IDEMPOTENCY_KEY')

def private_file(p):
    if not p.is_file() or p.is_symlink() or p.stat().st_mode&0o077:
        raise Refusal('U04_NOT_PRIVATE_REGULAR_FILE')
    return p

def unpack_prepared(raw):
    if type(raw) is not dict or 'posterior_blob_base64' not in raw:raise Refusal('U04_BAD_WORKER_RESULT')
    x=dict(raw);blob=x.pop('posterior_blob_base64')
    if type(blob) is not str or len(blob)>32_000_000:raise Refusal('U04_WORKER_BLOB_BUDGET')
    try:x['posterior_blob']=base64.b64decode(blob,validate=True)
    except ValueError as exc:raise Refusal('U04_BAD_WORKER_BASE64') from exc
    return x


def _worker_environment():
    """Keep the coordinator's selected numerical kernels in the isolated worker.

    Preparation is byte-compared with a coordinator recomputation. Dropping its
    explicit CPU-dispatch settings can change last-bit arithmetic even with the
    same source and package versions. Inherit only these numerical selectors;
    retain the fixed single-thread limit and the minimal process environment.
    """
    env={'PATH':'/usr/bin:/bin','HOME':'/nonexistent','LANG':'C.UTF-8',
         'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1',
         'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
    for key in ('OPENBLAS_CORETYPE','NPY_DISABLE_CPU_FEATURES','MKL_CBWR'):
        if key in os.environ:
            env[key]=os.environ[key]
    return env


class CurrentService:
    def __init__(self,private_root):
        self.root=require_private_dir(private_root)
        if (self.root/'jobs.sqlite').exists():raise Refusal('U04_LEGACY_SERVICE_ROOT_NOT_MIGRATED')
        J.math_lock();self.dbpath=self.root/'u04_jobs.sqlite';self.jobs=self.root/'u04_jobs'
        self.jobs.mkdir(mode=0o700,exist_ok=True);require_private_dir(self.jobs)
        self.lockpath=self.root/'u04_execution.lock'
        for p in (self.dbpath,self.lockpath):
            if not p.exists() and not p.is_symlink():
                try:fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600);os.close(fd)
                except FileExistsError:pass
            private_file(p)
        # Inspect an existing store read-only before executing any schema DDL.
        if self.dbpath.stat().st_size:
            try:
                with closing(sqlite3.connect(self.dbpath.resolve().as_uri()+'?mode=ro',uri=True)) as probe:
                    present=dict(probe.execute('SELECT k,v FROM meta'))
                    names={r[0] for r in probe.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                expected={'schema':SCHEMA,'owner_profile':C.PROFILE_ID,'owner_identity':J.profile_identity(),'programme_release':RELEASE}
                if present!=expected or names!={'meta','jobs','requests','audit'}:raise Refusal('U04_FOREIGN_STORE_NO_MIGRATION')
            except sqlite3.DatabaseError as exc:raise Refusal('U04_FOREIGN_STORE_NO_MIGRATION') from exc
        with self._lock(),closing(self._db()) as db:
            db.executescript('''CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(job_id TEXT PRIMARY KEY,create_key TEXT UNIQUE NOT NULL,case_json TEXT NOT NULL,case_sha TEXT NOT NULL,status TEXT NOT NULL,cancelled INTEGER NOT NULL DEFAULT 0,pending_key TEXT,anchor_json TEXT);
            CREATE TABLE IF NOT EXISTS requests(request_key TEXT PRIMARY KEY,job_id TEXT NOT NULL,request_json TEXT NOT NULL,input_sha TEXT NOT NULL,state TEXT NOT NULL,prepared_sha TEXT,worker_json TEXT,response_json TEXT);
            CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY,previous_sha TEXT NOT NULL,event_json TEXT NOT NULL,head_sha TEXT NOT NULL);''')
            expected={'schema':SCHEMA,'owner_profile':C.PROFILE_ID,'owner_identity':J.profile_identity(),'programme_release':RELEASE}
            present=dict(db.execute('SELECT k,v FROM meta'))
            if not present:
                db.execute('BEGIN IMMEDIATE')
                for k,v in expected.items():db.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                db.execute('COMMIT')
            elif present!=expected:raise Refusal('U04_STORE_PROFILE_OR_SCHEMA_MISMATCH')

    def _db(self):
        private_file(self.dbpath)
        d=sqlite3.connect(self.dbpath,isolation_level=None,timeout=10);d.row_factory=sqlite3.Row
        d.execute('PRAGMA journal_mode=DELETE');d.execute('PRAGMA synchronous=FULL');d.execute('PRAGMA trusted_schema=OFF')
        return d

    @contextmanager
    def _lock(self):
        private_file(self.lockpath);fd=os.open(self.lockpath,os.O_RDWR|getattr(os,'O_NOFOLLOW',0))
        try:
            try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:raise Refusal('U04_LOCAL_CONCURRENCY_FENCE') from exc
            yield
        finally:fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)

    def _audit(self,db,event):
        prev=db.execute('SELECT seq,head_sha FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        seq=prev[0]+1 if prev else 1;head=prev[1] if prev else 'GENESIS';body=J.canonical(event).decode()
        new=J.identity({'schema':SCHEMA,'seq':seq,'previous':head,'event':event})
        db.execute('INSERT INTO audit VALUES (?,?,?,?)',(seq,head,body,new))

    def _job(self,jid,db=None):
        if type(jid) is not str or not JOB.fullmatch(jid):raise Refusal('U04_BAD_JOB_ID')
        if db is None:
            with closing(self._db()) as d:return self._job(jid,d)
        row=db.execute('SELECT * FROM jobs WHERE job_id=?',(jid,)).fetchone()
        if row is None:raise Refusal('U04_UNKNOWN_JOB')
        return dict(row)

    def _path(self,jid):
        self._job(jid);p=self.jobs/jid;require_private_dir(p)
        db=p/'owner.sqlite'
        if db.exists() or db.is_symlink():private_file(db)
        return db

    @contextmanager
    def _owner(self,jid):
        j=self._job(jid);p=self._path(jid)
        if J.identity(json.loads(j['case_json']))!=j['case_sha']:raise Refusal('U04_STORED_BASELINE_IDENTITY')
        if not p.exists():raise Refusal('U04_NATIVE_OWNER_NOT_INITIALIZED')
        owner=J.Transaction(p)
        try:
            actual=owner.db.execute('SELECT baseline_sha FROM source_meta WHERE id=1').fetchone()[0]
            if actual!=j['case_sha']:raise Refusal('U04_NATIVE_BASELINE_SUBSTITUTION')
            yield owner
        finally:owner.close()

    def _assert_settled(self,j,owner):
        if j['status']!='IDLE' or j['pending_key'] or j['cancelled']:raise Refusal('U04_JOB_NOT_READY')
        if j['anchor_json']!=J.canonical(owner.anchor()).decode():raise Refusal('U04_UNRECONCILED_NATIVE_MUTATION')

    @staticmethod
    def capabilities():
        return {'schema':SCHEMA,'profile_id':C.PROFILE_ID,'source_class':'SYNTHETIC_ONLY',
            'functional_density_retained':True,'maximum_h_marks':2,'maximum_generations':MAX_GENERATIONS,
            'worker_wall_seconds':WORKER_SECONDS,'one_local_coordinator':True,
            'native_worker_role':'PREPARE_ONLY_COORDINATOR_RECOMPUTES_BEFORE_COMMIT',
            'kernel_aggregate_resource_qualified':False,'malicious_worker_confinement':False,
            'external_administration':False,'production_authorized':False,'programme_release':RELEASE}

    @staticmethod
    def _admit(case):
        c=C.validate(case)
        if len(C.H.records(c['h_case']))>2:raise Refusal('U04_LOCAL_TWO_H_MARK_BUDGET')
        return c

    def submit(self,case,key):
        ident(key);case=self._admit(case);body=J.canonical(case).decode();sha=J.identity(case)
        with self._lock(),closing(self._db()) as db:
            row=db.execute('SELECT * FROM jobs WHERE create_key=?',(key,)).fetchone()
            if row:
                j=dict(row)
                if j['case_sha']!=sha:raise Refusal('U04_CREATE_KEY_SUBSTITUTION')
                jid=j['job_id']
            else:
                jid='job-'+secrets.token_hex(16);(self.jobs/jid).mkdir(mode=0o700)
                db.execute('BEGIN IMMEDIATE')
                try:
                    db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,0,NULL,NULL)',(jid,key,body,sha,'ADMITTING'))
                    self._audit(db,{'job':jid,'action':'ADMIT_INTENT','case_sha256':sha})
                    db.execute('COMMIT')
                except BaseException:db.execute('ROLLBACK');raise
            self._complete_admission(jid)
        return {'job_id':jid,'schema':SCHEMA,'profile_id':C.PROFILE_ID,'programme_release':RELEASE}

    def _complete_admission(self,jid):
        j=self._job(jid)
        if j['status']!='ADMITTING':return
        p=self._path(jid)
        if not p.exists():
            t=J.Transaction.initialize(p,json.loads(j['case_json']));t.close();p.chmod(0o600)
        with self._owner(jid) as owner:
            if owner.token()['source_generation']!=0 or owner.token()['current_posterior_committed']:
                raise Refusal('U04_ADMISSION_NATIVE_ALREADY_CHANGED')
            anchor=J.canonical(owner.anchor()).decode()
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE');db.execute('UPDATE jobs SET status=?,anchor_json=? WHERE job_id=?',('IDLE',anchor,jid))
            self._audit(db,{'job':jid,'action':'ADMITTED','profile':C.PROFILE_ID});db.execute('COMMIT')

    def token(self,jid):
        with self._owner(jid) as owner:
            self._assert_settled(self._job(jid),owner);return owner.token()

    def inspect(self,jid,generation=None):
        j=self._job(jid)
        with self._owner(jid) as owner:
            result=owner.inspect(generation)
            if j['status']=='IDLE' and not j['cancelled']:self._assert_settled(j,owner)
            if j['status']!='IDLE' or j['cancelled']:result={**result,'claim':'ABSTAIN','job_fenced':True}
        return {'schema':SCHEMA,'job_id':jid,'job_state':j['status'],'pending_request':j['pending_key'],
                'result':result,'production_authorized':False,'programme_release':RELEASE}

    def execute(self,jid,key,expected,action='RUN',slot=None,payload=None,*,crash_at=None):
        ident(key)
        if action not in ACTIONS:raise Refusal('U04_ACTION_NOT_ADMITTED')
        if action=='RUN' and (slot is not None or payload is not None):raise Refusal('U04_RUN_HAS_NO_SOURCE_EDIT')
        req={'schema':SCHEMA,'job_id':jid,'key':key,'expected':expected,'action':action,'slot':slot,'payload':payload}
        digest=J.identity(req)
        with self._lock(),closing(self._db()) as db:
            old=db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
            if old:
                if old['input_sha']!=digest or old['job_id']!=jid:raise Refusal('U04_IDEMPOTENCY_SUBSTITUTION')
                if old['response_json']:return json.loads(old['response_json'])
            else:
                j=self._job(jid,db)
                with self._owner(jid) as owner:
                    self._assert_settled(j,owner);actual=owner.token()
                    if type(expected) is not dict or expected!=actual:raise Refusal('U04_STALE_EXPECTED_TOKEN')
                    if action=='RUN':
                        if actual['current_posterior_committed']:raise Refusal('U04_ALREADY_CURRENT')
                    else:
                        if not actual['current_posterior_committed']:raise Refusal('U04_COMMIT_BEFORE_SOURCE_EDIT')
                        if actual['source_generation']+1>=MAX_GENERATIONS:raise Refusal('U04_GENERATION_BUDGET')
                        cases,_,_=J.state(owner.db)
                        event=J.event_body(cases[actual['source_generation']],actual['source_generation']+1,actual['source_head'],key,slot,action,payload)
                        self._admit(J.apply_event(cases[actual['source_generation']],event))
                        req['expected_event']=event
                db.execute('BEGIN IMMEDIATE')
                try:
                    db.execute('INSERT INTO requests VALUES (?,?,?,?,?,NULL,NULL,NULL)',(key,jid,J.canonical(req).decode(),digest,'PENDING'))
                    db.execute('UPDATE jobs SET status=?,pending_key=? WHERE job_id=?',('PENDING',key,jid))
                    self._audit(db,{'job':jid,'action':'REQUEST_INTENT','key':key,'input_sha256':digest})
                    db.execute('COMMIT')
                except BaseException:db.execute('ROLLBACK');raise
            return self._resume(jid,key,crash_at)

    @staticmethod
    def _crash(name,point):
        if point==name:raise InjectedCrash('U04_INJECTED_'+name)

    def _request(self,key):
        with closing(self._db()) as db:
            r=db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
            if not r:raise Refusal('U04_PENDING_REQUEST_MISSING')
            return dict(r)

    def _prepare_worker(self,jid,key,token):
        r=self._request(key)
        if r['worker_json'] and still_live(json.loads(r['worker_json'])):
            raise Refusal('U04_UNRECONCILED_LIVE_PREPARER')
        jobdir=self._path(jid).parent;nonce=secrets.token_hex(12)
        target=jobdir/('prepared-'+nonce+'.json')
        script=Path(__file__).resolve().parents[1]/'scripts/u04_prepare_worker.py'
        if script.is_symlink() or not script.is_file():raise Refusal('U04_WORKER_SCRIPT_NOT_REGULAR')
        env=_worker_environment()
        proc=subprocess.Popen([sys.executable,'-I','-B',str(script)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                              cwd=jobdir,env=env,start_new_session=True,close_fds=True)
        grant={'worker_pid':proc.pid,'worker_start':proc_start(proc.pid),'boot_id':boot_id()}
        try:
            if grant['worker_start'] is None or not grant['boot_id']:raise Refusal('U04_WORKER_IDENTITY_UNAVAILABLE')
            with closing(self._db()) as db:db.execute('UPDATE requests SET worker_json=? WHERE request_key=?',(J.canonical(grant).decode(),key))
            msg={'schema':SCHEMA,'journal':str(self._path(jid)),'output':str(target),'expected':token}
            start=time.monotonic()
            try:stdout,stderr=proc.communicate(J.canonical(msg)+b'\n',timeout=WORKER_SECONDS)
            except subprocess.TimeoutExpired:
                stop_group(grant,signal.SIGKILL);proc.communicate();raise Refusal('U04_PREPARE_WALL_BUDGET')
            if proc.returncode or len(stdout)>4096 or len(stderr)>4096:raise Refusal('U04_PREPARE_WORKER_FAILED')
            private_file(target)
            if target.stat().st_size>32_000_000:raise Refusal('U04_PREPARED_FILE_BUDGET')
            prepared=unpack_prepared(json.loads(target.read_text()))
            if json.loads(stdout)!={'prepared_digest':prepared['prepared_digest'],'native_commit_performed':False}:
                raise Refusal('U04_WORKER_HINT_NOT_PREPARED_RESULT')
            return prepared,{'exit_code':proc.returncode,'wall_seconds':time.monotonic()-start,
                             'process_group':True,'kernel_aggregate_enforcement':False}
        finally:
            if proc.poll() is None:stop_group(grant,signal.SIGKILL);proc.wait(timeout=5)
            # Retain grant identity for crash/orphan diagnosis; no PID-only kills.
            if target.exists() and not target.is_symlink():target.unlink()

    def _settle(self,jid,key,owner,cancelled,worker_receipt=None):
        anchor=owner.anchor();token=owner.token();snap=owner.inspect()
        status='CANCELLED' if cancelled else 'IDLE'
        result={'schema':SCHEMA,'response_scope':'IMMUTABLE_REQUEST_RECEIPT_NOT_LIVE_JOB_STATE','job_id':jid,'request_key':key,'state':status,'source_generation':token['source_generation'],
                'source_token':token,'anchor':anchor,'posterior_committed':token['current_posterior_committed'],
                'posterior_sha256':snap.get('posterior_sha256'),'claim':'ABSTAIN' if cancelled else snap['claim'],
                'worker':worker_receipt,'external_scientific_qualification':False,'numerical_enclosure_attached':False,
                'production_authorized':False,'programme_release':RELEASE}
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                j=self._job(jid,db)
                if j['pending_key']!=key:raise Refusal('U04_SETTLEMENT_FENCE')
                # Cancellation that races with native commit wins claim authority.
                if j['cancelled']:
                    status='CANCELLED';result.update(state=status,claim='ABSTAIN')
                db.execute('UPDATE requests SET state=?,response_json=? WHERE request_key=?',('SETTLED',J.canonical(result).decode(),key))
                db.execute('UPDATE jobs SET status=?,pending_key=NULL,anchor_json=? WHERE job_id=?',(status,J.canonical(anchor).decode(),jid))
                self._audit(db,{'job':jid,'action':'SETTLED','key':key,'state':status,'anchor':anchor})
                db.execute('COMMIT')
            except BaseException:db.execute('ROLLBACK');raise
        return result

    def _resume(self,jid,key,crash_at=None):
        r=self._request(key);req=json.loads(r['request_json']);j=self._job(jid)
        if j['status']=='QUARANTINED':raise Refusal('U04_QUARANTINED_NO_AUTOMATIC_RETRY')
        if j['pending_key']!=key or r['job_id']!=jid:raise Refusal('U04_REQUEST_JOB_FENCE')
        original={k:v for k,v in req.items() if k!='expected_event'}
        if req.get('key')!=key or req.get('job_id')!=jid or J.identity(original)!=r['input_sha']:
            raise Refusal('U04_PENDING_REQUEST_CONTENT_MISMATCH')
        if r['worker_json'] and still_live(json.loads(r['worker_json'])):raise Refusal('U04_UNRECONCILED_LIVE_PREPARER')
        self._crash('after_intent',crash_at)
        with self._owner(jid) as owner:
            now=owner.token();expected=req['expected'];mutation=req['action']!='RUN'
            if mutation:
                cases,_,_=J.state(owner.db)
                oldcase=cases[expected['source_generation']]
                event=J.event_body(oldcase,expected['source_generation']+1,expected['source_head'],key,req['slot'],req['action'],req['payload'])
                if event!=req.get('expected_event'):raise Refusal('U04_PENDING_EVENT_SUBSTITUTION')
            if now==expected:
                if j['cancelled']:return self._settle(jid,key,owner,True)
                if mutation:owner.correct(expected,key,req['slot'],req['action'],req['payload']);now=owner.token()
            wanted_generation=expected['source_generation']+(1 if mutation else 0)
            wanted_head=J.identity(req['expected_event']) if mutation else expected['source_head']
            if now['source_generation']!=wanted_generation or now['source_head']!=wanted_head:
                raise Refusal('U04_NATIVE_SOURCE_NOT_PENDING_REQUEST')
            if mutation:
                body=owner.db.execute('SELECT body_json FROM source_events WHERE generation=?',(wanted_generation,)).fetchone()
                if not body or body[0]!=J.canonical(req['expected_event']).decode():raise Refusal('U04_SOURCE_EVENT_CONTENT_MISMATCH')
            self._crash('after_source',crash_at)
            if now['current_posterior_committed']:
                got=owner.db.execute('SELECT prepared_sha FROM joint_snapshots WHERE source_gen=?',(wanted_generation,)).fetchone()[0]
                if not r['prepared_sha'] or got!=r['prepared_sha']:raise Refusal('U04_UNBOUND_NATIVE_COMMIT')
                worker_info={'recovered_existing_commit':True}
            else:
                if self._job(jid)['cancelled']:return self._settle(jid,key,owner,True)
                prepared,worker_info=self._prepare_worker(jid,key,now)
                # Prepared bytes are not sufficient authority: R81.commit rebuilds
                # the complete A/B posterior from the same source token.
                with closing(self._db()) as db:db.execute('UPDATE requests SET prepared_sha=? WHERE request_key=?',(prepared['prepared_digest'],key))
                self._crash('after_prepare',crash_at)
                if self._job(jid)['cancelled']:return self._settle(jid,key,owner,True,worker_info)
                owner.commit(prepared,now)
                self._crash('after_native_commit',crash_at)
            verification=owner.verify(owner.anchor())
            if verification['full_functional_snapshots_recomputed']!=wanted_generation+1:
                raise Refusal('U04_FULL_JOURNAL_REPLAY_NOT_COMPLETE')
            self._crash('before_settlement',crash_at)
            return self._settle(jid,key,owner,bool(self._job(jid)['cancelled']),worker_info)

    def recover(self,jid):
        with self._lock():
            j=self._job(jid)
            if j['status']=='ADMITTING':self._complete_admission(jid);return {'state':'IDLE','admission_recovered':True}
            if not j['pending_key']:return {'state':j['status'],'recovery_required':False}
            try:return self._resume(jid,j['pending_key'])
            except Refusal as exc:
                if str(exc)=='U04_UNRECONCILED_LIVE_PREPARER':raise
                with closing(self._db()) as db:
                    db.execute('UPDATE jobs SET status=? WHERE job_id=?',('QUARANTINED',jid))
                raise

    def cancel(self,jid):
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                j=self._job(jid,db)
                if j['status'] in ('ADMITTING','QUARANTINED'):raise Refusal('U04_CANCEL_NOT_ADMITTED_IN_STATE')
                status='CANCEL_PENDING_RECONCILIATION' if j['pending_key'] else 'CANCELLED'
                db.execute('UPDATE jobs SET cancelled=1,status=? WHERE job_id=?',(status,jid))
                self._audit(db,{'job':jid,'action':'CANCEL','state':status});db.execute('COMMIT')
            except BaseException:db.execute('ROLLBACK');raise
        return {'job_id':jid,'state':status,'preemptive_kill_guaranteed':False,'programme_release':RELEASE}

    def audit_check(self):
        previous='GENESIS';count=0
        with closing(self._db()) as db:
            for seq,prev,body,head in db.execute('SELECT seq,previous_sha,event_json,head_sha FROM audit ORDER BY seq'):
                count+=1;event=json.loads(body)
                if seq!=count or prev!=previous or J.canonical(event).decode()!=body or head!=J.identity({'schema':SCHEMA,'seq':seq,'previous':previous,'event':event}):
                    raise Refusal('U04_LOCAL_AUDIT_CHAIN_CORRUPT')
                previous=head
        return {'events':count,'head':previous,'external_authentication':False}

    def verify(self,jid):
        with self._lock(),self._owner(jid) as owner:
            self.audit_check()
            j=self._job(jid)
            if j['pending_key']:raise Refusal('U04_RECOVERY_REQUIRED_BEFORE_VERIFY')
            if j['anchor_json']!=J.canonical(owner.anchor()).decode():raise Refusal('U04_ANCHOR_SUBSTITUTION')
            return owner.verify(json.loads(j['anchor_json']))

    def export(self,jid):
        with self._lock(),self._owner(jid) as owner:
            self.audit_check()
            self._assert_settled(self._job(jid),owner)
            if not owner.token()['current_posterior_committed']:raise Refusal('U04_EXPORT_REQUIRES_POSTERIOR')
            anchor=owner.anchor();d=self.root/'exports';d.mkdir(mode=0o700,exist_ok=True);require_private_dir(d)
            p=d/(jid+'-'+secrets.token_hex(8)+'.sqlite')
            fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
            with closing(sqlite3.connect(p)) as dest:owner.db.backup(dest)
            from ffbbp_research_reference.p1p2_r81_offline import verify_database
            verified=verify_database(p,anchor)
            result={'path':str(p),'sha256':J.digest(p.read_bytes()),'anchor':anchor,'offline_review':verified,
                    'external_checkpoint':False,'programme_release':RELEASE}
            m=p.with_suffix('.json');m.write_bytes(J.canonical(result)+b'\n');m.chmod(0o600)
            return result
