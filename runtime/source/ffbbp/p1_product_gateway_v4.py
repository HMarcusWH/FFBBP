"""P1 v4 strict single-profile source admission dispatch.

All older profile routes retain their original model and authority; only a
new explicit synthetic-only product source-gated profile is added.
"""
from __future__ import annotations
from pathlib import Path
from . import p1_registered_profiles_v3 as v3
from . import p1_product_admission_v1 as product
from .p1_product_admitted_owner import P1ProductAdmittedOwner,PROFILE_ID

class Refusal(ValueError): pass


def register():
    cards=v3.register()
    if PROFILE_ID in cards:raise Refusal('P1_V4_DUPLICATE_PROFILE')
    p=product.policy_fixture()
    cards[PROFILE_ID]={
        'schema':'FFBBP_P1_PRODUCT_PROFILE_GATEWAY_V4',
        'profile_id':PROFILE_ID,
        'underlying_profile_id':p['underlying_profile_id'],
        'underlying_profile_digest':p['underlying_profile_digest'],
        'admission_policy_sha256':product.policy_digest(p),
        'source_class':'SYNTHETIC_ONLY',
        'real_rights_admitted':False,
        'empirical_clock_calibration':False,
        'independently_administered_custody':False,
        'shared_continuous_clock':True,
        'factors_not_fused_across_models':True,
        'status':'PRIVATE_SOFT_ONLY',
    }
    return cards


def open_owner(profile_id,path,*,create=False,review_policy=None,review_sha=None,
               product_policy=None,product_sha=None,**other):
    if type(profile_id)!=str or profile_id not in register():
        raise Refusal('P1_V4_UNREGISTERED_MODEL')
    if profile_id!=PROFILE_ID:
        if any(v is not None for v in (review_policy,review_sha,product_policy,product_sha)):
            raise Refusal('PRODUCT_ADMISSION_POLICY_CANNOT_TRANSFER_ACROSS_MODEL')
        return v3.open_owner(profile_id,path,create=create,**other)
    if any(v is not None for v in other.values()):
        raise Refusal('UNRELATED_TRUST_OR_MODEL_NOT_ALLOWED_FOR_NEW_PROFILE')
    if type(review_policy)!=dict or type(review_sha)!=str or type(product_policy)!=dict or type(product_sha)!=str:
        raise Refusal('EXPLICIT_PINNED_POLICIES_REQUIRED')
    product.validate_policy(product_policy,product_sha)
    path=Path(path)
    if path.is_symlink():raise Refusal('SYMLINK_JOURNAL_FORBIDDEN')
    if create and path.exists():raise Refusal('SOURCE_JOURNAL_ALREADY_EXISTS')
    if not create and not path.is_file():raise Refusal('SOURCE_JOURNAL_NOT_FOUND')
    return P1ProductAdmittedOwner(path,review_policy,product_policy,
                                 review_sha=review_sha,product_sha=product_sha)
