"""Test helper: hard kill after staged admission, BEFORE SQLite COMMIT."""
from __future__ import annotations
import os,sys
from ffbbp import d24bd_admission as a,d24bc_signed_journal as j
from ffbbp import p1_product_admission_v1 as p
from ffbbp.p1_product_admitted_owner import P1ProductAdmittedOwner
policy=p.policy_fixture();rp=a.fixture_policy()
owner=P1ProductAdmittedOwner(sys.argv[1],rp,policy,review_sha=a.digest(rp),product_sha=p.policy_digest(policy))
rev=j.issue('HG',1)
def kill(point):
    if point=='AFTER_PRODUCT_ADMISSION':os._exit(79)
owner.commit(rev,a.fixture_reviews(rev),admission_receipt=p.make_receipt(rev,policy,p.policy_digest(policy)),
             expected_generation=0,fail_at=kill)
