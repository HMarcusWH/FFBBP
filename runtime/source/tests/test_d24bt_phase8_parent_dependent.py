"""D24BT Phase8 exact-source cell stratification regression / claim firewall."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from itertools import product
import json,random
import pytest
import ffbbp.d24bt_phase8_parent_dependent_cells as p8
from tools.verify_d24bt_phase8_independent import dual_min,dual_max,Directed
from ffbbp.d24bt_phase7_two_survivor_measure import _n2_path
from ffbbp.d24bt_phase5_allw_factors import frozen
from ffbbp.d24bt_phase6_structural_catalog import full_structural_paths
from ffbbp.d24av_survivor_parent_quarter import conditional_survivor_child_mass,parent_joint_birth_mass

ROOT=Path(__file__).resolve().parent.parent

@pytest.mark.parametrize('case',p8.CASES)
def test_source_cases_preserved(case):
    cert=p8.root_check(ROOT,case)
    m,p,epochs=frozen(ROOT,case)
    assert len(epochs)==2 and cert['factor_Janossy_signatures']==84
    assert epochs[0].status('A')=='SCHEDULED_MISSING'
    assert epochs[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')
    assert sum((p8.q(x) for x in m.group.base.group_event_weights),F(0))==F(2**54+1,2**54)


def test_original_full_structural_path_support_and_field_pairs():
    m,_,_=frozen(ROOT,p8.CASES[0]);initial,all_paths=full_structural_paths(m)
    assert len(initial)==74 and len(all_paths)==6052
    survivors=[(o,n) for o,n in all_paths if _n2_path(o,n)]
    assert len(survivors)==4096
    selected=p8.selected_paths(survivors)
    assert len(selected)==4
    assert sorted(selected)==sorted(product((0,1),repeat=2))
    for old,new in selected.values():
        assert len(old[0][3])==1 and len(new[0][3])==2


def test_precise_grid_and_caps():
    assert len(p8.PARENT_CODES)==64
    assert len(set(p8.PARENT_CODES))==64
    assert len(p8.CHILD_CODES)==16
    assert len(set(p8.CHILD_CODES))==16
    assert p8.FULL_PATH_CAP==4096
    assert p8.FULL_PATH_CAP*p8.MAX_PARENT_CELLS*p8.MAX_CHILD_CELLS==4194304
    assert p8.MAX_FACTOR_BOX_EVALUATIONS==8192
    assert p8.MAX_SIMPLEX_SOLVES==32768


@pytest.mark.parametrize('pcode',p8.PARENT_CODES[::9])
def test_parent_dependent_Beta_probability_partition(pcode):
    lo,hi=parent_joint_birth_mass(pcode)
    assert 0<lo<=hi<1
    cond=[conditional_survivor_child_mass(pcode,c,(0,1),0) for c in p8.CHILD_CODES]
    assert sum((x for x,y in cond),F(0))<=1<=sum((y for x,y in cond),F(0))
    assert all(0<l<=u<1 for l,u in cond)


def test_full_birth_parent_partition_normalizes():
    vals=[parent_joint_birth_mass(p) for p in p8.PARENT_CODES]
    assert sum((v[0] for v in vals),F(0))<=1<=sum((v[1] for v in vals),F(0))


def test_exact_LP_primal_dual_randomized():
    rng=random.Random(20261026)
    for _ in range(150):
        vals=[F(rng.randrange(3,300),17) for i in range(16)]
        probs=[]
        for i in range(16):
            l=F(rng.randrange(0,6),256)
            u=l+F(40,256)
            probs.append((l,u))
        assert sum((l for l,u in probs),F(0))<1<sum((u for l,u in probs),F(0))
        assert p8.simplex_opt(probs,vals,False)==dual_min(probs,vals)
        assert p8.simplex_opt(probs,vals,True)==dual_max(probs,vals)


def test_reviewer_binds_unit_mass_not_independent_midpoints():
    bounds=[(F(1,32),F(3,32)) for i in range(16)]
    values=[F(i+2,7) for i in range(16)]
    assert dual_min(bounds,values)<=dual_max(bounds,values)
    assert dual_max(bounds,values)!=sum(((l+u)/2*v for (l,u),v in zip(bounds,values)),F(0))


@pytest.mark.parametrize('mutate',('negative','unfeasible','wronglen'))
def test_simplex_fail_closed(mutate):
    bounds=[(F(0),F(1)) for _ in range(16)]
    vals=[F(i) for i in range(16)]
    if mutate=='negative':vals[0]=F(-1)
    if mutate=='unfeasible':bounds=[(F(0),F(1,32)) for _ in range(16)]
    if mutate=='wronglen':bounds=bounds[:-1]
    with pytest.raises(p8.Refusal):p8.simplex_opt(bounds,vals,True)


def test_invalid_directed_interval_refusal():
    with pytest.raises(p8.Refusal):Directed(-1,0)
    with pytest.raises(p8.Refusal):Directed(2,1)


@pytest.mark.parametrize('case',p8.CASES)
def test_frozen_producer_certificate_counts_and_bound_inclusion(case):
    path=ROOT/'evidence/d24bt_phase8'/(case+'.D24BT_PHASE8_FULL_K2_CERT.json')
    r=json.loads(path.read_text())
    assert r['classification']=='PRIVATE' and r['claim']=='SOFT_ONLY'
    assert r['source_native_numeric_gate']=='NUMERIC_INCONCLUSIVE'
    assert r['new_full_parent_CDF_grid_integrated_paths']==4096
    assert r['total_conceptual_parent_child_path_cells']==4194304
    assert r['source_factor_enclosure_evaluations']==8192
    assert r['source_Beta_probability_simplex_solutions']==32768
    assert r['number_paths_strictly_tightened_lower']==4096
    assert r['number_paths_strictly_tightened_upper']==4096
    assert r['native_math_fsum_libm_lgamma_betaincinv_numeric_error_proved'] is False
    assert r['full_original_ten_history_joint_posterior_certified'] is False
    a=r['Phase7_all_W_mass'];b=r['Phase8_full_path_cell_integrated_mass']
    c=r['Phase8_intersection_with_inherited_Phase1']
    get=lambda o:(F(o['lower_exact']),F(o['upper_exact']))
    al,au=get(a);bl,bu=get(b);cl,cu=get(c)
    assert 0<al<bl<=cl<=cu<=bu<au
    assert set(r['field_pair_contributions'])=={'0,0','0,1','1,0','1,1'}
    assert all(v['path_count']==1024 for v in r['field_pair_contributions'].values())
    assert sum((F(v['mass']['lower_exact']) for v in r['field_pair_contributions'].values()),F(0))==bl
    assert sum((F(v['mass']['upper_exact']) for v in r['field_pair_contributions'].values()),F(0))==bu
    assert r['source_Wfree_count_TV_ceilings_unchanged']==(
      '0.14050131440316804' if case.startswith('C06') else '0.2997277341396577')
    assert r['original_B001_B068_full_exits_newly_accepted']==0


@pytest.mark.parametrize('case',p8.CASES)
def test_frozen_independent_review_includes_producer(case):
    path=ROOT/'evidence/d24bt_phase8'/(case+'.D24BT_PHASE8_INDEPENDENT_REVIEW.json')
    r=json.loads(path.read_text())
    assert r['status']=='PASS_SCOPED_ONLY'
    assert r['reviewed_original_discrete_paths']==4096
    assert r['independent_rational_LP_dual_child_probability_optimization']
    assert r['producer_interval_contains_independent_directed_review']
    assert not r['native_libm_fsum_betaincinv_certified']


def test_selected_path_must_not_alias_all_structures():
    assert p8.MAX_SELECTED_PATHS==4
    with pytest.raises(p8.Refusal):p8.selected_paths([])


def test_tampered_parent_identity_fails():
    # The original source status and ancestor proof hashes are verified
    # independently of the new manifest's hashes.
    import tempfile,shutil
    original=ROOT/'ffbbp/d24bt_phase7_two_survivor_measure.py'
    with tempfile.TemporaryDirectory() as t:
        bogus=Path(t)
        for rel in p8.SOURCE_GUARDS:
            target=bogus/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes((ROOT/rel).read_bytes())
        changed=bogus/'ffbbp/d24bt_phase7_two_survivor_measure.py'
        changed.write_bytes(changed.read_bytes()+b'\n# tamper\n')
        with pytest.raises(p8.Refusal):p8.check_guards(bogus)
