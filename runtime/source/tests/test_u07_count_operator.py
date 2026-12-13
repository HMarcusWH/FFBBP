"""U07: independent-law checks, shared posterior behavior and refusal/replay tests."""
from dataclasses import replace
import copy,itertools,json,math
import numpy as np
import pytest
from scipy.integrate import quad
from scipy.stats import nbinom,poisson,t
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive
from ffbbp.u07_count_laws import CountFactor,logpmf,log_count_interval,log_mark_allocation,cox_count_moments
from ffbbp.u07_operator_laws import OperatorFactor,student_logpdf,student_log_interval
from ffbbp.u07_joint_reference import COModel,QuadraturePolicy,quadrature,solve,RevisionedCOReference
from ffbbp_research_reference.u07_independent_oracle import gamma_poisson_mixture,adaptive_reference,likelihood


def cf(**kw):return CountFactor(**({'source_id':'C','revision':0,'axis':0,'cell_id':'cell-A','lower':2,'upper':2}|kw))
def of(**kw):return OperatorFactor(**({'source_id':'O','revision':0,'linear':(.6,),'quadratic':((.15,),),'reading':.7,'scale':1.2}|kw))
def model(factors=None):return COModel((.1,),((.45,),),('log_rate_A',),tuple((cf(),of()) if factors is None else factors))


@pytest.mark.parametrize('mu,r,n',[(.3,.25,0),(.3,.25,3),(1.2,.7,1),(2.,2.,4),(4.,10.,10),(5.,1000.,2),(.01,4.,1),(3.,.1,20)])
def test_nb_closed_law_matches_scipy(mu,r,n):
    assert logpmf(n,mu,r)==pytest.approx(nbinom.logpmf(n,r,r/(r+mu)),abs=2e-10)


@pytest.mark.parametrize('mu,r,n',[(.7,.7,0),(1.2,2.,1),(3.,3.,4),(.2,2.5,3),(5.,.4,2)])
def test_nb_matches_independent_gamma_poisson_integral(mu,r,n):
    val,err=gamma_poisson_mixture(n,mu,r)
    assert math.exp(logpmf(n,mu,r))==pytest.approx(val,rel=2e-9,abs=2e-11)
    assert err<1e-8


@pytest.mark.parametrize('r',[.5,2.,10.,None])
def test_count_normalization_mean_variance_and_reporting(r):
    mu=2.5;ps=np.exp([logpmf(n,mu,r) for n in range(700)]);k=np.arange(700)
    assert ps.sum()==pytest.approx(1.,abs=2e-12)
    assert ps@k==pytest.approx(mu,abs=1e-9)
    assert ps@((k-mu)**2)==pytest.approx(mu if r is None else mu+mu*mu/r,abs=1e-8)
    law='CELL_POISSON' if r is None else 'GAMMA_POISSON'
    f=cf(law=law,dispersion=r,report_zero=.3,report_positive=.8)
    probs=[math.exp(replace(f,lower=n,upper=n).log_likelihood((math.log(mu),))) for n in range(150)]
    missing=replace(f,status='SCHEDULED_MISSING',lower=None,upper=None)
    assert sum(probs)+math.exp(missing.log_likelihood((math.log(mu),)))==pytest.approx(1.,abs=1e-11)


@pytest.mark.parametrize('lo,hi',[(0,0),(1,1),(2,7),(0,None),(1,None),(4,None),(20,None)])
@pytest.mark.parametrize('r',[2.,None])
def test_inclusive_censoring_tail_complement(lo,hi,r):
    mu=2.;rv=poisson(mu) if r is None else nbinom(r,r/(r+mu))
    expected=rv.sf(lo-1) if hi is None else sum(rv.pmf(k) for k in range(lo,hi+1))
    assert math.exp(log_count_interval(lo,hi,mu,r))==pytest.approx(expected,rel=2e-11,abs=1e-13)


def test_reported_censor_partition_and_missing_are_normalized():
    f=cf(report_zero=.15,report_positive=.7)
    for x in (-3.,0.,2.):
        parts=[replace(f,lower=0,upper=0),replace(f,lower=1,upper=3),replace(f,lower=4,upper=None),replace(f,status='SCHEDULED_MISSING',lower=None,upper=None)]
        assert sum(math.exp(p.log_likelihood((x,))) for p in parts)==pytest.approx(1.,abs=1e-12)


