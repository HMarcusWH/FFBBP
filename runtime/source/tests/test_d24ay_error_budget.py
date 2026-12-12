"""D24AY exact provenance-bound sensitivity algebra / refusals."""
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import json,copy,hashlib
import pytest
from ffbbp.d24ay_error_budget import CASES,Refusal,run,load_parent,analyze_doc,frac
from tools.verify_d24ay_error_budget_independent import check,ReviewRefusal

SRC=Path(__file__).resolve().parents[1]
@pytest.mark.parametrize('case',sorted(CASES))
def test_exact_parent_certificate_and_bound(case):
    v=run(SRC,case);d=load_parent(SRC,case)
    assert F(v['TV_upper_exact'])==F(d['D24AX_count_TV_upper_exact'])
    assert v['active_extremum']['terminal_count']==2
    assert v['active_extremum']['event_probability_endpoint']=='UPPER'
    assert F(v['evidence_lower_exact'])>0
    assert not v['scope_restrictions']['high_fidelity_or_one_percent']

@pytest.mark.parametrize('case',sorted(CASES))
def test_independent_1024_vertex_reviewer(case):
    p=SRC/'evidence/d24ay_error_budget'/f'{case}.ERROR_BUDGET.json'
    assert check(SRC,p)['verified_box_vertices']==1024

@pytest.mark.parametrize('case,dominant',[
  ('C06_B1_unavailable_unscheduled','2_births_two_survive_no_late'),
  ('C08_B1_shift_minus025','1_births_survive_no_late')])
def test_ranked_impact_not_width_alone(case,dominant):
    v=run(SRC,case)
    assert v['ranked_endpoint_flip_diagnostics'][0]['history']==dominant
    assert F(v['ranked_endpoint_flip_diagnostics'][0]['endpoint_flip_effect_exact'])>0
    assert v['scope_restrictions']['endpoint_flip_is_hypothetical_not_certified_error_reduction']

@pytest.mark.parametrize('field', ['one_percent_accuracy_proved','source_factor_instruction_DAG_proved','original_B_tasks_newly_accepted'])
def test_reviewer_rejects_forged_claims(field,tmp_path):
    case=next(iter(CASES))
    data=json.loads((SRC/'evidence/d24ay_error_budget'/f'{case}.ERROR_BUDGET.json').read_text())
    data['scope_restrictions'][field]=True if field!='original_B_tasks_newly_accepted' else 68
    p=tmp_path/'tampered.json';p.write_text(json.dumps(data))
    with pytest.raises(ReviewRefusal):check(SRC,p)

def test_reviewer_rejects_extra_accuracy_flag(tmp_path):
    case=next(iter(CASES));data=run(SRC,case)
    data['one_percent_accuracy_proved']=True
    p=tmp_path/'tampered.json';p.write_text(json.dumps(data))
    with pytest.raises(ReviewRefusal):check(SRC,p)

def test_reviewer_rejects_forged_bound(tmp_path):
    case=next(iter(CASES));data=run(SRC,case)
    data['TV_upper_exact']='1/100'
    p=tmp_path/'tampered.json';p.write_text(json.dumps(data))
    with pytest.raises(ReviewRefusal):check(SRC,p)

def test_reviewer_rejects_false_active_count(tmp_path):
    case=next(iter(CASES));data=run(SRC,case)
    data['active_extremum']['terminal_count']=0
    p=tmp_path/'tampered.json';p.write_text(json.dumps(data))
    with pytest.raises(ReviewRefusal):check(SRC,p)

def test_reviewer_rejects_misranked_history(tmp_path):
    case=next(iter(CASES));data=run(SRC,case)
    data['ranked_endpoint_flip_diagnostics'].reverse()
    p=tmp_path/'tampered.json';p.write_text(json.dumps(data))
    with pytest.raises(ReviewRefusal):check(SRC,p)

@pytest.mark.parametrize('v',['-1/3','1/0','0001','1/00','nan','1.0','1/2/3',''])
def test_noncanonical_exact_fraction_refusal(v):
    with pytest.raises(Refusal):frac(v)

def test_forged_parent_byte_refusal(tmp_path):
    case=next(iter(CASES));d=SRC/'evidence/d24ax_two_survivor_tensor'/f'{case}.D24AX_CERT.json'
    t=tmp_path/'evidence/d24ax_two_survivor_tensor';t.mkdir(parents=True)
    (t/d.name).write_bytes(d.read_bytes()+b' ')
    with pytest.raises(Refusal):load_parent(tmp_path,case)

def test_parent_history_count_mismatch_rejected():
    d=copy.deepcopy(load_parent(SRC,next(iter(CASES))))
    d['history_intervals'][0]['terminal_count']=2
    with pytest.raises(Refusal):analyze_doc(d)

def test_parent_duplicate_history_rejected():
    d=copy.deepcopy(load_parent(SRC,next(iter(CASES))))
    d['history_intervals'][0]['history']=d['history_intervals'][1]['history']
    with pytest.raises(Refusal):analyze_doc(d)

def test_parent_denominator_refusal():
    d=copy.deepcopy(load_parent(SRC,next(iter(CASES))))
    d['history_intervals'][0]['lower_exact']='0/0'
    with pytest.raises(Refusal):analyze_doc(d)

def test_q2_not_normalized_refusal():
    d=copy.deepcopy(load_parent(SRC,next(iter(CASES))))
    d['finite_q2_count_posterior_exact'][0]='0'
    with pytest.raises(Refusal):analyze_doc(d)

def test_accuracy_baseline_not_silently_changed():
    d=copy.deepcopy(load_parent(SRC,next(iter(CASES))))
    d['D24AX_count_TV_upper_exact']='1/100'
    with pytest.raises(Refusal):analyze_doc(d)
