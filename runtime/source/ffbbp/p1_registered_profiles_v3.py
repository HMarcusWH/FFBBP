"""P1 v3 admission gateway: a new *synthetic* D24BD reviewed-clock profile.

Existing N29/D24BB/D24BC dispatch is unchanged through v2. No real source,
N29 coordinator key, or external clock authority is inherited by this branch.
"""
from __future__ import annotations
from pathlib import Path
from . import p1_registered_profiles_v2 as previous
from . import d24bd_admission as review
from .p1_d24bd_reviewed_owner import P1D24BDReviewedOwner,PROFILE_ID,reviewed_profile

class Refusal(ValueError):pass

def register():
    cards=previous.register()
    p=review.fixture_policy()
    h=review.digest(p)
    card=reviewed_profile(p,h)
    if PROFILE_ID in cards:raise Refusal('P1_D24BD_DUPLICATE_PROFILE')
    cards[PROFILE_ID]=card
    return cards

def open_owner(profile_id,path,*,create=False,policy=None,expected_policy_sha256=None,
               baseline=None,trust_root=None,coordinator_private=None,external_anchor=None,
               trust_registry=None):
    if type(profile_id)!=str or profile_id not in register():
        raise Refusal('P1_V3_UNKNOWN_OR_MIXED_MODEL')
    if profile_id!=PROFILE_ID:
        if policy is not None or expected_policy_sha256 is not None:
            raise Refusal('D24BD_REVIEW_POLICY_CANNOT_BE_REUSED_ON_OTHER_MODEL')
        return previous.open_owner(profile_id,path,create=create,
            baseline=baseline,trust_root=trust_root,coordinator_private=coordinator_private,
            external_anchor=external_anchor,trust_registry=trust_registry)
    if any(v is not None for v in (baseline,trust_root,coordinator_private,external_anchor,trust_registry)):
        raise Refusal('UNRELATED_TRUST_CANNOT_BE_INJECTED_IN_D24BD')
    if type(policy)!=dict or type(expected_policy_sha256)!=str:
        raise Refusal('EXPLICIT_TEST_REVIEW_AUTHORITY_AND_PIN_REQUIRED')
    f=Path(path)
    if create and f.exists():raise Refusal('P1_D24BD_EXISTING_JOURNAL')
    if not create and not f.is_file():raise Refusal('P1_D24BD_MISSING_JOURNAL')
    return P1D24BDReviewedOwner(f,policy,expected_policy_sha256=expected_policy_sha256)
