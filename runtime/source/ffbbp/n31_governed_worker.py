"""N31 private synthetic source/worker governance extension to immutable N30.

Signed, source-bound raw changes and version-fenced worker proposals use one SQLite
transaction per lifecycle transition. Trust-root public keys and expected current
head are supplied externally; keys in test fixtures are NOT real-world credentials.
No process isolation, clock attestation, privileged sandbox, physical calibration,
or externally trusted licensing/authority is claimed.
"""
from __future__ import annotations
import copy
import hashlib
import json
import resource
import sqlite3
import time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from ffbbp import n30_durable_replay as n30

SCHEMA = 'FFBBP_N31_GOVERNED_TWO_EPOCH_SYNTHETIC_V1'
ROOT_SCHEMA = 'FFBBP_N31_EXTERNAL_TRUST_ROOT_V1'
GENESIS_PREFIX = 'FFBBP_N31_GOV_GENESIS:'
EVENT_PREFIX = 'FFBBP_N31_GOV_EVENT:'
ALLOWED_TYPES = ('SOURCE','GRANT','SUBMIT','CLAIM','CANCEL','COMMIT','INVALIDATE')
FIELDS = {
    'root': {'schema','classification','claim','model_sha256','coordinator_pub','source_keys'},
    'source': {'schema','source_id','model_sha256','event_id','slot','revision','action','op','physical_time','expected_generation','expected_head'},
    'grant': {'schema','role','grant_id','model_sha256','worker_pub','generation','head','case_sha256','cpu_budget_ns','wall_budget_ns','rss_budget_kib','expires_unix_ns'},
    'proposal': {'schema','job_id','grant_id','role','generation','head','case_sha256'},
    'claim': {'schema','job_id','grant_id','generation','head','attempt'},
    'cancel': {'schema','job_id','reason'},
    'result': {'schema','job_id','generation','head','prepared_sha256','measurements','claim'},
}
def _exact(obj, shape):
    if type(obj)!=dict or set(obj)!=FIELDS[shape]:raise Refusal('unknown or missing '+shape+' authorization field')


class Refusal(n30.Refusal): pass
class Corrupt(n30.JournalCorrupt): pass
class Stale(n30.StaleGeneration): pass

def canonical(x): return n30.canonical(x)
def hash_bytes(b): return hashlib.sha256(b).hexdigest()
def digest(x): return hash_bytes(canonical(x).encode('utf8'))
def sign_message(private_key,message):
    return private_key.sign(canonical(message).encode('utf8')).hex()
def verify_signature(pub_hex,message,sig):
    if type(pub_hex)!=str or type(sig)!=str or len(pub_hex)!=64 or len(sig)!=128:
        raise Refusal('malformed Ed25519 key or signature')
    try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex)).verify(bytes.fromhex(sig),canonical(message).encode('utf8'))
    except (InvalidSignature,ValueError,TypeError) as exc: raise Refusal('source/worker/coordinator signature mismatch') from exc

def _root_check(root):
    _exact(root,'root')
    if root.get('schema')!=ROOT_SCHEMA or root.get('classification')!='PRIVATE' or root.get('claim')!='SOFT_ONLY':
        raise Refusal('unsupported external trust-root identity')
    if root.get('model_sha256')!=n30.n29.model_digest():raise Refusal('wrong model trust root')
    if type(root.get('coordinator_pub'))!=str or len(root['coordinator_pub'])!=64:raise Refusal('missing coordinator key')
    sources=root.get('source_keys')
    if type(sources)!=dict or not sources:raise Refusal('missing source authorities')
    for source_id,v in sources.items():
        if type(v)!=dict or set(v)!={'pub','slots'}:raise Refusal('source registry unexpected field')
        if type(source_id)!=str or type(v)!=dict or len(v.get('pub',''))!=64 or type(v.get('slots'))!=list or not v['slots'] or not set(v['slots']) <= {n30.slot_name(*s) for s in n30.SLOTS}:
            raise Refusal('invalid source registry and scope')
    return digest(root)

def _gov_event_hash(seq,kind,body,parent):
    return hash_bytes((EVENT_PREFIX+canonical({'seq':seq,'kind':kind,'body':body,'previous':parent})).encode('utf8'))

