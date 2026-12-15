"""Recover the actual Gaussian transform by deterministic basis inputs."""
from unittest.mock import patch
import math
import pytest
from ffbbp_research_reference import n29_independent_generator as g
from ffbbp_research_reference import n29_independent_variable_oracle as oracle
from ffbbp_research_reference import w4_operator_family as model


def sample_direction(z0,z1):
    values=iter((z0,z1))
    # H/C single-mark noises have nonunit standard deviations. The first
    # two standard normals are precisely the two operator latent draws.
    def controlled(self, mu, sigma):
        return next(values,0.) if (mu,sigma)==(0,1) else mu
    with patch.object(g.random.Random,'gauss',controlled):
        case,truth=g.generate(index=1,seed=73245)
    assert case['case_sha256']==truth['case_sha256']
    return truth['O_X']


def test_operator_generator_covariance():
    m=sample_direction(0.,0.)
    assert list(model.MEAN0)==list(oracle.O_MEAN)==m
    a,b=sample_direction(1.,0.),sample_direction(0.,1.)
    A=[(x-u,y-u) for u,x,y in zip(m,a,b)]
    for i in range(2):
        for j in range(2):
            assert model.COV0[i,j]==oracle.O_COV[i,j]
            v=math.fsum(x*y for x,y in zip(A[i],A[j]))
            assert v==pytest.approx(oracle.O_COV[i,j],rel=0.,abs=1e-14)
