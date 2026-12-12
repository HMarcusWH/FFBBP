"""D24M independent high-precision pointwise Hessian checks (diagnostic, not proof).

Directly reconstructs B017 marked-Poisson/Gaussian likelihood from frozen catalog
and new-birth site priors, independently of rational derivative implementation.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import mpmath as mp
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24m_mixed_taylor import _mixed_second_derivative
from ffbbp.e7_e3g_d24j_mixed_births import _mixed_group_row
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants
from ffbbp.e7_e3g_d_gaussian_interval import _rat
mp.mp.dps=65

def M(x):
    y=_rat(x)
    return mp.mpf(y.numerator)/y.denominator

def pdf(x,mean,variance):
    return mp.exp(-(x-mean)**2/(2*variance))/mp.sqrt(2*mp.pi*variance)

def independent_mark(m,p,sites,modes,rr):
    rho=M(p.shared_state_probability);out=mp.mpf(0)
    for sign,pr in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        lawa=m.observation.sensors['A'];lawb=m.observation.sensors['B']
        ga=1+sign*M(p.sensors['A'].relative_count_gain)
        gb=1+sign*M(p.sensors['B'].relative_count_gain)
        clutterA=ga*M(lawa['clutter_rate']);clutterB=gb*M(lawb['clutter_rate'])
        c=clutterA+clutterB
        mark=clutterB*pdf(mp.mpf('0.25'),M(lawb['clutter_mean'][0])+sign*M(p.sensors['B'].mark_bias[0]),M(lawb['clutter_covariance'][0][0]))
        for j,(site,ext) in enumerate(zip(sites,modes)):
            ix=site*m.observation.E+ext
            z=mp.exp(M(m.field_return_gain)*rr[j])
            c+=(ga*M(lawa['rates'][ix])+gb*M(lawb['rates'][ix]))*z
            mark+=gb*M(lawb['rates'][ix])*z*pdf(mp.mpf('0.25'),M(lawb['means'][ix][0])+sign*M(p.sensors['B'].mark_bias[0]),M(lawb['covariances'][ix][0][0]))
        out+=pr*M(p.sensors['A'].report_empty)*M(p.sensors['B'].report_nonempty)*mp.exp(-c)*mark
    return out

def independent_f(model,profile,oldsite,oldext,f1,x,y):
    base=model.group.base
    a,z,c=(M(t) for t in base.group_event_weights)
    group_probs=((False,(a+z)/(a+z+c)),(True,c/(a+z+c)))
    h=M(base.field_motion_gain);total=mp.mpf(0)
    for together,pg in group_probs:
        coupling=M(base.group_motion_coupling if together else base.nongroup_motion_coupling)
        raw=[]
        sites=list(product((0,1),repeat=2))
        for si,sn in sites:
            prior=M(base.motion_transition[oldsite][si])*M(base.birth_site[sn])
            raw.append(prior*mp.exp(h*((2*si-1)*x+(2*sn-1)*y)+(coupling if si==sn else 0)))
        normalizer=sum(raw)
        for (si,sn),r in zip(sites,raw):
            expected=mp.mpf(0)
            for e0,e1 in product((0,1),repeat=2):
                pext=M(model.extent_transition_by_site[si][oldext][e0])*M(model.extent_initial_by_site[sn][e1])
                expected+=pext*independent_mark(model,profile,(si,sn),(e0,e1),(x,y))
            total+=pg*r/normalizer*expected
    return total

def run():
    m,p,_=load(Path(__file__).resolve().parents[1]);g=_mixed_group_row(m);gauss=_mark_constants(m,p)
    probes=[(0,0,0,Q(-1,4),Q(1,8)),(1,1,0,Q(1,3),Q(-1,10)),
            (0,1,1,Q(1,9),Q(1,5)),(1,0,1,Q(-1,12),Q(3,10))]
    for f1,s,e,x,y in probes:
        ref=mp.diff(lambda a: independent_f(m,p,s,e,f1,a,M(y)),M(x),2)
        iv=_mixed_second_derivative(m,p,f1,s,e,g,((x,x),(y,y)),gauss)
        lo,hi=(M(v) for v in iv)
        if not lo<=ref<=hi:raise AssertionError(f'D24M high precision source derivative mismatch {f1,s,e}')
        print(f'D24M independent derivative {f1} {s} {e}',mp.nstr(ref,22),flush=True)
    return len(probes)

if __name__=='__main__':print('D24M independent probes PASSED',run())
