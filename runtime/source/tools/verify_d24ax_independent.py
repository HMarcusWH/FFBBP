"""Separate D24AX certificate review, no producer import.

Checks all 1024 epoch-1 likelihood interval tensor entries by an independently
structured loop, and independently recomputes history/evidence/posterior
algebra, source population normalization and conditional Beta-cell mass
coverage. Does not independently prove inherited Gaussian/Janossy/exponential
factor primitives or physical observation accuracy.
"""
from __future__ import annotations
import hashlib,json
from functools import lru_cache
from pathlib import Path
from itertools import product
from fractions import Fraction as Q
from ffbbp.d24aw_k2_one_survivor import (
   f,ordered,Refusal,CASES,PROTOCOL_SHA,CASE_SHAS,admitted_case,checked_json,
   quarter_parent_cells,quarter_parent_box,parent_joint_birth_mass,
   conditional_survivor_child_mass,source_masks,source_group_weights,
   mixed_site_intervals,cell_box,cell_epoch_emission,extent_weight,
   bounded_expectation_by_site,birth_bits,_source_pop_first_bounds,exp_bounds,
)

PARENT_SHA={
 'C06_B1_unavailable_unscheduled':'8e85202ae2c7b4370363f30eaf334813878e3cd4754c54da6fcd8cea4d6693ac',
 'C08_B1_shift_minus025':'f10d52eb41532315002593dc7799e494c62899772f3d516b89374a8494907de5'
}
TARGET='2_births_two_survive_no_late'
ALLOWED_KEYS={'schema','classification','claim','case_id','protocol_sha256','case_sha256',
 'parent_D24AW_SHA256','shared_second_epoch_tensors','all_second_epoch_interval_tensors_sha256',
 'two_survivor_history_refinement','original_ten_histories_retained','history_intervals',
 'continuous_evidence_lower_exact','continuous_evidence_upper_exact',
 'count_posterior_intervals','finite_q2_count_posterior_exact',
 'D24AW_count_TV_upper_exact','D24AX_count_TV_upper_exact','high_fidelity_status',
 'one_percent_accuracy_proved','continuous_atomic_full_W_TV_small_proved',
 'full_source_instruction_exact_real_DAG_proved','new_original_backlog_task_acceptances',
 'real_world_operational_permission','github_or_lean_used'}


def audit_source_state(model,case):
    b=model.group.base
    a,c,d=(f(x) for x in b.group_event_weights)
    if min(a,c,d)<=0 or a+c+d<=0:raise Refusal('invalid group law')
    from ffbbp.d24aw_k2_one_survivor import exp_bounds
    for grp in (False,True):
      g=sum((weight for _,weight in source_group_weights(b,grp,2)),Q(0))
      if g!=a+c+d:raise Refusal('group row sum mismatch')
      for sites in product((0,1),repeat=2):
        u,v=[f(b.survival_by_site[s]) for s in sites]
        ee=exp_bounds(f(b.population_coupling)*(1+int(grp)))
        denlo=1-u*v+u*v*ee[0]; denhi=1-u*v+u*v*ee[1]
        if not 0<denlo<=denhi:raise Refusal('invalid event denominator')
        lows=[(1-u)*(1-v)/denhi,u*(1-v)/denhi,(1-u)*v/denhi,u*v*ee[0]/denhi]
        highs=[(1-u)*(1-v)/denlo,u*(1-v)/denlo,(1-u)*v/denlo,u*v*ee[1]/denlo]
        if not sum(lows)<=1<=sum(highs):raise Refusal('source population mask row incomplete')
        both=source_masks(b,sites,grp,2)[0]
        if both[0]!=(0,1) or both[1][0]>u*v*ee[0]/denhi or both[1][1]<u*v*ee[1]/denlo:raise Refusal('source both mask changed')
    cells=tuple(quarter_parent_cells(2))
    if len(cells)!=64 or len(set(cells))!=64:raise Refusal('parent beta grid not exhaustive')
    oldpriors=[parent_joint_birth_mass(c) for c in cells]
    if not 0<sum(x[0] for x in oldpriors)<=1<=sum(x[1] for x in oldpriors):raise Refusal('initial beta mass row inconsistent')
    for codes in cells:
      mass=[conditional_survivor_child_mass(codes,bits,(0,1),0) for bits in birth_bits(2)]
      if not sum(x[0] for x in mass)<=1<=sum(x[1] for x in mass):raise Refusal('joint conditional beta mass not stochastic')


