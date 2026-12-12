"""Independent source-conditional D24BK Beta grid interval reviewer.

Uses positive incomplete-Beta recursion (not producer's alternating
antiderivative), finer integer sqrt brackets, and reversed axis enumeration.
This verifies a Beta-only integrated subkernel, not a full original likelihood.
"""
from __future__ import annotations
from fractions import Fraction as R
from math import isqrt, factorial
from bisect import bisect_left
from itertools import product
from pathlib import Path
from hashlib import sha256
import json
from ffbbp.d24bj_survivor_origin_audit import source_inputs,CASES
from ffbbp.b017_build3_source_bounds import CASE_SHAS

class Reject(ValueError):pass
B=160
SOURCE_SHAPES=((R(2),R(2),9),(R(5,2),R(2),8))

def sqrt_bracket(q:R):
    q=R(q)
    if not 0<=q<=1:raise Reject('outside square-root support')
    t=1<<B;m=q.numerator*t*t//q.denominator
    z=isqrt(m)
    return R(z,t), R(z+(z*z*q.denominator!=q.numerator*t*t),t)

def beta_half_anchor(axis,u):
    aa,bb,k=SOURCE_SHAPES[axis];u=R(u)
    if axis==0 and u==R(1,2):return R(1,2),R(1,2)
    if k*u!=int(k*u):raise Reject('non-anchor')
    a=aa+k*u;b=bb+k*(1-u)
    if a.denominator not in (1,2) or b.denominator!=1:raise Reject('non-elementary source beta')
    # I_{1/2}(a,b) = (1/2)^a * [1 + sum_{j=1}^{b-1}
    #         (1/2)^j * (a)_j / j! ]
    # Recurrence follows I_x(a,b+1)-I_x(a,b)=x^a(1-x)^b/[b B(a,b)] (>0).
    s=R(1);p=R(1)
    for j in range(1,int(b)):
        p*=R(1,2)*(a+j-1)/j
        s+=p
    exponent=a-R(1,2) if a.denominator==2 else a
    v=s*R(1,2)**exponent
    if a.denominator==1:return v,v
    lo,hi=sqrt_bracket(R(1,2))
    return v*lo,v*hi

def endpoints(axis):
    k=SOURCE_SHAPES[axis][2]
    a=sorted({R(i,k) for i in range(k+1)}|{R(1,2)})
    out=[(x,*beta_half_anchor(axis,x)) for x in a]
    for prev,nxt in zip(out,out[1:]):
        if not 0<nxt[1]<=nxt[2]<prev[1]<=prev[2]<1:raise Reject('MLR order broken')
    return out

def cdf_band(axis,x):
    x=R(x);pts=endpoints(axis)
    left=pts[0];right=pts[-1]
    for z in pts:
        if z[0]<=x:left=z
        if z[0]>=x:right=z;break
    return right[1],left[2]

def prior_cdf(axis,x):
    x=R(x)
    if axis==0:return (x*x*(3-2*x),)*2
    if x==0:return R(0),R(0)
    if x==1:return R(1),R(1)
    # Re-integrate Beta(5/2,2) density: 35/4 * (x^(3/2)-x^(5/2)).
    lo,hi=sqrt_bracket(x)
    coeff=R(35,4)*(R(2,5)*x*x-R(2,7)*x*x*x)
    return coeff*lo,coeff*hi

def cell(axis,n,i,kid):
    if n not in (4,8,16) or axis not in (0,1) or i not in range(n) or kid not in (0,1):
        raise Reject('unadmitted cell')
    left,right=R(i,n),R(i+1,n)
    cl,ch=prior_cdf(axis,left);dl,dh=prior_cdf(axis,right)
    birth_lo=max(R(0),dl-ch);birth_hi=dh-cl
    lo_r,_=cdf_band(axis,right);_,hi_l=cdf_band(axis,left)
    conditional=(lo_r,hi_l) if kid==0 else (1-hi_l,1-lo_r)
    if not 0<=conditional[0]<=conditional[1]<=1:raise Reject('bad stochastic bracket')
    return (birth_lo,birth_hi),(conditional[0],conditional[1]),(birth_lo*conditional[0],birth_hi*conditional[1])

