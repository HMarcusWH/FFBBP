"""P1-N29 scoped H/G/C/O contract binding for the existing N34 posterior owner.

One *N29* synthetic law only.  The P1 projection is an evidence/epoch/factor
ledger, NOT a second posterior and NOT a new likelihood.  Each accepted signed
source correction, the inherited N30 event, N31 governance and the new signed
contract record are committed in the SAME SQLite transaction.  No old source is
modified.  Unsupported D24 families and continuous clocks fail closed.

PRIVATE / SOFT_ONLY / source-locked reference pilot; no real-source authority.
"""
from __future__ import annotations
from dataclasses import asdict
from hashlib import sha256
import json
import sqlite3
from pathlib import Path

from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30
from ffbbp import n31_governed_worker as n31
from ffbbp.n34_atomic_commit import N34GovernedJournal
from ffbbp.p1_f001_contracts import (
    EpochBundle, EpochRegistry, FactorLedger, FactorManifest, ModelProfile,
    OpportunityRecord, PhysicalEpoch, Refusal as ContractRefusal,
    SourceDescriptor, digest as contract_digest,
)

SCHEMA='FFBBP_P1_N29_SOURCE_FACTOR_BINDING_V1'
ACTIVATION='FFBBP_P1_N29_SIGNED_CONTRACT_ACTIVATION_V1'
REGISTRY='FFBBP_F001_P1_REFERENCE_PROFILE_REGISTRY_V1'
REGISTRY_SHA='ad1926f52b9eb41e62546610b63ac249536f71ac5076c0c7ba5b3d3fe3d744a1'
PROFILE_KEY='N29_TWO_EPOCH'
N29_SOURCE_SHA=n30.N29_MODULE_SHA
CLOCK_LAW='TWO_PHYSICAL_EPOCHS_EXACT'

class Refusal(n31.Refusal):pass


def _model_profile():
    path=Path(__file__).resolve().parent.parent/'release/P1_REFERENCE_PROFILE_REGISTRY.json'
    if sha256(path.read_bytes()).hexdigest()!=REGISTRY_SHA:
        raise Refusal('P1_PROFILE_REGISTRY_SOURCE_LOCK_FAILED')
    data=json.loads(path.read_text('utf8'))
    if data.get('schema')!=REGISTRY or not isinstance(data.get('profiles'),list):
        raise Refusal('P1_BAD_REGISTRY')
    choices=[x for x in data['profiles'] if x.get('profile_key')==PROFILE_KEY]
    if len(choices)!=1:raise Refusal('P1_PROFILE_NOT_UNIQUE')
    c=choices[0]
    if (c.get('implementation_sha256')!=N29_SOURCE_SHA or
        c.get('source_model_id')!=n29.MODEL_ID or
        c.get('admission_status')!='SCOPED_SYNTHETIC_REFERENCE' or
        c.get('clock_law_id')!=CLOCK_LAW or c.get('family')!='JOINT_HGCO' or
        c.get('real_world_admitted') is not False):
        raise Refusal('P1_RESEARCH_PROFILE_REPLACEMENT_FORBIDDEN')
    model=ModelProfile(profile_id=PROFILE_KEY,family=c['family'],
        source_model_id=c['source_model_id'],model_source_sha256=c['implementation_sha256'],
        base_measure_id=c['base_measure_id'],prior_law_id=c['prior_law_id'],
        transition_law_id=c['transition_law_id'],
        observation_law_ids=tuple(c['observation_law_ids']),
        clock_law_id=c['clock_law_id'],reporting_law_id=c['reporting_law_id'],
        acquisition_law_id=c['acquisition_law_id'],support_description=c['support_description'],
        units=tuple(tuple(x) for x in c['units']),
        admission_status=c['admission_status'],target_quantities=tuple(c['target_quantities']))
    model.require('SYNTHETIC_REFERENCE')
    return model


