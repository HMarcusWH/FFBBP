"""D24AV independent rational reviewer (does NOT import D24AV producer).

PRIVATE/SOFT_ONLY.  Uses a separate 2048-cell positivity/unimodality
integration of the original Beta density to cross-check D24AV's 1024-cell
interval, rechecks the source mask kernel, parent/child partitions, all ten
source histories and the same W-free terminal-cardinality TV inequality.
Inherits existing source factor interval-DAG premises; does not prove physics.
"""
from __future__ import annotations
from fractions import Fraction as R
from math import isqrt
from pathlib import Path
from itertools import product
import hashlib, json
from ffbbp.d24ar_global_envelope import PROTOCOL_SHA, CASE_SHAS, f
from ffbbp.b017_build3_source_bounds import admitted_case
from tools.verify_d24au_independent import exact_mask_probability

DIGESTS={
'C06_B1_unavailable_unscheduled':'dbbb1215e0b9fc569c147c2d8c6fe7b1cdc347c443ac19eadf93430a3096dd3e',
'C08_B1_shift_minus025':'7b60b203636046a8e3cfd744b5d67036457323250d4bcd1ce4916f66452f6cb8',
}
HISTORY_K1={'1_births_survive_no_late','1_births_survive_1_late'}
HISTORY_K2={'2_births_one_survive_no_late','2_births_two_survive_no_late'}
class Rejected(ValueError):pass
def require(pred,msg):
 if not pred:raise Rejected(msg)
def load(path,digest):
 p=Path(path)
 require(p.is_file() and not p.is_symlink(),'reference file missing')
 raw=p.read_bytes()
 require(hashlib.sha256(raw).hexdigest()==digest,'reference hash mismatch')
 return json.loads(raw)

K=1<<73
def power_interval(x,exponent):
 """Independent rational root calculation, fixed grid K."""
 x,exponent=R(x),R(exponent)
 require(R(0)<=x<=1 and exponent>0 and exponent.denominator in (1,2,4),'beta power domain')
 numerator=x.numerator**exponent.numerator*K**exponent.denominator
 denominator=x.denominator**exponent.numerator
 target=numerator//denominator
 q=exponent.denominator
 if q==1:z=target
 elif q==2:z=isqrt(target)
 else:
  z=isqrt(isqrt(target))
 floor=z
 ceil=z if floor**q*denominator==numerator else z+1
 return floor,ceil

def point_density(t,a,b):
 t,a,b=R(t),R(a),R(b)
 if t in (0,1):return 0,0
 s=power_interval(t,a-1);v=power_interval(1-t,b-1)
 return s[0]*v[0]//K,(s[1]*v[1]+K-1)//K

def independent_beta_half(a,b,steps=2048):
 """Rigorous beta-CDF enclosure via original unimodal density, fine grid."""
 a,b=R(a),R(b)
 require(a>1 and b>1 and steps==2048,'unsupported independent grid')
 mode=(a-1)/(a+b-2)
 cumlow=cumhigh=total_low=total_high=0
 for k in range(steps):
  x0,x1=R(k,steps),R(k+1,steps)
  g0=point_density(x0,a,b);g1=point_density(x1,a,b)
  low=min(g0[0],g1[0]);high=max(g0[1],g1[1])
  if x0<=mode<=x1:high=max(high,point_density(mode,a,b)[1])
  total_low+=low;total_high+=high
  if k<steps//2:cumlow+=low;cumhigh+=high
 require(0<cumlow<total_high and 0<total_low<=total_high,'independent integral invalid')
 return R(cumlow,total_high),R(cumhigh,total_low)

