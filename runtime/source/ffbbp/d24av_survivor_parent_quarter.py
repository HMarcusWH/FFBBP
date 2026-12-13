"""D24AV rigorous parent-weight quarter cell continuation.

PRIVATE / SOFT_ONLY / SOURCE-CONDITIONAL. All source ancestors immutable.
Initial axis 0 is partitioned into quarters (rather than halves), initial
axis 1 stays in halves. Survivor child axes remain in halves. Survivor
Beta CDFs at all parent quarter endpoints are enclosed rationally by a
unimodal-density integration, without scipy numerical CDF assumptions.
"""
from __future__ import annotations
from fractions import Fraction as Q
from functools import lru_cache
from math import isqrt
from itertools import product
from pathlib import Path
import hashlib

from ffbbp.d24au_survivor_beta_cells import (
    SURVIVOR_CLASSES, D24AT_DIGESTS, BETA_INITIAL, birth_bits, cell_box,
    survivor_beta_half_cdf, conditional_survivor_cell_mass, mixed_site_intervals,
    _source_pop_first_bounds, ordered, Refusal, f, exp_bounds,
    CASES, PROTOCOL_SHA, CASE_SHAS, admitted_case, cell_epoch_emission,
    extent_weight, bounded_expectation_by_site, checked_json,
)
from ffbbp.d24ar_global_envelope import sqrt_bounds
from ffbbp.d24at_birth_cell_envelopes import birth_cell_mass

D24AU_DIGESTS={
 'C06_B1_unavailable_unscheduled':'dbbb1215e0b9fc569c147c2d8c6fe7b1cdc347c443ac19eadf93430a3096dd3e',
 'C08_B1_shift_minus025':'7b60b203636046a8e3cfd744b5d67036457323250d4bcd1ce4916f66452f6cb8',
}

SCALE=1<<68

def _pow_fixed(t:Q,exponent:Q):
    """Positive rational t in [0,1], exponent p/q>=0, q<=4.

    Return integer lower and upper of SCALE*t**exponent, using only
    exact integer nth roots (no floating point or sampling).
    """
    t,e=Q(t),Q(exponent)
    if not Q(0)<=t<=Q(1) or not e>0 or e.denominator not in (1,2,4):
        raise Refusal('out of scope rational fourth root')
    num=t.numerator**e.numerator * SCALE**e.denominator
    den=t.denominator**e.numerator
    z=num//den
    q=e.denominator
    lower=z if q==1 else (isqrt(z) if q==2 else isqrt(isqrt(z)))
    upper=lower if lower**q*den==num else lower+1
    return lower,upper

@lru_cache(maxsize=20000)
def _density_fixed(t:Q,a:Q,b:Q):
    """Outward fixed-point beta unnormalised density g(x), a,b>1."""
    t,a,b=Q(t),Q(a),Q(b)
    if not Q(0)<=t<=1 or min(a,b)<=1:raise Refusal('unsupported beta density')
    if t in (0,1):return 0,0
    x=_pow_fixed(t,a-1);y=_pow_fixed(1-t,b-1)
    lo=x[0]*y[0]//SCALE
    hi=(x[1]*y[1]+SCALE-1)//SCALE
    return lo,hi

@lru_cache(maxsize=8)
def _beta_half_rational_enclosure(a:Q,b:Q,n:int=1024):
    """Complete [0,1] support enclosure of Beta(a,b) CDF at 1/2.

    Uses exact grid partition and unimodality of unnormalised density.
    Each subcell min occurs at an endpoint; max occurs at an endpoint
    or at mode (a-1)/(a+b-2) when mode belongs to the cell. Strict
    outward fixed-point integer roots enclose density at every extremum.
    """
    a,b=Q(a),Q(b)
    if not a>1 or not b>1 or n not in (256,512,1024,2048,4096):
        raise Refusal('unsupported beta integration domain')
    mode=(a-1)/(a+b-2)
    d_lo=d_hi=N_lo=N_hi=0
    gm=_density_fixed(mode,a,b)[1]
    for i in range(n):
        left,right=Q(i,n),Q(i+1,n)
        gl=_density_fixed(left,a,b);gr=_density_fixed(right,a,b)
        minimum=min(gl[0],gr[0])
        maximum=max(gl[1],gr[1])
        if left<=mode<=right:maximum=max(maximum,gm)
        d_lo+=minimum;d_hi+=maximum
        if i<n//2:N_lo+=minimum;N_hi+=maximum
    if not 0<N_lo<=N_hi<d_hi or d_lo<=0:raise Refusal('Beta integral positivity failure')
    v=ordered(Q(N_lo,d_hi),Q(N_hi,d_lo))
    if not 0<v[0]<=v[1]<1:raise Refusal('Beta CDF not strictly inside (0,1)')
    return v

