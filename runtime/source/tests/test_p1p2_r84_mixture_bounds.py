"""R8.4 bounded downstream whole-mixture interval tests; not upstream certification."""
import copy,json,math,random
from fractions import Fraction as Q
from pathlib import Path
import pytest
from ffbbp_research_reference import p1p2_r84_mixture_bounds as I

ROOT=Path(__file__).resolve().parents[1]/'research_cases'
CASE=ROOT/'R84_R80_CASE_02_THREE_ORIGINS_CONDITIONAL_UPSTREAM.json'
B=ROOT/'R84_R80_CASE_02_B_POINT_COMPARISON_ONLY.json'
def fixture():return json.loads(CASE.read_text())
def result():return I.propagate(fixture(),maximum_width=.01)
def inside(d,v):
 lo,hi=Q(int(d['lower']),int(d['scale'])),Q(int(d['upper']),int(d['scale']))
 return lo<=Q.from_float(float(v))<=hi

def test_full_three_origin_fixture_source_schema():
 x=fixture();r=result()
 assert len(x['components'])==r['component_count']==3
 assert r['common_coordinates']==['F0','F1','Z','B0','B1','Q_OPERATOR_E1']
 assert len(set(x['components'][k]['id'] for k in range(3)))==3
 assert r['qualification']=='CONDITIONAL_DOWNSTREAM_BOUNDS_ONLY'
 assert r['complete_hgco_error_certified'] is False
 assert r['upstream_gaussian_conditioning_certified'] is False
 assert r['upstream_origin_mass_certified'] is False
 assert r['production_authorized'] is False and r['programme_release']=='DENY_FULL_RELEASE'

def test_r80_binary64_evidence_covered_conditional():
 b=json.loads(B.read_text());r=result()
 assert inside(r['evidence_density'],b['evidence_density'])

@pytest.mark.parametrize('coordinate',range(6))
def test_r80_b_common_mean_covered(coordinate):
 b=json.loads(B.read_text());r=result()
 assert inside(r['common_posterior_mean'][coordinate],b['common_posterior_mean'][coordinate])

@pytest.mark.parametrize('i,j',[(i,j) for i in range(6) for j in range(6)])
def test_r80_b_full_covariance_entry_covered(i,j):
 b=json.loads(B.read_text());r=result()
 assert inside(r['common_posterior_covariance'][i][j],b['common_posterior_covariance'][i][j])

@pytest.mark.parametrize('index',range(3))
def test_r80_b_origin_probability_covered(index):
 b=json.loads(B.read_text());r=result();row=r['components'][index]
 assert inside(row['posterior_probability'],b['component_probability'][row['id']])

@pytest.mark.parametrize('i,j',[(i,j) for i in range(3) for j in range(6)])
def test_r80_b_component_common_mean_covered(i,j):
 b=json.loads(B.read_text());r=result();row=r['components'][i]
 assert inside(row['common_mean'][j],b['component_common_means'][row['id']][j])

def test_exact_integer_interval_arithmetic():
 a=I.I.bounds('-2/7','3/7');b=I.I.bounds('5/11','7/11')
 for c in [a+b,a-b,a*b,a/b]:assert c.l<=c.u
 v=I.I.x(2)/I.I.x(3)
 assert Q(v.l,I.S)<=Q(2,3)<=Q(v.u,I.S)
 v=I.I.x(2).sqrt()
 assert Q(v.l,I.S)**2<=2<=Q(v.u,I.S)**2
 assert I.I.bounds('-1/100','-1/100').u<0

def test_mixture_has_true_between_origin_dispersion():
 # Deterministically shift F0 only, leaving the R8.3 C projection unchanged.
 # The resulting mixture variance exceeds the weighted component variance.
 x=fixture();x['components']=copy.deepcopy(x['components'][:2])
 for row,shift in zip(x['components'],[-.4,.4]):
  e=row['mean_base'][0];lo,hi=Q(e['lo']),Q(e['hi'])
  s=Q.from_float(shift);e['lo']=str(lo+s);e['hi']=str(hi+s)
 r=I.propagate(x,maximum_width=.01)
 assert r['component_count']==2
 assert r['common_posterior_covariance'][0][0]['mid']>0.50

def test_wider_input_budget_widens_output():
 x=fixture();r=I.propagate(x,maximum_width=.01)
 for row in x['components']:
  for f in row['mean_base']:
   f['lo']=str(Q(f['lo'])-Q('1/100000000'));f['hi']=str(Q(f['hi'])+Q('1/100000000'))
 newer=I.propagate(x,maximum_width=.01)
 assert newer['common_posterior_mean'][1]['width']>r['common_posterior_mean'][1]['width']

@pytest.mark.parametrize('field,wrong',[
 ('provenance','UPSTREAM_FULLY_CERTIFIED'),('parent_profile','UNKNOWN_PROFILE'),
 ('source_case_sha256','BAD'),('schema','WRONG_SCHEMA')])