def verify(root:Path,path:Path,case:str):
    if case not in CASES:raise Reject('unregistered original case')
    model,pr,eps=source_inputs(root,case) # pins all inherited source/case bytes
    original=tuple((R(str(a)),R(str(b)),int(k)) for (a,b),k in zip(model.group.beta_initial,model.group.persistence))
    if original!=SOURCE_SHAPES:raise Reject('source parameter mutation')
    obj=json.loads(Path(path).read_text())
    if obj.get('case')!=case or obj.get('schema')!='FFBBP_D24BK_INTEGRATED_SURVIVOR_BETA_PARENT_GRID_V1' or obj.get('claim')!='PRIVATE_SOFT_ONLY_EXACT_REAL_BETA_SUBKERNEL_ONLY' or obj.get('classification')!='PRIVATE':
        raise Reject('scope/source claim rejected')
    if obj.get('source_protocol_case_sha256')!=CASE_SHAS[case]:raise Reject('incorrect case identity')
    if obj.get('birth_initial')!=[['2','2'],['5/2','2']] or obj.get('survivor_persistence')!=['9','8'] or obj.get('parent_grid_subdivisions')!=[4,8,16]:
        raise Reject('source mathematical law or grid changed')
    expected_true={'cdf_stochastic_monotone_likelihood_ratio_proved','integrated_Beta_only_subkernel_mass_proved'}
    expected_false={'inherited_source_exact_real_float_instruction_DAG_proved','integrated_complete_original_history_with_Janossy','count_TV_bound_improved',
    'true_continuous_vs_atomic_W_TV_small_proved','one_percent_accuracy_proved','real_external_source_rights_or_actor_authority'}
    if any(obj.get(x) is not True for x in expected_true) or any(obj.get(x) is not False for x in expected_false) or obj.get('original_B001_B068_new_full_acceptances')!=0:raise Reject('scientific authority forged')
    if obj.get('C06_Wfree_count_TV_upper')!='0.1502614491538477' or obj.get('C08_Wfree_count_TV_upper')!='0.3297337790271541':raise Reject('unqualified posterior error change')
    count=0;largest_width=R(0);summary={}
    for n in (4,8,16):
        derived={};vals={}
        for axis in (1,0): # opposite source/producer axis order
            total_lo=total_hi=R(0)
            for i in reversed(range(n)):
                for child in (1,0):
                    key=f'axis{axis}_parent_{n}'
                    row=obj['integrated_Beta_axis_tables'][key][2*i+child]
                    if row['child']!=child or row['parent']!=[str(R(i,n)),str(R(i+1,n))]:
                        raise Reject('parent source cell or child label altered')
                    m,c,j=cell(axis,n,i,child)
                    for attr,expected in [('birth_mass',m),('conditional',c),('integrated_joint',j)]:
                        lo,hi=map(R,row[attr]);elo,ehi=expected
                        if not lo<=elo<=ehi<=hi:raise Reject(f'uncertified {attr} enclosure axis{axis}, {n},{i},{child}')
                        if not 0<=lo<=hi:raise Reject('negative mass interval')
                    total_lo+=j[0];total_hi+=j[1]
                    derived[axis,i,child]=j
                    vals[axis,i,child]=tuple(map(R,row['integrated_joint']))
                    width=vals[axis,i,child][1]-vals[axis,i,child][0]
                    largest_width=max(largest_width,width)
                    count+=1
            if not total_lo<=1<=total_hi:raise Reject('original source normalization broken')
            t=obj['axis_total_mass_enclosures'][f'axis{axis}_parent_{n}']
            if not R(t['lo'])<=total_lo<=total_hi<=R(t['hi']):raise Reject('producer marginal normalization bounds violated')
        # Independently enumerate all complete grid events from bound factors
        joint_n=0;sum_lower=sum_upper=R(0)
        for i in reversed(range(n)):
            for j in reversed(range(n)):
                for x in (1,0):
                    for y in (1,0):
                        l0,h0=derived[0,i,x];l1,h1=derived[1,j,y]
                        p0,p1=vals[0,i,x];q0,q1=vals[1,j,y]
                        if not p0*q0<=l0*l1<=h0*h1<=p1*q1:raise Reject('two-axis joint grid enclosure failed')
                        joint_n+=1;sum_lower+=l0*l1;sum_upper+=h0*h1
        if joint_n!=4*n*n or not sum_lower<=1<=sum_upper:raise Reject('independent joint mass normalization refused')
        summary[str(n)]={'independent_two_axis_events':joint_n,
                         'independent_total_lower':str(sum_lower),'independent_total_upper':str(sum_upper),
                         'reviewer_intervals_inside_producer':True}
    return {'schema':'FFBBP_D24BK_INDEPENDENT_MLR_GRID_REVIEW_V1','case':case,
            'claim':'PRIVATE_SOFT_ONLY_EXACT_REAL_BETA_SUBKERNEL_ONLY',
            'single_axis_intervals_checked':count,
            'joint_two_axis_events_checked':sum(d['independent_two_axis_events'] for d in summary.values()),
            'normalized_Beta_kernel_proved_under_original_source_law':True,
            'full_observed_history_mass_certified':False,'full_source_float_rounding_certified':False,
            'source_case_digest':CASE_SHAS[case],'by_grid':summary}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--certs',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();dest=Path(a.output);dest.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        q=verify(Path(a.source),Path(a.certs)/(case+'.D24BK_CERT.json'),case)
        (dest/(case+'.INDEPENDENT_REVIEW.json')).write_text(json.dumps(q,sort_keys=True,indent=2)+'\n')
        print(case,q['single_axis_intervals_checked'],q['joint_two_axis_events_checked'])