@lru_cache(maxsize=5)
def survivor_axis0_half_cdf_at_parent_quarter(endpoint:int):
    if endpoint not in (0,1,2,3,4):raise Refusal('invalid parent quarter endpoint')
    if endpoint%2==0:
        return survivor_beta_half_cdf(0,Q(endpoint,4))
    if endpoint==1:
        return _beta_half_rational_enclosure(Q(17,4),Q(35,4))
    if endpoint==3:
        lo,hi=_beta_half_rational_enclosure(Q(17,4),Q(35,4))
        return ordered(1-hi,1-lo)
    raise Refusal('unsupported conditional Beta endpoint')

@lru_cache(maxsize=8)
def survivor_axis0_parent_quarter_cell(parent_quarter:int,child_half:int):
    """Conditional child-half mass, uniform in parent quarter interval.

    Family has monotone likelihood ratio in survivor child W. Thus
    F(1/2|u) decreases with parent u and endpoint intervals suffice.
    """
    if parent_quarter not in (0,1,2,3) or child_half not in (0,1):
        raise Refusal('invalid parent quarter/child half')
    a=survivor_axis0_half_cdf_at_parent_quarter(parent_quarter)
    b=survivor_axis0_half_cdf_at_parent_quarter(parent_quarter+1)
    if a[0]<b[1]:raise Refusal('source survivor beta stochastic order violated')
    return (b[0],a[1]) if child_half==0 else (1-a[1],1-b[0])

@lru_cache(maxsize=4)
def newborn_axis0_quarter_mass(index:int):
    if index not in (0,1,2,3):raise Refusal('invalid newborn quarter')
    def cdf(x):return 3*x*x-2*x*x*x
    v=cdf(Q(index+1,4))-cdf(Q(index,4))
    return v,v

def quarter_parent_cells(n):
    if n not in (1,2):raise Refusal('invalid frozen source cardinality')
    return product(*[product(range(4),range(2)) for _ in range(n)])

def quarter_parent_box(oldcodes):
    if len(oldcodes) not in (1,2):raise Refusal('invalid parent code count')
    for i,j in oldcodes:
        if i not in (0,1,2,3) or j not in (0,1):raise Refusal('invalid parent quarter-half code')
    return tuple(((Q(i,4),Q(i+1,4)),(Q(j,2),Q(j+1,2))) for i,j in oldcodes)

def parent_joint_birth_mass(oldcodes):
    lo=hi=Q(1)
    for i,j in oldcodes:
        a,b=newborn_axis0_quarter_mass(i)
        c,d=birth_cell_mass(1,j)
        lo*=a*c;hi*=b*d
    return ordered(lo,hi)

def conditional_survivor_child_mass(oldcodes,childbits,ids,late_births:int):
    """Source survivor identities retained; newborn late child separate law."""
    if len(childbits)!=2*(len(ids)+late_births):raise Refusal('child source arity')
    lo=hi=Q(1)
    for index,old_id in enumerate(ids):
        c0,c1=childbits[2*index:2*index+2]
        p0,p1=oldcodes[old_id]
        a,b=survivor_axis0_parent_quarter_cell(p0,c0)
        c,d=conditional_survivor_cell_mass(1,p1,c1)
        lo*=a*c;hi*=b*d
    for index in range(len(ids),len(ids)+late_births):
        a,b=birth_cell_mass(0,childbits[2*index])
        c,d=birth_cell_mass(1,childbits[2*index+1])
        lo*=a*c;hi*=b*d
    return ordered(lo,hi)

def one_survivor_k1_parentquarter_coupled(protocol,case_id,source_dir):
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
            site_cache[key]=cell_sites(base,fi,quarter_parent_box(old_bits),False)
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
            for oldbits in quarter_parent_cells(1):
                p_old=parent_joint_birth_mass(oldbits)
                siteprob,_=prior_site(f0,oldbits)
                for site0 in (0,1):
                    ps=siteprob[(site0,)];pevent=event(site0,j)
                    for ext0 in (0,1):
                        pext=f(m.extent_initial_by_site[site0][ext0])
                        prior_em=oldlike(f0,oldbits,site0,ext0)
                        lcommon=p_old[0]*ps[0]*pext*prior_em[0]*pevent[0]
                        ucommon=p_old[1]*ps[1]*pext*prior_em[1]*pevent[1]
                        for youngbits in birth_bits(n):
                            pc=conditional_survivor_child_mass(oldbits,youngbits,(0,),j)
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



