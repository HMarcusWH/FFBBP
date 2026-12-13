"""Independently arranged D24AS verifier; does NOT import D24AS producer.

Enumerates every vertex of the bounding site simplex, rather than the
producer's greedy mass allocation. Reconstructs independent source interval
branches from the original model and inherited D24AR scalar enclosures.
This checks the *new* field/site/extent composition; the original full
source instruction DAG / real-world sensor physics is NOT independently proved.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from pathlib import Path
from math import factorial
import hashlib,json

from ffbbp.d24ar_global_envelope import (f,exp_bounds,gauss_clutter,ordered,lo,hi,
    _source_pop_first_bounds,_event_conditional_bounds,HISTORY_CLASSES,PROTOCOL_SHA,CASE_SHAS)
from ffbbp.b017_build3_source_bounds import admitted_case

class ReviewRefusal(ValueError):pass

exp_cached=lru_cache(maxsize=8192)(exp_bounds)
gauss_cached=lru_cache(maxsize=8192)(gauss_clutter)

D24AR={
'C06_B1_unavailable_unscheduled':'b3aec42fe64ac38148d100fb1ea71323372e4d01086c4477c26ea7ada1ff5231',
'C08_B1_shift_minus025':'6ccef8d6f6fc48661d926e44b0061ae1ff0c20a57d565188a466fe32866ef75c'}
Q2={
'C06_B1_unavailable_unscheduled':'a8d069f7e1665621af296facf38d03ac40ce19a695aa5d99cc8045c8372adcb6',
'C08_B1_shift_minus025':'a9896a1563575f6997702ae341fd6a1a4c8cef87b7879076fa59b56d47e02b1b'}
POINT='1fba04da5fc5b60b601f51fcd4b2271b8f0c46afa78eba5805cacd34bc7291a3'

def require(flag,msg):
 if not flag:raise ReviewRefusal(msg)

def authenticated(path,sha):
 p=Path(path);require(p.is_file() and not p.is_symlink(),'missing/linked inherited evidence')
 content=p.read_bytes();require(hashlib.sha256(content).hexdigest()==sha,'inherited evidence sha mismatch')
 return json.loads(content)

def field_bracket(vs):
 v=[f(x) for x in vs]
 return sum((x for x in v if x<0),Q(0)),sum((x for x in v if x>0),Q(0))

def interval_potential(b,field,n,old_sites,together):
 candidate={}
 lo_w,hi_w=field_bracket(b.field_values[field]);gain=f(b.field_motion_gain)
 for sts in product((0,1),repeat=n):
  src=Q(1);low=high=Q(0)
  for k,site in enumerate(sts):
   src*=f(b.motion_transition[old_sites[k]][site] if k<len(old_sites) else b.birth_site[site])
   coeff=gain*(2*site-1)
   low+=min(coeff*lo_w,coeff*hi_w);high+=max(coeff*lo_w,coeff*hi_w)
  if n==2 and sts[0]==sts[1]:
   pair=f(b.group_motion_coupling if together else b.nongroup_motion_coupling)
   low+=pair;high+=pair
  lower=exp_cached(low)[0];upper=exp_cached(high)[1]
  require(src>0 and lower>0 and upper>=lower,'invalid spatial potential')
  candidate[sts]=(src*lower,src*upper)
 res={}
 for k,(a,bmax) in candidate.items():
  l=sum((v[0] for j,v in candidate.items() if k!=j),Q(0))
  u=sum((v[1] for j,v in candidate.items() if k!=j),Q(0))
  res[k]=ordered(a/(a+u),bmax/(bmax+l))
 require(sum(v[0] for v in res.values())<=1<=sum(v[1] for v in res.values()),'simplex excludes spatial probability')
 return res

def vertex_bracket(p,likelihood):
 """Enumerate all vertices of box-simplex polytope, independent from greedy LP."""
 keys=tuple(p)
 require(set(keys)==set(likelihood),'likelihood and spatial sites differ')
 bestlo=None;besthi=None
 for free in range(len(keys)):
  others=[k for j,k in enumerate(keys) if j!=free]
  for bits in product((0,1),repeat=len(others)):
   proposal={k:(p[k][bit]) for k,bit in zip(others,bits)}
   proposal[keys[free]]=1-sum(proposal.values(),Q(0))
   if not (p[keys[free]][0]<=proposal[keys[free]]<=p[keys[free]][1]):continue
   a=sum((proposal[k]*likelihood[k][0] for k in keys),Q(0))
   b=sum((proposal[k]*likelihood[k][1] for k in keys),Q(0))
   bestlo=a if bestlo is None else min(bestlo,a)
   besthi=b if besthi is None else max(besthi,b)
 require(bestlo is not None and besthi is not None,'site probability polytope has no vertices')
 return ordered(bestlo,besthi)

def sensor_emission(m,profile,op,status,sgn,field,sites,extents):
 sensor=m.observation.sensors[op.sensor_id]
 gain=1+sgn*f(profile.relative_count_gain)
 require(gain>0,'nonpositive relative gain')
 cl=gain*f(sensor['clutter_rate'])
 require(cl>0,'clutter must be positive')
 wl,wh=field_bracket(m.group.base.field_values[field]);coeff=f(m.field_return_gain)
 emlo,emhi=exp_cached(min(wl*coeff,wh*coeff))[0],exp_cached(max(wl*coeff,wh*coeff))[1]
 tar=[]
 for s,e in zip(sites,extents):
  index=s*m.observation.E+e
  v=gain*f(sensor['rates'][index]);tar.append((index,v*emlo,v*emhi))
 rate_min=cl+sum((a for k,a,b in tar),Q(0))
 rate_max=cl+sum((b for k,a,b in tar),Q(0))
 void=(exp_cached(-rate_max)[0],exp_cached(-rate_min)[1])
 if status=='UNAVAILABLE':
  require(not op.marks,'unavailable emitted marks')
  return Q(1),Q(1)
 if status=='SCHEDULED_MISSING':
  require(not op.marks,'missing reported marks')
  a=1-f(profile.report_nonempty);bb=f(profile.report_nonempty)-f(profile.report_empty)
  return ordered(a+min(void[0]*bb,void[1]*bb),a+max(void[0]*bb,void[1]*bb))
 require(status=='ACTIVE','unknown sensor opportunity')
 if len(op.marks)==0:return ordered(void[0]*f(profile.report_empty),void[1]*f(profile.report_empty))
 require(len(op.marks)==1 and len(op.marks[0])==1,'not original one-scalar Janossy')
 mark=f(op.marks[0][0]);bias=sgn*f(profile.mark_bias[0]);clmean=f(sensor['clutter_mean'][0])+bias
 clpdf=gauss_cached(mark,clmean,f(sensor['clutter_covariance'][0][0]))
 addlo,addhi=cl*clpdf[0],cl*clpdf[1]
 for j,plo,phi in tar:
  gp=gauss_cached(mark,f(sensor['means'][j][0])+bias,f(sensor['covariances'][j][0][0]))
  addlo+=plo*gp[0];addhi+=phi*gp[1]
 return ordered(void[0]*addlo*f(profile.report_nonempty),void[1]*addhi*f(profile.report_nonempty))

def epoch_site_likelihood(m,pro,ep,field,site_tuple,ext_tuple):
 r=f(pro.shared_state_probability)
 signs=[(0,1-r),(-1,r/2),(1,r/2)]
 require(sum(p for sg,p in signs)==1,'invalid shared nuisance')
 L=U=Q(0)
 for sg,p in signs:
  lo0=hi0=Q(1)
  for op in ep.epoch.opportunities:
   xlo,xhi=sensor_emission(m,pro.sensors[op.sensor_id],op,ep.status(op.sensor_id),sg,field,site_tuple,ext_tuple)
   lo0*=xlo;hi0*=xhi
  L+=p*lo0;U+=p*hi0
 return ordered(L,U)

def one_epoch_config(m,pro,ep,field,n,oldsites,oldextent,together):
 p=interval_potential(m.group.base,field,n,oldsites,together)
 obs={}
 for sites in p:
  ll=uu=Q(0)
  for ext in product((0,1),repeat=n):
   a=Q(1)
   for i,(s,e) in enumerate(zip(sites,ext)):
    raw=(m.extent_transition_by_site[s][oldextent[i]] if i<len(oldextent) else m.extent_initial_by_site[s])
    a*=f(raw[e])
   vl,vu=epoch_site_likelihood(m,pro,ep,field,sites,ext)
   ll+=a*vl;uu+=a*vu
  obs[sites]=ordered(ll,uu)
 return vertex_bracket(p,obs)

def envelope(m,pro,ep,field,n,s):
 if not (0<=s<=n<=2):raise ReviewRefusal('invalid history/field event count')
 possible=[]
 for sites in product((0,1),repeat=s):
  for ext in product((0,1),repeat=s):
   for together in ((True,False) if n==2 else (False,)):
    possible.append(one_epoch_config(m,pro,ep,field,n,sites,ext,together))
 return ordered(min(a for a,b in possible),max(b for a,b in possible))

def review(candidate,protocol,d24ar_dir,q2dir,pointwise):
 require(candidate.get('schema')=='FFBBP_D24AS_FIELD_SITE_CONDITIONAL_CONTINUOUS_BETA_ENVELOPE_V1','unexpected certificate schema')
 require(candidate.get('classification')=='PRIVATE' and candidate.get('claim')=='SOFT_ONLY','claim illegally promoted')
 require(candidate.get('decision')=='PASS_SCOPED_ANALYTIC_FIELD_SITE_SOURCE_ENVELOPES_HIGH_FIDELITY_NUMERIC_INCONCLUSIVE','wrong scoped status')
 require(candidate.get('all_10_source_physical_history_classes_covered') is True,'ten original histories claimed absent')
 for guard in ['global_exact_real_source_instruction_interval_DAG_fully_proved','continuous_W_vs_atomic_q2_full_TV_small_certified','full_jHGCO_or_real_world_causal_claim_certified','full_original_backlog_task_accepted']:
  require(candidate.get(guard) is False,'forged full-scope assurance: '+guard)
 case=candidate.get('case_id');require(case in D24AR,'original source only')
 require(Path(protocol).is_file() and hashlib.sha256(Path(protocol).read_bytes()).hexdigest()==PROTOCOL_SHA,'source protocol mismatch')
 _,m,pro,epochs=admitted_case(Path(protocol),case)
 original=authenticated(Path(d24ar_dir)/(case+'.D24AR_GLOBAL.json'),D24AR[case])
 q2=authenticated(Path(q2dir)/(case+'.indexed_q2_manifest.json'),Q2[case])
 qbin=Path(q2dir)/(case+'.indexed_q2.bin')
 require(qbin.is_file() and not qbin.is_symlink() and qbin.stat().st_size==1153156*9,'q2 indexed bytes invalid')
 require(hashlib.sha256(qbin.read_bytes()).hexdigest()==q2.get('data_sha256'),'q2 bytes changed')
 require(candidate.get('model_sha256')==m.model_digest==q2['model_sha256']==original['model_sha256'],'model identity mismatch')
 require(candidate.get('protocol_sha256')==PROTOCOL_SHA==q2['protocol_sha256'],'protocol identity mismatch')
 require(candidate.get('observation_sha256')==CASE_SHAS[case],'observation changed')
 require(candidate.get('d24ar_certificate_sha256')==D24AR[case],'different parent D24AR')
 require(candidate.get('build3i3_index_manifest_sha256')==Q2[case],'different q2')
 require(candidate.get('D24AQ_pointwise_sha256')==POINT,'pointwise evidence identity missing')
 data=authenticated(pointwise,POINT);require(any(x['case_id']==case for x in data['cases']),'pointwise case missing')
 cfg={}
 for row in candidate.get('field_count_survivor_conditional_epoch_bounds',{}):
  t,field,n,s=map(int,row.split(','))
  require(t in (0,1) and field in (0,1) and s<=n<=2,'invalid bound index')
  independent=envelope(m,pro,epochs[t],field,n,s)
  reported=tuple(map(Q,candidate['field_count_survivor_conditional_epoch_bounds'][row]))
  require(0<reported[0]<=independent[0]<=independent[1]<=reported[1],
          'producer conditional epoch interval does not enclose independent vertex interval')
  cfg[(t,field,n,s)]=reported
 require(len(cfg)==len(candidate.get('field_count_survivor_conditional_epoch_bounds',{}))==18,'wrong source epoch subcase count')
 # The generator rounds outwards at more intermediate steps than this reviewer.
 # Equality of endpoint strings is neither expected nor mathematically required;
 # each asserted producer interval must CONTAIN the independent enclosure.
 require(candidate.get('field_conditioned_response_intervals')==[[str(a) for a in field_bracket(row)] for row in m.group.base.field_values],'field range false')
 base=m.group.base;gt=sum((f(x) for x in base.group_event_weights),Q(0));
 priors=_source_pop_first_bounds(base)
 next_prob={k:_event_conditional_bounds(base,k)[0] for k in range(3)}
 hist=[];reported=candidate.get('history_envelopes')
 require(type(reported) is list and len(reported)==10,'not every original history')
 for index,(name,k,s,j) in enumerate(HISTORY_CLASSES):
  a=b=Q(0)
  for f0 in range(2):
   for f1 in range(2):
    fac=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gt*gt
    aa,bb=priors[k];cc,dd=next_prob[k][(s,j)]
    e,f_hi=cfg[(0,f0,k,0)];g,h=cfg[(1,f1,s+j,s)]
    a+=fac*aa*cc*e*g;b+=fac*bb*dd*f_hi*h
  pre=original['source_history_classes'][index]
  require(pre['history']==name,'original source histories reordered')
  low=max(a,Q(pre['source_integral_lower_exact']));up=min(b,Q(pre['source_integral_upper_exact']))
  require(low>0 and low<=up,'independent source history invalid')
  row=reported[index]
  require((row.get('history'),row.get('first_births'),row.get('survivors'),row.get('late_births'))==(name,k,s,j),'wrong physical-history identity')
  require(Q(row['unintersected_field_site_bound_lower_exact'])==a and Q(row['unintersected_field_site_bound_upper_exact'])==b,'producer history bound not reproduced')
  require(Q(row['lower_exact'])==low and Q(row['upper_exact'])==up,'new source class enclosure invalid')
  hist.append((s+j,low,up))
 zlo=max(sum((a for k,a,b in hist),Q(0)),Q(original['global_continuous_evidence_lower_exact']))
 zhi=min(sum((b for k,a,b in hist),Q(0)),Q(original['global_continuous_evidence_upper_exact']))
 require(0<zlo<=zhi,'positive evidence not established')
 require(Q(candidate['source_evidence_lower_exact'])==zlo and Q(candidate['source_evidence_upper_exact'])==zhi,'source evidence not correct')
 ints=[];rows=candidate.get('W_free_terminal_count_intervals')
 require(len(rows)==3,'wrong count support')
 for i in range(3):
  hit=[(a,b) for k,a,b in hist if k==i];other=[(a,b) for k,a,b in hist if k!=i]
  L=sum((x[0] for x in hit),Q(0));U=sum((x[1] for x in hit),Q(0));Olo=sum((x[0] for x in other),Q(0));Ohi=sum((x[1] for x in other),Q(0))
  ints.append((max(L/(L+Ohi),L/zhi),min(U/(U+Olo),U/zlo,Q(1))))
 for i,entry in enumerate(rows):
  low=max(ints[i][0],1-sum(ints[j][1] for j in range(3) if j!=i))
  high=min(ints[i][1],1-sum(ints[j][0] for j in range(3) if j!=i))
  require(entry['terminal_count']==i and Q(entry['lower_exact'])==low and Q(entry['upper_exact'])==high,'count posterior box invalid')
  ints[i]=(low,high)
 nums=[int(v) for v in q2['implicit_joint_mass_scaled']];den=int(q2['normalizer_mass_scaled'])
 require(len(nums)==12 and sum(nums)==den and den>0 and min(nums)>=0,'q2 has invalid marginal')
 q=[Q(sum(nums[4*i:4*i+4]),den) for i in range(3)]
 require(candidate['source_issued_finite_q2_COUNT_posterior_exact']==[str(x) for x in q],'q2 count source mismatch')
 bound=max(max(abs(q[i]-ints[i][0]),abs(q[i]-ints[i][1])) for i in range(3))
 require(Q(candidate['D24AS_source_count_TV_upper_exact'])==bound,'nonrigorous TV inequality')
 require(Q(candidate['D24AR_source_count_TV_upper_exact'])==Q(original['continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_exact']),'parent inaccurate')
 require(bound<=Q(candidate['D24AR_source_count_TV_upper_exact']),'not actual scoped improvement')
 require(Q(candidate['D24AS_source_count_TV_upper_outward_12dp'])>=bound,'decimal upper rounded inward')
 require(candidate['one_percent_source_count_accuracy_certified'] is False,'unqualified high precision claim')
 return {'schema':'FFBBP_D24AS_INDEPENDENT_SOURCE_INTERVAL_REVIEW_V1',
 'case_id':case,'result':'PASS_CONDITIONAL_FIELD_SITE_EXTENT_SOURCE_LAW_ALGEBRA_ONLY',
 'independent_site_simplex_all_vertex_enumeration':True,
 'field_epoch_count_survivor_intervals_checked':len(cfg),
 'all_ten_source_histories_recomposed_exact_rationals':True,
 'positive_continuous_evidence_lower_exact':str(zlo),
 'count_posterior_TV_upper_exact':str(bound),
 'claim':'SOFT_ONLY',
 'full_source_exact_real_instruction_DAG_proved':False,
 'one_percent_accuracy_or_operational_admission':False}