@pytest.mark.parametrize('selection',[(0,5),(1,6),(2,None)])
def test_selected_sampling_normalization_before_reporting(selection):
    lo,hi=selection;f=cf(selected_lower=lo,selected_upper=hi,lower=lo,upper=hi,report_zero=.4,report_positive=.8)
    missing=replace(f,status='SCHEDULED_MISSING',lower=None,upper=None)
    for x in (-1.,.4,1.):
        assert math.exp(f.log_likelihood((x,)))+math.exp(missing.log_likelihood((x,)))==pytest.approx(1.,abs=1e-12)


def test_gamma_shared_marks_normalize_and_have_positive_cross_covariance():
    mu=2.;r=1.5;p=(.3,.7);cov=0.;ex=0.;ey=0.;normal=0.
    for n in range(100):
        for a in range(n+1):
            mass=math.exp(logpmf(n,mu,r)+log_mark_allocation((a,n-a),p))
            normal+=mass;ex+=mass*a;ey+=mass*(n-a);cov+=mass*a*(n-a)
    assert normal==pytest.approx(1.,abs=2e-12)
    assert cov-ex*ey==pytest.approx(mu**2*p[0]*p[1]/r,abs=1e-9)


def test_marked_factor_allocations_sum_to_total_count_probability():
    f=cf(lower=4,upper=4,mark_probabilities=(.2,.3,.5),report_positive=.8)
    sums=[]
    for a in range(5):
        for b in range(5-a):sums.append(math.exp(replace(f,mark_counts=(a,b,4-a-b)).log_likelihood((.3,))))
    assert sum(sums)==pytest.approx(math.exp(f.log_likelihood((.3,))),rel=1e-12)
    assert log_mark_allocation((0,2),(0.,1.))==0.
    assert log_mark_allocation((1,1),(0.,1.))==-math.inf


def test_zero_exposure_is_observed_zero_not_missing_and_can_have_zero_support():
    assert cf(exposure=0,lower=0,upper=0).log_likelihood((2.,))==0.
    assert cf(exposure=0).log_likelihood((2.,))==-math.inf
    with pytest.raises(NumericInconclusive):solve(model((cf(exposure=0),)))
    with pytest.raises(NumericInconclusive):cf(exposure=0,selected_lower=1,lower=1,upper=1).log_likelihood((0.,))


def test_missing_count_is_informative_when_reporting_depends_on_count():
    a=cf(status='SCHEDULED_MISSING',lower=None,upper=None,report_zero=.2,report_positive=.9)
    b=replace(a,status='UNAVAILABLE')
    assert a.log_likelihood((-2.,))!=a.log_likelihood((2.,))
    assert b.log_likelihood((-2.,))==b.log_likelihood((2.,))==0.


def test_effort_measure_detection_product_and_declared_units():
    a=cf(exposure=2.,cell_measure=3.,detection_probability=.25)
    b=cf(exposure=1.5)
    assert a.log_likelihood((.4,))==pytest.approx(b.log_likelihood((.4,)),abs=1e-13)
    assert model((a,)).model_digest!=model((replace(a,exposure_unit='seconds'),)).model_digest


@pytest.mark.parametrize('bad',[
 {'dispersion':0.},{'dispersion':True},{'law':'LGCP_INFINITE'},{'exposure':-1.},{'cell_measure':0.},
 {'detection_probability':1.1},{'source_id':''},{'revision':True},{'lower':True},{'upper':-1},
 {'lower':3,'upper':2},{'lower':1001,'upper':1001},{'axis':3},{'status':'AUTO'},
 {'status':'SCHEDULED_MISSING'},{'selected_lower':3},{'report_zero':-1.},
 {'mark_probabilities':(.4,.4)},{'mark_probabilities':(.5,.5),'mark_counts':(1,0)},
 {'law':'CELL_POISSON'},{'mark_counts':(1,1)},{'log_rate_offset':float('nan')}
])
def test_bad_count_contract_refused(bad):
    with pytest.raises(Refusal):cf(**bad)


