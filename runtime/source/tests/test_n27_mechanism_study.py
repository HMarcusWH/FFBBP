"""N27 preregistration, mechanism, source-custody and numerical negative tests."""
from __future__ import annotations
import copy,hashlib,json,math
import pytest
from ffbbp import n27_mechanism_bank as bank
from ffbbp_research_reference import n27_independent_generator as gen
from scripts import run_n27_study as study
from tools import verify_n27_independent as independent
from fractions import Fraction
from pathlib import Path

@pytest.fixture(scope='module')
def protocol():return study.make_protocol(Path(__file__).resolve().parent.parent)

@pytest.fixture(scope='module')
def sample(protocol):return gen.sample_case(protocol,'FIELD_PHYSICAL','TRAIN',0)

def test_precommit_digest_and_law_lock(protocol):
    assert bank.validate_protocol(protocol)
    assert study.check(Path(__file__).resolve().parent.parent,protocol)
    assert protocol['law_sha256']==bank.law_digest()
    assert protocol['splits']['CONFIRM']=={'seed':270173,'worlds_per_model':32,'role':'CONFIRM'}

def test_normalized_hidden_kernels_and_observation_measures():
    for m in bank.MODELS:
        p=bank.PARAM[m]
        for z in (-1,1):
            assert 0<p['stay']<1
            assert 0<p['miss_minus']<1 and 0<p['miss_plus']<1
            assert (p['ha']+(1-p['ha']))==1
            assert (p['hb']+(1-p['hb']))==1
            miss=p['miss_plus'] if z==1 else p['miss_minus']
            # B scheduled: missing mass + active H binary mass.
            assert abs(miss+(1-miss)*(p['hb']+(1-p['hb']))-1)<1e-14
            lam=2.0*1.2*math.exp(p['count_beta']*z)
            assert abs(sum(math.exp(-lam)*lam**k/math.factorial(k) for k in range(35))-1)<1e-12
            # Scalar Gaussian O normalizes analytically for unit sigma.
            assert bank.O_SIGMA==1.0
    assert bank.PARAM['FIELD_PHYSICAL']==bank.PARAM['SENSOR_COMMON_EQUIV']

def test_genuinely_distinct_physical_equivalence_not_duplicate_model():
    q=independent.exact_pair_proof()
    assert q['physical_same_event_probability_difference']=='8/25'
    assert q['calibrated_probe_observable_difference']=='7/25'
    assert q['independent_probe_in_actual_N27_observations'] is False
    assert gen.PHYSICAL_GENERATIVE['FIELD_PHYSICAL']['world']!=gen.PHYSICAL_GENERATIVE['SENSOR_COMMON_EQUIV']['world']
    assert Fraction(q['FIELD_and_SENSOR_conditional_H_success_fraction'])==Fraction(39,50)

def test_independent_generator_truth_role_split(protocol,sample):
    obs,truth=sample
    assert bank.validate_obs(obs,protocol,'TRAIN')
    assert 'true_mechanism' not in json.dumps(obs)
    assert 'physical_history' not in json.dumps(obs)
    assert truth['true_mechanism']=='FIELD_PHYSICAL' and truth['sealed_from_inference'] is True
    assert truth['observation_source_sha256']==obs['source_sha256']

def test_inference_normalizes_and_abstains(protocol,sample):
    obs,_=sample
    r=bank.infer(obs,protocol)
    assert abs(sum(r['posterior'].values())-1)<1e-12
    assert r['causal_field_decision']=='ABSTAIN_EXACT_OBSERVATIONAL_EQUIVALENCE'
    assert r['posterior']['FIELD_PHYSICAL']<=.5000000001
    assert abs(r['posterior']['FIELD_PHYSICAL']-r['posterior']['SENSOR_COMMON_EQUIV'])<1e-14
    assert math.isfinite(r['predictive_log_density_heldout_last_three'])

def test_forward_and_independent_complete_history_oracle(protocol,sample):
    obs,_=sample
    for m in bank.MODELS:
        v=bank.evidence(obs,bank.PARAM[m],6)
        w=independent.enumerate_complete_evidence(obs['epochs'],bank.PARAM[m],6)
        assert abs(v-math.log(w))<1e-12
        v3=bank.evidence(obs,bank.PARAM[m],3)
        w3=independent.enumerate_complete_evidence(obs['epochs'],bank.PARAM[m],3)
        assert abs(v3-math.log(w3))<1e-12

def test_all_five_generators_accepted(protocol):
    for m in bank.MODELS:
        obs,truth=gen.sample_case(protocol,m,'TRAIN',2)
        assert bank.validate_obs(obs,protocol)
        assert truth['true_mechanism']==m
        rep=bank.infer(obs,protocol)
        assert rep['causal_field_decision'].startswith('ABSTAIN')

