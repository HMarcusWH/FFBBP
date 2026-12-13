"""D24AR conservative global original B017 continuous-weight evidence envelope.

A source-locked, *analytic* envelope over ALL discrete branches and ALL continuous
Beta weights without enumerating cells. Integrates each normalized conditional
Beta/finite transition analytically by the tower property. The exact dyadic
field/group/extent *row mass defects* are bounded instead of assumed zero.

This DOES NOT provide individual 10-history continuous integral intervals or
continuous-q2 error. PRIVATE/SOFT_ONLY.
"""
from __future__ import annotations
from fractions import Fraction as Q
from math import factorial, isqrt
from pathlib import Path
import hashlib

from .b017_build3_source_bounds import admitted_case, PROTOCOL_SHA, CASE_SHAS

class Refusal(ValueError): pass

D=10**28

def f(x):
    if isinstance(x,Q):return x
    if type(x) is bool:raise Refusal('boolean is not a rational coefficient')
    if type(x) is int:return Q(x)
    if type(x) is float:
        if not (-float('inf')<x<float('inf')):raise Refusal('nonfinite source binary64')
        return Q.from_float(x)
    try:
        import numpy as np
        if isinstance(x,np.float64):return f(float(x))
    except ImportError:pass
    raise Refusal('only source binary64, int, and explicit exact rational permitted')

