"""Independently recompute D24J ten-history posterior and four q2 numeric corners.
No import from D24J composer, no FFBBP inference runtime used.
"""
from __future__ import annotations
import json,itertools,argparse,hashlib
from fractions import Fraction as Q
from pathlib import Path

EXPECTED={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
          '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
          '1_births_survive_1_late':2,'1_births_survive_no_late':1,
          '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
          '2_births_two_survive_no_late':2}

def independently_check(data,parent):
    if data['schema']!='FFBBP_D24J_SOURCE_BOUND_DEPENDENCY_AWARE_TERMINAL_CARDINALITY_V1' or not data['mandatory_abstention']:
        raise ValueError('D24J scope refusal')
    if data['model_sha256']!=parent['model_sha256'] or data['profile_sha256']!=parent['profile_sha256'] or data['observations_sha256']!=parent['observations_sha256']:
        raise ValueError('D24J parent identity mismatch')
    hist=data['ten_histories'];base=parent['all_histories']
    if set(hist)!=set(base) or set(hist)!=set(EXPECTED):raise ValueError('D24J history support mismatch')
    ordered=sorted(hist)
    lows=[];ups=[];ks=[]
    for name in ordered:
        row=hist[name];l=Q(row['lower_exact']);u=Q(row['upper_exact'])
        if not Q(base[name]['lower_exact'])<=l<=u<=Q(base[name]['upper_exact']):
            raise ValueError('D24J parent enclosure violation')
        if row['count']!=EXPECTED[name]:raise ValueError('D24J cardinality label violation')
        lows.append(l);ups.append(u);ks.append(EXPECTED[name])
    q=[Q(data['terminal_probabilities'][str(i)]['q2_exact']) for i in range(3)]
    e=[Q(data['terminal_probabilities'][str(i)]['D12_allowance_exact']) for i in range(3)]
    if sum(q,Q())!=1 or e[1]!=e[0]*2 or e[2]!=e[0]:raise ValueError('D24J q2 allowance violation')
    minima=[Q(1)]*3;maxima=[Q(0)]*3;tv=Q(0);tested=0
    for i in itertools.product((0,1),repeat=10):
        vals=[ups[j] if i[j] else lows[j] for j in range(10)]
        z=sum(vals,Q());assert z>0
        p=[sum((vals[j] for j in range(10) if ks[j]==k),Q())/z for k in range(3)]
        for k in range(3):
            minima[k]=min(minima[k],p[k]);maxima[k]=max(maxima[k],p[k])
        for s0,s2 in itertools.product((-1,1),repeat=2):
            qq=(q[0]+s0*e[0],q[1]-s0*e[0]-s2*e[2],q[2]+s2*e[2])
            if min(qq)<0:raise ValueError('D24J numeric vertex invalid')
            tv=max(tv,max((abs(p[k]-qq[k]) for k in range(3))))
            tested+=1
    for k in range(3):
        row=data['terminal_probabilities'][str(k)]
        if Q(row['posterior_lower_exact'])!=minima[k] or Q(row['posterior_upper_exact'])!=maxima[k]:
            raise ValueError('D24J independent posterior differs')
    if tv!=Q(data['D24J_tv_upper_exact']) or tested!=4096:
        raise ValueError('D24J independent TV differs')
    return {'schema':'FFBBP_D24J_INDEPENDENT_FULL_CORNER_AUDIT_V1',
        'frozen_histories':10,'history_corners':1024,'q2_joint_corners':4096,
        'tv_upper_exact':str(tv),'tv_upper_display':float(tv),
        'posterior_bounds':{str(i):[str(minima[i]),str(maxima[i])] for i in range(3)},
        'exact_fraction_independent_of_primary_composer':True,
        'not_second_integral_proof':True,'claim':'SOFT_ONLY','mandatory_abstention':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--certificate',required=True);p.add_argument('--parent',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=Path(a.out)
    if out.exists():raise ValueError('D24J verifier overwrite refusal')
    res=independently_check(json.loads(Path(a.certificate).read_text()),json.loads(Path(a.parent).read_text()))
    out.write_text(json.dumps(res,sort_keys=True,indent=2)+'\n')
    print('PASS',res['tv_upper_display'],hashlib.sha256(out.read_bytes()).hexdigest())
