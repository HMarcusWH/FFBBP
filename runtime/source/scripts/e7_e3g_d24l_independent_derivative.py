"""Independent high-precision D24L point-derivative stress/reference.

Numerical crosscheck ONLY; not a source-enclosure proof. Uses independent
closed-form marked-Poisson mixture, mpmath differentiation, and compares
against primary exact-rational interval bounds at interior rational points.
"""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from scripts.e7_e3g_d15_freeze import load
from ffbbp.e7_e3g_d24l_pair_taylor import _second_pair_derivatives
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants
from ffbbp.e7_e3g_d_gaussian_interval import _rat
import mpmath as mp
mp.mp.dps=70

def M(x):
    x=_rat(x)
    return mp.mpf(x.numerator)/x.denominator

def independent_f(model,profile,oldsites,oldext,together,x,y):
    b=model.group.base;rr=[x,y];h=M(b.field_motion_gain)
    g=M(model.field_return_gain)
    gws=[M(v) for v in b.group_event_weights];tot=sum(gws)
    if together: groups=[(False,gws[1]/tot),(True,(gws[0]+gws[2])/tot)]
    else:groups=[(False,(gws[0]+gws[1])/tot),(True,gws[2]/tot)]
    target_sum=mp.mpf('0')
    for grouped,groupweight in groups:
        coupling=M(b.group_motion_coupling if grouped else b.nongroup_motion_coupling)
        rows=[]
        for site in product((0,1),repeat=2):
            w=M(b.motion_transition[oldsites[0]][site[0]])*M(b.motion_transition[oldsites[1]][site[1]])
            score=h*((2*site[0]-1)*x+(2*site[1]-1)*y)+(coupling if site[0]==site[1] else 0)
            rows.append(w*mp.exp(score))
        den=sum(rows)
        for sites,siteweight in zip(product((0,1),repeat=2),rows):
            obs=mp.mpf('0')
            for exts in product((0,1),repeat=2):
                ew=M(model.extent_transition_by_site[sites[0]][oldext[0]][exts[0]])*M(model.extent_transition_by_site[sites[1]][oldext[1]][exts[1]])
                common=mp.mpf('0');rho=M(profile.shared_state_probability)
                for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
                    gainA=1+sign*M(profile.sensors['A'].relative_count_gain)
                    gainB=1+sign*M(profile.sensors['B'].relative_count_gain)
                    ala=model.observation.sensors['A'];blaw=model.observation.sensors['B']
                    clutterA=gainA*M(ala['clutter_rate']);clutterB=gainB*M(blaw['clutter_rate'])
                    marks=clutterB*pdf(M(blaw['clutter_mean'][0])+sign*M(profile.sensors['B'].mark_bias[0]),M(blaw['clutter_covariance'][0][0]))
                    intensity=clutterA+clutterB
                    for j,(site,ex) in enumerate(zip(sites,exts)):
                        ix=site*model.observation.E+ex
                        z=mp.exp(g*rr[j]);intensity+=(gainA*M(ala['rates'][ix])+gainB*M(blaw['rates'][ix]))*z
                        marks+=gainB*M(blaw['rates'][ix])*z*pdf(M(blaw['means'][ix][0])+sign*M(profile.sensors['B'].mark_bias[0]),M(blaw['covariances'][ix][0][0]))
                    common+=prob*M(profile.sensors['A'].report_empty)*M(profile.sensors['B'].report_nonempty)*mp.exp(-intensity)*marks
                obs+=ew*common
            target_sum+=groupweight*siteweight/den*obs
    return target_sum

def pdf(mean,variance):
    z=(mp.mpf('0.25')-mean)
    return mp.exp(-z*z/(2*variance))/mp.sqrt(2*mp.pi*variance)

def run():
    model,profile,epochs=load(Path(__file__).resolve().parents[1]);gauss=_mark_constants(model,profile)
    cases=[((0,0),(0,0),False,Q(-1,4),Q(1,8)),((1,0),(1,1),True,Q(2,7),Q(-2,9)),((0,1),(1,0),False,Q(3,10),Q(1,5))]
    for oldsite,ext,together,x,y in cases:
        for axis in (0,1):
            iv=_second_pair_derivatives(model,profile,0,oldsite,ext,together,((x,x),(y,y)),gauss,axis)
            if axis==0:
                f=lambda a:independent_f(model,profile,oldsite,ext,together,a,M(y))
                point=mp.diff(f,M(x),2)
            else:
                f=lambda a:independent_f(model,profile,oldsite,ext,together,M(x),a)
                point=mp.diff(f,M(y),2)
            lo,hi=[M(z) for z in iv]
            if not(lo<=point<=hi):raise AssertionError(f'Independent derivative outside enclosure: {axis} {point} {[lo,hi]}')
            print('D24L point derivative covered',oldsite,ext,together,axis,mp.nstr(point,20),flush=True)
    return 6

if __name__=='__main__':print('passed',run())
