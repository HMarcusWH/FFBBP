"""N28: new synthetic-independent physical probe, echo no-go, source restrictions."""
from __future__ import annotations
import copy, math
from fractions import Fraction
from pathlib import Path
import pytest
from ffbbp import n28_independent_probe as m
from ffbbp_research_reference import n28_probe_generator as g
from scripts import run_n28_study as study
from tools import verify_n28_independent as ref

ROOT=Path(__file__).resolve().parent.parent
@pytest.fixture(scope='module')
def p():return study.protocol(ROOT)
@pytest.fixture(scope='module')
def sample(p):return g.generate(p,'FIELD_PHYSICAL','TRAIN',0)

def test_rational_independent_probe_witness():
 a=ref.rational_proof();assert a['observable_event_difference']=='7/25';assert a['physical_world_response_agreement_difference']=='8/25'
 assert a['original_HCO_laws_exactly_equal_all_horizons'] and not a['real_device_calibration_proved']

def test_protocol_precommit_and_code(p):
 assert study.check(ROOT,p) and m.validate_protocol(p,ROOT)
 assert p['splits']['CONFIRM']=={'seed':280283,'role':'CONFIRM','worlds_per_model':32}
 assert p['allowed_claims']==['SYNTHETIC_PROBE_DISTINGUISHABILITY','SYNTHETIC_SENSOR_ECHO_NO_GAIN','REAL_CAUSAL_ABSTAIN']

def test_field_vs_sensor_are_physically_different_but_N27_observationally_equal():
 assert m.old.PARAM['FIELD_PHYSICAL']==m.old.PARAM['SENSOR_COMMON_EQUIV']
 assert m._physical_pair_likelihood('FIELD_PHYSICAL',1,1,1)!=m._physical_pair_likelihood('SENSOR_COMMON_EQUIV',1,1,1)
 assert m._physical_pair_likelihood('SENSOR_COMMON_EQUIV',1,1,1)==m._physical_pair_likelihood('SENSOR_COMMON_EQUIV',1,1,-1)

def test_full_hq_measure_normalizes_and_reduces_to_original_H():
 for name in m.MODELS:
  for z in (-1,1):
   prs={(a,b):m._physical_pair_likelihood(name,z,a,b) for a in (-1,1) for b in (-1,1)}
   assert abs(math.fsum(prs.values())-1)<1e-14
   for a in (-1,1):assert abs(sum(prs[(a,b)] for b in (-1,1))-(m.old.PARAM[name]['ha'] if a==z else 1-m.old.PARAM[name]['ha']))<1e-14

def test_generator_truth_quarantined_and_modes_separate(p,sample):
 ph,echo,truth=sample
 assert m.validate_obs(ph,p,m.PHYSICAL) and m.validate_obs(echo,p,m.ECHO)
 assert 'true_mechanism' not in m.compact(ph) and 'physical_response_R1' not in m.compact(ph)
 assert ph['case_id']==echo['case_id']==truth['case_id']
 assert ph['epochs'][0]['source_roots']==echo['epochs'][0]['source_roots']
 assert ph['epochs'][0]['probe_root']!=echo['epochs'][0]['probe_root']
 assert truth['source_role']=='EVALUATOR_ONLY_NEVER_TO_INFERENCE'

def test_generator_replay_deterministic(p,sample):
 assert sample==g.generate(p,'FIELD_PHYSICAL','TRAIN',0)

def test_derived_sensor_cannot_distinguish_field_from_sensor(p,sample):
 physical,echo,_=sample
 r=m.infer(echo,p)
 assert abs(r['pair_conditional_field_probability']-.5)<1e-14
 assert r['synthetic_pair_decision']=='ABSTAIN_DERIVED_EVIDENCE_NO_INFORMATION_GAIN'
 assert max(abs(r['no_probe_model_posterior'][n]-r['model_posterior'][n]) for n in m.MODELS)<1e-13
 assert r['external_causal_decision']=='ABSTAIN_NO_INDEPENDENT_REAL_CALIBRATION'

def test_physical_probe_yields_distinct_field_sensor_evidence(p,sample):
 r=m.infer(sample[0],p)
 assert r['model_log_evidence']['FIELD_PHYSICAL']!=r['model_log_evidence']['SENSOR_COMMON_EQUIV']
 assert r['claim']=='PRIVATE_SOFT_ONLY'

def test_independent_complete_history_replicates_inference(p,sample):
 for mode,ob in ((m.PHYSICAL,sample[0]),(m.ECHO,sample[1])):
  for name in m.MODELS:
   a=m.evidence(ob,name,mode);b=ref.direct_likelihood(ob['epochs'],m.old.PARAM[name],name,mode)
   assert abs(a-b)<1e-12

