"""E1/G SQLite replay for finite-site Gaussian-return interacting joint SMC.

A fixed finite physical horizon is re-evaluated from the full set of currently
admitted observations at EVERY source mutation. An absent source is explicitly
recorded as ABSENT_NO_RECORD in the snapshot. An internal UNAVAILABLE surrogate
has identity observation likelihood and is never stored as ingested evidence.
No individual Markov mutation is applied at the source's arrival position.

This local SQLite journal, hash chain and deterministic replay do NOT provide
physical data authenticity, external trusted timestamps, encryption, tested
multi-host consensus, or an exact posterior (particles remain approximate).
"""
from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
import json, math, sqlite3
from .common import Refusal,BudgetExceeded,NumericInconclusive,canonical,digest
from .gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .gaussian_group_bridge_smc import GaussianGroupBridgeSMC

SCHEMA='FFBBP_E1_E3_G_DURABLE_SMC_V1'
ZERO='0'*64


def _canonical_text(obj):return canonical(obj).decode('utf-8')


def _bounds(windows):
    if not isinstance(windows,(list,tuple)) or not 1<=len(windows)<=4:raise Refusal('fixed physical horizon 1..4 epochs')
    result=[];last=-math.inf
    for row in windows:
        if not isinstance(row,(tuple,list)) or len(row)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in row):
            raise Refusal('finite window endpoints required')
        a,b=map(float,row)
        if not a<b or a<last:raise Refusal('ordered nonoverlapping physical windows required')
        result.append((a,b));last=b
    return tuple(result)


