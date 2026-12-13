"""P1-C3 bounded synthetic service, refusal and crash fencing checks."""
from __future__ import annotations
import copy,hashlib,os,sqlite3,time
import pytest
from ffbbp import p1_c3_service as svc
from ffbbp.p1_c3_store import Refusal,sha

@pytest.fixture(scope='module')
def service(tmp_path_factory):
    root=tmp_path_factory.mktemp('c3svc');root.chmod(0o700)
    return svc.SyntheticService(root)

@pytest.fixture(scope='module')
def job(service):
    q=service.make_request('service-positive','positive-create')
    return service.submit(q)


def test_parent_source_pinned(service):
    assert len(service.card_sha)==64
    assert len(service.portfolio_sha)==64
    assert service.profiles()['target_profiles_runnable']==0
    assert service.profiles()['real_source_permissions']==0


def test_status_queued(service,job):
    s=service.status(job['job_id']);assert s['generation']==0
    assert s['state']=='QUEUED' and s['expected_next_step']=='HG_INIT'
    assert s['claim_ceiling']==svc.CLAIM


def test_create_idempotent(service,job):
    req=service.make_request('service-positive','positive-create',deadline_ns=service.store.get(job['job_id'])['deadline_ns'])
    j=service.submit(req);assert j['job_id']==job['job_id'] and j['new'] is False


def test_create_mismatched_reuse_refused(service,job):
    q=service.make_request('service-positive','positive-create');q['requested_quantities']=[]
    with pytest.raises(Refusal):service.submit(q)


@pytest.mark.parametrize('key,value',[
    ('profile_id','D24BC_SHARED_CONTINUOUS_GAUSSIAN_TIME_HGCO_V1'),
    ('model_digest','0'*64),('source_class','REAL'),('source_class','ORACLE'),
    ('partition','CONFIRM'),('partition','EVALUATOR'),('fixture_id','custom-data'),
    ('claim_scope','RELEASE_ACCEPTED'),('claim_scope','ACTOR_IDENTITY'),
    ('requested_quantities',['hard_actor_identity']),
    ('requested_quantities',['full_soft_posterior','factor_provenance']),
    ('schema','FFBBP_FAKE_SCHEMA'),
])
def test_create_refusal(service,key,value):
    req=service.make_request();req[key]=value
    with pytest.raises(Refusal):service.submit(req)


@pytest.mark.parametrize('budget',[
    {'max_native_events':100,'deadline_ns':0},
    {'max_native_events':7,'deadline_ns':0},
    {'max_native_events':7.0,'deadline_ns':0},
    {'max_native_events':7,'deadline_ns':-1},
    {'max_native_events':True,'deadline_ns':0},
    {'max_native_events':7,'deadline_ns':10**25},
    {'max_native_events':7},
])
def test_invalid_budget(service,budget):
    req=service.make_request();req['budget']=budget
    with pytest.raises(Refusal):service.submit(req)


def test_unknown_field_refused(service):
    q=service.make_request();q['new_source_bytes']='payload'
    with pytest.raises(Refusal):service.submit(q)


def test_cancel_queued_and_no_work(service):
    r=service.submit(service.make_request('cancel-new','cancel-create'))
    j=r['job_id'];q={'schema':svc.STEP_SCHEMA,'job_id':j,'request_id':'cancel-01',
                    'idempotency_key':'cancel-idem','expected_generation':0}
    x=service.cancel(j,q);assert x['state']=='CANCELLED'
    assert service.cancel(j,q)==x
    with pytest.raises(Refusal):service.step(j,service.mutation_request(j,'HG_INIT',0,'post-cancel','pc1'),'HG_INIT')
    assert service.status(j)['generation']==0


def test_cancel_replay_different_body_refused(service):
    r=service.submit(service.make_request('cancel-two','cancel-two-create'));j=r['job_id']
    q={'schema':svc.STEP_SCHEMA,'job_id':j,'request_id':'cancel-2',
       'idempotency_key':'cancel-two-key','expected_generation':0}
    service.cancel(j,q)
    q['request_id']='different-cancel'
    with pytest.raises(Refusal,match='IDEMPOTENCY'):service.cancel(j,q)


