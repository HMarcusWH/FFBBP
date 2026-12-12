"""D24AS global conditional spatial/extent source law, PRIVATE/SOFT_ONLY.

Direct source identity and independent exact rational reference are used for
claims. Independently structured 85-digit samples are supplemental diagnostics,
not an excuse to replace analytic proofs with finite sample success.
"""
import copy,json,hashlib,math,shutil
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from functools import lru_cache
import pytest
from mpmath import mp

from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.d24as_field_site_envelope import (compute,Refusal,ALLOWED,source_site_intervals,
  bounded_expectation_by_site,source_likelihood_bound_given_site,conditional_epoch_bound,field_range)
from tools.verify_d24as_independent import review,ReviewRefusal,vertex_bracket

PROTOCOL=Path('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json')
PREV=Path('evidence/d24ar_global_envelope')
Q2=Path('evidence/b017_build3i3_indexed_q2')
POINT=Path('evidence/d24aq_continuous_beta_pointwise/D24AQ_C06_C08_ORIGINAL_SOURCE_POINTWISE_WITNESS.json')
CURRENT=Path('evidence/d24as_field_site')

@pytest.fixture(scope='module')
def data():
 d={}
 for case in ALLOWED:
  cert=compute(PROTOCOL,case,PREV,Q2,POINT)
  file=read_source= CURRENT/(case+'.D24AS_CONDITIONAL.json')
  if file.exists(): assert cert==json.loads(file.read_text()),'immutable issued evidence not regenerated'
  d[case]=cert
 return d

@pytest.fixture(scope='module')
def source():
 return {case:admitted_case(PROTOCOL,case) for case in ALLOWED}

@pytest.mark.parametrize('case',ALLOWED)
def test_scoped_numerical_improvement_and_positive_evidence(data,case):
 r=data[case]
 assert 0<Q(r['source_evidence_lower_exact'])<Q(r['source_evidence_upper_exact'])
 assert len(r['history_envelopes'])==10
 assert len(r['field_count_survivor_conditional_epoch_bounds'])==18
 assert 0<Q(r['D24AS_source_count_TV_upper_exact'])<Q(r['D24AR_source_count_TV_upper_exact'])<1
 assert Q(r['D24AS_source_count_TV_upper_exact'])>Q(1,100)
 assert r['one_percent_source_count_accuracy_certified'] is False
 assert all(r[k] is False for k in ['global_exact_real_source_instruction_interval_DAG_fully_proved',
  'continuous_W_vs_atomic_q2_full_TV_small_certified','full_jHGCO_or_real_world_causal_claim_certified',
  'full_original_backlog_task_accepted'])

@pytest.mark.parametrize('case',ALLOWED)
def test_separately_written_full_rational_reviewer(data,case):
 r=review(data[case],PROTOCOL,PREV,Q2,POINT)
 assert r['independent_site_simplex_all_vertex_enumeration']
 assert r['field_epoch_count_survivor_intervals_checked']==18
 assert r['all_ten_source_histories_recomposed_exact_rationals']
 assert Q(r['count_posterior_TV_upper_exact'])==Q(data[case]['D24AS_source_count_TV_upper_exact'])

@pytest.mark.parametrize('field',range(2))
def test_field_specific_intervals_are_tighter_than_global(field,source):
 _,model,_,_=source[ALLOWED[0]]
 a,b=field_range(model.group.base.field_values[field])
 assert (a,b)==((-1,Q(1,2)) if field==0 else (-Q(1,2),Q(3,4)))
 assert -1<=a<=b<=Q(3,4)

