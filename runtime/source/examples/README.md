# Runnable examples — synthetic only

`finite_model.json` and `continuous_finite_field_model.json` have finite field priors and can run both exhaustive reference algorithms. `gaussian_field_model.json` and `continuous_model.json` use Gaussian-AR fields and require particle inference or a declared conditional field path.

`reference_scans.jsonl` is a three-scan generic fixture, not silently the original B16 law. The independent B16 bridge/test uses the separately frozen model.

`measurement_input.csv` is synthetic raw-unit data. `measurement_calibration.json` contains a frozen affine/noise/clock transform and source SHA-256. `measurement_expected.jsonl` is its tested output. These demonstrate a functioning CSV adapter; they do not establish a calibration from actual measurements.

`validation_protocol.json` is the frozen descriptive engineering protocol. Do not replace it after inspecting outcomes. `scripts/prepare_examples.py` regenerates the deterministic example data; doing so is a development action and the release manifest should be checked before and after.
