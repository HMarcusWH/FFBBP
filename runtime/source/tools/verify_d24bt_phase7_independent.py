"""Independent two-survivor measure reviewer: no import of Phase7 producer.

Rebuilds 4096 source paths as an explicit Cartesian product, not via the
producer's path projector; derives raw group/event/survival weights with
explicit rational formulas; multiplies unrounded full-W factor endpoints
with Python Fraction and sums them. Distinct arithmetic from producer's
112-bit directed dyadic path accumulation. Historical interval-factor and
birth-pop enclosures remain premises; the independent review is CONDITIONAL.
"""
from __future__ import annotations
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json

from ffbbp.d24bt_phase5_allw_factors import frozen,allw_epoch,allw_spatial
from ffbbp.d24bt_phase4_controlled_factors import q,Refusal
from ffbbp.d24ar_global_envelope import _source_pop_first_bounds
from ffbbp.d24aw_k2_one_survivor import source_masks
from ffbbp.d24av_survivor_parent_quarter import (
    quarter_parent_box,parent_joint_birth_mass,conditional_survivor_child_mass,
)
from ffbbp.d24au_survivor_beta_cells import cell_box
from ffbbp.d24ar_global_envelope import exp_bounds

SOURCE_CASES={
'C06_B1_unavailable_unscheduled':'bc10e9ec72cffa184004a6cd00d41b2b815a6c4b2711f45f0145c0faf875466c',
'C08_B1_shift_minus025':'341a094d9a2f925f3ec6bc584ceb8f434ca3fcfd5a6ac8cedf5b0fdf9df522eb',
}


def _world(field,sites,extents,joined):
    part=((0,1),) if joined else ((0,),(1,))
    return ((field,2,((0,sites[0],(.5,.5)),(1,sites[1],(.5,.5))),part),
            ((0,extents[0]),(1,extents[1])))


def _key_j(t,world):
    return json.dumps([t,world[0][0],[[site,ex] for (_,site,_),(_,ex) in zip(world[0][2],world[1])]],separators=(',',':'))


def _key_s(t,old,world):
    return json.dumps([t,world[0][0],[x[1] for x in world[0][2]],len(world[0][3])==1,
          [-1,-1] if old is None else [x[1] for x in old[0][2]]],separators=(',',':'))


def _mask(b,sites,old_joint):
    u,v=(q(b.survival_by_site[z]) for z in sites)
    a,bnd=exp_bounds(q(b.population_coupling)*(1+int(old_joint)))
    uv=u*v
    return uv*a/(1-uv+uv*bnd),uv*bnd/(1-uv+uv*a)


def _nonnegative_fraction_row(row):
    if len(row)!=2:raise Refusal('corrupt source factor bounds')
    l,h=map(F,row)
    if not 0<l<=h:raise Refusal('corrupt source factor endpoints')
    return l,h


