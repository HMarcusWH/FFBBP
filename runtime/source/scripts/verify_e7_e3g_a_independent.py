#!/usr/bin/env python3
"""No FFBBP imports: independent E3/G-A single-target/clutter origin expansion.

Only the explicitly bounded one-dimensional benchmark and its two supplied
conditional physical worlds are checked; no physical authenticity guarantee.
"""
import argparse,json,math
from pathlib import Path
from itertools import product
from fractions import Fraction
import mpmath as mp
mp.mp.dps=65


def gaussian(y,mean,var):
    return mp.exp(-(mp.mpf(str(y))-mean)**2/(2*var))/mp.sqrt(2*mp.pi*var)


def derived_intensities(model,world,sensor,sign,p):
    cat=model['observation'];spec=cat['sensors'][sensor];core=world[0]
    gain=mp.mpf(str(p['relative_count_gain']))
    factor=1+sign*gain
    bias=sign*mp.mpf(str(p['mark_bias'][0]))
    base=mp.mpf(str(spec['clutter_rate']))
    out=[(base*factor,mp.mpf(str(spec['clutter_mean'][0]))+bias,mp.mpf(str(spec['clutter_covariance'][0][0])))]
    ext=dict(world[1]);fields=model['group']['base']['field_values'][core[0]]
    for entity,site,weights in core[2]:
        mode=ext[entity]
        ret=mp.mpf(str(spec['return_rates'][site][mode]))
        response=sum(mp.mpf(str(x))*mp.mpf(str(y)) for x,y in zip(fields,weights))
        ret=ret*mp.exp(mp.mpf(str(model['field_return_gain']))*response)
        mean=mp.mpf(str(cat['site_centers'][site][0]))+mp.mpf(str(spec['mark_offsets'][site][mode][0]))+bias
        var=mp.mpf(str(cat['extent_covariances'][mode][0][0]))+mp.mpf(str(spec['measurement_covariance'][0][0]))
        out.append((ret*factor,mean,var))
    return out


def source_density(model,world,op,mode,p,sign):
    if mode=='UNAVAILABLE':return mp.mpf('1')
    intensities=derived_intensities(model,world,op['sensor_id'],sign,p)
    lam=sum(v[0] for v in intensities)
    void=mp.exp(-lam)
    r0=mp.mpf(str(p['report_empty']));r1=mp.mpf(str(p['report_nonempty']))
    if mode=='SCHEDULED_MISSING':return (1-r0)*void+(1-r1)*(1-void)
    marks=op['marks']
    if not marks:return r0*void
    factors=[]
    for assignments in product(range(len(intensities)),repeat=len(marks)):
        value=mp.mpf('1')
        for m,a in zip(marks,assignments):
            rate,mean,var=intensities[a]
            value*=rate*gaussian(m[0],mean,var)
        factors.append(value)
    return r1*void*sum(factors)


def evidence(model,path,epochs,profile):
    rho=mp.mpf(str(profile['shared_state_probability']))
    weights=((0,1-rho),(-1,rho/2),(1,rho/2))
    whole=mp.mpf('1')
    for world,ep in zip(path,epochs):
        missing=set(ep['scheduled_missing_sensors'])
        local=mp.mpf('0')
        for sign,w in weights:
            row=w
            for op in ep['epoch']['opportunities']:
                mode='SCHEDULED_MISSING' if op['sensor_id'] in missing else op['status']
                row*=source_density(model,world,op,mode,profile['sensors'][op['sensor_id']],sign)
            local+=row
        whole*=local
    return whole


def collapsed_counts(model,world,profile):
    """No Gaussian integration approximation: analytic Poisson count PGF."""
    rho=mp.mpf(str(profile['shared_state_probability']))
    states=((0,1-rho),(-1,rho/2),(1,rho/2))
    sensors=sorted(profile['sensors'])
    outcome={}
    for statuses in product(('E','P','M'),repeat=len(sensors)):
        total=mp.mpf('0')
        for sign,w in states:
            product_val=w
            for s,st in zip(sensors,statuses):
                p=profile['sensors'][s]
                lam=sum(x[0] for x in derived_intensities(model,world,s,sign,p))
                q=mp.exp(-lam)
                r0=mp.mpf(str(p['report_empty']));r1=mp.mpf(str(p['report_nonempty']))
                factors={'E':r0*q,'P':r1*(1-q),'M':(1-r0)*q+(1-r1)*(1-q)}
                product_val*=factors[st]
            total+=product_val
        outcome[''.join(statuses)]=total
    assert abs(sum(outcome.values())-1)<mp.mpf('1e-62')
    return outcome


def evaluate(scenario):
    assert set(scenario) in ({'schema','model','profile','world_paths','epochs','research_claim'}, {'schema','model','profile','world_paths','epochs','research_claim','case_id'})
    assert scenario['schema']=='FFBBP_E7_E3G_A_CONDITIONAL_INPUT_V1'
    assert scenario['research_claim']=='SOFT_ONLY'
    model=scenario['model'];ep=scenario['epochs'];profile=scenario['profile']
    probs={k:evidence(model,v,ep,profile) for k,v in scenario['world_paths'].items()}
    a=probs['EMPTY_WORLD'];b=probs['ONE_ENTITY_WORLD']
    q=b/(a+b)
    cc={name:collapsed_counts(model,worlds[0],profile) for name,worlds in scenario['world_paths'].items()}
    # Count-collapse PGF independent of conditional return-mark means/covariance
    return {'schema':'FFBBP_E7_E3G_A_STANDALONE_MP65_REFERENCE_V1','claim':'SOFT_ONLY',
       'evidence':{key:mp.nstr(val,45) for key,val in probs.items()},
       'one_entity_equal_prior':mp.nstr(q,45),
       'count_distributions':{name:{key:mp.nstr(val,30) for key,val in c.items()} for name,c in cc.items()},
       'each_count_measure_normalized':True,
       'source_module_imported':False,'physical_source_authenticated':False,
       'G_population_prior_or_transition_integrated':False}


def selection_alias():
    """Exact count-coarsened Poisson-MNAR alias: two different void/count laws."""
    rows=[]
    # alpha is exact void probability e^-Lambda.
    for q,r0,rpos in [(Fraction(1,2),Fraction(4,5),Fraction(1,5)),
                       (Fraction(4,5),Fraction(1,2),Fraction(1,2))]:
        rows.append((q*r0,(1-q)*rpos,q*(1-r0)+(1-q)*(1-rpos)))
    assert rows[0]==rows[1]==(Fraction(2,5),Fraction(1,10),Fraction(1,2))
    return {'schema':'FFBBP_E7_E3G_A_EXACT_COARSENED_POISSON_MNAR_ALIAS_V1',
      'law_A':{'poisson_void_probability':'1/2','return_rate':'log(2)',
               'report_empty':'4/5','report_nonempty':'1/5'},
      'law_B':{'poisson_void_probability':'4/5','return_rate':'log(5/4)',
               'report_empty':'1/2','report_nonempty':'1/2'},
      'observable_empty_nonempty_missing':['2/5','1/10','1/2'],
      'same_all_finite_iid_coarsened_counts':True,
      'not_full_continuous_Gaussian_markset_equivalence':True,
      'not_full_E3G_Group_population_equivalence':True,'claim':'SOFT_ONLY'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scenario',required=True);ap.add_argument('--output',required=True)
    arg=ap.parse_args()
    data=evaluate(json.loads(Path(arg.scenario).read_text()))
    data['alias']=selection_alias()
    Path(arg.output).write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    print('PASS independent 65-dps Gaussian-origin enumeration + count PGF normalization + exact count-category alias')