def test_both_original_reporting_masks_preserved(p,sample):
 for o in sample[:2]:
  assert o['epochs'][2]['b_status']=='UNAVAILABLE'
  assert o['epochs'][2]['h_b'] is None and o['epochs'][2]['source_roots']['H_B'] is None
  assert len(o['epochs'])==6

def test_wrong_unavailable_as_missing_refused(p,sample):
 x=copy.deepcopy(sample[0]);v=x['epochs'][2];v['b_status']='SCHEDULED_MISSING';v['source_roots']['H_B']=f'{x["case_id"]}:raw-H-B:2';x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='missingness'):m.validate_obs(x,p)

def test_unsupported_probe_classification_refused(p,sample):
 x=copy.deepcopy(sample[0]);x['calibration_profile']='REAL_WORLD_INDEPENDENT_CALIBRATION_PROVEN';x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='calibration'):m.validate_obs(x,p)

def test_echo_cannot_masquerade_as_physical_source(p,sample):
 x=copy.deepcopy(sample[1]);x['mode']=m.PHYSICAL;x['calibration_profile']='ASSUMED_INDEPENDENT_9_10_SYNTHETIC_PHYSICAL_R1';x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='root'):m.validate_obs(x,p)

def test_physical_root_cannot_masquerade_echo(p,sample):
 x=copy.deepcopy(sample[0]);x['mode']=m.ECHO;x['calibration_profile']='DERIVED_HA_ONLY_NEVER_INDEPENDENT_PHYSICAL_EVIDENCE';x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='root'):m.validate_obs(x,p)

def test_inference_input_cannot_contain_truth(p,sample):
 x=copy.deepcopy(sample[0]);x['true_mechanism']='FIELD_PHYSICAL'
 with pytest.raises(m.Refusal,match='truth'):m.infer(x,p)

def test_corrupted_sha_refused(p,sample):
 x=copy.deepcopy(sample[0]);x['epochs'][1]['o_value']+=1
 with pytest.raises(m.Refusal,match='hash'):m.validate_obs(x,p)

def test_duplicate_physical_source_refused(p,sample):
 x=copy.deepcopy(sample[0]);x['epochs'][1]['source_roots']['C']=x['epochs'][0]['source_roots']['C'];x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='ancestry'):m.validate_obs(x,p)

def test_prohibited_q_nonbinary_refused(p,sample):
 x=copy.deepcopy(sample[0]);x['epochs'][0]['probe']=.5;x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='probe value'):m.validate_obs(x,p)

def test_protocol_confirm_seed_changed_refused(p):
 x=copy.deepcopy(p);x['splits']['CONFIRM']['seed']=999;x['protocol_sha256']=m.digest({k:v for k,v in x.items() if k!='protocol_sha256'})
 with pytest.raises(m.Refusal,match='sample budget'):m.validate_protocol(x)

def test_protocol_private_claim_changed_refused(p):
 x=copy.deepcopy(p);x['allowed_claims']=['PHYSICAL_CAUSAL_PROVED'];x['protocol_sha256']=m.digest({k:v for k,v in x.items() if k!='protocol_sha256'})
 with pytest.raises(m.Refusal,match='claim'):m.validate_protocol(x)

def test_source_partition_isolation(p,sample):
 x=copy.deepcopy(sample[0]);x['partition']='CONFIRM';x['source_sha256']=m.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(m.Refusal,match='case/partition'):m.validate_obs(x,p)

def test_no_truth_packet_in_inference(p):
 ph,echo,t=study.generate(p,'TRAIN')
 x=copy.deepcopy(ph);x['evaluator_truth']=[t['cases'][0]]
 with pytest.raises(RuntimeError,match='forbidden'):study.infer_packet(p,x)

def test_probe_packets_and_source_separated_evaluation(p):
 ph,ec,tr=study.generate(p,'TRAIN');a=study.infer_packet(p,ph);b=study.infer_packet(p,ec)
 res=study.evaluate(p,ph,ec,tr,a,b)
 assert res['sampled_worlds']==25 and res['all_real_causal_decisions']=='ABSTAIN'
 assert all(x['echo_equivalence_retained'] for x in res['model_strata'].values())
 assert not res['N27_confirm_reused']

def test_reuse_of_N26_joint_claim_refused(p,sample):
 r=m.infer(sample[0],p)
 assert r['scope']=='NEW_SYNTHETIC_N28_PROBE_OBSERVATION_LAW_NOT_N26_100STATE_ORIGINAL_B017'
 assert r['external_causal_decision']=='ABSTAIN_NO_INDEPENDENT_REAL_CALIBRATION'
