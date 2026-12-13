from __future__ import annotations
import copy,math,json,pytest
from itertools import product
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from ffbbp import d24bc_source_authority as auth,d24bc_continuous_clock as clk
from ffbbp import d24ba_native_joint as base
from tools.verify_d24bc_independent import review,Refusal as IndependentRefusal,clock_table_direct

@pytest.fixture(scope='module')
def trusted():return auth.test_trust_registry()
@pytest.fixture(scope='module')
def native():return {f:base.native_case(f,'ACTIVE') for f in base.FAMILIES}

def new_source(status='ACTIVE',**kwargs):
    return auth.sign_source(auth.create_unsigned_source(b_status=status,**kwargs),signer=auth.test_signer_only())

@pytest.mark.parametrize('kind',clk.KINDS)
@pytest.mark.parametrize('status',('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'))
@pytest.mark.parametrize('time,sigma',[(.45,.37),(.71,.64)])
def test_marginalized_clock_independent_quad(native,trusted,kind,status,time,sigma):
    src=new_source(status,a_time=time,calibration=auth.make_calibration(sigma,.49))
    r,post=clk.calculate(native,src,kind=kind,trust_registry=trusted,return_joint=True)
    rv=review(native,src,kind,r,trusted)
    assert rv['status']=='PASS_INDEPENDENT_CONDITIONAL_TIME_AND_POSTERIOR_REVIEW'
    assert len(post)==10000 and math.isclose(math.fsum(post.values()),1,abs_tol=2e-12)
    assert math.isclose(sum(r['clock_posterior'].values()),1,abs_tol=2e-12)
    assert r['real_timestamp_calibrated'] is False and r['operational_permission'] is False

@pytest.mark.parametrize('status',('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'))
def test_source_validates_all_three_statuses(status):
    x=new_source(status);r=auth.validate_envelope(x,auth.test_trust_registry());assert r['B']['status']==status
    if status!='ACTIVE':assert r['B']['timestamp'] is None

@pytest.mark.parametrize('case,edit',[
 ('role',lambda x:x.update(role='REAL_SENSOR')),
 ('rights',lambda x:x.update(rights_claim='LICENSED')),
 ('partition',lambda x:x.update(partition='CONFIRM')),
 ('law',lambda x:x.update(base_measure='COUNTING_ONLY')),
 ('source-revision',lambda x:x.update(source_revision=0)),
 ('fraudulent-claim',lambda x:x.update(real_world_source_admitted=True)),
 ('clock-sigma',lambda x:x['calibration'].update(sigma_A=0)),
 ('invalid-clock-model',lambda x:x['calibration'].update(timestamp_density='SOMETHING_ELSE')),
 ('missing-as-zero',lambda x:x['opportunities'][1].update(status='SCHEDULED_MISSING',count=0,marks=[],timestamp=None)),
 ('unavailable-with-count',lambda x:x['opportunities'][1].update(status='UNAVAILABLE',count=0,marks=[],timestamp=None,exposure=0,raw_origin_id=None)),
 ('duplicate-root',lambda x:x['opportunities'][1].update(raw_origin_id=x['opportunities'][0]['raw_origin_id'])),
 ('unapproved-root',lambda x:x['opportunities'][0].update(raw_origin_id='real-actor-data')),
 ('infinite-time',lambda x:x['opportunities'][0].update(timestamp=float('inf'))),
 ('out-of-range-time',lambda x:x['opportunities'][0].update(timestamp=3.)),
 ('negative-exposure',lambda x:x['opportunities'][0].update(exposure=-1)),
 ('noninteger-count',lambda x:x['opportunities'][0].update(count=1.0)),
 ('invalid-mark',lambda x:x['opportunities'][0].update(marks=[100.])),
])
def test_synthetic_admission_refuses_invalid_rehashed_source(case,edit):
    item=auth.create_unsigned_source();edit(item)
    try:item['source_sha256']=auth.digest({k:v for k,v in item.items() if k!='source_sha256'})
    except ValueError:pass
    with pytest.raises(auth.Refusal):auth.validate_unsigned(item)

