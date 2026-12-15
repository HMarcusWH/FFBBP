"""Invalid numerical axes and nonfinite coordinates in the N29 direct reviewer."""
from copy import deepcopy
import hashlib
import math
from pathlib import Path
import pytest
from ffbbp import n29_variable_hgco as producer, n30_durable_replay as journal
from ffbbp_research_reference import n29_independent_generator as g
from ffbbp_research_reference import n29_independent_variable_oracle as reviewer


@pytest.fixture(scope='module')
def source():
    case,_=g.generate(index=1,seed=0)
    report,joint=producer.run(case)
    assert reviewer.review(case,report,joint)
    assert reviewer.review(case,report)
    return case,report,joint


@pytest.mark.parametrize('bad', [
    'mean_rank','cov_rank','marginal_nan','joint_nan'])
def test_n29_rejects_malformed_numeric_fields(source,bad):
    case,report,joint=source
    result=deepcopy(report)
    if bad=='mean_rank': result['operator_mean']=[result['operator_mean']]
    elif bad=='cov_rank': result['operator_covariance']=[result['operator_covariance']]
    elif bad=='marginal_nan': result['marginals'][list(report['marginals'])[-1]]=math.nan
    elif bad=='joint_nan':
        joint=dict(joint)
        joint[next(reversed(joint))]=math.nan
    with pytest.raises(ValueError):
        reviewer.review(case,result,joint)


def test_n30_binds_n29_reviewer():
    assert journal.N29_ORACLE_SHA==hashlib.sha256(Path(reviewer.__file__).read_bytes()).hexdigest()
