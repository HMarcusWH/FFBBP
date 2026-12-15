"""Shape and finite-value checks for the DEV61-composed R1/R4 reference reviewers."""
from copy import deepcopy
import math
import pytest
from ffbbp import p1p2_r1_shared_reporting as r1, p1p2_r4_calibration as r4, p1p2_r5_dispatch as registry
from ffbbp_research_reference import n29_independent_generator as g
from ffbbp_research_reference import p1p2_r1_independent_oracle as a1, p1p2_r4_calibration_oracle as a4
from ffbbp_research_reference import p1p2_r5_offline_router as offline


@pytest.fixture(scope='module', params=[(r1,a1),(r4,a4)],ids=['reporting','calibration'])
def source(request):
    producer,reviewer=request.param
    sample,_=g.generate(index=1,seed=0)
    case=producer.make_case(sample['H'],sample['C'],sample['O'])
    report,joint=producer.run(case)
    assert reviewer.review(case,report,joint)
    return reviewer,case,report,joint


@pytest.mark.parametrize('bad', [
    'mean_rank','cov_rank','component_nan','component_weight','overall_rank',
    'marginal_nan','joint_nan','tolerance_nan','identity_bool'])
def test_reviewer_rejects_malformed_numeric_fields(source,bad):
    reviewer,case,report,joint=source
    result=deepcopy(report)
    group=result['operator_mixture_components'][0]
    tolerance=2e-12
    if bad=='mean_rank': group['mean']=[group['mean']]
    elif bad=='cov_rank': group['covariance']=[group['covariance']]
    elif bad=='component_nan': group['mean'][1]=math.nan
    elif bad=='component_weight': group['weight']=math.nan
    elif bad=='overall_rank': result['operator_mean']=[result['operator_mean']]
    elif bad=='marginal_nan': result['marginals'][list(report['marginals'])[-1]]=math.nan
    elif bad=='joint_nan':
        joint=dict(joint)
        joint[next(reversed(joint))]=math.nan
    elif bad=='identity_bool':result['operator_mixture_components'][-1]['field']=True
    elif bad=='tolerance_nan':
        tolerance=math.nan
        group['mean'][1]+=1.
    with pytest.raises(ValueError):
        reviewer.review(case,result,joint,tolerance=tolerance)


@pytest.mark.parametrize('key',(registry.R1_PROFILE,registry.R4_PROFILE))
def test_offline_registry_still_binds_reviewer(key):
    assert registry.profile(key).identity==offline._PROFILES[key]['r5_registry_identity_sha256']
