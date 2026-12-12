"""D24AX scoped tests; model-fixed two-survivor finite-Q2 source law only."""
from __future__ import annotations
import copy,json,hashlib
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
from itertools import product
import pytest
from ffbbp.d24aw_k2_one_survivor import (
 Refusal,source_masks,source_group_weights,quarter_parent_cells,
 conditional_survivor_child_mass, parent_joint_birth_mass,birth_bits,f,admitted_case,
 )
from ffbbp.d24ax_two_survivor_tensor import (
 PARENT_D24AW_SHA,HISTORY,setup,second_tensor,child_beta_contract
)
from tools.verify_d24ax_independent import review

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'evidence/d24ax_two_survivor_tensor'
P=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

@lru_cache(maxsize=2)
def _cert(case):return json.loads((E/(case+'.D24AX_CERT.json')).read_text())

@pytest.mark.parametrize('case',CASES)
def test_scope_and_history(case):
    a=_cert(case)
    assert a['case_id']==case and a['claim']=='SOFT_ONLY' and a['classification']=='PRIVATE'
    assert a['high_fidelity_status']=='NUMERIC_INCONCLUSIVE'
    assert len(a['history_intervals'])==10
    assert a['shared_second_epoch_tensors']==64
    assert len(a['two_survivor_history_refinement'])==1
    assert a['two_survivor_history_refinement'][0]['history']==HISTORY
    for flag in ('one_percent_accuracy_proved','continuous_atomic_full_W_TV_small_proved','full_source_instruction_exact_real_DAG_proved','real_world_operational_permission','github_or_lean_used'):
        assert a[flag] is False
    assert a['new_original_backlog_task_acceptances']==0

@pytest.mark.parametrize('case',CASES)
def test_certified_inherited_count_TV_not_promoted(case):
    a=_cert(case)
    x=Q(a['D24AX_count_TV_upper_exact']);y=Q(a['D24AW_count_TV_upper_exact'])
    assert x==y and Q(0)<x<Q(1) and sum(map(Q,a['finite_q2_count_posterior_exact']))==1
    d=a['two_survivor_history_refinement'][0]
    assert Q(d['lower'])>=Q(d['old_lower']) and Q(d['upper'])<=Q(d['old_upper'])
    assert 0<Q(d['lower'])<=Q(d['upper'])
    assert d['strictly_improved'] is (case==CASES[1])
    assert not (Q(d['raw_lower'])>Q(d['raw_upper']))

@pytest.mark.parametrize('case',CASES)
def test_lineage_pinned(case):
    a=_cert(case)
    assert a['parent_D24AW_SHA256']==PARENT_D24AW_SHA[case]
    p=ROOT/'evidence/d24aw_k2_one_survivor'/(case+'.D24AW_CERT.json')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==PARENT_D24AW_SHA[case]
    assert len(a['all_second_epoch_interval_tensors_sha256'])==64

@pytest.mark.parametrize('case',CASES)
def test_original_source_and_beta_rows(case):
    model,profile,ep,base=setup(P,case)
    assert len(base.field_values)==2
    assert tuple((f(alpha),f(beta),f(model.group.persistence[i])) for i,(alpha,beta) in enumerate(model.group.beta_initial))==((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8)))
    for sites in product((0,1),repeat=2):
      for together in (False,True):
        both=source_masks(base,sites,together,2)
        assert len(both)==1 and both[0][0]==(0,1)
        a,b=both[0][1]
        assert 0<a<=b<1
        out=source_group_weights(base,together,2)
        assert len(out)==2 and sum((x[1] for x in out),Q(0))==sum((f(t) for t in base.group_event_weights),Q(0))


def test_joint_birth_mass_cells_partition_complete():
    cc=list(quarter_parent_cells(2))
    assert len(cc)==len(set(cc))==64
    vv=[parent_joint_birth_mass(c) for c in cc]
    assert 0<sum(x[0] for x in vv)<=1<=sum(x[1] for x in vv)
    assert all(0<l<=u for l,u in vv)

@pytest.mark.parametrize('codes',list(quarter_parent_cells(2))[::7])
def test_conditional_joint_survivor_mass_valid(codes):
    aa=[conditional_survivor_child_mass(codes,bits,(0,1),0) for bits in birth_bits(2)]
    assert len(aa)==16 and all(0<l<=h for l,h in aa)
    assert sum(l for l,h in aa)<=1<=sum(h for l,h in aa)

@pytest.mark.parametrize('case',CASES)
def test_second_tensor_and_manual_contraction(case):
    model,profile,ep,base=setup(P,case)
    v=second_tensor(model,profile,ep[1],base,0,(0,1),(1,0),False)
    assert len(v)==16 and all(0<l<=h for l,h in v)
    codes=((1,0),(3,1))
    lo,hi=child_beta_contract(codes,v)
    brute_lo=sum((conditional_survivor_child_mass(codes,bits,(0,1),0)[0]*v[i][0] for i,bits in enumerate(birth_bits(2))),Q(0))
    brute_hi=sum((conditional_survivor_child_mass(codes,bits,(0,1),0)[1]*v[i][1] for i,bits in enumerate(birth_bits(2))),Q(0))
    assert lo==brute_lo and hi==brute_hi and 0<lo<=hi

@pytest.mark.parametrize('case',CASES)
def test_full_independent_reviewer(case):
    # The reviewer computes all 64 tensors × 16 child cells and 4 full source
    # field-pair contributions independently, not merely the final ratio.
    report=review(_cert(case),P,ROOT)
    assert report['status']=='PASS_SCOPED_TENSOR_CROSSCHECK_AND_EXACT_RATIONAL_COMPOSITION_ONLY'
    assert report['complete_second_epoch_tensors_recomputed']==64
    assert report['all_second_epoch_interval_cells_recomputed']==1024
    assert report['source_field_pairs_fully_recomputed']==4
    assert not report['terminal_count_TV_high_fidelity_proved']

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('flag',('one_percent_accuracy_proved','continuous_atomic_full_W_TV_small_proved','full_source_instruction_exact_real_DAG_proved','real_world_operational_permission','github_or_lean_used'))
def test_forged_strong_claim_refused_before_math(case,flag):
    a=copy.deepcopy(_cert(case));a[flag]=True
    with pytest.raises(Refusal):review(a,P,ROOT)

@pytest.mark.parametrize('case',CASES)
def test_forged_backlog_refused(case):
    a=copy.deepcopy(_cert(case));a['new_original_backlog_task_acceptances']=1
    with pytest.raises(Refusal):review(a,P,ROOT)

@pytest.mark.parametrize('case',CASES)
def test_case_or_parent_forgery_refused(case):
    a=copy.deepcopy(_cert(case));a['case_sha256']='0'*64
    with pytest.raises(Refusal):review(a,P,ROOT)
    a=copy.deepcopy(_cert(case));a['parent_D24AW_SHA256']='0'*64
    with pytest.raises(Refusal):review(a,P,ROOT)

@pytest.mark.parametrize('case',CASES)
def test_missing_tensor_or_history_refused(case):
    a=copy.deepcopy(_cert(case));a['shared_second_epoch_tensors']=63
    with pytest.raises(Refusal):review(a,P,ROOT)
    a=copy.deepcopy(_cert(case));a['two_survivor_history_refinement']=[]
    with pytest.raises(Refusal):review(a,P,ROOT)

@pytest.mark.parametrize('case',CASES)
def test_added_field_refused(case):
    a=copy.deepcopy(_cert(case));a['certified_99_percent_accuracy']=True
    with pytest.raises(Refusal):review(a,P,ROOT)
