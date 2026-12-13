"""D24BK exact-rational parent-grid Beta-Markov *kernel* enclosures.

Audits integrated W0-cell -> W1-half mass under each original source Beta
coordinate. Does NOT integrate spatial/group/Janossy factors into a whole
physical-history mass; no C06/C08 count TV change. PRIVATE / SOFT_ONLY.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from math import factorial, comb, isqrt
from pathlib import Path
from hashlib import sha256
from .d24bj_survivor_origin_audit import source_inputs,CASES,Refusal

SCHEMA='FFBBP_D24BK_INTEGRATED_SURVIVOR_BETA_PARENT_GRID_V1'
CLAIM='PRIVATE_SOFT_ONLY_EXACT_REAL_BETA_SUBKERNEL_ONLY'
SHAPES=((Q(2),Q(2),9),(Q(5,2),Q(2),8))
GRIDS=(4,8,16)
BITS=96

def validate_source(root:Path,case:str):
    model,pr,epochs=source_inputs(root,case)
    frozen=tuple((Q(str(a)),Q(str(b)),int(k)) for (a,b),k in zip(model.group.beta_initial,model.group.persistence))
    if frozen!=SHAPES:raise Refusal('source Beta shapes or persistence changed')
    if len(epochs)!=2 or case not in CASES:raise Refusal('invalid frozen source')
    return True

def root_sqrt(q:Q,bits:int)->tuple[Q,Q]:
    q=Q(q)
    if bits not in (96,128,160,192) or not 0<=q<=1:raise Refusal('unsupported sqrt interval')
    s=1<<bits
    v=q.numerator*s*s//q.denominator
    a=isqrt(v)
    return Q(a,s),Q(a+(a*a*q.denominator != q.numerator*s*s),s)

@lru_cache(None)
def anchor_cdf(axis:int, w:Q, bits:int=BITS)->tuple[Q,Q]:
    if axis not in (0,1) or bits not in (96,128,160,192):raise Refusal('unsupported Beta source axis/precision')
    w=Q(w);alpha,beta,kappa=SHAPES[axis]
    if not 0<=w<=1:raise Refusal('invalid parent endpoint')
    if axis==0 and w==Q(1,2):return Q(1,2),Q(1,2) # source exact Beta(13/2,13/2)
    if w*kappa!=int(w*kappa):raise Refusal('non-anchor needs stochastic-order bracket')
    a=alpha+kappa*w;b=beta+kappa*(1-w)
    if b.denominator!=1 or a.denominator not in (1,2):raise Refusal('non-polynomial Beta endpoint')
    bb=int(b)
    norm=Q(1)
    for j in range(bb):norm*=a+j
    norm/=factorial(bb-1)
    v=norm*sum(((-1)**j*comb(bb-1,j)*Q(1,2)**(a+j- Q(1,2) if a.denominator==2 else a+j)/(a+j)
                 for j in range(bb)),Q(0))
    if v<=0:raise Refusal('invalid exact Beta polynomial coefficient')
    if a.denominator==1:return v,v
    lo,hi=root_sqrt(Q(1,2),bits)
    return v*lo,v*hi

@lru_cache(None)
def ordered_anchors(axis:int,bits:int=BITS):
    if axis not in (0,1):raise Refusal('unfrozen Beta axis')
    kapp=SHAPES[axis][2]
    anchors=sorted({Q(i,kapp) for i in range(kapp+1)}|{Q(1,2)})
    out=tuple((w,*anchor_cdf(axis,w,bits)) for w in anchors)
    for (_,al,ah),(_,bl,bh) in zip(out,out[1:]):
        if not 0<bl<=bh<al<=ah<1:raise Refusal('stochastic-order endpoint audit failed')
    return out

@lru_cache(None)
def child_cdf_bracket(axis:int,parent:Q,bits:int=BITS):
    w=Q(parent);anchors=ordered_anchors(axis,bits)
    if not 0<=w<=1:raise Refusal('parent outside source support')
    left=max((x for x in anchors if x[0]<=w),key=lambda x:x[0])
    right=min((x for x in anchors if x[0]>=w),key=lambda x:x[0])
    # monotone likelihood ratio: F_w(1/2) decreases as parent w increases.
    return right[1],left[2]

@lru_cache(None)
def birth_cdf(axis:int,x:Q,bits:int=BITS):
    x=Q(x)
    if axis not in (0,1) or not 0<=x<=1:raise Refusal('source birth CDF domain')
    if axis==0:return (3*x*x-2*x*x*x,)*2
    # Beta(5/2,2): I_x = (7-5*x)x^(5/2)/2
    c=(7-5*x)*x*x/2
    lo,hi=root_sqrt(x,bits)
    return c*lo,c*hi

@lru_cache(None)
def axis_cell(axis:int,grid:int,index:int,child:int,bits:int=BITS):
    if axis not in (0,1) or grid not in GRIDS or index not in range(grid) or child not in (0,1):
        raise Refusal('unsupported source parent/child cell')
    l,r=Q(index,grid),Q(index+1,grid)
    l0,l1=birth_cdf(axis,l,bits);r0,r1=birth_cdf(axis,r,bits)
    bm=(max(Q(0),r0-l1),r1-l0)
    if bm[0]<=0 or bm[1]<bm[0]:raise Refusal('no positive birth-cell mass enclosure')
    right_lo,_=child_cdf_bracket(axis,r,bits)
    _,left_hi=child_cdf_bracket(axis,l,bits)
    if not 0<=right_lo<=left_hi<=1:raise Refusal('bad child parent-cell envelope')
    cond=(right_lo,left_hi) if child==0 else (1-left_hi,1-right_lo)
    return {'parent':[str(l),str(r)],'birth_mass':[str(x) for x in bm],
            'child':child,'conditional':[str(x) for x in cond],
            'integrated_joint':[str(bm[0]*cond[0]),str(bm[1]*cond[1])]}

def matrix_digest(cells0,cells1,grid:int):
    """Digest of all 4*grid² joint two-axis parent/child grid intervals."""
    import json
    h=sha256();lo=Q(0);hi=Q(0);ct=0
    for i,j,x,y in product(range(grid),range(grid),(0,1),(0,1)):
        a=tuple(map(Q,cells0[(i,x)]['integrated_joint']))
        b=tuple(map(Q,cells1[(j,y)]['integrated_joint']))
        vals=[str(a[0]*b[0]),str(a[1]*b[1])]
        h.update((json.dumps([i,j,x,y,*vals],separators=(',',':'))+'\n').encode())
        lo+=a[0]*b[0];hi+=a[1]*b[1];ct+=1
    if not lo<=1<=hi or not ct==4*grid*grid:raise Refusal('joint child-grid normalization enclosure failed')
    return {'cells':ct,'sha256':h.hexdigest(),'sum_lower':str(lo),'sum_upper':str(hi)}

def produce(root:Path,case:str,bits:int=BITS):
    validate_source(root,case)
    tables={};totals={};matrices={}
    for n in GRIDS:
        arrays=[]
        for axis in (0,1):
            rows=[axis_cell(axis,n,i,c,bits) for i in range(n) for c in (0,1)]
            lo=sum((Q(v['integrated_joint'][0]) for v in rows),Q(0))
            hi=sum((Q(v['integrated_joint'][1]) for v in rows),Q(0))
            if not lo<=1<=hi:raise Refusal('unnormalized parent+child joint grid')
            arrays.append({(i,c):rows[2*i+c] for i in range(n) for c in (0,1)})
            tables[f'axis{axis}_parent_{n}']=rows
            totals[f'axis{axis}_parent_{n}']={'lo':str(lo),'hi':str(hi)}
        matrices[str(n)]=matrix_digest(*arrays,n)
    # Case-specific source admission is the only difference; Beta is shared.
    return {'schema':SCHEMA,'claim':CLAIM,'classification':'PRIVATE','case':case,
            'source_protocol_case_sha256':__import__('ffbbp.b017_build3_source_bounds',fromlist=['CASE_SHAS']).CASE_SHAS[case],
            'parent_grid_subdivisions':list(GRIDS),'child_halves_per_axis':2,
            'source_survivor_shapes':['a_j + k_j * w0_j','b_j + k_j * (1-w0_j)'],
            'birth_initial':[['2','2'],['5/2','2']], 'survivor_persistence':['9','8'],
            'cdf_stochastic_monotone_likelihood_ratio_proved':True,
            'inherited_source_exact_real_float_instruction_DAG_proved':False,
            'integrated_Beta_only_subkernel_mass_proved':True,
            'integrated_complete_original_history_with_Janossy':False,
            'count_TV_bound_improved':False,
            'C06_Wfree_count_TV_upper':'0.1502614491538477',
            'C08_Wfree_count_TV_upper':'0.3297337790271541',
            'true_continuous_vs_atomic_W_TV_small_proved':False,
            'one_percent_accuracy_proved':False,'real_external_source_rights_or_actor_authority':False,
            'original_B001_B068_new_full_acceptances':0,
            'integrated_Beta_axis_tables':tables,'axis_total_mass_enclosures':totals,
            'joint_two_axis_matrices':matrices}
