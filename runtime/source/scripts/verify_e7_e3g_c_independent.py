#!/usr/bin/env python3
"""Independent of the new E3G-C module: mathematical Fraction TV and source
G row/Poisson category checks. B017 original row remains a shared dependency;
not an independent certification of its source transition mathematics.
"""
from __future__ import annotations
import argparse,json,sys,math
from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path

R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_population_quadrature import transition_row


def verify(scenario,claim):
    if claim.get('claim')!='SOFT_ONLY' or claim['epochs']!=1:raise AssertionError('research claims')
    mod=scenario['model'];profile=scenario['profile'];q=scenario['quadrature_order'];schedule=scenario['sensor_schedule']
    # Separate, purely rational Lipschitz and monotone-transport calculation.
    assert q in (1,2,3)
    weights={1:(Fraction(1),),2:(Fraction(1,2),Fraction(1,2)),
        3:(Fraction(5,18),Fraction(4,9),Fraction(5,18))}[q]
    assert sum(weights)==1
    # Gaussian nodes on the uniform CDF lie in these exact rational cells.
    # q3: sqrt(3/5) > 4/9 since 3/5 > 16/81.
    assert Fraction(3,5)>Fraction(16,81)
    b=mod['group']['base'];max_n=b['max_live'];count=sum(x=='SCHEDULED' for x in schedule.values())
    vmax=sum(max(abs(Fraction.from_float(float(row[j]))) for row in b['field_values']) for j in (0,1))
    factor=abs(Fraction.from_float(float(b['field_motion_gain'])))+Fraction(count,2)*abs(Fraction.from_float(float(mod['field_return_gain'])))
    rigorous=min(Fraction(1),max(weights)*max_n*vmax*factor)
    assert rigorous==Fraction(claim['ideal_quantile_quadrature_TV_upper_fraction'])
    # Independent category counting uses *inherited* B017 normalized finite
    # source transition row, NOT the E3G-C module nor its PMF computation.
    model=GaussianGroupBridgeModel.from_dict(mod)
    row=transition_row(model,None,q)
    assert len(row)==claim['G_worlds']
    sensor=tuple(sorted(profile['sensors']))
    results=defaultdict(float)
    P=profile['shared_state_probability']
    for world,p in row:
        field=world[0][0];extent=dict(world[1]);entities=world[0][2]
        for sign,weight in ((0,1-P),(-1,P/2),(1,P/2)):
            c=[]
            for s in sensor:
                if schedule[s]=='UNAVAILABLE':c.append({'U':1.});continue
                source=mod['observation']['sensors'][s]
                source_profile=profile['sensors'][s]
                lam=source['clutter_rate']
                for i,site,W in entities:
                    # This rate is the original E3G site/extent response law.
                    base_rate=source['return_rates'][site][extent[i]]
                    response=sum(x*y for x,y in zip(b['field_values'][field],W))
                    lam+=base_rate*math.exp(mod['field_return_gain']*response)
                lam*=1.+sign*source_profile['relative_count_gain']
                z=math.exp(-lam)
                e=z*source_profile['report_empty']
                pp=(1-z)*source_profile['report_nonempty']
                missing=z*(1-source_profile['report_empty'])+(1-z)*(1-source_profile['report_nonempty'])
                assert abs(e+pp+missing-1)<2e-14
                c.append({'E':e,'P':pp,'M':missing})
            for v,w in product(c[0],c[1]):results[f'{sensor[0]}:{v}|{sensor[1]}:{w}']+=p*weight*c[0][v]*c[1][w]
    assert set(results)==set(claim['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED'])
    maxerr=max(abs(results[k]-claim['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED'][k]) for k in results)
    assert maxerr<2e-12,maxerr
    return dict(schema='FFBBP_E7_E3G_C_SEPARATE_TV_PROOF_AND_PARENT_ROW_REFERENCE_V1',claim='SOFT_ONLY',
        signed_physical_source_authenticated=False,
        proof='MONOTONE_QUANTILE_TRANSPORT_PLUS_GIBBS_TV_PLUS_POISSON_VOID_TV',
        real_source_binary64_or_beta_inverse_error_certified=False,
        full_Gaussian_markset_or_T2_posterior_error_certified=False,
        inherited_B017_transition_source_not_independently_reproved=True,
        tested_quadrature_order=q,states=len(row),
        rigorous_ideal_count_and_discreteG_T1_TV_upper=str(rigorous),
        independent_source_row_count_category_max_abs_error=maxerr,
        category_normalization=math.fsum(results.values()))


def main():
    pa=argparse.ArgumentParser();pa.add_argument('--scenario',required=True);pa.add_argument('--report',required=True);pa.add_argument('--out',required=True)
    a=pa.parse_args()
    d=verify(json.loads(Path(a.scenario).read_text()),json.loads(Path(a.report).read_text()))
    Path(a.out).write_text(json.dumps(d,sort_keys=True,indent=2)+'\n');print('PASS q',d['tested_quadrature_order'],'error',d['independent_source_row_count_category_max_abs_error'])
if __name__=='__main__':main()