@pytest.mark.parametrize('mu,r',[(0.,1.),(0.,None)])
def test_zero_mean_law_and_poisson_limit(mu,r):
    assert logpmf(0,mu,r)==0.;assert logpmf(1,mu,r)==-math.inf
    for n in range(12):assert logpmf(n,2.,1e6)==pytest.approx(logpmf(n,2.,None),abs=5e-5)


def test_multicell_cox_moments_retain_shared_gaussian_dependence():
    m=(.1,-.2);K=((.3,.12),(.12,.4));e=(1.1,.7)
    mean,cov=cox_count_moments(m,K,e)
    assert cov[0,1]==pytest.approx(mean[0]*mean[1]*math.expm1(.12))
    assert cov[0,0]>mean[0] and cov[1,1]>mean[1]
    _,negative=cox_count_moments(m,((.3,-.12),(-.12,.4)),e)
    assert negative[0,1]<0
    with pytest.raises(Refusal):cox_count_moments(m,((1.,2.),(2.,1.)),e)


@pytest.mark.parametrize('df,scale,y',[(.5,1.,0.),(2.,.3,5.),(5.,2.,-3.),(50.,.7,.2),(1000.,2.,20.)])
def test_student_noise_density_matches_scipy_and_normalizes(df,scale,y):
    assert student_logpdf(y,.4,scale,df)==pytest.approx(t.logpdf(y,df,loc=.4,scale=scale),abs=1e-11)
    val,err=quad(lambda z:math.exp(student_logpdf(z,.4,scale,df)),-np.inf,np.inf,epsabs=1e-9,limit=300)
    assert val==pytest.approx(1.,abs=2e-8)


@pytest.mark.parametrize('lo,hi',[(None,None),(None,0.),(0.,None),(-1.,2.),(20.,21.),(-21.,-20.)])
def test_student_interval_likelihood_is_normalized_probability(lo,hi):
    got=math.exp(student_log_interval(lo,hi,.2,.7,4.))
    if lo is None and hi is None:expected=1.
    else:expected=quad(lambda y:t.pdf(y,4.,loc=.2,scale=.7),-np.inf if lo is None else lo,np.inf if hi is None else hi,epsabs=1e-12)[0]
    assert got==pytest.approx(expected,abs=1e-11,rel=1e-9)


def test_operator_selection_and_missing_normalize_for_nonlinear_map():
    f=of(event='INTERVAL',reading=None,lower=-1.,upper=2.,selected_lower=-1.,selected_upper=2.,reporting_probability=.75)
    missing=replace(f,status='SCHEDULED_MISSING',lower=None,upper=None)
    for x in (-2.,0.,3.):
        assert math.exp(f.log_likelihood((x,)))+math.exp(missing.log_likelihood((x,)))==pytest.approx(1.)
    exact=replace(f,event='EXACT',reading=0.,lower=None,upper=None)
    val=quad(lambda y:math.exp(replace(exact,reading=y).log_likelihood((1.,))),-1.,2.)[0]
    assert val==pytest.approx(.75,abs=1e-10)


def test_nonlinear_operator_is_not_linearized_and_sign_alias_preserved():
    f=of(linear=(0.,),quadratic=((1.,),),reading=1.,scale=.8)
    assert f.location((2.,))==4.
    assert f.log_likelihood((1.2,))==f.log_likelihood((-1.2,))
    m=COModel((0.,),((.5,),),('dimensionless_latent',),(f,))
    result=solve(m,QuadraturePolicy(80,120,1000,1e-5))
    assert abs(result['numerical_summary']['posterior_mean_estimate'][0])<1e-12
    # This fixture has a nonregistered axis and source ID. Its sign sum is
    # a diagnostic even though symmetry makes this particular answer exact.
    assert result['numerical_summary']['positive_axes'] == [{'axis': 0, 'use': 'UNAVAILABLE'}]
    diag = solve(m, QuadraturePolicy(80,120,1000,1e-5), diagnostics=True)['numerical_summary']['diagnostics']
    assert diag['legacy_positive_node_sum'][0] == pytest.approx(.5,abs=1e-12)
    assert m.log_joint((.65,))>m.log_joint((0.,)) # retains two modes; no single-mean substitution


