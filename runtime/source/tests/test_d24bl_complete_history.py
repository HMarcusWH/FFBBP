"""Scoped D24BL original observed one-survivor whole-history regression."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
import json,copy
import pytest
from ffbbp.d24bl_complete_survivor import certify,original_factor_bounds,CASES,HISTORY
from ffbbp.d24bk_parent_grid import axis_cell
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from tools.verify_d24bl_independent import verify,Reject,reverse_history

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def certs(tmp_path_factory):
 out=tmp_path_factory.mktemp('d24bl-certs')
 result={}
 for c in CASES:
  v=certify(ROOT,c,8)
  p=out/(c+'.D24BL_CERT.json');p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
  result[c]=(v,p)
 return result

@pytest.fixture(scope='module')
def reviewed(certs):
 return {c:verify(ROOT,p,c) for c,(v,p) in certs.items()}

@pytest.mark.parametrize('case',CASES)
def test_full_integral_enclosure_positive(certs,case):
 v=certs[case][0];r=v['source_conditional_details']
 assert 0<Q(r['lower_exact'])<=Q(r['upper_exact'])
 assert r['grid_n']==8
 assert r['population_history']==HISTORY
 assert v['source_parent_grid']==8

@pytest.mark.parametrize('case',CASES)
def test_all_four_field_pairs_positive(certs,case):
 a=certs[case][0]['source_conditional_details']['field_pairs']
 assert set(a)=={'0,0','0,1','1,0','1,1'}
 assert all(0<Q(p['lo'])<=Q(p['hi']) for p in a.values())
 assert sum((Q(p['lo']) for p in a.values()),Q(0))==Q(certs[case][0]['source_conditional_details']['lower_exact'])
 assert sum((Q(p['hi']) for p in a.values()),Q(0))==Q(certs[case][0]['source_conditional_details']['upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_true_beta_parent_child_mass_one(certs,case):
 d=certs[case][0]['source_conditional_details']
 assert Q(d['beta_only_sum_lower'])<=1<=Q(d['beta_only_sum_upper'])
 assert Q(d['beta_only_sum_lower'])>0

@pytest.mark.parametrize('case',CASES)
def test_posterior_box_exactly_ten_histories(certs,case):
 rows=certs[case][0]['source_history_intervals']
 assert len(rows)==len({a['history'] for a in rows})==10
 assert {a['terminal_count'] for a in rows}=={0,1,2}
 assert all(0<Q(a['lower_exact'])<=Q(a['upper_exact']) for a in rows)

@pytest.mark.parametrize('case',CASES)
def test_parent_observations_and_nine_other_histories_unchanged(certs,case):
 parent=json.loads((ROOT/'evidence/d24bh_factor_dag'/f'{case}.D24BH_CERT.json').read_text())
 old=parent['ten_history_intervals'];cur=certs[case][0]['source_history_intervals']
 assert all(x==y for x,y in zip(old,cur) if x['history']!=HISTORY)
 assert cur[0]['history']==old[0]['history']

@pytest.mark.parametrize('case',CASES)
def test_parent_original_count_comparator_immutable(certs,case):
 parent=json.loads((ROOT/'evidence/d24bh_factor_dag'/f'{case}.D24BH_CERT.json').read_text())
 assert certs[case][0]['original_count_comparator_exact']==parent['q2_posterior_exact']
 assert sum((Q(q) for q in parent['q2_posterior_exact']),Q(0))==1

@pytest.mark.parametrize('case',CASES)
def test_intersection_contained_in_prior_and_new(certs,case):
 v=certs[case][0];new=v['source_conditional_details'];pr=v['inherited_history_interval'];a,b=map(Q,v['intersection'])
 assert max(Q(pr[0]),Q(new['lower_exact']))==a
 assert min(Q(pr[1]),Q(new['upper_exact']))==b
 assert v['strict_source_history_improvement'] is True

@pytest.mark.parametrize('case',CASES)
def test_positive_exact_common_evidence_denominator(certs,case):
 v=certs[case][0];r=v['source_history_intervals'];lo=sum((Q(a['lower_exact']) for a in r),Q(0));hi=sum((Q(a['upper_exact']) for a in r),Q(0))
 assert 0<lo<=hi
 assert lo==Q(v['evidence_lower_exact'])
 assert hi==Q(v['evidence_upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_strictly_smaller_count_tv(certs,case):
 v=certs[case][0]
 assert Q(v['count_TV_upper_exact'])<Q(v['old_count_TV_upper_exact'])
 assert v['count_TV_strictly_improved'] is True
 assert v['active_count']==2 and v['active_endpoint']=='UPPER'

@pytest.mark.parametrize('case',CASES)
def test_scientific_scope_and_unqualified_claims_denied(certs,case):
 v=certs[case][0]
 assert v['classification']=='PRIVATE' and v['claim']=='SOFT_ONLY'
 assert v['original_binary64_instruction_rounding_proved'] is False
 assert v['source_conditional_primitive_assumptions_remain'] is True
 assert v['full_source_instruction_DAG_proved'] is False
 assert v['full_continuous_vs_atomic_W_TV_small_proved'] is False
 assert v['one_percent_posterior_accuracy_proved'] is False
 assert v['real_world_source_security_or_legal_authority'] is False
 assert v['new_original_B001_B068_full_task_acceptances']==0
 assert v['github_or_lean_used'] is False

@pytest.mark.parametrize('case',CASES)
def test_beta_cell_inherited_grid_conservation(case):
 for ax in (0,1):
  lower=upper=Q(0)
  for i in range(8):
   for j in (0,1):
    vals=list(map(Q,axis_cell(ax,8,i,j)['integrated_joint']))
    assert 0<=vals[0]<=vals[1]
    lower+=vals[0];upper+=vals[1]
  assert 0<lower<=1<=upper

@pytest.mark.parametrize('case',CASES)
def test_independent_reviewer_encloses_same_full_source_history(reviewed,certs,case):
 r=reviewed[case];v=certs[case][0]['source_conditional_details']
 assert Q(v['lower_exact'])<=Q(r['independent_complete_history_lower_exact'])
 assert Q(r['independent_complete_history_upper_exact'])<=Q(v['upper_exact'])
 assert r['independent_full_box_vertices_evaluated']==1024
 assert r['source_factor_inherited_primitive_assumptions_remain'] is True

@pytest.mark.parametrize('case',CASES)
def test_independent_tv_parity(reviewed,certs,case):
 assert reviewed[case]['count_TV_upper_exact']==certs[case][0]['count_TV_upper_exact']
 assert reviewed[case]['count_TV_new_vs_old_strict'] is True

@pytest.mark.parametrize('case',CASES)
def test_admitted_source_shapes_and_observed_status(case):
 m,p,ep=source_inputs(ROOT,case)
 assert len(ep)==2 and m.group.base.max_live==2
 assert m.group.base.max_ever_born==2
 assert case in CASES

@pytest.mark.parametrize('case',CASES)
def test_unauthorized_grid_refused(case):
 with pytest.raises(Exception):original_factor_bounds(ROOT,case,16)
 with pytest.raises(Exception):certify(ROOT,case,2)

@pytest.mark.parametrize('case',CASES)
def test_unknown_case_refused(case):
 with pytest.raises(Exception):certify(ROOT,case+'__forged',8)

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('field',[
    'full_source_instruction_DAG_proved','original_binary64_instruction_rounding_proved',
    'full_continuous_vs_atomic_W_TV_small_proved','one_percent_posterior_accuracy_proved',
    'real_world_source_security_or_legal_authority','github_or_lean_used'
])
def test_claim_forgery_refused(certs,tmp_path,case,field):
 v=copy.deepcopy(certs[case][0]);v[field]=True
 p=tmp_path/'forged.json';p.write_text(json.dumps(v))
 with pytest.raises(Reject):verify(ROOT,p,case)

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('field,val',[
 ('claim','OPERATIONAL'),('classification','PUBLIC'),('source_parent_grid',16),
 ('source_conditional_primitive_assumptions_remain',False),
 ('new_original_B001_B068_full_task_acceptances',1),
 ('parent_D24BH_cert_sha256','0'*64),('parent_D24BK_cert_sha256','0'*64)
])
def test_source_or_task_scope_forgery_refused(certs,tmp_path,case,field,val):
 v=copy.deepcopy(certs[case][0]);v[field]=val
 p=tmp_path/'forged.json';p.write_text(json.dumps(v))
 with pytest.raises(Reject):verify(ROOT,p,case)

@pytest.mark.parametrize('case',CASES)
def test_nine_other_history_values_tamper_refused(certs,tmp_path,case):
 v=copy.deepcopy(certs[case][0]);v['source_history_intervals'][0]['lower_exact']='0'
 p=tmp_path/'forged.json';p.write_text(json.dumps(v))
 with pytest.raises(Reject):verify(ROOT,p,case)

@pytest.mark.parametrize('case',CASES)
def test_forged_smaller_error_ceiling_refused(certs,tmp_path,case):
 v=copy.deepcopy(certs[case][0]);v['count_TV_upper_exact']='0'
 p=tmp_path/'forged.json';p.write_text(json.dumps(v))
 with pytest.raises(Reject):verify(ROOT,p,case)

@pytest.mark.parametrize('case',CASES)
def test_forged_history_mass_refused(certs,tmp_path,case):
 v=copy.deepcopy(certs[case][0]);v['source_conditional_details']['upper_exact']='0'
 p=tmp_path/'forged.json';p.write_text(json.dumps(v))
 with pytest.raises(Reject):verify(ROOT,p,case)
