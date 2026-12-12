"""Independent D24AW rational composition and original k2/s1 source-kernel audit.

Does not import d24aw producer. NOT an independent recomputation of every
quarter-conditioned spatial/Janossy interval or physical model correctness.
"""
from __future__ import annotations
from fractions import Fraction as R
from pathlib import Path
from itertools import product
import json,hashlib
from ffbbp.d24ar_global_envelope import PROTOCOL_SHA,CASE_SHAS,f
from ffbbp.b017_build3_source_bounds import admitted_case
from tools.verify_d24au_independent import exact_mask_probability
from tools.verify_d24av_independent import independent_beta_half

PARENT={
 'C06_B1_unavailable_unscheduled':'5950ae7b2fad53c5747d6a0e3840573616ab821ccfd7e2c4a2357f8ccb29a5df',
 'C08_B1_shift_minus025':'9a7e4ddfe960b79cf6afc8e6b7497dae6ef05b0067c559496fc874e39670c5bb',
}
K2='2_births_one_survive_no_late'
K2_INHERITED='2_births_two_survive_no_late'
class Rejected(ValueError):pass

def check(condition,label):
 if not condition:raise Rejected(label)

def load_pinned(path,expected):
 file=Path(path);check(file.is_file() and not file.is_symlink(),'missing original reference')
 raw=file.read_bytes();check(hashlib.sha256(raw).hexdigest()==expected,'changed source certificate bytes')
 return json.loads(raw)

