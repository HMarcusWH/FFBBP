"""D24AW k2 s1 frozen B017 source-conditioned proof and adversarial checks."""
from __future__ import annotations
import copy,hashlib,json
from fractions import Fraction as R
from pathlib import Path
import pytest
from ffbbp.d24aw_k2_one_survivor import (
    CASES,PROTOCOL_SHA,Refusal,source_masks,source_group_weights,
    quarter_parent_cells,parent_joint_birth_mass,conditional_survivor_child_mass
)
from tools.verify_d24aw_independent import review,Rejected

BASE=Path(__file__).resolve().parents[1]
P=BASE/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
E=BASE/'evidence/d24aw_k2_one_survivor'
def get(case):return json.loads((E/(case+'.D24AW_CERT.json')).read_text())

@pytest.mark.parametrize('case',CASES)
def test_independent_review_byte_identical(case):
 c=get(case)
 result=review(c,P,BASE)
 byte=(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
 assert byte==(E/(case+'.INDEPENDENT_REVIEW.json')).read_bytes()

@pytest.mark.parametrize('case',CASES)
def test_original_source_identity_and_no_promotion(case):
 c=get(case)
 assert c['protocol_sha256']==PROTOCOL_SHA
 assert hashlib.sha256(P.read_bytes()).hexdigest()==PROTOCOL_SHA
 assert c['classification']=='PRIVATE' and c['claim']=='SOFT_ONLY'
 assert c['high_fidelity_status']=='NUMERIC_INCONCLUSIVE'
 assert not c['one_percent_terminal_count_accuracy_proved']
 assert not c['full_source_instruction_exact_real_DAG_certified']
 assert not c['GitHub_or_Lean_used']
 assert c['B001_B068_new_full_task_acceptances']==0

@pytest.mark.parametrize('case',CASES)
def test_valid_complete_history_and_s2_unfinished(case):
 c=get(case)
 assert len(c['history_intervals'])==10
 assert len({h['history'] for h in c['history_intervals']})==10
 assert sum(map(R,c['finite_q2_count_posterior_exact']))==1
 assert c['k2_two_survivor_refinement_status']=='OPEN_NOT_EXECUTED'
 assert set(c['k2_history_details'])=={'2_births_one_survive_no_late'}
 assert all(h['k2_parent_quarter_checked'] is (h['history']=='2_births_one_survive_no_late') for h in c['history_intervals'])

@pytest.mark.parametrize('case',CASES)
def test_tv_improves_without_bound_promotion(case):
 c=get(case)
 assert R(c['D24AW_count_TV_upper_exact'])<R(c['D24AV_count_TV_upper_exact'])
 assert 0<R(c['D24AW_count_TV_upper_exact'])<1
 assert c['strictly_tightened_k2_histories']==1

@pytest.mark.parametrize('sites',[(0,0),(0,1),(1,0),(1,1)])
@pytest.mark.parametrize('together',[False,True])
def test_original_source_k2_identity_mask_partitions(sites,together):
 from ffbbp.b017_build3_source_bounds import admitted_case
 _,model,_,_=admitted_case(P,CASES[0]);base=model.group.base
 r=source_masks(base,sites,together,1)
 assert {ids for ids,_ in r}=={(0,),(1,)}
 assert all(0<x[0]<=x[1]<1 for _,x in r)
 r2=source_masks(base,sites,together,2)
 assert r2[0][0]==(0,1)
 assert r[0][0]!=(0,1)

@pytest.mark.parametrize('g0',[False,True])
def test_original_source_single_survivor_group_weights(g0):
 from ffbbp.b017_build3_source_bounds import admitted_case
 _,model,_,_=admitted_case(P,CASES[0]);base=model.group.base
 weight=source_group_weights(base,g0,1)
 assert len(weight)==1 and weight[0][0] is False and weight[0][1]>0


def test_every_parent_cell_has_source_mass_and_persistence():
 cells=list(quarter_parent_cells(2))
 assert len(cells)==64
 assert all(len(cell)==2 for cell in cells)
 q=[parent_joint_birth_mass(code) for code in cells]
 assert all(0<x[0]<=x[1] for x in q)
 assert sum(x[0] for x in q)<=1<=sum(x[1] for x in q)
 x=conditional_survivor_child_mass(cells[0],(0,0),(0,),0)
 assert 0<x[0]<=x[1]<1

@pytest.mark.parametrize('case',CASES)
def test_forged_hi_fidelity_rejected(case):
 c=get(case);c['one_percent_terminal_count_accuracy_proved']=True
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_unfinished_s2_rejected(case):
 c=get(case);c['k2_two_survivor_refinement_status']='PASS'
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_task_acceptance_rejected(case):
 c=get(case);c['B001_B068_new_full_task_acceptances']=1
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_field_pair_rejected(case):
 c=get(case);c['k2_history_details']['2_births_one_survive_no_late']['field_pairs']['0,0']['hi']='0'
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_posterior_denominator_rejected(case):
 c=get(case);c['continuous_evidence_lower_exact']='0'
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_improvement_rejected(case):
 c=get(case);c['D24AW_count_TV_upper_exact']='0'
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_other_history_rejected(case):
 c=get(case);c['history_intervals'][0]['lower_exact']='0'
 with pytest.raises(Rejected):review(c,P,BASE)

@pytest.mark.parametrize('case',CASES)
def test_forged_parent_sha_rejected(case):
 c=get(case);c['parent_D24AV_certificate_sha256']='0'*64
 with pytest.raises(Rejected):review(c,P,BASE)


def test_wrong_survivor_count_is_rejected():
 from ffbbp.b017_build3_source_bounds import admitted_case
 _,model,_,_=admitted_case(P,CASES[0]);base=model.group.base
 with pytest.raises(Refusal):source_masks(base,(0,1),False,3)
 with pytest.raises(Refusal):source_masks(base,(0,),False,1)
