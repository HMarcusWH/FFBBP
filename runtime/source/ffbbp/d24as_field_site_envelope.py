"""D24AS: source-scoped field-, site-, and extent-conditioned analytic envelopes.

NO numerical Beta quadrature or continuous-W TV here.  This is an add-only
conditional bounding argument over the two frozen B017 C06/C08 research laws.
It uses the fact that conditional Beta/spatial probabilities integrate to one;
spatial-site probabilities have conservative intervals obtained from every
candidate Gibbs potential. A finite-dimensional exact-rational LP then encloses
site-averaged observation likelihood for every possible continuous response W.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from pathlib import Path
import hashlib, json

from ffbbp.d24ar_global_envelope import (f,exp_bounds,gauss_clutter,mul,plus,scaled,ordered,lo,hi,
  Refusal, _source_pop_first_bounds,_event_conditional_bounds,HISTORY_CLASSES,PROTOCOL_SHA,CASE_SHAS)
from ffbbp.b017_build3_source_bounds import admitted_case

ALLOWED=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
D24AR_HASHES={
 'C06_B1_unavailable_unscheduled':'b3aec42fe64ac38148d100fb1ea71323372e4d01086c4477c26ea7ada1ff5231',
 'C08_B1_shift_minus025':'6ccef8d6f6fc48661d926e44b0061ae1ff0c20a57d565188a466fe32866ef75c'}

@lru_cache(maxsize=2048)
def exp_bound_cached(q):return exp_bounds(q)
@lru_cache(maxsize=2048)
def gauss_cached(m,mu,v):return gauss_clutter(m,mu,v)

def field_range(field):
    vals=tuple(f(v) for v in field)
    return (sum((min(Q(0),x) for x in vals),Q(0)),sum((max(Q(0),x) for x in vals),Q(0)))

def source_site_intervals(base,field,n,prev_sites=(),together=False):
    """All W∈[0,1]^(2n), normalized softmax probability interval per site tuple.

    Ordering convention: survivors occur first and are already ordered by ID;
    births follow. Their sites are ordered correspondingly. Site source potentials
    are strictly positive on admitted B017 worlds.
    """
    if not 0<=n<=base.max_live or len(prev_sites)>n or any(x not in (0,1) for x in prev_sites):
        raise Refusal('unsupported parent site profile')
    frlo,frhi=field_range(base.field_values[field]); b=base
    raw={};
    for sites in product((0,1),repeat=n):
        coef=Q(1)
        for j,site in enumerate(sites):
            a=b.motion_transition[prev_sites[j]][site] if j<len(prev_sites) else b.birth_site[site]
            coef*=f(a)
        if coef<=0:raise Refusal('nonpositive frozen candidate site factor')
        expr_lo=Q(0);expr_hi=Q(0)
        gain=f(b.field_motion_gain)
        for site in sites:
            sign=2*site-1
            a,bnd=(gain*sign*frlo,gain*sign*frhi)
            expr_lo+=min(a,bnd);expr_hi+=max(a,bnd)
        if n==2 and sites[0]==sites[1]:
            pair=f(b.group_motion_coupling if together else b.nongroup_motion_coupling)
            expr_lo+=pair;expr_hi+=pair
        e0=exp_bound_cached(expr_lo);e1=exp_bound_cached(expr_hi)
        raw[sites]=(coef*e0[0],coef*e1[1])
    if any(a<=0 or a>b for a,b in raw.values()):raise Refusal('invalid potential interval')
    bounds={}
    for key,(a,b) in raw.items():
        other_lo=sum((v[0] for k,v in raw.items() if k!=key),Q(0));other_hi=sum((v[1] for k,v in raw.items() if k!=key),Q(0))
        bounds[key]=ordered(a/(a+other_hi),b/(b+other_lo))
    if sum(x[0] for x in bounds.values())>1 or sum(x[1] for x in bounds.values())<1:
        raise Refusal('spatial site interval simplex infeasible')
    return bounds

def bounded_expectation_by_site(site_probs,site_likelihood):
    """Exact linear optimization over box constrained site simplex.

    A feasible true spatial softmax distribution must lie in the interval
    polytope. Greedy filling gives min/max Σp_i L_i; this remains a valid
    envelope even though the interval polytope contains extra distributions.
    """
    if site_probs.keys()!=site_likelihood.keys():raise Refusal('site key mismatch')
    keys=list(site_probs);total_lo=sum(site_probs[k][0] for k in keys)
    total_hi=sum(site_probs[k][1] for k in keys)
    if not 0<=total_lo<=1<=total_hi:raise Refusal('spatial probability interval infeasible')
    def extreme(direction):
        weights={k:site_probs[k][0] for k in keys}
        remaining=1-total_lo
        # Allocate residual to lowest lower-likelihood or highest upper-likelihood.
        sort=sorted(keys,key=lambda k:(site_likelihood[k][0] if direction=='lower' else -site_likelihood[k][1],k))
        for key in sort:
            cap=site_probs[key][1]-site_probs[key][0]
            inc=min(remaining,cap)
            weights[key]+=inc;remaining-=inc
        if remaining:raise Refusal('cannot fill site simplex')
        value=sum((weights[k]*(site_likelihood[k][0] if direction=='lower' else site_likelihood[k][1]) for k in keys),Q(0))
        return value
    return ordered(extreme('lower'),extreme('upper'))

def source_sensor_bound_given_site(model,pr,op,status,sign,field_range,sites,extents):
    s=model.observation.sensors[op.sensor_id]
    frlo,frhi=field_range
    gain=1+sign*f(pr.relative_count_gain)
    if gain<=0:raise Refusal('nonpositive nuisance gain')
    cl=gain*f(s['clutter_rate'])
    if cl<=0:raise Refusal('nonpositive clutter')
    target=[]
    ra=f(model.field_return_gain)*frlo;rb=f(model.field_return_gain)*frhi
    elow=exp_bound_cached(min(ra,rb))
    ehigh=exp_bound_cached(max(ra,rb))
    for site,extent in zip(sites,extents):
        z=site*model.observation.E+extent
        r=gain*f(s['rates'][z])
        target.append((z,r*elow[0],r*ehigh[1]))
    total_lo=cl+sum((x[1] for x in target),Q(0))
    total_hi=cl+sum((x[2] for x in target),Q(0))
    void=(exp_bound_cached(-total_hi)[0],exp_bound_cached(-total_lo)[1])
    if status=='UNAVAILABLE':
        if op.marks:raise Refusal('unavailable mark')
        return Q(1),Q(1)
    if status=='SCHEDULED_MISSING':
        if op.marks:raise Refusal('scheduled missing mark')
        off=1-f(pr.report_nonempty);slope=f(pr.report_nonempty)-f(pr.report_empty)
        return ordered(off+min(slope*void[0],slope*void[1]),off+max(slope*void[0],slope*void[1]))
    if status!='ACTIVE':raise Refusal('unmodeled status')
    if not op.marks:return scaled(void,f(pr.report_empty))
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Refusal('frozen scalar single-mark only')
    mark=op.marks[0][0];bias=sign*f(pr.mark_bias[0]);
    clpdf=gauss_cached(f(mark),f(s['clutter_mean'][0])+bias,f(s['clutter_covariance'][0][0]))
    emit_lo=cl*clpdf[0];emit_hi=cl*clpdf[1]
    for z,low,high in target:
        gp=gauss_cached(f(mark),f(s['means'][z][0])+bias,f(s['covariances'][z][0][0]))
        emit_lo+=low*gp[0];emit_hi+=high*gp[1]
    return scaled(mul(void,ordered(emit_lo,emit_hi)),f(pr.report_nonempty))

def source_likelihood_bound_given_site(model,profile,ep,field,sites,extents):
    if len(sites)!=len(extents):raise Refusal('site and extent arity differs')
    rho=f(profile.shared_state_probability);weights=((0,1-rho),(-1,rho/2),(1,rho/2))
    if sum(p for _,p in weights)!=1:raise Refusal('shared nuisance probability mass invalid')
    fr=field_range(model.group.base.field_values[field]);total=(Q(0),Q(0))
    for sign,prior in weights:
        v=(Q(1),Q(1))
        for op in ep.epoch.opportunities:
            r=source_sensor_bound_given_site(model,profile.sensors[op.sensor_id],op,ep.status(op.sensor_id),sign,fr,sites,extents)
            v=mul(v,r)
        total=plus(total,scaled(v,prior))
    return total

def extent_weight(model,sites,extents,prev_count=0,prev_extents=()):
    if len(sites)!=len(extents) or len(prev_extents)!=prev_count or prev_count>len(sites):
        raise Refusal('incorrect source extent arity')
    a=Q(1)
    for ix,(s,e) in enumerate(zip(sites,extents)):
        row=(model.extent_transition_by_site[s][prev_extents[ix]] if ix<prev_count else model.extent_initial_by_site[s])
        a*=f(row[e])
    return a

def averaged_site_epoch_bound(model,profile,ep,field,n,survivor_count=0,prev_sites=(),prev_extents=(),together=False):
    if len(prev_sites)!=survivor_count or len(prev_extents)!=survivor_count or n<survivor_count:
        raise Refusal('incompatible old survivor count')
    site_prob=source_site_intervals(model.group.base,field,n,prev_sites,together)
    site_likelihood={}
    for sites in site_prob:
        lower=Q(0);upper=Q(0)
        for ext in product((0,1),repeat=n):
            w=extent_weight(model,sites,ext,survivor_count,prev_extents)
            r=source_likelihood_bound_given_site(model,profile,ep,field,sites,ext)
            lower+=w*r[0];upper+=w*r[1]
        site_likelihood[sites]=ordered(lower,upper)
    return bounded_expectation_by_site(site_prob,site_likelihood)


def conditional_epoch_bound(model,profile,ep,field,n,survivors=0):
    if n<survivors or n>2 or survivors<0:raise Refusal('invalid admitted count')
    bounds=[]
    # Unknown parent sites/extents, selected group configuration, and birth/survival identities.
    for ps in product((0,1),repeat=survivors):
        for pe in product((0,1),repeat=survivors):
            for together in ((False,True) if n==2 else (False,)):
                bounds.append(averaged_site_epoch_bound(model,profile,ep,field,n,survivors,ps,pe,together))
    if not bounds:raise Refusal('no legal group/site parents')
    return ordered(min(a for a,b in bounds),max(b for a,b in bounds))

# Strict input hashes for inherited, independently stored mathematical evidence.
Q2_MANIFEST_SHAS={
 'C06_B1_unavailable_unscheduled':'a8d069f7e1665621af296facf38d03ac40ce19a695aa5d99cc8045c8372adcb6',
 'C08_B1_shift_minus025':'a9896a1563575f6997702ae341fd6a1a4c8cef87b7879076fa59b56d47e02b1b'}
D24AQ_WITNESS_SHA='1fba04da5fc5b60b601f51fcd4b2271b8f0c46afa78eba5805cacd34bc7291a3'


def checked_json(path,sha):
    p=Path(path)
    if not p.is_file() or p.is_symlink():raise Refusal('missing or untrusted source file')
    data=p.read_bytes()
    if hashlib.sha256(data).hexdigest()!=sha:raise Refusal('source evidence file digest mismatch')
    return json.loads(data)


def compute(protocol_path,case_id,prior_dir,q2dir,pointwise_path=None):
    """Produce a candidate scoped source-conditional continuous-to-q2 W-free bound.

    The refinement uses valid intervals on P(site|W) for all W and an exact
    optimization over box-constrained spatial simplices. The source-integral
    lower/upper history envelopes do not use discrete q2 nodes as a substitute
    for continuous Beta integration. They do retain the previous D24AR
    source-model, exp/Gaussian normalizer and Beta-tower premises.
    """
    proto=Path(protocol_path)
    if not proto.is_file() or proto.is_symlink() or hashlib.sha256(proto.read_bytes()).hexdigest()!=PROTOCOL_SHA:
        raise Refusal('not frozen D24R source protocol')
    if case_id not in ALLOWED:raise Refusal('only original C06/C08 admitted')
    _,m,p,epochs=admitted_case(proto,case_id)
    b=m.group.base
    if (b.max_live,b.max_ever_born,b.site_count)!=(2,2,2) or len(b.field_values)!=2 or m.observation.E!=2:
        raise Refusal('frozen B017 finite shape mismatch')
    inherited=checked_json(Path(prior_dir)/(case_id+'.D24AR_GLOBAL.json'),D24AR_HASHES[case_id])
    if inherited['model_sha256']!=m.model_digest or inherited['protocol_sha256']!=PROTOCOL_SHA or inherited['observation_sha256']!=CASE_SHAS[case_id]:
        raise Refusal('predecessor uses incompatible original law')
    if inherited.get('continuous_to_q2_posterior_error_certified') is not False:
        raise Refusal('predecessor illegally elevated source claim')
    q2=checked_json(Path(q2dir)/(case_id+'.indexed_q2_manifest.json'),Q2_MANIFEST_SHAS[case_id])
    bfile=Path(q2dir)/(case_id+'.indexed_q2.bin')
    if q2.get('case_id')!=case_id or q2.get('protocol_sha256')!=PROTOCOL_SHA or q2.get('model_sha256')!=m.model_digest:
        raise Refusal('incompatible indexed source law')
    if not bfile.is_file() or bfile.is_symlink() or bfile.stat().st_size!=1153156*9 or hashlib.sha256(bfile.read_bytes()).hexdigest()!=q2.get('data_sha256'):
        raise Refusal('indexed q2 bytes changed')
    qmass=[int(x) for x in q2['implicit_joint_mass_scaled']]
    den=int(q2['normalizer_mass_scaled'])
    if len(qmass)!=12 or not den>0 or sum(qmass)!=den or min(qmass)<0:raise Refusal('indexed source q2 mass invalid')
    qvals=tuple(Q(sum(qmass[4*j:4*j+4]),den) for j in range(3))
    if [str(v) for v in qvals]!=inherited['source_finite_q2_count_posterior_exact']:
        raise Refusal('indexed source q2 projection changed')
    if pointwise_path is not None:
        prior=checked_json(pointwise_path,D24AQ_WITNESS_SHA)
        if not any(z.get('case_id')==case_id for z in prior['cases']):raise Refusal('independent pointwise case absent')
    gt=sum((f(v) for v in b.group_event_weights),Q(0))
    if gt<=0:raise Refusal('group row mass invalid')
    init=_source_pop_first_bounds(b)
    next_pop={k:_event_conditional_bounds(b,k)[0] for k in range(3)}
    epoch_memo={};
    def at(t,field,n,s):
        key=(t,field,n,s)
        if key not in epoch_memo:
            epoch_memo[key]=conditional_epoch_bound(m,p,epochs[t],field,n,s)
        return epoch_memo[key]
    history=[]
    for name,k,s,j in HISTORY_CLASSES:
        lower=upper=Q(0)
        for first_field in range(2):
            for second_field in range(2):
                ff=f(b.field_initial[first_field])*f(b.field_transition[first_field][second_field])*gt**2
                l0,u0=at(0,first_field,k,0)
                l1,u1=at(1,second_field,s+j,s)
                ip=init[k];nxt=next_pop[k][(s,j)]
                lower+=ff*ip[0]*nxt[0]*l0*l1
                upper+=ff*ip[1]*nxt[1]*u0*u1
        old=next(z for z in inherited['source_history_classes'] if z['history']==name)
        oldlo,oldhi=Q(old['source_integral_lower_exact']),Q(old['source_integral_upper_exact'])
        L=max(lower,oldlo);U=min(upper,oldhi)
        if not 0<L<=U:raise Refusal('new history bounds inconsistent with old')
        history.append({'history':name,'first_births':k,'survivors':s,'late_births':j,
            'lower_exact':str(L),'upper_exact':str(U),
            'unintersected_field_site_bound_lower_exact':str(lower),
            'unintersected_field_site_bound_upper_exact':str(upper)})
    zlo=max(sum((Q(z['lower_exact']) for z in history),Q(0)),Q(inherited['global_continuous_evidence_lower_exact']))
    zhi=min(sum((Q(z['upper_exact']) for z in history),Q(0)),Q(inherited['global_continuous_evidence_upper_exact']))
    if not 0<zlo<=zhi:raise Refusal('new global evidence interval invalid')
    count_intervals=[]
    for i in range(3):
        selected=[z for z in history if z['survivors']+z['late_births']==i]
        other=[z for z in history if z['survivors']+z['late_births']!=i]
        a=sum((Q(z['lower_exact']) for z in selected),Q(0))
        bb=sum((Q(z['upper_exact']) for z in selected),Q(0))
        c=sum((Q(z['lower_exact']) for z in other),Q(0))
        d=sum((Q(z['upper_exact']) for z in other),Q(0))
        low=max(a/(a+d),a/zhi)
        high=min(bb/(bb+c),bb/zlo,Q(1))
        if not 0<=low<=high<=1:raise Refusal('bad count posterior interval')
        count_intervals.append((low,high))
    corrected=[]
    for i,(a,bnd) in enumerate(count_intervals):
        other_lo=sum((v[0] for j,v in enumerate(count_intervals) if j!=i),Q(0))
        other_hi=sum((v[1] for j,v in enumerate(count_intervals) if j!=i),Q(0))
        a=max(a,1-other_hi)
        bnd=min(bnd,1-other_lo)
        if a>bnd:raise Refusal('posterior simplex conflict')
        corrected.append((a,bnd))
    tv=max(max(abs(qvals[i]-ab[0]),abs(qvals[i]-ab[1])) for i,ab in enumerate(corrected))
    parent_tv=Q(inherited['continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_exact'])
    if not tv<=parent_tv:raise Refusal('candidate cannot weaken archived D24AR bound')
    return {'schema':'FFBBP_D24AS_FIELD_SITE_CONDITIONAL_CONTINUOUS_BETA_ENVELOPE_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY',
        'case_id':case_id,'protocol_sha256':PROTOCOL_SHA,'model_sha256':m.model_digest,'observation_sha256':CASE_SHAS[case_id],
        'd24ar_certificate_sha256':D24AR_HASHES[case_id],
        'build3i3_index_manifest_sha256':Q2_MANIFEST_SHAS[case_id],
        'D24AQ_pointwise_sha256':D24AQ_WITNESS_SHA if pointwise_path is not None else None,
        'bounds_are_conditional_on_original_source_mathematical_law':True,
        'exact_binary64_source_rows_and_group_mass_retained':True,
        'field_markov_two_state_joint_masses_enumerated_exact_dyadics':True,
        'all_site_gibbs_potential_intervals_over_full_W_hypercube':True,
        'conditional_spatial_site_simplex_LP_optimized_exact_rationals':True,
        'site_extent_discrete_branches_summed_at_each_epoch':True,
        'shared_nuisance_marginalized_once_per_epoch':True,
        'Beta_birth_and_survivor_conditional_density_integrated_by_normalization':True,
        'all_10_source_physical_history_classes_covered':True,
        'history_envelopes':history,
        'source_evidence_lower_exact':str(zlo),'source_evidence_upper_exact':str(zhi),
        'field_conditioned_response_intervals':[[str(v) for v in field_range(x)] for x in b.field_values],
        'field_count_survivor_conditional_epoch_bounds':{
            f'{t},{ff},{n},{s}':[str(v) for v in z] for (t,ff,n,s),z in sorted(epoch_memo.items())},
        'source_issued_finite_q2_COUNT_posterior_exact':[str(x) for x in qvals],
        'W_free_terminal_count_intervals':[
            {'terminal_count':i,'lower_exact':str(ab[0]),'upper_exact':str(ab[1])} for i,ab in enumerate(corrected)],
        'D24AR_source_count_TV_upper_exact':str(parent_tv),
        'D24AS_source_count_TV_upper_exact':str(tv),
        'D24AS_source_count_TV_upper_outward_12dp':str(Q(-((-tv.numerator*10**12)//tv.denominator),10**12)),
        'one_percent_source_count_accuracy_certified':tv<=Q(1,100),
        'global_exact_real_source_instruction_interval_DAG_fully_proved':False,
        'continuous_W_vs_atomic_q2_full_TV_small_certified':False,
        'full_jHGCO_or_real_world_causal_claim_certified':False,
        'full_original_backlog_task_accepted':False,
        'decision':'PASS_SCOPED_ANALYTIC_FIELD_SITE_SOURCE_ENVELOPES_HIGH_FIDELITY_NUMERIC_INCONCLUSIVE'}
