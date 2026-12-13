"""Independent brute-force identity/HOTA check for unambiguous tiny cases.

No TrackEval or scipy assignment imports. Refuses ambiguous threshold matching.
Not an alternative implementation of general MOTChallenge preprocessing/CLEAR.
"""
from itertools import permutations
import math
from ffbbp.common import Refusal


def iou(a,b):
    # Inputs are native left,top,width,height. Translation does not alter overlap.
    ax,ay,aw,ah=a;bx,by,bw,bh=b
    inter=max(0.,min(ax+aw,bx+bw)-max(ax,bx))*max(0.,min(ay+ah,by+bh)-max(ay,by))
    return inter/(aw*ah+bw*bh-inter)


def tiny_oracle(truth,tracks,frames):
    if frames>20 or frames<1:raise Refusal('oracle frame bound')
    gs=sorted({int(r[1]) for r in truth});ts=sorted({int(r[1]) for r in tracks})
    if max(len(gs),len(ts))>5:raise Refusal('oracle identity bound')
    gc={g:sum(int(r[1])==g for r in truth) for g in gs}
    tc={t:sum(int(r[1])==t for r in tracks) for t in ts}
    def at(threshold):
        pairs={};total=0
        for frame in range(1,frames+1):
            g=[r for r in truth if int(r[0])==frame];t=[r for r in tracks if int(r[0])==frame]
            candidates=[(int(a[1]),int(b[1])) for a in g for b in t if iou(a[2:6],b[2:6])>=threshold-1e-12]
            if len({a for a,b in candidates})!=len(candidates) or len({b for a,b in candidates})!=len(candidates):
                raise Refusal('oracle only covers unambiguous per-frame matching')
            for pair in candidates:pairs[pair]=pairs.get(pair,0)+1;total+=1
        return pairs,total
    pairs,tp=at(.5);n=max(len(gs),len(ts));padded_g=gs+[None]*(n-len(gs));padded_t=ts+[None]*(n-len(ts))
    idtp=max((sum(pairs.get((g,t),0) for g,t in zip(padded_g,perm)) for perm in permutations(padded_t)),default=0)
    idf1=2*idtp/max(1,len(truth)+len(tracks));hota=[];deta=[];assa=[]
    for j in range(1,20):
        pairs,tp=at(j*.05);fn=len(truth)-tp;fp=len(tracks)-tp
        det=tp/max(1,tp+fn+fp)
        ass=sum(count*count/(gc[g]+tc[t]-count) for (g,t),count in pairs.items())/max(1,tp)
        deta.append(det);assa.append(ass);hota.append(math.sqrt(det*ass))
    return {'IDF1':idf1,'IDTP':idtp,'IDFN':len(truth)-idtp,'IDFP':len(tracks)-idtp,
            'HOTA':hota,'DetA':deta,'AssA':assa}
