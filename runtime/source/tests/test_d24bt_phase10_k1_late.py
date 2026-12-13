"""Scoped regression of original one-survivor+late-birth Beta contraction."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from functools import lru_cache
from itertools import product
import copy,json,tempfile
import pytest
from ffbbp import d24bt_phase10_shared_k1_late as p
from ffbbp.d24bt_shared_parameter_vertex import vertex_exact
from ffbbp.d24bg_joint_child_simplex import I,SC
from ffbbp.d24bt_phase9_history_normalizer import original,count_mass,tight_box_tv,outward_decimal_upper
from tools.verify_d24bt_phase10_independent import verify,source_child_pzero,maximum_tv_by_corners,IndependentRefusal
from scripts.run_d24bt_phase10 import canonical
ROOT=Path(__file__).resolve().parent.parent
@lru_cache(maxsize=2)
def run(case):return p.certify(ROOT,case)
@lru_cache(maxsize=2)
def review(case):return verify(ROOT,case,run(case))

@pytest.mark.parametrize('case',p.CASES)
def test_new_history_strict_tightening(case):
    r=run(case)
    assert all(r[x] for x in ['history_lower_strictly_improved','history_upper_strictly_improved','count_TV_strictly_improved'])
    a,b=map(F,r['inherited_history_interval']);c,d=map(F,r['intersection_history_interval'])
    assert a<c<d<b

@pytest.mark.parametrize('case',p.CASES)
def test_shared_four_axes_and_preserved_original_group(case):
    r=run(case);x=r['raw_refinement']
    assert x['source_parent_cells']==32 and x['source_child_bits']==16 and x['shared_probability_axes']==4
    assert F(x['normalized_group_weight_raw'])==1+F(1,2**54)
    assert set(x['field_pair_terms'])=={'0,0','0,1','1,0','1,1'}

@pytest.mark.parametrize('case',p.CASES)
def test_better_count_TV_exact_original_posterior(case):
    r=run(case);pa,old,q=original(ROOT,case)
    new=list(old);new[5]=tuple(map(F,r['intersection_history_interval']))
    previous=tight_box_tv(count_mass(old),q)[0]
    now=tight_box_tv(count_mass(new),q)
    assert now[0]<previous and str(now[0])==r['new_source_conditional_count_TV_upper_exact']
    assert F(r['original_common_evidence_floor_exact'])>0
    assert F(r['corrected_outward_17dp_count_TV_upper'])>=now[0]
    assert F(r['corrected_outward_17dp_count_TV_upper'])-now[0]<F(1,10**17)

@pytest.mark.parametrize('case,k',[(p.CASES[0],1),(p.CASES[1],2)])
def test_independent_reviewer_detects_new_worst_count(case,k):
    r=review(case)
    assert r['review_status']=='PASS_SCOPED_ONLY'
    assert r['active_terminal_count_at_worst_relaxed_corner']==k
    assert r['independent_144bit_inside_producer_128bit']
    assert r['exact_1024_ten_history_vertices_checked']==1024

@pytest.mark.parametrize('case',p.CASES)
def test_cold_producer_evidence_byte_identical(case):
    expected=ROOT/'evidence/d24bt_phase10'/f'{case}.D24BT_PHASE10_CERT.json'
    assert expected.read_bytes()==canonical(run(case))

@pytest.mark.parametrize('case',p.CASES)
def test_cold_independent_evidence_byte_identical(case):
    expected=ROOT/'evidence/d24bt_phase10'/f'{case}.D24BT_PHASE10_INDEPENDENT_REVIEW.json'
    assert expected.read_bytes()==canonical(review(case))

@pytest.mark.parametrize('case',p.CASES)
def test_original_scientific_boundary_not_promoted(case):
    x=run(case)
    assert x['classification']=='PRIVATE' and x['claim']=='SOFT_ONLY'
    assert x['original_full_native_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
    assert x['native_libm_lgamma_log1p_betaincinv_fsum_certified'] is False
    assert x['full_original_ten_history_joint_posterior_proved'] is False
    assert x['source_integrand_proved_independently_of_inherited_factor_lemmas'] is False
    assert x['all_B001_B068_new_full_acceptances']==0

@pytest.mark.parametrize('parent,axis',[(0,0),(1,0),(7,0),(15,0),(0,1),(1,1)])
def test_child_halves_explicit_complement_and_rational_coverage(parent,axis):
    bounds=p.single_axis_zero_probability(axis,parent)
    ref=source_child_pzero(parent if axis==0 else 0,parent if axis==1 else 0)[axis]
    assert 0<=bounds[0]<=bounds[1]<=SC
    # independent reviewer has higher precision; their p range must fit
    assert F(bounds[0],SC)<=F(ref[0],2**144)<=F(ref[1],2**144)<=F(bounds[1],SC)

@pytest.mark.parametrize('k',[0,1,2,3])
def test_four_axis_vertex_matches_direct_independent_small_tensor(k):
    data=tuple(I.enc(F(i+2+k,17),F(i+3+k,17)) for i in range(16))
    bounds=((SC//8,SC//3),(SC//4,SC//2),(SC//5,SC//3),(SC//3,SC//2))
    y=vertex_exact(data,bounds)
    vals=[]
    for ends in product((0,1),repeat=4):
        ps=[bounds[j][ends[j]] for j in range(4)]
        a=b=F(0)
        for bits,v in zip(product((0,1),repeat=4),data):
            prob=F(1)
            for j,bit in enumerate(bits):prob*=F(ps[j] if bit==0 else SC-ps[j],SC)
            a+=prob*F(v.l,SC);b+=prob*F(v.h,SC)
        vals.append((a,b))
    assert F(y.l,SC)<=min(v[0] for v in vals)
    assert F(y.h,SC)>=max(v[1] for v in vals)

@pytest.mark.parametrize('case',p.CASES)
def test_forged_cert_claim_rejected(case):
    q=copy.deepcopy(run(case));q['native_libm_lgamma_log1p_betaincinv_fsum_certified']=True
    with pytest.raises(IndependentRefusal):verify(ROOT,case,q)

@pytest.mark.parametrize('case',p.CASES)
def test_forged_new_tv_rejected(case):
    q=copy.deepcopy(run(case));q['new_source_conditional_count_TV_upper_exact']='0'
    with pytest.raises(IndependentRefusal):verify(ROOT,case,q)

def test_cross_case_rejected():
    with pytest.raises(p.Refusal):p.source_check(ROOT,'C05_B1_scheduled_missing')

@pytest.mark.parametrize('rel',[ 'ffbbp/d24bf_count2_late_sixteenth.py',
                                 'ffbbp/d24av_survivor_parent_quarter.py',
                                 'ffbbp/continuous_influence.py',
                                 'ffbbp/d24bt_phase9_history_normalizer.py'])
def test_frozen_source_owner_tamper_rejected(rel):
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t);src=tmp/rel;src.parent.mkdir(parents=True)
        src.write_bytes((ROOT/rel).read_bytes()+b'\n# malicious source edit\n')
        with pytest.raises(p.Refusal):p.source_check(tmp,p.CASES[0])

def test_invalid_parent_and_axis_refused():
    with pytest.raises(p.Refusal):p.parent_shared_ranges(-1,0)
    with pytest.raises(p.Refusal):p.parent_shared_ranges(0,2)
    with pytest.raises(p.Refusal):p.single_axis_zero_probability(4,0)

@pytest.mark.parametrize('case',p.CASES)
def test_reviewer_independent_field_pair_bounds_within_producer(case):
    r=review(case);pval=run(case)['raw_refinement']
    for k,pair in r['independent_four_field_pair_bounds'].items():
        pp=pval['field_pair_terms'][k]
        assert F(pp['lower_exact'])<=F(pair[0])<=F(pair[1])<=F(pp['upper_exact'])