@pytest.mark.parametrize('n,together',[(0,False),(1,False),(2,False),(2,True)])
@pytest.mark.parametrize('field',range(2))
def test_site_probabilities_bound_independent_high_precision_source_weights(source,n,together,field):
 _,m,_,_=source[ALLOWED[0]]
 b=m.group.base
 intervals=source_site_intervals(b,field,n,(),together)
 mp.dps=90
 for wbit in (.03,.31,.79,.97):
  ww=[(mp.mpf(str(wbit)),mp.mpf(str(1-wbit*.73))) for _ in range(n)]
  vals=[]
  for sites in intervals:
   wt=mp.one
   for site,w in zip(sites,ww):
    v=[mp.mpf(f.numerator)/f.denominator for f in map(Q,b.field_values[field])]
    response=v[0]*w[0]+v[1]*w[1]
    v0=Q(b.birth_site[site]);gt=Q(b.field_motion_gain)
    wt*=mp.mpf(v0.numerator)/v0.denominator*mp.exp(mp.mpf(gt.numerator)/gt.denominator*response*(2*site-1))
   if n==2 and sites[0]==sites[1]:
    pair=Q(b.group_motion_coupling if together else b.nongroup_motion_coupling)
    wt*=mp.exp(mp.mpf(pair.numerator)/pair.denominator)
   vals.append(wt)
  Z=mp.fsum(vals)
  for (lower,upper),value in zip(intervals.values(),vals):
   exact=value/Z
   lo=mp.mpf(lower.numerator)/lower.denominator
   hi=mp.mpf(upper.numerator)/upper.denominator
   assert lo<exact+mp.mpf('1e-80') and exact<hi+mp.mpf('1e-80')

@pytest.mark.parametrize('case',ALLOWED)
@pytest.mark.parametrize('field',range(2))
@pytest.mark.parametrize('t,n,s',[(0,0,0),(0,1,0),(0,2,0),(1,0,0),(1,1,0),(1,1,1),(1,2,0),(1,2,1),(1,2,2)])
def test_all_epoch_conditionals_positive_and_within_previous_source_limit(source,case,field,t,n,s):
 _,m,p,ep=source[case]
 v=conditional_epoch_bound(m,p,ep[t],field,n,s)
 assert 0<v[0]<=v[1]
 assert v[1]<2

@pytest.mark.parametrize('length',range(1,5))
def test_greedy_site_simplex_matches_independent_vertex_enumeration(length):
 # Diverse exactly feasible rational probability boxes and likelihood intervals.
 mid=Q(1,length)
 p={(k,):(max(Q(0),mid-Q(1,4*length)),min(Q(1),mid+Q(1,4*length))) for k in range(length)}
 likelihood={(k,):(Q(k+1,10*length),Q(k+2,10*length)) for k in range(length)}
 x=bounded_expectation_by_site(p,likelihood)
 y=vertex_bracket(p,likelihood)
 assert x==y

@pytest.mark.parametrize('case',ALLOWED)
def test_frozen_source_missingness_distinct(source,case):
 _,_,_,ep=source[case]
 assert ep[0].status('A')=='SCHEDULED_MISSING'
 assert ep[0].status('B')=='ACTIVE'
 assert ep[1].status('A')=='ACTIVE'
 if case.startswith('C06'):
  assert ep[1].status('B')=='UNAVAILABLE'
 else:
  assert ep[1].status('B')=='ACTIVE' and ep[1].epoch.opportunities[1].marks==((-0.25,),)

@pytest.mark.parametrize('case',ALLOWED)
@pytest.mark.parametrize('key,value',[
 ('source_evidence_lower_exact','999'),
 ('source_evidence_upper_exact','0'),
 ('D24AS_source_count_TV_upper_exact','0'),
 ('D24AS_source_count_TV_upper_outward_12dp','0'),
 ('model_sha256','0'*64),('d24ar_certificate_sha256','a'*64),
 ('all_10_source_physical_history_classes_covered',False),
 ('one_percent_source_count_accuracy_certified',True),
 ('global_exact_real_source_instruction_interval_DAG_fully_proved',True),
 ('continuous_W_vs_atomic_q2_full_TV_small_certified',True),
 ('full_original_backlog_task_accepted',True),
])
def test_forged_certificates_refused(data,case,key,value):
 wrong=copy.deepcopy(data[case]);wrong[key]=value
 with pytest.raises((ReviewRefusal,ValueError,KeyError)):
  review(wrong,PROTOCOL,PREV,Q2,POINT)

