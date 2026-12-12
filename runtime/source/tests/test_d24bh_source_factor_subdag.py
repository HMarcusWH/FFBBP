"""D24BH scoped tests: exact-real source inputs, not all-Python runtime proof."""
import copy,hashlib,json,math
from fractions import Fraction as Q
from pathlib import Path
import pytest
from ffbbp.d24bh_zero_birth_factor_audit import (I,Refusal,CASES,SCHEMA,
    pi_machin,exp_neg,exp_positive,sqrt_positive,gauss_scalar,audit_case,
    zero_history,cl_empty_sensor,epoch_null,frac, SOURCE_HASHES)
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.d24ar_global_envelope import gauss_clutter

ROOT=Path(__file__).parents[1]
PROTO=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'

@pytest.fixture(scope='module')
def audits():return {c:audit_case(ROOT,c) for c in CASES}

@pytest.fixture(scope='module')
def models():return {c:admitted_case(PROTO,c) for c in CASES}

@pytest.mark.parametrize('bits',[128,160,192,208])
def test_pi_alternating_bound(bits):
    a,b=pi_machin(bits).rational()
    assert 3<a<b<Q(22,7)
    from mpmath import mp
    with mp.workdps(100):
        assert mp.mpf(a.numerator)/a.denominator < mp.pi < mp.mpf(b.numerator)/b.denominator

@pytest.mark.parametrize('bits',[128,160])
@pytest.mark.parametrize('x',[Q(0),Q(1,10),Q(7,16),Q(8),Q(16)])
def test_exp_rational_series_containment(bits,x):
    from mpmath import mp
    with mp.workdps(80):
        lo,hi=exp_neg(x,bits).rational()
        t=mp.exp(-mp.mpf(x.numerator)/x.denominator)
        assert mp.mpf(lo.numerator)/lo.denominator<=t<=mp.mpf(hi.numerator)/hi.denominator
        a,b=exp_positive(x,bits).rational()
        s=mp.exp(mp.mpf(x.numerator)/x.denominator)
        assert mp.mpf(a.numerator)/a.denominator<=s<=mp.mpf(b.numerator)/b.denominator

@pytest.mark.parametrize('bits',[128,160,192])
@pytest.mark.parametrize('q',[Q(1,2),Q(3,5),Q(44,7),Q(10)])
def test_sqrt_integer_directed(bits,q):
    interval=sqrt_positive(I.scalar(q,bits))
    l,h=interval.rational()
    assert l*l<=q<=h*h and l>0

def test_invalid_operators_refuse():
    with pytest.raises(Refusal):I.scalar(1,128).div(I.scalar(0,128))
    with pytest.raises(Refusal):I.scalar(1,128)+I.scalar(1,160)
    with pytest.raises(Refusal):sqrt_positive(I.scalar(0,128))
    with pytest.raises(Refusal):gauss_scalar(0,0,0,pi_machin(128))
    with pytest.raises(Refusal):exp_neg(17,128)
    with pytest.raises(Refusal):frac(True)

@pytest.mark.parametrize('case',CASES)
def test_certificate_and_claim_boundaries(audits,case):
    d=audits[case]
    assert d['schema']==SCHEMA and d['claim']=='SOFT_ONLY' and d['classification']=='PRIVATE'
    assert d['evidence_floor_positive_proved_under_primitives']
    assert not any(d[k] for k in ['complete_original_source_instruction_DAG_proved','source_binary64_execution_rounding_certified','source_Beta_CDF_full_grid_certified','continuous_atomic_W_full_TV_small_proved','high_fidelity_one_percent_accuracy_proved','external_rights_and_clock_calibration_approved','real_world_identity_causality_or_operational_actions_allowed','github_or_lean_used'])
    assert d['original_B001_B068_new_full_acceptances']==0
    assert Q(d['evidence_lower_exact'])>0 and Q(d['evidence_upper_exact'])>=Q(d['evidence_lower_exact'])
    assert d['extremal_count']==2 and d['extremal_endpoint']=='UPPER'
    assert len(d['ten_history_intervals'])==10
    assert d['source_instruction_file_hashes']==SOURCE_HASHES

@pytest.mark.parametrize('case',CASES)
def test_source_float_empty_path_diagnostic_only(models,case):
    _,m,p,epochs=models[case]
    ideal,details=zero_history(m,p,epochs,160)
    # FLOAT PARITY IS NONRIGOROUS: it is only a diagnostic that grossly
    # incorrect source-primitives were not substituted.
    observed=0.0
    for f0 in range(2):
        v0=((f0,0,(),()),())
        for f1 in range(2):
            v1=((f1,0,(),()),())
            observed+=m.transition_density(None,v0,'STAY')*selected_epoch_likelihood(m,v0,epochs[0],p)*m.transition_density(v0,v1,'STAY')*selected_epoch_likelihood(m,v1,epochs[1],p)
    l,h=ideal.rational()
    assert abs(observed-float((l+h)/2))<1e-12 # not an exact source float certificate
    assert observed>0

@pytest.mark.parametrize('case',CASES)
def test_gaussian_clutter_bound_refines_original(models,case):
    _,m,p,epochs=models[case]
    for ep in epochs:
        for op in ep.epoch.opportunities:
            if op.marks:
                s=m.observation.sensors[op.sensor_id];pr=p.sensors[op.sensor_id]
                for sign in (-1,0,1):
                    mark=op.marks[0][0];mu=frac(s['clutter_mean'][0])+sign*frac(pr.mark_bias[0]);v=s['clutter_covariance'][0][0]
                    exact=gauss_scalar(mark,mu,v,pi_machin(160)).rational()
                    prior=gauss_clutter(mark,mu,v)
                    assert prior[0]<=exact[0]<exact[1]<=prior[1]

