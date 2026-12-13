"""Independent exact-Fraction history/TV and Beta partition audit (no FFBBP import).

Check all 1024 history corner choices and four joint D12 numerical vertices.
Reconstruct exact polynomial Beta masses for every adaptive leaf.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import reduce
from pathlib import Path
import argparse,hashlib,json
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
'1_births_extinct_1_late':1,'1_births_extinct_no_late':0,'1_births_survive_1_late':2,
'1_births_survive_no_late':1,'2_births_extinct_no_late':0,
'2_births_one_survive_no_late':1,'2_births_two_survive_no_late':2}
TARGET='1_births_survive_1_late'

def partition(stage):
    n=stage['base_grid']
    if type(n) is not int or n not in (2,3,4,5):raise ValueError('Bad grid')
    leaves=set(tuple((Q(k,n),Q(k+1,n)) for k in ix) for ix in product(range(n),repeat=4))
    for i,entry in enumerate(stage['split_history']):
        if entry['step']!=i+1 or type(entry['axis']) is not int or entry['axis'] not in range(4):
            raise ValueError('D24O malformed split index')
        p=tuple((Q(a),Q(b)) for a,b in entry['parent_y'])
        if p not in leaves:raise ValueError('D24O repeat, overlap or missing split parent')
        j=entry['axis'];mid=(p[j][0]+p[j][1])/2
        leaves.remove(p)
        for ab in ((p[j][0],mid),(mid,p[j][1])):
            c=list(p);c[j]=ab;c=tuple(c)
            if c in leaves or ab[0]>=ab[1]:raise ValueError('D24O degenerate split')
            leaves.add(c)
    if len(leaves)!=n**4+len(stage['split_history']) or len(leaves)!=stage['leaf_count']:
        raise ValueError('D24O leaf coverage count bad')
    def C(x,i):return 3*x**4-2*x**6 if i%2==0 else (7*x**5-5*x**7)/2
    def mass(box):return reduce(lambda x,y:x*y,
            (C(b,i)-C(a,i) for i,(a,b) in enumerate(box)),Q(1))
    if any(mass(l)<=0 for l in leaves):raise ValueError('D24O invalid independent cell mass')
    if sum((mass(l) for l in leaves),Q())!=1 or stage.get('exact_initial_parent_newborn_Beta_mass')!='1':
        raise ValueError('D24O independent full mass not normalized')
    packed='\n'.join('|'.join(f'{a}/{b}' for a,b in l)+':'+str(mass(l)) for l in sorted(leaves)).encode()
    if hashlib.sha256(packed).hexdigest()!=stage['partition_sha256']:
        raise ValueError('D24O independent partition digest fails')
    return len(leaves)

def check(parent,stage,child):
    if (child.get('schema')!='FFBBP_D24O_ADAPTIVE_MIXED_SOURCE_BOUND_TERMINAL_CERTIFICATE_V1' or
        parent.get('schema')!='FFBBP_D24N_SOURCE_BOUND_ADAPTIVE_TWO_SURVIVOR_TERMINAL_CERTIFICATE_V1' or
        child.get('claim')!='SOFT_ONLY' or child.get('mandatory_abstention') is not True or
        child.get('historical_original_D9_archive_recovered') is not False or
        child.get('full_joint_posterior_or_real_world_detection_qualified') is not False or
        child.get('other_nine_histories_unchanged') is not True):
        raise ValueError('D24O claim scope broken')
    for k in ('model_sha256','profile_sha256','observations_sha256'):
        if child.get(k)!=parent.get(k) or stage.get(k)!=parent.get(k):raise ValueError('D24O frozen source mismatch')
    count=partition(stage)
    if child['stage_partition_sha256']!=stage['partition_sha256'] or set(child['all_histories'])!=set(COUNT):
        raise ValueError('D24O partition/ten-history identity mismatch')
    h=[]
    for key in sorted(COUNT):
        a=Q(child['all_histories'][key]['lower_exact']);b=Q(child['all_histories'][key]['upper_exact'])
        p=Q(parent['all_histories'][key]['lower_exact']);q=Q(parent['all_histories'][key]['upper_exact'])
        if not 0<p<=a<=b<=q or child['all_histories'][key]['count']!=COUNT[key]:
            raise ValueError('D24O nonnested source-history mass')
        if key!=TARGET and (a,b)!=(p,q):raise ValueError('D24O inherited history mutated')
        h.append((COUNT[key],a,b))
    q=[Q(child['terminal_probabilities'][str(k)]['q2_exact']) for k in range(3)]
    d=[Q(child['terminal_probabilities'][str(k)]['D12_allowance_exact']) for k in range(3)]
    for k in range(3):
        p=parent['terminal_probabilities'][str(k)]
        if (str(q[k]),str(d[k]))!=(str(Q(p['q2_exact'])),str(Q(p['D12_allowance_exact']))):
            raise ValueError('D24O q2/D12 changed')
    if sum(q,Q())!=1 or d[1]!=d[0]+d[2]:raise ValueError('D24O source finite-q2 simplex broken')
    low=[Q(1)]*3;up=[Q()]*3;tv=Q();evaluations=0
    for bits in product((0,1),repeat=10):
        vals=[b if bit else a for (_,a,b),bit in zip(h,bits)];z=sum(vals,Q())
        if z<=0:raise ValueError('Nonpositive evidence')
        p=[sum((v for v,(k,_,_) in zip(vals,h) if k==j),Q())/z for j in range(3)]
        for j in range(3):low[j]=min(low[j],p[j]);up[j]=max(up[j],p[j])
        for s0,s2 in product((-1,1),repeat=2):
            actual=[q[0]+s0*d[0],q[1]-s0*d[0]-s2*d[2],q[2]+s2*d[2]]
            if not all(0<=v<=1 for v in actual):raise ValueError('D24O bad q2 vertex')
            tv=max(tv,*(abs(p[j]-actual[j]) for j in range(3)))
            evaluations+=1
    if evaluations!=4096 or tv!=Q(child['D24O_tv_upper_exact']):
        raise ValueError('D24O 4096 corner TV mismatch')
    for k in range(3):
        v=child['terminal_probabilities'][str(k)]
        if (low[k],up[k])!=(Q(v['posterior_lower_exact']),Q(v['posterior_upper_exact'])):
            raise ValueError('D24O posterior bounds disagree independently')
    return {'schema':'FFBBP_D24O_INDEPENDENT_PARTITION_AND_POSTERIOR_V1',
        'source_cell_count':count,'history_corners':1024,'D12_vertices':4,
        'total_history_numerical_checks':evaluations,'TV_upper_exact':str(tv),
        'TV_upper_display':float(tv),'TV_le_0_10':tv<=Q(1,10),
        'claim':'SOFT_ONLY','mandatory_abstention':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--stage',required=True)
    p.add_argument('--certificate',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('D24O independent output overwrite refused')
    result=check(*[json.loads(Path(p).read_text()) for p in (a.parent,a.stage,a.certificate)])
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24O independent TV',result['TV_upper_display'])
