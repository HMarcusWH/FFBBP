"""Additive P1 profile gateway v2: never fuse posterior laws by mere name or score.

Existing v1 gate is preserved byte-for-byte. The D24BC shared continuous
Gaussian-clock synthetic journal is a distinct, explicit profile with a
publicly reproducible test key. No N29 signing authority transfers to it.
"""
from __future__ import annotations
from pathlib import Path
from . import p1_profile_gateway as v1
from .p1_d24bc_continuous_owner import (P1D24BCContinuousOwner,PROFILE_ID,model_profile)

class Refusal(ValueError):pass

def register():
    cards=v1.register()
    prof=model_profile()
    if PROFILE_ID in cards:raise Refusal('PROFILE_ID_ALREADY_REGISTERED')
    cards[PROFILE_ID]={
      'model':'D24BC_W3_W4_SHARED_CONTINUOUS_GAUSSIAN_TIMESTAMP',
      'source_model_id':prof.source_model_id,'source_model_digest':prof.identity,
      'physical_state_epochs':[0,1],
      'O_reported_time':2,'continuous_true_event_time_support':[0,2],
      'clock':'CONTINUOUS_SHARED_T_UNIFORM_AND_GAUSSIAN_REPORTED_Y',
      'source_authentication':'PUBLICLY_REPRODUCIBLE_ED25519_TEST_FIXTURE_ONLY',
      'status':'PRIVATE_SOFT_ONLY','admitted_competing_models':False,
      'real_clock_calibration_admitted':False}
    return cards

def open_owner(profile_id,path,*,create=False,baseline=None,trust_root=None,
               coordinator_private=None,external_anchor=None,trust_registry=None):
    if type(profile_id)!=str or profile_id not in register():
        raise Refusal('P1_V2_UNREGISTERED_OR_CROSS_MODEL_POSTERIOR')
    if profile_id!=PROFILE_ID:
        if trust_registry is not None:raise Refusal('P1_V2_NEW_PROFILE_TEST_TRUST_CANNOT_TRANSFER')
        return v1.open_owner(profile_id,path,create=create,baseline=baseline,
            trust_root=trust_root,coordinator_private=coordinator_private,
            external_anchor=external_anchor)
    if any(x is not None for x in (baseline,trust_root,coordinator_private,external_anchor)):
        raise Refusal('P1_D24BC_CANNOT_INHERIT_N29_TRUST_OR_BASELINE')
    if type(trust_registry)!=dict or not trust_registry:
        raise Refusal('P1_D24BC_NEEDS_EXPLICIT_SYNTHETIC_TEST_TRUST')
    path=Path(path)
    if create and path.exists():raise Refusal('P1_D24BC_EXISTING_JOURNAL_REQUIRES_REOPEN')
    if not create and not path.exists():raise Refusal('P1_D24BC_MISSING_JOURNAL_REQUIRES_CREATE')
    return P1D24BCContinuousOwner(path,trust_registry=trust_registry)
