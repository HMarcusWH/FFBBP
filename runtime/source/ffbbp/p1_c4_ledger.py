"""C4 local subprocess grant ledger: durable *reporting*, not external custody.

Cannot combine its transaction with the native posterior journal. A pending
native grant must be reconciled only after its worker is known to be stopped.
"""
from __future__ import annotations
import hashlib, json, os, secrets, sqlite3, time
from contextlib import closing
from pathlib import Path
from .p1_c3_store import Refusal, canonical, sha, require_private_dir

SCHEMA='FFBBP_P1_C4_LOCAL_PROCESS_GRANTS_V1'
FINISHED=('SETTLED','RECONCILED','FAILED_NO_COMMIT','QUARANTINED')

class GrantLedger:
    def __init__(self,root,profile_sha):
        self.root=require_private_dir(root)
        self.path=self.root/'c4_grants.sqlite'
        if self.path.is_symlink(): raise Refusal('C4_LEDGER_SYMLINK')
        if not self.path.exists():
            flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0)
            fd=os.open(self.path,flags,0o600); os.close(fd)
        if not self.path.is_file() or (self.path.stat().st_mode&0o077):
            raise Refusal('C4_LEDGER_NOT_PRIVATE')
        self.profile_sha=profile_sha
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                db.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
                db.execute('''CREATE TABLE IF NOT EXISTS grants(
                  grant_id TEXT PRIMARY KEY, job_id TEXT NOT NULL, step TEXT NOT NULL,
                  generation INTEGER NOT NULL, request_sha TEXT NOT NULL,
                  state TEXT NOT NULL, worker_pid INTEGER, worker_start TEXT, boot_id TEXT,
                  exit_code INTEGER, wall_ns INTEGER, cpu_user_ns INTEGER, cpu_system_ns INTEGER,
                  max_rss_kib INTEGER, native_sha TEXT, reason TEXT,
                  created_ns INTEGER NOT NULL)''')
                db.execute('''CREATE TABLE IF NOT EXISTS audit(
                  seq INTEGER PRIMARY KEY, grant_id TEXT NOT NULL, previous_sha TEXT NOT NULL,
                  body TEXT NOT NULL, body_sha TEXT NOT NULL, head_sha TEXT NOT NULL,
                  FOREIGN KEY(grant_id) REFERENCES grants(grant_id))''')
                expected={'schema':SCHEMA,'host_profile_sha256':profile_sha,
                          'permission':'PRIVATE_SOFT_ONLY_NO_REAL_SOURCE'}
                actual=dict(db.execute('SELECT key,value FROM meta'))
                if not actual:
                    for k,v in expected.items():db.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                elif actual!=expected:raise Refusal('C4_LEDGER_PROFILE_SUBSTITUTION')
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def connect(self):
        db=sqlite3.connect(self.path,isolation_level=None,timeout=15)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA busy_timeout=15000')
        db.execute('PRAGMA foreign_keys=ON')
        return db

    @staticmethod
    def _append(db,gid,event):
        r=db.execute('SELECT seq,head_sha FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        seq=r['seq']+1 if r else 1;prev=r['head_sha'] if r else 'GENESIS'
        body=canonical(event);dh=sha(body)
        head=sha({'schema':'FFBBP_P1_C4_GRANT_AUDIT_HEAD_V1','seq':seq,
                  'grant_id':gid,'previous_sha':prev,'body_sha':dh})
        db.execute('INSERT INTO audit VALUES (?,?,?,?,?,?)',(seq,gid,prev,body,dh,head))
        return head

    def create(self,job_id,step,generation,request_sha):
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                # Nothing from this ledger gives a permission to change C3 source.
                row=db.execute('SELECT * FROM grants WHERE job_id=? AND state NOT IN (?,?,?,?)',
                               (job_id,*FINISHED)).fetchone()
                if row:raise Refusal('C4_UNRESOLVED_PRIOR_GRANT')
                gid='grant-'+secrets.token_hex(16)
                db.execute('''INSERT INTO grants(grant_id,job_id,step,generation,request_sha,state,created_ns)
                    VALUES(?,?,?,?,?,?,?)''',(gid,job_id,step,generation,request_sha,'PREPARED',time.time_ns()))
                self._append(db,gid,{'event':'PREPARED','job_id':job_id,'step':step,
                         'generation':generation,'request_sha':request_sha})
                db.execute('COMMIT');return gid
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def update(self,gid,state,*,fields=None,details=None):
        fields=fields or {}; details=details or {}
        allowed={'worker_pid','worker_start','boot_id','exit_code','wall_ns',
                 'cpu_user_ns','cpu_system_ns','max_rss_kib','native_sha','reason'}
        if not set(fields).issubset(allowed):raise Refusal('C4_UNSUPPORTED_GRANT_UPDATE')
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                row=db.execute('SELECT * FROM grants WHERE grant_id=?',(gid,)).fetchone()
                if row is None:raise Refusal('C4_UNKNOWN_GRANT')
                prior=row['state']
                permitted={'PREPARED':{'RUNNING','FAILED_NO_COMMIT','RECONCILED','QUARANTINED'},
                  'RUNNING':{'STOPPED','QUARANTINED'},
                  'STOPPED':{'SETTLED','RECONCILED','FAILED_NO_COMMIT','QUARANTINED'}}
                if state not in permitted.get(prior,set()):raise Refusal('C4_ILLEGAL_GRANT_STATE_TRANSITION')
                vals={'state':state,**fields}
                sets=','.join(k+'=?' for k in vals)
                db.execute('UPDATE grants SET '+sets+' WHERE grant_id=?',(*vals.values(),gid))
                self._append(db,gid,{'event':state,'prior':prior,'details':details,
                                      'fields':fields})
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise

    def rows(self,job_id=None):
        with closing(self.connect()) as db:
            if job_id is None:r=db.execute('SELECT * FROM grants ORDER BY created_ns,grant_id').fetchall()
            else:r=db.execute('SELECT * FROM grants WHERE job_id=? ORDER BY created_ns,grant_id',(job_id,)).fetchall()
            return [dict(x) for x in r]

    def active(self):return [x for x in self.rows() if x['state'] not in FINISHED]

    def head(self):
        with closing(self.connect()) as db:
            r=db.execute('SELECT head_sha FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
            return r['head_sha'] if r else 'GENESIS'
