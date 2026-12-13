"""D24BF: source-conditional W-free count-2 refinement, PRIVATE/SOFT_ONLY.

Scope is the original B017 history ``1_births_survive_1_late`` only.
The t=0 survivor Beta(2,2) axis-0 parent is split into sixteenths;
axis 1 and both entities' t=1 axes are still half intervals. The true
Markov survivor W1|W0 is *enclosed* using the enclosing eighth cell's
MLR endpoints, not replaced by an independent newborn. This is a
conservative, not an exact sixteenth conditional-beta probability.

The new mathematical step also replaces a loose second-group min/max by
exact source group-event weights (separate STAY vs pair MERGE, when an
old singleton survives and one newborn arrives). All parent sites,
extents, survival+birth event normalizers, field pairs and shared sensor
nuisances use the inherited source interval primitives unchanged.

Source-factor exact-real instruction-level verification and full
continuous-W TV remain unproved. No real-world evidence permissions.
"""
from __future__ import annotations
import hashlib
import json
from functools import lru_cache
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

from ffbbp.d24be_eighth_parent import (conditional_axis0_eighth, cell_sites, cell_box)
from ffbbp.d24av_survivor_parent_quarter import (
    f, Refusal, PROTOCOL_SHA, CASE_SHAS, CASES, admitted_case,
    _source_pop_first_bounds, exp_bounds, conditional_survivor_cell_mass,
    birth_cell_mass, cell_epoch_emission, mixed_site_intervals,
    extent_weight, bounded_expectation_by_site,
)

TARGET='1_births_survive_1_late'
PARENT_CERT_SHA256={
    'C06_B1_unavailable_unscheduled':'c7b8c7cc1bc003aaf79e2307b5b3fd35132476b9d8f9397867d53f8c1efff8b5',
    'C08_B1_shift_minus025':'be32e01c39f8b8744b7f2cb0a880271fac173f900d46236391e1a8480b6765c9',
}
COUNT={
 '0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
 '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
 '1_births_survive_1_late':2,'1_births_survive_no_late':1,
 '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
 '2_births_two_survive_no_late':2,
}
N_PARENTS=16


def birth_sixteenth_mass(cell:int)->Q:
    if type(cell) is not int or not 0<=cell<N_PARENTS:
        raise Refusal('unsupported parent sixteenth')
    a=Q(cell,16);b=Q(cell+1,16)
    cdf=lambda x:3*x*x-2*x*x*x # exact Beta(2,2) CDF
    return cdf(b)-cdf(a)


def source_parent_box(c0:int,c1:int):
    if type(c0)!=int or type(c1)!=int or not (0<=c0<16 and 0<=c1<2):
        raise Refusal('invalid frozen sixteenth/half parents')
    return (((Q(c0,16),Q(c0+1,16)),(Q(c1,2),Q(c1+1,2))),)


def conservative_child_mass(c0:int,c1:int,childbits:tuple):
    """The subcell is contained in eighth floor(c0/2); source MLR encloses W1."""
    if type(childbits) is not tuple or len(childbits)!=4 or any(type(v) is not int or v not in (0,1) for v in childbits):
        raise Refusal('unadmitted child cell')
    c8=c0//2
    if not 0<=c8<8 or c1 not in (0,1):raise Refusal('wrong child-parent binding')
    surv0=conditional_axis0_eighth(c8,childbits[0])
    surv1=conditional_survivor_cell_mass(1,c1,childbits[1])
    newborn0=birth_cell_mass(0,childbits[2])
    newborn1=birth_cell_mass(1,childbits[3])
    return (surv0[0]*surv1[0]*newborn0[0]*newborn1[0],
            surv0[1]*surv1[1]*newborn0[1]*newborn1[1])


