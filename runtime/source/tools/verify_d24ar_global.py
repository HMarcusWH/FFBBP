"""D24AR separate rational consistency reviewer: does NOT import D24AR producer.

Rebuilds source-specific global likelihood bounds using the older, separately
implemented D Gaussian rational exp/pi primitives and source coefficient rows;
checks the archived D24AQ high precision pointwise outcomes only as auxiliary
spot tests. Does not prove correctness of arbitrary Python machine semantics.
"""
from __future__ import annotations
import hashlib,json
from fractions import Fraction as Q
from pathlib import Path
from ffbbp.b017_build3_source_bounds import admitted_case,PROTOCOL_SHA,CASE_SHAS
from ffbbp.e7_e3g_d_gaussian_interval import _exp_real_bounds,gaussian_density,pi_bracket,_sqrt_bounds
from ffbbp.e7_e3g_d4_two_epoch_reference import fixed_world_any_epoch_binary64_subcertificate

class ReviewRefusal(ValueError):pass

def requires(condition,msg):
    if not condition:raise ReviewRefusal(msg)
def dy(x):
    if type(x) is float:return Q.from_float(x)
    if type(x) is int:return Q(x)
    if type(x) is Q:return x
    import numpy as np
    if isinstance(x,np.float64):return Q.from_float(float(x))
    raise ReviewRefusal('unexpected source numeric type')
def cell(a,b):return (a,b)
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def mult(a,b):return (a[0]*b[0],a[1]*b[1])
def link(a,b):return a[0]<=b[0] and b[1]<=a[1]

def epoch_reference(m,p,ep,frmin,frmax,live_count=None):
    signs=((0,1-dy(p.shared_state_probability)),(-1,dy(p.shared_state_probability)/2),(1,dy(p.shared_state_probability)/2))
    res=(Q(0),Q(0))
    for sign,prior in signs:
        q=(Q(1),Q(1))
        for op in ep.epoch.opportunities:
            pr=p.sensors[op.sensor_id];c=m.observation.sensors[op.sensor_id];status=ep.status(op.sensor_id)
            factor=1+sign*dy(pr.relative_count_gain)
            requires(factor>0,'negative count factor')
            cl=factor*dy(c['clutter_rate'])
            exp_hi=_exp_real_bounds(dy(m.field_return_gain)*frmax)[1]
            nmax=m.group.base.max_live if live_count is None else live_count
            nmin=0 if live_count is None else live_count
            requires(type(nmax) is int and 0<=nmax<=m.group.base.max_live,'invalid count index')
            min_ex=_exp_real_bounds(dy(m.field_return_gain)*frmin)[0]
            totalmin=cl+factor*nmin*min(dy(r) for r in c['rates'])*min_ex
            totalmax=cl+factor*nmax*max(dy(r) for r in c['rates'])*exp_hi
            require_neg=totalmax<24
            requires(require_neg,'source total rate too high')
            vl=_exp_real_bounds(-totalmax)[0];vu=_exp_real_bounds(-totalmin)[1]
            if status=='UNAVAILABLE':
                requires(not op.marks,'unavailable with mark')
                sensor=(Q(1),Q(1))
            elif status=='SCHEDULED_MISSING':
                requires(not op.marks,'missing with mark')
                slope=dy(pr.report_nonempty)-dy(pr.report_empty);base=1-dy(pr.report_nonempty)
                sensor=(base+min(slope*vl,slope*vu),base+max(slope*vl,slope*vu))
            elif status=='ACTIVE':
                rep=dy(pr.report_empty) if not op.marks else dy(pr.report_nonempty)
                sensor=(rep*vl,rep*vu)
                if op.marks:
                    requires(len(op.marks)==1 and len(op.marks[0])==1,'only one scalar mark')
                    mark=dy(op.marks[0][0]);mu=dy(c['clutter_mean'][0])+sign*dy(pr.mark_bias[0]);v=dy(c['clutter_covariance'][0][0])
                    gauss=gaussian_density(mark,mu,v)
                    maxg=max(1/_sqrt_bounds(2*pi_bracket()[0]*dy(vv[0][0]),50)[0] for vv in c['covariances'])
                    mindens=min(gaussian_density(mark,dy(c['means'][i][0])+sign*dy(pr.mark_bias[0]),dy(c['covariances'][i][0][0]))[0] for i in range(len(c['rates'])))
                    sensor=mult(sensor,(cl*gauss[0]+(totalmin-cl)*mindens,cl*gauss[1]+(totalmax-cl)*maxg))
            else:raise ReviewRefusal('unsupported observation status')
            requires(sensor[0]>0 and sensor[1]>=sensor[0],'bad sensor bound')
            q=mult(q,sensor)
        res=add(res,(prior*q[0],prior*q[1]))
    return res

