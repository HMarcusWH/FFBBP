"""E7-S6 audit tests: policy math, source/oracle firewall, local freeze, and OOD nonclaim."""
import copy
import json
import math
import pathlib
import sys

import pytest
from scipy.stats import binom

from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import default_bank,sha
from ffbbp.e7_s5_reference_integrity import compare_s5
from ffbbp.e7_s6_selective_risk import (
  CANDIDATES, upper_cp, decide, metrics, select_policy, features, audit_features)

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import e7_s6_study as study
from e7_s5_independent_generator import sample_world


def good_guard():
    return {'status':'NOT_REJECTED_FINITE_REFERENCE_MODEL',
      'reference_only_last_corrupt_probability':.02,
      'reference_only_last_minimum_probe_gain_probability':.04,
      'reference_only_last_minimum_environment_gain_probability':.05,
      'reference_marks_per_instrument':[20,18],
      'independent_witness_marks_per_instrument':[19,17]}


def row(pos,p=.99,guard=None):
    return {'positive':pos,'physical_field_probability':p,
            'reference_guard':good_guard() if guard is None else guard}


def test_eight_fixed_rules():
    assert len(CANDIDATES)==8 and len({x['id'] for x in CANDIDATES})==8
    assert {x['guard'] for x in CANDIDATES}=={'BASE','STRICT'}
    assert {x['threshold'] for x in CANDIDATES}=={.80,.85,.90,.95}


@pytest.mark.parametrize('errors,n',[(0,20),(1,50),(4,70),(23,25)])
def test_exact_cp_tail_defining_identity(errors,n):
    alpha=.0125
    u=upper_cp(errors,n,alpha)
    assert math.isclose(binom.cdf(errors,n,u),alpha,rel_tol=1e-10,abs_tol=1e-12)
    assert errors/n<=u<=1


def test_exact_cp_boundary_and_refusals():
    assert upper_cp(0,0,.1)==1
    assert upper_cp(10,10,.1)==1
    assert upper_cp(0,20,.1)==pytest.approx(1-.1**(1/20))
    for k,n,alpha in [(-1,5,.1),(6,5,.1),(1,5,0),(1,5,1),(True,5,.1)]:
        with pytest.raises(Refusal):upper_cp(k,n,float(alpha))


def test_reference_guard_and_positive_negative_abstain():
    c=CANDIDATES[0]
    assert decide(.99,good_guard(),c)=='DETECT_FIELD'
    assert decide(.01,good_guard(),c)=='NO_STRONG_FIELD_EVIDENCE'
    assert decide(.50,good_guard(),c)=='ABSTAIN_MECHANISM_UNCERTAINTY'
    g=good_guard();g['status']='ABSTAIN_REFERENCE_INTEGRITY_AMBIGUOUS'
    assert decide(.99,g,c)=='ABSTAIN_CALIBRATION_OR_REFERENCE'
    with pytest.raises(Refusal):decide(1.1,good_guard(),c)


def test_strict_reference_guard_is_more_selective():
    base=CANDIDATES[0];strict=CANDIDATES[4]
    g=good_guard();g['reference_only_last_corrupt_probability']=.24
    assert decide(.99,g,base)=='DETECT_FIELD'
    assert decide(.99,g,strict)=='ABSTAIN_CALIBRATION_OR_REFERENCE'


def test_invalid_candidate_refused():
    with pytest.raises(Refusal):decide(.90,good_guard(),{'id':'FREE','guard':'BASE','threshold':.80})


def test_metrics_counts_cover_abstention_and_no_leak():
    inp=[row(True,.95),row(False,.05),row(True,.03),row(False,.95),row(True,.50)]
    m=metrics(inp,CANDIDATES[0]);assert m['definite']==4
    assert m['errors_among_definite']==2
    assert m['tp']==1 and m['fp']==1
    assert m['positive_abstentions']==1
    assert m['coverage']==.8 and m['selective_error']==.5


