"""P1 product source admission frozen profile, not external source authentication."""
from __future__ import annotations
import copy, json, hashlib, sqlite3, subprocess, sys, os
from pathlib import Path
import pytest
from ffbbp import p1_product_admission_v1 as product
from ffbbp import d24bc_signed_journal as journal
from ffbbp import d24bd_admission as reviews
from ffbbp import d24bc_source_authority as auth
from ffbbp.p1_product_admitted_owner import P1ProductAdmittedOwner,Refusal as OwnerRefusal
from ffbbp.p1_d24bd_reviewed_owner import P1D24BDReviewedOwner
from tools.verify_p1_product_admission_independent import verify,Refusal as AuditRefusal

@pytest.fixture
def ctx():
    p=product.policy_fixture();h=product.policy_digest(p)
    rp=reviews.fixture_policy();rh=reviews.digest(rp)
    return p,h,rp,rh

def issued(f,rev=1,**opts):
    return journal.issue(f,rev,signer=auth.test_signer_only() if f=='CC' else None,**opts)

def owner(tmp_path,ctx):
    p,h,rp,rh=ctx
    return P1ProductAdmittedOwner(tmp_path/'product.sqlite',rp,p,review_sha=rh,product_sha=h)

def commit(o,r,ctx,*,fail_at=None):
    p,h,_,_=ctx
    return o.commit(r,reviews.fixture_reviews(r),admission_receipt=product.make_receipt(r,p,h),
                    expected_generation=o.verify_product()['generation'],fail_at=fail_at)

def request():
    return {'source_class':'REAL','rights_grant_reference':None,'calibration_reference':None,
        'clock_reference':None,'custodian_reference':None,'source_public_key_reference':None,
        'consent_or_legal_basis_reference':None,'source_bytes_sha256':None,
        'requested_profile_id':product.PROFILE_ID}

def test_frozen_contract_policy_is_distinct_and_synthetic(ctx):
    p,h,_,_=ctx
    assert product.validate_policy(p,h)
    assert p['real_source_admission'] is False
    assert p['independently_administered_head'] is False
    assert p['empirical_calibration'] is False

@pytest.mark.parametrize('field,wrong', [
   ('real_source_admission',True),('empirical_calibration',True),
   ('external_source_key_enrollment',True),('independently_administered_head',True),
   ('allowed_partition','CONFIRM'),('clock_dependency','INDEPENDENT_SENSOR_CLOCKS'),
   ('continuous_time_support',['0/1','3/1']),('native_state_epochs',[0,1,2]),
])
def test_self_promoted_product_policy_fails(ctx,field,wrong):
    p,h,_,_=ctx;q=copy.deepcopy(p);q[field]=wrong
    with pytest.raises(product.Refusal):product.validate_policy(q,product.policy_digest(q))
    with pytest.raises(product.Refusal):product.validate_policy(q,h)

@pytest.mark.parametrize('family',journal.FAMILIES)
def test_native_event_receipt_does_not_add_evidence_or_rights(ctx,family):
    p,h,_,_=ctx
    r=issued(family);a=product.make_receipt(r,p,h)
    assert product.validate_receipt(r,a,p,h)
    assert a['rights_verified_externally'] is False
    assert a['timestamp_calibration_measured'] is False
    assert a['factor_role'].endswith('INDEPENDENT_LIKELIHOOD')
    assert a['clock']['physical_transition_epoch_ids']==[0,1] if family=='CC' else a['clock']['physical_transition_added'] is False

@pytest.mark.parametrize('status,expected',[
 ('ACTIVE',(True,False,False)),
 ('SCHEDULED_MISSING',(False,True,False)),
 ('UNAVAILABLE',(False,False,True)),
])
def test_clock_status_and_shared_time_are_not_conflated(ctx,status,expected):
    p,h,_,_=ctx
    r=issued('CC',b_status=status)
    a=product.make_receipt(r,p,h)
    t=a['clock'];assert t['integrate_shared_T_before_normalize'] is True
    assert t['event_time_observation_not_physical_transition'] is True
    row=t['reporting'][1]
    assert (row['timestamp_factor_present'],row['missingness_reporting_factor'],row['unavailable_generates_no_measurement'])==expected
    assert product.validate_receipt(r,a,p,h)

