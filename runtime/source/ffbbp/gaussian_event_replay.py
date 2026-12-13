"""Bounded chronological reanalysis of late continuous-mark sensor opportunities.

The source event may arrive later than its epoch, but its *physical* epoch is
not changed by arrival order. Corrections replace a source revision only via
an explicit expected-revision CAS, and the entire small posterior is recomputed
from epoch zero before being committed. No unsupported fixed-lag approximation
or invented intermediate transition is performed. Local JSON checkpoints are
atomic but NOT encrypted or externally authenticated.
"""
from __future__ import annotations
from dataclasses import asdict
import copy,hashlib,json,math,os,tempfile
from pathlib import Path
import numpy as np
from .common import Budget,Refusal,digest,canonical
from .gaussian_multisensor_reference import (GaussianSensorOpportunity,
  GaussianPhysicalEpoch, likelihood_a, likelihood_b, validate_epochs)
from .gaussian_multisensor_pmbm import GaussianMultiSensorPMBM


class GaussianEpochReanalysis:
    """In-memory transactional reanalysis and locally authenticated checkpoint.

    An external authoritative saved digest is needed to detect replacement of
    *both* a checkpoint and its embedded hash. Not a remote/untrusted sensor
    provenance certificate.
    """
    def __init__(self, model, fields, windows, *, budget=None, independent_check=True):
        self.model=model
        self.fields=np.asarray(fields,dtype=float)
        self.windows=tuple((float(a),float(b)) for a,b in windows)
        if (self.fields.shape!=(len(self.windows),model.K) or not np.all(np.isfinite(self.fields))
           or not 1<=len(self.windows)<=4):
            raise Refusal('field/window schema mismatch')
        last=-math.inf
        for a,b in self.windows:
            if not math.isfinite(a) or not math.isfinite(b) or a>=b or a<last:
                raise Refusal('invalid physical epoch windows')
            last=b
        self.budget=budget or Budget(max_hypotheses=None,history_lag=None)
        self.independent_check=bool(independent_check)
        self.events={}
        self.generation=0
        self.current=None
        self.history=[]
        self.operations=[]

    def _build(self, events):
        groups=[[] for _ in self.windows]
        for op in events.values():
            if not isinstance(op,GaussianSensorOpportunity) or op.epoch>=len(groups):
                raise Refusal('opportunity epoch outside declared horizon')
            groups[op.epoch].append(op)
        epochs=tuple(GaussianPhysicalEpoch(t,*window,tuple(groups[t])) for t,window in enumerate(self.windows))
        validate_epochs(self.model,epochs,self.fields)
        return epochs

    def _compute(self, events):
        epochs=self._build(events)
        p=GaussianMultiSensorPMBM(self.model,self.budget)
        p.run_epochs(epochs,self.fields)
        a=likelihood_a(self.model,epochs,self.fields,self.budget)
        parity=abs(a['log_evidence']-p.log_evidence)
        if not math.isfinite(parity) or parity>1e-9:
            raise Refusal('PMBM independent Janossy parity failed; commit refused')
        if self.independent_check:
            b=likelihood_b(self.model,epochs,self.fields,self.budget)
            if abs(a['log_evidence']-b['log_evidence'])>1e-9:
                raise Refusal('independent Janossy A/B disagree; commit refused')
        return {'log_evidence':p.log_evidence,'epoch_count':len(epochs),
                'source_event_count':len(events), 'source_digest':digest([asdict(v) for v in sorted(events.values(),key=lambda o:o.event_id)]),
                'model_digest':self.model.digest,'field_path_digest':digest(self.fields),
                'last_state':p.state_dict(),'research_scope':'CONTINUOUS_GAUSSIAN_INDEPENDENT_POINT_MULTI_SENSOR_BOUNDED'}

    def commit(self, opportunity, *, expected_generation, expected_revision=None):
        if type(expected_generation) is not int or expected_generation!=self.generation:
            raise Refusal('stale source generation')
        if not isinstance(opportunity,GaussianSensorOpportunity):
            raise Refusal('unrecognized source observation')
        old=self.events.get(opportunity.event_id)
        if old is not None and opportunity.digest==old.digest:
            return {'disposition':'IDEMPOTENT_NO_CHANGE','generation':self.generation,
                    'snapshot_digest':None if self.current is None else digest(self.current)}
        if old is None:
            if opportunity.revision!=0 or expected_revision not in (None,-1):
                raise Refusal('new event requires zero revision and absent previous revision')
        else:
            if expected_revision!=old.revision or opportunity.revision!=old.revision+1:
                raise Refusal('conflicting source revision CAS')
        candidates=dict(self.events)
        candidates[opportunity.event_id]=opportunity
        # Long or failed computation does not modify the previous committed
        # snapshot, source records or RNG state. The current partial posterior
        # is not exposed until every required oracle has returned.
        new=self._compute(candidates)
        next_gen=self.generation+1
        entry={'generation':next_gen,'event_id':opportunity.event_id,
               'event_revision':opportunity.revision,'physical_epoch':opportunity.epoch,
               'prior_generation':self.generation,'earliest_reanalyzed_epoch':0,
               'source_digest':new['source_digest'], 'snapshot_digest':digest(new),
               'late_or_correction':bool(old is not None or (self.events and opportunity.epoch<max(x.epoch for x in self.events.values())))}
        self.events=candidates
        self.generation=next_gen
        self.current=new
        self.history.append(entry)
        self.operations.append(asdict(opportunity))
        return {'disposition':'COMMITTED_REANALYSIS','generation':next_gen,'snapshot_digest':entry['snapshot_digest'],
                'log_evidence':new['log_evidence'],'late_or_correction':entry['late_or_correction']}

    def result(self):
        if self.current is None:raise Refusal('no committed posterior')
        return copy.deepcopy(self.current)

    def checkpoint(self):
        payload={'schema':'FFBBP_GAUSSIAN_REANALYSIS_V1','model_digest':self.model.digest,
                 'fields':self.fields.tolist(),'windows':[list(x) for x in self.windows],
                 'generation':self.generation,'events':[asdict(o) for o in sorted(self.events.values(),key=lambda o:o.event_id)],
                 'history':self.history,'operations':self.operations,'current':self.current,
                 'budget':asdict(self.budget),'independent_check':self.independent_check}
        return {'payload':payload,'digest':digest(payload)}

    def save(self,path):
        dest=Path(path)
        dest.parent.mkdir(parents=True,exist_ok=True)
        data=canonical(self.checkpoint())+b'\n'
        fd,name=tempfile.mkstemp(dir=dest.parent,prefix='.ffbbp-'+dest.name+'-',suffix='.tmp')
        try:
            with os.fdopen(fd,'wb') as out:
                out.write(data);out.flush();os.fsync(out.fileno())
            os.replace(name,dest)
            dfd=os.open(dest.parent,os.O_RDONLY)
            try:os.fsync(dfd)
            finally:os.close(dfd)
        finally:
            if os.path.exists(name):os.unlink(name)

    @classmethod
    def load(cls,path,model,*,trusted_digest=None):
        raw=Path(path).read_bytes()
        rec=json.loads(raw)
        if set(rec)!={'payload','digest'} or digest(rec['payload'])!=rec['digest']:
            raise Refusal('checkpoint digest invalid')
        if trusted_digest is not None and hashlib.sha256(raw).hexdigest()!=trusted_digest:
            raise Refusal('checkpoint does not match trusted external SHA-256')
        q=rec['payload']
        if q.get('schema')!='FFBBP_GAUSSIAN_REANALYSIS_V1' or q.get('model_digest')!=model.digest:
            raise Refusal('checkpoint model/schema mismatch')
        restored=cls(model,q['fields'],q['windows'],budget=Budget(**q['budget']),independent_check=q['independent_check'])
        operations=q.get('operations')
        if not isinstance(operations,list) or len(operations)!=q.get('generation'):
            raise Refusal('checkpoint operation log count mismatch')
        # Reconstruct EACH historical prefix, including source revisions,
        # from original operation bytes. Do not trust a producer-supplied
        # final posterior or a self-consistent forged history ledger.
        for opraw in operations:
            op=GaussianSensorOpportunity.from_dict(opraw)
            previous=restored.events.get(op.event_id)
            restored.commit(op,expected_generation=restored.generation,
                            expected_revision=None if previous is None else previous.revision)
        events={o['event_id']:GaussianSensorOpportunity.from_dict(o) for o in q['events']}
        if (len(events)!=len(q['events']) or
            {k:v.digest for k,v in events.items()}!={k:v.digest for k,v in restored.events.items()}):
            raise Refusal('checkpoint events do not equal reconstructed operation history')
        if (digest(restored.history)!=digest(q['history']) or
            digest(restored.current)!=digest(q['current']) or
            restored.generation!=q['generation']):
            raise Refusal('checkpoint recomputation/history mismatch')
        return restored