@pytest.mark.parametrize('case',ALLOWED)
def test_forged_conditional_epoch_or_single_history_refused(data,case):
 changed=copy.deepcopy(data[case]);changed['field_count_survivor_conditional_epoch_bounds']['0,0,1,0']=['1','2']
 with pytest.raises((ReviewRefusal,ValueError,KeyError)):
  review(changed,PROTOCOL,PREV,Q2,POINT)
 changed=copy.deepcopy(data[case]);changed['history_envelopes'][2]['lower_exact']='1'
 with pytest.raises((ReviewRefusal,ValueError,KeyError)):
  review(changed,PROTOCOL,PREV,Q2,POINT)

@pytest.mark.parametrize('case',ALLOWED)
def test_original_prior_or_q2_bytes_mutation_refused(data,case,tmp_path):
 a=tmp_path/'d24ar';a.mkdir(exist_ok=True)
 f=PREV/(case+'.D24AR_GLOBAL.json'); (a/f.name).write_bytes(f.read_bytes()+b' ')
 with pytest.raises(Refusal): compute(PROTOCOL,case,a,Q2,POINT)
 g=tmp_path/'q2';g.mkdir(exist_ok=True)
 src=Q2/(case+'.indexed_q2_manifest.json');shutil.copy2(src,g/src.name)
 with pytest.raises(Refusal):compute(PROTOCOL,case,PREV,g,POINT)

@pytest.mark.parametrize('case',ALLOWED)
def test_original_protocol_tamper_refused(data,case,tmp_path):
 pt=tmp_path/'changed.json';pt.write_bytes(PROTOCOL.read_bytes()+b'\n')
 with pytest.raises(Refusal):compute(pt,case,PREV,Q2,POINT)

@pytest.mark.parametrize('case',ALLOWED)
@pytest.mark.parametrize('field',range(2))
@pytest.mark.parametrize('t',range(2))
@pytest.mark.parametrize('n',range(3))
def test_85digit_independent_selected_janossy_inside_fixed_site_envelope(source,case,field,t,n):
 from ffbbp.d24aq_pointwise_integrand import independent_epoch_likelihood
 from ffbbp.d24as_field_site_envelope import source_sensor_bound_given_site
 _,m,pr,eps=source[case]
 mp.dps=85
 sites=tuple(i%2 for i in range(n))
 ext=tuple((i+1)%2 for i in range(n))
 weights=((.31,.62),(.47,.81))[:n]
 ent=tuple((i,sites[i],weights[i]) for i in range(n))
 groups=tuple((i,) for i in range(n))
 world=((field,n,ent,groups),tuple((i,ext[i]) for i in range(n)))
 m.validate_world(world)
 actual,_=independent_epoch_likelihood(m,world,eps[t],pr)
 from ffbbp.d24as_field_site_envelope import source_sensor_bound_given_site
 from ffbbp.d24as_field_site_envelope import f
 # Recompose one-shared-nuisance source likelihood interval at a selected site.
 left=right=Q(0)
 rho=f(pr.shared_state_probability)
 for sgn,prob in [(0,1-rho),(-1,rho/2),(1,rho/2)]:
  l=u=Q(1)
  for op in eps[t].epoch.opportunities:
   el,eu=source_sensor_bound_given_site(m,pr.sensors[op.sensor_id],op,eps[t].status(op.sensor_id),sgn,field_range(m.group.base.field_values[field]),sites,ext)
   l*=el;u*=eu
  left+=prob*l;right+=prob*u
 l_mp=mp.mpf(left.numerator)/left.denominator
 r_mp=mp.mpf(right.numerator)/right.denominator
 assert 0<l_mp<=actual<=r_mp