@pytest.mark.parametrize('path,value',[
 ('rights_verified_externally',True),('timestamp_calibration_measured',True),
 ('claim','REAL_WORLD_VALIDATED'),('source_admission','REAL_QUALIFIED'),
 ('observation_law_digest','0'*64),('factor_role','SECOND_LIKELIHOOD')
])
def test_receipt_does_not_self_promote(ctx,path,value):
    p,h,_,_=ctx;r=issued('CC');a=product.make_receipt(r,p,h)
    a[path]=value
    with pytest.raises(product.Refusal):product.validate_receipt(r,a,p,h)

@pytest.mark.parametrize('status',('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'))
def test_clock_receipt_tamper_rejected(ctx,status):
    p,h,_,_=ctx;r=issued('CC',b_status=status)
    a=product.make_receipt(r,p,h)
    a['clock']['reporting'][1]['timestamp_factor_present']=not a['clock']['reporting'][1]['timestamp_factor_present']
    with pytest.raises(product.Refusal):product.validate_receipt(r,a,p,h)

@pytest.mark.parametrize('include_all', (False,True))
def test_real_source_submission_denied_even_with_paperwork(ctx,include_all):
    q=request()
    if include_all:
        for k in q:
            if k not in ('source_class','requested_profile_id'):
                q[k]='0'*64 if k=='source_bytes_sha256' else 'claim-reference'
    result=product.evaluate_real_source_request(q)
    assert result['decision']=='DENY_REAL_SOURCE_NOT_ENROLLED'
    assert result['posterior_computation_allowed'] is False
    assert result['source_rights_verified'] is False
    assert result['calibration_qualified'] is False
    assert result['external_custody_verified'] is False


def test_invalid_real_request_schema_and_source_class():
    q=request();q['already_verified']=True
    with pytest.raises(product.Refusal):product.evaluate_real_source_request(q)
    q=request();q['source_class']='SYNTHETIC'
    with pytest.raises(product.Refusal):product.evaluate_real_source_request(q)
    q=request();q['source_bytes_sha256']='bad'
    with pytest.raises(product.Refusal):product.evaluate_real_source_request(q)


def test_first_journal_commit_stores_signed_factor_and_admission(tmp_path,ctx):
    o=owner(tmp_path,ctx);r=issued('HG');out=commit(o,r,ctx)
    assert out['generation']==1 and out['reviewed']
    with sqlite3.connect(o.path) as db:
        assert db.execute('SELECT COUNT(*) FROM events').fetchone()[0]==1
        assert db.execute('SELECT COUNT(*) FROM p1_product_admission').fetchone()[0]==1
        assert db.execute('SELECT COUNT(*) FROM p1_d24bd_reviews').fetchone()[0]==1
        assert db.execute('SELECT COUNT(*) FROM p1_d24bc_binding').fetchone()[0]==1
    assert verify(o.path,ctx[2],ctx[3],ctx[0],ctx[1])['source_admission_receipts_checked']==1


def test_legacy_writer_cannot_commit_without_new_product_record(tmp_path,ctx):
    o=owner(tmp_path,ctx)
    old=P1D24BDReviewedOwner(o.path,ctx[2],expected_policy_sha256=ctx[3])
    r=issued('HG')
    with pytest.raises(sqlite3.IntegrityError):old.commit(r,reviews.fixture_reviews(r),expected_generation=0)
    assert o.verify_product()['generation']==0


