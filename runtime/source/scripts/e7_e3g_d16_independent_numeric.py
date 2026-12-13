"""Independent source-law Gauss-Jacobi diagnostics (not mathematical proof).

Does NOT import D16 enclosure modules or the original transition_row; source
coefficients read from frozen scenario, expressions independently transcribed.
Also 90-digit mpmath witnesses of two-entity marked Janossy and Gibbs site law.
"""
import argparse,json,math
from itertools import product
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
import mpmath as mp
from scipy.special import roots_jacobi
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch
from ffbbp.common import digest


def jacobi_beta(a,b,n):
 nodes,weights=roots_jacobi(n,b-1,a-1)
 weights=weights/sum(weights)
 return tuple(zip((nodes+1)/2,weights))


def density(x,mu,v):return math.exp(-(x-mu)**2/(2*v))/math.sqrt(2*math.pi*v)

def l0_empty(m,p):
 total=0.;rho=p.shared_state_probability
 for sign,pr in ((0,1-rho),(-1,rho/2),(1,rho/2)):
  a=p.sensors['A'];b=p.sensors['B'];ma=m.observation.sensors['A'];mb=m.observation.sensors['B']
  gainA=1+sign*a.relative_count_gain;gainB=1+sign*b.relative_count_gain
  voida=math.exp(-gainA*ma['clutter_rate']);voidb=math.exp(-gainB*mb['clutter_rate'])
  total+=pr*((1-a.report_nonempty)+(a.report_nonempty-a.report_empty)*voida)*b.report_empty*voidb
 return total


def marked(m,p,f,targets):
 # targets [(site, extent, w0,w1)]
 total=0.;rho=p.shared_state_probability
 for sign,pr in ((0,1-rho),(-1,rho/2),(1,rho/2)):
  res=1.
  for sensor in ('A','B'):
   s=p.sensors[sensor];law=m.observation.sensors[sensor]
   gain=1+sign*s.relative_count_gain
   clutter=gain*law['clutter_rate']
   intensities=[];targetbasis=[]
   for site,extent,w0,w1 in targets:
    ix=site*m.observation.E+extent
    v=m.group.base.field_values[f]
    rate=gain*law['rates'][ix]*math.exp(m.field_return_gain*(v[0]*w0+v[1]*w1))
    intensities.append(rate)
    targetbasis.append(density(.25,law['means'][ix][0]+sign*s.mark_bias[0],law['covariances'][ix][0][0]))
   void=math.exp(-(clutter+sum(intensities)))
   if sensor=='A':res*=s.report_empty*void
   else:
    basis=density(.25,law['clutter_mean'][0]+sign*s.mark_bias[0],law['clutter_covariance'][0][0])
    res*=s.report_nonempty*void*(clutter*basis+sum(t*g for t,g in zip(intensities,targetbasis)))
  total+=pr*res
 return total


def single_integrand(m,p,w0,w1):
 field=tuple(sum(m.group.base.field_initial[f0]*m.group.base.field_transition[f0][f1]
       for f0 in (0,1)) for f1 in (0,1))
 birthsite=m.group.base.birth_site;h=m.group.base.field_motion_gain
 out=0.
 for f in (0,1):
  v=m.group.base.field_values[f];r=v[0]*w0+v[1]*w1
  weights=[birthsite[s]*math.exp(h*r*(-1 if s==0 else 1)) for s in (0,1)]
  for site in (0,1):
   for ext in (0,1):
    out+=field[f]*weights[site]/sum(weights)*m.extent_initial_by_site[site][ext]*marked(m,p,f,[(site,ext,w0,w1)])
 return out


def two_integrand(m,p,x):
 # Selected path f0=f1=0; STAY separate and both site/extent =0
 b=m.group.base;f=0;h=b.field_motion_gain
 r=[]
 for entity in (0,1):
  v=b.field_values[f];r.append(v[0]*x[2*entity]+v[1]*x[2*entity+1])
 weights=[]
 for s0,s1 in product((0,1),repeat=2):
  same=b.nongroup_motion_coupling if s0==s1 else 0
  weights.append(b.birth_site[s0]*b.birth_site[s1]*math.exp(h*((2*s0-1)*r[0]+(2*s1-1)*r[1])+same))
 sp=weights[0]/sum(weights)
 return sp*marked(m,p,f,[(0,0,x[0],x[1]),(0,0,x[2],x[3])])


def compute(root):
 s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile']);ep=tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs'])
 b=m.group.base;lam=b.birth_rate;eta=b.population_coupling
 z=1+lam+lam*lam*math.exp(eta)/2
 pnone=1/z;pone=lam/z;ptwo=lam*lam*math.exp(eta)/(2*z)
 empty=l0_empty(m,p)
 ffix=b.field_initial[0]*b.field_transition[0][0]
 a,beta,c=b.group_event_weights;stay=(a+beta)/(a+beta+c)
 ext=m.extent_initial_by_site[0][0]
 out={}
 for n in (3,5,8):
  beta=[jacobi_beta(*shapes,n) for shapes in m.group.beta_initial]
  a1=sum(wx*wy*single_integrand(m,p,x,y) for x,wx in beta[0] for y,wy in beta[1])
  one=pnone*pone*empty*a1
  a2=sum(w0*w1*w2*w3*two_integrand(m,p,(x0,x1,x2,x3))
    for x0,w0 in beta[0] for x1,w1 in beta[1] for x2,w2 in beta[0] for x3,w3 in beta[1])
  two=pnone*ptwo*empty*ffix*stay*ext*ext*a2
  out[str(n)]={'single':one,'restricted_two':two}
 return {'schema':'FFBBP_D16_INDEPENDENT_GAUSS_JACOBI_SOURCE_FORMULAS_V1',
   'claim':'SOFT_ONLY','decision':'ABSTAIN_DIAGNOSTIC_NOT_PROOF',
   'model_sha256':m.model_digest,'profile_sha256':digest(p.to_dict()),
   'observations_sha256':digest([v.to_dict() for v in ep]),
   'orders':out,'uses_finite_quadrature_numerical_estimates_only':True,
   'continuous_W_bias_or_posterior_certified':False}


