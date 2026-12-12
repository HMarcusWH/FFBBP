"""Private N20 exact frozen-emission mathematics and refusal regression."""
from __future__ import annotations
import hashlib,json,math,copy
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.b017_native_emission_n20 import (
 canonical,preflight,rate_catalog,gaussian_catalog,pi_interval,overapprox_worlds,
 likelihood_interval,source_hex_key,CEILING,N19_PARENT,N15_PATH,SOURCE_FILES,
)
from ffbbp.b017_native_exp15 import w_closure
from ffbbp.b017_native_beta_gamma_n17 import MPFR
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from tools.verify_b017_n20_independent import (
 read,neg_exp_native,gauss_ref,source_catalog,worlds,CEILING as REVCAP,
)
ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n20/N20_NATIVE_SELECTED_JANOSSY_CERTIFICATE.json'
REVIEW=ROOT/'evidence/b017_n20/N20_INDEPENDENT_INTEGER_REVIEW.json'

@pytest.fixture(scope='module')
def case():
 m,p,(a,b),_ =preflight(ROOT)
 return m,p,a,b


def test_canonical_certificates_present():
 assert read(CERT)['status']=='PASS_SCOPED_ONLY'
 assert read(REVIEW)['result']=='PASS_SCOPED_ONLY'
 assert CERT.read_bytes()==canonical(json.loads(CERT.read_bytes()))


def test_parent_lock_and_scope():
 d=read(CERT);r=read(REVIEW)
 assert d['parent_N19_sha256']==r['parent_N19_sha256']==N19_PARENT
 assert d['full_original_D4_native_posterior_numeric_certified'] is False
 assert r['full_native_posterior_certified'] is False
 assert d['continuous_W_integral_error_certified'] is False
 assert d['real_world_causal_actor_privacy_or_operational_qualification'] is False


def test_complete_enumeration_and_bound():
 d=read(CERT);r=read(REVIEW)
 assert [x['cartesian_superset_states'] for x in d['positive_case_emission_records']]==[546,12962,12962]
 assert [x['independent_states'] for x in r['independent_case_results']]==[546,12962,12962]
 assert d['total_emission_signature_probes']==r['independent_full_support_probes']==26470
 assert F(d['global_emission_max_absolute_error_upper'])<REVCAP==CEILING
 assert F(r['independent_max_absolute_error_upper_exact'])<CEILING


def test_common_epoch0_and_opportunity_nonalias(case):
 m,p,a,b=case
 assert a[0].to_dict()==b[0].to_dict()
 assert a[0].status('A')=='SCHEDULED_MISSING'
 assert a[0].status('B')=='ACTIVE'
 assert a[1].status('A')=='ACTIVE'
 assert a[1].status('B')=='UNAVAILABLE'
 assert b[1].status('B')=='ACTIVE'
 assert b[1].epoch.opportunities[1].marks==((-0.25,),)


def test_complete_q2_weight_closure(case):
 m,p,a,b=case
 first,born,survive,shapes=w_closure(m)
 assert len(first)==1058 and len(born)==4 and len(survive)==16 and len(born|survive)==20
 assert len(list(overapprox_worlds(born)))==546
 assert len(list(worlds(born|survive)))==12962


def test_full_N15_rate_table_locked(case):
 m,p,a,b=case
 x=rate_catalog(ROOT,m);y=source_catalog(ROOT)
 assert len(x)==len(y)==320
 for k in x:
  assert x[k]==y[k]


def test_independent_proved_pi_and_gaussian_catalog(case):
 m,p,a,b=case
 with MPFR() as mp:
  g,records,e,pi=gaussian_catalog(m,p,mp)
 alt,_,_=gauss_ref(m,p)
 assert len(records)==len(g)==len(alt)==15
 assert 3<pi[0]<pi[1]<4
 for key,(lo,hi,native) in g.items():
  a,b=alt[key]
  assert 0<a<=hi and lo<=b
  assert abs(F.from_float(native)-lo)<F(1,10**12)

@pytest.mark.parametrize('x', ['0','1/4','3/4','1','5','16'])
def test_integer_series_exp_brackets_source_domain(x):
 value=F(x)
 lo,hi=neg_exp_native(value)
 assert 0<lo<=hi<=1
 from decimal import Decimal,localcontext
 with localcontext() as ctx:
  ctx.prec=85
  exact=(-Decimal(value.numerator)/Decimal(value.denominator)).exp()
  assert Decimal(lo.numerator)/Decimal(lo.denominator) <= exact <= Decimal(hi.numerator)/Decimal(hi.denominator)

