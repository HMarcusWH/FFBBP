"""P1-C1 additive contract/refusal and public synthetic journey tests."""
from __future__ import annotations
import copy
import json
import sqlite3
from pathlib import Path
import pytest
from ffbbp import p1_c1_contracts as c
from ffbbp import p1_c1_operator as o
from ffbbp import p1_product_admission_v1 as existing
from tools.verify_p1_c1_journey import verify, Refusal as AuditRefusal


@pytest.fixture(scope='module')
def frozen_matrix():
    return c.build_matrix()


def test_registry_source_anchors_and_freeze(frozen_matrix):
    assert len(frozen_matrix['registered_profiles'])==5
    assert frozen_matrix['admitted_real_sources']==0
    assert frozen_matrix['full_68_tasks_accepted'] is False
    assert c.verify_frozen_matrix(frozen_matrix,c.digest(frozen_matrix))
    stored=json.loads((c.SOURCE_ROOT/'release/P1_C1_CAPABILITY_MATRIX.json').read_text())
    assert stored==frozen_matrix
    assert c.source_anchors()==stored['pinned_parent_source_anchors_sha256']
    assert len(set(x['registered_card_sha256'] for x in stored['registered_profiles']))==5
    assert c.PROFILE in {x['profile_id'] for x in stored['registered_profiles']}


def test_api_is_specification_not_service():
    d=c.api_specification()
    assert d['status']=='DESIGNED_NOT_IMPLEMENTED_AS_NETWORK_SERVICE'
    assert all(x['status'].startswith('NOT_IMPLEMENTED') for x in d['planned_routes'])
    assert d['no_inference_from_an_api_specification'] is True


@pytest.mark.parametrize('field,value',[
    ('admitted_real_sources',1),('claim_ceiling','QUALIFIED_REAL_WORLD'),
    ('full_68_tasks_accepted',True),('architecture_gates_accepted',True),
    ('mathematical_obligations_accepted',True),('no_cross_profile_evidence_product',False),
    ('partition_truth_isolation_required',False),('primitive_source_factor_can_be_consumed_once',False),
    ('multiple_sources_with_shared_nuisance_require_joint_law',False),
    ('registered_profiles',[]),('allowed_public_fixture_operations',['SUBMIT_RAW_TELEMETRY']),
])
def test_matrix_tamper_cannot_self_rehash(frozen_matrix,field,value):
    d=copy.deepcopy(frozen_matrix);d[field]=value
    with pytest.raises(c.Refusal):c.verify_frozen_matrix(d,c.digest(d))


def test_anchor_swapping_refused(frozen_matrix):
    d=copy.deepcopy(frozen_matrix)
    next(iter(d['pinned_parent_source_anchors_sha256'].keys()))
    k=next(iter(d['pinned_parent_source_anchors_sha256']))
    d['pinned_parent_source_anchors_sha256'][k]='0'*64
    with pytest.raises(c.Refusal):c.verify_frozen_matrix(d,c.digest(d))


@pytest.mark.parametrize('operation',c.OPERATIONS)
def test_valid_synthetic_request_is_only_shape_check(frozen_matrix,operation):
    req=c.make_request(operation,0)
    out=c.validate_request(req,frozen_matrix,c.digest(frozen_matrix))
    assert out['execution_authorized'] is False
    assert out['real_source_admitted'] is False


@pytest.mark.parametrize('field,value',[
    ('schema','UNKNOWN'),('request_id','bad request'),('request_id',''),
    ('request_id','x'*129),('operation','CANCEL'),('operation','NO_REFIT_EXTERNAL'),
    ('operation','SUBMIT_RAW_SENSOR'),('profile_id','N29_TWO_EPOCH'),
    ('profile_id','D24BC_SHARED_CONTINUOUS_GAUSSIAN_TIME_HGCO_V1'),
    ('source_class','REAL'),('source_class','DERIVED'),('source_class','ORACLE'),
    ('partition','CONFIRM'),('partition','ORACLE_ONLY'),('partition','EXTERNAL'),
    ('evidence_role','DERIVED_INDEPENDENT_LIKELIHOOD'),
    ('evidence_role','EVALUATOR_TRUTH'),('expected_generation',True),
    ('expected_generation',-1),('expected_generation',1.5),
    ('model_card_sha256','0'*64),('requested_claim','COLLAPSE_ALLOWED'),
    ('requested_claim','REAL_WORLD_VALIDATED'),('fixture_mode',False),
    ('fixture_mode','yes'),
])
def test_illegal_request_refuses(frozen_matrix,field,value):
    req=c.make_request('RUN_PUBLIC_SYNTHETIC_FIXTURE',0)
    req[field]=value
    with pytest.raises(c.Refusal):c.validate_request(req,frozen_matrix,c.digest(frozen_matrix))


def test_unknown_request_fields_refused(frozen_matrix):
    req=c.make_request('RUN_PUBLIC_SYNTHETIC_FIXTURE',0)
    req['real_world_permissions_granted']=True
    with pytest.raises(c.Refusal):c.validate_request(req,frozen_matrix,c.digest(frozen_matrix))
    del req['real_world_permissions_granted']
    del req['requested_claim']
    with pytest.raises(c.Refusal):c.validate_request(req,frozen_matrix,c.digest(frozen_matrix))


