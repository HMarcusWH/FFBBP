"""N30 private source-locked transactional correction journal for N29 tiny H/G/C/O.

The journal is a *synthetic reference*, not an authenticated remote log or production DB.
SQLite durability covers SQLite's documented crash model on a functioning filesystem.
An externally retained head/checkpoint receipt is needed against malicious DB rewriting.

Every accepted change recomputes the entire N29 two-epoch posterior; no likelihood
factor is incrementally multiplied, and no previous cached posterior is trusted.
"""
from __future__ import annotations
import copy
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from ffbbp import n29_variable_hgco as n29

SCHEMA = 'FFBBP_N30_REVISION_JOURNAL_V1'
SOURCE_ROLE = 'PRIVATE_SYNTHETIC_TWO_EPOCH_REFERENCE_ONLY'
N29_MODULE_SHA = '538ed3f74f24c8a3bca1beb9afe75b4511ecdd50fca4363035422515cfb14daf'
N29_ORACLE_SHA = '69c4a2bcb453bb6cfe8c7883860ce4f5651adb81193ef994809c21e38b423939'
HEAD_PREFIX = 'N30_GENESIS:'
EVENT_PREFIX = 'N30_EVENT:'
ID_PATTERN = re.compile(r'^[A-Za-z0-9_-]{3,72}$')
ALLOWED = {'INSERT','CORRECT','WITHDRAW'}
SLOTS = tuple((f,e,s) for f in ('H','C','O') for e in ((0,1) if f!='O' else (1,)) for s in ('A','B'))

class Refusal(ValueError): pass
class StaleGeneration(Refusal): pass
class JournalCorrupt(Refusal): pass

def canonical(obj):
    try:return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
    except (TypeError,ValueError,OverflowError) as e:raise Refusal('invalid or nonfinite JSON') from e

def digest_bytes(b):return hashlib.sha256(b).hexdigest()
def digest(obj):return digest_bytes(canonical(obj).encode('utf-8'))

def lock_source():
    p=Path(n29.__file__).resolve()
    if digest_bytes(p.read_bytes()) != N29_MODULE_SHA:raise Refusal('N29 frozen executable source SHA mismatch')
    op=p.parent.parent/'ffbbp_research_reference/n29_independent_variable_oracle.py'
    if digest_bytes(op.read_bytes()) != N29_ORACLE_SHA:raise Refusal('independent N29 oracle SHA mismatch')
    n29.source_lock()

def _slot_tuple(slot):
    if type(slot)!=str or slot.count(':')!=2:raise Refusal('invalid evidence slot')
    fam,epoch,sensor=slot.split(':')
    if not epoch.isdigit() or (fam,int(epoch),sensor) not in SLOTS:raise Refusal('unsupported evidence slot')
    return fam,int(epoch),sensor

def slot_name(fam,epoch,sensor):return f'{fam}:{epoch}:{sensor}'
def get_op(case,slot):
    fam,epoch,sensor=_slot_tuple(slot)
    row=case[fam][epoch] if fam!='O' else case['O']
    return next(v for v in row if v['sensor']==sensor)

def set_op(case,slot,op):
    fam,epoch,sensor=_slot_tuple(slot)
    row=case[fam][epoch] if fam!='O' else case['O']
    for i,x in enumerate(row):
        if x['sensor']==sensor:
            row[i]=copy.deepcopy(op);return
    raise Refusal('unknown sensor slot')

def _normalize_case(case):
    """Eliminate stale *nonlikelihood* feature proposals when raw roots were withdrawn."""
    active={v['raw_origin_id'] for fam in ('H','C','O') for row in (case[fam] if fam!='O' else [case[fam]]) for v in row if v['raw_origin_id'] is not None}
    case['derived_proposals']=[p for p in case['derived_proposals'] if p['raw_origin_id'] in active]
    case['case_sha256']=n29.digest({k:v for k,v in case.items() if k!='case_sha256'})
    try:n29.validate(case)
    except n29.Refusal as exc:raise Refusal('unadmitted source correction: '+str(exc)) from exc
    return case

def _withdraw_op(slot):
    f,e,s=_slot_tuple(slot)
    return n29.make_op(f,e,s,status='UNAVAILABLE',exposure=0 if f=='C' else None)

