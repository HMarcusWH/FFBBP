#!/usr/bin/env python3
"""S8-H ORIGINAL binary64 S8E implementation finite profile diagnostics ONLY."""
from __future__ import annotations
import argparse,json,hashlib,sys
from pathlib import Path
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s8_e_joint_observation import compare_s8e

def profile(box,kind):
    out={}
    for k,v in box.items():
        a,b=map(F,v)
        out[k]=float(a if kind=='low' else b if kind=='high' else (a+b)/2)
    return out

def run(sc,cert):
    t=len(sc['records']);u=sc['uncertainty'];xs=[]
    for k in ('low','mid','high'):
        seq=[profile(u['parameter_box'],k) for _ in range(t)] if u['mode']=='SHARED' else [profile(b,k) for b in u['parameter_boxes']]
        result=compare_s8e(sc['records'],seq)
        field=result['physical_field_class_probability_conditional_on_assumed_law']
        bound=cert['field_class_posterior_enclosure'];eps=2e-13
        assert float(bound['low'])-eps<=field<=float(bound['high'])+eps
        xs.append({'vector':k,'field_probability':field,'within_mathematical_box_to_float_tolerance':True})
    return {'schema':'FFBBP_E7_S8_H_ORIGINAL_SOURCE_NONCERTIFYING_FLOAT_V1',
            'claim':'SOFT_ONLY','samples':xs,'sample_count':len(xs),'families_checked':7,
            'not_real_world_calibrated':True,'not_a_continuum_or_IEEE_754_rounding_proof':True}

def canonical(obj):return json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--scenario',required=True);a.add_argument('--certificate',required=True);a.add_argument('--out',required=True);p=a.parse_args()
    sc=json.loads(Path(p.scenario).read_text());ce=json.loads(Path(p.certificate).read_text())
    o=run(sc,ce);Path(p.out).write_text(canonical(o));print('PASS',o['sample_count'],'noncertifying original implementation points')
