"""P1/P2-R3: source-pinned, local-only, synthetic joint posterior transactions.

Adds source correction, transaction, complete-state retention and readback *around*
the immutable P1/P2-R1 mathematical law. Local SQLite authority is same-owner,
not an independent signature, real admission or operational security product.
"""
from __future__ import annotations
import copy
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
from ffbbp import p1p2_r1_shared_reporting as model
from ffbbp import p1_f001_contracts as contracts
from ffbbp_research_reference import p1p2_r1_independent_oracle as independent

SCHEMA = 'FFBBP_P1P2_R3_SYNTHETIC_TRANSACTION_V1'
STATUS = 'PRIVATE_SOFT_ONLY_SYNTHETIC_ONLY'
DENIAL = 'DENY_FULL_RELEASE'
EVENT_ID = re.compile(r'[A-Za-z0-9_.:-]{1,100}\Z')

class Refusal(ValueError):
    pass
class Stale(Refusal):
    pass
class Corrupt(Refusal):
    pass

def json_bytes(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')

def sha(b):return hashlib.sha256(b).hexdigest()

def digest(x):return contracts.digest(x)

def canonical_case(case):
    model.validate(case)
    raw=json_bytes(case)
    if json.loads(raw)!=case:raise Refusal('INVALID_CANONICAL_CASE')
    return raw

def source_descriptor(case):
    b=canonical_case(case)
    x=contracts.SourceDescriptor(source_id='SYNTHETIC_P1P2_R1/'+case['case_id'],
        revision_id=case['source_revision_id'],byte_root_sha256=sha(b),
        source_class='SYNTHETIC',partition='RESEARCH',rights_status='GRANTED',
        calibration_id=None,is_truth_bearing=False)
    return x.__dict__

def slot_index(case, fam, epoch, sensor):
    if fam not in ('H','C','O') or type(epoch)!=int or sensor not in ('A','B') or (fam=='O' and epoch!=1) or (fam!='O' and epoch not in (0,1)):
        raise Refusal('UNSUPPORTED_OBSERVATION_SLOT')
    records=case[fam] if fam=='O' else case[fam][epoch]
    ids=[i for i,v in enumerate(records) if v.get('sensor')==sensor]
    if len(ids)!=1:raise Refusal('INVALID_SENSOR_SLOT')
    return ids[0]

def apply_event(case, event):
    if set(event)!= {'generation','event_id','family','epoch','sensor','action','payload','prior_case_sha256','after_case_sha256','previous_head'}:
        raise Refusal('INVALID_EVENT_SCHEMA')
    fam,epoch,sensor=event['family'],event['epoch'],event['sensor']
    idx=slot_index(case,fam,epoch,sensor)
    rec=case[fam] if fam=='O' else case[fam][epoch]
    old=rec[idx]
    if case['case_sha256']!=event['prior_case_sha256']:
        raise Corrupt('PRIOR_CASE_MISMATCH')
    op=event['payload']
    if type(op)!=dict or op.get('sensor')!=sensor:raise Refusal('INVALID_OP_PAYLOAD')
    if event['action'] not in ('CORRECT','WITHDRAW','RETURN'):raise Refusal('INVALID_EVENT_ACTION')
    if event['action']=='WITHDRAW':
        if old['status']=='UNAVAILABLE' or op['status']!='UNAVAILABLE':raise Refusal('INVALID_WITHDRAWAL')
    elif event['action']=='RETURN':
        if old['status']!='UNAVAILABLE' or op['status']=='UNAVAILABLE':raise Refusal('INVALID_RETURN')
    elif old['status']=='UNAVAILABLE' or op['status']=='UNAVAILABLE':
        raise Refusal('CORRECT_ONLY_ACTIVE_OR_MISSING')
    if op==old:raise Refusal('NO_OP_SOURCE_EVENT')
    nxt=copy.deepcopy(case)
    r=nxt[fam] if fam=='O' else nxt[fam][epoch]
    r[idx]=copy.deepcopy(op)
    nxt['case_sha256']=model.sha({k:v for k,v in nxt.items() if k!='case_sha256'})
    model.validate(nxt)
    if nxt['case_sha256']!=event['after_case_sha256']:raise Corrupt('AFTER_CASE_MISMATCH')
    return nxt

def make_event(case, generation, previous_head, event_id, family, epoch, sensor, action, payload):
    if type(event_id)!=str or not EVENT_ID.fullmatch(event_id):raise Refusal('INVALID_EVENT_ID')
    if action not in ('CORRECT','WITHDRAW','RETURN'):raise Refusal('INVALID_EVENT_ACTION')
    idx=slot_index(case,family,epoch,sensor)
    old=(case[family] if family=='O' else case[family][epoch])[idx]
    if action=='WITHDRAW':
        from ffbbp import n29_variable_hgco as n29
        payload=n29.make_op(family,epoch,sensor,'UNAVAILABLE')
    if type(payload)!=dict:raise Refusal('MISSING_CORRECTION_PAYLOAD')
    proposed={'generation':generation,'event_id':event_id,'family':family,'epoch':epoch,
              'sensor':sensor,'action':action,'payload':copy.deepcopy(payload),
              'prior_case_sha256':case['case_sha256'],
              'after_case_sha256':'UNCOMPUTED','previous_head':previous_head}
    # Derive new case identity without accepting a source-supplied after digest.
    if old==payload:raise Refusal('NO_OP_SOURCE_EVENT')
    new=copy.deepcopy(case)
    (new[family] if family=='O' else new[family][epoch])[idx]=copy.deepcopy(payload)
    new['case_sha256']=model.sha({k:v for k,v in new.items() if k!='case_sha256'})
    proposed['after_case_sha256']=new['case_sha256']
    assert apply_event(case,proposed)['case_sha256']==new['case_sha256']
    return proposed

def stable_rows(joint):
    for (s0,s1,d0,d1,a0,a1),p in sorted(joint.items()):
        yield json_bytes([list(s0),list(s1),d0,d1,a0,a1,float(p).hex()])+b'\n'

def serialize_joint(joint):
    data=b''.join(stable_rows(joint))
    if abs(math.fsum(joint.values())-1)>2e-11:raise Refusal('JOINT_NOT_NORMALIZED')
    return gzip.compress(data,compresslevel=6,mtime=0),sha(data),len(joint)

def read_joint(z, expected_sha, expected_rows):
    if type(z) is not bytes or len(z)>100_000_000:raise Corrupt('JOINT_ARCHIVE_SIZE')
    try:
        raw=gzip.decompress(z)
        if len(raw)>100_000_000 or sha(raw)!=expected_sha:raise Corrupt('JOINT_HASH')
        out={}
        for line in raw.splitlines():
            a=json.loads(line)
            if type(a)!=list or len(a)!=7:raise Corrupt('JOINT_COORDINATE_SCHEMA')
            s0,s1,d0,d1,o0,o1,v=a
            if any(type(x)!=int for x in s0+s1) or len(s0)!=6 or len(s1)!=6 or type(d0)!=int or type(d1)!=int or type(o0)!=str or type(o1)!=str or type(v)!=str:
                raise Corrupt('JOINT_COORDINATE_TYPE')
            p=float.fromhex(v)
            if not math.isfinite(p) or p<0:raise Corrupt('JOINT_COORDINATE_VALUE')
            key=(tuple(s0),tuple(s1),d0,d1,o0,o1)
            if key in out:raise Corrupt('DUPLICATE_JOINT_COORDINATE')
            out[key]=p
        if len(out)!=expected_rows:raise Corrupt('JOINT_COORDINATE_COUNT')
        if b''.join(stable_rows(out))!=raw:raise Corrupt('JOINT_NONCANONICAL')
        if abs(math.fsum(out.values())-1)>2e-11:raise Corrupt('JOINT_NORMALIZER')
        return out
    except Corrupt:raise
    except (ValueError,TypeError,OSError,EOFError,OverflowError) as exc:raise Corrupt('JOINT_DECODE_FAILED') from exc


def _connect(path,readonly=False):
    if readonly:
        con=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None)
        con.execute('PRAGMA query_only=ON')
    else:
        con=sqlite3.connect(str(path),isolation_level=None,timeout=15)
        con.execute('PRAGMA journal_mode=WAL')
        con.execute('PRAGMA synchronous=FULL')
        con.execute('PRAGMA busy_timeout=15000')
    return con