@pytest.mark.parametrize('bad',[
 {'df':0.},{'scale':0.},{'df':float('nan')},{'reading':float('inf')},{'linear':[1.]},
 {'quadratic':((1.,2.),)},{'reporting_probability':1.1},{'status':'MISSING'},
 {'status':'UNAVAILABLE'},{'event':'INTERVAL'},{'lower':0.},
 {'selected_lower':1.},{'output_unit':''},{'operator_id':'UNREGISTERED'},
 {'linear':(1.,1.),'quadratic':((0.,1.),(0.,0.))}
])
def test_bad_operator_contract_refused(bad):
    with pytest.raises(Refusal):of(**bad)


@pytest.mark.parametrize('variant',['counts','operators','joint','missing','selected'])
def test_joint_functional_target_matches_independent_formulas(variant):
    fs={'counts':(cf(),),'operators':(of(),),'joint':(cf(),of()),
        'missing':(cf(status='SCHEDULED_MISSING',lower=None,upper=None,report_zero=.4,report_positive=.8),of()),
        'selected':(cf(selected_lower=1,selected_upper=4),of(selected_lower=-2.,selected_upper=3.))}[variant]
    m=model(fs)
    for x in (-3.,-.4,0.,.7,3.):assert math.exp(m.log_likelihood((x,)))==pytest.approx(likelihood(m,(x,)),rel=2e-11,abs=1e-14)


@pytest.mark.parametrize('factors',[(cf(),),(of(),),(cf(),of())])
def test_gaussian_quadrature_posterior_against_adaptive_reference(factors):
    m=model(factors);q=solve(m,QuadraturePolicy(48,72,1000,2e-5));ref=adaptive_reference(m,epsabs=2e-9)
    s=q['numerical_summary']
    assert s['log_evidence_estimate']==pytest.approx(ref['log_evidence_estimate'],abs=3e-6)
    assert np.max(np.abs(np.array(s['posterior_mean_estimate'])-ref['mean_estimate']))<3e-6
    assert np.max(np.abs(np.array(s['posterior_covariance_estimate'])-ref['covariance_estimate']))<3e-6
    assert ref['analytic_evidence_truncation_bound']<1e-15


def test_zero_factors_return_prior_without_artificial_time_or_identities():
    m=model(());r=solve(m)
    assert r['numerical_summary']['log_evidence_estimate']==pytest.approx(0.,abs=1e-13)
    assert np.allclose(r['numerical_summary']['posterior_covariance_estimate'],m.covariance,atol=1e-13)
    assert r['scope']['physical_epochs_added']==0 and not r['scope']['counts_create_entity_ids']
    assert not r['scope']['certified_total_error'] and not r['refinement_diagnostic']['is_rigorous_error_bound']


def test_two_cell_lgcp_posterior_correlated_counts_and_joint_operator():
    c1=cf(law='CELL_POISSON',dispersion=None,lower=3,upper=3)
    c2=cf(source_id='C2',cell_id='B',axis=1,law='CELL_POISSON',dispersion=None,lower=0,upper=0)
    op=of(linear=(.2,.8),quadratic=((.05,0.),(0.,.1)),reading=-.4,scale=1.5)
    m=COModel((0.,0.),((.3,.15),(.15,.4)),('log_A','log_B'),(c1,c2,op))
    result=solve(m,QuadraturePolicy(24,36,4000,1e-5))
    before=solve(replace(m,factors=(c1,c2)),QuadraturePolicy(24,36,4000,1e-5))
    assert abs(result['numerical_summary']['posterior_mean_estimate'][0]-before['numerical_summary']['posterior_mean_estimate'][0])>1e-4
    assert np.linalg.eigvalsh(result['numerical_summary']['posterior_covariance_estimate']).min()>0


def test_full_functional_export_roundtrip_preserves_likelihood_not_only_moments():
    a=model();b=COModel.from_spec(json.loads(json.dumps(a.spec())))
    assert a.source_digest==b.source_digest and a.model_digest==b.model_digest
    for x in (-2.,-.5,.2,1.5):assert a.log_joint((x,))==b.log_joint((x,))
    spec=a.spec();spec['production_authorized']=True
    with pytest.raises(Refusal):COModel.from_spec(spec)