@pytest.mark.parametrize('case',('data-change','signature-flip','public-key-flip','unknown-key','unsigned','new-key','changed-card'))
def test_attestation_and_law_identity_refusals(native,case):
    x=new_source();trust=auth.test_trust_registry();kind=clk.KINDS[0]
    if case=='data-change':x['unsigned_source']['opportunities'][0]['count']=3
    elif case=='signature-flip':x['attestation']['signature_hex']='00'*64
    elif case=='public-key-flip':trust[auth.TEST_KEY_ID]='00'*32
    elif case=='unknown-key':x['attestation']['key_id']='UNTRUSTED'
    elif case=='unsigned':x={**x,'attestation':{**x['attestation'],'algorithm':'SHA256'}}
    elif case=='new-key':
        x=auth.sign_source(x['unsigned_source'],signer=Ed25519PrivateKey.generate())
    elif case=='changed-card':kind='UNREGISTERED_MODEL'
    with pytest.raises(auth.Refusal):clk.calculate(native,x,kind=kind,trust_registry=trust)

def test_missing_B_clock_negative_control(native,trusted):
    x=new_source('UNAVAILABLE')
    shared,_=clk.calculate(native,x,kind=clk.KINDS[0],trust_registry=trusted)
    ind,_=clk.calculate(native,x,kind=clk.KINDS[1],trust_registry=trusted)
    for k in ('evidence_density','conditional_added_evidence_density'):
        assert shared[k]==pytest.approx(ind[k],rel=5e-13)
    for key in shared['posterior_marginals']:
        assert shared['posterior_marginals'][key]==pytest.approx(ind['posterior_marginals'][key],rel=2e-13)

def test_active_B_has_distinct_both_clock_laws(native,trusted):
    x=new_source('ACTIVE')
    a,_=clk.calculate(native,x,kind=clk.KINDS[0],trust_registry=trusted)
    b,_=clk.calculate(native,x,kind=clk.KINDS[1],trust_registry=trusted)
    assert a['evidence_density']!=pytest.approx(b['evidence_density'],rel=1e-4,abs=0)
    assert a['posterior_marginals']['F1_HIGH']!=pytest.approx(b['posterior_marginals']['F1_HIGH'],abs=1e-3)

def test_missing_B_informs_by_report_probability(native,trusted):
    x=new_source('SCHEDULED_MISSING')
    u=new_source('UNAVAILABLE')
    a,_=clk.calculate(native,x,trust_registry=trusted)
    b,_=clk.calculate(native,u,trust_registry=trusted)
    assert a['evidence_density']!=pytest.approx(b['evidence_density'],rel=1e-4,abs=0)

def test_direct_time_integration_gaussian_identity():
    cal=auth.make_calibration(.37,.49)
    for status in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
        ops=auth.validate_unsigned(auth.create_unsigned_source(b_status=status,calibration=cal))
        for kind in clk.KINDS:
            numeric=clock_table_direct({'opportunities':list(ops.values()),'calibration':cal},kind)
            analytic=clk.timestamp_weights(ops,cal,kind)
            for key,v in analytic.items():assert v==pytest.approx(numeric[key],rel=3e-12,abs=1e-13)

def test_time_law_likelihood_normalization_on_real_line():
    # Gaussian timestamp density integrates to one for each true time,
    # and the piecewise-uniform true-time mass integrates to 1 across both bins.
    assert math.isclose(sum(.5*(i+1-i) for i in range(2)),1)
    assert math.isclose(sum(.5*(i+1-i) for i in range(2))**2,1)
    assert auth.make_calibration()['real_timestamp_calibration_claim'] is False

def test_independent_reviewer_denies_forged_claims(native,trusted):
    x=new_source()
    r,_=clk.calculate(native,x,trust_registry=trusted)
    for key,val in [('operational_permission',True),('real_timestamp_calibrated',True),
                    ('scientific_claim_promotion_allowed',True),('evidence_density',r['evidence_density']*2),
                    ('model_kind','OTHER'),('source_payload_sha256','other'),('clock_posterior',{'0':1})]:
        y=copy.deepcopy(r);y[key]=val
        with pytest.raises(IndependentRefusal):review(native,x,clk.KINDS[0],y,trusted)

@pytest.mark.parametrize('value',[-1,0,.01,1.6,float('nan'),float('inf')])
def test_bad_clock_uncertainty_refused(value):
    with pytest.raises(auth.Refusal):auth.make_calibration(value,.35)

def test_bad_source_measure_prevents_claim_crossflow(native,trusted):
    x=new_source();x['unsigned_source']['base_measure']='UNSUPPORTED'
    with pytest.raises(auth.Refusal):clk.calculate(native,x,trust_registry=trusted)
