"""P1-C1 source-pinned synthetic capability and operation contract.

A *contract-candidate* over the five actually registered local profiles, not a
qualified final H/G/C/O portfolio, production API, or real source-admission grant.
No statistical likelihood, posterior calculation or source authority is defined here.
"""
from __future__ import annotations
import hashlib
import json
import re
from pathlib import Path
from . import p1_product_gateway_v4 as gateway
from . import p1_product_admission_v1 as product

SCHEMA = 'FFBBP_P1_C1_CAPABILITY_MATRIX_V1'
REQUEST_SCHEMA = 'FFBBP_P1_C1_SYNTHETIC_JOB_REQUEST_V1'
API_SCHEMA = 'FFBBP_P1_C1_PRODUCT_API_SPECIFICATION_V1'
RELEASE_STATE = 'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'
PROFILE = product.PROFILE_ID
SOURCE_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ANCHORS = (
    'ffbbp/p1_f001_contracts.py',
    'ffbbp/p1_profile_gateway.py',
    'ffbbp/p1_registered_profiles_v2.py',
    'ffbbp/p1_registered_profiles_v3.py',
    'ffbbp/p1_product_gateway_v4.py',
    'ffbbp/p1_n29_contract_bridge.py',
    'ffbbp/p1_d24bb_clock_owner.py',
    'ffbbp/p1_d24bc_continuous_owner.py',
    'ffbbp/p1_d24bd_reviewed_owner.py',
    'ffbbp/p1_product_admission_v1.py',
    'ffbbp/p1_product_admitted_owner.py',
    'ffbbp/p1_external_enrollment_v1.py',
)
OPERATIONS = ('RUN_PUBLIC_SYNTHETIC_FIXTURE', 'INSPECT_SOFT_POSTERIOR',
              'INTERNAL_REPLAY_VERIFICATION', 'INDEPENDENT_READ_ONLY_VERIFY')
HEX = re.compile(r'[0-9a-f]{64}\Z')
IDENT = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z')

