"""D24J: positive normalized-row exact-rational dependency-aware enclosure.

For a positive joint weight vector w (with arbitrarily strong correlation
between coordinates) and individually sound w_i in [l_i,u_i],

    l_i / (l_i + sum_{j!=i} u_j) <= w_i / sum_j w_j
    <= u_i / (u_i + sum_{j!=i} l_j).

Proof: the ratio is increasing in its own positive argument and decreasing
in every other positive argument. It does NOT assume independence.
Intervals can be correlated, share field/parent terms, or come from a Gibbs
normalizer. Source Janossy factors are not altered by this operator.

Complement row enclosures are valid since the exact probabilities sum to one.
All rational divisions are directed outward on the inherited 48-decimal grid.
"""
from __future__ import annotations
from fractions import Fraction as Q
from .common import Refusal
from .e7_e3g_d_gaussian_interval import outward, add, div

SCHEMA='FFBBP_D24J_POSITIVE_DEPENDENCY_AWARE_NORMALIZATION_V1'


def positive_normalized_row(weights, *, complement=True, intersect_naive=True):
    """Enclose a positive normalized vector from positive raw weight intervals.

    Refuses unsupported nonpositive weights. Optional naive and complement
    intersections only tighten mathematically guaranteed valid enclosures.
    """
    ws=tuple(weights)
    if len(ws)<2 or any(type(w) not in (tuple,list) or len(w)!=2 for w in ws):
        raise Refusal('D24J requires >=2 interval weight pairs')
    if any(not isinstance(a,Q) or not isinstance(b,Q) or not Q(0)<a<=b for a,b in ws):
        raise Refusal('D24J requires exact Fraction positive finite weight intervals')
    ls=sum((x[0] for x in ws),Q(0))
    us=sum((x[1] for x in ws),Q(0))
    if not 0<ls<=us:raise Refusal('D24J normalized row denominator not positive')
    row=[]
    for low,up in ws:
        lo=low/(low+us-up)
        hi=up/(up+ls-low)
        l,h=outward((lo,hi))
        row.append([max(Q(0),l),min(Q(1),h)])
    if intersect_naive:
        total= (Q(0),Q(0))
        for w in ws:total=add(total,w)
        for i,w in enumerate(ws):
            ol,ou=div(w,total)
            row[i][0]=max(row[i][0],ol,Q(0))
            row[i][1]=min(row[i][1],ou,Q(1))
    if complement:
        # One round is sound; using pre-complement bounds avoids circularity.
        old=tuple(tuple(x) for x in row)
        for i in range(len(row)):
            row[i][0]=max(row[i][0],Q(1)-sum((old[j][1] for j in range(len(row)) if j!=i),Q(0)))
            row[i][1]=min(row[i][1],Q(1)-sum((old[j][0] for j in range(len(row)) if j!=i),Q(0)))
    if (any(not (0<=l<=h<=1) for l,h in row)
            or sum((r[0] for r in row),Q(0))>1
            or sum((r[1] for r in row),Q(0))<1):
        raise Refusal('D24J normalized row enclosure or support invalid')
    return tuple(tuple(r) for r in row)
