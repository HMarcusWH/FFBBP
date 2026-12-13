"""D24AU original B017 source-specific survivor-Beta Markov cell tests."""
from pathlib import Path
from functools import lru_cache
from fractions import Fraction as Q
from itertools import product
from copy import deepcopy
import pytest
from mpmath import mp
from ffbbp.d24au_survivor_beta_cells import (
    Refusal,CASES,conditional_survivor_cell_mass,survivor_beta_half_cdf,
    SURVIVOR_CLASSES,cell_box,mixed_site_intervals,
    certify,one_survivor_k1_site_coupled,two_initial_survivor_site_group_coupled)
from tools.verify_d24au_independent import review,beta_midpoint,conditional_cell,Reject,exact_mask_probability
from ffbbp.b017_build3_source_bounds import admitted_case

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
@lru_cache(2)
def verified(case):return certify(PROTOCOL,case,ROOT)

@pytest.mark.parametrize('axis,parent',list(product((0,1),(Q(0),Q(1,2),Q(1)))))
def test_beta_endpoint_includes_independent_algebra_and_100_digit_numeric(axis,parent):
 a,b=survivor_beta_half_cdf(axis,parent)
 indep=beta_midpoint(axis,parent)
 assert 0<a<=indep[0]<=indep[1]<=b<1
 a0,bb,k=((Q(2),Q(2),9) if axis==0 else (Q(5,2),Q(2),8))
 u,v=a0+k*parent,bb+k*(1-parent)
 mp.dps=100
 exact=mp.betainc(mp.mpf(u.numerator)/u.denominator,mp.mpf(v.numerator)/v.denominator,
                  0,mp.mpf('0.5'),regularized=True)
 assert mp.mpf(a.numerator)/a.denominator<=exact<=mp.mpf(b.numerator)/b.denominator

@pytest.mark.parametrize('axis,oldhalf,newhalf',list(product((0,1),repeat=3)))
def test_dependent_survivor_beta_cell_bounds(axis,oldhalf,newhalf):
 lo,hi=conditional_survivor_cell_mass(axis,oldhalf,newhalf)
 il,iu=conditional_cell(axis,oldhalf,newhalf)
 assert 0<lo<=il<=iu<=hi<1
 a,b,k=((Q(2),Q(2),9) if axis==0 else (Q(5,2),Q(2),8))
 mp.dps=75
 for parent in (Q(oldhalf,2)+Q(1,10),Q(oldhalf,2)+Q(1,4),Q(oldhalf,2)+Q(2,5)):
  A=a+k*parent;B=b+k*(1-parent)
  p=mp.betainc(mp.mpf(A.numerator)/A.denominator,mp.mpf(B.numerator)/B.denominator,
               0,mp.mpf('0.5'),regularized=True)
  if newhalf==1:p=1-p
  assert mp.mpf(lo.numerator)/lo.denominator<=p<=mp.mpf(hi.numerator)/hi.denominator

@pytest.mark.parametrize('axis,oldhalf',list(product((0,1),repeat=2)))
def test_conditional_partition_is_positive_and_covers_one(axis,oldhalf):
 left=conditional_survivor_cell_mass(axis,oldhalf,0)
 right=conditional_survivor_cell_mass(axis,oldhalf,1)
 assert left[0]+right[0]<=1<=left[1]+right[1]

@pytest.mark.parametrize('case',CASES)
def test_original_all_four_survivor_histories_and_rational_review(case):
 d=verified(case)
 r=review(d,PROTOCOL,ROOT)
 assert r['decision']=='PASS_SCOPED_RATIONAL_COMPOSITION_AND_SOURCE_KERNEL_AUDIT'
 assert r['all_ten_physical_histories_retained']==10
 assert set(d['survivor_envelopes'])=={name for name,_,_,_ in SURVIVOR_CLASSES}
 assert d['strictly_tightened_survivor_history_count']>=1
 assert Q(d['D24AU_count_TV_upper_exact'])<Q(d['D24AT_count_TV_upper_exact'])
 assert Q(d['continuous_evidence_lower_exact'])>0
 assert d['high_fidelity_status']=='NUMERIC_INCONCLUSIVE'