class Refusal(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def source_anchors(root=SOURCE_ROOT):
    root = Path(root)
    result = {}
    for rel in SOURCE_ANCHORS:
        file = root / rel
        if file.is_symlink() or not file.is_file():
            raise Refusal('C1_MISSING_OR_SYMLINK_SOURCE_ANCHOR')
        result[rel] = hashlib.sha256(file.read_bytes()).hexdigest()
    return result


def _law_card(profile_id, card):
    product_profile = profile_id == PROFILE
    if product_profile:
        underlying = 'D24BC_W3_W4_SHARED_CONTINUOUS_GAUSSIAN_TIMESTAMP'
        clock = 'ONE_SHARED_CONTINUOUS_T_UNIFORM_0_2_GAUSSIAN_REPORT_TIME'
        base = 'W3_W4_MARKED_AND_GAUSSIAN_TIMESTAMP_DENSITY'
        target = 'FULL_10000_PATH_W3_POSTERIOR_AFTER_MARGINALIZING_T'
    elif profile_id.startswith('D24BD_') or profile_id.startswith('D24BC_'):
        underlying = 'D24BC_W3_W4_SHARED_CONTINUOUS_GAUSSIAN_TIMESTAMP'
        clock = 'ONE_SHARED_CONTINUOUS_T_UNIFORM_0_2_GAUSSIAN_REPORT_TIME'
        base = 'W3_W4_MARKED_AND_GAUSSIAN_TIMESTAMP_DENSITY'
        target = 'SCOPED_10000_W3_STATE_PATH_POSTERIOR'
    elif profile_id.startswith('D24BB_'):
        underlying = 'D24BB_W3_W4_SHARED_DISCRETE_CLOCK'
        clock = 'SHARED_TWO_CELL_DISCRETE_CLOCK'
        base = 'FROZEN_D24BB_NATIVE_W3_W4'
        target = 'SCOPED_D24BB_JOINT_POSTERIOR'
    elif profile_id == 'N29_TWO_EPOCH':
        underlying = 'N29_TWO_EPOCH_SYNTHETIC'
        clock = 'EXACT_TWO_PHYSICAL_EPOCHS'
        base = 'FROZEN_N29_NATIVE_LAW'
        target = 'SCOPED_N29_FULL_JOINT_POSTERIOR'
    else:
        raise Refusal('C1_UNRECOGNIZED_HISTORICAL_PROFILE')
    return {
        'profile_id': profile_id,
        'registered_card_sha256': digest(card),
        'registered_card': card,
        'mathematical_law': underlying,
        'physical_epoch_ids': [0, 1],
        'observation_measure': base,
        'clock_and_missingness': clock,
        'factor_families': ['HG', 'C', 'O', 'CC'] if profile_id != 'N29_TWO_EPOCH' else ['H', 'C', 'O'],
        'output': target,
        'source_class': 'SELF_GENERATED_SYNTHETIC_ONLY',
        'partition': 'RESEARCH_ONLY',
        'source_rights': 'NOT_EXTERNALLY_VERIFIED',
        'physical_clock_calibration': 'NOT_MEASURED',
        'administrative_independence': 'NOT_ESTABLISHED',
        'claim_ceiling': RELEASE_STATE,
        'implementation': 'SCOPED_SYNTHETIC_OWNER_EXISTS',
        'numerical_qualification': 'SEPARATE_PROFILE_SPECIFIC_RECEIPTS_ONLY',
        'scientific_qualification': 'NOT_QUALIFIED',
        'security_qualification': 'NOT_PRODUCTION_QUALIFIED',
        'product_api': ('LOCAL_BUILTIN_FIXTURE_ONLY' if product_profile else 'MODEL_SPECIFIC_GATEWAY_ONLY'),
        'resource_envelope': ('EXACT_FIXED_10000_PATH_PUBLIC_FIXTURE_ONLY' if product_profile
                              else 'NO_GENERAL_PRODUCT_RESOURCE_ENVELOPE'),
        'unimplemented': ['REAL_SOURCE_INFERENCE', 'ACTOR_ATTRIBUTION', 'EXTERNAL_NO_REFIT_VALIDATION',
                          'PRODUCTION_AUTHENTICATION', 'GENERAL_SCHEDULER_BUDGETS',
                          'UNRESTRICTED_HGCO_LAWS', 'PRODUCTION_API'],
    }


def build_matrix():
    cards = gateway.register()  # inherits source-pinned per-model checks
    expected = {'N29_TWO_EPOCH', 'D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1',
                'D24BC_SHARED_CONTINUOUS_GAUSSIAN_TIME_HGCO_V1',
                'D24BD_DUAL_REVIEWED_SHARED_CONTINUOUS_HGCO_SYNTHETIC_V1', PROFILE}
    if set(cards) != expected:
        raise Refusal('C1_REGISTERED_PROFILE_SET_CHANGED_REQUIRES_NEW_MATRIX')
    policy = product.policy_fixture()
    product.validate_policy(policy, product.policy_digest(policy))
    return {
        'schema': SCHEMA,
        'scope': 'EXISTING_FIVE_SYNTHETIC_REFERENCE_PROFILES_NOT_FINAL_P1_PORTFOLIO',
        'status': 'CONTRACT_CANDIDATE_NOT_FULL_PHASE_ACCEPTANCE',
        'claim_ceiling': RELEASE_STATE,
        'original_task_exits_preserved': True,
        'full_68_tasks_accepted': False,
        'architecture_gates_accepted': False,
        'mathematical_obligations_accepted': False,
        'admitted_real_sources': 0,
        'registered_profiles': [_law_card(k, cards[k]) for k in sorted(cards)],
        'pinned_parent_source_anchors_sha256': source_anchors(),
        'product_admission_policy_sha256': product.policy_digest(policy),
        'no_cross_profile_evidence_product': True,
        'primitive_source_factor_can_be_consumed_once': True,
        'multiple_sources_with_shared_nuisance_require_joint_law': True,
        'partition_truth_isolation_required': True,
        'allowed_public_fixture_operations': list(OPERATIONS),
        'not_yet_frozen_decisions': [
            'FULL_FINAL_HGCO_CAPABILITY_PORTFOLIO_AND_ACCEPTANCE_METRICS',
            'INDEPENDENT_EXTERNAL_SOURCE_RIGHTS_CLOCK_CALIBRATION_AND_CUSTODY',
            'PRODUCTION_HARDWARE_RESOURCE_THROUGHPUT_LATENCY_TARGETS',
            'SOURCE_NATIVE_WORKERS_AND_WEIGHTS',
            'GENERAL_API_AUTHENTICATION_BUDGETS_CANCELLATION_AND_RETENTION',
            'INDEPENDENT_BLINDED_SCIENTIFIC_STUDIES',
        ],
    }


def verify_frozen_matrix(doc, expected_sha256):
    if type(expected_sha256) is not str or not HEX.fullmatch(expected_sha256):
        raise Refusal('C1_MATRIX_PIN_REQUIRED')
    if type(doc) is not dict or digest(doc) != expected_sha256 or doc != build_matrix():
        raise Refusal('C1_MATRIX_SOURCE_OR_CONTENT_MISMATCH')
    return True


def validate_request(request, matrix, matrix_sha256):
    """Strict request *shape* admission only, not an authorization to run work."""
    verify_frozen_matrix(matrix, matrix_sha256)
    keys = {'schema', 'request_id', 'operation', 'profile_id', 'source_class',
            'partition', 'evidence_role', 'expected_generation', 'model_card_sha256',
            'requested_claim', 'fixture_mode'}
    if type(request) is not dict or set(request) != keys:
        raise Refusal('C1_REQUEST_SCHEMA_INVALID')
    if request['schema'] != REQUEST_SCHEMA or type(request['request_id']) is not str or not IDENT.fullmatch(request['request_id']):
        raise Refusal('C1_REQUEST_ID_OR_SCHEMA_INVALID')
    if request['operation'] not in OPERATIONS:
        raise Refusal('C1_OPERATION_NOT_IMPLEMENTED')
    if request['profile_id'] != PROFILE:
        raise Refusal('C1_PRODUCT_OPERATION_REQUIRES_EXACT_PROFILE')
    if request['source_class'] != 'SYNTHETIC' or request['partition'] != 'RESEARCH':
        raise Refusal('C1_REAL_OR_TRUTH_SOURCE_NOT_AUTHORIZED')
    if request['evidence_role'] != 'SOURCE_EVENT_NOT_DERIVED_LIKELIHOOD':
        raise Refusal('C1_EVIDENCE_ROLE_NOT_AUTHORIZED')
    if request['requested_claim'] != 'PRIVATE_SOFT_ONLY_ABSTAIN' or request['fixture_mode'] is not True:
        raise Refusal('C1_UNAUTHORIZED_CLAIM_OR_EXTERNAL_WORKLOAD')
    if type(request['expected_generation']) is not int or request['expected_generation'] < 0:
        raise Refusal('C1_BAD_EXPECTED_GENERATION')
    card = next(x for x in matrix['registered_profiles'] if x['profile_id'] == PROFILE)
    if request['model_card_sha256'] != card['registered_card_sha256']:
        raise Refusal('C1_MODEL_CARD_SUBSTITUTION')
    return {'schema': REQUEST_SCHEMA+'_ACCEPTED_SHAPE_ONLY',
            'request_sha256': digest(request), 'execution_authorized': False,
            'real_source_admitted': False, 'claim': RELEASE_STATE}


def make_request(operation, expected_generation, request_id='public-fixture-1'):
    matrix = build_matrix()
    card = next(x for x in matrix['registered_profiles'] if x['profile_id'] == PROFILE)
    return {'schema': REQUEST_SCHEMA, 'request_id': request_id,
            'operation': operation, 'profile_id': PROFILE,
            'source_class': 'SYNTHETIC', 'partition': 'RESEARCH',
            'evidence_role': 'SOURCE_EVENT_NOT_DERIVED_LIKELIHOOD',
            'expected_generation': expected_generation,
            'model_card_sha256': card['registered_card_sha256'],
            'requested_claim': 'PRIVATE_SOFT_ONLY_ABSTAIN', 'fixture_mode': True}


def api_specification():
    return {'schema': API_SCHEMA, 'status': 'DESIGNED_NOT_IMPLEMENTED_AS_NETWORK_SERVICE',
            'claim_ceiling': RELEASE_STATE,
            'localhost_dry_run_existing': 'POST /v1/dry-run (EXTERNAL_ENROLLMENT_ONLY_NO_INFERENCE)',
            'planned_routes': [
                {'method': 'POST', 'path': '/v1/jobs', 'status': 'NOT_IMPLEMENTED_AUTHENTICATED_JOB_API'},
                {'method': 'GET', 'path': '/v1/jobs/{job_id}', 'status': 'NOT_IMPLEMENTED'},
                {'method': 'POST', 'path': '/v1/jobs/{job_id}/cancel', 'status': 'NOT_IMPLEMENTED'},
                {'method': 'GET', 'path': '/v1/jobs/{job_id}/posterior', 'status': 'NOT_IMPLEMENTED'},
                {'method': 'POST', 'path': '/v1/sources/{source_id}/corrections', 'status': 'NOT_IMPLEMENTED'},
                {'method': 'GET', 'path': '/v1/jobs/{job_id}/replay', 'status': 'NOT_IMPLEMENTED'},
                {'method': 'GET', 'path': '/v1/jobs/{job_id}/claims', 'status': 'NOT_IMPLEMENTED'},
                {'method': 'GET', 'path': '/v1/jobs/{job_id}/evidence', 'status': 'NOT_IMPLEMENTED'},
            ],
            'existing_local_demonstration': 'public fixture CLI, independent read-only replay',
            'security': 'NO_PUBLIC_INTERFACE_NO_REAL_SOURCE_INGESTION',
            'missing_hard_gates': ['AUTHENTICATED_HOST', 'BUDGET_ENFORCEMENT', 'CANCELLATION',
                                   'SOURCE_RIGHTS', 'REAL_CLOCK_CALIBRATION', 'DATA_RETENTION',
                                   'QUALIFIED_HOST_SECURITY', 'INDEPENDENT_KEY_CUSTODY'],
            'response_required_fields': ['schema', 'profile_id', 'model_digest',
                                         'source_revision_ids', 'generation', 'posterior_scope',
                                         'numerical_status', 'claim_ceiling', 'refusal_reason'],
            'no_inference_from_an_api_specification': True}
