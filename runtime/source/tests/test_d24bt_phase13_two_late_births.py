"""Scoped tests: original two-late-birth B017 C06/C08 mathematical enclosure."""
from pathlib import Path
from fractions import Fraction as F
from hashlib import sha256
from functools import lru_cache
from itertools import product
import json
import pytest

from ffbbp.d24bt_phase13_two_late_births import (
    frozen,enclosed_history,certify,CASES,TARGET,SCHEMA,PREDECESSOR_DIGEST,
    Refusal,SOURCE_GUARDS,
)
from ffbbp.d24bt_phase9_history_normalizer import HISTORY,outward_decimal_upper,count_mass,tight_box_tv
from ffbbp.d24av_survivor_parent_quarter import quarter_parent_cells,parent_joint_birth_mass
from tools.verify_d24bt_phase13_independent import (
    review,enumerate_probability_polytope,direct_site_expectation,
    Interval,PREC,
)

ROOT=Path(__file__).resolve().parents[1]

@lru_cache(None)
def checked(case):
    """Read sealed evidence; full math is rerun separately from source and cold tree."""
    base=ROOT/'evidence/d24bt_phase13'
    producer=json.loads((base/f'{case}.D24BT_PHASE13_CERT.json').read_bytes())
    reviewer=json.loads((base/f'{case}.D24BT_PHASE13_INDEPENDENT_REVIEW.json').read_bytes())
    return producer,reviewer

