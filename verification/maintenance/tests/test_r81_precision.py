"""Check the R81 functional log normalizer even far below unit roundoff."""
from pathlib import Path
import json
import os
import math
import pytest
from ffbbp import p1p2_r80_ref_a as a, p1p2_r81_transaction as journal
from ffbbp_research_reference import p1p2_r81_offline as offline

@pytest.mark.parametrize("e,gain", [(math.ulp(0.), 0.), (1e-200, 0.), (1e-20, .1)])
def test_tiny_zero_count_normalizer(e, gain):
    root = Path(os.environ.get("FFBBP_REFERENCE_ROOT", Path(__file__).resolve().parents[3] / "runtime/source"))
    name, = (root / "research_cases").glob("R80_CASE_11*.json")
    case = json.loads(name.read_bytes())
    case["c"].update(field_gain=0, nuisance_gain=0, pair_log_rate_gain=0,
                     operator_gain=gain, exposure=e, log_rate=-3., count=0)
    case["o"].update(operator_mean=0., operator_sd=2.5)
    component = a.solve(case)["components"][0]
    # At zero gain this is exact. Otherwise, 0 <= exp(-x) - (1-x) <= x^2/2
    # bounds the neglected second-order term below 1e-40 for this fixture.
    expected = -e * math.exp(-3. + .5 * (gain * 2.5)**2)
    for report in (journal.poisson_tilt_spec, offline.tilt_from_case):
        observed = report(case, component)["normalizer_log_integral"]
        assert observed == pytest.approx(expected, abs=0., rel=1e-12)
