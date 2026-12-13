"""Transactional encrypted event log, corrections, replay and sealed checkpoints.

SQLite WAL gives local ACID durability. The signed hash chain detects mutation
when its public key/head are pinned outside the store. Without external head
pinning, deletion of an entire valid suffix cannot be detected. Metadata remains
visible to the filesystem owner; marks and posterior checkpoints are encrypted.
"""
from __future__ import annotations
import sqlite3,threading,json,hashlib,time
from pathlib import Path
from .common import Refusal,canonical,digest
from .observations import Scan
from .security import verify_source,verify_signed,b64


class EventStore:
    def __init__(self,path,keys):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.keys=keys;self.lock=threading.RLock()
        self.db=sqlite3.connect(str(path),check_same_thread=False,timeout=10.,isolation_level=None)
        self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL');self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, source TEXT NOT NULL, event_id TEXT NOT NULL,
          revision INTEGER NOT NULL, epoch INTEGER NOT NULL, input_digest TEXT NOT NULL, previous TEXT NOT NULL,
          row_digest TEXT NOT NULL, signature TEXT NOT NULL, ciphertext BLOB, purged INTEGER NOT NULL DEFAULT 0,
          UNIQUE(source,event_id,revision));
        CREATE TABLE IF NOT EXISTS checkpoints(name TEXT PRIMARY KEY, aad TEXT NOT NULL, ciphertext BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS audits(seq INTEGER PRIMARY KEY AUTOINCREMENT, envelope TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS dp_budget(unit TEXT PRIMARY KEY, epsilon REAL NOT NULL);''')
        try:self.path.chmod(0o600)
        except OSError:pass
    def close(self):self.db.close()
    def head(self):
        r=self.db.execute('SELECT seq,row_digest FROM events ORDER BY seq DESC LIMIT 1').fetchone();return {'seq':r[0],'digest':r[1]} if r else {'seq':0,'digest':'0'*64}
    @staticmethod
    def _aad(seq,source,event,rev,epoch,idh,previous):
        return {'seq':seq,'source':source,'event_id':event,'revision':rev,'epoch':epoch,'input_digest':idh,'previous':previous}
    def ingest(self,scan:Scan,signature:str,public_key:bytes):
        verify_source(scan,signature,public_key)
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                prior=self.db.execute('SELECT revision,epoch,input_digest,seq FROM events WHERE source=? AND event_id=? ORDER BY revision DESC LIMIT 1',(scan.source_id,scan.event_id)).fetchone()
                if prior:
                    if scan.revision==prior[0] and scan.digest==prior[2]:self.db.execute('COMMIT');return {'status':'DUPLICATE','seq':prior[3]}
                    if scan.revision!=prior[0]+1 or scan.epoch!=prior[1]:raise Refusal('correction revision/epoch conflict')
                elif scan.revision!=0:raise Refusal('first revision must be zero')
                # One detector opportunity per epoch; a replacement uses same ID.
                conflict=self.db.execute('SELECT event_id FROM events WHERE epoch=? AND NOT(source=? AND event_id=?) LIMIT 1',(scan.epoch,scan.source_id,scan.event_id)).fetchone()
                if conflict:raise Refusal('one calibrated opportunity per epoch; cannot merge independent multi-detection sensors silently')
                head=self.head();seq=head['seq']+1;aad=self._aad(seq,scan.source_id,scan.event_id,scan.revision,scan.epoch,scan.digest,head['digest'])
                ct=self.keys.seal(scan.to_dict(),aad);rh=digest({'aad':aad,'ciphertext_sha256':hashlib.sha256(ct).hexdigest()});sig=b64(self.keys.signing_key.sign(rh.encode()))
                maxepoch=self.db.execute('SELECT MAX(epoch) FROM events').fetchone()[0]
                self.db.execute('INSERT INTO events(seq,source,event_id,revision,epoch,input_digest,previous,row_digest,signature,ciphertext) VALUES(?,?,?,?,?,?,?,?,?,?)',(seq,scan.source_id,scan.event_id,scan.revision,scan.epoch,scan.digest,head['digest'],rh,sig,ct))
                self.db.execute('COMMIT')
                return {'status':'REPLAY_REQUIRED' if prior or (maxepoch is not None and scan.epoch<maxepoch) else 'ADMITTED','seq':seq,'head_digest':rh}
            except Exception:self.db.execute('ROLLBACK');raise
    def verify(self,expected_head=None):
        from cryptography.exceptions import InvalidSignature
        from .security import unb64
        previous='0'*64;last=0;purged=0
        for seq,src,eid,rev,epoch,ih,prev,rh,sig,ct,is_purged in self.db.execute('SELECT * FROM events ORDER BY seq'):
            if seq!=last+1 or prev!=previous:raise Refusal('event chain sequence mismatch')
            aad=self._aad(seq,src,eid,rev,epoch,ih,prev)
            try:self.keys.public.verify(unb64(sig),rh.encode())
            except InvalidSignature as e:raise Refusal('event chain signature') from e
            if not is_purged:
                if rh!=digest({'aad':aad,'ciphertext_sha256':hashlib.sha256(ct).hexdigest()}):raise Refusal('event chain payload hash')
                obj=self.keys.open(ct,aad)
                if digest(obj)!=ih:raise Refusal('event plaintext digest')
            else:
                if not isinstance(ct,bytes) or len(ct)!=32:raise Refusal('purge state mismatch')
                if rh!=digest({'aad':aad,'ciphertext_sha256':ct.hex()}):raise Refusal('purged record metadata hash')
                purged+=1
            previous=rh;last=seq
        head={'seq':last,'digest':previous}
        if expected_head is not None and head!=expected_head:raise Refusal('externally pinned head mismatch')
        return {'status':'PASS','head':head,'purged_records':purged,'replay_available':purged==0}
    def scans(self):
        self.verify();rows=self.db.execute('SELECT e.* FROM events e JOIN (SELECT source,event_id,MAX(revision) revision FROM events GROUP BY source,event_id) x ON e.source=x.source AND e.event_id=x.event_id AND e.revision=x.revision ORDER BY epoch').fetchall()
        out=[]
        for seq,src,eid,rev,epoch,ih,prev,rh,sig,ct,purged in rows:
            if purged:raise Refusal('required measurement erased by retention policy; cannot replay')
            out.append(Scan.from_dict(self.keys.open(ct,self._aad(seq,src,eid,rev,epoch,ih,prev))))
        return out
    def checkpoint(self,name,state):
        aad={'name':name,'state_digest':digest(state),'head':self.head()};ct=self.keys.seal(state,aad)
        with self.lock:self.db.execute('INSERT OR REPLACE INTO checkpoints VALUES(?,?,?)',(name,canonical(aad).decode(),ct))
        return aad
    def load_checkpoint(self,name,require_current_head=True):
        row=self.db.execute('SELECT aad,ciphertext FROM checkpoints WHERE name=?',(name,)).fetchone()
        if row is None:raise Refusal('checkpoint not found')
        aad=json.loads(row[0]);self.verify()
        if require_current_head and aad['head']!=self.head():raise Refusal('checkpoint stale: replay required')
        obj=self.keys.open(row[1],aad)
        if digest(obj)!=aad['state_digest']:raise Refusal('checkpoint state hash')
        return obj
    def audit(self,event):
        env=self.keys.signed(event)
        with self.lock:self.db.execute('INSERT INTO audits(envelope) VALUES(?)',(canonical(env).decode(),))
        return env
    def purge_before_epoch(self,epoch,authorized_reason):
        if not authorized_reason:raise Refusal('retention deletion needs reason')
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                ids=[r[0] for r in self.db.execute('SELECT seq FROM events WHERE epoch<? AND purged=0',(epoch,))]
                for seq,ct in self.db.execute('SELECT seq,ciphertext FROM events WHERE epoch<? AND purged=0',(epoch,)).fetchall():
                    self.db.execute('UPDATE events SET ciphertext=?,purged=1 WHERE seq=?',(hashlib.sha256(ct).digest(),seq))
                self.db.execute('DELETE FROM checkpoints')
                env=self.keys.signed({'action':'PAYLOAD_PURGE','sequences':ids,'reason':authorized_reason,'head':self.head()})
                self.db.execute('INSERT INTO audits(envelope) VALUES(?)',(canonical(env).decode(),));self.db.execute('COMMIT')
                return env
            except Exception:self.db.execute('ROLLBACK');raise
    def reserve_epsilon(self,unit,epsilon,total_budget):
        if not unit or not 0<epsilon<=total_budget:raise Refusal('privacy budget request')
        with self.lock:
            self.db.execute('BEGIN IMMEDIATE')
            try:
                row=self.db.execute('SELECT epsilon FROM dp_budget WHERE unit=?',(unit,)).fetchone();used=row[0] if row else 0.
                if used+epsilon>total_budget+1e-12:raise Refusal('privacy budget exhausted')
                self.db.execute('INSERT OR REPLACE INTO dp_budget VALUES(?,?)',(unit,used+epsilon));self.db.execute('COMMIT');return used+epsilon
            except Exception:self.db.execute('ROLLBACK');raise
