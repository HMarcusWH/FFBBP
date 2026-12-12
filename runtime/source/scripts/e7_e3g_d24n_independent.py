"""D24N independent Fraction recomposition AND independent dyadic partition check.

No solver/integrator imports. Enumerates all 1024 history endpoint corners and
four joint D12-allowance sign vertices (=4096 exact Fraction checks).
"""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
'1_births_extinct_1_late':1,'1_births_extinct_no_late':0,'1_births_survive_1_late':2,
'1_births_survive_no_late':1,'2_births_extinct_no_late':0,
'2_births_one_survive_no_late':1,'2_births_two_survive_no_late':2}
TARGET='2_births_two_survive_no_late'

def reconstruct_partition(stage):
    grid=stage['base_grid'];split=stage['split_history']
    assert type(grid) is int and grid in (2,3,4)
    leaves=set(tuple((Q(i,grid),Q(i+1,grid)) for i in idx) for idx in product(range(grid),repeat=4))
    for i,row in enumerate(split):
        if row['step']!=i+1 or type(row['axis']) is not int or row['axis'] not in range(4):
            raise ValueError('D24N invalid dyadic split row')
        p=tuple((Q(x),Q(y)) for x,y in row['parent_y'])
        if p not in leaves:raise ValueError('D24N overlapping/repeated or missing split parent')
        leaves.remove(p);axis=row['axis'];mid=sum(p[axis])/2
        for bounds in ((p[axis][0],mid),(mid,p[axis][1])):
            child=list(p);child[axis]=bounds;new=tuple(child)
            if new in leaves or bounds[0]>=bounds[1]:raise ValueError('D24N degenerate/overlapping split')
            leaves.add(new)
    if len(leaves)!=grid**4+len(split):raise ValueError('D24N adaptive cell count mismatch')
    if len(leaves)!=stage['leaves']:raise ValueError('D24N partition count changed')
    # Independently reconstruct the pinned source initial Beta CDFs in y=sqrt(W):
    # Beta(2,2): 3*y**4-2*y**6;
    # Beta(5/2,2): (7*y**5-5*y**7)/2.
    # This proof does not import the solver's _shapes or _cell_weight_mass.
    def cdf(y,i):
        return 3*y**4-2*y**6 if i%2==0 else (7*y**5-5*y**7)/2
    total=Q()
    for leaf in leaves:
        mass=Q(1)
        for i,(a,b) in enumerate(leaf):
            m=cdf(b,i)-cdf(a,i)
            if not m>0:raise ValueError('D24N independent source Beta mass not positive')
            mass*=m
        total+=mass
    if total!=1 or stage.get('exact_parent_Beta_mass')!='1':
        raise ValueError('D24N independent initial Beta mass not conserved')
    packed='\n'.join('|'.join(f'{a}/{b}' for a,b in leaf)+':'+str(
        __import__('functools').reduce(lambda x,y:x*y,
              [cdf(b,i)-cdf(a,i) for i,(a,b) in enumerate(leaf)],Q(1)))
        for leaf in sorted(leaves)).encode()
    if hashlib.sha256(packed).hexdigest()!=stage.get('partition_sha256'):
        raise ValueError('D24N independently reconstructed partition digest mismatch')
    # Disjoint full coverage is proven inductively: initial grid partitions [0,1]^4;
    # replacing one cell by the two half-cells retains partition union and non-overlap.
    return len(leaves)

