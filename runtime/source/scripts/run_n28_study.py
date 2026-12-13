"""N28 precommitted source-separated synthetic calibration-probe experiment.

Never send evaluator-only physical truth into the estimator. New N28 sources
and seeds; original N26 and N27 frozen experiments are not retuned or altered.
"""
from __future__ import annotations
import argparse,hashlib,json,math
from collections import defaultdict
from pathlib import Path
from ffbbp import n28_independent_probe as model
from ffbbp_research_reference import n28_probe_generator as gen
from scripts.run_n27_study import cp95


def dump(path,obj):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():raise RuntimeError('cannot overwrite frozen evidence '+str(p))
 p.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False,ensure_ascii=False)+'\n',encoding='utf8')

def code_hashes(root):return {p:hashlib.sha256((Path(root)/p).read_bytes()).hexdigest() for p in model.CODE_PATHS}

def protocol(root):
 p={'schema':model.PROTOCOL,'date':'2026-10-27','law_definition':model.declared_law(),'law_sha256':model.law_digest(),
  'splits':{x:{'seed':s,'worlds_per_model':n,'role':x} for x,(s,n) in model.SPLITS.items()},
  'code_sha256':code_hashes(root),'parent_release_sha256':'37e8c94369e2e3b28cbd7a191eb0e23932300ff827be404ad89dfbe332e981a4',
  'allowed_claims':['SYNTHETIC_PROBE_DISTINGUISHABILITY','SYNTHETIC_SENSOR_ECHO_NO_GAIN','REAL_CAUSAL_ABSTAIN'],
  'precommit_status':'PRECOMMITTED_BEFORE_CONFIRM_NO_REFIT'}
 p['protocol_sha256']=model.digest(p)
 model.validate_protocol(p,root)
 return p

def check(root,p):
 model.validate_protocol(p,root)
 if tuple(gen.MECHANISMS)!=model.MODELS:raise RuntimeError('generator model bank mismatch')
 for m in model.MODELS:
  pp=model.old.PARAM[m];x=gen.WORLD[m]
  if tuple(x)!=(pp['stay'],pp['count_beta'],pp['operator_beta'],pp['miss_minus'],pp['miss_plus']):raise RuntimeError('generator law mismatch')
 if abs(.90*.85+.10*.15-.78)>1e-15:raise RuntimeError('H_A emission not equal')
 return True

def generate(p,part):
 if part not in model.SPLITS:raise RuntimeError('unregistered partition')
 cases={m:[] for m in model.MODES};truth=[]
 for mech in model.MODELS:
  for i in range(p['splits'][part]['worlds_per_model']):
   physical,echo,t=gen.generate(p,mech,part,i)
   model.validate_obs(physical,p,model.PHYSICAL);model.validate_obs(echo,p,model.ECHO)
   cases[model.PHYSICAL].append(physical);cases[model.ECHO].append(echo);truth.append(t)
 def obs_packet(mode):return {'schema':'FFBBP_N28_BLINDED_SOURCE_PACKET_V1','mode':mode,
    'source_role':'INFERENCE_ONLY_NO_EVALUATOR_TRUTH','partition':part,
    'protocol_sha256':p['protocol_sha256'],'cases':cases[mode]}
 t={'schema':'FFBBP_N28_EVALUATOR_QUARANTINED_TRUTH_PACKET_V1','source_role':'EVALUATOR_ONLY_NEVER_TO_INFERENCE',
    'partition':part,'protocol_sha256':p['protocol_sha256'],'cases':truth}
 return obs_packet(model.PHYSICAL),obs_packet(model.ECHO),t

