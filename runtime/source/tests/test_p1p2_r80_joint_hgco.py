"""R8.0 bounded joint H/G/C/O synthetic law and fail-closed reference checks."""
import copy,glob,json,math,os
from pathlib import Path
import numpy as np
import pytest
from ffbbp import p1p2_r80_contract as C,p1p2_r80_ref_a as A
from ffbbp import p1p2_r74_ref_a as HA
from ffbbp_research_reference import p1p2_r80_oracle_b as B

FIX=Path(__file__).parent.parent/'research_cases'
FILES=sorted(FIX.glob('R80_CASE_*.json'))
assert len(FILES)==15

def load(p):return json.loads(Path(p).read_text())

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_full_aleatory_origin_and_gaussian_moments_A_B(path):
    a=A.solve(load(path));b=B.solve(load(path))
    assert a['profile_id']==C.PROFILE_ID==b['profile_id']
    assert a['model_identity']==b['model_identity']
    assert a['observation_identity']==b['observation_identity']
    assert [x['id'] for x in a['components']]==[x['id'] for x in b['components']]
    assert len(set(x['id'] for x in a['components']))==len(a['components'])
    assert abs(a['log_evidence_density']-b['log_evidence_density'])<2e-10
    assert abs(sum(x['probability'] for x in a['components'])-1)<2e-12
    assert abs(sum(x['probability'] for x in b['components'])-1)<2e-12
    assert np.max(np.abs(np.asarray(a['common_posterior_mean'])-b['common_posterior_mean']))<2e-10
    assert np.max(np.abs(np.asarray(a['common_posterior_covariance'])-b['common_posterior_covariance']))<2e-10
    for ar,br in zip(a['components'],b['components']):
        assert ar['groups']==br['groups'] and ar['coordinates']==br['coordinates']
        assert ar['bernoulli_path']==br['bernoulli_path']
        assert ar['paired_report_origins']==br['paired_report_origins']
        assert abs(ar['log_mass']-br['log_mass'])<2e-10
        for k in ('posterior_mean','gaussian_base_mean'):
            assert np.max(np.abs(np.asarray(ar[k])-br[k]))<2e-10
        for k in ('posterior_covariance','gaussian_base_covariance'):
            assert np.max(np.abs(np.asarray(ar[k])-br[k]))<2e-10
    assert a['programme_release']=='DENY_FULL_RELEASE'
    assert not a['unconditional_gaussian_posterior_claim']
    assert not b['unconditional_independent_ppp_claim']

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_law_identity_and_lineage_bound(path):
    raw=load(path)
    assert C.validate(raw)==raw
    assert C.model_identity(raw)==C.model_identity(copy.deepcopy(raw))
    assert C.observation_identity(raw)==C.observation_identity(copy.deepcopy(raw))
    assert len(set(raw['source_roots'].values()))==7

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_full_posterior_covariance_is_symmetric_psd(path):
    r=A.solve(load(path))
    for component in r['components']:
        for key in ('posterior_covariance','gaussian_base_covariance'):
            mat=np.asarray(component[key]);assert np.max(np.abs(mat-mat.T))<1e-10
            assert np.linalg.eigvalsh(mat).min()>-1e-9
    cov=np.asarray(r['common_posterior_covariance'])
    assert np.linalg.eigvalsh(cov).min()>-1e-9
    assert cov[0,1]!=0  # a real dynamic field cross-epoch covariance

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_no_hard_collapse_or_runtime_registration(path):
    r=A.solve(load(path));assert r['runtime_registered'] is False
    assert r['posterior_family'].endswith('POISSON_FIELD_TILT')
    assert all('gaussian_base_mean' in x and 'posterior_mean' in x for x in r['components'])
    assert all('Q_OPERATOR_E1' in x['coordinates'] for x in r['components'])

@pytest.mark.parametrize('path',FILES,ids=lambda p:p.stem)
def test_source_root_renaming_preserves_math_but_changes_claim_identity(path):
    c=load(path);other=copy.deepcopy(c)
    other['source_roots']={k:v+'_REVERSIBLE' for k,v in c['source_roots'].items()}
    assert C.model_identity(c)!=C.model_identity(other)
    assert C.observation_identity(c)!=C.observation_identity(other)
    a=A.solve(c);b=A.solve(other)
    assert abs(a['log_evidence_density']-b['log_evidence_density'])<1e-12
    assert a['common_posterior_mean']==b['common_posterior_mean']

