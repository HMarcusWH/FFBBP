"""D24BT Phase11 independent 144-bit original one-survivor history verifier.

Does not import Phase11 producer, its 128-bit arithmetic or its vertex
optimizer. Reconstructs the two-epoch likelihood from frozen model/archival
factor primitives, computes direct four-corner shared-child expectations,
then checks every field pair and all 1024 terminal-count box corners.
"""
from __future__ import annotations
import hashlib
import json
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
from ffbbp.d24bk_parent_grid import axis_cell
from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA
from ffbbp.d24ar_global_envelope import f,exp_bounds,_source_pop_first_bounds
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
from ffbbp.d24au_survivor_beta_cells import mixed_site_intervals
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site

S=1<<144
SCHEMA='FFBBP_D24BT_PHASE11_INDEPENDENT_144BIT_REVIEW_V1'
TARGET='1_births_survive_no_late'
P10_SHA={
 'C06_B1_unavailable_unscheduled':'755bf7daca6f600075ed66392cece8979968fef39b03d131bea0c5b0c470ec78',
 'C08_B1_shift_minus025':'ea6eca87a7cf8ac59c91d9a111e86221334cc0c67d822deb7ded0cebfe86a3b3',
}
COUNTS=(0,1,2,1,0,2,1,0,1,2)
class Reject(ValueError):pass
class Box:
    def __init__(self,lo,hi):
        if not isinstance(lo,int) or not isinstance(hi,int) or not 0<=lo<=hi:raise Reject('bad directed interval')
        self.lo=lo;self.hi=hi
    @classmethod
    def wrap(cls,a,b=None):
        a=Q(a);b=a if b is None else Q(b)
        if not 0<=a<=b:raise Reject('negative source primitive')
        return cls(a.numerator*S//a.denominator,(b.numerator*S+b.denominator-1)//b.denominator)
    def __add__(self,r):return Box(self.lo+r.lo,self.hi+r.hi)
    def __mul__(self,r):return Box(self.lo*r.lo//S,(self.hi*r.hi+S-1)//S)
    def fractions(self):return Q(self.lo,S),Q(self.hi,S)
ZERO=Box(0,0)

def axes_range(axis,grid,index):
    t0=axis_cell(axis,grid,index,0);t1=axis_cell(axis,grid,index,1)
    x0,y0=map(Q,t0['conditional']);x1,y1=map(Q,t1['conditional'])
    lo=max(x0,1-y1);hi=min(y0,1-x1)
    if not 0<=lo<=hi<=1:raise Reject('non-normalizable child probability')
    return lo.numerator*S//lo.denominator,(hi.numerator*S+hi.denominator-1)//hi.denominator

def direct_corner(table,r0,r1):
    if len(table)!=4 or any(not isinstance(t,Box) for t in table):raise Reject('incorrect child support')
    chosen=[]
    for p0 in r0:
        for p1 in r1:
            weights=(p0*p1,p0*(S-p1),(S-p0)*p1,(S-p0)*(S-p1))
            wlo=sum(w*x.lo for w,x in zip(weights,table))
            whi=sum(w*x.hi for w,x in zip(weights,table))
            chosen.append((wlo,whi))
    den=S*S
    return Box(min(x[0] for x in chosen)//den,(max(x[1] for x in chosen)+den-1)//den)

def reference_calculation(root:Path,case:str,grid:int=16):
    root=Path(root)
    protocol=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if case not in P10_SHA or protocol.is_symlink() or not protocol.is_file() or hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Reject('frozen original source identity mismatch')
    _,model,pr,epochs=admitted_case(protocol,case)
    b=model.group.base
    if (b.max_live,b.max_ever_born,b.max_births_per_epoch,b.site_count)!=(2,2,2,2) or len(epochs)!=2:
        raise Reject('different source population support')
    shapes=tuple((f(a),f(c),f(model.group.persistence[i])) for i,(a,c) in enumerate(model.group.beta_initial))
    if shapes!=((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8))):raise Reject('original source Beta changes')
    raw=sum(map(f,b.group_event_weights),Q(0))
    if raw!=Q(2**54+1,2**54):raise Reject('incorrect original source group row')
    pop0=Box.wrap(*_source_pop_first_bounds(b)[1]);lam=f(b.birth_rate);el,eu=exp_bounds(f(b.population_coupling))
    @lru_cache(None)
    def oldbox(a,c):
        return (((Q(a,grid),Q(a+1,grid)),(Q(c,grid),Q(c+1,grid))),)
    @lru_cache(None)
    def get_pos(field,a,c):return cell_sites(b,field,oldbox(a,c),False)
    @lru_cache(None)
    def emit0(field,a,c,s,e):return Box.wrap(*cell_epoch_emission(model,pr,epochs[0],get_pos(field,a,c)[1],(s,),(e,)))
    @lru_cache(None)
    def pop_event(s):
        ps=f(b.survival_by_site[s]);zl=1+lam+ps*lam*(el-1);zh=1+lam+ps*lam*(eu-1)
        if not 0<zl<=zh:raise Reject('invalid physical population denominator')
        return Box.wrap(ps/zh,ps/zl)
    @lru_cache(None)
    def late_likelihood(field,s0,e0,c0,c1):
        w=(((Q(c0,2),Q(c0+1,2)),(Q(c1,2),Q(c1+1,2))),)
        siteprob,gains=mixed_site_intervals(b,field,w,1,(s0,),False)
        signals={}
        for ss in siteprob:
            terms=tuple((extent_weight(model,ss,(t,),1,(e0,)),cell_epoch_emission(model,pr,epochs[1],gains,ss,(t,))) for t in (0,1))
            signals[ss]=(sum((weight*pair[0] for weight,pair in terms),Q(0)),sum((weight*pair[1] for weight,pair in terms),Q(0)))
        return Box.wrap(*bounded_expectation_by_site(siteprob,signals))
    @lru_cache(None)
    def child_table(field,s,e):return tuple(late_likelihood(field,s,e,c,d) for c,d in product((0,1),repeat=2))
    @lru_cache(None)
    def oldprob(a,c):
        a0=tuple(map(Q,axis_cell(0,grid,a,0)['birth_mass']));a1=tuple(map(Q,axis_cell(1,grid,c,0)['birth_mass']))
        return Box.wrap(*a0)*Box.wrap(*a1)
    @lru_cache(None)
    def child_probs(a,c):return axes_range(0,grid,a),axes_range(1,grid,c)
    pairs={};total=ZERO
    for f0,f1 in product((0,1),repeat=2):
        acc=ZERO
        for a,c in product(range(grid),repeat=2):
            p=oldprob(a,c)
            probs,_=get_pos(f0,a,c)
            ranges=child_probs(a,c)
            for s,e in product((0,1),repeat=2):
                start=p*Box.wrap(*probs[(s,)])*Box.wrap(f(model.extent_initial_by_site[s][e]))
                start=start*emit0(f0,a,c,s,e)*pop_event(s)
                child=direct_corner(child_table(f1,s,e),*ranges)
                acc=acc+(start*child)
        factor=Box.wrap(f(b.field_initial[f0])*f(b.field_transition[f0][f1])*raw*raw)
        v=pop0*factor*acc
        if v.lo<=0:raise Reject('zero or negative original field-pair evidence')
        pairs[f'{f0},{f1}']=v.fractions();total=total+v
    if len(pairs)!=4 or total.lo<=0:raise Reject('incomplete original event')
    return total.fractions(),pairs

def by_1024_vertices(masses,q):
    if len(masses)!=10 or len(q)!=3 or sum(q)!=1:raise Reject('incompatible source case posterior')
    best=(-Q(1),None,None)
    for corner in product((0,1),repeat=10):
        y=[v[z] for v,z in zip(masses,corner)];Z=sum(y,Q(0))
        if Z<=0:raise Reject('zero posterior evidence')
        for k in range(3):
            delta=abs(sum((x for x,c in zip(y,COUNTS) if c==k),Q(0))/Z-q[k])
            if delta>best[0]:best=(delta,k,corner)
    return best

def verify(root:Path,case:str,producer:dict):
    root=Path(root)
    if producer.get('schema')!='FFBBP_D24BT_PHASE11_SHARED_SURVIVOR_K1_COUNT1_V1' or producer.get('case')!=case or producer.get('claim')!='SOFT_ONLY':
        raise Reject('wrong producer science or source case')
    if producer.get('native_full_history_numeric_gate')!='NUMERIC_INCONCLUSIVE' or producer.get('inherited_exact_real_source_factor_lemmas_not_mechanized') is not True or producer.get('original_native_rounding_or_real_world_operational_claim') is not False:
        raise Reject('forged native / operational source claim')
    priorfile=root/'evidence/d24bt_phase10'/f'{case}.D24BT_PHASE10_CERT.json'
    if priorfile.is_symlink() or not priorfile.is_file() or hashlib.sha256(priorfile.read_bytes()).hexdigest()!=P10_SHA[case]:
        raise Reject('untrusted original Phase10 evidence')
    prior=json.loads(priorfile.read_bytes())
    if prior.get('claim')!='SOFT_ONLY' or prior.get('original_full_native_history_numeric_gate')!='NUMERIC_INCONCLUSIVE':raise Reject('untrusted Phase10 authority')
    raw,pairs=reference_calculation(root,case,producer['source_shared_survivor_calculation']['grid'])
    fresh=producer['source_shared_survivor_calculation']
    outer=(Q(fresh['mass_lower_exact']),Q(fresh['mass_upper_exact']))
    if not outer[0]<=raw[0]<=raw[1]<=outer[1]:raise Reject('independent 144-bit history outside producer 128-bit')
    for key,pair in pairs.items():
        v=fresh['original_field_pairs'].get(key)
        if v is None or not Q(v['lower_exact'])<=pair[0]<=pair[1]<=Q(v['upper_exact']):
            raise Reject('contradictory field pair: '+key)
    oldidx=6
    # Source ten-history intervals must be reconstructed from frozen Phase9 + Phase10 replacement.
    from ffbbp.d24bt_phase9_history_normalizer import original
    _,hist,q=original(root,case)
    masses=list(hist)
    masses[5]=tuple(map(Q,prior['intersection_history_interval']))
    old=masses[oldidx]
    new=(max(old[0],outer[0]),min(old[1],outer[1]))
    if tuple(map(Q,producer['intersected_mass_interval_exact']))!=new or new[0]<=0 or new[0]>new[1]:
        raise Reject('incorrect source intersection')
    masses[oldidx]=new
    actual,k,_=by_1024_vertices(masses,q)
    if str(actual)!=producer['new_source_conditional_count_TV_upper_exact']:
        raise Reject('1024-vertex normalized posterior disagreement')
    if not actual<Q(producer['prior_phase10_count_TV_upper_exact']):raise Reject('no new TV tightening')
    ceil=(actual.numerator*10**17+actual.denominator-1)//actual.denominator
    decimal=f'{ceil//10**17}.{ceil%10**17:017d}'
    if decimal!=producer['corrected_outward_17dp_TV_upper']:raise Reject('non-outward TV display')
    return {'schema':SCHEMA,'case':case,'claim':'SOFT_ONLY','classification':'PRIVATE',
        'independent_144bit_mass_enclosure_exact':list(map(str,raw)),
        'independent_field_pair_bounds_exact':{k:list(map(str,v)) for k,v in pairs.items()},
        'independent_mass_and_field_pairs_contained_in_producer':True,
        'exact_full_1024_ten_history_corners_verified':1024,
        'independent_count_TV_upper_exact':str(actual),
        'independent_active_count':k,'strict_outward_decimal_upper':decimal,
        'inherited_source_factor_lemmas_reproved':False,
        'native_SciPy_libm_IEEE_execution_qualified':False,
        'full_original_task_exit_or_operational_claim':False,
        'review_status':'PASS_SCOPED_ONLY'}
