"""Source-law reimplementation of initial-two-birth extinction integral.

Gauss-Jacobi estimates are diagnostics, NEVER certified error intervals.
This script deliberately imports no D18 integration or source transition code.
"""
from __future__ import annotations
import argparse,json,math
from itertools import product
from pathlib import Path
from scipy.special import roots_jacobi


def compute(root,orders=(2,3,4)):
    d=json.loads((Path(root)/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
    mdl=d['model'];base=mdl['group']['base']; prof=d['profile'];sp=prof['sensors']; obs=mdl['observation']['sensors']
    lam=base['birth_rate']; eta=base['population_coupling'];D=1+lam+lam*lam*math.exp(eta)/2
    p2=lam*lam*math.exp(eta)/(2*D)
    field=base['field_values']; fweight=[base['field_initial'][f]*sum(base['field_transition'][f]) for f in (0,1)]
    bw=base['group_event_weights']; total_group=sum(bw); group=((False,(bw[0]+bw[1])/total_group),(True,bw[2]/total_group))
    surv=base['survival_by_site'];extent=mdl['extent_initial_by_site'];born_site=base['birth_site']
    returngain=mdl['field_return_gain'];motion=base['field_motion_gain']
    rho=prof['shared_state_probability']; signs=((0,1-rho),(-1,rho/2),(1,rho/2))
    def pgain(src,sign):return 1+sign*sp[src]['relative_count_gain']
    def t0_lik(sites,exts,responses):
        full=0.
        for sign,pr in signs:
            parts=[]
            for src in ('A','B'):
                gain=pgain(src,sign);clutter=gain*obs[src]['clutter_rate']
                targets=[gain*obs[src]['return_rates'][site][ext]*math.exp(returngain*r)
                  for site,ext,r in zip(sites,exts,responses)]
                void=math.exp(-(clutter+sum(targets)))
                if src=='A':factor=(1-sp[src]['report_nonempty'])+(sp[src]['report_nonempty']-sp[src]['report_empty'])*void
                else:factor=sp[src]['report_empty']*void
                parts.append(factor)
            full+=pr*parts[0]*parts[1]
        return full
    def gauss(x,m,v):return math.exp(-(x-m)**2/(2*v))/math.sqrt(2*math.pi*v)
    def t1_empty_mark():
        acc=0.
        for sign,pr in signs:
            ga=pgain('A',sign);gb=pgain('B',sign)
            ca=ga*obs['A']['clutter_rate'];cb=gb*obs['B']['clutter_rate']
            a=sp['A']['report_empty']*math.exp(-ca)
            b=sp['B']['report_nonempty']*math.exp(-cb)*cb*gauss(.25,
                obs['B']['clutter_mean'][0]+sign*sp['B']['mark_bias'][0],obs['B']['clutter_covariance'][0][0])
            acc+=pr*a*b
        return acc
    last=t1_empty_mark()
    def integrand(w):
        total=0.
        for f in (0,1):
            r=[sum(field[f][j]*w[2*i+j] for j in (0,1)) for i in (0,1)]
            field_total=0.
            for merged,gprior in group:
                logits=[]
                for sites in product((0,1),repeat=2):
                    val=born_site[sites[0]]*born_site[sites[1]]*math.exp(
                        motion*((2*sites[0]-1)*r[0]+(2*sites[1]-1)*r[1])+
                        (base['group_motion_coupling'] if merged else base['nongroup_motion_coupling'])*(sites[0]==sites[1]))
                    logits.append(val)
                denom=sum(logits)
                subtotal=0.
                for sites,sitew in zip(product((0,1),repeat=2),logits):
                    p0,p1=surv[sites[0]],surv[sites[1]]
                    none=(1-p0)*(1-p1)/(1+p0*p1*(math.exp((2 if merged else 1)*eta)-1))
                    obsval=0.
                    for exts in product((0,1),repeat=2):
                        obsval+=extent[sites[0]][exts[0]]*extent[sites[1]][exts[1]]*t0_lik(sites,exts,r)
                    subtotal+=(sitew/denom)*none*obsval
                field_total+=gprior*subtotal
            total+=fweight[f]*field_total
        return p2*last*total
    results={}
    for n in orders:
        nodes=[]
        for a,b in mdl['group']['beta_initial']:
            x,w=roots_jacobi(n,b-1,a-1)
            w=w/sum(w)
            nodes.append([(float((xx+1)/2),float(ww)) for xx,ww in zip(x,w)])
        sumint=0.
        for vals in product(nodes[0],nodes[1],nodes[0],nodes[1]):
            sumint+=math.prod(v for x,v in vals)*integrand([x for x,v in vals])
        results[str(n)]=sumint
    return {'schema':'FFBBP_D18_SOURCE_FREE_GAUSS_JACOBI_INITIAL_PAIR_EXTINCT_DIAGNOSTIC_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN_DIAGNOSTIC_ONLY',
      'quadrature_order_results':results,'independent_of_D18_integral_module':True,
      'not_a_continuous_W_error_certificate':True}

if __name__=='__main__':
    x=argparse.ArgumentParser();x.add_argument('--root',required=True);x.add_argument('--out',required=True)
    a=x.parse_args();r=compute(Path(a.root))
    Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('PASS D18 independent Gauss Jacobi',r['quadrature_order_results'])
