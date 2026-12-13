"""Independent global D24U ratio checker: stdlib only, no ffbbp imports.

Re-derives source-wide Gaussian/exp bounds using separate Fraction Taylor,
Machin pi, integer-square-root arithmetic and exactly reconstructs all ten
transported history and posterior interval endpoints. No binary64 q2 claim.
"""
from __future__ import annotations
from fractions import Fraction as Q
from math import factorial,isqrt
from hashlib import sha256
from pathlib import Path
from itertools import product
import json,argparse
ROOT=Path(__file__).resolve().parents[1]
S=10**64

def r(v):
    if isinstance(v,Q):return v
    if isinstance(v,int):return Q(v)
    if isinstance(v,float):return Q.from_float(v)
    return Q(v)

def snap(lo,hi):
    lo,hi=r(lo),r(hi)
    if lo>hi:raise ValueError('backward independent interval')
    a=(lo.numerator*S)//lo.denominator
    b=-((-hi.numerator*S)//hi.denominator)
    return Q(a,S),Q(b,S)

def mul(x,y):
    z=[a*b for a in x for b in y]
    return snap(min(z),max(z))

def pos_exp(x,terms=60):
    x=r(x)
    if not 0<=x<24:raise ValueError('exp domain')
    n=max(1,int(2*x)+1);z=x/n
    if z>Q(1,2):raise ValueError('scaled exp domain')
    s=sum((z**k/factorial(k) for k in range(terms+1)),Q())
    upper=s+z**(terms+1)/factorial(terms+1)/(1-z/Q(terms+2))
    return snap(s**n,upper**n)

def exp(x):
    x=r(x)
    if x>=0:return pos_exp(x)
    l,h=pos_exp(-x)
    return snap(1/h,1/l)

def pi():
    def atan(den,n):
        x=Q(1,den)
        s=sum(((-1)**j*x**(2*j+1)/Q(2*j+1) for j in range(n)),Q())
        t=(-1)**n*x**(2*n+1)/Q(2*n+1)
        return min(s,s+t),max(s,s+t)
    lo5,hi5=atan(5,54);lo239,hi239=atan(239,20)
    return snap(16*lo5-4*hi239,16*hi5-4*lo239)

def sqrt_iv(x):
    a,b=x
    if a<=0:raise ValueError('sqrt nonpositive')
    def fl(y):return Q(isqrt(y.numerator*S*S//y.denominator),S)
    l=fl(a);h=fl(b)
    if h*h<b:h+=Q(1,S)
    return l,h

def gaussian(y,mean,var):
    y,mean,var=map(r,(y,mean,var))
    if not 0<var<1000:raise ValueError('Gaussian variance')
    ex=exp(-(y-mean)**2/(2*var))
    p=pi()
    den=sqrt_iv((2*p[0]*var,2*p[1]*var))
    return snap(ex[0]/den[1],ex[1]/den[0])

def canonical(v):return sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def independently_check(protocol,parent,cert):
    assert cert['schema']=='FFBBP_D24U_C07_EXACT_REAL_MARK_TO_EMPTY_LIKELIHOOD_TRANSPORT_V1'
    assert cert['claim']=='SOFT_ONLY' and cert['mandatory_abstention'] is True
    assert cert['new_finite_q2_reference_executed'] is False and cert['new_TV_vs_q2_error_certified'] is False
    assert cert['comparison_complete_posterior_computed'] is False
    assert cert['new_source_finite_q2_binary64_allowance_derived'] is False
    assert cert['new_source_specific_continuous_beta_numerical_quadrature_run'] is False
    assert protocol['pre_execution_digest']=='5a2058d33630e36eaf334c17d44f4e7b08eff5ac3f0f1fe48c2c316829a53dd8'
    assert canonical({k:v for k,v in protocol.items() if k!='pre_execution_digest'})==protocol['pre_execution_digest']
    assert canonical(parent)=='87ecf0f6bbf412da659e4a803043eac9fbfd08c40fe28d411f2130682b36c4b7'
    cases={c['id']:c for c in protocol['cases']}
    co,empty=cases['C00_frozen_control'],cases['C07_B1_empty']
    assert cert['old_observation_sha256']==co['observation_digest'] and cert['new_observation_sha256']==empty['observation_digest']
    assert cert['new_observation_sha256']!='23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6'
    cat=co['model']['observation']['sensors']['B'];prof=co['profile']['sensors']['B']
    rate=co['model']['field_return_gain'];fv=co['model']['group']['base']['field_values'];r0=r(prof['report_empty']);rp=r(prof['report_nonempty']);count_bounds={};comparisons=0
    for count in (0,1,2):
        independent=[]
        for f,sign in product((0,1),(-1,0,1)):
            vec=list(map(r,fv[f]));lower=sum((min(Q(0),v) for v in vec),Q());upper=sum((max(Q(0),v) for v in vec),Q())
            gain=1+sign*r(prof['relative_count_gain'])
            low_e=exp(r(rate)*lower)[0];high_e=exp(r(rate)*upper)[1]
            cluter=r(cat['clutter_rate'])
            gc=gaussian(r('.25'),r(cat['clutter_mean'][0])+sign*r(prof['mark_bias'][0]),r(cat['clutter_covariance'][0][0]))
            # The independently resolved source target means/variances are:
            # site0 extent0 0; site0 extent1 +0.12; site1 extent0 1;
            # site1 extent1 1-0.12. Covariance measurement + extent.
            means=[r(0),r(cat['mark_offsets'][0][1][0]),r(1),r(1)+r(cat['mark_offsets'][1][1][0])]
            variances=[r(cat['measurement_covariance'][0][0])+r(row[0][0]) for row in co['model']['observation']['extent_covariances']]
            variances=variances*2
            ratevec=[r(z) for row in cat['return_rates'] for z in row]
            arr=[]
            for z in range(4):
                gz=gaussian(r('.25'),means[z]+sign*r(prof['mark_bias'][0]),variances[z]);ra=ratevec[z]
                arr.append((ra*low_e,ra*high_e,ra*low_e*gz[0],ra*high_e*gz[1]))
            ml=gain*(cluter*gc[0]+count*min(z[2] for z in arr))
            mu=gain*(cluter*gc[1]+count*max(z[3] for z in arr))
            ll=gain*(cluter+count*min(z[0] for z in arr));lh=gain*(cluter+count*max(z[1] for z in arr))
            stored=next(v for v in cert['source_factor_proof_ledger'][str(count)] if v['field']==f and v['nuisance_sign']==sign)
            # Fresh independent rational bounds must be sharper than the inherited caps.
            assert Q(stored['mark_intensity_lower_exact'])<=ml<=mu<=Q(stored['mark_intensity_upper_exact'])
            assert Q(stored['intensity_lower_exact'])<=ll<=lh<=Q(stored['intensity_upper_exact'])
            assert Q(stored['empty_over_mark_lower_exact'])<=r0/(rp*mu)<=r0/(rp*ml)<=Q(stored['empty_over_mark_upper_exact'])
            independent.append((r0/(rp*mu),r0/(rp*ml)))
            comparisons+=1
        k=cert['history_count_to_ratio_intervals'][str(count)]
        rlo,rhi=Q(k['lower_exact']),Q(k['upper_exact'])
        assert rlo<=min(q[0] for q in independent) and rhi>=max(q[1] for q in independent)
        count_bounds[count]=(rlo,rhi)
    assert comparisons==18
    legal={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
           '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
           '1_births_survive_1_late':2,'1_births_survive_no_late':1,
           '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
           '2_births_two_survive_no_late':2}
    assert set(cert['complete_disjoint_ten_history_evidence_enclosures'])==set(legal)==set(parent['all_histories'])
    total={k:[Q(0),Q(0)] for k in (0,1,2)}
    for key,k in legal.items():
        old=parent['all_histories'][key];expected=(Q(old['lower_exact'])*count_bounds[k][0],Q(old['upper_exact'])*count_bounds[k][1]);new=cert['complete_disjoint_ten_history_evidence_enclosures'][key]
        assert new['count']==k and new['fresh_numerical_integral'] is False
        assert expected==(Q(new['lower_exact']),Q(new['upper_exact']))
        total[k][0]+=expected[0];total[k][1]+=expected[1]
    L=sum((p[0] for p in total.values()),Q());U=sum((p[1] for p in total.values()),Q());assert 0<L<=U
    assert str(L)==cert['total_evidence_lower_exact'] and str(U)==cert['total_evidence_upper_exact']
    for k in range(3):
        lo,hi=total[k];others=[j for j in range(3) if j!=k]
        ex_l=lo/(lo+sum((total[j][1] for j in others),Q()));ex_u=hi/(hi+sum((total[j][0] for j in others),Q()))
        val=cert['terminal_posterior_count_enclosures'][str(k)]
        assert ex_l==Q(val['lower_exact']) and ex_u==Q(val['upper_exact']) and 0<ex_l<=ex_u<=1
    return {'schema':'FFBBP_D24U_SOURCE_FREE_FRACTION_CROSSCHECK_V1','claim':'SOFT_ONLY','mandatory_abstention':True,
      'source_free_exp_gauss_pi_and_sqrt_rational_interval':True,
      'independent_global_field_nuisance_count_bounds_checked':comparisons,
      'exact_history_recomposition_checked':10,'exact_terminal_probability_bounds_checked':3,
      'preregistered_C07_not_replaced_by_C05':True,'new_source_q2_numerical_allowance_derived':False,
      'complete_new_terminal_posterior_interval_exists':True,
      'full_new_TV_error_certified':False,'decision':'ABSTAIN_FULL_JOINT_OPERATIONAL'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'evidence/e7_e3g_d24u_research/D24U_INDEPENDENT_FRACTION_CHECK.json');a=p.parse_args()
    if a.out.exists():raise ValueError('D24U independent verifier refuses output overwrite')
    inputs=(ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',ROOT/'evidence/e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json',ROOT/'evidence/e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json')
    data=[json.loads(x.read_text()) for x in inputs]
    result=independently_check(*data)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('D24U INDEPENDENT FRACTION CHECK PASSED',result['independent_global_field_nuisance_count_bounds_checked'])
    print('sha',sha256(a.out.read_bytes()).hexdigest())
