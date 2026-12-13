"""Selected source C06 nonalias and full ten-history research test."""
import copy,json,math
from pathlib import Path
from fractions import Fraction as Q
import pytest
from ffbbp.common import Refusal,digest
from ffbbp.e7_e3g_d24u_likelihood_transport import _check_case_locked
from ffbbp.d24ad2_c06_direct import certify_direct_c06
from ffbbp.d24ad2_c06_direct import _c06_epoch1
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_d11_mark_catalog import recursive_tuple
ROOT=Path(__file__).resolve().parents[1]
PROTO=json.loads((ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_text())
PARENT=json.loads((ROOT/'evidence/e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json').read_text())

def test_exact_frozen_case_identity_and_status():
 c6=next(x for x in PROTO['cases'] if x['id']=='C06_B1_unavailable_unscheduled')
 assert c6['observation_digest']=='af5d71d6007346f9ab4f4fe1fc564e5098f7cfa7a99ce73a1a2ad695fba0221a'
 e=[SelectedGaussianEpoch.from_dict(x) for x in c6['epochs']]
 assert (e[0].status('A'),e[0].status('B'))==('SCHEDULED_MISSING','ACTIVE')
 assert (e[1].status('A'),e[1].status('B'))==('ACTIVE','UNAVAILABLE')
 assert not e[1].scheduled_missing_sensors

def test_direct_ten_history_source_grid1_reproduces():
 import hashlib
 target=certify_direct_c06(PROTO,PARENT,initial_grid=1,late_grid=1)
 saved=json.loads((ROOT/'evidence/w0w6_research_delta/D24AD2_C06_DIRECT_GRID1_TEN_HISTORY.json').read_text())
 assert target==saved
 assert target['total_evidence_display'][0]>0
 assert target['source_full_history_partition']==10
 assert target['new_case_q2_binary64_operation_allowance_derived'] is False

def test_revised_case_rejected_not_relabelled():
 corrupted=copy.deepcopy(PROTO)
 c6=next(x for x in corrupted['cases'] if x['id'].startswith('C06_'))
 c6['change_value']=[1,'B','scheduled_missing']
 with pytest.raises((Refusal,AssertionError,KeyError)):certify_direct_c06(corrupted,PARENT)
 corrupted=copy.deepcopy(PROTO)
 c6=next(x for x in corrupted['cases'] if x['id'].startswith('C06_'))
 c6['observation_digest']='a'*64
 with pytest.raises((Refusal,AssertionError,KeyError)):certify_direct_c06(corrupted,PARENT)

def test_C06_nuisance_empty_B_contributes_no_likelihood_factor():
 model,profile,_,_=_check_case_locked(PROTO,PARENT)
 iv=_c06_epoch1(model,profile,())
 rho=profile.shared_state_probability
 # Independently evaluate source physical empty A with the SAME nuisance mixture.
 c=float(model.observation.sensors['A']['clutter_rate']);r=profile.sensors['A'].report_empty
 p=(1-rho)*r*math.exp(-c)+(rho/2)*r*math.exp(-c*(1-profile.sensors['A'].relative_count_gain))+(rho/2)*r*math.exp(-c*(1+profile.sensors['A'].relative_count_gain))
 assert iv[0]<=Q.from_float(p)<=iv[1]
 # The alternative observed-empty B has an additional distinct zero-return factor.
 assert iv[1]<1
