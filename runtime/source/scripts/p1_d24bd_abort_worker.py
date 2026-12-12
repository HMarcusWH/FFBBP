"""Test-only separate-process abrupt termination at an explicitly selected DB phase."""
from __future__ import annotations
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp import d24bd_admission as a,d24bc_signed_journal as r
from ffbbp.p1_d24bd_reviewed_owner import P1D24BDReviewedOwner
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: script PATH PHASE')
    policy=a.fixture_policy()
    o=P1D24BDReviewedOwner(Path(sys.argv[1]),policy,expected_policy_sha256=a.digest(policy))
    evt=r.issue('HG',1)
    def die(phase):
        if phase==sys.argv[2]:os._exit(77)
    o.commit(evt,a.fixture_reviews(evt),expected_generation=0,fail_at=die)
