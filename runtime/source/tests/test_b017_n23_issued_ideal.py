"""N23 frozen source-defined q2 transport, scope, and tamper refusals."""
from __future__ import annotations
import hashlib,json,math,shutil
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_n23_issued_ideal import canonical,produce,ETA,preflight,validate_model,SOURCE_LOCK
from tools.verify_b017_n23_independent import review,read_canonical

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n23/N23_SOURCE_ISSUED_TO_IDEAL_Q2_CERTIFICATE.json'

def forged(tmp_path,change):
 c=read_canonical(CERT)
 change(c)
 t=tmp_path/'N23_FRAUD.json';t.write_bytes(canonical(c));return t

def test_frozen_cert_reproduces():
 d=produce(ROOT)
 assert canonical(d)==CERT.read_bytes()
 assert d['N16_birth_scalar_inverse_CDF_checks']==4
 assert d['N16_survivor_scalar_inverse_CDF_checks']==16

def test_independent_different_algorithm():
 got=review(ROOT,CERT)
 assert got['status']=='PASS_SCOPED_ONLY' and got['case_count']==2
 assert got['event_marginal_count']==8 and got['first_live_W_mean_count']==4

def test_exact_rational_q2_bounds_and_positive_denominators():
 d=read_canonical(CERT)
 assert set(d['cases'])=={'C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'}
 vals=[]
 for k,v in d['cases'].items():
  r=F(v['normalized_issued_to_ideal_q2_test_function_bound_exact'])
  assert 0<r<F(1,10**10)
  assert F(v['ideal_q2_evidence_strict_positive_floor_exact'])>0
  assert F(v['ideal_q2_first_live_denominator_strict_positive_floor_exact'])>0
  assert len(v['four_original_D4_event_marginal_bounds'])==4
  assert len(v['two_original_D4_first_live_W_mean_bounds'])==2
  for x in v['two_original_D4_first_live_W_mean_bounds'].values():
   assert F(x['native_to_ideal_inverse_q2_upper_exact'])>F(x['native_to_issued_q2_upper_exact'])+ETA
  vals.append(r)
 assert vals[1]>vals[0]

def test_parent_and_sibling_hash_locks():
 assert read_canonical(CERT)['N22_immutable_parent_sha256']=='6031d6e664cb026c07bcd114bb576339b9dd77edd49966177a78fbca026ec7fd'
 assert read_canonical(CERT)['BUILD3I3_immutable_sibling_sha256']=='df887a81008c3b8620d1a656e70670e3058ec7fcad4aac48169863d0b68204e5'
 for p,sha in SOURCE_LOCK.items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha

def test_admitted_source_cases_nonalias():
 args,m,p=validate_model(ROOT)
 assert args[0][3][1].status('B')=='UNAVAILABLE'
 assert args[1][3][1].status('B')=='ACTIVE'
 assert args[1][3][1].epoch.opportunities[1].marks==((-0.25,),)

def test_false_continuous_W_claim_rejected(tmp_path):
 f=forged(tmp_path,lambda d:d.update(continuous_Beta_vs_finite_q2_certified=True))
 with pytest.raises(Refusal):review(ROOT,f)

def test_forged_numeric_bound_rejected(tmp_path):
 def bad(d):d['cases']['C06_B1_unavailable_unscheduled']['normalized_issued_to_ideal_q2_test_function_bound_exact']='1/1000000000000000000'
 with pytest.raises(Refusal):review(ROOT,forged(tmp_path,bad))

def test_forged_first_live_W_bound_rejected(tmp_path):
 def bad(d):d['cases']['C08_B1_shift_minus025']['two_original_D4_first_live_W_mean_bounds']['0']['native_to_ideal_inverse_q2_upper_exact']='0'
 with pytest.raises(Refusal):review(ROOT,forged(tmp_path,bad))

def test_forged_evidence_floor_rejected(tmp_path):
 def bad(d):d['cases']['C06_B1_unavailable_unscheduled']['ideal_q2_evidence_strict_positive_floor_exact']='0'
 with pytest.raises(Refusal):review(ROOT,forged(tmp_path,bad))

def test_observation_identity_swap_rejected(tmp_path):
 def bad(d):
  a=d['cases']['C06_B1_unavailable_unscheduled'];b=d['cases']['C08_B1_shift_minus025']
  a['original_observation_sha256'],b['original_observation_sha256']=b['original_observation_sha256'],a['original_observation_sha256']
 with pytest.raises(Refusal):review(ROOT,forged(tmp_path,bad))

def test_dropping_event_refused(tmp_path):
 def bad(d):d['cases']['C06_B1_unavailable_unscheduled']['four_original_D4_event_marginal_bounds'].pop('posterior_two_binary64')
 with pytest.raises(Refusal):review(ROOT,forged(tmp_path,bad))

def test_wrong_node_radius_rejected(tmp_path):
 def bad(d):d['N16_uniform_parent_and_survivor_node_radius_exact']='0'
 with pytest.raises(Refusal):review(ROOT,forged(tmp_path,bad))

def test_new_source_or_parent_mutation_refused(tmp_path):
 src=tmp_path/'src';src.mkdir()
 for p in SOURCE_LOCK:
  f=src/p;f.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(ROOT/p,f)
 # Refuse forged source even when it superficially preserves relevant symbols.
 f=src/'ffbbp/continuous_influence.py';f.write_bytes(f.read_bytes()+b'\n# unauthorized modification\n')
 with pytest.raises(Refusal):preflight(src)

def test_duplicate_json_key_refused(tmp_path):
 raw=CERT.read_text()
 # Duplicate top-level schema, not merely a whitespace change.
 path=tmp_path/'dup.json';path.write_text(raw.replace('{','{"schema":"forged",',1))
 with pytest.raises(Refusal):review(ROOT,path)

def test_noncanonical_serialization_refused(tmp_path):
 p=tmp_path/'noncanonical.json';p.write_text(json.dumps(read_canonical(CERT),indent=2))
 with pytest.raises(Refusal):review(ROOT,p)

def test_no_W_dependent_structural_factor_on_sampled_admitted_source():
 # Diagnostic source-structure test; analytic proof uses pinned source methods.
 _,m,p=validate_model(ROOT)
 old1=(0,2,((0,0,(.35,.6)),(1,1,(.5,.55))),((0,),(1,)))
 old2=(0,2,((0,0,(.350001,.6)),(1,1,(.5,.55))),((0,),(1,)))
 from ffbbp.continuous_influence import _base_stub
 a=_base_stub(m.group,old1);b=_base_stub(m.group,old2)
 assert a==b
 assert m.group.base.population_kernel(a)==m.group.base.population_kernel(b)
 assert m.group.base.group_kernel(a,(0,1))==m.group.base.group_kernel(b,(0,1))

def test_spatial_gradient_bound_numeric_diagnostic():
 _,m,p=validate_model(ROOT)
 eps=1e-6
 w1=((.35,.6),(.5,.55));w2=((.35+eps,.6+eps),(.5+eps,.55+eps))
 a=m.group.spatial_kernel(None,(0,1),((0,),(1,)),0,w1)
 b=m.group.spatial_kernel(None,(0,1),((0,),(1,)),0,w2)
 L=2*2*.2*1.5*eps
 assert [x[0] for x in a]==[x[0] for x in b]
 assert max(abs(math.log(v/x)) for (_,x),(_,v) in zip(a,b))<L*1.0001
