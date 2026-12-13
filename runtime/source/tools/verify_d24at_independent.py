"""D24AT verifier: independent site-simplex vertex enumeration and Beta masses.

Does NOT import ffbbp.d24at_birth_cell_envelopes or its greedy optimizer.
The inherited source model, Taylor exponential and Gaussian intervals remain
explicit conditional premises; no general source instruction proof is issued.
"""
from __future__ import annotations
from itertools import product
from fractions import Fraction as F
from math import isqrt
from pathlib import Path
import hashlib,json
from functools import lru_cache
from ffbbp.d24ar_global_envelope import f,exp_bounds,gauss_clutter,ordered,_source_pop_first_bounds,_event_conditional_bounds,PROTOCOL_SHA,CASE_SHAS
from ffbbp.b017_build3_source_bounds import admitted_case
from tools.verify_d24as_independent import vertex_bracket

CASES={
'C06_B1_unavailable_unscheduled':'1738a8bb255b31c06ebf3bd285b013eed04cf32888a7e31a4cd241925106b4b1',
'C08_B1_shift_minus025':'960c1edf0e2fea95964bb4ce4b53b6fa4e863f26dc3696337afe5d0ba0f4243f'}
class Reject(ValueError):pass

@lru_cache(8192)
def exact_exp(x):return exp_bounds(x)
@lru_cache(2048)
def exact_gauss(x,mu,var):return gauss_clutter(x,mu,var)

def demand(ok,why):
 if not ok:raise Reject(why)

def source_json(path,sha):
 p=Path(path);demand(p.is_file() and not p.is_symlink(),'source unavailable')
 buf=p.read_bytes();demand(hashlib.sha256(buf).hexdigest()==sha,'SHA mismatch inherited object')
 return json.loads(buf)

