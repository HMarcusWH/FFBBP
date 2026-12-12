"""Source-free diagnostic only: scrambled Sobol integration of D19 six-dimensional law.

Uses raw frozen JSON and SciPy betaincinv. NO rigorous error claim.
"""
from __future__ import annotations
import argparse,json,math
from itertools import product
from pathlib import Path
from scipy.special import betaincinv
from scipy.stats import qmc


def compute(root,orders=(5,7)):
    scenario=json.loads((Path(root)/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
    model=scenario['model'];b=model['group']['base'];obs=model['observation']['sensors'];profile=scenario['profile']
    sensor=profile['sensors'];ext0=model['extent_initial_by_site'];ext1=model['extent_transition_by_site']
    wts=b['group_event_weights']; groups=[(False,(wts[0]+wts[1])/sum(wts)),(True,wts[2]/sum(wts))]
    eta=b['population_coupling'];lam=b['birth_rate'];base=b['birth_site'];motion=b['motion_transition']
    p2=lam*lam*math.exp(eta)/2/(1+lam+lam*lam*math.exp(eta)/2)
    signs=((0,1-profile['shared_state_probability']),(-1,profile['shared_state_probability']/2),(1,profile['shared_state_probability']/2))
    def gauss(x,mean,var):return math.exp(-(x-mean)**2/(2*var))/math.sqrt(2*math.pi*var)
    def mark(f,sites,extents,W):
      # at t1 both sensors ACTIVE; A empty / B one Gaussian mark.
      rs=[sum(b['field_values'][f][k]*ww[k] for k in range(2)) for ww in W]
      ans=0.
      for sign,prior in signs:
        factors=[]
        for src in ('A','B'):
          p=sensor[src];law=obs[src];gain=1+sign*p['relative_count_gain']
          cl=gain*law['clutter_rate'];ts=[gain*law['return_rates'][site][ex]*math.exp(model['field_return_gain']*r)
                 for site,ex,r in zip(sites,extents,rs)]
          zero=math.exp(-cl-sum(ts))
          if src=='A':fct=p['report_empty']*zero
          else:
            bias=sign*p['mark_bias'][0]
            mix=cl*gauss(.25,law['clutter_mean'][0]+bias,law['clutter_covariance'][0][0])
            for site,ex,t in zip(sites,extents,ts):
              idx=site*len(model['observation']['extent_covariances'])+ex
              mean=model['observation']['site_centers'][site][0]+law['mark_offsets'][site][ex][0]+bias
              variance=law['measurement_covariance'][0][0]+model['observation']['extent_covariances'][ex][0][0]
              mix+=t*gauss(.25,mean,variance)
            fct=p['report_nonempty']*zero*mix
          factors.append(fct)
        ans+=prior*math.prod(factors)
      return ans
    def miss_empty(f,sites,extents,W):
      rs=[sum(b['field_values'][f][k]*ww[k] for k in range(2)) for ww in W]
      ans=0.
      for sign,prior in signs:
        result=[]
        for src in ('A','B'):
          p=sensor[src];law=obs[src];gain=1+sign*p['relative_count_gain'];cl=gain*law['clutter_rate']
          ts=sum(gain*law['return_rates'][site][ex]*math.exp(model['field_return_gain']*r)
                   for site,ex,r in zip(sites,extents,rs))
          zero=math.exp(-cl-ts)
          result.append((1-p['report_nonempty'])+(p['report_nonempty']-p['report_empty'])*zero if src=='A' else p['report_empty']*zero)
        ans+=prior*math.prod(result)
      return ans
    def value(uniform):
      parent=[]
      for idx,u in enumerate(uniform[:4]):
        a,bb=model['group']['beta_initial'][idx%2]
        parent.append(float(betaincinv(a,bb,u)))
      W=[parent[:2],parent[2:]]
      # Each possible survivor uses its own conditional Beta shape; common u is
      # harmless: the branches are added, never jointly conditioned.
      child=[]
      for eid in (0,1):
        ww=[]
        for j,u in enumerate(uniform[4:6]):
          a,bb=model['group']['beta_initial'][j];k=model['group']['persistence'][j]
          ww.append(float(betaincinv(a+k*W[eid][j],bb+k*(1-W[eid][j]),u)))
        child.append(ww)
      acc=0.
      for field0 in (0,1):
        r=[sum(b['field_values'][field0][k]*w[k] for k in (0,1)) for w in W]
        for together,gp in groups:
          spr=[]
          for s in product((0,1),repeat=2):
            spr.append(base[s[0]]*base[s[1]]*math.exp(b['field_motion_gain']*((2*s[0]-1)*r[0]+(2*s[1]-1)*r[1])+(b['group_motion_coupling'] if together else b['nongroup_motion_coupling'])*(s[0]==s[1])))
          norm=sum(spr)
          for (s0,s1),sp in zip(product((0,1),repeat=2),spr):
            p0=b['survival_by_site'][s0];p1=b['survival_by_site'][s1]
            den=1+p0*p1*(math.exp((2 if together else 1)*eta)-1)
            p_sur=(p0*(1-p1)/den,(1-p0)*p1/den)
            for e0,e1 in product((0,1),repeat=2):
              t0=miss_empty(field0,(s0,s1),(e0,e1),W)
              tail=0.
              for eid in (0,1):
                oldsite=(s0,s1)[eid];oldext=(e0,e1)[eid];w=child[eid]
                for field1 in (0,1):
                  r1=sum(b['field_values'][field1][k]*w[k] for k in (0,1))
                  weights=[motion[oldsite][s]*math.exp(b['field_motion_gain']*(2*s-1)*r1) for s in (0,1)]
                  Z=sum(weights)
                  v=0.
                  for ns in (0,1):
                    for ne in (0,1):
                      v+=(weights[ns]/Z)*ext1[ns][oldext][ne]*mark(field1,(ns,),(ne,),(w,))
                  tail+=p_sur[eid]*b['field_transition'][field0][field1]*v
              acc+=p2*b['field_initial'][field0]*gp*(sp/norm)*ext0[s0][e0]*ext0[s1][e1]*t0*tail
      return acc
    out={}
    for n in orders:
      U=qmc.Sobol(d=6,scramble=True,seed=20261016).random_base2(n)
      y=[value(u) for u in U]
      out[str(n)]={'sample_count':len(y),'mean':math.fsum(y)/len(y)}
    return {'schema':'FFBBP_D19_INDEPENDENT_SOBOL_BETA_MARKED_SINGLETON_DIAGNOSTIC_V1',
      'independent_of_D19_interval_implementation':True,
      'method':'scrambled Sobol mapped via scipy.special.betaincinv; source-free physical likelihood',
      'not_a_quadrature_error_certificate':True,
      'results':out}

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
 x=a.parse_args();r=compute(Path(x.root));Path(x.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
 print('PASS D19 independent diagnostic',r['results'])
