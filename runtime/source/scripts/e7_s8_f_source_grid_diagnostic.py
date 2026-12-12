#!/usr/bin/env python3
"""READ-ONLY finite grid against the unchanged S5/S8-E source; NOT a global bound.

This is separate from the exact rational miniature certificate. Fixed param
points sampled here do not cover the continuum and do not certify inference,
real sensor parameter ranges, or physical field decisions.
"""
from pathlib import Path
from itertools import product
import argparse,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s8_e_joint_observation import compare_s8e
from ffbbp.e7_s8_f_parameter_envelope import parse_box,PARAM_KEYS

def run(scenario):
    box=parse_box(scenario['parameter_box'])
    profiles=[]
    for choice in product((0,1),repeat=5):
        profiles.append({key:float((box[key].lo,box[key].hi)[choice[i]]) for i,key in enumerate(PARAM_KEYS)})
    profiles.append({key:float((box[key].lo+box[key].hi)/2) for key in PARAM_KEYS})
    observations=[{
        'epoch':epoch,'channels':[None,None],
        'physical_probes':[None,None],'environment_probe':None,
        'calibration_checks':{'physical_probe':[0,1],'environment_probe':['M',1]},
        'reference_audits':{'physical_probe':[0,'M'],'environment_probe':[0,1]}}
        for epoch in range(2)]
    values=[];alias_deviations=[]
    for point in profiles:
        result=compare_s8e(observations,[point,point])
        values.append(result['physical_field_class_probability_conditional_on_assumed_law'])
        alias_deviations.append(abs(result['family_posterior_conditional_on_model']['equiv_field']-
                        result['family_posterior_conditional_on_model']['equiv_sensor']))
        assert result['decision'].startswith('ABSTAIN_')
    return {'schema':'FFBBP_E7_S8_F_ORIGINAL_SOURCE_READ_ONLY_NON_CERTIFYING_GRID_V1',
            'claim':'SOFT_ONLY','samples':len(profiles),'epochs':len(observations),
            'sampled_field_class_probability_min':min(values),
            'sampled_field_class_probability_max':max(values),
            'max_alias_posterior_discrepancy':max(alias_deviations),
            'NO_GLOBAL_BOUND_FROM_FINITE_GRID':True,
            'not_tied_to_rational_toy_interval':True,
            'source_or_witness_calibration_verified':False,
            'decision':'ABSTAIN_UNQUALIFIED_SOURCE_GRID_AND_PARAMETER_PROVENANCE'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();scenario=json.loads(Path(a.scenario).read_text())
    result=run(scenario);path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print('PASS',result['samples'],'read-only finite source profiles; NO GLOBAL BOUND')
if __name__=='__main__':main()