def check(candidate,old,stage):
    if (candidate.get('schema')!='FFBBP_D24N_SOURCE_BOUND_ADAPTIVE_TWO_SURVIVOR_TERMINAL_CERTIFICATE_V1' or
        old.get('schema')!='FFBBP_D24M_MIXED_SURVIVOR_NEWBORN_TERMINAL_CERTIFICATE_V1' or
        candidate.get('claim')!='SOFT_ONLY' or candidate.get('mandatory_abstention') is not True or
        candidate.get('historical_original_D9_archive_recovered') is not False or
        candidate.get('full_joint_posterior_or_real_world_detection_qualified') is not False or
        candidate.get('other_nine_histories_unchanged') is not True):
        raise ValueError('D24N failed scientific boundary')
    for k in ('model_sha256','profile_sha256','observations_sha256'):
        if not stage.get(k)==candidate.get(k)==old.get(k):raise ValueError('D24N source hash mismatch')
    reconstruct_partition(stage)
    if stage['partition_sha256']!=candidate['stage_partition_sha256'] or stage['exact_parent_Beta_mass']!='1':
        raise ValueError('D24N source partition identity/mass invalid')
    if set(candidate.get('all_histories',{}))!=set(COUNT) or set(old.get('all_histories',{}))!=set(COUNT):
        raise ValueError('D24N ten-history incompleteness')
    hist=[]
    for name in sorted(COUNT):
        v=candidate['all_histories'][name];r=old['all_histories'][name]
        a,b=Q(v['lower_exact']),Q(v['upper_exact']);p,q=Q(r['lower_exact']),Q(r['upper_exact'])
        if not 0<p<=a<=b<=q or v['count']!=COUNT[name]:raise ValueError('D24N history anomaly')
        if name!=TARGET and (a,b)!=(p,q):raise ValueError('D24N changed inherited history')
        hist.append((COUNT[name],a,b))
    if candidate['source_history_lower_exact']!=str(dict(zip(sorted(COUNT),[(a,b) for _,a,b in hist]))[TARGET][0]):
        raise ValueError('D24N key target lower inconsistent')
    qs=[];ds=[]
    for k in range(3):
        v=candidate['terminal_probabilities'][str(k)];p=old['terminal_probabilities'][str(k)]
        if (v['q2_exact'],v['D12_allowance_exact'])!=(p['q2_exact'],p['D12_allowance_exact']):
            raise ValueError('D24N q2 numerical allowance modified')
        qs.append(Q(v['q2_exact']));ds.append(Q(v['D12_allowance_exact']))
    if sum(qs,Q())!=1 or ds[1]!=ds[0]+ds[2]:raise ValueError('D24N q2 simplex/origin mismatch')
    lows=[Q(1)]*3;ups=[Q(0)]*3;tv=Q();corners=0
    for flags in product((0,1),repeat=10):
        xs=[hi if bit else lo for (_,lo,hi),bit in zip(hist,flags)]
        z=sum(xs,Q());assert z>0
        p=[sum((v for (k,_,_),v in zip(hist,xs) if k==j),Q())/z for j in range(3)]
        for j in range(3):lows[j]=min(lows[j],p[j]);ups[j]=max(ups[j],p[j])
        for s0,s2 in product((-1,1),repeat=2):
            q2=(qs[0]+s0*ds[0],qs[1]-s0*ds[0]-s2*ds[2],qs[2]+s2*ds[2])
            if not all(0<=v<=1 for v in q2):raise ValueError('D24N nonprobability q2 corner')
            tv=max(tv,*(abs(p[j]-q2[j]) for j in range(3)))
            corners+=1
    if corners!=4096 or tv!=Q(candidate['D24N_tv_upper_exact']) or not tv<Q(old['D24M_tv_upper_exact']):
        raise ValueError('D24N exact independent 4096-corner mismatch')
    for k in range(3):
        x=candidate['terminal_probabilities'][str(k)]
        if (lows[k],ups[k])!=(Q(x['posterior_lower_exact']),Q(x['posterior_upper_exact'])):
            raise ValueError('D24N posterior-ratio corners not exact')
    return {'schema':'FFBBP_D24N_INDEPENDENT_FRACTION_AND_GEOMETRIC_PARTITION_V1',
      'partition_leaf_count':stage['leaves'],'history_corners':1024,
      'history_and_q2_vertices':4096,'TV_upper_exact':str(tv),'TV_upper_display':float(tv),
      'claim':'SOFT_ONLY','mandatory_abstention':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--case',required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('D24N independent output overwrite denied')
    r=check(json.loads(Path(a.certificate).read_text()),json.loads(Path(a.parent).read_text()),json.loads(Path(a.case).read_text()))
    out.write_text(json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print('D24N INDEPENDENT TV',r['TV_upper_display'])
