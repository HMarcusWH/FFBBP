"""D24AR coarse global ORIGINAL source continuous-Beta envelope tests.

True source-case and full-domain mathematical checks are separately reviewed;
pointwise samples alone NEVER certify the global bounds.
"""
from __future__ import annotations
import copy,json,hashlib
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.d24ar_global_envelope import (compute,Refusal,exp_bounds,sqrt_bounds,
 gauss_clutter,row_defect_enclosure,HISTORY_CLASSES,field_response_cap,
 apply_exact_q2_count_comparison,one_sensor_interval)
from ffbbp.b017_build3_source_bounds import admitted_case
from tools.verify_d24ar_global import independently_check,ReviewRefusal

ROOT=Path('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json')
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
Q2DIR=Path('evidence/b017_build3i3_indexed_q2')
POINT=Path('evidence/d24aq_continuous_beta_pointwise/D24AQ_C06_C08_ORIGINAL_SOURCE_POINTWISE_WITNESS.json')
RECEIPTS=Path('evidence/d24ar_global_envelope')

@pytest.fixture(scope='module')
def prepared():
    # Generated evidence is required to match a fresh source replay.
    d={}
    for case in CASES:
        r=compute(ROOT,case)
        q=apply_exact_q2_count_comparison(r,Q2DIR/(case+'.indexed_q2_manifest.json'))
        frozen=json.loads((RECEIPTS/(case+'.D24AR_GLOBAL.json')).read_text())
        assert q==frozen,'frozen D24AR result not freshly reproducible'
        d[case]=frozen
    return d

@pytest.mark.parametrize('case',CASES)
def test_positive_exact_global_evidence_and_ten_histories(prepared,case):
    result=prepared[case]
    lo=F(result['global_continuous_evidence_lower_exact']);hi=F(result['global_continuous_evidence_upper_exact'])
    assert 0<lo<hi
    assert len(result['source_history_classes'])==10
    assert [z['history'] for z in result['source_history_classes']]==[x[0] for x in HISTORY_CLASSES]
    assert all(0<F(z['source_integral_lower_exact'])<=F(z['source_integral_upper_exact']) for z in result['source_history_classes'])
    assert sum(F(z['source_integral_lower_exact']) for z in result['source_history_classes'])<=hi
    assert sum(F(z['source_integral_upper_exact']) for z in result['source_history_classes'])>=lo

@pytest.mark.parametrize('case',CASES)
def test_full_domain_separate_reviewer(prepared,case):
    result=independently_check(prepared[case],ROOT,POINT,Q2DIR)
    assert result['D24AQ_fixed_path_interval_inclusions']==40
    assert result['all_ten_history_uniform_global_enclosures_conditionally_reviewed'] is True
    assert F(result['continuous_to_finite_q2_COUNT_TV_bound_independently_recomputed'])<1

@pytest.mark.parametrize('case',CASES)
def test_terminal_cardinality_in_simplex_and_source_comparison(prepared,case):
    r=prepared[case]
    arr=[(F(x['lower_exact']),F(x['upper_exact'])) for x in r['conservative_terminal_cardinality_probability_intervals']]
    assert sum(x[0] for x in arr)<=1<=sum(x[1] for x in arr)
    assert all(0<=a<=b<=1 for a,b in arr)
    tv=F(r['continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_exact'])
    assert 0<tv<1 and r['global_COUNT_TV_bound_is_sufficiently_tight_for_1_percent_claim'] is False
    assert r['continuous_to_q2_posterior_error_certified'] is False
    assert r['complete_continuous_vs_atomic_W_total_variation_upper_small'] is False

@pytest.mark.parametrize('case',CASES)
def test_exact_dyadic_source_row_mass_defects_preserved(prepared,case):
    _,m,_,_=admitted_case(ROOT,case)
    a,b,d=row_defect_enclosure(m)
    assert a<F(1)<b
    assert F(d['field_initial_sum'])==F(18014398509481985,18014398509481984)
    assert F(d['group_event_raw_sum'])==F(18014398509481985,18014398509481984)

@pytest.mark.parametrize('case',CASES)
def test_source_coupled_sensor_opportunities_and_no_birth(prepared,case):
    result=prepared[case]
    empty=result['zero_birth_complete_history_integrated_nonnegative_interval_exact']
    assert 0<F(empty[0])<=F(empty[1])
    assert F(result['exact_no_birth_path_continuous_posterior_lower'])>0
    _,m,p,ep=admitted_case(ROOT,case)
    if case.startswith('C06'):
        assert ep[1].status('B')=='UNAVAILABLE'
        assert not ep[1].epoch.opportunities[1].marks
    else:
        assert ep[1].status('B')=='ACTIVE'
        assert ep[1].epoch.opportunities[1].marks==((-0.25,),)
    assert ep[0].status('A')=='SCHEDULED_MISSING'


