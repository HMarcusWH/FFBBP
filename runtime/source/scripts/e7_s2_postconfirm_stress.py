"""EXPLORATORY POST-CONFIRM source-model misspecification tests, not a new CONFIRM.

This study was added AFTER S2 CONFIRM was viewed. It cannot repair or upgrade
its predeclared results. It evaluates sensitivity to assumed sensor reliability.
"""
from __future__ import annotations
import argparse, hashlib,json,math,sys,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from ffbbp.e7_mechanism_reference import default_bank
from ffbbp.e7_s2_probe import compare_s2
from e7_s2_independent_generator import sample_world

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--per-family',type=int,default=32)
    a=p.parse_args()
    if not 1<=a.per_family<=1000:raise ValueError('invalid per-family budget')
    scenarios={
        'MIS_CALIBRATED_PROBE_RELIABILITY':{'probe_gain':1.25,'environment_gain':.75,'channel_dropout':.10,'probe_dropout':.06,'environment_dropout':.08},
        'HIGH_SENSOR_MISSINGNESS':{'probe_gain':2.65,'environment_gain':1.8,'channel_dropout':.38,'probe_dropout':.38,'environment_dropout':.38},
    }
    outcomes={}
    for name,param in scenarios.items():
        pos=[];neg=[];brier=[]
        for model in default_bank():
            for i in range(a.per_family):
                seed=int.from_bytes(hashlib.sha256(f'E7-S2-AFTER-CONFIRM-EXPLORATORY:{name}:{model.mechanism}:{i}'.encode()).digest()[:8],'big')
                obs,_=sample_world(model.to_dict(),seed,epochs=20,**param)
                pred=compare_s2(obs,holdout_start=12)
                pfield=pred['physical_field_class_probability']
                actual=model.mechanism in ('physical_field','field_plus_interaction')
                brier.append((pfield-int(actual))**2)
                (pos if actual else neg).append(pfield)
        outcomes[name]={'positive_n':len(pos),'nonfield_n':len(neg),
          'sensitivity_at_frozen_085':sum(x>=.85 for x in pos)/len(pos),
          'false_positive_rate_at_frozen_085':sum(x>=.85 for x in neg)/len(neg),
          'mean_brier':math.fsum(brier)/len(brier),
          'simulator_values':param,
          'inference_calibration_assumed':{'physical_probe_gain':2.65,'environment_gain':1.8}}
    result={'schema':'E7_S2_EXPLORATORY_POST_CONFIRM_STRESS_V1',
        'precommitted':False,'studied_after_confirmation_was_viewed':True,
        'new_confirmation_or_independent_external_validation':False,
        'claims':'SOFT_ONLY','worlds_per_scenario':a.per_family*7,'results':outcomes}
    out=pathlib.Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':main()
