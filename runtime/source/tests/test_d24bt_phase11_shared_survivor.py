"""Phase11 original C06/C08 shared-child k1 history: scoped source tests."""
from __future__ import annotations
import copy
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as Q
from itertools import product
import json,tempfile
import pytest
from ffbbp import d24bt_phase11_shared_survivor as p
from ffbbp.d24bt_phase9_history_normalizer import original,count_mass,tight_box_tv
from ffbbp.d24bg_joint_child_simplex import I,SC
from tools.verify_d24bt_phase11_independent import verify,reference_calculation,by_1024_vertices,Reject
from scripts.run_d24bt_phase11 import canonical
ROOT=Path(__file__).resolve().parent.parent
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

@lru_cache(maxsize=4)
def result(case,grid=16):return p.certify(ROOT,case,grid)
@lru_cache(maxsize=2)
def checked(case):return verify(ROOT,case,result(case))

@pytest.mark.parametrize('case',CASES)
def test_strict_both_ends_and_count_TV(case):
    a=result(case)
    assert a['upper_strictly_improved'] and a['lower_strictly_improved'] and a['count_TV_strictly_improved']
    lo,hi=map(Q,a['intersected_mass_interval_exact'])
    oldlo,oldhi=map(Q,a['inherited_mass_interval_exact'])
    assert 0<oldlo<lo<hi<oldhi
    assert Q(a['new_source_conditional_count_TV_upper_exact'])<Q(a['prior_phase10_count_TV_upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_immutable_two_epoch_support_and_group_row(case):
    a=result(case)['source_shared_survivor_calculation']
    assert a['grid']==16 and a['parent_cells']==256 and a['joint_child_bit_states']==4
    assert a['shared_probability_vertices_per_context']==4
    assert Q(a['raw_group_row_exact'])==1+Q(1,2**54)
    assert set(a['original_field_pairs'])=={'0,0','0,1','1,0','1,1'}

@pytest.mark.parametrize('case',CASES)
def test_strict_outward_17dp(case):
    a=result(case);x=Q(a['corrected_outward_17dp_TV_upper']);y=Q(a['new_source_conditional_count_TV_upper_exact'])
    assert 0<=x-y<Q(1,10**17)

@pytest.mark.parametrize('case,k',[(CASES[0],1),(CASES[1],2)])
def test_active_source_box_endpoint(case,k):
    a=result(case);assert a['active_count']==k and a['active_endpoint']=='UPPER'

@pytest.mark.parametrize('case',CASES)
def test_positive_common_denominator_and_joint_full_history(case):
    a=result(case)
    assert Q(a['positive_common_evidence_mass_floor_exact'])>0
    assert len(a['ten_history_mass_intervals_exact'])==10
    assert a['native_full_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'

@pytest.mark.parametrize('case',CASES)
def test_frozen_source_recomposition_ten_history_box(case):
    a=result(case);_,old,q=original(ROOT,case)
    m=list(old)
    from ffbbp.d24bt_phase10_shared_k1_late import certify as c10
    m[5]=tuple(map(Q,c10(ROOT,case)['intersection_history_interval']))
    m[6]=tuple(map(Q,a['intersected_mass_interval_exact']))
    assert str(tight_box_tv(count_mass(m),q)[0])==a['new_source_conditional_count_TV_upper_exact']

@pytest.mark.parametrize('case',CASES)
def test_producer_evidence_byte_identical(case):
    pth=ROOT/'evidence/d24bt_phase11'/f'{case}.D24BT_PHASE11_CERT.json'
    assert pth.read_bytes()==canonical(result(case))

@pytest.mark.parametrize('case',CASES)
def test_independent_evidence_byte_identical(case):
    pth=ROOT/'evidence/d24bt_phase11'/f'{case}.D24BT_PHASE11_INDEPENDENT_REVIEW.json'
    assert pth.read_bytes()==canonical(checked(case))

@pytest.mark.parametrize('case',CASES)
def test_independent144_and_1024_corner(case):
    a=checked(case)
    assert a['independent_mass_and_field_pairs_contained_in_producer']
    assert a['exact_full_1024_ten_history_corners_verified']==1024
    assert a['review_status']=='PASS_SCOPED_ONLY'

@pytest.mark.parametrize('case',CASES)
def test_independent_field_pairs_contained(case):
    a=checked(case);fresh=result(case)['source_shared_survivor_calculation']['original_field_pairs']
    for key,v in a['independent_field_pair_bounds_exact'].items():
        assert Q(fresh[key]['lower_exact'])<=Q(v[0])<=Q(v[1])<=Q(fresh[key]['upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_no_native_or_operational_claim(case):
    a=result(case)
    assert a['classification']=='PRIVATE' and a['claim']=='SOFT_ONLY'
    assert a['inherited_exact_real_source_factor_lemmas_not_mechanized']
    assert not a['original_native_rounding_or_real_world_operational_claim']
    assert a['all_B001_B068_new_full_acceptances']==0
    assert not a['github_lean_or_publication']

@pytest.mark.parametrize('axis,cell',[(0,0),(0,1),(0,7),(0,15),(1,0),(1,5),(1,15)])
def test_child_CDF_valid_complement(axis,cell):
    lo,hi=p.child_probability_ranges(axis,16,cell)
    assert 0<=lo<=hi<=SC
    from ffbbp.d24bk_parent_grid import axis_cell
    c0=axis_cell(axis,16,cell,0);c1=axis_cell(axis,16,cell,1)
    assert Q(lo,SC)<=Q(c0['conditional'][0])
    assert Q(hi,SC)>=Q(c0['conditional'][1])
    assert Q(lo,SC)<=1-Q(c1['conditional'][1])
    assert Q(hi,SC)>=1-Q(c1['conditional'][0])

@pytest.mark.parametrize('seed',[1,3,5,7])
def test_vertex2_encloses_direct_shared_rational_corners(seed):
    table=tuple(I.enc(Q(i+seed+1,49),Q(i+seed+2,49)) for i in range(4))
    ranges=((SC//7,SC//2),(SC//4,3*SC//4))
    observed=p.child_shared_vertex2(table,ranges)
    direct=[]
    for p0,p1 in product(ranges[0],ranges[1]):
        w=(p0*p1,p0*(SC-p1),(SC-p0)*p1,(SC-p0)*(SC-p1))
        lower=sum((Q(t.l,SC)*Q(ww,SC**2) for t,ww in zip(table,w)),Q(0))
        upper=sum((Q(t.h,SC)*Q(ww,SC**2) for t,ww in zip(table,w)),Q(0))
        direct.append((lower,upper))
    assert Q(observed.l,SC)<=min(v[0] for v in direct)
    assert Q(observed.h,SC)>=max(v[1] for v in direct)

@pytest.mark.parametrize('modified',[('claim','NATIVE_PROVED'),('native_full_history_numeric_gate','PASS'),('original_native_rounding_or_real_world_operational_claim',True)])
def test_independent_reviewer_refuses_claim_forgery(modified):
    x=copy.deepcopy(result(CASES[0]));x[modified[0]]=modified[1]
    with pytest.raises(Reject):verify(ROOT,CASES[0],x)

@pytest.mark.parametrize('key,value',[('new_source_conditional_count_TV_upper_exact','0'),('corrected_outward_17dp_TV_upper','0.0')])
def test_independent_reviewer_refuses_math_forgery(key,value):
    x=copy.deepcopy(result(CASES[0]));x[key]=value
    with pytest.raises(Reject):verify(ROOT,CASES[0],x)

def test_no_cross_case_alias():
    with pytest.raises(Exception):p.source_check_phase10(ROOT,'C05_B1_scheduled_missing')

@pytest.mark.parametrize('grid',[2,3,7,32])
def test_reject_illegal_parent_grids(grid):
    with pytest.raises(p.Refusal):p.shared_integral(ROOT,CASES[0],grid)

@pytest.mark.parametrize('error',[(),((0,0),),((SC,SC),)*3])
def test_reject_wrong_child_vertex_support(error):
    with pytest.raises(p.Refusal):p.child_shared_vertex2(tuple(),error)

def test_independent_original_protocol_source_integrity_reject():
    with tempfile.TemporaryDirectory() as d:
        fake=Path(d);proto=fake/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json';proto.parent.mkdir(parents=True)
        proto.write_bytes((ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()+b'\n')
        with pytest.raises(Reject):reference_calculation(fake,CASES[0])