def second_tensor_hash(model,profile,epoch):
    b=model.group.base
    records=[];lookup={}
    for f1,sites0,ext0,g1 in product((0,1),product((0,1),repeat=2),product((0,1),repeat=2),(False,True)):
      vals=[]
      for bits in birth_bits(2):
        spatial,gains=mixed_site_intervals(b,f1,cell_box(bits),2,sites0,g1)
        emitted={}
        for sites1 in product((0,1),repeat=2):
          lower=upper=Q(0)
          for ext1 in product((0,1),repeat=2):
            w=extent_weight(model,sites1,ext1,2,ext0)
            l,h=cell_epoch_emission(model,profile,epoch,gains,sites1,ext1)
            lower+=w*l;upper+=w*h
          emitted[sites1]=ordered(lower,upper)
        # Source spatial simplex correlations handled by the *inherited*
        # bounded expectation primitive, as in D24AS. No independence claim.
        lo,hi=bounded_expectation_by_site(spatial,emitted)
        if not 0<lo<=hi:raise Refusal('nonpositive second likelihood')
        vals.append([str(lo),str(hi)])
      records.append({'f1':f1,'sites0':list(sites0),'ext0':list(ext0),'g1':g1,'values':vals})
      lookup[(f1,sites0,ext0,g1)]=tuple((Q(a),Q(b)) for a,b in vals)
    if len(records)!=64 or any(len(z['values'])!=16 for z in records):raise Refusal('missing second-stage tensor')
    digest=hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    return digest,64,1024,lookup


def independent_field_pairs(model,profile,ep,likelihood_table):
    """Full independent reassembly of four k2/two-survivor field pairs.

    Uses a separate source-event denominator, reordered Beta-cell contraction
    and new memoization keyed by *parent* cells and child tensor context. Not
    imported from the D24AX producer. Its inherited spatial/Janossy and
    directed exponential primitives remain source-conditional premises.
    """
    from ffbbp.d24at_birth_cell_envelopes import cell_sites
    b=model.group.base
    a,g,c=[f(x) for x in b.group_event_weights]
    group0=((False,a+g),(True,c))
    prior=_source_pop_first_bounds(b)[2]
    @lru_cache(maxsize=None)
    def site0(f0,codes,together):
      return cell_sites(b,f0,quarter_parent_box(codes),together)
    @lru_cache(maxsize=None)
    def obs0(f0,codes,together,sites,ext):
      return cell_epoch_emission(model,profile,ep[0],site0(f0,codes,together)[1],sites,ext)
    @lru_cache(maxsize=None)
    def beta_contraction(codes,f1,sites,ext,together):
      table=likelihood_table[(f1,sites,ext,together)]
      l=h=Q(0)
      # Explicit four-coordinate conditional Beta-product; unlike the
      # producer's nested function this builds every parent-child cell once.
      for bits,(v0,v1) in zip(birth_bits(2),table):
        p=conditional_survivor_child_mass(codes,bits,(0,1),0)
        l+=v0*p[0];h+=v1*p[1]
      return l,h
    result={}
    for f0,f1 in product((0,1),repeat=2):
      total_l=total_h=Q(0)
      for g0,gw in group0:
        nextgroups=((False,g if g0 else a+g),(True,a+c if g0 else c))
        for codes in quarter_parent_cells(2):
          priorw=parent_joint_birth_mass(codes)
          probs,_=site0(f0,codes,g0)
          for sites in product((0,1),repeat=2):
            px,py=(f(b.survival_by_site[s]) for s in sites)
            el,eh=exp_bounds(f(b.population_coupling)*(1+int(g0)))
            d0=1-px*py+px*py*el
            d1=1-px*py+px*py*eh
            bothlo,bothhi=ordered(px*py*el/d1,px*py*eh/d0)
            for ext in product((0,1),repeat=2):
              e0=obs0(f0,codes,g0,sites,ext)
              w0=f(model.extent_initial_by_site[sites[0]][ext[0]])*f(model.extent_initial_by_site[sites[1]][ext[1]])
              common_l=priorw[0]*gw*probs[sites][0]*w0*e0[0]*bothlo
              common_h=priorw[1]*gw*probs[sites][1]*w0*e0[1]*bothhi
              ylo=yhi=Q(0)
              for g1,weight in nextgroups:
                v0,v1=beta_contraction(codes,f1,sites,ext,g1)
                ylo+=weight*v0;yhi+=weight*v1
              total_l+=common_l*ylo
              total_h+=common_h*yhi
      weight=f(b.field_initial[f0])*f(b.field_transition[f0][f1])
      result[f'{f0},{f1}']=(total_l*weight*prior[0],total_h*weight*prior[1])
    return result


