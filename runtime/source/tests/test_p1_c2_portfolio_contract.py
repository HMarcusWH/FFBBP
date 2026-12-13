"""P1-C2 contract boundary tests.  These tests do NOT qualify real models or data."""
import copy, json, hashlib
from pathlib import Path
import pytest
from ffbbp import p1_c2_contracts as c2, p1_c2_migrations as migrations

ROOT=Path(__file__).resolve().parents[1]


def load(name):return json.loads((ROOT/'release'/name).read_text())

@pytest.fixture(scope='module')
def bundle():
    port=load('P1_C2_PORTFOLIO_CONTRACT.json')
    accept=load('P1_C2_ACCEPTANCE_PROTOCOL.json')
    api=load('P1_C2_PRODUCT_INTERFACE.json')
    mig=load('P1_C2_MIGRATION_REGISTRY.json')
    return port,accept,api,mig


def test_exact_bundle_and_no_authority(bundle):
    a,b,c,d=bundle
    r=c2.verify_bundle(a,b,c,*[c2.digest(x) for x in (a,b,c)])
    assert r['decision']=='CONTRACT_VALID_RELEASE_DENIED'
    assert r['runtime_execution_authorized'] is False
    assert r['real_source_admitted'] is False
    assert d==migrations.build_registry()


def test_c1_register_untouched_and_five_profiles(bundle):
    p=bundle[0];cards=c2.read_c1()['registered_profiles']
    assert len(cards)==5
    assert p['parent_c1_registered_profile_sha256']=={x['profile_id']:x['registered_card_sha256'] for x in cards}
    assert c2.digest(c2.read_c1())==c2.C1_SHA


def test_exact_complete_original_scope(bundle):
    p=bundle[0]
    assert p['all_original_tasks']==[f'B{i:03d}' for i in range(1,69)]
    assert p['supplemental_tasks']==[f'F{i:03d}' for i in range(1,7)]
    assert p['architecture_gates']==[f'E{i}' for i in range(10)]
    assert p['mathematical_obligations']==[f'M{i:02d}' for i in range(1,15)]
    assert all(x['status']=='UNRESOLVED' for x in p['unresolved_authority_and_acceptance_decisions'])


def test_target_portfolio_is_not_runtime_registration(bundle):
    p=bundle[0]
    assert len(p['target_profiles'])==11
    assert {q['family'] for q in p['target_profiles']}=={'H','G','C','O','JOINT_HGCO'}
    assert all(q['current_qualifying_evidence'] is None and not q['runtime_registered'] for q in p['target_profiles'])
    assert all(q['inclusion'] in ('REQUIRED','OPTIONAL_RETAINED') for q in p['target_profiles'])
    assert all(q['full_programme_requirement'] for q in p['target_profiles'])
    assert {'C_OVERDISPERSED','C_LOG_GAUSSIAN_COX','O_NONLINEAR_NON_GAUSSIAN'} <= {q['profile_id'] for q in p['target_profiles']}


def test_no_fabricated_numerics_or_authority(bundle):
    p,b,api,_=bundle
    assert all(not a['independently_qualified'] and not a['release_accepted'] for a in b['profile_acceptance'])
    assert all(q['error_tolerance'] is None and q['independent_reviewer'] is None and q['host_resource_envelope'] is None
               for a in b['profile_acceptance'] for q in a['quantitative_acceptance'])
    assert all(x['status']=='NOT_IMPLEMENTED' for x in api['routes'])
    assert p['real_source_permissions']==0
    assert api['any_valid_contract_grants_source_or_inference_rights'] is False


def test_schema_documents_validate(bundle):
    jsonschema=pytest.importorskip('jsonschema')
    filenames=('p1_c2_portfolio_v1','p1_c2_acceptance_v1','p1_c2_api_v1','p1_c2_migration_v1')
    for name,doc in zip(filenames,bundle):
        schema=load_schema(name)
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.Draft202012Validator(schema).validate(doc)


def load_schema(name):return json.loads((ROOT/'schemas'/(name+'.schema.json')).read_text())