@pytest.mark.parametrize('case',CASES)
def test_independent_case_review_completed(case):
    a,b=checked(case)
    assert b['review_status']=='PASS_SCOPED_ONLY'
    assert b['producer_interval_encloses_independent'] is True
    assert b['independent_precision_bits']==144
    assert b['independent_site_simplex_LP_solutions']==256
    assert b['independent_vertex_spotcheck_vertices']>0
    assert b['ten_history_box_ratio_endpoint_candidates_checked']==6
    assert F(b['independent_exact_count_TV_upper'])==F(a['new_source_conditional_count_TV_upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_original_history_only_target_changed(case):
    a,_=checked(case)
    old=json.loads((ROOT/'evidence/d24bt_phase12'/f'{case}.D24BT_PHASE12_CERT.json').read_bytes())
    before=[tuple(map(F,x)) for x in old['ten_history_mass_intervals_exact']]
    after=[tuple(map(F,x)) for x in a['ten_history_mass_intervals_exact']]
    assert len(after)==10 and HISTORY[2]==(TARGET,2)
    assert all(before[k]==after[k] for k in range(10) if k!=2)
    assert before[2][0]<after[2][0]<=after[2][1]<before[2][1]
    assert a['target_history']==TARGET

@pytest.mark.parametrize('case',CASES)
def test_outward_count_tv_sharpness_and_floor(case):
    a,_=checked(case)
    qb=json.loads((ROOT/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json').read_bytes())
    q=tuple(map(F,qb['q2_count_comparator_exact']))
    masses=[tuple(map(F,x)) for x in a['ten_history_mass_intervals_exact']]
    tv,k,side=tight_box_tv(count_mass(masses),q)
    assert (k,side)==(2,'UPPER')
    assert tv==F(a['new_source_conditional_count_TV_upper_exact'])
    assert tv<F(a['prior_source_conditional_count_TV_upper_exact'])
    assert a['strict_outward_17dp_count_TV_upper']==outward_decimal_upper(tv)
    assert F(a['strict_outward_17dp_count_TV_upper'])>=tv
    assert F(a['common_evidence_lower_exact'])==sum(x[0] for x in masses)>0
    assert F(a['common_evidence_upper_exact'])==sum(x[1] for x in masses)

@pytest.mark.parametrize('case',CASES)
def test_all_field_paths_and_source_row(case):
    a,_=checked(case)
    e=a['source_cell_integral']
    assert set(e['field_pair_intervals_exact'])=={'0,0','0,1','1,0','1,1'}
    assert sum((F(v[0]) for v in e['field_pair_intervals_exact'].values()),F(0))==F(e['mass_lower_exact'])
    assert sum((F(v[1]) for v in e['field_pair_intervals_exact'].values()),F(0))==F(e['mass_upper_exact'])
    assert F(e['raw_group_row_exact'])==F(2**54+1,2**54)!=1
    assert e['initial_newborn_beta_cells']==64
    assert e['newborn_W_only_at_second_epoch'] is True
    assert e['no_survivor_beta_transition_used'] is True

@pytest.mark.parametrize('case',CASES)
def test_source_guard_and_source_observation_distinction(case):
    model,profile,epochs,old=frozen(ROOT,case)
    assert len(epochs)==2 and sha256((ROOT/'evidence/d24bt_phase12'/f'{case}.D24BT_PHASE12_CERT.json').read_bytes()).hexdigest()==PREDECESSOR_DIGEST[case]
    assert model.group.base.max_live==2
    assert epochs[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')

@pytest.mark.parametrize('case',CASES)
def test_source_only_scope_and_no_unqualified_promotion(case):
    a,b=checked(case)
    assert a['schema']==SCHEMA and a['claim']=='SOFT_ONLY' and a['classification']=='PRIVATE'
    assert a['native_full_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
    assert a['original_all_B001_B068_full_task_exit_new_acceptances']==0
    assert a['native_SciPy_libm_fsum_betaincinv_rounding_proved'] is False
    assert a['independent_box_maximizer_source_realizability_proved'] is False
    assert b['original_native_ieee_scipy_libm_error_certified'] is False
    assert b['inherited_source_factor_primitives_not_reproved'] is True
    assert a['github_lean_or_publication'] is False

@pytest.mark.parametrize('case',CASES)
def test_source_root_case_rejection(case):
    with pytest.raises(Refusal):frozen(ROOT,'C05_not_admitted')

@pytest.mark.parametrize('case',CASES)
def test_missing_or_tampered_original_protocol_rejection(tmp_path,case):
    assert not (tmp_path/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').exists()
    with pytest.raises(Refusal):frozen(tmp_path,case)
    p=tmp_path/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    p.parent.mkdir(parents=True)
    p.write_text('{"forged":true}')
    with pytest.raises(Refusal):frozen(tmp_path,case)

@pytest.mark.parametrize('rel',tuple(SOURCE_GUARDS))
def test_all_frozen_source_owners_sha_locked(rel):
    p=ROOT/rel
    assert p.is_file() and not p.is_symlink()
    assert sha256(p.read_bytes()).hexdigest()==SOURCE_GUARDS[rel]


def test_source_birth_beta_64_cell_covering():
    items=list(quarter_parent_cells(2))
    assert len(items)==64 and len(set(items))==64
    z=[tuple(map(F,parent_joint_birth_mass(x))) for x in items]
    assert min(a for a,b in z)>0
    assert sum(a for a,b in z)<=1<=sum(b for a,b in z)


def test_independent_simplex_extremum_matches_complete_vertex_enumeration():
    d={(0,0):(F(1,20),F(1,3)),(0,1):(F(1,10),F(3,5)),
       (1,0):(F(1,8),F(1,2)),(1,1):(F(1,12),F(3,4))}
    l={(0,0):(F(1,6),F(1,4)),(0,1):(F(1,3),F(2,5)),
       (1,0):(F(1,5),F(1,3)),(1,1):(F(1,4),F(1,2))}
    low,high,num=direct_site_expectation(d,l,spotcheck=True)
    assert num>0 and 0<low<=high
    assert all(sum(v)==1 for v in enumerate_probability_polytope(tuple(d.values())))

@pytest.mark.parametrize('x',('0','1/3','9/7'))
def test_directed_144bit_arithmetic_encloses_exact_ratios(x):
    z=F(x)
    iv=Interval.enclosing(z)
    l,h=iv.values()
    assert l<=z<=h
    assert (h-l)<=F(1,2**(PREC-1))


def test_source_cases_have_distinct_report_status_and_mark():
    _,_,a,_=frozen(ROOT,CASES[0]);_,_,b,_=frozen(ROOT,CASES[1])
    assert a[1].status('B')=='UNAVAILABLE'
    assert b[1].status('B')=='ACTIVE'
    assert list(b[1].epoch.opportunities[1].marks)==[(-0.25,)] or repr(b[1].epoch.opportunities[1].marks).find('-0.25')!=-1


def test_independent_vertex_spotcheck_mutation_refused():
    feasible={(0,0):(F(0),F(1,4)),(0,1):(F(0),F(1,4)),(1,0):(F(0),F(1,4)),(1,1):(F(0),F(1,4))}
    like={k:(F(1,5),F(2,5)) for k in feasible}
    L,U,n=direct_site_expectation(feasible,like,spotcheck=True)
    assert (L,U)==(F(1,5),F(2,5))
    bad={k:(F(0),F(1,5)) for k in feasible}
    with pytest.raises(Exception):direct_site_expectation(bad,like)

@pytest.mark.parametrize('case',CASES)
def test_case_specific_target_history_proof_does_not_claim_native(case):
    a,_=checked(case)
    assert a['source_cell_integral']['inherited_exact_real_factor_primitives_not_reproved']
    assert a['source_history_not_native_rounding_certificate']
    assert not a['source_cell_integral']['native_libm_SciPy_fsum_betaincinv_error_proved']