def review(cert,protocol,root):
    if type(cert)!=dict or set(cert)!=ALLOWED_KEYS:raise Refusal('certificate fields are missing or forged')
    case=cert['case_id'];protocol=Path(protocol);root=Path(root)
    if case not in CASES or cert['schema']!='FFBBP_D24AX_FACTORED_TWO_SURVIVOR_BETA_HISTORY_SCOPED_V1':raise Refusal('target mismatch')
    if hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA or cert['protocol_sha256']!=PROTOCOL_SHA or cert['case_sha256']!=CASE_SHAS[case]:raise Refusal('source protocol/observation mismatch')
    if cert['claim']!='SOFT_ONLY' or cert['classification']!='PRIVATE' or cert['high_fidelity_status']!='NUMERIC_INCONCLUSIVE':raise Refusal('claim ceiling violated')
    for flag in ('one_percent_accuracy_proved','continuous_atomic_full_W_TV_small_proved','full_source_instruction_exact_real_DAG_proved','real_world_operational_permission','github_or_lean_used'):
      if cert[flag] is not False:raise Refusal('forged strong claim '+flag)
    if type(cert['new_original_backlog_task_acceptances']) is not int or cert['new_original_backlog_task_acceptances']!=0:raise Refusal('forged backlog status')
    if cert['parent_D24AW_SHA256']!=PARENT_SHA[case] or cert['shared_second_epoch_tensors']!=64:raise Refusal('missing parent or tensor domain')
    parent=checked_json(root/'evidence/d24aw_k2_one_survivor'/(case+'.D24AW_CERT.json'),PARENT_SHA[case])
    model,profile,ep=admitted_case(protocol,case)[1:]
    if tuple((f(a),f(b),f(model.group.persistence[i])) for i,(a,b) in enumerate(model.group.beta_initial)) != ((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8))):raise Refusal('parent Beta parameters mismatch')
    audit_source_state(model,case)
    digest,ntensor,nvalues,lookup=second_tensor_hash(model,profile,ep[1])
    if digest!=cert['all_second_epoch_interval_tensors_sha256']:raise Refusal('second tensor differs from source')
    detail=cert['two_survivor_history_refinement']
    if len(detail)!=1 or detail[0]['history']!=TARGET:raise Refusal('wrong history')
    old={h['history']:h for h in parent['history_intervals']}
    novel={h['history']:h for h in cert['history_intervals']}
    if len(old)!=10 or set(old)!=set(novel):raise Refusal('history count mismatch')
    d=detail[0]
    if set(d)!={'history','old_lower','old_upper','raw_lower','raw_upper','lower','upper','strictly_improved','field_pairs'}:raise Refusal('unrecognized history detail keys')
    rp=d['field_pairs']
    rebuilt=independent_field_pairs(model,profile,ep,lookup)
    for key,(ll,hh) in rebuilt.items():
      if Q(rp[key]['lo'])!=ll or Q(rp[key]['hi'])!=hh:raise Refusal('field-pair source tensor reassembly differs')
    if set(rp)!={'0,0','0,1','1,0','1,1'}:raise Refusal('missing field pairs')
    a=sum((Q(x['lo']) for x in rp.values()),Q(0));b=sum((Q(x['hi']) for x in rp.values()),Q(0))
    if not 0<a<=b or a!=Q(d['raw_lower']) or b!=Q(d['raw_upper']):raise Refusal('field-pair algebra mismatch')
    parent_pair=old[TARGET]
    if Q(d['old_lower'])!=Q(parent_pair['lower_exact']) or Q(d['old_upper'])!=Q(parent_pair['upper_exact']):raise Refusal('parent interval forged')
    lo=max(Q(d['old_lower']),a);hi=min(Q(d['old_upper']),b)
    if not 0<lo<=hi or Q(d['lower'])!=lo or Q(d['upper'])!=hi or d['strictly_improved']!=(lo>Q(d['old_lower']) or hi<Q(d['old_upper'])):raise Refusal('intersection invalid')
    history=[]
    for row in parent['history_intervals']:
      now=novel[row['history']]
      l=lo if row['history']==TARGET else Q(row['lower_exact'])
      u=hi if row['history']==TARGET else Q(row['upper_exact'])
      if set(now)!={'history','terminal_count','lower_exact','upper_exact'} or now['terminal_count']!=row['terminal_count'] or Q(now['lower_exact'])!=l or Q(now['upper_exact'])!=u:raise Refusal('history modified beyond target')
      history.append((now['terminal_count'],l,u))
    if cert['original_ten_histories_retained'] is not True:raise Refusal('ten-history source coverage claim changed')
    zmin=max(Q(parent['continuous_evidence_lower_exact']),sum((x[1] for x in history),Q(0)))
    zmax=min(Q(parent['continuous_evidence_upper_exact']),sum((x[2] for x in history),Q(0)))
    if not 0<zmin<=zmax or zmin!=Q(cert['continuous_evidence_lower_exact']) or zmax!=Q(cert['continuous_evidence_upper_exact']):raise Refusal('evidence bound mismatch')
    pp=[]
    for n in range(3):
      al=sum((l for k,l,h in history if k==n),Q(0));ah=sum((h for k,l,h in history if k==n),Q(0))
      bl=sum((l for k,l,h in history if k!=n),Q(0));bh=sum((h for k,l,h in history if k!=n),Q(0))
      pp.append([max(al/(al+bh),al/zmax),min(ah/(ah+bl),ah/zmin,1)])
    for n in range(3):
      pp[n][0]=max(pp[n][0],1-sum((pp[j][1] for j in range(3) if j!=n),Q(0)))
      pp[n][1]=min(pp[n][1],1-sum((pp[j][0] for j in range(3) if j!=n),Q(0)))
    for n,d0 in enumerate(cert['count_posterior_intervals']):
      if d0['count']!=n or Q(d0['lo'])!=pp[n][0] or Q(d0['hi'])!=pp[n][1] or not 0<=pp[n][0]<=pp[n][1]<=1:raise Refusal('posterior mismatch')
    q=[Q(x) for x in parent['finite_q2_count_posterior_exact']]
    if q!=[Q(x) for x in cert['finite_q2_count_posterior_exact']] or sum(q)!=1:raise Refusal('changed q2 comparison law')
    tv=max(max(abs(x-q[n]) for x in pp[n]) for n in range(3))
    if tv!=Q(cert['D24AX_count_TV_upper_exact']) or Q(cert['D24AW_count_TV_upper_exact'])!=Q(parent['D24AW_count_TV_upper_exact']) or tv>Q(parent['D24AW_count_TV_upper_exact']):raise Refusal('TV bound comparison invalid')
    return {'schema':'FFBBP_D24AX_INDEPENDENT_TENSOR_AND_POSTERIOR_REVIEW_V1','classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case,
      'status':'PASS_SCOPED_TENSOR_CROSSCHECK_AND_EXACT_RATIONAL_COMPOSITION_ONLY',
      'complete_second_epoch_tensors_recomputed':ntensor,'all_second_epoch_interval_cells_recomputed':nvalues,
      'tensor_sha256':digest,'source_field_pairs_fully_recomputed':4,'original_parent_beta_cells_checked':64,'history_classes':10,
      'two_survivor_lower_bound_strict_improvement':d['strictly_improved'],
      'count_TV_upper_exact':str(tv),'terminal_count_TV_high_fidelity_proved':False,
      'new_full_backlog_task_acceptances':0,'source_factor_exact_real_instruction_DAG_proved':False,
      'full_integrated_HGCO_runtime_qualified':False,'real_world_sensor_or_operational_authority':False,
      'GitHub_or_Lean_used':False}
