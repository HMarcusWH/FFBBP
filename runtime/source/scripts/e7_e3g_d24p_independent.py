"""Independent standard-library D24P audit: source-neutral beta geometry + 4096 rational corners.

Does not import FFBBP runtime, the reference posterior composer, or source likelihood code.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import reduce
from pathlib import Path
import argparse,hashlib,json

COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
       '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
       '1_births_survive_1_late':2,'1_births_survive_no_late':1,
       '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
       '2_births_two_survive_no_late':2}
TARGET='1_births_survive_1_late'

def audit_partition(stage,prior):
    grid=stage['base_grid']
    if type(grid) is not int or grid!=3:raise ValueError('D24P unsupported grid')
    boxes=set(tuple((Q(i,grid),Q(i+1,grid)) for i in indices) for indices in product(range(grid),repeat=4))
    if len(stage['split_history'])!=192:raise ValueError('D24P missing adaptive refinements')
    for idx,record in enumerate(stage['split_history']):
        if record.get('step')!=idx+1 or type(record.get('axis')) is not int or record['axis'] not in range(4):
            raise ValueError('D24P bad split axis/step')
        axis=record['axis'];box=tuple((Q(a),Q(b)) for a,b in record['parent_y'])
        if box not in boxes:raise ValueError('D24P repeated/overlapping/missing parent')
        midpoint=sum(box[axis],Q())/2
        parts=[]
        for bounds in ((box[axis][0],midpoint),(midpoint,box[axis][1])):
            b=list(box);b[axis]=bounds;parts.append(tuple(b))
        if (parts[0]==parts[1] or parts[0] in boxes or parts[1] in boxes or
             any(not Q()<v[1]-v[0] for t in parts for v in t)):
            raise ValueError('D24P invalid child geometry')
        boxes.remove(box);boxes.update(parts)
    if len(boxes)!=273 or stage.get('leaf_count')!=273 or stage.get('total_evaluations')!=465:
        raise ValueError('D24P unsupported leaf count')
    def C(x,i):return 3*x**4-2*x**6 if i%2==0 else (7*x**5-5*x**7)/2
    def bmass(b):return reduce(lambda x,y:x*y,(C(v,i)-C(u,i) for i,(u,v) in enumerate(b)),Q(1))
    if any(bmass(b)<=0 for b in boxes) or sum((bmass(b) for b in boxes),Q())!=1:
        raise ValueError('D24P independent exact Beta partition coverage failed')
    if stage.get('exact_initial_parent_newborn_Beta_mass')!='1':
        raise ValueError('D24P forged source Beta mass')
    hash_input='\n'.join('|'.join(f'{a}/{b}' for a,b in l)+':'+str(bmass(l)) for l in sorted(boxes)).encode()
    psha=hashlib.sha256(hash_input).hexdigest()
    if psha!=stage['partition_sha256']:raise ValueError('D24P source partition digest mismatch')
    if stage['split_history'][:128]!=prior['split_history']:
        raise ValueError('D24P inherited partition is not a prefix')
    return {'leaves':len(boxes),'exact_mass':str(sum((bmass(b) for b in boxes),Q())),'partition_sha256':psha}

def audit(parent,stage,c,prior):
    if (parent.get('claim')!='SOFT_ONLY' or c.get('claim')!='SOFT_ONLY' or
      c.get('mandatory_abstention') is not True or c.get('full_joint_posterior_or_real_world_detection_qualified') is not False or
      c.get('historical_original_D9_archive_recovered') is not False or c.get('decision')!='ABSTAIN_FULL_JOINT_AND_OPERATIONAL'):
        raise ValueError('D24P attempted claim promotion')
    if c.get('schema')!='FFBBP_D24P_FROZEN_MIXED_BETA_ADAPTIVE_TERMINAL_CERTIFICATE_V1':
        raise ValueError('D24P wrong certificate schema')
    for k in ('model_sha256','profile_sha256','observations_sha256'):
        if parent[k]!=stage[k] or parent[k]!=c[k]:raise ValueError('D24P scientific input drift')
    part=audit_partition(stage,prior)
    if part['partition_sha256']!=c['stage_partition_sha256'] or set(c.get('all_histories',{}))!=set(COUNT):
        raise ValueError('D24P partition/history content mismatch')
    tuples=[]
    for h in sorted(COUNT):
        source=parent['all_histories'][h];revised=c['all_histories'][h]
        a,b=Q(revised['lower_exact']),Q(revised['upper_exact'])
        lo,hi=Q(source['lower_exact']),Q(source['upper_exact'])
        if not 0<lo<=a<=b<=hi or revised['count']!=COUNT[h]:
            raise ValueError('D24P source history escaped parent bound')
        if h!=TARGET and (a,b)!=(lo,hi):raise ValueError('D24P non-target history changed')
        tuples.append((COUNT[h],a,b))
    qs=[Q(c['terminal_probabilities'][str(i)]['q2_exact']) for i in range(3)]
    ds=[Q(c['terminal_probabilities'][str(i)]['D12_allowance_exact']) for i in range(3)]
    if sum(qs,Q())!=1 or ds[1]!=ds[0]+ds[2]:raise ValueError('D24P q2 numerics not jointly normalized')
    for k in range(3):
        old=parent['terminal_probabilities'][str(k)]
        if qs[k]!=Q(old['q2_exact']) or ds[k]!=Q(old['D12_allowance_exact']):
            raise ValueError('D24P inherited D12 q2/numeric allowance changed')
    lower=[Q(1)]*3;upper=[Q()]*3;max_tv=Q();checks=0
    for bits in product((False,True),repeat=10):
        w=[iv[2] if on else iv[1] for iv,on in zip(tuples,bits)]
        z=sum(w,Q())
        if z<=0:raise ValueError('D24P zero evidence denominator')
        pp=[sum((val for val,(group,_,_) in zip(w,tuples) if group==k),Q())/z for k in range(3)]
        for k in range(3):
            lower[k]=min(lower[k],pp[k]);upper[k]=max(upper[k],pp[k])
        for s0,s2 in product((-1,1),repeat=2):
            perturbed_q=(qs[0]+s0*ds[0],qs[1]-s0*ds[0]-s2*ds[2],qs[2]+s2*ds[2])
            if sum(perturbed_q,Q())!=1 or any(not 0<=r<=1 for r in perturbed_q):
                raise ValueError('D24P invalid source q2 numerical simplex')
            max_tv=max(max_tv,*(abs(pp[k]-perturbed_q[k]) for k in range(3)))
            checks+=1
    if checks!=4096 or max_tv!=Q(c['D24P_tv_upper_exact']):
        raise ValueError('D24P exact-rational independent 4096-corner disagreement')
    for k in range(3):
        row=c['terminal_probabilities'][str(k)]
        if (lower[k],upper[k])!=(Q(row['posterior_lower_exact']),Q(row['posterior_upper_exact'])):
            raise ValueError('D24P independent posterior coordinate disagreement')
    return {'schema':'FFBBP_D24P_INDEPENDENT_EXACT_RATIONAL_AUDIT_V1',
       'claim':'SOFT_ONLY','mandatory_abstention':True,
       'source_partition_leaves':part['leaves'],'initial_Beta_total_mass':part['exact_mass'],
       'source_partition_sha256':part['partition_sha256'],
       'history_corners':1024,'D12_joint_vertices':4,'total_exact_history_vertex_checks':checks,
       'TV_upper_exact':str(max_tv),'TV_upper_display':float(max_tv),
       'TV_le_0_10':max_tv<=Q(1,10)}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for option in ('parent','stage','certificate','old-stage','out'):
        p.add_argument('--'+option,required=True)
    a=p.parse_args();dest=Path(a.out)
    if dest.exists():raise ValueError('D24P no-overwrite audit')
    vals=[json.loads(Path(getattr(a,x.replace('-','_'))).read_text()) for x in ('parent','stage','certificate','old-stage')]
    report=audit(*vals)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24P independent TV:',report['TV_upper_display'],'goal:',report['TV_le_0_10'])
