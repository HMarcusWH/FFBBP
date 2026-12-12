#!/usr/bin/env python3
"""Local source-lock, synthetic observation-only stage and explicit oracle scorer.

Research fixture inventory, NOT externally blinded/randomly administered science.
The inferred selection profile is frozen identically for all regimes; actual
regime and latent sensor gains never enter inference. This preserves failure
cases without optimizing the profile or threshold after inspecting outcomes.
"""
from __future__ import annotations
import sys,argparse,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.e7_s8_e_joint_observation import compare_s8e
from ffbbp.e7_mechanism_reference import FAMILIES
from scripts.e7_s8_e_synthetic_generator import PROFILES,ASSUMED_PROFILE,make_world

FILES=('FROZEN_PROTOCOL.json','PUBLIC_OBSERVATIONS.json','GENERATION_RECEIPT.json',
       'SEALED_INFERENCE.json','INFERENCE_SEAL.json','ORACLE_SCORING_ONLY.json','FROZEN_DESCRIPTIVE_SCORE.json')
SOURCES=('ffbbp/e7_s8_e_joint_observation.py','ffbbp/e7_s5_reference_integrity.py',
         'ffbbp/e7_mechanism_reference.py','ffbbp/e7_s8_d_selection_identifiability.py',
         'scripts/e7_s8_e_synthetic_generator.py','scripts/e7_s8_e_study.py')

