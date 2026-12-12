#!/usr/bin/env python3
"""Non-certifying frozen original-source binary64 diagnostic for the S8G math boxes."""
import argparse,json,math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fractions import Fraction
from ffbbp.e7_mechanism_reference import FAMILIES
from ffbbp.e7_s8_e_joint_observation import likelihoods_extended

def calc(scenario,certificate):
    bounds=certificate['family_evidence_intervals'];box=scenario['parameter_box']
    results=[]
    for pos in ('lower','mid','upper'):
        params={k:float([Fraction(v[0]),sum([Fraction(i) for i in v],Fraction(0))/2,Fraction(v[1])][['lower','mid','upper'].index(pos)]) for k,v in box.items()}
        loglik=likelihoods_extended(scenario['records'],[params]*len(scenario['records']))
        for k,log in zip(FAMILIES,loglik):
            probability=math.exp(log)
            lo=float(Fraction(bounds[k]['low_fraction']));hi=float(Fraction(bounds[k]['high_fraction']))
            if probability<lo-2e-13 or probability>hi+2e-13:
                raise AssertionError((k,pos,probability,lo,hi))
        pfields=(math.exp(loglik[1]-max(loglik))+math.exp(loglik[4]-max(loglik)))/sum(math.exp(v-max(loglik)) for v in loglik)
        lo=float(Fraction(certificate['field_class_posterior_enclosure']['low_fraction']))
        hi=float(Fraction(certificate['field_class_posterior_enclosure']['high_fraction']))
        assert lo-2e-13<=pfields<=hi+2e-13
        results.append({'parameter_point':pos,'source_float_field_conditional':pfields,'seven_families_within_certified_math_enclosures_to_float_tolerance':True})
    return {'schema':'FFBBP_E7_S8_G_READONLY_FLOAT_DIAGNOSTIC_V1','claim':'SOFT_ONLY',
        'float_consistency_tolerance':2e-13,'not_IEEE754_rounding_proof':True,
        'independent_physical_source_truth':False,'cases':results}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();out=calc(json.loads(Path(a.scenario).read_text()),json.loads(Path(a.certificate).read_text()))
    Path(a.out).write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('PASS 3 source float profiles, 7 families, diagnostic only')
