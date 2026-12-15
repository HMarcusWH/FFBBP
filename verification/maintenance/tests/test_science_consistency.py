"""Both observation alphabets must retain the exact recorded decision experiment."""
import json
from pathlib import Path

from ffbbp.advance_science import run_finite


def test_reduced_science_experiment_matches_archived_exact_probabilities():
    expected = Path(__file__).resolve().parents[3] / "runtime/records" / "science_receipt.json"
    assert json.loads(json.dumps(run_finite(), default=str)) == json.loads(expected.read_bytes())["finite"]