@pytest.mark.parametrize('case',CASES)
def test_frozen_parent_and_source_pins(audits,case):
    a=audits[case]
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in a['source_instruction_file_hashes'].items())
    r=ROOT/'evidence/d24bg_joint_child_simplex'/f'{case}.D24BG_CERT.json'
    assert hashlib.sha256(r.read_bytes()).hexdigest()==a['parent_D24BG_certificate_sha256']

@pytest.mark.parametrize('case',CASES)
def test_independent_192bit_reviewer(audits,case):
    # Independent reviewer uses alternating exp(-t) not producer Taylor tail.
    from tools.verify_d24bh_independent import review
    r=review(ROOT,case,audits[case])
    assert r['reviewer_source_bound_contained_in_producer']
    assert r['all_1024_history_vertices_reviewed']
    assert Q(r['count_TV_box_exact'])==Q(audits[case]['count_TV_new_upper_exact'])
    assert len(r['initial_and_survivor_beta_endpoint_checks'])==8
    assert not r['source_instruction_DAG_fully_proved']

@pytest.mark.parametrize('case',CASES)
def test_exact_new_intervals_never_widen(audits,case):
    a=audits[case]
    from ffbbp.d24bh_zero_birth_factor_audit import PARENT_CERT_HASHES
    assert PARENT_CERT_HASHES[case]==a['parent_D24BG_certificate_sha256']
    prior=Q(a['count_TV_previous_upper_exact']);nxt=Q(a['count_TV_new_upper_exact'])
    assert nxt<=prior
    if case.startswith('C08'):assert nxt<prior
    else:assert nxt==prior

@pytest.mark.parametrize('case',CASES)
def test_preregistered_case_semantics(models,case):
    _,m,p,e=models[case]
    assert e[0].status('A')=='SCHEDULED_MISSING'
    assert e[0].status('B')=='ACTIVE'
    assert e[1].status('A')=='ACTIVE'
    assert e[1].status('B')==('UNAVAILABLE' if case.startswith('C06') else 'ACTIVE')
    assert e[1].epoch.opportunities[1].marks==(() if case.startswith('C06') else ((-0.25,),))

@pytest.mark.parametrize('case',CASES)
def test_beta_shape_source_values(models,case):
    _,m,_,_=models[case]
    assert tuple((frac(a),frac(b),frac(m.group.persistence[i])) for i,(a,b) in enumerate(m.group.beta_initial))==((Q(2),Q(2),Q(9)),(Q(5,2),Q(2),Q(8)))

def test_protocol_and_parent_tamper_refuse(tmp_path):
    import shutil
    # Minimal mirror of every audit-owned input; protocol scenario self-contained.
    from ffbbp.d24bh_zero_birth_factor_audit import SOURCE_PATHS
    files=list(SOURCE_PATHS)+['evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
      'evidence/d24bg_joint_child_simplex/C08_B1_shift_minus025.D24BG_CERT.json']
    for rel in files:
        dest=tmp_path/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dest)
    cert=tmp_path/'evidence/d24bg_joint_child_simplex/C08_B1_shift_minus025.D24BG_CERT.json'
    with cert.open('a') as f:f.write(' ')
    with pytest.raises(Refusal,match='untrusted D24BG'):audit_case(tmp_path,'C08_B1_shift_minus025')
    shutil.copyfile(ROOT/'evidence/d24bg_joint_child_simplex/C08_B1_shift_minus025.D24BG_CERT.json',cert)
    code=tmp_path/'ffbbp/e7_e3g_selected_gaussian.py'
    with code.open('a') as f:f.write(' # altered\n')
    with pytest.raises(Refusal,match='source instruction owner mismatched'):audit_case(tmp_path,'C08_B1_shift_minus025')

def test_unknown_case_refuses():
    with pytest.raises(Refusal):audit_case(ROOT,'C07_B1_active_empty')

def test_original_source_function_dag_exact_readback():
    from scripts.build_d24bh_dag import build
    candidate=build(ROOT)
    original=json.loads((ROOT/'evidence/d24bh_factor_dag/D24BH_SOURCE_FUNCTION_DAG.json').read_text())
    assert candidate==original
    assert candidate['node_count']==11 and not candidate['whole_source_DAG_closure']
    assert all(not n['full_source_instruction_proved'] for n in candidate['nodes'])

def test_original_source_function_dag_no_unknown_predecessors():
    from scripts.build_d24bh_dag import build
    v=build(ROOT);names={n['id'] for n in v['nodes']}
    assert len(names)==len(v['nodes'])
    assert all(set(n['depends_on'])<=names for n in v['nodes'])
    assert all((ROOT/n['file']).is_file() for n in v['nodes'])

@pytest.mark.parametrize('case',CASES)
def test_completed_witness_regenerated_equal_case(audits,case):
    v=json.loads((ROOT/'evidence/d24bh_factor_dag'/f'{case}.D24BH_CERT.json').read_text())
    assert v==audits[case]

def test_source_dag_invalid_function_fails(tmp_path):
    from scripts.build_d24bh_dag import build
    import shutil
    source=ROOT/'ffbbp/variable_group.py';dest=tmp_path/'ffbbp/variable_group.py'
    dest.parent.mkdir(parents=True);shutil.copyfile(source,dest)
    with pytest.raises((OSError,ValueError)):
        build(tmp_path)
