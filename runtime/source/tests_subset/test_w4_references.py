import copy,math
import numpy as np
import pytest
from ffbbp_research_reference import w4_count_family as C,w4_operator_family as O

def test_C_normalized_probability_count_and_selection():
 for lam in (.0001,.05,1,3,10):
  assert abs(C.analytic_count_normalization(lam)-1)<1e-14

def test_C_exact_two_epoch_complete_latent_state_and_independent_oracle():
 evid=[]
 for mode in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
  case=C.frozen(mode)
  report,j=C.forward(case)
  ev,o=C.independent_oracle(case)
  assert len(j)==16 and abs(sum(j.values())-1)<1e-12
  assert abs(ev-report['evidence'])<1e-14
  assert max(abs(j[k]-o[k]) for k in j)<3e-14
  assert report['family']=='C' and report['no_entity_labels_or_tracker_PGF']
  assert report['physical_epochs']==2 and report['physical_transitions']==1
  evid.append(ev)
 assert len(set(round(e,14) for e in evid))==3

def test_C_rejects_missing_zero_alias_and_duplicate_sources():
 x=C.frozen();x['epochs'][1]['opportunities'][1]['count']=0
 x['source_sha256']=C.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(C.Refusal):C.forward(x)
 x=C.frozen('ACTIVE');x['epochs'][1]['opportunities'][1]['source_id']='raw-count-B0'
 x['source_sha256']=C.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(C.Refusal):C.forward(x)

def test_O_gaussian_conditional_evidence_and_normalized_operator():
 assert O.prior_and_likelihood_normalized()
 ev=[]
 for mode in ('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE'):
  result=O.posterior(O.build(mode));mu,P,ref=O.independent_precision_oracle(O.build(mode))
  np.testing.assert_allclose(result['posterior_mean'],mu,rtol=0,atol=3e-15)
  np.testing.assert_allclose(result['posterior_covariance'],P,rtol=0,atol=3e-15)
  assert abs(result['marginal_evidence_density']-ref)<2e-15
  assert np.linalg.eigvalsh(np.array(result['posterior_covariance'])).min()>0
  assert result['family']=='O' and result['shared_sensor_nuisance_integrated_jointly']
  ev.append(ref)
 assert len(set(round(e,14) for e in ev))==3

def test_O_refuses_invalid_calibration_time_source_and_report():
 x=O.build('ACTIVE');x['opportunities'][0]['reading']=float('nan')
 with pytest.raises(O.Refusal):O.posterior(x)
 x=O.build('UNAVAILABLE');x['opportunities'][1]['reading']=0
 x['source_sha256']=O.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(O.Refusal):O.posterior(x)
 x=O.build();x['opportunities'][1]['raw_origin_id']='raw-OA'
 x['source_sha256']=O.digest({k:v for k,v in x.items() if k!='source_sha256'})
 with pytest.raises(O.Refusal):O.posterior(x)