def replay(con):
    row=con.execute('SELECT schema,source_gen,source_head,active_case_sha,baseline_json,baseline_sha,model_sha,profile_sha,descriptor_json FROM source_meta WHERE id=1').fetchone()
    if row is None:raise Corrupt('MISSING_META')
    schema,gen,head,case_sha,base_json,base_sha,model_sha,profile_sha,desc_json=row
    if schema!=SCHEMA or type(gen)!=int or gen<0 or model_sha!=model.model_digest() or profile_sha!=model.profile().identity:raise Corrupt('MODEL_OR_SCHEMA_MISMATCH')
    if sha(base_json.encode())!=base_sha:raise Corrupt('BASELINE_BYTES_MISMATCH')
    try:
        case=json.loads(base_json)
        if json_bytes(case)!=base_json.encode():raise Corrupt('BASELINE_NOT_CANONICAL')
        if source_descriptor(case)!=json.loads(desc_json):raise Corrupt('SOURCE_DESCRIPTOR_MISMATCH')
    except (ValueError,TypeError,KeyError) as e:raise Corrupt('BASELINE_INVALID') from e
    previous=digest({'schema':SCHEMA,'source_base_sha256':base_sha,'model_sha256':model_sha,'profile_sha256':profile_sha})
    count=0;seen=set()
    for g,eid,body_json,event_sha in con.execute('SELECT generation,event_id,body_json,event_sha FROM source_events ORDER BY generation'):
        if g!=count+1 or eid in seen or type(eid)!=str or not EVENT_ID.fullmatch(eid):raise Corrupt('SOURCE_EVENT_SEQUENCE')
        if json_bytes(json.loads(body_json))!=body_json.encode():raise Corrupt('NONCANONICAL_EVENT')
        body=json.loads(body_json)
        if body['event_id']!=eid or body['generation']!=g or body['previous_head']!=previous or event_sha!=digest({'schema':SCHEMA,'event':body}):
            raise Corrupt('SOURCE_EVENT_HASH_CHAIN')
        case=apply_event(case,body)
        seen.add(eid);count+=1;previous=event_sha
    if count!=gen or head!=previous or case_sha!=case['case_sha256']:raise Corrupt('SOURCE_HEAD_MISMATCH')
    return case,{'schema':SCHEMA,'source_generation':gen,'source_head':head,'case_sha256':case_sha,
                 'model_sha256':model_sha,'profile_sha256':profile_sha,'claim':'SOFT_ONLY','programme_release':DENIAL}