def test_provenance_refusal(field,wrong):
 x=fixture();x[field]=wrong
 with pytest.raises(I.Refusal):I.propagate(x,maximum_width=.01)

@pytest.mark.parametrize('mutator',[
 lambda x:x['components'].append(copy.deepcopy(x['components'][0])),
 lambda x:x['components'].clear(),
 lambda x:x['components'][0]['precount_mass'].update(lo='-1'),
 lambda x:x['components'][0]['mean_base'][0].update(lo='NaN'),
 lambda x:x['components'][0]['covariance_base'][0][0].update(lo='-5'),
 lambda x:x['r83_certificate'].update(whole_hgco_posterior_certified=True),
 lambda x:x['r83_certificate'].update(scope='FULL_HGCO_PAPER_CERTIFIED'),
 lambda x:x['r83_certificate'].update(count=9),
 lambda x:x['r83_certificate']['moments']['0'].update(lo='-1'),
 lambda x:x.update(common_coordinates=['WRONG']*6),
 lambda x:x['count_coefficients'].update(F1='nan'),
 lambda x:x['components'][0]['coordinates'].insert(0,'INVALID'),
])
def test_semantic_and_input_refusals(mutator):
 x=fixture();mutator(x)
 with pytest.raises((I.Refusal,ValueError,ZeroDivisionError,OverflowError)):I.propagate(x,maximum_width=.01)

def test_strict_width_gate_refuses():
 with pytest.raises(I.Refusal,match='WIDTH_GATE'):
  I.propagate(fixture(),maximum_width=1e-10)

def test_positive_scalar_evidence_requires_r83_m0():
 x=fixture();x['r83_certificate']['moments']['0']['lo']='-100'
 with pytest.raises(I.Refusal):I.propagate(x,maximum_width=.01)

def test_scalar_error_radius_is_not_enclosed_only_at_center():
 x=fixture();x['components'][0]['mean_base'][1]['lo']=str(Q(x['components'][0]['mean_base'][1]['lo'])-Q('1/10000'))
 with pytest.raises(I.Refusal):I.propagate(x,maximum_width=.000001)

def test_cannot_assert_full_certification_from_interval_propagation():
 result_=result()
 for field in ('upstream_gaussian_conditioning_certified','upstream_origin_mass_certified','complete_hgco_error_certified','real_sensor_calibration_certified','production_authorized'):
  assert result_[field] is False


def test_rejects_indefinite_upstream_gaussian_with_positive_diagonal():
 x=fixture();z=x['components'][0]['covariance_base'];
 # Nominal diag remains >0 but the off-diagonal violates SPD.
 z[0][1]={'lo':'1','hi':'1'};z[1][0]={'lo':'1','hi':'1'}
 with pytest.raises(I.Refusal,match='SPD_NOT_PROVEN'):
  I.propagate(x,maximum_width=.01)

def test_rejects_asymmetric_enclosure():
 x=fixture();x['components'][0]['covariance_base'][1][0]={'lo':'0','hi':'0'}
 with pytest.raises(I.Refusal,match='ASYMMETRIC_DISJOINT'):
  I.propagate(x,maximum_width=.01)

def test_refuses_when_upstream_mass_origin_unbounded():
 x=fixture();x['components'][0]['precount_mass']={'lo':'0','hi':'1'}
 with pytest.raises(I.Refusal,match='PRECOUNT_MASS'):
  I.propagate(x,maximum_width=.01)

def test_refuses_uncertain_projected_zero_variance():
 x=fixture();x['count_coefficients']={'F1':0,'Z':0,'Q_OPERATOR_E1':0}
 with pytest.raises(I.Refusal,match='PROJECTION'):
  I.propagate(x,maximum_width=.01)

@pytest.mark.parametrize('j',range(6))
def test_mixture_mean_interval_order(j):
 r=result()['common_posterior_mean'][j]
 assert int(r['lower'])<=int(r['upper'])

@pytest.mark.parametrize('i',range(6))
def test_mixture_variance_strictly_positive(i):
 r=result()['common_posterior_covariance'][i][i]
 assert int(r['lower'])>0

def test_posterior_component_probability_sum_outer_contains_one():
 r=result();v=I.I.x(0)
 for c in r['components']:
  e=c['posterior_probability']
  v+=I.I(int(e['lower']),int(e['upper']))
 assert v.l<=I.S<=v.u

def test_conservatism_in_lipschitz_with_larger_projection_radius():
 x=fixture();r=result()
 for c in x['components']:
  for j in (1,2,-1):
   q=c['mean_base'][j]
   q['lo']=str(Q(q['lo'])-Q('1/1000000000'))
   q['hi']=str(Q(q['hi'])+Q('1/1000000000'))
 h=I.propagate(x,maximum_width=.01)
 assert h['evidence_density']['width']>=r['evidence_density']['width']
