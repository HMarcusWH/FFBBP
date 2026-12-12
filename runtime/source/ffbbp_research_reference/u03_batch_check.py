"""Exact rational batch Schur complement check, independent of sequential updates.

Checks emitted conditioning witnesses (not external authentication). The driver
also regenerates them from raw input, so a self-consistent forged witness cannot
replace the original case. Does not import the sequential condition function.
"""
from fractions import Fraction as Q

class Refusal(ValueError):pass

def dot(a,b):return sum((x*y for x,y in zip(a,b,strict=True)),Q(0))
def transpose(M):return list(map(list,zip(*M,strict=True)))
def mm(A,B):return [[dot(r,c) for c in transpose(B)] for r in A]
def inverse_and_det(M):
    n=len(M);a=[list(r)+[Q(i==j) for j in range(n)] for i,r in enumerate(M)];det=Q(1)
    for j in range(n):
        if a[j][j]<=0:raise Refusal('U03_BATCH_POSITIVE_PIVOT')
        pivot=a[j][j];det*=pivot;a[j]=[x/pivot for x in a[j]]
        for i in range(n):
            if i!=j:
                v=a[i][j];a[i]=[x-v*y for x,y in zip(a[i],a[j],strict=True)]
    return [r[n:] for r in a],det

def check(row):
    w=row['conditioning_witness'];m=list(map(Q,w['prior_mean']));P=[list(map(Q,r)) for r in w['prior_covariance']]
    obs=w['measurements'];n=len(m)
    if obs:
        H=[list(map(Q,x['linear'])) for x in obs];V=[Q(x['variance']) for x in obs]
        HP=mm(H,P);S=mm(HP,transpose(H))
        for i,v in enumerate(V):S[i][i]+=v
        inv,det=inverse_and_det(S);K=mm(transpose(HP),inv)
        residual=[Q(x['y'])-dot(h,m) for x,h in zip(obs,H,strict=True)]
        out_m=[v+dot(k,residual) for v,k in zip(m,K,strict=True)]
        reduction=mm(K,HP);out_P=[[P[i][j]-reduction[i][j] for j in range(n)] for i in range(n)]
        half=dot(residual,[dot(r,residual) for r in inv])/2
        product=Q(1);sumhalf=Q(0)
        for x in w['innovations']:product*=Q(x['variance']);sumhalf+=Q(x['half_standardized_square'])
        if product!=det or sumhalf!=half:raise Refusal('U03_BATCH_EVIDENCE_IDENTITY')
    else:out_m=m;out_P=P
    if out_m!=list(map(Q,row['exact_mean'])) or out_P!=[list(map(Q,r)) for r in row['exact_covariance']]:
        raise Refusal('U03_BATCH_EXACT_MOMENT_IDENTITY')
    return {'id':row['id'],'exact_batch_equals_sequential':True,'measurement_count':len(obs),'coordinate_count':n}
