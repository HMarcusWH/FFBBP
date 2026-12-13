"""D24J normalization-law adversarial checks, independent of any grid replay."""
from __future__ import annotations
from fractions import Fraction as F
from itertools import product
import random
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d_gaussian_interval import val,div,add
from ffbbp.e7_e3g_d24j_normalized_bounds import positive_normalized_row
from ffbbp.e7_e3g_d24j_pair_refinement import _both_survive_d24j,_spatial_both_d24j,_second_pair_spatial_d24j
from ffbbp.e7_e3g_d24j_mixed_births import _mixed_population,_mixed_pair_spatial
from ffbbp.e7_e3g_d20_initial_pair_double_survivor import _both_survive,_second_pair_spatial
from ffbbp.e7_e3g_d17_complete_late_pair import _spatial_both
from ffbbp.e7_e3g_d21_mixed_births import _mixed_population as _old_mixed_population,_mixed_pair_spatial as _old_mixed_pair_spatial
from scripts.e7_e3g_d16_freeze import load
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def _nest(new,old):
 assert len(new)==len(old)
 for n,o in zip(new,old):
  assert 0<=o[0]<=n[0]<=n[1]<=min(o[1],F(1))

def test_exact_point_mass_and_permutation():
 w=[val(F(1,3)),val(F(2,5)),val(F(8,7)),val(F(13,11))]
 s=sum((x[0] for x in w),F(0))
 row=positive_normalized_row(w)
 assert all(lo<=wi[0]/s<=hi for wi,(lo,hi) in zip(w,row))
 assert all(hi-lo<=F(2,10**48) for lo,hi in row)
 assert positive_normalized_row(w[::-1])==row[::-1]

def test_arbitrary_endpoint_corners_no_independence():
 rng=random.Random(120423)
 for dim in (2,3,4,7):
  for _ in range(25):
   ws=[]
   for j in range(dim):
    a=F(rng.randrange(1,50),rng.randrange(50,100))
    ws.append((a,a+F(rng.randrange(1,50),rng.randrange(30,80))))
   norm=positive_normalized_row(ws)
   for choices in product((0,1),repeat=dim):
    weights=[ws[i][choices[i]] for i in range(dim)]
    z=sum(weights,F(0))
    assert all(norm[i][0]<=weights[i]/z<=norm[i][1] for i in range(dim))
   naive_total=val(0)
   for iv in ws:naive_total=add(naive_total,iv)
   _nest(norm,[div(iv,naive_total) for iv in ws])

def test_correlated_laws_no_independence():
 # All random coordinates perfectly correlated w_i=t: exact row=1/n.
 for n in (2,4):
  row=positive_normalized_row([(F(1),F(4))]*n)
  assert all(l<=F(1,n)<=h for l,h in row)
 # Coupled anti-correlated two outcomes: still each exact boundary is enclosed.
 row=positive_normalized_row([(F(1),F(3)),(F(1),F(3))])
 for t in (F(1),F(3)):
  x=t/(t+4-t)
  assert row[0][0]<=x<=row[0][1]

def test_zero_negative_malformed_and_pseudonumeric_refusal():
 with pytest.raises(Refusal):positive_normalized_row([(F(0),F(1)),val(1)])
 with pytest.raises(Refusal):positive_normalized_row([(F(2),F(1)),val(1)])
 with pytest.raises(Refusal):positive_normalized_row([(float('nan'),F(1)),val(1)])
 with pytest.raises(Refusal):positive_normalized_row([val(1)])
 with pytest.raises(Refusal):positive_normalized_row([(F(1),F(2)),(F(-1),F(2))])

def test_pointwise_parent_survival_exact_source_parity():
 for p0,p1,eta,together in product([F(1,3),F(2,3)],[F(1,4),F(3,4)],[F(0),F(1,5)],[False,True]):
  a=_both_survive(p0,p1,together,eta)
  b=_both_survive_d24j(p0,p1,together,eta)
  assert a[0]<=b[0]<=b[1]<=a[1]

def test_pointwise_four_outcome_population_parity():
 for p,lam,eta in product([F(1,4),F(3,4)],[F(1,5),F(3,2)],[F(0),F(2,5)]):
  old=_old_mixed_population(p,lam,eta)
  new=_mixed_population(p,lam,eta)
  assert set(new)==set(old)
  for k in new: _nest([new[k]],[old[k]])

def test_source_spatial_point_and_interval_parity():
 model,prof,ep=load(ROOT)
 oldsite=0
 for r0,r1 in [((F(-1,5),F(1,7)),(F(2,7),F(3,4))), ((F(1,4),F(1,4)),(F(-1,3),F(-1,3)))]:
  for group in (False,True):
   _nest(_spatial_both_d24j(model,r0,r1,group),_spatial_both(model,r0,r1,group))
   _nest(_second_pair_spatial_d24j(model,(0,1),group,0,r0,r1),_second_pair_spatial(model,(0,1),group,0,r0,r1))
   _nest(_mixed_pair_spatial(model,oldsite,1,group,r0,r1),_old_mixed_pair_spatial(model,oldsite,1,group,r0,r1))
