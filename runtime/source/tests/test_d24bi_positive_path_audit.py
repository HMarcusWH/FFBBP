"""D24BI scoped source instruction/pointwise density tests. No global-TV promotion."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import json,hashlib,math,shutil
import pytest
from ffbbp.d24bi_positive_path_audit import (
    I,Refusal,CASES,SOURCE_PATHS,certified_positive_path,run,positive_epoch,signed_exp)
from ffbbp.d24bh_zero_birth_factor_audit import exp_positive,exp_neg
from tools.verify_d24bi_independent import (
    review,review_one,source_profile,R,Reject,exp_r,neg_exp,pi_r)

ROOT=Path(__file__).resolve().parents[1]
WITNESS_DIR=ROOT/'evidence/d24bi_positive_path'
CHOICES=list(product((0,1),repeat=4))

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('choice',CHOICES)
def test_positive_path_rigorous_and_native_diagnostic(case,choice):
    x=certified_positive_path(ROOT,case,*choice)
    assert x['claim']=='PRIVATE_SOFT_ONLY_POINTWISE_SOURCE_EXACT_REAL_ONLY'
    assert x['measure']=='COUNTING_DISCRETE_TIMES_LEBESGUE_dW1_dW2_POINTWISE_DENSITY'
    assert x['fixed_physical_path']['late_birth']==1
    lo,hi=map(F,x['total_path_pointwise_density'])
    assert 0<lo<=hi
    assert hi-lo<F(1,10**25)
    assert abs(float((lo+hi)/2)-x['nonrigorous_original_binary64_diagnostic'])<1e-11
    assert x['full_history_probability_certificate'] is False
    assert x['full_original_source_instruction_DAG_proved'] is False
    assert x['original_binary64_execution_rounding_certified'] is False
    assert x['source_W_free_count_TV_updated'] is False
    assert x['original_B001_B068_tasks_new_full_acceptances']==0

@pytest.mark.parametrize('case',CASES)
def test_producer_and_reviewer_against_frozen_witness(case):
    produced=run(ROOT,case)
    old=json.loads((WITNESS_DIR/(case+'.D24BI_CERT.json')).read_text())
    assert produced==old
    report=review(ROOT,WITNESS_DIR,case)
    assert report==json.loads((WITNESS_DIR/(case+'.INDEPENDENT_REVIEW.json')).read_text())
    assert report['independent_paths_reviewed']==16
    assert report['count_TV_error_certificate_improved'] is False

@pytest.mark.parametrize('case',CASES)
def test_two_original_native_janossy_algorithms_agree_for_newborn(case):
    from ffbbp.b017_build3_source_bounds import admitted_case
    from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
    proto=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    _,model,prof,ep=admitted_case(proto,case)
    for field,site,ext in product((0,1),repeat=3):
        world=((field,1,((0,site,(.25,.25)),),((0,),)),((0,ext),))
        a=selected_epoch_likelihood(model,world,ep[1],prof,'A')
        b=selected_epoch_likelihood(model,world,ep[1],prof,'B')
        assert math.isclose(a,b,rel_tol=1e-14,abs_tol=1e-15)

@pytest.mark.parametrize('t',[F(0),F(1,10),F(1,2),F(1),F(2),F(4)])
def test_alternating_exponent_included_in_taylor(t):
    # Distinct rigorous mathematical exponential constructions (not libm proof).
    a,b=exp_neg(t,160).rational()
    c,d=neg_exp(t).bounds_q()
    assert 0<a<=c<=d<=b
    if t:
        p,q=exp_positive(t,160).rational()
        r,s=exp_r(t).bounds_q()
        assert p<=r<=s<=q

@pytest.mark.parametrize('bits',[160,192])
def test_positive_denominator_failclosed(bits):
    x=I.scalar(1,bits)
    with pytest.raises(Refusal):x.div(I.scalar(0,bits))
    with pytest.raises(Reject):R.point(1).divide(R.point(0))

@pytest.mark.parametrize('case',CASES)
def test_target_vs_clutter_origin_semantics(case):
    from ffbbp.b017_build3_source_bounds import admitted_case
    proto=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    _,model,pr,ep=admitted_case(proto,case)
    from ffbbp.d24bh_zero_birth_factor_audit import pi_machin
    resp=sum((F.from_float(v)*F(1,4) for v in model.group.base.field_values[1]),F(0))
    _,contrib=positive_epoch(model,pr,ep[1],1,0,0,resp,pi_machin(160))
    if case.startswith('C08'):
        rows=[m for row in contrib for m in row['origin_terms'] if m]
        assert len(rows)==3
        assert all(F(z['clutter'][0])>0 and F(z['target'][0])>0 for z in rows)
    else:assert all(not any(row['origin_terms']) for row in contrib)

@pytest.mark.parametrize('case',CASES)
def test_gibbs_two_birth_competitor_kept(case):
    from ffbbp.b017_build3_source_bounds import admitted_case
    proto=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    _,model,_,_=admitted_case(proto,case)
    x=certified_positive_path(ROOT,case,0,1,0,0)
    d0,d1=map(F,x['source_gibbs_normalizer'])
    assert d0>F(1)+F.from_float(model.group.base.birth_rate)
    assert d0<=d1
    b0,b1=map(F,x['beta_birth_density_at_point'])
    assert b0<=F(9,8)*F(105,128)<=b1

@pytest.mark.parametrize('choice',[(-1,0,0,0),(0,2,0,0),(0,0,0,3),(True,0,0,0)])
def test_illegal_path_parameter_refused(choice):
    with pytest.raises(Refusal):certified_positive_path(ROOT,CASES[0],*choice)

@pytest.mark.parametrize('case',CASES)
def test_certificate_forged_claim_refused(tmp_path,case):
    data=json.loads((WITNESS_DIR/(case+'.D24BI_CERT.json')).read_text())
    data['paths'][0]['original_binary64_execution_rounding_certified']=True
    doc=tmp_path/(case+'.D24BI_CERT.json');doc.write_text(json.dumps(data))
    with pytest.raises(Reject):review(ROOT,tmp_path,case)

@pytest.mark.parametrize('case',CASES)
def test_certificate_changed_source_hash_refused(tmp_path,case):
    data=json.loads((WITNESS_DIR/(case+'.D24BI_CERT.json')).read_text())
    data['paths'][0]['source_file_sha256']['ffbbp/variable_group.py']='0'*64
    (tmp_path/(case+'.D24BI_CERT.json')).write_text(json.dumps(data))
    with pytest.raises(Reject):review(ROOT,tmp_path,case)

@pytest.mark.parametrize('case',CASES)
def test_changed_pointwise_density_refused(tmp_path,case):
    data=json.loads((WITNESS_DIR/(case+'.D24BI_CERT.json')).read_text())
    data['paths'][0]['total_path_pointwise_density']=['0','0']
    (tmp_path/(case+'.D24BI_CERT.json')).write_text(json.dumps(data))
    with pytest.raises(Reject):review(ROOT,tmp_path,case)

@pytest.mark.parametrize('case',CASES)
def test_duplicate_path_refused(tmp_path,case):
    data=json.loads((WITNESS_DIR/(case+'.D24BI_CERT.json')).read_text())
    data['paths'][1]=dict(data['paths'][0])
    (tmp_path/(case+'.D24BI_CERT.json')).write_text(json.dumps(data))
    with pytest.raises(Reject):review(ROOT,tmp_path,case)

def test_protocol_mutation_refused(tmp_path):
    proto=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    tgt=tmp_path/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    tgt.parent.mkdir(parents=True);tgt.write_bytes(proto.read_bytes()+b' ')
    with pytest.raises(Refusal):certified_positive_path(tmp_path,CASES[0],0,0,0,0)

def test_original_source_mutation_refused(tmp_path):
    proto=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    tgt=tmp_path/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    tgt.parent.mkdir(parents=True);tgt.write_bytes(proto.read_bytes())
    for rel in SOURCE_PATHS:
        (tmp_path/rel).parent.mkdir(parents=True,exist_ok=True)
        (tmp_path/rel).write_bytes((ROOT/rel).read_bytes())
    target=tmp_path/'ffbbp/variable_group.py'
    target.write_bytes(target.read_bytes()+b'\n# unauthorized mutation\n')
    with pytest.raises(Refusal):certified_positive_path(tmp_path,CASES[0],0,0,0,0)
