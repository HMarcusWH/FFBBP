"""Independent D24BF source-conditional reviewer, PRIVATE/SOFT_ONLY.

Separately ordered factor assembly, inherited high-resolution Beta CDF
bounds from pre-D24BF independent reviewer, explicit STAY/MERGE group
kernel check, and brute-force 2**10 normalized-event vertices. Uses
inherited D24AT/AS/AU source factor bounds as named premises; no
full Python instruction real-exact proof or real-data authority.
"""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
import hashlib,json

from ffbbp.d24ar_global_envelope import f,exp_bounds,PROTOCOL_SHA,_source_pop_first_bounds
from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission,birth_cell_mass
from ffbbp.d24au_survivor_beta_cells import mixed_site_intervals,cell_box,conditional_survivor_cell_mass
from ffbbp.d24av_survivor_parent_quarter import survivor_axis0_half_cdf_at_parent_quarter
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.b017_build3g_popgroup import group_specs
from tools.verify_d24be_independent import beta_cdf_4096

TARGET='1_births_survive_1_late'
CASES={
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
NEGATIVE={
 'full_source_exact_real_instruction_DAG_proved':False,
 'continuous_atomic_W_full_TV_small_proved':False,
 'one_percent_or_high_fidelity_accuracy_proved':False,
 'native_HGCO_full_runtime_qualified':False,
 'external_source_rights_clock_and_authenticity_qualified':False,
 'real_world_identity_causality_or_operational_actions_allowed':False,
 'original_B001_B068_new_full_acceptances':0,
 'github_or_lean_used':False,
}

@lru_cache(None)
def independent_cdf_at_eighth(k):
    if k not in range(9):raise ValueError('CDF domain')
    if k%2==0:return survivor_axis0_half_cdf_at_parent_quarter(k//2)
    return beta_cdf_4096(Q(k,8))


def independent_conditional(parent16,child_half):
    i=parent16//2
    left=independent_cdf_at_eighth(i)
    right=independent_cdf_at_eighth(i+1)
    if not 0<=right[0]<=left[1]<=1 or left[0]<right[1]:
        raise ValueError('source Beta MLR interval failed')
    return (right[0],left[1]) if child_half==0 else (1-left[1],1-right[0])


def independent_mass(root,case):
    root=Path(root);proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if case not in CASES or hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise ValueError('frozen C06/C08 protocol changed')
    _,m,p,epochs=admitted_case(proto,case)
    base=m.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):
        raise ValueError('source population changed')
    # Source group transition from separate old singleton + newborn.
    sep=((0,),(1,));merged=((0,1),)
    actual=group_specs(base,sep,(0,1))
    a,b,c=(f(v) for v in base.group_event_weights)
    gt=a+b+c
    expected={("STAY",sep):(a+b)/gt,("MERGE",merged):c/gt}
    if actual!=expected:raise ValueError('source group kernel differs from raw weights')
    # Use raw weights with one common gt factor, as in the source's
    # unnormalized source-factor construction.
    group=((False,gt*actual[('STAY',sep)]),(True,gt*actual[('MERGE',merged)]))
    @lru_cache(None)
    def later(f1,s0,e0,young):
        x={}
        for group_flag,coef in group:
            probs,gain=mixed_site_intervals(base,f1,cell_box(young),1,(s0,),group_flag)
            emissions={}
            for sites1 in probs:
                items=[(extent_weight(m,sites1,extents,1,(e0,)),
                        cell_epoch_emission(m,p,epochs[1],gain,sites1,extents))
                       for extents in product((0,1),repeat=2)]
                emissions[sites1]=(sum((v[0]*v[1][0] for v in items),Q(0)),
                                   sum((v[0]*v[1][1] for v in items),Q(0)))
            l,u=bounded_expectation_by_site(probs,emissions)
            x[group_flag]=(coef*l,coef*u)
        return (x[False][0]+x[True][0],x[False][1]+x[True][1])
    # Precompute all conditional group/field/child/site/extent contractions
    # first, then reverse-order integrate over initial field and source W0.
    @lru_cache(None)
    def second_block(f1,c0,c1,s0,e0):
        lower=upper=Q(0)
        for newborn0,newborn1,survivor0,survivor1 in product((0,1),repeat=4):
            young=(survivor0,survivor1,newborn0,newborn1)
            x=independent_conditional(c0,survivor0)
            y=conditional_survivor_cell_mass(1,c1,survivor1)
            z=birth_cell_mass(0,newborn0)
            w=birth_cell_mass(1,newborn1)
            r=later(f1,s0,e0,young)
            lower+=x[0]*y[0]*z[0]*w[0]*r[0]
            upper+=x[1]*y[1]*z[1]*w[1]*r[1]
        return lower,upper
    mass0=_source_pop_first_bounds(base)[1]
    lam=f(base.birth_rate);gam=f(base.population_coupling)
    eg=exp_bounds(gam)
    pairs={}
    for f1,f0 in product((0,1),repeat=2):
        lower=upper=Q(0)
        for s0,e0 in product((0,1),repeat=2):
            s=f(base.survival_by_site[s0])
            dv=(1+lam+s*lam*(eg[0]-1),1+lam+s*lam*(eg[1]-1))
            if dv[0]<=0:raise ValueError('source event denominator')
            ev=(s*lam*eg[0]/dv[1],s*lam*eg[1]/dv[0])
            prior_extent=f(m.extent_initial_by_site[s0][e0])
            for c1,c0 in product(range(2),range(16)):
                # Independently derive beta(2,2) mass by integrating 6*u(1-u)
                x=Q(c0,16);y=Q(c0+1,16)
                birth0=3*(y*y-x*x)-2*(y*y*y-x*x*x)
                birth1=birth_cell_mass(1,c1)
                box=(((x,y),(Q(c1,2),Q(c1+1,2))),)
                pos,gains=cell_sites(base,f0,box,False)
                em=cell_epoch_emission(m,p,epochs[0],gains,(s0,),(e0,))
                next_l,next_u=second_block(f1,c0,c1,s0,e0)
                prob=pos[(s0,)]
                lower+=birth0*birth1[0]*prob[0]*prior_extent*em[0]*ev[0]*next_l
                upper+=birth0*birth1[1]*prob[1]*prior_extent*em[1]*ev[1]*next_u
        cf=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gt
        pairs[f'{f0},{f1}']=(cf*mass0[0]*lower,cf*mass0[1]*upper)
    if len(pairs)!=4 or any(not 0<L<=U for L,U in pairs.values()):
        raise ValueError('missing source history terms')
    return sum((x[0] for x in pairs.values()),Q(0)),sum((x[1] for x in pairs.values()),Q(0)),pairs


def review(root,cert):
    if cert.get('schema')!='FFBBP_D24BF_ORIGINAL_K1_LATE_BIRTH_COUNT2_SIXTEENTH_V1':
        raise ValueError('wrong D24BF schema')
    c=cert.get('case_id')
    if c not in CASES or cert.get('claim')!='SOFT_ONLY' or cert.get('classification')!='PRIVATE':
        raise ValueError('case/claim refusal')
    for k,v in NEGATIVE.items():
        if cert.get(k)!=v:raise ValueError('forged stronger claim: '+k)
    root=Path(root)
    parent_path=root/'evidence/d24be_eighth_beta'/f'{c}.D24BE_CERT.json'
    if hashlib.sha256(parent_path.read_bytes()).hexdigest()!=CASES[c]:
        raise ValueError('parent bytes not pinned')
    parent=json.loads(parent_path.read_bytes())
    if cert.get('parent_D24BE_SHA256')!=CASES[c] or cert.get('protocol_sha256')!=PROTOCOL_SHA:
        raise ValueError('source identity mismatch')
    new=cert.get('new_source_history',{})
    for field in ('parent_axis0_sixteenths','parent_axis1_halves','survivor_CDF_enclosure_parent_eighths'):
        if new.get(field)!={'parent_axis0_sixteenths':16,'parent_axis1_halves':2,
                            'survivor_CDF_enclosure_parent_eighths':8}[field]:
            raise ValueError('changed cell contract')
    if new.get('source_likelihood_and_group_dependencies_retained') is not True:
        raise ValueError('source coupling assertion missing')
    raw=cert['source_history_intersection']
    previous={h['history']:h for h in parent['history_intervals']}
    current={h['history']:h for h in cert['history_intervals']}
    if set(previous)!=set(COUNT) or set(current)!=set(COUNT):
        raise ValueError('incomplete history source')
    for h in previous:
        if current[h]['terminal_count']!=COUNT[h]:raise ValueError('changed count')
        if h!=TARGET and current[h]!=previous[h]:raise ValueError('unauthorized mass mutation')
    before=previous[TARGET]
    expected_l=max(Q(before['lower_exact']),Q(new['lower_exact']))
    expected_u=min(Q(before['upper_exact']),Q(new['upper_exact']))
    after=current[TARGET]
    if not 0<expected_l<=expected_u or (Q(after['lower_exact']),Q(after['upper_exact']))!=(expected_l,expected_u):
        raise ValueError('incorrect original interval intersection')
    if raw['history']!=TARGET or Q(raw['intersection_lower_exact'])!=expected_l or Q(raw['intersection_upper_exact'])!=expected_u:
        raise ValueError('forged improvement assertion')
    if cert.get('finite_q2_count_posterior_exact')!=parent['finite_q2_count_posterior_exact']:
        raise ValueError('changed finite-q2 reference')
    q=tuple(Q(x) for x in parent['finite_q2_count_posterior_exact'])
    if len(q)!=3 or sum(q)!=1:raise ValueError('invalid q2')
    masses=[(Q(current[k]['lower_exact']),Q(current[k]['upper_exact']),COUNT[k]) for k in sorted(COUNT)]
    zlo=sum((x[0] for x in masses),Q(0));zhi=sum((x[1] for x in masses),Q(0))
    if not 0<zlo<=zhi or Q(cert['total_evidence_lower_exact'])!=zlo or Q(cert['total_evidence_upper_exact'])!=zhi:
        raise ValueError('positive total evidence mismatch')
    # Deliberately enumerate 1024 independent history-rectangle vertices.
    max_tv=Q(0);winner=None
    for mask in range(1<<10):
        count=[Q(0),Q(0),Q(0)]
        for i,(l,u,k) in enumerate(masses):
            count[k]+=u if (mask>>i)&1 else l
        denominator=sum(count)
        tv=max(abs(count[k]/denominator-q[k]) for k in range(3))
        if tv>max_tv:
            max_tv=tv
            winner=(mask,tuple(count))
    if max_tv!=Q(cert['count_TV_new_upper_exact']) or max_tv>=Q(parent['new_TV_upper_exact']):
        raise ValueError('TV is not the exact source-conditional rectangle maximum')
    low,high,pairs=independent_mass(root,c)
    if not Q(new['lower_exact'])<=low<=high<=Q(new['upper_exact']):
        raise ValueError('independent source history outside producer')
    for k,v in pairs.items():
        r=new['field_pair_terms'][k]
        if not Q(r['lower_exact'])<=v[0]<=v[1]<=Q(r['upper_exact']):
            raise ValueError('independent field pair outside source interval')
    return {'schema':'FFBBP_D24BF_INDEPENDENT_SOURCE_CONDITIONAL_REVIEW_V1',
      'case_id':c,'classification':'PRIVATE','claim':'SOFT_ONLY',
      'independent_4096_grid_Beta_CDFs_for_eighth_endpoints':True,
      'independent_source_law_group_kernel_check':True,
      'independent_field_pairs':4,'independent_history_mass_nested':True,
      'original_history_rectangles_retained':10,'exhaustive_vertices':1024,
      'independent_tv_exact':str(max_tv), 'positive_evidence':True,
      'claim_level':'SOURCE_CONDITIONAL_REVIEW_ONLY',
      'full_source_instruction_DAG_proved':False,
      'real_world_operational_authority':False}


def canonical(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()


def review_directory(root:Path,cert_folder:Path,out:Path):
    root,cert_folder,out=Path(root),Path(cert_folder),Path(out)
    if out.is_symlink():raise ValueError('symlink review output')
    out.mkdir(parents=True,exist_ok=True)
    reports={}
    for c in CASES:
        path=cert_folder/(c+'.D24BF_CERT.json')
        if path.is_symlink():raise ValueError('untrusted symlink certificate')
        doc=json.loads(path.read_bytes())
        result=review(root,doc)
        (out/(c+'.INDEPENDENT_REVIEW.json')).write_bytes(canonical(result))
        reports[c]=result
    return reports

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',required=True,type=Path)
    parser.add_argument('--certificates',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    reports=review_directory(args.source,args.certificates,args.output)
    for key,result in reports.items():print(key,result['independent_tv_exact'])
