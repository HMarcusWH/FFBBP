"""E1 bounded finite-H/G durable revisions and atomic posterior commits.

Stores only explicitly admitted finite categorical research measurements. One
SQLite transaction commits an input revision, its source-dependency graph and
its recomputed posterior; a failed update leaves the previous state untouched.
Recovery independently reconstructs the posterior from the immutable operation
journal. No pickled state, inferred data independence, external attestation,
encrypted custody, production multi-tenancy or distributed exactly-once claim.
"""
from __future__ import annotations
from dataclasses import asdict
from pathlib import Path
import json
import sqlite3
import math

from .common import Refusal, digest, canonical
from .multisensor_group import (PhysicalEpoch,ObservationOpportunity,ExactGroupFieldFilter,
                                FiniteGroupFieldModel,FiniteSharedSensorNuisance)
from .evidence_graph import graph_for_epochs

SESSION_SCHEMA='FFBBP_EPOCH_DURABLE_SESSION_V1'


def _json(value):return canonical(value).decode('utf-8')


class DurableEpochSession:
    """SQLite-owned linearizable finite reference revision log; single DB writer.

    An update is computed while the SQLite IMMEDIATE writer lock is held. This
    deliberately favors correctness over throughput and is scoped to the tiny
    enumerated reference, not long-running GPU work. Future workers propose
    content-addressed results that must be revalidated before a short commit.
    """
    def __init__(self,path,model:FiniteGroupFieldModel,*,algorithm='A',
                 nuisance_profile:FiniteSharedSensorNuisance|None=None,
                 max_states=5000,max_transitions=1_000_000):
        if not isinstance(model,FiniteGroupFieldModel):raise Refusal('finite research model required')
        if algorithm not in ('A','B'):raise Refusal('reference algorithm A/B required')
        if nuisance_profile is not None:
            if not isinstance(nuisance_profile,FiniteSharedSensorNuisance):raise Refusal('nuisance profile')
            nuisance_profile.validate_for_model(model)
        for label,n in [('max_states',max_states),('max_transitions',max_transitions)]:
            if type(n) is not int or n<1:raise Refusal(label)
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        self.model=model;self.algorithm=algorithm;self.nuisance_profile=nuisance_profile
        self.max_states=max_states;self.max_transitions=max_transitions
        self.complete_model_digest=(model.model_digest if nuisance_profile is None else digest({
            'physical_model':model.model_digest,'shared_sensor_nuisance':nuisance_profile.profile_digest,
            'observation_measure':'CATEGORICAL_COUNT_POISSON_V1'}))
        self.identity={'schema':SESSION_SCHEMA,'complete_model_digest':self.complete_model_digest,
                       'algorithm':algorithm,'max_states':max_states,'max_transitions':max_transitions,
                       'source_status':'LOCAL_RESEARCH_NO_EXTERNAL_ATTESTATION'}
        self.db=sqlite3.connect(str(self.path),timeout=15.,isolation_level=None)
        self.db.execute('PRAGMA busy_timeout=15000')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('''CREATE TABLE IF NOT EXISTS session_identity (
              k TEXT PRIMARY KEY, v TEXT NOT NULL)''')
        self.db.execute('''CREATE TABLE IF NOT EXISTS operation_log (
              seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
              prev_hash TEXT NOT NULL, entry_hash TEXT NOT NULL,
              posterior TEXT NOT NULL, posterior_hash TEXT NOT NULL,
              graph_digest TEXT NOT NULL, generation INTEGER NOT NULL)''')
        stored=self.db.execute("SELECT v FROM session_identity WHERE k='identity'").fetchone()
        if stored is None:
            if self.db.execute('SELECT 1 FROM operation_log LIMIT 1').fetchone():
                raise Refusal('operation journal lacks model identity')
            self.db.execute('INSERT INTO session_identity VALUES(?,?)',('identity',_json(self.identity)))
        elif stored[0]!=_json(self.identity):
            self.db.close()
            raise Refusal('durable session model/algorithm/budget/source identity mismatch')

    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

    def _rows(self):
        return self.db.execute('''SELECT seq,kind,payload,prev_hash,entry_hash,posterior,
                                      posterior_hash,graph_digest,generation
                               FROM operation_log ORDER BY seq''').fetchall()

    def _timeline(self,rows,*,verify_hashes=True):
        epochs=[];latest='0'*64; generation=0
        for ix,row in enumerate(rows,1):
            seq,kind,payload_text,prev,entry,posterior_text,posterior_hash,graph_digest,g= row
            if seq!=ix or prev!=latest:raise Refusal('durable operation log chain/order mismatch')
            try:payload=json.loads(payload_text);posterior=json.loads(posterior_text)
            except (ValueError,TypeError) as exc:raise Refusal('malformed durable payload/posterior') from exc
            if _json(payload)!=payload_text or _json(posterior)!=posterior_text:
                raise Refusal('noncanonical durable JSON')
            if digest(posterior)!=posterior_hash:raise Refusal('durable posterior digest mismatch')
            expected=digest({'seq':seq,'kind':kind,'payload':payload,'prior':prev,
                             'posterior_hash':posterior_hash,'factor_graph_digest':graph_digest,
                             'model_digest':self.complete_model_digest,'generation':g})
            if expected!=entry:raise Refusal('durable operation hash mismatch')
            if kind=='APPEND':
                try:e=PhysicalEpoch.from_dict(payload['epoch'])
                except (KeyError,TypeError) as exc:raise Refusal('bad appended epoch') from exc
                if e.epoch!=len(epochs):raise Refusal('nonsequential durable epoch')
                if epochs and e.event_time<=epochs[-1].event_time:raise Refusal('nonmonotone event-time journal')
                epochs.append(e)
            elif kind=='CORRECT':
                try:
                    ix_epoch=payload['epoch_index'];src=payload['source_id'];event=payload['event_id']
                    repl=ObservationOpportunity.from_dict(payload['replacement'])
                    lag=payload['lag']
                except (KeyError,TypeError) as exc:raise Refusal('bad corrected opportunity') from exc
                if type(ix_epoch) is not int or not 0<=ix_epoch<len(epochs):raise Refusal('correction epoch index')
                if type(lag) is not int or lag<0 or len(epochs)-1-ix_epoch>lag:
                    raise Refusal('correction lag window')
                current=epochs[ix_epoch]
                matches=[o for o in current.opportunities if o.source_id==src and o.event_id==event]
                if len(matches)!=1:raise Refusal('correction original event missing')
                old=matches[0]
                if (repl.source_id,repl.event_id)!=(src,event) or repl.revision!=old.revision+1:
                    raise Refusal('correction identity or nonconsecutive revision')
                if payload['old_factor_digest']!=old.factor_digest or repl.factor_digest==old.factor_digest:
                    raise Refusal('correction previous factor mismatch')
                ops=tuple(repl if o==old else o for o in current.opportunities)
                epochs[ix_epoch]=PhysicalEpoch(current.epoch,current.event_time,ops,current.epoch_id)
                generation+=1
            else:raise Refusal('unknown durable event kind')
            if g!=generation:raise Refusal('durable generation mismatch')
            if posterior.get('generation')!=generation or posterior.get('model_digest')!=self.complete_model_digest:
                raise Refusal('durable posterior generation/model mismatch')
            latest=entry
        return epochs,latest,generation

    def _compute(self,epochs,gen):
        graph=graph_for_epochs(epochs,self.complete_model_digest)
        f=ExactGroupFieldFilter(self.model,nuisance_profile=self.nuisance_profile,
                                max_states=self.max_states,max_transitions=self.max_transitions)
        f.generation=gen
        result=f.run(epochs,algorithm=self.algorithm)
        return result,graph

    def _commit(self,kind,payload,*,fault_at=None):
        if kind not in ('APPEND','CORRECT'):raise Refusal('durable operation kind')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            rows=self._rows()
            epochs,prior,generation=self._timeline(rows)
            if kind=='APPEND':
                epoch=PhysicalEpoch.from_dict(payload['epoch'])
                if epoch.epoch<len(epochs):
                    if epoch==epochs[epoch.epoch]:
                        self.db.execute('COMMIT')
                        return {'status':'DUPLICATE','head':prior,'generation':generation}
                    raise Refusal('changed prior epoch needs explicit correction')
                if epoch.epoch!=len(epochs):raise Refusal('cannot skip physical epoch')
                if epochs and epoch.event_time<=epochs[-1].event_time:raise Refusal('nonmonotone physical time')
                new_epochs=epochs+[epoch]
            else:
                source_id=payload['source_id'];event_id=payload['event_id']
                ix=payload['epoch_index'];lag=payload['lag']
                repl=ObservationOpportunity.from_dict(payload['replacement'])
                if type(ix) is not int or not 0<=ix<len(epochs):raise Refusal('correction epoch')
                if type(lag) is not int or lag<0 or len(epochs)-1-ix>lag:raise Refusal('correction replay lag exceeded')
                current=epochs[ix]
                orig=[op for op in current.opportunities if op.source_id==source_id and op.event_id==event_id]
                if len(orig)!=1:raise Refusal('correction event not found')
                old=orig[0]
                if repl==old:
                    self.db.execute('COMMIT');return {'status':'DUPLICATE','head':prior,'generation':generation}
                if repl.source_id!=source_id or repl.event_id!=event_id:
                    raise Refusal('correction must preserve source event identity')
                if repl.revision!=old.revision+1:raise Refusal('correction requires consecutive revision')
                if payload['old_factor_digest']!=old.factor_digest:raise Refusal('stale correction previous factor')
                new_epochs=list(epochs)
                updated=PhysicalEpoch(current.epoch,current.event_time,
                    tuple(repl if x==old else x for x in current.opportunities),current.epoch_id)
                new_epochs[ix]=updated
                generation+=1
            result,graph=self._compute(new_epochs,generation)
            if fault_at=='BEFORE_INSERT':raise RuntimeError('INJECTED_BEFORE_INSERT')
            seq=len(rows)+1
            posterior_hash=digest(result)
            entry=digest({'seq':seq,'kind':kind,'payload':payload,'prior':prior,
                          'posterior_hash':posterior_hash,'factor_graph_digest':graph.graph_digest,
                          'model_digest':self.complete_model_digest,'generation':generation})
            self.db.execute('''INSERT INTO operation_log
                (seq,kind,payload,prev_hash,entry_hash,posterior,posterior_hash,graph_digest,generation)
                VALUES (?,?,?,?,?,?,?,?,?)''',
                (seq,kind,_json(payload),prior,entry,_json(result),posterior_hash,graph.graph_digest,generation))
            if fault_at=='AFTER_INSERT':raise RuntimeError('INJECTED_AFTER_INSERT')
            self.db.execute('COMMIT')
            return {'status':'COMMITTED','head':entry,'generation':generation,'seq':seq,
                    'posterior_digest':posterior_hash,'factor_graph_digest':graph.graph_digest,
                    'source_authenticity':'NOT_ESTABLISHED'}
        except Exception:
            self.db.execute('ROLLBACK')
            raise

    def append(self,epoch:PhysicalEpoch,*,fault_at=None):
        if not isinstance(epoch,PhysicalEpoch):raise Refusal('PhysicalEpoch required')
        return self._commit('APPEND',{'epoch':asdict(epoch)},fault_at=fault_at)

    def correct(self,*,epoch_index:int,source_id:str,event_id:str,replacement:ObservationOpportunity,
                lag:int=3,expected_old_factor_digest:str|None=None,fault_at=None):
        if not isinstance(replacement,ObservationOpportunity):raise Refusal('replacement opportunity')
        # An explicit CAS on the old factor makes competing identical revisions
        # deterministic: the losing writer must reread and choose a new version.
        if expected_old_factor_digest is None:
            epochs,_,_=self._timeline(self._rows())
            if type(epoch_index) is not int or not 0<=epoch_index<len(epochs):raise Refusal('correction epoch')
            old=[o for o in epochs[epoch_index].opportunities if o.source_id==source_id and o.event_id==event_id]
            if len(old)!=1:raise Refusal('correction event not found')
            expected_old_factor_digest=old[0].factor_digest
        return self._commit('CORRECT',{
            'epoch_index':epoch_index,'source_id':source_id,'event_id':event_id,
            'replacement':asdict(replacement),'lag':lag,'old_factor_digest':expected_old_factor_digest},fault_at=fault_at)

    def verify(self,*,deep=True,independent_reference=False):
        rows=self._rows()
        epochs,head,generation=self._timeline(rows)
        if not rows:return {'status':'PASS_EMPTY','head':head,'operations':0,'generation':0,'source_authenticated':False}
        last=rows[-1]
        posterior=json.loads(last[5]);graph=graph_for_epochs(epochs,self.complete_model_digest)
        if graph.graph_digest!=last[7]:raise Refusal('durable factor graph disagrees with journal')
        if deep:
            # Every historical committed prefix is recomputed, not merely the
            # final repaired state. A chain with a forged old snapshot but an
            # intact final posterior still fails verification.
            for ix,row in enumerate(rows,1):
                history,_,g=self._timeline(rows[:ix])
                historical_result,historical_graph=self._compute(history,g)
                if digest(historical_result)!=row[6] or historical_graph.graph_digest!=row[7]:
                    raise Refusal(f'durable historical prefix {ix} disagrees with fresh replay')
            expected=historical_result
            if digest(expected)!=digest(posterior):raise Refusal('durable posterior disagrees with fresh replay')
            if independent_reference:
                other=ExactGroupFieldFilter(self.model,nuisance_profile=self.nuisance_profile,
                                            max_states=self.max_states,max_transitions=self.max_transitions)
                other.generation=generation
                alt=other.run(epochs,algorithm='B' if self.algorithm=='A' else 'A')
                if abs(alt['log_evidence']-expected['log_evidence'])>1e-10:
                    raise Refusal('independent A/B durable evidence disagreement')
                for name,p in expected['entity_existence'].items():
                    if abs(alt['entity_existence'][name]-p)>1e-10:
                        raise Refusal('independent A/B posterior disagreement')
        return {'status':'PASS','operations':len(rows),'epochs':len(epochs),
                'generation':generation,'head':head,'factor_graph_digest':graph.graph_digest,
                'admitted_likelihood_factors':len(graph.factors),
                'deep_replay':deep,'independent_reference':bool(independent_reference and deep),
                'source_authenticated':False,'operational_authorization':False}

    def result(self):
        checked=self.verify(deep=False)
        if checked['status']=='PASS_EMPTY':raise Refusal('no stored observations')
        stored=json.loads(self._rows()[-1][5])
        return {'posterior':stored,'durability':checked,'claim_status':'SOFT_ONLY'}