def _apply(case,slot,action,op):
    f,e,s=_slot_tuple(slot)
    old=get_op(case,slot)
    present=old['status']!='UNAVAILABLE'
    if action=='INSERT' and present:raise Refusal('INSERT requires absent current physical source')
    if action in ('CORRECT','WITHDRAW') and not present:raise Refusal('CORRECT/WITHDRAW require existing source')
    if action=='WITHDRAW':
        if op is not None:raise Refusal('withdraw carries no observation payload')
        new=_withdraw_op(slot)
    else:
        if type(op)!=dict or op.get('status')=='UNAVAILABLE':raise Refusal('insert/correct needs admitted present observation')
        new=copy.deepcopy(op)
    if old == new:raise Refusal('duplicate or no-op physical source revision')
    set_op(case,slot,new)
    _normalize_case(case)
    return case

def _event_hash(record):return digest_bytes((EVENT_PREFIX+canonical(record)).encode())

def _journal_state(con):
    row=con.execute('SELECT schema, gen, head, baseline_json, baseline_sha, model_sha, source_sha FROM journal_meta WHERE id=1').fetchone()
    if row is None:raise JournalCorrupt('missing journal metadata')
    schema,gen,head,base_json,base_sha,model_sha,source_sha=row
    if schema!=SCHEMA or type(gen)!=int or gen<0 or source_sha!=N29_MODULE_SHA or model_sha!=n29.model_digest():raise JournalCorrupt('journal metadata model identity changed')
    if digest_bytes(base_json.encode())!=base_sha:raise JournalCorrupt('baseline byte hash mismatch')
    try:
        case=json.loads(base_json)
        if canonical(case)!=base_json:raise JournalCorrupt('noncanonical original baseline')
        n29.validate(case)
    except (ValueError,TypeError,KeyError) as e:raise JournalCorrupt('baseline invalid') from e
    initial=digest_bytes((HEAD_PREFIX+base_sha+':'+model_sha).encode())
    previous=initial;versions={slot_name(*key):0 for key in SLOTS};count=0
    for entry in con.execute('SELECT gen, event_id, slot, revision, action, payload_json, physical_time, previous_head, event_sha, before_case_sha, after_case_sha FROM journal_events ORDER BY gen'):
        (seq,event_id,slot,rev,act,payload,when,oldhead,checksum,before_sha,after_sha)=entry
        if seq!=count+1 or oldhead!=previous or act not in ALLOWED or slot not in versions or rev!=versions[slot]+1:
            raise JournalCorrupt('journal generation, parent or slot revision gap')
        if not isinstance(event_id,str) or not ID_PATTERN.fullmatch(event_id):raise JournalCorrupt('bad event ID')
        f,epoch,_=_slot_tuple(slot)
        if when!=float(100+epoch):raise JournalCorrupt('source time moved to unsupported epoch')
        if before_sha!=case['case_sha256']:raise JournalCorrupt('prior case identity mismatch')
        try:
            op=json.loads(payload) if payload is not None else None
            if payload is not None and canonical(op)!=payload:raise JournalCorrupt('noncanonical event payload')
            data={'gen':seq,'event_id':event_id,'slot':slot,'revision':rev,'action':act,'payload_json':payload,'physical_time':when,'previous_head':oldhead,'before_case_sha':before_sha,'after_case_sha':after_sha}
            if _event_hash(data)!=checksum:raise JournalCorrupt('event hash chain mismatch')
            _apply(case,slot,act,op)
        except (ValueError,TypeError,KeyError) as ex:raise JournalCorrupt('event invalid or altered') from ex
        if case['case_sha256']!=after_sha:raise JournalCorrupt('event produced wrong posterior case identity')
        count+=1; versions[slot]=rev;previous=checksum
    if count!=gen or previous!=head:raise JournalCorrupt('journal head, generation or log inconsistent')
    return case, {'schema':SCHEMA,'generation':gen,'head':head,'case_sha256':case['case_sha256'],'model_sha256':model_sha,'revisions':versions,'source_role':SOURCE_ROLE}

