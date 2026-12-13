"""Narrow E6 integration: one exact H/G job under an immutable resource grant.

New worker evidence never authorizes sensor inference, identity attribution,
model adequacy, causal conclusions or irreversible action. The end-to-end
operation is local, serial and source-locked. General asynchronous worker
orchestration/recovery remains OUT_OF_SCOPE.
"""
from __future__ import annotations
from dataclasses import asdict
from .common import Refusal, NumericInconclusive, digest
from .multisensor_group import ExactGroupFieldFilter, PhysicalEpoch, FiniteGroupFieldModel
from .work_control import BudgetLedger, WorkProposal, execute_with_grant, verify_journal


def controlled_exact_run(model:FiniteGroupFieldModel, epochs, ledger:BudgetLedger,*,
                         algorithm='A',cpu_budget_ms=1000.,max_transitions=100000,
                         worker_profile='finite-epoch-hg-cpu-v1'):
    """Create WorkProposal, admit WorkGrant, run, reconstruct evidence, return SOFT_ONLY.

    Runs on independent input objects; never writes a posterior into another
    existing reference/runtime instance. The controller is NOT claim authority.
    """
    if not isinstance(model,FiniteGroupFieldModel) or not isinstance(ledger,BudgetLedger):
        raise Refusal('controlled finite H/G model and budget ledger required')
    epochs=tuple(epochs)
    if not epochs or any(not isinstance(e,PhysicalEpoch) for e in epochs):raise Refusal('declared PhysicalEpoch input required')
    input_digest=digest([asdict(e) for e in epochs])
    factor_digests=tuple(op.factor_digest for e in epochs for op in e.opportunities)
    proposal=WorkProposal(capability='EPOCH_EXACT',target_digest=input_digest,
        model_digest=model.model_digest,source_digest=digest(factor_digests),
        generation=ledger.generation,input_digest=input_digest,
        worker_profile=worker_profile,native_unit='world_transitions',native_limit=max_transitions,
        cpu_budget_ms=cpu_budget_ms,gpu_budget_ms=0.,memory_budget_bytes=64_000_000,
        deadline_ms=max(1000.,cpu_budget_ms*10),factor_digests=factor_digests)
    grant=ledger.admit(proposal)
    evidence=execute_with_grant(ledger,grant,lambda: ExactGroupFieldFilter(
        model,max_transitions=max_transitions).run(epochs,algorithm=algorithm))
    result=evidence['output']
    replay=verify_journal(ledger.journal)
    if not replay['valid'] or replay['open_reservations'] or ledger.generation!=grant.proposal.generation:
        raise Refusal('independent controller/replay or generation verification failed')
    if result['model_digest']!=grant.proposal.model_digest or result['input_digest']!=grant.proposal.input_digest:
        raise Refusal('mathematical target identity mismatch')
    if tuple(x['factor_digest'] for x in sorted(result['factor_lineage'],key=lambda x:(x['epoch'],x['source_id'])))!=tuple(
        x.factor_digest for e in epochs for x in e.opportunities):
        raise Refusal('factor provenance differs from source opportunities')
    if evidence['output_digest']!=digest(result) or result['assurance']['operational_authorization']:
        raise Refusal('worker output integrity / authority boundary')
    return {'status':'SOFT_ONLY','posterior':result,
            'grant':{'grant_id':grant.grant_id,'target_digest':grant.proposal.target_digest,
                     'generation':grant.proposal.generation,'authority':'RESOURCE_ONLY'},
            'execution_receipt':{'worker_output_digest':evidence['output_digest'],
                                 'journal_digest':replay['final_chain_digest'],
                                 'journal_verified':True,'claim_authority':False}}