def infer_packet(p,obj):
 if type(obj) is not dict or set(obj)!={'schema','mode','source_role','partition','protocol_sha256','cases'}:raise RuntimeError('forbidden input packet/oracle inclusion')
 if obj['schema']!='FFBBP_N28_BLINDED_SOURCE_PACKET_V1' or obj['source_role']!='INFERENCE_ONLY_NO_EVALUATOR_TRUTH' or obj['mode'] not in model.MODES or obj['protocol_sha256']!=p['protocol_sha256']:raise RuntimeError('invalid inference source role')
 results=[model.infer(o,p) for o in obj['cases']]
 return {'schema':'FFBBP_N28_BLINDED_PROBE_INFERENCE_PACKET_V1','partition':obj['partition'],'mode':obj['mode'],
         'source_role':'BLINDED_MODEL_POSTERIOR_ONLY','protocol_sha256':p['protocol_sha256'],'cases':results}

def evaluate(p,phy,echo,truth,rphy,recho):
 if truth['source_role']!='EVALUATOR_ONLY_NEVER_TO_INFERENCE':raise RuntimeError('wrong truth role')
 if rphy['mode']!=model.PHYSICAL or recho['mode']!=model.ECHO:raise RuntimeError('confounded measurement arms')
 if any(x['protocol_sha256']!=p['protocol_sha256'] for x in (phy,echo,truth,rphy,recho)):raise RuntimeError('wrong proof protocol')
 tr={x['case_id']:x for x in truth['cases']};pmap={x['case_id']:x for x in rphy['cases']};emap={x['case_id']:x for x in recho['cases']}
 out=[];strata=defaultdict(list)
 for x,y in zip(phy['cases'],echo['cases']):
  if x['case_id']!=y['case_id']:raise RuntimeError('physical and echo worlds not paired')
  t=tr[x['case_id']];rx=pmap[x['case_id']];ry=emap[y['case_id']]
  if t['truth_sha256']!=gen.sha({k:v for k,v in t.items() if k!='truth_sha256'}) or t['physical_probe_observation_sha256']!=x['source_sha256'] or t['echo_observation_sha256']!=y['source_sha256']:raise RuntimeError('truth/source hash alignment wrong')
  if max(abs(rx['no_probe_model_posterior'][m]-ry['no_probe_model_posterior'][m]) for m in model.MODELS)>1e-12:raise RuntimeError('nonmatching original H/C/O observations')
  if abs(ry['pair_conditional_field_probability']-.5)>1e-12:raise RuntimeError('derived sensor pretends to break equivalence')
  true=t['true_mechanism'];decision=rx['synthetic_pair_decision'];is_field=true=='FIELD_PHYSICAL';is_sensor=true=='SENSOR_COMMON_EQUIV'
  pfield=rx['pair_conditional_field_probability'];row={'case_id':x['case_id'],'truth_mechanism':true,
    'physical_probe_source_sha256':x['source_sha256'],'derived_echo_source_sha256':y['source_sha256'],
    'synthetic_field_conditional_probability':pfield,'synthetic_pair_decision':decision,
    'derived_echo_pair_conditional_field_probability':ry['pair_conditional_field_probability'],
    'derived_echo_max_model_posterior_gain':max(abs(ry['model_posterior'][m]-ry['no_probe_model_posterior'][m]) for m in model.MODELS),
    'external_causal_decision':'ABSTAIN_NO_INDEPENDENT_REAL_CALIBRATION',
    'correct_within_field_sensor_pair':(decision=='SYNTHETIC_FIELD_PREFERRED_WITHIN_PAIR' if is_field else (decision=='SYNTHETIC_SENSOR_PREFERRED_WITHIN_PAIR' if is_sensor else None))}
  strata[true].append(row);out.append(row)
 summaries={}
 for m,rows in strata.items():
  n=len(rows);fields=sum(r['synthetic_pair_decision']=='SYNTHETIC_FIELD_PREFERRED_WITHIN_PAIR' for r in rows)
  sensors=sum(r['synthetic_pair_decision']=='SYNTHETIC_SENSOR_PREFERRED_WITHIN_PAIR' for r in rows)
  amb=n-fields-sensors
  summaries[m]={'worlds':n,'synthetic_field_support_count':fields,'synthetic_sensor_support_count':sensors,
    'ambiguous_pair_count':amb,'field_support_rate_CP95_generator_conditional':cp95(fields,n),
    'mean_conditional_field_probability':math.fsum(r['synthetic_field_conditional_probability'] for r in rows)/n,
    'echo_equivalence_retained':all(abs(r['derived_echo_pair_conditional_field_probability']-.5)<1e-12 for r in rows),
    'real_causal_abstentions':n}
 if len(out)!=sum(p['splits'][phy['partition']]['worlds_per_model'] for _ in model.MODELS):raise RuntimeError('truncated sample')
 return {'schema':'FFBBP_N28_PREREGISTERED_SYNTHETIC_PROBE_EVALUATION_V1',
         'partition':phy['partition'],'protocol_sha256':p['protocol_sha256'],
         'claim':'PRIVATE_SOFT_ONLY','sampled_worlds':len(out),'source_separated_new_worlds':True,
         'calibration_assumed_not_real':True,'no_threshold_refit':True,
         'N27_confirm_reused':False,'no_physical_truth_to_estimator':True,
         'original_N26_was_not_retuned':True,'all_real_causal_decisions':'ABSTAIN',
         'model_strata':summaries,'cases':out}

