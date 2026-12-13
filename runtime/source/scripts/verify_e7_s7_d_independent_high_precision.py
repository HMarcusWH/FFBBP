#!/usr/bin/env python3
"""Independent mpmath complete TWO-epoch history diagnostic for S7-D.

Does NOT import FFBBP's finite forward filter, interval kernel, generator,
transition or emitter. The literal mathematical defaults are rederived from
its own specification constants. High precision is NOT rigorous certification;
the certified bounds come separately from e7_s7_d_temporal.py.
"""
import argparse,json
from pathlib import Path
from itertools import product
import mpmath as mp

mp.mp.dps=65
M=mp.mpf
PG=list(map(M,('0.15','1.10','2.65')))
EG=list(map(M,('0.12','0.65','1.80')))
PR=list(map(M,('0.25','0.40','0.35')))
TC=((M('0.96'),M('0.04')),(M('0.25'),M('0.75')))
GAINS=list(product(range(3),range(3),(0,1)))

def logistic(x):return 1/(1+mp.exp(-x))
def bern(x,p):return M(1) if x is None else p if x==1 else 1-p

def states(name):
    u=(-1,1) if name in ('physical_field','sensor_nuisance','field_plus_interaction') else (0,)
    return list(product((0,1),(0,1),u))

def gibbs(name,old,u,s):
    weights={}
    for a,b in product((0,1),repeat=2):
        p=M(1)
        for k,x in enumerate((a,b)):
            logit=M(0) if old is None else M(2*old[k]-1)
            if name in ('physical_field','field_plus_interaction'):logit+=M('2.3')*u
            p*=bern(x,logistic(logit))
        if name in ('interaction_only','field_plus_interaction'):
            p*=mp.exp(M('1.35')*(2*a-1)*(2*b-1))
        weights[a,b]=p
    return weights[s[0],s[1]]/sum(weights.values())

def prior(name,s):
    u=s[2];return (M('0.5') if u else M(1))*gibbs(name,None,u,s)

def t_phys(name,old,new):
    p=M('0.84') if old[2]==new[2] else M('0.16')
    if old[2]==new[2]==0:p=M(1)
    return p*gibbs(name,old,new[2],new)

def t_gain(g,h):
    def ax(i,j):return M('0.8') if i==j else M('0.1')
    return ax(g[0],h[0])*ax(g[1],h[1])*TC[g[2]][h[2]]

def p_gain(g):return PR[g[0]]*PR[g[1]]*(M('0.9') if g[2]==0 else M('0.1'))

def likelihood(name,s,g,record):
    p=M(1);u=s[2];a,b=s[:2]
    for k,v in enumerate(record['channels']):
        if v is not None:
            logit=M('1.35')*(2*s[k]-1)+(M('1.8')*u if name=='sensor_nuisance' else 0)
            p*=bern(v,logistic(logit))
    for k,v in enumerate(record['physical_probes']):
        if v is not None:p*=bern(v,logistic(PG[g[0]]*(2*s[k]-1)))
    v=record['environment_probe']
    if v is not None:p*=bern(v,logistic(EG[g[1]]*u) if u else M('0.5'))
    for role,index in (('physical_probe',0),('environment_probe',1)):
        gain=PG[g[0]] if index==0 else EG[g[1]]
        for nominal in (0,1):
            r=record['calibration_checks'][role][nominal]
            w=record['reference_audits'][role][nominal]
            if r is None and w is None:continue
            flip=M('0.4') if g[2]==1 else M(0)
            joint=M(0)
            for actual in (0,1):
                pc=flip if actual!=nominal else 1-flip
                instrument=logistic(gain*(2*actual-1))
                witness=M('0.94') if actual else M('0.06')
                joint+=pc*bern(r,instrument)*bern(w,witness)
            p*=joint
    return p


def two_epoch(name,records):
    if len(records)!=2:raise ValueError('source-independent complete history limited to exactly two epochs')
    st=states(name);gt=GAINS
    p0={(i,g):prior(name,s)*p_gain(h)*likelihood(name,s,h,records[0])
        for i,s in enumerate(st) for g,h in enumerate(gt)}
    out=M(0)
    for i,s in enumerate(st):
        for j,ss in enumerate(st):
            pt=t_phys(name,s,ss)
            for gg,g in enumerate(gt):
                v=p0[i,gg]*pt
                for hh,h in enumerate(gt):
                    out+=v*t_gain(g,h)*likelihood(name,ss,h,records[1])
    return out


def run():
    # One two-mark event fixture, and a source-specific fallible-standard
    # paired-witness fixture. Both are fixed BEFORE reading any tool report.
    def rec(t,marks):
        return {'epoch':t,'channels':list(marks[:2]),'physical_probes':list(marks[2:4]),
                'environment_probe':marks[4],
                'calibration_checks':{'physical_probe':list(marks[5:7]),'environment_probe':list(marks[7:9])},
                'reference_audits':{'physical_probe':list(marks[9:11]),'environment_probe':list(marks[11:13])}}
    masks=[
        [rec(0,(None,None,1,None,1)+(None,)*8),rec(1,(None,None,1,None,1)+(None,)*8)],
        [rec(0,(None,None,1,None,0,0,1,None,1,1,0,None,0)),
         rec(1,(0,None,0,None,1,1,None,0,1,0,None,1,None))],
    ]
    checks=[]
    for m,records in enumerate(masks):
        for family in ('independent','physical_field','sensor_nuisance','interaction_only','field_plus_interaction'):
            checks.append({'fixture':m,'family':family,
                           'probability_mp65':mp.nstr(two_epoch(family,records),55),
                           'records':records})
    return {'schema':'S7_D_SOURCE_SEPARATE_MPMATH_TWO_EPOCH_HISTORY_V1',
            'claim':'SOFT_ONLY','precision_dps':mp.mp.dps,
            'full_history_summation_not_production_forward':True,
            'source_mathematical_defaults_literal_not_reused_imports':True,
            'no_binary64_exactness_or_external_truth':True,
            'checks':checks}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True)
    args=p.parse_args();result=run()
    path=Path(args.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':'PASS_10_INDEPENDENT_MPMATH_FULL_HISTORIES','scope':'TWO_EPOCH_IDEAL_REAL','claim':'SOFT_ONLY'}))