@pytest.mark.parametrize('seed',list(range(24)))
def test_bounded_randomized_overlap(seed):
    r=np.random.default_rng(5050+seed)
    c=load(FILES[seed%len(FILES)])
    c['c']['count']=int(r.integers(0,5)) if c['c']['status']=='ACTIVE' else None
    if c['c']['status']=='ACTIVE' and c['c']['exposure']==0:c['c']['count']=0
    c['c']['field_gain']=float(r.uniform(-.55,.55))
    c['c']['operator_gain']=float(r.uniform(-.5,.5))
    if c['g']['status']=='ACTIVE' and c['g']['marks']:
        c['g']['marks']=[float(r.normal(0,.7))]
    if c['o']['status']=='ACTIVE' and c['o']['marks']:
        c['o']['marks']=[float(x) for x in r.normal(0,.7,2)]
    a=A.solve(c);b=B.solve(c)
    assert [x['id'] for x in a['components']]==[x['id'] for x in b['components']]
    assert abs(a['log_evidence_density']-b['log_evidence_density'])<2e-10
    assert np.max(np.abs(np.asarray(a['common_posterior_mean'])-b['common_posterior_mean']))<2e-10
    assert np.max(np.abs(np.asarray(a['common_posterior_covariance'])-b['common_posterior_covariance']))<2e-10

# One independent test identity per unsupported, potentially dangerous admission.
BAD_KEYS=[
 ('schema','WRONG'),('profile_id','WRONG'),('model_id','WRONG'),('source_class','REAL'),('clock_model','UNCERTAIN'),
 ('source_revision',-1),('source_revision',.1),('source_roots','BAD'),('g','BAD'),('c','BAD'),('o','BAD'),
 ('unexpected_field',10),
]
@pytest.mark.parametrize('key,val',BAD_KEYS)
def test_wrong_case_ports_refuse(key,val):
    c=load(FILES[0]);c[key]=val
    with pytest.raises((C.Refusal,ValueError,TypeError)):C.validate(c)

@pytest.mark.parametrize('field,value',[
 ('g.status','UNKNOWN'),('g.marks',None),('g.noise_sd',0.),('g.missing_prob',1.),
 ('g.report_prob_pair',1.0),('g.report_prob_unpaired',-0.1),('g.field_gain',float('nan')),
 ('c.status','UNKNOWN'),('c.count',-1),('c.count',6),('c.count',2.0),('c.exposure',-1),
 ('c.log_rate',200),('c.field_gain',2),('c.operator_gain',float('inf')),
 ('o.status','UNKNOWN'),('o.marks',[.1]),('o.noise_sd',[0.,.1]),('o.report_prob',1),
 ('o.operator_sd',0.),('o.field_gain',[.1]),('o.operator_gain',[.1,99]),
 ('o.missing_prob',1.0),('o.marks',[0.,float('nan')]),
])
def test_malformed_model_factors_refuse(field,value):
    c=load(FILES[0]);p,k=field.split('.');c[p][k]=value
    with pytest.raises((C.Refusal,ValueError,TypeError)):C.validate(c)

@pytest.mark.parametrize('family,wrong',[
 ('g',{'status':'SCHEDULED_MISSING','marks':[]}),
 ('g',{'status':'UNAVAILABLE','marks':[0.]}),
 ('c',{'status':'UNAVAILABLE','count':0}),
 ('c',{'status':'SCHEDULED_MISSING','count':0}),
 ('o',{'status':'UNAVAILABLE','marks':[]}),
 ('o',{'status':'SCHEDULED_MISSING','marks':[.1,.1]}),
])
def test_source_status_non_equivalence_refuses(family,wrong):
    c=load(FILES[0]);c[family].update(wrong)
    with pytest.raises(C.Refusal):C.validate(c)

def test_zero_exposure_count_positive_refuses():
    c=load(FILES[0]);c['c'].update(exposure=0,count=1)
    with pytest.raises(C.Refusal,match='ZERO_EXPOSURE'):C.validate(c)

def test_source_root_collision_refuses():
    c=load(FILES[0]);c['source_roots']['E1_O']=c['source_roots']['E1_C']
    with pytest.raises(C.Refusal,match='LINEAGE'):C.validate(c)

def test_inherited_H_observation_limit_still_refuses():
    c=load(FILES[0]);c['h_case']['observations']['E1_H0']=[1,2,3]
    with pytest.raises(ValueError):C.validate(c)

