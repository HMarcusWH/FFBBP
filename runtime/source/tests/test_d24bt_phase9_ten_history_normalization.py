"""D24BT Phase9 original-ten-history normalization and no-improvement gate."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import tempfile,random
import pytest
from ffbbp import d24bt_phase9_history_normalizer as p
from tools.verify_d24bt_phase9_independent import independent_review,Reject

ROOT=Path(__file__).resolve().parent.parent

@pytest.mark.parametrize('case',p.CASES)
def test_cases_share_original_source_model_but_not_observations(case):
    parents,m,q=p.original(ROOT,case)
    assert len(m)==10 and len(q)==3
    assert len(p.HISTORY)==10
    assert sum(q)==1
    assert parents['BQ']['numerical_native_observed_history_gate']=='NUMERIC_INCONCLUSIVE'
    assert parents['P1']['original_native_history_numerical_status']=='NUMERIC_INCONCLUSIVE'
    assert parents['P8']['source_native_numeric_gate']=='NUMERIC_INCONCLUSIVE'

@pytest.mark.parametrize('case',p.CASES)
def test_positive_common_original_evidence(case):
    d=p.certify(ROOT,case)
    q,b=p.original(ROOT,case)[1:]
    assert F(d['common_evidence_lower_exact'])==sum((x for x,y in q),F(0))>0
    assert F(d['common_evidence_upper_exact'])==sum((y for x,y in q),F(0))

@pytest.mark.parametrize('case',p.CASES)
def test_original_2000_synthetic_rights_not_promoted(case):
    d=p.certify(ROOT,case)
    assert d['classification']=='PRIVATE' and d['claim']=='SOFT_ONLY'
    assert d['original_full_native_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
    assert d['fully_original_native_IEEE_libm_SciPy_rounding_proved'] is False
    assert d['source_conditional_history_interval_premises_inherited_not_newly_reproved'] is True
    assert d['source_realizability_of_extremal_box_corner_proved'] is False
    assert d['improvement_over_inherited_BQ_count_TV'] is False
    assert d['original_B001_B068_new_full_acceptances']==0

@pytest.mark.parametrize('case',p.CASES)
def test_parent_source_identical_correct_stronger_phase1(case):
    z,history,q=p.original(ROOT,case)
    prior=history[-1]
    phase8=z['P8']['Phase8_full_path_cell_integrated_mass']
    assert F(phase8['lower_exact'])<prior[0]<prior[1]<F(phase8['upper_exact'])
    assert (F(z['P1']['intersected_history_lower_exact']),F(z['P1']['intersected_history_upper_exact']))==prior
    # BQ['intersection'] refers to the *single-survivor* history, not k2/s2.
    assert z['BQ']['history']=='1_births_survive_no_late'

@pytest.mark.parametrize('case',p.CASES)
def test_independent_1024_vertex_replay(case):
    result=p.certify(ROOT,case)
    checked=independent_review(ROOT,case,result)
    assert checked['independently_enumerated_history_box_vertices']==1024
    assert checked['status']=='PASS_SCOPED_ONLY'
    assert F(checked['direct_half_L1_TV_over_all_vertices_exact'])==F(result['exact_box_relaxation_count_TV_supremum'])
    assert checked['sharp_vertex_is_not_proved_original_source_realizable']

@pytest.mark.parametrize('case',p.CASES)
def test_verified_producer_certificate_identical(case):
    d=p.certify(ROOT,case)
    f=ROOT/'evidence/d24bt_phase9'/f'{case}.D24BT_PHASE9_CERT.json'
    assert f.read_bytes()==p.canonical(d)

@pytest.mark.parametrize('case',p.CASES)
def test_verified_independent_cert_identical(case):
    r=independent_review(ROOT,case,p.certify(ROOT,case))
    f=ROOT/'evidence/d24bt_phase9'/f'{case}.D24BT_PHASE9_INDEPENDENT_REVIEW.json'
    assert f.read_bytes()==p.canonical(r)

@pytest.mark.parametrize('case,expected',[(p.CASES[0],F('0.14050131440316804')),
                                           (p.CASES[1],F('0.2997277341396577'))])
def test_outward_display_ceilings_unchanged(case,expected):
    d=p.certify(ROOT,case)
    score=F(d['exact_box_relaxation_count_TV_supremum'])
    assert F(d['historical_nominal_TV_decimal_display'])==expected
    assert expected<score  # historical string is nearest shorthand, NOT outward upper
    outward=F(d['corrected_outward_17dp_TV_decimal_upper'])
    assert outward>=score
    assert outward-score<F(1,10**17)

@pytest.mark.parametrize('seed',[15,18,20,33,47])
def test_closed_form_probability_ratios_equal_small_corner_enumeration(seed):
    rng=random.Random(seed)
    masses=[(F(rng.randint(1,10),31),F(rng.randint(11,40),31)) for _ in range(3)]
    boxes=p.ratio_envelopes(masses)
    allpv=[tuple(z/sum(x) for z in x) for x in product(*[(a,b) for a,b in masses])]
    for k in range(3):
        assert min(x[k] for x in allpv)==boxes[k][0]
        assert max(x[k] for x in allpv)==boxes[k][1]

@pytest.mark.parametrize('counts,q',[([(F(1),F(3))]*3,(F(1,3),)*3),
                                     ([(F(2),F(4)),(F(5),F(9)),(F(1),F(4))],(F(1,2),F(1,3),F(1,6)))])
def test_tv_max_coordinate_equivalent_exact_three_bin_half_l1(counts,q):
    res=p.tight_box_tv(counts,q)[0]
    best=F(0)
    for vals in product(*counts):
        Z=sum(vals)
        pvec=[v/Z for v in vals]
        tv=sum((abs(pvec[k]-q[k]) for k in range(3)),F(0))/2
        assert tv==max(abs(pvec[k]-q[k]) for k in range(3))
        best=max(best,tv)
    assert res==best

@pytest.mark.parametrize('bad',[[(F(0),F(1)),(F(1),F(2)),(F(1),F(2))],
                                [(F(2),F(1)),(F(1),F(2)),(F(1),F(2))]])
def test_fail_closed_invalid_count_mass(bad):
    with pytest.raises(p.Refusal):p.ratio_envelopes(bad)


def test_unregistered_source_case_refused():
    with pytest.raises(p.Refusal):p.original(ROOT,'C05_B1_scheduled_missing')
    with pytest.raises(Reject):independent_review(ROOT,'C05_B1_scheduled_missing',{})

@pytest.mark.parametrize('rel',[ 'ffbbp/d24bq_controlled_whole_history.py',
                                 'ffbbp/d24bt_phase8_parent_dependent_cells.py'])
def test_source_hash_tampering_refused(rel):
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        item=t/rel;item.parent.mkdir(parents=True)
        item.write_bytes((ROOT/rel).read_bytes()+b'# hostile mutation\n')
        with pytest.raises(p.Refusal):p.original(t,p.CASES[0])

@pytest.mark.parametrize('case',p.CASES)
def test_forged_native_claim_refused_by_independent_reviewer(case):
    z=p.certify(ROOT,case)
    z['source_realizability_of_extremal_box_corner_proved']=True
    with pytest.raises(Reject):independent_review(ROOT,case,z)

@pytest.mark.parametrize('case',p.CASES)
def test_forged_tv_or_evidence_refused_by_independent_reviewer(case):
    z=p.certify(ROOT,case)
    z['exact_box_relaxation_count_TV_supremum']='0'
    with pytest.raises(Reject):independent_review(ROOT,case,z)
    z=p.certify(ROOT,case)
    z['common_evidence_lower_exact']='1/10**9'
    with pytest.raises((Reject,ValueError)):independent_review(ROOT,case,z)

@pytest.mark.parametrize('case',p.CASES)
def test_historical_decimal_underrounding_independently_caught(case):
    cert=p.certify(ROOT,case)
    assert F(cert['historical_nominal_TV_decimal_display'])<F(cert['exact_box_relaxation_count_TV_supremum'])
    assert F(cert['corrected_outward_17dp_TV_decimal_upper'])>F(cert['exact_box_relaxation_count_TV_supremum'])

