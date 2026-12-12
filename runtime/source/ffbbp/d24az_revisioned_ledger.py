"""D24AZ: durable exact-rational, revision-aware evidence ledger.

SCOPE: one explicitly bound D24AY 16-world SYNTHETIC_TEST_ONLY prior.
This is not native W3/W4 integration, a trusted source authentication service,
worker sandbox, continuous-Beta certificate or operational posterior authority.

A source-case revision contains exactly ONE atomic factor block (possibly two
co-timed sensors sharing a nuisance). An event replaces the active revision of
that block transactionally, rather than multiplying the new likelihood onto
already-consumed evidence. Only the global owner normalizes. Full event history
is retained; replay recomputes rather than treating snapshots as truth.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction as Q
from pathlib import Path
from contextlib import closing
from typing import Callable
import hashlib
import json
import os
import sqlite3

from ffbbp.d24ay_hgco_typed_pilot import (
    MODEL_ID, INDEPENDENCE, SourceOpportunity, SourceCase, JointFiniteModel,
    LikelihoodProposal, World, Refusal, canonical_digest, example_model,
    example_case, example_factors,
)

SCHEMA = 'FFBBP_D24AZ_REVISIONED_FACTOR_JOURNAL_V1'
PROFILE = 'D24AY_16_WORLD_EXACT_RATIONAL_SYNTHETIC_ONLY'
CLAIM = 'PRIVATE_SOFT_ONLY_NOT_OPERATIONAL'
ALLOWED_ROLES = ('CONDITIONAL_LIKELIHOOD_ONLY',)


def strict_int(x, minimum=0):
    if type(x) is not int or x < minimum:
        raise Refusal('integer/epoch/revision invalid')
    return x


def qstr(x):
    if type(x) is not Q: raise Refusal('exact Fraction required')
    return str(x)


def decode_q(s):
    if type(s) is not str or len(s) > 2048 or not s:
        raise Refusal('bad rational encoding')
    try: result = Q(s)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise Refusal('bad rational encoding') from exc
    if str(result) != s: raise Refusal('noncanonical rational encoding')
    return result


def stable_json(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)


def source_record(case):
    return {'model_id': case.model_id, 'source_revision': case.source_revision,
            'source_class': case.source_class,
            'observations': [o.record() for o in sorted(case.observations, key=lambda q:(q.epoch,q.block_id,q.sensor))],
            'derived_raw_roots': list(case.derived_raw_roots),
            'factor_commitments': [[x,y] for x,y in case.factor_commitments],
            'conditional_independence_declaration': case.conditional_independence_declaration}


def parse_case(d):
    if type(d) is not dict or set(d) != {'model_id','source_revision','source_class','observations',
        'derived_raw_roots','factor_commitments','conditional_independence_declaration'}:
        raise Refusal('case shape mismatch')
    observations=[]
    for row in d['observations']:
        if type(row) is not dict or set(row) != {'block_id','epoch','sensor','port','status','marks','raw_root','shared_nuisance','exposure'}:
            raise Refusal('opportunity shape mismatch')
        if type(row['marks']) is not list: raise Refusal('marks not a list')
        marks=tuple(decode_q(x) for x in row['marks'])
        exposure=None if row['exposure'] is None else decode_q(row['exposure'])
        observations.append(SourceOpportunity(row['block_id'],row['epoch'],row['sensor'],row['port'],
                          row['status'],marks,row['raw_root'],row['shared_nuisance'],exposure))
    return SourceCase(d['model_id'],d['source_revision'],d['source_class'],tuple(observations),
        tuple(d['derived_raw_roots']),tuple(tuple(x) for x in d['factor_commitments']),d['conditional_independence_declaration'])


def proposal_record(p):
    return {'block_id':p.block_id,'source_case_sha256':p.source_case_sha256,
            'model_digest':p.model_digest,'port':p.port,'base_measure':p.base_measure,
            'likelihoods':[qstr(x) for x in p.likelihoods],'role':p.role}


def parse_proposal(d):
    if type(d) is not dict or set(d)!={'block_id','source_case_sha256','model_digest','port','base_measure','likelihoods','role'}:
        raise Refusal('proposal shape mismatch')
    if type(d['likelihoods']) is not list: raise Refusal('likelihoods must be list')
    return LikelihoodProposal(d['block_id'],d['source_case_sha256'],d['model_digest'],
        d['port'],d['base_measure'],tuple(decode_q(x) for x in d['likelihoods']),d['role'])


@dataclass(frozen=True)
class FactorRevision:
    block_id: str
    revision: int
    supersedes: int|None
    physical_time: Q
    clock_contract: str
    source_case: SourceCase
    proposal: LikelihoodProposal
    # Derived projections are declared but never independently multiplied.
    derived_edges: tuple[tuple[str,tuple[str,...]],...] = ()
    worker_role: str = 'CONDITIONAL_LIKELIHOOD_ONLY'

    def validate(self, model):
        strict_int(self.revision,1)
        if self.supersedes is not None: strict_int(self.supersedes,1)
        if type(self.physical_time) is not Q or self.physical_time<0:
            raise Refusal('physical time must be exact nonnegative rational')
        if self.clock_contract!='EXACT_EPOCH_TIME':
            raise Refusal('UNCERTAIN_CLOCK_NOT_MARGINALIZED')
        if self.worker_role not in ALLOWED_ROLES or self.proposal.role != self.worker_role:
            raise Refusal('unqualified worker role')
        if model.model_id!=MODEL_ID or self.source_case.model_id!=model.model_id:
            raise Refusal('synthetic model mismatch')
        if type(self.block_id) is not str or not self.block_id or len(self.block_id)>128:
            raise Refusal('invalid factor block ID')
        if self.source_case.source_revision != f'{self.block_id}:r{self.revision}':
            raise Refusal('stale/noncanonical block-local source revision')
        blocks=self.source_case.blocks()
        if set(blocks)!={self.block_id} or self.proposal.block_id!=self.block_id:
            raise Refusal('one fully joint source block per revision required')
        if len(self.source_case.factor_commitments)!=1:
            raise Refusal('source factor commitment not singular and complete')
        if self.proposal.source_case_sha256!=self.source_case.case_sha256 or self.proposal.model_digest!=model.digest:
            raise Refusal('source/model digest mismatch')
        if self.proposal.port!=blocks[self.block_id][0].port or self.proposal.table_sha256!=dict(self.source_case.factor_commitments)[self.block_id]:
            raise Refusal('factor hash/type/port changed')
        if self.source_case.conditional_independence_declaration!=INDEPENDENCE:
            raise Refusal('cross-block independence not declared')
        for o in blocks[self.block_id]:
            if self.physical_time<0 or o.epoch<0:raise Refusal('bad time')
        roots={o.raw_root for o in blocks[self.block_id] if o.raw_root is not None}
        if any(k not in roots for k in self.source_case.derived_raw_roots):
            raise Refusal('derived feature requires same joint raw-source factor')
        if type(self.derived_edges) is not tuple:raise Refusal('derived edges invalid')
        known=set(roots)
        for edge in self.derived_edges:
            if (type(edge) is not tuple or len(edge)!=2 or type(edge[0]) is not str
                or not edge[0] or type(edge[1]) is not tuple or not edge[1]
                or any(type(x)is not str or x not in known for x in edge[1])
                or edge[0] in known):
                raise Refusal('derived dependency DAG invalid, cyclic or cross-source')
            known.add(edge[0])
        if any(q<0 for q in self.proposal.likelihoods):raise Refusal('negative factor')
        if all(o.status=='UNAVAILABLE' for o in blocks[self.block_id]) and any(x!=1 for x in self.proposal.likelihoods):
            raise Refusal('unavailable factor not neutral')
        if (self.proposal.port=='EXPOSURE_COUNT' and
            all(o.status=='ACTIVE' and o.exposure==0 for o in blocks[self.block_id]) and
            any(x!=1 for x in self.proposal.likelihoods)):
            raise Refusal('zero exposure / zero event must be neutral')
        return True

    @property
    def epoch(self):
        return next(iter(self.source_case.blocks().values()))[0].epoch

    def record(self):
        return {'schema':SCHEMA, 'block_id':self.block_id,'revision':self.revision,
            'supersedes':self.supersedes,'physical_time':qstr(self.physical_time),
            'clock_contract':self.clock_contract,'source_case':source_record(self.source_case),
            'proposal':proposal_record(self.proposal),
            'derived_edges':[[n,list(p)] for n,p in self.derived_edges],
            'worker_role':self.worker_role}

    @classmethod
    def from_record(cls,d):
        if type(d) is not dict or set(d)!={'schema','block_id','revision','supersedes','physical_time',
            'clock_contract','source_case','proposal','derived_edges','worker_role'} or d['schema']!=SCHEMA:
            raise Refusal('factor revision schema mismatch')
        if type(d['derived_edges']) is not list: raise Refusal('bad derived edge encoding')
        o=cls(d['block_id'],d['revision'],d['supersedes'],decode_q(d['physical_time']),
              d['clock_contract'],parse_case(d['source_case']),parse_proposal(d['proposal']),
              tuple((q[0],tuple(q[1])) for q in d['derived_edges']),d['worker_role'])
        if stable_json(o.record())!=stable_json(d):raise Refusal('noncanonical source revision')
        return o


def issue_synthetic_revision(block_id: str, revision: int, *, b_status='ACTIVE',
    count_mark=Q(1), count_exposure=Q(2), physical_time=None, derived_edges=()):
    """Fixture emitter, not a source authentication or native-model integration."""
    strict_int(revision,1)
    base=example_case(b_status,count_exposure,count_mark)
    if block_id not in base.blocks():raise Refusal('unknown synthetic source block')
    obs=base.blocks()[block_id]
    partial=SourceCase(MODEL_ID,f'{block_id}:r{revision}','SYNTHETIC_TEST_ONLY',obs,
        tuple(x for x in base.derived_raw_roots if any(o.raw_root==x for o in obs)),
        (),INDEPENDENCE)
    model=example_model()
    proposal=example_factors(model,partial)[0]
    committed=replace(partial,factor_commitments=((block_id,proposal.table_sha256),))
    proposal=example_factors(model,committed)[0]
    if physical_time is None:physical_time=Q(obs[0].epoch)
    o=FactorRevision(block_id,revision,revision-1 if revision>1 else None,
        physical_time,'EXACT_EPOCH_TIME',committed,proposal,tuple(derived_edges))
    o.validate(model)
    return o


def check_global(blocks:dict[str,FactorRevision],max_lag_epochs:int):
    # Contract about independent conditional blocks; same raw origin cannot
    # generate two likelihood factors even through derived appearance/pose.
    all_roots={}; all_nuisance={}; clocks={}
    for block_id,r in sorted(blocks.items()):
        epoch=r.epoch
        if epoch in clocks and clocks[epoch]!=r.physical_time:
            raise Refusal('co-epoch physical clock disagreement')
        clocks[epoch]=r.physical_time
        for o in r.source_case.blocks()[block_id]:
            if o.raw_root is not None:
                if o.raw_root in all_roots and all_roots[o.raw_root]!=block_id:
                    raise Refusal('raw origin/derived evidence multiplied twice')
                all_roots[o.raw_root]=block_id
            if o.shared_nuisance is not None:
                key=(epoch,o.shared_nuisance)
                if key in all_nuisance and all_nuisance[key]!=block_id:
                    raise Refusal('shared co-timed nuisance was split across factors')
                all_nuisance[key]=block_id
    epochs=sorted(clocks)
    if any(clocks[e]>=clocks[f] for e,f in zip(epochs,epochs[1:])):
        raise Refusal('physical epoch order violates clock')
    return True


def recompute(model, blocks):
    masses=list(model.prior)
    for key in sorted(blocks,key=lambda k:(blocks[k].epoch,k)):
        for i,q in enumerate(blocks[key].proposal.likelihoods):masses[i]*=q
    z=sum(masses,Q(0))
    if z<=0: raise Refusal('NUMERIC_INCONCLUSIVE: nonpositive total evidence')
    posterior=tuple(x/z for x in masses)
    return {'evidence':str(z), 'posterior':[str(x) for x in posterior],
        'marginals':{name:[str(sum((posterior[i] for i,w in enumerate(model.worlds)
                   if getattr(w,name)==v),Q(0))) for v in (0,1)]
                   for name in ('H','G','C','O')},
        'active_blocks':[{ 'block_id':k,'revision':blocks[k].revision,'epoch':blocks[k].epoch,
             'source_case_sha256':blocks[k].source_case.case_sha256,
             'factor_sha256':blocks[k].proposal.table_sha256} for k in sorted(blocks)]}


def chain_sha(generation,prev,event_sha):
    return canonical_digest({'schema':SCHEMA,'generation':generation,'prev_digest':prev,'event_sha256':event_sha})


class DurablePosteriorOwner:
    def __init__(self, path, model=None, *, max_lag_epochs=1):
        self.path=Path(path)
        if model is None:model=example_model()
        if not isinstance(model,JointFiniteModel) or model.model_id!=MODEL_ID:
            raise Refusal('only D24AY finite synthetic model admitted')
        strict_int(max_lag_epochs)
        self.model=model
        self.max_lag_epochs=max_lag_epochs
        if self.path.exists() and self.path.is_symlink():raise Refusal('symlink database denied')
        if not self.path.parent.is_dir():raise Refusal('database parent missing')
        if not self.path.exists():
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600)
            os.close(fd)
        self._initialize()
        self.verify()

    def _connect(self):
        c=sqlite3.connect(str(self.path),timeout=5,isolation_level=None)
        c.execute('PRAGMA trusted_schema=OFF')
        c.execute('PRAGMA busy_timeout=5000')
        c.execute('PRAGMA journal_mode=DELETE')
        c.execute('PRAGMA synchronous=FULL')
        c.execute('PRAGMA foreign_keys=ON')
        return c

    def _initialize(self):
        with closing(self._connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS events(generation INTEGER PRIMARY KEY, block_id TEXT NOT NULL, revision INTEGER NOT NULL, body TEXT NOT NULL, body_sha TEXT NOT NULL, prev_sha TEXT NOT NULL, event_sha TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS active(block_id TEXT PRIMARY KEY, revision INTEGER NOT NULL, generation INTEGER NOT NULL, body TEXT NOT NULL, body_sha TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS checkpoints(generation INTEGER PRIMARY KEY, snapshot TEXT NOT NULL, snapshot_sha TEXT NOT NULL)')
            if c.execute('SELECT COUNT(*) FROM meta').fetchone()[0]==0:
                for k,v in {'schema':SCHEMA,'model_digest':self.model.digest,
                    'max_lag_epochs':str(self.max_lag_epochs),'claim':CLAIM}.items():
                    c.execute('INSERT INTO meta VALUES (?,?)',(k,v))
                s=stable_json(recompute(self.model,{}))
                c.execute('INSERT INTO checkpoints VALUES (0,?,?)',(s,hashlib.sha256(s.encode()).hexdigest()))
            c.execute('COMMIT')

    def _load(self,c):
        meta=dict(c.execute('SELECT key,value FROM meta'))
        if meta!={'schema':SCHEMA,'model_digest':self.model.digest,
            'max_lag_epochs':str(self.max_lag_epochs),'claim':CLAIM}:
            raise Refusal('model/profile/policy identity mismatch')
        events=c.execute('SELECT generation,block_id,revision,body,body_sha,prev_sha,event_sha FROM events ORDER BY generation').fetchall()
        checkpoints=c.execute('SELECT generation,snapshot,snapshot_sha FROM checkpoints ORDER BY generation').fetchall()
        if len(checkpoints)!=len(events)+1:raise Refusal('checkpoint count disagreement')
        known={};prev='GENESIS';out=[]
        for idx,item in enumerate(events,1):
            gen,block,rev,body,sha,old,evsha=item
            if gen!=idx or old!=prev or hashlib.sha256(body.encode()).hexdigest()!=sha or chain_sha(gen,prev,sha)!=evsha:
                raise Refusal('event chain digest/generation broken')
            try:r=FactorRevision.from_record(json.loads(body))
            except (TypeError,ValueError,KeyError,IndexError,AttributeError) as exc:
                raise Refusal('journal event body invalid') from exc
            r.validate(self.model)
            if r.block_id!=block or r.revision!=rev:raise Refusal('journal event header mismatch')
            previous=known.get(block)
            if rev != (previous.revision+1 if previous else 1) or r.supersedes!=(previous.revision if previous else None):
                raise Refusal('improper source correction sequence')
            known[block]=r
            check_global(known,self.max_lag_epochs)
            snap=recompute(self.model,known)
            chk=checkpoints[idx]
            if chk[0]!=gen or chk[1]!=stable_json(snap) or chk[2]!=hashlib.sha256(chk[1].encode()).hexdigest():
                raise Refusal('durable snapshot/posterior mismatch')
            prev=evsha;out.append((gen,block,rev,body,sha,evsha))
        chk0=checkpoints[0]
        if chk0[0]!=0 or chk0[1]!=stable_json(recompute(self.model,{})) or chk0[2]!=hashlib.sha256(chk0[1].encode()).hexdigest():
            raise Refusal('initial prior checkpoint invalid')
        active_rows=c.execute('SELECT block_id,revision,generation,body,body_sha FROM active ORDER BY block_id').fetchall()
        last_by_block={}
        for gen,block,rev,body,sha,evsha in out:last_by_block[block]=(block,rev,gen,body,sha)
        if active_rows!=sorted(last_by_block.values()):
            raise Refusal('active projection differs from immutable event chain')
        return known, len(events), prev, json.loads(checkpoints[-1][1])

    def verify(self):
        with closing(self._connect()) as c:
            c.execute('BEGIN')
            blocks,generation,digest,snapshot=self._load(c)
            c.execute('COMMIT')
        return {'verified':True,'generation':generation,'journal_tip':digest,'active_blocks':len(blocks),
            'claim':CLAIM,'snapshot':snapshot}

    def commit(self, revision:FactorRevision, *, expected_generation:int,
               fault_hook:Callable[[str],None]|None=None):
        if not isinstance(revision,FactorRevision):raise Refusal('typed factor revision required')
        strict_int(expected_generation)
        revision.validate(self.model)
        body=stable_json(revision.record()); body_sha=hashlib.sha256(body.encode()).hexdigest()
        with closing(self._connect()) as c:
            c.execute('BEGIN IMMEDIATE')
            blocks,generation,prev,_=self._load(c)
            current=blocks.get(revision.block_id)
            # Retry is idempotent even if the original client generation is stale.
            if current is not None and revision.revision==current.revision:
                if stable_json(current.record())==body:
                    c.execute('ROLLBACK')
                    return {'idempotent':True,**self.verify()}
                raise Refusal('same source revision but different content/likelihood')
            if expected_generation!=generation:
                raise Refusal('stale expected owner generation')
            expected_rev=(current.revision+1) if current else 1
            if revision.revision!=expected_rev or revision.supersedes!=(current.revision if current else None):
                raise Refusal('stale/silent source replacement; explicit linear correction required')
            # Late arrival bounded by configured exact physical epoch window.
            highest=max((r.epoch for r in blocks.values()),default=revision.epoch)
            if highest-revision.epoch > self.max_lag_epochs:
                raise Refusal('out-of-sequence factor beyond admitted bounded replay lag')
            updated={**blocks,revision.block_id:revision}
            check_global(updated,self.max_lag_epochs)
            snap=recompute(self.model,updated)
            gen=generation+1;ev_sha=chain_sha(gen,prev,body_sha)
            if fault_hook:fault_hook('AFTER_PREPARE')
            c.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',(gen,revision.block_id,revision.revision,body,body_sha,prev,ev_sha))
            c.execute('INSERT OR REPLACE INTO active VALUES (?,?,?,?,?)',(revision.block_id,revision.revision,gen,body,body_sha))
            if fault_hook:fault_hook('AFTER_EVENT_AND_ACTIVE')
            snapshot_json=stable_json(snap)
            c.execute('INSERT INTO checkpoints VALUES (?,?,?)',(gen,snapshot_json,hashlib.sha256(snapshot_json.encode()).hexdigest()))
            if fault_hook:fault_hook('AFTER_CHECKPOINT_BEFORE_COMMIT')
            c.execute('COMMIT')
            if fault_hook:fault_hook('AFTER_COMMIT')
        return {'idempotent':False,'verified':True,'generation':gen,'journal_tip':ev_sha,
                'active_blocks':len(updated),'replay_from_epoch':min(revision.epoch,highest),
                'claim':CLAIM,'snapshot':snap}
