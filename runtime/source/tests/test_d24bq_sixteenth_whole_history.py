"""D24BQ scoped original whole-history/controlled-native-no-go tests."""
from pathlib import Path
from fractions import Fraction as F
from copy import deepcopy
from hashlib import sha256
import json
import pytest
from ffbbp.d24bq_controlled_whole_history import CASES,PINS,HISTORY,SCHEMA,TV,certify,parent_certificate,dump,Refusal
from tools.verify_d24bq_independent import verify,Reject
from ffbbp.d24bk_parent_grid import axis_cell
R=Path(__file__).resolve().parents[1]
E=R/'evidence/d24bq_sixteenth_history'
CASES=tuple(CASES)
@pytest.fixture(scope='module')
def certs():return {c:json.loads((E/(c+'.D24BQ_CERT.json')).read_bytes()) for c in CASES}
@pytest.fixture(scope='module')
def reviews():return {c:json.loads((E/(c+'.D24BQ_INDEPENDENT_REVIEW.json')).read_bytes()) for c in CASES}
@pytest.fixture(scope='module')
def summary():return json.loads((E/'D24BQ_SCOPED_SUMMARY.json').read_bytes())
@pytest.fixture(scope='module')
def gate():return json.loads((E/'D24BQ_NATIVE_NUMERIC_GATE.json').read_bytes())
@pytest.mark.parametrize('case',CASES)
def test_cert_reproducible(case,certs):assert certify(R,case)==certs[case]
@pytest.mark.parametrize('case',CASES)
def test_independent_reproducible(case,reviews):assert verify(R,E/(case+'.D24BQ_CERT.json'),case)==reviews[case]
@pytest.mark.parametrize('case',CASES)
def test_positive_denominator(case,certs):
 c=certs[case];assert 0<F(c['common_evidence_floor_exact'])<=F(c['common_evidence_upper_exact'])
@pytest.mark.parametrize('case',CASES)
def test_strictly_tighter(case,certs):
 c=certs[case];assert F(c['new_count_TV_upper_exact'])<F(c['old_count_TV_upper_exact'])
@pytest.mark.parametrize('case',CASES)
def test_comparator_unchanged(case,certs):
 c=certs[case];p=parent_certificate(R,case,'BL');assert c['q2_count_comparator_exact']==p['original_count_comparator_exact'];assert sum(map(F,c['q2_count_comparator_exact']))==1
@pytest.mark.parametrize('case',CASES)
def test_only_one_original_history_changed(case,certs):
 c=certs[case];o=parent_certificate(R,case,'BL')['source_history_intervals'];n=c['ten_history_intervals'];assert len(n)==10
 assert sum(a!=b for a,b in zip(o,n))==1
 assert [a['terminal_count'] for a in o]==[a['terminal_count'] for a in n]
@pytest.mark.parametrize('case',CASES)
def test_source_history_and_grid(case,certs):
 c=certs[case];assert c['history']==HISTORY and c['parent_grid']==16 and c['child_halves_per_axis']==2
 assert c['source_conditional_details']['grid_n']==16
@pytest.mark.parametrize('case',CASES)
def test_four_field_pairs(case,certs):
 pairs=certs[case]['source_conditional_details']['field_pairs'];assert set(pairs)=={'0,0','0,1','1,0','1,1'}
 assert all(0<F(x['lo'])<=F(x['hi']) for x in pairs.values())
@pytest.mark.parametrize('case',CASES)
def test_beta_normalization(case,certs):
 s=certs[case]['source_conditional_details'];assert 0<F(s['beta_only_sum_lower'])<=1<=F(s['beta_only_sum_upper'])
@pytest.mark.parametrize('case',CASES)
def test_intersection(case,certs):
 c=certs[case];old=list(map(F,c['old_source_history_interval']));now=[F(c['source_conditional_details'][k]) for k in ('lower_exact','upper_exact')]
 assert list(map(F,c['intersection']))==[max(old[0],now[0]),min(old[1],now[1])]
@pytest.mark.parametrize('case',CASES)
def test_native_gate_false(case,certs,gate):
 c=certs[case];assert c['numerical_native_observed_history_gate']==gate['native_numeric_acceptance']=='NUMERIC_INCONCLUSIVE'
 assert c['source_native_IEEE_libm_SciPy_uniform_rounding_certified'] is False
 assert c['controlled_reference_evaluator_connected_as_native_numerical_accuracy_proof'] is False
 assert gate['cases'][case]['controlled_reference_samples_not_extrapolated']==10
