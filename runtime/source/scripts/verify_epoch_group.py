"""Fresh, reproducible P0-P3 bounded finite H/G differential campaign.

Distinct from legacy 200-case test: independent generation and two independent
categorical-count likelihood constructions. It checks *in-model* numerical
parity, not scientific accuracy or external-field discrimination.
"""
from __future__ import annotations
from pathlib import Path
import argparse
import json
import math
import sys

from ffbbp.common import digest
from ffbbp.multisensor_group import demo_model, ExactGroupFieldFilter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from independent_synth import generate


def run(out:Path):
    out.parent.mkdir(parents=True,exist_ok=True)
    results=[];greatest=0.;count=0
    for n,seeds,T in ((1,35,3),(2,45,3),(3,40,3)):
        m=demo_model(entity_count=n)
        for seed in range(seeds):
            actual_seed=910000+seed+100*n
            episodes,oracle=generate(m,actual_seed,horizon=T,
                outage_epochs=({(1,'camera_b')} if seed%4==0 else set()))
            a=ExactGroupFieldFilter(m).run(episodes,algorithm='A')
            b=ExactGroupFieldFilter(m).run(episodes,algorithm='B')
            difference=abs(a['log_evidence']-b['log_evidence'])
            if difference>1e-11:raise AssertionError(f'A/B evidence mismatch: n={n}, seed={seed}: {difference}')
            greatest=max(greatest,difference)
            if not math.isclose(sum(a['group_probabilities'].values()),1.,abs_tol=2e-12):raise AssertionError('group posterior not normalized')
            if not math.isclose(sum(a['field_posterior'].values()),1.,abs_tol=2e-12):raise AssertionError('field posterior not normalized')
            if a['sensor_opportunities']!=T*2 or not all(0<=v<=1 for v in a['entity_existence'].values()):raise AssertionError('opportunity/existence invariant')
            if not all(math.isclose(v['p_cogroup_given_both_exist']*v['p_both_exist'],v['p_exist_and_cogroup'],abs_tol=2e-12)
                       for v in a['pairwise_group'] if v['p_cogroup_given_both_exist'] is not None):raise AssertionError('co-group conditional')
            if a['assurance']['operational_authorization']:raise AssertionError('unauthorized hard claim')
            results.append({'entities':n,'seed':actual_seed,'epochs':T,'sources':2,
                'observed_marks':sum(len(o.marks) for e in episodes for o in e.opportunities),
                'inactive_opportunities':sum(o.status=='INACTIVE' for e in episodes for o in e.opportunities),
                'input_digest':a['input_digest'],'model_digest':m.model_digest,
                'evidence_difference':difference,'status':'PARITY_PASS'})
            count+=1
    receipt={'status':'PASS','cases':count,'epochs_per_case':3,'independent_in_model_sample_generator':True,
             'A':'explicit per-object missed/detected outcome enumeration',
             'B':'generating-polynomial convolution and independent clutter coefficients',
             'max_log_evidence_disagreement':greatest,
             'scientific_field_detection_qualification':False,'complete_multi_sensor_PMBM':False,
             'complete_dynamic_group_research':False,'results':results}
    out.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='results'},indent=2))
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();run(Path(a.out))