def test_source_correction_withdrawal_return_and_offline_recompute():
    owner=RevisionedCOReference(model());start=owner.export();old=owner.model.factors[0]
    owner.replace('C',replace(old,revision=1,lower=5,upper=5),expected_source_digest=owner.model.source_digest)
    corrected=owner.export();assert corrected['result']['numerical_summary']['posterior_mean_estimate']!=start['result']['numerical_summary']['posterior_mean_estimate']
    owner.replace('C',replace(old,revision=2,status='WITHDRAWN',lower=None,upper=None),expected_source_digest=owner.model.source_digest)
    owner.replace('C',replace(old,revision=3),expected_source_digest=owner.model.source_digest)
    back=owner.export();assert back['generation']==3 and back['result']['model_digest']==start['result']['model_digest']
    assert back['result']['numerical_summary']==start['result']['numerical_summary']
    replay=solve(COModel.from_spec(back['result']['functional_target']))
    assert replay==back['result']
    back['result']['functional_target']['mean'][0]=99.
    assert owner.model.mean==(.1,)


def test_revision_rejects_stale_duplicate_model_change_and_rolls_back_zero_support():
    owner=RevisionedCOReference(model());before=owner.export();old=owner.model.factors[0]
    for new,token in [(replace(old,revision=1),'bad'),(old,owner.model.source_digest),(replace(old,revision=1,dispersion=3.),owner.model.source_digest)]:
        with pytest.raises(Refusal):owner.replace('C',new,expected_source_digest=token)
        assert owner.export()==before
    empty=RevisionedCOReference(model((cf(exposure=0.,lower=0,upper=0),)))
    pre=empty.export();old=empty.model.factors[0]
    with pytest.raises(NumericInconclusive):empty.replace('C',replace(old,revision=1,lower=1,upper=1),expected_source_digest=empty.model.source_digest)
    assert empty.export()==pre


@pytest.mark.parametrize('bad',[
 {'low_order':7},{'high_order':161},{'low_order':48,'high_order':48},{'max_nodes':0},
 {'diagnostic_tolerance':0.},{'diagnostic_tolerance':float('nan')}
])
def test_bad_quadrature_policy_refused(bad):
    with pytest.raises(Refusal):QuadraturePolicy(**bad)


def test_work_and_refinement_refusals_do_not_create_accepted_posterior():
    with pytest.raises(BudgetExceeded):solve(model(),QuadraturePolicy(max_nodes=10))
    with pytest.raises(NumericInconclusive):solve(model((of(scale=.01,reading=1.,quadratic=((1.,),),linear=(0.,)),)),QuadraturePolicy(8,10,100,1e-10))


@pytest.mark.parametrize('bad',[
 {'mean':(float('nan'),)},{'covariance':((0.,),)},{'covariance':((-1.,),)},
 {'axes':()},{'factors':(cf(),cf())},{'factors':(cf(axis=1),)},
 {'source_class':'REAL_DATA_AUTHORIZED'},{'model_id':'R80'},
 {'factors':(of(linear=(1.,1.),quadratic=((0.,0.),(0.,0.))),)}
])
def test_bad_joint_prior_or_evidence_refused(bad):
    values={'mean':(.1,),'covariance':((.45,),),'axes':('A',),'factors':(cf(),of())}|bad
    with pytest.raises(Refusal):COModel(**values)


def test_scalar_budget_accounts_for_wide_censoring_sums_before_execution():
    m=model((cf(lower=0,upper=1000),))
    with pytest.raises(BudgetExceeded):solve(m,QuadraturePolicy(max_scalar_terms=1000))
    with pytest.raises(Refusal):QuadraturePolicy(max_scalar_terms=True)


def test_selected_operator_does_not_get_unselected_tail_bound():
    m=model((of(selected_lower=0.,selected_upper=2.),))
    assert adaptive_reference(m,epsabs=1e-7)['analytic_evidence_truncation_bound'] is None


def test_independent_two_cell_quadrature_and_shared_covariance():
    from ffbbp_research_reference.u07_independent_oracle import legendre_reference
    c1=cf(law='CELL_POISSON',dispersion=None,lower=3,upper=3)
    c2=cf(source_id='C2',cell_id='B',axis=1,law='CELL_POISSON',dispersion=None,lower=0,upper=0)
    op=of(linear=(.2,.8),quadratic=((.05,0.),(0.,.1)),reading=-.4,scale=1.5)
    m=COModel((0.,0.),((.3,.15),(.15,.4)),('log_A','log_B'),(c1,c2,op))
    a=solve(m,QuadraturePolicy(24,36,4000,1e-5))['numerical_summary'];b=legendre_reference(m,order=100)
    assert a['log_evidence_estimate']==pytest.approx(b['log_evidence_estimate'],abs=1e-6)
    assert np.max(np.abs(np.asarray(a['posterior_mean_estimate'])-b['mean_estimate']))<1e-6
    assert np.max(np.abs(np.asarray(a['posterior_covariance_estimate'])-b['covariance_estimate']))<1e-6


