"""U06-A scope tests: torch baseline and finite corrected-proposal contracts.

No PyG or GPyTorch runtime acceptance is asserted.
"""
import pytest, math, numpy as np, sys
from ffbbp.common import Refusal
from ffbbp.u06_exact_gp_contract import exact_torch_gp
from ffbbp.u06_graph_proposal_contract import corrected_graph_proposal,compose_error_chain,native_worker_gate


def basegp(**kw):
    a=dict(train_points=((0,0,0),(1,0,0),(2,1,0)),train_values=(.1,.8,-.1),
           query_points=((.5,.1,0),(1.5,0.1,0)),noise_variances=(.05,.08,.1),
           time_lengthscale_seconds=.8,spatial_lengthscale_meters=1.1,kernel_variance=1.3)
    a.update(kw);return exact_torch_gp(**a)


def test_gp_matches_numpy_direct_matrix_inverse_independent_implementation():
    x=np.asarray(((0,0,0),(1,0,0),(2,1,0)));q=np.asarray(((.5,.1,0),(1.5,0.1,0)))
    def k(a,b):
        d=(a[:,None,:]-b[None,:,:])/np.asarray((.8,1.1,1.1))
        return 1.3*np.exp(-.5*np.sum(d*d,axis=2))
    K=k(x,x)+np.diag((.05,.08,.1));y=np.asarray((.1,.8,-.1));Q=k(x,q)
    mean=Q.T@np.linalg.inv(K)@y
    cov=k(q,q)-Q.T@np.linalg.inv(K)@Q
    z=-.5*y@np.linalg.inv(K)@y-.5*np.linalg.slogdet(K)[1]-len(y)*math.log(2*math.pi)/2
    a=basegp()
    assert np.allclose(a['posterior_mean'],mean,atol=1e-12)
    assert np.allclose(a['posterior_covariance'],cov,atol=1e-12)
    assert abs(a['log_marginal_likelihood_estimate']-z)<1e-12
    assert not a['native_gpytorch_qualification']


def test_gp_spatial_time_changes_prediction_and_covariance_psd():
    a=basegp();b=basegp(query_points=((5.,.1,0),(6.,.1,0)))
    assert a['posterior_mean']!=b['posterior_mean']
    assert min(np.linalg.eigvalsh(a['posterior_covariance']))>=-1e-10

@pytest.mark.parametrize('change',[{'noise_variances':(.1,0,.1)},{'data_role':'CONFIRMATION'},
                                   {'time_lengthscale_seconds':0.},{'kernel_variance':float('inf')},
                                   {'query_points':((-1.,0.,0.),)},
                                   {'train_points':((0,0,0),(0,0,0),(2,1,0))},
                                   {'train_values':(.1,float('nan'),.2)}])
def test_gp_invalid_inputs_refused(change):
    with pytest.raises(Refusal):basegp(**change)


def test_corrected_proposal_expected_evidence_and_posterior_not_graph_only():
    x=corrected_graph_proposal((.2,.8),(.1,.9),(.5,.5))
    assert abs(x['exact_discrete_evidence']-.74)<1e-12
    assert x['target_over_q']==pytest.approx((.04,1.44))
    assert x['posterior']==pytest.approx((.02/.74,.72/.74))
    assert x['graph_proposal_only_not_likelihood'] and not x['pyg_native_worker_qualified']

@pytest.mark.parametrize('prior,ll,q',[
    ((.2,.8),(.1,.9),(1.,0.)),((.1,.1),(.1,.9),(.5,.5)),
    ((.2,.8),(0.,0.),(.5,.5)),((.2,.8),(-1.,.1),(.5,.5)),
])
def test_proposal_invalid_support_and_law_refused(prior,ll,q):
    with pytest.raises(Refusal):corrected_graph_proposal(prior,ll,q)


def test_proposal_can_drop_zero_target_support_only():
    x=corrected_graph_proposal((.5,.5),(0.,.25),(0.,1.))
    assert x['posterior']==pytest.approx((0.,1.))
    assert x['target_over_q'][0]==0.


def link(a,b,u,metric='TV',target='U05-same-posterior',certified=True):
    return dict(source=a,destination=b,upper=u,metric=metric,target=target,certified=certified)


def test_error_chain_adds_two_certified_same_target_links():
    x=compose_error_chain((link('exact','quadrature',.001),link('quadrature','sampled',.02)),metric='TV',target='U05-same-posterior')
    assert x['upper']==pytest.approx(.021) and not x['total_error_certified_by_this_function']

@pytest.mark.parametrize('links',[
  (link('a','b',.1),link('c','d',.1)),
  (link('a','b',.1),link('b','c',.1,metric='ABS_SCALAR')),
  (link('a','b',.1,certified=False),),
  (link('a','b',.1,target='other-target'),),
  (link('a','b',float('nan')),),
])
def test_error_budget_refuses_incompatible_claims(links):
    with pytest.raises(Refusal):compose_error_chain(links,metric='TV',target='U05-same-posterior')

@pytest.mark.parametrize('engine',('GPYTORCH','PYG'))
def test_native_workers_not_promoted_without_real_admission(engine):
    with pytest.raises(Refusal):native_worker_gate(engine=engine)
