#!/usr/bin/env python3
"""Independently calculate small B016 population moments at 100 decimal digits.

Does not import FFBBP package/D2 module, does not certify floating arithmetic
or replicate any real physical data. Exact-rational proof is in the D2 module;
this is only a source-structure and high-precision diagnostic cross-check.
"""
from __future__ import annotations
import argparse,itertools,json,hashlib,math
from fractions import Fraction as F
from pathlib import Path
import mpmath as mp

mp.mp.dps=100


def high(x):
    y=F.from_float(float(x))
    return mp.mpf(y.numerator)/mp.mpf(y.denominator)


def rows(spec,old):
    rate=high(spec['birth_rate'])
    gamma=high(spec['population_coupling'])
    living=() if old is None else old[0]
    part=() if old is None else old[1]
    nxt=0 if old is None else old[2]
    out=[]
    for mask in itertools.product((0,1),repeat=len(living)):
        survivors=tuple(x[0] for x,m in zip(living,mask) if m)
        bern=mp.mpf(1)
        for (idx,site),m in zip(living,mask):
            p=high(spec['survival_by_site'][site])
            bern*=p if m else (1-p)
        if not bern:continue
        max_new=min(spec['max_births_per_epoch'],spec['max_live']-len(survivors),spec['max_ever_born']-nxt)
        oldpairs=sum(math.comb(sum(idx in survivors for idx in block),2) for block in part)
        for k in range(max_new+1):
            v=bern*(rate**k/mp.factorial(k))*mp.exp(gamma*(math.comb(len(survivors)+k,2)+oldpairs))
            if v>0:out.append((len(survivors)+k,v))
    den=sum((w for n,w in out),mp.mpf(0))
    if den<=0:raise ValueError('zero denominator')
    return out,den


def moments(world,base):
    r,z=rows(base,world)
    return sum((n*w for n,w in r),mp.mpf(0))/z


def all_worlds(n):
    ids=tuple(range(n))
    parts=[tuple((x,) for x in ids)]
    if n==2:parts += [((0,1),)]
    for sites in itertools.product(range(2),repeat=n):
        living=tuple(zip(ids,sites))
        for groups in parts:
            yield living,groups,n


def evaluate(scenario):
    b=scenario['model']['group']['base']
    if (b['max_live'],b['max_ever_born'],b['site_count'])!=(2,2,2):
        raise ValueError('only frozen two-entity two-site example')
    r,den=rows(b,None)
    e1=sum((n*w for n,w in r),mp.mpf(0))/den
    p0=[sum((w for n,w in r if n==k),mp.mpf(0))/den for k in range(3)]
    upper_by_n=[max(moments(old,b) for old in all_worlds(n)) for n in range(3)]
    e2=sum((a*c for a,c in zip(p0,upper_by_n)),mp.mpf(0))
    return {'method':'independent mpmath 100 digit direct population S,k enumeration; NOT certificate',
        'E_N1_highprecision':mp.nstr(e1,65),
        'P_N1_by_cardinality_highprecision':[mp.nstr(v,65) for v in p0],
        'sup_E_N2_given_N1_highprecision':[mp.nstr(v,65) for v in upper_by_n],
        'E_N2_envelope_highprecision':mp.nstr(e2,65),
        'all_11_structural_first_epoch_states_evaluated':True,
        'scientific_claim':'SOFT_ONLY',
        'output':'DIAGNOSTIC_ONLY_NOT_INTERVAL_PROOF'}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--scenario',required=True)
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    raw=Path(args.scenario).read_bytes();obj=json.loads(raw)
    result=evaluate(obj)
    result['scenario_sha256']=hashlib.sha256(raw).hexdigest()
    Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('INDEPENDENT HIGH PRECISION DIAGNOSTIC',result['E_N1_highprecision'],result['E_N2_envelope_highprecision'])

if __name__=='__main__': main()