def _transition(st,kind,body,strict=True):
    """Replay job state without reading mutable materialized job rows."""
    jobs=st['jobs']; grants=st['grants']
    if kind=='SOURCE':
        assert body['n30_generation'] not in st['sources']
        st['sources'][body['n30_generation']]=body
    elif kind=='GRANT':
        grant=body['grant'];gid=grant['grant_id']
        assert gid not in grants and gid not in jobs
        grants[gid]=grant
    elif kind=='SUBMIT':
        proposal=body['proposal'];jid=proposal['job_id'];gid=proposal['grant_id']
        assert jid not in jobs and gid in grants and gid==jid
        jobs[jid]={'status':'PENDING','grant_id':gid,'generation':proposal['generation'],
                   'head':proposal['head'],'case_sha256':proposal['case_sha256'],'proposal':proposal}
    elif kind=='CLAIM':
        j=jobs[body['job_id']];assert j['status']=='PENDING'
        j['status']='CLAIMED';j['claim']=body['claim']
    elif kind=='CANCEL':
        j=jobs[body['job_id']];assert j['status'] in ('PENDING','CLAIMED')
        j['status']='CANCELLED'
    elif kind=='INVALIDATE':
        j=jobs[body['job_id']];assert j['status'] in ('PENDING','CLAIMED')
        j['status']='STALE'
    elif kind=='COMMIT':
        j=jobs[body['job_id']];assert j['status']=='CLAIMED'
        j['status']='COMMITTED';j['commit']=body
    else: raise Corrupt('unknown audit kind')

