"""Adversarial, source-locked, rational pointwise, scope-preserving phase4 tests."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import copy,random,tempfile,json
import pytest
from ffbbp.d24bt_phase4_controlled_factors import (
 I,S,Refusal,CASES,q,pi_interval,exp_rational,exp_interval,
 sqrt_interval,gaussian_scalar,controlled_epoch,controlled_spatial,fixed_model
)
from ffbbp.d24bt_phase4_witnesses import generate,cases,canonical,TV
from tools.verify_d24bt_phase4_independent import inspect,Refusal as ReviewerRefusal

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('case',CASES)
def test_original_case_source_and_status(case):
 model,p,epochs=fixed_model(ROOT,case)
 assert epochs[0].status('A')=='SCHEDULED_MISSING'
 assert epochs[0].status('B')=='ACTIVE'
 assert epochs[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')
 assert len(epochs[1].epoch.opportunities[1].marks)==(0 if case.startswith('C06') else 1)
 assert model.group.base.site_count==2

@pytest.mark.parametrize('case',CASES)
def test_fresh_source_case_reconstruction_and_independent_review(case):
 d=generate(ROOT,case);r=inspect(ROOT,case,d)
 assert d['witness_count']==10 and d['joint_spatial_witnesses']==8
 assert r['status']=='PASS_SCOPED_ONLY'
 assert r['witnesses_checked']==10 and r['spatial_witnesses_checked']==8
 assert F(r['max_Janossy_interval_width_exact'])<F(1,2**120)
 assert F(r['max_spatial_interval_width_exact'])<F(1,2**120)
 assert d['original_Wfree_count_TV_upper_unchanged']==TV[case]
 assert not d['native_libm_error_bound_proved']

@pytest.mark.parametrize('case',CASES)
def test_original_cases_immutable_certificate_outputs(case):
 import hashlib
 from ffbbp.d24bt_phase4_witnesses import canonical
 recorded=ROOT/'evidence/d24bt_phase4'/f'{case}.D24BT_PHASE4_CERT.json'
 if not recorded.exists():pytest.skip('not yet generated staged evidence')
 assert recorded.read_bytes()==canonical(generate(ROOT,case))

@pytest.mark.parametrize('case',CASES)
def test_tampered_claims_are_rejected(case):
 d=generate(ROOT,case)
 for key,bad in [('native_libm_error_bound_proved',True),
                 ('source_factors_uniformly_enclosed_over_all_W',True),
                 ('original_native_history_numeric_gate','CERTIFIED'),
                 ('original_Wfree_count_TV_upper_unchanged','0'),
                 ('claim','PUBLIC')]:
  forged=copy.deepcopy(d);forged[key]=bad
  with pytest.raises(ReviewerRefusal):inspect(ROOT,case,forged)

@pytest.mark.parametrize('case',CASES)
def test_forged_witnesses_are_rejected(case):
 d=generate(ROOT,case)
 for edit in ('name','value','status'):
  forged=copy.deepcopy(d)
  if edit=='name':forged['witnesses'][3]['key']='WRONG'
  elif edit=='value':forged['witnesses'][7]['co_timed_Janossy_exact_real_interval']=['0','0']
  else:forged['witnesses'][1]['selected_source_statuses']['B']='ACTIVE' if case.startswith('C06') else 'UNAVAILABLE'
  with pytest.raises(ReviewerRefusal):inspect(ROOT,case,forged)

@pytest.mark.parametrize('case',CASES)
def test_spatial_probabilities_normalize_under_interval(case):
 model,pr,epochs=fixed_model(ROOT,case)
 for name,t,world,old in cases():
  if len(world[0][2])>0:
   p,allrows=controlled_spatial(model,old,world)
   assert len(allrows)==2**len(world[0][2])
   assert p.l>0 and p.h<=S
   assert sum(z.l for z in allrows.values())<=S<=sum(z.h for z in allrows.values())

@pytest.mark.parametrize('case',CASES)
def test_co_timed_law_positive(case):
 model,pr,epochs=fixed_model(ROOT,case)
 for name,t,world,old in cases():
  interval=controlled_epoch(model,pr,epochs[t],world)
  assert 0<interval.l<=interval.h

@pytest.mark.parametrize('x',[-32,-17,-10,-1,-F(1,7),0,F(1,7),1,10,17,32])
def test_exponential_domain_and_reciprocal_overlap(x):
 a=exp_rational(F(x));b=exp_rational(F(-x));prod=a*b
 assert prod.l<=S<=prod.h
 assert 0<a.l<=a.h

@pytest.mark.parametrize('qv',[F(1,3),F(2,5),F(13,8),F(78,11),F(111,17)])
def test_interval_integer_arithmetic_encloses_exact_rational(qv):
 v=I.exact(qv);assert F(v.l,S)<=qv<=F(v.h,S)
 x,y=I.exact(F(11,7)),I.exact(-F(3,17))
 s=x+y;p=x*y
 assert F(s.l,S)<=F(11,7)-F(3,17)<=F(s.h,S)
 assert F(p.l,S)<=-F(33,119)<=F(p.h,S)
 z=x.divide(I.exact(F(8,13)))
 assert F(z.l,S)<=F(143,56)<=F(z.h,S)

@pytest.mark.parametrize('v',[F(1,100),F(1,2),F(5),F(22,7),F(99999,100)])
def test_integer_sqrt_exact_square_bracket(v):
 iv=I.exact(v*v);s=sqrt_interval(iv)
 assert F(s.l,S)<=v<=F(s.h,S)

def test_pi_and_gaussian_bound_and_negative_inputs():
 lo,hi=pi_interval().rational()
 assert F(3)<lo<hi<F(22,7)
 z=gaussian_scalar(-F(1,4),F(1,3),F(1,5))
 assert z.l>0 and z.h>z.l
 with pytest.raises(Refusal):gaussian_scalar(F(0),F(0),F(-1,2))
 with pytest.raises(Refusal):exp_rational(F(33))
 with pytest.raises(Refusal):I.exact(0).divide(I.exact(0))
 with pytest.raises(Refusal):sqrt_interval(I.exact(0))
 with pytest.raises(Refusal):q(True)

@pytest.mark.parametrize('case',CASES)
def test_source_lock_refuses_changed_or_symlinked_code(case,tmp_path):
 (tmp_path/'ffbbp').mkdir()
 for name in ['continuous_influence.py','gaussian_group_bridge.py','e7_e3g_selected_gaussian.py','b017_build3g2_spatial_emission.py']:
  (tmp_path/'ffbbp'/name).write_bytes((ROOT/'ffbbp'/name).read_bytes())
 (tmp_path/'ffbbp'/'continuous_influence.py').write_bytes(b'changed original')
 with pytest.raises(Refusal):fixed_model(tmp_path,case)
 (tmp_path/'ffbbp'/'continuous_influence.py').unlink()
 (tmp_path/'ffbbp'/'continuous_influence.py').symlink_to(ROOT/'ffbbp'/'continuous_influence.py')
 with pytest.raises(Refusal):fixed_model(tmp_path,case)
