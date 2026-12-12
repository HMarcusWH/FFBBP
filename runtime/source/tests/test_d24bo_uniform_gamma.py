"""D24BO scoped tests. Exact real certification not global native libm QA."""
import copy,json,math
from pathlib import Path
from fractions import Fraction as F
import mpmath as mp
import pytest
from ffbbp.d24bo_uniform_beta_gamma import (
    CASES,TV,CLAIM,POWER,execute_case,as_decimal_interval,dec_read,
    beta_log_cell,log_gamma,_positive_ln,Refusal,_normalizer)
from tools.verify_d24bo_independent import review as independent, Refusal as IndependentRefusal

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidence/d24bo_uniform_gamma'

def cert(case):return json.loads((EVID/(case+'.D24BO_CERT.json')).read_bytes())

@pytest.mark.parametrize('case',CASES)
def test_source_pinned_real_case(case):
    row=cert(case)
    assert row['case']==case and row['claim']==CLAIM
    assert row['source_conditional_Wfree_count_TV_unchanged']==TV[case]
    assert row['real_source_or_operational_authority'] is False
    assert row['whole_original_history_integrated_rounding_proved'] is False

@pytest.mark.parametrize('case',CASES)
def test_independent_full_review(case):
    result=independent(ROOT,EVID/(case+'.D24BO_CERT.json'))
    assert result['cell_intervals_independently_contained']==64
    assert result['native_gamma_anchor_shapes_reviewed']==35
    assert result['uniform_source_native_libm_accuracy_certified'] is False

@pytest.mark.parametrize('case',CASES)
def test_regenerate_without_new_sources(case):
    row=execute_case(ROOT,case)
    assert row==cert(case)

@pytest.mark.parametrize('case',CASES)
def test_cells_cover_exact_stated_geometry(case):
    cells=cert(case)['cells'];assert len(cells)==64
    keys={(c['axis'],tuple(c['parent']),tuple(c['child'])) for c in cells}
    assert len(keys)==64
    for a in range(2):
        assert len([x for x in cells if x['axis']==a])==32

@pytest.mark.parametrize('case',CASES)
def test_native_lgamma_zero_ulp_guard(case):
    c=cert(case)
    assert c['native_lgamma_zero_outputs_absolute_only']==1
    zeros=[r for r in c['native_lgamma_anchor_samples'] if not r['ulp_eligible']]
    assert len(zeros)==1 and zeros[0]['shape']=='2'
    assert 'local_ulps_upper_1e9' not in zeros[0]
    assert int(c['native_lgamma_max_nonzero_sample_ulps_upper_1e9'])>8*10**9

@pytest.mark.parametrize('axis',range(2))
@pytest.mark.parametrize('cell',range(16))
def test_log_density_point_diagnostic(axis,cell):
    row=cert(CASES[0])['cells'][axis*32+cell*2]
    alpha,beta=((F(2),F(2)),(F(5,2),F(2)))[axis];k=(9,8)[axis]
    lo,hi=map(F,row['parent']);u=(lo+hi)/2
    left,right=map(F,row['child']);x=(left+right)/2
    a=alpha+k*u;b=beta+k*(1-u)
    v=(float(a)-1)*math.log(float(x))+(float(b)-1)*math.log1p(-float(x))-(math.lgamma(float(a))+math.lgamma(float(b))-math.lgamma(float(a+b)))
    low,high=dec_read(row['log_density_interval_1e16'])
    # Binary64 is sampled as a diagnostic, not a proof or required always-in-bound theorem.
    assert float(low)<v<float(high)

@pytest.mark.parametrize('x',('2','5/2','9/2','13','25/2','11'))
def test_gamma_enclosure_with_high_precision_diagnostic(x):
    lo,hi=log_gamma(F(x))
    mp.mp.dps=80
    v=mp.loggamma(mp.mpf(F(x).numerator)/F(x).denominator)
    assert mp.mpf(lo.numerator)/lo.denominator < v < mp.mpf(hi.numerator)/hi.denominator

@pytest.mark.parametrize('v',('1/4','1/2','3/4','5/4','1/3'))
def test_log_enclosure_with_high_precision_diagnostic(v):
    lo,hi=_positive_ln(F(v))
    mp.mp.dps=200
    expected=mp.log(mp.mpf(F(v).numerator)/F(v).denominator)
    assert mp.mpf(lo.numerator)/lo.denominator <= expected <= mp.mpf(hi.numerator)/hi.denominator

@pytest.mark.parametrize('case',CASES)
def test_claim_and_absence_of_composed_history(case):
    c=cert(case)
    assert c['uniform_exact_real_cell_enclosures_proved'] is True
    assert c['uniform_native_lgamma_or_log1p_error_proved'] is False
    assert c['new_full_backlog_acceptances']==0

@pytest.mark.parametrize('lo,hi',[(F(0),F(1,8)),(F(-1,16),F(0)),(F(15,16),F(17,16))])
def test_refuses_wrong_parent_grid(lo,hi):
    with pytest.raises(Refusal): beta_log_cell(2,2,9,lo,hi,F(1,4),F(1,2))

@pytest.mark.parametrize('lo,hi',[(F(0),F(1,4)),(F(1,4),F(3,4)),(F(1,2),F(1))])
def test_refuses_wrong_child_support(lo,hi):
    with pytest.raises(Refusal): beta_log_cell(2,2,9,F(0),F(1,16),lo,hi)

def test_gamma_shape_domain_refuses():
    for v in (F(3,2),F(17),F(0)):
        with pytest.raises(Refusal):log_gamma(v)

def test_output_decimal_enclosures_refuses_reversed():
    with pytest.raises(Refusal):dec_read(['3','2'])

@pytest.mark.parametrize('case',CASES)
def test_reject_fake_posterior_accuracy(case,tmp_path):
    obj=cert(case)
    obj['source_conditional_Wfree_count_TV_unchanged']='0.00001'
    f=tmp_path/'cert.json';f.write_text(json.dumps(obj))
    with pytest.raises(IndependentRefusal):independent(ROOT,f)

@pytest.mark.parametrize('case',CASES)
def test_reject_fake_uniform_native_guarantee(case,tmp_path):
    obj=cert(case);obj['uniform_native_lgamma_or_log1p_error_proved']=True
    f=tmp_path/'cert.json';f.write_text(json.dumps(obj))
    with pytest.raises(IndependentRefusal):independent(ROOT,f)

@pytest.mark.parametrize('case',CASES)
def test_reject_corrupt_interval(case,tmp_path):
    obj=cert(case);obj['cells'][0]['log_density_interval_1e16']=['0','0']
    f=tmp_path/'cert.json';f.write_text(json.dumps(obj))
    with pytest.raises(IndependentRefusal):independent(ROOT,f)

@pytest.mark.parametrize('case',CASES)
def test_reject_gamma_native_bits_changed(case,tmp_path):
    obj=cert(case);obj['native_lgamma_anchor_samples'][0]['native_hex']='0x1.ffffp-1'
    f=tmp_path/'cert.json';f.write_text(json.dumps(obj))
    with pytest.raises(IndependentRefusal):independent(ROOT,f)