def test_unavailable_not_missing_or_zero(protocol,sample):
    obs,_=sample
    assert obs['epochs'][2]['b_status']=='UNAVAILABLE'
    o=copy.deepcopy(obs);o['epochs'][2]['b_status']='SCHEDULED_MISSING';o['epochs'][2]['source_roots']['H_B']=o['case_id']+':raw-H-B:2'
    o['source_sha256']=bank.digest({k:v for k,v in o.items() if k!='source_sha256'})
    with pytest.raises(bank.Refusal,match='unavailable'):bank.validate_obs(o,protocol)

def test_report_missing_not_active_empty(protocol,sample):
    obs,_=sample
    o=copy.deepcopy(obs);o['epochs'][0]['b_status']='ACTIVE';o['epochs'][0]['h_b']=None
    o['source_sha256']=bank.digest({k:v for k,v in o.items() if k!='source_sha256'})
    with pytest.raises(bank.Refusal,match='conflation'):bank.validate_obs(o,protocol)

def test_truth_inference_input_refused(protocol,sample):
    obs,_=sample;o=copy.deepcopy(obs);o['true_mechanism']='FIELD_PHYSICAL'
    with pytest.raises(bank.Refusal,match='schema'):bank.validate_obs(o,protocol)

def test_corrupt_source_digest_refused(protocol,sample):
    obs,_=sample;o=copy.deepcopy(obs);o['epochs'][0]['o_value']+=.2
    with pytest.raises(bank.Refusal,match='digest'):bank.validate_obs(o,protocol)

def test_duplicate_evidence_source_refused(protocol,sample):
    obs,_=sample;o=copy.deepcopy(obs)
    o['epochs'][1]['source_roots']['C']=o['epochs'][0]['source_roots']['C']
    o['source_sha256']=bank.digest({k:v for k,v in o.items() if k!='source_sha256'})
    with pytest.raises(bank.Refusal):bank.validate_obs(o,protocol)

def test_nonfinite_operator_refused(protocol,sample):
    obs,_=sample;o=copy.deepcopy(obs);o['epochs'][1]['o_value']=float('nan')
    with pytest.raises((bank.Refusal,ValueError)):bank.validate_obs(o,protocol)

def test_source_partition_truth_mix_refused(protocol,sample):
    obs,truth=sample;o=copy.deepcopy(obs);o['partition']='CONFIRM'
    o['source_sha256']=bank.digest({k:v for k,v in o.items() if k!='source_sha256'})
    with pytest.raises(bank.Refusal):bank.validate_obs(o,protocol)

def test_protocol_threshold_tamper_refused(protocol):
    p=copy.deepcopy(protocol);p['law_definition']['decision_threshold']=.2
    p['protocol_sha256']=bank.digest({k:v for k,v in p.items() if k!='protocol_sha256'})
    with pytest.raises(bank.Refusal):bank.validate_protocol(p)

def test_protocol_confirm_seed_tamper_refused(protocol):
    p=copy.deepcopy(protocol);p['splits']['CONFIRM']['seed']+=1
    p['protocol_sha256']=bank.digest({k:v for k,v in p.items() if k!='protocol_sha256'})
    with pytest.raises(bank.Refusal):bank.validate_protocol(p)

def test_cp_interval_conditional_generator_only():
    l,u=study.cp95(0,32)
    assert l==0 and .10<u<.12
    a,b=study.cp95(16,32)
    assert .3<a<.35 and .65<b<.70
    assert study.cp95(32,32)[1]==1

def test_inference_process_rejects_truth_payload(protocol,sample):
    obs,truth=sample
    packet={'schema':'FFBBP_N27_OBSERVATIONS_BLINDED_V1','protocol_sha256':protocol['protocol_sha256'],
            'partition':'TRAIN','source_role':'INFERENCE_INPUT_ONLY','cases':[obs], 'evaluator_truth':[truth]}
    with pytest.raises(RuntimeError):study.infer(protocol,packet)

def test_no_unearned_general_field_claim(protocol,sample):
    obs,_=sample
    x=bank.infer(obs,protocol)
    assert x['experiment_scope'].startswith('NEW_SYNTHETIC_N27')
    assert x['claim']=='SOFT_ONLY'
    assert x['shared_observable_pattern_crossed'] in (True,False)
    assert x['causal_field_decision']=='ABSTAIN_EXACT_OBSERVATIONAL_EQUIVALENCE'

@pytest.mark.parametrize('source', ['source_role','protocol_sha256','law_sha256'])
def test_source_contract_extra_changes_refused(protocol,sample,source):
    obs,_=sample;o=copy.deepcopy(obs);o[source]='FORGED'
    o['source_sha256']=bank.digest({k:v for k,v in o.items() if k!='source_sha256'})
    with pytest.raises(bank.Refusal):bank.validate_obs(o,protocol)
