"""D24AT: scoped original C06/C08 no-survivor newborn-Beta integration."""
from __future__ import annotations
from copy import deepcopy
from functools import lru_cache
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
import pytest
from mpmath import mp
from ffbbp.d24at_birth_cell_envelopes import (
  Refusal, birth_cdf,birth_cell_mass,cell_weight_ranges,cell_sites,
  cell_epoch_envelope,newborn_integrated_epoch,NO_SURVIVOR_HISTORY_SPECS,
  certify,CASES)
from ffbbp.b017_build3_source_bounds import admitted_case
from tools.verify_d24at_independent import review,Reject,beta_probability

BASE=Path(__file__).resolve().parents[1]
PROTOCOL=BASE/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
@lru_cache(2)
def certificate(case):return certify(PROTOCOL,case,BASE)
@lru_cache(2)
def source(case):return admitted_case(PROTOCOL,case)

@pytest.mark.parametrize('axis,half',list(product((0,1),(0,1))))
def test_beta_cell_positive(axis,half):
 a,b=birth_cell_mass(axis,half)
 assert 0<a<=b<1
 assert a<=beta_probability(axis,half)[0]<=beta_probability(axis,half)[1]<=b or (beta_probability(axis,half)[0]<=a and b<=beta_probability(axis,half)[1])

@pytest.mark.parametrize('axis',(0,1))
def test_beta_cell_total_probability(axis):
 cells=[birth_cell_mass(axis,k) for k in (0,1)]
 assert sum(z[0] for z in cells)<=1<=sum(z[1] for z in cells)
 assert birth_cdf(Q(0),axis)==(0,0)
 assert birth_cdf(Q(1),axis)==(1,1)

@pytest.mark.parametrize('axis',(0,1))
def test_beta_exact_cdf_independent_analytic(axis):
 mp.dps=70
 x=mp.mpf('0.5')
 a,b=map(mp.mpf,('2','2') if axis==0 else ('2.5','2'))
 exact=mp.betainc(a,b,0,x,regularized=True)
 lo,hi=birth_cdf(Q(1,2),axis)
 assert mp.mpf(lo.numerator)/lo.denominator<=exact<=mp.mpf(hi.numerator)/hi.denominator

@pytest.mark.parametrize('case',CASES)
def test_original_two_cases_independent_review(case):
 report=review(certificate(case),PROTOCOL,BASE)
 assert report['decision']=='PASS_SCOPED_FIVE_NO_SURVIVOR_HISTORIES_ONLY'
 assert report['history_classes']==10
 assert report['birth_new_history_classes']==5

@pytest.mark.parametrize('case',CASES)
def test_certified_strict_improvement_and_positive_denominator(case):
 c=certificate(case)
 assert Q(c['global_source_continuous_evidence_lower_exact'])>0
 assert Q(c['global_source_continuous_evidence_lower_exact'])<Q(c['global_source_continuous_evidence_upper_exact'])
 assert Q(c['new_D24AT_count_TV_upper_exact'])<Q(c['parent_D24AS_count_TV_upper_exact'])
 assert c['high_fidelity_status']=='NUMERIC_INCONCLUSIVE'
 assert len(c['history_intervals'])==10
 assert sum(x['refined'] for x in c['history_intervals'])==5
 assert [x['history'] for x in c['history_intervals'] if x['refined']]==[x[0] for x in NO_SURVIVOR_HISTORY_SPECS] or set(x['history'] for x in c['history_intervals'] if x['refined'])==set(x[0] for x in NO_SURVIVOR_HISTORY_SPECS)

@pytest.mark.parametrize('case',CASES)
def test_all_retained_histories_unchanged(case):
 c=certificate(case)
 inherited={x['history']:x for x in __import__('json').loads((BASE/'evidence/d24as_field_site'/ (case+'.D24AS_CONDITIONAL.json')).read_text())['history_envelopes']}
 for row in c['history_intervals']:
  if not row['refined']:
   orig=inherited[row['history']]
   assert row['lower_exact']==orig['lower_exact']
   assert row['upper_exact']==orig['upper_exact']

