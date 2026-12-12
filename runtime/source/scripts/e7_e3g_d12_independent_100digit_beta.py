"""Source-free high-precision numerical corroboration (NOT mathematical proof).

Uses 100+ decimal-digit mpmath and bisection from the literal, frozen source
coefficients interpreted as binary rationals. Nothing from ffbbp is imported.
The source D3 *rational intervals* remain the certifying objects.
"""
import argparse,json
from fractions import Fraction as F
from pathlib import Path
import mpmath as mp


def q(x):
    r=F(x) if isinstance(x,str) else F.from_float(float(x))
    return mp.mpf(r.numerator)/r.denominator


def bisect_beta(a,b,u):
    lo=mp.mpf('0');hi=mp.mpf('1')
    for _ in range(355):
        mid=(lo+hi)/2
        if mp.betainc(a,b,0,mid,regularized=True)<u:lo=mid
        else:hi=mid
    return (lo+hi)/2


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True);args=ap.parse_args()
    root=Path(args.root); mp.mp.dps=108
    d3=json.loads((root/'evidence/e7_e3g_d3_research/SOURCE_SURVIVOR_Q2.json').read_text())
    scenario=json.loads((root/'evidence/e7_e3g_d11_research/D11_105DIGIT_WITNESS_INPUT.json').read_text())
    prior=scenario['model']['group']['beta_initial'];persistence=scenario['model']['group']['persistence']
    us=((1-1/mp.sqrt(3))/2,(1+1/mp.sqrt(3))/2)
    records=[];maxgap=mp.mpf('0')
    for record in d3['details']:
        j=record['coordinate'];i=record['parent_node_index'];child=record['child_node_index']
        a0,b0=map(q,prior[j]);pers=q(persistence[j]);par=bisect_beta(a0,b0,us[i])
        alpha=a0+pers*par;beta=b0+pers*(1-par)
        child_w=bisect_beta(alpha,beta,us[child]);src=q(record['source_child_quantile_float'])
        lo=q(record['ideal_child_quantile_lower_exact']);hi=q(record['ideal_child_quantile_upper_exact'])
        gap=abs(child_w-src);maxgap=max(maxgap,gap)
        limit=q(record['source_child_quantile_absolute_error_upper_exact'])
        if not (lo<=child_w<=hi and gap<=limit):raise ValueError('high-precision witness escapes rational certificate')
        records.append({'coordinate':j,'parent_index':i,'child_index':child,
          'source_to_ideal_discrepancy_100_digit_display':mp.nstr(gap,28),
          'contained_in_frozen_rational_Beta_bracket':True})
    out={'schema':'FFBBP_D12_SOURCE_FREE_HIGH_PRECISION_SURVIVOR_GRID_WITNESS_V1',
       'method':'108 digit mpmath Beta regularized CDF bisection, 355 splits per root; no ffbbp imports',
       'scope':'8 survivor q2 nodes with 4 parent nodes; numerical corroboration only',
       'witnesses_passed':len(records),'witnesses_total':8,
       'maximum_source_to_ideal_discrepancy_display':mp.nstr(maxgap,30),
       'rational_certificate_from_D3_is_mathematical_authority':True,
       'no_continuous_W_quadrature_bias_certificate':True,
       'claim':'SOFT_ONLY','records':records}
    path=Path(args.out);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('8/8 high precision survivor-node witnesses PASS; max',mp.nstr(maxgap,22))
if __name__=='__main__':main()
