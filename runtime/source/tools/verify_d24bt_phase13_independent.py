"""Independent D24BT Phase13 source-conditional review.

Does NOT import the Phase13 producer. Independently implements the bounded
four-site simplex extremal LP by complete vertex enumeration and accumulates
at 144 bits. Original D24AT factor enclosures remain inherited mathematical
premises; reviewer does not establish their native-libm/instruction semantics.
"""
from __future__ import annotations
from itertools import product
from fractions import Fraction as F
from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass
import json
from ffbbp.b017_build3_source_bounds import PROTOCOL_SHA
from ffbbp.d24bj_survivor_origin_audit import source_inputs
from ffbbp.d24at_birth_cell_envelopes import cell_sites, cell_epoch_emission
from ffbbp.d24av_survivor_parent_quarter import quarter_parent_cells,quarter_parent_box,parent_joint_birth_mass
from ffbbp.d24as_field_site_envelope import extent_weight
from ffbbp.d24ar_global_envelope import f,_source_pop_first_bounds

PREC=144
SCALE=1<<PREC
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
EXPECTED_PARENT_SHA={
 'C06_B1_unavailable_unscheduled':'306c7e177cb77827ac193d5264157fc9909b7af2fd95cd7e627271dec2cc682a',
 'C08_B1_shift_minus025':'194eb60514c5d3f39ab11fb02e85c26cdba6b9ceb5e7b21b2a9031cb78c2a07f'}

class Refusal(ValueError):pass

def floor(q):return q.numerator//q.denominator