def project_case(case,token):
    """Strict, deterministic projection from the *actual* frozen N29 source law."""
    if type(case)!=dict or type(token)!=dict or case.get('case_sha256')!=token.get('case_sha256'):
        raise Refusal('P1_CASE_TOKEN_MISMATCH')
    if token.get('model_sha256')!=n29.model_digest() or case.get('model_id')!=n29.MODEL_ID:
        raise Refusal('P1_MODEL_SUBSTITUTION')
    if case.get('physical_times')!=[100.0,101.0]:
        raise Refusal('P1_UNSUPPORTED_CLOCK_LAW')
    if token.get('generation') is None or type(token.get('generation')) is not int:
        raise Refusal('P1_BAD_GENERATION')
    if type(token.get('head')) is not str or len(token['head'])!=64:
        raise Refusal('P1_BAD_SOURCE_HEAD')
    n29.validate(case)
    profile=_model_profile()
    revision=token['head']
    source=SourceDescriptor(source_id='N29_SYNTHETIC_GENERATED_LOCAL',
        revision_id=revision,byte_root_sha256=case['case_sha256'],
        source_class='SYNTHETIC',partition='RESEARCH',rights_status='UNASSESSED',
        is_truth_bearing=False)
    epochs=[];by_family={}
    epoch_register=EpochRegistry()
    for epoch in (0,1):
        e=PhysicalEpoch(epoch_id=epoch,physical_time_key=f'N29_EXACT_T{100+epoch}',
                        clock_law_id=CLOCK_LAW,source_revision_id=revision)
        opportunities=[]
        for fam in ('H','C','O'):
            if fam=='O' and epoch==0:continue
            row=case[fam][epoch] if fam!='O' else case['O']
            for op in sorted(row,key=lambda r:r['sensor']):
                st=op['status'];root=op['raw_origin_id']
                if st=='UNAVAILABLE':
                    status='UNAVAILABLE';count=None;lower=None;marks=()
                elif st=='SCHEDULED_MISSING':
                    status='SCHEDULED_MISSING';count=None;lower=None;marks=()
                elif fam=='O':
                    status='ACTIVE_MARKED';count=1;lower=None;marks=(root+':reading',)
                else:
                    event=op['event']
                    if event=='EMPTY':status='ACTIVE_EMPTY';count=0;lower=None;marks=()
                    elif event=='SINGLE':status='ACTIVE_MARKED';count=1;lower=None;marks=(root+':single',)
                    elif event=='OVERFLOW_2PLUS':status='ACTIVE_CENSORED';count=None;lower=2;marks=()
                    else:raise Refusal('P1_UNSUPPORTED_N29_RETURN')
                exposure=None
                if fam=='C':
                    # Exact representation of the *issued binary64* exposure,
                    # not a claim that the physical exposure was rational.
                    num,den=op['exposure'].as_integer_ratio()
                    exposure=f'{num}/{den}'
                opportunities.append(OpportunityRecord(
                    opportunity_id=f'{fam}:{epoch}:{op["sensor"]}',epoch_id=epoch,
                    sensor_id=op['sensor'],channel_id=fam,status=status,
                    exposure=exposure,exposure_unit='N29_EXACT_BINARY64_RATIONAL' if fam=='C' else None,
                    reporting_law_id=profile.reporting_law_id,clock_law_id=CLOCK_LAW,
                    raw_event_id=root,mark_ids=marks,exact_count=count,censored_lower_bound=lower))
        bundle=EpochBundle(epoch=e,opportunities=tuple(opportunities))
        epoch_register.admit(bundle)
        epochs.append(bundle)
    if len(epoch_register.transitions())!=2 or len(epochs)!=2:
        raise Refusal('P1_PHYSICAL_EPOCH_MULTIPLICITY')
    factor_ledger=FactorLedger(revision)
    for epoch in (0,1):
        for fam in ('H','C','O'):
            if fam=='O' and epoch==0:continue
            roots=tuple(sorted(o.raw_event_id for o in epochs[epoch].opportunities
                               if o.channel_id==fam and o.raw_event_id is not None))
            if not roots:
                # UNAVAILABLE contributes a UNIT likelihood, not a fabricated
                # independent factor. SCHEDULED_MISSING has a raw root and is kept.
                continue
            factor_ledger.admit(FactorManifest(factor_id=f'N29:{fam}:{epoch}',epoch_id=epoch,
                raw_event_ids=roots,source_revision_id=revision,
                likelihood_model_id=f'N29_{fam}_OBS_EPOCH_{epoch}',
                base_measure_id=profile.base_measure_id,
                shared_nuisance_id=f'N29_SHARED_FIELD_NUISANCE_EPOCH_{epoch}',
                joint_dependency_id=f'N29_ONE_JOINT_EPOCH_{epoch}'))
    # The O array is indexed at its unique physical epoch 1, not array index 0.
    ops={f'{fam}:{(1 if fam=="O" else epoch)}:{v["sensor"]}':n30.digest(v)
         for fam in ('H','C','O') for epoch,row in enumerate(case[fam] if fam!='O' else [case['O']])
         for v in row}
    props=[{'proposal_id':p['proposal_id'],'raw_origin_id':p['raw_origin_id'],
            'role':p['role'],'not_evidence':p['not_evidence']} for p in case['derived_proposals']]
    projection={'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY',
                'source_kind':'SYNTHETIC_REFERENCE_NOT_REAL_SOURCE',
                'profile_id':profile.profile_id,'profile_identity':profile.identity,
                'profile_registry_sha256':REGISTRY_SHA,'model_sha256':token['model_sha256'],
                'source_generation':token['generation'],'source_head':revision,
                'case_sha256':token['case_sha256'],
                'source_descriptor':asdict(source),
                'epochs':[{'epoch':asdict(x.epoch),
                           'opportunities':[asdict(o) for o in x.opportunities]} for x in epochs],
                'factors':[asdict(f) for f in factor_ledger.snapshot()],
                'factor_commitment':factor_ledger.commitment(),
                'native_op_sha256':ops,
                'derived_proposals_not_evidence':props,
                'real_world_qualified':False,
                'complete_n29_posterior_only':True}
    return projection