def _receipt(record):
    return digest({'schema':SCHEMA,'snapshot':record})

class Transaction:
    def __init__(self,path):
        self.path=Path(path)
        if not self.path.is_file():raise Refusal('JOURNAL_MISSING')
        self.db=_connect(self.path)
        replay(self.db)
    @classmethod
    def initialize(cls,path,case):
        p=Path(path)
        if p.exists() or p.is_symlink():raise Refusal('DATABASE_EXISTS')
        p.parent.mkdir(parents=True,exist_ok=True)
        raw=canonical_case(case);source_sha=sha(raw)
        descriptor=source_descriptor(case)
        model_sha=model.model_digest();profile_sha=model.profile().identity
        head=digest({'schema':SCHEMA,'source_base_sha256':source_sha,'model_sha256':model_sha,'profile_sha256':profile_sha})
        db=_connect(p)
        try:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE source_meta (id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,source_gen INTEGER NOT NULL,source_head TEXT NOT NULL,active_case_sha TEXT NOT NULL,baseline_json TEXT NOT NULL,baseline_sha TEXT NOT NULL,model_sha TEXT NOT NULL,profile_sha TEXT NOT NULL,descriptor_json TEXT NOT NULL)')
            db.execute('CREATE TABLE source_events (generation INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,body_json TEXT NOT NULL,event_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE joint_snapshots (source_gen INTEGER PRIMARY KEY,source_head TEXT NOT NULL,case_sha TEXT NOT NULL,result_json TEXT NOT NULL,review_json TEXT NOT NULL,joint_gzip BLOB NOT NULL,joint_sha TEXT NOT NULL,joint_rows INTEGER NOT NULL,previous_receipt_sha TEXT,receipt_sha TEXT UNIQUE NOT NULL)')
            db.execute('INSERT INTO source_meta VALUES (1,?,?,?,?,?,?,?,?,?)',(SCHEMA,0,head,case['case_sha256'],raw.decode(),source_sha,model_sha,profile_sha,json_bytes(descriptor).decode()))
            db.execute('COMMIT')
        except Exception:
            if db.in_transaction:db.execute('ROLLBACK')
            db.close();raise
        db.close()
        return cls(p)
    def close(self):self.db.close()
    def snapshot(self):return replay(self.db)
    def anchor(self):
        case,t=self.snapshot()
        return {**t,'source_descriptor_sha256':sha(json_bytes(source_descriptor(json.loads(self.db.execute('SELECT baseline_json FROM source_meta WHERE id=1').fetchone()[0])))),
                'current_receipt_sha256':self._current_receipt(),'external_administration':False}
    def _current_receipt(self):
        row=self.db.execute('SELECT receipt_sha FROM joint_snapshots ORDER BY source_gen DESC LIMIT 1').fetchone()
        return row[0] if row else None
    def correct(self,event_id,family,epoch,sensor,action,payload,expected):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            case,token=replay(self.db)
            if type(expected)!=dict or any(expected.get(k)!=token[k] for k in ('source_generation','source_head','case_sha256')):raise Stale('STALE_REVISION')
            if self.db.execute('SELECT 1 FROM source_events WHERE event_id=?',(event_id,)).fetchone():raise Refusal('DUPLICATE_EVENT_ID')
            event=make_event(case,token['source_generation']+1,token['source_head'],event_id,family,epoch,sensor,action,payload)
            h=digest({'schema':SCHEMA,'event':event})
            self.db.execute('INSERT INTO source_events VALUES (?,?,?,?)',(event['generation'],event_id,json_bytes(event).decode(),h))
            self.db.execute('UPDATE source_meta SET source_gen=?,source_head=?,active_case_sha=? WHERE id=1',(event['generation'],h,event['after_case_sha256']))
            self.db.execute('COMMIT')
            return self.snapshot()[1]
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
    def prepare(self,expected):
        case,token=self.snapshot()
        if type(expected)!=dict or any(expected.get(k)!=token[k] for k in ('source_generation','source_head','case_sha256')):raise Stale('STALE_PREPARED_REQUEST')
        result,joint=model.run(case)
        review=independent.review(case,result,joint)
        z,jsha,rows=serialize_joint(joint)
        return {'source_generation':token['source_generation'],'source_head':token['source_head'],
                'case_sha256':case['case_sha256'],'report':result,'review':review,
                'joint_gzip':z,'joint_sha256':jsha,'joint_rows':rows}
    def commit(self,prepared,crash_before_commit=False):
        if type(prepared)!=dict:raise Refusal('INVALID_PREPARED')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            case,tok=replay(self.db)
            if any(prepared.get(k)!=tok[k2] for k,k2 in (('source_generation','source_generation'),('source_head','source_head'),('case_sha256','case_sha256'))):
                raise Stale('STALE_PREPARED_POSTERIOR')
            g=tok['source_generation']
            if self.db.execute('SELECT 1 FROM joint_snapshots WHERE source_gen=?',(g,)).fetchone():raise Refusal('ALREADY_COMMITTED')
            # Trusted broker re-executes the source computation. The producer's own
            # stored report, coordinates, and reviewer flag alone are never trusted.
            native,joint=model.run(case)
            z,h,n=serialize_joint(joint)
            if (prepared['report']!=native or prepared['joint_sha256']!=h or prepared['joint_rows']!=n or prepared['joint_gzip']!=z):
                raise Refusal('PREPARED_FULL_JOINT_CHANGED')
            independently_reviewed=independent.review(case,native,joint)
            if prepared['review']!=independently_reviewed:raise Refusal('PREPARED_INDEPENDENT_REVIEW_CHANGED')
            prior=self._current_receipt()
            record={'source_gen':g,'source_head':tok['source_head'],'case_sha':case['case_sha256'],
                    'result_sha':digest(native),'review_sha':digest(independently_reviewed),
                    'joint_sha':h,'joint_rows':n,'prev_receipt_sha':prior,
                    'claim':'SOFT_ONLY','programme_release':DENIAL}
            rec=_receipt(record)
            self.db.execute('INSERT INTO joint_snapshots VALUES (?,?,?,?,?,?,?,?,?,?)',
                            (g,tok['source_head'],case['case_sha256'],json_bytes(native).decode(),json_bytes(independently_reviewed).decode(),z,h,n,prior,rec))
            if crash_before_commit:raise Refusal('SIMULATED_CRASH_ROLLBACK')
            self.db.execute('COMMIT')
            return {**record,'receipt_sha256':rec}
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
    def run(self,expected):return self.commit(self.prepare(expected))
    def inspect(self,source_generation=None):
        case,tok=self.snapshot()
        if source_generation is None:source_generation=tok['source_generation']
        if type(source_generation)!=int or source_generation<0 or source_generation>tok['source_generation']:
            raise Refusal('INVALID_REVISION')
        row=self.db.execute('SELECT source_head,case_sha,result_json,review_json,joint_sha,joint_rows,receipt_sha FROM joint_snapshots WHERE source_gen=?',(source_generation,)).fetchone()
        if row is None:
            return {'schema':SCHEMA,'requested_generation':source_generation,'current_generation':tok['source_generation'],
                    'status':'SOURCE_REVISION_UNVERIFIED' if source_generation==tok['source_generation'] else 'NO_COMMITTED_POSTERIOR',
                    'claim':'ABSTAIN','programme_release':DENIAL}
        head,csha,result,review,jsha,n,rec=row
        return {'schema':SCHEMA,'requested_generation':source_generation,'current_generation':tok['source_generation'],
                'status':'COMMITTED_CURRENT_SYNTHETIC' if source_generation==tok['source_generation'] else 'SUPERSEDED_NOT_CURRENT',
                'source_head':head,'case_sha256':csha,'receipt_sha256':rec,'joint_sha256':jsha,'joint_rows':n,
                'result':json.loads(result),'independent_review':json.loads(review),
                'claim':'SOFT_ONLY' if source_generation==tok['source_generation'] else 'HISTORICAL_ONLY',
                'programme_release':DENIAL}
