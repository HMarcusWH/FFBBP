"""Exact-normalizer ranked assignment with missed and new/clutter alternatives.

A subset dynamic programme computes both log sum and max completion values.
Best-first traversal uses max-completion bounds, so emitted complete assignments
are in decreasing exact (binary64) weight. This avoids enumerating all complete
associations when only top K are needed. Complexity remains exponential in the
number of measurements; budget refusal is explicit. No heuristic tail estimate.
"""
from __future__ import annotations
from functools import lru_cache
import heapq,itertools,math
from scipy.special import logsumexp
from .common import WorkMeter


def ranked_assignments(options,new_likelihoods,limit,meter:WorkMeter):
    """options[i] contains (measurement_index or -1, likelihood, payload).

Return (log partition function, [(log_weight, option-index tuple, unused-mask)])
without the old-global-hypothesis weight or common PPP/clutter void factor.
"""
    n=len(options);m=len(new_likelihoods);ALL=(1<<m)-1
    @lru_cache(None)
    def tail(i,used):
        meter.tick()
        if i==n:
            terms=[new_likelihoods[j] for j in range(m) if not used>>j&1]
            z=sum(math.log(x) for x in terms) if all(x>0 for x in terms) else -math.inf
            return z,z
        sums=[];maximum=-math.inf
        for j,L,_ in options[i]:
            if L<=0 or (j>=0 and used>>j&1):continue
            child=tail(i+1,used|(1<<j) if j>=0 else used)
            weight=math.log(L);sums.append(weight+child[0]);maximum=max(maximum,weight+child[1])
        return (float(logsumexp(sums)) if sums else -math.inf),maximum
    partition,best=tail(0,0)
    if best==-math.inf:return partition,[]
    counter=itertools.count();heap=[(-best,next(counter),0,0,0.,())];out=[]
    while heap and (limit is None or len(out)<limit):
        meter.tick();_,_,i,used,prefix,choices=heapq.heappop(heap)
        if i==n:
            out.append((prefix+tail(i,used)[0],choices,ALL^used));continue
        for choice,(j,L,_) in enumerate(options[i]):
            if L<=0 or (j>=0 and used>>j&1):continue
            u=used|(1<<j) if j>=0 else used;newprefix=prefix+math.log(L);bound=newprefix+tail(i+1,u)[1]
            if math.isfinite(bound):heapq.heappush(heap,(-bound,next(counter),i+1,u,newprefix,choices+(choice,)))
    return partition,out
