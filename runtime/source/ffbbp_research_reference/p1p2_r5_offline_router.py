"""Independently routed R5 read-only audit. No R5 producer/broker imports.

Each backend uses its original complete-coordinate independent posterior
recomputation and a separately supplied same-owner external local head.
"""
from __future__ import annotations
import sqlite3
from pathlib import Path
from ffbbp_research_reference import p1p2_r3_offline as r1_audit
from ffbbp_research_reference import p1p2_r4_offline as r4_audit

SCHEMA='FFBBP_P1P2_R5_TWO_PROFILE_OPERATOR_V1'
DENIAL='DENY_FULL_RELEASE'

class Refusal(ValueError):pass

# Pinned on original pre-R5 R1/R4 source and the versioned R5 profile-contract records.
# These exact values are not read from the producer or from the database to decide what
# law should be evaluated.
_PROFILES={
    'P1P2_R1_SHARED_REPORTING_TWO_EPOCH_FINITE_SYNTHETIC': {
      'transaction_schema':'FFBBP_P1P2_R3_SYNTHETIC_TRANSACTION_V1',
      'model_sha256':'431f9a952db6d0b8ad4d50a4f5b442db08127a0a246b555016461347e27dab1f',
      'native_profile_sha256':'fac7998de1b9563850a6ad0218218a92dce4f33054a26340338431836a2623ce',
      'r5_registry_identity_sha256':'d3b59e660a9d9497121bd5daa2286922a950ed6ba9bf9ff2b2cab8444b01b4e9',
      'auditor':r1_audit,
    },
    'P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC': {
      'transaction_schema':'FFBBP_P1P2_R4_CALIBRATION_TRANSACTION_V1',
      'model_sha256':'99c9d3082ac1c5c8ef6b4c15720f1f8e21fe4a5309239d10b1635e514838c3a8',
      'native_profile_sha256':'6a6c4a0d830f09a0656f45aa96885e29fdcb55ad17c249ffd652033b165aeca3',
      'r5_registry_identity_sha256':'4a638fd6b47c50330289e85e3b7d5e0d6842d040d1dafd2e35814e6f8b4c6029',
      'auditor':r4_audit,
    },
}


def verify_database(database,expected_anchor,expected_profile_id):
    if (type(expected_profile_id) is not str or expected_profile_id not in _PROFILES):
        raise Refusal('R5_UNREGISTERED_AUDIT_PROFILE')
    spec=_PROFILES[expected_profile_id]
    if (type(expected_anchor) is not dict or
        expected_anchor.get('r5_dispatch_schema')!=SCHEMA or
        expected_anchor.get('r5_profile_id')!=expected_profile_id or
        expected_anchor.get('r5_registry_identity_sha256')!=spec['r5_registry_identity_sha256'] or
        expected_anchor.get('independent_custody') is not False):
        raise Refusal('R5_EXPECTED_ANCHOR_PROFILE_IDENTITY')
    path=Path(database)
    if not path.is_file() or path.is_symlink():raise Refusal('R5_AUDIT_DB_MISSING_OR_SYMLINK')
    try:
        con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            con.execute('PRAGMA query_only=ON')
            row=con.execute('SELECT schema,model_sha,profile_sha FROM source_meta WHERE id=1').fetchone()
        finally:con.close()
    except sqlite3.Error as exc:
        raise Refusal('R5_AUDIT_SCHEMA_UNREADABLE') from exc
    if row!=(spec['transaction_schema'],spec['model_sha256'],spec['native_profile_sha256']):
        raise Refusal('R5_AUDIT_CROSS_PROFILE_OR_FORGED_SOURCE')
    try:
        native=spec['auditor'].verify_database(path,expected_anchor)
    except Exception as exc:
        # Keep independent original refusal text as nested cause while requiring
        # the unified operator to fail-closed with a stable typed status.
        raise Refusal('R5_NATIVE_OFFLINE_JOINT_VERIFICATION_REFUSED') from exc
    if (native.get('programme_release')!=DENIAL or
        native.get('external_administrator_authenticated') is not False or
        native.get('external_pin_provided') is not True):
        raise Refusal('R5_NATIVE_OFFLINE_CLAIM_PROMOTION')
    return {'schema':'FFBBP_P1P2_R5_INDEPENDENT_PROFILE_OFFLINE_REVIEW_V1',
        'profile_id':expected_profile_id,
        'r5_registry_identity_sha256':spec['r5_registry_identity_sha256'],
        'status':'PASS_SCOPED_PRIVATE_SYNTHETIC_JOINT_REPLAY',
        'native_review':native,
        'source_generation':native['source_generation'],
        'full_discrete_joint_snapshots_independently_recomputed':native['full_discrete_joint_snapshots_independently_recomputed'],
        'full_discrete_coordinates_recomputed':sum(i['joint_rows'] for i in native['snapshots']),
        'external_local_head_provided':True,
        'independently_administered_custody':False,
        'real_source_qualified':False,
        'scientific_claim':'SOFT_ONLY_SYNTHETIC_REFERENCE',
        'programme_release':DENIAL}
