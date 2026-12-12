"""Frozen-seed descriptive benchmark. Does not award operational qualification."""
from pathlib import Path
import sys,json,time,argparse,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from ffbbp import example_model,Budget
from ffbbp.gaussian_model import gaussian_example
from ffbbp.field import InferenceConfig
from ffbbp.comparison import model_bank,compare_models
from ffbbp.simulate import simulate
from ffbbp.metrics import score_oracle,binomial_interval
from ffbbp.common import digest,write_json
from ffbbp.assurance import admit

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();protocol=json.loads((ROOT/'examples/validation_protocol.json').read_text());protocol_id=digest(protocol)
 rows=[];begin=time.monotonic()
 for family in protocol['families']:
  base=gaussian_example() if family=='continuous_gaussian' else example_model(finite=False);bank=model_bank(base)
  for world in protocol['worlds']:
   generating=next(m for m in bank if m.id==world)
   for seed in protocol['world_seeds']:
    scans,truth=simulate(generating,protocol['steps'],seed,partition='CONFIRM');started=time.monotonic()
    cfg=InferenceConfig(particles=protocol['particles'],seed=protocol['inference_seed']);b=Budget(max_hypotheses=protocol['hypotheses'],history_lag=protocol['history_lag'])
    report=compare_models(bank,scans,{m.id:1/len(bank) for m in bank},cfg,b);candidate=report['results'][0]
    metrics=score_oracle(candidate,truth,base);decision=admit(candidate,scans,report)
    prob=next(x['posterior_bank_probability'] for x in report['ranking'] if x['model_id']=='shared_field')
    if not all(np.isfinite(x['log_evidence']) for x in report['ranking']):raise RuntimeError('nonfinite evidence')
    if abs(sum(x['posterior_bank_probability'] for x in report['ranking'])-1)>1e-10:raise RuntimeError('bank normalization')
    if decision['status']!='SOFT_ONLY':raise RuntimeError('unauthorized qualification')
    rows.append({'family':family,'world':world,'seed':seed,'marks':sum(len(s.marks) for s in scans),'input_digest':candidate['input_digest'],
      'ranking':report['ranking'],'shared_field_probability':prob,'metrics':metrics,'decision':decision['status'],'seconds':time.monotonic()-started,
      'max_local_discard':candidate['assurance']['max_local_discarded_mass']})
    print(f'{family} {world} {seed}: {rows[-1]["marks"]} marks; shared p={prob:.4f}; {rows[-1]["seconds"]:.2f}s',flush=True)
 negative=[r for r in rows if r['world']=='independent_agents'];false=sum(r['shared_field_probability']>=protocol['field_preference_reporting_threshold'] for r in negative)
 result={'protocol_digest':protocol_id,'protocol':protocol,'engineering_gate':'PASS','worlds':len(rows),'model_evaluations':len(rows)*7,'rows':rows,
   'negative_world_field_preferences':{'count':false,'trials':len(negative),'descriptive_clopper_pearson_95':binomial_interval(false,len(negative)),
     'not_population_qualification':True},'elapsed_seconds':time.monotonic()-begin,'external_validation':False,'global_statistical_guarantee':False}
 write_json(a.out,result)
if __name__=='__main__':main()