def independent_audit(root,case,produced=None):
    root=Path(root)
    if case not in SOURCE_CASES:raise Refusal('unadmitted original source case')
    cp=root/'evidence/d24bt_phase6'/f'{case}.D24BT_PHASE6_CERT.json'
    if cp.is_symlink() or sha256(cp.read_bytes()).hexdigest()!=SOURCE_CASES[case]:
        raise Refusal('modified source factor archive')
    c=json.loads(cp.read_bytes())
    j={r['signature']:_nonnegative_fraction_row(r['factor_interval']) for r in c['j_signatures']}
    s={r['signature']:_nonnegative_fraction_row(r['factor_interval']) for r in c['s_signatures']}
    if len(j)!=84 or len(s)!=144:raise Refusal('wrong controlled catalog shape')
    m,pr,ep=frozen(root,case)
    b=m.group.base
    a,bb,cc=map(q,b.group_event_weights)
    raw=a+bb+cc
    if raw!=F(18014398509481985,18014398509481984):
        raise Refusal('raw source group row modified or normalized')
    old_gs=((False,a+bb),(True,cc))
    pop_l,pop_h=_source_pop_first_bounds(b)[2]
    vals={str(i)+str(k):[F(0),F(0)] for i in (0,1) for k in (0,1)}
    group_counts={str(i)+str(k):0 for i in (0,1) for k in (0,1)}
    count=0
    # Independent source support: exactly the birth order (0,1), two fields,
    # two sites and two extents per entity, and split/join at both epochs.
    initial=[_world(f,sx,ex,g) for f,sx,ex,g in product(range(2),product(range(2),repeat=2),product(range(2),repeat=2),(False,True))]
    if len(initial)!=64:raise Refusal('incorrect independent birth state count')
    for old in initial:
        f0=old[0][0];joint0=len(old[0][3])==1
        s0=tuple(row[1] for row in old[0][2]);x0=tuple(row[1] for row in old[1])
        group0=dict(old_gs)[joint0]
        analytic_l,analytic_h=_mask(b,s0,joint0)
        inherited=source_masks(b,s0,joint0,2)[0][1]
        mask_lo,mask_hi=tuple(map(F,inherited))
        if not mask_lo<=analytic_l<=analytic_h<=mask_hi:
            raise Refusal('source survival mask does not enclose rational derivation')
        pfield0=q(b.field_initial[f0])
        ex0=q(m.extent_initial_by_site[s0[0]][x0[0]])*q(m.extent_initial_by_site[s0[1]][x0[1]])
        pre_l=F(pop_l)*pfield0*group0*ex0*mask_lo
        pre_h=F(pop_h)*pfield0*group0*ex0*mask_hi
        j0=j[_key_j(0,old)];sp0=s[_key_s(0,None,old)]
        for f1,s1,x1,g1 in product(range(2),product(range(2),repeat=2),product(range(2),repeat=2),(False,True)):
            new=_world(f1,s1,x1,g1)
            pg1=(cc if g1 else a+bb) if not joint0 else ((a+cc) if g1 else bb)
            ext=F(1)
            for i in (0,1):ext*=q(m.extent_transition_by_site[s1[i]][x0[i]][x1[i]])
            shared=q(b.field_transition[f0][f1])*pg1*ext
            j1=j[_key_j(1,new)];sp1=s[_key_s(1,old,new)]
            key=f'{f0}{f1}'
            prod_l=pre_l*shared*j0[0]*sp0[0]*j1[0]*sp1[0]
            prod_h=pre_h*shared*j0[1]*sp0[1]*j1[1]*sp1[1]
            vals[key][0]+=prod_l;vals[key][1]+=prod_h
            group_counts[str(int(joint0))+str(int(g1))]+=1
            count+=1
    if count!=4096 or sorted(group_counts.values())!=[1024]*4:
        raise Refusal('joint support not independently completed')
    total_l=sum((x[0] for x in vals.values()),F(0));total_h=sum((x[1] for x in vals.values()),F(0))
    if total_l<=0 or total_h<total_l:raise Refusal('invalid exact-rational integration')
    audit={'status':'PASS_SCOPED_ONLY','independent_source_paths':count,
         'exact_unrounded_factor_envelope_sum_lower':str(total_l),
         'exact_unrounded_factor_envelope_sum_upper':str(total_h),
         'source_group_raw_row_sum_exact':str(raw),
         'field_terms_exact':{k:[str(v[0]),str(v[1])] for k,v in vals.items()},
         'separate_full_W_factor_catalog_is_inherited':True,
         'source_Beta_conditional_kernels_assumed_normalized_by_positive_shapes':True,
         'native_arithmetic_not_certified':True}
    if produced is not None:
        aobj=json.loads(Path(produced).read_bytes()) if isinstance(produced,(str,Path)) else produced
        if aobj['case']!=case or aobj['history_k2_s2_discrete_paths']!=count or aobj['original_full_native_gate']!='NUMERIC_INCONCLUSIVE':
            raise Refusal('producer false result identity or native claim')
        p=aobj['all_W_integrated_history_mass'];pl,ph=F(p['lower_exact']),F(p['upper_exact'])
        if not (pl<=total_l<=total_h<=ph):raise Refusal('producer fails to enclose independent exact Fraction sum')
        for x,y in product(range(2),repeat=2):
            pp=aobj['by_field_pairs'][f'{x},{y}'];v=vals[f'{x}{y}']
            if not F(pp['lower_exact'])<=v[0]<=v[1]<=F(pp['upper_exact']):
                raise Refusal('field-conditioned submass not enclosed')
        if aobj['history_raw_group_coefficient_sum_exact']!=str(raw):
            raise Refusal('original raw group defect hidden')
        if aobj['full_ten_history_integration_proved'] or aobj['full_native_execution_rounding_certified'] or aobj['full_posterior_TV_improved']:
            raise Refusal('unsupported source-conditional result promoted')
        sub=aobj['source_dependent_selected_Beta_sub_event']
        c0=((1,0),(2,1));bits=(0,1,1,0)
        if tuple(tuple(x) for x in sub['parent_birth_W_cell_codes'])!=c0 or tuple(sub['child_conditional_W_half_bits'])!=bits:
            raise Refusal('selected parent-dependent conditional Beta identities wrong')
        before=parent_joint_birth_mass(c0)
        after=conditional_survivor_child_mass(c0,bits,(0,1),0)
        for n,row in (('parent_cell_prob_interval',before),('conditional_child_cell_prob_interval',after)):
            li,ui=F(sub[n]['lower_exact']),F(sub[n]['upper_exact'])
            if not li<=F(row[0])<=F(row[1])<=ui:raise Refusal('dependent Beta subevent interval not enclosed')
        # Independent selected-structural expression, direct all-W subboxes.
        old=_world(0,(0,1),(0,1),True)
        new=_world(1,(1,0),(1,0),False)
        msk=_mask(b,(0,1),True)
        mask=tuple(map(F,source_masks(b,(0,1),True,2)[0][1]))
        if not mask[0]<=msk[0]<=msk[1]<=mask[1]:
            raise Refusal('subevent survival analytic formula not enclosed')
        scalar=(q(b.field_initial[0])*q(b.field_transition[0][1])*cc*bb*
            q(m.extent_initial_by_site[0][0])*q(m.extent_initial_by_site[1][1])*
            q(m.extent_transition_by_site[1][0][1])*q(m.extent_transition_by_site[0][1][0]))
        scal_l=F(pop_l)*scalar*mask[0]
        scal_h=F(pop_h)*scalar*mask[1]
        b0=quarter_parent_box(c0);b1=cell_box(bits)
        frows=[allw_epoch(m,pr,ep[0],old,b0).rational(),allw_spatial(m,None,old,b0)[0].rational(),
               allw_epoch(m,pr,ep[1],new,b1).rational(),allw_spatial(m,old,new,b1)[0].rational()]
        term_l=scal_l*before[0]*after[0]
        term_h=scal_h*before[1]*after[1]
        for lo,hi in frows:term_l*=lo;term_h*=hi
        recorded=sub['joint_positive_subevent_mass']
        if not F(recorded['lower_exact'])<=term_l<=term_h<=F(recorded['upper_exact']):
            raise Refusal('selected conditional Beta subevent formula not enclosed')
        if term_l<=0 or term_h>total_h:
            raise Refusal('dependent subevent inconsistent with complete path upper')
        audit['independent_parent_dependent_subevent_lower']=str(term_l)
        audit['independent_parent_dependent_subevent_upper']=str(term_h)
        audit['producer_full_W_112bit_encloses_exact_independent_sum']=True
        audit['producer_selected_Beta_subevent_encloses_independent_sum']=True
    return audit

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',required=True)
    parser.add_argument('--case',required=True,choices=tuple(SOURCE_CASES))
    parser.add_argument('--certificate')
    parser.add_argument('--out')
    a=parser.parse_args()
    obj=independent_audit(a.root,a.case,a.certificate)
    if a.out:Path(a.out).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
    print(a.case,obj['status'],obj['independent_source_paths'])
