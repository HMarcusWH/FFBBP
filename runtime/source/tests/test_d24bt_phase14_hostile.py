"""Fail-closed tests for Phase14 claimed mathematical result and source contracts."""
from pathlib import Path
import copy,json,pytest
from tools.verify_d24bt_phase14_independent import review

ROOT=Path(__file__).resolve().parents[1]
CASE='C06_B1_unavailable_unscheduled'
CERT=ROOT/'evidence/d24bt_phase14'/f'{CASE}.D24BT_PHASE14_CERT.json'

@pytest.mark.parametrize('attack',[
  'full_native_claim','parent_case_spoof','inflate_bound','delete_history',
  'history_mass_tamper','field_sum_tamper','forged_source_realizability',
  'premature_operational','forge_task_acceptance','false_endpoint',
  'drop_field_pair','bad_beta_prior','wrong_original_SHA',
])
def test_adversarial_certificate_modification_refused(tmp_path,attack):
    x=json.loads(CERT.read_text())
    if attack=='full_native_claim':x['full_native_fsum_lgamma_exp_log1p_gaussian_betaincinv_certificate']=True
    elif attack=='parent_case_spoof':x['case']='C08_B1_shift_minus025'
    elif attack=='inflate_bound':x['new_count_TV_upper_exact']='0'
    elif attack=='delete_history':x['ten_history_mass_intervals_exact'].pop()
    elif attack=='history_mass_tamper':x['ten_history_mass_intervals_exact'][4]=['1/5','1/4']
    elif attack=='field_sum_tamper':x['source_octant_integral']['fields']['0,0'][0]='1/100'
    elif attack=='forged_source_realizability':x['original_physical_joint_correlation_of_box_extrema_proved']=True
    elif attack=='premature_operational':x['claim']='OPERATIONAL'
    elif attack=='forge_task_acceptance':x['original_B001_B068_new_full_acceptances']=68
    elif attack=='false_endpoint':x['active_count']=0
    elif attack=='drop_field_pair':x['source_octant_integral']['fields'].pop('1,1')
    elif attack=='bad_beta_prior':x['source_octant_integral']['prior_mass_lower_exact']='2'
    elif attack=='wrong_original_SHA':x['frozen_phase13_sha256']='0'*64
    out=tmp_path/'malformed.json'
    out.write_text(json.dumps(x)+'\n')
    with pytest.raises((ValueError,KeyError,TypeError)):review(out,ROOT)

def test_original_snapshot_unmodified():
    r=review(CERT,ROOT)
    assert r['status']=='PASS_SCOPED_ONLY'
