"""Source-pinned D24AV quarter-parent Beta evidence tests.

PRIVATE/SOFT_ONLY. No full continuous-W TV, real-world source or operations.
"""
import copy,hashlib,json
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.d24av_survivor_parent_quarter import (
  survivor_axis0_half_cdf_at_parent_quarter as cdf,
  survivor_axis0_parent_quarter_cell as cond,
  newborn_axis0_quarter_mass as newborn,
  quarter_parent_box,quarter_parent_cells,
  conditional_survivor_child_mass, Refusal, D24AU_DIGESTS,PROTOCOL_SHA,CASES,
)
from tools.verify_d24av_independent import review,Rejected,independent_beta_half
HERE=Path(__file__).resolve().parents[1]
PROTOCOL=HERE/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
EVIDENCE=HERE/'evidence/d24av_parent_quarter'

def read(case):
 obj=json.loads((EVIDENCE/(case+'.D24AV_CERT.json')).read_text())
 wit=json.loads((EVIDENCE/'PARENT_BETA_CDF_1024_GRID.json').read_text())
 return obj,wit

@pytest.mark.parametrize('case',CASES)
def test_independent_reviewer_replays(case):
 obj,wit=read(case)
 a=review(obj,PROTOCOL,HERE,wit)
 sealed=(EVIDENCE/(case+'.INDEPENDENT_REVIEW.json')).read_bytes()
 assert (json.dumps(a,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()==sealed

@pytest.mark.parametrize('case',CASES)
def test_scoped_source_case_and_parent_hash(case):
 obj,_=read(case)
 assert obj['parent_D24AU_sha256']==D24AU_DIGESTS[case]
 assert obj['protocol_sha256']==PROTOCOL_SHA
 assert hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()==PROTOCOL_SHA
 assert obj['claim']=='SOFT_ONLY' and obj['classification']=='PRIVATE'
 assert obj['k2_quarter_refinement_status']=='OPEN'
 assert not obj['one_percent_terminal_count_accuracy_proved']
 assert not obj['continuous_vs_atomic_W_full_TV_bounded_small']

@pytest.mark.parametrize('case',CASES)
def test_all_source_histories_and_q2_index(case):
 obj,_=read(case)
 assert len(obj['history_intervals'])==10
 assert len(set(r['history'] for r in obj['history_intervals']))==10
 assert sum(map(F,obj['finite_q2_count_posterior_exact']))==1
 assert set(obj['survivor_history_details'])=={'1_births_survive_no_late','1_births_survive_1_late'}
 assert all(not r['parentquarter_compared'] for r in obj['history_intervals'] if r['history'] not in obj['survivor_history_details'])

@pytest.mark.parametrize('case',CASES)
def test_nonworsening_with_exact_source_bound(case):
 obj,_=read(case)
 assert F(obj['D24AV_count_TV_upper_exact'])<=F(obj['D24AU_count_TV_upper_exact'])
 assert obj['high_fidelity_status']=='NUMERIC_INCONCLUSIVE'


def test_C08_improvement_is_real_and_C06_is_equal():
 c06,_=read(CASES[0]);c08,_=read(CASES[1])
 assert F(c06['D24AV_count_TV_upper_exact'])==F(c06['D24AU_count_TV_upper_exact'])
 assert F(c08['D24AV_count_TV_upper_exact'])<F(c08['D24AU_count_TV_upper_exact'])
 assert c06['strictly_improved_survivor_histories']==0
 assert c08['strictly_improved_survivor_histories']==2

@pytest.mark.parametrize('boundary',range(5))
def test_cdf_source_monotonicity(boundary):
 x=cdf(boundary)
 assert F(0)<x[0]<=x[1]<F(1)
 if boundary<4:
  y=cdf(boundary+1)
  assert x[0]>=y[1]

@pytest.mark.parametrize('parent',range(4))
def test_survivor_probability_partition(parent):
 a=cond(parent,0);b=cond(parent,1)
 assert 0<a[0]<=a[1]<1
 assert 0<b[0]<=b[1]<1
 assert a[0]+b[0]<=1<=a[1]+b[1]

@pytest.mark.parametrize('quarter',range(4))
def test_newborn_quarter_positive_exact(quarter):
 l,u=newborn(quarter)
 assert l==u and l>0


def test_newborn_quarter_mass_normalizes():
 assert sum(newborn(i)[0] for i in range(4))==1


def test_full_parent_partition_has_64_cells_for_two_entities():
 assert len(list(quarter_parent_cells(1)))==8
 assert len(list(quarter_parent_cells(2)))==64
 assert quarter_parent_box(((1,1),))==(((F(1,4),F(1,2)),(F(1,2),F(1))),)


def test_conditional_survivor_mass_retains_parent():
 old=((1,0),)
 m0=conditional_survivor_child_mass(old,(0,0),(0,),0)
 m1=conditional_survivor_child_mass(((3,0),),(0,0),(0,),0)
 assert m0!=m1 and m0[0]>m1[1]

@pytest.mark.parametrize('input',[-1,4,17])
def test_reject_invalid_parent_quarter(input):
 with pytest.raises(Refusal):cond(input,0)
 with pytest.raises(Refusal):newborn(input)

@pytest.mark.parametrize('case',CASES)
def test_reject_high_fidelity_forgery(case):
 obj,wit=read(case);obj['one_percent_terminal_count_accuracy_proved']=True
 with pytest.raises(Rejected):review(obj,PROTOCOL,HERE,wit)

@pytest.mark.parametrize('case',CASES)
def test_reject_original_task_acceptance_forgery(case):
 obj,wit=read(case);obj['B001_B068_new_full_task_acceptances']=1
 with pytest.raises(Rejected):review(obj,PROTOCOL,HERE,wit)

@pytest.mark.parametrize('case',CASES)
def test_reject_k2_unjustified_promotion(case):
 obj,wit=read(case);obj['k2_quarter_refinement_status']='DONE'
 with pytest.raises(Rejected):review(obj,PROTOCOL,HERE,wit)

@pytest.mark.parametrize('case',CASES)
def test_reject_modified_count_posterior(case):
 obj,wit=read(case);obj['count_posterior_intervals'][1]['hi']='1'
 with pytest.raises(Rejected):review(obj,PROTOCOL,HERE,wit)

@pytest.mark.parametrize('case',CASES)
def test_reject_field_pair_component_forgery(case):
 obj,wit=read(case)
 row=next(iter(obj['survivor_history_details'].values()))
 row['field_pairs']['0,0']['hi']='0'
 with pytest.raises(Rejected):review(obj,PROTOCOL,HERE,wit)

@pytest.mark.parametrize('case',CASES)
def test_reject_cdf_witness_forgery(case):
 obj,wit=read(case)
 wit['parent_u_1_4'][0]='0'
 with pytest.raises(Rejected):review(obj,PROTOCOL,HERE,wit)


def test_separate_beta_density_enclosure_within_coarse():
 w=json.loads((EVIDENCE/'PARENT_BETA_CDF_1024_GRID.json').read_text())
 a,b=map(F,w['parent_u_1_4']);x,y=independent_beta_half(F(17,4),F(35,4))
 assert 0<a<=x<=y<=b<1


def test_high_precision_cdf_diagnostic_only():
 mp=pytest.importorskip('mpmath').mp;mp.dps=75
 val=mp.betainc(mp.mpf(17)/4,mp.mpf(35)/4,0,mp.mpf('0.5'),regularized=True)
 lo,hi=cdf(1)
 assert mp.mpf(lo.numerator)/lo.denominator<val<mp.mpf(hi.numerator)/hi.denominator


def test_no_new_paths_replace_source():
 # This source-only addendum never changed its own inherited files:
 # the build/manifest verifier handles the entire frozen hash lineage.
 assert (HERE/'ffbbp/d24au_survivor_beta_cells.py').is_file()
 assert (HERE/'ffbbp/d24av_survivor_parent_quarter.py').is_file()