def source_integral(protocol:Path,case_id:str):
    """Positive exact-Fraction interval for the specified complete history only."""
    protocol=Path(protocol)
    if (case_id not in CASES or not protocol.is_file() or protocol.is_symlink()
            or hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA):
        raise Refusal('frozen observation/protocol mismatch')
    _,m,p,epochs=admitted_case(protocol,case_id)
    base=m.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):
        raise Refusal('frozen population support altered')
    shapes=tuple((f(a),f(b),f(m.group.persistence[i]))
                 for i,(a,b) in enumerate(m.group.beta_initial))
    if shapes!=((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8))):
        raise Refusal('frozen W0/W1 beta law altered')
    a,b,c=tuple(f(v) for v in base.group_event_weights)
    gt=a+b+c
    if min(a,b,c)<=0:raise Refusal('group source probability invalid')
    # For one surviving singleton and one newborn, source group kernel is:
    # separate STAY weight a+b; merged MERGE weight c; total gt.
    # We retain unnormalized raw weights; the same source step contributes
    # 1/gt in its probability, cancelled by the prior source normalization.
    groups=((False,a+b),(True,c))
    if sum((v for _,v in groups),Q(0))!=gt:raise Refusal('group transition not normalized')
    init=_source_pop_first_bounds(base)[1]
    lam=f(base.birth_rate);gamma=f(base.population_coupling)
    gl,gh=exp_bounds(gamma)
    @lru_cache(None)
    def event(s0):
        s=f(base.survival_by_site[s0])
        den_l=1+lam+s*lam*(gl-1)
        den_u=1+lam+s*lam*(gh-1)
        if not 0<den_l<=den_u:raise Refusal('survival/birth denominator')
        return s*lam*gl/den_u,s*lam*gh/den_l
    @lru_cache(None)
    def first_site(f0,c0,c1):
        return cell_sites(base,f0,source_parent_box(c0,c1),False)
    @lru_cache(None)
    def first_like(f0,c0,c1,s0,e0):
        _,gain=first_site(f0,c0,c1)
        return cell_epoch_emission(m,p,epochs[0],gain,(s0,),(e0,))
    @lru_cache(None)
    def second_like(f1,young,s0,e0,g1):
        pos,response=mixed_site_intervals(base,f1,cell_box(young),1,(s0,),g1)
        weighted={}
        for sites1 in pos:
            l=u=Q(0)
            for ext1 in product((0,1),repeat=2):
                w=extent_weight(m,sites1,ext1,1,(e0,))
                y=cell_epoch_emission(m,p,epochs[1],response,sites1,ext1)
                l+=w*y[0];u+=w*y[1]
            weighted[sites1]=(l,u)
        return bounded_expectation_by_site(pos,weighted)
    @lru_cache(None)
    def next_conditional(f1,c0,c1,s0,e0):
        lo=hi=Q(0)
        for young in product((0,1),repeat=4):
            x=conservative_child_mass(c0,c1,young)
            for g1,gweight in groups:
                y=second_like(f1,young,s0,e0,g1)
                lo+=x[0]*gweight*y[0]
                hi+=x[1]*gweight*y[1]
        return lo,hi
    fields={};global_lo=global_hi=Q(0)
    for f0,f1 in product((0,1),repeat=2):
        subtotal_lo=subtotal_hi=Q(0)
        for c0,c1 in product(range(16),range(2)):
            pw=birth_sixteenth_mass(c0)
            axis1=birth_cell_mass(1,c1)
            pos,_=first_site(f0,c0,c1)
            for s0,e0 in product((0,1),repeat=2):
                pe=f(m.extent_initial_by_site[s0][e0])
                em=first_like(f0,c0,c1,s0,e0)
                ev=event(s0)
                nl,nu=next_conditional(f1,c0,c1,s0,e0)
                ps=pos[(s0,)]
                subtotal_lo+=pw*axis1[0]*ps[0]*pe*em[0]*ev[0]*nl
                subtotal_hi+=pw*axis1[1]*ps[1]*pe*em[1]*ev[1]*nu
        cf=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gt
        l=cf*init[0]*subtotal_lo
        u=cf*init[1]*subtotal_hi
        if not 0<l<=u:raise Refusal('invalid positive field-pair mass')
        fields[f'{f0},{f1}']={'lower_exact':str(l),'upper_exact':str(u)}
        global_lo+=l;global_hi+=u
    if len(fields)!=4 or not 0<global_lo<=global_hi:
        raise Refusal('missing field pairs')
    return {'lower_exact':str(global_lo),'upper_exact':str(global_hi),
            'field_pair_terms':fields,
            'parent_axis0_sixteenths':16,'parent_axis1_halves':2,
            'survivor_CDF_enclosure_parent_eighths':8,
            'group_STAY_and_MERGE_raw_weights':[str(a+b),str(c)],
            'source_likelihood_and_group_dependencies_retained':True}