def raw_json(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def dump(out,name,obj):
    raw=raw_json(obj);(out/name).write_bytes(raw);return sha(raw)
def load(out,name):return json.loads((out/name).read_bytes())
def snapshot(out):
    out.mkdir(parents=True,exist_ok=True)
    assert not any((out/p).exists() for p in FILES),'FROZEN_STUDY_EXISTS_REFUSE_MUTATION'
    protocol={'schema':'FFBBP_E7_S8_E_FROZEN_SYNTHETIC_PROTOCOL_V1','claim':'SOFT_ONLY',
       'sample_design':'EQUAL_FIXED_FAMILY_REGIME_QUOTA_NOT_IID_POPULATION',
       'epochs':4,'replicates_per_family_regime':2,'mechanism_families':list(FAMILIES),
       'regimes':list(PROFILES),'seed_base':281733,'fixed_conditional_inference_profile':ASSUMED_PROFILE,
       'single_selection_profile_for_every_regime_and_world':True,
       'no_real_source_authentication':True,'no_source_timestamp_external':True,
       'source_sha256':{f:sha((ROOT/f).read_bytes()) for f in SOURCES}}
    dump(out,FILES[0],protocol)

def generate(out):
    p=load(out,FILES[0]);sources={f:sha((ROOT/f).read_bytes()) for f in SOURCES}
    assert sources==p['source_sha256'],'FROZEN_SOURCE_MISMATCH'
    public=[];oracle=[]
    for gi,regime in enumerate(p['regimes']):
        for mi,mechanism in enumerate(p['mechanism_families']):
            for rep in range(p['replicates_per_family_regime']):
                number=(gi*7+mi)*2+rep
                rec,private=make_world(p['seed_base']+number*171,mi,regime,p['epochs'])
                case_id=f'W{number:03d}'
                public.append({'case_id':case_id,'records':rec})
                oracle.append({'case_id':case_id,**private})
    dump(out,FILES[1],{'schema':'FFBBP_E7_S8_E_PUBLIC_SYNTHETIC_V1','worlds':public})
    dump(out,'_ORACLE_PRIVATE_GENERATED.json',{'oracle':oracle,'not_visible_to_inference':True})
    dump(out,FILES[2],{'schema':'FFBBP_E7_S8_E_GENERATION_RECEIPT_V1',
          'public_digest':sha((out/FILES[1]).read_bytes()),
          'source_lock':sha((out/FILES[0]).read_bytes()),'cases':len(public),
          'oracle_data_cannot_establish_real_source_truth':True})

def infer(out):
    p=load(out,FILES[0]);a=load(out,FILES[1])
    assert p['source_sha256']=={f:sha((ROOT/f).read_bytes()) for f in SOURCES},'FROZEN_SOURCE_MISMATCH'
    results=[]
    for row in a['worlds']:
        # No oracle read; all cases use the SAME predeclared assumed profile.
        results.append({'case_id':row['case_id'],'result':compare_s8e(row['records'],[p['fixed_conditional_inference_profile']]*p['epochs'])})
    digest=dump(out,FILES[3],{'schema':'FFBBP_E7_S8_E_INFERENCE_SEALED_V1','predictions':results})
    dump(out,FILES[4],{'schema':'FFBBP_E7_S8_E_INFERENCE_HASH_SEAL_V1',
         'inference_sha256':digest,'oracle_never_read_during_inference':True})

def score(out):
    r=load(out,FILES[3]);seal=load(out,FILES[4]);truth=load(out,'_ORACLE_PRIVATE_GENERATED.json')
    assert seal['inference_sha256']==sha((out/FILES[3]).read_bytes()),'SEALED_INFERENCE_CHANGED'
    assert [x['case_id'] for x in r['predictions']]==[x['case_id'] for x in truth['oracle']]
    families=set(FAMILIES)
    metrics={name:{'cases':0,'mean_assumed_model_field_posterior':0.,'mean_log_evidence_of_true_family':0.,
                   'reference_witness_missing_observations':0} for name in PROFILES}
    obs=load(out,FILES[1])['worlds']
    for prediction,private,record in zip(r['predictions'],truth['oracle'],obs):
        assert private['mechanism'] in families
        d=prediction['result'];group=metrics[private['regime']]
        group['cases']+=1
        group['mean_assumed_model_field_posterior']+=d['physical_field_class_probability_conditional_on_assumed_law']
        group['mean_log_evidence_of_true_family']+=d['family_log_evidence'][private['mechanism']]
        group['reference_witness_missing_observations']+=sum(
          sum(v=='M' for sensor in (ep['calibration_checks'],ep['reference_audits']) for marks in sensor.values() for v in marks)
          for ep in record['records'])
    for group in metrics.values():
        group['mean_assumed_model_field_posterior']/=group['cases']
        group['mean_log_evidence_of_true_family']/=group['cases']
    dump(out,FILES[5],{'schema':'FFBBP_E7_S8_E_SYNTHETIC_ORACLE_SCORING_ONLY_V1',
      'hidden_truth':truth['oracle'],'truth_opened_only_after_inference_seal':True})
    dump(out,FILES[6],{'schema':'FFBBP_E7_S8_E_DESCRIPTIVE_ONLY_V1',
      'claim':'SOFT_ONLY','regimes':metrics,
      'worlds':sum(q['cases'] for q in metrics.values()),
      'frozen_inference_sha256':seal['inference_sha256'],
      'sampling_fixed_quotas_not_population_risk':True,
      'selection_and_rho_assumed_profile_not_estimated':True,
      'no_field_decisions_generated':True,
      'real_physical_measurement_validation':'NOT_RUN',
      'externally_administered_blind_study':'NOT_RUN',
      'S5_model_class_power_qualified':False,'E3G_qualified':False})

def run(out,stage):
    if stage=='replay':
        import tempfile
        with tempfile.TemporaryDirectory(prefix='ffbbp_s8e_replay_') as t:
            dest=Path(t)
            run(dest,'all')
            for n in FILES:
                if not (out/n).exists() or (dest/n).read_bytes()!=(out/n).read_bytes():
                    raise RuntimeError('FROZEN_REPLAY_MISMATCH:'+n)
            print('PASS',len(FILES),'FROZEN STAGE FILES BYTE IDENTICAL')
        return
    if stage=='all':
        if out.exists() and any(out.iterdir()):raise RuntimeError('FROZEN_STUDY_EXISTS_REFUSE_MUTATION')
        snapshot(out);generate(out);infer(out);score(out)
    elif stage=='freeze':snapshot(out)
    elif stage=='generate':generate(out)
    elif stage=='infer':infer(out)
    elif stage=='score':score(out)
    else:raise ValueError(stage)
    print('PASS',stage)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=['all','freeze','generate','infer','score','replay'],required=True);p.add_argument('--out',required=True);a=p.parse_args()
    run(Path(a.out),a.stage)
