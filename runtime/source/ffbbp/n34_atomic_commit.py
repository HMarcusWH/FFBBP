"""N34 add-only atomic full-posterior retention for future *synthetic* N29/N31/N33 commits.

The N33 broker runs unchanged against N34GovernedJournal.  A complete and
canonical full joint, the prepared N30 report/review, a signed source/model/
work commitment and the N31 receipt/event are written in ONE SQLite transaction.
An independent reader must still verify all bytes, signatures and coordinates.

This does NOT extend N33's old signed journal, enroll a real instrument, pin a
trusted clock, or supply independently administered off-host custody.  All
private keys remain outside the database and outside shipped artifacts.
"""
from __future__ import annotations
import hashlib
import json
import math
import sqlite3
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30
from ffbbp import n31_governed_worker as n31

SCHEMA = 'FFBBP_N34_ATOMIC_FULL_POSTERIOR_V1'
ACTIVATION = 'FFBBP_N34_SIGNED_ACTIVATION_V1'
SNAPSHOT = 'FFBBP_N34_CANONICAL_FULL_JOINT_V1'
BINDING = 'FFBBP_N34_COMPLETE_POSTERIOR_COMMITMENT_V1'

class Refusal(n31.Refusal):pass

def _hexpub(private_key):
    return private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw).hex()

def _sha(raw):return hashlib.sha256(raw).hexdigest()

def _joint_snapshot(prepared,joint,token):
    if n30.RevisionJournal._joint_digest(joint)!=prepared['joint_sha']:
        raise Refusal('native complete joint differs from prepared receipt')
    entries=[]
    for k in sorted(joint,key=repr):
        p=joint[k]
        if type(p)!=float or not math.isfinite(p) or not p>0:
            raise Refusal('joint must have canonical positive finite IEEE-754 masses')
        if len(k)!=4 or len(k[0])!=6 or len(k[1])!=6:
            raise Refusal('unexpected complete N29 joint support')
        entries.append({'key':[list(k[0]),list(k[1]),k[2],k[3]],'prob_hex':p.hex()})
    if len(entries)!=prepared['report']['joint_size']:
        raise Refusal('full posterior support was truncated')
    return {'schema':SNAPSHOT,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'generation':token['generation'],'source_head':token['head'],
        'case_sha256':token['case_sha256'],'model_sha256':token['model_sha256'],
        'prepared':prepared,'joint':entries}

