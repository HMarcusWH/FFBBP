"""D24AX source-conditional k=2/s=2 tensor contraction over two survivor Betas.

PRIVATE / SOFT_ONLY.  The cached epoch-1 site/extent/sensor interval tensor
is independent of epoch-0 beta-cell identities.  Contract it with the two
survivors' *separate*, parent-dependent Beta child-half distributions, and
then sum exactly over original coupled source field, group, site, extent,
and survival-mask alternatives.  All additions/products are nonnegative.

Bounds are inherited analytic source-factor envelopes, not exact-real Python
instruction certification, real-world calibration or a continuous-W TV claim.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from ffbbp.d24aw_k2_one_survivor import (
    f, ordered, Refusal, CASES, PROTOCOL_SHA, CASE_SHAS, admitted_case,
    checked_json, _source_pop_first_bounds, quarter_parent_cells,
    quarter_parent_box, parent_joint_birth_mass,
    conditional_survivor_child_mass, birth_bits, cell_box,
    mixed_site_intervals, extent_weight, cell_epoch_emission,
    bounded_expectation_by_site, source_masks, source_group_weights,
)

PARENT_D24AW_SHA={
 'C06_B1_unavailable_unscheduled':'8e85202ae2c7b4370363f30eaf334813878e3cd4754c54da6fcd8cea4d6693ac',
 'C08_B1_shift_minus025':'f10d52eb41532315002593dc7799e494c62899772f3d516b89374a8494907de5',
}
HISTORY='2_births_two_survive_no_late'


def setup(protocol,case):
    p=Path(protocol)
    if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('protocol mismatch')
    if case not in CASES:raise Refusal('case not admitted')
    _,model,profile,epochs=admitted_case(p,case)
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):raise Refusal('cap mismatch')
    if tuple((f(a),f(b),f(model.group.persistence[i])) for i,(a,b) in enumerate(model.group.beta_initial)) != ((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8))):raise Refusal('Beta contract mismatch')
    return model,profile,epochs,base


def second_tensor(model,profile,epoch,base,f1:int,sites0:tuple,ext0:tuple,g1:bool):
    """16 nonnegative interval weights for the fixed source context.

    This tensor depends on the **child** Beta half-cells but *not* on the
    original parent Beta quarter index or earlier f0.  This is the key
    factorization; the parent-conditioned Beta contraction follows later.
    """
    if len(sites0)!=2 or len(ext0)!=2 or any(v not in (0,1) for v in sites0+ext0):raise Refusal('source state invalid')
    table=[]
    for childbits in birth_bits(2):
        sitep,gain=mixed_site_intervals(base,f1,cell_box(childbits),2,sites0,g1)
        evals={}
        for sites1 in sitep:
            lo=hi=Q(0)
            for ext1 in product((0,1),repeat=2):
                pext=extent_weight(model,sites1,ext1,2,ext0)
                e=cell_epoch_emission(model,profile,epoch,gain,sites1,ext1)
                lo+=pext*e[0];hi+=pext*e[1]
            evals[sites1]=ordered(lo,hi)
        v=bounded_expectation_by_site(sitep,evals)
        if not 0<v[0]<=v[1]:raise Refusal('invalid second factor bounds')
        table.append(v)
    if len(table)!=16:raise Refusal('missing child cell')
    return tuple(table)


def child_beta_contract(oldcodes,child_tensors):
    """Integrate *both* survivors; nonnegative exact interval contraction.

    `child_tensors`: tuple of 16 source likelihood intervals in `birth_bits(2)`
    order. Both survivor IDs persist, with no independent-newborn substitute.
    """
    if len(oldcodes)!=2 or len(child_tensors)!=16:raise Refusal('tensor shape mismatch')
    lo=hi=Q(0)
    for bits, (l,h) in zip(birth_bits(2),child_tensors):
        a,b=conditional_survivor_child_mass(oldcodes,bits,(0,1),0)
        if not 0<=a<=b or not 0<=l<=h:raise Refusal('negative child cell')
        lo+=a*l;hi+=b*h
    return lo,hi


def k2_two_survivor_tensor(protocol,case,root, *, quarter_axis0=True, status=None):
    model,profile,ep,base=setup(protocol,case)
    init=_source_pop_first_bounds(base)[2]
    gweights=tuple(f(x) for x in base.group_event_weights)
    ga,gb,gc=gweights;gt=ga+gb+gc
    groups=((False,ga+gb),(True,gc))
    if sum((v for _,v in groups),Q(0))!=gt:raise Refusal('initial group row mismatch')
    oldstates=tuple((codes,parent_joint_birth_mass(codes)) for codes in quarter_parent_cells(2))
    if len(oldstates)!=64:raise Refusal('parent partition incomplete')
    for codes,(lo,hi) in oldstates:
        if not 0<lo<=hi:raise Refusal('parent prior cell missing')
    tensor_cache={};first_site_cache={};first_emission_cache={};beta_cache={}
    def tensor(f1,sites0,ext0,g1):
        key=(f1,sites0,ext0,g1)
        if key not in tensor_cache:
            tensor_cache[key]=second_tensor(model,profile,ep[1],base,*key)
        return tensor_cache[key]
    def beta_contract(codes,f1,sites0,ext0,g1):
        key=(codes,f1,sites0,ext0,g1)
        if key not in beta_cache:
            beta_cache[key]=child_beta_contract(codes,tensor(f1,sites0,ext0,g1))
        return beta_cache[key]
    def first_site(f0,codes,g0):
        key=(f0,codes,g0)
        if key not in first_site_cache:
            from ffbbp.d24at_birth_cell_envelopes import cell_sites
            first_site_cache[key]=cell_sites(base,f0,quarter_parent_box(codes),g0)
        return first_site_cache[key]
    def first_like(f0,codes,g0,sites0,ext0):
        key=(f0,codes,g0,sites0,ext0)
        if key not in first_emission_cache:
            _,gain=first_site(f0,codes,g0)
            first_emission_cache[key]=cell_epoch_emission(model,profile,ep[0],gain,sites0,ext0)
        return first_emission_cache[key]
    fields={}; total_lo=total_hi=Q(0)
    for f0,f1 in product((0,1),repeat=2):
        subtotal_lo=subtotal_hi=Q(0)
        for codes,pold in oldstates:
            for g0,gweight in groups:
                sitep,_=first_site(f0,codes,g0)
                for sites0 in product((0,1),repeat=2):
                    psite=sitep[sites0]
                    for ext0 in product((0,1),repeat=2):
                        pext=f(model.extent_initial_by_site[sites0[0]][ext0[0]])*f(model.extent_initial_by_site[sites0[1]][ext0[1]])
                        emit=first_like(f0,codes,g0,sites0,ext0)
                        mask=source_masks(base,sites0,g0,2)
                        if len(mask)!=1 or mask[0][0]!=(0,1):raise Refusal('both survivor mask changed')
                        p_mask=mask[0][1]
                        child_lo=child_hi=Q(0)
                        for g1,g1weight in source_group_weights(base,g0,2):
                            a,b=beta_contract(codes,f1,sites0,ext0,g1)
                            child_lo+=g1weight*a;child_hi+=g1weight*b
                        common_lo=pold[0]*gweight*psite[0]*pext*emit[0]*p_mask[0]
                        common_hi=pold[1]*gweight*psite[1]*pext*emit[1]*p_mask[1]
                        subtotal_lo+=common_lo*child_lo
                        subtotal_hi+=common_hi*child_hi
        coeff=f(base.field_initial[f0])*f(base.field_transition[f0][f1])
        term_lo=coeff*init[0]*subtotal_lo
        term_hi=coeff*init[1]*subtotal_hi
        if not 0<term_lo<=term_hi:raise Refusal('invalid field pair')
        fields[f'{f0},{f1}']={'lo':str(term_lo),'hi':str(term_hi)}
        total_lo+=term_lo;total_hi+=term_hi
        if status:status(f0,f1,len(tensor_cache),len(beta_cache))
    if not 0<total_lo<=total_hi or len(fields)!=4:raise Refusal('invalid history interval')
    if len(tensor_cache)!=2*4*4*2:raise Refusal('incomplete finite second-state tensor')
    tensor_records=[{'f1':f1,'sites0':list(sites0),'ext0':list(ext0),'g1':g1,
       'values':[[str(lo),str(hi)] for lo,hi in tensor_cache[(f1,sites0,ext0,g1)]]}
       for f1,sites0,ext0,g1 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True))]
    tensor_digest=hashlib.sha256(json.dumps(tensor_records,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return {'tensor_sha256':tensor_digest, 'lower_exact':str(total_lo),'upper_exact':str(total_hi),'field_pairs':fields,
       'parent_cells':64,'child_half_cells':16,'shared_second_tensors':len(tensor_cache),
       'survivor_IDs':(0,1),'parent_conditional_beta_preserved':True,
       'site_extent_source_coupled':True}


def certify(protocol,case,root, *,status=None):
    if case not in CASES:raise Refusal('case mismatch')
    parent=checked_json(Path(root)/'evidence/d24aw_k2_one_survivor'/(case+'.D24AW_CERT.json'),PARENT_D24AW_SHA[case])
    fresh=k2_two_survivor_tensor(protocol,case,root,status=status)
    hist=[];details=[]
    for entry in parent['history_intervals']:
        l,u=Q(entry['lower_exact']),Q(entry['upper_exact'])
        if entry['history']==HISTORY:
            a,b=Q(fresh['lower_exact']),Q(fresh['upper_exact'])
            lo,hi=max(l,a),min(u,b)
            if not 0<lo<=hi:raise Refusal('incompatible two-survivor bound')
            details.append({'history':HISTORY,'old_lower':str(l),'old_upper':str(u),'raw_lower':str(a),'raw_upper':str(b),'lower':str(lo),'upper':str(hi),'strictly_improved':lo>l or hi<u,'field_pairs':fresh['field_pairs']})
        else:lo,hi=l,u
        hist.append({'history':entry['history'],'terminal_count':entry['terminal_count'],'lower_exact':str(lo),'upper_exact':str(hi)})
    if len(hist)!=10 or len(details)!=1:raise Refusal('missing original physical histories')
    zlo=max(Q(parent['continuous_evidence_lower_exact']),sum((Q(x['lower_exact']) for x in hist),Q(0)))
    zhi=min(Q(parent['continuous_evidence_upper_exact']),sum((Q(x['upper_exact']) for x in hist),Q(0)))
    if not 0<zlo<=zhi:raise Refusal('invalid continuous evidence')
    intervals=[]
    for n in range(3):
        yes=[h for h in hist if h['terminal_count']==n]
        no=[h for h in hist if h['terminal_count']!=n]
        a=sum((Q(h['lower_exact']) for h in yes),Q(0));b=sum((Q(h['upper_exact']) for h in yes),Q(0))
        c=sum((Q(h['lower_exact']) for h in no),Q(0));d=sum((Q(h['upper_exact']) for h in no),Q(0))
        intervals.append([max(a/(a+d),a/zhi),min(b/(b+c),b/zlo,Q(1))])
    for n in range(3):
        intervals[n][0]=max(intervals[n][0],1-sum((intervals[j][1] for j in range(3) if j!=n),Q(0)))
        intervals[n][1]=min(intervals[n][1],1-sum((intervals[j][0] for j in range(3) if j!=n),Q(0)))
        if not 0<=intervals[n][0]<=intervals[n][1]<=1:raise Refusal('posterior not feasible')
    q=[Q(z) for z in parent['finite_q2_count_posterior_exact']]
    if len(q)!=3 or sum(q)!=1:raise Refusal('invalid finite q2 law')
    tv=max(max(abs(q[n]-a),abs(q[n]-b)) for n,(a,b) in enumerate(intervals))
    old=Q(parent['D24AW_count_TV_upper_exact'])
    if tv>old:raise Refusal('worse terminal count bound after intersection')
    return {
      'schema':'FFBBP_D24AX_FACTORED_TWO_SURVIVOR_BETA_HISTORY_SCOPED_V1',
      'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case,
      'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case],
      'parent_D24AW_SHA256':PARENT_D24AW_SHA[case],
      'shared_second_epoch_tensors':fresh['shared_second_tensors'],
      'all_second_epoch_interval_tensors_sha256':fresh['tensor_sha256'],
      'two_survivor_history_refinement':details,
      'original_ten_histories_retained':True,'history_intervals':hist,
      'continuous_evidence_lower_exact':str(zlo),'continuous_evidence_upper_exact':str(zhi),
      'count_posterior_intervals':[{'count':n,'lo':str(a),'hi':str(b)} for n,(a,b) in enumerate(intervals)],
      'finite_q2_count_posterior_exact':[str(z) for z in q],
      'D24AW_count_TV_upper_exact':str(old),'D24AX_count_TV_upper_exact':str(tv),
      'high_fidelity_status':'NUMERIC_INCONCLUSIVE','one_percent_accuracy_proved':False,
      'continuous_atomic_full_W_TV_small_proved':False,
      'full_source_instruction_exact_real_DAG_proved':False,
      'new_original_backlog_task_acceptances':0,'real_world_operational_permission':False,
      'github_or_lean_used':False,
    }
