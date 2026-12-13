"""D24AT source-conditional, *newborn-only* exact Beta cell envelopes.

PRIVATE/SOFT_ONLY. Original B017 C06/C08, original field/population/Gibbs /
Janossy source model.  Retains D24AS bounds on the eight other physical
histories and NEVER confuses independent newborn W with survivor Beta W.

The finite certified integrals here are over newborn W only and use exact
interval arithmetic with a positive, normalized Beta-law mass in each cell.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from functools import lru_cache
from pathlib import Path
import hashlib, json
from ffbbp.d24ar_global_envelope import (f,exp_bounds,gauss_clutter,mul,plus,scaled,ordered,lo,hi,Refusal,
  _source_pop_first_bounds,_event_conditional_bounds,PROTOCOL_SHA,CASE_SHAS)
from ffbbp.d24as_field_site_envelope import (
  source_site_intervals,bounded_expectation_by_site,extent_weight,
  D24AR_HASHES,Q2_MANIFEST_SHAS,checked_json)
from ffbbp.b017_build3_source_bounds import admitted_case

CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
D24AS_DIGESTS={
 'C06_B1_unavailable_unscheduled':'1738a8bb255b31c06ebf3bd285b013eed04cf32888a7e31a4cd241925106b4b1',
 'C08_B1_shift_minus025':'960c1edf0e2fea95964bb4ce4b53b6fa4e863f26dc3696337afe5d0ba0f4243f',
}

@lru_cache(maxsize=8192)
def _exp(q):return exp_bounds(q)
@lru_cache(maxsize=2048)
def _gauss(x,mean,var):return gauss_clutter(x,mean,var)

def sqrt_half():
    from ffbbp.d24ar_global_envelope import sqrt_bounds
    return sqrt_bounds(Q(1,2))

def birth_cdf(q,axis):
    """Return rational enclosure of Beta(2,2) or Beta(5/2,2) CDF."""
    q=Q(q)
    if q not in (0,Q(1,2),1) or axis not in (0,1):raise Refusal('unsupported exact initial-Beta partition')
    if axis==0: # exact CDF 3x^2-2x^3
        v=3*q*q-2*q*q*q
        return v,v
    if q in (0,1):return q,q
    # F(x) = ((7-5*x)/2) * x^2 * sqrt(x)
    a,b=sqrt_half()
    c=(7-5*q)*q*q/2
    return ordered(c*a,c*b)

def birth_cell_mass(axis,side):
    left,right=(Q(0),Q(1,2)) if side==0 else (Q(1,2),Q(1))
    a,b=birth_cdf(left,axis),birth_cdf(right,axis)
    return ordered(max(Q(0),b[0]-a[1]),b[1]-a[0])

def cell_weight_ranges(field,boxes):
    """One linear field-response range for each living entity."""
    out=[]
    for coords in boxes:
        if len(coords)!=len(field):raise Refusal('different field/weight dimensions')
        v0=v1=Q(0)
        for (a,b),gain in zip(coords,field):
            gain=f(gain);a=Q(a);b=Q(b)
            if not Q(0)<=a<=b<=Q(1):raise Refusal('invalid cell bounds')
            v0+=min(gain*a,gain*b);v1+=max(gain*a,gain*b)
        out.append((v0,v1))
    return out

def cell_sites(base,field_idx,boxes,together=False):
    """Rigorous D24AS potential-and-simplex bounds for an individual W-cell."""
    n=len(boxes)
    if not n in (1,2):raise Refusal('newborn-only count 1/2')
    gains=cell_weight_ranges(base.field_values[field_idx],boxes)
    raw={}
    for site_vec in product((0,1),repeat=n):
        basecoeff=Q(1)
        elo=ehi=Q(0)
        for site,(lower,upper) in zip(site_vec,gains):
            basecoeff*=f(base.birth_site[site]);sgn=2*site-1;g=f(base.field_motion_gain)*sgn
            elo+=min(g*lower,g*upper);ehi+=max(g*lower,g*upper)
        if n==2 and site_vec[0]==site_vec[1]:
            v=f(base.group_motion_coupling if together else base.nongroup_motion_coupling)
            elo+=v;ehi+=v
        if basecoeff<=0:raise Refusal('invalid frozen site birth coefficient')
        raw[site_vec]=(basecoeff*_exp(elo)[0],basecoeff*_exp(ehi)[1])
    res={}
    for key,(a,b) in raw.items():
        others=[v for k,v in raw.items() if k!=key]
        res[key]=ordered(a/(a+sum((p[1] for p in others),Q(0))),b/(b+sum((p[0] for p in others),Q(0))))
    if sum(a for a,b in res.values())>1 or sum(b for a,b in res.values())<1:
        raise Refusal('newborn cell Gibbs simplex infeasible')
    return res,gains

def cell_one_sensor(model,pr,op,status,sign,gains,sites,extents):
    src=model.observation.sensors[op.sensor_id]
    nuisance=1+sign*f(pr.relative_count_gain)
    if nuisance<=0:raise Refusal('nuisance gain not positive')
    cl=nuisance*f(src['clutter_rate'])
    target=[]
    for (v0,v1),site,ext in zip(gains,sites,extents):
        idx=site*model.observation.E+ext
        r=nuisance*f(src['rates'][idx]);g=f(model.field_return_gain)
        e0=_exp(min(g*v0,g*v1))[0];e1=_exp(max(g*v0,g*v1))[1]
        target.append((idx,r*e0,r*e1))
    total_lo=cl+sum((x[1] for x in target),Q(0))
    total_hi=cl+sum((x[2] for x in target),Q(0))
    if total_hi>16:raise Refusal('source rate outside exact exponential enclosure')
    void=ordered(_exp(-total_hi)[0],_exp(-total_lo)[1])
    if status=='UNAVAILABLE':
        if op.marks:raise Refusal('unavailable reported mark')
        return Q(1),Q(1)
    if status=='SCHEDULED_MISSING':
        if op.marks:raise Refusal('scheduled missing mark')
        slope=f(pr.report_nonempty)-f(pr.report_empty);off=1-f(pr.report_nonempty)
        return ordered(off+min(slope*void[0],slope*void[1]),off+max(slope*void[0],slope*void[1]))
    if status!='ACTIVE':raise Refusal('unadmitted source status')
    if not op.marks:return scaled(void,f(pr.report_empty))
    if len(op.marks)!=1 or len(op.marks[0])!=1:raise Refusal('one scalar source mark only')
    mark=f(op.marks[0][0]);bias=sign*f(pr.mark_bias[0]);
    gp=_gauss(mark,f(src['clutter_mean'][0])+bias,f(src['clutter_covariance'][0][0]))
    ell=cl*gp[0];ehi=cl*gp[1]
    for idx,tlo,thi in target:
        gd=_gauss(mark,f(src['means'][idx][0])+bias,f(src['covariances'][idx][0][0]))
        ell+=tlo*gd[0];ehi+=thi*gd[1]
    return scaled(mul(void,ordered(ell,ehi)),f(pr.report_nonempty))

def cell_epoch_emission(model,profile,epoch,gains,sites,extents):
    rho=f(profile.shared_state_probability)
    weights=((0,1-rho),(-1,rho/2),(1,rho/2))
    if sum((p for _,p in weights),Q(0))!=1:raise Refusal('nuisance not normalized')
    total=(Q(0),Q(0))
    for sign,p in weights:
        joint=(Q(1),Q(1))
        for op in epoch.epoch.opportunities:
            joint=mul(joint,cell_one_sensor(model,profile.sensors[op.sensor_id],op,epoch.status(op.sensor_id),sign,gains,sites,extents))
        total=plus(total,scaled(joint,p))
    return total

def cell_epoch_envelope(model,profile,epoch,field_idx,boxes,together):
    site_probs,gains=cell_sites(model.group.base,field_idx,boxes,together)
    site_likelihood={}
    for sites in site_probs:
        a=b=Q(0)
        for extents in product((0,1),repeat=len(boxes)):
            w=extent_weight(model,sites,extents)
            like=cell_epoch_emission(model,profile,epoch,gains,sites,extents)
            a+=w*like[0];b+=w*like[1]
        site_likelihood[sites]=ordered(a,b)
    return bounded_expectation_by_site(site_probs,site_likelihood)

def newborn_integrated_epoch(model,profile,epoch,field_idx,n,steps=2):
    """Outward finite-cell enclosure for the exact conditional newborn W integral.

    For n=2, unknown group membership is still taken as a union of legal
    partition states; no false claim about conditioned group weights.
    """
    if n not in (1,2) or steps!=2:raise Refusal('only n 1/2, two equal cells supported')
    cells=[]
    for bits in product((0,1),repeat=n*2):
        boxes=tuple(tuple((Q(bit,2),Q(bit+1,2)) for bit in bits[2*i:2*i+2]) for i in range(n))
        weights=[birth_cell_mass(axis,bit) for axis,bit in enumerate(bits[:2])]
        # axis 0/1 repeats for each newborn entity
        weights=[birth_cell_mass(j%2,bit) for j,bit in enumerate(bits)]
        plo=phi=Q(1)
        for a,b in weights:plo*=a;phi*=b
        bounds=[cell_epoch_envelope(model,profile,epoch,field_idx,boxes,g) for g in ((False,True) if n==2 else (False,))]
        lo1=min(x[0] for x in bounds);hi1=max(x[1] for x in bounds)
        cells.append((plo,phi,lo1,hi1))
    if not sum(x[0] for x in cells)<=1<=sum(x[1] for x in cells):
        raise Refusal('birth partition cell masses do not enclose one')
    return ordered(sum((wlo*ell for wlo,whi,ell,upper in cells),Q(0)),
                   sum((whi*upper for wlo,whi,ell,upper in cells),Q(0)))

NO_SURVIVOR_HISTORY_SPECS=(
 ('0_births_1_late',0,1),
 ('0_births_2_late',0,2),
 ('1_births_extinct_1_late',1,1),
 ('1_births_extinct_no_late',1,0),
 ('2_births_extinct_no_late',2,0))

def refine_no_survivor_histories(protocol,case_id,source_dir):
    """Five cases with *zero* surviving entities across the physical epochs.

    Epoch-0 newborn W0 and epoch-1 late-newborn W1 are conditionally
    independent birth Betas.  The past-dependent survival/birth event is
    uniformly bounded over all parent sites/groups before the W integration;
    consequently its correlation with W0 cannot invalidate the inequality.
    This argument is NOT available for histories with survivors.
    """
    if case_id not in CASES:raise Refusal('not original frozen C06/C08')
    path=Path(protocol)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PROTOCOL_SHA:raise Refusal('source protocol mismatch')
    _,model,profile,epochs=admitted_case(path,case_id)
    root=Path(source_dir)
    old=checked_json(root/'evidence/d24as_field_site'/(case_id+'.D24AS_CONDITIONAL.json'),D24AS_DIGESTS[case_id])
    base=model.group.base
    initial=_source_pop_first_bounds(base)
    next_prob={k:_event_conditional_bounds(base,k)[0] for k in range(3)}
    gt=sum((f(z) for z in base.group_event_weights),Q(0))
    current={z['history']:z for z in old['history_envelopes']}
    from ffbbp.d24as_field_site_envelope import conditional_epoch_bound
    cache={}
    def ep(t,fi,n):
        key=(t,fi,n)
        if key not in cache:
            cache[key]=conditional_epoch_bound(model,profile,epochs[t],fi,0,0) if n==0 else newborn_integrated_epoch(model,profile,epochs[t],fi,n)
        return cache[key]
    details={}
    for name,k,j in NO_SURVIVOR_HISTORY_SPECS:
        lower=upper=Q(0);components={}
        for f0,f1 in product((0,1),repeat=2):
            fieldmass=f(base.field_initial[f0])*f(base.field_transition[f0][f1])*gt**2
            epoch0=ep(0,f0,k);epoch1=ep(1,f1,j)
            lower+=fieldmass*initial[k][0]*next_prob[k][(0,j)][0]*epoch0[0]*epoch1[0]
            upper+=fieldmass*initial[k][1]*next_prob[k][(0,j)][1]*epoch0[1]*epoch1[1]
            components[f'{f0},{f1}']={'epoch0':[str(z) for z in epoch0], 'epoch1':[str(z) for z in epoch1]}
        oldx=current[name]
        newlo=max(lower,Q(oldx['lower_exact']));newhi=min(upper,Q(oldx['upper_exact']))
        if not (0<newlo<=newhi):raise Refusal('partitioned intervals disagree with original')
        details[name]={'k_first_births':k,'survivors':0,'j_late_births':j,
          'unintersected':[str(lower),str(upper)],
          'intersected':[str(newlo),str(newhi)],
          'old':[oldx['lower_exact'],oldx['upper_exact']],
          'field_pair_beta_cell_epoch_bounds':components}
    return details

def certify(protocol,case_id,source_dir):
    """Prove exact W-free count-TV envelope for newborn-cell refinement only."""
    root=Path(source_dir)
    rows=refine_no_survivor_histories(protocol,case_id,source_dir)
    prior=checked_json(root/'evidence/d24as_field_site'/(case_id+'.D24AS_CONDITIONAL.json'),D24AS_DIGESTS[case_id])
    vals=[]
    for entry in prior['history_envelopes']:
        name=entry['history']
        L,U=(Q(x) for x in rows[name]['intersected']) if name in rows else (Q(entry['lower_exact']),Q(entry['upper_exact']))
        vals.append({'history':name,'terminal_count':entry['survivors']+entry['late_births'],
                     'lower_exact':str(L),'upper_exact':str(U),'refined':name in rows})
    zmin=max(sum((Q(x['lower_exact']) for x in vals),Q(0)),Q(prior['source_evidence_lower_exact']))
    zmax=min(sum((Q(x['upper_exact']) for x in vals),Q(0)),Q(prior['source_evidence_upper_exact']))
    if not 0<zmin<=zmax:raise Refusal('common positive evidence failed')
    post=[]
    for n in range(3):
        yes=[z for z in vals if z['terminal_count']==n];no=[z for z in vals if z['terminal_count']!=n]
        al=sum((Q(x['lower_exact']) for x in yes),Q(0));au=sum((Q(x['upper_exact']) for x in yes),Q(0))
        bl=sum((Q(x['lower_exact']) for x in no),Q(0));bu=sum((Q(x['upper_exact']) for x in no),Q(0))
        post.append([max(al/(al+bu),al/zmax), min(au/(au+bl),au/zmin,Q(1))])
    for n in range(3):
        post[n][0]=max(post[n][0],1-sum((post[j][1] for j in range(3) if j!=n),Q(0)))
        post[n][1]=min(post[n][1],1-sum((post[j][0] for j in range(3) if j!=n),Q(0)))
        if not 0<=post[n][0]<=post[n][1]<=1:raise Refusal('posterior coordinate not valid')
    q=[Q(x) for x in prior['source_issued_finite_q2_COUNT_posterior_exact']]
    tv=max(max(abs(q[n]-post[n][0]),abs(q[n]-post[n][1])) for n in range(3))
    oldtv=Q(prior['D24AS_source_count_TV_upper_exact'])
    if tv>oldtv:raise Refusal('new count envelope weakened old acceptance')
    return {'schema':'FFBBP_D24AT_NO_SURVIVOR_BETA_CELL_ENVELOPES_V1',
            'classification':'PRIVATE','claim':'SOFT_ONLY','case_id':case_id,
            'protocol_sha256':PROTOCOL_SHA,'case_sha256':CASE_SHAS[case_id],
            'parent_D24AS_sha256':D24AS_DIGESTS[case_id],
            'conditional_newborn_Beta_2_by_2_cell_mass_integrated':True,
            'five_no_survivor_histories_only':[x[0] for x in NO_SURVIVOR_HISTORY_SPECS],
            'survivor_weight_integration_newly_proved':False,
            'source_instruction_exact_real_DAG_globally_proved':False,
            'continuous_W_atomic_W_full_TV_small_proved':False,
            'one_percent_count_accuracy_proved':False,
            'real_world_operational_attribution_or_privacy_authorized':False,
            'all_ten_history_source_bounds_retained':True,
            'no_survivor_history_refinements':rows,'history_intervals':vals,
            'global_source_continuous_evidence_lower_exact':str(zmin),
            'global_source_continuous_evidence_upper_exact':str(zmax),
            'count_posterior_intervals':[{'count':n,'lo':str(p[0]),'hi':str(p[1])} for n,p in enumerate(post)],
            'finite_q2_count_posterior_exact':[str(x) for x in q],
            'parent_D24AS_count_TV_upper_exact':str(oldtv),
            'new_D24AT_count_TV_upper_exact':str(tv),
            'new_D24AT_count_TV_upper_outward_12dp':str(Q(-((-tv.numerator*10**12)//tv.denominator),10**12)),
            'high_fidelity_status':'NUMERIC_INCONCLUSIVE',
            'full_backlog_task_acceptance':False}
