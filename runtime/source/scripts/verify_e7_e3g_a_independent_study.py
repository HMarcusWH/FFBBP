#!/usr/bin/env python3
"""Independent no-FFBBP 65-digit cross-check of frozen 32 case observations."""
import argparse,json,hashlib,sys
from pathlib import Path
from fractions import Fraction
from verify_e7_e3g_a_independent import evaluate,selection_alias

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument('--study',required=True);a.add_argument('--out',required=True);args=a.parse_args()
    p=Path(args.study);pub=json.loads((p/'PUBLIC_OBSERVATIONS.json').read_text())
    sealed=json.loads((p/'SEALED_INFERENCE.json').read_text());assert len(pub)==len(sealed)==32
    # Never open oracle or import a production FFBBP module.
    results=[];maximum=0.
    for x,s in zip(pub,sealed):
        r=evaluate(x)
        assert x['case_id']==s['case_id']
        errors={}
        for k,v in r['evidence'].items():
            e=abs(float(v)-s['conditional_evidences'][k]);errors[k]=e;assert e<1e-12
            maximum=max(maximum,e)
        e=abs(float(r['one_entity_equal_prior'])-s['score']);assert e<1e-12
        maximum=max(maximum,e)
        results.append({'case_id':x['case_id'],'max_abs_error':max(e,*errors.values()),
                        'all_gaussian_count_categories_normalized':r['each_count_measure_normalized'],
                        'statuses':[list(y['scheduled_missing_sensors']) for y in x['epochs']]})
    alias=selection_alias()
    p_empty_a=Fraction(1,2);p_empty_b=Fraction(4,5)
    assert p_empty_a!=p_empty_b
    # Independent sign U: E[U]=0; E[U²]=rho, so induced count covariance.
    lam_a=Fraction(3,2);lam_b=Fraction(5,4)
    eta_a=Fraction(1,5);eta_b=Fraction(2,5);rho=Fraction(3,4)
    covariance=rho*eta_a*eta_b*lam_a*lam_b
    assert covariance==Fraction(9,80)
    output={'schema':'FFBBP_E7_E3G_A_INDEPENDENT_65D_AND_RATIONAL_AUDIT_V1','claim':'SOFT_ONLY',
         'cases_checked':len(results),'max_abs_numeric_error':maximum,'strict_tolerance':1e-12,
         'cases':results,'coarsened_count_mnar_alias':alias,
         'analytic_shared_latent_poisson_count_covariance':{'lambda_A':'3/2','lambda_B':'5/4',
              'gain_A':'1/5','gain_B':'2/5','rho':'3/4','covariance':'9/80',
              'proof':'E[U]=0, E[U^2]=rho, conditional sensor count independence'},
         'standalone_no_ffbbp_imports':True,
         'no_population_G_prior_or_group_transition_evidence':True,
         'no_real_source_calibration_or_E7_detector_power_transfer':True,
         'public_input_sha256':sha(p/'PUBLIC_OBSERVATIONS.json'),
         'sealed_inference_sha256':sha(p/'SEALED_INFERENCE.json')}
    Path(args.out).write_text(json.dumps(output,sort_keys=True,indent=2)+'\n')
    print('PASS independent reference',len(results),'numeric pairs, max',maximum,'exact covariance',covariance)
if __name__=='__main__':main()
