"""Independent exact-Fraction 10-history × q2 allowance-corner audit, no solver imports."""
from __future__ import annotations
from itertools import product
from fractions import Fraction as F
from pathlib import Path
import json,argparse
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
'1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
'1_births_survive_1_late':2,'1_births_survive_no_late':1,
'2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
'2_births_two_survive_no_late':2}

def check(new,parent):
    if new.get('schema')!='FFBBP_D24M_MIXED_SURVIVOR_NEWBORN_TERMINAL_CERTIFICATE_V1' or new.get('claim')!='SOFT_ONLY' or new.get('mandatory_abstention') is not True:
        raise ValueError('D24M claim/source contract wrong')
    names=sorted(COUNT)
    if set(new.get('all_histories',{}))!=set(names) or set(parent.get('all_histories',{}))!=set(names):raise ValueError('D24M incomplete partition')
    bounds=[]
    for n in names:
        x=new['all_histories'][n];old=parent['all_histories'][n]
        a,b=F(x['lower_exact']),F(x['upper_exact']); l,u=F(old['lower_exact']),F(old['upper_exact'])
        if not 0<l<=a<=b<=u or x['count']!=COUNT[n]:raise ValueError('D24M invalid source history')
        if n!='1_births_survive_1_late' and (a,b)!=(l,u):raise ValueError('D24M altered one of the nine inherited histories')
        bounds.append((COUNT[n],a,b))
    q=[];d=[]
    for i in range(3):
        x=new['terminal_probabilities'][str(i)];p=parent['terminal_probabilities'][str(i)]
        if x['q2_exact']!=p['q2_exact'] or x['D12_allowance_exact']!=p['D12_allowance_exact']:
            raise ValueError('D24M changed q2 source/numeric allowance')
        q.append(F(x['q2_exact']));d.append(F(x['D12_allowance_exact']))
    if sum(q,F())!=1 or d[1]!=d[0]+d[2]:raise ValueError('D24M q2 simplex inconsistent')
    low=[F(1)]*3; high=[F(0)]*3; tv=F(0);seen=0
    for corner in product((0,1),repeat=10):
        xs=[b if c else a for (_,a,b),c in zip(bounds,corner)]
        z=sum(xs,F());assert z>0
        ps=[sum((v for v,(g,_,_) in zip(xs,bounds) if g==k),F())/z for k in range(3)]
        for k in range(3):low[k]=min(low[k],ps[k]);high[k]=max(high[k],ps[k])
        for s0,s2 in product((-1,1),repeat=2):
            qs=(q[0]+s0*d[0],q[1]-s0*d[0]-s2*d[2],q[2]+s2*d[2])
            if not all(F(0)<=v<=F(1) for v in qs):raise ValueError('D24M q2 corner invalid')
            tv=max(tv,*(abs(ps[k]-qs[k]) for k in range(3)))
            seen+=1
    if seen!=4096 or tv!=F(new['D24M_tv_upper_exact']) or not tv<F(parent['D24L_tv_upper_exact']):
        raise ValueError('D24M independent TV/corner fail')
    for k in range(3):
        x=new['terminal_probabilities'][str(k)]
        if low[k]!=F(x['posterior_lower_exact']) or high[k]!=F(x['posterior_upper_exact']):
            raise ValueError('D24M posterior corner extrema wrong')
    return {'schema':'D24M_EXACT_FRACTION_4096_CORNER_AUDIT_V1',
            'number_of_history_corners':1024,'joint_q2_allowance_corners':4096,
            'D24M_tv_upper_exact':str(tv),'D24M_tv_upper_display':float(tv),
            'claim':'SOFT_ONLY','mandatory_abstention':True}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--certificate',required=True);ap.add_argument('--parent',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();p=Path(a.out)
    if p.exists():raise ValueError('D24M refuses independent audit overwrite')
    r=check(json.loads(Path(a.certificate).read_text()),json.loads(Path(a.parent).read_text()))
    p.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print('INDEPENDENT D24M TV',r['D24M_tv_upper_display'])