def independently_check(witness,protocol_path,pointwise_file=None,q2dir=None):
    if type(witness) is not dict or witness.get('schema')!='FFBBP_D24AR_GLOBAL_CONTINUOUS_SOURCE_ENVELOPE_V1':
        raise ReviewRefusal('invalid source receipt schema')
    for k in ('classification','claim','decision'):
        requires(witness.get(k) in ('PRIVATE','SOFT_ONLY','GLOBAL_COARSE_ENVELOPE_CONDITIONAL_PASS_FULL_CONTINUOUS_Q2_NUMERIC_INCONCLUSIVE'), 'forged claim or permission')
    requires(witness.get('classification')=='PRIVATE' and witness.get('claim')=='SOFT_ONLY','claim mismatch')
    for k in ('full_history_mass_interval_vector_proved','continuous_to_q2_posterior_error_certified','physical_source_or_operational_certified','all_source_factor_interval_semantics_proved'):
        requires(witness.get(k) is False,f'forbidden promotion {k}')
    original=Path(protocol_path)
    requires(hashlib.sha256(original.read_bytes()).hexdigest()==PROTOCOL_SHA,'source protocol digest changed')
    case=witness.get('case_id')
    requires(case in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'),'unadmitted case')
    c,m,p,epochs=admitted_case(original,case)
    requires(witness['model_sha256']==m.model_digest and witness['observation_sha256']==CASE_SHAS[case], 'wrong source identity')
    requires(witness['protocol_sha256']==PROTOCOL_SHA,'wrong protocol')
    b=m.group.base
    responses=[(sum(min(Q(0),dy(z)) for z in row),sum(max(Q(0),dy(z)) for z in row)) for row in b.field_values]
    range_=(min(x[0] for x in responses),max(x[1] for x in responses))
    requires(tuple(map(Q,witness['global_field_response_range']))==range_,'forged W-domain response extrema')
    init=sum(map(dy,b.field_initial),Q(0))
    transitions=[sum(map(dy,row),Q(0)) for row in b.field_transition]
    g=sum(map(dy,b.group_event_weights),Q(0))
    extent=[sum(map(dy,row),Q(0)) for row in m.extent_initial_by_site]
    extent +=[sum(map(dy,row),Q(0)) for rows in m.extent_transition_by_site for row in rows]
    mm=(init*min(transitions)*g*g*min(Q(1),*extent)**4,
        init*max(transitions)*g*g*max(Q(1),*extent)**4)
    row=witness['unrounded_raw_prior_mass_enclosure']
    requires(tuple(Q(row[z]) for z in ('lower_raw_total_mass','upper_raw_total_mass'))==mm,'raw original row-mass defect omitted')
    requires(Q(row['field_initial_sum'])==init and Q(row['group_event_raw_sum'])==g,'source raw coefficient normalization forged')
    requires(tuple(map(Q,row['extent_row_sums']))==tuple(extent) and tuple(map(Q,row['field_transition_row_sums']))==tuple(transitions),'source row changes')
    e_ref=[]
    for stored,ep in zip(witness['epoch_observation_envelopes'],epochs):
        iv=tuple(map(Q,stored['bounds']))
        reference=epoch_reference(m,p,ep,range_[0],range_[1])
        requires(link(iv,reference),f'global interval fails to enclose separately reconstructed Janossy bound, epoch {ep.epoch.epoch}')
        requires(len(stored['signs'])==3 and set(x['sign'] for x in stored['signs'])=={-1,0,1},'joint nuisance signs altered')
        e_ref.append(reference)
    requires(len(witness['epoch_observation_envelopes'])==len(epochs)==2,'wrong epoch count')
    zlo=Q(witness['global_continuous_evidence_lower_exact']);zhi=Q(witness['global_continuous_evidence_upper_exact'])
    ref=(mm[0]*e_ref[0][0]*e_ref[1][0],mm[1]*e_ref[0][1]*e_ref[1][1])
    requires(0<zlo<=zhi,'no positive denominator')
    existing=Q(witness['exact_specific_no_birth_path_mass_lower'])
    requires(0<existing<=zhi,'invalid full empty history lower versus total evidence upper')
    requires(Q(witness['exact_no_birth_path_continuous_posterior_lower'])==existing/zhi,'posterior witness normalizer mismatch')
    ref_count=[[epoch_reference(m,p,ep,range_[0],range_[1],n) for n in range(3)] for ep in epochs]
    for t in range(2):
        for n in range(3):
            candidate=tuple(map(Q,witness['count_conditioned_epoch_envelopes'][t][n]))
            requires(link(candidate,ref_count[t][n]),'count-specific source Janossy bound invalid')
    # Independently reconstruct all ten prior history classes from the
    # original normalized Gibbs birth/survival rates. This implementation
    # uses explicit integer bit masks and distinct mathematical interval
    # primitives from the D24AR producer.
    historical=_original_ten_history_intervals(m, ref_count, mm)
    stored=witness.get('source_history_classes')
    requires(type(stored) is list and len(stored)==10,'ten disjoint original history classes required')
    require_names=[x[0] for x in HISTORY_KEYS]
    requires([v.get('history') for v in stored]==require_names,'missing or duplicate history class')
    empty_state=((0,0,(),()),())
    eb=[]
    for ep in epochs:
        cert=fixed_world_any_epoch_binary64_subcertificate(m,ep,p,empty_state)
        eb.append((Q(cert['true_fixed_binary_W_density_lower_exact']),Q(cert['true_fixed_binary_W_density_upper_exact'])))
    special_ref=_empty_history_full_class(m,eb)
    lows=[];ups=[]
    for row,(name,k,survive,born) in zip(stored,HISTORY_KEYS):
        v=special_ref if name=='0_births_0_late' else historical[name]
        a=Q(row['source_integral_lower_exact']);b=Q(row['source_integral_upper_exact'])
        requires(0<a<=v[0]<=v[1]<=b,'history interval omitted legal source branch')
        requires(row['first_births']==k and row['survivors']==survive and row['late_births']==born,'history class identity mismatch')
        lows.append(a);ups.append(b)
    requires(witness.get('all_10_original_complete_history_classes_covered') is True,'history claim incompatible')
    requires(Q(witness['original_ten_history_disjoint_sum_lower_exact'])==sum(lows,Q(0)),'history sum lower incorrect')
    requires(Q(witness['original_ten_history_disjoint_sum_upper_exact'])==sum(ups,Q(0)),'history sum upper incorrect')
    historical['0_births_0_late']=special_ref
    conservative_lower=max(sum(v[0] for v in historical.values()),ref[0])
    conservative_upper=min(sum(v[1] for v in historical.values()),ref[1])
    requires(zlo<=conservative_lower and zhi>=conservative_upper,'wrong global normalized source mass interval')
    for j,row in enumerate(stored):
        others_lo=sum((x for i,x in enumerate(lows) if i!=j),Q(0))
        others_hi=sum((x for i,x in enumerate(ups) if i!=j),Q(0))
        requires(Q(row['posterior_event_lower_by_history_intervals_exact'])==lows[j]/(lows[j]+others_hi),'invalid individual posterior history lower')
        requires(Q(row['posterior_event_upper_by_history_intervals_exact'])==ups[j]/(ups[j]+others_lo),'invalid individual posterior history upper')
    counts=witness.get('conservative_terminal_cardinality_probability_intervals')
    requires(type(counts) is list and len(counts)==3,'missing terminal count W-free posterior')
    for n,entry in enumerate(counts):
        requires(entry['terminal_count']==n,'terminal cardinality index changed')
        hits=[i for i,(name,k,s,j) in enumerate(HISTORY_KEYS) if s+j==n]
        a=sum((lows[i] for i in hits),Q(0));b=sum((ups[i] for i in hits),Q(0))
        c=sum((lows[i] for i in range(10) if i not in hits),Q(0))
        d=sum((ups[i] for i in range(10) if i not in hits),Q(0))
        elo=max(a/(a+d),a/zhi);ehi=min(b/(b+c),b/zlo,Q(1))
        requires(Q(entry['lower_exact'])==elo and Q(entry['upper_exact'])==ehi,'posterior cardinality exact-rational recomposition mismatch')
    # Source-independent complete history 0_births_0_late integration: all
    # fields integrated, zero W coordinates, only source clutter/reporting.
    empty_lo,empty_hi=special_ref
    reported_empty=tuple(map(Q,witness['zero_birth_complete_history_integrated_nonnegative_interval_exact']))
    requires(reported_empty[0]<=empty_lo<=empty_hi<=reported_empty[1],'exact zero-birth integrated history bound invalid')
    requires(existing==reported_empty[0],'zero-birth W-free lower inconsistent')
    requires(witness.get('continuous_to_q2_posterior_error_certified') is False,'claim illegally promoted')
    result={'schema':'FFBBP_D24AR_SEPARATE_SOURCE_RATIONAL_REVIEW_V1','case_id':case,
            'result':'PASS_CONSERVATIVE_GLOBAL_SOURCE_LAW_ENVELOPE_CONDITIONAL_ONLY',
            'source_global_likelihood_bounds_contain_independently_derived_tightened_bounds':True,
            'nonstochastic_dyadic_row_masses_handled':True,
            'zero_birth_joint_path_real_interval_checked':True,
            'full_history_continuous_integrals_proved':False,
        'all_ten_history_uniform_global_enclosures_conditionally_reviewed':True,
        'cardinality_exact_rational_postprocessing_reviewed':True,
            'continuous_q2_posterior_error_proved':False,'claim':'SOFT_ONLY'}
    if pointwise_file is not None:
        data=json.loads(Path(pointwise_file).read_text())
        requires(data.get('schema')=='FFBBP_D24AQ_POINTWISE_ORIGINAL_B017_INTEGRAND_AUDIT_V1','wrong D24AQ previous witness')
        r=next((x for x in data['cases'] if x['case_id']==case),None)
        requires(r is not None,'missing case')
        for sample in r['samples']:
            # earlier 85-digit fixed-path independent selected Janossy values.
            for ix in (0,1):
                n=sample['initial_live'] if ix==0 else sample['survivor_live']+sample['second_births']
                t=Q(sample[f'epoch{ix}_inherited_fixedW_Janossy_interval']['true_fixed_binary_W_density_lower_exact'])
                u=Q(sample[f'epoch{ix}_inherited_fixedW_Janossy_interval']['true_fixed_binary_W_density_upper_exact'])
                a=tuple(map(Q,witness['epoch_observation_envelopes'][ix]['bounds']))
                requires(a[0]<=t<=u<=a[1],'past high-precision pointwise envelope exclusion')
                b=tuple(map(Q,witness['count_conditioned_epoch_envelopes'][ix][n]))
                requires(b[0]<=t<=u<=b[1],'count-bound failed earlier independent pointwise Janossy interval')
        result['D24AQ_fixed_path_interval_inclusions']=sum(len(x['samples']) for x in [r])*2
    if q2dir is not None:
        source=Path(q2dir)
        Q2_HASHES={
          'C06_B1_unavailable_unscheduled':'a8d069f7e1665621af296facf38d03ac40ce19a695aa5d99cc8045c8372adcb6',
          'C08_B1_shift_minus025':'a9896a1563575f6997702ae341fd6a1a4c8cef87b7879076fa59b56d47e02b1b'}
        path=source/(case+'.indexed_q2_manifest.json')
        requires(path.is_file() and not path.is_symlink(),'q2 source manifest unavailable')
        requires(hashlib.sha256(path.read_bytes()).hexdigest()==Q2_HASHES[case],'q2 manifest changed')
        item=json.loads(path.read_text());binary=source/(case+'.indexed_q2.bin')
        requires(binary.is_file() and not binary.is_symlink() and binary.stat().st_size==1153156*9,'q2 binary missing/truncated')
        requires(hashlib.sha256(binary.read_bytes()).hexdigest()==item['data_sha256'],'q2 data changed')
        data=[int(v) for v in item['implicit_joint_mass_scaled']];total=int(item['normalizer_mass_scaled'])
        requires(len(data)==12 and sum(data)==total and total>0,'q2 unnormalized')
        q=[Q(sum(data[4*k:4*k+4]),total) for k in range(3)]
        requires([str(x) for x in q]==witness.get('source_finite_q2_count_posterior_exact'),'incorrect q2 projection')
        bars=[]
        for k in range(3):
            L=Q(counts[k]['lower_exact']);U=Q(counts[k]['upper_exact'])
            L=max(L,1-sum((Q(v['upper_exact']) for j,v in enumerate(counts) if j!=k),Q(0)))
            U=min(U,1-sum((Q(v['lower_exact']) for j,v in enumerate(counts) if j!=k),Q(0)))
            requires(L<=U,'count simplex inconsistent')
            bars.append(max(abs(q[k]-L),abs(q[k]-U)))
        tv=max(bars)
        requires(Q(witness['continuous_to_source_issued_finite_q2_COUNT_ONLY_TV_upper_exact'])==tv,'wrong count-only TV from simplex enclosure')
        requires(witness['global_COUNT_TV_bound_is_sufficiently_tight_for_1_percent_claim'] is False,'unsupported precision claim')
        requires(witness['complete_continuous_vs_atomic_W_total_variation_upper_small'] is False,'full-W TV is not certified')
        result['continuous_to_finite_q2_COUNT_TV_bound_independently_recomputed']=str(tv)
    return result


# Historical physical-history names and exactly one transition after initial epoch.
HISTORY_KEYS=(
 ('0_births_0_late',0,0,0),('0_births_1_late',0,0,1),('0_births_2_late',0,0,2),
 ('1_births_extinct_1_late',1,0,1),('1_births_extinct_no_late',1,0,0),
 ('1_births_survive_1_late',1,1,1),('1_births_survive_no_late',1,1,0),
 ('2_births_extinct_no_late',2,0,0),('2_births_one_survive_no_late',2,1,0),
 ('2_births_two_survive_no_late',2,2,0))

def _original_ten_history_intervals(m, epoch_count_bounds, raw_bounds):
    """Completely separate exact-rational enumerator using source transition
    population potential, independent Taylor enclosures from prior frozen D
    reference, and exhaustive site/group/survival masks. No W-node sampling.
    """
    from itertools import product
    from math import factorial
    b=m.group.base;lam=dy(b.birth_rate);gamma=dy(b.population_coupling)
    first=[]
    for n in range(3):
        raw=lam**n/factorial(n)
        ex=_exp_real_bounds(gamma*(n*(n-1)//2))
        first.append((raw*ex[0],raw*ex[1]))
    pk=[]
    for j,entry in enumerate(first):
        olo=sum((x[0] for n,x in enumerate(first) if n!=j),Q(0))
        ohi=sum((x[1] for n,x in enumerate(first) if n!=j),Q(0))
        pk.append((entry[0]/(entry[0]+ohi),entry[1]/(entry[1]+olo)))
    result={}
    for name,n0,nkeep,nborn in HISTORY_KEYS:
        variants=[]
        groups=((),) if n0==0 else (((0,),),) if n0==1 else (((0,),(1,)),((0,1),))
        for sites in product((0,1),repeat=n0):
            for parts in groups:
                terms=[]
                for mask in range(1<<n0):
                    ids=[k for k in range(n0) if mask&(1<<k)]
                    p=Q(1)
                    for i in range(n0):
                        x=dy(b.survival_by_site[sites[i]])
                        p*=x if i in ids else 1-x
                    pairs=sum((len([i for i in ids if i in g])*(len([i for i in ids if i in g])-1)//2 for g in parts))
                    for new in range(min(b.max_births_per_epoch,b.max_live-len(ids),b.max_ever_born-n0)+1):
                        total=len(ids)+new
                        exponent=gamma*(total*(total-1)//2+pairs)
                        ex=_exp_real_bounds(exponent)
                        scale=p*lam**new/factorial(new)
                        terms.append(((len(ids),new),scale*ex[0],scale*ex[1]))
                own_l=sum((x for key,x,y in terms if key==(nkeep,nborn)),Q(0))
                own_h=sum((y for key,x,y in terms if key==(nkeep,nborn)),Q(0))
                others_l=sum((x for key,x,y in terms if key!=(nkeep,nborn)),Q(0))
                others_h=sum((y for key,x,y in terms if key!=(nkeep,nborn)),Q(0))
                requires(own_l>0,'source required history support absent')
                variants.append((own_l/(own_l+others_h),own_h/(own_h+others_l)))
        L0=epoch_count_bounds[0][n0];L1=epoch_count_bounds[1][nkeep+nborn]
        low=raw_bounds[0]*pk[n0][0]*min(x[0] for x in variants)*L0[0]*L1[0]
        high=raw_bounds[1]*pk[n0][1]*max(x[1] for x in variants)*L0[1]*L1[1]
        result[name]=(low,high)
    return result

def _empty_history_full_class(m, likelihoods):
    b=m.group.base; lam=dy(b.birth_rate);gamma=dy(b.population_coupling)
    eh=_exp_real_bounds(gamma)
    po_lo=1/(1+lam+lam**2*eh[1]/2)
    po_hi=1/(1+lam+lam**2*eh[0]/2)
    field=sum((dy(q)*sum(dy(r) for r in b.field_transition[k]) for k,q in enumerate(b.field_initial)),Q(0))
    grp=sum((dy(q) for q in b.group_event_weights),Q(0))**2
    requires(likelihoods is not None and len(likelihoods)==2,'missing independent epoch intervals')
    return (field*grp*po_lo**2*likelihoods[0][0]*likelihoods[1][0],field*grp*po_hi**2*likelihoods[0][1]*likelihoods[1][1])


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--witness',required=True);ap.add_argument('--protocol',required=True);ap.add_argument('--pointwise');ap.add_argument('--q2dir');ap.add_argument('--output',required=True)
    args=ap.parse_args()
    r=independently_check(json.loads(Path(args.witness).read_text()),args.protocol,args.pointwise,args.q2dir)
    Path(args.output).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print(r['result'],r['case_id'])