def load_parent(root:Path,case_id:str):
    if case_id not in PARENT_CERT_SHA256:raise Refusal('unsupported frozen source case')
    p=Path(root)/'evidence/d24be_eighth_beta'/f'{case_id}.D24BE_CERT.json'
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=PARENT_CERT_SHA256[case_id]:
        raise Refusal('D24BE certificate source mismatch')
    old=json.loads(p.read_bytes())
    if old.get('case_id')!=case_id or old.get('claim')!='SOFT_ONLY' or old.get('classification')!='PRIVATE':
        raise Refusal('inherited claim or case mismatch')
    if old.get('new_TV_upper_exact') is None or old.get('full_B001_B068_new_acceptances')!=0:
        raise Refusal('inherited claim exceeds source scope')
    return old


def certify(root:Path,case_id:str):
    root=Path(root)
    prev=load_parent(root,case_id)
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    fresh=source_integral(proto,case_id)
    histories=[];change=[]
    for entry in prev['history_intervals']:
        name=entry['history']
        if name not in COUNT or entry['terminal_count']!=COUNT[name]:
            raise Refusal('history changed')
        if name==TARGET:
            old_l=Q(entry['lower_exact']);old_u=Q(entry['upper_exact'])
            raw_l=Q(fresh['lower_exact']);raw_u=Q(fresh['upper_exact'])
            l=max(old_l,raw_l);u=min(old_u,raw_u)
            if not 0<l<=u:raise Refusal('contradictory source enclosures')
            change.append({'history':name,'old_lower_exact':str(old_l),'old_upper_exact':str(old_u),
                           'new_raw_lower_exact':str(raw_l),'new_raw_upper_exact':str(raw_u),
                           'intersection_lower_exact':str(l),'intersection_upper_exact':str(u),
                           'strict_upper_improvement':u<old_u})
            histories.append({**entry,'lower_exact':str(l),'upper_exact':str(u)})
        else:
            histories.append(entry.copy())
    if len(histories)!=10 or len(change)!=1 or len({x['history'] for x in histories})!=10:
        raise Refusal('missing ten-history coverage')
    q=tuple(Q(v) for v in prev['finite_q2_count_posterior_exact'])
    if len(q)!=3 or any(v<0 for v in q) or sum(q)!=1:
        raise Refusal('finite q2 reference changed')
    lows=[sum((Q(x['lower_exact']) for x in histories if x['terminal_count']==i),Q(0)) for i in range(3)]
    highs=[sum((Q(x['upper_exact']) for x in histories if x['terminal_count']==i),Q(0)) for i in range(3)]
    if min(lows)<=0 or sum(lows)>sum(highs):raise Refusal('positive evidence floor missing')
    possibilities=[]
    for k in range(3):
        low=lows[k]/(lows[k]+sum(highs[j] for j in range(3) if j!=k))
        high=highs[k]/(highs[k]+sum(lows[j] for j in range(3) if j!=k))
        possibilities.extend(((abs(q[k]-low),k,'LOWER'),(abs(q[k]-high),k,'UPPER')))
    tv,k,endpoint=max(possibilities,key=lambda x:x[0])
    old_tv=Q(prev['new_TV_upper_exact'])
    if tv>old_tv or not change[0]['strict_upper_improvement']:
        raise Refusal('source-conditional count-2 upper must improve')
    return {'schema':'FFBBP_D24BF_ORIGINAL_K1_LATE_BIRTH_COUNT2_SIXTEENTH_V1',
      'case_id':case_id,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'parent_D24BE_SHA256':PARENT_CERT_SHA256[case_id],
      'case_sha256':CASE_SHAS[case_id],'protocol_sha256':PROTOCOL_SHA,
      'new_source_history':fresh,'source_history_intersection':change[0],
      'history_intervals':histories,'finite_q2_count_posterior_exact':[str(v) for v in q],
      'count_TV_previous_upper_exact':str(old_tv),'count_TV_new_upper_exact':str(tv),
      'count_TV_upper_strictly_improved':tv<old_tv,
      'active_count':k,'active_endpoint':endpoint,
      'total_evidence_lower_exact':str(sum(lows)),'total_evidence_upper_exact':str(sum(highs)),
      'full_source_exact_real_instruction_DAG_proved':False,
      'continuous_atomic_W_full_TV_small_proved':False,
      'one_percent_or_high_fidelity_accuracy_proved':False,
      'native_HGCO_full_runtime_qualified':False,
      'external_source_rights_clock_and_authenticity_qualified':False,
      'real_world_identity_causality_or_operational_actions_allowed':False,
      'original_B001_B068_new_full_acceptances':0,
      'github_or_lean_used':False}
