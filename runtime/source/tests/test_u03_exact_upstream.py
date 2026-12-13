import copy,json,math
from fractions import Fraction as Q
from pathlib import Path
import pytest
from mpmath import iv
from ffbbp_research_reference import u03_upstream as U,u03_certify as N,u03_batch_check as B,u03_review as V
from ffbbp_research_reference import p1p2_r83_interval_count as R83
from ffbbp_research_reference import p1p2_r84_mixture_bounds as R84
ROOT=Path(__file__).resolve().parents[1]
def case(n=2):return json.loads(next((ROOT/'research_cases').glob(f'R80_CASE_{n:02d}_*')).read_text())
def qbounds(x):return Q(x.l,U.S),Q(x.u,U.S)

@pytest.mark.parametrize('x',[-20.,-8.,-2.,-0.01,0.,0.01,0.5,1.,2.,20.])
def test_exp_encloses_high_precision_independent_interval(x):
    old=iv.dps;iv.dps=85
    try:lo,hi=R83._bounds_of_iv(iv.exp(iv.mpf(x)))
    finally:iv.dps=old
    a,b=qbounds(U.exp_interval(Q.from_float(x)));assert a<=lo<=hi<=b

def test_pi_bounds_independent_interval():
    old=iv.dps;iv.dps=85
    try:lo,hi=R83._bounds_of_iv(iv.pi)
    finally:iv.dps=old
    a,b=qbounds(U.pi_interval());assert a<=lo<=hi<=b

@pytest.mark.parametrize('x',[float('nan'),float('inf'),True,'0.1',None])
def test_refuse_non_exact_inputs(x):
    with pytest.raises(ValueError):U.exp_interval(x)

@pytest.mark.parametrize('x',[-2049,2049])
def test_exponential_support(x):
    with pytest.raises(U.Refusal):U.exp_interval(x)

@pytest.mark.parametrize('n',[1,2,4,5,6,7,8,9,10,11,12,13,15])
def test_upstream_all_components_exact_batch_and_direct_mass(n):
    r=U.enclose(case(n));assert r['components']
    for row in r['components']:
        assert B.check(row)['exact_batch_equals_sequential']
        assert Q(row['precount_mass']['lo'])>0
        for x,z in zip(row['mean_base'],row['exact_mean']):assert Q(x['lo'])<=Q(z)<=Q(x['hi'])
        for i,line in enumerate(row['exact_covariance']):
            for j,z in enumerate(line):
                a=row['covariance_base'][i][j];assert Q(a['lo'])<=Q(z)<=Q(a['hi'])
                assert z==row['exact_covariance'][j][i]

@pytest.mark.parametrize('n',[3,14])
def test_origin_limit_refuses_instead_of_truncating(n):
    with pytest.raises(U.Refusal,match='NO_TRUNCATION'):U.enclose(case(n))

def test_no_backsolve_or_original_numeric_solver(monkeypatch):
    from ffbbp import p1p2_r80_ref_a as A
    from ffbbp_research_reference import p1p2_r80_oracle_b as B80
    def bad(*a,**k):raise AssertionError('forbidden upstream binary64 solve')
    monkeypatch.setattr(A,'solve',bad);monkeypatch.setattr(B80,'solve',bad)
    r=U.enclose(case());assert len(r['components'])==3

def test_exact_scalar_schur_identity():
    m,P,s,e=U.condition([Q(0)],[[Q(2)]],[Q(3)],Q(1),Q(4))
    assert s==22 and m==[Q(3,11)] and P==[[Q(4,11)]] and e==Q(1,44)

def test_nonpositive_innovation_refusal():
    with pytest.raises(U.Refusal):U.condition([Q(0)],[[Q(-1)]],[Q(1)],Q(0),Q(0))

@pytest.fixture(scope='module')
def cert():return N.certify(case())

def test_full_quantity_certificate(cert):
    assert cert['component_count']==3 and cert['upstream_origin_mass_certified'] and cert['upstream_gaussian_conditioning_certified']
    assert not cert['assumed_upstream_error_radii']
    assert cert['max_output_width']<0.001
    assert len(cert['common_posterior_covariance'])==6 and all(len(x)==6 for x in cert['common_posterior_covariance'])
    assert cert['work']['unique_scalar_certificates']==1
    assert cert['programme_release']=='DENY_FULL_RELEASE'
    assert not cert['full_density_pointwise_certified']

def test_recompute_and_exact_batch(cert):assert V.review(case(),cert)['components']==3

@pytest.mark.parametrize('field',['production_authorized','external_scientific_qualification','full_density_pointwise_certified','physical_sensor_calibration_certified','assumed_upstream_error_radii'])
def test_claim_promotion_refused(cert,field):
    r=copy.deepcopy(cert);r[field]=True
    with pytest.raises(V.Refusal):V.review(case(),r)

@pytest.mark.parametrize('which',['mass','covariance','scalar','drop_origin','source','release'])
def test_rehashed_semantic_mutations_refused(cert,which):
    r=copy.deepcopy(cert)
    if which=='mass':r['upstream']['components'][0]['precount_mass']['lo']='1'
    if which=='covariance':r['common_posterior_covariance'][0][0]['lower']='0'
    if which=='scalar':r['scalar_certificates'][0]['certificate']['moments']['0']['lo']='1'
    if which=='drop_origin':r['components'].pop()
    if which=='source':r['source_case_sha256']='0'*64
    if which=='release':r['programme_release']='PASS'
    with pytest.raises(V.Refusal):V.review(case(),r)

@pytest.mark.parametrize('n',[8,10,13])
def test_no_count_tilt_has_no_scalar_integration(n):
    r=N.certify(case(n));assert not r['scalar_certificates'] and r['work']['final_mesh_nodes']==0
    assert r['upstream_origin_mass_certified']

@pytest.mark.parametrize('gate',[0.,1.,float('nan'),0,True])
def test_width_admission(gate):
    with pytest.raises(N.Refusal):N.certify(case(),maximum_width=gate)

def test_impossible_width_refuses():
    with pytest.raises(N.Refusal,match='WIDTH_GATE'):N.certify(case(),maximum_width=1e-12)

def test_exact_batch_witness_tamper():
    r=U.enclose(case())['components'][0];r['exact_mean'][0]='100'
    with pytest.raises(B.Refusal):B.check(r)

def test_numerical_source_pins_present():
    assert len(N.PARENT_NUMERICAL_SHA)==2
    import hashlib
    for name,pin in N.PARENT_NUMERICAL_SHA.items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==pin
