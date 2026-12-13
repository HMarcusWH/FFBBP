"""D24BD source-scope admission negative and positive contracts."""
from __future__ import annotations
import copy
import pytest
from ffbbp import d24bd_admission as a,d24bc_signed_journal as bc,d24bc_source_authority as source

@pytest.fixture
def p():return a.fixture_policy()
@pytest.fixture
def sha(p):return a.digest(p)
@pytest.fixture
def rev():return bc.issue('CC',1,signer=source.test_signer_only())


def test_fixture_policy_is_pinned_and_not_real(p,sha):
    assert a.validate_policy(p,expected_sha256=sha)
    assert a.trust_registry(p,expected_sha256=sha)==source.test_trust_registry()
    assert p['real_world_admission'] is False
    assert p['calibration_authority']=='SYNTHETIC_MODEL_DECLARATION_ONLY'

@pytest.mark.parametrize('key,value',[
 ('real_world_admission',True),('claim','PRODUCTION_QUALIFIED'),
 ('admission_class','EXTERNAL_REAL'),('source_key_id','REAL_SOURCE_KEY'),
 ('calibration_authority','EMPIRICALLY_PROVED'),('authorization_scope','APPROVED_SURVEILLANCE')])
def test_policy_cannot_promote_source_claim(p,key,value):
    p[key]=value
    with pytest.raises(a.Refusal):a.validate_policy(p,expected_sha256=a.digest(p))

@pytest.mark.parametrize('mutation',[
 lambda p:p.update(extra='bad'),
 lambda p:p['reviewers'].pop(a.TEST_CLOCK_ID),
 lambda p:p['reviewers'][a.TEST_RIGHTS_ID].update(role=a.ROLE_CLOCK),
 lambda p:p['reviewers'][a.TEST_CLOCK_ID].update(public_key=p['source_public_key']),
 lambda p:p['permitted_base_measures'].update(C='WRONG'),
 lambda p:p.update(source_public_key='00'*32),
 lambda p:p.update(permitted_families=['HG','C','O']),
])
def test_policy_rejects_malformed_roots(p,mutation):
    mutation(p)
    with pytest.raises(a.Refusal):a.validate_policy(p,expected_sha256=a.digest(p))

def test_wrong_externally_pinned_digest_refused(p,sha):
    with pytest.raises(a.Refusal):a.validate_policy(p,expected_sha256='0'*64)

def test_fixture_dual_attestation_binds_source_and_clock(rev,p,sha):
    report=a.admit(rev,a.fixture_reviews(rev),p,expected_policy_sha256=sha)
    assert report['real_rights_verified'] is False
    assert report['real_clock_calibrated'] is False
    assert report['admission']=='SYNTHETIC_SIGNED_AND_DUAL_ROLE_REVIEWED'

@pytest.mark.parametrize('type_of_fault',[
 'remove_rights','remove_clock','change_rights','change_clock','swap_roles',
 'change_signature','fake_signer','change_revision','change_source_after_signing',
 'append_forged_permission','attach_unexpected_field'])
def test_reviews_fail_closed_on_attestation_mismatch(rev,p,sha,type_of_fault):
    reviews=copy.deepcopy(a.fixture_reviews(rev))
    if type_of_fault=='remove_rights':reviews['rights']=None
    elif type_of_fault=='remove_clock':reviews['clock']=None
    elif type_of_fault=='change_rights':reviews['rights']['payload']['rights_class']='AUTHORIZED_REAL'
    elif type_of_fault=='change_clock':reviews['clock']['payload']['empirically_calibrated']=True
    elif type_of_fault=='swap_roles':reviews['clock'],reviews['rights']=reviews['rights'],reviews['clock']
    elif type_of_fault=='change_signature':reviews['clock']['signature_hex']='00'*64
    elif type_of_fault=='fake_signer':
        reviews['rights']=a.signed_review(a.rights_statement(rev),key_id=a.TEST_RIGHTS_ID,
                                           signer=source.test_signer_only())
    elif type_of_fault=='change_revision':
        rev=bc.issue('CC',2,signer=source.test_signer_only())
    elif type_of_fault=='change_source_after_signing':
        rev=bc.issue('CC',1,signer=source.test_signer_only(),a_time=.73)
    elif type_of_fault=='append_forged_permission':reviews['rights']['payload']['allowed_actor_id']='unknown'
    else:reviews['rights']['unexpected_permission']=True
    with pytest.raises((a.Refusal,ValueError,TypeError)):
        a.admit(rev,reviews,p,expected_policy_sha256=sha)

@pytest.mark.parametrize('family',('HG','C','O'))
def test_native_source_must_have_only_rights_scope_review(family,p,sha):
    r=bc.issue(family,1); reviews=a.fixture_reviews(r)
    assert a.admit(r,reviews,p,expected_policy_sha256=sha)['real_rights_verified'] is False
    reviews['clock']=a.signed_review(a.clock_statement(bc.issue('CC',1,signer=source.test_signer_only())),
                                    key_id=a.TEST_CLOCK_ID,signer=a.fixture_key(a.ROLE_CLOCK))
    with pytest.raises(a.Refusal):a.admit(r,reviews,p,expected_policy_sha256=sha)


def test_source_role_not_qualifiable_from_self_declared_metadata(rev,p,sha):
    bad=copy.deepcopy(rev.case)
    bad['unsigned_source']['real_world_source_admitted']=True
    r=bc.Revision(rev.family,1,None,bad,rev.kind,rev.model_digest,rev.source_role,rev.event_epoch)
    with pytest.raises(a.Refusal):a.admit(r,a.fixture_reviews(rev),p,expected_policy_sha256=sha)

@pytest.mark.parametrize('name',('change_time','change_measure','change_rights','change_root'))
def test_forged_source_revisions_refuse_after_signature(rev,p,sha,name):
    bad=copy.deepcopy(rev.case)
    unsigned=bad['unsigned_source']
    if name=='change_time':unsigned['opportunities'][0]['timestamp']=1.3
    elif name=='change_measure':unsigned['base_measure']='WRONG'
    elif name=='change_rights':unsigned['rights_claim']='REAL_AUTHORIZED'
    else:unsigned['opportunities'][0]['raw_origin_id']='secret'
    r=bc.Revision(rev.family,rev.revision,rev.supersedes,bad,rev.kind,rev.model_digest,rev.source_role,rev.event_epoch)
    with pytest.raises(a.Refusal):a.admit(r,a.fixture_reviews(rev),p,expected_policy_sha256=sha)


def test_wrong_calibration_provenance_cannot_be_promoted(rev,p,sha):
    reviews=a.fixture_reviews(rev)
    bad=copy.deepcopy(reviews)
    bad['clock']['payload']['clock_basis']='ACTUALLY_MEASURED_SENSOR'
    with pytest.raises(a.Refusal):a.admit(rev,bad,p,expected_policy_sha256=sha)
