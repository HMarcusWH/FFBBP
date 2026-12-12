"""W5 source-scoped exact-rational observational non-identifiability audit.

Rechecks the archived E7-S8-D mathematical counterexample; does not add
new physical data, independent source truth, or calibration/power evidence.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from collections import Counter
import json,hashlib,random
A={'p':Q(1,2),'a':Q(4,5),'b':Q(1,5)}
B={'p':Q(4,5),'a':Q(1,2),'b':Q(1,2)}
EXPECTED={'CORRECT':Q(2,5),'INCORRECT':Q(1,10),'MISSING':Q(1,2)}
OBSERVABLES=tuple(EXPECTED)
CLAIM='SOFT_ONLY'

def observational_law(model):
 p,a,b=(model[k] for k in ('p','a','b'))
 if not all(isinstance(v,Q) and 0<=v<=1 for v in (p,a,b)):
  raise ValueError('invalid probability')
 return {'CORRECT':p*a,'INCORRECT':(1-p)*b,'MISSING':p*(1-a)+(1-p)*(1-b)}

def exact_path_probability(model,seq):
 law=observational_law(model)
 v=Q(1)
 for s in seq:v*=law[s]
 return v

def independent_path_probability(model,seq):
 # Equivalent independently expanded polynomial over complete latent outcomes.
 p=model['p'];a=model['a'];b=model['b'];r=Q(1)
 for label in seq:
  r*= p*a if label=='CORRECT' else ((1-p)*b if label=='INCORRECT' else (p*(1-a)+(1-p)*(1-b)))
 return r

def normalized_all_horizons(max_horizon=6):
 la=observational_law(A);lb=observational_law(B)
 if la!=lb or la!=EXPECTED or sum(la.values(),Q(0))!=1:raise AssertionError('algebra law failed')
 rows=[]
 for n in range(max_horizon+1):
  total=Q(0)
  for seq in product(OBSERVABLES,repeat=n):
   lhs=exact_path_probability(A,seq);rhs=independent_path_probability(B,seq)
   assert lhs==rhs
   total+=lhs
  assert total==1
  rows.append({'horizon':n,'distinct_observable_paths':3**n,'same_complete_observable_law':True,'total_probability_exact':'1'})
 return rows

def report():
 rows=normalized_all_horizons()
 # Reproduction fixture not a sampled population; synthetic law only, no fitting.
 p=Q(2,5);i=Q(1,10)
 return {'schema':'FFBBP_W5_REVERIFIED_S8D_SOURCE_SELECTION_NONIDENTIFIABILITY_V1',
   'source_precedent':'E7-S8-D preserved exact finite MNAR witness; independent reimplementation not a new scientific data source',
   'mechanism_A':{k:str(v) for k,v in A.items()},'mechanism_B':{k:str(v) for k,v in B.items()},
   'observable_law':{k:str(v) for k,v in EXPECTED.items()},
   'distinct_latent_correctness_difference':str(B['p']-A['p']),
   'sharp_unrestricted_population_identified_set':[str(p),str(1-i)],
   'complete_IID_path_law_same_for_all_finite_horizons_by_product_factorization':True,
   'exhaustive_exact_Fraction_checks_horizons_0_through_6':rows,
   'discrimination_from_these_observations_possible':False,
   'real_source_labels_authenticated':False,
   'prospective_physical_power_study':False,
   'source_precision_fix_cannot_resolve_equal_laws':True,
   'claim':'SOFT_ONLY','decision':'ABSTAIN_CAUSAL_AND_OPERATIONAL'}

if __name__=='__main__':
 import pathlib
 p=pathlib.Path('/tmp/ffbbp_workspace/deliverables/W5_EXACT_S8D_IDENTIFIABILITY_NO_GO.json')
 p.write_text(json.dumps(report(),sort_keys=True,indent=2)+'\n')
 print(p)
