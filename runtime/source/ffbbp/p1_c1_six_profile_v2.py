"""R91 strict additive six-profile product matrix; original C1 v1 unchanged.

Shape admission and proposal routing only. NO authentication, production service,
real source, external keys, or decision authority is created by this module.
"""
from __future__ import annotations
from hashlib import sha256
import json
import re
from pathlib import Path
from . import p1_c1_contracts as C1
from . import p1_product_gateway_v4 as V4
from . import p1_synthetic_r90_gateway_v5 as V5
from . import r90_native_owner as N
from . import r91_fixed_grid_cert_v1 as NUM

SCHEMA='FFBBP_P1_C1_SIX_PROFILE_MATRIX_R91_V2'
REQUEST='FFBBP_R91_SYNTHETIC_JOB_SHAPE_V1'
RELEASE='PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE'
ACTIVITIES=('INSPECT_SYNTHETIC_SOFT_POSTERIOR','CHECK_FIXED_GRID_CERTIFICATE','READ_ONLY_SYNTHETIC_REPLAY')

class Refusal(ValueError): pass

def _read_old():
    path=Path(__file__).resolve().parents[1]/'release/P1_C1_CAPABILITY_MATRIX.json'
    if path.is_symlink() or not path.is_file():raise Refusal('R91_C1_FROZEN_REFERENCE_ABSENT')
    raw=path.read_bytes()
    doc=json.loads(raw)
    if doc != C1.build_matrix() or len(doc['registered_profiles'])!=5:
        raise Refusal('R91_ORIGINAL_C1_MATRIX_CHANGED')
    return doc,sha256(raw).hexdigest()

def build_matrix():
    original,original_sha=_read_old()
    old_cards=V4.register()
    new_cards=V5.register()
    if len(old_cards)!=5 or len(new_cards)!=6 or set(new_cards)!=set(old_cards)|{N.PROFILE_ID}:
        raise Refusal('R91_EXPECTED_FIVE_PLUS_ONE_ONLY')
    for k,v in old_cards.items():
        if new_cards[k]!=v:raise Refusal('R91_HISTORICAL_CARD_MUTATION')
    r90=new_cards[N.PROFILE_ID]
    if (r90['model_contract_sha256']!=N.CONTRACT_SHA or r90['source_class']!='SYNTHETIC_ONLY' or
        r90['real_source_accepted'] or r90['full_changed_source_regression_accepted']):
        raise Refusal('R91_R90_CARD_SCOPE_CHANGED')
    existing=original['registered_profiles']
    only_one={
      'profile_id':N.PROFILE_ID,
      'registered_card':r90,
      'registered_card_sha256':C1.digest(r90),
      'mathematical_law':'R83_EXACT_THREE_EPOCH_MARKED_BINARY_MARKOV_WITH_INFORMATIVE_OPPORTUNITY',
      'physical_epoch_ids':[0,1,2],
      'observation_measure':'JOINT_AVAILABLE_STATE_AND_FULL_OR_HIGH_ONLY_MARKS',
      'clock_and_missingness':'THREE_EXACT_DISCRETE_SYNTHETIC_EPOCHS; AVAILABILITY_INFORMATIVE; RETRACTION_ABSENT_FACTOR',
      'factor_families':['ABSTRACT_THREE_SLOT_MARKED_COUNTS'],
      'output':'EXACT_EIGHT_HIDDEN_PATH_POSTERIOR_WITH_OPTIONAL_R91_FIXED_GRID_CERT',
      'source_class':'SELF_GENERATED_SYNTHETIC_ONLY',
      'source_rights':'NOT_EXTERNAL',
      'partition':'RESEARCH_ONLY',
      'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE',
      'model_contract_sha256':N.CONTRACT_SHA,
      'R85_reference_algorithm_sha256':NUM.R85_CERT_SOURCE_SHA,
      'numerical_method':'R91_PROSPECTIVE_RATIONAL_GRID_65536; STRESS_GRID_256',
      'numerical_qualification':'SYNTHETIC_ONLY_FROZEN_GRID_REFUSAL; NO_GENERAL_NUMERIC_CERTIFICATE',
      'exact_profile':'EXACT_NATIVE_R90_OWNER',
      'product_api':'R91_SHAPE_ONLY_NOT_AUTHENTICATED_REMOTE_EXECUTION',
      'administrative_independence':'NOT_ESTABLISHED',
      'physical_clock_calibration':'NOT_MEASURED',
      'scientific_qualification':'NOT_QUALIFIED',
      'security_qualification':'NOT_PRODUCTION_QUALIFIED',
      'resource_envelope':'FINITE_THREE_EPOCH_EIGHT_PATH_REFERENCE_ONLY',
      'real_source_admitted':False,
      'external_custody_accepted':False,
      'full_changed_source_accepted':False,
      'unimplemented':['REAL_SOURCE_INFERENCE','PHYSICAL_OBJECT_TRACKING','ACTOR_IDENTIFICATION',
        'PRODUCTION_AUTHENTICATION','INDEPENDENT_EXTERNAL_CUSTODY','HOST_RESOURCE_ENFORCEMENT',
        'GENERAL_HGCO_NUMERICS','PUBLIC_RELEASE']
    }
    return {
      'schema':SCHEMA,'status':'SIX_PROFILE_CONTRACT_CANDIDATE_NOT_PRODUCT_RELEASE',
      'parent_C1_matrix_sha256':original_sha,
      'parent_C1_registered_cards_sha256':C1.digest(existing),
      'five_existing_profiles_unchanged':True,
      'original_C1_schema':original['schema'],
      'registered_profiles':existing+[only_one],
      'registered_profile_count':6,
      'source_pins':{
        'R90_model_contract_sha256':N.CONTRACT_SHA,
        'R90_fixture_sha256':NUM.FIXTURE_SHA,
        'R85_reference_numerical_algorithm_sha256':NUM.R85_CERT_SOURCE_SHA,
      },
      'source_roles':'SOURCE_EVENT_NOT_DERIVED_LIKELIHOOD',
      'no_cross_profile_evidence_product':True,
      'no_real_source_inference':True,
      'claim_ceiling':'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE',
      'allowed_shape_only_synthetic_activities':list(ACTIVITIES),
      'original_task_exits_preserved':True,
      'full_74_task_acceptance':False,
      'full_changed_source_regression_accepted':False,
      'mathematical_obligations_accepted':False,
      'real_source_accepted':False,
      'independently_administered_external_custody':False,
    }

