"""D15 independent numerical diagnostics; NO interval proof or posterior license.

Does not import D15 certified module. Uses the untouched B017 transition_row
for finite q2, independently programmed closed-form two-epoch stratum and a
SciPy Gauss-Jacobi direct 4D Beta Markov integral, plus 110-digit mpmath
pointwise Janossy comparisons. Scientific bounds are produced elsewhere.
"""
from __future__ import annotations
from pathlib import Path
import argparse,json,math
from scipy.special import roots_jacobi
import mpmath as mp
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.common import digest

SCHEMA='FFBBP_D15_INDEPENDENT_SOURCE_Q2_AND_CONTINUOUS_BETA_SURVIVOR_DIAGNOSTIC_V1'

def _gauss(x,mu,var):
 return math.exp(-(x-mu)**2/(2*var))/math.sqrt(2*math.pi*var)

def source_q2_history(model,profile,epochs):
 first=transition_row(model,None,2)
 oldrows=[(w,wt) for w,wt in first if w[0][1]==1 and len(w[0][2])==1]
 n=0;contrib=[]
 for w,p0 in oldrows:
  row=transition_row(model,w,2)
  eligible=[(nw,pr) for nw,pr in row if nw[0][1]==1 and len(nw[0][2])==1 and nw[0][2][0][0]==0]
  n+=len(eligible)
  result=p0*selected_epoch_likelihood(model,w,epochs[0],profile,'A')*math.fsum(tr*selected_epoch_likelihood(model,nw,epochs[1],profile,'A') for nw,tr in eligible)
  contrib.append(result)
 return math.fsum(contrib),len(oldrows),n

def beta_nodes(a,b,order):
 x,w=roots_jacobi(order,b-1,a-1)
 z=[(float(xx+1)/2,float(ww)) for xx,ww in zip(x,w)]
 total=math.fsum(y for x,y in z)
 return [(x,y/total) for x,y in z]

def direct_numeric(model,profile,order):
 b=model.group.base; ob=model.observation.sensors
 rho=profile.shared_state_probability
 signs=((0,1-rho),(-1,rho/2),(1,rho/2))
 lam=b.birth_rate;intensity=math.exp(b.population_coupling)
 birth=lam/(1+lam+lam**2*intensity/2)
 survival=[p/((1-p)*(1+lam)+p*(1+lam*intensity)) for p in b.survival_by_site]
 def psite(r,bases,s):
  x=1/(1+(bases[0]/bases[1])*math.exp(-2*b.field_motion_gain*r))
  return (1-x) if s==0 else x
 def mark0(r,site,extent):
  v=0.
  for sign,prior in signs:
   prob=1.
   for source in ('A','B'):
    prm=profile.sensors[source];z=ob[source]
    gain=1+sign*prm.relative_count_gain
    mean=gain*(z['clutter_rate']+z['rates'][site*2+extent]*math.exp(model.field_return_gain*r))
    void=math.exp(-mean)
    prob*=((1-prm.report_nonempty)+(prm.report_nonempty-prm.report_empty)*void) if source=='A' else prm.report_empty*void
   v+=prior*prob
  return v
 def mark1(r,site,extent):
  v=0.
  for sign,prior in signs:
   aa=profile.sensors['A'];za=ob['A'];ga=1+sign*aa.relative_count_gain
   ta=ga*za['rates'][site*2+extent]*math.exp(model.field_return_gain*r)
   A=aa.report_empty*math.exp(-ga*za['clutter_rate']-ta)
   bb=profile.sensors['B'];zb=ob['B'];gb=1+sign*bb.relative_count_gain
   tb=gb*zb['rates'][site*2+extent]*math.exp(model.field_return_gain*r)
   cn=gb*zb['clutter_rate']
   gm=_gauss(.25,zb['clutter_mean'][0]+sign*bb.mark_bias[0],zb['clutter_covariance'][0][0])
   gt=_gauss(.25,zb['means'][site*2+extent][0]+sign*bb.mark_bias[0],zb['covariances'][site*2+extent][0][0])
   B=bb.report_nonempty*math.exp(-cn-tb)*(cn*gm+tb*gt)
   v+=prior*A*B
  return v
 parent=[beta_nodes(*pair,order) for pair in model.group.beta_initial]
 child=[{w:beta_nodes(pair[0]+k*w,pair[1]+k*(1-w),order) for w,prob in parent[j]}
        for j,(pair,k) in enumerate(zip(model.group.beta_initial,model.group.persistence))]
 total=[]
 for w0,p0 in parent[0]:
  for w1,p1 in parent[1]:
   at_parent=[]
   for x0,q0 in child[0][w0]:
    for x1,q1 in child[1][w1]:
     parts=[]
     for f0 in (0,1):
      r0=math.fsum((b.field_values[f0][0]*w0,b.field_values[f0][1]*w1))
      for s0 in (0,1):
       site0=psite(r0,b.birth_site,s0)
       for ext0 in (0,1):
        first=b.field_initial[f0]*site0*model.extent_initial_by_site[s0][ext0]*survival[s0]*mark0(r0,s0,ext0)
        for f1 in (0,1):
         r1=math.fsum((b.field_values[f1][0]*x0,b.field_values[f1][1]*x1))
         second=math.fsum(psite(r1,b.motion_transition[s0],s1)*math.fsum(
           model.extent_transition_by_site[s1][ext0][e1]*mark1(r1,s1,e1) for e1 in (0,1)) for s1 in (0,1))
         parts.append(first*b.field_transition[f0][f1]*second)
     at_parent.append(q0*q1*math.fsum(parts))
   total.append(p0*p1*math.fsum(at_parent))
 return birth*math.fsum(total)

