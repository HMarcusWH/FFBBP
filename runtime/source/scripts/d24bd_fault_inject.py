#!/usr/bin/env python3
"""Test-only hard process exit at an atomic D24BD journal boundary."""
from __future__ import annotations
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp import d24bd_admission as admission, d24bd_attested_journal as ledger
from ffbbp import d24bc_signed_journal as bc, d24bc_source_authority as auth

def main(path,phase):
    policy=admission.fixture_policy()
    owner=ledger.ReviewedPosteriorOwner(path,policy,expected_policy_sha256=admission.digest(policy))
    r=bc.issue('CC',2,signer=auth.test_signer_only(),a_time=.72)
    def abort(where):
        if where==phase:os._exit(77)
    owner.commit(r,admission.fixture_reviews(r),expected_generation=4,fail_at=abort)
    raise RuntimeError('fault boundary did not terminate')

if __name__=='__main__':main(sys.argv[1],sys.argv[2])
