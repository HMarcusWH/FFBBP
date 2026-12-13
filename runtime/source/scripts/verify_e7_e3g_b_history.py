#!/usr/bin/env python3
"""Independent implementation path for finite B017 G/W quadrature history.

DOES NOT import the new E7/E3G-B quadrature module. Generates candidates
independently using the original B017 population/group supports, and obtains
transition joint continuous density via frozen original source
GaussianGroupBridgeModel.transition_density; converts this to Gauss-Beta
quantile mass with a separately implemented Jacobian. The selected Gaussian
observation is separately recomputed via no-FFBBP-import E7/E3G-A mpmath
mark-origin reference. The original B017 kernel itself is NOT independently
proved, and the W integral has NO certified quadrature error.
"""
import argparse, json, math, sys
from itertools import product
from collections import defaultdict
from pathlib import Path
from scipy.stats import beta as scipy_beta
from scipy.special import betainc
import mpmath as mp
mp.mp.dps=65
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.continuous_influence import _base_stub
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,SelectedGaussianProfile
from ffbbp.common import Refusal
from verify_e7_e3g_a_independent import source_density


def quantile_rows(model,old,i,order):
    # Intentionally scipy.stats.beta.ppf, not production scipy.special.betaincinv.
    roots,weights=__import__('numpy').polynomial.legendre.leggauss(order)
    u=tuple(float((z+1)/2) for z in roots)
    w=tuple(float(v/2) for v in weights)
    shapes=model.group.influence_shapes(None if old is None else old[0],i)
    coords=[]
    for a,b in shapes:
        values=tuple(float(scipy_beta.ppf(v,a,b)) for v in u)
        for v,x in zip(u,values):
            if abs(float(betainc(a,b,x))-v)>1e-12:raise AssertionError('Beta CDF inverse')
        coords.append(tuple(zip(values,w)))
    return tuple(((x,y),px*py) for (x,px),(y,py) in product(*coords))


def direct_source_row(model,old,order):
    base=model.group.base
    stub=_base_stub(model.group,None if old is None else old[0]); nxt=0 if old is None else old[0][1]
    frow=base.field_initial if old is None else base.field_transition[old[0][0]]
    rows=defaultdict(float)
    for f,pfield in enumerate(frow):
        if not pfield:continue
        for survive,birth,pop in base.population_kernel(stub):
            if not pop:continue
            ids=tuple(sorted(tuple(survive)+tuple(range(nxt,nxt+birth))))
            for event,group,gp in base.group_kernel(stub,ids):
                for draw in product(*(quantile_rows(model,old,i,order) for i in ids)):
                    ws=tuple(w for w,q in draw)
                    qmass=math.prod(q for w,q in draw)
                    # Spatial candidates from the original source; their probabilities
                    # are NOT used in the oracle mass formula.
                    positions=[sites for sites,p in model.group.spatial_kernel(None if old is None else old[0],ids,group,f,ws)]
                    for sites in positions:
                        core=(f,nxt+birth,tuple((i,s,w) for i,s,w in zip(ids,sites,ws)),group)
                        for ext_draw in product(*(tuple(range(model.observation.E)) for _ in ids)):
                            candidate=(core,tuple(zip(ids,ext_draw)))
                            density=model.transition_density(old,candidate,event)
                            # dW -> dU from true B017 Beta density; finite point
                            # Gauss quadrature of U is NOT an exact continuous integral.
                            log_pdf=sum(model.group.influence_transition_logpdf(None if old is None else old[0],i,w) for i,w in zip(ids,ws))
                            mass=density*qmass*math.exp(-log_pdf)
                            rows[candidate]+=mass
    total=math.fsum(rows.values())
    if abs(total-1)>3e-10:raise AssertionError(('source density/jacobian row not normalized',total))
    return tuple(sorted(rows.items()))


