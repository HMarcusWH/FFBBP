"""No-FFBBP-import numerical cross-check of D3. High precision is diagnostic, NOT proof.

Checks every source D3 reported ideal-parent/child root bracket at 105-decimal
working precision using mpmath's independently evaluated Beta CDF. Directly
builds source binary-exact model coefficients from the frozen source JSON.
"""
from __future__ import annotations
import argparse, json
from fractions import Fraction as F
from pathlib import Path
import mpmath as mp


def mfrac(x):
    if isinstance(x,float):x=F.from_float(x)
    if not isinstance(x,F):x=F(x)
    return mp.mpf(x.numerator)/x.denominator


def root_quantile(u,a,b):
    low=mp.mpf(0); high=mp.mpf(1)
    for i in range(270):
        mid=(low+high)/2
        v=mp.betainc(a,b,0,mid,regularized=True)
        if v < u:low=mid
        else:high=mid
    return (low+high)/2


def ideal_u(q,i):
    if q==1:return mp.mpf('0.5')
    if q==2:
        z=1/mp.sqrt(3)
        return (1-z)/2 if i==0 else (1+z)/2
    if q==3:
        z=mp.sqrt(mp.mpf(3)/5)
        return ((1-z)/2,mp.mpf('0.5'),(1+z)/2)[i]
    raise ValueError('order 1 to 3 only')


def main():
    pa=argparse.ArgumentParser()
    pa.add_argument('--scenario',required=True)
    pa.add_argument('--reports',nargs='+',required=True)
    pa.add_argument('--out',required=True)
    args=pa.parse_args()
    data=json.loads(Path(args.scenario).read_text())
    if data['schema']!='FFBBP_E7_E3G_B_INPUT_V1':
        raise ValueError('wrong source scenario')
    beta=data['model']['group']['beta_initial']
    persistence=data['model']['group']['persistence']
    files=[json.loads(Path(k).read_text()) for k in args.reports]
    seen=set();records=[];parent_roots={}
    mp.mp.dps=105
    for file in files:
        if file['schema']!='FFBBP_E7_E3G_D3_SURVIVOR_BETA_SOURCE_SUBCERTIFICATE_V1':
            raise ValueError('unexpected certificate schema')
        q=file['order']
        for r in file['details']:
            j,i,t=r['coordinate'],r['parent_node_index'],r['child_node_index']
            al,be=mfrac(beta[j][0]),mfrac(beta[j][1]);k=mfrac(persistence[j])
            ui=ideal_u(q,i);ut=ideal_u(q,t)
            if (q,j,i) not in seen:
                seen.add((q,j,i))
                parent=root_quantile(ui,al,be)
                parent_roots[(q,j,i)]=parent
                lo=mfrac(F(r['parent_quantile_ideal_lower_exact']))
                hi=mfrac(F(r['parent_quantile_ideal_upper_exact']))
                p_ok=lo<=parent<=hi
                if not p_ok:raise AssertionError('ideal parent outside source rational interval')
                records.append({'order':q,'coordinate':j,'parent':i,'parent_in_interval':True})
            # Same mathematically computed parent across its child nodes.
            parent=parent_roots[(q,j,i)]
            at=al+k*parent;bt=be+k*(1-parent)
            lo=mfrac(F(r['ideal_child_quantile_lower_exact']))
            hi=mfrac(F(r['ideal_child_quantile_upper_exact']))
            plo=mp.betainc(at,bt,0,lo,regularized=True)
            phi=mp.betainc(at,bt,0,hi,regularized=True)
            good=(plo<=ut<=phi)
            if not good:raise AssertionError(f'child Beta CDF outside interval at {(q,j,i,t)}')
            records.append({'order':q,'coordinate':j,'parent':i,'child':t,
                            'child_CDF_bracket_contains_ideal_probability':True})
    counts={str(q):sum(r.get('child') is not None and r['order']==q for r in records) for q in (1,2,3)}
    result={'schema':'FFBBP_E7_E3G_D3_INDEPENDENT_MPMATH_105D_DIAGNOSTIC_V1',
        'scope':'source-free mpmath noncertifying cross-check of rational certified intervals',
        'claim':'SOFT_ONLY','orders_checked':[1,2,3],
        'parent_root_checks':len(seen),'child_CDF_interval_checks':sum(map(int,(r.get('child') is not None for r in records))),
        'child_checks_by_order':counts,'all_checks':True,
        'independent_of_FFBBP_source_imports':True,
        'not_proof_of_mpmath_correctness_or_real_sensor_calibration':True,
        'decision':'ABSTAIN',
        'records':records}
    Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('Independent mpmath D3 interval checks:', result['parent_root_checks'], 'parents,',result['child_CDF_interval_checks'],'children; PASS')

if __name__=='__main__':main()
