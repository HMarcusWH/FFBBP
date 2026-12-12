#!/usr/bin/env python3
"""E7-S8A fixed-policy, locally frozen synthetic sensor-falsifier evaluation.

Stages: freeze -> generate -> infer -> score. Generation may read oracle true
sensor-gain path to SIMULATE a separate observed calibration instrument; only
calibration counts (no truth, family, gain or OOD labels) enter `infer`.

Claims: synthetic support-falsification under stated binomial assumptions,
NOT certified external calibrators, OOD field detection or risk improvement.
"""
from __future__ import annotations
import argparse,hashlib,json,math,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
SOURCES=('ffbbp/e7_mechanism_reference.py','ffbbp/e7_s2_probe.py',
    'ffbbp/e7_s4_drifting_calibration.py','ffbbp/e7_s5_reference_integrity.py',
    'ffbbp/e7_s6_selective_risk.py','ffbbp/e7_s8_independent_calibration.py',
    'scripts/e7_s5_independent_generator.py',
    'scripts/e7_s8_independent_calibrator.py','scripts/e7_s8_study.py')
FAMILIES=('independent','physical_field','interaction_only','sensor_nuisance',
          'field_plus_interaction','equiv_field','equiv_sensor')
REGIMES=('IN_SUPPORT','VERY_WEAK_BELOW_SUPPORT','BAD_REFERENCE_LABELS_OOD',
         'CORRELATED_WITNESS_OOD')
SEED_NAMESPACE='E7_S8_A_SOURCE_FROZEN_KNOWN_STIMULUS_V1'
EPOCHS=8
TRIALS=8000
N_PER_FAMILY_REGIME=4


def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(path,obj):
    if path.exists():raise RuntimeError('S8 cannot overwrite sealed file '+path.name)
    path.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n',encoding='utf8')
def files():return {x:filehash(ROOT/x) for x in SOURCES}
def read(path):return json.loads(path.read_text())

def design():
    return {'schema':'FFBBP_E7_S8_A_FIXED_BINOMIAL_CALIBRATION_STUDY_V1',
       'source_hashes':files(),
       'settings':{'epochs':EPOCHS,'calibration_trials_per_sensor_epoch':TRIALS,
        'cases_per_family_regime':N_PER_FAMILY_REGIME,'families':list(FAMILIES),
        'regimes':list(REGIMES),'fixed_S6_candidate':'BASE_80',
        'familywise_alpha':.05,'minimum_s5_probe_gain':.15,
        'minimum_s5_environment_gain':.12,
        'fixed_seed_namespace':SEED_NAMESPACE,
        'no_post_generation_tuning':True,'sampling':'FIXED_QUOTAS_NOT_IID',
        'calibration_mode':'SYNTHETIC_SEPARATE_KNOWN_STIMULUS',
        'external_authenticity':False,'real_sensor_truth':False,
        'reference_witness_correlation_not_certified':True,
        'no_sensitivity_or_OOD_risk_promotion':True}}


def lock(folder):
    doc=read(folder/'FROZEN_PROTOCOL.json')
    if doc!=design():raise RuntimeError('S8 source or protocol modified after freeze')
    return doc


def freeze(folder):
    folder.mkdir(parents=True,exist_ok=True)
    if any(folder.iterdir()):raise RuntimeError('S8 freeze must be empty')
    put(folder/'FROZEN_PROTOCOL.json',design())
    print('FROZEN',filehash(folder/'FROZEN_PROTOCOL.json'))