class DurableGaussianGroupSession:
    def __init__(self,path,model:GaussianGroupBridgeModel,windows,*,particles=200,seed=1701,
                 event_boost=1.,max_marks=24,max_operations=20,max_stage_draws=10000,
                 max_total_draws=1000000,partition='EXPERIMENT'):
        if not isinstance(model,GaussianGroupBridgeModel):raise Refusal('G/E3 Gaussian model required')
        self.model=model;self.windows=_bounds(windows)
        if partition not in ('EXPERIMENT','TRAIN','SELECT','CONFIRM'):
            raise Refusal('durable bridge source partition unsupported')
        if type(max_operations) is not int or not 1<=max_operations<=64:raise Refusal('max_operations')
        self.max_operations=max_operations;self.partition=partition
        self.profile=dict(particles=particles,seed=seed,event_boost=event_boost,
            max_epochs=len(self.windows),max_marks=max_marks,max_stage_draws=max_stage_draws,
            max_total_draws=max_total_draws)
        # Validate config once at admission, before creating/updating files.
        GaussianGroupBridgeSMC(model,**self.profile)
        identity_schema=getattr(self,'_durable_smoothing_schema',SCHEMA)
        self.identity={'schema':identity_schema,'model_digest':model.model_digest,
                       'sensor_catalog':tuple(sorted(model.observation.sensors)),
                       'physical_windows':self.windows,'solver_profile':self.profile,
                       'partition':partition,'max_operations':max_operations,
                       'factor_semantics':'SINGLE_RAW_ORIGIN_GAUSSIAN_PPP_MARK_SET_V1',
                       'absence_policy':'ABSENT_NO_RECORD_NO_OBSERVATION_FACTOR',
                       'numeric':'SMC_ESTIMATE_BINARY64','claim':'SOFT_ONLY',
                       'externally_authenticated':False}
        if hasattr(self,'_durable_smoothing_profile'):
            self.identity['smoothed_history_profile']=self._durable_smoothing_profile
            self.identity['snapshot_contract']='COMPLETE_PARTICLE_CLOUDS_AND_JOINT_BACKWARD_GENEALOGY_V1'
        self.path=Path(path)
        if str(path)!=':memory:':self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(str(path),timeout=15,isolation_level=None)
        try:
            self.db.execute('PRAGMA busy_timeout=15000')
            self.db.execute('PRAGMA journal_mode=WAL')
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('''CREATE TABLE IF NOT EXISTS session_identity(
                 key TEXT PRIMARY KEY, content TEXT NOT NULL)''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS operation_log(
                 seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                 previous_hash TEXT NOT NULL, entry_hash TEXT NOT NULL,
                 generation INTEGER NOT NULL, ledger_digest TEXT NOT NULL,
                 snapshot_digest TEXT NOT NULL, snapshot TEXT NOT NULL)''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS factor_head(
                 epoch INTEGER NOT NULL,sensor_id TEXT NOT NULL,event_id TEXT NOT NULL UNIQUE,
                 revision INTEGER NOT NULL,raw_origin TEXT NOT NULL UNIQUE,
                 source_digest TEXT NOT NULL,
                 PRIMARY KEY(epoch,sensor_id))''')
            row=self.db.execute('SELECT content FROM session_identity WHERE key=?',('frozen',)).fetchone()
            if row is None:
                if self.db.execute('SELECT 1 FROM operation_log LIMIT 1').fetchone():
                    raise Refusal('unbound SQLite source operations')
                self.db.execute('INSERT INTO session_identity VALUES (?,?)',('frozen',_canonical_text(self.identity)))
            elif row[0]!=_canonical_text(self.identity):
                raise Refusal('durable journal session identity/model/seed/windows mismatch')
        except Exception:
            self.db.close();raise

    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

    def _rows(self):
        return self.db.execute('''SELECT seq,kind,payload,previous_hash,entry_hash,
           generation,ledger_digest,snapshot_digest,snapshot FROM operation_log ORDER BY seq''').fetchall()

    def _admit(self,records,raw,expected_generation,generation,expected_revision):
        if type(expected_generation) is not int or expected_generation!=generation:
            raise Refusal('stale posterior generation CAS')
        if not isinstance(raw,dict):raise Refusal('opportunity payload requires JSON object')
        op=GaussianSensorOpportunity.from_dict(raw)
        if op.partition!=self.partition:raise Refusal('source evidence partition mismatch')
        if op.sensor_id not in self.model.observation.sensors:raise Refusal('undeclared Gaussian sensor')
        if op.epoch>=len(self.windows):raise Refusal('observation epoch outside frozen horizon')
        a,b=self.windows[op.epoch]
        if not (a<=op.clock_lower<=op.event_time<=op.clock_upper<b):
            raise Refusal('Gaussian source clock outside frozen epoch')
        if op.status=='UNKNOWN':raise Refusal('unknown sensor availability needs separate model')
        if op.detection_scale!=1 or op.clutter_scale!=1 or any(getattr(op,k) is not None for k in
               ('measurement_matrix','measurement_bias','extra_covariance')):
            raise Refusal('unadmitted E3 Gaussian source modifier')
        if any(len(y)!=self.model.observation.M for y in op.marks):
            raise Refusal('Gaussian mark dimension mismatch')
        key=(op.epoch,op.sensor_id)
        old=records.get(key)
        if old is None:
            if op.revision!=0 or expected_revision not in (-1,None):
                raise Refusal('new source requires revision=0 and absent CAS')
            kind='NEW'
        else:
            if type(expected_revision) is not int or expected_revision!=old.revision:
                raise Refusal('stale source revision CAS')
            if op.revision!=old.revision+1:
                raise Refusal('revised observation requires consecutive new revision')
            if (op.event_id!=old.event_id or op.calibration_id!=old.calibration_id or
                op.raw_origin_sha256!=old.raw_origin_sha256 or op.partition!=old.partition):
                raise Refusal('correction cannot alter evidence/clock owner')
            if op.raw_origin_sha256 is None and op.source_sha256!=old.source_sha256:
                raise Refusal('source revisions require stable explicit raw-origin digest')
            kind='CORRECT'
        roots={v.raw_origin_sha256 or v.source_sha256 for k,v in records.items() if k!=key}
        names={v.event_id for k,v in records.items() if k!=key}
        if (op.raw_origin_sha256 or op.source_sha256) in roots or op.event_id in names:
            raise Refusal('cross-source raw-origin duplicate: derived feature cannot add factor')
        new=dict(records);new[key]=op
        if sum(len(o.marks) for o in new.values())>self.profile['max_marks']:
            raise BudgetExceeded('durable bridge total Gaussian return cap')
        return kind,op,new

    def _build_epochs(self,records):
        missing=[];unavailable=[];result=[]
        for t,(a,b) in enumerate(self.windows):
            opportunities=[]
            for sensor in sorted(self.model.observation.sensors):
                key=(t,sensor)
                if key in records:
                    op=records[key]
                    if op.status=='UNAVAILABLE':unavailable.append({'epoch':t,'sensor_id':sensor})
                else:
                    # Inference-neutral internal placeholder, *not* a source
                    # event and *never* inserted into factor_head/operation_log.
                    missing.append({'epoch':t,'sensor_id':sensor,'status':'ABSENT_NO_RECORD'})
                    token=digest({'internal_not_an_observation':True,'model':self.model.model_digest,
                                  'window':(a,b),'epoch':t,'sensor_id':sensor})
                    op=GaussianSensorOpportunity(t,sensor,'_ABSENT_NO_RECORD_'+token,token,
                        (a+b)*.5,(),status='UNAVAILABLE',partition=self.partition)
                opportunities.append(op)
            result.append(GaussianPhysicalEpoch(t,a,b,tuple(opportunities)))
        return result,missing,unavailable

    def _run(self,records):
        epochs,missing,unavailable=self._build_epochs(records)
        engine=GaussianGroupBridgeSMC(self.model,**self.profile)
        result=engine.run(epochs)
        cloud=[{'state':p.state,'event':p.event,'weight':p.weight,'ancestor':p.ancestor}
               for p in engine.particles]
        return {'schema':SCHEMA,'posterior':result,'particle_cloud':cloud,
           'observed_source_factors':len(records),
           'absent_no_record':missing,'explicit_source_unavailable':unavailable,
           'source_ledger_digest':self._ledger_digest(records),
           'source_reanalysis':'DETERMINISTIC_FIXED_SEED_FULL_FROZEN_HORIZON',
           'full_joint_target_claim':'SMC_REPRESENTED_PARTICLES_NOT_EXACT',
           'source_authenticity':'NOT_ESTABLISHED',
           'claim':'SOFT_ONLY'}

    @staticmethod
    def _ledger_entries(records):
        return [{'epoch':t,'sensor_id':src,'event_id':v.event_id,
                 'revision':v.revision,'source_digest':v.digest,
                 'raw_origin':v.raw_origin_sha256 or v.source_sha256}
                for (t,src),v in sorted(records.items())]

    def _ledger_digest(self,records):return digest(self._ledger_entries(records))

    def _head_rows(self):
        rows=self.db.execute('SELECT epoch,sensor_id,event_id,revision,raw_origin,source_digest FROM factor_head ORDER BY epoch,sensor_id').fetchall()
        return [dict(zip(('epoch','sensor_id','event_id','revision','raw_origin','source_digest'),r)) for r in rows]

    def _validate_head(self,records):
        if self._head_rows()!=self._ledger_entries(records):raise Refusal('durable factor-head corruption')

    def _replay_rows(self,rows,deep=True):
        identity=self.db.execute('SELECT content FROM session_identity WHERE key=?',('frozen',)).fetchone()
        if not identity or identity[0]!=_canonical_text(self.identity):raise Refusal('durable frozen session identity corrupted')
        records={};chain=ZERO;last_snapshot=None
        for index,row in enumerate(rows,1):
            seq,kind,payload,previous,entry,generation,ld,sd,snap=row
            if seq!=index or generation!=index or previous!=chain:
                raise Refusal('operation sequence, generation or hash-chain mismatch')
            try:obj=json.loads(payload)
            except (ValueError,TypeError) as exc:raise Refusal('operation JSON corrupted') from exc
            if not isinstance(obj,dict) or set(obj)!={'opportunity','expected_generation','expected_revision'}:
                raise Refusal('operation payload shape corrupted')
            if obj['expected_generation']!=index-1:raise Refusal('operation generation replay mismatch')
            admitted,op,new=self._admit(records,obj['opportunity'],index-1,index-1,obj['expected_revision'])
            if admitted!=kind:raise Refusal('operation source kind corrupted')
            data={'identity':digest(self.identity),'seq':seq,'kind':kind,'payload':obj,
                  'previous_hash':previous,'generation':generation,
                  'ledger_digest':ld,'snapshot_digest':sd}
            if entry!=digest(data):raise Refusal('operation hash chain tampered')
            if ld!=self._ledger_digest(new):raise Refusal('operation source ledger digest tampered')
            if digest(json.loads(snap))!=sd:raise Refusal('operation posterior snapshot digest corrupted')
            if deep:
                expected=self._run(new)
                if _canonical_text(expected)!=snap:
                    raise Refusal('prior journal prefix posterior differs from independent reanalysis')
            records=new;chain=entry;last_snapshot=json.loads(snap)
        self._validate_head(records)
        return {'generation':len(rows),'journal_head':chain,
                'sources':len(records),'last_snapshot':last_snapshot,
                'ledger_digest':self._ledger_digest(records),'records':records}

    def verify(self,*,deep=True):
        result=self._replay_rows(self._rows(),deep=deep)
        return {'status':'PASS','schema':SCHEMA,'generation':result['generation'],
            'journal_head':result['journal_head'],'sources':result['sources'],
            'ledger_digest':result['ledger_digest'],'deep_reanalysis':deep,
            'external_authenticity':False,'claim':'SOFT_ONLY'}

    def apply(self,op:GaussianSensorOpportunity,*,expected_generation,
              expected_revision=None,fail_after_write=False):
        if not isinstance(op,GaussianSensorOpportunity):raise Refusal('typed Gaussian sensor opportunity required')
        if type(fail_after_write) is not bool:raise Refusal('failure injector must be boolean')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            rows=self._rows()
            if len(rows)>=self.max_operations:raise BudgetExceeded('durable operation cap')
            head=self._replay_rows(rows,deep=True)
            kind,op,records=self._admit(head['records'],asdict(op),expected_generation,
                                        head['generation'],expected_revision)
            snapshot=self._run(records)
            seq=head['generation']+1;ld=self._ledger_digest(records)
            sd=digest(snapshot)
            payload={'opportunity':asdict(op),'expected_generation':expected_generation,
                     'expected_revision':expected_revision}
            entry=digest({'identity':digest(self.identity),'seq':seq,'kind':kind,
                 'payload':payload,'previous_hash':head['journal_head'],
                 'generation':seq,'ledger_digest':ld,'snapshot_digest':sd})
            self.db.execute('''INSERT INTO operation_log VALUES (?,?,?,?,?,?,?,?,?)''',
                (seq,kind,_canonical_text(payload),head['journal_head'],entry,seq,ld,sd,_canonical_text(snapshot)))
            self.db.execute('''INSERT INTO factor_head VALUES (?,?,?,?,?,?)
                        ON CONFLICT(epoch,sensor_id) DO UPDATE SET
                        event_id=excluded.event_id,revision=excluded.revision,
                        raw_origin=excluded.raw_origin,source_digest=excluded.source_digest''',
                (op.epoch,op.sensor_id,op.event_id,op.revision,
                 op.raw_origin_sha256 or op.source_sha256,op.digest))
            if fail_after_write:raise RuntimeError('injected failure after SQLite pending writes')
            self._replay_rows(self._rows(),deep=True)
            self.db.execute('COMMIT')
            receipt={'status':'COMMITTED','generation':seq,'kind':kind,'journal_head':entry,
                    'snapshot_digest':sd,'posterior':snapshot['posterior'],
                    'source_ledger_digest':ld,
                    'absent_no_record':snapshot['absent_no_record']}
            if hasattr(self,'_durable_smoothing_profile'):
                # These values were computed and verified *before* COMMIT.
                # No new fallible postcommit inference is allowed.
                receipt.update(smoothed_joint_history=snapshot['smoothed_joint_history'],
                    smoothed_joint_history_digest=snapshot['smoothed_joint_history_digest'],
                    full_cloud_digest=snapshot['full_cloud_digest'])
            return receipt
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def latest(self):
        rows=self._rows();head=self._replay_rows(rows,deep=True)
        return None if not rows else head['last_snapshot']

    def backup(self,target):
        self.verify(deep=True)
        target=Path(target)
        if target.exists():raise Refusal('backup target already exists')
        target.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(str(target)) as dest:self.db.backup(dest)
        return {'path':str(target),'sha256':__import__('hashlib').sha256(target.read_bytes()).hexdigest(),
                'status':'BACKUP_WRITTEN_NOT_EXTERNAL_ATTESTATION'}