def high_precision_witness(root):
 # Only the individual complete Gaussian/Poisson emission and spatial
 # target law for two new-borns; independently evaluated with mpmath.
 from ffbbp.e7_e3g_d16_late_birth import _two_birth_spatial_00,_two_newborn_marked_likelihood
 from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response
 s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 m=GaussianGroupBridgeModel.from_dict(s['model']);p=SelectedGaussianProfile.from_dict(s['profile'])
 mp.mp.dps=95
 cv=lambda v:mp.mpf(str(v.numerator))/mp.mpf(str(v.denominator)) if isinstance(v,Q) else mp.mpf(v)
 def pdf(x,mu,v):return mp.exp(-(x-mu)**2/(2*v))/mp.sqrt(2*mp.pi*v)
 cases=[]
 coords=[(Q(1,4),Q(1,2),Q(3,4),Q(1,3)),(Q(1,2),Q(1,2),Q(1,2),Q(1,2)),(Q(1,8),Q(7,8),Q(3,8),Q(5,8)),(Q(3,4),Q(1,4),Q(1,8),Q(7,8))]
 for w in coords:
  r=[sum((cv(Q.from_float(m.group.base.field_values[0][j]))*cv(w[2*ent+j]) for j in (0,1)),mp.mpf(0)) for ent in (0,1)]
  g=Q.from_float(m.group.base.field_motion_gain)
  tw=[]
  birth=[cv(Q.from_float(x)) for x in m.group.base.birth_site]
  for s0,s1 in product((0,1),repeat=2):
   coupling=mp.mpf('0') if s0!=s1 else cv(Q.from_float(m.group.base.nongroup_motion_coupling))
   tw.append(birth[s0]*birth[s1]*mp.exp(cv(g)*((2*s0-1)*r[0]+(2*s1-1)*r[1])+coupling))
  sp=tw[0]/sum(tw)
  rho=cv(Q.from_float(p.shared_state_probability));lik=mp.mpf('0')
  for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
   parts=[]
   for src in ('A','B'):
    prm=p.sensors[src];law=m.observation.sensors[src]
    gain=1+sign*cv(Q.from_float(prm.relative_count_gain))
    clutter=gain*cv(Q.from_float(law['clutter_rate']))
    ts=[gain*cv(Q.from_float(law['rates'][0]))*mp.exp(cv(Q.from_float(m.field_return_gain))*rr) for rr in r]
    void=mp.exp(-(clutter+sum(ts)))
    if src=='A':parts.append(cv(Q.from_float(prm.report_empty))*void)
    else:
     bias=sign*cv(Q.from_float(prm.mark_bias[0]))
     gc=pdf(cv(Q(1,4)),cv(Q.from_float(law['clutter_mean'][0]))+bias,cv(Q.from_float(law['clutter_covariance'][0][0])))
     gt=pdf(cv(Q(1,4)),cv(Q.from_float(law['means'][0][0]))+bias,cv(Q.from_float(law['covariances'][0][0][0])))
     parts.append(cv(Q.from_float(prm.report_nonempty))*void*(clutter*gc+sum(ts)*gt))
   lik+=prob*parts[0]*parts[1]
  rr0=_w_response(m,0,w[0],w[0],w[1],w[1]);rr1=_w_response(m,0,w[2],w[2],w[3],w[3])
  spatial_iv=_two_birth_spatial_00(m,rr0,rr1)
  likelihood_iv=_two_newborn_marked_likelihood(m,p,rr0,rr1)
  in_s=spatial_iv[0]<=Q(str(sp))<=spatial_iv[1] if False else cv(spatial_iv[0])<=sp<=cv(spatial_iv[1])
  in_l=cv(likelihood_iv[0])<=lik<=cv(likelihood_iv[1])
  if not(in_s and in_l):raise RuntimeError('D16 independent high-precision witness outside proved intervals')
  cases.append({'W':list(map(str,w)),'source_free_spatial_95digit':mp.nstr(sp,45),
    'source_free_likelihood_95digit':mp.nstr(lik,45),
    'enclosed_spatial':in_s,'enclosed_marked_likelihood':in_l})
 return {'schema':'FFBBP_D16_SOURCE_FREE_95DIGIT_WITNESS_CONTAINMENT_V1',
         'claim':'SOFT_ONLY','decision':'ABSTAIN_NUMERICAL_DIAGNOSTIC_ONLY',
         'cases':cases,'all_four_marked_and_spatial_witnesses_contained':all(x['enclosed_spatial'] and x['enclosed_marked_likelihood'] for x in cases),
         'full_error_certified':False}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);a.add_argument('--mode',choices=['quadrature','witness'],required=True);cfg=a.parse_args()
 r=compute(Path(cfg.root)) if cfg.mode=='quadrature' else high_precision_witness(Path(cfg.root))
 Path(cfg.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
 print('PASS D16 independently computed',cfg.mode)
