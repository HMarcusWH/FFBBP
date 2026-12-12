"""105-digit source-independent D19 population and marked-likelihood witnesses.

Source constants only; no D19 integration formula imported. Rational enclosures
are certified separately; this high-precision check is a diagnostic, not proof.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import mpmath as mp
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d19_initial_pair_single_survivor import _one_survivor_probability
from ffbbp.e7_e3g_d15_survivor_bernstein import _second_epoch_contribution,_conditional_moment_box
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response
from ffbbp.e7_e3g_d17_complete_late_pair import _spatial_both
from ffbbp.e7_e3g_d18_initial_pair_extinct import _t0_pair_selected_likelihood

CASES=(
 (0,False,(0,0),(1,0),0,0,(Q(1,4),Q(1,2),Q(3,4),Q(1,4)),(Q(2,5),Q(3,5))),
 (1,True,(0,1),(0,1),1,1,(Q(1,2),Q(1,4),Q(1,4),Q(3,4)),(Q(3,5),Q(2,5))),
 (0,True,(1,1),(0,0),0,1,(Q(3,4),Q(3,4),Q(1,4),Q(1,4)),(Q(1,4),Q(1,3))),
 (1,False,(1,0),(1,1),1,0,(Q(1,4),Q(3,4),Q(1,2),Q(1,2)),(Q(3,4),Q(2,3))),
)

def mpq(x):
 r=x if isinstance(x,Q) else Q.from_float(float(x))
 return mp.mpf(r.numerator)/mp.mpf(r.denominator)
def contained(v,lohi):return mpq(lohi[0])<=v<=mpq(lohi[1])


def independent(model,profile,sites,exts,merged,survivor,field1,child):
 b=model.group.base
 p0=mpq(b.survival_by_site[sites[0]]);p1=mpq(b.survival_by_site[sites[1]])
 den=1+p0*p1*(mp.exp(mpq(b.population_coupling)*(2 if merged else 1))-1)
 one=(p0*(1-p1) if survivor==0 else (1-p0)*p1)/den
 oldsite=sites[survivor];oldext=exts[survivor]
 response=sum((mpq(b.field_values[field1][j])*mpq(child[j]) for j in (0,1)),mp.mpf(0))
 sw=[mpq(b.motion_transition[oldsite][s])*mp.exp(mpq(b.field_motion_gain)*(2*s-1)*response) for s in (0,1)]
 Z=sum(sw)
 rho=mpq(profile.shared_state_probability)
 total=mp.mpf(0)
 for newsite in (0,1):
  for nex in (0,1):
   likelihood=mp.mpf(0)
   for sign,p in ((0,1-rho),(-1,rho/2),(1,rho/2)):
    product_factors=[]
    for src in ('A','B'):
     pr=profile.sensors[src];law=model.observation.sensors[src]
     gain=1+sign*mpq(pr.relative_count_gain)
     clutter=gain*mpq(law['clutter_rate'])
     target=gain*mpq(law['rates'][newsite*model.observation.E+nex])*mp.exp(mpq(model.field_return_gain)*response)
     void=mp.exp(-clutter-target)
     if src=='A':part=mpq(pr.report_empty)*void
     else:
      bias=sign*mpq(pr.mark_bias[0]);x=mpq(Q(1,4))
      def norm(mean,covar):return mp.exp(-(x-mean)**2/(2*covar))/mp.sqrt(2*mp.pi*covar)
      gc=norm(mpq(law['clutter_mean'][0])+bias,mpq(law['clutter_covariance'][0][0]))
      idx=newsite*model.observation.E+nex
      gt=norm(mpq(law['means'][idx][0])+bias,mpq(law['covariances'][idx][0][0]))
      part=mpq(pr.report_nonempty)*void*(clutter*gc+target*gt)
     product_factors.append(part)
    likelihood+=p*product_factors[0]*product_factors[1]
   total+=(sw[newsite]/Z)*mpq(model.extent_transition_by_site[newsite][oldext][nex])*likelihood
 return one,total


def check(root):
 mp.mp.dps=105
 model,profile,epochs=load(Path(root));b=model.group.base;out=[]
 for f0,merged,sites,exts,survivor,f1,parent,child in CASES:
  r0=_w_response(model,f0,parent[0],parent[0],parent[1],parent[1]);r1=_w_response(model,f0,parent[2],parent[2],parent[3],parent[3])
  spatial=_spatial_both(model,r0,r1,merged)[list(product((0,1),repeat=2)).index(sites)]
  t0=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,exts)
  pcalc=_one_survivor_probability(Q.from_float(b.survival_by_site[sites[0]]),Q.from_float(b.survival_by_site[sites[1]]),merged,Q.from_float(b.population_coupling),survivor)
  child_iv=_second_epoch_contribution(model,profile,f1,sites[survivor],exts[survivor],(child[0],child[0]),(child[1],child[1]))
  p,mark=independent(model,profile,sites,exts,merged,survivor,f1,child)
  # Spatial and t0 likelihood have an independent existing 105-digit audit (D18).
  if not (contained(p,pcalc) and contained(mark,child_iv)):
   raise ValueError('D19 survivor source-free 105-digit witness outside Fraction interval')
  for j in (0,1):
   a,bb=map(mpq,model.group.beta_initial[j]);k=mpq(model.group.persistence[j]);w=mpq(parent[2*survivor+j]);S=a+bb+k
   mean=(a+k*w)/S;var=(a+k*w)*(bb+k*(1-w))/(S*S*(S+1))
   box,tail,vmax=_conditional_moment_box(model,j,parent[2*survivor+j],parent[2*survivor+j],Q(2,5))
   if not (mpq(box[0])<=mean<=mpq(box[1]) and var<=mpq(vmax) and var<=mpq(tail)*mpq(Q(2,5))**2):
    raise ValueError('D19 mean/variance moment bound mismatch')
  out.append({'first_field':f0,'merged':merged,'sites':list(sites),'extents':list(exts),
    'survivor_id':survivor,'next_field':f1,'parent_W':[str(x) for x in parent],
    'child_W':[str(x) for x in child],
    'source_free_population_singleton_contained':True,
    'source_free_marked_likelihood_contained':True,
    'source_free_conditional_Beta_moments_contained':True,
    'population_value_display':mp.nstr(p,25),'marked_value_display':mp.nstr(mark,25)})
 return {'schema':'FFBBP_D19_INDEPENDENT_105DIGIT_SINGLETON_SURVIVOR_WITNESSES_V1',
  'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERICAL_WITNESSES_ONLY',
  'all_witnesses_contained':True,'cases':out,
  'not_an_end_to_end_posterior_or_quadrature_certificate':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 c=a.parse_args();r=check(Path(c.root));Path(c.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('PASS D19 independent witnesses',len(r['cases']))