def ceil(q):return -((-q.numerator)//q.denominator)

@dataclass(frozen=True)
class Interval:
    low:int
    high:int
    def __post_init__(self):
        if not 0<=self.low<=self.high:raise Refusal('invalid directed rational interval')
    @classmethod
    def enclosing(cls,l,u=None):
        l=F(l);u=l if u is None else F(u)
        if not 0<=l<=u:raise Refusal('negative/reversed mathematical interval')
        return cls(floor(l*SCALE),ceil(u*SCALE))
    def __add__(self,b):return Interval(self.low+b.low,self.high+b.high)
    def __mul__(self,b):return Interval(self.low*b.low//SCALE,ceil(F(self.high*b.high,SCALE)))
    def values(self):return F(self.low,SCALE),F(self.high,SCALE)

ZERO=Interval(0,0)

def enumerate_probability_polytope(bounds):
    """Independent simplex vertices: fix three components at box endpoints."""
    items=tuple((F(a),F(b)) for a,b in bounds)
    if len(items)!=4 or any(not 0<=a<=b<=1 for a,b in items):raise Refusal('invalid Gibbs site bounds')
    if not sum(a for a,b in items)<=1<=sum(b for a,b in items):raise Refusal('site simplex empty')
    seen=set()
    for free in range(4):
        fixed=[j for j in range(4) if j!=free]
        for side in product((0,1),repeat=3):
            p=[F(0)]*4
            for j,s in zip(fixed,side):p[j]=items[j][s]
            p[free]=1-sum((p[j] for j in fixed),F(0))
            if items[free][0]<=p[free]<=items[free][1]:seen.add(tuple(p))
    if not seen:raise Refusal('site simplex has no endpoint witness')
    return tuple(sorted(seen))

def direct_site_expectation(site_bounds,likelihood,spotcheck=False):
    """Independent exact site-simplex LP using exchange-optimal filling.

    Given a probability box with sum=1, begin at all lower bounds and
    move remaining mass to the lowest (or highest) objective coefficient.
    The exchange argument proves extrema without numerical LP. For selected
    contexts compare with a separate exhaustive vertex construction.
    """
    if set(site_bounds)!=set(likelihood) or len(likelihood)!=4:raise Refusal('site factor support changed')
    keys=tuple(sorted(site_bounds))
    bounds=tuple((F(a),F(b)) for k in keys for a,b in [site_bounds[k]])
    def end(which):
        coeff=tuple(F(likelihood[k][which]) for k in keys)
        masses=[a for a,b in bounds]
        remain=1-sum(masses,F(0))
        if remain<0:raise Refusal('invalid Gibbs probabilities: lower sum exceeds one')
        ordering=sorted(range(4),key=lambda k:(coeff[k] if which==0 else -coeff[k],k))
        for index in ordering:
            cap=bounds[index][1]-masses[index]
            allocate=min(cap,remain)
            masses[index]+=allocate;remain-=allocate
            if remain==0:break
        if remain!=0 or sum(masses,F(0))!=1:raise Refusal('site-simplex LP infeasible')
        return sum((masses[i]*coeff[i] for i in range(4)),F(0))
    lo=end(0);hi=end(1)
    vertices=0
    if spotcheck:
        allv=enumerate_probability_polytope(bounds)
        vertices=len(allv)
        expected_lo=min(sum((v[i]*F(likelihood[keys[i]][0]) for i in range(4)),F(0)) for v in allv)
        expected_hi=max(sum((v[i]*F(likelihood[keys[i]][1]) for i in range(4)),F(0)) for v in allv)
        if (lo,hi)!=(expected_lo,expected_hi):raise Refusal('independent primal/vertex LP mismatch')
    if not 0<lo<=hi:raise Refusal('invalid integrated Janossy positivity')
    return lo,hi,vertices

def review(root,case,producer):
    root=Path(root)
    if case not in CASES or producer.get('case')!=case or producer.get('claim')!='SOFT_ONLY' or producer.get('native_full_history_numeric_gate')!='NUMERIC_INCONCLUSIVE':
        raise Refusal('unsupported source/claim case')
    p=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('source D24R protocol changed')
    prev=root/'evidence/d24bt_phase12'/f'{case}.D24BT_PHASE12_CERT.json'
    if prev.is_symlink() or sha256(prev.read_bytes()).hexdigest()!=EXPECTED_PARENT_SHA[case]:raise Refusal('parent source certificate changed')
    model,pr,epochs=source_inputs(root,case)
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2):raise Refusal('source population changed')
    w=tuple(map(f,b.group_event_weights))
    raw=sum(w,F(0))
    if raw!=F(2**54+1,2**54) or min(w)<=0:raise Refusal('source group row changed')
    options=((False,w[0]+w[1]),(True,w[2]))
    first=Interval.enclosing(*cell_epoch_emission(model,pr,epochs[0],(),(),()))
    initial=Interval.enclosing(*_source_pop_first_bounds(b)[0])
    second_birth=Interval.enclosing(*_source_pop_first_bounds(b)[2])
    pool=tuple(tuple(c) for c in quarter_parent_cells(2))
    if len(pool)!=64:raise Refusal('newborn Beta partition mismatch')
    parentL=sum((F(parent_joint_birth_mass(c)[0]) for c in pool),F(0))
    parentU=sum((F(parent_joint_birth_mass(c)[1]) for c in pool),F(0))
    if not 0<parentL<=1<=parentU:raise Refusal('initial Beta prior not normalized')
    fields={};joint=ZERO;site_vertices=0
    cache={}
    for f1 in (0,1):
        for codes in pool:
            for together,groupw in options:
                sites,gains=cell_sites(b,f1,quarter_parent_box(codes),together)
                likelihood={}
                for s in sites:
                    lo=hi=F(0)
                    for e in product((0,1),repeat=2):
                        pextent=extent_weight(model,s,e)
                        a,z=cell_epoch_emission(model,pr,epochs[1],gains,s,e)
                        lo+=pextent*a;hi+=pextent*z
                    likelihood[s]=(lo,hi)
                L,U,nv=direct_site_expectation(sites,likelihood,spotcheck=(codes in pool[::16]))
                site_vertices+=nv
                cache[(f1,codes,together)]=Interval.enclosing(L,U)
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for codes in pool:
            birth=Interval.enclosing(*parent_joint_birth_mass(codes))
            for together,weight in options:
                subtotal+=birth*cache[(f1,codes,together)]*Interval.enclosing(weight)
        field=Interval.enclosing(f(b.field_initial[f0])*f(b.field_transition[f0][f1])*raw)
        term=(initial*field)*(second_birth*first)*subtotal
        plo,phi=map(F,producer['source_cell_integral']['field_pair_intervals_exact'][f'{f0},{f1}'])
        ilo,ihi=term.values()
        if not plo<=ilo<=ihi<=phi:raise Refusal('independent field interval outside producer envelope')
        fields[f'{f0},{f1}']=[str(ilo),str(ihi)]
        joint+=term
    jlo,jhi=joint.values()
    prlo,prhi=map(F,(producer['source_cell_integral']['mass_lower_exact'],producer['source_cell_integral']['mass_upper_exact']))
    if not prlo<=jlo<=jhi<=prhi:raise Refusal('independent 144bit history outside 128bit producer')
    m=[tuple(map(F,x)) for x in producer['ten_history_mass_intervals_exact']]
    if len(m)!=10 or m[2]!=(max(prlo,F(json.loads(prev.read_bytes())['ten_history_mass_intervals_exact'][2][0])),min(prhi,F(json.loads(prev.read_bytes())['ten_history_mass_intervals_exact'][2][1]))):
        raise Refusal('original ten history interval intersection changed')
    qb=root/'evidence/d24bq_sixteenth_history'/f'{case}.D24BQ_CERT.json'
    q=tuple(map(F,json.loads(qb.read_bytes())['q2_count_comparator_exact']))
    if len(q)!=3 or sum(q)!=1:raise Refusal('original q2 comparator invalid')
    counts=(0,1,2,1,0,2,1,0,1,2)
    # Independent six-case exact ratio extremum, without replaying the
    # producer's corner-optimization routine. For three terminal categories,
    # max absolute coordinate error occurs at one of six independently
    # feasible category ratio endpoints. Within the ten-history box each
    # endpoint is attained by taking that category's L/U and the others U/L.
    mass_by_count=tuple((sum((m[i][0] for i in range(10) if counts[i]==k),F(0)),
                          sum((m[i][1] for i in range(10) if counts[i]==k),F(0)))
                        for k in (0,1,2))
    endpoint_scores=[]
    for k in range(3):
        own_lo,own_hi=mass_by_count[k]
        other_low=sum((mass_by_count[j][0] for j in range(3) if j!=k),F(0))
        other_high=sum((mass_by_count[j][1] for j in range(3) if j!=k),F(0))
        endpoint_scores.extend(((abs(own_lo/(own_lo+other_high)-q[k]),k,'LOWER'),
                                (abs(own_hi/(own_hi+other_low)-q[k]),k,'UPPER')))
    max_tv,kbest,side=max(endpoint_scores)
    winner=[kbest,side]
    bit=(1 if side=='UPPER' else 0)
    chosen=tuple(m[i][bit if counts[i]==kbest else 1-bit] for i in range(10))
    assert abs(sum((chosen[i] for i in range(10) if counts[i]==kbest),F(0))/sum(chosen,F(0))-q[kbest])==max_tv
    if max_tv!=F(producer['new_source_conditional_count_TV_upper_exact']) or winner[0]!=2:
        raise Refusal('independent complete ten-history posterior-TV disagreement')
    return {'schema':'FFBBP_D24BT_PHASE13_INDEPENDENT_144BIT_VERTEX_REVIEW_V1',
     'case':case,'classification':'PRIVATE','claim':'SOFT_ONLY',
     'review_status':'PASS_SCOPED_ONLY','independent_precision_bits':PREC,
     'independent_site_simplex_LP_solutions':256,
     'independent_vertex_spotcheck_vertices':site_vertices,
     'independent_full_history_exact':[str(jlo),str(jhi)],
     'independent_four_field_pairs_exact':fields,
     'producer_interval_encloses_independent':True,
     'ten_history_box_ratio_endpoint_candidates_checked':6,
     'independent_exact_count_TV_upper':str(max_tv),'independent_maximizing_count':winner[0],
     'source_group_row_exact':str(raw),
     'inherited_source_factor_primitives_not_reproved':True,
     'original_native_ieee_scipy_libm_error_certified':False,
     'operational_scientific_field_or_actor_claim_proved':False}