def test_inconsistent_declared_cell_reference_refused():
    a=cf();b=cf(source_id='C2',cell_measure=2.)
    with pytest.raises(Refusal):model((a,b))



def test_tiny_positive_exposure_is_numeric_refusal_not_exact_zero():
    a=cf(exposure=1e-300,cell_measure=1e-100,lower=0,upper=0)
    with pytest.raises(NumericInconclusive):a.log_likelihood((0.,))
    assert replace(a,exposure=0.).log_likelihood((0.,))==0.


def test_tiny_positive_cox_moment_is_not_silently_zero():
    with pytest.raises(NumericInconclusive):cox_count_moments((-1000.,),((.2,),),(1.,))


@pytest.mark.parametrize('r',[None,.5,2.,100.])
def test_extreme_finite_selection_retains_relative_masses_and_missing_complement(r):
    f=cf(law='CELL_POISSON' if r is None else 'GAMMA_POISSON',dispersion=r,
         exposure=1e4,cell_measure=1e4,log_rate_offset=20.,
         selected_lower=0,selected_upper=1,lower=0,upper=0,
         report_zero=.3,report_positive=.8)
    mu=f.mean((0.,));ratio=mu if r is None else r*mu/(r+mu)
    p0=math.exp(f.log_likelihood((0.,)))
    p1=math.exp(replace(f,lower=1,upper=1).log_likelihood((0.,)))
    pm=math.exp(replace(f,status='SCHEDULED_MISSING',lower=None,upper=None).log_likelihood((0.,)))
    assert p0==pytest.approx(.3/(1+ratio),rel=2e-12,abs=0.)
    assert p1==pytest.approx(.8*ratio/(1+ratio),rel=2e-12,abs=0.)
    assert p0+p1+pm==pytest.approx(1.,abs=1e-12)


def test_zero_intensity_finite_selection_preserves_atom_and_refuses_empty_support():
    f=cf(exposure=0.,selected_upper=2,lower=0,upper=0)
    assert f.log_likelihood((0.,))==0.
    assert replace(f,lower=1,upper=1).log_likelihood((0.,))==-math.inf
    with pytest.raises(NumericInconclusive):replace(f,selected_lower=1,lower=1,upper=1).log_likelihood((0.,))


def test_huge_common_likelihood_cannot_erase_prior_quadrature_weights():
    f=cf(law='CELL_POISSON',dispersion=None,exposure=1e4,cell_measure=1e4,
         log_rate_offset=20.,lower=0,upper=0)
    m=COModel((0.,),((1e-40,),),('log_A',),(f,))
    ans=quadrature(m,32)
    assert ans['sum_normalized_node_weights']==pytest.approx(1.,abs=1e-13)
    assert ans['posterior_covariance_estimate'][0][0]==pytest.approx(1e-40,rel=1e-12,abs=0.)
    assert len(ans['factor_log_shifts'])==1


def test_each_factor_is_centered_before_combining_independent_latent_directions():
    f=cf(law='CELL_POISSON',dispersion=None,exposure=1e4,cell_measure=1e4,
         log_rate_offset=20.,lower=0,upper=0)
    op=of(linear=(0.,1.),quadratic=((0.,0.),(0.,0.)),reading=1.)
    # Stay within the declared covariance-condition-number range: the constant
    # count is inactive in this comparison, and its huge shift is tested above.
    inactive=replace(f,status='WITHDRAWN',lower=None,upper=None)
    m=COModel((0.,0.),((.3,0.),(0.,.4)),('a','b'),(inactive,op))
    full=quadrature(m,32);only=quadrature(replace(m,factors=(op,)),32)
    assert np.array_equal(full['posterior_mean_estimate'],only['posterior_mean_estimate'])
    assert len(full['factor_log_shifts'])==2