def generate(folder):
    from e7_s5_independent_generator import sample_world
    from e7_s8_independent_calibrator import make_calibration
    proto=lock(folder);seedkey=sha(proto)
    pairs=[(reg,f,i) for reg in REGIMES for f in FAMILIES for i in range(N_PER_FAMILY_REGIME)]
    random.Random(int(seedkey[:16],16)).shuffle(pairs)
    source=[];calibrations=[];truth=[]
    spec={'physical_memory':1.0,'field_strength':2.3,'interaction_strength':1.35,
          'nuisance_strength':1.8,'observable_strength':1.35,'latent_persistence':.84}
    from ffbbp.e7_mechanism_reference import sha as obs_sha
    for index,(reg,fam,i) in enumerate(pairs):
        tag=f'case_{index:04d}'
        worldseed=int(sha({'seedkey':seedkey,'case':index,'role':'world'})[:16],16)
        calseed=int(sha({'seedkey':seedkey,'case':index,'role':'separate_instrument'})[:16],16)
        obs,oracle=sample_world(dict(spec,mechanism=fam),worldseed,epochs=EPOCHS,regime=reg,
                                channel_dropout=.1,reference_dropout=.13,witness_dropout=.12)
        blocks=make_calibration(obs,oracle['latent_states_oracle_only'],calseed,trials=TRIALS)
        dig=obs_sha(obs)
        envelope={'schema':'FFBBP_E7_S8_A_KNOWN_STIMULUS_CALIBRATION_V1',
              'mode':'SIMULATED_SEPARATE_KNOWN_STIMULUS',
              'observations_sha256':dig,'calibration_source_id':f'separate_calibration_{tag}',
              'observation_sensor_ids':{'physical_probe':'measured_physical_probe',
                      'environment_probe':'measured_environment_probe'},
              'design':{'known_true_stimulus_independently_declared':True,
                      'fixed_trial_schedule':True,'iid_within_epoch_blocks_declared':True,
                      'constant_gain_within_epoch_block_declared':True,
                      'calibration_selection_known':True},'blocks':blocks}
        source.append({'case_id':tag,'source_digest':dig,'observations':obs})
        calibrations.append({'case_id':tag,'calibration_evidence':envelope})
        truth.append({'case_id':tag,'regime':reg,'positive':fam in ('physical_field','field_plus_interaction'),
                      'true_family':fam,'true_gain_path_oracle_only':oracle['latent_states_oracle_only'],
                      'source_digest':dig})
    put(folder/'PUBLIC_OBSERVATIONS.json',source)
    put(folder/'PUBLIC_CALIBRATION_COUNTS.json',calibrations)
    put(folder/'ORACLE_ONLY_FOR_SCORING.json',truth)
    put(folder/'ACQUISITION_RECEIPT.json',{'public_source_sha256':filehash(folder/'PUBLIC_OBSERVATIONS.json'),
        'public_calibration_sha256':filehash(folder/'PUBLIC_CALIBRATION_COUNTS.json'),
        'oracle_sha256':filehash(folder/'ORACLE_ONLY_FOR_SCORING.json'),
        'frozen_protocol_sha256':filehash(folder/'FROZEN_PROTOCOL.json'),
        'new_worlds':len(source),'no_true_gains_or_mechanism_in_inference_envelope':True})
    print('GENERATED',len(source),'synthetic worlds',filehash(folder/'PUBLIC_OBSERVATIONS.json'))


def infer(folder):
    from ffbbp.e7_s8_independent_calibration import compare_s8
    from ffbbp.e7_mechanism_reference import sha as obs_sha
    lock(folder)
    acquisition=read(folder/'ACQUISITION_RECEIPT.json')
    for filename,key in (('PUBLIC_OBSERVATIONS.json','public_source_sha256'),
                         ('PUBLIC_CALIBRATION_COUNTS.json','public_calibration_sha256')):
        if filehash(folder/filename)!=acquisition[key]:raise RuntimeError('S8 modified observation/calibration input')
    public=read(folder/'PUBLIC_OBSERVATIONS.json');calibrations=read(folder/'PUBLIC_CALIBRATION_COUNTS.json')
    cal={a['case_id']:a['calibration_evidence'] for a in calibrations}
    if len(cal)!=len(calibrations) or set(cal)!={x['case_id'] for x in public}:
        raise RuntimeError('S8 inference cardinality mismatch')
    output=[]
    for case in public:
        if set(case)!={'case_id','source_digest','observations'}:raise RuntimeError('S8 oracle in public input')
        if obs_sha(case['observations'])!=case['source_digest']:raise RuntimeError('S8 source digest changed')
        result=compare_s8(case['observations'],cal[case['case_id']],candidate_id='BASE_80')
        output.append({'case_id':case['case_id'],'source_digest':case['source_digest'],
                       'result':result})
    put(folder/'SEALED_INFERENCE.json',output)
    put(folder/'INFERENCE_SEAL.json',{'source_sha256':acquisition['public_source_sha256'],
            'calibration_sha256':acquisition['public_calibration_sha256'],
            'inference_sha256':filehash(folder/'SEALED_INFERENCE.json'),
            'oracle_loaded_during_inference':False,'case_count':len(output)})
    print('INFERRED',len(output),'cases; oracle not opened')


