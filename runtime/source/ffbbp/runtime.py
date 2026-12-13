"""End-to-end research runtime: ingestion -> inference -> alternatives -> Xi.

The class runs real inference, saves an encrypted restart checkpoint and a signed
aggregate receipt. It contains no actuator, real-person identification or fake
qualification path. Late/corrected observations force a deterministic full replay.
"""
from __future__ import annotations
from dataclasses import asdict
import time
from .common import Budget,Refusal,BudgetExceeded,digest
from .field import JointFilter,InferenceConfig
from .comparison import model_bank,compare_models
from .assurance import admit,GatePolicy
from .observations import validate_sequence
from .security import redact_result


def analyze(model,scans,config=InferenceConfig(),budget=Budget(),compare=False,workers=1,adaptive=False):
    if adaptive:
        from .fidelity import adaptive_analyze
        return adaptive_analyze(model,scans,config,budget,compare,workers)
    validate_sequence(scans,model);started=time.monotonic()
    if compare:
        bank=model_bank(model);priors={m.id:1./len(bank) for m in bank}
        report=compare_models(bank,scans,priors,config,budget,workers)
        result=next(r for r in report['results'] if r['model_digest']==model.digest)
        state=None
    else:
        joint=JointFilter(model,config,budget);result=joint.run(scans);state=joint.state_dict();report=None
    decision=admit(result,scans,report)
    return {'result':result,'comparison':report,'decision':decision,'checkpoint':state,
      'run_identity':digest({'model':model.digest,'inputs':[s.digest for s in scans],'inference':asdict(config),'budget':asdict(budget),'compare':compare}),
      'elapsed_seconds':time.monotonic()-started}


class LocalRuntime:
    def __init__(self,model,store,config=InferenceConfig(),budget=Budget()):
        self.model=model;self.store=store;self.config=config;self.budget=budget
    def ingest(self,scan,signature,public_key):return self.store.ingest(scan,signature,public_key)
    def replay(self,compare=False,workers=1,adaptive=False):
        head=self.store.verify()['head'];scans=self.store.scans()
        run=analyze(self.model,scans,self.config,self.budget,compare,workers,adaptive)
        if self.store.head()!=head:raise Refusal('input changed during inference; retry against a stable snapshot')
        if run['checkpoint'] is not None:self.store.checkpoint('joint-latest',run['checkpoint'])
        receipt={'run_identity':run['run_identity'],'model_digest':self.model.digest,'head':head,
          'result':redact_result(run['result'],self.store.keys.encryption_key),'decision':run['decision'],
          'comparison_ranking':run['comparison']['ranking'] if run['comparison'] else None,'fidelity':run.get('fidelity')}
        signed=self.store.audit(receipt);self.store.checkpoint('latest-receipt',signed)
        return run,signed
    def restore(self):return JointFilter.from_state(self.model,self.store.load_checkpoint('joint-latest'))

    def incremental(self):
        """Resume append-only input; rewind on any historical correction.

        Same source sequence, model, seed and settings produce the same posterior
        as a from-scratch run. No result is committed across a concurrent ingest.
        """
        head=self.store.verify()['head'];scans=self.store.scans();validate_sequence(scans,self.model)
        kind='FULL_REPLAY';joint=None
        try:
            state=self.store.load_checkpoint('joint-latest',require_current_head=False)
            old=state['scans'];prefix=[s.to_dict() for s in scans[:len(old)]]
            if state['model_digest']==self.model.digest and digest(old)==digest(prefix) and state['config']==asdict(self.config) and state['budget']==asdict(self.budget):
                joint=JointFilter.from_state(self.model,state);kind='APPEND_RESUME'
        except Refusal:
            # Missing/stale model checkpoint: source log is authoritative. A corrupt
            # authenticated checkpoint is independently detected by load_checkpoint;
            # fail instead of quietly erasing that audit failure.
            if self.store.db.execute("SELECT 1 FROM checkpoints WHERE name='joint-latest'").fetchone() is not None:raise
        if joint is None:joint=JointFilter(self.model,self.config,self.budget)
        for s in scans[len(joint.scans):]:joint.update(s)
        result=joint.result();decision=admit(result,scans)
        if self.store.head()!=head:raise Refusal('input changed while analyzing')
        state=joint.state_dict();self.store.checkpoint('joint-latest',state)
        identity=digest({'model':self.model.digest,'inputs':[s.digest for s in scans],'inference':asdict(self.config),'budget':asdict(self.budget),'compare':False})
        receipt={'run_identity':identity,'model_digest':self.model.digest,'head':head,'execution_kind':kind,'result':redact_result(result,self.store.keys.encryption_key),'decision':decision}
        signed=self.store.audit(receipt);self.store.checkpoint('latest-receipt',signed)
        return {'result':result,'decision':decision,'checkpoint':state,'execution_kind':kind},signed
