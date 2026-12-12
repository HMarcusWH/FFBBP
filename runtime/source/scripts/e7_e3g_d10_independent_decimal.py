"""Source-free 105-digit Decimal witness check for D10 first q2 root states.
No import of FFBBP package or production reference-a/B routines.
This is independent HIGH PRECISION NUMERICAL CORROBORATION, not the Fraction proof.
"""
from __future__ import annotations
import argparse,hashlib,json,math
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path


def D(x):
    if isinstance(x,float):return Decimal.from_float(x)
    if isinstance(x,int):return Decimal(x)
    raise ValueError('numeric source expected')


def independent_root(x,state):
    b=x['model']['group']['base']
    field, next_id,entities,partition=state[0]
    extent=state[1]
    if next_id!=len(entities) or next_id>2 or [v[0] for v in entities]!=list(range(next_id)):
        raise ValueError('D10 source-free first birth identity violated')
    if len(extent)!=len(entities):raise ValueError('extent mismatched')
    lam=D(b['birth_rate']);coupling=D(b['population_coupling'])
    raw=[(lam**n / math.factorial(n)) * (coupling*(n*(n-1)//2)).exp() for n in range(3)]
    pop=raw[next_id]/sum(raw)
    a,g_split,g_merge=(D(v) for v in b['group_event_weights'])
    if next_id<2:
        group=Decimal(1)
    elif len(partition)==1 and len(partition[0])==2:
        group=g_merge/(a+g_split+g_merge)
    else:
        group=(a+g_split)/(a+g_split+g_merge)
    possible=[]
    for pos in range(2**len(entities)):
        sites=tuple((pos>>j)&1 for j in range(len(entities)))
        base_p=Decimal(1);tilt=Decimal(0)
        for (i,site,w),ss in zip(entities,sites):
            base_p*=D(b['birth_site'][ss])
            response=sum((D(f)*D(ww) for f,ww in zip(b['field_values'][field],w)),Decimal(0))
            tilt+=D(b['field_motion_gain'])*response*(2*ss-1)
        if len(sites)==2 and sites[0]==sites[1]:
            linked=len(partition)==1 and len(partition[0])==2
            tilt+=D(b['group_motion_coupling'] if linked else b['nongroup_motion_coupling'])
        possible.append((sites,base_p*tilt.exp()))
    spat=dict(possible)[tuple(ent[1] for ent in entities)]/sum(v for k,v in possible)
    pext=Decimal(1)
    for (ident,site,w),(idx,mode) in zip(entities,extent):
        if idx!=ident:raise ValueError('extent ID mismatched')
        pext*=D(x['model']['extent_initial_by_site'][site][mode])
    return D(b['field_initial'][field])*pop*group*(Decimal(1)/4)**len(entities)*spat*pext


def run(scenario,bundle):
    x=json.loads(Path(scenario).read_text());z=json.loads(Path(bundle).read_text())
    if len(z['witnesses'])!=10:raise ValueError('expected ten source-selected root witnesses')
    rows=[];all_inside=True
    with localcontext() as ctx:
        ctx.prec=105
        for w in z['witnesses']:
            p=independent_root(x,w['state'])
            low,hi=(F(y) for y in w['ideal_interval_exact'])
            exact=F(*p.as_integer_ratio())
            ok=low<=exact<=hi
            if not ok:all_inside=False
            rows.append({'index':w['index'],'within_exact_rational_bounds':ok,'decimal_105':str(p),
                         'source_float':w['emitted']})
    return {'schema':'FFBBP_E7_E3G_D10_INDEPENDENT_105_DIGIT_FIRST_ROOT_WITNESSES_V1',
            'claim':'SOFT_ONLY','witnesses_checked':len(rows),
            'all_105_digit_values_contained':all_inside,'numbers':rows,
            'independent_source_free_python_decimal':True,
            'decimal_approximation_not_certifying_interval_proof':True,
            'real_sensor_or_full_posterior_qualification':False}


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--scenario',required=True)
    ap.add_argument('--bundle',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();v=run(a.scenario,a.bundle)
    Path(a.out).write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
    if not v['all_105_digit_values_contained']:raise SystemExit('D10 independent witness containment failed')
    print('INDEPENDENT DECIMAL WITNESSES PASS',v['witnesses_checked'])