def sqrt_interval_half():
 # independent integer square root on exact decimal-rational grid
 scale=10**30
 k=isqrt(scale*scale//2)
 lo,hi=F(k,scale),F(k+1,scale)
 demand(lo*lo<=F(1,2)<=hi*hi,'sqrt bound failed')
 return lo,hi

def beta_probability(axis,half):
 demand(axis in (0,1) and half in (0,1),'birth shape/cell out of scope')
 if axis==0:
  a=F(1,2)
  mass=3*a*a-2*a*a*a
  return (mass,mass) if half==0 else (1-mass,1-mass)
 # Integral of Beta(5/2,2) density 35/4*w^(3/2)(1-w)
 x=F(1,2);coef=x*x*(7-5*x)/2
 sl,su=sqrt_interval_half();cdf=(coef*sl,coef*su)
 if half==0:return cdf
 return 1-cdf[1],1-cdf[0]

def wresponse(field,box):
 demand(len(field)==len(box)==2,'only original two Beta axes')
 lo=hi=F(0)
 for a,ab in zip(field,box):
  a=f(a);u,v=ab
  demand(0<=u<=v<=1,'invalid W box')
  lo+=min(a*u,a*v);hi+=max(a*u,a*v)
 return lo,hi

def spatial_probs(base,fi,cell,together):
 n=len(cell);responses=[wresponse(base.field_values[fi],box) for box in cell]
 potentials={}
 for sites in product((0,1),repeat=n):
  rat=F(1);low=high=F(0)
  for s,br in zip(sites,responses):
   rat*=f(base.birth_site[s]);g=f(base.field_motion_gain)*(2*s-1)
   low+=min(g*br[0],g*br[1]);high+=max(g*br[0],g*br[1])
  if n==2 and sites[0]==sites[1]:
   add=f(base.group_motion_coupling if together else base.nongroup_motion_coupling)
   low+=add;high+=add
  potentials[sites]=(rat*exact_exp(low)[0],rat*exact_exp(high)[1])
 probability={}
 for sites,(a,b) in potentials.items():
  restlo=sum((v[0] for t,v in potentials.items() if t!=sites),F(0))
  resthi=sum((v[1] for t,v in potentials.items() if t!=sites),F(0))
  probability[sites]=ordered(a/(a+resthi),b/(b+restlo))
 demand(sum(a for a,b in probability.values())<=1<=sum(b for a,b in probability.values()),'invalid Gibbs simplex')
 return probability,responses

def sensor(m,profile,op,status,sign,responses,sites,extents):
 catalog=m.observation.sensors[op.sensor_id]
 factor=1+sign*f(profile.relative_count_gain)
 demand(factor>0,'bad count nuisance')
 clutter=factor*f(catalog['clutter_rate'])
 terms=[]
 for s,e,br in zip(sites,extents,responses):
  z=s*m.observation.E+e
  gain=f(m.field_return_gain)
  tlo,thi=(gain*br[0],gain*br[1])
  exp_lo=exact_exp(min(tlo,thi))[0];exp_hi=exact_exp(max(tlo,thi))[1]
  terms.append((z,factor*f(catalog['rates'][z])*exp_lo,factor*f(catalog['rates'][z])*exp_hi))
 sumlo=clutter+sum((a for z,a,b in terms),F(0))
 sumhi=clutter+sum((b for z,a,b in terms),F(0))
 demand(sumhi<=16,'outside Taylor scope')
 void=(exact_exp(-sumhi)[0],exact_exp(-sumlo)[1])
 if status=='UNAVAILABLE':
  demand(not op.marks,'unavailable with mark')
  return F(1),F(1)
 if status=='SCHEDULED_MISSING':
  demand(not op.marks,'missing with mark')
  a=1-f(profile.report_nonempty);g=f(profile.report_nonempty)-f(profile.report_empty)
  return ordered(a+min(g*void[0],g*void[1]),a+max(g*void[0],g*void[1]))
 demand(status=='ACTIVE','unmatched original status')
 if not op.marks:return ordered(void[0]*f(profile.report_empty),void[1]*f(profile.report_empty))
 demand(len(op.marks)==1 and len(op.marks[0])==1,'not frozen one-mark law')
 y=f(op.marks[0][0]);bias=sign*f(profile.mark_bias[0]);
 cpdf=exact_gauss(y,f(catalog['clutter_mean'][0])+bias,f(catalog['clutter_covariance'][0][0]))
 lower=clutter*cpdf[0];upper=clutter*cpdf[1]
 for z,low,high in terms:
  h=exact_gauss(y,f(catalog['means'][z][0])+bias,f(catalog['covariances'][z][0][0]))
  lower+=low*h[0];upper+=high*h[1]
 v=f(profile.report_nonempty)
 return ordered(v*void[0]*lower,v*void[1]*upper)

def joint_source(m,p,epoch,responses,sites,extents):
 rho=f(p.shared_state_probability)
 signs=((0,1-rho),(-1,rho/2),(1,rho/2))
 demand(sum(w for s,w in signs)==1,'nuisance sign prior invalid')
 low=high=F(0)
 for sign,w in signs:
  a=b=F(1)
  for op in epoch.epoch.opportunities:
   ll,uu=sensor(m,p.sensors[op.sensor_id],op,epoch.status(op.sensor_id),sign,responses,sites,extents)
   a*=ll;b*=uu
  low+=w*a;high+=w*b
 return ordered(low,high)

def stage(m,p,ep,field,boxes,together):
 ps,responses=spatial_probs(m.group.base,field,boxes,together)
 likelihood={}
 for sites in ps:
  lo=hi=F(0)
  for ext in product((0,1),repeat=len(boxes)):
   mass=F(1)
   for site,e in zip(sites,ext):mass*=f(m.extent_initial_by_site[site][e])
   ll,uu=joint_source(m,p,ep,responses,sites,ext)
   lo+=mass*ll;hi+=mass*uu
  likelihood[sites]=ordered(lo,hi)
 return vertex_bracket(ps,likelihood)

def integrated(m,p,ep,field,n):
 demand(n in (1,2),'original newborn-only count')
 lower=upper=F(0)
 for bits in product((0,1),repeat=2*n):
  boxes=tuple(tuple((F(bits[2*i+j],2),F(bits[2*i+j]+1,2)) for j in range(2)) for i in range(n))
  problo=probhi=F(1)
  for j,bit in enumerate(bits):
   a,b=beta_probability(j%2,bit);problo*=a;probhi*=b
  allowed=[stage(m,p,ep,field,boxes,g) for g in ((False,True) if n==2 else (False,))]
  lower+=problo*min(a for a,b in allowed)
  upper+=probhi*max(b for a,b in allowed)
 return ordered(lower,upper)

def review(c,protocol,source_dir):
 demand(c.get('schema')=='FFBBP_D24AT_NO_SURVIVOR_BETA_CELL_ENVELOPES_V1','certificate identity')
 demand(c.get('classification')=='PRIVATE' and c.get('claim')=='SOFT_ONLY','scope elevated')
 for k in ('survivor_weight_integration_newly_proved','source_instruction_exact_real_DAG_globally_proved',
           'continuous_W_atomic_W_full_TV_small_proved','one_percent_count_accuracy_proved',
           'real_world_operational_attribution_or_privacy_authorized','full_backlog_task_acceptance'):
  demand(c.get(k) is False,'unsafe promotion '+k)
 demand(c.get('all_ten_history_source_bounds_retained') is True,'history coverage missing')
 case=c.get('case_id');demand(case in CASES,'not original C06/C08')
 protocol=Path(protocol)
 demand(hashlib.sha256(protocol.read_bytes()).hexdigest()==PROTOCOL_SHA,'protocol not frozen')
 _,m,p,epochs=admitted_case(protocol,case)
 demand(c.get('protocol_sha256')==PROTOCOL_SHA and c.get('case_sha256')==CASE_SHAS[case],'wrong case identity')
 root=Path(source_dir)
 prev=source_json(root/'evidence/d24as_field_site'/(case+'.D24AS_CONDITIONAL.json'),CASES[case])
 demand(c.get('parent_D24AS_sha256')==CASES[case],'parent digest mismatch')
 gt=sum((f(x) for x in m.group.base.group_event_weights),F(0));base=m.group.base
 initial=_source_pop_first_bounds(base);nxt=_event_conditional_bounds(base,0)[0]
 history={x['history']:x for x in prev['history_envelopes']}
 specs=[('0_births_1_late',0,1),('0_births_2_late',0,2),
        ('1_births_extinct_1_late',1,1),('1_births_extinct_no_late',1,0),
        ('2_births_extinct_no_late',2,0)]
    
 cache={}
 def ep(t,ff,n):
  key=(t,ff,n)
  if key not in cache:
   if n==0:
    cache[key]=tuple(map(F,prev['field_count_survivor_conditional_epoch_bounds'][f'{t},{ff},0,0']))
   else:
    cache[key]=integrated(m,p,epochs[t],ff,n)
  return cache[key]
 for name,k,j in specs:
  row=c['no_survivor_history_refinements'][name]
  demand((row['k_first_births'],row['survivors'],row['j_late_births'])==(k,0,j),'wrong source no-survivor history')
  L=U=F(0)
  for f0,f1 in product((0,1),repeat=2):
   fieldmass=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gt**2
   ind0=ep(0,f0,k);ind1=ep(1,f1,j)
   stage=c['no_survivor_history_refinements'][name]['field_pair_beta_cell_epoch_bounds'][f'{f0},{f1}']
   a,b=map(F,stage['epoch0']);d,e=map(F,stage['epoch1'])
   demand(0<a<=ind0[0]<=ind0[1]<=b,'independent epoch0 integration not enclosed')
   demand(0<d<=ind1[0]<=ind1[1]<=e,'independent epoch1 integration not enclosed')
   L+=fieldmass*initial[k][0]*_event_conditional_bounds(base,k)[0][(0,j)][0]*a*d
   U+=fieldmass*initial[k][1]*_event_conditional_bounds(base,k)[0][(0,j)][1]*b*e
  demand(tuple(map(F,row['unintersected']))==(L,U),'history arithmetic wrong')
  l=max(L,F(history[name]['lower_exact']));u=min(U,F(history[name]['upper_exact']))
  demand(tuple(map(F,row['intersected']))==(l,u),'history intersection wrong')
 demand(c.get('five_no_survivor_histories_only')==[z[0] for z in specs],'wrong newly proved scope')
 vals=[]
 demand(len(c.get('history_intervals',[]))==len(history)==10,'ten histories missing')
 for entry in c['history_intervals']:
  name=entry['history']; old=history[name]
  demand(entry['terminal_count']==old['survivors']+old['late_births'],'count identity wrong')
  l,u=map(F,c['no_survivor_history_refinements'][name]['intersected']) if name in c['no_survivor_history_refinements'] else (F(old['lower_exact']),F(old['upper_exact']))
  demand(entry['refined'] is (name in c['no_survivor_history_refinements']),'refined scope wrong')
  demand((F(entry['lower_exact']),F(entry['upper_exact']))==(l,u),'history replacement wrong')
  vals.append((entry['terminal_count'],l,u))
 zmin=max(sum((x[1] for x in vals),F(0)),F(prev['source_evidence_lower_exact']))
 zmax=min(sum((x[2] for x in vals),F(0)),F(prev['source_evidence_upper_exact']))
 demand(0<zmin<=zmax,'no positive evidence')
 demand((F(c['global_source_continuous_evidence_lower_exact']),F(c['global_source_continuous_evidence_upper_exact']))==(zmin,zmax),'evidence false')
 boxes=[]
 for count in range(3):
  l=sum((a for n,a,b in vals if n==count),F(0));u=sum((b for n,a,b in vals if n==count),F(0))
  otherlo=sum((a for n,a,b in vals if n!=count),F(0));otherhi=sum((b for n,a,b in vals if n!=count),F(0))
  boxes.append([max(l/(l+otherhi),l/zmax),min(u/(u+otherlo),u/zmin,F(1))])
 for j in range(3):
  boxes[j][0]=max(boxes[j][0],1-sum((boxes[k][1] for k in range(3) if k!=j),F(0)))
  boxes[j][1]=min(boxes[j][1],1-sum((boxes[k][0] for k in range(3) if k!=j),F(0)))
  demand(0<=boxes[j][0]<=boxes[j][1]<=1,'count boxes infeasible')
 demand([(x['count'],F(x['lo']),F(x['hi'])) for x in c['count_posterior_intervals']]==[(i,x[0],x[1]) for i,x in enumerate(boxes)],'count box false')
 qs=[F(x) for x in prev['source_issued_finite_q2_COUNT_posterior_exact']]
 demand(c['finite_q2_count_posterior_exact']==[str(x) for x in qs],'q2 projection not inherited')
 tv=max(max(abs(qs[i]-boxes[i][0]),abs(qs[i]-boxes[i][1])) for i in range(3))
 demand(F(c['new_D24AT_count_TV_upper_exact'])==tv,'certified TV erroneous')
 demand(tv<F(c['parent_D24AS_count_TV_upper_exact'])==F(prev['D24AS_source_count_TV_upper_exact']),'no strict improvement')
 demand(F(c['new_D24AT_count_TV_upper_outward_12dp'])>=tv,'outward decimal went inward')
 demand(c.get('high_fidelity_status')=='NUMERIC_INCONCLUSIVE','high fidelity misreported')
 return {'schema':'FFBBP_D24AT_INDEPENDENT_BETA_CELL_VERIFICATION_V1','decision':'PASS_SCOPED_FIVE_NO_SURVIVOR_HISTORIES_ONLY',
         'case_id':case,'source_sha256':CASES[case],'counts':3,'history_classes':len(vals),'birth_new_history_classes':5,
         'new_count_TV_upper_exact':str(tv),'continuous_W_full_TV_claim':False}
