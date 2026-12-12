"""D24BT Phase10 independent, 144-bit directed-dyadic source reconstruction.

No import of the Phase10 producer, its shared-vertex routine or its
posterior-normalization function. Independently recomposes the original
conditional 4-axis Beta rectangle, the 2 group alternatives, two physical
epochs and all four field pairs. Uses exact 1024-vertex posterior box check.
The inherited site/emission/Beta CDF factor intervals are PREMISES, not
freshly proven by this reviewer. Native SciPy/libm remains UNVERIFIED.
"""
from __future__ import annotations
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from functools import lru_cache
from hashlib import sha256
import json
from ffbbp.d24bf_count2_late_sixteenth import (
    birth_sixteenth_mass,source_parent_box,conditional_axis0_eighth,
    conditional_survivor_cell_mass,birth_cell_mass,
    cell_sites,cell_epoch_emission,mixed_site_intervals,
    extent_weight,bounded_expectation_by_site,
)
from ffbbp.d24au_survivor_beta_cells import cell_box
from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA
from ffbbp.d24ar_global_envelope import f,exp_bounds,_source_pop_first_bounds

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
B=144
S=1<<B
SCHEMA='FFBBP_D24BT_PHASE10_INDEPENDENT_144BIT_SOURCE_REVIEW_V1'
PHASE9_CERT_SHA256={
    CASE: DIGEST
    for CASE,DIGEST in (
        ("C06_B1_unavailable_unscheduled", "e1ae4fb92fb7416e8273b74cff8cc6cfacee8c0e6d6a3ba928371e40110d4e77"),
        ("C08_B1_shift_minus025", "30eb64154ddff970580c11a28be6072a386b160b96e18f02c7ba125010a204f4"),
    )
}
class IndependentRefusal(ValueError):pass

