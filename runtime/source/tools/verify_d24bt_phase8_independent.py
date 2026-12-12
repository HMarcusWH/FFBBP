"""Independent D24BT Phase8 alternative all-4096 integration checker.

Source mathematical contracts are inherited from frozen D24AV/Phase5/Phase7.
This file independently assembles Beta-cell expectations via an LP DUAL
certificate, computes factor/path tensors in different loop order with a
separate 116-bit directed rational interval implementation, and validates
Phase8's 112-bit producer enclosures by containment. It does NOT reprove
native floating semantics or the inherited CDF analytic endpoint lemmas.
"""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from hashlib import sha256
from itertools import product
import json
from dataclasses import dataclass
from ffbbp.d24bt_phase7_two_survivor_measure import (
    CASES,Refusal,root_check,_n2_path,_source_scalar,
)
from ffbbp.d24bt_phase6_structural_catalog import full_structural_paths,jkey,skey,validate_source_profile
from ffbbp.d24bt_phase5_allw_factors import frozen,allw_epoch,allw_spatial
from ffbbp.d24av_survivor_parent_quarter import (
    quarter_parent_box,parent_joint_birth_mass,conditional_survivor_child_mass,
)
from ffbbp.d24au_survivor_beta_cells import cell_box
from ffbbp.d24bt_phase4_controlled_factors import q

S=1<<116
PARENTS=tuple(product(tuple(product(range(4),range(2))),repeat=2))
CHILDREN=tuple(product((0,1),repeat=4))