@pytest.mark.parametrize('caseid', ['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'])
def test_original_emission_A_B_parity_smoke(caseid):
 path=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 _,m,p,epochs=admitted_case(path,caseid)
 w=next(iter(overapprox_worlds({(0.2962762880173495,0.3674909911884171)}))) if False else None
 from ffbbp.b017_native_exp15 import w_closure
 first,born,_,_=w_closure(m)
 ex=iter(overapprox_worlds(born))
 for state in (next(ex),next(ex)):
  for ep in epochs:
   A=selected_epoch_likelihood(m,state,ep,p,'A')
   B=selected_epoch_likelihood(m,state,ep,p,'B')
   assert abs(A-B)<1e-13

@pytest.mark.parametrize('label', ['EPOCH0','C06_EPOCH1','C08_EPOCH1'])
def test_frozen_native_emission_inside_new_scoped_ceiling(case,label):
 m,p,a,b=case
 first,born,survive,shapes=w_closure(m)
 with MPFR() as mp:
  g,_,_,_=gaussian_catalog(m,p,mp)
  rr=rate_catalog(ROOT,m)
  ws=born if label=='EPOCH0' else born|survive
  ep=a if label!='C08_EPOCH1' else b
  t=0 if label=='EPOCH0' else 1
  for j,state in enumerate(overapprox_worlds(ws)):
   if j>6:break
   lo,hi=likelihood_interval(mp,m,p,ep,'EPOCH0' if t==0 else 'EPOCH1',state,rr,g)
   x=F.from_float(selected_epoch_likelihood(m,state,ep[t],p,'A'))
   assert max(abs(x-lo),abs(x-hi))<CEILING


def test_json_duplicate_key_refused(tmp_path):
 p=tmp_path/'d.json';p.write_text('{"a":1,"a":2}\n')
 with pytest.raises(Refusal):read(p)


def test_json_noncanonical_refused(tmp_path):
 p=tmp_path/'d.json';p.write_text('{"a": 1}\n')
 with pytest.raises(Refusal):read(p)


def test_json_nonfinite_refused(tmp_path):
 p=tmp_path/'d.json';p.write_text('{"a":NaN}\n')
 with pytest.raises(Refusal):read(p)


def test_pi_domain_sanity():
 lo,hi=pi_interval()
 assert F(314,100)<lo<hi<F(315,100)


def test_case_sha_and_source_root_locked(case):
 m,p,a,b=case
 d=read(CERT)
 assert d['model_sha256']==m.model_digest
 assert len(d['source_sha256'])==len(SOURCE_FILES)==13
 for name,h in d['source_sha256'].items():
  assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h


def test_review_false_posterior_claim_refused(tmp_path):
 # fail-closed before the heavyweight 26,470-world recomputation
 d=read(CERT);d['full_original_D4_native_posterior_numeric_certified']=True
 p=tmp_path/'cert.json';p.write_bytes(canonical(d))
 from tools.verify_b017_n20_independent import review
 with pytest.raises(Refusal):review(ROOT,p)


def test_review_parent_forgery_refused(tmp_path):
 d=read(CERT);d['parent_N19_sha256']='0'*64
 p=tmp_path/'cert.json';p.write_bytes(canonical(d))
 from tools.verify_b017_n20_independent import review
 with pytest.raises(Refusal):review(ROOT,p)


def test_review_source_hash_forgery_refused(tmp_path):
 d=read(CERT);d['source_sha256'][N15_PATH]='f'*64
 p=tmp_path/'cert.json';p.write_bytes(canonical(d))
 from tools.verify_b017_n20_independent import review
 with pytest.raises(Refusal):review(ROOT,p)


def test_review_missing_case_refused(tmp_path):
 d=read(CERT);d['positive_case_emission_records'].pop()
 p=tmp_path/'cert.json';p.write_bytes(canonical(d))
 from tools.verify_b017_n20_independent import review
 with pytest.raises(Refusal):review(ROOT,p)


def test_missing_n15_source_refused(tmp_path):
 for name in SOURCE_FILES:
  dst=tmp_path/name;dst.parent.mkdir(parents=True,exist_ok=True)
  dst.write_bytes((ROOT/name).read_bytes())
 (tmp_path/N15_PATH).unlink()
 with pytest.raises(Refusal):preflight(tmp_path)