def test_stale_and_sequence_fail_close(service,job):
    j=job['job_id']
    with pytest.raises(Refusal,match='STEP_SEQUENCE'):service.step(j,
        service.mutation_request(j,'C_INIT',0,'wrong-step','wrong-step'),'C_INIT')
    with pytest.raises(Refusal,match='STALE'):service.step(j,
        service.mutation_request(j,'HG_INIT',1,'wrong-gen','wrong-gen'),'HG_INIT')


def test_native_first_commit_idempotent_and_durable_restart(service,job):
    j=job['job_id'];q=service.mutation_request(j,'HG_INIT',0,'go-1','idempotent-1')
    x=service.step(j,q,'HG_INIT');assert x['generation']==1
    assert service.step(j,q,'HG_INIT')==x
    s2=svc.SyntheticService(service.store.root)
    assert s2.status(j)['generation']==1
    assert s2.replay(j)['status']=='INTERNAL_REPLAY_VERIFIED'
    assert s2.claims(j)['status']=='SOFT_ONLY_ABSTAIN'


def test_create_posterior_requires_four_sources(service,job):
    with pytest.raises(Refusal,match='COMPLETE_SOURCE'):service.posterior(job['job_id'])


def test_mutation_wrong_shape_and_profile_refused(service,job):
    j=job['job_id'];q=service.mutation_request(j,'C_INIT',1,'bad','bad')
    q['raw_observation']={'truth':'label'}
    with pytest.raises(Refusal):service.step(j,q,'C_INIT')
    q.pop('raw_observation');q['job_id']='job-'+'0'*32
    with pytest.raises(Refusal):service.step(j,q,'C_INIT')


def test_recovery_before_native_commit(service):
    j=service.submit(service.make_request('recovery-one','recovery-one-create'))['job_id']
    q=service.mutation_request(j,'HG_INIT',0,'recovery-req','recovery-idem')
    assert service.store.reserve(j,step='HG_INIT',request_key=q['idempotency_key'],
           input_sha=sha(q),expected_generation=0) is None
    with pytest.raises(Refusal,match='PENDING'):service.step(j,q,'HG_INIT')
    assert service.recover(j)['status']=='NO_NATIVE_COMMIT_RETRY_REQUIRED'
    assert service.step(j,q,'HG_INIT')['generation']==1


def test_recovery_after_native_commit_without_job_settlement(service):
    j=service.submit(service.make_request('recover-after','recover-after-create'))['job_id']
    q=service.mutation_request(j,'HG_INIT',0,'recover-after-req','recover-after-idem')
    service.store.reserve(j,step='HG_INIT',request_key=q['idempotency_key'],
                          input_sha=sha(q),expected_generation=0)
    item=service.issue('HG_INIT');rp,rh,p,ph=service.policies
    receipt=svc.product.make_receipt(item,p,ph)
    owner=service.native_owner(j)
    owner.commit(item,svc.review.fixture_reviews(item),admission_receipt=receipt,
                 expected_generation=0)
    assert service.status(j)['generation']==0
    r=service.recover(j);assert r['generation']==1 and r['step']=='HG_INIT'
    assert service.step(j,q,'HG_INIT')==r
    assert service.replay(j)['generation']==1


def test_idempotency_cannot_cross_jobs(service,job):
    j=service.submit(service.make_request('cross-job','cross-create'))['job_id']
    with pytest.raises(Refusal,match='IDEMPOTENCY'):
        service.step(j,service.mutation_request(j,'HG_INIT',0,'x','idempotent-1'),'HG_INIT')


def test_forbidden_source_revision_actions_early(service,job):
    j=job['job_id']
    for name in ('CORRECT_CC','WITHDRAW_C','RETURN_C'):
        with pytest.raises(Refusal):service.step(j,
            service.mutation_request(j,name,1,'early-'+name,'early-key-'+name),name)


def test_response_never_grants_real_and_no_hard_claim(service,job):
    r=service.claims(job['job_id'])
    assert 'ACTOR_IDENTIFICATION' in r['denied']
    assert 'REAL_SOURCE_INFERENCE' in r['denied']
    assert service.evidence(job['job_id'])['audit_head_externally_anchored'] is False
