"""Independent float64 Gauss-Jacobi integration of complete late-two-birth class.

Diagnostic ONLY, NOT a numerical certificate. Does not import D17/D16
integration code; directly implements frozen B017/Gaussian source formulas.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from itertools import product
from scipy.special import roots_jacobi


def compute(root,orders=(2,3,4)):
    s=json.loads((root/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
    d=s['model']; b=d['group']['base'];p=s['profile']; ob=d['observation']['sensors']
    prof=p['sensors'];fmat=b['field_values'];bs=b['birth_site'];lam=b['birth_rate'];eta=b['population_coupling'];
    D=1+lam+lam*lam*math.exp(eta)/2
    pn=1/D;pt=lam*lam*math.exp(eta)/(2*D)
    f1=[sum(b['field_initial'][f0]*b['field_transition'][f0][f1] for f0 in (0,1)) for f1 in (0,1)]
    wts=b['group_event_weights'];tot=sum(wts)
    groups=((False,(wts[0]+wts[1])/tot),(True,wts[2]/tot))
    rho=p['shared_state_probability'];signs=((0,1-rho),(-1,rho/2),(1,rho/2))
    extent=d['extent_initial_by_site'];h=b['field_motion_gain'];rtgain=d['field_return_gain'];E=len(d['observation']['extent_covariances'])

    def norm(x,mu,var):return math.exp(-(x-mu)**2/(2*var))/math.sqrt(2*math.pi*var)
    def nuisance(src,sign):return 1+sign*prof[src]['relative_count_gain']
    def first_empty():
      total=0.
      for sign,pr in signs:
        a=prof['A']; bb=prof['B'];ga=nuisance('A',sign);gb=nuisance('B',sign)
        voida=math.exp(-ga*ob['A']['clutter_rate']);voidb=math.exp(-gb*ob['B']['clutter_rate'])
        missing=(1-a['report_nonempty'])+(a['report_nonempty']-a['report_empty'])*voida
        total+=pr*missing*bb['report_empty']*voidb
      return total
    z0=first_empty()
    def mark(sites,exts,rs):
      T=0.
      for sign,pr in signs:
        parts=[]
        for src in ('A','B'):
          law=ob[src];srcp=prof[src];gain=nuisance(src,sign)
          cl=gain*law['clutter_rate']
          ts=[gain*law['return_rates'][site][ext]*math.exp(rtgain*r)
              for site,ext,r in zip(sites,exts,rs)]
          empty=math.exp(-cl-sum(ts))
          if src=='A':parts.append(srcp['report_empty']*empty)
          else:
            bias=sign*srcp['mark_bias'][0]
            basis=cl*norm(.25,law['clutter_mean'][0]+bias,law['clutter_covariance'][0][0])
            for z,(site,ext) in enumerate(zip(sites,exts)):
              idx=site*E+ext
              basis+=ts[z]*norm(.25,d['observation']['site_centers'][site][0]+law['mark_offsets'][site][ext][0]+bias,law['measurement_covariance'][0][0]+d['observation']['extent_covariances'][ext][0][0])
            parts.append(srcp['report_nonempty']*empty*basis)
        T+=pr*math.prod(parts)
      return T
    def integrand(w):
      acc=0.
      for f in (0,1):
        r0=sum(fmat[f][j]*w[j] for j in (0,1)); r1=sum(fmat[f][j]*w[2+j] for j in (0,1))
        gp=0.
        for merged,gpr in groups:
          spatial=[]
          for sites in product((0,1),repeat=2):
            score=bs[sites[0]]*bs[sites[1]]*math.exp(
              h*((2*sites[0]-1)*r0+(2*sites[1]-1)*r1)
              +(b['group_motion_coupling'] if merged else b['nongroup_motion_coupling']) * (sites[0]==sites[1]))
            spatial.append(score)
          den=sum(spatial)
          for sites,sitew in zip(product((0,1),repeat=2),spatial):
            mix=0.
            for exts in product((0,1),repeat=2):
              mix+=extent[sites[0]][exts[0]]*extent[sites[1]][exts[1]]*mark(sites,exts,(r0,r1))
            gp+=gpr*(sitew/den)*mix
        acc+=f1[f]*gp
      return pn*pt*z0*acc
    ret={}
    for N in orders:
      one=[]
      for a,bb in d['group']['beta_initial']:
        roots,weights=roots_jacobi(N,bb-1,a-1)
        weights=weights/weights.sum()
        one.append([(float((x+1)/2),float(v)) for x,v in zip(roots,weights)])
      out=0.
      for joint in product(one[0],one[1],one[0],one[1]):
        out+=math.prod(v for x,v in joint)*integrand([x for x,v in joint])
      ret[str(N)]=out
    return {'schema':'FFBBP_D17_INDEPENDENT_GAUSS_JACOBI_FULL_LATE_PAIR_NUMERIC_V1',
       'decision':'ABSTAIN_DIAGNOSTIC_ONLY','claim':'SOFT_ONLY',
       'quadrature_order_results':ret,'independent_of_D17_integral_implementation':True,
       'not_a_proof_or_source_calibration':True}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 args=a.parse_args();result=compute(Path(args.root))
 Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print('PASS D17 independent numerical',result['quadrature_order_results'])
