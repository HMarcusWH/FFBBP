"""D24AU original B017 survivor-dependent Beta-Markov *cell* envelopes.

PRIVATE / SOFT_ONLY. Separate add-only source on unchanged D24AT and dev50 parents.

This programme retains the stochastic dependence W1|W0, including kappa=9/8
and survivor identity uncertainty, and optimizes legal site/extent choices using
source-specific probabilities. It does not certify the source's full floating
instruction DAG, nor full-W continuous/atomic total variation.
"""
from __future__ import annotations

from functools import lru_cache
from fractions import Fraction as Q
from itertools import product
from math import comb, factorial
from pathlib import Path
import hashlib

from ffbbp.d24ar_global_envelope import f,exp_bounds,ordered,Refusal,_source_pop_first_bounds,_event_conditional_bounds,PROTOCOL_SHA,CASE_SHAS
from ffbbp.d24as_field_site_envelope import bounded_expectation_by_site,extent_weight,checked_json
from ffbbp.d24at_birth_cell_envelopes import (birth_cell_mass,cell_weight_ranges,
    cell_epoch_envelope,cell_epoch_emission,CASES,D24AS_DIGESTS)
from ffbbp.b017_build3_source_bounds import admitted_case

D24AT_DIGESTS={
    'C06_B1_unavailable_unscheduled':'859426723fb2778ed359fc4cca9915c9faecee4b5e85e40c57d2dd717b5da906',
    'C08_B1_shift_minus025':'ed7e808e53252438ed4abef54b6836a7a6ec2acb31e8ab2572b3d844181ccc21',
}
SURVIVOR_CLASSES=(
    ('1_births_survive_1_late',1,1,1),
    ('1_births_survive_no_late',1,1,0),
    ('2_births_one_survive_no_late',2,1,0),
    ('2_births_two_survive_no_late',2,2,0),
)
BETA_INITIAL=((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8)))

@lru_cache(maxsize=6)
def survivor_beta_half_cdf(axis:int,parent_endpoint:Q):
    """Directed rational regularized Beta(a+k*x,b+k*(1-x)) CDF(1/2).

    Frozen endpoints x=0,1/2,1. All but the symmetric half+half case
    have integer b, giving a finite binomial antiderivative. The remaining
    algebraic sqrt(1/2) is outward enclosed by integer square root.
    """
    if axis not in (0,1) or Q(parent_endpoint) not in (Q(0),Q(1,2),Q(1)):
        raise Refusal('unsupported survivor Beta axis/parent endpoint')
    x=Q(parent_endpoint);a0,b0,k=BETA_INITIAL[axis]
    a=a0+k*x;b=b0+k*(1-x)
    if axis==0 and x==Q(1,2):
        if a!=b:raise Refusal('survivor symmetric shape mismatch')
        return Q(1,2),Q(1,2)
    if b.denominator!=1:raise Refusal('unexpected non-integer Beta exponent')
    bb=int(b)
    if bb<2 or a<=1:raise Refusal('invalid frozen survivor shape')
    beta=Q(factorial(bb-1))
    for j in range(bb):beta/=a+j
    coeff=Q(0)
    for j in range(bb):
        aj=a+j
        whole=aj.numerator//aj.denominator
        if aj.denominator not in (1,2):raise Refusal('unhandled power exponent')
        coeff+=(-1)**j*comb(bb-1,j)*Q(1,2)**whole/aj
    coeff/=beta
    if coeff<=0:raise Refusal('nonpositive Beta CDF coefficient')
    if a.denominator==1:return coeff,coeff
    from ffbbp.d24ar_global_envelope import sqrt_bounds
    z=sqrt_bounds(Q(1,2))
    return ordered(coeff*z[0],coeff*z[1])

