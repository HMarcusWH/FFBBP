"""N29 source-defined variable synthetic observation contract and oracle tests."""
import copy
import math
import pytest
from ffbbp import n29_variable_hgco as n
from ffbbp_research_reference import n29_independent_generator as g
from ffbbp_research_reference import n29_independent_variable_oracle as o


def refreshed(x):
    x['case_sha256']=n.digest({k:v for k,v in x.items() if k!='case_sha256'})
    return x

@pytest.fixture(scope='module')
def frozen():
    ans=[]
    for i in (0,1,2):
        case,truth=g.generate(i,73244+i)
        rep,joint=n.run(case)
        ans.append((case,truth,rep,joint))
    return ans


def test_two_epochs_and_100_state_prior_transition():
    assert len(n.h.STATES)==100
    n.h.assert_kernels_normalized()

@pytest.mark.parametrize('lam',[.00001,.01,.2,1.,5.,12.])
def test_full_H_C_report_law_is_normalized(lam):
    assert abs(n.local_law_mass_checks(lam)-1)<1e-13
    assert abs(n.local_law_mass_checks(lam,False)-1)<1e-13

@pytest.mark.parametrize('i',[0,1,2])
def test_independent_full_joint_and_gaussian_mixture(frozen,i):
    case,truth,rep,joint=frozen[i]
    rev=o.review(case,rep,joint)
    assert rev['result']=='PASS_SCOPED_ONLY'
    assert rev['max_joint_coordinate_abs_difference']<1e-13
    assert len(joint)==rep['joint_size']
    assert abs(math.fsum(joint.values())-1)<1e-12
    assert 's0' not in str(case) and 'O_X' not in str(case)
    assert truth['case_sha256']==case['case_sha256']
    assert rep['causal_field_attribution']=='ABSTAIN'
    assert len(rep['factor_ledger'])==5
    assert len({q['factor_id'] for q in rep['factor_ledger']})==5


def test_model_is_distinct_from_original_n26():
    from ffbbp import n26_joint_hgco
    with pytest.raises(n.Refusal):n.run(n26_joint_hgco.build_case())
    assert n.MODEL_ID!=n26_joint_hgco.MODEL_ID


def test_censoring_holds_positive_multi_return_mass():
    case,_=g.generate(1,73245)
    op=case['H'][1][1]
    assert op['event']=='OVERFLOW_2PLUS'
    obs=n.H_parts(n.h.STATES[-1],op)
    assert len(obs)==1 and obs[0][0]=='CENSORED_TWO_PLUS' and obs[0][1]>0


def test_variable_H_C_O_not_fixed_fixtures(frozen):
    seen={(r['H'][1][0]['event'],r['C'][1][0]['event'],r['O'][0]['reading']) for r,_,_,_ in frozen}
    assert len(seen)==3


def test_O_reading_is_real_likelihood_not_metadata(frozen):
    case,_,r,_=frozen[1]
    x=copy.deepcopy(case);x['O'][0]['reading']+=1.;refreshed(x)
    r2,_=n.run(x)
    assert abs(r2['evidence_density']-r['evidence_density'])>1e-14
    assert abs(r2['marginals']['FIELD_1:1']-r['marginals']['FIELD_1:1'])>1e-5


def test_no_hard_or_real_scope(frozen):
    x=copy.deepcopy(frozen[0][0]);x['claim']='OPERATIONALLY_QUALIFIED';refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)
    x=copy.deepcopy(frozen[0][0]);x['source_class']='REAL_SENSOR_VERIFIED';refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_duplicate_raw_root_refused(frozen):
    x=copy.deepcopy(frozen[0][0]);x['C'][1][0]['raw_origin_id']='raw-H-1-A';refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_derived_feature_does_not_become_independent_source(frozen):
    x=copy.deepcopy(frozen[1][0]);x['derived_proposals'][0]['not_evidence']=False;refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)
    x=copy.deepcopy(frozen[1][0]);x['derived_proposals'][0]['raw_origin_id']='foreign';refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_nonfinite_or_nonactive_measurement_refused(frozen):
    x=copy.deepcopy(frozen[1][0]);x['O'][0]['reading']=float('inf')
    with pytest.raises(n.Refusal):n.run(x)
    x=copy.deepcopy(frozen[1][0]);x['C'][1][0]['mark']=.2;refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_clock_and_extra_source_refused(frozen):
    x=copy.deepcopy(frozen[0][0]);x['physical_times']=[100.,102.];refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)
    x=copy.deepcopy(frozen[0][0]);x['new_source']='untrusted';refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_missing_vs_empty_cannot_alias(frozen):
    x=copy.deepcopy(frozen[0][0]);x['H'][1][0]['event']='EMPTY';refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_invalid_C_exposure_refused(frozen):
    x=copy.deepcopy(frozen[0][0]);x['C'][0][0]['exposure']=0.;refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_unchanged_frozen_source_digest(monkeypatch):
    monkeypatch.setitem(n.BASE_SOURCE_HASHES,'ffbbp_research_reference/w3_joint_tiny.py','0'*64)
    x,_=g.generate(0,73244)
    with pytest.raises(n.Refusal):n.run(x)


def test_status_bundle_permutation_with_valid_digest(frozen):
    x=copy.deepcopy(frozen[0][0]);x['H'][1].reverse();x['C'][0].reverse();x['O'].reverse();refreshed(x)
    new,joint=n.run(x)
    assert abs(new['evidence_density']-frozen[0][2]['evidence_density'])<1e-18
    assert new['joint_size']==frozen[0][2]['joint_size']


def test_unsupported_H_overflow_with_a_mark_refused(frozen):
    x=copy.deepcopy(frozen[1][0]);x['H'][1][1]['mark']=0.;refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_truth_cannot_be_inference_input(frozen):
    x=copy.deepcopy(frozen[0][0]);x['EVALUATOR_ONLY_TRUTH']=frozen[0][1];refreshed(x)
    with pytest.raises(n.Refusal):n.run(x)


def test_source_reporting_not_double_counted(frozen):
    c=frozen[0][0]
    r,_=n.run(c)
    ids=[k for factor in r['factor_ledger'] for k in factor['root_ids']]
    assert len(ids)==len(set(ids))
    assert all(x['family'] in ('H','C','O') for x in r['factor_ledger'])
