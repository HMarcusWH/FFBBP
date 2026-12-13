"""Source-FREE 90-digit alternate computation for D5 structural bounds.

This deliberately imports no FFBBP modules. It reads only raw JSON fixtures
and the frozen result, reconstructs independent analytic population/mark upper
formulas, verifies the rational enclosures contain the high-precision values.
Finite high-precision spotchecks are NOT the continuum proof: that rests on
nonnegative normalization and the exact-rational Taylor bounds in D5.
"""
from __future__ import annotations
import json
from pathlib import Path
from itertools import product
from fractions import Fraction as F
from math import factorial
import mpmath as mp

R=Path(__file__).resolve().parents[1]
mp.mp.dps=90


def M(v):
    if isinstance(v,float):q=F.from_float(v)
    elif isinstance(v,int):q=F(v)
    elif isinstance(v,str):q=F(v)
    else: raise ValueError('unexpected raw number')
    return mp.mpf(q.numerator)/mp.mpf(q.denominator)


def gauss(x,mean,var):return mp.exp(-(x-mean)**2/(2*var))/mp.sqrt(2*mp.pi*var)


def count_upper_raw(s,t,n):
    model=s['model'];g=model['group'];b=g['base'];prof=s['profile']
    maximum=max(sum(abs(M(x)) for x in row) for row in b['field_values'])
    extent=model['observation'];
    e=s['epochs'][t];rho=M(prof['shared_state_probability']);res=mp.mpf(0)
    for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
        p=prior
        for op in e['epoch']['opportunities']:
            src=op['sensor_id'];cat=extent['sensors'][src];prm=prof['sensors'][src]
            status='SCHEDULED_MISSING' if src in e['scheduled_missing_sensors'] else op['status']
            gain=1+sign*M(prm['relative_count_gain']);c=M(cat['clutter_rate'])
            zmin=gain*(c+n*min(M(z) for z in cat['return_rates'][0]+cat['return_rates'][1]) *mp.exp(-abs(M(model['field_return_gain']))*maximum))
            zmax=gain*(c+n*max(M(z) for z in cat['return_rates'][0]+cat['return_rates'][1]) *mp.exp(abs(M(model['field_return_gain']))*maximum))
            r0,rp=M(prm['report_empty']),M(prm['report_nonempty'])
            if status=='UNAVAILABLE':v=mp.mpf(1)
            elif status=='SCHEDULED_MISSING':
                ccoef=rp-r0;v=1-rp+ccoef*mp.exp(-zmin if ccoef>=0 else -zmax)
            elif status=='ACTIVE':
                count=len(op['marks'])
                if count==0:v=r0*mp.exp(-zmin)
                else:
                    gg=mp.mpf(1)
                    for mark in op['marks']:
                        x=M(mark[0]);bias=sign*M(prm['mark_bias'][0]);
                        h=gauss(x,M(cat['clutter_mean'][0])+bias,M(cat['clutter_covariance'][0][0]))
                        for idx in range(len(cat['return_rates'][0])*len(cat['return_rates'])):
                            mu=M(cat['mark_offsets'][idx//2][idx%2][0])+M(extent['site_centers'][idx//2][0])+bias
                            # Reconstruct raw source measurement variance (site+extent+source).
                            var=M(extent['extent_covariances'][idx%2][0][0])+M(cat['measurement_covariance'][0][0])
                            h=max(h,gauss(x,mu,var))
                        gg*=h
                    optimum=max(zmin,min(M(count),zmax))
                    v=rp*gg*optimum**count*mp.exp(-optimum)
            else:raise RuntimeError('unsupported status')
            p*=v
        res+=p
    return res


def pop_rows_raw(b,sites,groups,everborn):
    n=len(sites);lam=M(b['birth_rate']);gamma=M(b['population_coupling']);rows=[]
    for mask in product((0,1),repeat=n):
        survivors={i for i,m in enumerate(mask) if m}
        surv=mp.mpf(1)
        for m,site in zip(mask,sites):
            prob=M(b['survival_by_site'][site]);surv*=prob if m else 1-prob
        kmax=min(b['max_births_per_epoch'],b['max_live']-len(survivors),b['max_ever_born']-everborn)
        for k in range(kmax+1):
            count=len(survivors)+k
            pairs=sum((len(survivors.intersection(set(block)))*(len(survivors.intersection(set(block)))-1))//2 for block in groups)
            energy=gamma*(count*(count-1)//2+pairs)
            w=surv*lam**k/factorial(k)*mp.exp(energy)
            if w:rows.append((count,w))
    return rows


def source_free_structural_up(s):
    b=s['model']['group']['base'];y0=[count_upper_raw(s,0,n) for n in range(3)]
    y1=[count_upper_raw(s,1,n) for n in range(3)]
    init=pop_rows_raw(b,(),(),0);initden=sum(w for n,w in init)
    contributions=[]
    for n in range(3):
        p=sum(w for i,w in init if i==n)/initden
        if p==0:continue
        parts=[()] if n==0 else [((0,),)] if n==1 else [((0,),(1,)),((0,1),)]
        v=mp.mpf(0)
        for sites in product(range(b['site_count']),repeat=n):
            for group in parts:
                row=pop_rows_raw(b,sites,group,n)
                score=sum(weight*y1[k] for k,weight in row)/sum(weight for k,weight in row)
                v=max(v,score)
        contributions.append(p*y0[n]*v)
    return sum(contributions),y0,y1


def clutter_empty_path(s):
    b=s['model']['group']['base'];lam=M(b['birth_rate']);gam=M(b['population_coupling'])
    p0=1/(1+lam+lam**2*mp.exp(gam)/2)
    all_epoch=[]
    for t in range(2):
        ep=s['epochs'][t];prof=s['profile'];rho=M(prof['shared_state_probability'])
        e=mp.mpf(0)
        for sign,prior in ((0,1-rho),(-1,rho/2),(1,rho/2)):
            v=prior
            for op in ep['epoch']['opportunities']:
                src=op['sensor_id'];prm=prof['sensors'][src];c=s['model']['observation']['sensors'][src]
                gain=1+sign*M(prm['relative_count_gain']);rate=gain*M(c['clutter_rate'])
                status='SCHEDULED_MISSING' if src in ep['scheduled_missing_sensors'] else op['status']
                r0,rp=M(prm['report_empty']),M(prm['report_nonempty'])
                if status=='UNAVAILABLE':ob=mp.mpf(1)
                elif status=='SCHEDULED_MISSING':ob=(1-rp)+(rp-r0)*mp.exp(-rate)
                elif status=='ACTIVE':
                    nn=len(op['marks']);ob=(r0 if nn==0 else rp)*mp.exp(-rate)
                    for mark in op['marks']:
                        ob*=rate*gauss(M(mark[0]),M(c['clutter_mean'][0])+sign*M(prm['mark_bias'][0]),
                                       M(c['clutter_covariance'][0][0]))
                else:raise RuntimeError(status)
                v*=ob
            e+=v
        all_epoch.append(e)
    return p0**2*all_epoch[0]*all_epoch[1]


def main():
    frozen=json.loads((R/'evidence/e7_e3g_d5_research/FROZEN_D5_SOURCE_BOUNDS.json').read_text())
    audits={}
    for label,fn in [('ZERO_RETURN','evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json'),
                     ('ONE_MARK','evidence/e7_e3g_d4_research/SCENARIO_T2_Q2_ONE_MARK_SYNTHETIC.json')]:
        s=json.loads((R/fn).read_text())
        record=frozen['records'][label]
        hi,y0,y1=source_free_structural_up(s)
        fhi=M(record['all_world_evidence_upper_exact'])
        witness=clutter_empty_path(s)
        numerator_floor=M(record['zero_birth_joint_numerator_lower_exact'])
        assert 0<numerator_floor<=witness<=hi<=fhi
        for t,y in enumerate((y0,y1)):
            for n,p in enumerate(y):
                exact_interval=record['structural_count_upper']['conditional_epoch_count_upper'][str(t)][str(n)]
                assert p<=M(exact_interval)
        lower_posterior=M(record['zero_birth_two_epoch_posterior_lower_exact'])
        assert lower_posterior<=witness/hi
        audits[label]={
          '90digit_source_free_structural_upper':mp.nstr(hi,50),
          'certifying_exact_fraction_upper':record['all_world_evidence_upper_exact'],
          '90digit_source_free_no_birth_path_evidence':mp.nstr(witness,50),
          'all_rational_intervals_contain_independent_results':True,
          'source_real_posterior_bound_verified_under_assumptions':True,
          'not_a_proof_of_rounding_for_the_actual_q2_filter':True,
        }
    dest=R/'evidence/e7_e3g_d5_research/INDEPENDENT_90DIGIT_D5_AUDIT.json'
    dest.write_text(json.dumps({'schema':'FFBBP_E7_E3G_D5_SOURCE_FREE_HIGH_PRECISION_AUDIT_V1',
        'source_library_imported':False,'not_independent_physical_source_validation':True,
        'scientific_status':'SOFT_ONLY','records':audits},sort_keys=True,indent=2)+'\n')
    print('PASS: independent source-free 90-digit D5 structural/cardinality and no-birth checks:',len(audits))


if __name__=='__main__':main()