def validate_request(request,matrix,matrix_sha256):
    try: expected=build_matrix()
    except (KeyError,TypeError,ValueError) as e:raise Refusal('R91_C1_BUILD_REFUSED') from e
    if type(matrix_sha256) is not str or not re.fullmatch('[a-f0-9]{64}',matrix_sha256):raise Refusal('R91_MATRIX_PIN_REQUIRED')
    if matrix!=expected or C1.digest(matrix)!=matrix_sha256:raise Refusal('R91_SIX_PROFILE_MATRIX_INCONSISTENT')
    required={'schema','request_id','operation','profile_id','source_class','partition','evidence_role',
              'model_card_sha256','model_contract_sha256','model_fixture_sha256','requested_claim','fixture_mode'}
    if type(request) is not dict or set(request)!=required:raise Refusal('R91_REQUEST_SCHEMA')
    if request['schema']!=REQUEST or type(request['request_id']) is not str or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}',request['request_id']):raise Refusal('R91_REQUEST_ID_OR_SCHEMA')
    if request['operation'] not in ACTIVITIES:raise Refusal('R91_ACTIVITY_NOT_IMPLEMENTED')
    if request['profile_id']!=N.PROFILE_ID or request['model_card_sha256']!=matrix['registered_profiles'][-1]['registered_card_sha256']:
        raise Refusal('R91_MODEL_CARD_OR_PROFILE_MISMATCH')
    if request['model_contract_sha256']!=N.CONTRACT_SHA or request['model_fixture_sha256']!=NUM.FIXTURE_SHA:
        raise Refusal('R91_MODEL_CONTRACT_OR_FIXTURE_MISMATCH')
    if request['source_class']!='SYNTHETIC_ONLY' or request['partition']!='RESEARCH_ONLY' or request['evidence_role']!='SOURCE_EVENT_NOT_DERIVED_LIKELIHOOD':
        raise Refusal('R91_SOURCE_ROLE_OR_PARTITION_REFUSED')
    if request['requested_claim']!='PRIVATE_SOFT_ONLY_ABSTAIN' or request['fixture_mode'] is not True:
        raise Refusal('R91_CLAIM_OR_EXECUTION_REFUSED')
    return {'schema':REQUEST+'_VALIDATED','shape_valid':True,'execution_authorized':False,
            'real_source_accepted':False,'full_release_authorized':False,'release':RELEASE}

def synthetic_request(operation='CHECK_FIXED_GRID_CERTIFICATE',request_id='r91-synthetic-1'):
    matrix=build_matrix()
    return {'schema':REQUEST,'request_id':request_id,'operation':operation,'profile_id':N.PROFILE_ID,
      'source_class':'SYNTHETIC_ONLY','partition':'RESEARCH_ONLY',
      'evidence_role':'SOURCE_EVENT_NOT_DERIVED_LIKELIHOOD',
      'model_card_sha256':matrix['registered_profiles'][-1]['registered_card_sha256'],
      'model_contract_sha256':N.CONTRACT_SHA,'model_fixture_sha256':NUM.FIXTURE_SHA,
      'requested_claim':'PRIVATE_SOFT_ONLY_ABSTAIN','fixture_mode':True}
