"""D7 independent 105-digit mathematical path and selected-Gaussian source check.

NO ffbbp imports. Rebuilds the exact-real finite conditional B016/B017
population and site event, q2 weights at explicitly represented binary W,
site/extent, and source-specific Gaussian/Poisson mark-origin density.
Checks exact Fraction enclosures produced by D7, but the common source-model
mathematical assumptions are NOT independently validated physical science.
"""
from __future__ import annotations
import argparse,json,math
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import mpmath as mp
mp.mp.dps=105


def M(x):
    if isinstance(x,bool):raise ValueError('not a numeric truth input')
    if isinstance(x,int):return mp.mpf(x)
    if isinstance(x,float):
        a,b=x.as_integer_ratio();return mp.mpf(a)/mp.mpf(b)
    if isinstance(x,F):return mp.mpf(x.numerator)/mp.mpf(x.denominator)
    raise ValueError('not exact numeric')

def to_mp_fraction(s):
    x=F(s);return mp.mpf(x.numerator)/mp.mpf(x.denominator)

def pair(n):return n*(n-1)//2

def source_population_probability(model,old,new):
    b=model['group']['base'];oldcore=old[0];newcore=new[0]
    old_entities=oldcore[2];old_ids=[t[0] for t in old_entities]
    new_ids=[t[0] for t in newcore[2]]
    survivors=tuple(i for i in old_ids if i in new_ids)
    births=newcore[1]-oldcore[1]
    given=(survivors,births)
    raw=[]
    for mask in product((0,1),repeat=len(old_entities)):
        keep=tuple(ent[0] for ent,m in zip(old_entities,mask) if m)
        bern=mp.mpf(1)
        for ent,m in zip(old_entities,mask):
            prob=M(b['survival_by_site'][ent[1]])
            bern*=prob if m else 1-prob
        if bern<=0:continue
        cap=min(b['max_births_per_epoch'],b['max_live']-len(keep),
                b['max_ever_born']-oldcore[1])
        for k in range(cap+1):
            inside=sum(pair(sum(i in keep for i in part)) for part in oldcore[3])
            coupling=M(b['population_coupling'])*(pair(len(keep)+k)+inside)
            weight=bern*M(b['birth_rate'])**k/math.factorial(k)*mp.exp(coupling)
            raw.append(((keep,k),weight))
    norm=mp.fsum([v for key,v in raw]);assert norm>0
    matches=[v for k,v in raw if k==given]
    if len(matches)!=1:raise ValueError('illegal transition population')
    return matches[0]/norm

def source_group_probability(model,old,new):
    b=model['group']['base'];ids=tuple(v[0] for v in new[0][2])
    prev=[tuple(i for i in group if i in ids) for group in old[0][3]]
    blocks=[g for g in prev if g]
    occupied={i for g in blocks for i in g}
    blocks.extend((i,) for i in ids if i not in occupied)
    base=tuple(sorted(blocks));destination=tuple(tuple(g) for g in new[0][3]);a,c,d=map(M,b['group_event_weights'])
    if len(ids)<2:return mp.mpf(1) if destination==base else mp.mpf(0)
    z=a+c+d
    if len(base)==1:
        # Source grouped old pair: STAY + MERGE collapse to same grouped state.
        return (a+d)/z if destination==base else (c/z if destination==((ids[0],),(ids[1],)) else mp.mpf(0))
    return (a+c)/z if destination==base else (d/z if destination==(ids,) else mp.mpf(0))

def spatial_probability(model,old,new):
    b=model['group']['base'];ids=tuple(z[0] for z in new[0][2]);ws=[z[2] for z in new[0][2]]
    oldsites={i:s for i,s,w in old[0][2]}
    allraw=[];grouped=tuple(tuple(g) for g in new[0][3]);field=new[0][0]
    for sites in product(range(b['site_count']),repeat=len(ids)):
        t=mp.mpf(0);prior=mp.mpf(1)
        for i,site,w in zip(ids,sites,ws):
            prior*=M(b['motion_transition'][oldsites[i]][site]) if i in oldsites else M(b['birth_site'][site])
            response=mp.fsum([M(x)*M(y) for x,y in zip(b['field_values'][field],w)])
            t+=M(b['field_motion_gain'])*response*(M(2*site)/max(1,b['site_count']-1)-1)
        for j in range(len(ids)):
            for k in range(j+1,len(ids)):
                if sites[j]!=sites[k]:continue
                linked=any(ids[j] in g and ids[k] in g for g in grouped)
                t+=M(b['group_motion_coupling'] if linked else b['nongroup_motion_coupling'])
        allraw.append((sites,prior*mp.exp(t)))
    z=mp.fsum([v for _,v in allraw]); assert z>0
    selected=tuple(v[1] for v in new[0][2]);candidates=[v for s,v in allraw if s==selected]
    if len(candidates)!=1:raise ValueError('illegal spatial combination')
    return candidates[0]/z

def transition(model,old,new):
    b=model['group']['base'];newcore=new[0]
    population=source_population_probability(model,old,new)
    groups=source_group_probability(model,old,new)
    site=spatial_probability(model,old,new)
    field=M(b['field_transition'][old[0][0]][newcore[0]])
    extent=mp.mpf(1)
    oldext=dict(old[1]); newent={i:s for i,s,w in newcore[2]}
    for i,e in new[1]:
        si=newent[i]
        row=(model['extent_transition_by_site'][si][oldext[i]] if i in oldext
             else model['extent_initial_by_site'][si])
        extent*=M(row[e])
    wprob=mp.mpf(1)/mp.mpf(4)**len(newcore[2])
    return field*population*groups*wprob*site*extent,site