def lo(x):return Q(x.numerator*D//x.denominator,D)
def hi(x):return Q(-((-x.numerator*D)//x.denominator),D)
def ordered(a,b):
    if not (a<=b):raise Refusal('inverted enclosure')
    return lo(a),hi(b)

def exp_bounds(x:Q):
    """Independent exact rational Taylor enclosure, |x| <= 16.

    For x>=0 choose n>=2x, z=x/n<=1/2. Series S_28<=e^z<=S_28+T,
    where T=z^29/29! / (1-z/30). Raising to n gives a sound bracket.
    For negative exponent use reciprocals, correctly reversing endpoints.
    """
    x=f(x)
    if abs(x)>16:raise Refusal('outside rigorously bounded Taylor range')
    if x<0:
        a,b=exp_bounds(-x)
        return ordered(Q(1,b),Q(1,a))
    n=max(1,(2*x.numerator+x.denominator-1)//x.denominator)
    z=x/n
    s=sum((z**k/factorial(k) for k in range(29)),Q(0))
    tail=z**29/Q(factorial(29))/(1-z/30)
    return ordered(s**n,(s+tail)**n)

def sqrt_bounds(q:Q):
    q=f(q)
    if q<=0:raise Refusal('positive root required')
    n=isqrt((q.numerator*D*D)//q.denominator)
    a,b=Q(n,D),Q(n+1,D)
    if not a*a<=q<=b*b:raise Refusal('root bracket arithmetic invalid')
    return a,b

def gauss_clutter(mark,mean,var):
    """Conservative Gaussian density enclosure, 3<pi<22/7.
    All mark, mean, variance source floats interpreted as exact dyadics.
    """
    mark,mean,var=map(f,(mark,mean,var))
    if var<=0:raise Refusal('nonpositive variance')
    en=exp_bounds(-(mark-mean)**2/(2*var))
    denlo=sqrt_bounds(6*var)[0]
    denhi=sqrt_bounds(Q(44,7)*var)[1]
    return ordered(en[0]/denhi,en[1]/denlo)

def gaussian_target_sup(var):
    # g(x;mu,var) <= 1/sqrt(2*pi*var) <= 1/sqrt(6*var)
    var=f(var)
    if var<=0:raise Refusal('nonpositive target variance')
    return hi(Q(1)/sqrt_bounds(6*var)[0])

def mul(x,y):return ordered(x[0]*y[0],x[1]*y[1])
def plus(x,y):return ordered(x[0]+y[0],x[1]+y[1])
def scaled(x,p):
    if p<0:raise Refusal('negative scale')
    return ordered(x[0]*p,x[1]*p)

def field_response_cap(base):
    """Global linear response range on all field modes, w_j in [0,1]."""
    rows=[]
    for vals in base.field_values:
        vs=tuple(f(v) for v in vals)
        rows.append((sum((min(Q(0),z) for z in vs),Q(0)),
                     sum((max(Q(0),z) for z in vs),Q(0))))
    return min(x[0] for x in rows),max(x[1] for x in rows)

def row_defect_enclosure(model):
    """Raw original source coefficients are NOT silently assumed stochastic."""
    b=model.group.base
    fint=sum((f(v) for v in b.field_initial),Q(0))
    ft=[sum((f(v) for v in row),Q(0)) for row in b.field_transition]
    gt=sum((f(v) for v in b.group_event_weights),Q(0))
    ext=[sum((f(x) for x in row),Q(0)) for row in model.extent_initial_by_site]
    ext.extend(sum((f(x) for x in row),Q(0)) for rows in model.extent_transition_by_site for row in rows)
    if not all(z>0 for z in (fint,gt,*ft,*ext)):raise Refusal('invalid source row sum')
    if b.max_live!=2 or b.max_ever_born!=2 or b.site_count!=2 or len(b.field_values)!=2:
        raise Refusal('only frozen two-entity B017 source admitted')
    emin=min(Q(1),*ext); emax=max(Q(1),*ext)
    # At most 2 extents in each of 2 epochs, no other non-stochastic
    # finite kernels. The field row at t1 depends on the prior field.
    mass_lo=fint*min(ft)*gt**2*emin**4
    mass_hi=fint*max(ft)*gt**2*emax**4
    return mass_lo,mass_hi,{'field_initial_sum':str(fint),
          'field_transition_row_sums':[str(v) for v in ft],
          'group_event_raw_sum':str(gt),
          'extent_row_sums':[str(x) for x in ext],
          'lower_raw_total_mass':str(mass_lo),
          'upper_raw_total_mass':str(mass_hi),
          'requires_conditional_Beta_population_and_spatial_normalizers':True}

def one_sensor_interval(model,pr,op,status,sign,frlo,frhi,empty_only=False,live_count=None):
    source=model.observation.sensors[op.sensor_id]
    rho=f(pr.relative_count_gain);gain=1+sign*rho
    if not gain>0:raise Refusal('nonpositive sign-dependent count gain')
    report_empty=f(pr.report_empty);report_nonempty=f(pr.report_nonempty)
    if not 0<report_empty<=1 or not 0<report_nonempty<=1:raise Refusal('invalid report probabilities')
    cl=gain*f(source['clutter_rate'])
    if cl<=0:raise Refusal('original clutter positivity required')
    rates=[f(x) for x in source['rates']]
    if any(z<=0 for z in rates):raise Refusal('nonpositive target rate')
    exponent_lower=f(model.field_return_gain)*frlo
    exponent_upper=f(model.field_return_gain)*frhi
    if exponent_lower>exponent_upper:exponent_lower,exponent_upper=exponent_upper,exponent_lower
    if live_count is not None and (type(live_count) is not int or not 0<=live_count<=model.group.base.max_live):
        raise Refusal('invalid source count-conditioned envelope')
    n_lo=0 if empty_only or live_count is None else live_count
    n_hi=0 if empty_only else model.group.base.max_live if live_count is None else live_count
    total_lo=cl+n_lo*gain*min(rates)*exp_bounds(exponent_lower)[0]
    total_hi=cl+n_hi*gain*max(rates)*exp_bounds(exponent_upper)[1]
    if total_hi>16:raise Refusal('outside certified total-rate scope')
    void=ordered(exp_bounds(-total_hi)[0],exp_bounds(-total_lo)[1])
    if status=='UNAVAILABLE':
        if len(op.marks):raise Refusal('unavailable cannot emit mark')
        return Q(1),Q(1)
    if status=='SCHEDULED_MISSING':
        if len(op.marks):raise Refusal('scheduled missing with mark')
        offset=1-report_nonempty;slope=report_nonempty-report_empty
        return ordered(offset+min(slope*void[0],slope*void[1]),
                       offset+max(slope*void[0],slope*void[1]))
    if status!='ACTIVE':raise Refusal('unmodeled sensor status')
    if not op.marks:return scaled(void,report_empty)
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Refusal('only frozen one scalar mark admitted')
    mark=op.marks[0][0]
    bias=sign*f(pr.mark_bias[0]);cmean=f(source['clutter_mean'][0])+bias
    gcl=gauss_clutter(mark,cmean,source['clutter_covariance'][0][0])
    target_min=Q(0)
    if n_lo:
        possible_gauss=[gauss_clutter(mark,f(source['means'][i][0])+bias,source['covariances'][i][0][0])[0] for i in range(len(source['rates']))]
        target_min=(total_lo-cl)*min(possible_gauss)
    lower_mark=cl*gcl[0]+target_min
    target_gauss=max(gaussian_target_sup(z[0][0]) for z in source['covariances'])
    upper_mark=cl*gcl[1]+(total_hi-cl)*target_gauss
    return scaled(mul(void,ordered(lower_mark,upper_mark)),report_nonempty)

def epoch_interval(model,profile,ep,frlo,frhi,empty_only=False,live_count=None):
    rho=f(profile.shared_state_probability)
    if not 0<=rho<=1:raise Refusal('invalid nuisance prior')
    weights=((0,1-rho),(-1,rho/2),(1,rho/2))
    if sum((p for _,p in weights),Q(0))!=1:raise Refusal('nuisance must be one shared sign')
    total=(Q(0),Q(0));sign_rows=[]
    for sign,p in weights:
        product_interval=(Q(1),Q(1));one={}
        for op in ep.epoch.opportunities:
            status=ep.status(op.sensor_id)
            q=one_sensor_interval(model,profile.sensors[op.sensor_id],op,status,sign,frlo,frhi,empty_only,live_count)
            one[op.sensor_id]=[str(z) for z in q]
            product_interval=mul(product_interval,q)
        sign_rows.append({'sign':sign,'prior':str(p),'joint_interval':[str(v) for v in product_interval],
                          'per_sensor':one})
        total=plus(total,scaled(product_interval,p))
    if not 0<total[0]<=total[1]:raise Refusal('source selected epoch likelihood not strictly bounded')
    return total,sign_rows

def compute(protocol_path,case_id):
    path=Path(protocol_path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('original source protocol identity mismatch')
    if case_id not in CASE_SHAS or case_id not in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):
        raise Refusal('frozen original C06/C08 only')
    _,m,p,ep=admitted_case(path,case_id)
    b=m.group.base
    frlo,frhi=field_response_cap(b)
    mlo,mhi,defects=row_defect_enclosure(m)
    epochs=[];empty=[];by_epoch=[]
    for e in ep:
        interval,signs=epoch_interval(m,p,e,frlo,frhi)
        ei,es=epoch_interval(m,p,e,frlo,frhi,empty_only=True)
        epochs.append(interval);empty.append(ei);by_epoch.append({'epoch':e.epoch.epoch,'bounds':list(map(str,interval)),'signs':signs})
    lower=mlo*epochs[0][0]*epochs[1][0]
    upper=mhi*epochs[0][1]*epochs[1][1]
    if not 0<lower<=upper:raise Refusal('global original continuous evidence invalid')
    # A specific globally admitted zero-birth two-epoch path: field0 -> field0,
    # group STAY empty, clutter/reporting observations only. This is a true
    # W-free submeasure; everything else contributes nonnegative mass.
    gamma=f(b.population_coupling); lam=f(b.birth_rate)
    zlo,zhi=exp_bounds(gamma)
    Zlo=1+lam+lam*lam*zlo/2
    Zhi=1+lam+lam*lam*zhi/2
    no_birth_lo=1/Zhi
    gsum=sum((f(v) for v in b.group_event_weights),Q(0))
    single_field=f(b.field_initial[0])*f(b.field_transition[0][0]);
    sub_mass_lo=single_field*no_birth_lo**2*gsum**2*empty[0][0]*empty[1][0]
    if not 0<sub_mass_lo<=upper:raise Refusal('zero-birth witness invalid')
    # P(H0=empty,H1=empty|Y), source continuum posterior normalized by
    # its OWN exact evidence Z, has a positive certified lower bound.
    posterior_no_birth_lo=sub_mass_lo/upper
    return {'schema':'FFBBP_D24AR_GLOBAL_CONTINUOUS_SOURCE_ENVELOPE_V1',
        'classification':'PRIVATE','claim':'SOFT_ONLY',
        'model_sha256':m.model_digest,'protocol_sha256':PROTOCOL_SHA,
        'case_id':case_id,'observation_sha256':CASE_SHAS[case_id],
        'profile_sha256':__import__('ffbbp.common',fromlist=['digest']).digest(p.to_dict()),
        'continuous_beta_integration_by_normalized_kernel_tower':True,
        'frozen_binary64_coefficients_interpreted_as_exact_dyadics':True,
        'parent_conditioned_survivor_beta_integrates_to_one':True,
        'global_field_response_range':[str(frlo),str(frhi)],
        'unrounded_raw_prior_mass_enclosure':defects,
        'epoch_observation_envelopes':by_epoch,
        'global_continuous_evidence_lower_exact':str(lower),
        'global_continuous_evidence_upper_exact':str(upper),
        'strict_positive_total_evidence':True,
        'exact_specific_no_birth_path_mass_lower':str(sub_mass_lo),
        'exact_no_birth_path_continuous_posterior_lower':str(posterior_no_birth_lo),
        'source_meaning':'UNNORMALIZED_EXACT_DYADIC_FACTOR_LAW_GLOBAL_CONDITIONAL_MEASURE',
        'scope':'ALL_ORIGINAL_DISCRETE_BRANCHES_ALL_INTERIOR_CONTINUOUS_WEIGHT_SUPPORT_BY_UNIFORM_ANALYTIC_BOUNDS',
        'full_history_mass_interval_vector_proved':False,
        'continuous_to_q2_posterior_error_certified':False,
        'all_source_factor_interval_semantics_proved':False,
        'physical_source_or_operational_certified':False,
        'decision':'GLOBAL_COARSE_ENVELOPE_CONDITIONAL_PASS_FULL_CONTINUOUS_Q2_NUMERIC_INCONCLUSIVE'}

# A complete ten-class *coarse* integrated source-history calculation. The
# exact normalized conditional Beta kernels and Gibbs spatial kernels integrate
# out by the tower property. No quadrature/cell interpolation or W-grid is used.

from itertools import product
from functools import lru_cache

HISTORY_CLASSES=(
 ('0_births_0_late',0,0,0),
 ('0_births_1_late',0,0,1),
 ('0_births_2_late',0,0,2),
 ('1_births_extinct_1_late',1,0,1),
 ('1_births_extinct_no_late',1,0,0),
 ('1_births_survive_1_late',1,1,1),
 ('1_births_survive_no_late',1,1,0),
 ('2_births_extinct_no_late',2,0,0),
 ('2_births_one_survive_no_late',2,1,0),
 ('2_births_two_survive_no_late',2,2,0))

@lru_cache(maxsize=128)
def _exp_cache(x):return exp_bounds(x)

def _choice2(n):return n*(n-1)//2

def _source_pop_first_bounds(b):
    lam=f(b.birth_rate); gamma=f(b.population_coupling)
    rows=[]
    for k in range(3):
        a,c=_exp_cache(gamma*_choice2(k));coef=lam**k/factorial(k)
        rows.append((coef*a,coef*c))
    result=[]
    for j,(a,c) in enumerate(rows):
        other_lo=sum((v[0] for idx,v in enumerate(rows) if idx!=j),Q(0))
        other_hi=sum((v[1] for idx,v in enumerate(rows) if idx!=j),Q(0))
        result.append(ordered(a/(a+other_hi),c/(c+other_lo)))
    return result

def _event_conditional_bounds(b,n0):
    """Min/max all valid old sites and groups of exact normalized Gibbs event.

    No W-dependent sampling law is assumed for old sites: all possibilities
    are covered, so integrating the arbitrary W-dependent site posterior is
    sound. The shape/population interaction is source-specific, and the parent
    groups are enumerated for k<=2.
    """
    if n0 not in (0,1,2):raise Refusal('out of source history cap')
    lam=f(b.birth_rate); gamma=f(b.population_coupling)
    survival=tuple(f(x) for x in b.survival_by_site)
    if len(survival)!=2 or any(not Q(0)<x<Q(1) for x in survival):
        raise Refusal('unsupported source survival catalog')
    possible_groups=((),) if n0==0 else (((0,),),) if n0==1 else (((0,),(1,)),((0,1),))
    histories=[(s,j) for _name,k,s,j in HISTORY_CLASSES if k==n0]
    results={key:[] for key in histories}
    configurations=0
    for sites in product(range(2),repeat=n0):
        for parts in possible_groups:
            configurations+=1
            row=[]
            for mask in product((0,1),repeat=n0):
                kept=tuple(i for i,keep in enumerate(mask) if keep)
                bern=Q(1)
                for i,keep in enumerate(mask):
                    prob=survival[sites[i]]
                    bern*=prob if keep else (1-prob)
                old_pairs=sum(_choice2(sum(i in kept for i in group)) for group in parts)
                max_new=min(b.max_births_per_epoch,b.max_live-len(kept),b.max_ever_born-n0)
                for j in range(max_new+1):
                    exponent=gamma*(_choice2(len(kept)+j)+old_pairs)
                    exlo,exhi=_exp_cache(exponent)
                    coef=bern*lam**j/factorial(j)
                    row.append(((len(kept),j),coef*exlo,coef*exhi))
            for key in histories:
                nlo=sum((x for event,x,y in row if event==key),Q(0))
                nhi=sum((y for event,x,y in row if event==key),Q(0))
                olo=sum((x for event,x,y in row if event!=key),Q(0))
                ohi=sum((y for event,x,y in row if event!=key),Q(0))
                if not (nlo>0 and olo>=0 and ohi>=olo):raise Refusal('invalid complete survival/birth partition')
                results[key].append(ordered(nlo/(nlo+ohi),nhi/(nhi+olo)))
    bounds={key:(min(z[0] for z in rr),max(z[1] for z in rr)) for key,rr in results.items()}
    return bounds,configurations

def _history_bounds_complete(model,ep_intervals,empty_intervals,prior_lo,prior_hi,by_count):
    b=model.group.base
    init=_source_pop_first_bounds(b)
    cond={n:_event_conditional_bounds(b,n) for n in range(3)}
    lows=[];uppers=[];records=[]
    for name,k,s,j in HISTORY_CLASSES:
        pa=init[k];pb=cond[k][0][(s,j)]
        L0,L1=by_count[0][k],by_count[1][s+j]
        lower=prior_lo*pa[0]*pb[0]*L0[0]*L1[0]
        upper=prior_hi*pa[1]*pb[1]*L0[1]*L1[1]
        lows.append(lower);uppers.append(upper)
        records.append({'history':name,'first_births':k,'survivors':s,'late_births':j,
            'initial_population_prob_bounds':[str(x) for x in pa],
            'next_population_event_prob_bounds':[str(x) for x in pb],
            'source_integral_lower_exact':str(lower),'source_integral_upper_exact':str(upper),
            'continuous_weight_support_integrated_analytically':True})
    # Replace no-birth history with a MUCH tighter exact-W-free class integral:
    # conditional no-birth population kernel independent of field and W;
    # the original field sum over both epochs is evaluated EXACTLY in dyadics.
    gamma=f(b.population_coupling);lam=f(b.birth_rate)
    ezlo,ezhi=_exp_cache(gamma)
    Zlo=1+lam+lam**2*ezlo/2
    Zhi=1+lam+lam**2*ezhi/2
    p0lo,p0hi=1/Zhi,1/Zlo
    ftotal=sum(f(v)*sum(f(x) for x in b.field_transition[i]) for i,v in enumerate(b.field_initial))
    grow=sum((f(z) for z in b.group_event_weights),Q(0))
    special_lo=ftotal*grow**2*p0lo**2*empty_intervals[0][0]*empty_intervals[1][0]
    special_hi=ftotal*grow**2*p0hi**2*empty_intervals[0][1]*empty_intervals[1][1]
    special=ordered(special_lo,special_hi)
    if special[0]<=0:raise Refusal('nonpositive entire zero-birth path source mass')
    lows[0]=max(lows[0],special[0]);uppers[0]=min(uppers[0],special[1])
    if lows[0]>uppers[0]:raise Refusal('zero-birth analytic interval conflicts with global envelope')
    records[0]['full_zero_birth_exact_integral_refinement']=[str(x) for x in special]
    records[0]['source_integral_lower_exact']=str(lows[0]);records[0]['source_integral_upper_exact']=str(uppers[0])
    for n,rec in enumerate(records):
        L=lows[n];U=uppers[n]
        othershi=sum((z for idx,z in enumerate(uppers) if idx!=n),Q(0))
        otherslo=sum((z for idx,z in enumerate(lows) if idx!=n),Q(0))
        rec['posterior_event_lower_by_history_intervals_exact']=str(L/(L+othershi))
        rec['posterior_event_upper_by_history_intervals_exact']=str(U/(U+otherslo))
    return {'source_history_classes':records,
      'all_10_original_complete_history_classes_covered':True,
      'source_population_parent_configurations':{str(k):v[1] for k,v in cond.items()},
      'original_ten_history_disjoint_sum_lower_exact':str(sum(lows,Q(0))),
      'original_ten_history_disjoint_sum_upper_exact':str(sum(uppers,Q(0))),
      'zero_birth_complete_history_integrated_nonnegative_interval_exact':[str(x) for x in special],
      'global_discrete_history_and_conditional_beta_covering_uses_no_unproved_quadrature_accuracy':True}

_original_compute=compute

def compute(protocol_path,case_id):
    result=_original_compute(protocol_path,case_id)
    _,m,p,ep=admitted_case(Path(protocol_path),case_id)
    frlo,frhi=map(Q,result['global_field_response_range'])
    masses=row_defect_enclosure(m)
    epoch_bounds=[epoch_interval(m,p,e,frlo,frhi)[0] for e in ep]
    empty_bounds=[epoch_interval(m,p,e,frlo,frhi,empty_only=True)[0] for e in ep]
    count_intervals=[[epoch_interval(m,p,ep[ix],frlo,frhi,live_count=k)[0] for k in range(3)] for ix in range(2)]
    h=_history_bounds_complete(m,epoch_bounds,empty_bounds,masses[0],masses[1],count_intervals)
    result['count_conditioned_epoch_envelopes']=[[[str(v) for v in count_intervals[t][k]] for k in range(3)] for t in range(2)]
    result.update(h)
    lo_old=Q(result['global_continuous_evidence_lower_exact'])
    hi_old=Q(result['global_continuous_evidence_upper_exact'])
    lo_new=max(lo_old,Q(h['original_ten_history_disjoint_sum_lower_exact']))
    hi_new=min(hi_old,Q(h['original_ten_history_disjoint_sum_upper_exact']))
    if lo_new<=0 or lo_new>hi_new:raise Refusal('inconsistent history interval and evidence bounds')
    result['global_continuous_evidence_lower_exact']=str(lo_new)
    result['global_continuous_evidence_upper_exact']=str(hi_new)
    result['global_evidence_interval_refined_by_disjoint_history_integration']=True
    special=Q(h['zero_birth_complete_history_integrated_nonnegative_interval_exact'][0])
    result['exact_no_birth_path_continuous_posterior_lower']=str(special/hi_new)
    result['exact_specific_no_birth_path_mass_lower']=str(special)
    result['conservative_terminal_cardinality_probability_intervals']=[]
    hist=h['source_history_classes']
    for count in range(3):
        selected=[z for z in hist if z['survivors']+z['late_births']==count]
        other=[z for z in hist if z['survivors']+z['late_births']!=count]
        a=sum((Q(z['source_integral_lower_exact']) for z in selected),Q(0))
        b=sum((Q(z['source_integral_upper_exact']) for z in selected),Q(0))
        c=sum((Q(z['source_integral_lower_exact']) for z in other),Q(0))
        d=sum((Q(z['source_integral_upper_exact']) for z in other),Q(0))
        if not(a>=0 and b>=a and c>=0 and d>=c):raise Refusal('invalid cardinality mass bound')
        lower=max(a/(a+d),a/hi_new)
        upper=min(b/(b+c),b/lo_new,Q(1))
        if lower>upper:raise Refusal('inconsistent cardinality posterior interval')
        result['conservative_terminal_cardinality_probability_intervals'].append({
            'terminal_count':count,'lower_exact':str(lower),'upper_exact':str(upper)})
    return result

Q2_MANIFEST_SHAS={
'C06_B1_unavailable_unscheduled':'a8d069f7e1665621af296facf38d03ac40ce19a695aa5d99cc8045c8372adcb6',
'C08_B1_shift_minus025':'a9896a1563575f6997702ae341fd6a1a4c8cef87b7879076fa59b56d47e02b1b'}

def apply_exact_q2_count_comparison(result,manifest):
    """Source-conditional, W-FREE 3-count TV enclosure, NOT full-W TV.

    The finite atomic distribution is a DIFFERENT measure, so we compare only
    its common 3-symbol count pushforward to the validated continuum intervals.
    No coalescing unqualified source factor-generation error into this bound.
    """
    mpath=Path(manifest)
    if not mpath.is_file() or mpath.is_symlink():raise Refusal('missing indexed q2 source manifest')
    case=result['case_id']
    if hashlib.sha256(mpath.read_bytes()).hexdigest()!=Q2_MANIFEST_SHAS[case]:
        raise Refusal('indexed q2 source manifest digest changed')
    import json
    m=json.loads(mpath.read_text())
    if m.get('case_id')!=case or m.get('model_sha256')!=result['model_sha256'] or m.get('protocol_sha256')!=PROTOCOL_SHA:
        raise Refusal('different model/case reference measure')
    if m.get('schema')!='FFBBP_B017_BUILD3I3_EXPLICIT_NEW_SOURCE_Q2_INDEX_API_V1' or m.get('claim')!='SOFT_ONLY':
        raise Refusal('not sealed finite q2 reference')
    if m.get('arcs')!=1153156 or m.get('record_bytes')!=9:raise Refusal('non-original finite q2 support')
    binary=mpath.parent/(case+'.indexed_q2.bin')
    if binary.is_symlink() or not binary.is_file() or binary.stat().st_size!=1153156*9 or hashlib.sha256(binary.read_bytes()).hexdigest()!=m.get('data_sha256'):
        raise Refusal('q2 binary data bytes do not match the sealed manifest')
    mass=[int(z) for z in m['implicit_joint_mass_scaled']];den=int(m['normalizer_mass_scaled'])
    if len(mass)!=12 or den<=0 or sum(mass)!=den or any(z<0 for z in mass):raise Refusal('invalid indexed q2 mass vector')
    q=[Q(sum(mass[i*4:i*4+4]),den) for i in range(3)]
    intervals=[(Q(z['lower_exact']),Q(z['upper_exact'])) for z in result['conservative_terminal_cardinality_probability_intervals']]
    corrected=[];bounds=[]
    for i,(l,u) in enumerate(intervals):
        lo=max(l,1-sum((v[1] for j,v in enumerate(intervals) if i!=j),Q(0)))
        hi=min(u,1-sum((v[0] for j,v in enumerate(intervals) if i!=j),Q(0)))
        if lo>hi:raise Refusal('continuous cardinality intervals simplex-incompatible')
        corrected.append([str(lo),str(hi)])
        bounds.append(max(abs(lo-q[i]),abs(hi-q[i])))
    # For three probabilities, TV(P,Q)=max_i |P_i-Q_i| exactly.
    tv=min(Q(1),max(bounds))
    result['continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_exact']=str(tv)
    result['continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_display']=float(tv)
    result['source_finite_q2_count_posterior_exact']=[str(v) for v in q]
    result['source_finite_q2_count_manifest_sha256']=Q2_MANIFEST_SHAS[case]
    result['source_finite_q2_feasible_simplex_intervals']=corrected
    result['global_COUNT_TV_bound_is_sufficiently_tight_for_1_percent_claim']=tv<=Q(1,100)
    result['complete_continuous_vs_atomic_W_total_variation_upper_small']=False
    result['source_q2_vs_continuous_W_free_TV_posterior_bound_source_conditional']=True
    return result