def floor(v):return v.numerator//v.denominator
def ceil(v):return -((-v.numerator)//v.denominator)

@dataclass(frozen=True)
class Directed:
    low:int
    high:int
    def __post_init__(self):
        if self.low<0 or self.high<self.low:raise Refusal('invalid reviewer directed interval')
    @classmethod
    def make(cls,a,b):
        a,b=Q(a),Q(b)
        if a<0 or b<a:raise Refusal('invalid source interval')
        return cls(floor(a*S),ceil(b*S))
    def multiply(self,y):
        return Directed(self.low*y.low//S,ceil(Q(self.high*y.high,S)))
    def plus(self,y):return Directed(self.low+y.low,self.high+y.high)
    def rational(self):return Q(self.low,S),Q(self.high,S)


def dual_min(probs,values):
    """Exact LP dual: max_lambda lambda+sum min_{p in [l,u]} p*(v-lambda).

    The concave dual's slope jumps by (u-l) at each v; find the first
    breakpoint where cumulative capacity covers the mass not fixed at the
    lower endpoints. The dual objective is a global LOWER bound even if
    floating-point LP solvers or sorting tie conventions differ.
    """
    n=len(probs)
    if n!=16 or len(values)!=n:raise Refusal('wrong child partition')
    probs=tuple((Q(l),Q(u)) for l,u in probs)
    values=tuple(Q(x) for x in values)
    if any(not 0<=l<=u<=1 for l,u in probs):raise Refusal('nonprobability')
    remaining=1-sum((l for l,u in probs),Q(0))
    if not 0<=remaining<=sum((u-l for l,u in probs),Q(0)):
        raise Refusal('no unit-mass conditional Beta distribution')
    ordering=sorted(range(n),key=lambda k:(values[k],k))
    threshold=values[ordering[-1]]
    for i in ordering:
        cap=probs[i][1]-probs[i][0]
        if remaining<=cap:
            threshold=values[i];break
        remaining-=cap
    ans=threshold
    for (lo,hi),val in zip(probs,values):
        d=val-threshold
        ans+=min(d*lo,d*hi)
    return ans


def dual_max(probs,values):
    return -dual_min(probs,[-Q(v) for v in values])


def factor_product(model,profile,epoch,old,new,box,at0):
    if at0:
        likelihood=allw_epoch(model,profile,epoch,old,box)
        spatial,_=allw_spatial(model,None,old,box)
    else:
        likelihood=allw_epoch(model,profile,epoch,new,box)
        spatial,_=allw_spatial(model,old,new,box)
    a,b=likelihood.rational();c,d=spatial.rational()
    return a*c,b*d


def review(root,case,certificate=None):
    root=Path(root)
    if case not in CASES:raise Refusal('unsupported frozen source case')
    for rel,expected in {
       'ffbbp/d24bt_phase7_two_survivor_measure.py':'5216d54374a4a46833412a09dcc01e67b465228f23624381a7ac3a8535c62446',
       'ffbbp/d24av_survivor_parent_quarter.py':'f351ba7a07960ef4b3210d8b9f66fc9060ca767be4abc940666b3e37b23ccf10',
    }.items():
        item=root/rel
        if item.is_symlink() or not item.is_file() or sha256(item.read_bytes()).hexdigest()!=expected:
            raise Refusal('independent frozen source owner identity mismatch')
    root_check(root,case)
    m,pr,epochs=frozen(root,case)
    validate_source_profile(m,pr,epochs)
    if tuple(q(v) for v in m.group.persistence)!=(Q(9),Q(8)):
        raise Refusal('different original Beta Markov shapes')
    first,all_paths=full_structural_paths(m)
    paths=[(o,n) for o,n in all_paths if _n2_path(o,n)]
    if not(len(first)==74 and len(all_paths)==6052 and len(paths)==4096):
        raise Refusal('independent full structural support mismatch')
    old_signs={};new_signs={}
    for o,n in paths:
        old_signs.setdefault((jkey(0,o),skey(0,None,o)),o)
        new_signs.setdefault((jkey(1,n),skey(1,o,n)),(o,n))
    if len(old_signs)!=64 or len(new_signs)!=256:
        raise Refusal('independent factor support signatures differ')
    pmass=tuple(Directed.make(*parent_joint_birth_mass(parent)) for parent in PARENTS)
    condition=tuple(tuple(conditional_survivor_child_mass(pc,cc,(0,1),0)
                      for cc in CHILDREN) for pc in PARENTS)
    for row in condition:
        if not sum((x for x,y in row),Q(0))<=1<=sum((y for x,y in row),Q(0)):
            raise Refusal('child cell conditions exclude normalized Beta')
    old_box=tuple(quarter_parent_box(p) for p in PARENTS)
    child_box=tuple(cell_box(c) for c in CHILDREN)
    old_cache={}
    for k,o in sorted(old_signs.items()):
        old_cache[k]=tuple(Directed.make(*factor_product(m,pr,epochs[0],o,None,b,True))
                           for b in old_box)
    new_cache={}
    for k,(o,n) in sorted(new_signs.items()):
        vals=tuple(factor_product(m,pr,epochs[1],o,n,b,False) for b in child_box)
        new_cache[k]=tuple(Directed.make(
            dual_min(row,[v[0] for v in vals]),
            dual_max(row,[v[1] for v in vals])) for row in condition)
    # Independent summation order: group paths by their *new* signature then
    # by old signature; unlike source producer's original structural order.
    result=Directed(0,0)
    field={f'{a},{b}':Directed(0,0) for a,b in product((0,1),repeat=2)}
    count=0
    for o,n in sorted(paths,key=lambda z:(repr((jkey(1,z[1]),skey(1,z[0],z[1]))),
                                        repr((jkey(0,z[0]),skey(0,None,z[0]))))):
        scalar=_source_scalar(m,o,n)
        prior=Directed.make(Q(scalar.lo,1<<112),Q(scalar.hi,1<<112))
        accum=Directed(0,0)
        for a,b,c in zip(pmass,old_cache[(jkey(0,o),skey(0,None,o))],
                          new_cache[(jkey(1,n),skey(1,o,n))]):
            accum=accum.plus(a.multiply(b).multiply(c))
        term=prior.multiply(accum)
        result=result.plus(term)
        k=f'{o[0][0]},{n[0][0]}'
        field[k]=field[k].plus(term)
        count+=1
    if count!=4096:raise Refusal('reviewer dropped source paths')
    review_mass=result.rational()
    out={'schema':'FFBBP_D24BT_PHASE8_INDEPENDENT_DUAL_4096_REVIEW_V1',
        'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
        'independent_rational_LP_dual_child_probability_optimization':True,
        'separate_outward_dyadic_precision_bits':116,
        'reviewed_original_discrete_paths':count,
        'independent_old_factor_signatures':len(old_signs),
        'independent_new_factor_signatures':len(new_signs),
        'reviewer_integral':{'lower_exact':str(review_mass[0]),'upper_exact':str(review_mass[1])},
        'field_pairs':{k:{'lower_exact':str(v.rational()[0]),
                            'upper_exact':str(v.rational()[1])} for k,v in field.items()},
        'CDF_endpoint_source_lemmas_inherited_not_reproved':True,
        'native_libm_fsum_betaincinv_certified':False,
        'original_numeric_gate':'NUMERIC_INCONCLUSIVE'}
    if certificate is not None:
        c=json.loads(Path(certificate).read_text())
        if c.get('schema')!='FFBBP_D24BT_PHASE8_FULL_4096_SOURCE_K2_BETA_CELL_TRANSPORT_V1' or c.get('case')!=case or c.get('claim')!='SOFT_ONLY':
            raise Refusal('producer source case/claim altered')
        prod=c['Phase8_full_path_cell_integrated_mass']
        prodmass=(Q(prod['lower_exact']),Q(prod['upper_exact']))
        # Independently constructed reviewer is higher-precision; the producer
        # 112-bit result should conservatively cover the 116-bit alternative.
        out['producer_interval_contains_independent_directed_review']= (
            prodmass[0]<=review_mass[0]<=review_mass[1]<=prodmass[1])
        out['producer_interval_intersects_independent_directed_review']= (
            prodmass[0]<=review_mass[1] and review_mass[0]<=prodmass[1])
        if not out['producer_interval_contains_independent_directed_review']:
            raise Refusal('coarse producer does not contain independent 116-bit enclosure')
        for key,v in c['field_pair_contributions'].items():
            prev=v['mass'];rl=field[key].rational()
            if not(Q(prev['lower_exact'])<=rl[0]<=rl[1]<=Q(prev['upper_exact'])):
                raise Refusal('independent field-pair integral not contained by certificate')
        out['status']='PASS_SCOPED_ONLY'
    return out

if __name__=='__main__':
    import sys
    r=Path(sys.argv[1]);c=sys.argv[2];cert=Path(sys.argv[3]) if len(sys.argv)>3 else None
    print(json.dumps(review(r,c,cert),sort_keys=True,indent=2))