def cli():
 a=argparse.ArgumentParser();a.add_argument('phase',choices=['freeze','generate','infer','evaluate','run_all'])
 a.add_argument('--root',required=True);a.add_argument('--protocol',required=True)
 a.add_argument('--partition',choices=list(model.SPLITS));a.add_argument('--mode',choices=list(model.MODES))
 a.add_argument('--observations');a.add_argument('--truth');a.add_argument('--inference');a.add_argument('--output');a.add_argument('--result-dir');args=a.parse_args()
 root=Path(args.root)
 if args.phase=='freeze':
  p=protocol(root);dump(args.protocol,p);print('N28_FROZEN_BEFORE_CONFIRM',p['protocol_sha256']);return
 p=json.loads(Path(args.protocol).read_text());check(root,p)
 if args.phase=='generate':
  x,y,t=generate(p,args.partition);folder=Path(args.result_dir)
  for k,v in [(f'{args.partition}_PHYSICAL_OBS.json',x),(f'{args.partition}_ECHO_OBS.json',y),(f'{args.partition}_EVALUATOR_ONLY_TRUTH.json',t)]:dump(folder/k,v)
  print('GENERATED_SOURCE_SEPARATED',len(x['cases']));return
 if args.phase=='infer':
  obs=json.loads(Path(args.observations).read_text());dump(args.output,infer_packet(p,obs));return
 if args.phase=='evaluate':
  fol=Path(args.result_dir);part=args.partition
  j=lambda n:json.loads((fol/f'{part}_{n}.json').read_text())
  rep=evaluate(p,j('PHYSICAL_OBS'),j('ECHO_OBS'),j('EVALUATOR_ONLY_TRUTH'),j('PHYSICAL_INFERENCE'),j('ECHO_INFERENCE'))
  dump(fol/f'{part}_EVALUATION.json',rep);return
 if args.phase=='run_all':
  folder=Path(args.result_dir)
  for part in model.SPLITS:
   x,y,t=generate(p,part);px=infer_packet(p,x);py=infer_packet(p,y);ev=evaluate(p,x,y,t,px,py)
   for key,xx in [('PHYSICAL_OBS',x),('ECHO_OBS',y),('EVALUATOR_ONLY_TRUTH',t),('PHYSICAL_INFERENCE',px),('ECHO_INFERENCE',py),('EVALUATION',ev)]:dump(folder/f'{part}_{key}.json',xx)
   print('N28',part,len(x['cases']),'PRIVATE_SOFT_ONLY')
if __name__=='__main__':cli()