class P1N29GovernedJournal(N34GovernedJournal):
    """Contract-authorized N34 owner, with atomic source/factor manifest binding."""
    def __init__(self,path,trust_root,coordinator_private,external_anchor=None,*,allow_p1_unactivated=False):
        super().__init__(path,trust_root,coordinator_private,external_anchor)
        row=self.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='p1_n29_activation'").fetchone()
        if not row and not allow_p1_unactivated:
            self.close();raise Refusal('P1_N29_NOT_ACTIVATED')
        if row:
            try:self.verify_p1()
            except BaseException:
                self.close();raise

    @classmethod
    def initialize(cls,path,baseline,trust_root,coordinator_private):
        parent=N34GovernedJournal.initialize(path,baseline,trust_root,coordinator_private)
        parent.close()
        instance=cls(path,trust_root,coordinator_private,allow_p1_unactivated=True)
        instance.activate_p1()
        return instance

    def activation_p1(self):
        row=self.db.execute('SELECT body_json,signature FROM p1_n29_activation WHERE id=1').fetchone()
        if not row:raise Refusal('P1_MISSING_ACTIVATION')
        body=json.loads(row[0])
        if n31.canonical(body)!=row[0]:raise Refusal('P1_NONCANONICAL_ACTIVATION')
        n31.verify_signature(self.root['coordinator_pub'],body,row[1])
        return {'body':body,'signature':row[1]}

    def activate_p1(self):
        st=self.verify();case,tok=self.journal.snapshot()
        if tok['generation']!=0 or any(x['status'] in ('PENDING','CLAIMED') for x in st['jobs'].values()):
            raise Refusal('P1_ACTIVATION_REQUIRES_FRESH_N34_REFERENCE')
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='p1_n29_activation'").fetchone():
            raise Refusal('P1_ALREADY_ACTIVATED')
        project_case(case,tok)
        body={'schema':ACTIVATION,'classification':'PRIVATE','claim':'SOFT_ONLY',
              'source_generation_at_activation':0,'source_head_at_activation':tok['head'],
              'root_sha256':self.root_sha,'model_sha256':tok['model_sha256'],
              'profile_identity':_model_profile().identity,'registry_sha256':REGISTRY_SHA,
              'external_independent_custody':False}
        signature=n31.sign_message(self._coordinator_private,body)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            fresh=self.verify()
            _,ftok=n30._journal_state(self.db)
            if fresh['source_head']!=st['source_head'] or ftok['head']!=tok['head']:
                raise n31.Stale('P1 activation source advanced')
            self.db.execute('CREATE TABLE p1_n29_activation (id INTEGER PRIMARY KEY CHECK(id=1), body_json TEXT NOT NULL, signature TEXT NOT NULL)')
            self.db.execute('CREATE TABLE p1_n29_contracts (generation INTEGER PRIMARY KEY,source_head TEXT NOT NULL,case_sha TEXT NOT NULL,projection_json TEXT NOT NULL,projection_sha TEXT NOT NULL,signing_body_json TEXT NOT NULL,signature TEXT NOT NULL)')
            self.db.execute('INSERT INTO p1_n29_activation VALUES(1,?,?)',(n31.canonical(body),signature))
            self.db.execute('''CREATE TRIGGER p1_n29_require_source_contract BEFORE INSERT ON journal_events
                WHEN NEW.gen>=(SELECT json_extract(body_json,'$.source_generation_at_activation')+1 FROM p1_n29_activation WHERE id=1)
                BEGIN SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM p1_n29_contracts p
                    WHERE p.generation=NEW.gen AND p.source_head=NEW.event_sha
                     AND p.case_sha=NEW.after_case_sha)
                    THEN RAISE(ABORT,'P1_UNBOUND_SOURCE_EVENT') END; END''')
            for verb in ('UPDATE','DELETE'):
                self.db.execute(f'''CREATE TRIGGER p1_n29_no_{verb.lower()}_contract BEFORE {verb} ON p1_n29_contracts
                    BEGIN SELECT RAISE(ABORT,'P1_IMMUTABLE_CONTRACT_RECORD'); END''')
            self.db.execute('COMMIT')
        except BaseException:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        return self.activation_p1()

    def verify_p1(self):
        from ffbbp_research_reference.p1_n29_independent_contract_review import audit
        return audit(self.path,self.root,self.anchor(),self.activation_p1())

    def accept_source(self,message,signature):
        """N31 equivalent source update plus contract, atomically signed/recorded.

        The exact N31 original source signing, monotone revisions, event chain and
        active-job invalidation remain authoritative. No independent data factor
        is ever multiplied by this bridge.
        """
        n31._exact(message,'source')
        st=self.verify();source=message.get('source_id')
        if (source not in self.root['source_keys'] or
            message.get('slot') not in self.root['source_keys'][source]['slots'] or
            message.get('schema')!='N31_SOURCE_EVENT_V1'):
            raise Refusal('P1_UNREGISTERED_SOURCE')
        n31.verify_signature(self.root['source_keys'][source]['pub'],message,signature)
        old_case,expected=self.journal.snapshot()
        if (message.get('model_sha256')!=n29.model_digest() or
            message.get('expected_head')!=expected['head'] or
            message.get('expected_generation')!=expected['generation']):
            raise n31.Stale('P1_INCOMPATIBLE_MODEL_OR_STALE_HEAD')
        slot=message['slot'];fam,epoch,sensor=n30._slot_tuple(slot)
        if message['physical_time']!=float(100+epoch):
            raise Refusal('P1_CLOCK_LAW_NOT_N29_EXACT')
        rev=message['revision'];action=message['action'];event_id=message['event_id'];op=message['op']
        if (type(event_id)!=str or not n30.ID_PATTERN.fullmatch(event_id) or
            type(rev)!=int or action not in n30.ALLOWED or
            rev!=expected['revisions'][slot]+1):
            raise n31.Stale('P1_SOURCE_REVISION_INVALID')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            live=self.verify();case,tok=n30._journal_state(self.db)
            if tok['generation']!=expected['generation'] or tok['head']!=expected['head']:
                raise n31.Stale('P1_SOURCE_ADVANCED_DURING_SIGNATURE_CHECK')
            if self.db.execute('SELECT 1 FROM journal_events WHERE event_id=?',(event_id,)).fetchone():
                raise Refusal('P1_DUPLICATE_SIGNED_EVENT')
            before=tok['case_sha256'];payload=None if op is None else n31.canonical(op)
            n30._apply(case,slot,action,op)
            record={'gen':tok['generation']+1,'event_id':event_id,'slot':slot,
                    'revision':rev,'action':action,'payload_json':payload,
                    'physical_time':message['physical_time'],'previous_head':tok['head'],
                    'before_case_sha':before,'after_case_sha':case['case_sha256']}
            new_head=n30._event_hash(record)
            new_tok={**tok,'generation':record['gen'],'head':new_head,
                     'case_sha256':case['case_sha256']}
            projection=project_case(case,new_tok)
            projection_json=n31.canonical(projection)
            projection_sha=sha256(projection_json.encode()).hexdigest()
            signed={'schema':SCHEMA,'claim':'SOFT_ONLY','generation':record['gen'],
                    'event_sha256':new_head,'case_sha256':case['case_sha256'],
                    'projection_sha256':projection_sha,'model_sha256':tok['model_sha256'],
                    'profile_identity':projection['profile_identity'],
                    'root_sha256':self.root_sha,'source_event_id':event_id,
                    'source_signer_key_id':source,'source_signature_sha256':sha256(bytes.fromhex(signature)).hexdigest(),
                    'external_independent_custody':False}
            signed_json=n31.canonical(signed)
            sig=n31.sign_message(self._coordinator_private,signed)
            self.db.execute('INSERT INTO p1_n29_contracts VALUES(?,?,?,?,?,?,?)',
                            (record['gen'],new_head,case['case_sha256'],projection_json,
                             projection_sha,signed_json,sig))
            self.db.execute('INSERT INTO journal_events VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                            (record['gen'],event_id,slot,rev,action,payload,record['physical_time'],
                             tok['head'],new_head,before,case['case_sha256']))
            self.db.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(record['gen'],new_head))
            self._append('SOURCE',{'message':message,'signature':signature,
                 'n30_generation':record['gen'],'n30_event_sha':new_head,
                 'case_sha256':case['case_sha256']})
            for jid,j in live['jobs'].items():
                if j['status'] in ('PENDING','CLAIMED'):
                    self._append('INVALIDATE',{'job_id':jid,'new_generation':record['gen'],
                        'reason':'source-generation-changed'})
            self.db.execute('COMMIT')
        except BaseException:
            if self.db.in_transaction:self.db.execute('ROLLBACK')
            raise
        independent=self.verify_p1()
        if independent['result']!='PASS_SCOPED_ONLY':
            raise Refusal('P1_POSTCOMMIT_SOURCE_CONTRACT_REVIEW_FAILED')
        return self.anchor()
