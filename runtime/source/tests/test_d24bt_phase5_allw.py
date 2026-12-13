"""Source-pinned controlled all-W and elementary IEEE shadow validations."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import hashlib,json,math,copy,random
import pytest
from ffbbp.d24bt_phase5_allw_factors import (
 frozen,allw_epoch,allw_spatial,closed_response_box,elementary_rn64_shadow_caps,
 Refusal,CASES,S
)
from ffbbp.d24bt_phase5_witnesses import cases,generate,canonical,TV
from ffbbp.d24bt_phase4_controlled_factors import controlled_epoch,controlled_spatial
from tools.verify_d24bt_phase5_independent import inspect,Refusal as CheckRefusal
ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('case',CASES)
def test_frozen_case_profiles(case):
 m,p,e=frozen(ROOT,case)
 assert e[0].status('A')=='SCHEDULED_MISSING'
 assert e[0].status('B')=='ACTIVE'
 assert e[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')
 assert p.shared_state_probability==0.65
 assert m.group.base.max_live==2

@pytest.mark.parametrize('case',CASES)
def test_all_w_controlled_formula_boxes(case):
 m,p,epochs=frozen(ROOT,case)
 for name,t,world,old in cases():
  cert=allw_epoch(m,p,epochs[t],world)
  point=controlled_epoch(m,p,epochs[t],world)
  assert 0<cert.l<=point.l<=point.h<=cert.h
  if world[0][2]:
   pop,rows=allw_spatial(m,old,world)
   sample,_=controlled_spatial(m,old,world)
   assert 0<pop.l<=sample.l<=sample.h<=pop.h
   assert sum(z.l for z in rows.values())<=S<=sum(z.h for z in rows.values())

@pytest.mark.parametrize('case',CASES)
def test_certificate_reproduces_frozen_evidence(case):
 d=generate(ROOT,case);r=inspect(ROOT,case,d)
 assert len(d['selected_structural_witnesses'])==10
 assert r['status']=='PASS_SCOPED_ONLY'
 assert d['TV_original_Wfree_upper_unchanged']==TV[case]
 assert not d['source_native_beta_ppf_or_child_W_formation_certified']
 recorded=ROOT/'evidence/d24bt_phase5'/f'{case}.D24BT_PHASE5_CERT.json'
 if recorded.is_file():assert recorded.read_bytes()==canonical(d)

@pytest.mark.parametrize('case',CASES)
def test_source_error_and_review_rejections(case):
 d=generate(ROOT,case)
 for key,bad in [('claim','PUBLIC'),('original_source_native_gate','PASS'),
                 ('source_native_beta_ppf_or_child_W_formation_certified',True),
                 ('all_possible_frozen_structural_worlds_covered',True),
                 ('new_original_B001_B068_full_acceptances',1),
                 ('TV_original_Wfree_upper_unchanged','0')]:
  z=copy.deepcopy(d);z[key]=bad
  with pytest.raises(CheckRefusal):inspect(ROOT,case,z)
 z=copy.deepcopy(d)
 z['selected_structural_witnesses'][5]['controlled_all_W_Janossy_lower_exact']='100'
 with pytest.raises(CheckRefusal):inspect(ROOT,case,z)

@pytest.mark.parametrize('case',CASES)
def test_co_timed_mask_and_shared_sign(case):
 m,p,epochs=frozen(ROOT,case)
 d=generate(ROOT,case)
 r=d['selected_structural_witnesses'][1]
 assert r['original_case_sensor_statuses']['B']==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')
 # The original source has different case law, even if source population is identical.
 if case.startswith('C08'):assert len(epochs[1].epoch.opportunities[1].marks)==1
 else:assert len(epochs[1].epoch.opportunities[1].marks)==0

@pytest.mark.parametrize('case',CASES)
def test_uniform_shadow_coefficients(case):
 m,p,_=frozen(ROOT,case)
 c=elementary_rn64_shadow_caps(m,p)
 assert F(c['field_response_two_product_one_sum_shadow_absolute_error_upper_exact'])==F(1,2**51)
 assert F(c['target_return_exponent_shadow_absolute_error_upper_exact'])<=F(1,2**52)
 assert not c['native_math_fsum_certified']
 assert not c['native_inverse_beta_quantile_or_continuous_parent_certified']

@pytest.mark.parametrize('field', [0,1])
def test_response_range_extrema(field):
 m,p,_=frozen(ROOT,CASES[0]);r=closed_response_box(m,field)
 coeff=list(map(F.from_float,m.group.base.field_values[field]))
 expected_l=sum((x for x in coeff if x<0),F(0))
 expected_h=sum((x for x in coeff if x>0),F(0))
 assert F(r.l,S)<=expected_l<=expected_h<=F(r.h,S)

@pytest.mark.parametrize('w', [math.nextafter(0.,math.inf),2.**-1022,2.**-100,0.125,1/3,0.5,0.9,math.nextafter(1.,0.)])
def test_actual_ieee_product_shadow_sample(w):
 # Finite deterministic checks of the *elementary* RN64 product only.
 for coeff in (-1.,0.5,0.75,-0.5,0.25,0.2):
  true=F.from_float(coeff)*F.from_float(w)
  measured=F.from_float(coeff*w)
  assert abs(true-measured)<=F(1,2**53)

@pytest.mark.parametrize('case',CASES)
def test_random_W_pointwise_in_fixed_box(case):
 m,p,epochs=frozen(ROOT,case)
 rng=random.Random(20261026)
 # All-W proof comes from interval arithmetic, NOT these random point checks.
 for name,t,world,old in cases():
  box=allw_epoch(m,p,epochs[t],world)
  for _ in range(2):
   ents=tuple((ident,s,(rng.uniform(.025,.975),rng.uniform(.025,.975))) for ident,s,_ in world[0][2])
   wc=((world[0][0],world[0][1],ents,world[0][3]),world[1])
   r=controlled_epoch(m,p,epochs[t],wc)
   assert box.l<=r.l<=r.h<=box.h

@pytest.mark.parametrize('case',CASES)
def test_invalid_W_box_rejected(case):
 m,p,_=frozen(ROOT,case)
 for invalid in (((F(-1),F(1)),(F(0),F(1))),
                 ((F(0),F(2)),(F(0),F(1))),
                 ((F(1),F(0)),(F(0),F(1)))):
  with pytest.raises(Refusal):closed_response_box(m,0,invalid)

@pytest.mark.parametrize('case',CASES)
def test_source_sha_tamper_refusal(case,tmp_path):
 (tmp_path/'ffbbp').mkdir()
 for name in ['continuous_influence.py','gaussian_group_bridge.py','e7_e3g_selected_gaussian.py','b017_build3g2_spatial_emission.py','d24bt_phase4_controlled_factors.py']:
  (tmp_path/'ffbbp'/name).write_bytes((ROOT/'ffbbp'/name).read_bytes())
 (tmp_path/'ffbbp/d24bt_phase4_controlled_factors.py').write_text('forgery')
 with pytest.raises(Refusal):frozen(tmp_path,case)
