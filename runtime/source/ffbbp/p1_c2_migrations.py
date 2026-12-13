"""Versioned P1-C2 opportunity semantics and non-executable historical migration plans.

A schema-valid record cannot be promoted to a measurement or an admitted source.
In particular there is no implicit N29/D24BB/D24BC/D24BD law conversion.
"""
from __future__ import annotations
from fractions import Fraction
import re
from . import p1_c2_contracts as c2

SCHEMA='FFBBP_P1_C2_OPPORTUNITY_CONTRACT_V1'
MIGRATION_SCHEMA='FFBBP_P1_C2_MIGRATION_PLANS_V1'
HEX=re.compile(r'[0-9a-f]{64}\Z')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}\Z')
STATUSES=set(c2.OPPORTUNITY_STATES)
KEYS={
 'schema','source_id','source_revision_id','source_class','partition',
 'model_profile_id','registered_card_sha256','opportunity_id','epoch_id',
 'physical_time_reference','arrival_time_reference','clock_law_id',
 'status','selection_policy_id','reporting_law_id','exposure','exposure_unit',
 'marked_observation_sha256','reported_timestamp','censoring_code',
 'is_oracle_truth','evidence_role'
}


def _id(v):
    return type(v) is str and NAME.fullmatch(v) is not None


def _hash(v):
    return type(v) is str and HEX.fullmatch(v) is not None


def _exposure(value):
    if value is None:return None
    if type(value) is not str or re.fullmatch(r'(0|[1-9][0-9]*)(?:/[1-9][0-9]*)?',value) is None:
        raise c2.Refusal('C2_EXPOSURE_REQUIRES_EXACT_NONNEGATIVE_RATIONAL')
    return Fraction(value)


def build_registry():
    source=c2.read_c1()
    return {'schema':MIGRATION_SCHEMA,'status':'PLANNED_PORTS_NOT_EXECUTABLE',
      'source_matrix_sha256':c2.C1_SHA,
      'destination_portfolio_sha256':c2.digest(c2.build_portfolio()),
      'no_direct_cross_profile_posterior_conversion':True,
      'reference_only_migration_plans':[
         {'from_profile_id':p['profile_id'],
          'from_registered_card_sha256':p['registered_card_sha256'],
          'to_target_profile_id':'JOINT_HGCO_NORMALIZED',
          'relationship':'SCOPED_SYNTHETIC_REFERENCE_NOT_FULL_TARGET',
          'clock_and_measure':'SOURCE_LAW_PRESERVED_NO_IMPLICIT_CONVERSION',
          'status':'NOT_IMPLEMENTED_NOT_QUALIFIED',
          'required_validation':['EXACT_SOURCE_MODEL_MEASURE_IDENTITY','INDEPENDENT_TINY_WORLD_PARITY',
                                 'PHYSICAL_TIME_AND_MISSINGNESS_MAPPING','NUMERICAL_SCOPE_AND_REFUSAL'],
          'direct_run_authorized':False}
         for p in source['registered_profiles']],
      'adapter_state':'STRUCTURAL_OPPORTUNITY_EXAMPLE_ONLY',
      'real_source_migration_authorized':False,
    }