def score(folder):
    lock(folder)
    acq=read(folder/'ACQUISITION_RECEIPT.json');seal=read(folder/'INFERENCE_SEAL.json')
    if filehash(folder/'PUBLIC_OBSERVATIONS.json')!=acq['public_source_sha256'] or \
       filehash(folder/'PUBLIC_CALIBRATION_COUNTS.json')!=acq['public_calibration_sha256'] or \
       filehash(folder/'SEALED_INFERENCE.json')!=seal['inference_sha256'] or \
       seal['source_sha256']!=acq['public_source_sha256'] or \
       seal['calibration_sha256']!=acq['public_calibration_sha256']:
        raise RuntimeError('S8 scoring refuses stale/altered inference')
    if filehash(folder/'ORACLE_ONLY_FOR_SCORING.json')!=acq['oracle_sha256']:
        raise RuntimeError('S8 scoring refuses altered oracle')
    oracle=read(folder/'ORACLE_ONLY_FOR_SCORING.json')
    pred=read(folder/'SEALED_INFERENCE.json')
    evidence={x['case_id']:x for x in pred}
    if len(evidence)!=len(pred) or {x['case_id'] for x in oracle}!=set(evidence):
        raise RuntimeError('S8 scoring case identities mismatch')
    cells={reg:[] for reg in REGIMES}
    for o in oracle:
        p=evidence[o['case_id']]
        if o['source_digest']!=p['source_digest'] or o['source_digest']!=p['result']['observation_digest']:
            raise RuntimeError('S8 source/oracle digest mismatch')
        cells[o['regime']].append((o,p['result']))
    out={}
    for reg,items in cells.items():
        counts={}
        for oracle_case,p in items:
            a=counts.setdefault(oracle_case['true_family'],{'n':0,'positive':0,
                        'original_definite':0,'s8_definite':0,'original_errors':0,
                        's8_errors':0,'new_support_abstentions':0})
            a['n']+=1;a['positive']+=int(oracle_case['positive'])
            for prefix,decision in (('original',p['unmodified_s6_decision']),
                                   ('s8',p['s8_conditional_decision'])):
                if decision in ('DETECT_FIELD','NO_STRONG_FIELD_EVIDENCE'):
                    a[prefix+'_definite']+=1
                    a[prefix+'_errors']+=int((decision=='DETECT_FIELD')!=oracle_case['positive'])
            a['new_support_abstentions']+=int(p['calibration']['status']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION')
        out[reg]={'families':counts,'worlds':len(items),
           'field_pos':sum(1 for o,p in items if o['positive']),
           'original_definite':sum(a['original_definite'] for a in counts.values()),
           's8_definite':sum(a['s8_definite'] for a in counts.values()),
           'original_errors':sum(a['original_errors'] for a in counts.values()),
           's8_errors':sum(a['s8_errors'] for a in counts.values()),
           'calibration_support_abstentions':sum(a['new_support_abstentions'] for a in counts.values()),
           'calibration_still_conditional':True}
    summary={'schema':'FFBBP_E7_S8_A_INDEPENDENT_CALIBRATION_FALSIFICATION_STUDY_V1',
         'claim':'SOFT_ONLY','frozen_protocol_sha256':acq['frozen_protocol_sha256'],
         'separate_calibration_source_synthetic_not_external':True,
         'calibration_known_stimuli_based_on_simulator_true_gain_for_simulation_only':True,
         'inference_cannot_read_true_gain_or_mechanism':True,
         'fixed_quota_no_IID_mixture_risk_bound':True,
         'no_external_label_authentication':True,
         'no_evidence_of_general_witness_fault_detection':True,
         'no_established_real_sensor_or_E3G_qualification':True,
         'by_regime':out}
    put(folder/'SEALED_S8_STUDY_SCORES.json',summary)
    print('SCORED',len(oracle),'worlds; claim SOFT_ONLY',json.dumps({r:{k:v for k,v in t.items() if k!='families'} for r,t in out.items()},sort_keys=True))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=('freeze','generate','infer','score'))
    ap.add_argument('--dir',required=True);args=ap.parse_args();folder=Path(args.dir)
    {'freeze':freeze,'generate':generate,'infer':infer,'score':score}[args.stage](folder)
if __name__=='__main__':main()