class N34GovernedJournal(n31.GovernedJournal):
    """Requires a root-matching coordinator key for writes; read via separate oracle."""
    def __init__(self,path,trust_root,coordinator_private,external_anchor=None,*,allow_unactivated=False):
        if _hexpub(coordinator_private)!=trust_root.get('coordinator_pub'):
            raise Refusal('coordinator private key not bound to pinned N31 trust root')
        self._coordinator_private=coordinator_private
        self.path=Path(path).resolve()
        super().__init__(path,trust_root,external_anchor)
        existing=self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='n34_activation'").fetchone()
        if not existing and not allow_unactivated:
            self.close()
            raise Refusal('N34 unactivated: legacy journal must be explicitly activated')
        if existing:
            # Read-only second algorithm is the entry gate for this scoped API.
            try:self.verify_independent(external_anchor=external_anchor)
            except BaseException:
                self.close()
                raise

    @classmethod
    def initialize(cls,path,baseline,trust_root,coordinator_private):
        original=n31.GovernedJournal.initialize(path,baseline,trust_root)
        original.close()
        obj=cls(path,trust_root,coordinator_private,allow_unactivated=True)
        obj.activate()
        return obj

    def activate(self):
        """Create a one-time signed activation and database guards.

        Existing N31 generations are historical, not backfilled with fabricated
        live commitments. The first new generation is activation_gen+1.
        """
        state=self.verify();_,tok=self.journal.snapshot()
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='n34_activation'").fetchone():
            raise Refusal('N34 already activated')
        if any(v['status'] in ('PENDING','CLAIMED') for v in state['jobs'].values()):
            raise Refusal('cannot activate while uncommitted jobs are outstanding')
        body={'schema':ACTIVATION,'classification':'PRIVATE','claim':'SOFT_ONLY',
              'model_sha256':tok['model_sha256'],'root_sha256':self.root_sha,
              'source_generation_at_activation':tok['generation'],
              'source_head_at_activation':tok['head'],
              'governance_seq_at_activation':state['governance_seq'],
              'governance_head_at_activation':state['governance_head'],
              'activation_generation':tok['generation']+1,
              'coordinator_pub':self.root['coordinator_pub'],
              'external_independent_custody':False}
        signature=n31.sign_message(self._coordinator_private,body)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify()
            if live['governance_head']!=state['governance_head'] or live['source_head']!=tok['head']:
                raise n31.Stale('activation overtaken')
            self.db.execute('CREATE TABLE n34_activation (id INTEGER PRIMARY KEY CHECK(id=1), payload_json TEXT NOT NULL, signature TEXT NOT NULL)')
            self.db.execute('CREATE TABLE n34_retained (generation INTEGER PRIMARY KEY, job_id TEXT NOT NULL UNIQUE, source_head TEXT NOT NULL, case_sha TEXT NOT NULL, joint_sha TEXT NOT NULL, receipt_sha TEXT NOT NULL, prepared_sha TEXT NOT NULL, report_json TEXT NOT NULL, oracle_json TEXT NOT NULL, full_snapshot_json TEXT NOT NULL, snapshot_sha TEXT NOT NULL, binding_json TEXT NOT NULL, binding_signature TEXT NOT NULL)')
            self.db.execute('INSERT INTO n34_activation VALUES(1,?,?)',(n31.canonical(body),signature))
            # A direct N31.commit_result on this database now fails. These are
            # guardrails against mistakes, not a protection from a privileged DB writer.
            self.db.execute('''CREATE TRIGGER n34_require_complete_receipt BEFORE INSERT ON verified_receipts
                WHEN NEW.generation >= (SELECT json_extract(payload_json,'$.activation_generation') FROM n34_activation WHERE id=1)
                BEGIN SELECT CASE WHEN NOT EXISTS (
                    SELECT 1 FROM n34_retained r WHERE r.generation=NEW.generation
                      AND r.source_head=NEW.head AND r.case_sha=NEW.case_sha
                      AND r.joint_sha=NEW.joint_sha AND r.receipt_sha=NEW.receipt_sha
                      AND r.report_json=NEW.report_json AND r.oracle_json=NEW.oracle_json
                ) THEN RAISE(ABORT,'N34_UNBOUND_VERIFIED_RECEIPT') END; END''')
            self.db.execute('''CREATE TRIGGER n34_require_complete_governance BEFORE INSERT ON n31_governance_events
                WHEN NEW.kind='COMMIT' AND json_extract(NEW.body_json,'$.generation') >=
                  (SELECT json_extract(payload_json,'$.activation_generation') FROM n34_activation WHERE id=1)
                BEGIN SELECT CASE WHEN NOT EXISTS (
                    SELECT 1 FROM n34_retained r
                    WHERE r.generation=json_extract(NEW.body_json,'$.generation')
                      AND r.job_id=json_extract(NEW.body_json,'$.job_id')
                      AND r.receipt_sha=json_extract(NEW.body_json,'$.receipt_sha256')
                ) THEN RAISE(ABORT,'N34_UNBOUND_GOVERNANCE_COMMIT') END; END''')
            for op in ('UPDATE','DELETE'):
                self.db.execute(f'''CREATE TRIGGER n34_no_{op.lower()}_retained BEFORE {op} ON n34_retained
                    BEGIN SELECT RAISE(ABORT,'N34_IMMUTABLE_RETAINED_COMMIT'); END''')
            self.db.execute('COMMIT')
        except BaseException:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return {'body':body,'signature':signature,'payload_sha256':n31.digest(body)}

    def verify_independent(self,external_anchor=None):
        from ffbbp_research_reference.n34_independent_commit_review import audit
        return audit(self.path,self.root,external_anchor or self.anchor(),self.activation_receipt())

    def activation_receipt(self):
        row=self.db.execute('SELECT payload_json,signature FROM n34_activation WHERE id=1').fetchone()
        if row is None or row[0]!=n31.canonical(json.loads(row[0])):
            raise Refusal('missing or noncanonical N34 activation')
        body=json.loads(row[0]);n31.verify_signature(self.root['coordinator_pub'],body,row[1])
        return {'body':body,'signature':row[1],'payload_sha256':n31.digest(body)}

    def commit_result(self,job_id,prepared,measurements,worker_result,signature,*,crash_before_commit=False):
        """N31-equivalent guarded commit plus full canonical posterior in ONE tx."""
        n31._exact(worker_result,'result')
        st=self.verify();job=st['jobs'].get(job_id);grant=st['grants'].get(job_id)
        if job is None or grant is None or job['status']!='CLAIMED':raise n31.Stale('job cancelled/consumed/missing')
        import time
        if grant['expires_unix_ns']<=time.time_ns():raise n31.Stale('grant expired')
        if any(st[k]!=job[z] for k,z in (('source_generation','generation'),('source_head','head'),('case_sha256','case_sha256'))):
            raise n31.Stale('superseded source generation')
        if type(measurements)!=dict or set(measurements)!={'wall_ns','cpu_ns','max_rss_kib','pre_rss_kib'} or any(type(v)!=int or v<0 for v in measurements.values()):
            raise Refusal('incomplete kernel resource receipt')
        if any(measurements[k]>grant[b] for k,b in (('wall_ns','wall_budget_ns'),('cpu_ns','cpu_budget_ns'),('max_rss_kib','rss_budget_kib'))):
            raise Refusal('resource budget exceeded')
        if (worker_result.get('schema')!='N31_SIGNED_WORKER_RESULT_V1' or worker_result.get('job_id')!=job_id
            or worker_result.get('generation')!=job['generation'] or worker_result.get('head')!=job['head']
            or worker_result.get('prepared_sha256')!=n31.digest(prepared)
            or worker_result.get('measurements')!=measurements or worker_result.get('claim')!='SOFT_ONLY'):
            raise Refusal('worker result not bound to prepared, grant and resources')
        n31.verify_signature(grant['worker_pub'],worker_result,signature)
        case,tok=self.journal.snapshot()
        checked=self.journal.prepare_verified(tok)
        if n31.canonical(checked)!=n31.canonical(prepared):raise Refusal('independently checked prepared output mismatch')
        report,joint=n29.run(case)
        if n31.canonical(report)!=n31.canonical(prepared['report']):raise Refusal('full posterior report mismatch')
        snapshot=_joint_snapshot(prepared,joint,tok)
        snapshot_json=n31.canonical(snapshot)
        snapshot_sha=_sha(snapshot_json.encode('utf8'))
        core={'generation':tok['generation'],'head':tok['head'],'case_sha':tok['case_sha256'],
              'report_json':n31.canonical(prepared['report']),'oracle_json':n31.canonical(prepared['review']),
              'joint_sha':prepared['joint_sha']}
        receipt_sha=n31.digest(core)
        body={'schema':BINDING,'classification':'PRIVATE','claim':'SOFT_ONLY',
              'job_id':job_id,'generation':tok['generation'],'source_head':tok['head'],
              'case_sha256':tok['case_sha256'],'model_sha256':tok['model_sha256'],
              'root_sha256':self.root_sha,'pre_governance_seq':st['governance_seq'],
              'pre_governance_head':st['governance_head'],
              'post_governance_seq':st['governance_seq']+1,
              'full_snapshot_sha256':snapshot_sha,'joint_sha256':prepared['joint_sha'],
              'prepared_sha256':n31.digest(prepared),'receipt_sha256':receipt_sha,
              'signed_worker_result_sha256':n31.digest(worker_result),
              'independent_off_host_custody':False}
        binding_json=n31.canonical(body)
        binding_sig=n31.sign_message(self._coordinator_private,body)
        row=(tok['generation'],job_id,tok['head'],tok['case_sha256'],prepared['joint_sha'],receipt_sha,
             body['prepared_sha256'],core['report_json'],core['oracle_json'],snapshot_json,snapshot_sha,binding_json,binding_sig)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify(); _,fresh=n30._journal_state(self.db)
            if (live['jobs'][job_id]['status']!='CLAIMED' or live['source_head']!=tok['head']
                or live['governance_seq']!=st['governance_seq'] or live['governance_head']!=st['governance_head']
                or any(fresh[k]!=tok[k] for k in ('generation','head','case_sha256'))):
                raise n31.Stale('posterior transaction overtaken')
            if self.db.execute('SELECT 1 FROM verified_receipts WHERE generation=?',(tok['generation'],)).fetchone():
                raise Refusal('generation already committed')
            self.db.execute('INSERT INTO n34_retained VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',row)
            self.db.execute('INSERT INTO verified_receipts VALUES(?,?,?,?,?,?,?)',(
                tok['generation'],tok['head'],tok['case_sha256'],core['report_json'],core['oracle_json'],prepared['joint_sha'],receipt_sha))
            self._append('COMMIT',{'job_id':job_id,'grant_id':job_id,'generation':tok['generation'],
                 'source_head':tok['head'],'receipt_sha256':receipt_sha,
                 'worker_result':worker_result,'worker_signature':signature})
            if crash_before_commit:
                raise Refusal('SIMULATED_CRASH_BEFORE_ATOMIC_COMMIT')
            self.db.execute('COMMIT')
        except BaseException:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        # A successful SQLite COMMIT is not yet a verified scientific result.
        # Failure of the separate read-only replayer returns an exception while
        # leaving the durable COMMIT intact for forensic/recovery review.
        independent=self.verify_independent()
        if independent.get('result')!='PASS_SCOPED_ONLY':
            raise Refusal('N34_POSTCOMMIT_INDEPENDENT_REVIEW_FAILED')
        return {'schema':'N34_ATOMIC_FULL_POSTERIOR_RECEIPT_V1','generation':tok['generation'],
                'head':tok['head'],'receipt_sha256':receipt_sha,'full_snapshot_sha256':snapshot_sha,
                'full_posterior_size':len(snapshot['joint']),'binding_signature':binding_sig,
                'governance':self.anchor(),'independent_offline_review':independent['result'],
                'claim':'SOFT_ONLY','result':'PASS_SCOPED_ONLY'}