def _mp_rat(x):
 q,r=float(x).as_integer_ratio();return mp.mpf(q)/r

def high_precision_pointwise(model,profile):
 mp.mp.dps=110
 tests=[]
 for field in (0,1):
  for site in (0,1):
   for extent in (0,1):
    response=sum((_mp_rat(a)*_mp_rat(w) for a,w in zip(model.group.base.field_values[field],(.25,.75))),mp.mpf('0'))
    rho=_mp_rat(profile.shared_state_probability);result=mp.mpf('0')
    for sign,pr in ((0,1-rho),(-1,rho/2),(1,rho/2)):
     value=mp.mpf('1')
     for src in ('A','B'):
      z=model.observation.sensors[src];p=profile.sensors[src]
      gain=1+sign*_mp_rat(p.relative_count_gain)
      target=gain*_mp_rat(z['rates'][site*2+extent])*mp.exp(_mp_rat(model.field_return_gain)*response)
      clutter=gain*_mp_rat(z['clutter_rate'])
      prob=mp.exp(-target-clutter)
      if src=='A':value*=_mp_rat(p.report_empty)*prob
      else:
       gcl=(1/mp.sqrt(2*mp.pi*_mp_rat(z['clutter_covariance'][0][0])))*mp.exp(-(_mp_rat(.25)-_mp_rat(z['clutter_mean'][0])-sign*_mp_rat(p.mark_bias[0]))**2/(2*_mp_rat(z['clutter_covariance'][0][0])))
       gt=(1/mp.sqrt(2*mp.pi*_mp_rat(z['covariances'][site*2+extent][0][0])))*mp.exp(-(_mp_rat(.25)-_mp_rat(z['means'][site*2+extent][0])-sign*_mp_rat(p.mark_bias[0]))**2/(2*_mp_rat(z['covariances'][site*2+extent][0][0])))
       value*=_mp_rat(p.report_nonempty)*prob*(clutter*gcl+target*gt)
     result+=pr*value
    tests.append({'field':field,'site':site,'extent':extent,'true_110_digit':mp.nstr(result,85)})
 return tests

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--scenario',required=True);ap.add_argument('--out',required=True)
 a=ap.parse_args();s=json.loads(Path(a.scenario).read_text());m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile']);es=tuple(SelectedGaussianEpoch.from_dict(t) for t in s['epochs'])
 source,old,child=source_q2_history(m,p,es)
 references={str(n):direct_numeric(m,p,n) for n in (3,5,8)}
 witnesses=high_precision_pointwise(m,p)
 out={'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_PARTIAL_HISTORY_ONLY',
   'model_sha256':m.model_digest,'profile_sha256':digest(p.to_dict()),
   'observations_sha256':digest([e.to_dict() for e in es]),
   'unmodified_source_q2_survivor_history_density_binary64':source,
   'unmodified_source_q2_first_epoch_worlds':old,'unmodified_source_q2_second_epoch_worlds':child,
   'independent_numerical_continuous_Beta_Markov_Gauss_Jacobi':references,
   'source_free_110_digit_one_survivor_marked_Janossy_witnesses':witnesses,
   'diagnostic_only_not_an_interval_certificate':True,
   'does_not_qualify_binary64_source_or_continuous_W_posterior':True}
 Path(a.out).write_text(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+'\n')
 print('D15 q2 survivor',source,'independent direct continuous',references,'110-digit witnesses',len(witnesses))
if __name__=='__main__':main()