def validate_opportunity(record, *, c1_matrix=None):
    """Validate shape/semantics only; does not issue likelihood-factor or admission authority."""
    if type(record) is not dict or set(record)!=KEYS:
        raise c2.Refusal('C2_OPPORTUNITY_SCHEMA_OR_FIELDS')
    if record['schema']!=SCHEMA:raise c2.Refusal('C2_OPPORTUNITY_SCHEMA_OR_FIELDS')
    for key in ('source_id','source_revision_id','opportunity_id','clock_law_id',
                'selection_policy_id','reporting_law_id'):
        if not _id(record[key]):raise c2.Refusal('C2_INVALID_OPPORTUNITY_ID')
    for key in ('physical_time_reference','arrival_time_reference'):
        if record[key] is not None and not _id(record[key]):
            raise c2.Refusal('C2_INVALID_EVENT_OR_ARRIVAL_TIME_REFERENCE')
    if type(record['epoch_id']) is not int or record['epoch_id']<0:
        raise c2.Refusal('C2_INVALID_PHYSICAL_EPOCH')
    if record['source_class']!='SYNTHETIC' or record['partition']!='RESEARCH' or record['is_oracle_truth'] is not False:
        raise c2.Refusal('C2_REAL_SOURCE_OR_TRUTH_NOT_AUTHORIZED')
    if record['evidence_role']!='SOURCE_EVENT_NOT_DERIVED_LIKELIHOOD':
        raise c2.Refusal('C2_DEPENDENT_FACTOR_ROLE_NOT_AUTHORIZED')
    if record['status'] not in STATUSES:
        raise c2.Refusal('C2_UNKNOWN_OPPORTUNITY_STATE')
    if c1_matrix is None:c1_matrix=c2.read_c1()
    c2.c1.verify_frozen_matrix(c1_matrix,c2.C1_SHA)
    cards={p['profile_id']:p for p in c1_matrix['registered_profiles']}
    profile=record['model_profile_id']
    if profile not in cards or cards[profile]['registered_card_sha256']!=record['registered_card_sha256']:
        raise c2.Refusal('C2_MODEL_CARD_OR_PROFILE_NOT_REGISTERED')
    if record['physical_time_reference'] is None:
        raise c2.Refusal('C2_DECLARED_PHYSICAL_TIME_REFERENCE_REQUIRED')
    exposed=_exposure(record['exposure'])
    if exposed is not None and not _id(record['exposure_unit']):
        raise c2.Refusal('C2_EXPOSURE_UNIT_REQUIRED')
    if exposed is None and record['exposure_unit'] is not None:
        raise c2.Refusal('C2_EXPOSURE_VALUE_REQUIRED_WITH_UNIT')
    sha=record['marked_observation_sha256']
    if sha is not None and not _hash(sha):raise c2.Refusal('C2_BAD_OBSERVATION_DIGEST')
    if record['reported_timestamp'] is not None and not _id(record['reported_timestamp']):
        raise c2.Refusal('C2_BAD_REPORTED_TIME_REFERENCE')
    if record['censoring_code'] is not None and not _id(record['censoring_code']):
        raise c2.Refusal('C2_BAD_CENSORING_CODE')
    s=record['status']
    if s=='ACTIVE_MARKED':
        if sha is None or record['censoring_code'] is not None:
            raise c2.Refusal('C2_MARKED_STATUS_MUST_BIND_MARK')
    elif s=='ACTIVE_CENSORED':
        if record['censoring_code'] is None or sha is not None:
            raise c2.Refusal('C2_CENSORED_NOT_MARKED')
    elif s=='ACTIVE_EMPTY':
        if sha is not None or record['censoring_code'] is not None:
            raise c2.Refusal('C2_EMPTY_CANNOT_INCLUDE_MARK')
    else:
        if sha is not None or record['reported_timestamp'] is not None or record['censoring_code'] is not None:
            raise c2.Refusal('C2_NO_MEASURED_VALUE_FOR_NONOBSERVATION')
        if s=='SCHEDULED_MISSING' and record['reporting_law_id']=='NO_MEASUREMENT':
            raise c2.Refusal('C2_SCHEDULED_MISSING_REQUIRES_REPORTING_LAW')
        if s=='UNAVAILABLE' and record['reporting_law_id']!='NO_MEASUREMENT':
            raise c2.Refusal('C2_UNAVAILABLE_CANNOT_CREATE_MEASUREMENT_FACTOR')
        if s=='NOT_SELECTED' and record['selection_policy_id']=='NO_SELECTION':
            raise c2.Refusal('C2_NOT_SELECTED_REQUIRES_SELECTION_POLICY')
    return {
      'schema':SCHEMA+'_SHAPE_REVIEW_ONLY',
      'opportunity_sha256':c2.digest(record),'status':s,
      'admission_allowed':False,'source_externally_authenticated':False,
      'primitive_factor_authorized':False,
      'possible_status_dependent_reporting_term':s=='SCHEDULED_MISSING',
      'no_observation_likelihood_from_unavailable':s=='UNAVAILABLE',
      'epoch_state_transitions_added_by_observation':0,
      'clock_likelihood_requires_separate_reference':True,
      'claim_ceiling':c2.CLAIM,
    }


def propose_reference_port(from_profile_id,to_target_profile_id,card_sha,registry=None):
    if registry is None: registry=build_registry()
    if type(registry) is not dict or registry!=build_registry():
        raise c2.Refusal('C2_MIGRATION_REGISTRY_UNPINNED')
    for link in registry['reference_only_migration_plans']:
        if link['from_profile_id']==from_profile_id and link['to_target_profile_id']==to_target_profile_id:
            if card_sha!=link['from_registered_card_sha256']:
                raise c2.Refusal('C2_CROSS_MODEL_SOURCE_SUBSTITUTION')
            return {'status':'REQUIRES_NEW_REFERENCE_AND_INDEPENDENT_APPROVAL',
                    'source_profile':from_profile_id,'target_profile':to_target_profile_id,
                    'source_model_preserved':True,'executable_migration':False,
                    'permitted_to_claim_full_portfolio':False}
    raise c2.Refusal('C2_NO_AUTOMATIC_MODEL_MIGRATION')