@pytest.mark.parametrize('i',range(11))
def test_target_acceptance_coordinate_pair(bundle,i):
    a,b,_,_=bundle
    p=a['target_profiles'][i];ref=b['profile_acceptance'][i]
    assert p['profile_id']==ref['profile_id']
    assert [z['quantity_id'] for z in ref['quantitative_acceptance']]==p['quantities']
    assert ref['mandatory_acceptance_gates']==a['global_gates']
    assert len(set(ref['negative_tests']))==len(ref['negative_tests'])

@pytest.mark.parametrize('field,value',[
 ('real_source_permissions',1),('capability_admission','PRODUCTION'),
 ('claim_ceiling','FULL_RELEASE'),('all_original_tasks',[]),
 ('no_cross_model_evidence_multiplication',False),
 ('contract_status','FULLY_ACCEPTED'),
 ('parent_c1_capability_sha256','0'*64),
 ('original_requirements_may_not_be_waived_by_scope_label',False),
])
def test_portfolio_mutations_refused(bundle,field,value):
    a,b,c,_=bundle
    mutant=copy.deepcopy(a);mutant[field]=value
    with pytest.raises(c2.Refusal):c2.verify_bundle(mutant,b,c,*[c2.digest(x) for x in (mutant,b,c)])

@pytest.mark.parametrize('field,value',[
 ('generative_law','NEW_UNREVIEWED_LAW'),('reference_measure','UNKNOWN'),
 ('runtime_registered',True),('inclusion','OUT_OF_SCOPE'),
 ('current_qualifying_evidence','FAKE_PASS'),('claim_policy','AUTOPROMOTE'),
])
def test_target_mutations_refused(bundle,field,value):
    a,b,c,_=bundle
    mutant=copy.deepcopy(a);mutant['target_profiles'][0][field]=value
    with pytest.raises(c2.Refusal):c2.verify_bundle(mutant,b,c,*[c2.digest(x) for x in (mutant,b,c)])

@pytest.mark.parametrize('field,value',[
 ('independently_qualified',True),('release_accepted',True),
 ('evidence_record_sha256','a'*64),
])
def test_acceptance_self_promotion_refused(bundle,field,value):
    a,b,c,_=bundle
    mutant=copy.deepcopy(b);mutant['profile_acceptance'][0][field]=value
    with pytest.raises(c2.Refusal):c2.verify_bundle(a,mutant,c,*[c2.digest(x) for x in (a,mutant,c)])


def test_threshold_ad_hoc_retrofit_refused(bundle):
    a,b,c,_=bundle;mutant=copy.deepcopy(b)
    mutant['profile_acceptance'][0]['quantitative_acceptance'][0]['error_tolerance']=0.001
    with pytest.raises(c2.Refusal):c2.verify_bundle(a,mutant,c,*[c2.digest(x) for x in (a,mutant,c)])


def test_no_direct_model_migration(bundle):
    registry=bundle[3];cases=registry['reference_only_migration_plans']
    assert len(cases)==5
    for item in cases:
        ret=migrations.propose_reference_port(item['from_profile_id'],item['to_target_profile_id'],item['from_registered_card_sha256'],registry)
        assert ret['executable_migration'] is False
        assert ret['permitted_to_claim_full_portfolio'] is False
    with pytest.raises(c2.Refusal):migrations.propose_reference_port(cases[0]['from_profile_id'],'C_POISSON_MARKED_EXPOSURE',cases[0]['from_registered_card_sha256'])
    with pytest.raises(c2.Refusal):migrations.propose_reference_port(cases[0]['from_profile_id'],'JOINT_HGCO_NORMALIZED','0'*64)


def test_migration_registry_mutation_refused(bundle):
    registry=copy.deepcopy(bundle[3]);registry['reference_only_migration_plans'][0]['direct_run_authorized']=True
    with pytest.raises(c2.Refusal):migrations.propose_reference_port(
      registry['reference_only_migration_plans'][0]['from_profile_id'],'JOINT_HGCO_NORMALIZED',
      registry['reference_only_migration_plans'][0]['from_registered_card_sha256'],registry)

@pytest.fixture(scope='module')
def examples():return load('P1_C2_SYNTHETIC_OPPORTUNITY_EXAMPLES.json')['valid_examples']

