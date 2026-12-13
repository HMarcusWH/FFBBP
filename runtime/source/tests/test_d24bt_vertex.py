"""Bounded first-party D24BT phase1 tests; no native libm claim."""
import sys
from pathlib import Path
import pytest
from fractions import Fraction as Q
from itertools import product
from ffbbp.d24bg_joint_child_simplex import I,SC,bellman_extrema
from ffbbp.d24aw_k2_one_survivor import Refusal
# Code is installed in new source build or path-extended by a cold scoped runner.
from ffbbp.d24bt_shared_parameter_vertex import vertex_exact
from importlib.util import spec_from_file_location,module_from_spec

@pytest.mark.parametrize('table0',[(0,0),(0,1),(1,0),(1,1)])
def test_constant_table(table0):
    rows=tuple(I(table0[0]*SC,table0[1]*SC) for _ in range(16)) if table0[0]<=table0[1] else None
    if rows is None:
        with pytest.raises(Refusal):I(SC,0)
    else:
        v=vertex_exact(rows,((SC//3,SC//2),)*4)
        assert v==rows[0]

def test_shared_parameter_corner_vs_branch_relaxation():
    # Last two bits XOR-like score, two unused axes.  All 16 source child
    # outcomes are present, and one p per coordinate is shared over branches.
    rows=tuple(I(SC if bits[2]==bits[3] else 0,SC if bits[2]==bits[3] else 0) for bits in product((0,1),repeat=4))
    r=((SC//2,SC//2),(SC//2,SC//2),(SC//4,3*SC//4),(SC//4,3*SC//4))
    ans=vertex_exact(rows,r)
    assert ans.l<=3*SC//8 and ans.h>=5*SC//8
    relaxed=bellman_extrema(rows,r)
    assert ans.l>=relaxed.l and ans.h<=relaxed.h

def test_all_zero_and_all_one():
    r=((0,SC),)*4
    assert vertex_exact((I(0,0),)*16,r)==I(0,0)
    assert vertex_exact((I(SC,SC),)*16,r)==I(SC,SC)

@pytest.mark.parametrize('bad_ranges',[(0,SC+1),(-1,SC),(SC,SC//2)])
def test_invalid_domain(bad_ranges):
    with pytest.raises(Refusal):vertex_exact((I(0,SC),)*16,(bad_ranges,)*4)

def test_wrong_tensor_shape():
    with pytest.raises(Refusal):vertex_exact((I(0,SC),)*15,((0,SC),)*4)

@pytest.mark.parametrize('seed',range(12))
def test_alternate_horner_produces_same_dyadic_rounded_enclosure(seed):
    from importlib.util import spec_from_file_location,module_from_spec
    from pathlib import Path
    checker=Path(__file__).resolve().parents[1]/'tools/verify_d24bt_phase1_independent.py'
    spec=spec_from_file_location('d24bt_independent_test_helper',checker)
    mod=module_from_spec(spec);spec.loader.exec_module(mod)
    # Deterministic rational perturbation, no random-seed oracle leakage.
    tab=[]
    for i in range(16):
        lo=(3*i+7*seed)%(SC//2)
        hi=lo+((7*i+11*seed+3)%(SC//4))
        tab.append(I(lo,hi))
    rr=[]
    for j in range(4):
        a=SC*(j+seed+1)//(j+seed+9)
        b=min(SC,a+SC//(j+9))
        rr.append((a,b))
    prod=vertex_exact(tuple(tab),tuple(rr))
    altlo,althi=mod.alt_vertex_bounds(tuple((x.l,x.h) for x in tab),tuple(rr))
    assert Q(prod.l,SC)<=altlo<=althi<=Q(prod.h,SC)


def test_original_source_scope_statuses_are_not_promoted():
    import json
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    files=list((root/'evidence/d24bt_vertex').glob('*.D24BT_PHASE1_CERT.json'))
    assert len(files)==2
    for p in files:
        a=json.loads(p.read_text())
        assert a['original_native_history_numerical_status']=='NUMERIC_INCONCLUSIVE'
        assert a['original_B001_B068_new_full_acceptances']==0
        assert a['uniform_IEEE_libm_SciPy_arithmetic_certified'] is False
        assert a['exact_real_factor_envelopes_inherited_not_reproved'] is True