def mp_emission(model_dict,world,epoch,profile_dict):
    rho=mp.mpf(str(profile_dict['shared_state_probability']))
    probs=((0,1-rho),(-1,rho/2),(1,rho/2))
    record=epoch.to_dict();missing=set(record['scheduled_missing_sensors'])
    whole=mp.mpf('0')
    for sign,weight in probs:
        v=weight
        if not v:continue
        for op in record['epoch']['opportunities']:
            mode='SCHEDULED_MISSING' if op['sensor_id'] in missing else op['status']
            v*=source_density(model_dict,world,op,mode,profile_dict['sensors'][op['sensor_id']],sign)
        whole+=v
    return whole


def independent_history(model,epochs,profile,order):
    if not 1<=len(epochs)<=2:raise Refusal('bounded complete-history reference only T<=2')
    from functools import lru_cache
    model_dict=model.to_dict();profile_dict=profile.to_dict()
    @lru_cache(maxsize=5000)
    def row(old):return direct_source_row(model,old,order)
    @lru_cache(maxsize=5000)
    def obs(t,world):return mp_emission(model_dict,world,epochs[t],profile_dict)
    # Crucially, this oracle explicitly sums complete G history pairs, rather
    # than normalizing forward beliefs at each epoch as the production does.
    first=row(None)
    evidence=mp.mpf('0');last_alive=mp.mpf('0');last_field1=mp.mpf('0');last_two=mp.mpf('0');last_grouped=mp.mpf('0')
    means=[mp.mpf('0'),mp.mpf('0')]
    transition_count=0
    if len(epochs)==1:
        history=((world,world,p,1.) for world,p in first)
    else:
        history=((w0,w1,p0,p1) for w0,p0 in first for w1,p1 in row(w0))
    for w0,w1,p0,p1 in history:
        transition_count+=1
        mass=mp.mpf(str(p0))*mp.mpf(str(p1))*obs(0,w0)
        if len(epochs)==2:mass*=obs(1,w1)
        evidence+=mass
        if w1[0][2]:
            last_alive+=mass
            means[0]+=mass*mp.mpf(str(w1[0][2][0][2][0]))
            means[1]+=mass*mp.mpf(str(w1[0][2][0][2][1]))
        if w1[0][0]==1:last_field1+=mass
        if len(w1[0][2])==2:last_two+=mass
        if any(len(group)==2 for group in w1[0][3]):last_grouped+=mass
    if evidence<=0:raise AssertionError('no evidence')
    return {'schema':'FFBBP_E7_E3G_B_STANDALONE_B017_HISTORY_V1','claim':'SOFT_ONLY',
           'order':order,'epochs':len(epochs),'complete_history_terms':transition_count,
           'evidence_mp65':mp.nstr(evidence,40),
           'posterior_live_mp65':mp.nstr(last_alive/evidence,40),
           'posterior_two_mp65':mp.nstr(last_two/evidence,40),
           'posterior_grouped_mp65':mp.nstr(last_grouped/evidence,40),
           'posterior_field_one_mp65':mp.nstr(last_field1/evidence,40),
           'posterior_W_means_given_live_mp65':[mp.nstr(q/last_alive,40) for q in means] if last_alive else None,
           'uses_original_B017_transition_density_not_new_B_quadrature':True,
           'uses_no_ffbbp_import_gaussian_source_density':True,
           'has_exact_continuous_W_integral_certificate':False,
           'physical_truth_authenticated':False}


def evaluate(data):
    if not isinstance(data,dict) or set(data)!=set(['schema','research_claim','model','profile','epochs','quadrature_order']):
        raise Refusal('exact independent history schema')
    model=GaussianGroupBridgeModel.from_dict(data['model'])
    epochs=tuple(SelectedGaussianEpoch.from_dict(x) for x in data['epochs'])
    profile=SelectedGaussianProfile.from_dict(data['profile'])
    return independent_history(model,epochs,profile,data['quadrature_order'])

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scenario',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();p=Path(a.out);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(evaluate(json.loads(Path(a.scenario).read_text())),indent=2,sort_keys=True)+'\n')
    print('PASS B017 source-density complete history / external Gaussian mark origin',p)
