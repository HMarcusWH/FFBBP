"""R92 research-only claim boundary: numerical and journal statuses are not release grants.

This is a local software policy guard, not an independently administered authority.
"""
from __future__ import annotations

STATUS='SOFT_ONLY_ABSTAIN'
CLAIM='PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'

def decide(snap=None,certificate=None):
    # No numerical, journal or profile status is allowed to change the decision.
    return {'schema':'FFBBP_R92_LOCAL_RESEARCH_CLAIM_DENIAL_V1',
            'status':STATUS,'programme':CLAIM,
            'scientific_evidence':'SYNTHETIC_INTERNAL_ONLY',
            'replay_verified':bool(isinstance(snap,dict) and snap.get('synthetic_only') is True),
            'numeric_certificate_present':bool(isinstance(certificate,dict) and certificate.get('synthetic_only') is True),
            'operational_actor_claim_authorized':False,
            'production_authentication_qualified':False,
            'real_data_admitted':False,'full_release_authorized':False}
