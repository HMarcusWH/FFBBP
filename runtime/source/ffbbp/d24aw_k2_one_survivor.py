"""D24AW k=2 survivor-history parent-axis0 quarter cells, SOURCE-CONDITIONAL.

Separate add-only audit over the original B017 C06/C08 case family. No
mutation to frozen D24AV/D24AU source. The two initial W axis0 coordinates
are quartered; each axis1 and each survivor child coordinate stays halved.
All physical site/extent, mask, and group branches remain coupled.
Only k2/s=1 is refined; k2/s=2 deliberately inherits D24AV after timeout.

The source-exact-real instruction DAG, full continuous-W TV, and high-fidelity
accuracy are NOT proved. Source intervals are inherited assumptions.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
import hashlib
from ffbbp.d24au_survivor_beta_cells import (
    f, ordered, exp_bounds, Refusal, _source_pop_first_bounds,
    CASES, PROTOCOL_SHA, CASE_SHAS, admitted_case, checked_json,
    mixed_site_intervals, extent_weight, bounded_expectation_by_site,
    birth_bits, cell_box, cell_epoch_emission
)
from ffbbp.d24av_survivor_parent_quarter import (
    quarter_parent_cells, quarter_parent_box, parent_joint_birth_mass,
    conditional_survivor_child_mass,
)
from ffbbp.d24as_field_site_envelope import bounded_expectation_by_site

D24AV_DIGESTS = {
    'C06_B1_unavailable_unscheduled':'5950ae7b2fad53c5747d6a0e3840573616ab821ccfd7e2c4a2357f8ccb29a5df',
    'C08_B1_shift_minus025':'9a7e4ddfe960b79cf6afc8e6b7497dae6ef05b0067c559496fc874e39670c5bb',
}
K2_CLASSES={
    '2_births_one_survive_no_late':1,
    '2_births_two_survive_no_late':2,
}


def source_masks(base,oldsites,oldtogether,s):
    """Exact source physical-event masks with outward rational e^gamma bounds.

    For k=2 and zero available late births, the source's coupled normalizer
    is 1-u*v+u*v*exp(gamma*(1+group)). We retain both identities for s=1.
    """
    if len(oldsites)!=2 or any(z not in (0,1) for z in oldsites) or type(oldtogether) is not bool or s not in (1,2):
        raise Refusal('unadmitted two-parent survival mask')
    u,v=tuple(f(base.survival_by_site[z]) for z in oldsites)
    if not 0<u<1 or not 0<v<1:raise Refusal('invalid site-conditioned survival probability')
    gl,gh=exp_bounds(f(base.population_coupling)*(1+int(oldtogether)))
    dl=1-u*v+u*v*gl;dh=1-u*v+u*v*gh
    if not 0<dl<=dh:raise Refusal('invalid source mask denominator')
    if s==1:
        ret=(((0,),ordered(u*(1-v)/dh,u*(1-v)/dl)),
             ((1,),ordered((1-u)*v/dh,(1-u)*v/dl)))
    else:
        ret=(((0,1),ordered(u*v*gl/dh,u*v*gh/dl)),)
    return ret


def source_group_weights(base,old_together,s):
    a,b,c=tuple(f(x) for x in base.group_event_weights)
    gt=a+b+c
    if min(a,b,c)<=0 or gt<=0:raise Refusal('invalid frozen group rows')
    if s==1:return ((False,gt),)
    if s==2:
        return ((False,b if old_together else a+b),
                (True,a+c if old_together else c))
    raise Refusal('invalid source survivor count')




def k2_one_survivor_quarter(protocol,case_id,source_dir):
    """The k2/s1 history mass enclosure, both initial quarter/half W cells.

    All sums are exact Fractions (from bit-preserved source float inputs and
    rigorously inherited rounded enclosing primitives). No point sampling.
    """
    if case_id not in CASES:raise Refusal('unrecognized frozen case')
    path=Path(protocol)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('protocol SHA mismatch')
    _,model,profile,epoch=admitted_case(path,case_id)
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):
        raise Refusal('frozen population cap changed')
    if tuple((f(a),f(b),f(model.group.persistence[j])) for j,(a,b) in enumerate(model.group.beta_initial)) != (
            (Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8))):
        raise Refusal('survivor Beta Markov source identity changed')
    init=_source_pop_first_bounds(base)[2]
    gt=sum((f(z) for z in base.group_event_weights),Q(0))
    a,b,c=tuple(f(x) for x in base.group_event_weights)
    group0=((False,a+b),(True,c))
    if sum((z for _,z in group0),Q(0))!=gt:raise Refusal('bad group first epoch')

    # These source-derived functions use the same output enclosures as the
    # previous D24AU theorem, but narrower W0 cell domains.
    @lru_cache(maxsize=None)
    def first_sites(f0,oldcodes,together):
        from ffbbp.d24at_birth_cell_envelopes import cell_sites
        return cell_sites(base,f0,quarter_parent_box(oldcodes),together)

    @lru_cache(maxsize=None)
    def first_like(f0,oldcodes,together,sites,extents):
        _,gains=first_sites(f0,oldcodes,together)
        return cell_epoch_emission(model,profile,epoch[0],gains,sites,extents)

    @lru_cache(maxsize=None)
    def second_like(f1,youngbits,old_sites,old_ext,g1):
        num=len(youngbits)//2
        box=cell_box(youngbits)
        sitep,gain=mixed_site_intervals(base,f1,box,num,old_sites,g1)
        evals={}
        for sites1 in sitep:
            lo=hi=Q(0)
            for ext1 in product((0,1),repeat=num):
                pext=extent_weight(model,sites1,ext1,num,old_ext)
                v=cell_epoch_emission(model,profile,epoch[1],gain,sites1,ext1)
                lo+=pext*v[0];hi+=pext*v[1]
            evals[sites1]=ordered(lo,hi)
        return bounded_expectation_by_site(sitep,evals)

    oldstates=[]
    for codes in quarter_parent_cells(2):
        oldstates.append((codes,parent_joint_birth_mass(codes)))
    if len(oldstates)!=64 or any(not 0<p[0]<=p[1] for _,p in oldstates):
        raise Refusal('missing parent quarter cells')
    answer={}
    # k2/s1 only. The uncompleted two-survivor calculation is not admitted.
    for name,s in K2_CLASSES.items():
        if s!=1:continue  # two-survivor quarter enumeration remains OPEN
        field_results={};total_lo=total_hi=Q(0)
        for f0,f1 in product((0,1),repeat=2):
            qfield=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*init[0]
            qfield_hi=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*init[1]
            subtotal_lo=subtotal_hi=Q(0)
            for oldcodes,pold in oldstates:
                for g0,g0weight in group0:
                    sitep,_=first_sites(f0,oldcodes,g0)
                    for sites0 in product((0,1),repeat=2):
                        prob_site=sitep[sites0]
                        mask_rows=source_masks(base,sites0,g0,s)
                        for ext0 in product((0,1),repeat=2):
                            pext=f(model.extent_initial_by_site[sites0[0]][ext0[0]])*f(model.extent_initial_by_site[sites0[1]][ext0[1]])
                            emit0=first_like(f0,oldcodes,g0,sites0,ext0)
                            common_lo=pold[0]*g0weight*prob_site[0]*pext*emit0[0]
                            common_hi=pold[1]*g0weight*prob_site[1]*pext*emit0[1]
                            for survivor_ids,pmask in mask_rows:
                                prev_sites=tuple(sites0[i] for i in survivor_ids)
                                prev_ext=tuple(ext0[i] for i in survivor_ids)
                                for youngbits in birth_bits(s):
                                    child=conditional_survivor_child_mass(oldcodes,youngbits,survivor_ids,0)
                                    sum_l=sum_h=Q(0)
                                    for g1,g1weight in source_group_weights(base,g0,s):
                                        l,h=second_like(f1,youngbits,prev_sites,prev_ext,g1)
                                        sum_l+=g1weight*l;sum_h+=g1weight*h
                                    subtotal_lo+=common_lo*pmask[0]*child[0]*sum_l
                                    subtotal_hi+=common_hi*pmask[1]*child[1]*sum_h
            vl=qfield*subtotal_lo;vh=qfield_hi*subtotal_hi
            if not 0<vl<=vh:raise Refusal('nonpositive history field pair evidence')
            field_results[f'{f0},{f1}']={'lo':str(vl),'hi':str(vh)}
            total_lo+=vl;total_hi+=vh
        if not 0<total_lo<=total_hi:raise Refusal('nonpositive k2 history evidence')
        answer[name]={
            'lower_exact':str(total_lo),'upper_exact':str(total_hi),
            'field_pair_terms':field_results,
            'initial_parent_weight_quarter_cells':64,
            'survival_mask_identifiers_retained':True,
            'source_parent_site_extent_group_coupled':True,
            'child_survivor_Beta_Markov_not_independent_birth':True,
        }
    return answer


def certify(protocol,case_id,source_dir):
    if case_id not in CASES:raise Refusal('case not frozen')
    root=Path(source_dir)
    parent=checked_json(root/'evidence/d24av_parent_quarter'/(case_id+'.D24AV_CERT.json'),D24AV_DIGESTS[case_id])
    new=k2_one_survivor_quarter(protocol,case_id,source_dir)
    if set(new)!={'2_births_one_survive_no_late'}:raise Refusal('k2 one-survivor history missing')
    details={};hist=[];count_improved=0
    for h in parent['history_intervals']:
        name=h['history'];old_lo,old_hi=Q(h['lower_exact']),Q(h['upper_exact'])
        fresh=new.get(name)
        if fresh:
            nl,nu=Q(fresh['lower_exact']),Q(fresh['upper_exact'])
            lo,hi=max(old_lo,nl),min(old_hi,nu)
            if not 0<lo<=hi:raise Refusal('new k2 interval incompatible with inherited model')
            improved=(lo>old_lo or hi<old_hi);count_improved+=int(improved)
            details[name]={
                'prior_lower_exact':str(old_lo),'prior_upper_exact':str(old_hi),
                'quarter_raw_lower_exact':str(nl),'quarter_raw_upper_exact':str(nu),
                'lower_exact':str(lo),'upper_exact':str(hi),
                'field_pairs':fresh['field_pair_terms'],'strictly_improved':improved,
                'parent_quarter_states':64,'source_mask_and_group_maintained':True,
            }
        else:lo,hi=old_lo,old_hi
        hist.append({'history':name,'terminal_count':h['terminal_count'],
                     'lower_exact':str(lo),'upper_exact':str(hi),'k2_parent_quarter_checked':bool(fresh)})
    if len(hist)!=10 or len(details)!=1:raise Refusal('original ten histories lost')
    zlo=max(Q(parent['continuous_evidence_lower_exact']),sum((Q(x['lower_exact']) for x in hist),Q(0)))
    zhi=min(Q(parent['continuous_evidence_upper_exact']),sum((Q(x['upper_exact']) for x in hist),Q(0)))
    if not 0<zlo<=zhi:raise Refusal('nonpositive evidence normalization')
    post=[]
    for n in range(3):
        yes=[h for h in hist if h['terminal_count']==n]
        no=[h for h in hist if h['terminal_count']!=n]
        a=sum((Q(h['lower_exact']) for h in yes),Q(0));b=sum((Q(h['upper_exact']) for h in yes),Q(0))
        c=sum((Q(h['lower_exact']) for h in no),Q(0));d=sum((Q(h['upper_exact']) for h in no),Q(0))
        post.append([max(a/(a+d),a/zhi),min(b/(b+c),b/zlo,Q(1))])
    for n in range(3):
        post[n][0]=max(post[n][0],1-sum((post[j][1] for j in range(3) if j!=n),Q(0)))
        post[n][1]=min(post[n][1],1-sum((post[j][0] for j in range(3) if j!=n),Q(0)))
        if not 0<=post[n][0]<=post[n][1]<=1:raise Refusal('invalid posterior interval')
    q=[Q(z) for z in parent['finite_q2_count_posterior_exact']]
    if sum(q)!=1 or len(q)!=3:raise Refusal('reference q2 count not normalized')
    tv=max(max(abs(q[n]-lo),abs(q[n]-hi)) for n,(lo,hi) in enumerate(post))
    old=Q(parent['D24AV_count_TV_upper_exact'])
    if tv>old:raise Refusal('k2 refinement worsened previous bound')
    return {
        'schema':'FFBBP_D24AW_K2_ONE_SURVIVOR_PARENT_AXIS0_QUARTER_SCOPED_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case_id,
        'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case_id],
        'parent_D24AV_certificate_sha256':D24AV_DIGESTS[case_id],
        'initial_parent_weight_cells_per_pair':64,
        'k2_history_count':1,'k2_two_survivor_refinement_status':'OPEN_NOT_EXECUTED',
        'ten_original_histories_retained':True,
        'dependent_beta_survivor_identity_preserved':True,
        'original_population_group_site_extent_dependencies_preserved':True,
        'k2_history_details':details,
        'strictly_tightened_k2_histories':count_improved,
        'history_intervals':hist,
        'continuous_evidence_lower_exact':str(zlo),
        'continuous_evidence_upper_exact':str(zhi),
        'count_posterior_intervals':[{'count':n,'lo':str(lo),'hi':str(hi)} for n,(lo,hi) in enumerate(post)],
        'finite_q2_count_posterior_exact':[str(x) for x in q],
        'D24AV_count_TV_upper_exact':str(old),
        'D24AW_count_TV_upper_exact':str(tv),
        'D24AW_TV_outward_12dp':str(Q(-((-tv.numerator*10**12)//tv.denominator),10**12)),
        'high_fidelity_status':'NUMERIC_INCONCLUSIVE',
        'one_percent_terminal_count_accuracy_proved':False,
        'full_source_instruction_exact_real_DAG_certified':False,
        'continuous_vs_atomic_W_full_TV_bounded_small':False,
        'real_world_calibration_or_operational_authorization':False,
        'B001_B068_new_full_task_acceptances':0,
        'GitHub_or_Lean_used':False,
    }
