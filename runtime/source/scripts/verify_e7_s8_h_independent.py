#!/usr/bin/env python3
"""Independent-of-FFBBP 65dps source-ideal-real T1..T4 likelihood audit.

Reuses the independently stated SOURCE NUMERICAL FORMULAS from the S8-G
standalone independent verifier, NEVER production FFBBP imports. General
four-epoch forward product is independently implemented and compared against
complete hidden-history T2 enumeration. Numerical crosscheck only.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
from fractions import Fraction
from itertools import product
import mpmath as mp
# The peer source is standalone and contains no FFBBP package imports.
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_e7_s8_g_independent as ref
mp.mp.dps=65
FAMILIES=ref.FAMILIES


def point_profiles(scenario,kind):
    uncertainty=scenario['uncertainty'];mode=uncertainty['mode']
    boxes=[uncertainty['parameter_box']]*len(scenario['records']) if mode=='SHARED' else uncertainty['parameter_boxes']
    out=[]
    for box in boxes:
        point={}
        for name,(low,high) in box.items():
            if kind=='low':f=Fraction(low)
            elif kind=='high':f=Fraction(high)
            else:f=(Fraction(low)+Fraction(high))/2
            point[name]=mp.mpf(f.numerator)/f.denominator
        out.append(point)
    return tuple(out)


def highprecision_forward(family,records,profiles):
    """Dynamic sums directly over source states, no FFBBP imports.

    Reorganize exactly the normalized joint Markov sum; no assumption of iid
    observed epochs and no multiplying marginal sensor likelihoods.
    """
    st=ref.states(family);gs=ref.GAINS
    em=[[[ref.emission(family,s,g,record,p) for g in gs] for s in st]
        for record,p in zip(records,profiles)]
    alpha=[[ref.phys_prior(family,s)*ref.gain_prior(g)*em[0][j][k]
            for k,g in enumerate(gs)] for j,s in enumerate(st)]
    ps=[[ref.phys_transition(family,s,t) for t in st] for s in st]
    gn=[[ref.gain_transition(g,h) for h in gs] for g in gs]
    for t in range(1,len(records)):
        # Independent implementation of summation: first physical transition,
        # then gain transition. Both Markov factors are normalized separately.
        pstep=[[mp.fsum(alpha[i][k]*ps[i][j] for i in range(len(st)))
                for k in range(len(gs))] for j in range(len(st))]
        alpha=[[mp.fsum(pstep[j][k]*gn[k][l] for k in range(len(gs)))*em[t][j][l]
                for l in range(len(gs))] for j in range(len(st))]
    return mp.fsum(x for row in alpha for x in row)


def run(scenario,certificate):
    assert scenario['max_leaves']>=1
    seen=[]
    for key in ('low','mid','high'):
        profiles=point_profiles(scenario,key)
        evidences={family:highprecision_forward(family,scenario['records'],profiles) for family in FAMILIES}
        assert evidences['equiv_field']==evidences['equiv_sensor']
        for family,lv in evidences.items():
            interval=certificate['family_evidence_intervals'][family]
            low=mp.mpf(Fraction(interval['low_fraction']).numerator)/Fraction(interval['low_fraction']).denominator
            high=mp.mpf(Fraction(interval['high_fraction']).numerator)/Fraction(interval['high_fraction']).denominator
            assert low<=lv<=high,(key,family,lv,low,high)
        posterior=(evidences['physical_field']+evidences['field_plus_interaction'])/mp.fsum(evidences.values())
        i=certificate['field_class_posterior_enclosure']
        l,h=(mp.mpf(Fraction(i[d]).numerator)/Fraction(i[d]).denominator for d in ('low_fraction','high_fraction'))
        assert l<=posterior<=h,(key,posterior,l,h)
        if len(scenario['records'])==2 and scenario['uncertainty']['mode']=='SHARED':
            for family in FAMILIES:
                h2=ref.full_history(family,scenario['records'],profiles[0])
                assert mp.fabs(h2-evidences[family])<mp.mpf('1e-55')
        seen.append({'vector':key,'field_class_probability':mp.nstr(posterior,40),
                     'family_likelihoods':{n:mp.nstr(evidences[n],26) for n in FAMILIES}})
    return {'schema':'FFBBP_E7_S8_H_INDEPENDENT_SOURCE_MP65_V1','claim':'SOFT_ONLY',
            'no_FFBBP_package_imports':True,'precision_digits':65,'epochs':len(scenario['records']),
            'nuisance_mode':scenario['uncertainty']['mode'],
            'source_posterior_interval_containments':3,
            'source_family_interval_containments':3*len(FAMILIES),
            'full_history_T2_parity':len(FAMILIES)*3 if len(scenario['records'])==2 and scenario['uncertainty']['mode']=='SHARED' else 0,
            'samples':seen,
            'continuum_proof_not_derived_from_three_points':True,
            'real_physical_source_calibration':False,'realworld_E3G_transfer':False}


def canonical(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True);args=p.parse_args()
    sc=json.loads(Path(args.scenario).read_text());cert=json.loads(Path(args.certificate).read_text())
    result=run(sc,cert)
    Path(args.out).write_text(canonical(result))
    print('PASS',result['epochs'],result['nuisance_mode'],result['source_family_interval_containments'],'family enclosures')