def test_exponential_monotone_rational_bounds():
    from mpmath import mp
    mp.dps=100
    for x in [F(0),F(1,8),F(1,2),F(13,10),F(4),F(-1,4),F(-4)]:
        a,b=exp_bounds(x)
        value=mp.exp(mp.mpf(x.numerator)/x.denominator)
        assert a<=b and mp.mpf(a.numerator)/a.denominator<=value<=mp.mpf(b.numerator)/b.denominator

def test_exp_out_of_scope_refusal():
    with pytest.raises(Refusal):exp_bounds(F(30))

def test_gaussian_clutter_full_support_positive():
    for x in [-.25,.5,1.25]:
        l,u=gauss_clutter(x,.3,2.5)
        assert 0<l<=u

def test_tiny_source_gaussian_beta_survival_mechanism_is_not_flat():
    _,m,_,_=admitted_case(ROOT,CASES[0]);lo,hi=field_response_cap(m.group.base)
    assert lo==F(-1) and hi==F(3,4)

def test_source_interval_critical_empty_vs_scheduled_missing():
    _,m,p,ep=admitted_case(ROOT,CASES[0]);lo,hi=field_response_cap(m.group.base)
    op=ep[0].epoch.opportunities[0]
    miss=one_sensor_interval(m,p.sensors['A'],op,'SCHEDULED_MISSING',0,lo,hi,live_count=0)
    assert miss[0]>0
    assert miss[1]<1

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('field,forged',[
 ('global_continuous_evidence_lower_exact','20'),
 ('exact_specific_no_birth_path_mass_lower','10'),
 ('source_finite_q2_count_posterior_exact',['1','0','0']),
 ('continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_exact','0'),
 ('protocol_sha256','0'*64),
 ('observation_sha256','a'*64),
 ('all_10_original_complete_history_classes_covered',False),
 ('continuous_to_q2_posterior_error_certified',True),
 ('complete_continuous_vs_atomic_W_total_variation_upper_small',True),
])
def test_independent_reviewer_refuses_forged_claims(prepared,case,field,forged):
    data=copy.deepcopy(prepared[case]);data[field]=forged
    with pytest.raises((ReviewRefusal,ValueError,KeyError)):
        independently_check(data,ROOT,POINT,Q2DIR)

@pytest.mark.parametrize('case',CASES)
def test_missing_history_and_nonstochastic_row_forgery(prepared,case):
    d=copy.deepcopy(prepared[case]);d['source_history_classes']=d['source_history_classes'][1:]
    with pytest.raises(ReviewRefusal):independently_check(d,ROOT,POINT,Q2DIR)
    d=copy.deepcopy(prepared[case]);d['unrounded_raw_prior_mass_enclosure']['field_initial_sum']='1'
    with pytest.raises(ReviewRefusal):independently_check(d,ROOT,POINT,Q2DIR)

@pytest.mark.parametrize('case',CASES)
def test_unsafe_q2_manifest_or_bytes_refused(prepared,case,tmp_path):
    import shutil
    d=tmp_path
    source=Q2DIR/(case+'.indexed_q2_manifest.json');dest=d/source.name
    shutil.copy2(source,dest)
    with pytest.raises(Refusal):apply_exact_q2_count_comparison(copy.deepcopy(prepared[case]),dest) # binary missing
    with pytest.raises(ReviewRefusal):independently_check(prepared[case],ROOT,POINT,d)

def test_source_protocol_change_refused(tmp_path):
    src=ROOT.read_bytes();f=tmp_path/'protocol.json';f.write_bytes(src+b' ')
    with pytest.raises(Refusal):compute(f,CASES[0])

@pytest.mark.parametrize('case',CASES)
def test_per_history_low_high_are_positive_and_cardinalities_cover(prepared,case):
    records=prepared[case]['source_history_classes']
    classes={(r['first_births'],r['survivors'],r['late_births']) for r in records}
    assert len(classes)==10
    assert all(r['survivors']+r['late_births'] in (0,1,2) for r in records)
    assert prepared[case]['source_population_parent_configurations']=={'0':1,'1':2,'2':8}