@pytest.mark.parametrize('point',('AFTER_EVENT','AFTER_P1_BINDING','AFTER_DUAL_REVIEW','AFTER_PRODUCT_ADMISSION','AFTER_CHECKPOINT'))
def test_fault_before_commit_does_not_leave_partial_rows(tmp_path,ctx,point):
    o=owner(tmp_path,ctx);r=issued('HG')
    def fail(s):
        if point==s:raise RuntimeError(point)
    with pytest.raises(RuntimeError):commit(o,r,ctx,fail_at=fail)
    assert o.verify_product()['generation']==0
    with sqlite3.connect(o.path) as db:
        for table in ('events','p1_product_admission','p1_d24bd_reviews','p1_d24bc_binding'):
            assert db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0]==0
        assert db.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0]==1


def test_idempotent_receipt_is_exact_and_signed(tmp_path,ctx):
    o=owner(tmp_path,ctx);r=issued('HG');commit(o,r,ctx)
    out=o.commit(r,reviews.fixture_reviews(r),admission_receipt=product.make_receipt(r,ctx[0],ctx[1]),expected_generation=1)
    assert out['idempotent'] is True
    a=product.make_receipt(r,ctx[0],ctx[1]);a['claim']='REAL_WORLD_VALIDATED'
    with pytest.raises(product.Refusal):o.commit(r,reviews.fixture_reviews(r),admission_receipt=a,expected_generation=1)


def test_rehashed_receipt_tamper_rejected_by_read_only_reviewer(tmp_path,ctx):
    o=owner(tmp_path,ctx);commit(o,issued('HG'),ctx)
    with sqlite3.connect(o.path) as db:
        db.execute('DROP TRIGGER immutable_p1_product_admission_update')
        doc=json.loads(db.execute('SELECT receipt_json FROM p1_product_admission').fetchone()[0])
        doc['rights_verified_externally']=True
        new=json.dumps(doc,sort_keys=True,separators=(',',':'),ensure_ascii=True)
        db.execute('UPDATE p1_product_admission SET receipt_json=?,receipt_sha=? WHERE generation=1',(new,hashlib.sha256(new.encode()).hexdigest()))
    with pytest.raises((AuditRefusal,product.Refusal)):
        verify(o.path,ctx[2],ctx[3],ctx[0],ctx[1],full=False)


def test_source_model_mixing_refused(tmp_path,ctx):
    o=owner(tmp_path,ctx)
    r=issued('HG',kind='INDEPENDENT_CONTINUOUS_TIME')
    with pytest.raises((product.Refusal,OwnerRefusal)):
        o.commit(r,reviews.fixture_reviews(r),admission_receipt={},expected_generation=0)


def test_complete_two_corrections_and_reopen(tmp_path,ctx):
    o=owner(tmp_path,ctx)
    for f in journal.FAMILIES:
        commit(o,issued(f),ctx)
    commit(o,issued('CC',2,b_status='SCHEDULED_MISSING',a_time=.62),ctx)
    commit(o,issued('C',2,b_status='UNAVAILABLE'),ctx)
    new=P1ProductAdmittedOwner(o.path,ctx[2],ctx[0],review_sha=ctx[3],product_sha=ctx[1])
    v=verify(new.path,ctx[2],ctx[3],ctx[0],ctx[1])
    assert v['generations']==6
    assert v['source_admission_receipts_checked']==6
    assert v['full_joint_coordinates_recomputed']==30000
    assert v['max_abs_coordinate_difference']<3e-14
    with sqlite3.connect(new.path) as db:
        assert db.execute('SELECT COUNT(*) FROM p1_product_admission').fetchone()[0]==6


