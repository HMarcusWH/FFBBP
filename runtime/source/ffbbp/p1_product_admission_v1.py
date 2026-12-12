"""P1 product source/clock/calibration *contract freeze*, synthetic deployment only.

No declared rights flag, signer fixture, clock sigma, source hash or admission
receipt constitutes external rights, measured calibration or independent custody.
Real acquisition is deliberately unavailable until separately enrolled authorities,
source-native reference and operational measurement tests are delivered.
This module does not change the D24BC/D24BD Bayesian likelihood.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict
from . import d24bc_source_authority as authority
from . import d24bc_continuous_clock as clock
from . import d24bc_signed_journal as journal
from . import d24bd_admission as reviewed
from . import p1_d24bd_reviewed_owner as owner
from .p1_f001_contracts import SourceDescriptor, Refusal as ContractRefusal, digest as typed_digest

SCHEMA = 'FFBBP_P1_PRODUCT_ADMISSION_CLOCK_CALIBRATION_V1'
POLICY_SCHEMA = SCHEMA + '_POLICY'
RECEIPT_SCHEMA = SCHEMA + '_RECEIPT'
REAL_DECISION_SCHEMA = SCHEMA + '_REAL_ADMISSION_DENIAL'
PROFILE_ID = 'P1_D24BD_PRODUCT_ADMISSION_SYNTHETIC_V1'
STATES = ('ACTIVE', 'SCHEDULED_MISSING', 'UNAVAILABLE')
FAMILIES = ('HG', 'C', 'O', 'CC')
HEX = re.compile(r'^[0-9a-f]{64}$')

class Refusal(ValueError):
    pass


def refuse(code):
    raise Refusal(code)


def _sha(x):
    if type(x) is not str or not HEX.fullmatch(x):
        refuse('INVALID_SHA256')
    return x


def policy_fixture():
    """Immutable-profile contract template. No real-world grant authority."""
    reviewed_policy = reviewed.fixture_policy()
    underlying = owner.reviewed_profile(reviewed_policy, reviewed.digest(reviewed_policy))
    return {
        'schema': POLICY_SCHEMA,
        'profile_id': PROFILE_ID,
        'underlying_profile_id': owner.PROFILE_ID,
        'underlying_profile_digest': typed_digest(underlying),
        'reviewed_policy_digest': reviewed.digest(reviewed_policy),
        'clock_model_digest': clock.MODEL_SHA[owner.parent.KIND],
        'source_family_order': list(FAMILIES),
        'allowed_data_class': 'SELF_GENERATED_SYNTHETIC_ONLY',
        'allowed_partition': 'RESEARCH',
        'source_rights_contract': 'DECLARATION_ONLY_NOT_EXTERNAL_AUTHORITY',
        'calibration_contract': authority.CALIBRATION_SCHEMA,
        'required_timestamp_likelihood': 'Y_s_GIVEN_T_NORMAL_SIGMA_s_ONLY_IF_ACTIVE',
        'clock_dependency': 'SHARED_T_INTEGRATED_ONCE_BEFORE_PATH_NORMALIZATION',
        'native_state_epochs': [0, 1],
        'continuous_time_support': ['0/1', '2/1'],
        'real_source_admission': False,
        'external_source_key_enrollment': False,
        'independently_administered_head': False,
        'empirical_calibration': False,
        'release_authority': 'PRIVATE_SOFT_ONLY_ABSTAIN',
    }


def policy_digest(p):
    return typed_digest(p)


def validate_policy(p, pinned_digest):
    _sha(pinned_digest)
    reference=policy_fixture()
    if type(p) is not dict or p != reference or policy_digest(p) != pinned_digest:
        refuse('PRODUCT_POLICY_UNPINNED_OR_CHANGED')
    return True


def _native_rights_source(rev):
    """A synthetic source card; deliberately not a rights validation."""
    family=rev.family
    return asdict(SourceDescriptor(
        source_id='D24BD_'+family,
        revision_id=f'{family}:{rev.revision}',
        byte_root_sha256=authority.digest(rev.case),
        source_class='SYNTHETIC', partition='RESEARCH',
        rights_status='UNASSESSED',
        calibration_id=authority.CALIBRATION_SCHEMA if family=='CC' else None,
        is_truth_bearing=False))


def _clock_contract(rev):
    if rev.family!='CC':
        return {'status':'NOT_APPLICABLE_NATIVE_FACTOR',
                'continuous_time_introduction':False,
                'physical_transition_added':False}
    authority.validate_envelope(rev.case,authority.test_trust_registry())
    unsigned=rev.case['unsigned_source']
    authority.validate_calibration(unsigned['calibration'])
    rows=unsigned['opportunities']
    report=[]
    for row in rows:
        status=row['status']
        if status not in STATES:refuse('UNKNOWN_CLOCK_OBSERVATION_STATE')
        report.append({
            'sensor':row['sensor'], 'status':status,
            'raw_origin_id':row['raw_origin_id'],
            'observed_timestamp_float64_hex':(float(row['timestamp']).hex() if status=='ACTIVE' else None),
            'timestamp_factor_present':status=='ACTIVE',
            'missingness_reporting_factor':status=='SCHEDULED_MISSING',
            'unavailable_generates_no_measurement':status=='UNAVAILABLE',
            'exposure_float64_hex':float(row['exposure']).hex(),
        })
    return {
        'status':'DECLARED_SYNTHETIC_LAW_NOT_EMPIRICAL_CALIBRATION',
        'calibration_source_sha256':authority.digest(unsigned['calibration']),
        'calibration_model':authority.CALIBRATION_SCHEMA,
        'clock_prior':'CONTINUOUS_UNIFORM_T_0_TO_2',
        'shared_time_across_sensors':True,
        'time_sigma_A_float64_hex':float(unsigned['calibration']['sigma_A']).hex(),
        'time_sigma_B_float64_hex':float(unsigned['calibration']['sigma_B']).hex(),
        'timestamp_units':'SYNTHETIC_TIME',
        'physical_transition_epoch_ids':[0,1],
        'event_time_observation_not_physical_transition':True,
        'integrate_shared_T_before_normalize':True,
        'reporting':report,
        'calibrated_against_real_instrument':False,
    }


def make_receipt(rev, policy, pinned_digest):
    validate_policy(policy,pinned_digest)
    if not isinstance(rev,journal.Revision):refuse('TYPED_REVISION_REQUIRED')
    if rev.kind!=owner.parent.KIND or rev.model_digest!=clock.MODEL_SHA[owner.parent.KIND]:
        refuse('SYNTHETIC_MODEL_LAW_MISMATCH')
    if rev.family not in FAMILIES:refuse('UNSUPPORTED_FACTOR_FAMILY')
    rev.validate(authority.test_trust_registry())
    if rev.family=='CC':
        src=rev.case['unsigned_source']
        if (src['partition']!='DEVELOPMENT_SYNTHETIC' or
            src['rights_claim']!='SELF_GENERATED_SYNTHETIC_NOT_EXTERNAL_SOURCE' or
            src['real_world_source_admitted'] is not False):
            refuse('REAL_SOURCE_NEVER_ADMITTED_BY_TEST_PROFILE')
    return {
        'schema':RECEIPT_SCHEMA,
        'profile_id':PROFILE_ID,
        'policy_sha256':pinned_digest,
        'source_revision_family':rev.family,
        'source_revision_number':rev.revision,
        'source_event_sha256':hashlib.sha256(owner.canonical(rev.record()).encode()).hexdigest(),
        'source_record':_native_rights_source(rev),
        'clock':_clock_contract(rev),
        'observation_law_digest':clock.MODEL_SHA[owner.parent.KIND],
        'factor_role':'DECLARED_SOURCE_INPUT_NOT_ADDITIONAL_INDEPENDENT_LIKELIHOOD',
        'source_admission':'SYNTHETIC_REFERENCE_ONLY',
        'rights_verified_externally':False,
        'timestamp_calibration_measured':False,
        'independent_custodian':False,
        'authorized_real_world_attribution':False,
        'claim':'PRIVATE_SOFT_ONLY_ABSTAIN',
    }


def validate_receipt(rev,receipt,policy,pinned_digest):
    expected=make_receipt(rev,policy,pinned_digest)
    if type(receipt) is not dict or receipt!=expected:
        refuse('SOURCE_ADMISSION_RECEIPT_CONTENT_MISMATCH')
    return True


def evaluate_real_source_request(request):
    """Typed readiness diagnosis, never a new external authority enrollment.

    An unauthenticated request must not be able to assert its own authorization.
    Do not inspect sensitive raw data or access the requested URI.
    """
    allowed={'source_class','rights_grant_reference','calibration_reference',
             'clock_reference','custodian_reference','source_public_key_reference',
             'consent_or_legal_basis_reference','source_bytes_sha256','requested_profile_id'}
    if type(request) is not dict or set(request)!=allowed:
        refuse('REAL_SOURCE_REQUEST_SCHEMA_INVALID')
    if request['source_class']!='REAL':refuse('USE_SYNTHETIC_PROFILE_FOR_FIXTURE')
    for k,v in request.items():
        if k=='source_class':continue
        if v is not None and (type(v) is not str or not v or v.strip()!=v or len(v)>256):
            refuse('REAL_SOURCE_REQUEST_FIELD_INVALID')
    if request['source_bytes_sha256'] is not None:_sha(request['source_bytes_sha256'])
    present={k:bool(v) for k,v in request.items() if k not in ('source_class','requested_profile_id')}
    return {
        'schema':REAL_DECISION_SCHEMA,
        'decision':'DENY_REAL_SOURCE_NOT_ENROLLED',
        'request_digest':typed_digest(request),
        'references_supplied_but_unverified':present,
        'source_rights_verified':False,
        'calibration_qualified':False,
        'external_custody_verified':False,
        'source_key_authorized':False,
        'clock_qualified':False,
        'posterior_computation_allowed':False,
        'permitted_action':'RETAIN_METADATA_LOCALLY_NO_PRODUCTION_INFERENCE',
        'reason':'NO_INDEPENDENTLY_ADMINISTERED_AUTHORITY_OR_REAL_SOURCE_PROTOCOL_ENROLLED',
        'claim':'PRIVATE_SOFT_ONLY_ABSTAIN',
    }
