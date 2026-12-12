import copy,math
import pytest
from fractions import Fraction
from itertools import product
from ffbbp import d24bb_registered_clock as cl
from ffbbp import d24ba_native_joint as ba
from tools.verify_d24bb_independent import review as independent,Refusal as ReviewRefusal,normalize_checks

@pytest.fixture
def native():return {f:ba.native_case(f,'ACTIVE') for f in ba.FAMILIES}

@pytest.mark.parametrize('kind',cl.MODEL_KIND)
def test_model_cards_and_joint_conditional_pins(kind):
    assert cl.validate_card(kind,cl.CARDS[kind])
    assert cl.CARD_SHA[kind]==cl.sha(cl.CARDS[kind])
    assert sum(cl.CLOCK_WEIGHTS)==1
    a=copy.deepcopy(cl.CARDS[kind]);a['clock_prior']=[[1,2],[1,2]]
    with pytest.raises(cl.Refusal):cl.validate_card(kind,a)

@pytest.mark.parametrize('mode',('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'))
@pytest.mark.parametrize('kind',cl.MODEL_KIND)
def test_both_registered_clock_laws_independent_reference(native,mode,kind):
    new=cl.make_clock_source(mode)
    own,p=cl.calculate(native,new,kind,return_joint=True)
    cross=independent(native,new,kind,own)
    assert math.isclose(own['evidence_density'],cross['evidence_density'],rel_tol=1e-10)
    assert own['decision']==cl.CLAIM
    assert own['state_path_support']==10000 and len(p)==10000
    assert math.isclose(math.fsum(p.values()),1,abs_tol=1e-12)
    assert math.isclose(math.fsum(own['clock_posterior'].values()),1,abs_tol=1e-12)
    assert own['clock_uncertainty_integrated_over_discrete_registered_epochs'] is True
    assert own['clock_model_calibrated_with_real_timestamp_data'] is False
    assert own['scientific_claim_promotion_allowed'] is False

@pytest.mark.parametrize('mode',('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'))
def test_new_source_is_not_one_locked_C0_row(mode):
    a=cl.make_clock_source(mode,reading=.44,count=2,exposure_a=1.56,exposure_b=.44,source_revision=2)
    row=cl.validate_source(a)
    assert row['A']['marks']==[.44,.44]
    assert row['A']['count']==2
    assert a['source_revision']==2

@pytest.mark.parametrize('kind',cl.MODEL_KIND)
def test_clock_source_changed_data_changes_posterior(native,kind):
    a=cl.make_clock_source('ACTIVE',reading=.11,count=1)
    b=cl.make_clock_source('ACTIVE',reading=1.01,count=2)
    r1=cl.calculate(native,a,kind)[0]
    r2=cl.calculate(native,b,kind)[0]
    assert r1['evidence_density']!=r2['evidence_density']
    independent(native,b,kind,r2)

def test_clock_alias_honors_shared_vs_independent_dependency(native):
    src=cl.make_clock_source('ACTIVE',exposure_b=2.1,count_b=2,reading_b=.30)
    op=cl.validate_source(src)
    # A shared latent clock cannot be replaced with a product of separately
    # marginalized clock factors when the sensor response depends on epoch.
    for s0 in ba.hg.STATES:
      for s1 in (ba.hg.STATES[0],ba.hg.STATES[-1]):
        shared=math.fsum(cl.clock_terms_fast(s0,s1,op,'SHARED_CLOCK').values())
        independent_mass=math.fsum(cl.clock_terms_fast(s0,s1,op,'INDEPENDENT_CLOCK').values())
        if not math.isclose(shared,independent_mass,abs_tol=1e-12,rel_tol=1e-6):return
    raise AssertionError('clock alternatives indistinguishable in every tested mixed state')

def test_unavailable_sensor_cannot_artificially_discriminate_clocks(native):
    src=cl.make_clock_source('UNAVAILABLE')
    for s0 in ba.hg.STATES:
      for s1 in (ba.hg.STATES[0],ba.hg.STATES[-1]):
        op=cl.validate_source(src)
        x=math.fsum(cl.clock_terms_fast(s0,s1,op,'SHARED_CLOCK').values())
        y=math.fsum(cl.clock_terms_fast(s0,s1,op,'INDEPENDENT_CLOCK').values())
        assert math.isclose(x,y,abs_tol=1e-14,rel_tol=1e-13)
    a,b=(cl.calculate(native,src,k)[0] for k in cl.MODEL_KIND)
    assert math.isclose(a['evidence_density'],b['evidence_density'],rel_tol=1e-13)
    assert math.isclose(a['posterior_marginals']['F1_HIGH'],b['posterior_marginals']['F1_HIGH'],rel_tol=1e-13)