class RevisionJournal:
    def __init__(self,path):
        self.path=Path(path)
        if not self.path.exists():raise Refusal('open requires initialized journal')
        self.db=sqlite3.connect(str(self.path),timeout=20,isolation_level=None)
        self.db.execute('PRAGMA busy_timeout=20000')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=WAL')
        lock_source()
        self.snapshot()

    @classmethod
    def initialize(cls,path,baseline):
        p=Path(path)
        if p.exists() or p.is_symlink():raise Refusal('journal already exists; will not overwrite')
        p.parent.mkdir(parents=True,exist_ok=True)
        lock_source();n29.validate(baseline)
        raw=canonical(baseline);base_sha=digest_bytes(raw.encode());model_sha=n29.model_digest()
        head=digest_bytes((HEAD_PREFIX+base_sha+':'+model_sha).encode())
        con=sqlite3.connect(str(p),timeout=20,isolation_level=None)
        try:
            con.execute('PRAGMA journal_mode=WAL');con.execute('PRAGMA synchronous=FULL')
            con.execute('BEGIN IMMEDIATE')
            con.execute('CREATE TABLE journal_meta (id INTEGER PRIMARY KEY CHECK(id=1), schema TEXT NOT NULL, gen INTEGER NOT NULL, head TEXT NOT NULL, baseline_json TEXT NOT NULL, baseline_sha TEXT NOT NULL, model_sha TEXT NOT NULL, source_sha TEXT NOT NULL)')
            con.execute('CREATE TABLE journal_events (gen INTEGER PRIMARY KEY, event_id TEXT NOT NULL UNIQUE, slot TEXT NOT NULL, revision INTEGER NOT NULL, action TEXT NOT NULL, payload_json TEXT, physical_time REAL NOT NULL, previous_head TEXT NOT NULL, event_sha TEXT NOT NULL, before_case_sha TEXT NOT NULL, after_case_sha TEXT NOT NULL)')
            con.execute('CREATE TABLE verified_receipts (generation INTEGER PRIMARY KEY, head TEXT NOT NULL, case_sha TEXT NOT NULL, report_json TEXT NOT NULL, oracle_json TEXT NOT NULL, joint_sha TEXT NOT NULL, receipt_sha TEXT NOT NULL)')
            con.execute('INSERT INTO journal_meta VALUES(1,?,?,?,?,?,?,?)',(SCHEMA,0,head,raw,base_sha,model_sha,N29_MODULE_SHA))
            con.execute('COMMIT')
        except Exception:
            if con.in_transaction:con.execute('ROLLBACK')
            raise
        finally:con.close()
        return cls(p)

    def close(self):self.db.close()
    def snapshot(self):
        lock_source()
        case,token=_journal_state(self.db)
        return case,token

    def verify_external_anchor(self,anchor):
        _,current=self.snapshot()
        if type(anchor)!=dict or any(anchor.get(k)!=current[k] for k in ('generation','head','case_sha256')):
            raise JournalCorrupt('journal does not match externally pinned generation/head')
        return True

    def apply(self,event_id,slot,revision,action,op,token,crash_before_commit=False):
        """Atomic monotonic revision; event_time comes from the registered physical epoch.

        An old-epoch correction arriving later in journal time is valid; it triggers
        full recomputation. No duplicate physical factors or silent time aliasing.
        """
        if type(event_id)!=str or not ID_PATTERN.fullmatch(event_id):raise Refusal('invalid event ID')
        if type(revision)!=int or type(token)!=dict or action not in ALLOWED:raise Refusal('invalid event contract')
        _slot_tuple(slot)
        lock_source()
        self.db.execute('BEGIN IMMEDIATE')
        try:
            case,current=_journal_state(self.db)
            if any(token.get(k)!=current[k] for k in ('schema','generation','head','case_sha256','model_sha256')):
                raise StaleGeneration('stale generation or evidence head')
            if self.db.execute('SELECT 1 FROM journal_events WHERE event_id=?',(event_id,)).fetchone():raise Refusal('duplicate event ID')
            if revision!=current['revisions'][slot]+1:raise Refusal('stale/gapped source revision')
            before=current['case_sha256'];payload=None if op is None else canonical(op)
            _apply(case,slot,action,op)
            _,epoch,_=_slot_tuple(slot)
            record={'gen':current['generation']+1,'event_id':event_id,'slot':slot,'revision':revision,'action':action,'payload_json':payload,
               'physical_time':float(100+epoch),'previous_head':current['head'],'before_case_sha':before,'after_case_sha':case['case_sha256']}
            event_sha=_event_hash(record)
            self.db.execute('INSERT INTO journal_events VALUES (?,?,?,?,?,?,?,?,?,?,?)',(
                record['gen'],event_id,slot,revision,action,payload,record['physical_time'],current['head'],event_sha,before,case['case_sha256']))
            self.db.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(record['gen'],event_sha))
            if crash_before_commit:raise Refusal('simulated crash before commit; entire transaction rolls back')
            self.db.execute('COMMIT')
            return self.snapshot()[1]
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise

    def prepare_verified(self,token):
        """Full posterior and independent exhaustive oracle are recomputed every time."""
        case,current=self.snapshot()
        if token['generation']!=current['generation'] or token['head']!=current['head'] or token['case_sha256']!=current['case_sha256']:
            raise StaleGeneration('input generation changed before work')
        report,joint=n29.run(case)
        from ffbbp_research_reference import n29_independent_variable_oracle as independent
        review=independent.review(case,report,joint)
        joint_sha=self._joint_digest(joint)
        return {'generation':current['generation'],'head':current['head'],'case_sha':current['case_sha256'],
                'report':report,'review':review,'joint_sha':joint_sha}

    @staticmethod
    def _joint_digest(joint):
        h=hashlib.sha256()
        for key in sorted(joint,key=repr):
            h.update(repr(key).encode());h.update(b'\t');h.update(joint[key].hex().encode());h.update(b'\n')
        return h.hexdigest()

    def commit_verified(self,prepared):
        """Reject stale async worker output, and recompute independently on commit.

        A sealed receipt is **not** an external signature; the caller must pin its
        head/hash outside the DB to detect an attacker who can rewrite all DB rows.
        """
        if type(prepared)!=dict:raise Refusal('invalid work result')
        case,tok=self.snapshot()
        if any(prepared.get(k)!=tok[k2] for k,k2 in (('generation','generation'),('head','head'),('case_sha','case_sha256'))):
            raise StaleGeneration('worker produced evidence for stale generation')
        # No supplied PASS flag is trusted: rerun N29 and independent verification.
        checked=self.prepare_verified(tok)
        if canonical(checked)!=canonical(prepared):raise Refusal('forged or changed worker output')
        report_json=canonical(prepared['report']);oracle_json=canonical(prepared['review'])
        core={'generation':tok['generation'],'head':tok['head'],'case_sha':tok['case_sha256'],'report_json':report_json,'oracle_json':oracle_json,'joint_sha':prepared['joint_sha']}
        receipt_sha=digest(core)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            _,fresh=_journal_state(self.db)
            if any(fresh[k]!=tok[k] for k in ('generation','head','case_sha256')):
                raise StaleGeneration('worker changed while computing independent result')
            present=self.db.execute('SELECT receipt_sha FROM verified_receipts WHERE generation=?',(tok['generation'],)).fetchone()
            if present:
                if present[0]!=receipt_sha:raise JournalCorrupt('receipt generation conflicts')
            else:
                self.db.execute('INSERT INTO verified_receipts VALUES (?,?,?,?,?,?,?)',(
                    tok['generation'],tok['head'],tok['case_sha256'],report_json,oracle_json,prepared['joint_sha'],receipt_sha))
            self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return {'schema':'FFBBP_N30_VERIFIED_GENERATION_RECEIPT_V1','generation':tok['generation'],
            'head':tok['head'],'case_sha256':tok['case_sha256'],'receipt_sha256':receipt_sha,
            'posterior_joint_sha256':prepared['joint_sha'],'claim':'SOFT_ONLY','result':'PASS_SCOPED_ONLY'}

    def latest_receipt(self):
        _,tok=self.snapshot()
        row=self.db.execute('SELECT head,case_sha,report_json,oracle_json,joint_sha,receipt_sha FROM verified_receipts WHERE generation=?',(tok['generation'],)).fetchone()
        if row is None:return None
        head,case_sha,report,oracle,joint_sha,receipt_sha=row
        core={'generation':tok['generation'],'head':head,'case_sha':case_sha,'report_json':report,'oracle_json':oracle,'joint_sha':joint_sha}
        if head!=tok['head'] or case_sha!=tok['case_sha256'] or receipt_sha!=digest(core):raise JournalCorrupt('stored receipt corrupted')
        return {'generation':tok['generation'],'head':head,'case_sha256':case_sha,'joint_sha':joint_sha,'receipt_sha256':receipt_sha}
