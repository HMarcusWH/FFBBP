"""P1-C2 versioned *proposed final-portfolio* and acceptance contract.

This module freezes the TARGET interfaces, not an operational ability or numeric
acceptance threshold. The authoritative C1 source-pinned five synthetic
references remain unchanged. A target-profile entry is never a runtime model
registration and a contract-valid input is never an authorization to infer.

No new likelihoods, posterior weights, authentication or source rights.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from . import p1_c1_contracts as c1

SOURCE = Path(__file__).resolve().parents[1]
SCHEMA = 'FFBBP_P1_C2_PORTFOLIO_CONTRACT_V1'
PROTOCOL_SCHEMA = 'FFBBP_P1_C2_ACCEPTANCE_PROTOCOL_V1'
API_SCHEMA = 'FFBBP_P1_C2_API_TARGET_V1'
CLAIM = 'PRIVATE_SOFT_ONLY_DENY_FULL_RELEASE'
C1_SHA = 'b52b4a89a0fcc08fd01e5860f1979fff43eb1b9bb9b84ae8ab1bdc36c82b0889'
PARENT_SOURCE = ('ffbbp/p1_c1_contracts.py', 'ffbbp/p1_c1_operator.py',
                 'release/P1_C1_CAPABILITY_MATRIX.json',
                 'release/P1_C1_API_CONTRACT.json',
                 'ffbbp/p1_product_gateway_v4.py', 'ffbbp/p1_product_admitted_owner.py')
OPPORTUNITY_STATES = ('ACTIVE_MARKED','ACTIVE_EMPTY','ACTIVE_CENSORED','SCHEDULED_MISSING',
                      'UNAVAILABLE','UNKNOWN_AVAILABILITY','NOT_SELECTED')
GATES = ('MODEL_LAW_AND_BASE_MEASURE','INDEPENDENT_REFERENCE_PARITY','SOURCE_AND_FACTOR_ANCESTRY',
         'NUMERICAL_ERROR_AND_NORMALIZATION','PRECOMMITTED_SCIENTIFIC_PROTOCOL',
         'REAL_SOURCE_RIGHTS_AND_MEASURED_CLOCK_WHERE_RELEVANT','HARDWARE_RESOURCE_ENVELOPE',
         'PRIVACY_SECURITY_AND_WORKER_ISOLATION','INDEPENDENT_COLD_REPRODUCTION',
         'RELEASE_CLAIM_AND_TASK_COVERAGE')

class Refusal(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def encode(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',',':'),
                      allow_nan=False).encode('utf-8')


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def read_c1():
    path=SOURCE/'release/P1_C1_CAPABILITY_MATRIX.json'
    if path.is_symlink() or not path.is_file():
        raise Refusal('C2_PARENT_MATRIX_MISSING')
    try: matrix=json.loads(path.read_bytes())
    except (ValueError,UnicodeError):raise Refusal('C2_PARENT_MATRIX_MALFORMED') from None
    c1.verify_frozen_matrix(matrix,C1_SHA)
    return matrix


def _parent_locks():
    locks={}
    for rel in PARENT_SOURCE:
        f=SOURCE/rel
        if f.is_symlink() or not f.is_file():raise Refusal('C2_MISSING_OR_SYMLINK_PARENT')
        locks[rel]=hashlib.sha256(f.read_bytes()).hexdigest()
    return locks


# Immutable *requirements*, not implemented model providers or admitted live profiles.
# Each target must retain its own law, base measure, output and negative tests.
_TARGETS = (
  ('H_FINITE_POINT_HISTORY','H','REQUIRED','PHYSICAL_HISTORY_JANOSSY','FINITE_MARKED_SETS',
   'UNKNOWN_OBJECT_COUNT_BIRTH_SURVIVAL_DEATH_MISSED_DETECTIONS_CLUTTER',
   ('object_cardinality_posterior','physical_history_posterior','data_origin_posterior','evidence'),
   ('NORMALIZED_JANOSSY_EMPTY_AND_NONEMPTY','ORIGIN_PARTITION_EXHAUSTIVENESS','FIRST_DETECTION_VS_FULL_HISTORY'),
   ('B010','B011','B012','B013','B014','B015')),
  ('H_CONDITIONAL_GAUSSIAN','H','REQUIRED','CONDITIONAL_CONTINUOUS_TRAJECTORY','MIXED_DISCRETE_CONTINUOUS_DENSITY',
   'TRAJECTORY_AND_ORIGIN_UNCERTAINTY_WITH_CONDITIONAL_GAUSSIAN_STATE',
   ('trajectory_mixture_posterior','mixture_covariance','association_posterior','log_evidence'),
   ('INDEPENDENT_GAUSSIAN_INTEGRATION','MIXTURE_COVARIANCE_AND_MISSED_DETECTIONS','NONDEGENERATE_NORMALIZATION'),
   ('B016','B017','B018')),
  ('H_CORRELATED_MULTISENSOR_EXTENDED','H','REQUIRED','CORRELATED_SENSORS_EXTENDED_MULTIRETURN','JOINT_MARKED_OBSERVATION_LAW',
   'COMMON_NUISANCE_AND_ZERO_TO_MULTIPLE_RETURNS_PER_OBJECT_PER_EXPOSURE',
   ('joint_observation_likelihood','origin_and_track_posterior','evidence'),
   ('SAME_EPOCH_ONE_TRANSITION','NO_INDEPENDENCE_PRODUCT_WITH_COMMON_NUISANCE','EXTENDED_TARGET_NORMALIZATION'),
   ('B009','B012','B013','B014')),
  ('G_EXCLUSIVE_GROUP_PARTITIONS','G','REQUIRED','NORMALIZED_GROUP_PARTITION_AND_LINEAGE','FINITE_PARTITION_HISTORY',
   'GROUP_CO_MEMBERSHIP_SPLIT_MERGE_WITH_IDENTITY_UNCERTAINTY',
   ('group_partition_posterior','co_membership_posterior','split_merge_lineage'),
   ('PARTITION_NORMALIZATION','SPLIT_MERGE_BIRTH_DEATH','GROUP_LABEL_PERMUTATION_INVARIANCE'),
   ('B019','B020','B021')),
  ('G_OVERLAPPING_DYNAMIC_INFLUENCES','G','REQUIRED','NONEXCLUSIVE_CONTINUOUS_INFLUENCE_FIELD','CONTINUOUS_INFLUENCE_AND_DYNAMIC_FIELD',
   'OVERLAPPING_MEMBERSHIP_COUPLED_TO_TIME_EVOLVING_LATENT_FIELD_AND_GAUGE',
   ('nonexclusive_influence_posterior','field_path_posterior','field_uncertainty','joint_group_field_evidence'),
   ('NONEXCLUSIVE_WEIGHTS_NOT_PARTITION','FIELD_GAUGE_AND_BACKGROUND','RETRODICTION_AND_NO_REFIT_REPLAY'),
   ('B019','B020','B025','B026','B027','B028','B029')),
  ('C_POISSON_MARKED_EXPOSURE','C','REQUIRED','EXPOSURE_AWARE_POISSON_MARKED_PROCESS','COUNTING_AND_MARK_DENSITY',
   'ZERO_AND_MISSING_EXPOSURE_DISTINCT_WITH_DECLARED_SELECTION_PROCESS',
   ('count_likelihood','marked_event_likelihood','posterior_intensity','evidence'),
   ('ZERO_EXPOSURE_VS_MISSING_EXPOSURE','CENSORING_VS_OBSERVED_ZERO','MARKED_PROCESS_NORMALIZATION'),
   ('B030','B031')),
  ('C_OVERDISPERSED','C','OPTIONAL_RETAINED','OVERDISPERSED_EXPOSURE_COUNT','DISCRETE_OVERDISPERSED_COUNTS',
   'OVERDISPERSION_WITH_SOURCE_AND_EXPOSURE_DEPENDENCE',
   ('overdispersed_count_posterior','dispersion_posterior','evidence'),
   ('DISPERSION_BOUNDARY_CASE','ZERO_EXPOSURE_NO_FORCED_ZERO_IF_UNAVAILABLE','NO_POISSON_CONFLATION'),
   ('B022','B030','B032')),
  ('C_LOG_GAUSSIAN_COX','C','OPTIONAL_RETAINED','LOG_GAUSSIAN_COX_EXPOSURE','LATENT_INTENSITY_MIXED_POINT_PROCESS',
   'STOCHASTIC_LOG_INTENSITY_WITH_QUADRATURE_AND_CALIBRATED_EXPOSURE',
   ('latent_intensity_field_posterior','count_predictive_distribution','evidence'),
   ('POSITIVE_INTENSITY_SUPPORT','QUADRATURE_ERROR_DECLARATION','NO_CONDITIONAL_LIKELIHOOD_AS_MARGINAL'),
   ('B022','B031','B032')),
  ('O_LINEAR_GAUSSIAN_FULL_COV','O','REQUIRED','FULL_COVARIANCE_LINEAR_GAUSSIAN_INVERSE','MULTIVARIATE_GAUSSIAN_DENSITY',
   'STATIC_OR_DYNAMIC_OPERATOR_WITH_BOUNDED_CALIBRATION_NUISANCE',
   ('inverse_parameter_posterior','full_posterior_covariance','model_evidence'),
   ('CORRELATED_COVARIANCE','RANK_DEFICIENCY_AND_GAUGE','INDEPENDENT_MATRIX_REFERENCE'),
   ('B033','B034')),
  ('O_NONLINEAR_NON_GAUSSIAN','O','OPTIONAL_RETAINED','NONLINEAR_NON_GAUSSIAN_INVERSE','DECLARED_NON_GAUSSIAN_REFERENCE_MEASURE',
   'NONLINEAR_RESPONSE_WITH_NON_GAUSSIAN_PRIOR_NOISE_AND_NUMERIC_APPROXIMATION',
   ('operator_parameter_posterior','posterior_predictive','approximate_evidence_or_refusal'),
   ('NON_GAUSSIAN_SUPPORT','OPERATOR_JACOBIAN_AND_UNITS','APPROXIMATION_BIAS_AND_REFUSAL'),
   ('B024','B033','B034')),
  ('JOINT_HGCO_NORMALIZED','JOINT_HGCO','REQUIRED','ONE_JOINT_PHYSICAL_HISTORY_GROUP_COUNT_OPERATOR_LAW','MIXED_JANOSSY_MARKED_COUNT_AND_OPERATOR_MEASURES',
   'SINGLE_FACTOR_LEDGER_AND_COUPLED_SHARED_FIELD_NUISANCE_POSTERIOR',
   ('joint_posterior','marginal_projections','model_evidence','claim_specific_uncertainty'),
   ('ONE_POSTERIOR_OWNER','SHARED_NUISANCE_INTEGRATED_BEFORE_NORMALIZATION','EPOCH_AND_FACTOR_UNIQUENESS','INDEPENDENT_TINY_WORLD'),
   ('B004','B005','B006','B007','B008','B009','B018','B020','B029','B034')),
)

DECISION_KEYS = (
 ('HARDWARE_RESOURCE_ENVELOPE','PLATFORM_LEAD','host_identity','memory_and_concurrency','latency_and_throughput'),
 ('NUMERIC_TOLERANCE_BY_QUANTITY','NUMERICAL_LEAD','metric_and_support','tolerance_and_comparator','error_budget'),
 ('SCIENTIFIC_POWER_AND_COVERAGE','SCIENTIFIC_LEAD','study_design','false_alarm_and_coverage','untouched_partition'),
 ('REAL_SOURCE_RIGHTS_AND_CONSENT','DATA_OWNER_AND_PRIVACY_OFFICER','lawful_purpose','source_rights','retention'),
 ('PHYSICAL_CLOCK_CALIBRATION','INDEPENDENT_CLOCK_AND_CALIBRATION_CUSTODIAN','clock_standard','instrument_measurements','time_error_model'),
 ('WORKER_SECURITY_AND_KEY_ROOT','SECURITY_LEAD_AND_INDEPENDENT_CUSTODIAN','host_isolation','key_rotation','checkpoint_heads'),
 ('PRODUCT_AUTHENTICATION_AND_BUDGETS','PRODUCT_OWNER','identity_provider','grant_and_cancel','API_retention'),
 ('INDEPENDENT_FINAL_ACCEPTANCE','INDEPENDENT_REVIEWER','profile_protocol','artifact_identity','qualified_claim'),
)


def build_portfolio():
    c1_matrix=read_c1()
    targets=[]
    for pid,fam,req,law,measure,state,outs,neg,links in _TARGETS:
        targets.append({
           'profile_id':pid,'family':fam,'inclusion':req,'implementation_state':'TARGET_CONTRACT_NOT_QUALIFIED',
           'runtime_registered':False,'full_programme_requirement':True,
           'generative_law':law,'reference_measure':measure,'state_and_support':state,
           'physical_time':'MODEL_OWNED_EPOCH_AND_CLOCK_SUPPORT_NOT_HARDCODED',
           'opportunity_states':list(OPPORTUNITY_STATES),
           'source_role':'RIGHTS_AND_CALIBRATION_REQUIRED_WHERE_REAL',
           'shared_nuisance':'JOINT_CONDITIONING_NO_INDEPENDENT_FACTOR_PRODUCT',
           'quantities':list(outs),'reference_obligations':list(neg),
           'source_task_anchors':list(links),
           'current_qualifying_evidence':None,
           'claim_policy':'ABSTAIN_UNTIL_INDEPENDENTLY_QUALIFIED',
        })
    return {
       'schema':SCHEMA,'programme':'FFBBP-FULL-PLAN-20261028-R1',
       'contract_scope':'FULL_PROGRAMME_TARGET_NOT_RUNTIME_IMPLEMENTATION',
       'contract_status':'STRUCTURALLY_FROZEN_PENDING_EXTERNAL_AND_NUMERICAL_DECISIONS',
       'claim_ceiling':CLAIM,'real_source_permissions':0,
       'parent_c1_capability_sha256':C1_SHA,
       'parent_c1_registered_profile_sha256':{p['profile_id']:p['registered_card_sha256']
                                             for p in c1_matrix['registered_profiles']},
       'parent_c1_source_anchors_sha256':_parent_locks(),
       'target_profiles':targets,
       'global_gates':list(GATES),
       'unresolved_authority_and_acceptance_decisions':[
          {'decision_id':d,'owner_role':role,'required_fields':list(fields),
           'status':'UNRESOLVED','decision_record_sha256':None,'signed_off_by':None}
          for d,role,*fields in DECISION_KEYS],
       'all_original_tasks':[f'B{i:03d}' for i in range(1,69)],
       'supplemental_tasks':[f'F{i:03d}' for i in range(1,7)],
       'architecture_gates':[f'E{i}' for i in range(10)],
       'mathematical_obligations':[f'M{i:02d}' for i in range(1,15)],
       'original_requirements_may_not_be_waived_by_scope_label':True,
       'capability_admission':'NONE',
       'status_not_probability_of_truth':True,
       'no_cross_model_evidence_multiplication':True,
       'no_inference_or_authorization_by_contract_validation':True,
    }


def _quantitative_metric(profile_id, quantity):
    """Name the required comparator class without inventing an acceptance threshold."""
    if 'covariance' in quantity:
        return 'COVARIANCE_OPERATOR_NORM_DISCREPANCY'
    if 'evidence' in quantity or quantity=='joint_observation_likelihood':
        return 'ABS_LOG_EVIDENCE_OR_LOG_LIKELIHOOD_DIFFERENCE'
    if 'field' in quantity or 'influence' in quantity or 'intensity' in quantity:
        return 'HELD_OUT_PREDICTIVE_SCORE_AND_WEAK_MARGINAL_DISTANCE'
    if 'count' in quantity or 'cardinality' in quantity:
        return 'COUNT_DISTRIBUTION_TV_AND_CALIBRATION'
    if 'group' in quantity or 'co_membership' in quantity or 'partition' in quantity:
        return 'LABEL_INVARIANT_GROUP_POSTERIOR_SCORE'
    if 'time' in quantity:
        return 'CLOCK_CALIBRATION_ERROR_AND_REPLAY_SENSITIVITY'
    if 'operator' in quantity or 'parameter' in quantity:
        return 'SUPPORT_AWARE_PARAMETER_POSTERIOR_DISTANCE'
    if 'posterior' in quantity or 'trajectory' in quantity or 'history' in quantity or 'origin' in quantity:
        return 'SUPPORT_AWARE_POSTERIOR_DISCREPANCY'
    return 'INDEPENDENT_REFERENCE_DISCREPANCY'


def _reference_route(profile_id):
    if profile_id.startswith('H_CONDITIONAL'):
        return 'INDEPENDENT_GAUSSIAN_MIXTURE_AND_NUMERIC_INTEGRATION'
    if profile_id.startswith(('G_OVERLAPPING','C_LOG_GAUSSIAN','O_NONLINEAR')):
        return 'MODEL_SPECIFIC_INDEPENDENT_QUADRATURE_OR_FINITE_REFERENCE'
    if profile_id.startswith('JOINT_'):
        return 'INDEPENDENT_COMPLETE_TINY_WORLD_ENUMERATION'
    return 'INDEPENDENT_SMALL_WORLD_EXACT_OR_SEPARATE_REFERENCE'


def build_acceptance_protocol():
    portfolio=build_portfolio()
    profiles=[]
    for target in portfolio['target_profiles']:
        # Precommitment receipts are REQUIRED but intentionally not invented.
        metrics=[
          {'quantity_id':q,'reference_method':_reference_route(target['profile_id']),
           'error_metric':_quantitative_metric(target['profile_id'],q),'error_tolerance':None,
           'confidence_or_interval_rule':None,'host_resource_envelope':None,
           'data_and_partition_identity':None,'independent_reviewer':None,
           'status':'PRECOMMITMENT_REQUIRED_BEFORE_RESERVED_TESTS'}
          for q in target['quantities']]
        profiles.append({
          'profile_id':target['profile_id'],'inclusion':target['inclusion'],
          'reference_obligations':target['reference_obligations'],
          'negative_tests':list(target['reference_obligations'])+
             ['WRONG_MODEL_SOURCE_AND_CLOCK_IDENTITY','EVALUATOR_TRUTH_LEAKAGE',
              'STALE_CORRECTION_AND_DOUBLE_COUNTING','UNSUPPORTED_SCOPE_AND_NONFINITE_INPUT'],
          'quantitative_acceptance':metrics,
          'mandatory_acceptance_gates':list(GATES),
          'evidence_record_sha256':None,
          'independently_qualified':False,
          'release_accepted':False,
        })
    return {
      'schema':PROTOCOL_SCHEMA,'portfolio_sha256':digest(portfolio),
      'study_status':'SPECIFIED_NO_FROZEN_EMPIRICAL_THRESHOLDS',
      'profile_acceptance':profiles,
      'failure_policy':'ABSTAIN_OR_REJECT_NEVER_SELF_PROMOTE',
      'reserved_data_unopened_required':True,
      'independent_calculation_and_administration_distinct':True,
      'real_source_admission_remains_denied':True,
      'full_programme_qualification':False,
      'permission_to_change_thresholds_after_results':False,
    }


def build_api_target():
    return {
      'schema':API_SCHEMA,'portfolio_sha256':digest(build_portfolio()),
      'status':'INTERFACE_SPEC_ONLY_NO_AUTHENTICATED_PRODUCTION_SERVICE',
      'current_implemented_entrypoint':'P1_C1_LOCAL_BUILTIN_SYNTHETIC_FIXTURE',
      'routes':[{'method':method,'path':path,'status':'NOT_IMPLEMENTED',
                 'required_controls':list(controls)} for method,path,controls in (
                   ('POST','/v1/jobs',('AUTH','MODEL_PIN','PARTITION','BUDGET','IDEMPOTENCY')),
                   ('GET','/v1/jobs/{job_id}',('AUTH','SCOPE','REVISION')),
                   ('POST','/v1/jobs/{job_id}/cancel',('AUTH','GRANT','CANCEL_FENCE')),
                   ('GET','/v1/jobs/{job_id}/posterior',('AUTH','MODEL_PIN','FULL_SOFT_POSTERIOR','NUMERICAL_STATUS')),
                   ('POST','/v1/sources/{source_id}/corrections',('AUTH','SOURCE_REVISION','PROPAGATED_INVALIDATION')),
                   ('POST','/v1/sources/{source_id}/withdraw',('AUTH','RIGHTS','CORRECTION_REPLAY')),
                   ('POST','/v1/sources/{source_id}/return',('AUTH','NEW_REVISION','FACTOR_IDEMPOTENCE')),
                   ('GET','/v1/jobs/{job_id}/replay',('AUTH','MODEL_PIN','REPLAY_WINDOW')),
                   ('GET','/v1/jobs/{job_id}/claims',('AUTH','CLAIM_AUTHORITY','REFUSAL')),
                   ('GET','/v1/jobs/{job_id}/evidence',('AUTH','SOURCE_PROVENANCE','INDEPENDENT_CHECK')),
                   ('GET','/v1/profiles',('AUTH','PROFILE_SCOPE','NONPROMOTION')))],
      'job_request_required':['schema','request_id','profile_id','model_digest',
                              'source_revision_ids','partition','requested_quantities',
                              'budget_ref','claim_scope','idempotency_key'],
      'response_required':['schema','job_id','profile_id','model_digest','source_revision_ids',
                           'generation','posterior_scope','numerical_status','claim_ceiling',
                           'refusal_reason','superseded_by'],
      'default_result':'DENY_UNIMPLEMENTED_OR_UNQUALIFIED',
      'any_valid_contract_grants_source_or_inference_rights':False,
    }


def verify_bundle(portfolio, acceptance, api, portfolio_sha, acceptance_sha, api_sha):
    for value,sha in ((portfolio,portfolio_sha),(acceptance,acceptance_sha),(api,api_sha)):
        if type(sha) is not str or len(sha)!=64 or any(x not in '0123456789abcdef' for x in sha):
            raise Refusal('C2_EXACT_DIGEST_REQUIRED')
        if type(value) is not dict or digest(value)!=sha:
            raise Refusal('C2_ARTIFACT_DIGEST_MISMATCH')
    if portfolio!=build_portfolio():raise Refusal('C2_PORTFOLIO_SOURCE_MISMATCH')
    if acceptance!=build_acceptance_protocol():raise Refusal('C2_ACCEPTANCE_OR_TARGET_MISMATCH')
    if api!=build_api_target():raise Refusal('C2_API_TARGET_MISMATCH')
    return {'contract_valid':True,'runtime_execution_authorized':False,
            'real_source_admitted':False,'profiles_independently_qualified':0,
            'decision':'CONTRACT_VALID_RELEASE_DENIED',
            'claim_ceiling':CLAIM}


def load_frozen_bundle(root=SOURCE):
    root=Path(root)
    docs=[];shas=[]
    for name in ('P1_C2_PORTFOLIO_CONTRACT','P1_C2_ACCEPTANCE_PROTOCOL','P1_C2_PRODUCT_INTERFACE'):
        path=root/'release'/(name+'.json')
        if path.is_symlink() or not path.is_file():raise Refusal('C2_REQUIRED_CONTRACT_FILE_MISSING')
        try: value=json.loads(path.read_bytes())
        except (ValueError,UnicodeError):raise Refusal('C2_MALFORMED_CONTRACT_FILE') from None
        docs.append(value);shas.append(digest(value))
    return (*docs,*shas)


def candidate_disposition(qualification_claim, bundle=None):
    """No local source may manufacture a real independent qualification receipt."""
    if type(qualification_claim) is not dict or set(qualification_claim)!={'profile_id','requested_status','evidence_receipt'}:
        raise Refusal('C2_QUALIFICATION_CLAIM_SCHEMA_INVALID')
    prof=qualification_claim['profile_id']
    if prof not in {p[0] for p in _TARGETS}:
        raise Refusal('C2_UNKNOWN_TARGET_PROFILE')
    if qualification_claim['requested_status'] not in ('PRECOMMITMENT_PENDING','RELEASE_ACCEPTED'):
        raise Refusal('C2_BAD_QUALIFICATION_STATUS')
    if qualification_claim['requested_status']=='RELEASE_ACCEPTED':
        raise Refusal('C2_NO_SELF_PROMOTED_ACCEPTANCE')
    if qualification_claim['evidence_receipt'] is not None:
        raise Refusal('C2_UNREVIEWED_EVIDENCE_CANNOT_AUTOPROMOTE')
    return {'profile_id':prof,'disposition':'REMAINS_UNQUALIFIED',
            'unresolved_gates':list(GATES),'claim_ceiling':CLAIM}
