"""Source-free 100-digit independently formulated *conditional* Janossy audit.

No ffbbp imports. Reads self-contained D4 source witness JSON and reconstructs
1D Gaussian/Poisson Janossy from raw site/extent specs, shared source nuisance
and count-selective reports. Does NOT reconstruct the interacting G prior.
"""
import json, sys
from pathlib import Path
from fractions import Fraction as F
import mpmath as mp
mp.mp.dps=105

root=Path(__file__).resolve().parents[1]
source=Path(sys.argv[1]) if len(sys.argv)>1 else root/'evidence/e7_e3g_d4_research/FIXED_WORLD_SOURCE_WITNESSES.json'
d=json.loads(source.read_text())

def M(x):
    if isinstance(x,bool):raise ValueError('bool not numeric')
    if isinstance(x,int):return mp.mpf(x)
    if isinstance(x,float):
        num,den=x.as_integer_ratio()
        return mp.mpf(num)/den
    if isinstance(x,F):return mp.mpf(x.numerator)/x.denominator
    raise ValueError('unsupported value')

def gaussian(y,mu,var):
    return mp.exp(-(y-mu)**2/(2*var))/mp.sqrt(2*mp.pi*var)

def eval_sensor(model, profile, ep, world, op, sign):
    sensor=op['sensor_id'];src=model['observation']['sensors'][sensor]
    prm=profile['sensors'][sensor]
    status=('SCHEDULED_MISSING' if sensor in ep['scheduled_missing_sensors'] else op['status'])
    if status=='UNAVAILABLE':return mp.mpf(1)
    gain=1+sign*M(prm['relative_count_gain'])
    clutter=gain*M(src['clutter_rate'])
    intensity=[(clutter,M(src['clutter_mean'][0])+sign*M(prm['mark_bias'][0]),
                M(src['clutter_covariance'][0][0]))]
    field=world[0][0]
    extent={int(i):int(ex) for i,ex in world[1]}
    for ent in world[0][2]:
        identifier,site,weights=ent
        k=extent[int(identifier)]
        response=sum((M(a)*M(w) for a,w in zip(
            model['group']['base']['field_values'][field],weights)),mp.mpf(0))
        rate=gain*M(src['return_rates'][site][k])*mp.exp(M(model['field_return_gain'])*response)
        mean=M(model['observation']['site_centers'][site][0])+M(src['mark_offsets'][site][k][0])+sign*M(prm['mark_bias'][0])
        var=M(model['observation']['extent_covariances'][k][0][0])+M(src['measurement_covariance'][0][0])
        intensity.append((rate,mean,var))
    lam=sum((r for r,_,_ in intensity),mp.mpf(0))
    void=mp.exp(-lam)
    r0=M(prm['report_empty']);rp=M(prm['report_nonempty'])
    if status=='SCHEDULED_MISSING':return (1-rp)*(1-void)+(1-r0)*void
    assert status=='ACTIVE'
    marks=op['marks']
    product=mp.mpf(1)
    for mark in marks:
        z=M(mark[0]);product*=sum((rate*gaussian(z,mean,var) for rate,mean,var in intensity),mp.mpf(0))
    return (r0 if not marks else rp)*void*product

def janossy(model,profile,epoch,world):
    rho=M(profile['shared_state_probability'])
    total=mp.mpf(0)
    for sign,weight in [(0,1-rho),(-1,rho/2),(1,rho/2)]:
        if weight==0:continue
        part=mp.mpf(weight)
        for op in epoch['epoch']['opportunities']:
            part*=eval_sensor(model,profile,epoch,world,op,sign)
        total+=part
    return total

errors=[];rows=[]
for i,w in enumerate(d['witnesses']):
    truth=janossy(d['model'],d['profile'],w['selected_epoch'],w['world'])
    l,h=[F(z) for z in w['exact_real_interval']]
    L=mp.mpf(l.numerator)/l.denominator;H=mp.mpf(h.numerator)/h.denominator
    v=M(w['source_numeric_janossy'])
    e=F(w['source_error_upper_exact']);E=mp.mpf(e.numerator)/e.denominator
    if not (L<=truth<=H and abs(truth-v)<=E):
        raise RuntimeError(f'D4 independent Janossy verification failed at witness {i}')
    errors.append(abs(truth-v))
    rows.append({'witness':i,'scenario_label':w['scenario_label'],'epoch':w['epoch'],
       'ideal_exact_real_inside':True,'source_absolute_difference_bounded':True,
       'mpmath_janossy_30digits':mp.nstr(truth,30)})
out={'schema':'FFBBP_E7_E3G_D4_SOURCE_FREE_105_DIGIT_CHECK_V1',
     'claim':'SOFT_ONLY','witness_count':len(rows),'all_inside_exact_rational_intervals':True,
     'source_binary64_differences_within_proved_upper':True,
     'max_abs_source_difference_approx':float(max(errors)),
     'independently_proves_B017_G_prior':False,'certifies_integrated_T2_posterior':False,
     'decision':'ABSTAIN', 'rows':rows}
name=root/'evidence/e7_e3g_d4_research/INDEPENDENT_105DIGIT_FIXED_JANOSSY.json'
name.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print('PASS source-free fixed-world high precision',len(rows),'witnesses')