def gaussian(y,mu,var):return mp.exp(-(y-mu)**2/(2*var))/mp.sqrt(2*mp.pi*var)

def sensor_likelihood(model,profile,epoch,new,op,sign):
    src=op['sensor_id'];p=profile['sensors'][src];cat=model['observation']['sensors'][src]
    mode='SCHEDULED_MISSING' if src in epoch['scheduled_missing_sensors'] else op['status']
    if mode=='UNAVAILABLE':return mp.mpf(1)
    gain=1+sign*M(p['relative_count_gain']);ext=dict(new[1]);f=new[0][0]
    comps=[(gain*M(cat['clutter_rate']), M(cat['clutter_mean'][0])+sign*M(p['mark_bias'][0]), M(cat['clutter_covariance'][0][0]))]
    for identifier,site,w in new[0][2]:
        z=ext[identifier]
        response=mp.fsum([M(a)*M(c) for a,c in zip(model['group']['base']['field_values'][f],w)])
        lam=gain*M(cat['return_rates'][site][z])*mp.exp(M(model['field_return_gain'])*response)
        mean=M(model['observation']['site_centers'][site][0])+M(cat['mark_offsets'][site][z][0])+sign*M(p['mark_bias'][0])
        cov=M(model['observation']['extent_covariances'][z][0][0])+M(cat['measurement_covariance'][0][0])
        comps.append((lam,mean,cov))
    intensity=mp.fsum([a for a,b,c in comps]);q=mp.exp(-intensity)
    r0=M(p['report_empty']);rp=M(p['report_nonempty'])
    if mode=='SCHEDULED_MISSING':return (1-rp)*(1-q)+(1-r0)*q
    if mode!='ACTIVE':raise ValueError('invalid mode')
    out=q*(r0 if not op['marks'] else rp)
    for v in op['marks']:
        out*=mp.fsum([lam*gaussian(M(v[0]),mean,cov) for lam,mean,cov in comps])
    return out

def source_janossy(model,profile,epoch,new):
    rho=M(profile['shared_state_probability']);result=mp.mpf(0)
    for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        if prior==0:continue
        term=mp.mpf(prior)
        for op in epoch['epoch']['opportunities']:
            term*=sensor_likelihood(model,profile,epoch,new,op,sign)
        result+=term
    return result

def run(bundle):
    model=bundle['model'];profile=bundle['profile'];ep=bundle['epoch']
    results=[];max_trans=mp.mpf(0);max_site=mp.mpf(0);max_lik=mp.mpf(0)
    for i,row in enumerate(bundle['witnesses']):
        t,site=transition(model,row['parent_world'],row['world'])
        likelihood=source_janossy(model,profile,ep,row['world'])
        a,b=[to_mp_fraction(x) for x in row['transition_ideal_at_float_W_interval']]
        c,d=[to_mp_fraction(x) for x in row['spatial_exact_real_interval']]
        e,f=[to_mp_fraction(x) for x in row['source_janossy_exact_real_interval']]
        if not (a<=t<=b and c<=site<=d and e<=likelihood<=f):
            raise ValueError(f'Independent D7 high precision outside exact enclosure at witness {i}')
        numeric=M(row['source_transition_binary64']);source_sp=M(row['source_spatial_binary64'])
        numeric_lik=M(row['source_janossy_binary64'])
        if not (abs(numeric-t)<=to_mp_fraction(row['source_transition_error_upper_exact'])
            and abs(source_sp-site)<=max(abs(source_sp-c),abs(source_sp-d))
            and abs(numeric_lik-likelihood)<=to_mp_fraction(row['source_janossy_error_upper_exact'])):
            raise ValueError(f'Independent D7 source float error exceeds declared bound {i}')
        max_trans=max(max_trans,abs(numeric-t))
        max_site=max(max_site,abs(source_sp-site))
        max_lik=max(max_lik,abs(numeric_lik-likelihood))
        results.append({'index':i,'source_transition_and_spatial_and_janossy_contained':True,
                        'transition_ideal_30digits':mp.nstr(t,30),
                        'spatial_ideal_30digits':mp.nstr(site,30),
                        'Janossy_ideal_30digits':mp.nstr(likelihood,30)})
    return {'schema':'FFBBP_E7_E3G_D7_NO_FFBBP_IMPORT_105_DIGIT_REFERENCE_V1',
       'claim':'SOFT_ONLY','witnesses_checked':len(results),
       'independent_mathematical_routine_did_not_import_source':True,
       'all_transition_spatial_janossy_inside_exact_real_intervals':True,
       'max_transition_abs_source_float_minus_real_display':float(max_trans),
       'max_spatial_abs_source_float_minus_real_display':float(max_site),
       'max_janossy_abs_source_float_minus_real_display':float(max_lik),
       'no_full_trajectory_integration_or_operational_truth':True,'decision':'ABSTAIN','rows':results}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',required=True);ap.add_argument('--out',required=True)
    args=ap.parse_args()
    src=json.loads(Path(args.bundle).read_text());out=run(src)
    Path(args.out).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':'PASS','witnesses':out['witnesses_checked'],'scope':'D7_SOURCE_SPECIFIC_ONLY'}))
