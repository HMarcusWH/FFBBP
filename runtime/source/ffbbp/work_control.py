"""FFBBP-native, AllfatherChess-inspired serial work admission and evidence.

Design adaptation, not copied chess code. Work grants authorize resources,
not Bayesian evidence multiplication, mathematical correctness, or external
claims. No multi-host scheduler, durable exactly-once execution or learned VoC
is claimed. Source/target generations and manifest hashes are mandatory.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from threading import RLock
from pathlib import Path
import json
import math
import os
import time

from .common import Refusal, BudgetExceeded, digest, canonical

CAPABILITIES=frozenset(('EPOCH_EXACT','ASSOCIATION_REFERENCE','GROUP_REFERENCE','SENSOR_DECODE',
                        'DETECT','POSE','REID','FIELD_PARTICLE','NULL_MODEL','REPLAY','REFERENCE_CHECK'))
UNITS=frozenset(('world_transitions','association_hypotheses','sensor_frames','group_partitions',
                 'field_particles','solver_iterations','verification_cases'))


def _id(v,name):
    if not isinstance(v,str) or not v or len(v)>256 or '\x00' in v:raise Refusal(f'{name} invalid')
    return v


def _sha(v,name):
    if not isinstance(v,str) or len(v)!=64 or any(c not in '0123456789abcdef' for c in v):
        raise Refusal(f'{name} must be lowercase SHA-256')
    return v


def _nonnegative(v,name):
    if type(v) not in (int,float) or not math.isfinite(v) or v<0:raise Refusal(f'{name} must be finite nonnegative')
    return float(v)


@dataclass(frozen=True)
class WorkProposal:
    capability:str
    target_digest:str
    model_digest:str
    source_digest:str
    generation:int
    input_digest:str
    worker_profile:str
    native_unit:str
    native_limit:int
    cpu_budget_ms:float
    gpu_budget_ms:float
    memory_budget_bytes:int
    deadline_ms:float
    factor_digests:tuple[str,...]
    evidence_partition:str='EXPERIMENT'

    def __post_init__(self):
        if self.capability not in CAPABILITIES:raise Refusal('unregistered capability')
        for name in ('target_digest','model_digest','source_digest','input_digest'):
            _sha(getattr(self,name),name)
        _id(self.worker_profile,'worker profile')
        if type(self.generation) is not int or self.generation<0:raise Refusal('generation')
        if self.native_unit not in UNITS:raise Refusal('unregistered native work unit')
        if type(self.native_limit) is not int or self.native_limit<=0:raise Refusal('native limit')
        for name in ('cpu_budget_ms','gpu_budget_ms','deadline_ms'):
            _nonnegative(getattr(self,name),name)
        if self.deadline_ms<=0 or self.cpu_budget_ms+self.gpu_budget_ms<=0:raise Refusal('nonzero resource/deadline required')
        if type(self.memory_budget_bytes) is not int or self.memory_budget_bytes<0:raise Refusal('memory budget')
        if self.evidence_partition not in ('TRAIN','SELECT','CONFIRM','AUDIT','EXPERIMENT'):
            raise Refusal('evidence partition')
        if not isinstance(self.factor_digests,tuple) or len(set(self.factor_digests))!=len(self.factor_digests):
            raise Refusal('duplicate factor IDs')
        for item in self.factor_digests:_sha(item,'factor digest')

    @property
    def proposal_digest(self):return digest(asdict(self))


@dataclass(frozen=True)
class WorkGrant:
    proposal:WorkProposal
    issued_tick:int
    reservation_id:int
    source_lock_digest:str
    authority:str='RESOURCE_ONLY'

    def __post_init__(self):
        if type(self.issued_tick) is not int or self.issued_tick<0:raise Refusal('issued tick')
        if type(self.reservation_id) is not int or self.reservation_id<=0:raise Refusal('reservation id')
        _sha(self.source_lock_digest,'source lock')
        if self.authority!='RESOURCE_ONLY':raise Refusal('grant may not authorize scientific claims')

    @property
    def grant_id(self):return digest(asdict(self))


class BudgetLedger:
    """Reservation/settlement with a thread-safe ledger and hash-chained audit."""
    def __init__(self,*,cpu_total_ms:float,gpu_total_ms:float=0.,memory_limit_bytes:int=512_000_000,
                 source_lock_digest:str='0'*64,generation:int=0):
        self.cpu_total_ms=_nonnegative(cpu_total_ms,'cpu total')
        self.gpu_total_ms=_nonnegative(gpu_total_ms,'gpu total')
        if self.cpu_total_ms+self.gpu_total_ms<=0:raise Refusal('total compute budget')
        if type(memory_limit_bytes) is not int or memory_limit_bytes<0:raise Refusal('memory limit')
        if type(generation) is not int or generation<0:raise Refusal('generation')
        self.memory_limit_bytes=memory_limit_bytes
        self.source_lock_digest=_sha(source_lock_digest,'source lock')
        self.generation=generation
        self._lock=RLock();self._issued=0;self._reserved={};self._spent_cpu=0.;self._spent_gpu=0.;self.journal=[]
        self._last_hash='0'*64
        self._record('initialize',cpu_total_ms=self.cpu_total_ms,gpu_total_ms=self.gpu_total_ms,
                     memory_limit_bytes=self.memory_limit_bytes)

    def _record(self,event,**kwargs):
        row={'sequence':len(self.journal),'type':event,'source_lock_digest':self.source_lock_digest,
             'previous_hash':self._last_hash,'generation':self.generation,**kwargs}
        row['entry_hash']=digest(row)
        self.journal.append(row)
        self._last_hash=row['entry_hash']
        return row

    def _available(self):
        reserved_cpu=sum(g.proposal.cpu_budget_ms for g in self._reserved.values())
        reserved_gpu=sum(g.proposal.gpu_budget_ms for g in self._reserved.values())
        return self.cpu_total_ms-self._spent_cpu-reserved_cpu,self.gpu_total_ms-self._spent_gpu-reserved_gpu

    def admit(self,proposal:WorkProposal):
        if not isinstance(proposal,WorkProposal):raise Refusal('invalid work proposal')
        with self._lock:
            if proposal.generation!=self.generation:raise Refusal('stale generation')
            if proposal.memory_budget_bytes>self.memory_limit_bytes:raise BudgetExceeded('memory envelope')
            a,b=self._available()
            if proposal.cpu_budget_ms>a+1e-8 or proposal.gpu_budget_ms>b+1e-8:raise BudgetExceeded('reservation exceeds shared envelope')
            self._issued+=1
            grant=WorkGrant(proposal,self._issued,self._issued,self.source_lock_digest)
            self._reserved[grant.grant_id]=grant
            self._record('admit',grant_id=grant.grant_id,proposal_digest=proposal.proposal_digest,
                         reserve_cpu_ms=proposal.cpu_budget_ms,reserve_gpu_ms=proposal.gpu_budget_ms)
            return grant

    def _require_open(self,grant):
        if not isinstance(grant,WorkGrant) or grant.grant_id not in self._reserved:
            raise Refusal('grant not active or already settled')
        if grant.proposal.generation!=self.generation:raise Refusal('stale grant generation')
        if self._reserved[grant.grant_id]!=grant:raise Refusal('grant mismatch')

    def settle(self,grant,*,measured_cpu_ms:float,measured_gpu_ms:float=0.,output_digest:str|None=None,
               measurement_source:str='measured',disposition:str='COMPLETED'):
        cpu=_nonnegative(measured_cpu_ms,'CPU measurement');gpu=_nonnegative(measured_gpu_ms,'GPU measurement')
        if measurement_source not in ('measured','estimated_fallback','declared_fallback'):raise Refusal('measurement provenance')
        if disposition not in ('COMPLETED','FAILED','CANCELLED'):raise Refusal('execution disposition')
        if output_digest is not None:_sha(output_digest,'worker output hash')
        with self._lock:
            self._require_open(grant)
            # A worker that exceeded its admitted reservation fails closed. We
            # never convert overrun output into an inference/claim authority.
            overrun=cpu>grant.proposal.cpu_budget_ms+1e-8 or gpu>grant.proposal.gpu_budget_ms+1e-8
            del self._reserved[grant.grant_id]
            self._spent_cpu+=cpu;self._spent_gpu+=gpu
            self._record('settle',grant_id=grant.grant_id,actual_cpu_ms=cpu,actual_gpu_ms=gpu,
                         measurement_source=measurement_source,disposition='OVER_BUDGET' if overrun else disposition,
                         output_digest=output_digest,authority='NONE')
            if overrun:raise BudgetExceeded('actual measured worker resource overrun')

    def supersede(self):
        with self._lock:
            prior=len(self._reserved);self._reserved={}
            self.generation+=1
            self._record('supersede',abandoned_reservations=prior)
            return self.generation

    def snapshot(self):
        with self._lock:
            return {'generation':self.generation,'spent_cpu_ms':self._spent_cpu,'spent_gpu_ms':self._spent_gpu,
                    'reserved':len(self._reserved),'journal_digest':self._last_hash,'resource_only':True}

    def dump_journal(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        serialized=json.dumps(self.journal,indent=2,sort_keys=True,allow_nan=False)+'\n'
        temp=path.with_name(path.name+'.pending')
        with open(temp,'w',encoding='utf-8') as handle:
            handle.write(serialized);handle.flush();os.fsync(handle.fileno())
        os.replace(temp,path)


def verify_journal(rows):
    """Independently recompute audit chain and reserve-before-dispatch envelope.

    This detects corrupted or contradictory execution receipts. It does not
    authenticate the real host or validate the Bayesian result.
    """
    prior='0'*64;open_grants={};closed=set();errors=[]
    generation=None;total_cpu=total_gpu=spent_cpu=spent_gpu=0.
    for i,item in enumerate(rows):
        if not isinstance(item,dict):errors.append(f'{i}: nonobject');continue
        saved=item.get('entry_hash');body={k:v for k,v in item.items() if k!='entry_hash'}
        if item.get('sequence')!=i or item.get('previous_hash')!=prior or digest(body)!=saved:
            errors.append(f'{i}: chain/order violation')
        if saved is not None:prior=saved
        event=item.get('type');g=item.get('grant_id')
        if i==0:
            if event!='initialize':errors.append('missing initialization envelope')
            generation=item.get('generation')
            total_cpu=item.get('cpu_total_ms',0);total_gpu=item.get('gpu_total_ms',0)
            continue
        if event=='admit':
            if item.get('generation')!=generation:errors.append(f'{i}: stale admission generation')
            if g in open_grants or g in closed:errors.append(f'{i}: duplicate grant')
            cpu=item.get('reserve_cpu_ms',0);gpu=item.get('reserve_gpu_ms',0)
            if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (cpu,gpu)):
                errors.append(f'{i}: invalid resource reservation');continue
            avail_cpu=total_cpu-spent_cpu-sum(v[0] for v in open_grants.values())
            avail_gpu=total_gpu-spent_gpu-sum(v[1] for v in open_grants.values())
            if cpu>avail_cpu+1e-8 or gpu>avail_gpu+1e-8:errors.append(f'{i}: resource oversubscription')
            open_grants[g]=(cpu,gpu)
        elif event=='settle':
            if item.get('generation')!=generation:errors.append(f'{i}: stale settlement generation')
            if g not in open_grants:errors.append(f'{i}: settlement without open grant')
            else:open_grants.pop(g);closed.add(g)
            cpu=item.get('actual_cpu_ms',0);gpu=item.get('actual_gpu_ms',0)
            if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (cpu,gpu)):
                errors.append(f'{i}: invalid settlement')
            else:
                spent_cpu+=cpu;spent_gpu+=gpu
        elif event=='supersede':
            if item.get('generation')!=generation+1:errors.append(f'{i}: generation increment')
            open_grants.clear();generation=item.get('generation')
        else:errors.append(f'{i}: unexpected event type')
    if spent_cpu>total_cpu+1e-8 or spent_gpu>total_gpu+1e-8:errors.append('actual measured spend exceeds global envelope')
    return {'valid':not errors,'errors':errors,'open_reservations':len(open_grants),
            'total_cpu_ms':total_cpu,'spent_cpu_ms':spent_cpu,
            'final_chain_digest':prior,'authority':'REPLAY_INTEGRITY_ONLY'}


def execute_with_grant(ledger:BudgetLedger,grant:WorkGrant,call):
    """Execute an already-granted deterministic task and seal resource outcome.

    This returns a diagnostic result; the inference owner must *separately*
    check factor versions, snapshot identity, mathematical status and commit.
    """
    with ledger._lock:ledger._require_open(grant)
    started=time.process_time();deadline=time.monotonic()+grant.proposal.deadline_ms/1000
    try:
        result=call()
        if time.monotonic()>deadline:raise BudgetExceeded('deadline expired before result admission')
        ledger.settle(grant,measured_cpu_ms=(time.process_time()-started)*1000,output_digest=digest(result))
        return {'output':result,'output_digest':digest(result),'grant_id':grant.grant_id,
                'authority':'COMPUTE_RESULT_ONLY','scientific_claim_authorized':False}
    except Exception:
        if grant.grant_id in ledger._reserved:
            try:ledger.settle(grant,measured_cpu_ms=(time.process_time()-started)*1000,disposition='FAILED')
            except BudgetExceeded:pass
        raise
