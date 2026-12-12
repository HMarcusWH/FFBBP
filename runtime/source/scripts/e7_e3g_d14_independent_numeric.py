"""Independent *diagnostic* (NOT proof): source q2 stratum and Gauss-Jacobi
numeric continuous W reference. Does NOT import D14 modules or certificates.
"""
from __future__ import annotations
import argparse,json,math
from pathlib import Path
from scipy.special import roots_jacobi
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.continuous_influence import _base_stub
from ffbbp.common import digest

SCHEMA='FFBBP_D14_SOURCE_INDEPENDENT_NUMERIC_DIAGNOSTIC_V1'

def load(scenario):
    x=json.loads(Path(scenario).read_text())
    return GaussianGroupBridgeModel.from_dict(x['model']),SelectedGaussianProfile.from_dict(x['profile']),tuple(SelectedGaussianEpoch.from_dict(e) for e in x['epochs'])

def numeric_q2_source(model,profile,epochs):
    base=model.group.base
    first=transition_row(model,None,2)
    if len(first)!=1058:raise ValueError('source frozen q2 first-world support changed')
    results=[];states=0
    for old,w in first:
        if len(old[0][2])!=1 or old[0][1]!=1:continue
        states+=1
        orig=selected_epoch_likelihood(model,old,epochs[0],profile)
        pop=next(p for surv,k,p in base.population_kernel(_base_stub(model.group,old[0])) if surv==() and k==0)
        field=old[0][0]
        row=math.fsum(v*selected_epoch_likelihood(model,((newf,1,(),()),()),epochs[1],profile)
               for newf,v in enumerate(base.field_transition[field]))
        # source group kernel deterministic for all-empty and singleton groups.
        results.append(w*orig*pop*row)
    return math.fsum(results),states

def _gauss(x,mu,var):
    return math.exp(-(x-mu)**2/(2*var))/math.sqrt(2*math.pi*var)

def numerical_continuous(model,profile,epochs,order):
    base=model.group.base
    lam=base.birth_rate; c=base.population_coupling
    e=math.exp(c)
    p_birth=lam/(1+lam+lam*lam*e/2)
    pdeath=[(1-p)/((1-p)*(1+lam)+p*(1+lam*e)) for p in base.survival_by_site]
    sensors=model.observation.sensors
    rho=profile.shared_state_probability
    signs=((0,1-rho),(-1,rho/2),(1,rho/2))
    # No living entities in t1; marked return arises solely from clutter.
    mark1=0.
    for sign,p in signs:
        x=1.
        for src in ('A','B'):
            prm=profile.sensors[src]
            gain=1+sign*prm.relative_count_gain
            clutter=sensors[src]['clutter_rate']*gain
            if src=='A': x*=prm.report_empty*math.exp(-clutter)
            else:
                z=sensors[src]
                x*=prm.report_nonempty*math.exp(-clutter)*clutter*_gauss(.25,z['clutter_mean'][0]+sign*prm.mark_bias[0],z['clutter_covariance'][0][0])
        mark1+=p*x
    def first_mark(r,site,ext):
        v=0.
        for sign,p in signs:
            x=1.
            for src in ('A','B'):
                prm=profile.sensors[src]
                gain=1+sign*prm.relative_count_gain
                clutter=sensors[src]['clutter_rate']
                rate=sensors[src]['rates'][site*2+ext]*math.exp(model.field_return_gain*r)
                void=math.exp(-gain*(clutter+rate))
                if src=='A':x*=(1-prm.report_nonempty)+(prm.report_nonempty-prm.report_empty)*void
                else:x*=prm.report_empty*void
            v+=p*x
        return v
    nodes=[]
    for a,b in model.group.beta_initial:
        t,w=roots_jacobi(order,b-1,a-1)
        nodes.append(((t+1)*.5, w/sum(w)))
    out=[]
    (w0,p0),(w1,p1)=nodes
    for i,wi in enumerate(w0):
        for j,wj in enumerate(w1):
            x=0.
            for f,pr_f in enumerate(base.field_initial):
                r=base.field_values[f][0]*wi+base.field_values[f][1]*wj
                spatial_p1=1/(1+(base.birth_site[0]/base.birth_site[1])*math.exp(-2*base.field_motion_gain*r))
                for site,ps in ((0,1-spatial_p1),(1,spatial_p1)):
                    for e0,pr_e in enumerate(model.extent_initial_by_site[site]):
                        x+=pr_f*math.fsum(base.field_transition[f])*pdeath[site]*ps*pr_e*first_mark(r,site,e0)
            out.append(p0[i]*p1[j]*x)
    return p_birth*mark1*math.fsum(out)

def main():
    pa=argparse.ArgumentParser();pa.add_argument('--scenario',required=True);pa.add_argument('--out',required=True)
    a=pa.parse_args();m,p,es=load(a.scenario)
    num,c=numeric_q2_source(m,p,es)
    ref={str(n):numerical_continuous(m,p,es,n) for n in (8,16,32)}
    r={'schema':SCHEMA,'claim':'SOFT_ONLY','decision':'ABSTAIN',
       'model_sha256':m.model_digest,'profile_sha256':digest(p.to_dict()),
       'observations_sha256':digest([x.to_dict() for x in es]),
       'q2_source_one_birth_extinct_density_binary64':num,'q2_source_first_stratum_worlds':c,
       'independent_continuous_Gauss_Jacobi_quadrature_diagnostics':ref,
       'analytic_source_population_and_selected_Gaussian_mark_formulas_independently_reimplemented':True,
       'interval_or_rounding_proof_from_this_numeric_checker':False,
       'full_evidence_or_posterior_certified':False}
    Path(a.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print('source q2:',num,'Gauss-Jacobi continuous:',ref)
if __name__=='__main__':main()
