"""N16 source-bound SciPy inverse-beta proof, independent checks and refusals."""
import copy,hashlib,json,os
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_beta_n16 import (produce,canonical,beta_cdf,gauss_u_brackets,MPFR,
       incomplete,PARENT_RADIUS,CHILD_RADIUS)
from tools.verify_b017_n16_independent import review

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n16/N16_BETA_INVERSION_CERTIFICATE.json'

@pytest.fixture(scope='module')
def proof():return produce(ROOT)

@pytest.fixture(scope='module')
def verified():return review(ROOT,CERT)

def test_canonical_evidence_reproduces(proof):assert canonical(proof)==CERT.read_bytes()
def test_independent_20_node_reviewer_passes(verified):
 assert verified['result']=='PASS_SCOPED_ONLY' and verified['tested_survivor_axis_nodes']==16

def test_all_axis_node_counts(proof):
 assert len(proof['rows'])==20
 assert [sum(x['kind']==kind for x in proof['rows']) for kind in ('birth','survivor')]==[4,16]

def test_parent_propagation_and_shape_rounding(proof):
 for r in proof['rows']:
  assert F(r['strict_margin'])>0
  if r['kind']=='survivor':
   a,b=r['exact_shape_interval']
   assert F(a[0])<=F.from_float(float.fromhex(r['source_beta_shape_hex'][0]))<=F(a[1])
   assert F(b[0])<=F.from_float(float.fromhex(r['source_beta_shape_hex'][1]))<=F(b[1])

def test_native_uniform_nodes_separate_from_ideal():
 bounds,source,ideal=gauss_u_brackets()
 assert any(not(lo<=F.from_float(z)<=hi) for (lo,hi),z in zip(ideal,source))
 assert all(lo<=F.from_float(z)<=hi for (lo,hi),z in zip(bounds,source))

def test_MPFR_directed_exact_square():
 with MPFR() as m:
  l,u=m.power(F(1,2),F(2))
  assert l<=F(1,4)<=u

def test_MPFR_fractional_exact_sqrt():
 with MPFR() as m:
  l,u=m.power(F(1,4),F(3,2))
  assert l<=F(1,8)<=u

def test_incomplete_and_cdf_positive():
 with MPFR() as m:
  l,u=incomplete(m,F(5,2),F(2),F(1,4))
  assert 0<l<=u
  a,b=beta_cdf(m,F(2),F(2),F(1,4))
  assert a<=F(5,32)<=b  # Beta(2,2) CDF x^2*(3-2*x)

@pytest.mark.parametrize('invalid_x,invalid_a',[(F(0),F(2)),(F(3,2),F(2)),(F(1,2),F(1)),(F(-1,3),F(3)),(F(1,4),F(22))])
def test_reject_MPFR_unsupported_power(invalid_x,invalid_a):
 with MPFR() as m,pytest.raises(Refusal):m.power(invalid_x,invalid_a)

@pytest.mark.parametrize('mutation',[
 'row_removed','row_duplicated','node_hex','uniform_node_hex','survivor_parent_hex',
 'source_shape_hex','cdf_claim','upper_radius','strengthened_claim','wrong_observation','fake_margin',
 'reordered_rows','source_sha','missing_parent_dependent_shapes'])
def test_mutated_certificate_refused(mutation,tmp_path):
 d=json.loads(CERT.read_bytes())
 if mutation=='row_removed':d['rows'].pop()
 elif mutation=='row_duplicated':d['rows'].append(d['rows'][0])
 elif mutation=='node_hex':d['rows'][0]['source_quantile_hex']='0x1.0000000000000p-1'
 elif mutation=='uniform_node_hex':d['rows'][0]['source_uniform_hex']='0x1.0000000000000p-1'
 elif mutation=='survivor_parent_hex':d['rows'][4]['source_parent_w_hex'][0]='0x1.0000000000000p-1'
 elif mutation=='source_shape_hex':d['rows'][4]['source_beta_shape_hex'][0]='0x1.0000000000000p-1'
 elif mutation=='cdf_claim':d['rows'][0]['CDF_at_lower_upper']='1'
 elif mutation=='upper_radius':d['rows'][0]['true_x_upper']=d['rows'][0]['true_x_lower']
 elif mutation=='strengthened_claim':d['native_entire_indexed_posterior_numeric_error_certified']=True
 elif mutation=='wrong_observation':d['case_observation_sha256']['C08_B1_shift_minus025']='0'*64
 elif mutation=='fake_margin':d['rows'][4]['strict_margin']='999/1000'
 elif mutation=='reordered_rows':d['rows'][0],d['rows'][1]=d['rows'][1],d['rows'][0]
 elif mutation=='source_sha':d['source_lock_sha256']['ffbbp/continuous_influence.py']='0'*64
 elif mutation=='missing_parent_dependent_shapes':del d['rows'][4]['exact_shape_interval']
 file=tmp_path/'mutated.json';file.write_bytes(canonical(d))
 with pytest.raises(Refusal):review(ROOT,file)

def test_noncanonical_extra_space_refused(tmp_path):
 file=tmp_path/'bad.json';file.write_bytes(CERT.read_bytes()+b' ')
 with pytest.raises(Refusal):review(ROOT,file)

def test_duplicate_JSON_member_refused(tmp_path):
 raw=CERT.read_bytes().replace(b'"claim":"SOFT_ONLY",',b'"claim":"SOFT_ONLY","claim":"OPERATIONAL",',1)
 file=tmp_path/'bad.json';file.write_bytes(raw)
 with pytest.raises(Refusal):review(ROOT,file)
