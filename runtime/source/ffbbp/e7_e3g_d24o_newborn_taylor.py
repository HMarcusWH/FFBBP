"""D24O exact moments for independent truncated newborn Beta and source g_yy.

This extension is conditional on the original source initial Beta(a,2) with
(a_0,a_1)=(2,5/2), and the same D24L exp/Gaussian interval lemmas.
No independent-target or independent-Gibbs approximation is made.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from .common import Refusal
from .e7_e3g_d_gaussian_interval import _rat,val,add,sub,mul
from .e7_e3g_d24l_pair_taylor import _full_mark_derivatives
from .e7_e3g_d24j_mixed_births import _mixed_pair_spatial
from .e7_e3g_d24k_survivor_taylor import _field_response_limits

ZERO=Q();ONE=Q(1)

def newborn_cell_moments(model,axis,a,b):
    """Exact E[W], Var[W] for W~Beta(a0,2), conditioned sqrt(W) in [a,b]."""
    if type(axis) is not int or axis not in (0,1) or not ZERO<=a<b<=ONE:
        raise Refusal('D24O bad newborn truncation')
    alpha,beta=tuple(map(_rat,model.group.beta_initial[axis]))
    if beta!=2 or alpha not in (Q(2),Q(5,2)):
        raise Refusal('D24O newborn moment operator applies only to pinned Beta(a,2)')
    def integ(k,y):
        v=2*alpha*(alpha+1)
        return v*(y**(2*alpha+2*k)/(2*alpha+2*k)-y**(2*alpha+2*k+2)/(2*alpha+2*k+2))
    mass=integ(0,b)-integ(0,a)
    if mass<=0:raise Refusal('D24O nonpositive newborn cell mass')
    mean=(integ(1,b)-integ(1,a))/mass
    moment2=(integ(2,b)-integ(2,a))/mass
    variance=moment2-mean*mean
    if not a*a<=mean<=b*b or not ZERO<=variance<=ONE:
        raise Refusal('D24O impossible exact newborn moments')
    return mass,mean,variance

def mixed_newborn_site_derivatives(model,oldsite,field,together,rs):
    """Source four-site softmax p,p_y,p_yy (derivative in newborn response)."""
    row=_mixed_pair_spatial(model,oldsite,field,together,rs[0],rs[1])
    if len(row)!=4:raise Refusal('D24O invalid 4-site spatial support')
    h=_rat(model.group.base.field_motion_gain)
    if h<=0:raise Refusal('D24O frozen Gibbs derivative gain required positive')
    plus=add(row[1],row[3]);minus=add(row[0],row[2])
    plus=(max(ZERO,plus[0],ONE-minus[1]),min(ONE,plus[1],ONE-minus[0]))
    if not ZERO<=plus[0]<=plus[1]<=ONE:raise Refusal('D24O Gibbs probability complement invalid')
    expectation=mul(val(h),sub(mul(val(2),plus),val(1)))
    out=[]
    for (_,s1),p in zip(product((0,1),repeat=2),row):
        a=h if s1 else -h
        out.append((p,mul(p,sub(val(a),expectation)),
                   mul(val(2),mul(p,mul(expectation,sub(expectation,val(a)))))))
    return tuple(out)

def mixed_newborn_second_derivative(model,profile,field,oldsite,oldext,groups,rs,gauss):
    """Interval enclosure of second derivative of full g(r_old,r_new) in r_new."""
    siteobs={}
    for sites in product((0,1),repeat=2):
        acc=[val(0),val(0),val(0)]
        for modes in product((0,1),repeat=2):
            prob=(_rat(model.extent_transition_by_site[sites[0]][oldext][modes[0]])*
                  _rat(model.extent_initial_by_site[sites[1]][modes[1]]))
            jets=_full_mark_derivatives(model,profile,sites,modes,rs,gauss,1)
            for k in range(3):acc[k]=add(acc[k],mul(val(prob),jets[k]))
        siteobs[sites]=tuple(acc)
    result=val(0)
    for (event,group),mass in groups.items():
        row=mixed_newborn_site_derivatives(model,oldsite,field,group==((0,1),),rs)
        total=val(0)
        for sites,(p,p1,p2) in zip(product((0,1),repeat=2),row):
            v,v1,v2=siteobs[sites]
            total=add(total,add(add(mul(p2,v),mul(val(2),mul(p1,v1))),mul(p,v2)))
        result=add(result,mul(val(mass),total))
    return result

def newborn_curvature(model,profile,field,oldsite,oldext,groups,gauss,slices=2,newborn_range=None):
    if type(slices) is not int or slices not in (1,2,4,8):
        raise Refusal('D24O invalid source C2 curvature grid')
    l0,u0=_field_response_limits(model,field)
    if newborn_range is None:l1,u1=l0,u0
    else:l1,u1=newborn_range
    if not l0<u0 or not l0<=l1<=u1<=u0:
        raise Refusal('D24O newborn second derivative support invalid')
    cap=ZERO
    for i,j in product(range(slices),repeat=2):
        r0=(l0+(u0-l0)*i/slices,l0+(u0-l0)*(i+1)/slices)
        r1=(l1+(u1-l1)*j/slices,l1+(u1-l1)*(j+1)/slices)
        d=mixed_newborn_second_derivative(model,profile,field,oldsite,oldext,groups,(r0,r1),gauss)
        cap=max(cap,abs(d[0]),abs(d[1]))
    if cap<=0:raise Refusal('D24O null newborn response second derivative')
    return cap