def test_selection_simultaneous_family_and_fallback():
    rows=[row(True,.95)]*40+[row(False,.05)]*90
    sel=select_policy(rows)
    assert sel['selected'] is not None and sel['status']=='POLICY_SELECTED'
    assert sel['simultaneous_confidence']==.9
    assert all(x['simultaneous_upper_error']>=0 for x in sel['candidate_results'])
    noisy=[row(i%2==0,.5) for i in range(60)]
    s2=select_policy(noisy)
    assert s2['selected'] is None and s2['status']=='ABSTAIN_ALL_NO_ADMISSIBLE_POLICY'
    assert audit_features(noisy,None)['metrics']['coverage']==0


def test_source_schema_rejects_oracle_injection():
    obs,_=sample_world(default_bank()[0].to_dict(),123,epochs=2)
    bad=copy.deepcopy(obs);bad[0]['oracle']={'true_family':'physical_field'}
    with pytest.raises(Refusal):features(bad)


def test_observation_features_are_bounded_alias_abstains():
    obs,_=sample_world(default_bank()[0].to_dict(),124,epochs=3)
    feat=features(obs)
    assert 0<=feat['physical_field_probability']<=1
    assert feat['model_alias_attribution']=='NOT_IDENTIFIABLE'
    assert feat['observation_digest']==sha(obs)


def test_public_predict_rejects_hidden_truth_and_duplicate():
    obs,_=sample_world(default_bank()[0].to_dict(),125,epochs=2)
    item={'case_id':'abc','partition':'SELECT','source_digest':sha(obs),'observations':obs}
    assert len(study.predict([item],'SELECT'))==1
    with pytest.raises(Refusal):study.predict([dict(item,oracle={'truth':'secret'})],'SELECT')
    with pytest.raises(Refusal):study.predict([item,item],'SELECT')
    with pytest.raises(Refusal):study.predict([dict(item,source_digest='wrong')],'SELECT')


def test_score_requires_full_matching_oracle_commit():
    obs,truth=sample_world(default_bank()[0].to_dict(),126,epochs=2)
    pub={'case_id':'abc','partition':'SELECT','source_digest':sha(obs),'observations':obs}
    pred=study.predict([pub],'SELECT')
    oracle={'case_id':'abc','source_digest':sha(obs),'truth':truth}
    scored=study.score([pub],[oracle],pred)
    assert scored[0]['true_family']=='independent' and not scored[0]['positive']
    with pytest.raises(Refusal):study.score([pub],[dict(oracle,source_digest='tampered')],pred)


def test_design_select_freeze_and_mutation_rejection(tmp_path):
    lock=study.init(tmp_path)
    assert lock['created_before_SELECT']
    # Fixed synthetic score rows: test policy-source binding without touching generator truth.
    scored=[dict(row(True,.95),case_id=str(i)) for i in range(40)] + [dict(row(False,.05),case_id=str(i)) for i in range(40,130)]
    plan=select_policy(scored)
    study.putrows(tmp_path/'SELECT_SCORING_ORACLE_ONLY.jsonl',scored)
    study.put(tmp_path/'SELECT_CANDIDATE_ASSESSMENT.json',plan)
    frozen=study.freeze(tmp_path)
    assert frozen['selected'] == plan['selected']
    assert study.check_frozen(tmp_path)['selected']==plan['selected']
    p=tmp_path/'SELECT_CANDIDATE_ASSESSMENT.json'
    p.write_text(p.read_text()+' ')
    with pytest.raises(Refusal):study.check_frozen(tmp_path)


def test_seed_stage_regime_and_digest_separation():
    pr=study.design();key=sha(pr)
    keys={study.seed(stage,fam,ordinal,key,regime)
          for stage in ('SELECT','CONFIRM') for fam in ('physical_field','independent')
          for ordinal in (0,1) for regime in ('IN_SUPPORT','BAD_REFERENCE_LABELS_OOD')}
    assert len(keys)==16


def test_independent_generator_oracle_stays_separate():
    pr=study.design();obs,sec=study.generate_cases('SELECT',1,sha(pr),pr)
    assert len(obs)==len(sec)==7
    assert all(set(x)=={'case_id','partition','source_digest','observations'} for x in obs)
    assert all(set(x)=={'case_id','source_digest','truth'} for x in sec)
    assert {x['case_id'] for x in obs}=={x['case_id'] for x in sec}
    assert all(x['truth']['true_family'] in [m.mechanism for m in default_bank()] for x in sec)