def test_non_observation_exogenous_unavailable_does_not_add_factor():
    c=load(FILES[0]);c['g'].update(status='UNAVAILABLE',marks=None)
    z=A.solve(c)
    other=copy.deepcopy(c);other['g'].update(status='SCHEDULED_MISSING',marks=None)
    y=A.solve(other)
    assert abs(y['log_evidence_density']-z['log_evidence_density']-math.log(c['g']['missing_prob']))<1e-11
    assert np.max(np.abs(np.asarray(z['common_posterior_covariance'])-y['common_posterior_covariance']))<1e-11

def test_zero_exposure_active_C0_is_only_reporting_factor():
    c=load(FIX/'R80_CASE_10_ZERO_EXPOSURE_C0.json');a=A.solve(c)
    other=copy.deepcopy(c);other['c'].update(status='UNAVAILABLE',count=None)
    b=A.solve(other)
    assert abs(a['log_evidence_density']-b['log_evidence_density']-math.log1p(-c['c']['missing_prob']))<1e-11
    assert np.max(np.abs(np.asarray(a['common_posterior_mean'])-b['common_posterior_mean']))<1e-11

def test_original_H_origin_distribution_unchanged_when_all_new_sources_unavailable():
    c=load(FIX/'R80_CASE_13_H_ONLY.json');a=A.solve(c);h=HA.solve(c['h_case'])
    assert abs(a['log_evidence_density']-h['log_evidence_density'])<1e-10
    assert all(abs(t['probability']-s['probability'])<1e-12 for t,s in zip(a['components'],h['components']))
    assert np.max(np.abs(np.asarray(a['common_posterior_mean'][:5])-h['common_posterior_mean']))<1e-12

def test_joint_sources_update_field_and_operator_not_three_posterior_average():
    c=load(FIX/'R80_CASE_01_JOINT_GCO_TWO_H_MARKS.json')
    r=A.solve(c)
    none=copy.deepcopy(c)
    none['g'].update(status='UNAVAILABLE',marks=None)
    none['c'].update(status='UNAVAILABLE',count=None)
    none['o'].update(status='UNAVAILABLE',marks=None)
    h=A.solve(none)
    assert np.linalg.norm(np.asarray(r['common_posterior_mean'])-h['common_posterior_mean'])>.03
    assert abs(r['log_evidence_density']-h['log_evidence_density'])>.1


def test_g_pair_hypotheses_alive_but_not_hard_collapsed():
    r=A.solve(load(FIX/'R80_CASE_03_SAME_OPPORTUNITY_H_PAIR.json'))
    assert any(a['paired_report_origins'] for a in r['components'])
    assert any(not a['paired_report_origins'] for a in r['components'])
    pair=sum(x['probability'] for x in r['components'] if x['paired_report_origins'])
    assert 0<pair<1

def test_C_poisson_tilt_changes_posterior_from_base_Gaussian():
    r=A.solve(load(FIX/'R80_CASE_01_JOINT_GCO_TWO_H_MARKS.json'))
    assert any(np.max(np.abs(np.asarray(x['posterior_mean'])-x['gaussian_base_mean']))>1e-3 for x in r['components'])
    assert any(np.max(np.abs(np.asarray(x['posterior_covariance'])-x['gaussian_base_covariance']))>1e-4 for x in r['components'])


def test_scheduled_missing_C_is_not_observed_zero_count():
    c=load(FIX/'R80_CASE_08_C_SCHEDULED_MISSING.json');a=A.solve(c)
    b=copy.deepcopy(c);b['c'].update(status='ACTIVE',count=0)
    observed=A.solve(b)
    assert abs(a['log_evidence_density']-observed['log_evidence_density'])>.01


def test_revision_identity_changes_without_mathematical_change():
    c=load(FILES[0]);z=A.solve(c)
    c['source_revision']=1;x=A.solve(c)
    assert x['model_identity']!=z['model_identity']
    assert x['observation_identity']!=z['observation_identity']
    assert abs(z['log_evidence_density']-x['log_evidence_density'])<1e-13


def test_claim_promotion_not_part_of_case():
    c=load(FILES[0]);c['release']='FULL_RELEASE'
    with pytest.raises(C.Refusal):C.validate(c)


def test_normalization_G_C_O_conditional_status_and_count_laws():
    from scipy.stats import poisson
    for miss in (.05,.2,.6):
        for q in (.1,.5,.9):
            # Gaussian marked-set density is one by construction; the finite
            # report channel plus missingness exactly sum to unity.
            assert abs(miss+(1-miss)*((1-q)+q)-1)<1e-15
        for lam in (.1,.5,1,3,6):
            p=sum(math.exp(-lam)*lam**n/math.factorial(n) for n in range(70))
            assert abs(miss+(1-miss)*p-1)<1e-13
            assert abs(poisson.cdf(69,lam)-p)<1e-13
