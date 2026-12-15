"""Preserve the synthetic V1 witness and distinguish its two normalization domains."""
from dataclasses import replace
from fractions import Fraction as Q
import json
import sys
from pathlib import Path

import pytest

from ffbbp.d24ay_hgco_typed_pilot import (
    example_case, example_factors, example_model, example_run,
)


def test_active_sensor_potentials_are_not_normalized_reports():
    model = example_model()
    base = example_case()
    sensor = next(op for op in base.observations if op.sensor == "A")
    rows = []
    for marks in ((), (Q(0),), (Q(1),)):
        case = replace(base, observations=(replace(sensor, marks=marks),),
                       factor_commitments=(), derived_raw_roots=())
        proposal, = example_factors(model, case)
        rows.append(proposal.likelihoods)
    totals = [sum(column) for column in zip(*rows)]
    assert (min(totals), max(totals)) == (Q(97, 80), Q(107, 80))
    for status in ("ACTIVE", "SCHEDULED_MISSING", "UNAVAILABLE"):
        owner = example_run(status)
        assert sum(owner.posterior) == 1
        assert owner.inference_scope["normalized_report_law"] is False
        assert owner.inference_scope["calibration_established"] is False


def test_emitter_and_independent_review_report_the_same_scope(tmp_path, monkeypatch):
    # These two historical review scripts live in the source stage only.
    project = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(project))
    import ffbbp_maintenance

    stage = tmp_path / "source"
    ffbbp_maintenance.materialize(stage)
    for name in ("scripts", "tools"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.syspath_prepend(str(stage))
    from scripts import run_d24ay
    from tools.verify_d24ay_hgco_independent import Refusal, review

    # Exercise just the H/G/C/O witness without recomputing unrelated error budgets.
    monkeypatch.setattr(run_d24ay, "CASES", ())
    summary = run_d24ay.emit(tmp_path, tmp_path)
    witness = tmp_path / "D24AY_SYNTHETIC_HGCO_JOINT_WITNESS.json"
    frozen = Path(__file__).resolve().parents[3] / "runtime/source/evidence/d24ay_error_budget" / witness.name
    assert witness.read_text() == frozen.read_text()
    doc = json.loads(witness.read_text())
    scope = review(doc)["hgco_inference_scope"]
    assert scope == summary["hgco_inference_scope"] == example_run().inference_scope
    assert scope["factor_semantics"] == "CONDITIONAL_POTENTIALS_FOR_FIXED_INPUT"
    assert scope["normalization_domain"] == "SIXTEEN_LATENT_HGCO_WORLDS"
    assert scope["evidence_exact_semantics"] == "PARTITION_FUNCTION"
    doc["cases"][0]["marginals_exact"]["H"]["0"] = "0"
    with pytest.raises(Refusal, match="marginal"):
        review(doc)