@pytest.mark.parametrize('i',range(7))
def test_status_semantics_and_no_likelihood_authority(examples,i):
    e=examples[i];r=migrations.validate_opportunity(e)
    assert r['status']==e['status']
    assert r['admission_allowed'] is False
    assert r['primitive_factor_authorized'] is False
    assert r['epoch_state_transitions_added_by_observation']==0
    assert r['possible_status_dependent_reporting_term']==(e['status']=='SCHEDULED_MISSING')


def test_opportunity_schema_examples(examples):
    j=pytest.importorskip('jsonschema');s=load_schema('p1_c2_opportunity_v1')
    for e in examples:j.Draft202012Validator(s).validate(e)

@pytest.mark.parametrize('field,value',[
 ('source_class','REAL'),('partition','ORACLE_ONLY'),('is_oracle_truth',True),
 ('evidence_role','DERIVED_MULTIPLIABLE_FACTOR'),('model_profile_id','UNKNOWN_MODEL'),
 ('registered_card_sha256','0'*64),('epoch_id',True),('epoch_id',-1),
 ('exposure','-1/1'),('exposure','NaN'),('exposure_unit',None),
 ('physical_time_reference',None),('source_id','../secrets'),
])
def test_mutated_marked_opportunity_refused(examples,field,value):
    record=copy.deepcopy(examples[0]);record[field]=value
    with pytest.raises(c2.Refusal):migrations.validate_opportunity(record)

@pytest.mark.parametrize('status,change,value',[
 ('ACTIVE_MARKED','marked_observation_sha256',None),
 ('ACTIVE_EMPTY','marked_observation_sha256','c'*64),
 ('ACTIVE_CENSORED','censoring_code',None),
 ('SCHEDULED_MISSING','reported_timestamp','2026-10-29'),
 ('SCHEDULED_MISSING','reporting_law_id','NO_MEASUREMENT'),
 ('UNAVAILABLE','reported_timestamp','2026-10-29'),
 ('UNAVAILABLE','reporting_law_id','ACTIVE_REPORTING'),
 ('NOT_SELECTED','selection_policy_id','NO_SELECTION'),
 ('UNKNOWN_AVAILABILITY','marked_observation_sha256','c'*64),
])
def test_forbidden_state_conflation(examples,status,change,value):
    record=copy.deepcopy(next(x for x in examples if x['status']==status));record[change]=value
    with pytest.raises(c2.Refusal):migrations.validate_opportunity(record)

@pytest.mark.parametrize('key',sorted(migrations.KEYS))
def test_missing_required_opportunity_fields(examples,key):
    record=copy.deepcopy(examples[0]);del record[key]
    with pytest.raises(c2.Refusal):migrations.validate_opportunity(record)


def test_extra_opportunity_field_refused(examples):
    record=copy.deepcopy(examples[0]);record['secret_truth']=7
    with pytest.raises(c2.Refusal):migrations.validate_opportunity(record)

@pytest.mark.parametrize('requested,receipt',[
 ('RELEASE_ACCEPTED',None),('RELEASE_ACCEPTED','signed_by_me'),
 ('PRECOMMITMENT_PENDING','fake'),
])
def test_no_automatic_scientific_qualification(requested,receipt):
    with pytest.raises(c2.Refusal):c2.candidate_disposition({
      'profile_id':'JOINT_HGCO_NORMALIZED','requested_status':requested,'evidence_receipt':receipt})


def test_pending_scientific_qualification_only():
    result=c2.candidate_disposition({'profile_id':'JOINT_HGCO_NORMALIZED',
                                     'requested_status':'PRECOMMITMENT_PENDING','evidence_receipt':None})
    assert result['disposition']=='REMAINS_UNQUALIFIED'

@pytest.mark.parametrize('value',[None,{},[],42,'../../path'])
def test_qualification_shape_rejected(value):
    with pytest.raises(c2.Refusal):c2.candidate_disposition(value)


def test_parent_locks_are_real_sha256(bundle):
    p=bundle[0]
    for rel,hashv in p['parent_c1_source_anchors_sha256'].items():
        assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==hashv


def test_rebuilt_fixture_has_no_source_permissions(bundle):
    assert bundle[0]['real_source_permissions']==0
    assert bundle[2]['default_result']=='DENY_UNIMPLEMENTED_OR_UNQUALIFIED'
    assert bundle[3]['real_source_migration_authorized'] is False
