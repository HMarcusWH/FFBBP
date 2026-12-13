"""Source-free 110-digit witnesses for D21 Gibbs and marked Gaussian mixtures.

mpmath is a diagnostic cross-check; exact Fraction interval formulas, not
mpmath's accuracy, carry the mathematical enclosure proof.
"""
from pathlib import Path
from fractions import Fraction as Q
import json,mpmath as mp
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d21_mixed_births import (_mixed_population,_mixed_group_row,
  _mixed_pair_spatial,_survive_newborn_second_mixture)
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants

SCHEMA='FFBBP_D21_INDEPENDENT_110DIGIT_MIXED_GIBBS_GAUSSIAN_WITNESSES_V1'

def F(x):
 q=Q(x)
 return mp.mpf(q.numerator)/mp.mpf(q.denominator)

def gauss(x,mu,var):return mp.exp(-(x-mu)**2/(2*var))/mp.sqrt(2*mp.pi*var)

def normalized_site(model,oldsite,field,together,oldw,neww):
 b=model.group.base;h=F(b.field_motion_gain)
 coupling=F(b.group_motion_coupling if together else b.nongroup_motion_coupling)
 fieldcoef=[F(v) for v in b.field_values[field]]
 dot0=sum((fieldcoef[j]*F(oldw[j]) for j in (0,1)),mp.mpf(0))
 dot1=sum((fieldcoef[j]*F(neww[j]) for j in (0,1)),mp.mpf(0))
 raw=[]
 for s0,s1 in ((0,0),(0,1),(1,0),(1,1)):
  p=F(b.motion_transition[oldsite][s0])*F(b.birth_site[s1])
  log=h*((2*s0-1)*dot0+(2*s1-1)*dot1)+(coupling if s0==s1 else 0)
  raw.append(p*mp.exp(log))
 den=sum(raw);return [v/den for v in raw]

def marked(model,profile,field,sites,exts,weights):
 ff=[F(v) for v in model.group.base.field_values[field]]
 dots=[sum((ff[j]*F(w[j]) for j in (0,1)),mp.mpf(0)) for w in weights]
 rho=F(profile.shared_state_probability);out=mp.mpf(0)
 for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
  if not prob:continue
  sensors=[]
  for src in ('A','B'):
   prm=profile.sensors[src];law=model.observation.sensors[src]
   gain=1+sign*F(prm.relative_count_gain)
   clutter=gain*F(law['clutter_rate'])
   targets=[gain*F(law['rates'][sites[i]*model.observation.E+exts[i]])*
                mp.exp(F(model.field_return_gain)*dots[i]) for i in (0,1)]
   void=mp.exp(-clutter-sum(targets))
   if src=='A':v=F(prm.report_empty)*void
   else:
    x=F(Q(1,4));bias=sign*F(prm.mark_bias[0])
    mixture=clutter*gauss(x,F(law['clutter_mean'][0])+bias,F(law['clutter_covariance'][0][0]))
    for i in (0,1):
     idx=sites[i]*model.observation.E+exts[i]
     mixture+=targets[i]*gauss(x,F(law['means'][idx][0])+bias,F(law['covariances'][idx][0][0]))
    v=F(prm.report_nonempty)*void*mixture
   sensors.append(v)
  out+=prob*sensors[0]*sensors[1]
 return out

def complete(model,profile,oldsite,oldext,field,oldw,neww):
 b=model.group.base;a,z,c=[F(x) for x in b.group_event_weights];s=a+z+c
 allv=mp.mpf(0)
 for together,gmass in ((False,(a+z)/s),(True,c/s)):
  sites=normalized_site(model,oldsite,field,together,oldw,neww)
  for k,site in enumerate(((0,0),(0,1),(1,0),(1,1))):
   for exts in ((0,0),(0,1),(1,0),(1,1)):
    mass=F(model.extent_transition_by_site[site[0]][oldext][exts[0]])*F(model.extent_initial_by_site[site[1]][exts[1]])
    allv+=gmass*sites[k]*mass*marked(model,profile,field,site,exts,(oldw,neww))
 return allv

def compute(root):
 mp.mp.dps=110;model,profile,epochs=load(Path(root));b=model.group.base
 rows=[];cases=[(0,0,0,Q(1,3),Q(3,5),Q(2,7),Q(4,9)),
                (0,1,1,Q(7,10),Q(1,4),Q(3,8),Q(6,7)),
                (1,0,1,Q(1,5),Q(2,5),Q(4,5),Q(3,10)),
                (1,1,0,Q(9,10),Q(2,3),Q(1,9),Q(4,5))]
 for oldsite,oldext,field,w00,w01,w10,w11 in cases:
  old=(w00,w01);new=(w10,w11)
  bounds=(old[0],old[0],old[1],old[1]);born=(new[0],new[0],new[1],new[1])
  iv=_survive_newborn_second_mixture(model,profile,_mixed_group_row(model),field,oldsite,oldext,bounds,born,_mark_constants(model,profile))
  exact=complete(model,profile,oldsite,oldext,field,old,new)
  contained=F(iv[0])<=exact<=F(iv[1]);rows.append({'oldsite':oldsite,'oldext':oldext,'field':field,
    'exact_mpmath_110digit':mp.nstr(exact,50),'lower_exact':str(iv[0]),'upper_exact':str(iv[1]),'contained':contained})
  if not contained:raise AssertionError('D21 marked source-free witness outside rational enclosure')
 pop=[]
 for site in (0,1):
  p=F(b.survival_by_site[site]);lam=F(b.birth_rate);eta=F(b.population_coupling)
  d=(1-p)*(1+lam)+p*(1+lam*mp.exp(eta))
  z=_mixed_population(Q.from_float(b.survival_by_site[site]),Q.from_float(b.birth_rate),Q.from_float(b.population_coupling))
  checks={'die_newborn':(1-p)*lam/d,'survive_newborn':p*lam*mp.exp(eta)/d}
  for k,v in checks.items():
   contained=F(z[k][0])<=v<=F(z[k][1]);pop.append({'site':site,'kind':k,'contained':contained,'value':mp.nstr(v,50)})
   if not contained:raise AssertionError('D21 independent Gibbs population outside rational enclosure')
 return {'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN_HIGH_PRECISION_NUMERIC_DIAGNOSTIC',
  'witnesses':rows,'population_witnesses':pop,'all_contained':True,
  'not_an_independent_proof_of_the_full_interval_or_posterior':True,'mandatory_abstention':True}

if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 z=a.parse_args();r=compute(z.root);out=Path(z.out);out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print('D21 mpmath witnesses',len(r['witnesses']),len(r['population_witnesses']))