class GovernedJournal:
    """One N30 SQLite journal and one signed, externally rooted audit chain."""
    def __init__(self,path,trust_root,external_anchor=None):
        self.root=copy.deepcopy(trust_root)
        self.root_sha=_root_check(self.root)
        self.journal=n30.RevisionJournal(path)
        self.db=self.journal.db
        try:self.verify(external_anchor)
        except Exception:
            self.close();raise

    @classmethod
    def initialize(cls,path,baseline,trust_root):
        root_sha=_root_check(trust_root)
        journal=n30.RevisionJournal.initialize(path,baseline)
        db=journal.db
        try:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE n31_governance_meta (id INTEGER PRIMARY KEY CHECK(id=1), schema TEXT NOT NULL, root_json TEXT NOT NULL, root_sha TEXT NOT NULL, seq INTEGER NOT NULL, head TEXT NOT NULL)')
            db.execute('CREATE TABLE n31_governance_events (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, body_json TEXT NOT NULL, previous_head TEXT NOT NULL, event_sha TEXT NOT NULL)')
            root_json=canonical(trust_root)
            genesis=hash_bytes((GENESIS_PREFIX+root_sha+':'+journal.snapshot()[1]['head']).encode('utf8'))
            db.execute('INSERT INTO n31_governance_meta VALUES(1,?,?,?,?,?)',(SCHEMA,root_json,root_sha,0,genesis))
            db.execute('COMMIT')
        except Exception:
            if db.in_transaction:db.execute('ROLLBACK')
            journal.close();raise
        journal.close()
        return cls(path,trust_root)

    def close(self):self.journal.close()
    def _append(self,kind,body):
        row=self.db.execute('SELECT seq,head FROM n31_governance_meta WHERE id=1').fetchone()
        seq,previous=row;seq+=1
        event_sha=_gov_event_hash(seq,kind,body,previous)
        self.db.execute('INSERT INTO n31_governance_events VALUES(?,?,?,?,?)',(seq,kind,canonical(body),previous,event_sha))
        self.db.execute('UPDATE n31_governance_meta SET seq=?,head=? WHERE id=1',(seq,event_sha))
        return event_sha

    def verify(self,external_anchor=None):
        """Revalidate entire N30 chain, every source signature and every job lifecycle."""
        case,token=self.journal.snapshot()
        meta=self.db.execute('SELECT schema,root_json,root_sha,seq,head FROM n31_governance_meta WHERE id=1').fetchone()
        if meta is None:raise Corrupt('missing governance chain')
        schema,root_json,root_sha,seq,head=meta
        if schema!=SCHEMA or root_json!=canonical(self.root) or root_sha!=self.root_sha:raise Corrupt('external governance trust root mismatches DB')
        genesis=hash_bytes((GENESIS_PREFIX+self.root_sha+':'+self._initial_n30_head()).encode('utf8'))
        previous=genesis
        records=self.db.execute('SELECT seq,kind,body_json,previous_head,event_sha FROM n31_governance_events ORDER BY seq').fetchall()
        if len(records)!=seq:raise Corrupt('governance audit count gap')
        state={'jobs':{},'grants':{},'sources':{}}
        receipt_commits={}
        for i,(n,kind,raw,prior,checksum) in enumerate(records,1):
            if n!=i or kind not in ALLOWED_TYPES or raw!=canonical(json.loads(raw)) or prior!=previous or checksum!=_gov_event_hash(n,kind,json.loads(raw),prior):raise Corrupt('governance hash chain or canonical event changed')
            body=json.loads(raw)
            try:
                if kind=='SOURCE':
                    msg=body['message'];_exact(msg,'source');source=msg['source_id'];registry=self.root['source_keys'][source]
                    if msg['slot'] not in registry['slots'] or msg['schema']!='N31_SOURCE_EVENT_V1':raise Refusal('source lacks slot authority')
                    verify_signature(registry['pub'],msg,body['signature'])
                    # Each signed source commitment must map to one unique N30 event.
                    row=self.db.execute('SELECT event_id,slot,revision,action,payload_json,previous_head,event_sha,after_case_sha FROM journal_events WHERE gen=?',(body['n30_generation'],)).fetchone()
                    if row is None:raise Corrupt('source commit has no actual N30 revision')
                    event_id,slot,rev,act,payload,prior_n30,checksum_n30,case_sha=row
                    if not (body['n30_event_sha']==checksum_n30 and msg['event_id']==event_id and msg['slot']==slot and msg['revision']==rev and msg['action']==act and msg['op']==(None if payload is None else json.loads(payload)) and msg['expected_head']==prior_n30 and msg['expected_generation']==body['n30_generation']-1 and body['case_sha256']==case_sha):
                        raise Corrupt('source envelope is not actual N30 journal source')
                elif kind=='GRANT':
                    g=body['grant'];_exact(g,'grant')
                    if len(g.get('worker_pub',''))!=64 or type(g.get('expires_unix_ns'))!=int or g['expires_unix_ns']<=0:raise Refusal('bad worker identity or expiration')
                    if g['schema']!='N31_TYPED_WORKER_GRANT_V1' or g['role']!='POSTERIOR_REPLAY' or g['model_sha256']!=n30.n29.model_digest() or not (0<g['cpu_budget_ns']<=10**12) or not (0<g['wall_budget_ns']<=10**12) or not (0<g['rss_budget_kib']<=2**32):raise Refusal('unsupported worker grant')
                    verify_signature(self.root['coordinator_pub'],g,body['signature'])
                elif kind in ('SUBMIT','CLAIM','COMMIT'):
                    grant=state['grants'][body.get('proposal',body.get('claim',body)).get('grant_id',body.get('job_id'))]
                    message=body.get('proposal',body.get('claim',body.get('worker_result')))
                    _exact(message,{'SUBMIT':'proposal','CLAIM':'claim','COMMIT':'result'}[kind])
                    if kind=='SUBMIT' and (message['grant_id']!=grant['grant_id'] or message['role']!='POSTERIOR_REPLAY' or any(message[k]!=grant[k] for k in ('generation','head','case_sha256'))):raise Refusal('proposal violates grant')
                    if kind=='CLAIM' and (message['grant_id']!=grant['grant_id'] or message['attempt']!=1 or message['generation']!=grant['generation'] or message['head']!=grant['head']):raise Refusal('claim violates grant')
                    if kind=='COMMIT' and (message['job_id']!=grant['grant_id'] or message['generation']!=grant['generation'] or message['head']!=grant['head'] or message['claim']!='SOFT_ONLY' or body['source_head']!=message['head'] or body['generation']!=message['generation'] or len(message['prepared_sha256'])!=64 or message['measurements'].keys()!={'wall_ns','cpu_ns','max_rss_kib','pre_rss_kib'}):raise Refusal('committed worker result inconsistent')
                    verify_signature(grant['worker_pub'],message,body.get('signature',body.get('worker_signature')))
                elif kind=='CANCEL':
                    _exact(body['message'],'cancel')
                    verify_signature(self.root['coordinator_pub'],body['message'],body['signature'])
                    if body['message']['job_id']!=body['job_id']:raise Refusal('cancellation wrong job')
                elif kind=='INVALIDATE':
                    if body['new_generation']<=state['jobs'][body['job_id']]['generation']:raise Refusal('not stale')
                _transition(state,kind,body)
                if kind=='COMMIT':receipt_commits[body['generation']]=body
            except (KeyError,AssertionError,TypeError,ValueError) as exc:
                raise Corrupt('invalid governance event or signature '+kind) from exc
            previous=checksum
        if previous!=head:raise Corrupt('governance head mismatch')
        n30_generations={row[0] for row in self.db.execute('SELECT gen FROM journal_events')}
        if set(state['sources'])!=n30_generations:raise Corrupt('unsigned N30 source update or missing source commitment')
        for generation,head0,case_sha,report,oracle,joint_sha,rsha in self.db.execute('SELECT * FROM verified_receipts'):
            if generation not in receipt_commits or receipt_commits[generation]['receipt_sha256']!=rsha or receipt_commits[generation]['source_head']!=head0:
                raise Corrupt('unaccounted verified receipt')
        if external_anchor is not None:
            anchored={'root_sha256':root_sha,'governance_seq':seq,'governance_head':head,'source_generation':token['generation'],'source_head':token['head'],'case_sha256':token['case_sha256']}
            if not isinstance(external_anchor,dict) or any(external_anchor.get(k)!=v for k,v in anchored.items()):raise Corrupt('externally pinned governance/source head mismatch')
        return {'schema':SCHEMA,'root_sha256':root_sha,'governance_seq':seq,'governance_head':head,
                'source_generation':token['generation'],'source_head':token['head'],'case_sha256':token['case_sha256'],
                'jobs':state['jobs'],'grants':state['grants'],'signed_sources':len(state['sources'])}

    def _initial_n30_head(self):
        meta=self.db.execute('SELECT baseline_sha,model_sha FROM journal_meta WHERE id=1').fetchone()
        return hash_bytes((n30.HEAD_PREFIX+meta[0]+':'+meta[1]).encode('utf8'))

    def anchor(self):
        v=self.verify()
        return {k:v[k] for k in ('root_sha256','governance_seq','governance_head','source_generation','source_head','case_sha256')}

    def accept_source(self,message,signature):
        _exact(message,'source')
        current=self.verify();source=message.get('source_id')
        if source not in self.root['source_keys'] or message.get('slot') not in self.root['source_keys'][source]['slots'] or message.get('schema')!='N31_SOURCE_EVENT_V1':raise Refusal('unregistered or unauthorized source')
        verify_signature(self.root['source_keys'][source]['pub'],message,signature)
        expected=self.journal.snapshot()[1]
        if message.get('model_sha256')!=n30.n29.model_digest() or message.get('expected_head')!=expected['head'] or message.get('expected_generation')!=expected['generation'] or message.get('physical_time')!=float(100+int(message['slot'].split(':')[1])):
            raise Stale('invalid model/clock or stale signed source event')
        event_id=message['event_id'];slot=message['slot'];rev=message['revision'];act=message['action'];op=message['op']
        if type(event_id)!=str or not n30.ID_PATTERN.fullmatch(event_id) or type(rev)!=int or act not in n30.ALLOWED:raise Refusal('bad source revision contract')
        n30._slot_tuple(slot)
        if rev!=expected['revisions'][slot]+1:raise Stale('source revision monotonicity violation')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            current=self.verify() # reread grants/jobs while holding writer transaction for atomic invalidation
            case,tok=n30._journal_state(self.db)
            if tok['head']!=expected['head'] or tok['generation']!=expected['generation']:raise Stale('source advanced during signature check')
            if self.db.execute('SELECT 1 FROM journal_events WHERE event_id=?',(event_id,)).fetchone():raise Refusal('duplicate source event id')
            before=tok['case_sha256'];payload=None if op is None else canonical(op)
            try:n30._apply(case,slot,act,op)
            except n30.Refusal as exc:raise Refusal('inherited N30 source contract rejected: '+str(exc)) from exc
            record={'gen':tok['generation']+1,'event_id':event_id,'slot':slot,'revision':rev,'action':act,'payload_json':payload,
                    'physical_time':message['physical_time'],'previous_head':tok['head'],'before_case_sha':before,'after_case_sha':case['case_sha256']}
            event_sha=n30._event_hash(record)
            self.db.execute('INSERT INTO journal_events VALUES (?,?,?,?,?,?,?,?,?,?,?)',(record['gen'],event_id,slot,rev,act,payload,record['physical_time'],tok['head'],event_sha,before,case['case_sha256']))
            self.db.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(record['gen'],event_sha))
            self._append('SOURCE',{'message':message,'signature':signature,'n30_generation':record['gen'],'n30_event_sha':event_sha,'case_sha256':case['case_sha256']})
            for jid,j in current['jobs'].items():
                if j['status'] in ('PENDING','CLAIMED'):
                    self._append('INVALIDATE',{'job_id':jid,'new_generation':record['gen'],'reason':'source-generation-changed'})
            self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return self.anchor()

    def grant(self,grant,signature):
        _exact(grant,'grant')
        cur=self.verify();t=self.journal.snapshot()[1]
        if grant.get('schema')!='N31_TYPED_WORKER_GRANT_V1' or grant.get('role')!='POSTERIOR_REPLAY' or grant.get('grant_id') in cur['grants'] or grant.get('generation')!=t['generation'] or grant.get('head')!=t['head'] or grant.get('case_sha256')!=t['case_sha256'] or grant.get('model_sha256')!=t['model_sha256'] or type(grant.get('expires_unix_ns'))!=int or grant['expires_unix_ns']<=time.time_ns():
            raise Refusal('invalid, expired, or stale worker authorization')
        for field in ('cpu_budget_ns','wall_budget_ns','rss_budget_kib'):
            if type(grant.get(field))!=int or grant[field]<=0:raise Refusal('invalid worker budget')
        verify_signature(self.root['coordinator_pub'],grant,signature)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify()
            if grant['grant_id'] in live['grants'] or live['source_head']!=grant['head']:raise Stale('grant overtaken')
            self._append('GRANT',{'grant':grant,'signature':signature});self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return self.anchor()

    def submit(self,proposal,signature):
        _exact(proposal,'proposal')
        s=self.verify();jid=proposal.get('job_id');g=s['grants'].get(jid)
        if g is None or proposal.get('schema')!='N31_WORKER_PROPOSAL_V1' or proposal.get('grant_id')!=jid or proposal.get('role')!='POSTERIOR_REPLAY' or any(proposal.get(k)!=g[k] for k in ('generation','head','case_sha256')) or g['expires_unix_ns']<=time.time_ns():raise Refusal('worker proposal outside typed grant')
        verify_signature(g['worker_pub'],proposal,signature)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify()
            if jid in live['jobs'] or live['source_head']!=proposal['head']:raise Stale('job proposal overtaken')
            self._append('SUBMIT',{'proposal':proposal,'signature':signature});self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return self.anchor()

    def claim(self,claim,signature):
        _exact(claim,'claim')
        s=self.verify();j=s['jobs'].get(claim.get('job_id'));g=s['grants'].get(claim.get('grant_id'))
        if j is None or g is None or j['status']!='PENDING' or claim.get('schema')!='N31_WORKER_CLAIM_V1' or claim['job_id']!=claim['grant_id'] or g['expires_unix_ns']<=time.time_ns() or claim.get('generation')!=s['source_generation'] or claim.get('head')!=s['source_head']:raise Stale('cannot claim stale, expired or nonpending job')
        verify_signature(g['worker_pub'],claim,signature)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify()
            if live['jobs'][claim['job_id']]['status']!='PENDING' or live['source_head']!=claim['head']:raise Stale('claim overtaken')
            self._append('CLAIM',{'job_id':claim['job_id'],'claim':claim,'signature':signature});self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return self.anchor()

    def cancel(self,request,signature):
        _exact(request,'cancel')
        s=self.verify();j=s['jobs'].get(request.get('job_id'))
        if j is None or j['status'] not in ('PENDING','CLAIMED') or request.get('schema')!='N31_COORDINATOR_CANCEL_V1':raise Refusal('nothing cancellable')
        verify_signature(self.root['coordinator_pub'],request,signature)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify()
            if live['jobs'][request['job_id']]['status'] not in ('PENDING','CLAIMED'):raise Refusal('cancel overtaken')
            self._append('CANCEL',{'job_id':request['job_id'],'message':request,'signature':signature});self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return self.anchor()

    def compute_measured(self,job_id):
        """CPU/wall/RSS measurements are self-reported local process telemetry, not attested."""
        s=self.verify();j=s['jobs'].get(job_id);g=s['grants'].get(job_id)
        if j is None or j['status']!='CLAIMED' or s['source_generation']!=j['generation'] or s['source_head']!=j['head'] or g['expires_unix_ns']<=time.time_ns():raise Stale('cancelled or stale worker cannot compute')
        t0=time.monotonic_ns();cpu0=time.process_time_ns();rss0=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        prepared=self.journal.prepare_verified(self.journal.snapshot()[1])
        measurements={'wall_ns':time.monotonic_ns()-t0,'cpu_ns':time.process_time_ns()-cpu0,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'pre_rss_kib':rss0}
        return prepared,measurements

    def commit_result(self,job_id,prepared,measurements,worker_result,signature):
        _exact(worker_result,'result')
        s=self.verify();j=s['jobs'].get(job_id);g=s['grants'].get(job_id)
        if j is None or j['status']!='CLAIMED' or g['expires_unix_ns']<=time.time_ns():raise Stale('cancelled, consumed or expired job')
        if s['source_generation']!=j['generation'] or s['source_head']!=j['head'] or s['case_sha256']!=j['case_sha256']:raise Stale('worker source revision superseded')
        if type(measurements)!=dict or any(type(measurements.get(k))!=int or measurements[k]<0 for k in ('wall_ns','cpu_ns','max_rss_kib','pre_rss_kib')):
            raise Refusal('invalid resource receipt')
        if any(measurements[k]>g[budget] for k,budget in (('wall_ns','wall_budget_ns'),('cpu_ns','cpu_budget_ns'),('max_rss_kib','rss_budget_kib'))):raise Refusal('resource budget exceeded')
        if worker_result.get('schema')!='N31_SIGNED_WORKER_RESULT_V1' or worker_result.get('job_id')!=job_id or worker_result.get('generation')!=j['generation'] or worker_result.get('head')!=j['head'] or worker_result.get('prepared_sha256')!=digest(prepared) or worker_result.get('measurements')!=measurements or worker_result.get('claim')!='SOFT_ONLY':raise Refusal('worker result not bound to source/proposal/resource receipt')
        verify_signature(g['worker_pub'],worker_result,signature)
        checked=self.journal.prepare_verified(self.journal.snapshot()[1])
        if canonical(checked)!=canonical(prepared):raise Refusal('forged worker inference or oracle result')
        tok=self.journal.snapshot()[1]
        core={'generation':tok['generation'],'head':tok['head'],'case_sha':tok['case_sha256'],'report_json':canonical(prepared['report']),
              'oracle_json':canonical(prepared['review']),'joint_sha':prepared['joint_sha']}
        rsha=digest(core)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify()
            if live['jobs'][job_id]['status']!='CLAIMED' or live['source_head']!=tok['head']:raise Stale('worker cancelled or generation changed during computation')
            _,fresh=n30._journal_state(self.db)
            if fresh['head']!=tok['head'] or fresh['generation']!=tok['generation']:raise Stale('generation advanced before receipt commit')
            row=self.db.execute('SELECT receipt_sha FROM verified_receipts WHERE generation=?',(tok['generation'],)).fetchone()
            if row is not None:raise Refusal('generation already committed by another worker')
            self.db.execute('INSERT INTO verified_receipts VALUES (?,?,?,?,?,?,?)',(
                tok['generation'],tok['head'],tok['case_sha256'],core['report_json'],core['oracle_json'],prepared['joint_sha'],rsha))
            self._append('COMMIT',{'job_id':job_id,'grant_id':job_id,'generation':tok['generation'],'source_head':tok['head'],'receipt_sha256':rsha,
                                 'worker_result':worker_result,'worker_signature':signature})
            self.db.execute('COMMIT')
        except Exception:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return {'schema':'N31_GOVERNED_POSTERIOR_RECEIPT_V1','generation':tok['generation'],'head':tok['head'],
                'receipt_sha256':rsha,'governance':self.anchor(),'claim':'SOFT_ONLY','result':'PASS_SCOPED_ONLY'}