@pytest.mark.parametrize('case',CASES)
def test_no_stronger_science(case,certs):
 c=certs[case]
 for k in ('full_continuous_vs_atomic_W_TV_small_proved','one_percent_or_high_fidelity_accuracy_proved','real_source_rights_clock_trust_or_operational_authority','github_lean_or_publication_used'):
  assert c[k] is False
 assert c['original_B001_B068_new_full_acceptances']==0
@pytest.mark.parametrize('case',CASES)
def test_parent_bytes_pinned(case,certs):
 assert certs[case]['parent_sha256']==PINS[case]
 for tag,d,f in (('BL','d24bl_full_history','D24BL_CERT'),('BP','d24bp_controlled_beta','D24BP_CERT'),('BK','d24bk_grid','D24BK_CERT')):
  p=R/'evidence'/d/(case+'.'+f+'.json');assert sha256(p.read_bytes()).hexdigest()==PINS[case][tag]
@pytest.mark.parametrize('case',CASES)
def test_independent_1024_vertices(case,certs,reviews):
 assert reviews[case]['independent_all_1024_posterior_vertices_checked']==1024
 assert reviews[case]['new_source_conditional_count_TV_upper_exact']==certs[case]['new_count_TV_upper_exact']
 assert reviews[case]['native_integration_gate']=='NUMERIC_INCONCLUSIVE'
@pytest.mark.parametrize('case',CASES)
def test_case_premises(case,certs):
 c=certs[case];assert c['schema']==SCHEMA and c['classification']=='PRIVATE' and c['claim']=='SOFT_ONLY'
 assert c['active_count']==2 and c['active_endpoint']=='UPPER'
 assert c['source_factor_interval_premises_inherited'] is True
@pytest.mark.parametrize('axis',[0,1])
@pytest.mark.parametrize('i',[0,1,3,7,8,11,14,15])
def test_sixteenth_mass_positive(axis,i):
 cells=[axis_cell(axis,16,i,j) for j in (0,1)]
 assert cells[0]['parent']==cells[1]['parent']
 assert all(0<F(c['integrated_joint'][0])<=F(c['integrated_joint'][1]) for c in cells)
@pytest.mark.parametrize('case',CASES)
def test_unknown_case_refuses(case):
 with pytest.raises((Refusal,ValueError)):certify(R,case+'_fake')
@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('key,value',[
 ('source_native_IEEE_libm_SciPy_uniform_rounding_certified',True),
 ('numerical_native_observed_history_gate','PASS'),
 ('parent_grid',8),
 ('case','forged'),
 ('original_B001_B068_new_full_acceptances',1),
 ('one_percent_or_high_fidelity_accuracy_proved',True),
])
def test_forged_claim_refuses(tmp_path,case,key,value,certs):
 c=deepcopy(certs[case]);c[key]=value;p=tmp_path/'bad.json';dump(p,c)
 with pytest.raises(Reject):verify(R,p,case)
@pytest.mark.parametrize('case',CASES)
def test_other_history_tamper_refused(tmp_path,case,certs):
 c=deepcopy(certs[case]);r=next(x for x in c['ten_history_intervals'] if x['history']!=HISTORY);r['upper_exact']=str(F(r['upper_exact'])*2)
 p=tmp_path/'other.json';dump(p,c)
 with pytest.raises(Reject):verify(R,p,case)
@pytest.mark.parametrize('case',CASES)
def test_fake_tv_refused(tmp_path,case,certs):
 c=deepcopy(certs[case]);c['new_count_TV_upper_exact']='0';p=tmp_path/'tv.json';dump(p,c)
 with pytest.raises(Reject):verify(R,p,case)
@pytest.mark.parametrize('case',CASES)
def test_digest_summary(case,summary):
 s=summary['cases'][case]
 assert s['producer_certificate_sha256']==sha256((E/(case+'.D24BQ_CERT.json')).read_bytes()).hexdigest()
 assert s['reviewer_sha256']==sha256((E/(case+'.D24BQ_INDEPENDENT_REVIEW.json')).read_bytes()).hexdigest()
 assert s['count_history_vertices_reviewed']==1024
@pytest.mark.parametrize('case',CASES)
def test_no_group_renorm(case,certs):
 d=certs[case]['source_conditional_details'];assert d['source_group_coefficients_not_renormalized'] is True
 assert d['source_emission_includes_original_shared_nuisance'] is True
@pytest.mark.parametrize('case',CASES)
def test_native_history_not_inferred_from_pointwise(case,gate):
 assert gate['original_observed_2epoch_native_integral_certified'] is False
 assert gate['native_exp_log_lgamma_log1p_gaussian_spatial_Janossy_rounding_uniformly_bounded'] is False
 assert gate['cases'][case]['native_numeric_gate']=='NUMERIC_INCONCLUSIVE'