def test_typed_status_semantics_are_distinct(native):
    a=cl.calculate(native,cl.make_clock_source('ACTIVE'))[0]['evidence_density']
    m=cl.calculate(native,cl.make_clock_source('SCHEDULED_MISSING'))[0]['evidence_density']
    u=cl.calculate(native,cl.make_clock_source('UNAVAILABLE'))[0]['evidence_density']
    assert a!=m!=u and a!=u

def test_synthetic_count_reporting_law_normalization():
    assert normalize_checks()
    for lam in (1e-3,0.14,1.0,7.0):
      p0=math.exp(-lam)
      assert math.isclose(.8*p0+.9*(1-p0)+.2*p0+.1*(1-p0),1,abs_tol=1e-14)

@pytest.mark.parametrize('key,val',[
 ('schema','FORGED'),('source_class','REAL_AUTHORITATIVE'),('recorded_time',.6),
 ('possible_true_epochs',[1,2]),('clock_prior',[[1,2],[1,2]]),
 ('base_measure','UNTRUSTED_MEASURE'),('source_revision',0)
])
def test_clock_source_refusal_on_forged_metadata(key,val):
    item=cl.make_clock_source();item[key]=val
    item['source_sha256']=cl.sha({k:v for k,v in item.items() if k!='source_sha256'})
    with pytest.raises(cl.Refusal):cl.validate_source(item)

@pytest.mark.parametrize('key,val',[
 ('status','UNAVAILABLE'),('exposure',0),('exposure',float('nan')),
 ('exposure',float('inf')),('count',-1),('count',9),('count',True),
 ('marks',[0.4,0.5]),('raw_origin_id','raw-A1'),('raw_origin_id','synthetic-D24BB-clock-B'),
])
def test_malformed_active_opportunity_rejected(key,val):
    item=cl.make_clock_source();item['opportunities'][0][key]=val
    # keep source digest consistent to test substantive admission, not just hashes
    with pytest.raises((cl.Refusal,ValueError,OverflowError,TypeError)):
        item['source_sha256']=cl.sha({k:v for k,v in item.items() if k!='source_sha256'})
        cl.validate_source(item)

def test_unavailable_is_not_observed_zero_or_scheduled_missing():
    x=cl.make_clock_source('UNAVAILABLE');x['opportunities'][1]['count']=0
    x['source_sha256']=cl.sha({k:v for k,v in x.items() if k!='source_sha256'})
    with pytest.raises(cl.Refusal):cl.validate_source(x)
    x=cl.make_clock_source('SCHEDULED_MISSING');x['opportunities'][1]['count']=0
    x['source_sha256']=cl.sha({k:v for k,v in x.items() if k!='source_sha256'})
    with pytest.raises(cl.Refusal):cl.validate_source(x)

def test_forged_producer_claim_and_evidence_rejected(native):
    item=cl.make_clock_source();r=cl.calculate(native,item)[0]
    for key,val in [('scientific_claim_promotion_allowed',True),('clock_model_calibrated_with_real_timestamp_data',True),
                    ('worker_sandbox_or_signed_source_qualified',True),('model_kind','OTHER'),
                    ('extra_raw_clock_source_sha256','deadbeef'),('evidence_density',r['evidence_density']*2)]:
        altered=copy.deepcopy(r);altered[key]=val
        with pytest.raises(ReviewRefusal):independent(native,item,'SHARED_CLOCK',altered)

def test_runtime_refuses_source_clock_without_support(native):
    a=cl.make_clock_source();a['possible_true_epochs']=[-1,2]
    a['source_sha256']=cl.sha({k:v for k,v in a.items() if k!='source_sha256'})
    with pytest.raises(cl.Refusal):cl.calculate(native,a)

@pytest.mark.parametrize('kind',cl.MODEL_KIND)
def test_source_refuses_non_synthetic_root_even_if_rehashed(native,kind):
    item=cl.make_clock_source()
    item['opportunities'][0]['raw_origin_id']='real-person-123'
    item['source_sha256']=cl.sha({k:v for k,v in item.items() if k!='source_sha256'})
    with pytest.raises(cl.Refusal):cl.calculate(native,item,kind)
