"""D24AQ scope, factual source geometry, and hostile-input regression."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from fractions import Fraction as F
import pytest
from ffbbp.d24aq_pointwise_integrand import exact, independent_population_prob, Refusal as ExprRefusal
from ffbbp.b017_build3_source_bounds import admitted_case
from scripts.run_d24aq_pointwise import compute
from tools.verify_d24aq_pointwise import verify, Refusal as ReviewRefusal
from tools.d24aq_exact_beta_shapes import exact_shapes, Refusal as ShapeRefusal

ROOT=Path('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json')
DATA=Path('evidence/d24aq_continuous_beta_pointwise/D24AQ_C06_C08_ORIGINAL_SOURCE_POINTWISE_WITNESS.json')
BETA=Path('evidence/d24aq_continuous_beta_pointwise/D24AQ_SOURCE_BETA_SHAPES.json')

@pytest.fixture(scope='module')
def witness():return json.loads(DATA.read_text())

def test_frozen_cases_complete(witness):
 assert {c['case_id'] for c in witness['cases']}=={'C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'}
 assert all(len(c['samples'])==20 for c in witness['cases'])
 assert sum(len(c['samples']) for c in witness['cases'])==40
 assert all(c['history_classes_tested']==10 for c in witness['cases'])
 assert all(c['event_classes_seen']==['MERGE','SPLIT','STAY'] for c in witness['cases'])

def test_exact_parent_conditional_shapes():
 shapes=exact_shapes(ROOT)
 assert shapes==json.loads(BETA.read_text())
 assert [(x['survivor_shape_sum_exact'],x['survivor_variance_max_exact']) for x in shapes['rows']]==[('13','1/56'),('25/2','1/54')]
 assert [(x['survivor_mean_min_exact'],x['survivor_mean_max_exact']) for x in shapes['rows']]==[('2/13','11/13'),('1/5','21/25')]

def test_replay_byte_identity(tmp_path):
 # This is a replay of all source-selected and off-quadrature parent-child paths.
 anew=compute(ROOT)
 raw=json.dumps(anew,indent=2,sort_keys=True)+'\n'
 assert raw==DATA.read_text()

def test_independent_source_reviewer_accepts_all_40():
 result=verify(DATA,ROOT)
 assert result['sample_count']==40
 assert result['full_continuous_beta_error_certified'] is False
 assert result['shared_nuisance_nonfactorization_witness']!='0'

def test_source_coefficient_dyadic_not_decimal_0_1():
 assert exact(.1)!=exact(1)/10
 with pytest.raises(ExprRefusal):exact(float('nan'))
 with pytest.raises(ExprRefusal):exact(True)

def test_model_digests_and_status_distinctions():
 for label in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):
  c,m,p,e=admitted_case(ROOT,label)
  assert e[0].status('A')=='SCHEDULED_MISSING'
  assert e[0].status('B')=='ACTIVE'
  assert e[1].status('A')=='ACTIVE'
  assert e[1].status('B')==('UNAVAILABLE' if 'C06' in label else 'ACTIVE')
  assert len(e[1].epoch.opportunities[1].marks)==(0 if 'C06' in label else 1)
  assert m.model_digest=='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'

def test_population_normalizes_for_three_first_world_sizes():
 from ffbbp.e7_e3g_population_quadrature import transition_row
 from mpmath import mp
 c,m,p,e=admitted_case(ROOT,'C06_B1_unavailable_unscheduled')
 b=m.group.base
 for n in (0,1,2):
  old=next(w for w,prob in transition_row(m,None,1) if len(w[0][2])==n)
  kept=tuple(i for i,s,w in old[0][2]);pop,row=independent_population_prob(b,old,kept,0)
  assert abs(mp.fsum(row.values())-1)<mp.mpf('1e-13')

def _tamper(tmp_path,witness,mutator):
 obj=copy.deepcopy(witness)
 mutator(obj)
 p=tmp_path/'tampered.json'
 p.write_text(json.dumps(obj,sort_keys=True)+'\n')
 with pytest.raises((ReviewRefusal,ValueError)):verify(p,ROOT)

@pytest.mark.parametrize('tamper',[ 
 lambda w:w.update(claim='OPERATIONAL'),
 lambda w:w.update(source_continuous_integration_certified=True),
 lambda w:w['cases'][0]['samples'].pop(),
 lambda w:w['cases'][0]['samples'][1].update(history=w['cases'][0]['samples'][0]['history'],variant=w['cases'][0]['samples'][0]['variant']),
 lambda w:w['cases'][1]['samples'][0]['epoch1_nuisance']['per_sign_joint'][0]['sensor_likelihoods'].pop('B'),
 lambda w:w['cases'][1]['samples'][2]['world1']['entities'][0]['weights_binary64_hex'].__setitem__(0,'0x1.1000000000000p+1'),
 lambda w:w['cases'][1]['samples'][2]['epoch1']['beta_shapes'].__setitem__(0,[0,0,'22','2','BIRTH']),
 lambda w:w['cases'][0]['samples'][0]['source_factors_binary64_hex'].__setitem__('T0','0x1.0000000000000p-9'),
 lambda w:w['source_anchors_sha256'].__setitem__('ffbbp/continuous_influence.py','0'*64),
 lambda w:w['cases'][1].update(inherited_exact_real_evidence_floor_fraction='0'),
 lambda w:w['cases'][1]['samples'][2]['epoch1_inherited_fixedW_Janossy_interval'].__setitem__('true_fixed_binary_W_density_upper_exact','0'),
])
def test_hostile_claims_and_semantic_forgery_refused(tmp_path,witness,tamper):
 _tamper(tmp_path,witness,tamper)

def test_optimized_python_refusal_persists(tmp_path,witness):
 p=tmp_path/'forged.json';w=copy.deepcopy(witness)
 w['cases'][1]['samples'][0]['epoch1_nuisance']['per_sign_joint'][0]['sign']=1
 p.write_text(json.dumps(w))
 cmd=[sys.executable,'-O','tools/verify_d24aq_pointwise.py','--witness',str(p),'--output',str(tmp_path/'ref.json')]
 env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='.')
 result=subprocess.run(cmd,env=env,capture_output=True,text=True)
 assert result.returncode!=0
 assert 'Refusal' in result.stderr

def test_shape_refusal_on_altered_original_source_bytes(tmp_path):
 raw=json.loads(ROOT.read_text());raw['cases'][0]['model']['group']['persistence'][0]=10
 p=tmp_path/'altered.json';p.write_text(json.dumps(raw))
 with pytest.raises(ShapeRefusal):exact_shapes(p)

def test_source_nuisance_product_prohibited():
 from mpmath import mp
 row=json.loads(DATA.read_text())['cases'][1]['samples'][3]['epoch1_nuisance']['per_sign_joint']
 weights=(mp.mpf('.35'),mp.mpf('.325'),mp.mpf('.325'))
 correct=mp.fsum(w*mp.mpf(s['likelihood_given_sign']) for w,s in zip(weights,row))
 A=mp.fsum(w*mp.mpf(s['sensor_likelihoods']['A']) for w,s in zip(weights,row))
 B=mp.fsum(w*mp.mpf(s['sensor_likelihoods']['B']) for w,s in zip(weights,row))
 assert abs(correct-A*B)>mp.mpf('1e-9')


def test_80_source_real_conditional_Janossy_intervals(witness):
    from fractions import Fraction as Q
    allrows=[r for c in witness['cases'] for r in c['samples']]
    assert len(allrows)==40
    for r in allrows:
        for t in (0,1):
            interval=r[f'epoch{t}_inherited_fixedW_Janossy_interval']
            lo=Q(interval['true_fixed_binary_W_density_lower_exact'])
            hi=Q(interval['true_fixed_binary_W_density_upper_exact'])
            assert 0<lo<=hi
            assert interval['source_absolute_error_upper_display']>=0
    assert sum(len([r[f'epoch{t}_inherited_fixedW_Janossy_interval'] for t in (0,1)]) for r in allrows)==80
