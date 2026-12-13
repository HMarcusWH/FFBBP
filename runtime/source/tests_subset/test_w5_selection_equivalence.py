from fractions import Fraction as Q
from ffbbp_research_reference import w5_selection_equivalence as m

def test_equal_exact_one_trial_and_normalization():
 assert m.observational_law(m.A)==m.observational_law(m.B)==m.EXPECTED
 assert sum(m.EXPECTED.values(),Q())==1
 assert m.B['p']-m.A['p']==Q(3,10)

def test_all_product_path_laws_0_to_6():
 assert m.normalized_all_horizons(6)[-1]['distinct_observable_paths']==729

def test_unidentifiable_correctness_fiber():
 p_c=Q(2,5);p_i=Q(1,10)
 for p in (Q(2,5),Q(1,2),Q(4,5),Q(9,10)):
  a=p_c/p;b=p_i/(1-p)
  assert m.observational_law({'p':p,'a':a,'b':b})==m.EXPECTED
