"""F003-R2B: D24BN call-origin trace should not depend on earlier test modules.

The historical ledger was issued from canonical C06->C08 tracing state; the
offline reference reconstructs that order independently for each invocation.
No new arithmetic tolerance or source mathematical law is introduced.
"""
from __future__ import annotations
import copy
import json
from pathlib import Path

import pytest

from ffbbp.variable_group import VariableCardinalityGroupModel
from tools.verify_d24bn_issued_context import CASES, check_one, Reject
from ffbbp.d24bm_executable_rounding_audit import audit

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/d24bn_multi_origin'


def test_reversed_and_repeated_review_order():
    # Deliberately leave unrelated memoized population kernels from B24BM.
    audit(ROOT,CASES[0])
    for case in (CASES[1],CASES[0],CASES[1],CASES[0]):
        out=check_one(ROOT,CERT,case)
        assert out['native_source_calls_reproduced'] is True
        assert len(out['log_transcendental_probes_verified'])==(48 if case==CASES[0] else 42)


def test_external_cache_population_cannot_suppress_certificate_probes():
    # A synthetic nonempty cache is not allowed to turn expected probes invisible.
    audit(ROOT,CASES[1])
    assert VariableCardinalityGroupModel.population_kernel.cache_info().currsize>0
    out=check_one(ROOT,CERT,CASES[0])
    assert len(out['log_transcendental_probes_verified'])==48


@pytest.mark.parametrize('mutation',('dropped','rewritten_owner','swapped_result'))
def test_forged_log_probes_still_refused(tmp_path,mutation):
    case=CASES[0]
    cert=json.loads((CERT/f'{case}.D24BN_CERT.json').read_text())
    rec=cert['math_log_log1p_lgamma_native_argument_probes']
    if mutation=='dropped':rec.pop()
    elif mutation=='rewritten_owner':rec[0]['owner_roles']=['forged.py:fake']
    else:rec[0]['native_result_hex']='0x1.0p+20'
    (tmp_path/f'{case}.D24BN_CERT.json').write_text(json.dumps(cert))
    with pytest.raises(Reject):check_one(ROOT,tmp_path,case)
