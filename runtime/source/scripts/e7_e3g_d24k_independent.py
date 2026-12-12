"""Independent exhaustive 10-history/4-q2-allowance exact-Fraction D24K audit.

No import from D24K primary composer or FFBBP runtime. Proves displayed
coordinate enclosures and TV = max over 4096 interval/numeric-corner pairs.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
from itertools import product
import json,argparse,hashlib

COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
'1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
'1_births_survive_1_late':2,'1_births_survive_no_late':1,
'2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
'2_births_two_survive_no_late':2}

def check(data,parent):
    if data.get('schema')!='FFBBP_D24K_SOURCE_BOUND_TERMINAL_CARDINALITY_V1' or data.get('mandatory_abstention') is not True:
        raise ValueError('D24K independent certificate scope mismatch')
    names=sorted(COUNT)
    hist=data['all_histories']
    if set(hist)!=set(names) or set(parent['ten_histories'])!=set(names):
        raise ValueError('D24K independent history count mismatch')
    rows=[]
    for name in names:
        a=F(hist[name]['lower_exact']);b=F(hist[name]['upper_exact'])
        pa=F(parent['ten_histories'][name]['lower_exact']);pb=F(parent['ten_histories'][name]['upper_exact'])
        if not (0<pa<=a<=b<=pb and hist[name]['count']==COUNT[name]):
            raise ValueError('D24K independent history inclusion failed')
        if name!='1_births_survive_no_late' and (a,b)!=(pa,pb):
            raise ValueError('D24K independent unpermitted original history modification')
        rows.append((COUNT[name],a,b))
    src=[];allow=[]
    for k in range(3):
        x=data['terminal_probabilities'][str(k)]
        y=parent['terminal_probabilities'][str(k)]
        if x['q2_exact']!=y['q2_exact'] or x['D12_allowance_exact']!=y['D12_allowance_exact']:
            raise ValueError('D24K independent q2 source/allowance mismatch')
        src.append(F(x['q2_exact']));allow.append(F(x['D12_allowance_exact']))
    if sum(src,F())!=1 or (allow[1]!=allow[0]+allow[2]):
        raise ValueError('D24K independent invalid joint D12 numerical region')
    minima=[F(1)]*3;maxima=[F()]*3;tv=F();tests=0
    for bits in product((0,1),repeat=len(rows)):
        w=[r[2] if bits[i] else r[1] for i,r in enumerate(rows)]
        z=sum(w,F());assert z>0
        p=[sum((w[i] for i,r in enumerate(rows) if r[0]==k),F())/z for k in range(3)]
        for k in range(3):
            minima[k]=min(minima[k],p[k]);maxima[k]=max(maxima[k],p[k])
        for signs in product((-1,1),repeat=2):
            q=[src[0]+signs[0]*allow[0],src[1]-signs[0]*allow[0]-signs[1]*allow[2],src[2]+signs[1]*allow[2]]
            if not all(0<=x<=1 for x in q):raise ValueError('D24K invalid q2 joint vertex')
            tv=max(tv,*[abs(p[k]-q[k]) for k in range(3)])
            tests+=1
    for k in range(3):
        row=data['terminal_probabilities'][str(k)]
        if (minima[k],maxima[k])!=(F(row['posterior_lower_exact']),F(row['posterior_upper_exact'])):
            raise ValueError('D24K independent posterior extremum mismatch')
    if tv!=F(data['D24K_tv_upper_exact']) or tests!=4096:
        raise ValueError('D24K independent terminal-count TV mismatch')
    return {'schema':'FFBBP_D24K_INDEPENDENT_TEN_HISTORY_CORNER_CERTIFICATE_V1',
            'source_independent_exact_rational_recomposition':True,
            'scoped_terminal_cardinality_only':True,
            'history_vertices':1024,'history_and_joint_D12_vertices':4096,
            'tv_upper_exact':str(tv),'tv_upper_display':float(tv),
            'terminal_posterior_bounds':{str(k):[str(minima[k]),str(maxima[k])] for k in range(3)},
            'claim':'SOFT_ONLY','mandatory_abstention':True}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--certificate',required=True);ap.add_argument('--parent',required=True);ap.add_argument('--out',required=True)
    x=ap.parse_args();out=Path(x.out)
    if out.exists():raise ValueError('D24K verifier output overwrite refused')
    r=check(json.loads(Path(x.certificate).read_text()),json.loads(Path(x.parent).read_text()))
    out.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('PASS',r['tv_upper_display'],hashlib.sha256(out.read_bytes()).hexdigest())
