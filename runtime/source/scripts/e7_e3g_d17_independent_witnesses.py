"""Independent 95-digit source-law witnesses for two-newborn spatial/Janossy.
The numerical witness computations DO NOT use the D17 integrand formula.
Certified interval checker is invoked only after source-free mpmath evaluation.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import mpmath as mp
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d17_complete_late_pair import _spatial_both,_double_mark,_mark_constants,_exp_certified
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response

CASES=(
 (0,False,(0,0),(0,0),(Q(1,4),Q(1,2),Q(3,4),Q(1,4))),
 (1,True,(1,1),(1,1),(Q(1,2),Q(1,4),Q(1,4),Q(3,4))),
 (0,True,(0,1),(1,0),(Q(3,4),Q(3,4),Q(1,4),Q(1,4))),
 (1,False,(1,0),(0,1),(Q(1,4),Q(3,4),Q(1,2),Q(1,2))),
)

def m(x):
 r=x if isinstance(x,Q) else Q.from_float(float(x))
 return mp.mpf(r.numerator)/mp.mpf(r.denominator)

def eval_witness(model,profile,field,merged,sites,exts,weights):
 b=model.group.base; mark=mp.mpf('0.25')
 w0,w1=weights[:2],weights[2:]
 r0=sum((m(b.field_values[field][j])*m(w0[j]) for j in (0,1)),mp.mpf(0))
 r1=sum((m(b.field_values[field][j])*m(w1[j]) for j in (0,1)),mp.mpf(0))
 raws=[]
 for site in product((0,1),repeat=2):
  base=m(b.birth_site[site[0]])*m(b.birth_site[site[1]])
  effect=m(b.field_motion_gain)*((2*site[0]-1)*r0+(2*site[1]-1)*r1)
  if site[0]==site[1]:effect+=m(b.group_motion_coupling if merged else b.nongroup_motion_coupling)
  raws.append(base*mp.exp(effect))
 pos=list(product((0,1),repeat=2)).index(sites)
 spatial=raws[pos]/sum(raws)
 nuisance=((0,1-m(profile.shared_state_probability)),(-1,m(profile.shared_state_probability)/2),(1,m(profile.shared_state_probability)/2))
 density=mp.mpf('0')
 def gauss(x,mean,var):return mp.exp(-(x-mean)**2/(2*var))/mp.sqrt(2*mp.pi*var)
 for sign,prob in nuisance:
  factors=[]
  for src in ('A','B'):
   prm=profile.sensors[src]; law=model.observation.sensors[src]
   gain=1+sign*m(prm.relative_count_gain)
   clutter=gain*m(law['clutter_rate'])
   target=[gain*m(law['rates'][site*model.observation.E+ext])*mp.exp(m(model.field_return_gain)*r)
            for site,ext,r in zip(sites,exts,(r0,r1))]
   void=mp.exp(-clutter-sum(target))
   if src=='A':factors.append(m(prm.report_empty)*void)
   else:
    bias=sign*m(prm.mark_bias[0]);val=clutter*gauss(mark,m(law['clutter_mean'][0])+bias,m(law['clutter_covariance'][0][0]))
    for j,(site,ext) in enumerate(zip(sites,exts)):
     idx=site*model.observation.E+ext
     val+=target[j]*gauss(mark,m(law['means'][idx][0])+bias,m(law['covariances'][idx][0][0]))
    factors.append(m(prm.report_nonempty)*void*val)
  density+=prob*factors[0]*factors[1]
 return spatial,density


def check(root):
 mp.mp.dps=95
 model,profile,epochs=load(root)
 g=_mark_constants(model,profile)
 out=[]
 for field,merged,sites,exts,W in CASES:
  r0=_w_response(model,field,W[0],W[0],W[1],W[1]);r1=_w_response(model,field,W[2],W[2],W[3],W[3])
  i=list(product((0,1),repeat=2)).index(sites)
  spatial=_spatial_both(model,r0,r1,merged)[i]
  gain=Q.from_float(model.field_return_gain)
  exps=(_exp_certified(gain*r0[0],gain*r0[1]),_exp_certified(gain*r1[0],gain*r1[1]))
  likelihood=_double_mark(model,profile,(r0,r1),sites,exts,exps,g)
  s,l=eval_witness(model,profile,field,merged,sites,exts,W)
  contain_s=mp.mpf(spatial[0].numerator)/spatial[0].denominator<=s<=mp.mpf(spatial[1].numerator)/spatial[1].denominator
  contain_l=mp.mpf(likelihood[0].numerator)/likelihood[0].denominator<=l<=mp.mpf(likelihood[1].numerator)/likelihood[1].denominator
  if not (contain_s and contain_l):raise ValueError('D17 independent witness outside rational interval')
  out.append({'field':field,'merged':merged,'sites':list(sites),'extents':list(exts),
   'weight_rationals':[str(x) for x in W],
   'mpmath_spatial_display':mp.nstr(s,22),'mpmath_marked_display':mp.nstr(l,22),
   'spatial_contained':bool(contain_s),'marked_likelihood_contained':bool(contain_l)})
 return {'schema':'FFBBP_D17_INDEPENDENT_95DIGIT_SPATIAL_MARKED_WITNESSES_V1',
    'claim':'SOFT_ONLY','decision':'ABSTAIN','cases':out,'all_witnesses_contained':True,
    'not_a_global_model_bias_or_source_certification':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 args=a.parse_args();v=check(Path(args.root))
 Path(args.out).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
 print('PASS D17 independent 95-digit witnesses',len(v['cases']))