def test_os_process_death_before_commit_then_recovery(tmp_path,ctx):
    o=owner(tmp_path,ctx)
    script=Path(__file__).resolve().parents[1]/'scripts/p1_product_abort_worker.py'
    r=subprocess.run([sys.executable,str(script),str(o.path)],capture_output=True,
       env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1'},timeout=45)
    assert r.returncode==79,r.stderr.decode()[-400:]
    assert o.verify_product()['generation']==0
    with sqlite3.connect(o.path) as db:
        assert db.execute('SELECT COUNT(*) FROM p1_product_admission').fetchone()[0]==0
    commit(o,issued('HG'),ctx)
    assert o.verify_product()['generation']==1


def test_gateway_new_registered_and_old_untouched(ctx,tmp_path):
    from ffbbp import p1_product_gateway_v4 as g
    from ffbbp import p1_registered_profiles_v3 as before
    old=before.register();new=g.register()
    assert set(new)==set(old)|{product.PROFILE_ID}
    assert all(new[k]==v for k,v in old.items())
    o=g.open_owner(product.PROFILE_ID,tmp_path/'via_gateway.sqlite',create=True,
       review_policy=ctx[2],review_sha=ctx[3],product_policy=ctx[0],product_sha=ctx[1])
    assert o.verify_product()['generation']==0
    with pytest.raises(g.Refusal):g.open_owner(product.PROFILE_ID,tmp_path/'another.sqlite',
       create=True,review_policy=ctx[2],review_sha=ctx[3],product_policy=ctx[0],product_sha=ctx[1],
       coordinator_private='wrong')
    with pytest.raises(g.Refusal):g.open_owner(next(iter(old)),tmp_path/'other.sqlite',create=True,
       review_policy=ctx[2],product_policy=ctx[0])


def test_operator_cli_frozen_policy_and_real_denial(tmp_path,ctx):
    script=Path(__file__).resolve().parents[1]/'scripts/p1_product_admission_cli.py'
    env={**os.environ,'PYTHONPATH':str(script.parent.parent),'PYTHONDONTWRITEBYTECODE':'1',
         'OPENBLAS_NUM_THREADS':'1'}
    a=subprocess.run([sys.executable,str(script),'policy'],capture_output=True,text=True,env=env,timeout=30)
    assert a.returncode==0
    assert json.loads(a.stdout)['sha256']==ctx[1]
    b=subprocess.run([sys.executable,str(script),'profiles'],capture_output=True,text=True,env=env,timeout=30)
    assert b.returncode==0 and product.PROFILE_ID in json.loads(b.stdout)['profile_registry']
    request_file=tmp_path/'request.json';request_file.write_text(json.dumps(request()))
    c=subprocess.run([sys.executable,str(script),'check-real',str(request_file)],capture_output=True,text=True,env=env,timeout=30)
    assert c.returncode==2 and json.loads(c.stdout)['decision']=='DENY_REAL_SOURCE_NOT_ENROLLED'


def test_cli_refuses_duplicate_fields_or_nonfinite(tmp_path,ctx):
    script=Path(__file__).resolve().parents[1]/'scripts/p1_product_admission_cli.py'
    env={**os.environ,'PYTHONPATH':str(script.parent.parent),'PYTHONDONTWRITEBYTECODE':'1',
         'OPENBLAS_NUM_THREADS':'1'}
    request_file=tmp_path/'invalid.json';request_file.write_text('{"source_class":"REAL","source_class":"REAL"}')
    c=subprocess.run([sys.executable,str(script),'check-real',str(request_file)],capture_output=True,text=True,env=env,timeout=30)
    assert c.returncode==2 and json.loads(c.stdout)['decision']=='REFUSED'


def test_versioned_json_schemas_match_live_records(ctx):
    from jsonschema import Draft202012Validator
    root=Path(__file__).resolve().parents[1]/'schemas'
    request_schema=json.loads((root/'p1_real_source_request_v1.schema.json').read_text())
    receipt_schema=json.loads((root/'p1_synthetic_admission_receipt_v1.schema.json').read_text())
    Draft202012Validator.check_schema(request_schema)
    Draft202012Validator.check_schema(receipt_schema)
    Draft202012Validator(request_schema).validate(request())
    for f in journal.FAMILIES:
        r=issued(f)
        Draft202012Validator(receipt_schema).validate(product.make_receipt(r,ctx[0],ctx[1]))
    bad=product.make_receipt(issued('CC'),ctx[0],ctx[1]);bad['rights_verified_externally']=True
    assert not Draft202012Validator(receipt_schema).is_valid(bad)
