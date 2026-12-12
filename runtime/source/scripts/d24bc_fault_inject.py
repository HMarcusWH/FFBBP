"""Run a signed synthetic CC commit in a separate process and hard-exit at a boundary."""
from __future__ import annotations
import os,sys
from ffbbp import d24bc_source_authority as a,d24bc_signed_journal as j

if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('usage: d24bc_fault_inject.py DB KIND BOUNDARY')
    path,kind,boundary=sys.argv[1:]
    if boundary not in ('AFTER_PREPARE','AFTER_EVENT','AFTER_CHECKPOINT','AFTER_COMMIT'):
        raise SystemExit('invalid boundary')
    owner=j.SignedPosteriorOwner(path,kind=kind,trust_registry=a.test_trust_registry())
    assert owner.verify()['generation']==4
    evt=j.issue('CC',2,kind=kind,b_status='SCHEDULED_MISSING',signer=a.test_signer_only(),a_time=.69)
    def terminate(phase):
        if phase==boundary:os._exit(73)
    owner.commit(evt,expected_generation=4,fail_at=terminate)
    raise SystemExit('failure injection was not reached')