@pytest.mark.parametrize('case',CASES)
def test_gibbs_cell_envelope_contains_midpoint(case):
 _,m,p,epochs=source(case)
 field=1
 box=(((Q(0),Q(1,2)),(Q(1,2),Q(1))),)
 site,_=cell_sites(m.group.base,field,box,False)
 mp.dps=80
 w=(mp.mpf('0.23'),mp.mpf('0.76'))
 weights=[]
 for s in (0,1):
  field_response=sum(mp.mpf(str(v))*z for v,z in zip(m.group.base.field_values[field],w))
  weights.append(mp.mpf(str(m.group.base.birth_site[s]))*mp.exp(mp.mpf(str(m.group.base.field_motion_gain))*field_response*(2*s-1)))
 denom=sum(weights)
 for s in (0,1):
  lo,hi=site[(s,)]
  val=weights[s]/denom
  assert mp.mpf(lo.numerator)/lo.denominator<=val<=mp.mpf(hi.numerator)/hi.denominator

@pytest.mark.parametrize('case',CASES)
def test_newborn_cell_integration_vs_full_cube(case):
 _,m,p,epochs=source(case)
 from ffbbp.d24as_field_site_envelope import conditional_epoch_bound
 for field in (0,1):
  for n in (1,2):
   new=newborn_integrated_epoch(m,p,epochs[1],field,n)
   old=conditional_epoch_bound(m,p,epochs[1],field,n,0)
   assert 0<old[0]<=new[0]<=new[1]<=old[1]

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('which',[
 'forged_claim','forged_full_survivor','forged_full_DAG','forged_count_precision',
 'forged_operational','forged_history_count','forged_TV','forged_history_mass',
 'forged_parent_SHA','forged_positive_denominator','forged_birth_cell','forged_refined_scope'])
def test_hostile_claim_and_numeric_mutations_refused(case,which):
 c=deepcopy(certificate(case))
 if which=='forged_claim':c['claim']='OPERATIONAL'
 elif which=='forged_full_survivor':c['survivor_weight_integration_newly_proved']=True
 elif which=='forged_full_DAG':c['source_instruction_exact_real_DAG_globally_proved']=True
 elif which=='forged_count_precision':c['one_percent_count_accuracy_proved']=True
 elif which=='forged_operational':c['real_world_operational_attribution_or_privacy_authorized']=True
 elif which=='forged_history_count':c['history_intervals'].pop()
 elif which=='forged_TV':c['new_D24AT_count_TV_upper_exact']='0'
 elif which=='forged_history_mass':c['history_intervals'][1]['lower_exact']='0'
 elif which=='forged_parent_SHA':c['parent_D24AS_sha256']='0'*64
 elif which=='forged_positive_denominator':c['global_source_continuous_evidence_lower_exact']='0'
 elif which=='forged_birth_cell':c['no_survivor_history_refinements']['0_births_1_late']['field_pair_beta_cell_epoch_bounds']['0,0']['epoch1'][0]='1'
 elif which=='forged_refined_scope':c['five_no_survivor_histories_only']=['0_births_1_late']
 with pytest.raises((Reject,Exception)):
  review(c,PROTOCOL,BASE)

@pytest.mark.parametrize('case',CASES)
def test_source_negative_assertions_remain_false(case):
 c=certificate(case)
 for k in ('survivor_weight_integration_newly_proved','source_instruction_exact_real_DAG_globally_proved',
           'continuous_W_atomic_W_full_TV_small_proved','one_percent_count_accuracy_proved',
           'real_world_operational_attribution_or_privacy_authorized','full_backlog_task_acceptance'):
  assert c[k] is False

@pytest.mark.parametrize('value',[-Q(1,2),Q(3,4),Q(0)])
def test_bad_beta_source_coordinates(value):
 if value in (0,):
  with pytest.raises(Refusal):birth_cdf(value,9)
 else:
  with pytest.raises(Refusal):birth_cdf(value,0)