def review(cert,protocol,source_dir):
 check(cert.get('schema')=='FFBBP_D24AW_K2_ONE_SURVIVOR_PARENT_AXIS0_QUARTER_SCOPED_V1','wrong certificate schema')
 check(cert.get('classification')=='PRIVATE' and cert.get('claim')=='SOFT_ONLY','unapproved classification')
 check(cert.get('high_fidelity_status')=='NUMERIC_INCONCLUSIVE','premature source guarantee')
 for flag in ('one_percent_terminal_count_accuracy_proved','full_source_instruction_exact_real_DAG_certified',
              'continuous_vs_atomic_W_full_TV_bounded_small','real_world_calibration_or_operational_authorization','GitHub_or_Lean_used'):
  check(cert.get(flag) is False,'forged qualification: '+flag)
 check(cert.get('B001_B068_new_full_task_acceptances')==0,'invalid backlog gate acceptance')
 check(cert.get('k2_two_survivor_refinement_status')=='OPEN_NOT_EXECUTED','unfinished k2/s2 promoted')
 check(cert.get('k2_history_count')==1 and cert.get('ten_original_histories_retained') is True,'wrong history coverage')
 check(cert.get('initial_parent_weight_cells_per_pair')==64,'wrong parent quarter partition')
 check(cert.get('dependent_beta_survivor_identity_preserved') is True,'survivor conditional dependence lost')
 check(cert.get('original_population_group_site_extent_dependencies_preserved') is True,'physical dependencies lost')
 case=cert.get('case_id');check(case in PARENT,'case is not frozen')
 p=Path(protocol);root=Path(source_dir)
 check(hashlib.sha256(p.read_bytes()).hexdigest()==PROTOCOL_SHA,'original protocol hash')
 check(cert['protocol_sha256']==PROTOCOL_SHA and cert['case_sha256']==CASE_SHAS[case],'case identity mismatch')
 check(cert['parent_D24AV_certificate_sha256']==PARENT[case],'parent law SHA changed')
 original=load_pinned(root/'evidence/d24av_parent_quarter'/(case+'.D24AV_CERT.json'),PARENT[case])
 _,model,_,_=admitted_case(p,case);base=model.group.base
 check(tuple((f(a),f(b),f(model.group.persistence[j])) for j,(a,b) in enumerate(model.group.beta_initial))==
       ((R(2),R(2),R(9)),(R(5,2),R(2),R(8))),'original Beta Markov parameters altered')
 # Recompute the complete Beta(2,2) q4 parent axis0 partition directly.
 mass=[(3*R(i+1,4)**2-2*R(i+1,4)**3)-(3*R(i,4)**2-2*R(i,4)**3) for i in range(4)]
 check(all(x>0 for x in mass) and sum(mass)==1,'incomplete original parent birth partition')
 # The independent Beta integral is a different implementation and checks
 # positivity/inclusion of the *inherited* quarter-endpoint CDF enclosures.
 prev_w=load_pinned(root/'evidence/d24av_parent_quarter/PARENT_BETA_CDF_1024_GRID.json',
                    'c237d16c318847abb82a02d04fbb9842aa61374bd43f24b828b27cb432d0c4ae')
 lo,hi=map(R,prev_w['parent_u_1_4'])
 a,b=independent_beta_half(R(17,4),R(35,4),2048)
 check(0<lo<=a<=b<=hi<1,'invalid survivor Beta CDF source bracket')
 check(tuple(map(R,prev_w['parent_u_3_4']))==(1-hi,1-lo),'inherited Beta symmetry mismatched')
 # Independently examine all four source site-pairs and both parent group
 # partitions. The original population_kernel is queried solely as reference.
 mask_checks=0
 for sites in product((0,1),repeat=2):
  for together in (False,True):
   parts=((0,1),) if together else ((0,),(1,))
   state=(0,2,tuple((i,z,0) for i,z in enumerate(sites)),parts)
   actual={(tuple(ids),late):R.from_float(float(weight)) for ids,late,weight in base.population_kernel(state)}
   for ids in ((0,),(1,)):
    check((ids,0) in actual,'source one-survivor identity omitted')
    left,right=exact_mask_probability(model,sites,together,ids,0)
    # Floating source values are *not* the exact-real CDF; allow a narrow
    # independently stated diagnostic tolerance for their rounding.
    check(left-R(1,10**12)<=actual[(ids,0)]<=right+R(1,10**12),'source population kernel outside interval')
    mask_checks+=1
 # Cross-check old and new field/joint 10-history arithmetic exactly.
 oldrows={x['history']:x for x in original['history_intervals']}
 newrows={x['history']:x for x in cert['history_intervals']}
 check(len(oldrows)==len(newrows)==10 and set(oldrows)==set(newrows),'source history loss')
 new=cert['k2_history_details'];check(set(new)=={K2},'unapproved k2 histories refined')
 d=new[K2];old=oldrows[K2]
 L,U=R(old['lower_exact']),R(old['upper_exact'])
 check((R(d['prior_lower_exact']),R(d['prior_upper_exact']))==(L,U),'inherited k2 history moved')
 pairs=d['field_pairs'];check(set(pairs)=={'0,0','0,1','1,0','1,1'},'source fields not exhaustive')
 for x in pairs.values():check(0<R(x['lo'])<=R(x['hi']),'negative or inverted field mass')
 sL=sum((R(v['lo']) for v in pairs.values()),R(0))
 sU=sum((R(v['hi']) for v in pairs.values()),R(0))
 check((sL,sU)==(R(d['quarter_raw_lower_exact']),R(d['quarter_raw_upper_exact'])),'k2 field sum forged')
 a,b=max(L,sL),min(U,sU)
 check(0<a<=b and (R(d['lower_exact']),R(d['upper_exact']))==(a,b),'k2 refinement is not an enclosure intersection')
 check(d['strictly_improved'] is (a>L or b<U),'false source mass improvement')
 check(d['parent_quarter_states']==64 and d['source_mask_and_group_maintained'] is True,'false partition status')
 check(cert['strictly_tightened_k2_histories']==int(a>L or b<U),'incorrect refined history count')
 rows=[]
 for name,x in newrows.items():
  y=oldrows[name];check(x['terminal_count']==y['terminal_count'],'W-free estimand changed')
  expect=(a,b) if name==K2 else (R(y['lower_exact']),R(y['upper_exact']))
  check((R(x['lower_exact']),R(x['upper_exact']))==expect,'unverified original history changed')
  check(x['k2_parent_quarter_checked'] is (name==K2),'unapproved refinement flag')
  rows.append((x['terminal_count'],*expect))
 check(K2_INHERITED in newrows and newrows[K2_INHERITED]['k2_parent_quarter_checked'] is False,'two survivor exclusion omitted')
 Zl=max(R(original['continuous_evidence_lower_exact']),sum((x[1] for x in rows),R(0)))
 Zu=min(R(original['continuous_evidence_upper_exact']),sum((x[2] for x in rows),R(0)))
 check(0<Zl<=Zu,'positive evidence denominator not established')
 check((Zl,Zu)==(R(cert['continuous_evidence_lower_exact']),R(cert['continuous_evidence_upper_exact'])),'evidence bounds modified')
 P=[]
 for n in range(3):
  yes=[(l,u) for k,l,u in rows if k==n];no=[(l,u) for k,l,u in rows if k!=n]
  low=sum((x[0] for x in yes),R(0));high=sum((x[1] for x in yes),R(0))
  others_low=sum((x[0] for x in no),R(0));others_high=sum((x[1] for x in no),R(0))
  P.append([max(low/(low+others_high),low/Zu),min(high/(high+others_low),high/Zl,R(1))])
 for i in range(3):
  P[i][0]=max(P[i][0],1-sum((P[j][1] for j in range(3) if j!=i),R(0)))
  P[i][1]=min(P[i][1],1-sum((P[j][0] for j in range(3) if j!=i),R(0)))
  check(0<=P[i][0]<=P[i][1]<=1,'posterior rectangle not feasible')
  check((P[i][0],P[i][1])==(R(cert['count_posterior_intervals'][i]['lo']),R(cert['count_posterior_intervals'][i]['hi'])),'changed posterior intervals')
 q=[R(t) for t in original['finite_q2_count_posterior_exact']]
 check(len(q)==3 and sum(q)==1 and q==list(map(R,cert['finite_q2_count_posterior_exact'])),'indexed q2 law substituted')
 tv=max(max(abs(q[i]-lo),abs(q[i]-hi)) for i,(lo,hi) in enumerate(P))
 oldtv=R(original['D24AV_count_TV_upper_exact'])
 check(tv==R(cert['D24AW_count_TV_upper_exact']) and oldtv==R(cert['D24AV_count_TV_upper_exact']),'W-free TV arithmetic forged')
 check(tv<=oldtv,'candidate not a valid tightening')
 return {'schema':'FFBBP_D24AW_INDEPENDENT_RATIONAL_AND_SOURCE_MASK_REVIEW_V1',
    'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case,
    'review_decision':'PASS_SCOPED_POSTERIOR_ALGEBRA_AND_SOURCE_MASK_CHECK_ONLY',
    'source_mask_events_checked':mask_checks,
    'independent_Beta_CDF_bracket_check':True,'64_parent_cell_partition_checked':True,
    'all_ten_source_histories_composed':True,'k2_two_survivor_refinement':'OPEN_TIMED_OUT',
    'count_TV_upper_exact':str(tv),'strictly_tightened':tv<oldtv,
    'full_k2_branch_interval_enumeration_independently_reexecuted':False,
    'source_factor_exact_real_DAG_proved':False,
    'high_fidelity_accuracy_proved':False,'full_B001_B068_acceptances':0}