@pytest.mark.parametrize('case',CASES)
def test_original_five_born_only_plus_empty_history_still_byte_identical(case):
 d=verified(case)
 import json
 prev=json.loads((ROOT/'evidence/d24at_birth_cells'/(case+'.D24AT_CERT.json')).read_text())
 old={x['history']:x for x in prev['history_intervals']}
 for h in d['history_intervals']:
  if not h['survivor_refined']:
   assert (h['lower_exact'],h['upper_exact'])==(old[h['history']]['lower_exact'],old[h['history']]['upper_exact'])

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('attack',(
 'forged_claim','forged_full_DAG','forged_high_fidelity','forged_operational',
 'missing_history','forged_parent_sha','forged_count_TV','forged_source_component',
 'forged_evidence_floor','forged_q2_count','forged_cold_Beta_ID',
 'wrong_tightened_count','changed_history_interval'))
def test_hostile_source_and_claim_mutations_refused(case,attack):
 c=deepcopy(verified(case))
 if attack=='forged_claim':c['claim']='OPERATIONAL'
 elif attack=='forged_full_DAG':c['full_source_instruction_exact_real_DAG_certified']=True
 elif attack=='forged_high_fidelity':c['one_percent_terminal_count_accuracy_proved']=True
 elif attack=='forged_operational':c['operational_authorization_or_named_actor_inference']=True
 elif attack=='missing_history':c['history_intervals'].pop()
 elif attack=='forged_parent_sha':c['parent_D24AT_certificate_sha256']='0'*64
 elif attack=='forged_count_TV':c['D24AU_count_TV_upper_exact']='0'
 elif attack=='forged_source_component':c['survivor_envelopes']['1_births_survive_no_late']['linked_source_field_pair_terms']['0,0']['lo']='1'
 elif attack=='forged_evidence_floor':c['continuous_evidence_lower_exact']='0'
 elif attack=='forged_q2_count':c['finite_q2_count_posterior_exact'][0]='0'
 elif attack=='forged_cold_Beta_ID':c['protocol_sha256']='0'*64
 elif attack=='wrong_tightened_count':c['strictly_tightened_survivor_history_count']=-1
 elif attack=='changed_history_interval':c['history_intervals'][0]['upper_exact']='0'
 with pytest.raises((Reject,ValueError,TypeError,KeyError,ZeroDivisionError)):
  review(c,PROTOCOL,ROOT)

@pytest.mark.parametrize('case',CASES)
def test_no_unsafe_scientific_claims_promoted(case):
 d=verified(case)
 for name in ('full_source_instruction_exact_real_DAG_certified',
              'continuous_vs_atomic_W_full_TV_bounded_small',
              'one_percent_terminal_count_accuracy_proved',
              'full_HGCO_runtime_qualified',
              'operational_authorization_or_named_actor_inference'):
  assert d[name] is False
 assert d['original_B001_B068_full_task_acceptances']==0

@pytest.mark.parametrize('case',CASES)
def test_source_population_event_masks_match_source_binary64(case):
 _,model,profile,ep=admitted_case(PROTOCOL,case)
 b=model.group.base
 for sites in ((0,),(1,),(0,1),(1,1)):
  for g in ((False,True) if len(sites)==2 else (False,)):
   state=(0,len(sites),tuple((i,s,0) for i,s in enumerate(sites)),
          ((0,1),) if g else tuple((i,) for i in range(len(sites))))
   row={(tuple(ids),j):float(p) for ids,j,p in b.population_kernel(state)}
   for ids in (((0,),) if len(sites)==1 else ((0,),(1,),(0,1))):
    for births in ((0,1) if len(sites)==1 else (0,)):
     l,u=exact_mask_probability(model,sites,g,ids,births)
     assert float(l)-1e-12<=row[(ids,births)]<=float(u)+1e-12