@lru_cache(maxsize=8)
def conditional_survivor_cell_mass(axis:int,parent_half:int,child_half:int):
    """Valid conditional Beta child-cell mass, uniformly over a parent half.

    For u'>u, beta(a+k*u',b+k*(1-u'))/beta(a+k*u,b+k*(1-u))
    has increasing density ratio proportional to [w/(1-w)]^(k*(u'-u)).
    Thus F(1/2|u) is nonincreasing in u, furnishing endpoint bounds.
    """
    if axis not in (0,1) or parent_half not in (0,1) or child_half not in (0,1):
        raise Refusal('unsupported survivor Beta cell')
    u0,u1=Q(parent_half,2),Q(parent_half+1,2)
    left=survivor_beta_half_cdf(axis,u0)
    right=survivor_beta_half_cdf(axis,u1)
    if left[0]<right[1]:raise Refusal('source Beta stochastic-order witness failed')
    if child_half==0: return ordered(right[0],left[1])
    return ordered(1-left[1],1-right[0])

@lru_cache(maxsize=4)
def birth_bits(n:int):
    if n not in (0,1,2):raise Refusal('source population cardinality unsupported')
    return tuple(product((0,1),repeat=2*n))

def cell_box(bits):
    if len(bits)%2 or any(bit not in (0,1) for bit in bits):raise Refusal('invalid source Beta cell bits')
    return tuple(tuple((Q(bits[2*i+axis],2),Q(bits[2*i+axis]+1,2)) for axis in range(2)) for i in range(len(bits)//2))

def parent_birth_mass(bits):
    l=h=Q(1)
    for i,bit in enumerate(bits):
        a,b=birth_cell_mass(i%2,bit);l*=a;h*=b
    return ordered(l,h)

def survivor_birth_joint_conditional(parent_bits,child_bits,survivors,new_births):
    """Lower/upper conditional P(child cells|parent cells) for all legal
    survivor ID selections. A min/max over survivor identities is valid for
    the source's **aggregated** survival event, without multiplying its
    probability again by a number of admissible survivor masks.
    """
    k=len(parent_bits)//2
    if len(parent_bits)!=2*k or len(child_bits)!=2*(survivors+new_births) or survivors not in (1,2):
        raise Refusal('invalid survivor conditional cell arity')
    if k<survivors or k>2 or not 0<=new_births<=2-survivors:
        raise Refusal('unsupported survivor and birth history')
    candidate=[]
    from itertools import combinations
    for survivor_identity in combinations(range(k),survivors):
        lo=hi=Q(1)
        for j,who in enumerate(survivor_identity):
            for axis in (0,1):
                p0=parent_bits[2*who+axis]
                p1=child_bits[2*j+axis]
                a,b=conditional_survivor_cell_mass(axis,p0,p1);lo*=a;hi*=b
        for j in range(survivors,survivors+new_births):
            for axis in (0,1):
                a,b=birth_cell_mass(axis,child_bits[2*j+axis]);lo*=a;hi*=b
        candidate.append((lo,hi))
    return ordered(min(x[0] for x in candidate),max(x[1] for x in candidate))

@lru_cache(maxsize=16384)
def _exp(x):return exp_bounds(x)

def mixed_site_intervals(base,field_idx,boxes,survivors,prev_sites,together):
    """Spatial Gibbs site-probability intervals for *old+new* entities."""
    n=len(boxes)
    if not 1<=survivors<=n<=2 or len(prev_sites)!=survivors or any(s not in (0,1) for s in prev_sites):
        raise Refusal('invalid survivor site state')
    gain=cell_weight_ranges(base.field_values[field_idx],boxes)
    raw={}
    for sites in product((0,1),repeat=n):
        scale=Q(1);emin=emax=Q(0)
        for j,(s,(l,u)) in enumerate(zip(sites,gain)):
            src=(base.motion_transition[prev_sites[j]][s] if j<survivors else base.birth_site[s])
            scale*=f(src)
            q=f(base.field_motion_gain)*(2*s-1)
            emin+=min(q*l,q*u);emax+=max(q*l,q*u)
        if n==2 and sites[0]==sites[1]:
            penalty=f(base.group_motion_coupling if together else base.nongroup_motion_coupling)
            emin+=penalty;emax+=penalty
        if scale<=0:raise Refusal('invalid source site potential')
        raw[sites]=(scale*_exp(emin)[0],scale*_exp(emax)[1])
    prob={}
    for sites,(l,u) in raw.items():
        others=[b for key,b in raw.items() if key!=sites]
        prob[sites]=ordered(l/(l+sum((z[1] for z in others),Q(0))),
                           u/(u+sum((z[0] for z in others),Q(0))))
    if sum(v[0] for v in prob.values())>1 or sum(v[1] for v in prob.values())<1:
        raise Refusal('survivor site simplex interval infeasible')
    return prob,gain

def mixed_epoch_envelope(model,profile,epoch,field,boxes,survivors):
    """Integrate site and extent rows with all legal parent site/extent and
    group histories, enveloping their unknown W0-dependent distribution.
    """
    n=len(boxes)
    if not 1<=survivors<=n<=2:raise Refusal('unsupported survivor count')
    answers=[];cache={}
    for together in ((False,True) if n==2 else (False,)):
        for ps in product((0,1),repeat=survivors):
            probs,responses=mixed_site_intervals(model.group.base,field,boxes,survivors,ps,together)
            for pe in product((0,1),repeat=survivors):
                likelihood={}
                for sites in probs:
                    low=high=Q(0)
                    for ext in product((0,1),repeat=n):
                        key=(sites,ext)
                        if key not in cache:
                            cache[key]=cell_epoch_emission(model,profile,epoch,responses,sites,ext)
                        weight=extent_weight(model,sites,ext,survivors,pe)
                        low+=weight*cache[key][0];high+=weight*cache[key][1]
                    likelihood[sites]=ordered(low,high)
                answers.append(bounded_expectation_by_site(probs,likelihood))
    if not answers:raise Refusal('no valid survivor source site/extent states')
    return ordered(min(x[0] for x in answers),max(x[1] for x in answers))


def refine_survivor_histories(protocol,case_id,source_dir):
    """Four survivor classes, preserving source parent state across epochs.

    Valid history bounds are the intersection of the frozen D24AT source
    enclosure with independently bounded, site-/extent-/group-/mask-linked
    Beta-Markov cell sums. The original 0–survivor classes are left unchanged.
    """
    if case_id not in CASES:raise Refusal('only source-frozen C06/C08')
    protocol=Path(protocol)
    if not protocol.is_file() or protocol.is_symlink() or hashlib.sha256(protocol.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('source D24R protocol mismatch')
    root=Path(source_dir)
    _,model,profile,epochs=admitted_case(protocol,case_id)
    if (model.group.base.max_live,model.group.base.max_ever_born,len(model.group.base.field_values))!=(2,2,2):
        raise Refusal('B017 population/field contract changed')
    if tuple((f(a),f(b),f(model.group.persistence[i])) for i,(a,b) in enumerate(model.group.beta_initial))!=BETA_INITIAL:
        raise Refusal('survivor Beta shapes or persistence differ from frozen source')
    previous=checked_json(root/'evidence/d24at_birth_cells'/(case_id+'.D24AT_CERT.json'),D24AT_DIGESTS[case_id])
    if previous['case_id']!=case_id or previous['protocol_sha256']!=PROTOCOL_SHA or previous['case_sha256']!=CASE_SHAS[case_id]:
        raise Refusal('incompatible D24AT input law')
    prior={r['history']:r for r in previous['history_intervals']}
    connected={**one_survivor_k1_site_coupled(protocol,case_id,source_dir),
               **two_initial_survivor_site_group_coupled(protocol,case_id,source_dir)}
    if set(connected)!={h for h,_,_,_ in SURVIVOR_CLASSES}:raise Refusal('survivor history not exhaustively enumerated')
    answer={}
    for name,k,s,j in SURVIVOR_CLASSES:
        a=connected[name]
        L0,U0=Q(prior[name]['lower_exact']),Q(prior[name]['upper_exact'])
        L1,U1=Q(a['lower_exact']),Q(a['upper_exact'])
        L,U=max(L0,L1),min(U0,U1)
        if not 0<L<=U:raise Refusal('source-conditional survivor cells contradict previous interval')
        answer[name]={
            'first_births':k,'survivors':s,'late_births':j,
            'lower_exact':str(L),'upper_exact':str(U),
            'source_coupled_lower_exact':str(L1),'source_coupled_upper_exact':str(U1),
            'D24AT_lower_exact':str(L0),'D24AT_upper_exact':str(U0),
            'linked_source_field_pair_terms':a['field_pair_terms'],
            'parent_site_extent_and_survival_event_linked':True,
            'valid_newborn_and_survivor_Beta_cells':True,
            'actually_tightened':L>L0 or U<U0
        }
    return answer


def certify(protocol,case_id,source_dir):
    """Recompose D24AT history enclosures, intersect survivor refinements,
    and calculate exact-rational three-category terminal-count TV upper.
    """
    root=Path(source_dir)
    extra=refine_survivor_histories(protocol,case_id,source_dir)
    parent=checked_json(root/'evidence/d24at_birth_cells'/(case_id+'.D24AT_CERT.json'),D24AT_DIGESTS[case_id])
    history=[]
    for p in parent['history_intervals']:
        new=extra.get(p['history'])
        L,U=(Q(new['lower_exact']),Q(new['upper_exact'])) if new else (Q(p['lower_exact']),Q(p['upper_exact']))
        history.append({'history':p['history'],'first_births':next((k for name,k,s,j in SURVIVOR_CLASSES if name==p['history']),None),
            'terminal_count':p['terminal_count'],'lower_exact':str(L),'upper_exact':str(U),
            'survivor_refined':bool(new),'D24AT_refined':p['refined']})
    if len(history)!=10 or sum(bool(h['survivor_refined']) for h in history)!=4:
        raise Refusal('not all frozen histories accounted for')
    zlo=max(sum((Q(x['lower_exact']) for x in history),Q(0)),Q(parent['global_source_continuous_evidence_lower_exact']))
    zhi=min(sum((Q(x['upper_exact']) for x in history),Q(0)),Q(parent['global_source_continuous_evidence_upper_exact']))
    if not 0<zlo<=zhi:raise Refusal('positive common denominator missing')
    post=[]
    for n in range(3):
        yes=[x for x in history if x['terminal_count']==n];no=[x for x in history if x['terminal_count']!=n]
        a=sum((Q(x['lower_exact']) for x in yes),Q(0));b=sum((Q(x['upper_exact']) for x in yes),Q(0))
        c=sum((Q(x['lower_exact']) for x in no),Q(0));d=sum((Q(x['upper_exact']) for x in no),Q(0))
        post.append([max(a/(a+d),a/zhi),min(b/(b+c),b/zlo,Q(1))])
    for n in range(3):
        post[n][0]=max(post[n][0],1-sum((post[j][1] for j in range(3) if j!=n),Q(0)))
        post[n][1]=min(post[n][1],1-sum((post[j][0] for j in range(3) if j!=n),Q(0)))
        if not 0<=post[n][0]<=post[n][1]<=1:raise Refusal('infeasible count posterior')
    q=[Q(x) for x in parent['finite_q2_count_posterior_exact']]
    if sum(q)!=1 or any(x<0 for x in q):raise Refusal('invalid frozen finite q2 count')
    tv=max(max(abs(q[n]-post[n][0]),abs(q[n]-post[n][1])) for n in range(3))
    old=Q(parent['new_D24AT_count_TV_upper_exact'])
    if tv>old:raise Refusal('survivor refinement cannot weaken previous gate')
    return {'schema':'FFBBP_D24AU_SURVIVOR_BETA_MARKOV_CELL_ENVELOPES_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case_id,
        'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case_id],
        'parent_D24AT_certificate_sha256':D24AT_DIGESTS[case_id],
        'original_source_Beta_initial_and_persistence_exactly_checked':True,
        'parent_conditional_Beta_cell_stochastic_monotonicity_used':True,
        'Beta_endpoint_enclosures_exact_rational_or_directed_sqrt':True,
        'birth_and_survivor_joint_cells_integrated_without_independence_substitution':True,
        'all_parent_site_extent_and_group_alternatives_enveloped':True,
        'survivor_identity_mask_union_enveloped':True,
        'all_four_survivor_histories_bounded':list(extra),
        'strictly_tightened_survivor_history_count':sum(int(z['actually_tightened']) for z in extra.values()),
        'zero_birth_zero_late_history_retains_D24AT':True,
        'five_no_survivor_refinements_retained':True,
        'survivor_envelopes':extra,'history_intervals':history,
        'continuous_evidence_lower_exact':str(zlo),
        'continuous_evidence_upper_exact':str(zhi),
        'count_posterior_intervals':[{'count':n,'lo':str(a),'hi':str(b)} for n,(a,b) in enumerate(post)],
        'finite_q2_count_posterior_exact':[str(x) for x in q],
        'D24AT_count_TV_upper_exact':str(old),
        'D24AU_count_TV_upper_exact':str(tv),
        'D24AU_TV_outward_12dp':str(Q(-((-tv.numerator*10**12)//tv.denominator),10**12)),
        'high_fidelity_status':'NUMERIC_INCONCLUSIVE',
        'full_source_instruction_exact_real_DAG_certified':False,
        'continuous_vs_atomic_W_full_TV_bounded_small':False,
        'one_percent_terminal_count_accuracy_proved':False,
        'full_HGCO_runtime_qualified':False,
        'operational_authorization_or_named_actor_inference':False,
        'original_B001_B068_full_task_acceptances':0}


def one_survivor_k1_site_coupled(protocol,case_id,source_dir):
    """Refinement for k=1,s=1, j in {0,1}, retaining the *same*
    parent site/extent through epoch-0 emission, survival+birth event,
    and epoch-1 spatial/extent transition. This is independent of the
    numerical q2 grid and integrates the conditional survivor Beta half cells.
    """
    if case_id not in CASES:raise Refusal('not source-frozen C06/C08')
    proto=Path(protocol)
    if hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('source protocol changed')
    _,m,p,ep=admitted_case(proto,case_id)
    base=m.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):
        raise Refusal('unsupported source birth cap')
    from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
    from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
    init=_source_pop_first_bounds(base)[1]
    gt=sum((f(t) for t in base.group_event_weights),Q(0))
    if gt<=0:raise Refusal('nonpositive raw group coefficient sum')
    site_cache={}; old_emit={}; young_emit={}
    def prior_site(fi,old_bits):
        key=(fi,old_bits)
        if key not in site_cache:
            site_cache[key]=cell_sites(base,fi,cell_box(old_bits),False)
        return site_cache[key]
    def oldlike(fi,old_bits,site,ext):
        key=(fi,old_bits,site,ext)
        if key not in old_emit:
            probs,gain=prior_site(fi,old_bits)
            old_emit[key]=cell_epoch_emission(m,p,ep[0],gain,(site,),(ext,))
        return old_emit[key]
    def younglike(fi,young_bits,site0,extent0):
        key=(fi,young_bits,site0,extent0)
        if key not in young_emit:
            boxes=cell_box(young_bits);n=len(boxes)
            val=[]
            for together in ((False,True) if n==2 else (False,)):
                probs,resp=mixed_site_intervals(base,fi,boxes,1,(site0,),together)
                likelihood={}
                for sites in probs:
                    lower=upper=Q(0)
                    for exts in product((0,1),repeat=n):
                        w=extent_weight(m,sites,exts,1,(extent0,))
                        e=cell_epoch_emission(m,p,ep[1],resp,sites,exts)
                        lower+=w*e[0];upper+=w*e[1]
                    likelihood[sites]=ordered(lower,upper)
                val.append(bounded_expectation_by_site(probs,likelihood))
            young_emit[key]=ordered(min(q[0] for q in val),max(q[1] for q in val))
        return young_emit[key]
    def event(site,j):
        surv=f(base.survival_by_site[site]);lam=f(base.birth_rate);gamma=f(base.population_coupling)
        if not 0<surv<1 or lam<=0:raise Refusal('invalid survival/birth law')
        gl,gh=exp_bounds(gamma)
        dl=1+lam+surv*lam*(gl-1)
        dh=1+lam+surv*lam*(gh-1)
        if not 0<dl<=dh:raise Refusal('invalid conditional event normalizer')
        if j==0:return ordered(surv/dh,surv/dl)
        if j==1:return ordered(surv*lam*gl/dh,surv*lam*gh/dl)
        raise Refusal('only no or one late birth admitted')
    rows={}
    for name,j in (('1_births_survive_no_late',0),('1_births_survive_1_late',1)):
        n=1+j
        mass_lower=mass_upper=Q(0)
        field_terms={}
        for f0,f1 in product((0,1),repeat=2):
            qfield=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gt**2
            sum_l=sum_u=Q(0)
            for oldbits in birth_bits(1):
                p_old=parent_birth_mass(oldbits)
                siteprob,_=prior_site(f0,oldbits)
                for site0 in (0,1):
                    ps=siteprob[(site0,)];pevent=event(site0,j)
                    for ext0 in (0,1):
                        pext=f(m.extent_initial_by_site[site0][ext0])
                        prior_em=oldlike(f0,oldbits,site0,ext0)
                        lcommon=p_old[0]*ps[0]*pext*prior_em[0]*pevent[0]
                        ucommon=p_old[1]*ps[1]*pext*prior_em[1]*pevent[1]
                        for youngbits in birth_bits(n):
                            pc=survivor_birth_joint_conditional(oldbits,youngbits,1,j)
                            later=younglike(f1,youngbits,site0,ext0)
                            sum_l+=lcommon*pc[0]*later[0]
                            sum_u+=ucommon*pc[1]*later[1]
            field_terms[f'{f0},{f1}']=(str(qfield*init[0]*sum_l),str(qfield*init[1]*sum_u))
            mass_lower+=qfield*init[0]*sum_l
            mass_upper+=qfield*init[1]*sum_u
        if not 0<mass_lower<=mass_upper:raise Refusal('invalid joint site-survivor mass')
        rows[name]={'lower_exact':str(mass_lower),'upper_exact':str(mass_upper),
                    'site_coupled_parent_extent_and_event':True,
                    'field_pair_terms':{k:{'lo':v[0],'hi':v[1]} for k,v in field_terms.items()}}
    return rows


def two_initial_survivor_site_group_coupled(protocol,case_id,source_dir):
    """Original k=2, s=1/2, no-late-birth source-history refinements.

    Unlike a worst-case factorization, this enumerates source initial
    group partitions, first sites/extents, exact mask-conditioned population
    events, and second-group transitions. Correlation between parent state
    and survival selection is therefore preserved under the Beta-cell bound.
    """
    if case_id not in CASES:raise Refusal('unrecognized source observation')
    path=Path(protocol)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('source case/protocol mismatch')
    _,model,profile,ep=admitted_case(path,case_id)
    base=model.group.base
    if (base.max_live,base.max_ever_born,base.max_births_per_epoch)!=(2,2,2):raise Refusal('B017 frozen source cardinality changed')
    from ffbbp.d24at_birth_cell_envelopes import cell_sites,cell_epoch_emission
    prior=_source_pop_first_bounds(base)[2]
    a,b,c=tuple(f(x) for x in base.group_event_weights)
    gt=a+b+c
    if min(a,b,c)<=0 or gt<=0:raise Refusal('invalid initial group law')
    group_0={False:a+b,True:c}
    if sum(group_0.values(),Q(0))!=gt:raise Refusal('initial group event probability mismatch')
    from ffbbp.d24as_field_site_envelope import extent_weight,bounded_expectation_by_site
    def possible_group1(old_together,s):
        if s==1:return ((False,gt),)
        return ((False,b if old_together else a+b),(True,a+c if old_together else c))
    def masks(oldsites,oldtogether,s):
        u,v=tuple(f(base.survival_by_site[z]) for z in oldsites)
        gamma=f(base.population_coupling)
        G=exp_bounds(gamma*(1+int(oldtogether)))
        denominator=ordered(1-u*v+u*v*G[0],1-u*v+u*v*G[1])
        if not 0<denominator[0]<=denominator[1]:raise Refusal('invalid interacting population support')
        if s==1:
            weights=(((0,),u*(1-v)),((1,),(1-u)*v))
        elif s!=2:raise Refusal('not a survivor source event')
        if s==2:return (((0,1),ordered(u*v*G[0]/denominator[1],u*v*G[1]/denominator[0])),)
        return tuple((who,ordered(w/denominator[1],w/denominator[0])) for who,w in weights)
    def conditional_for_ids(oldbits,youngbits,ids):
        lower=upper=Q(1)
        for j,ident in enumerate(ids):
            for axis in (0,1):
                a,b=conditional_survivor_cell_mass(axis,oldbits[2*ident+axis],youngbits[2*j+axis])
                lower*=a;upper*=b
        return ordered(lower,upper)
    sites_cache={};old_cache={};second_cache={}
    def init_site(fi,oldbits,oldtogether):
        key=(fi,oldbits,oldtogether)
        if key not in sites_cache:sites_cache[key]=cell_sites(base,fi,cell_box(oldbits),oldtogether)
        return sites_cache[key]
    def first_emission(fi,oldbits,oldtogether,sites,extents):
        key=(fi,oldbits,oldtogether,sites,extents)
        if key not in old_cache:
            probs,responses=init_site(fi,oldbits,oldtogether)
            old_cache[key]=cell_epoch_emission(model,profile,ep[0],responses,sites,extents)
        return old_cache[key]
    def second_emission(fi,youngbits,parent_sites,parent_extents,new_together):
        key=(fi,youngbits,parent_sites,parent_extents,new_together)
        if key not in second_cache:
            n=len(youngbits)//2
            probs,responses=mixed_site_intervals(base,fi,cell_box(youngbits),n,parent_sites,new_together)
            likelihood={}
            for new_sites in probs:
                lower=upper=Q(0)
                for new_ext in product((0,1),repeat=n):
                    w=extent_weight(model,new_sites,new_ext,n,parent_extents)
                    l,u=cell_epoch_emission(model,profile,ep[1],responses,new_sites,new_ext)
                    lower+=w*l;upper+=w*u
                likelihood[new_sites]=ordered(lower,upper)
            second_cache[key]=bounded_expectation_by_site(probs,likelihood)
        return second_cache[key]
    result={}
    for name,s in (('2_births_one_survive_no_late',1),('2_births_two_survive_no_late',2)):
        lower=upper=Q(0);field_pair={}
        for fi0,fi1 in product((0,1),repeat=2):
            field=f(base.field_initial[fi0])*f(base.field_transition[fi0][fi1])
            subtotal_l=subtotal_u=Q(0)
            for oldbits in birth_bits(2):
                old_mass=parent_birth_mass(oldbits)
                for g0,group_mass in group_0.items():
                    site_probs,_=init_site(fi0,oldbits,g0)
                    for sites0 in product((0,1),repeat=2):
                        spr=site_probs[sites0]
                        masks_probs=masks(sites0,g0,s)
                        for ext0 in product((0,1),repeat=2):
                            e0weight=f(model.extent_initial_by_site[sites0[0]][ext0[0]])*f(model.extent_initial_by_site[sites0[1]][ext0[1]])
                            e0like=first_emission(fi0,oldbits,g0,sites0,ext0)
                            coeff_l=old_mass[0]*group_mass*spr[0]*e0weight*e0like[0]
                            coeff_u=old_mass[1]*group_mass*spr[1]*e0weight*e0like[1]
                            for ids,pmask in masks_probs:
                                old_prevsites=tuple(sites0[i] for i in ids)
                                old_prevext=tuple(ext0[i] for i in ids)
                                for youngbits in birth_bits(s):
                                    child_mass=conditional_for_ids(oldbits,youngbits,ids)
                                    # GROUP transitions follow the *same* group state as epoch 0.
                                    sec_l=sec_u=Q(0)
                                    for g1,gprob in possible_group1(g0,s):
                                        v=second_emission(fi1,youngbits,old_prevsites,old_prevext,g1)
                                        sec_l+=gprob*v[0];sec_u+=gprob*v[1]
                                    subtotal_l+=coeff_l*pmask[0]*child_mass[0]*sec_l
                                    subtotal_u+=coeff_u*pmask[1]*child_mass[1]*sec_u
            raw_l=field*prior[0]*subtotal_l;raw_u=field*prior[1]*subtotal_u
            if not 0<raw_l<=raw_u:raise Refusal('bad two-initial-entity source cell bounds')
            lower+=raw_l;upper+=raw_u
            field_pair[f'{fi0},{fi1}']={'lo':str(raw_l),'hi':str(raw_u)}
        result[name]={'lower_exact':str(lower),'upper_exact':str(upper),
                      'initial_group_and_survival_masks_jointly_enumerated':True,
                      'parent_sites_and_extents_linked_across_epochs':True,
                      'field_pair_terms':field_pair}
    return result