def test_missing_matrix_or_bad_expected_digest_refused(frozen_matrix):
    req=c.make_request('RUN_PUBLIC_SYNTHETIC_FIXTURE',0)
    with pytest.raises(c.Refusal):c.validate_request(req,frozen_matrix,'0'*64)
    with pytest.raises(c.Refusal):c.validate_request(req,frozen_matrix,'bad')


def test_real_source_denied_by_original_gate_even_with_claimed_rights():
    req={'source_class':'REAL','rights_grant_reference':'test-only',
       'calibration_reference':'test-only','clock_reference':'test-only',
       'custodian_reference':'test-only','source_public_key_reference':'test-only',
       'consent_or_legal_basis_reference':'test-only',
       'source_bytes_sha256':'0'*64,'requested_profile_id':existing.PROFILE_ID}
    assert existing.evaluate_real_source_request(req)['posterior_computation_allowed'] is False


def test_fixture_opt_in_and_output_exclusive(tmp_path):
    with pytest.raises(o.Refusal):o.run_public_test_fixture(tmp_path/'no',explicit_public_fixture=False)
    p=tmp_path/'exists';p.mkdir()
    with pytest.raises(o.Refusal):o.run_public_test_fixture(p,explicit_public_fixture=True)
    p=tmp_path/'symlink';p.symlink_to(tmp_path/'exists',target_is_directory=True)
    with pytest.raises(o.Refusal):o.run_public_test_fixture(p,explicit_public_fixture=True)


def test_untrusted_posterior_path_refused(tmp_path):
    with pytest.raises(o.Refusal):o.inspect(tmp_path/'missing.sqlite')
    x=tmp_path/'fake.sqlite';x.write_bytes(b'not real')
    link=tmp_path/'link.sqlite';link.symlink_to(x)
    with pytest.raises(o.Refusal):o.inspect(link)


@pytest.fixture(scope='module')
def executed_campaign(tmp_path_factory):
    d=tmp_path_factory.mktemp('p1c1')/'campaign'
    report=o.run_public_test_fixture(d,explicit_public_fixture=True)
    return d,report


def test_full_synthetic_journey_with_independent_reconstruction(executed_campaign):
    d,r=executed_campaign
    assert r['generation']==6
    assert r['source_factor_count_current']==6
    assert r['source_family_count_current']==4
    assert r['current_active_source_revisions']=={'HG':1,'C':2,'O':1,'CC':2}
    assert r['real_sources_admitted']==0
    assert r['before_revision_sha256']!=r['current_revision_sha256']
    out=verify(d,full=True)
    assert out['status']=='PASS_SCOPED_SYNTHETIC_JOURNEY'
    assert out['generations']==6
    assert out['full_joint_coordinates_recomputed']==30000
    assert out['max_abs_coordinate_difference']<3e-14
    assert out['real_source_authority']=='DENIED'
    inspect=o.inspect(d/'P1_C1_SYNTHETIC_SOURCE_JOURNAL.sqlite',full=True)
    assert inspect['generation']==6
    assert inspect['full_joint_coordinates']==10000
    assert inspect['source_factor_count']==6
    assert 'posterior' not in inspect


def test_read_only_campaign_files_have_private_permissions(executed_campaign):
    d,_=executed_campaign
    for filename in ('BEFORE_CORRECTION_SOFT_POSTERIOR.json','AFTER_CORRECTION_SOFT_POSTERIOR.json',
                     'OPERATOR_JOURNEY_RECEIPT.json'):
        assert ((d/filename).stat().st_mode&0o077)==0


def test_independent_rejects_mutated_summary_without_modifying_real_receipt(executed_campaign,tmp_path):
    d,r=executed_campaign
    # A separate copied evidence set, never rewrite original sealed campaign.
    target=tmp_path/'copy';target.mkdir()
    for f in d.iterdir():
        if f.is_file() and not f.name.endswith(('-wal','-shm')):
            (target/f.name).write_bytes(f.read_bytes())
    path=target/'OPERATOR_JOURNEY_RECEIPT.json'
    doc=json.loads(path.read_text());doc['real_sources_admitted']=1
    path.write_text(json.dumps(doc))
    with pytest.raises(AuditRefusal):verify(target,full=False)


def test_independent_rejects_modified_full_posterior(executed_campaign,tmp_path):
    d,_=executed_campaign
    target=tmp_path/'copy2';target.mkdir()
    for f in d.iterdir():
        if f.is_file() and not f.name.endswith(('-wal','-shm')):
            (target/f.name).write_bytes(f.read_bytes())
    file=target/'AFTER_CORRECTION_SOFT_POSTERIOR.json'
    obj=json.loads(file.read_text())
    obj['posterior']['coordinates'][0]['probability_binary64_hex']='0x1.0p-10'
    file.write_text(json.dumps(obj))
    with pytest.raises(AuditRefusal):verify(target,full=False)


def test_independent_rejects_journal_byte_tamper(executed_campaign,tmp_path):
    d,_=executed_campaign
    target=tmp_path/'copy3';target.mkdir()
    for f in d.iterdir():
        if f.is_file() and not f.name.endswith(('-wal','-shm')):
            (target/f.name).write_bytes(f.read_bytes())
    file=target/'P1_C1_SYNTHETIC_SOURCE_JOURNAL.sqlite'
    with file.open('ab') as h:h.write(b'X')
    with pytest.raises(AuditRefusal):verify(target,full=False)