def certify(protocol,case_id,source_dir):
    """Strictly intersect new source bounds with D24AU and recompute same
    W-free terminal cardinality posterior. No asserted improvement unless
    both source-conditional enclosures have a nonempty intersection.
    """
    if case_id not in CASES:raise Refusal('unadmitted B017 observation')
    source=Path(source_dir)
    prior=checked_json(source/'evidence/d24au_survivor_cells'/(case_id+'.D24AU_CERT.json'),D24AU_DIGESTS[case_id])
    new=one_survivor_k1_parentquarter_coupled(protocol,case_id,source_dir)
    expected=['1_births_survive_1_late','1_births_survive_no_late']
    if set(new)!=set(expected):raise Refusal('lost one-parent survivor history')
    previous={h['history']:h for h in prior['history_intervals']}
    extra={}
    for name in expected:
        old=previous[name];fresh=new[name]
        L,U=Q(old['lower_exact']),Q(old['upper_exact'])
        nl,nu=Q(fresh['lower_exact']),Q(fresh['upper_exact'])
        a,b=max(L,nl),min(U,nu)
        if not 0<a<=b:raise Refusal('new parent-quarter bound inconsistent with prior')
        extra[name]={'lower_exact':str(a),'upper_exact':str(b),'prior_lower_exact':str(L),
            'prior_upper_exact':str(U),'quarter_raw_lower_exact':str(nl),
            'quarter_raw_upper_exact':str(nu),'field_pairs':fresh['field_pair_terms'],
            'strictly_improved':a>L or b<U}
    history=[]
    for h in prior['history_intervals']:
        x=extra.get(h['history']); lo=x['lower_exact'] if x else h['lower_exact']
        hi=x['upper_exact'] if x else h['upper_exact']
        history.append({'history':h['history'],'terminal_count':h['terminal_count'],
            'lower_exact':lo,'upper_exact':hi,'parentquarter_compared':bool(x)})
    zl=max(Q(prior['continuous_evidence_lower_exact']),sum((Q(z['lower_exact']) for z in history),Q(0)))
    zu=min(Q(prior['continuous_evidence_upper_exact']),sum((Q(z['upper_exact']) for z in history),Q(0)))
    if not 0<zl<=zu:raise Refusal('positive evidence floor lost')
    posterior=[]
    for n in range(3):
        yes=[z for z in history if z['terminal_count']==n]
        no=[z for z in history if z['terminal_count']!=n]
        al=sum((Q(z['lower_exact']) for z in yes),Q(0))
        au=sum((Q(z['upper_exact']) for z in yes),Q(0))
        bl=sum((Q(z['lower_exact']) for z in no),Q(0))
        bu=sum((Q(z['upper_exact']) for z in no),Q(0))
        posterior.append([max(al/(al+bu),al/zu),min(au/(au+bl),au/zl,Q(1))])
    for i in range(3):
        posterior[i][0]=max(posterior[i][0],Q(1)-sum((posterior[j][1] for j in range(3) if j!=i),Q(0)))
        posterior[i][1]=min(posterior[i][1],Q(1)-sum((posterior[j][0] for j in range(3) if j!=i),Q(0)))
        if not Q(0)<=posterior[i][0]<=posterior[i][1]<=Q(1):raise Refusal('no feasible cardinality posterior')
    q=[Q(x) for x in prior['finite_q2_count_posterior_exact']]
    if len(q)!=3 or sum(q)!=1:raise Refusal('frozen q2 source law changed')
    tv=max(max(abs(q[n]-a),abs(q[n]-b)) for n,(a,b) in enumerate(posterior))
    oldtv=Q(prior['D24AU_count_TV_upper_exact'])
    if tv>oldtv:raise Refusal('parent quarter source refinement weakened inherited result')
    return {'schema':'FFBBP_D24AV_PARENT_AXIS0_QUARTER_K1_SCOPED_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case_id,
        'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case_id],
        'parent_D24AU_sha256':D24AU_DIGESTS[case_id],
        'quarter_parent_axis':0,'parent_axis0_cell_count':4,
        'parent_axis1_cell_count':2,'child_axis0_cell_count':2,'child_axis1_cell_count':2,
        'k2_quarter_refinement_status':'OPEN',
        'survivor_Beta_conditional_parent_dependence_preserved':True,
        'two_k1_survivor_histories_refined':expected,
        'two_k2_survivor_histories_retained_D24AU':
            ['2_births_one_survive_no_late','2_births_two_survive_no_late'],
        'strictly_improved_survivor_histories':sum(v['strictly_improved'] for v in extra.values()),
        'survivor_history_details':extra,'history_intervals':history,
        'continuous_evidence_lower_exact':str(zl),'continuous_evidence_upper_exact':str(zu),
        'count_posterior_intervals':[{'count':n,'lo':str(a),'hi':str(b)} for n,(a,b) in enumerate(posterior)],
        'finite_q2_count_posterior_exact':[str(x) for x in q],
        'D24AU_count_TV_upper_exact':str(oldtv),'D24AV_count_TV_upper_exact':str(tv),
        'high_fidelity_status':'NUMERIC_INCONCLUSIVE',
        'full_source_instruction_exact_real_DAG_certified':False,
        'one_percent_terminal_count_accuracy_proved':False,
        'continuous_vs_atomic_W_full_TV_bounded_small':False,
        'real_world_calibration_or_operational_authorization':False,
        'B001_B068_new_full_task_acceptances':0}
