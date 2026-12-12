"""Source-free 110-digit independent no-birth path check. Noncertifying crosscheck.

Uses only model/observation JSON and mpmath. Does not import ffbbp,
D4/D5/D6 or their reference functions. The proof belongs to D6's Fraction
nonnegative Taylor and Gaussian intervals, NOT high precision agreement.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from mpmath import mp


def mp_source_number(v):
    if isinstance(v,bool) or not isinstance(v,(int,float)):
        raise TypeError('source binary numeric required')
    if isinstance(v,int):return mp.mpf(v)
    a,b=v.as_integer_ratio()
    return mp.mpf(a)/mp.mpf(b)


def selected_clutter_given_sign(scenario,epoch,sign):
    prof=scenario['profile'];obs=scenario['model']['observation']['sensors']
    val=mp.mpf(1)
    missing=set(epoch['scheduled_missing_sensors'])
    for op in epoch['epoch']['opportunities']:
        sid=op['sensor_id'];p=prof['sensors'][sid];c=obs[sid]
        status='SCHEDULED_MISSING' if sid in missing else op['status']
        if status=='UNAVAILABLE':continue
        lam=mp_source_number(c['clutter_rate'])*(1+sign*mp_source_number(p['relative_count_gain']))
        r0=mp_source_number(p['report_empty']);rplus=mp_source_number(p['report_nonempty'])
        empty=mp.exp(-lam)
        if status=='SCHEDULED_MISSING':
            val*=1-rplus+(rplus-r0)*empty
            continue
        if status!='ACTIVE':raise ValueError('unsupported status')
        marks=op['marks'];out=(r0 if not marks else rplus)*empty
        mu=mp_source_number(c['clutter_mean'][0])+sign*mp_source_number(p['mark_bias'][0])
        cov=mp_source_number(c['clutter_covariance'][0][0])
        for xy in marks:
            x=mp_source_number(xy[0]);normal=mp.exp(-(x-mu)**2/(2*cov))/mp.sqrt(2*mp.pi*cov)
            out*=lam*normal
        val*=out
    return val


def independent_no_birth(scenario):
    b=scenario['model']['group']['base'];profile=scenario['profile']
    lam=mp_source_number(b['birth_rate']);couple=mp_source_number(b['population_coupling'])
    cap=min(b['max_live'],b['max_ever_born'],b['max_births_per_epoch'])
    z=mp.fsum(lam**k/mp.factorial(k)*mp.exp(couple*k*(k-1)/2) for k in range(cap+1))
    pzero=1/z
    rho=mp_source_number(profile['shared_state_probability'])
    reports=[]
    for epoch in scenario['epochs']:
        reports.append((1-rho)*selected_clutter_given_sign(scenario,epoch,0)
               +rho/2*selected_clutter_given_sign(scenario,epoch,-1)
               +rho/2*selected_clutter_given_sign(scenario,epoch,1))
    return {'probability_zero_birth_per_epoch':mp.nstr(pzero,100),
            'epoch_observation_densities':[mp.nstr(v,100) for v in reports],
            'joint_no_birth_evidence':mp.nstr(pzero**2*reports[0]*reports[1],105)}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--scenario',required=True)
    ap.add_argument('--out',required=True);args=ap.parse_args()
    mp.dps=110
    s=json.loads(Path(args.scenario).read_text())
    if s.get('schema')!='FFBBP_E7_E3G_B_INPUT_V1' or s.get('research_claim')!='SOFT_ONLY' or len(s['epochs'])!=2:
        raise ValueError('independent reference bounded frozen scenario only')
    out={'schema':'FFBBP_D6_SOURCE_FREE_110_DIGIT_NO_BIRTH_CROSSCHECK_V1',
         'claim':'SOFT_ONLY','noncertifying_high_precision_support_only':True,
         'result':independent_no_birth(s)}
    p=Path(args.out);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print(out['result']['joint_no_birth_evidence'])

if __name__=='__main__':main()
