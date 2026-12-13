"""D24BJ scope-locked source and refusal tests. Run only on frozen cold overlays."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from hashlib import sha256
import copy,json,math
import pytest
from ffbbp import d24bj_survivor_origin_audit as a
from tools.verify_d24bj_independent import inspect, Reject

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/d24bj_survivor_origin'
CASES=a.CASES


@pytest.mark.parametrize('case,f0,f1,s0,s1',[(c,*z) for c in CASES for z in product((0,1), repeat=4)])
def test_survivor_exact_real_path(case,f0,f1,s0,s1):
    result=a.survivor_path(ROOT,case,f0,f1,s0,s1)
    assert result['initial_weight']==['1/3','1/4']
    assert result['survivor_shapes']==[['5','8'],['9/2','8']]
    assert result['native_float_check_nonrigorous']>0
    low,high=map(F,result['positive_survivor_density'])
    assert 0<low<=high and high-low<F(1,10**22)
    assert 0<min(map(F,result['population_one_parent_denominator']))
    assert result['conditional_beta_density_exact']!=result['prior_beta_density_exact']


@pytest.mark.parametrize('case,f,s0,s1',[(c,*z) for c in CASES for z in product((0,1),repeat=3)])
def test_two_target_two_return_origin_sum(case,f,s0,s1):
    obj=a.two_target_two_mark(ROOT,case,f,s0,s1)
    assert obj['synthetic_not_original_case_data'] is True
    assert obj['synthetic_two_marks']==['-1/4','1/4']
    assert len(obj['conditional_origin_enumerations'])==3
    assert obj['assignments_per_shared_nuisance']==9
    for u in obj['conditional_origin_enumerations']:
        assert u['origin_count']==9
        l,h=map(F,u['sum_nine']);x,y=map(F,u['factorized_three_by_three'])
        assert l<=y and x<=h  # same positive quantity, enclosed two ways
    l,h=map(F,obj['joint_two_sensor_density'])
    assert 0<l<h
    assert abs(float((l+h)/2)-float(obj['native_source_binary64_check_not_certified'])) < 1e-10*float((l+h)/2)  # nonrigorous float diagnostic only


@pytest.mark.parametrize('a_shape,b_shape',[(F(5),F(8)),(F(9,2),F(8))])
@pytest.mark.parametrize('endpoint', [F(0),F(1,16),F(1,9),F(1,4),F(1)])
def test_survivor_beta_cdf_polynomial(a_shape,b_shape,endpoint):
    v=a.beta_cdf(a_shape,b_shape,endpoint)
    assert 0<=v<=1
    assert a.beta_cdf(a_shape,b_shape,F(0))==0
    assert a.beta_cdf(a_shape,b_shape,F(1))==1


def test_source_eta_and_persistence_frozen():
    m,_,_=a.source_inputs(ROOT,CASES[0])
    born,surv,cdf=a.beta_components(m)
    assert born==F(35,32)
    assert surv>0 and surv!=born
    assert a.survival_shapes(m)==((F(5),F(8)),(F(9,2),F(8)))
    assert all(F(row[0])<F(row[1])<F(row[2]) for row in cdf)


@pytest.mark.parametrize('case',CASES)
def test_readonly_independent_replay(case):
    result=inspect(ROOT,EVIDENCE,case)
    assert result['reviewed_survivor_point_paths']==16
    assert result['reviewed_synthetic_two_mark_scenarios']==8
    assert result['origin_assignments_each']==9
    assert result['count_TV_upper_improved'] is False
    assert result['full_source_DAG_proved'] is False


@pytest.mark.parametrize('case',CASES)
def test_witness_reproducible(case):
    obj=a.run(ROOT,case)
    frozen=json.loads((EVIDENCE/(case+'.D24BJ_CERT.json')).read_text())
    assert obj==frozen


def test_reject_invalid_beta_support():
    with pytest.raises(a.Refusal):a.beta_density(F(5),F(8),F(0))
    with pytest.raises(a.Refusal):a.beta_cdf(F(5),F(8),F(-1,2))
    with pytest.raises(a.Refusal):a.beta_cdf(F(9,2),F(8),F(1,2))
    with pytest.raises(a.Refusal):a.beta_density(F(1),F(3,2),F(1,4))


def test_refuse_unregistered_trajectory_or_precision():
    with pytest.raises(a.Refusal):a.survivor_path(ROOT,CASES[0],0,0,0,3)
    with pytest.raises(a.Refusal):a.survivor_path(ROOT,CASES[0],0,0,0,0,101)
    with pytest.raises(a.Refusal):a.two_target_two_mark(ROOT,CASES[0],0,0,5)
    with pytest.raises(a.Refusal):a.source_inputs(ROOT,'INVENTED_CASE')


def test_reject_source_mutation(monkeypatch):
    k='ffbbp/continuous_influence.py'
    monkeypatch.setitem(a.SOURCE_HASHES,k,'0'*64)
    with pytest.raises(a.Refusal):a.source_inputs(ROOT,CASES[0])


def tampered_certificate(tmp_path,mutate):
    for name in CASES:
        z=json.loads((EVIDENCE/(name+'.D24BJ_CERT.json')).read_text())
        if name==CASES[0]:mutate(z)
        (tmp_path/(name+'.D24BJ_CERT.json')).write_text(json.dumps(z))
    return tmp_path


@pytest.mark.parametrize('key,value',[
  ('count_TV_bound_upgraded',True),
  ('full_source_float_rounding_certified',True),
  ('full_continuous_W_TV_certified',True),
  ('full_survivor_Beta_Markov_grid_certified',True),
  ('full_multi_origin_HGCO_runtime_qualified',True),
  ('real_source_rights_or_operational_authority',True),
  ('new_original_B001_B068_full_acceptances',1),
])
def test_forbid_claim_promotion(tmp_path,key,value):
    tampered_certificate(tmp_path,lambda x:x.__setitem__(key,value))
    with pytest.raises(Reject):inspect(ROOT,tmp_path,CASES[0])


def test_forbid_synthetic_as_historical(tmp_path):
    def mutate(x):x['synthetic_two_target_two_return'][0]['synthetic_not_original_case_data']=False
    tampered_certificate(tmp_path,mutate)
    with pytest.raises(Reject):inspect(ROOT,tmp_path,CASES[0])


def test_forbid_origin_loss(tmp_path):
    def mutate(x):x['synthetic_two_target_two_return'][0]['conditional_origin_enumerations'][0]['origin_count']=8
    tampered_certificate(tmp_path,mutate)
    with pytest.raises(Reject):inspect(ROOT,tmp_path,CASES[0])


def test_forbid_duplicate_survivor_path(tmp_path):
    def mutate(x):x['survivor_point_paths'][1]=x['survivor_point_paths'][0]
    tampered_certificate(tmp_path,mutate)
    with pytest.raises(Reject):inspect(ROOT,tmp_path,CASES[0])


def test_forbid_understated_interval(tmp_path):
    def mutate(x):
        d=x['survivor_point_paths'][0]
        d['positive_survivor_density']=['0','0']
    tampered_certificate(tmp_path,mutate)
    with pytest.raises(Reject):inspect(ROOT,tmp_path,CASES[0])


def test_forbid_source_provenance_drop(tmp_path):
    def mutate(x):del x['source_file_sha256']['ffbbp/continuous_influence.py']
    tampered_certificate(tmp_path,mutate)
    with pytest.raises(Reject):inspect(ROOT,tmp_path,CASES[0])
