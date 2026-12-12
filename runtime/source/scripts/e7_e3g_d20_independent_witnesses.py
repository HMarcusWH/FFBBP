"""105-digit witness tests independently derive survival/Gibbs/Janossy terms.

Only a diagnostic: mpmath checks pointwise enclosures, not the entire proof.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import mpmath as mp
from ffbbp.common import digest
from ffbbp.e7_e3g_d20_initial_pair_double_survivor import (_both_survive,_second_pair_spatial,
    _second_pair_full_mixture,_group_row)
from ffbbp.e7_e3g_d17_complete_late_pair import _mark_constants
from scripts.e7_e3g_d16_freeze import load

mp.mp.dps=105

def m(x):
    r=Q.from_float(x) if isinstance(x,float) else Q(x)
    return mp.mpf(r.numerator)/r.denominator

def mark_law(model,profile,f,w0,w1,site,extent):
    resp=[sum((m(a)*m(b) for a,b in zip(model.group.base.field_values[f],ww)),mp.mpf('0')) for ww in (w0,w1)]
    gain=m(model.field_return_gain)
    rho=m(profile.shared_state_probability)
    total=mp.mpf(0)
    for sign,prob in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        out=mp.mpf(1)
        for source in ('A','B'):
            prm=profile.sensors[source];law=model.observation.sensors[source]
            shift=1+sign*m(prm.relative_count_gain)
            clutter=shift*m(law['clutter_rate'])
            targets=[shift*m(law['rates'][site[j]*2+extent[j]])*mp.exp(gain*resp[j]) for j in range(2)]
            void=mp.exp(-(clutter+sum(targets)))
            if source=='A':factor=m(prm.report_empty)*void
            else:
                x=mp.mpf(1)/4
                def normal(mu,var):
                    return mp.exp(-((x-mu)**2)/(2*var))/mp.sqrt(2*mp.pi*var)
                bias=sign*m(prm.mark_bias[0]); gc=normal(m(law['clutter_mean'][0])+bias,m(law['clutter_covariance'][0][0]))
                others=[normal(m(law['means'][site[j]*2+extent[j]][0])+bias,
                     m(law['covariances'][site[j]*2+extent[j]][0][0])) for j in range(2)]
                factor=m(prm.report_nonempty)*void*(clutter*gc+sum(targets[j]*others[j] for j in range(2)))
            out*=factor
        total+=prob*out
    return total


def full_sourcefree(model,profile,f,oldsites,oldext,together,w0,w1):
    b=model.group.base
    a,bb,c=map(m,b.group_event_weights);d=a+bb+c
    if together:
        groups=[(True,(a+c)/d),(False,bb/d)]
    else:
        groups=[(False,(a+bb)/d),(True,c/d)]
    response=[sum((m(x)*m(y) for x,y in zip(b.field_values[f],w)),mp.mpf('0')) for w in (w0,w1)]
    out=mp.mpf(0)
    for ng,gp in groups:
        coupling=m(b.group_motion_coupling if ng else b.nongroup_motion_coupling)
        raw=[];sites=list(product((0,1),repeat=2))
        for s in sites:
            e=mp.mpf(0)
            for j in (0,1):e+=m(b.field_motion_gain)*response[j]*(2*s[j]-1)
            if s[0]==s[1]:e+=coupling
            raw.append(m(b.motion_transition[oldsites[0]][s[0]])*
                       m(b.motion_transition[oldsites[1]][s[1]])*mp.exp(e))
        norm=sum(raw)
        for s,r in zip(sites,raw):
            l=mp.mpf(0)
            for ex in product((0,1),repeat=2):
                x=(m(model.extent_transition_by_site[s[0]][oldext[0]][ex[0]])*
                   m(model.extent_transition_by_site[s[1]][oldext[1]][ex[1]]))
                l+=x*mark_law(model,profile,f,w0,w1,s,ex)
            out+=gp*r/norm*l
    return out


def compute(root):
    model,profile,ep=load(Path(root));gauss=_mark_constants(model,profile)
    values=[(0,(0,0),(0,1),False,(Q(1,4),Q(1,2)),(Q(2,3),Q(1,5))),
            (1,(0,1),(1,0),True,(Q(1,3),Q(1,3)),(Q(4,5),Q(3,5))),
            (0,(1,1),(1,1),True,(Q(3,4),Q(2,3)),(Q(1,5),Q(1,7))),
            (1,(1,0),(0,0),False,(Q(2,5),Q(3,7)),(Q(1,2),Q(2,3)))]
    cases=[]
    for f,oldsites,oldext,together,w0,w1 in values:
        wp=tuple(m(y) for w in (w0,w1) for y in w)
        box=tuple(y for x in (*w0,*w1) for y in (x,x))
        interval=_second_pair_full_mixture(model,profile,f,oldsites,oldext,together,box,gauss)
        exact=full_sourcefree(model,profile,f,oldsites,oldext,together,w0,w1)
        L=m(interval[0]);H=m(interval[1]);pass1=L<=exact<=H
        b=model.group.base;p0=m(b.survival_by_site[oldsites[0]]);p1=m(b.survival_by_site[oldsites[1]])
        ee=mp.exp((2 if together else 1)*m(b.population_coupling))
        survival=p0*p1*ee/(1+p0*p1*(ee-1))
        survival_iv=_both_survive(Q.from_float(b.survival_by_site[oldsites[0]]),
             Q.from_float(b.survival_by_site[oldsites[1]]),together,Q.from_float(b.population_coupling))
        pass2=m(survival_iv[0])<=survival<=m(survival_iv[1])
        cases.append({'field':f,'old_sites':list(oldsites),'old_extents':list(oldext),'old_pair_grouped':together,
          'source_free_mixture_105digit':mp.nstr(exact,28),
          'interval_lower_exact':str(interval[0]),'interval_upper_exact':str(interval[1]),
          'source_free_marked_mixture_contained':pass1,
          'source_free_two_survivor_population_contained':pass2})
    return {'schema':'FFBBP_D20_INDEPENDENT_105DIGIT_PAIR_SURVIVOR_WITNESSES_V1',
        'model_sha256':model.model_digest,'profile_sha256':digest(profile.to_dict()),
        'observations_sha256':digest([x.to_dict() for x in ep]),
        'cases':cases,'all_witnesses_contained':all(c['source_free_marked_mixture_contained'] and
            c['source_free_two_survivor_population_contained'] for c in cases),
        'independent_of_D20_interval_computation_for_105digit_values':True,
        'not_a_full_posterior_or_quadrature_certificate':True,'mandatory_abstention':True}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);z=a.parse_args()
 v=compute(z.root);Path(z.out).parent.mkdir(parents=True,exist_ok=True)
 Path(z.out).write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
 if not v['all_witnesses_contained']:raise SystemExit('D20 high precision witness failure')
 print('PASS D20 105-digit pair-survivor witnesses',len(v['cases']))