def review(cert,protocol,source_dir,producer_cdf_witness):
 require(cert.get('schema')=='FFBBP_D24AV_PARENT_AXIS0_QUARTER_K1_SCOPED_V1','wrong D24AV schema')
 require(cert.get('classification')=='PRIVATE' and cert.get('claim')=='SOFT_ONLY','illegal claim mode')
 require(cert.get('high_fidelity_status')=='NUMERIC_INCONCLUSIVE','high fidelity claim forged')
 for flag in ('full_source_instruction_exact_real_DAG_certified','one_percent_terminal_count_accuracy_proved',
              'continuous_vs_atomic_W_full_TV_bounded_small','real_world_calibration_or_operational_authorization'):
  require(cert.get(flag) is False,'unqualified source claim: '+flag)
 require(cert.get('B001_B068_new_full_task_acceptances')==0,'full original task promoted')
 require(cert.get('k2_quarter_refinement_status')=='OPEN','k2 unproved refinement promoted')
 require(cert.get('parent_axis0_cell_count')==4 and cert.get('parent_axis1_cell_count')==2 and
         cert.get('child_axis0_cell_count')==2 and cert.get('child_axis1_cell_count')==2,'grid scope changed')
 require(cert.get('survivor_Beta_conditional_parent_dependence_preserved') is True,'parent dependence claim missing')
 case=cert.get('case_id');require(case in DIGESTS,'case not pinned')
 root=Path(source_dir);path=Path(protocol)
 require(hashlib.sha256(path.read_bytes()).hexdigest()==PROTOCOL_SHA,'protocol corrupted')
 require(cert['protocol_sha256']==PROTOCOL_SHA and cert['case_sha256']==CASE_SHAS[case],'case/protocol swapped')
 _,model,profile,epochs=admitted_case(path,case)
 group=model.group.base
 require(tuple((f(a),f(b),f(model.group.persistence[j])) for j,(a,b) in enumerate(model.group.beta_initial))==
         ((R(2),R(2),R(9)),(R(5,2),R(2),R(8))),'survivor source Beta transition changed')
 prior=load(root/'evidence/d24au_survivor_cells'/(case+'.D24AU_CERT.json'),DIGESTS[case])
 require(cert['parent_D24AU_sha256']==DIGESTS[case],'parent SHA reference swapped')
 # Check separate high-resolution Beta-density integrals; they must be strictly
 # inside producer's wider low-resolution intervals, and overlap mpmath tests
 # supply only diagnostic, not the formal inclusion premise.
 fine=independent_beta_half(R(17,4),R(35,4))
 witness=producer_cdf_witness
 require(set(witness)=={'parent_u_1_4','parent_u_3_4'},'beta witness incomplete')
 lo,hi=R(witness['parent_u_1_4'][0]),R(witness['parent_u_1_4'][1])
 require(0<lo<=fine[0]<=fine[1]<=hi<1,'independent beta CDF violates asserted enclosure')
 left,right=R(witness['parent_u_3_4'][0]),R(witness['parent_u_3_4'][1])
 require((left,right)==(1-hi,1-lo),'original conditional beta symmetry incorrectly handled')
 # Parent quarter Beta(2,2) masses are elementary and sum exactly one.
 qmass=[(3*R(i+1,4)**2-2*R(i+1,4)**3)-(3*R(i,4)**2-2*R(i,4)**3) for i in range(4)]
 require(sum(qmass)==1 and all(x>0 for x in qmass),'birth quarter partition does not normalize')
 # Check actual frozen k=1 survival population kernel INCLUDING extinct+late.
 tested=0
 for site in (0,1):
  state=(0,1,((0,site,0),),((0,),))
  actual={(tuple(mask),late):R.from_float(prob) for mask,late,prob in group.population_kernel(state)}
  require(((),1) in actual and ((0,),0) in actual and ((0,),1) in actual,'source event alternatives missing')
  for late in (0,1):
   low,high=exact_mask_probability(model,(site,),False,(0,),late)
   require(low-R(1,10**12)<=actual[((0,),late)]<=high+R(1,10**12),'source survival event wrong')
   tested+=1
 old_hist={r['history']:r for r in prior['history_intervals']}
 new_hist={r['history']:r for r in cert['history_intervals']}
 require(len(old_hist)==len(new_hist)==10 and set(old_hist)==set(new_hist),'ten source histories not preserved')
 require(set(cert['two_k1_survivor_histories_refined'])==HISTORY_K1,'k1 refinements missing')
 require(set(cert['two_k2_survivor_histories_retained_D24AU'])==HISTORY_K2,'k2 inheritance not explicit')
 details=cert['survivor_history_details'];require(set(details)==HISTORY_K1,'unauthorized history refinement')
 tightened=0
 for name in HISTORY_K1:
  x=details[name];p=old_hist[name]
  a,b=R(p['lower_exact']),R(p['upper_exact'])
  require((R(x['prior_lower_exact']),R(x['prior_upper_exact']))==(a,b),'parent history bounds changed')
  components=x['field_pairs'];require(set(components)=={'0,0','0,1','1,0','1,1'},'source field combinations missing')
  low=sum((R(z['lo']) for z in components.values()),R(0))
  high=sum((R(z['hi']) for z in components.values()),R(0))
  require((low,high)==(R(x['quarter_raw_lower_exact']),R(x['quarter_raw_upper_exact'])),'field normalization forged')
  l,u=max(a,low),min(b,high)
  require(0<l<=u and (R(x['lower_exact']),R(x['upper_exact']))==(l,u),'refinement not a valid intersection')
  require(x['strictly_improved'] is (l>a or u<b),'false history improvement flag')
  tightened+=int(l>a or u<b)
 require(cert['strictly_improved_survivor_histories']==tightened,'incorrect improvement count')
 rows=[]
 for key,r in new_hist.items():
  old=old_hist[key]
  require(r['terminal_count']==old['terminal_count'],'terminal count changed')
  expected=(R(details[key]['lower_exact']),R(details[key]['upper_exact'])) if key in details else (R(old['lower_exact']),R(old['upper_exact']))
  require((R(r['lower_exact']),R(r['upper_exact']))==expected,'history source mass corrupted')
  require(r['parentquarter_compared'] is (key in details),'wrong parent-quarter coverage')
  rows.append((r['terminal_count'],*expected))
 zlo=max(R(prior['continuous_evidence_lower_exact']),sum((x[1] for x in rows),R(0)))
 zhi=min(R(prior['continuous_evidence_upper_exact']),sum((x[2] for x in rows),R(0)))
 require(0<zlo<=zhi,'invalid positive evidence denominator')
 require((zlo,zhi)==(R(cert['continuous_evidence_lower_exact']),R(cert['continuous_evidence_upper_exact'])),'evidence enclosure altered')
 posterior=[]
 for n in range(3):
  support=[(l,h) for cn,l,h in rows if cn==n];other=[(l,h) for cn,l,h in rows if cn!=n]
  a=sum((x[0] for x in support),R(0));b=sum((x[1] for x in support),R(0))
  c=sum((x[0] for x in other),R(0));d=sum((x[1] for x in other),R(0))
  posterior.append([max(a/(a+d),a/zhi),min(b/(b+c),b/zlo,R(1))])
 for i in range(3):
  posterior[i][0]=max(posterior[i][0],R(1)-sum((posterior[j][1] for j in range(3) if j!=i),R(0)))
  posterior[i][1]=min(posterior[i][1],R(1)-sum((posterior[j][0] for j in range(3) if j!=i),R(0)))
  require(0<=posterior[i][0]<=posterior[i][1]<=1,'probability rectangle invalid')
  require((posterior[i][0],posterior[i][1])==(R(cert['count_posterior_intervals'][i]['lo']),R(cert['count_posterior_intervals'][i]['hi'])),'posterior bounds altered')
 q=list(map(R,prior['finite_q2_count_posterior_exact']))
 require(q==list(map(R,cert['finite_q2_count_posterior_exact'])) and sum(q)==1,'finite q2 measure changed')
 tv=max(max(abs(q[n]-row[0]),abs(q[n]-row[1])) for n,row in enumerate(posterior))
 require(tv==R(cert['D24AV_count_TV_upper_exact']),'TV upper falsified')
 require(tv<=R(prior['D24AU_count_TV_upper_exact'])==R(cert['D24AU_count_TV_upper_exact']),'loss of inherited source bound')
 return {'schema':'FFBBP_D24AV_INDEPENDENT_REVIEW_V1','classification':'PRIVATE','claim':'SOFT_ONLY',
    'case_id':case,'result':'PASS_SCOPED_RATIONAL_PARENT_CDF_AND_POSTERIOR_COMPOSITION_ONLY',
    'independent_beta_2048_cdf_lower_exact':str(fine[0]),'independent_beta_2048_cdf_upper_exact':str(fine[1]),
    'producer_beta_1024_contains_independent_2048':True,'source_k1_mask_and_late_events_checked':tested,
    'all_ten_history_classes_preserved':True,'k2_parent_quarter_refinement_still_open':True,
    'k1_histories_tightened':tightened,'count_TV_upper_exact':str(tv),
    'high_fidelity_or_physical_validation':False,'full_source_instruction_DAG_reviewed':False,
    'complete_original_backlog_tasks_accepted':0}
