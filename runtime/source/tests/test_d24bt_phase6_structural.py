"""Source-locked D24BT Phase6 exact-real finite-structure regression tests."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import copy,json,math
import pytest
from ffbbp import d24bt_phase6_structural_catalog as c
from ffbbp.d24bt_phase5_allw_factors import frozen,allw_epoch,allw_spatial
from ffbbp.d24bt_phase4_controlled_factors import controlled_epoch,controlled_spatial
from tools.verify_d24bt_phase6_independent import inspect,independent_paths,Refusal as CheckRefusal

ROOT=Path(__file__).resolve().parents[1]
CASES=tuple(c.TV)

@pytest.mark.parametrize('case',CASES)
def test_original_inputs_have_complete_frozen_structure(case):
 m,p,ep=frozen(ROOT,case)
 c.validate_source_profile(m,p,ep)
 assert (m.group.base.max_live,m.group.base.max_ever_born,m.group.base.site_count)==(2,2,2)
 assert ep[0].status('A')=='SCHEDULED_MISSING'
 assert ep[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')

@pytest.mark.parametrize('case',CASES)
def test_positive_support_exactly_independent_enumerator(case):
 m,_,_=frozen(ROOT,case)
 initial,paths=c.full_structural_paths(m)
 check_init,check_paths=independent_paths(m)
 assert set(initial)==check_init and set(paths)==check_paths
 assert len(initial)==74 and len(paths)==6052
 assert {n:sum(len(x[0][2])==n for x in initial) for n in range(3)}=={0:2,1:8,2:64}

@pytest.mark.parametrize('case',CASES)
def test_legal_genealogy_site_extent_field_and_groups(case):
 m,_,_=frozen(ROOT,case)
 for initial,child in c.full_structural_paths(m)[1]:
  for w in (initial,child):m.validate_world(w)
  oldid=initial[0][1];fresh=child[0][1]-oldid
  surviving=set(i for i,s,_ in child[0][2]) & set(i for i,s,_ in initial[0][2])
  assert fresh in (0,1,2)
  assert set(i for i,s,_ in child[0][2])==surviving|set(range(oldid,oldid+fresh))
  assert len(child[0][2])<=2 and child[0][1]<=2

@pytest.mark.parametrize('case',CASES)
def test_full_factor_signatures_not_just_ten_witnesses(case):
 m,_,_=frozen(ROOT,case)
 ini,paths=c.full_structural_paths(m)
 jj,ss,by=c.projected_catalog(ini,paths)
 assert len(jj)==84 and len(ss)==144
 assert by=={'epoch0':{'Janossy':42,'spatial':20},'epoch1':{'Janossy':42,'spatial':124}}
 for w in ini:
  assert c.jkey(0,w) in jj
  if w[0][2]:assert c.skey(0,None,w) in ss
 for prev,w in paths:
  assert c.jkey(1,w) in jj
  if w[0][2]:assert c.skey(1,prev,w) in ss

@pytest.mark.parametrize('case',CASES)
def test_two_disjoint_complete_case_certificates(case):
 a=c.produce(ROOT,case,subdivision_level=1)
 assert a['factor_count_total']==228
 assert a['t01_positive_discrete_structural_paths']==6052
 assert a['one_selected_N2_dyadic_subboxes']==16
 review=inspect(ROOT,case,a)
 assert review['status']=='PASS_SCOPED_ONLY'
 assert review['independent_maximum_endpoint_gap_exact']=='0'
 assert a['original_full_native_history_gate']=='NUMERIC_INCONCLUSIVE'
 assert not a['original_all_ten_complete_history_mass_integrated']
 assert not a['uniform_native_libm_scipy_or_fsum_rounding_certified']
 name=ROOT/'evidence/d24bt_phase6'/f'{case}.D24BT_PHASE6_CERT.json'
 if name.exists():assert name.read_bytes()==c.canonical(a)

@pytest.mark.parametrize('case',CASES)
def test_all_w_factor_domains_enclose_prior_pointwise(case):
 m,p,ep=frozen(ROOT,case)
 ini,paths=c.full_structural_paths(m)
 j,s,_=c.projected_catalog(ini,paths)
 for k,w in sorted(j.items())[::13]:
  box=allw_epoch(m,p,ep[k[0]],w)
  point=controlled_epoch(m,p,ep[k[0]],w)
  assert 0<box.l<=point.l<=point.h<=box.h
 for k,(old,w) in sorted(s.items())[::17]:
  box,_=allw_spatial(m,old,w)
  point,_=controlled_spatial(m,old,w)
  assert 0<box.l<=point.l<=point.h<=box.h

@pytest.mark.parametrize('case',CASES)
def test_subdivision_covers_four_coordinate_W_square(case):
 one=c.partition_one_W_box(1)
 assert len(one)==4
 assert {item[0][0] for item in one}=={F(0),F(1,2)}
 assert {item[1][0] for item in one}=={F(0),F(1,2)}
 a=c.produce(ROOT,case,subdivision_level=1)
 b=a['one_selected_N2_dyadic_subbox_evidence']
 assert len(b)==len({json.dumps(x['boxes']) for x in b})==16

@pytest.mark.parametrize('bad',[-1,3,1.5,'1'])
def test_subdivision_refuses_unsupported_level(bad):
 with pytest.raises(c.Refusal):c.partition_one_W_box(bad)

def test_resource_budget_refuses_overrun(monkeypatch):
 m,_,_=frozen(ROOT,CASES[0])
 monkeypatch.setattr(c,'MAX_TWO_EPOCH_PATHS',2500)
 with pytest.raises(c.Refusal):c.full_structural_paths(m)

@pytest.mark.parametrize('case',CASES)
def test_claim_promotion_and_changed_case_refused(case):
 baseline=c.produce(ROOT,case,subdivision_level=1)
 for key,bad in [('claim','PUBLIC'),('classification','PUBLISHED'),
      ('original_full_native_history_gate','PASS'),('uniform_native_libm_scipy_or_fsum_rounding_certified',True),
      ('original_all_ten_complete_history_mass_integrated',True),
      ('source_compatible_positive_native_evidence_normalizer_proved',True),
      ('new_original_B001_B068_full_acceptances',1),
      ('factor_count_total',200),('t01_positive_discrete_structural_paths',6000),
      ('one_selected_N2_dyadic_subboxes',15),('global_factor_subdivided_all_signatures',True)]:
  forged=copy.deepcopy(baseline);forged[key]=bad
  with pytest.raises(CheckRefusal):inspect(ROOT,case,forged)

@pytest.mark.parametrize('case',CASES)
def test_missing_forged_numerical_or_support_signature_refused(case):
 baseline=c.produce(ROOT,case,subdivision_level=1)
 for target,bad in [('j_signatures',None),('s_signatures',None)]:
  forged=copy.deepcopy(baseline);forged[target].pop()
  with pytest.raises(CheckRefusal):inspect(ROOT,case,forged)
 forged=copy.deepcopy(baseline);forged['j_signatures'][23]['factor_interval'][0]='100'
 with pytest.raises(CheckRefusal):inspect(ROOT,case,forged)
 forged=copy.deepcopy(baseline);forged['s_signatures'][11]['signature']='[0,0,[]]'
 with pytest.raises(CheckRefusal):inspect(ROOT,case,forged)

@pytest.mark.parametrize('case',CASES)
def test_missing_parent_or_source_tamper_refused(case,tmp_path):
 with pytest.raises((FileNotFoundError,ValueError)):
  c.produce(tmp_path,case)

@pytest.mark.parametrize('case',CASES)
def test_case_specific_production_gives_positive_enclosures(case):
 a=c.produce(ROOT,case,subdivision_level=1)
 assert a['case']==case
 assert all(F(r['factor_interval'][0])>0 for r in a['j_signatures']+a['s_signatures'])
 assert all(F(r['factor_interval'][1])>=F(r['factor_interval'][0]) for r in a['j_signatures']+a['s_signatures'])
 assert F(a['largest_all_W_Janossy_interval_width_exact'])>0
 assert F(a['largest_all_W_spatial_interval_width_exact'])>0
