"""105-digit SOURCE-FREE witnesses: initial-pair extinction/spatial/t0 likelihood.

mpmath is only a diagnostic; exact rational intervals are the proof.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import mpmath as mp
from scripts.e7_e3g_d16_freeze import load
from ffbbp.e7_e3g_d18_initial_pair_extinct import _t0_pair_selected_likelihood,_p_zero_given_pair
from ffbbp.e7_e3g_d17_complete_late_pair import _spatial_both
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response

CASES=(
 (0,False,(0,0),(0,1),(Q(1,4),Q(1,2),Q(3,4),Q(1,4))),
 (1,True,(1,1),(1,0),(Q(1,2),Q(1,4),Q(1,4),Q(3,4))),
 (0,True,(0,1),(1,1),(Q(3,4),Q(3,4),Q(1,4),Q(1,4))),
 (1,False,(1,0),(0,0),(Q(1,4),Q(3,4),Q(1,2),Q(1,2))),
)

def m(x):
    r=x if isinstance(x,Q) else Q.from_float(float(x))
    return mp.mpf(r.numerator)/mp.mpf(r.denominator)
def contained(bounds,estimate):return m(bounds[0])<=estimate<=m(bounds[1])

def independent(model,profile,field,merged,sites,exts,W):
    b=model.group.base
    r=[sum((m(b.field_values[field][j])*m(W[2*i+j]) for j in (0,1)),mp.mpf(0)) for i in (0,1)]
    weights=[]
    for pair in product((0,1),repeat=2):
        z=m(b.birth_site[pair[0]])*m(b.birth_site[pair[1]])
        expo=m(b.field_motion_gain)*sum((2*site-1)*resp for site,resp in zip(pair,r))
        if pair[0]==pair[1]:expo+=m(b.group_motion_coupling if merged else b.nongroup_motion_coupling)
        weights.append(z*mp.exp(expo))
    spatial=weights[list(product((0,1),repeat=2)).index(sites)]/sum(weights)
    p0=m(b.survival_by_site[sites[0]]);p1=m(b.survival_by_site[sites[1]])
    ext=(1-p0)*(1-p1)/(1+p0*p1*(mp.exp((2 if merged else 1)*m(b.population_coupling))-1))
    rho=m(profile.shared_state_probability)
    likelihood=mp.mpf(0)
    for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        factors=[]
        for src in ('A','B'):
            ps=profile.sensors[src]; law=model.observation.sensors[src]
            gain=1+sign*m(ps.relative_count_gain)
            clutter=gain*m(law['clutter_rate'])
            target=sum((gain*m(law['rates'][site*model.observation.E+e])*mp.exp(m(model.field_return_gain)*res)
                        for site,e,res in zip(sites,exts,r)),mp.mpf(0))
            void=mp.exp(-clutter-target)
            if src=='A':factor=(1-m(ps.report_nonempty))+(m(ps.report_nonempty)-m(ps.report_empty))*void
            else:factor=m(ps.report_empty)*void
            factors.append(factor)
        likelihood+=prior*factors[0]*factors[1]
    return spatial,ext,likelihood


def check(root):
    mp.mp.dps=105
    model,profile,epochs=load(Path(root));cases=[]
    for f,merged,sites,exts,W in CASES:
        r0=_w_response(model,f,W[0],W[0],W[1],W[1]);r1=_w_response(model,f,W[2],W[2],W[3],W[3])
        bounds_sp=_spatial_both(model,r0,r1,merged)[list(product((0,1),repeat=2)).index(sites)]
        b=model.group.base
        bounds_ex=_p_zero_given_pair(sites[0],sites[1],merged,Q.from_float(b.survival_by_site[sites[0]]),Q.from_float(b.survival_by_site[sites[1]]),Q.from_float(b.population_coupling))
        bounds_l=_t0_pair_selected_likelihood(model,profile,r0,r1,sites,exts)
        s,e,l=independent(model,profile,f,merged,sites,exts,W)
        if not (contained(bounds_sp,s) and contained(bounds_ex,e) and contained(bounds_l,l)):
            raise ValueError('D18 source-free 105-digit witness escaped rational interval')
        cases.append({'field':f,'grouped':merged,'sites':list(sites),'extents':list(exts),
          'weights_rational':[str(q) for q in W],
          'spatial_contained':True,'extinction_probability_contained':True,'t0_selected_likelihood_contained':True,
          'mpmath_spatial_display':mp.nstr(s,25),'mpmath_extinction_display':mp.nstr(e,25),
          'mpmath_t0_selected_likelihood_display':mp.nstr(l,25)})
    return {'schema':'FFBBP_D18_INDEPENDENT_105DIGIT_THREE_FACTOR_WITNESSES_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN','cases':cases,'all_witnesses_contained':True,
      'not_an_end_to_end_posterior_or_quadrature_certificate':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();r=check(Path(a.root))
    Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('PASS D18 high-precision witnesses',len(r['cases']))