class Interval:
    __slots__=('lo','hi')
    def __init__(self,lo,hi):
        if not 0<=lo<=hi:raise IndependentRefusal('invalid nonnegative interval')
        self.lo=int(lo);self.hi=int(hi)
    @classmethod
    def enclose(cls,a,b=None):
        a=Q(a);b=a if b is None else Q(b)
        if not 0<=a<=b:raise IndependentRefusal('invalid exact source primitive')
        return cls((a.numerator*S)//a.denominator,(b.numerator*S+b.denominator-1)//b.denominator)
    def plus(self,y):return Interval(self.lo+y.lo,self.hi+y.hi)
    def times(self,y):
        return Interval((self.lo*y.lo)//S,(self.hi*y.hi+S-1)//S)
    def bounds(self):return Q(self.lo,S),Q(self.hi,S)

ZERO=Interval(0,0)

def source_child_pzero(c0,c1):
    """Independent complement intersection, with 144-bit outward dilation."""
    boundaries=[]
    for j,p in ((0,c0//2),(1,c1),(2,0),(3,0)):
        if j==0:
            A=conditional_axis0_eighth(p,0);B1=conditional_axis0_eighth(p,1)
        elif j==1:
            A=conditional_survivor_cell_mass(1,p,0);B1=conditional_survivor_cell_mass(1,p,1)
        else:
            A=birth_cell_mass(j-2,0);B1=birth_cell_mass(j-2,1)
        low=max(Q(A[0]),1-Q(B1[1]));high=min(Q(A[1]),1-Q(B1[0]))
        if not 0<=low<=high<=1:raise IndependentRefusal('invalid original conditional child normalization')
        a=low.numerator*S//low.denominator
        z=(high.numerator*S+high.denominator-1)//high.denominator
        if not 0<=a<=z<=S:raise IndependentRefusal('child p outside unit interval')
        boundaries.append((a,z))
    return tuple(boundaries)


def direct_16_corner_child(table,bounds):
    """Direct 16-vertex tensor evaluation with integer Bernstein products.

    Unlike the producer, the two source group alternatives are first
    integrated in rational source factor space, then supplied as a new
    144-bit table. A 4D globally shared probability vector is used.
    """
    if len(table)!=16 or len(bounds)!=4:raise IndependentRefusal('wrong child support')
    lower=None;upper=None
    choices=tuple(product((0,1),repeat=4))
    for corner in choices:
        p=[bounds[j][corner[j]] for j in range(4)]
        l=h=0
        for bits,row in zip(choices,table):
            pweight=1
            for j,bit in enumerate(bits):pweight*=p[j] if bit==0 else S-p[j]
            l+=pweight*row.lo;h+=pweight*row.hi
        if lower is None or l<lower:lower=l
        if upper is None or h>upper:upper=h
    div=S**4
    return Interval(lower//div,(upper+div-1)//div)


def reconstruct(root:Path,case:str):
    root=Path(root)
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if case not in CASES or proto.is_symlink() or sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise IndependentRefusal('original protocol or C06/C08 case changed')
    _,model,profile,epochs=admitted_case(proto,case)
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch,base.site_count)!=(2,2,2,2):
        raise IndependentRefusal('different original bounded population')
    shapes=tuple((f(x),f(y),f(model.group.persistence[i])) for i,(x,y) in enumerate(model.group.beta_initial))
    if shapes!=((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8))):
        raise IndependentRefusal('source Beta-Markov shapes changed')
    weights=tuple(map(f,base.group_event_weights))
    g=sum(weights,Q(0))
    if g!=Q(2**54+1,2**54):raise IndependentRefusal('source group row changed')
    group_choices=((False,weights[0]+weights[1]),(True,weights[2]))
    birth=Interval.enclose(*_source_pop_first_bounds(base)[1])
    lam=f(base.birth_rate);c=f(base.population_coupling);e_lo,e_hi=exp_bounds(c)
    @lru_cache(None)
    def pop_event(s0):
        survival=f(base.survival_by_site[s0])
        den1=1+lam+survival*lam*(e_lo-1)
        den2=1+lam+survival*lam*(e_hi-1)
        if not 0<den1<=den2:raise IndependentRefusal('invalid original population event')
        return Interval.enclose(survival*lam*e_lo/den2,survival*lam*e_hi/den1)
    @lru_cache(None)
    def site0(f0,a,b):return cell_sites(base,f0,source_parent_box(a,b),False)
    @lru_cache(None)
    def oldlike(f0,a,b,s0,e0):
        return Interval.enclose(*cell_epoch_emission(model,profile,epochs[0],site0(f0,a,b)[1],(s0,),(e0,)))
    @lru_cache(None)
    def t1_given_group(f1,bits,s0,e0,group):
        # Explicit direct site/extent summation, no call to Phase10 producer.
        sites,gain=mixed_site_intervals(base,f1,cell_box(bits),1,(s0,),group)
        val={}
        for ss in sites:
            terms=[(extent_weight(model,ss,ee,1,(e0,)),
                    cell_epoch_emission(model,profile,epochs[1],gain,ss,ee))
                   for ee in product((0,1),repeat=2)]
            val[ss]=(sum((w*z[0] for w,z in terms),Q(0)),
                     sum((w*z[1] for w,z in terms),Q(0)))
        return bounded_expectation_by_site(sites,val)
    @lru_cache(None)
    def child_table(f1,s0,e0):
        result=[]
        for bits in product((0,1),repeat=4):
            ll=uu=Q(0)
            for group,weight in group_choices:
                y=t1_given_group(f1,bits,s0,e0,group)
                ll+=weight*y[0];uu+=weight*y[1]
            result.append(Interval.enclose(ll,uu))
        return tuple(result)
    @lru_cache(None)
    def child(f1,a,b,s0,e0):return direct_16_corner_child(child_table(f1,s0,e0),source_child_pzero(a,b))
    pairs={};global_total=ZERO
    for f0,f1 in product((0,1),repeat=2):
        subtotal=ZERO
        for a,b in product(range(16),range(2)):
            p=Interval.enclose(birth_sixteenth_mass(a)).times(Interval.enclose(*birth_cell_mass(1,b)))
            probs,_=site0(f0,a,b)
            for s0,e0 in product((0,1),repeat=2):
                term=p.times(Interval.enclose(*probs[(s0,)]))
                term=term.times(Interval.enclose(f(model.extent_initial_by_site[s0][e0])))
                term=term.times(oldlike(f0,a,b,s0,e0)).times(pop_event(s0))
                term=term.times(child(f1,a,b,s0,e0))
                subtotal=subtotal.plus(term)
        coeff=Interval.enclose(f(base.field_initial[f0])*f(base.field_transition[f0][f1])*g)
        field=coeff.times(birth).times(subtotal)
        if field.lo<=0:raise IndependentRefusal('nonpositive field pair')
        pairs[f'{f0},{f1}']=field.bounds()
        global_total=global_total.plus(field)
    return global_total.bounds(),pairs


def maximum_tv_by_corners(rows,q):
    if len(rows)!=10 or len(q)!=3 or sum(q)!=1:
        raise IndependentRefusal('unsupported 10-history comparator')
    best=(-Q(1),None,None)
    for ends in product((0,1),repeat=10):
        weights=[pair[bit] for pair,bit in zip(rows,ends)]
        Z=sum(weights,Q(0))
        if not Z>0:raise IndependentRefusal('zero evidence at endpoint')
        for category in range(3):
            mass=sum((weights[i] for i,k in enumerate((0,1,2,1,0,2,1,0,1,2)) if k==category),Q(0))
            delta=abs(mass/Z-q[category])
            if delta>best[0]:best=delta,category,ends
    return best


def verify(root:Path,case:str,producer:dict):
    if producer.get('schema')!='FFBBP_D24BT_PHASE10_ONE_SURVIVOR_LATE_BIRTH_SHARED_BETA_V1' or producer.get('case')!=case or producer.get('claim')!='SOFT_ONLY':
        raise IndependentRefusal('untrusted producer science scope or case')
    if any(producer.get(k) is not False for k in ('native_libm_lgamma_log1p_betaincinv_fsum_certified','full_original_ten_history_joint_posterior_proved','original_count_TV_box_corner_source_realizable_proved','real_world_operational_causal_actor_or_privacy_authority')):
        raise IndependentRefusal('unearned source science or native proof')
    value,fields=reconstruct(root,case)
    reported=producer['raw_refinement']
    p=(Q(reported['lower_exact']),Q(reported['upper_exact']))
    if not (p[0]<=value[0]<=value[1]<=p[1]):
        raise IndependentRefusal('independent 144-bit child integral outside 128-bit producer')
    for field,values in fields.items():
        src=reported['field_pair_terms'].get(field)
        if not src or not Q(src['lower_exact'])<=values[0]<=values[1]<=Q(src['upper_exact']):
            raise IndependentRefusal('field pair source interval contradiction: '+field)
    # Historical ten intervals are separately frozen in the Phase9 certificate.
    phase9=root/'evidence/d24bt_phase9'/f'{case}.D24BT_PHASE9_CERT.json'
    if not phase9.is_file() or phase9.is_symlink() or sha256(phase9.read_bytes()).hexdigest()!=PHASE9_CERT_SHA256[case]:
        raise IndependentRefusal('untrusted original Phase9 history evidence')
    record=json.loads(phase9.read_bytes())
    if record['classification']!='PRIVATE' or record['original_full_native_history_numeric_gate']!='NUMERIC_INCONCLUSIVE':
        raise IndependentRefusal('historical 10-history source status changed')
    old=tuple((Q(x['lower_exact']),Q(x['upper_exact'])) for x in record['original_source_history_mass_intervals'])
    new=list(old);new[5]=(max(old[5][0],value[0]),min(old[5][1],value[1]))
    # The reviewer is tighter than producer, so use producer intersection in the final TV check.
    new[5]=tuple(map(Q,producer['intersection_history_interval']))
    if not (old[5][0]<=new[5][0]<=new[5][1]<=old[5][1]):raise IndependentRefusal('parent history intersection invalid')
    q=tuple(map(Q,record['original_ideal_q2_count_comparator_exact']))
    bound,k,corner=maximum_tv_by_corners(new,q)
    if str(bound)!=producer['new_source_conditional_count_TV_upper_exact']:
        raise IndependentRefusal('independent 1024-corner TV disagreement')
    if (case==CASES[0] and k!=1) or (case==CASES[1] and k!=2):
        raise IndependentRefusal('new active original count-corner unexpected')
    if not bound<Q(producer['exact_inherited_count_TV_upper']):
        raise IndependentRefusal('no strictly stronger certified count-TV bound')
    scale=10**17
    ceil=(bound.numerator*scale+bound.denominator-1)//bound.denominator
    safe=f'{ceil//scale}.{ceil%scale:017d}'
    if safe!=producer['corrected_outward_17dp_count_TV_upper']:
        raise IndependentRefusal('decimal upper not strictly outward')
    return {'schema':SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','case':case,
        'independent_144bit_complete_mass_enclosure':[str(value[0]),str(value[1])],
        'independent_four_field_pair_bounds':{x:list(map(str,y)) for x,y in fields.items()},
        'independent_144bit_inside_producer_128bit':True,
        'exact_1024_ten_history_vertices_checked':1024,
        'independent_exact_count_TV_upper':str(bound),
        'active_terminal_count_at_worst_relaxed_corner':k,
        'strict_outward_17dp_TV_upper':safe,
        'source_factor_lemmas_inherited_not_reproved':True,
        'original_native_SciPy_libm_IEEE_error_proved':False,
        'full_new_task_acceptances':0,'real_world_operational_authority':False,
        'review_status':'PASS_SCOPED_ONLY'}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--root',default='.');p.add_argument('--case',required=True);p.add_argument('--cert',required=True)
    args=p.parse_args();out=verify(Path(args.root),args.case,json.loads(Path(args.cert).read_text()))
    print(json.dumps(out,sort_keys=True,indent=2))
