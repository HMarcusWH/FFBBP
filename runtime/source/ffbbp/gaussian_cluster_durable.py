"""Durable E1 evidence/revision and E3 bounded Gaussian Poisson-cluster PMBM.

The SQLite log is the source of truth; an entire *predeclared* physical-time
horizon is recomputed on every admitted input revision. Absent sensor records
are NOT active-empty sensor opportunities. An explicit ACTIVE zero-return record
is informative; an UNAVAILABLE record contributes no likelihood. UNKNOWN sensor
availability and ambiguous clock assignment are refused by this fixed-clock
profile, rather than silently treating either as unavailable.

One transaction covers the revision, source/factor graph, and full represented
posterior. Every recorded prefix can be recomputed under its original frozen
model/return-profile/budget identity. This is local, unencrypted, hash-chained
research custody, not external source authenticity or production durability.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import math
from pathlib import Path
import sqlite3
from typing import Any

import numpy as np

from .common import Budget, BudgetExceeded, Refusal, digest, canonical
from .evidence_graph import EvidenceGraph, EvidenceNode
from .gaussian_model import GaussianModel
from .gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity
from .gaussian_multireturn_reference import PoissonReturnProfile, likelihood_a, likelihood_b
from .gaussian_multireturn_pmbm import GaussianClusterPMBM, marginalize_markov_nuisance_pmbm
from .temporal_sensor_nuisance import FiniteMarkovSensorBias, nuisance_marginal


SCHEMA = 'FFBBP_E1_E3_DURABLE_GAUSSIAN_CLUSTER_V1'
ZERO = '0' * 64
FACTOR_SEMANTICS = 'CONDITIONAL_POISSON_GAUSSIAN_CLUSTER_POINT_ORIGIN_V1'


def _json(obj):
    return canonical(obj).decode('utf-8')


def _require_int(n, label):
    if type(n) is not int or n < 0:
        raise Refusal(label + ' must be a nonnegative integer')
    return n


def _windows(value):
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 4:
        raise Refusal('durable Gaussian session requires 1 to 4 epoch windows')
    out=[]
    end=-math.inf
    for item in value:
        if not isinstance(item, (tuple, list)) or len(item)!=2:
            raise Refusal('physical window must be a pair')
        a,b=item
        if type(a) not in (float,int) or type(b) not in (float,int):
            raise Refusal('physical windows must contain finite numeric bounds')
        a,b=float(a),float(b)
        if not (math.isfinite(a) and math.isfinite(b) and a < b and a >= end):
            raise Refusal('physical windows must be disjoint, ordered, positive')
        out.append((a,b));end=b
    return tuple(out)


class DurableGaussianClusterSession:
    """Bounded, single-DB-writer SQLite journal with full A/B/PMBM verification.

    All inputs have a predeclared model, physical windows, conditional field path,
    and candidate sensor-return profile. New opportunities must match an entry
    in that immutable return registry. This is an exact *represented* (binary64)
    finite-horizon reference; no posterior truncation is admitted.
    """

    def __init__(self, path, model:GaussianModel, returns:PoissonReturnProfile,
                 fields, windows, *, budget:Budget|None=None,
                 nuisance:FiniteMarkovSensorBias|None=None, max_operations:int=24,
                 partition:str='EXPERIMENT', max_total_marks:int=4):
        if not isinstance(model, GaussianModel):
            raise Refusal('GaussianModel required for Gaussian-cluster journal')
        if not isinstance(returns, PoissonReturnProfile):
            raise Refusal('PoissonReturnProfile required')
        if nuisance is not None and not isinstance(nuisance,FiniteMarkovSensorBias):
            raise Refusal('finite Markov sensor nuisance required')
        self.model=model;self.returns=returns;self.nuisance=nuisance
        self.windows=_windows(windows)
        fields=np.asarray(fields,dtype=float)
        if fields.shape != (len(self.windows),model.K) or not np.all(np.isfinite(fields)):
            raise Refusal('conditional field path must match physical horizon and model dimension')
        self.fields=tuple(tuple(float(z) for z in row) for row in fields)
        self.budget=budget or Budget(max_hypotheses=None,history_lag=None)
        if not isinstance(self.budget,Budget) or self.budget.max_hypotheses is not None or self.budget.history_lag is not None:
            raise Refusal('durable Gaussian PMBM research profile requires untruncated full history')
        if type(max_operations) is not int or not 1 <= max_operations <= 64:
            raise Refusal('max_operations must lie in 1..64')
        self.max_operations=max_operations
        if type(max_total_marks) is not int or not 1<=max_total_marks<=6:
            raise Refusal('durable replay mark ceiling outside 1..6')
        self.max_total_marks=max_total_marks
        if partition not in ('EXPERIMENT','TRAIN','SELECT','CONFIRM'):
            raise Refusal('session evidence partition must be explicitly admitted')
        self.partition=partition
        # A model with a time-indexed birth schedule must cover the entire
        # predeclared horizon, even before the first arriving source record.
        if len(model.birth)>1 and len(model.birth)!=len(self.windows):
            raise Refusal('time-indexed physical birth schedule must match predeclared horizon')
        self.identity={
            'schema':SCHEMA,
            'model_digest':model.digest,
            'return_profile_digest':returns.digest,
            'nuisance_digest':None if nuisance is None else nuisance.digest,
            'conditional_fields':self.fields,
            'windows':self.windows,
            'budget':asdict(self.budget),
            'max_operations':max_operations,
            'max_total_marks':max_total_marks,
            'partition':partition,
            'factor_semantics':FACTOR_SEMANTICS,
            'numeric_scope':'BOUNDED_UNTRUNCATED_GAUSSIAN_CLUSTER_BINARY64',
            'source_authenticity':'NOT_ESTABLISHED',
        }
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(str(self.path),timeout=15,isolation_level=None)
        try:
            self.db.execute('PRAGMA busy_timeout=15000')
            self.db.execute('PRAGMA journal_mode=WAL')
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('''CREATE TABLE IF NOT EXISTS session_identity (
                name TEXT PRIMARY KEY, content TEXT NOT NULL)''')
            self.db.execute('''CREATE TABLE IF NOT EXISTS operation_log (
                seq INTEGER PRIMARY KEY,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                prior_hash TEXT NOT NULL,
                entry_hash TEXT NOT NULL,
                generation INTEGER NOT NULL,
                graph_digest TEXT NOT NULL,
                snapshot TEXT NOT NULL,
                snapshot_digest TEXT NOT NULL)''')
            have=self.db.execute("SELECT content FROM session_identity WHERE name='identity'").fetchone()
            if have is None:
                if self.db.execute('SELECT 1 FROM operation_log LIMIT 1').fetchone():
                    raise Refusal('durable journal has no model identity')
                self.db.execute('INSERT INTO session_identity VALUES (?,?)',('identity',_json(self.identity)))
            elif have[0]!=_json(self.identity):
                raise Refusal('durable Gaussian session model/field/windows/budget mismatch')
        except Exception:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def _rows(self):
        return self.db.execute('''SELECT seq,kind,payload,prior_hash,entry_hash,
               generation,graph_digest,snapshot,snapshot_digest
               FROM operation_log ORDER BY seq''').fetchall()

    def _admit(self, records:dict[str,GaussianSensorOpportunity], payload:dict[str,Any], generation:int):
        if not isinstance(payload,dict) or set(payload)!={'opportunity','expected_generation','expected_revision'}:
            raise Refusal('operation payload keys mismatch')
        if _require_int(payload['expected_generation'],'expected_generation') != generation:
            raise Refusal('stale posterior generation')
        op=GaussianSensorOpportunity.from_dict(payload['opportunity'])
        if op.status=='UNKNOWN':
            raise Refusal('UNKNOWN sensor opportunity needs an explicit missingness likelihood')
        if op.partition!=self.partition:
            raise Refusal('source partition does not match frozen inference session')
        if op.event_id not in self.returns.mean_returns_by_event:
            raise Refusal('sensor event missing from frozen return-rate registry')
        if op.epoch >= len(self.windows):
            raise Refusal('event outside frozen physical horizon')
        a,b=self.windows[op.epoch]
        if not (a <= op.clock_lower <= op.clock_upper < b):
            raise Refusal('ambiguous clock/out-of-horizon event requires separate clock hypotheses')
        old=records.get(op.event_id)
        expected=payload['expected_revision']
        if old is None:
            if op.revision!=0 or expected not in (None,-1):
                raise Refusal('new sensor event requires revision zero and absent source CAS')
        else:
            if expected != old.revision or type(expected) is not int:
                raise Refusal('stale source revision CAS')
            if op.revision != old.revision+1:
                raise Refusal('source correction requires consecutive revision')
            if op.sensor_id!=old.sensor_id or op.partition!=old.partition:
                raise Refusal('source correction cannot silently move sensor or evidence partition')
        updated=dict(records)
        updated[op.event_id]=op
        marks=sum(len(event.marks) for event in updated.values() if event.status=='ACTIVE')
        if marks>self.max_total_marks:
            raise BudgetExceeded('durable Gaussian exact replay mark budget exceeded')
        # Bounded exact nuisance-path x partition expansions must be admitted
        # before computation, not left to the WorkMeter's wall-time refusal.
        if self.nuisance is not None and len(self.nuisance.initial)**len(self.windows) * (1<<marks)>64:
            raise BudgetExceeded('durable Gaussian nuisance-path/association replay cap')
        # Canonical fixed-clock Gaussian epochs validate one opportunity per
        # physical sensor/epoch, unique origin, Gaussian dimension and status.
        self._epochs(updated)
        return updated,op,old

    def _epochs(self,records):
        groups=[[] for _ in self.windows]
        for op in records.values():
            if not isinstance(op,GaussianSensorOpportunity) or op.epoch>=len(groups):
                raise Refusal('journal contains malformed source observation')
            groups[op.epoch].append(op)
        return tuple(GaussianPhysicalEpoch(i,*w,tuple(groups[i]))
                     for i,w in enumerate(self.windows))

    def _graph(self, records):
        graph=EvidenceGraph()
        for op in sorted(records.values(),key=lambda x:x.event_id):
            # A common underlying raw origin may only be counted once. A
            # different detector applied to that image is NOT a new sensor.
            origin=op.raw_origin_sha256 or op.source_sha256
            source_key='gaussian-source:'+origin
            graph.add(EvidenceNode(source_key,'SOURCE',origin,partition=op.partition))
            if op.status=='ACTIVE':
                key='gaussian-factor:'+op.event_id+':'+str(op.revision)
                graph.add(EvidenceNode(key,'FACTOR',op.digest,(source_key,),
                                       partition=op.partition,
                                       likelihood_semantics=FACTOR_SEMANTICS))
                graph.admit_factor(key,model_digest=self.model.digest,epoch=op.epoch)
        return graph

    def _conditional(self,epochs,profile):
        solver=GaussianClusterPMBM(self.model,profile,self.budget)
        summary=solver.run_epochs(epochs,self.fields)
        a=likelihood_a(self.model,epochs,self.fields,profile,self.budget)
        b=likelihood_b(self.model,epochs,self.fields,profile,self.budget)
        refs=[summary['log_evidence'],a['log_evidence'],b['log_evidence']]
        if not all(math.isfinite(x) for x in refs) or max(refs)-min(refs)>1e-9:
            raise Refusal('durable Gaussian-cluster A/B/PMBM independent evidence disagreement')
        return {
            'posterior_kind':'CONDITIONAL_GAUSSIAN_CLUSTER_PMBM',
            'log_evidence':float(refs[0]),
            'independent_evidence':{'PMBM':float(refs[0]),'A':float(refs[1]),'B':float(refs[2])},
            'conditional_posterior_state_digest':digest(solver.state_dict()),
            'posterior_summary':summary,
            'reference_agreement_tolerance':1e-9,
        }

    def _mixture(self,epochs,profile):
        # Unused sensor bias coordinates are marginalized trivially. They do
        # not turn absent opportunities into active misses. The exact original
        # nuisance law is permanently pinned in self.identity.
        active={op.sensor_id for ep in epochs for op in ep.opportunities if op.status=='ACTIVE'}
        if not active.issubset(self.nuisance.sensor_bias_by_state):
            raise Refusal('active sensor missing from frozen nuisance model')
        projected=FiniteMarkovSensorBias(
            self.nuisance.initial,self.nuisance.transition,
            {s:tuple(tuple(z for z in row) for row in self.nuisance.sensor_bias_by_state[s])
             for s in sorted(active)}) if active else None
        if not active:
            # With no active opportunities, the nuisance posterior is its
            # prior Markov marginals; compute via an arbitrary zero-bias dummy
            # sensor requires an invented opportunity and is forbidden.
            prior=np.asarray(self.nuisance.initial,float)
            marg=[prior.tolist()]
            for _ in range(1,len(self.windows)):
                prior=prior@np.asarray(self.nuisance.transition,float)
                marg.append(prior.tolist())
            conditional=self._conditional(epochs,profile)
            conditional.update({'posterior_kind':'PRIOR_NUISANCE_TIMES_CONDITIONAL_PMBM',
                                'nuisance_state_posterior':marg,
                                'nuisance_model_digest':self.nuisance.digest,
                                'represented_nuisance_paths':0})
            return conditional
        result=marginalize_markov_nuisance_pmbm(
            self.model,epochs,self.fields,profile,projected,budget=self.budget)
        aa=nuisance_marginal(self.model,epochs,self.fields,profile,projected,algorithm='A',budget=self.budget)
        bb=nuisance_marginal(self.model,epochs,self.fields,profile,projected,algorithm='B',budget=self.budget)
        refs=[result['log_evidence'],aa['log_evidence'],bb['log_evidence']]
        if not all(math.isfinite(x) for x in refs) or max(refs)-min(refs)>1e-9:
            raise Refusal('durable nuisance-mixture A/B/PMBM independent evidence disagreement')
        return {
            'posterior_kind':'FINITE_NUISANCE_PATH_MIXTURE_OF_GAUSSIAN_CLUSTER_PMBM',
            'log_evidence':float(refs[0]),
            'independent_evidence':{'PMBM':float(refs[0]),'A':float(refs[1]),'B':float(refs[2])},
            'nuisance_state_posterior':result['nuisance_state_posterior'],
            'path_conditioned_pmbms':result['path_evidence'],
            'posterior_expected_live_count':result['posterior_expected_live_count'],
            'nuisance_model_digest':self.nuisance.digest,
            'represented_nuisance_paths':result['represented_nuisance_paths'],
            'reference_agreement_tolerance':1e-9,
        }

    def _compute(self,records,generation):
        if not records:
            raise Refusal('no source observations have been committed')
        epochs=self._epochs(records)
        graph=self._graph(records)
        active={o.event_id for o in records.values() if o.status=='ACTIVE'}
        subset=PoissonReturnProfile(
            {k:v for k,v in self.returns.mean_returns_by_event.items() if k in active},
            {k:v for k,v in self.returns.field_log_slopes_by_event.items() if k in active})
        result=self._conditional(epochs,subset) if self.nuisance is None else self._mixture(epochs,subset)
        result.update({
            'schema':'FFBBP_GAUSSIAN_CLUSTER_POSTERIOR_SNAPSHOT_V1',
            'generation':generation,
            'physical_epochs':len(self.windows),
            'source_count':len(records),
            'active_factor_count':len(graph.factors),
            'model_digest':self.model.digest,
            'frozen_return_profile_digest':self.returns.digest,
            'active_return_profile_digest':subset.digest,
            'conditional_field_digest':digest(self.fields),
            'observation_digest':digest([asdict(o) for o in sorted(records.values(),key=lambda o:o.event_id)]),
            'factor_graph':graph.summary(),
            'factor_graph_digest':graph.graph_digest,
            'numerical_scope':'BOUNDED_UNTRUNCATED_GAUSSIAN_CLUSTER_BINARY64',
            'source_authenticated':False,
            'scientific_claim':'SOFT_ONLY',
        })
        return result,graph

    def _replay_rows(self,rows,*,deep):
        records={};generation=0;head=ZERO;last=None
        for index,row in enumerate(rows,1):
            seq,kind,payload_json,prior,entry,gen,graph_hash,snapshot_json,snapshot_hash=row
            if type(seq) is not int or seq!=index or kind!='UPSERT' or prior!=head:
                raise Refusal('journal sequence, kind or prior digest mismatch')
            try:
                payload=json.loads(payload_json);snapshot=json.loads(snapshot_json)
            except (ValueError,TypeError) as exc:
                raise Refusal('journal contains malformed JSON') from exc
            if _json(payload)!=payload_json or _json(snapshot)!=snapshot_json:
                raise Refusal('journal JSON is not canonically serialized')
            if snapshot_hash!=digest(snapshot) or snapshot.get('generation')!=gen:
                raise Refusal('journal posterior digest or generation mismatch')
            calculated_entry=digest({'schema':SCHEMA,'seq':seq,'kind':kind,
                                     'prior':prior,'payload':payload,'generation':gen,
                                     'graph_digest':graph_hash,'snapshot_digest':snapshot_hash,
                                     'session_identity_digest':digest(self.identity)})
            if entry!=calculated_entry:
                raise Refusal('journal entry hash chain mismatch')
            records,_,_=self._admit(records,payload,generation)
            generation+=1
            if gen!=generation or snapshot.get('generation')!=generation or snapshot.get('model_digest')!=self.model.digest:
                raise Refusal('journal generation/model changed')
            if snapshot.get('factor_graph_digest')!=graph_hash:
                raise Refusal('journal factor graph binding mismatch')
            if deep:
                verified,graph=self._compute(records,generation)
                if graph.graph_digest!=graph_hash or digest(verified)!=snapshot_hash:
                    raise Refusal(f'journal prefix {index} disagrees with independently recomputed posterior')
            head=entry
            last=snapshot
        return records,generation,head,last

    def verify(self,*,deep=True):
        if deep and self.db.execute('PRAGMA quick_check').fetchone() != ('ok',):
            raise Refusal('SQLite database storage failed integrity check')
        rows=self._rows()
        records,generation,head,posterior=self._replay_rows(rows,deep=deep)
        return {'status':'PASS' if rows else 'PASS_EMPTY',
                'schema':SCHEMA,'operations':len(rows),'generation':generation,
                'head':head,'evidence_factors':sum(o.status=='ACTIVE' for o in records.values()),
                'physical_epochs':len(self.windows),'recomputed_each_prefix':bool(rows and deep),
                'independent_A_B_PMBM':bool(rows and deep),
                'source_authenticated':False,'scientific_claim':'SOFT_ONLY'}

    def upsert(self,opportunity:GaussianSensorOpportunity,*,expected_generation:int,
               expected_revision:int|None=None,fault_at:str|None=None):
        if not isinstance(opportunity,GaussianSensorOpportunity):
            raise Refusal('GaussianSensorOpportunity required')
        if fault_at not in (None,'BEFORE_INSERT','AFTER_INSERT','BEFORE_COMMIT'):
            raise Refusal('unsupported failure injection')
        _require_int(expected_generation,'expected_generation')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            rows=self._rows()
            # Re-run independent likelihoods against every prior committed
            # prefix before building on the database, not merely hash checks.
            old,generation,head,_=self._replay_rows(rows,deep=True)
            if generation!=expected_generation:
                raise Refusal('stale generation; reread latest posterior')
            previous=old.get(opportunity.event_id)
            if previous is not None and previous.digest==opportunity.digest:
                if expected_revision!=previous.revision:
                    raise Refusal('duplicate operation has stale source revision')
                self.db.execute('COMMIT')
                return {'status':'IDEMPOTENT_NO_CHANGE','generation':generation,'head':head}
            payload={'opportunity':asdict(opportunity),'expected_generation':expected_generation,
                     'expected_revision':expected_revision}
            modified,admitted,prior=self._admit(old,payload,generation)
            if len(rows)>=self.max_operations:
                raise Refusal('bounded durable operation log full')
            snapshot,graph=self._compute(modified,generation+1)
            if fault_at=='BEFORE_INSERT':
                raise RuntimeError('INJECTED_BEFORE_INSERT')
            seq=len(rows)+1
            snap_hash=digest(snapshot)
            entry=digest({'schema':SCHEMA,'seq':seq,'kind':'UPSERT','prior':head,
                          'payload':payload,'generation':generation+1,
                          'graph_digest':graph.graph_digest,'snapshot_digest':snap_hash,
                          'session_identity_digest':digest(self.identity)})
            self.db.execute('''INSERT INTO operation_log
                (seq,kind,payload,prior_hash,entry_hash,generation,graph_digest,snapshot,snapshot_digest)
                VALUES (?,?,?,?,?,?,?,?,?)''',
                (seq,'UPSERT',_json(payload),head,entry,generation+1,graph.graph_digest,_json(snapshot),snap_hash))
            if fault_at=='AFTER_INSERT':
                raise RuntimeError('INJECTED_AFTER_INSERT')
            if fault_at=='BEFORE_COMMIT':
                raise RuntimeError('INJECTED_BEFORE_COMMIT')
            self.db.execute('COMMIT')
            return {'status':'COMMITTED','generation':generation+1,'head':entry,
                    'snapshot_digest':snap_hash,'factor_graph_digest':graph.graph_digest,
                    'earliest_affected_epoch':min(opportunity.epoch,prior.epoch) if prior else opportunity.epoch,
                    'full_horizon_reanalysis':True,
                    'source_authenticated':False,'scientific_claim':'SOFT_ONLY'}
        except BaseException:
            self.db.execute('ROLLBACK')
            raise

    def result(self,*,deep=True):
        # WAL read transaction prevents a different process from advancing
        # between the independently verified head and the returned snapshot.
        self.db.execute('BEGIN')
        try:
            receipt=self.verify(deep=deep)
            if receipt['status']=='PASS_EMPTY':
                raise Refusal('no committed Gaussian-cluster posterior')
            snapshot=json.loads(self._rows()[-1][7])
            if snapshot.get('generation')!=receipt['generation']:
                raise Refusal('posterior changed between verified head and read')
            self.db.execute('COMMIT')
            return {'posterior':snapshot,'durability':receipt,'scientific_claim':'SOFT_ONLY'}
        except BaseException:
            self.db.execute('ROLLBACK')
            raise
