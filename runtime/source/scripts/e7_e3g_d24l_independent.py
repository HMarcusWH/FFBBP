"""D24L independent exact-rational 4096-corner ten-history check.

No FFBBP model code nor primary posterior composer imports. It verifies
both the numerical source q2 allowances jointly (four vertices) and
10 positive-history endpoint choices (1024 corners), exact posterior extrema,
TV identity for the 3-atom alphabet and preservation of the nine histories.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from itertools import product
import argparse,json,hashlib

COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
 '1_births_survive_1_late':2,'1_births_survive_no_late':1,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2}


def check(new,old):
    if new.get('schema')!='FFBBP_D24L_TWO_SURVIVOR_SOURCE_BOUND_TERMINAL_CERTIFICATE_V1':
        raise ValueError('D24L wrong certificate schema')
    if new.get('mandatory_abstention') is not True or new.get('claim')!='SOFT_ONLY':
        raise ValueError('D24L claim promotion refused')
    names=sorted(COUNT)
    if set(new['all_histories'])!=set(names) or set(old['all_histories'])!=set(names):
        raise ValueError('D24L incomplete ten-history partition')
    rows=[]
    for n in names:
        v=new['all_histories'][n];p=old['all_histories'][n]
        a,b=F(v['lower_exact']),F(v['upper_exact'])
        la,ub=F(p['lower_exact']),F(p['upper_exact'])
        if not 0<la<=a<=b<=ub or v['count']!=COUNT[n]:
            raise ValueError('D24L unsound history/nesting')
        if n!='2_births_two_survive_no_late' and (a,b)!=(la,ub):
            raise ValueError('D24L other nine source histories altered')
        rows.append((COUNT[n],a,b))
    src=[];d12=[]
    for k in range(3):
        a=new['terminal_probabilities'][str(k)];p=old['terminal_probabilities'][str(k)]
        if a['q2_exact']!=p['q2_exact'] or a['D12_allowance_exact']!=p['D12_allowance_exact']:
            raise ValueError('D24L inherited source/numerical drift')
        src.append(F(a['q2_exact']));d12.append(F(a['D12_allowance_exact']))
    if sum(src,F())!=1 or d12[1]!=d12[0]+d12[2]:
        raise ValueError('D24L joint q2 simplex allowances inconsistent')
    lower=[F(1)]*3;upper=[F()]*3;tv=F();counter=0
    for choices in product((0,1),repeat=10):
        values=[r[2] if ch else r[1] for r,ch in zip(rows,choices)]
        denom=sum(values,F())
        if denom<=0:raise ValueError('D24L denominator not positive')
        probs=[sum((values[j] for j,r in enumerate(rows) if r[0]==k),F())/denom for k in range(3)]
        for k in range(3):lower[k]=min(lower[k],probs[k]);upper[k]=max(upper[k],probs[k])
        for s0,s2 in product((-1,1),repeat=2):
            q=(src[0]+s0*d12[0],src[1]-s0*d12[0]-s2*d12[2],src[2]+s2*d12[2])
            if not all(F(0)<=z<=F(1) for z in q):raise ValueError('D24L q2 numerical vertex invalid')
            tv=max(tv,*(abs(probs[k]-q[k]) for k in range(3)))
            counter+=1
    for k in range(3):
        a=new['terminal_probabilities'][str(k)]
        if (lower[k],upper[k])!=(F(a['posterior_lower_exact']),F(a['posterior_upper_exact'])):
            raise ValueError('D24L exact posterior extrema mismatch')
    if counter!=4096 or tv!=F(new['D24L_tv_upper_exact']) or tv>=F(old['D24K_tv_upper_exact']):
        raise ValueError('D24L global TV or strict improvement invalid')
    return {'schema':'D24L_INDEPENDENT_TEN_HISTORY_EXACT_CORNER_AUDIT_V1',
            'source_independent_exact_rational':True,'history_corners':1024,
            'joint_D12_corners':4096,'tv_upper_exact':str(tv),'tv_upper_display':float(tv),
            'claim':'SOFT_ONLY','mandatory_abstention':True}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--certificate',required=True);ap.add_argument('--parent',required=True);ap.add_argument('--out',required=True)
    a=ap.parse_args();p=Path(a.out)
    if p.exists():raise ValueError('D24L check cannot overwrite')
    result=check(json.loads(Path(a.certificate).read_text()),json.loads(Path(a.parent).read_text()))
    p.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print('PASS D24L independent',result['tv_upper_display'],hashlib.sha256(p.read_bytes()).hexdigest())
