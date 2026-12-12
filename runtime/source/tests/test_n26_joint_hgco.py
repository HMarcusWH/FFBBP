"""N26 case-bound H/G/C/O integration, mathematical reference and refusals."""
import copy,math,itertools
import numpy as np
import pytest
from ffbbp.n26_joint_hgco import build_case,run,validate,Refusal,digest,model_digest,operator_conditional
from ffbbp_research_reference import w3_joint_tiny as h,w4_count_family as c,w4_operator_family as o
from tools.verify_n26_independent import exhaustive,verify,projections

MODES=[('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'),('ACTIVE','UNAVAILABLE','UNAVAILABLE'),('SCHEDULED_MISSING','ACTIVE','SCHEDULED_MISSING')]

def altered(orig,fn):
    case=copy.deepcopy(orig);fn(case)
    case['case_sha256']=digest({k:v for k,v in case.items() if k!='case_sha256'})
    return case

@pytest.mark.parametrize('modes',MODES)
def test_exact_frozen_posterior_full_independent_oracle(modes):
    case=build_case(*modes);r,j=run(case)
    v=verify(case,r,j)
    assert v['result']=='PASS_SCOPED_ONLY'
    assert v['joint_entries_checked']==71824
    assert v['max_joint_coordinate_abs_error']<4e-14
    assert abs(math.fsum(j.values())-1)<1e-13
    assert len({key[0] for key in j})==100
    assert len({key[1] for key in j})==100
    assert r['posterior_owner_count']==1
    assert r['physical_transitions']==1
    assert not r['original_B017_or_general_HGCO_or_real_world_calibrated']

@pytest.mark.parametrize('modes',MODES)
def test_independent_operator_posterior_gaussian_mixture(modes):
    case=build_case(*modes);r,j=run(case)
    z,j2,ops=exhaustive(case)
    posterior,mean,cov=projections(j2,ops)
    assert np.allclose(mean,r['operator_X_posterior_mean'],atol=1e-13,rtol=0)
    assert np.allclose(cov,r['operator_X_posterior_covariance'],atol=1e-13,rtol=0)
    assert np.linalg.eigvalsh(cov).min()>0

@pytest.mark.parametrize('modes',MODES)
def test_joint_and_conditional_group_membership_are_distinct(modes):
    r,j=run(build_case(*modes))
    marg=r['posterior_marginals'];assert 0<marg['BOTH_EXIST_AND_GROUPED']<marg['BOTH_EXIST']<1
    assert 0<marg['P_GROUPED_GIVEN_BOTH_EXIST']<1
    assert marg['P_GROUPED_GIVEN_BOTH_EXIST']==pytest.approx(marg['BOTH_EXIST_AND_GROUPED']/marg['BOTH_EXIST'])

@pytest.mark.parametrize('mode',['UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'])
def test_missing_available_are_distinct_likelihood_statuses(mode):
    case=build_case(mode,mode,mode);r,_=run(case)
    assert r['physical_epochs']==2 and len(r['factor_lineage'])==5
    assert sum(len(f['raw_origin_ids']) for f in r['factor_lineage'])== (2+1+(mode!='UNAVAILABLE'))+(2+1+(mode!='UNAVAILABLE'))+(1+(mode!='UNAVAILABLE'))
    assert all(math.isfinite(v) for v in r['posterior_marginals'].values())

@pytest.mark.parametrize('modes',MODES)
def test_strict_factor_lineage_root_uniqueness(modes):
    r,j=run(build_case(*modes)); fs=r['factor_lineage']
    all_sources=[s for f in fs for s in f['raw_origin_ids']]
    assert len(fs)==5 and len(all_sources)==len(set(all_sources))
    assert {f['family'] for f in fs}=={'H','C','O'}
    assert not r['raw_derived_features_inserted_as_independent_evidence']

@pytest.mark.parametrize('modes',MODES)
def test_conditional_probability_laws_normalize(modes):
    assert h.assert_kernels_normalized()
    for q in (.05,.5,1.3): assert abs(c.analytic_count_normalization(q)-1)<3e-16
    assert o.prior_and_likelihood_normalized()
    case=build_case(*modes);_,_,ops,_=validate(case)
    for f,u in itertools.product((-1,1),(-1,1)):
        p,m,v=operator_conditional((0,f,0,-1,-1,u),ops)
        assert p>0 and np.linalg.eigvalsh(v).min()>0 and np.all(np.isfinite(m))

def test_cross_family_shared_state_changes_posterior():
    case=build_case();r,j=run(case)
    old,_=h.run(case['h'])
    assert abs(r['posterior_marginals']['F1:1']-old['posterior_marginals']['F1:1'])>1e-4
    other,_=run(build_case('ACTIVE','UNAVAILABLE','UNAVAILABLE'))
    assert abs(r['posterior_marginals']['F1:1']-other['posterior_marginals']['F1:1'])>1e-3

def test_unscheduled_never_contributes_observed_empty():
    case=build_case('UNAVAILABLE','UNAVAILABLE','UNAVAILABLE')
    rows,cr,op,led=validate(case)
    assert rows[1]['B']['status']=='UNAVAILABLE'
    assert cr[1]['B']['status']=='UNAVAILABLE'
    assert op['B']['status']=='UNAVAILABLE'
    assert rows[1]['B']['raw_origin_id'] is None and cr[1]['B']['source_id'] is None
    assert all('raw-B1' not in k['raw_origin_ids'] and 'raw-count-B1' not in k['raw_origin_ids'] and 'raw-OB' not in k['raw_origin_ids'] for k in led)

@pytest.mark.parametrize('mutation',[
    lambda z: z.update({'model_sha256':'0'*64}),
    lambda z: z.update({'physical_times':[100.,102.]}),
    lambda z: z['clock_map']['C'].__setitem__(1,101.),
    lambda z: z['h']['epochs'][1]['opportunities'][1].update({'status':'ACTIVE','marks':[],'raw_origin_id':'raw-B1'}),
    lambda z: z['c']['epochs'][1]['opportunities'][0].update({'count':7,'marks':[]}),
    lambda z: z['o']['opportunities'][0].update({'reading':0.851}),
    lambda z: z['h']['derived_proposals'][0].update({'not_evidence':False}),
    lambda z: z['o']['opportunities'][0].update({'raw_origin_id':'raw-A1'}),
    lambda z: z.update({'claim':'OPERATIONALLY_QUALIFIED'}),
    lambda z: z.update({'new_unvalidated_source':3}),
])
def test_invalid_sources_and_false_claims_refused_after_rehash(mutation):
    orig=build_case();alter=altered(orig,mutation)
    with pytest.raises(Refusal):run(alter)

def test_wrong_source_digest_refused_without_rehash():
    z=build_case();z['c']['epochs'][0]['opportunities'][1]['marks']=[.16]
    with pytest.raises(Refusal):validate(z)

def test_same_raw_derived_source_not_independent():
    case=build_case();case['h']['derived_proposals'].append({'proposal_id':'doublecount','raw_origin_id':'raw-A1','role':'INDEPENDENT_EVIDENCE','not_evidence':False})
    case['h']['case_sha256']=h.source_case_digest({k:v for k,v in case['h'].items() if k!='case_sha256'})
    case['case_sha256']=digest({k:v for k,v in case.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(case)

def test_unsupported_non_synthetic_claim_refused():
    x=build_case();x['source_class']='REAL_DATA_GROUND_TRUTH'
    x['case_sha256']=digest({k:v for k,v in x.items() if k!='case_sha256'})
    with pytest.raises(Refusal):run(x)
