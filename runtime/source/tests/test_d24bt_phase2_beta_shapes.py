"""D24BT Phase2: exact arithmetic, native operand spot checks and refusals.

The finite operand probes are NOT the proof of a uniform ULP/library bound.
The analytic range/score argument is documented separately and remains
conditional on IEEE RN64 scalar operations and original source premises.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import json,math,os,random
import pytest
from ffbbp.d24bt_phase2_beta_shape_transport import (
    _check_source,tv_bound_per_coordinate,case_certificate,CASES_PINNED,
    SOURCE_SHA,Refusal)
from ffbbp.d24bj_survivor_origin_audit import source_inputs

ROOT=Path(os.environ.get('D24BT_PHASE2_SOURCE_ROOT','/mnt/data/d24bt_phase2_work/combined_source'))

def test_original_source_identity_and_operation_site():
    o=_check_source(ROOT)
    assert o['sha256']==SOURCE_SHA
    assert o['influence_shapes_lineno']>40

@pytest.mark.parametrize('case',CASES_PINNED)
def test_source_conditional_certificate_composes_exactly(case):
    x=case_certificate(ROOT,case)
    assert x['case']==case
    assert x['original_native_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
    assert F(x['conditional_four_coordinate_TV_upper_real_parent_rounding_exact'])==F(358,2**55)
    assert F(x['conditional_four_coordinate_TV_upper_native_float_parent_only_exact'])==F(290,2**55)
    d=F(x['shape_only_hybrid_raw_joint_event_difference_upper_exact'])
    z=F(x['original_exactreal_source_positive_evidence_floor_exact'])
    assert F(x['shape_only_hybrid_normalized_posterior_TV_upper_exact'])==2*d/z
    assert 0<d<z
    assert not x['complete_original_native_executable_error_transport_proved']

@pytest.mark.parametrize('k', [8,9])
@pytest.mark.parametrize('real_parent', [False,True])
def test_closed_form_coordinate_tv_formula(k,real_parent):
    x=tv_bound_per_coordinate(F(k),real_parent=real_parent)
    expected=F(64+(3 if real_parent else 1)*k,2**55)
    assert F(x['per_coordinate_TV_upper_exact'])==expected
    assert F(x['shape_a_abs_error_upper_exact'])>=0
    assert F(x['shape_b_abs_error_upper_exact'])>=0

@pytest.mark.parametrize('k',[0,7,10,50])
def test_unqualified_persistence_refused(k):
    with pytest.raises(Refusal):tv_bound_per_coordinate(F(k),real_parent=True)

@pytest.mark.parametrize('case',CASES_PINNED)
def test_actual_original_IEEE_input_operand_probes_are_inside_uniform_bound(case):
    model,profile,epochs=source_inputs(ROOT,case)
    randomizer=random.Random(20261026)
    xvals=[math.nextafter(0.,1.), math.nextafter(1.,0.),
         math.nextafter(0.5,0.), 0.5, math.nextafter(0.5,1.),
         math.nextafter(0.25,0.), 0.25, math.nextafter(0.25,1.),
         math.nextafter(0.75,0.), 0.75, math.nextafter(0.75,1.),
         1/3, 2/3, 0.1, 0.9]
    xvals += [randomizer.random() for _ in range(400)]
    for w in xvals:
        if not 0<w<1:continue
        # Two survivor birth IDs; both coordinates are the same test operand.
        state=(0,2,((0,0,(w,w)),(1,1,(w,w))),((0,1),))
        for identifier in (0,1):
            actual=model.group.influence_shapes(state,identifier)
            for j,k in enumerate((9,8)):
                a,b=((F(2),F(2)),(F(5,2),F(2)))[j]
                w_exact=F.from_float(w)
                ideal_a=a+k*w_exact
                ideal_b=b+k*(1-w_exact)
                native_a=F.from_float(actual[j][0])
                native_b=F.from_float(actual[j][1])
                # Exact representable parent -> no input q-w term.
                assert abs(native_a-ideal_a)<=F(1,2**49)
                assert abs(native_b-ideal_b)<=F(1,2**49)+F(k,2**54)

@pytest.mark.parametrize('case',CASES_PINNED)
def test_independent_reviewer_consistency(case):
    from importlib.util import spec_from_file_location,module_from_spec
    p=str(Path(__file__).resolve().parent.parent/'tools/verify_d24bt_phase2_independent.py')
    spec=spec_from_file_location('phase2_checker',p);mod=module_from_spec(spec);spec.loader.exec_module(mod)
    path=Path(__file__).resolve().parent.parent/'evidence/d24bt_beta_shapes'/f'{case}.D24BT_PHASE2_CERT.json'
    x=mod.check(ROOT,case,path)
    assert x['status']=='PASS_SCOPED_ONLY'
    assert not x['actual_native_beta_pdf_libm_rounding_proved']

@pytest.mark.parametrize('mutation', [
    ('claim','FULL_NATIVE_VERIFIED'),('original_native_history_numeric_gate','PASS'),
    ('complete_original_native_executable_error_transport_proved',True),
    ('source_native_Beta_logpdf_lgamma_log1p_rounding_qualified',True),
    ('conditional_four_coordinate_TV_upper_real_parent_rounding_exact','0'),
    ('original_B001_B068_new_full_acceptances',1),
    ('scope','ACTUAL_NATIVE_EXECUTABLE')])
def test_independent_checker_refuses_forgeries(tmp_path,mutation):
    from importlib.util import spec_from_file_location,module_from_spec
    p=str(Path(__file__).resolve().parent.parent/'tools/verify_d24bt_phase2_independent.py')
    spec=spec_from_file_location('phase2_checker',p);mod=module_from_spec(spec);spec.loader.exec_module(mod)
    case=CASES_PINNED[0]
    file=Path(__file__).resolve().parent.parent/'evidence/d24bt_beta_shapes'/f'{case}.D24BT_PHASE2_CERT.json'
    a=json.loads(file.read_text());a[mutation[0]]=mutation[1]
    tamper=tmp_path/'tamper.json';tamper.write_text(json.dumps(a))
    with pytest.raises(mod.Reject):mod.check(ROOT,case,tamper)

def test_producer_refuses_unrecognized_case():
    with pytest.raises(Refusal):case_certificate(ROOT,'C07_B1_active_empty')

def test_owner_tampering_refusal(tmp_path):
    d=tmp_path/'ffbbp';d.mkdir()
    p=d/'continuous_influence.py'
    p.write_bytes((ROOT/'ffbbp/continuous_influence.py').read_bytes()+b'\n# changed\n')
    with pytest.raises(Refusal):_check_source(tmp_path)

@pytest.mark.parametrize('c',CASES_PINNED)
def test_original_c06_c08_reports_unchanged(c):
    x=case_certificate(ROOT,c)
    expected={'C06_B1_unavailable_unscheduled':F('0.14050131440316804'),
              'C08_B1_shift_minus025':F('0.2997277341396577')}
    assert abs(float(F(x['unchanged_original_exactreal_Wfree_count_TV_upper_exact'])-expected[c]))<2e-15
    assert x['original_count_TV_upper_not_tightened']

